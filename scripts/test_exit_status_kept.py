#!/usr/bin/env python3
"""A step that reads a command's exit status keeps it, and says what it refused.

GitHub runs a step with `bash -e`, whatever the step sets itself, so a command that
fails ends the step there: a `$?` on the line after it is read only when it is 0. The
squash-message check hands its refusal to the explainer (GOV-R33) after that line, so
its step is run here as GitHub runs it, in the workflow and in the gates that carry it.
Every other step is read for the same shape.

Run:  python3 scripts/test_exit_status_kept.py
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import unittest

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from workflow_steps import Scratch, step

GITHUB = pathlib.Path(__file__).resolve().parent.parent / ".github"
WORKFLOWS = GITHUB / "workflows"

#: The step in the workflow a pull request here runs, and in the gates every other
#: repository calls.
CHECKS = (
    (WORKFLOWS / "squash-message.yml", "squash-message", "Check the squash message"),
    (WORKFLOWS / "gates.yml", "gates", "squash-message / squash-message: Check the squash message"),
)

#: A status read where the command that failed has not ended the step: `|| code=$?`,
#: or inside a trap.
KEPT = re.compile(r"\|\|\s*\w+=\$\?|^\s*trap ")
READ = re.compile(r"\$\?|\bPIPESTATUS\b")


def lost(script: str) -> list[str]:
    """The lines of a step that read a status `bash -e` never lets them see."""
    ends, found = True, []
    for line in script.splitlines():
        code = line.strip()
        if code.startswith("#"):
            continue
        if turned := re.match(r"set ([-+])[a-z]*e", code):
            ends = turned[1] == "-"
        elif ends and READ.search(code) and not KEPT.search(code):
            found.append(code)
    return found


def scripts():
    """Every step's script under `.github`, with where it stands."""
    for path in sorted((*WORKFLOWS.glob("*.yml"), *GITHUB.glob("actions/*/action.yml"))):
        read = yaml.safe_load(path.read_text(encoding="utf-8"))
        jobs = read["jobs"].values() if "jobs" in read else [read["runs"]]
        for job in jobs:
            for at, one in enumerate(job.get("steps", [])):
                if "run" in one:
                    yield f"{path.relative_to(GITHUB)}: {one.get('name', at)}", one["run"]


class TheSquashMessageStep(Scratch):
    def ran(self, script: str, said: str, code: int) -> tuple[int, str, str, str]:
        """The step's exit status, log, outputs and summary where the check says
        `said` and exits `code`."""
        check = self.root / ".spec-tooling" / "scripts" / "squash_message.py"
        check.parent.mkdir(parents=True, exist_ok=True)
        check.write_text(f"print({said!r})\nraise SystemExit({code})\n", encoding="utf-8")
        output, summary = self.root / "output", self.root / "summary"
        output.write_text("", encoding="utf-8")
        summary.write_text("", encoding="utf-8")
        done = subprocess.run(
            ["bash", "-e", "-c", script],
            cwd=self.root,
            env={**os.environ, "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(summary)},
            capture_output=True,
            text=True,
            check=False,
        )
        return done.returncode, done.stdout, output.read_text("utf-8"), summary.read_text("utf-8")

    def test_what_the_check_said_is_handed_on_whatever_it_decided(self):
        for workflow, job, named in CHECKS:
            for code, needed in ((0, "false"), (1, "true"), (2, "false")):
                with self.subTest(workflow=workflow.name, code=code):
                    ended, log, output, summary = self.ran(step(workflow, job, named), "no sign-off", code)
                    self.assertEqual(ended, code)
                    self.assertIn("no sign-off", log)
                    self.assertIn("no sign-off", summary)
                    self.assertRegex(output, r"(?s)\Asaid<<(EOF_\w+)\nno sign-off\n\1\n")
                    self.assertTrue(output.endswith(f"needed={needed}\n"), output)


class EveryOtherStep(unittest.TestCase):
    def test_no_step_reads_a_status_it_never_sees(self):
        read = list(scripts())
        self.assertGreater(len(read), 100)
        self.assertEqual({where: found for where, script in read if (found := lost(script))}, {})

    def test_a_status_after_the_command_or_its_pipe_is_lost(self):
        for script in ("a\ncode=$?", "set -uo pipefail\na | b\ncode=$?", "a | b\ncode=${PIPESTATUS[0]}"):
            with self.subTest(script):
                self.assertEqual(lost(script), [script.splitlines()[-1]])
        self.assertEqual(lost("set +e\na\ncode=$?\nset -e\nb\nmore=$?"), ["more=$?"])

    def test_a_status_kept_is_not(self):
        for script in (
            "a || code=$?",
            "a | b || code=$?",
            "set +e\na\ncode=$?",
            "trap '[ $? = 0 ]' EXIT",
            "# $?",
        ):
            with self.subTest(script):
                self.assertEqual(lost(script), [])


if __name__ == "__main__":
    unittest.main()
