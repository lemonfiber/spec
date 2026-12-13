#!/usr/bin/env python3
"""An upstream pin waits while a train tag waits for its own pin — REPO-R98, OPS-R91.

Driven through a fake forge: the window is open only where the repository carries the
tag of its declared version, the train's pin has not merged since, and the core carries
no tag of that version; `disarm` touches only the repository's own armed upstream pins.

Stdlib unittest.
Run:  python3 scripts/test_train_hold.py
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import train_hold as hold  # noqa: E402

REPO = "lemonfiber-plugins/qbittorrent"
TAGGED = "a" * 40
TAG_DATE = "2026-12-12T09:45:34Z"


class Forge:
    """The calls `train_hold` makes, answered from what the test gives it."""

    def __init__(self, tags=None, core_tags=(), merged=(), open_pulls=()):
        self.tags = {"v0.19.2": TAGGED} if tags is None else tags
        self.core_tags = set(core_tags)
        self.merged = list(merged)
        self.open_pulls = list(open_pulls)
        self.calls = []

    def __call__(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if method == "POST" and path == "graphql":
            return {"data": {}}
        if path.startswith(f"repos/{REPO}/git/matching-refs/tags/"):
            tag = path.rsplit("/", 1)[1]
            return [{"ref": f"refs/tags/{tag}", "object": {"sha": self.tags[tag]}}] if tag in self.tags else []
        if path == f"repos/{REPO}/commits/{TAGGED}":
            return {"commit": {"committer": {"date": TAG_DATE}}}
        if path.startswith(f"repos/{REPO}/pulls?state=closed"):
            branch = path.split("head=lemonfiber-plugins:", 1)[1].split("&", 1)[0]
            return [pull for pull in self.merged if pull["head"]["ref"] == branch]
        if path.startswith(f"repos/{REPO}/pulls?state=open"):
            return self.open_pulls
        raise AssertionError(f"unexpected {method} {path}")

    def remote(self, repo, tag):
        self.calls.append(("ls-remote", repo, tag))
        return repo == "lemonfiber/lemonfiber" and tag in self.core_tags


def pull(number, ref, merged_at=None, repo=REPO, armed=True):
    return {
        "number": number,
        "node_id": f"PR_{number}",
        "merged_at": merged_at,
        "auto_merge": {"merge_method": "squash"} if armed else None,
        "head": {"ref": ref, "repo": {"full_name": repo}},
    }


def seams(forge):
    return forge, forge.remote


class Held(unittest.TestCase):
    def test_a_tag_whose_pin_has_not_merged_holds(self):
        waits, why = hold.held(REPO, "0.19.2", *seams(Forge()))
        self.assertTrue(waits)
        self.assertIn("v0.19.2", why)

    def test_a_train_pin_merged_since_the_tag_releases_it(self):
        merged = [pull(149, "release/adapter-pin", merged_at="2026-12-12T13:17:11Z")]
        self.assertFalse(hold.held(REPO, "0.19.2", *seams(Forge(merged=merged)))[0])

    def test_an_image_pin_counts_as_the_train_pin(self):
        merged = [pull(150, "release/image-pin", merged_at="2026-12-12T13:17:11Z")]
        self.assertFalse(hold.held(REPO, "0.19.2", *seams(Forge(merged=merged)))[0])

    def test_a_pin_merged_before_the_tag_is_the_last_train_s(self):
        merged = [pull(143, "release/adapter-pin", merged_at="2026-12-11T22:56:38Z")]
        self.assertTrue(hold.held(REPO, "0.19.2", *seams(Forge(merged=merged)))[0])

    def test_no_tag_of_the_declared_version_holds_nothing(self):
        self.assertFalse(hold.held(REPO, "0.19.2", *seams(Forge(tags={})))[0])

    def test_the_core_s_tag_ends_the_train(self):
        self.assertFalse(hold.held(REPO, "0.19.2", *seams(Forge(core_tags=["v0.19.2"])))[0])

    def test_a_plugin_s_core_is_read_in_lemonfiber(self):
        forge = Forge(core_tags=["v0.19.2"])
        hold.held(REPO, "0.19.2", *seams(forge))
        self.assertIn(("ls-remote", "lemonfiber/lemonfiber", "v0.19.2"), forge.calls)

    def test_a_repository_outside_the_plugins_organisation_reads_its_own_core(self):
        self.assertEqual(hold.core_org("someone/plugin-qbittorrent"), "someone")

    def asked(self, manifest: str | None, linked: bool = False) -> tuple[int, str, Forge]:
        """`held` run in a scratch working directory holding `manifest` as its plugin.toml,
        or as a file plugin.toml links to."""
        forge, out = Forge(), io.StringIO()
        with tempfile.TemporaryDirectory() as scratch, contextlib.chdir(scratch):
            if manifest is not None:
                pathlib.Path("real.toml" if linked else "plugin.toml").write_text(manifest, encoding="utf-8")
            if linked:
                pathlib.Path("plugin.toml").symlink_to("real.toml")
            argv = ["held", "--repo", REPO, "--manifest", "plugin.toml"]
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = hold.main(argv, api=forge, remote=forge.remote)
        return code, out.getvalue().strip(), forge

    def test_the_step_prints_its_answer_from_the_manifest(self):
        code, said, _ = self.asked('[plugin]\nid = "qbittorrent"\nversion = "0.19.2"\n')
        self.assertEqual((code, said), (0, "held=yes"))

    def test_a_manifest_declaring_no_version_holds_nothing(self):
        code, said, forge = self.asked('[plugin]\nid = "qbittorrent"\n')
        self.assertEqual((code, said, forge.calls), (0, "held=no", []))

    def test_a_manifest_that_cannot_be_read_asks_nothing(self):
        for manifest, linked in ((None, False), ("[plugin\n", False), ('[plugin]\nversion = "0.19.2"\n', True)):
            with self.subTest(manifest=manifest, linked=linked):
                code, said, forge = self.asked(manifest, linked)
                self.assertEqual((code, said, forge.calls), (2, "", []))

    def test_a_forge_that_cannot_be_read_fails_the_run(self):
        forge = Forge()
        broken = lambda method, path, payload=None: (  # noqa: E731
            {} if path.startswith(f"repos/{REPO}/commits/") else forge(method, path, payload)
        )
        with tempfile.TemporaryDirectory() as scratch, contextlib.chdir(scratch):
            pathlib.Path("plugin.toml").write_text('[plugin]\nversion = "0.19.2"\n', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = hold.main(["held", "--repo", REPO, "--manifest", "plugin.toml"], api=broken, remote=forge.remote)
        self.assertEqual(code, 2)

    def test_a_malformed_repository_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(hold.main(["disarm", "--repo", "not a repo"], api=Forge()), 2)


class Disarm(unittest.TestCase):
    def test_only_the_repository_s_own_armed_upstream_pins_are_disarmed(self):
        forge = Forge(
            open_pulls=[
                pull(147, "upstream-pin/qbittorrent"),
                pull(148, "upstream-pin/gluetun", armed=False),
                pull(150, "release/adapter-commit-pin"),
                pull(151, "upstream-pin/qbittorrent", repo="someone/plugin-qbittorrent"),
            ]
        )
        self.assertEqual(hold.disarmed(REPO, forge), [147])
        mutations = [payload for method, path, payload in forge.calls if path == "graphql"]
        self.assertEqual([m["variables"]["id"] for m in mutations], ["PR_147"])

    def test_the_step_names_each_pull_request_it_disarmed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hold.main(["disarm", "--repo", REPO], api=Forge(open_pulls=[pull(147, "upstream-pin/qbittorrent")]))
        self.assertEqual(code, 0)
        self.assertIn(f"{REPO}#147 disarmed", out.getvalue())

    def test_a_refused_mutation_fails_the_run(self):
        forge = Forge(open_pulls=[pull(147, "upstream-pin/qbittorrent")])
        refused = lambda method, path, payload=None: (  # noqa: E731
            {"errors": [{"message": "no"}]} if path == "graphql" else forge(method, path, payload)
        )
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(hold.main(["disarm", "--repo", REPO], api=refused), 2)


class RemoteTagged(unittest.TestCase):
    def test_only_the_exact_tag_counts(self):
        listed = f"{'c' * 40}\trefs/tags/v0.19.2\n{'d' * 40}\trefs/tags/v0.19.2^{{}}\n"
        with mock.patch.object(hold.subprocess, "run") as ran:
            ran.return_value = subprocess.CompletedProcess([], 0, listed, "")
            self.assertTrue(hold.remote_tagged("lemonfiber/lemonfiber", "v0.19.2"))
            ran.return_value = subprocess.CompletedProcess([], 0, "", "")
            self.assertFalse(hold.remote_tagged("lemonfiber/lemonfiber", "v0.19.2"))
        self.assertEqual(ran.call_args.args[0][:3], ["git", "ls-remote", "--tags"])


if __name__ == "__main__":
    unittest.main()
