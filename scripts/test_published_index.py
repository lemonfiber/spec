#!/usr/bin/env python3
"""`published_index.py` and the publish step of every workflow joining platform images
under one index: a tag created once and never moved, an index found under a tag attested
only where this run built it and taken only where it is proved built by this workflow
from this commit — OPS-R90.

Run:  python3 scripts/test_published_index.py
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import subprocess
import unittest
from unittest import mock

import imagetools
import published_index
import workflow_steps
import yaml
from published_index import Held, Refused, published

TOOLING = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS = TOOLING / ".github/workflows"
PUBLISHING = ("adapter-release.yml", "first-party-image.yml", "rust-service-release.yml", "nested-image.yml")

AMD, ARM = "sha256:" + "1" * 64, "sha256:" + "2" * 64
AMD_PROOF, ARM_PROOF = "sha256:" + "3" * 64, "sha256:" + "4" * 64


def index_of(*images: tuple[str, str, str]) -> dict:
    """An index listing each `(digest, architecture, attestation)` and its attestation."""
    listed = []
    for digest, architecture, attestation in images:
        listed.append(
            {
                "mediaType": "application/vnd.oci.image.manifest.v1+json",
                "digest": digest,
                "size": 2747,
                "platform": {"architecture": architecture, "os": "linux"},
            }
        )
        listed.append(
            {
                "mediaType": "application/vnd.oci.image.manifest.v1+json",
                "digest": attestation,
                "size": 1111,
                "annotations": {
                    "vnd.docker.reference.digest": digest,
                    "vnd.docker.reference.type": "attestation-manifest",
                },
                "platform": {"architecture": "unknown", "os": "unknown"},
            }
        )
    return {"schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json", "manifests": listed}


BUILT = index_of((ARM, "arm64", ARM_PROOF), (AMD, "amd64", AMD_PROOF))
OURS = published_index.held_from("sha256:" + "f" * 64, BUILT)
SWAPPED = published_index.held_from(
    "sha256:" + "d" * 64, index_of((ARM, "amd64", ARM_PROOF), (AMD, "arm64", AMD_PROOF))
)
EARLIER = published_index.held_from(
    "sha256:" + "e" * 64,
    index_of(
        ("sha256:" + "5" * 64, "arm64", "sha256:" + "7" * 64),
        ("sha256:" + "6" * 64, "amd64", "sha256:" + "8" * 64),
    ),
)
SOURCES = [
    "ghcr.io/lemonfiber-plugins/trackarr@sha256:" + "a" * 64,
    "ghcr.io/lemonfiber-plugins/trackarr@sha256:" + "b" * 64,
]


class Registry:
    """A registry holding `held` under each tag, this run having built `OURS`, where each
    image `proved` names verifies."""

    def __init__(self, held: dict[str, Held | None], proved: frozenset[str] = frozenset()) -> None:
        self.at = dict(held)
        self.proved = proved
        self.created: list[list[str]] = []
        self.tagged: list[tuple[str, str]] = []
        self.verifying: list[str] = []
        self.unanswering = False

    def held(self, tag: str) -> Held | None:
        if self.unanswering:
            raise imagetools.Unanswered(f"{tag} could not be checked")
        return self.at.get(tag)

    def built(self, sources: list[str]) -> dict:
        return BUILT

    def create(self, tags: list[str], sources: list[str]) -> None:
        self.created.append(tags)
        for tag in tags:
            self.at[tag] = OURS

    def tag(self, tag: str, digest: str) -> None:
        self.tagged.append((tag, digest))
        self.at[tag] = next(one for one in self.at.values() if one is not None and one.digest == digest)

    def verified(self, digest: str) -> str | None:
        self.verifying.append(digest)
        return None if digest in self.proved else "no attestation by this workflow from this commit"


class Decided(unittest.TestCase):
    def test_no_tag_published_makes_the_index_from_this_run_and_attests_it(self):
        registry = Registry({})
        taken = published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertEqual(registry.created, [["main-0123456789ab", "v1.6.1-0123456789ab"]])
        self.assertEqual((taken.held, taken.attest), (OURS, True))
        self.assertEqual(registry.verifying, [])

    def test_an_index_holding_this_runs_images_is_attested_where_the_publish_job_runs_again(self):
        registry = Registry({"main-0123456789ab": OURS})
        taken = published(registry, ["main-0123456789ab"], SOURCES)
        self.assertEqual((taken.held, taken.attest), (OURS, True))
        self.assertEqual((registry.created, registry.verifying), ([], []))

    def test_an_earlier_build_proved_by_this_workflow_is_taken_and_not_attested_again(self):
        proved = frozenset({EARLIER.digest, *EARLIER.platforms.values()})
        registry = Registry({"main-0123456789ab": EARLIER}, proved)
        taken = published(registry, ["main-0123456789ab"], SOURCES)
        self.assertEqual((taken.held, taken.attest), (EARLIER, False))
        self.assertEqual(sorted(registry.verifying), sorted(proved))
        self.assertEqual(registry.created, [])

    def test_a_planted_image_is_neither_attested_nor_taken_and_the_tag_is_not_moved(self):
        for proved in (frozenset(), frozenset({EARLIER.digest}), frozenset(EARLIER.platforms.values())):
            with self.subTest(proved=sorted(proved)):
                registry = Registry({"main-0123456789ab": EARLIER}, proved)
                with self.assertRaises(Refused) as raised:
                    published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
                said = str(raised.exception)
                self.assertIn(EARLIER.digest, said)
                self.assertIn("main-0123456789ab", said)
                self.assertEqual((registry.created, registry.tagged), ([], []))
                self.assertEqual(registry.at["main-0123456789ab"], EARLIER)

    def test_an_index_naming_this_runs_images_under_each_others_platforms_is_not_attested(self):
        registry = Registry({"main-0123456789ab": SWAPPED})
        tags = ["main-0123456789ab"]
        with self.assertRaises(Refused) as raised:
            published(registry, tags, SOURCES)
        self.assertIn(SWAPPED.digest, str(raised.exception))
        self.assertEqual(registry.verifying, [SWAPPED.digest])
        self.assertEqual((registry.created, registry.tagged), ([], []))

    def test_tags_naming_different_indexes_are_refused(self):
        registry = Registry({"main-0123456789ab": OURS, "v1.6.1-0123456789ab": EARLIER}, frozenset())
        with self.assertRaises(Refused) as raised:
            published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertIn("different indexes", str(raised.exception))
        self.assertEqual((registry.created, registry.tagged, registry.verifying), ([], [], []))

    def test_an_index_missing_a_platform_is_refused(self):
        one = Held(OURS.digest, OURS.index, {"linux/amd64": AMD})
        registry = Registry({"main-0123456789ab": one})
        with self.assertRaises(Refused) as raised:
            published(registry, ["main-0123456789ab"], SOURCES)
        self.assertIn("publishes no linux/arm64", str(raised.exception))

    def test_a_missing_second_tag_is_written_only_at_the_digest_taken(self):
        registry = Registry({"main-0123456789ab": OURS})
        taken = published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertEqual(registry.tagged, [("v1.6.1-0123456789ab", OURS.digest)])
        self.assertTrue(taken.attest)
        proved = frozenset({EARLIER.digest, *EARLIER.platforms.values()})
        registry = Registry({"v1.6.1-0123456789ab": EARLIER}, proved)
        taken = published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertEqual(registry.tagged, [("main-0123456789ab", EARLIER.digest)])
        self.assertFalse(taken.attest)

    def test_a_registry_that_does_not_answer_is_never_read_as_holding_nothing(self):
        registry = Registry({})
        registry.unanswering = True
        with self.assertRaises(imagetools.Unanswered):
            published(registry, ["main-0123456789ab"], SOURCES)
        self.assertEqual(registry.created, [])

    def test_verify_holds_the_image_to_the_signer_workflow_repository_ref_and_commit(self):
        self.assertEqual(
            published_index.proof(
                "lemonfiber-plugins/jackett",
                "refs/heads/main",
                "f4e79af94924d403ed21e2a33fb9bf3fd44a36c9",
                "lemonfiber/spec/.github/workflows/adapter-release.yml",
            ),
            [
                "--repo", "lemonfiber-plugins/jackett",
                "--signer-workflow", "lemonfiber/spec/.github/workflows/adapter-release.yml",
                "--source-ref", "refs/heads/main",
                "--source-digest", "f4e79af94924d403ed21e2a33fb9bf3fd44a36c9",
                "--deny-self-hosted-runners",
            ],
        )  # fmt: skip


class Misread(Registry):
    """A registry that makes or writes something other than it was asked to."""

    def create(self, tags: list[str], sources: list[str]) -> None:
        self.created.append(tags)
        for tag in tags:
            self.at[tag] = EARLIER

    def tag(self, tag: str, digest: str) -> None:
        self.tagged.append((tag, digest))
        self.at[tag] = EARLIER


class Unread(unittest.TestCase):
    def test_an_index_made_that_reads_back_as_another_is_refused(self):
        with self.assertRaises(Refused) as raised:
            published(Misread({}), ["main-0123456789ab"], SOURCES)
        self.assertIn("is not the one this run built", str(raised.exception))

    def test_a_tag_written_that_reads_back_at_another_digest_is_refused(self):
        registry = Misread({"main-0123456789ab": OURS})
        with self.assertRaises(Refused) as raised:
            published(registry, ["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertEqual(
            str(raised.exception),
            f"v1.6.1-0123456789ab was written at {OURS.digest} and reads back otherwise",
        )


class Answer:
    """What `urlopen` answers: `body` with `headers`."""

    def __init__(self, body: bytes, headers: dict[str, str]) -> None:
        self.body, self.headers = body, headers

    def __enter__(self) -> Answer:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


IMAGE = "ghcr.io/lemonfiber-plugins/trackarr"


class Ghcr(unittest.TestCase):
    def ghcr(self) -> published_index.Ghcr:
        return published_index.Ghcr(IMAGE, "a", "t", ["--repo", "lemonfiber-plugins/trackarr"])

    def test_a_tag_the_registry_holds_none_of_is_held_by_nothing(self):
        with mock.patch.object(imagetools, "manifest", side_effect=imagetools.Absent("not found")):
            self.assertIsNone(self.ghcr().held("main-0123456789ab"))

    def test_a_tag_is_held_as_the_index_at_its_digest(self):
        with (
            mock.patch.object(imagetools, "manifest", return_value=json.dumps({"digest": OURS.digest})),
            mock.patch.object(imagetools, "raw", return_value=json.dumps(BUILT)) as raw,
        ):
            self.assertEqual(self.ghcr().held("main-0123456789ab"), OURS)
        raw.assert_called_once_with(f"{IMAGE}@{OURS.digest}")

    def test_a_tag_held_at_no_digest_is_refused(self):
        with (
            mock.patch.object(imagetools, "manifest", return_value=json.dumps({"digest": "-o"})),
            self.assertRaises(Refused),
        ):
            self.ghcr().held("main-0123456789ab")

    def test_what_this_run_built_is_the_dry_run_and_making_it_tags_every_tag(self):
        made = subprocess.CompletedProcess([], 0, stdout=json.dumps(BUILT), stderr="")
        with mock.patch.object(published_index.subprocess, "run", return_value=made) as run:
            self.assertEqual(self.ghcr().built(SOURCES), BUILT)
            self.ghcr().create(["main-0123456789ab", "v1.6.1-0123456789ab"], SOURCES)
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [
                ["docker", "buildx", "imagetools", "create", "--dry-run", "--tag", f"{IMAGE}:dry-run", *SOURCES],
                [
                    "docker", "buildx", "imagetools", "create",
                    "--tag", f"{IMAGE}:main-0123456789ab", "--tag", f"{IMAGE}:v1.6.1-0123456789ab", *SOURCES,
                ],
            ],
        )  # fmt: skip

    def test_a_reference_that_could_read_as_an_option_never_reaches_docker(self):
        with (
            mock.patch.object(published_index.subprocess, "run") as run,
            self.assertRaises(imagetools.Unfit),
        ):
            self.ghcr().create(["--output=x"], SOURCES)
        run.assert_not_called()

    def test_a_tag_is_written_with_the_bytes_and_kind_the_digest_holds(self):
        body = json.dumps(BUILT).encode()
        answers = [
            Answer(json.dumps({"token": "b"}).encode(), {}),
            Answer(body, {"Content-Type": "application/vnd.oci.image.index.v1+json"}),
            Answer(b"", {"Docker-Content-Digest": OURS.digest}),
        ]
        with mock.patch.object(published_index.urllib.request, "urlopen", side_effect=answers) as opened:
            self.ghcr().tag("v1.6.1-0123456789ab", OURS.digest)
        put = opened.call_args_list[2].args[0]
        self.assertEqual(
            (put.get_method(), put.full_url, put.data),
            ("PUT", "https://ghcr.io/v2/lemonfiber-plugins/trackarr/manifests/v1.6.1-0123456789ab", body),
        )
        self.assertEqual(put.get_header("Content-type"), "application/vnd.oci.image.index.v1+json")

    def test_a_tag_written_at_another_digest_is_refused(self):
        answers = [
            Answer(json.dumps({"token": "b"}).encode(), {}),
            Answer(b"{}", {"Content-Type": "application/vnd.oci.image.index.v1+json"}),
            Answer(b"", {"Docker-Content-Digest": EARLIER.digest}),
        ]
        with (
            mock.patch.object(published_index.urllib.request, "urlopen", side_effect=answers),
            self.assertRaises(Refused),
        ):
            self.ghcr().tag("v1.6.1-0123456789ab", OURS.digest)

    def test_verify_answers_nothing_where_it_proves_and_its_last_word_where_not(self):
        for answered, said in (
            (subprocess.CompletedProcess([], 0, stdout="", stderr=""), None),
            (
                subprocess.CompletedProcess([], 1, stdout="", stderr="loading\nno attestation matched\n"),
                "no attestation matched",
            ),
            (subprocess.CompletedProcess([], 1, stdout="", stderr=""), "exit 1"),
        ):
            with (
                self.subTest(said=said),
                mock.patch.object(published_index.subprocess, "run", return_value=answered) as run,
            ):
                self.assertEqual(self.ghcr().verified(OURS.digest), said)
            self.assertEqual(
                run.call_args.args[0],
                [
                    "gh",
                    "attestation",
                    "verify",
                    f"oci://{IMAGE}@{OURS.digest}",
                    "--repo",
                    "lemonfiber-plugins/trackarr",
                ],
            )


class Main(workflow_steps.Scratch):
    def main(self, digests: int, taken: published_index.Taken) -> tuple[int, str]:
        (self.root / "digests").mkdir()
        for name in ("a" * 64, "b" * 64)[:digests]:
            (self.root / "digests" / name).touch()
        said = io.StringIO()
        env = {
            "ACTOR": "a",
            "GH_TOKEN": "t",
            "GITHUB_OUTPUT": str(self.root / "output"),
            "GITHUB_STEP_SUMMARY": str(self.root / "summary"),
        }
        with (
            contextlib.chdir(self.root),
            mock.patch.dict(os.environ, env),
            mock.patch.object(published_index, "published", return_value=taken),
            mock.patch.object(imagetools, "inspected", return_value="{}") as inspected,
            contextlib.redirect_stderr(said),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code = published_index.main(list(Failed.ARGS))
        self.inspected = inspected
        return code, said.getvalue()

    def test_an_index_this_run_built_is_written_out_with_each_platforms_sbom(self):
        self.assertEqual(self.main(2, published_index.Taken(OURS, attest=True)), (0, ""))
        self.assertEqual(
            (self.root / "output").read_text(),
            f"digest={OURS.digest}\namd64={AMD}\narm64={ARM}\nattest=yes\n",
        )
        self.assertEqual((self.root / "sbom-amd64.spdx.json").read_text(), "{}")
        self.assertEqual((self.root / "sbom-arm64.spdx.json").read_text(), "{}")
        self.assertIn(f"`{OURS.digest}`, attested", (self.root / "summary").read_text())

    def test_an_index_taken_unattested_writes_no_sbom(self):
        self.assertEqual(self.main(2, published_index.Taken(EARLIER, attest=False)), (0, ""))
        self.assertIn("attest=no", (self.root / "output").read_text())
        self.assertFalse((self.root / "sbom-amd64.spdx.json").exists())
        self.inspected.assert_not_called()

    def test_a_run_holding_other_than_two_platform_digests_is_refused(self):
        code, said = self.main(1, published_index.Taken(OURS, attest=True))
        self.assertEqual(code, 1)
        self.assertIn("expected 2 platform digests, got 1", said)


class Failed(unittest.TestCase):
    ARGS = (
        "publish", "--image", "ghcr.io/lemonfiber-plugins/trackarr", "--tag", "main-0123456789ab",
        "--digests", "digests", "--repository", "lemonfiber-plugins/trackarr", "--ref", "refs/heads/main",
        "--sha", "0" * 40, "--signer", "lemonfiber/spec/.github/workflows/nested-image.yml",
    )  # fmt: skip

    def test_every_failure_is_an_error_naming_the_tag_and_never_a_traceback(self):
        for failure in (
            imagetools.Absent("ERROR: manifest unknown"),
            imagetools.Unanswered("could not be checked"),
            imagetools.Unfit("'-o' is no image reference"),
            Refused("planted"),
        ):
            said = io.StringIO()
            with (
                self.subTest(failure=type(failure).__name__),
                mock.patch.object(published_index, "publish", side_effect=failure),
                contextlib.redirect_stderr(said),
            ):
                self.assertEqual(published_index.main(list(self.ARGS)), 1)
            self.assertIn(
                f"::error::ghcr.io/lemonfiber-plugins/trackarr under main-0123456789ab: {failure}",
                said.getvalue(),
            )


# A `docker` answering the publish step's calls from what `DOCKER_STATE` holds under each
# tag, and each index by digest from `INDEXES`, logging each call.
DOCKER = """#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
state = pathlib.Path(os.environ["DOCKER_STATE"])
held = json.loads(state.read_text()) if state.exists() else {}
indexes = json.loads(os.environ["INDEXES"])
with open(os.environ["DOCKER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\\n")
if args[:1] == ["login"]:
    sys.stdin.read()
    sys.exit(0)
if args[:4] == ["buildx", "imagetools", "create", "--dry-run"]:
    print(json.dumps(indexes[os.environ["MADE"]]))
    sys.exit(0)
if args[:3] == ["buildx", "imagetools", "create"]:
    for at, one in enumerate(args):
        if one == "--tag":
            held[args[at + 1].rsplit(":", 1)[1]] = os.environ["MADE"]
    state.write_text(json.dumps(held))
    sys.exit(0)
reference = args[3]
if "--raw" in args:
    print(json.dumps(indexes[reference.rsplit("@", 1)[1]]))
elif "{{json .Manifest}}" in args:
    tag = reference.rsplit(":", 1)[1]
    if tag not in held:
        print(f"ERROR: {reference}: not found", file=sys.stderr)
        sys.exit(1)
    print(json.dumps({"digest": held[tag]}))
else:
    print("{}")
"""

GH = """#!/usr/bin/env python3
import os, sys
with open(os.environ["GH_LOG"], "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
sys.exit(0 if os.environ.get("PROVED") else 1)
"""


CREATE = ["buildx", "imagetools", "create"]


class Step(workflow_steps.Scratch):
    """Each workflow's publish step, run against a scripted registry."""

    def ran(
        self, workflow: str, held: dict[str, str], proved: bool
    ) -> tuple[subprocess.CompletedProcess, list]:
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        for name, text in (("docker", DOCKER), ("gh", GH)):
            (bin_dir / name).write_text(text)
            (bin_dir / name).chmod(0o755)
        (self.root / "digests").mkdir()
        for name in ("a" * 64, "b" * 64):
            (self.root / "digests" / name).touch()
        (self.root / "state.json").write_text(json.dumps(held))
        indexes = {one.digest: one.index for one in (OURS, EARLIER)}
        env = {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "DOCKER_LOG": str(self.root / "docker.log"),
            "DOCKER_STATE": str(self.root / "state.json"),
            "GH_LOG": str(self.root / "gh.log"),
            "INDEXES": json.dumps(indexes),
            "MADE": OURS.digest,
            "GH_TOKEN": "t",
            "ACTOR": "a",
            "IMAGE": "ghcr.io/lemonfiber-plugins/trackarr",
            "TAG": "main-0123456789ab",
            "RELEASE": "v1.6.1",
            "COMMIT": "0123456789ab",
            "TOOLING": str(TOOLING),
            "GITHUB_REPOSITORY": "lemonfiber-plugins/trackarr",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": "0123456789ab" + "0" * 28,
            "GITHUB_OUTPUT": str(self.root / ".output"),
            "GITHUB_STEP_SUMMARY": str(self.root / ".summary"),
        }
        if proved:
            env["PROVED"] = "1"
        steps = yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))["jobs"]["publish"]["steps"]
        run = next(one for one in steps if one.get("id") == "index")["run"]
        done = subprocess.run(["bash", "-c", run], cwd=self.root, env=env, capture_output=True, text=True)
        log = self.root / "docker.log"
        calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        return done, calls

    def outputs(self) -> dict[str, str]:
        return dict(line.split("=", 1) for line in (self.root / ".output").read_text().splitlines())

    def fresh(self) -> None:
        for one in self.root.iterdir():
            subprocess.run(["rm", "-rf", str(one)], check=True)

    def tags(self, workflow: str) -> list[str]:
        return (
            ["main-0123456789ab", "v1.6.1-0123456789ab"]
            if workflow == "nested-image.yml"
            else ["main-0123456789ab"]
        )

    def test_a_new_tag_is_made_from_this_run_and_attested(self):
        for workflow in PUBLISHING:
            with self.subTest(workflow=workflow):
                self.fresh()
                done, calls = self.ran(workflow, {}, proved=False)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                created = [call for call in calls if call[:3] == CREATE and "--dry-run" not in call]
                self.assertEqual(len(created), 1)
                self.assertEqual(
                    [created[0][at + 1] for at, one in enumerate(created[0]) if one == "--tag"],
                    [f"ghcr.io/lemonfiber-plugins/trackarr:{tag}" for tag in self.tags(workflow)],
                )
                self.assertEqual(self.outputs()["attest"], "yes")
                self.assertEqual(self.outputs()["digest"], OURS.digest)

    def test_a_planted_image_under_the_tag_fails_the_step_and_nothing_is_attested(self):
        for workflow in PUBLISHING:
            with self.subTest(workflow=workflow):
                self.fresh()
                held = dict.fromkeys(self.tags(workflow), EARLIER.digest)
                done, calls = self.ran(workflow, held, proved=False)
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(EARLIER.digest, done.stderr)
                self.assertFalse((self.root / ".output").exists())
                self.assertFalse([call for call in calls if call[:3] == CREATE and "--dry-run" not in call])
                self.assertIn(
                    f"--signer-workflow lemonfiber/spec/.github/workflows/{workflow}",
                    (self.root / "gh.log").read_text(),
                )

    def test_an_earlier_build_of_this_workflow_is_taken_and_not_attested_again(self):
        for workflow in PUBLISHING:
            with self.subTest(workflow=workflow):
                self.fresh()
                held = dict.fromkeys(self.tags(workflow), EARLIER.digest)
                done, _ = self.ran(workflow, held, proved=True)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.outputs()["attest"], "no")
                self.assertEqual(self.outputs()["digest"], EARLIER.digest)

    def test_every_attestation_waits_on_the_step_saying_this_run_built_it(self):
        for workflow in PUBLISHING:
            steps = yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))["jobs"]["publish"][
                "steps"
            ]
            attesting = [one for one in steps if "actions/attest@" in one.get("uses", "")]
            self.assertEqual(len(attesting), 5, workflow)
            for one in attesting:
                self.assertEqual(
                    one.get("if"), "steps.index.outputs.attest == 'yes'", f"{workflow}: {one['name']}"
                )
            run = next(one for one in steps if one.get("id") == "index")["run"]
            self.assertNotIn(">/dev/null 2>&1", run, workflow)
            self.assertIn(f"--signer lemonfiber/spec/.github/workflows/{workflow}", run, workflow)


if __name__ == "__main__":
    unittest.main()
