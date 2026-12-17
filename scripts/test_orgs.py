"""Which organisation holds a repository, and which repository builds an image — ADR-0067,
REPO-R94, REPO-R112."""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import tempfile
import unittest

import orgs

REGISTRY = {
    "repo": [
        {"name": "lemonfiber"},
        {"name": "lemonfiber-caddy", "pinned_in": "caddy"},
        {"name": "caddy", "org": "lemonfiber-plugins", "plugin": "caddy", "image": True},
        {"name": "sonarr", "org": "lemonfiber-plugins", "plugin": "sonarr", "image": True},
    ],
    "ungoverned": [{"name": "template", "org": "lemonfiber-plugins"}, "not a table"],
}

#: The four plugins whose upstream lemonfiber rebuilds in `lemonfiber-<id>`, beside each
#: plugin's own image of the same id.
REBUILT = ("caddy", "dashy", "medusa", "door")


class Registry(unittest.TestCase):
    def test_an_entry_naming_no_org_is_in_lemonfiber(self):
        self.assertEqual(orgs.org_of(REGISTRY, "lemonfiber-caddy"), "lemonfiber")
        self.assertEqual(orgs.full_name(REGISTRY, "lemonfiber"), "lemonfiber/lemonfiber")

    def test_a_plugin_is_in_lemonfiber_plugins_in_either_table(self):
        self.assertEqual(orgs.full_name(REGISTRY, "sonarr"), "lemonfiber-plugins/sonarr")
        self.assertEqual(orgs.full_name(REGISTRY, "template"), "lemonfiber-plugins/template")

    def test_a_name_the_registry_does_not_hold_is_refused(self):
        with self.assertRaisesRegex(orgs.Unknown, "plugin-sonarr"):
            orgs.org_of(REGISTRY, "plugin-sonarr")

    def test_an_entry_naming_no_org_is_in_the_core_organisation_the_caller_names(self):
        self.assertEqual(orgs.org_of(REGISTRY, "lemonfiber-caddy", "o"), "o")
        self.assertEqual(orgs.org_of(REGISTRY, "caddy", "o"), "lemonfiber-plugins")

    def test_a_plugins_home_is_its_organisation_and_every_other_names_the_core(self):
        self.assertEqual(orgs.home(REGISTRY, "template", "o"), "lemonfiber-plugins/template")
        self.assertEqual(orgs.home(REGISTRY, "lemonfiber-caddy", "o"), "o/lemonfiber-caddy")
        self.assertEqual(orgs.home(REGISTRY, "unregistered", "o"), "o/unregistered")

    def test_each_organisation_lists_its_own_names_in_order(self):
        self.assertEqual(orgs.names_in(REGISTRY, "lemonfiber"), ["lemonfiber", "lemonfiber-caddy"])
        self.assertEqual(orgs.names_in(REGISTRY, "lemonfiber-plugins"), ["caddy", "sonarr", "template"])

    def test_the_registry_holds_every_plugin_in_lemonfiber_plugins(self):
        registry = orgs.load()
        plugins = [entry for entry in registry["repo"] if "plugin" in entry]
        self.assertTrue(plugins)
        for entry in plugins:
            with self.subTest(entry["name"]):
                self.assertEqual(orgs.full_name(registry, entry["name"]), f"lemonfiber-plugins/{entry['plugin']}")


class BuiltIn(unittest.TestCase):
    def test_the_core_image_is_built_in_the_core(self):
        self.assertEqual(orgs.built_in("ghcr.io/lemonfiber/lemonfiber"), "lemonfiber/lemonfiber")

    def test_an_image_under_lemonfiber_is_built_in_lemonfiber_of_its_id(self):
        self.assertEqual(orgs.built_in("ghcr.io/lemonfiber/decline:0.19.0"), "lemonfiber/lemonfiber-decline")

    def test_an_image_under_lemonfiber_plugins_is_built_in_the_plugin(self):
        self.assertEqual(
            orgs.built_in(f"ghcr.io/lemonfiber-plugins/sonarr@sha256:{'a' * 64}"), "lemonfiber-plugins/sonarr"
        )

    def test_a_service_image_under_a_plugin_is_built_in_the_plugin(self):
        self.assertEqual(
            orgs.built_in(f"ghcr.io/lemonfiber-plugins/trackarr/trackarr-tracker:v1.6.1@sha256:{'a' * 64}"),
            "lemonfiber-plugins/trackarr",
        )

    def test_a_rebuilt_upstream_and_its_plugin_image_are_built_in_two_repositories(self):
        for plugin in REBUILT:
            with self.subTest(plugin):
                self.assertEqual(orgs.built_in(f"ghcr.io/lemonfiber/{plugin}"), f"lemonfiber/lemonfiber-{plugin}")
                self.assertEqual(
                    orgs.built_in(f"ghcr.io/lemonfiber-plugins/{plugin}:main-0123456789ab"),
                    f"lemonfiber-plugins/{plugin}",
                )

    def test_any_other_image_is_an_upstreams(self):
        for image in (
            "docker.io/caddy:2.11.9",
            "ghcr.io/else/caddy",
            "ghcr.io/lemonfiber",
            "ghcr.io/lemonfiber/Caddy",
            "ghcr.io/lemonfiber-plugins/a/b/c",
            "ghcr.io/lemonfiber-plugins/a/",
            "ghcr.io/lemonfiber-plugins/a/B",
            "ghcr.io/lemonfiber-plugins/",
            "ghcr.io/lemonfiber/a/b",
            "lscr.io/linuxserver/sonarr:4.0.17",
        ):
            with self.subTest(image):
                self.assertIsNone(orgs.built_in(image))


class ImageOf(unittest.TestCase):
    def test_each_repository_builds_the_image_that_names_it(self):
        for repository, image in (
            ("lemonfiber/lemonfiber", "ghcr.io/lemonfiber/lemonfiber"),
            ("lemonfiber/lemonfiber-caddy", "ghcr.io/lemonfiber/caddy"),
            ("lemonfiber-plugins/caddy", "ghcr.io/lemonfiber-plugins/caddy"),
            ("lemonfiber-plugins/calibre-web-automated", "ghcr.io/lemonfiber-plugins/calibre-web-automated"),
        ):
            with self.subTest(repository):
                self.assertEqual(orgs.image_of(repository), image)
                self.assertEqual(orgs.built_in(image), repository)

    def test_a_repository_outside_the_rule_builds_none(self):
        for repository in ("lemonfiber/spec", "lemonfiber/lemonfiber-", "else/caddy", "lemonfiber-plugins/", "lemonfiber"):
            with self.subTest(repository):
                self.assertIsNone(orgs.image_of(repository))


class Command(unittest.TestCase):
    def run_in(self, root: pathlib.Path, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        here = pathlib.Path.cwd()
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = orgs.main(list(argv))
        finally:
            os.chdir(here)
        return code, out.getvalue(), err.getvalue()

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        (self.root / "30-repos").mkdir()
        (self.root / orgs.REGISTRY).write_text(
            '[[repo]]\nname = "lemonfiber"\n\n[[repo]]\nname = "sonarr"\norg = "lemonfiber-plugins"\n',
            encoding="utf-8",
        )

    def test_full_names_are_printed_in_the_order_asked(self):
        self.assertEqual(
            self.run_in(self.root, "full-name", "sonarr", "lemonfiber"),
            (0, "lemonfiber-plugins/sonarr\nlemonfiber/lemonfiber\n", ""),
        )

    def test_an_unknown_name_is_refused_by_name(self):
        code, out, err = self.run_in(self.root, "full-name", "plugin-sonarr")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("plugin-sonarr", err)

    def test_each_home_is_printed_in_the_order_asked(self):
        self.assertEqual(
            self.run_in(self.root, "home", "--core", "o", "sonarr", "lemonfiber"),
            (0, "lemonfiber-plugins/sonarr\no/lemonfiber\n", ""),
        )

    def test_an_organisations_names_are_printed(self):
        self.assertEqual(self.run_in(self.root, "names", "--org", "lemonfiber-plugins"), (0, "sonarr\n", ""))

    def test_the_image_a_repository_builds_is_printed_or_nothing(self):
        self.assertEqual(
            self.run_in(self.root, "image", "LemonFiber-Plugins/Sonarr"), (0, "ghcr.io/lemonfiber-plugins/sonarr\n", "")
        )
        self.assertEqual(self.run_in(self.root, "image", "lemonfiber/spec"), (0, "\n", ""))


if __name__ == "__main__":
    unittest.main()
