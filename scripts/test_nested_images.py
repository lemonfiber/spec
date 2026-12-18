#!/usr/bin/env python3
"""`nested_images.py` and `nested-image.yml`: each image a plugin's repository builds for
another service of its plugin, published from a commit changing it under the commit's
tag and the upstream release's beside it, and nothing else of the repository built —
REPO-R112, OPS-R90.

Run:  python3 scripts/test_nested_images.py
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
from unittest import mock

import nested_images
import workflow_steps
import yaml

TOOLING = pathlib.Path(__file__).resolve().parent.parent
PATH = TOOLING / ".github/workflows/nested-image.yml"
WORKFLOW = yaml.safe_load(PATH.read_text(encoding="utf-8"))
JOBS = WORKFLOW["jobs"]
REPOSITORY = "lemonfiber-plugins/trackarr"
NESTED = "ghcr.io/lemonfiber-plugins/trackarr"
MANIFEST = f"""schema_version = 1
[plugin]
id = "trackarr"

[[service]]
id = "trackarr-adapter"
image = "{NESTED}"

[[service]]
id = "trackarr-app"
image = "{NESTED}/trackarr-app"

[[service]]
id = "trackarr-tracker"
image = "{NESTED}/trackarr-tracker"

[[service]]
id = "trackarr-redis"
image = "docker.io/library/redis"
"""


class Settled(workflow_steps.Scratch):
    def plugin(self, manifest: str = MANIFEST, **dockerfiles: str) -> None:
        (self.root / "plugin.toml").write_text(manifest, encoding="utf-8")
        for service, text in dockerfiles.items():
            at = self.root / "images" / service
            at.mkdir(parents=True)
            (at / "Dockerfile").write_text(text, encoding="utf-8")

    def settled(self, changed: list[str] | None = None) -> list[dict[str, str]]:
        return nested_images.settled(self.root, REPOSITORY, changed)

    def refused(self, changed: list[str] | None = None) -> str:
        with self.assertRaises(nested_images.Refused) as raised:
            self.settled(changed)
        return str(raised.exception)

    def test_each_image_is_named_under_the_repository_image_with_the_release_it_builds(self):
        self.plugin(
            **{
                "trackarr-app": "FROM node:22\nARG VERSION=v1.6.1\n",
                "trackarr-tracker": "ARG VERSION=v1.6.1\nFROM golang:1.24\n",
            }
        )
        self.assertEqual(
            self.settled(),
            [
                {
                    "service": "trackarr-app",
                    "context": "images/trackarr-app",
                    "image": f"{NESTED}/trackarr-app",
                    "release": "v1.6.1",
                },
                {
                    "service": "trackarr-tracker",
                    "context": "images/trackarr-tracker",
                    "image": f"{NESTED}/trackarr-tracker",
                    "release": "v1.6.1",
                },
            ],
        )

    def test_a_push_publishes_only_the_images_whose_directory_it_changes(self):
        self.plugin(
            **{
                "trackarr-app": "ARG VERSION=v1.6.1\n",
                "trackarr-tracker": "ARG VERSION=v1.6.1\n",
            }
        )
        self.assertEqual(
            [one["service"] for one in self.settled(["images/trackarr-tracker/Dockerfile"])],
            ["trackarr-tracker"],
        )
        self.assertEqual(self.settled(["images/trackarr-tracker-old/Dockerfile"]), [])
        self.assertEqual(self.settled([]), [])

    def settle(self, *changed: str, said: str = "images/trackarr-app/Dockerfile\n") -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.chdir(self.root),
            mock.patch.object(nested_images.sys, "stdin", io.StringIO(said)),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = nested_images.main(["settle", "--repository", REPOSITORY, *changed])
        return code, out.getvalue(), err.getvalue()

    def test_settle_reads_the_changed_paths_from_standard_input(self):
        self.plugin(
            **{
                "trackarr-app": "ARG VERSION=v1.6.1\n",
                "trackarr-tracker": "ARG VERSION=v1.6.1\n",
            }
        )
        for changed, expected in (
            ((), ["trackarr-app", "trackarr-tracker"]),
            (("--changed",), ["trackarr-app"]),
        ):
            with self.subTest(changed=changed):
                code, out, _ = self.settle(*changed)
                self.assertEqual((code, [one["service"] for one in json.loads(out)]), (0, expected))

    def test_settle_refusing_says_why_as_an_error(self):
        self.plugin(**{"Trackarr_Web": "ARG VERSION=v1.6.1\n"})
        code, out, err = self.settle()
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "::error::images/Trackarr_Web is named as no service may be (REPO-R112)\n")

    def test_a_file_under_images_is_refused(self):
        self.plugin()
        (self.root / "images").mkdir()
        (self.root / "images" / "trackarr-app").write_text("", encoding="utf-8")
        self.assertIn("images/trackarr-app is not a directory", self.refused())

    def test_a_directory_holding_no_dockerfile_is_refused(self):
        self.plugin()
        (self.root / "images" / "trackarr-app").mkdir(parents=True)
        self.assertIn("images/trackarr-app holds no Dockerfile", self.refused())

    def test_an_image_is_built_before_plugin_toml_names_its_service(self):
        self.plugin(**{"trackarr-web": "ARG VERSION=v1.6.1\n"})
        self.assertEqual(
            self.settled(),
            [
                {
                    "service": "trackarr-web",
                    "context": "images/trackarr-web",
                    "image": f"{NESTED}/trackarr-web",
                    "release": "v1.6.1",
                }
            ],
        )

    def test_a_directory_named_as_no_service_may_be_is_refused(self):
        base = self.root
        for at, name in enumerate(("Trackarr_Web", "-trackarr", "trackarr web")):
            with self.subTest(name=name):
                self.root = base / str(at)
                self.root.mkdir()
                self.plugin(**{name: "ARG VERSION=v1.6.1\n"})
                self.assertIn(f"images/{name} is named as no service may be", self.refused())

    def test_the_image_named_after_the_repository_is_never_built_here(self):
        for own in ("trackarr", "trackarr-adapter"):
            with self.subTest(own=own):
                self.root = self.root / own
                self.root.mkdir()
                self.plugin(**{own: "ARG VERSION=v1.6.1\n"})
                self.assertIn("the repository's own image", self.refused())

    def test_a_service_running_another_image_is_refused(self):
        self.plugin(**{"trackarr-redis": "ARG VERSION=7.4.1\n"})
        self.assertIn(
            f"builds {NESTED}/trackarr-redis, and service trackarr-redis runs docker.io/library/redis",
            self.refused(),
        )

    def test_a_dockerfile_naming_no_release_that_is_a_tag_is_refused(self):
        for text, said in (
            ("FROM node:22\n", "names 0 upstream releases"),
            ("ARG VERSION=v1\nARG VERSION=v2\n", "names 2 upstream releases"),
            ("ARG VERSION=v1.6.1/beta\n", "which with the commit beside it is no tag"),
            ("ARG VERSION=-v1\n", "which with the commit beside it is no tag"),
            (f"ARG VERSION={'1' * 116}\n", "which with the commit beside it is no tag"),
        ):
            with self.subTest(text=text):
                self.root = self.root / str(len(list(self.root.iterdir())))
                self.root.mkdir()
                self.plugin(**{"trackarr-app": text})
                self.assertIn(said, self.refused())

    def test_a_release_as_long_as_a_tag_with_the_commit_beside_it_is_kept(self):
        self.plugin(**{"trackarr-app": f"ARG VERSION={'1' * 115}\n"})
        self.assertEqual(len(self.settled()[0]["release"]) + 1 + nested_images.COMMIT, 128)

    def test_a_repository_outside_the_plugins_organisation_builds_nothing(self):
        self.plugin()
        with self.assertRaises(nested_images.Refused):
            nested_images.settled(self.root, "lemonfiber/lemonfiber-decline", None)


class Workflow(workflow_steps.Scratch):
    def test_only_main_of_a_plugins_repository_publishes(self):
        self.assertIn("github.repository_owner == 'lemonfiber-plugins'", JOBS["settle"]["if"])
        self.assertIn("github.ref == 'refs/heads/main'", JOBS["settle"]["if"])
        self.assertNotIn("secrets", WORKFLOW[True]["workflow_call"] or {})
        for name in ("build", "publish"):
            self.assertIn("settle", JOBS[name]["needs"])
            self.assertEqual(JOBS[name]["if"], "needs.settle.outputs.images != '[]'")

    def test_each_platform_is_built_on_a_runner_of_its_own_architecture(self):
        script = workflow_steps.embedded(
            PATH, "settle", "Each image under images/ the commit changes, a service of plugin.toml running it"
        )
        self.assertIn('("linux/amd64", "ubuntu-24.04")', script)
        self.assertIn('("linux/arm64", "ubuntu-24.04-arm")', script)
        self.assertEqual(JOBS["build"]["runs-on"], "${{ matrix.runner }}")
        build = workflow_steps.step(PATH, "build", "Build on this platform and push by digest")
        for kept in ("--provenance mode=max", '--attest "type=sbom', "push-by-digest=true"):
            self.assertIn(kept, build)

    def test_one_index_is_published_under_the_commits_tag_and_the_releases_never_moved(self):
        run = next(one for one in JOBS["publish"]["steps"] if one.get("id") == "index")["run"]
        self.assertIn('--tag "main-$COMMIT" --tag "$RELEASE-$COMMIT"', run)
        self.assertIn("published_index.py", run)
        self.assertNotIn('--tag "$RELEASE"', run)

    def test_each_image_joins_only_its_own_platform_digests(self):
        uploaded = next(one for one in JOBS["build"]["steps"] if "upload-artifact" in one.get("uses", ""))
        downloaded = next(
            one for one in JOBS["publish"]["steps"] if "download-artifact" in one.get("uses", "")
        )
        self.assertEqual(uploaded["with"]["name"], "digest.${{ matrix.service }}.${{ matrix.arch }}")
        self.assertEqual(downloaded["with"]["pattern"], "digest.${{ matrix.service }}.*")
        self.assertIsNone(nested_images.orgs.NAME.match("trackarr.app"))

    def test_every_platform_is_attested_for_provenance_and_its_sbom(self):
        named = [one.get("name", "") for one in JOBS["publish"]["steps"]]
        for arch in ("amd64", "arm64"):
            self.assertIn(f"Attest the linux/{arch} image's build provenance", named)
            self.assertIn(f"Attest the linux/{arch} image's SBOM", named)
        self.assertIn("Attest the index's build provenance", named)

    def test_every_action_is_pinned_by_commit(self):
        for job in JOBS.values():
            for step in job.get("steps", []):
                uses = step.get("uses")
                if uses:
                    self.assertRegex(uses, r"@[0-9a-f]{40}$")


if __name__ == "__main__":
    import unittest

    unittest.main()
