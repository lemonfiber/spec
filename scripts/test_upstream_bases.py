#!/usr/bin/env python3
"""`upstream_pins.py base` and the `upstream-base` workflow: the base of an image a
plugin's repository builds on an upstream's, moved by the rules every upstream pin moves
by, on a branch of its own, and nothing else — REPO-R114.

Stdlib unittest and PyYAML. No registry is asked and no container is run.
Run:  python3 scripts/test_upstream_bases.py
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from unittest import mock

import upstream_pins
import yaml
from test_upstream_pins import (
    BOTH,
    DIGEST,
    GUARDED_BODY,
    IMAGE,
    MANIFEST,
    OLD,
    SONARR_BUILD,
    SONARR_NEXT_BUILD,
    WORKFLOWS,
    InDirectory,
    Registry,
)

PATCHED = f"""ARG VERSION={SONARR_BUILD}
FROM {IMAGE}:${{VERSION}}@{OLD}
COPY patch.py /tmp/patch.py
RUN python3 /tmp/patch.py
"""


class Based(InDirectory):
    """An image the repository builds on an upstream's, its base moved by the same rules."""

    def setUp(self):
        super().setUp()
        self.put("plugin.toml", MANIFEST)
        self.output = self.root / "output"
        patched = mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(self.output)})
        patched.start()
        self.addCleanup(patched.stop)

    def answering(self, tag: str, digest: str, problem: str = ""):
        fake = Registry(tags={IMAGE: ([tag], problem)}, resolved={(IMAGE, tag): (digest, BOTH, "")})
        patched = mock.patch.multiple(upstream_pins.registry, tags=fake.tags, resolve=fake.resolve)
        patched.start()
        self.addCleanup(patched.stop)

    def ran(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = upstream_pins.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_a_patched_image_moves_its_base_on_a_branch_of_its_own_and_a_source_build_has_none(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.put("images/sonarr-tools/Dockerfile", "ARG VERSION=v1.0.0\nFROM alpine:3.21\n")
        self.answering(SONARR_NEXT_BUILD, DIGEST)
        moves, problems, skipped = upstream_pins.base_plan(self.root)
        self.assertEqual((problems, skipped), ([], []))
        self.assertEqual(
            moves,
            [
                {
                    "image": IMAGE,
                    "services": ["sonarr"],
                    "branch": "upstream-base/sonarr",
                    "from": {"tag": SONARR_BUILD, "digest": OLD},
                    "to": {"tag": SONARR_NEXT_BUILD, "digest": DIGEST},
                    "dockerfile": "images/sonarr/Dockerfile",
                }
            ],
        )

    def test_a_base_at_the_newest_release_stays_and_one_unread_is_named(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.answering(SONARR_BUILD, OLD)
        self.assertEqual(upstream_pins.base_plan(self.root), ([], [], []))
        self.answering(SONARR_BUILD, OLD, problem="registry answered 500")
        moves, problems, _ = upstream_pins.base_plan(self.root)
        self.assertEqual(moves, [])
        self.assertIn(f"{IMAGE}: its tags could not be listed", problems[0])

    def test_a_dockerfile_that_cannot_be_read_as_one_is_named_and_never_followed_through_a_link(self):
        (self.root / "images" / "sonarr").mkdir(parents=True)
        (self.root / "images" / "sonarr" / "Dockerfile").symlink_to(self.guarded)
        self.put("images/sonarr-web/Dockerfile", PATCHED.replace(f"@{OLD}", ""))
        self.put("images/Sonarr_Web/Dockerfile", PATCHED)
        moves, problems, _ = upstream_pins.base_plan(self.root)
        self.assertEqual(moves, [])
        self.assertEqual(len(problems), 3)
        self.assertIn("images/Sonarr_Web/Dockerfile: 'Sonarr_Web' is not a service id", problems[0])
        self.assertIn("images/sonarr/Dockerfile: ", problems[1])
        self.assertIn("which pins no image by its release and digest", problems[2])
        self.assertNotIn(GUARDED_BODY, "".join(problems))

    def test_only_the_service_asked_for_is_read_or_named(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.put("images/sonarr-web/Dockerfile", PATCHED.replace(f"@{OLD}", ""))
        self.put("images/sonarr-api/Dockerfile", PATCHED)
        self.answering(SONARR_NEXT_BUILD, DIGEST)
        moves, problems, _ = upstream_pins.base_plan(self.root, "sonarr")
        self.assertEqual(([move["branch"] for move in moves], problems), (["upstream-base/sonarr"], []))

    def test_base_writes_the_release_and_digest_into_the_dockerfile_and_nothing_else(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.answering(SONARR_NEXT_BUILD, DIGEST)
        code, out, _ = self.ran("base", "--manifest", "plugin.toml", "--service", "sonarr")
        self.assertEqual((code, json.loads(out)["branch"]), (0, "upstream-base/sonarr"))
        self.assertEqual(
            (self.root / "images/sonarr/Dockerfile").read_text(encoding="utf-8"),
            PATCHED.replace(SONARR_BUILD, SONARR_NEXT_BUILD).replace(OLD, DIGEST),
        )
        self.assertEqual((self.root / "plugin.toml").read_text(encoding="utf-8"), MANIFEST)

    def test_base_with_nothing_to_move_writes_nothing_and_fails_only_where_it_could_not_read(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.answering(SONARR_BUILD, OLD)
        self.assertEqual(
            self.ran("base", "--manifest", "plugin.toml", "--service", "sonarr")[:2], (0, "null\n")
        )
        self.answering(SONARR_BUILD, OLD, problem="registry answered 500")
        self.assertEqual(self.ran("base", "--manifest", "plugin.toml", "--service", "sonarr")[0], 1)
        self.assertEqual((self.root / "images/sonarr/Dockerfile").read_text(encoding="utf-8"), PATCHED)

    def test_plan_names_each_base_beside_each_pin(self):
        self.put("images/sonarr/Dockerfile", PATCHED)
        self.answering(SONARR_NEXT_BUILD, DIGEST)
        code, out, _ = self.ran("plan", "--manifest", "plugin.toml")
        planned = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual([move["branch"] for move in planned["moves"]], ["upstream-pin/sonarr"])
        self.assertEqual([move["branch"] for move in planned["bases"]], ["upstream-base/sonarr"])

    def test_base_message_says_what_it_is_built_on_and_may_merge(self):
        move = {
            "image": IMAGE,
            "services": ["sonarr"],
            "branch": "upstream-base/sonarr",
            "from": {"tag": SONARR_BUILD, "digest": OLD},
            "to": {"tag": SONARR_NEXT_BUILD, "digest": DIGEST},
            "dockerfile": "images/sonarr/Dockerfile",
        }
        self.put("move.json", move)
        code, out, _ = self.ran("base-message", "--move", "move.json", "--log", "https://example.test/run")
        self.assertEqual(code, 0)
        self.assertTrue(
            out.startswith(f"chore(pins): images/sonarr on {SONARR_BUILD} -> {SONARR_NEXT_BUILD}\n")
        )
        self.assertIn(f"`images/sonarr/Dockerfile` is built on {IMAGE}:{SONARR_NEXT_BUILD}", out)
        self.assertIn(upstream_pins.CITED_BASE, out)
        self.assertIn("clean<<", self.output.read_text())
        self.assertIn("\nyes\n", self.output.read_text())
        rebuilt = {**move, "to": {"tag": SONARR_BUILD, "digest": DIGEST}}
        self.put("move.json", rebuilt)
        self.assertIn(
            f"on {SONARR_BUILD} rebuilt", self.ran("base-message", "--move", "move.json", "--log", "x")[1]
        )


class Workflows(unittest.TestCase):
    """The jobs around the script."""

    def test_each_base_is_handed_to_upstream_base_and_an_unread_one_fails_the_run(self):
        jobs = yaml.safe_load((WORKFLOWS / "upstream-pins.yml").read_text())["jobs"]
        self.assertEqual(jobs["base"]["uses"], "./.github/workflows/upstream-base.yml")
        self.assertEqual(jobs["base"]["with"]["service"], "${{ matrix.service }}")
        self.assertIn("base", jobs["unread"]["needs"])

    def test_a_base_is_moved_in_one_job_running_nothing_of_the_repository_and_armed(self):
        workflow = yaml.safe_load((WORKFLOWS / "upstream-base.yml").read_text())
        commit = workflow["jobs"]["commit"]
        self.assertEqual(commit["environment"], "release")
        runs = "\n".join(one.get("run", "") for one in commit["steps"])
        self.assertNotIn(
            "$PLUGIN/", runs.replace('"$PLUGIN/$DIRECTORY/plugin.toml"', "").replace('"$PLUGIN" ', "")
        )
        self.assertIn("upstream_pins.py base --manifest", runs)
        self.assertIn("signed_pin_commit.py", runs)
        called = workflow["jobs"]["pull-request"]["with"]
        self.assertEqual((called["auto-merge"], called["disarm"]), (True, False))


if __name__ == "__main__":
    unittest.main()
