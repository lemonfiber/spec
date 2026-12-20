#!/usr/bin/env python3
"""`nested_images.py` and `nested-image.yml`: each image a plugin's repository builds for
another service of its plugin, from its upstream's source or patching its upstream's image,
published from a commit changing it under the commit's tag and the upstream release's
beside it, and nothing else of the repository built — REPO-R112, REPO-R113, OPS-R90.

Run:  python3 scripts/test_nested_images.py
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import subprocess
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


UPSTREAM = "lscr.io/linuxserver/trackarr"
DIGEST = "sha256:" + "1" * 64
PATCHED = f"""ARG VERSION=1.6.1-ls20
FROM {UPSTREAM}:${{VERSION}}@{DIGEST}
COPY patch.py /tmp/patch.py
RUN python3 /tmp/patch.py
"""
FRONTED = f"""schema_version = 1
[plugin]
id = "trackarr"

[[service]]
id = "trackarr"
image = "{UPSTREAM}"

[[service]]
id = "trackarr-adapter"
image = "{NESTED}"
fronts = "trackarr"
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
                    "built_on": "",
                },
                {
                    "service": "trackarr-tracker",
                    "context": "images/trackarr-tracker",
                    "image": f"{NESTED}/trackarr-tracker",
                    "release": "v1.6.1",
                    "built_on": "",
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
        self.assertEqual(
            err, "::error::images/Trackarr_Web is named as no service may be (REPO-R112, REPO-R113)\n"
        )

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
                    "built_on": "",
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
        for own, manifest in (
            ("trackarr-adapter", MANIFEST),
            ("trackarr-adapter", FRONTED),
            ("trackarr", ""),
        ):
            with self.subTest(own=own, manifest=manifest):
                self.root = self.root / str(len(list(self.root.iterdir())))
                self.root.mkdir()
                self.plugin(manifest, **{own: "ARG VERSION=v1.6.1\n"})
                self.assertIn("the repository's own image", self.refused())

    def test_the_service_named_after_the_plugin_is_built_where_an_adapter_runs_the_own_image(self):
        self.plugin(FRONTED, trackarr=PATCHED)
        self.assertEqual(
            self.settled(),
            [
                {
                    "service": "trackarr",
                    "context": "images/trackarr",
                    "image": f"{NESTED}/trackarr",
                    "release": "1.6.1-ls20",
                    "built_on": f"{UPSTREAM}:1.6.1-ls20",
                }
            ],
        )

    def test_a_service_runs_the_upstream_image_it_patches_until_the_manifest_names_the_patched_one(self):
        for runs in (UPSTREAM, f"{NESTED}/trackarr"):
            with self.subTest(runs=runs):
                self.root = self.root / str(len(list(self.root.iterdir())))
                self.root.mkdir()
                self.plugin(FRONTED.replace(f'image = "{UPSTREAM}"', f'image = "{runs}"'), trackarr=PATCHED)
                self.assertEqual(self.settled()[0]["image"], f"{NESTED}/trackarr")

    def test_a_service_of_plugin_toml_running_no_image_is_refused(self):
        self.plugin(FRONTED.replace(f'image = "{UPSTREAM}"\n', ""), trackarr="ARG VERSION=v1.6.1\n")
        self.assertIn(f"builds {NESTED}/trackarr, and service trackarr runs None", self.refused())

    def test_a_service_running_an_image_other_than_the_one_patched_is_refused(self):
        self.plugin(FRONTED.replace(UPSTREAM, "docker.io/library/trackarr"), trackarr=PATCHED)
        self.assertIn(
            f"builds {NESTED}/trackarr, and service trackarr runs docker.io/library/trackarr", self.refused()
        )

    def test_a_patched_image_is_read_from_the_last_stage_whatever_its_flags(self):
        for text in (
            PATCHED.replace("${VERSION}", "$VERSION"),
            PATCHED.replace("FROM ", "FROM --platform=$TARGETPLATFORM "),
            f"ARG VERSION=1.6.1-ls20\nFROM python:3.13 AS patches\nFROM {UPSTREAM}:${{VERSION}}@{DIGEST} AS patched\n",
            PATCHED.replace(UPSTREAM, "registry.example:5000/trackarr/app").replace(
                'image = "lscr.io/linuxserver/trackarr"', 'image = "registry.example:5000/trackarr/app"'
            ),
        ):
            with self.subTest(text=text):
                self.root = self.root / str(len(list(self.root.iterdir())))
                self.root.mkdir()
                upstream = "registry.example:5000/trackarr/app" if "registry.example" in text else UPSTREAM
                self.plugin(FRONTED.replace(UPSTREAM, upstream), trackarr=text)
                self.assertEqual(self.settled()[0]["release"], "1.6.1-ls20")
                self.assertEqual(nested_images.patched(text, "1.6.1-ls20"), upstream)

    def test_a_dockerfile_whose_last_stage_is_not_the_release_patches_nothing(self):
        self.assertIsNone(
            nested_images.patched(
                f"ARG VERSION=v1\nFROM {UPSTREAM}:${{VERSION}}@{DIGEST}\nFROM alpine:3\n", "v1"
            )
        )
        self.assertIsNone(nested_images.patched("ARG VERSION=v1\n", "v1"))

    def test_a_patched_image_pinning_no_upstream_image_by_its_release_and_digest_is_refused(self):
        for text, said in (
            (PATCHED.replace(f"@{DIGEST}", ""), "which pins no image by its release and digest"),
            (PATCHED.replace(DIGEST, "sha256:" + "1" * 63), "which pins no image by its release and digest"),
            (
                PATCHED.replace("${VERSION}", "${VERSION}-alpine"),
                "which pins no image by its release and digest",
            ),
            (
                PATCHED.replace(UPSTREAM, f"{NESTED}/trackarr"),
                f"{NESTED}/trackarr, an image lemonfiber builds, not an upstream's",
            ),
            (
                PATCHED.replace(UPSTREAM, "ghcr.io/lemonfiber/caddy"),
                "ghcr.io/lemonfiber/caddy, an image lemonfiber builds, not an upstream's",
            ),
        ):
            with self.subTest(text=text):
                self.root = self.root / str(len(list(self.root.iterdir())))
                self.root.mkdir()
                self.plugin(FRONTED, trackarr=text)
                refused = self.refused()
                self.assertTrue(refused.startswith("images/trackarr/Dockerfile patches "), refused)
                self.assertIn(said, refused)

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

    def test_a_patched_base_moves_by_its_release_and_its_last_digest_alone(self):
        later = "sha256:" + "2" * 64
        moved = nested_images.rebased(PATCHED, "1.6.2-ls21", later)
        self.assertEqual(moved, PATCHED.replace("1.6.1-ls20", "1.6.2-ls21").replace(DIGEST, later))
        self.assertEqual(
            nested_images.base(moved, "1.6.2-ls21"), {"image": UPSTREAM, "tag": "1.6.2-ls21", "digest": later}
        )
        staged = f"ARG VERSION=1.6.1-ls20\nFROM {UPSTREAM}:${{VERSION}}@{DIGEST} AS a\nFROM {UPSTREAM}:${{VERSION}}@{DIGEST}\n"
        self.assertEqual(
            nested_images.rebased(staged, "1.6.2-ls21", later),
            staged.replace("1.6.1-ls20", "1.6.2-ls21")
            .replace(f"@{DIGEST}\n", f"@{later}\n")
            .replace(f"@{later} AS a", f"@{DIGEST} AS a"),
        )

    def test_a_base_that_cannot_be_moved_so_is_refused(self):
        for dockerfile, tag, digest, said in (
            ("ARG VERSION=v1\nFROM alpine:3\n", "v2", DIGEST, "patches no upstream image"),
            (PATCHED, "1.6.2/x", DIGEST, "cannot be moved to"),
            (PATCHED, "1.6.2-ls21", "sha256:12", "cannot be moved to"),
        ):
            with (
                self.subTest(dockerfile=dockerfile, tag=tag),
                self.assertRaisesRegex(nested_images.Refused, said),
            ):
                nested_images.rebased(dockerfile, tag, digest)

    def test_a_digest_written_anywhere_but_the_last_from_is_left_as_it_is(self):
        later = "sha256:" + "2" * 64
        noted = f"{PATCHED}LABEL was={DIGEST}\n"
        self.assertEqual(
            nested_images.rebased(noted, "1.6.2-ls21", later),
            f"{PATCHED.replace('1.6.1-ls20', '1.6.2-ls21').replace(DIGEST, later)}LABEL was={DIGEST}\n",
        )

    def test_a_repository_outside_the_plugins_organisation_builds_nothing(self):
        self.plugin()
        with self.assertRaises(nested_images.Refused):
            nested_images.settled(self.root, "lemonfiber/lemonfiber-decline", None)


BUILD = "Build on this platform, and push by digest where the run publishes"
SETTLE = "Each image under images/ the commit changes, a service of plugin.toml running it"


class Workflow(workflow_steps.Scratch):
    def test_only_main_of_a_plugins_repository_publishes(self):
        self.assertIn("github.repository_owner == 'lemonfiber-plugins'", JOBS["settle"]["if"])
        self.assertIn("github.ref == 'refs/heads/main'", JOBS["settle"]["if"])
        self.assertEqual(list(WORKFLOW[True]["workflow_call"]["secrets"]), ["RELEASE_APP_KEY"])
        for name in ("build", "publish"):
            self.assertIn("settle", JOBS[name]["needs"])
        self.assertEqual(JOBS["build"]["if"], "needs.settle.outputs.images != '[]'")
        self.assertEqual(
            JOBS["publish"]["if"],
            "needs.settle.outputs.images != '[]' && needs.settle.outputs.publish == 'yes'",
        )
        settle = workflow_steps.step(PATH, "settle", SETTLE)
        self.assertIn('publish=yes\n[ "$EVENT" != pull_request ] || publish=no', settle)

    def test_a_pull_request_builds_what_it_changes_and_publishes_nothing_holding_no_token(self):
        self.assertIn("github.event_name == 'pull_request'", JOBS["settle"]["if"])
        settle = workflow_steps.step(PATH, "settle", SETTLE)
        self.assertIn('git diff --name-only "$BASE" "$GITHUB_SHA" -- images', settle)
        built = next(one for one in JOBS["build"]["steps"] if one.get("name") == BUILD)
        self.assertEqual(
            built["env"]["GH_TOKEN"], "${{ needs.settle.outputs.publish == 'yes' && github.token || '' }}"
        )
        run = built["run"]
        unpublished = run[run.index('if [ "$PUBLISH" != yes ]') : run.index("docker login")]
        self.assertIn("--output type=cacheonly", unpublished)
        self.assertIn("exit 0", unpublished)
        uploaded = next(one for one in JOBS["build"]["steps"] if "upload-artifact" in one.get("uses", ""))
        self.assertEqual(uploaded["if"], "needs.settle.outputs.publish == 'yes'")

    def test_each_platform_is_built_on_a_runner_of_its_own_architecture(self):
        script = workflow_steps.embedded(PATH, "settle", SETTLE)
        self.assertIn('("linux/amd64", "ubuntu-24.04")', script)
        self.assertIn('("linux/arm64", "ubuntu-24.04-arm")', script)
        self.assertEqual(JOBS["build"]["runs-on"], "${{ matrix.runner }}")
        build = workflow_steps.step(PATH, "build", BUILD)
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

    def test_each_image_published_is_proposed_to_plugin_toml_through_manifest_pin(self):
        self.assertIs(WORKFLOW[True]["workflow_call"]["secrets"]["RELEASE_APP_KEY"]["required"], True)
        self.assertEqual(JOBS["published"]["needs"], ["settle", "publish"])
        self.assertEqual(
            JOBS["published"]["if"],
            "needs.settle.outputs.images != '[]' && needs.settle.outputs.publish == 'yes'",
        )
        pin = JOBS["pin"]
        self.assertEqual(pin["uses"], "./.github/workflows/manifest-pin.yml")
        self.assertEqual(
            pin["with"],
            {
                "image": "${{ matrix.image }}",
                "tag": "${{ matrix.tag }}",
                "digest": "${{ matrix.digest }}",
                "pin": "nested",
                "service": "${{ matrix.service }}",
                "built_on": "${{ matrix.built_on }}",
            },
        )
        self.assertEqual(pin["secrets"], {"RELEASE_APP_KEY": "${{ secrets.RELEASE_APP_KEY }}"})
        for job in ("settle", "build", "publish", "published"):
            self.assertNotIn("secrets.", json.dumps(JOBS[job]))

    def test_a_pin_names_only_what_this_run_published(self):
        script = workflow_steps.embedded(PATH, "published", "One pin for each image published")
        built_on = f"{UPSTREAM}:v1.6.1"
        images = [
            {"service": "trackarr-app", "image": f"{NESTED}/trackarr-app", "release": "v1.6.1", "built_on": built_on}
        ]
        handed = {
            "service": "trackarr-app",
            "image": f"{NESTED}/trackarr-app",
            "tag": "v1.6.1-0123456789ab",
            "digest": DIGEST,
        }
        for given, pinned in (
            (handed, True),
            ({**handed, "tag": "v9-0123456789ab"}, False),
            ({**handed, "image": f"{NESTED}/x"}, False),
            ({**handed, "digest": "sha256:1"}, False),
        ):
            with self.subTest(given=given):
                (self.root / "published").mkdir(exist_ok=True)
                (self.root / "published" / "trackarr-app.json").write_text(json.dumps(given))
                output = self.root / "output"
                output.write_text("")
                env = {
                    "PATH": os.environ["PATH"],
                    "GITHUB_OUTPUT": str(output),
                    "IMAGES": json.dumps(images),
                    "COMMIT": "0123456789ab",
                }
                done = subprocess.run(
                    ["python3", "-I", "-c", script], cwd=self.root, env=env, capture_output=True, text=True
                )
                self.assertEqual(done.returncode == 0, pinned, done.stderr)
                if pinned:
                    pinned_with = {**handed, "built_on": built_on}
                    self.assertEqual(output.read_text(), f"pins={json.dumps([pinned_with])}\n")

    def test_every_action_is_pinned_by_commit(self):
        for job in JOBS.values():
            for step in job.get("steps", []):
                uses = step.get("uses")
                if uses:
                    self.assertRegex(uses, r"@[0-9a-f]{40}$")


if __name__ == "__main__":
    import unittest

    unittest.main()
