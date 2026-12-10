#!/usr/bin/env python3
"""`herald-notice.yml` turns its inputs into one herald event and dispatches
lemonfiber/.github's `herald-event` with it, and every maintainer notice of spec's
workflows goes through it.

The event step's script is read out of the committed YAML and run as CI runs it.

Stdlib unittest plus PyYAML (the parser is the point).

Run:  python3 scripts/test_herald_notice.py
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import tempfile
import unittest

import yaml

WORKFLOWS = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows"
NOTICE = "./.github/workflows/herald-notice.yml"
KINDS = {"notice", "version-stage", "goals-change"}
#: Each workflow that tells the maintainers something, and the job that does.
TELLERS = {
    "train-stalled.yml": "say",
    "state.yml": "announce",
    "stage-version.yml": "announce",
    "required-checks.yml": "told",
    "publish-pin-tag.yml": "told",
    "goals-change.yml": "told",
    "gitleaks-history.yml": "told",
    "fan-out-pins.yml": "told",
}


def read(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


class Event(unittest.TestCase):
    def run_event(self, **inputs: str) -> tuple[subprocess.CompletedProcess, str]:
        step = read("herald-notice.yml")["jobs"]["event"]["steps"][0]
        with tempfile.TemporaryDirectory() as root:
            output = pathlib.Path(root) / "output"
            output.touch()
            given = {
                "KIND": "notice",
                "ID": "w/1/1",
                "TITLE": "t",
                "BODY": "",
                "ATTRIBUTES": "{}",
                "LINKS": "{}",
            }
            env = {
                "PATH": os.environ["PATH"],
                "GITHUB_OUTPUT": str(output),
                "REPOSITORY": "lemonfiber/spec",
                **given,
                **inputs,
            }
            done = subprocess.run(
                ["bash", "-c", step["run"]], env=env, capture_output=True, text=True, check=False
            )
            return done, output.read_text(encoding="utf-8")

    def told(self, written: str) -> dict:
        lines = written.splitlines()
        self.assertEqual((lines[0], lines[-1]), ("inputs<<EVENT", "EVENT"))
        inputs = json.loads("\n".join(lines[1:-1]))
        self.assertEqual(list(inputs), ["event"])
        return json.loads(inputs["event"])

    def test_the_inputs_become_one_event_of_the_caller_s_repository(self):
        done, written = self.run_event(
            KIND="version-stage",
            ID="version-stage/0.20.0/staged",
            TITLE='Staged "0.20.0"',
            BODY="line one\nline two",
            ATTRIBUTES='{"version": "0.20.0", "stage": "staged", "goals": 12}',
            LINKS='{"roadmap": "https://lemonfiber.app/roadmap/0.20.0/"}',
        )
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(
            self.told(written),
            {
                "id": "version-stage/0.20.0/staged",
                "project": "spec",
                "kind": "version-stage",
                "title": 'Staged "0.20.0"',
                "body": "line one\nline two",
                "attributes": {"version": "0.20.0", "stage": "staged", "goals": 12},
                "links": {"roadmap": "https://lemonfiber.app/roadmap/0.20.0/"},
            },
        )

    def test_an_empty_body_attributes_and_links_are_left_out(self):
        done, written = self.run_event()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(
            self.told(written), {"id": "w/1/1", "project": "spec", "kind": "notice", "title": "t"}
        )

    def test_what_is_not_an_event_is_refused_by_name(self):
        for inputs, said in (
            ({"ATTRIBUTES": "not json"}, "attributes is not JSON."),
            ({"LINKS": "[]"}, "links is not a JSON object."),
            ({"TITLE": ""}, "an event names its id, project, kind and title."),
        ):
            with self.subTest(said):
                done, written = self.run_event(**inputs)
                self.assertEqual(done.returncode, 1)
                self.assertIn(said, done.stdout)
                self.assertEqual(written, "")


class Tellers(unittest.TestCase):
    def test_the_event_goes_to_lemonfiber_github_s_herald_event_with_the_notice_app_alone(self):
        notice = read("herald-notice.yml")
        self.assertEqual(
            notice[True]["workflow_call"]["secrets"],
            {
                "HERALD_NOTICE_APP_KEY": {
                    "description": notice[True]["workflow_call"]["secrets"]["HERALD_NOTICE_APP_KEY"][
                        "description"
                    ],
                    "required": False,
                }
            },
        )
        dispatch = notice["jobs"]["dispatch"]
        self.assertEqual(dispatch["if"], "${{ !startsWith(github.event_name, 'pull_request') }}")
        mint = next(step for step in dispatch["steps"] if step.get("id") == "app")
        self.assertEqual(mint["with"]["repositories"], ".github")
        self.assertEqual(mint["with"]["permission-actions"], "write")
        self.assertEqual(mint["with"]["private-key"], "${{ secrets.HERALD_NOTICE_APP_KEY }}")
        self.assertNotIn("RELEASE_APP_KEY", yaml.safe_dump(notice))
        sent = dispatch["steps"][-1]["run"]
        self.assertIn("actions/workflows/herald-event.yml/dispatches", sent)

    def test_every_maintainer_notice_goes_through_herald(self):
        for workflow, job in TELLERS.items():
            with self.subTest(workflow):
                told = read(workflow)["jobs"][job]
                self.assertEqual(told["uses"], NOTICE)
                self.assertIn(told["with"]["kind"], KINDS)
                self.assertEqual(
                    told["secrets"], {"HERALD_NOTICE_APP_KEY": "${{ secrets.HERALD_NOTICE_APP_KEY }}"}
                )

    def test_no_workflow_posts_to_discord_itself(self):
        for path in sorted(WORKFLOWS.glob("*.yml")):
            with self.subTest(path.name):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("discord-notify", text)
                self.assertNotIn("DISCORD_", text)

    def test_a_merged_goals_change_is_told_from_a_dispatch_on_main(self):
        jobs = read("goals-change.yml")["jobs"]
        self.assertEqual(jobs["summary"]["if"], "github.event_name == 'workflow_dispatch'")
        dispatch = jobs["tell-merged"]
        self.assertEqual(dispatch["permissions"], {"actions": "write"})
        self.assertIn("gh workflow run goals-change.yml", dispatch["steps"][0]["run"])


if __name__ == "__main__":
    unittest.main()
