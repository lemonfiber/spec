#!/usr/bin/env python3
"""Coverage tests for what a version cuts: the repositories it tags and searches,
and the images and plugins it publishes — manifest_repos.

They share the workspace and the in-process runner of `test_release_train.py`,
and live apart from `test_release_images.py`, which holds the pins a version
records, so each suite stays within the size cap.
Run:  python3 scripts/test_manifest_repos.py
"""

from __future__ import annotations

import pathlib
import sys
import tomllib
import unittest
from types import MappingProxyType

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import manifest_repos  # noqa: E402
from orgs import PLUGINS_ORG as PLUGINS  # noqa: E402
from test_release_train import Workspace, run_main  # noqa: E402


class ManifestReposTests(Workspace):
    """What a version cuts and where its goals were satisfied — OPS-R58."""

    def toml(self, name, body):
        pathlib.Path(f"70-operations/versions/{name}.toml").write_text(body, encoding="utf-8")

    def test_a_manifest_that_says_nothing_is_searched_where_it_cuts(self):
        """Every manifest written before this existed says nothing, and searching
        none of them would report every goal unmet for a reason that is not true."""
        data = {"repos": ["lf", "ms"]}
        self.assertEqual(manifest_repos.searched(data), ["lf", "ms"])
        self.assertEqual(manifest_repos.cut(data), ["lf", "ms"])

    def test_where_it_says_the_two_lists_are_different_answers(self):
        data = {"repos": ["lf"], "satisfied_in": ["lf", "web"]}
        self.assertEqual(manifest_repos.cut(data), ["lf"], "naming it does not tag it")
        self.assertEqual(manifest_repos.searched(data), ["lf", "web"])

    def test_an_empty_list_is_not_an_instruction_to_search_nowhere(self):
        data = {"repos": ["lf"], "satisfied_in": []}
        self.assertEqual(manifest_repos.searched(data), ["lf"])

    def test_a_version_locking_goals_is_judged(self):
        self.assertIsNone(manifest_repos.unjudgeable({"goals": ["B1-R4"]}, "0.2.0.toml"))

    def test_a_version_locking_nothing_is_refused_unless_it_is_a_stable_release(self):
        """An empty goal list is a manifest somebody has not finished, and a gate
        reading it would pass over nothing; only `stable = true` says otherwise."""
        for data in ({"goals": []}, {}, {"goals": [], "stable": "yes"}, {"goals": [], "stable": False}):
            with self.subTest(data=data):
                said = manifest_repos.unjudgeable(data, "0.2.0.toml")
                self.assertEqual(
                    said, "0.2.0.toml locks no goals and is not marked `stable = true` (OPS-R30)"
                )
        self.assertIsNone(manifest_repos.unjudgeable({"goals": [], "stable": True}, "1.0.0.toml"))
        self.assertIsNone(manifest_repos.unjudgeable({"stable": True}, "1.0.0.toml"))

    def test_a_stable_release_locking_a_goal_is_refused(self):
        said = manifest_repos.unjudgeable({"goals": ["B3-R1", "L1-R10"], "stable": True}, "1.0.0.toml")
        self.assertEqual(
            said,
            "1.0.0.toml is a stable release and locks B3-R1, L1-R10; a stable release locks no goal (OPS-R30)",
        )

    def test_main_prints_each_list_one_per_line(self):
        self.toml("0.2.0", 'version = "0.2.0"\nrepos = ["lf"]\nsatisfied_in = ["lf", "web"]\n')
        code, out = run_main(manifest_repos, ["--version", "0.2.0", "--for", "cut"])
        self.assertEqual((code, out), (0, "lf\n"))
        code, out = run_main(manifest_repos, ["--version", "0.2.0", "--for", "searched"])
        self.assertEqual((code, out), (0, "lf\nweb\n"))

    def test_main_refuses_what_it_cannot_answer(self):
        self.assertEqual(run_main(manifest_repos, ["--version", "9.9.9", "--for", "cut"])[0], 1)
        with self.assertRaises(SystemExit):
            manifest_repos.manifest_for("not-semver")
        # A version that cuts nothing is a manifest somebody has not finished,
        # said here rather than left for a `while read` over an empty file.
        self.toml("0.3.0", 'version = "0.3.0"\nrepos = []\n')
        self.assertEqual(run_main(manifest_repos, ["--version", "0.3.0", "--for", "cut"])[0], 1)


class ImageReposTests(Workspace):
    """Which streams a version tags before the core, read from the registry — OPS-R86."""

    def setUp(self):
        super().setUp()
        self.registry = {
            "repo": [
                {"name": "lf"},
                {"name": "lemonfiber-decline", "service": "decline"},
                {"name": "lemonfiber-request-gate", "service": "request-gate"},
            ]
        }

    def write_registry(self, body):
        pathlib.Path("30-repos").mkdir(exist_ok=True)
        pathlib.Path("30-repos/repos.toml").write_text(body, encoding="utf-8")

    def test_a_repository_the_registry_gives_a_service_is_tagged_first(self):
        data = {"repos": ["lf", "lemonfiber-decline", "ms"]}
        self.assertEqual(
            manifest_repos.images(data, self.registry),
            [("lemonfiber-decline", "decline", "ghcr.io/lemonfiber/decline")],
        )
        self.assertEqual(manifest_repos.others(data, self.registry), ["lf", "ms"])

    def test_a_service_the_version_does_not_cut_is_not_tagged(self):
        data = {"repos": ["lf"]}
        self.assertEqual(manifest_repos.images(data, self.registry), [])
        self.assertEqual(manifest_repos.others(data, self.registry), ["lf"])

    def test_a_repository_named_against_its_service_is_refused(self):
        """Skipped, it would be cut with the core in one step."""
        with self.assertRaises(SystemExit) as caught:
            manifest_repos.image_repos({"repo": [{"name": "decline-service", "service": "decline"}]})
        self.assertIn("names it lemonfiber-decline", str(caught.exception))

    def test_a_service_that_is_not_a_service_id_is_refused(self):
        """It becomes part of a reference handed to docker."""
        for service in ("Decline", "--output=x", "a--b", "", "decline/x"):
            with self.assertRaises(SystemExit) as caught:
                manifest_repos.image_repos({"repo": [{"name": f"lemonfiber-{service}", "service": service}]})
            self.assertIn("is not a service id", str(caught.exception))

    PLUGIN = MappingProxyType({"name": "caddy", "org": "lemonfiber-plugins", "plugin": "caddy", "image": True})

    def test_a_repository_building_a_plugins_upstream_maps_to_that_plugin(self):
        registry = {"repo": [dict(self.PLUGIN), {"name": "lemonfiber-caddy", "pinned_in": "caddy"}]}
        self.assertEqual(manifest_repos.pinned_repos(registry), {"lemonfiber-caddy": "caddy"})
        self.assertEqual(manifest_repos.train_plugins(registry), {"caddy": "caddy"})

    def test_a_pin_in_no_plugin_named_against_it_or_beside_a_cut_field_is_refused(self):
        for entry, said in (
            ({"name": "lemonfiber-caddy", "pinned_in": "door"}, "is no first-party plugin's"),
            ({"name": "caddy-image", "pinned_in": "caddy"}, "is named lemonfiber-caddy"),
            ({"name": "lemonfiber-caddy", "pinned_in": "caddy", "service": "caddy"}, "beside"),
        ):
            with self.subTest(entry=entry), self.assertRaises(SystemExit) as caught:
                manifest_repos.pinned_repos({"repo": [dict(self.PLUGIN), entry]})
            self.assertIn(said, str(caught.exception))

    def test_a_version_cutting_a_repository_the_train_never_cuts_is_refused(self):
        self.write_registry(
            '[[repo]]\nname = "lf"\n\n'
            '[[repo]]\nname = "caddy"\norg = "lemonfiber-plugins"\nplugin = "caddy"\nimage = true\n\n'
            '[[repo]]\nname = "lemonfiber-caddy"\npinned_in = "caddy"\n'
        )
        pathlib.Path("70-operations/versions/0.2.0.toml").write_text(
            'version = "0.2.0"\nrepos = ["lf", "caddy", "lemonfiber-caddy"]\n', encoding="utf-8"
        )
        code, _ = run_main(manifest_repos, ["--version", "0.2.0", "--for", "plugins"])
        self.assertEqual(code, 1)

    def test_main_prints_both_halves_of_the_cut(self):
        self.write_registry(
            '[[repo]]\nname = "lf"\n\n[[repo]]\nname = "lemonfiber-decline"\nservice = "decline"\n'
        )
        pathlib.Path("70-operations/versions/0.2.0.toml").write_text(
            'version = "0.2.0"\nrepos = ["lf", "lemonfiber-decline"]\n', encoding="utf-8"
        )
        code, out = run_main(manifest_repos, ["--version", "0.2.0", "--for", "images"])
        self.assertEqual((code, out), (0, "lemonfiber-decline\tdecline\tghcr.io/lemonfiber/decline\n"))
        code, out = run_main(manifest_repos, ["--version", "0.2.0", "--for", "others"])
        self.assertEqual((code, out), (0, "lf\n"))

    def test_an_empty_half_is_an_answer_not_a_refusal(self):
        """Most versions build no image, and the workflow reads an empty list as one step."""
        self.write_registry('[[repo]]\nname = "lf"\n')
        pathlib.Path("70-operations/versions/0.2.0.toml").write_text(
            'version = "0.2.0"\nrepos = ["lf"]\n', encoding="utf-8"
        )
        self.assertEqual(run_main(manifest_repos, ["--version", "0.2.0", "--for", "images"]), (0, ""))

    def test_the_registry_this_repository_holds_reads_cleanly(self):
        """Every `service` the real registry gives is one the train can act on."""
        registry = tomllib.loads((HERE.parent / "30-repos/repos.toml").read_text(encoding="utf-8"))
        built = manifest_repos.image_repos(registry)
        self.assertEqual(
            built,
            {
                "lemonfiber-decline": "decline",
                "lemonfiber-egress": "egress",
                "lemonfiber-fence": "fence",
                "lemonfiber-request-gate": "request-gate",
            },
        )


class PluginReposTests(Workspace):
    """Which first-party plugins a version tags before the core — OPS-R86."""

    def setUp(self):
        super().setUp()
        self.registry = {
            "repo": [
                {"name": "lemonfiber"},
                {"name": "lemonfiber-decline", "service": "decline"},
                {"name": "jellyfin", "org": "lemonfiber-plugins", "plugin": "jellyfin", "image": True},
            ]
        }

    def test_a_repository_the_registry_gives_a_plugin_is_tagged_first(self):
        data = {"repos": ["lemonfiber", "jellyfin", "lemonfiber-decline"]}
        self.assertEqual(
            manifest_repos.plugins(data, self.registry),
            [("jellyfin", "jellyfin"), ("lemonfiber-decline", "decline")],
        )
        self.assertEqual(manifest_repos.first(data, self.registry), ["jellyfin", "lemonfiber-decline"])
        self.assertEqual(manifest_repos.others(data, self.registry), ["lemonfiber"])

    def test_each_way_a_plugin_entry_can_be_wrong_is_refused(self):
        for entry, said in (
            ({"name": "lemonfiber-jellyfin", "org": PLUGINS, "plugin": "jellyfin"}, "so it is named jellyfin"),
            ({"name": "jellyfin", "plugin": "jellyfin"}, "so it is in org = 'lemonfiber-plugins'"),
            ({"name": "jellyfin", "org": "lemonfiber", "plugin": "jellyfin"}, "so it is in org"),
            ({"name": "Jelly", "org": PLUGINS, "plugin": "Jelly"}, "is not a plugin id"),
            ({"name": "-x", "org": PLUGINS, "plugin": "-x"}, "is not a plugin id"),
            ({"name": "x", "org": PLUGINS, "plugin": "x", "service": "x"}, "carries both"),
            ({"name": "x", "org": PLUGINS, "plugin": "x"}, "does not say `image = true`"),
            ({"name": "x", "org": PLUGINS, "plugin": "x", "image": "yes"}, "does not say"),
        ):
            with self.subTest(entry), self.assertRaises(SystemExit) as caught:
                manifest_repos.plugin_repos({"repo": [entry]})
            self.assertIn(said, str(caught.exception))

    def test_a_plugin_that_builds_no_image_is_never_tagged_nor_owed(self):
        """Pinned by revision and tree digest, it is no stream the train cuts (REPO-R97)."""
        registry = {
            "repo": [*self.registry["repo"], {"name": "sonarr", "org": PLUGINS, "plugin": "sonarr", "image": False}]
        }
        data = {"status": "planned", "repos": ["lemonfiber", "jellyfin", "lemonfiber-decline"]}
        self.assertEqual(manifest_repos.unlisted_plugins(data, registry), [])
        self.assertEqual(manifest_repos.plugins({"repos": ["sonarr", "lemonfiber"]}, registry), [])
        self.assertIn("sonarr", manifest_repos.plugin_repos(registry))

    def test_a_version_cutting_the_core_without_a_plugin_is_refused(self):
        """The image repositories are first-party plugins that build an image, and owed too."""
        self.assertEqual(
            manifest_repos.unlisted_plugins({"status": "planned", "repos": ["lemonfiber"]}, self.registry),
            ["lemonfiber-decline", "jellyfin"],
        )
        self.assertEqual(
            manifest_repos.unlisted_plugins(
                {"status": "planned", "repos": ["lemonfiber", "jellyfin"]}, self.registry
            ),
            ["lemonfiber-decline"],
        )

    def test_a_version_not_cutting_the_core_or_already_released_is_not(self):
        for data in (
            {"status": "planned", "repos": ["lemonfiber-decline"]},
            {"status": "released", "repos": ["lemonfiber"]},
            {"status": "yanked", "repos": ["lemonfiber"]},
            {"status": "staged", "repos": ["lemonfiber", "jellyfin", "lemonfiber-decline"]},
        ):
            with self.subTest(data):
                self.assertEqual(manifest_repos.unlisted_plugins(data, self.registry), [])

    def test_every_repository_a_version_ships_is_read_or_has_a_reason(self):
        """A plugin, an image a service runs, one a plugin pins and a kit are each owed."""
        registry = {
            "repo": [
                *self.registry["repo"],
                {"name": "lemonfiber-jellyfin", "pinned_in": "jellyfin"},
                {"name": "adapter-kit-music"},
                {"name": "brand"},
            ]
        }
        owed = ["lemonfiber-decline", "jellyfin", "lemonfiber-jellyfin", "adapter-kit-music"]
        data = {"status": "planned", "repos": ["lemonfiber"], "satisfied_in": ["lemonfiber"]}
        self.assertEqual(manifest_repos.unread(data, registry), owed)
        data["satisfied_in"] += owed[:2]
        self.assertEqual(manifest_repos.unread(data, registry), owed[2:])
        data["not_read"] = {owed[2]: "jellyfin's own run starts it", owed[3]: " "}
        self.assertEqual(manifest_repos.unread(data, registry), owed[3:])

    def test_a_version_not_cutting_the_core_or_already_released_owes_no_reading(self):
        for data in (
            {"status": "planned", "repos": ["lemonfiber-decline"]},
            {"status": "released", "repos": ["lemonfiber"]},
        ):
            with self.subTest(data):
                self.assertEqual(manifest_repos.unread(data, self.registry), [])

    def write(self, repos):
        pathlib.Path("30-repos").mkdir(exist_ok=True)
        pathlib.Path("30-repos/repos.toml").write_text(
            '[[repo]]\nname = "lemonfiber"\n\n[[repo]]\nname = "jellyfin"\norg = "lemonfiber-plugins"\nplugin = "jellyfin"\nimage = true\n',
            encoding="utf-8",
        )
        pathlib.Path("70-operations/versions/0.2.0.toml").write_text(
            f'version = "0.2.0"\nstatus = "planned"\nrepos = {repos}\n', encoding="utf-8"
        )

    def test_main_prints_the_plugins_a_version_cuts(self):
        self.write('["lemonfiber", "jellyfin"]')
        code, out = run_main(manifest_repos, ["--version", "0.2.0", "--for", "plugins"])
        self.assertEqual((code, out), (0, "jellyfin\tjellyfin\n"))
        self.assertEqual(
            run_main(manifest_repos, ["--version", "0.2.0", "--for", "others"]), (0, "lemonfiber\n")
        )

    def test_main_refuses_a_version_cutting_the_core_without_a_plugin(self):
        self.write('["lemonfiber"]')
        for asked in ("images", "plugins", "others"):
            with self.subTest(asked):
                self.assertEqual(run_main(manifest_repos, ["--version", "0.2.0", "--for", asked])[0], 1)

    def test_the_registry_this_repository_holds_names_its_plugins(self):
        registry = tomllib.loads((HERE.parent / "30-repos/repos.toml").read_text(encoding="utf-8"))
        published = manifest_repos.plugin_repos(registry)
        self.assertEqual(list(published), [entry["name"] for entry in registry["repo"] if "plugin" in entry])
        self.assertTrue(all(name == plugin for name, plugin in published.items()))
        self.assertTrue(
            all(entry.get("org") == PLUGINS for entry in registry["repo"] if "plugin" in entry), published
        )
        built = [
            "jellyfin",
            "caddy",
            "prowlarr",
            "sabnzbd",
            "qbittorrent",
            "sonarr",
            "radarr",
            "lidarr",
            "bazarr",
            "seerr",
            "nzbhydra2",
            "bindery",
            "audiobookshelf",
            "emby",
            "medusa",
            "plex",
            "transmission",
            "nzbget",
            "byparr",
            "dashy",
            "traefik",
            "flaresolverr",
            "gluetun",
            "recyclarr",
            "unpackerr",
            "calibre-web-automated",
            "navidrome",
            "homepage",
            "configarr",
            "uptime-kuma",
            "cross-seed",
            "autobrr",
            "grafana",
            "perses",
            "gatus",
            "ombi",
            "jackett",
            "trackarr",
            "lazylibrarian",
            "droppedneedle",
            "sublarr",
            "wireguard",
        ]
        self.assertEqual(
            manifest_repos.train_plugins(registry),
            {
                "lemonfiber-decline": "decline",
                "lemonfiber-egress": "egress",
                "lemonfiber-fence": "fence",
                "lemonfiber-request-gate": "request-gate",
                **{plugin: plugin for plugin in built},
            },
        )

    def test_every_manifest_not_yet_released_cuts_each_plugin_with_the_core(self):
        registry = tomllib.loads((HERE.parent / "30-repos/repos.toml").read_text(encoding="utf-8"))
        for path in sorted((HERE.parent / "70-operations/versions").glob("[0-9]*.toml")):
            with self.subTest(path.name):
                data = tomllib.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(manifest_repos.unlisted_plugins(data, registry), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
