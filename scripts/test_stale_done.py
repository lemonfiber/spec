#!/usr/bin/env python3
"""Coverage tests for the reading of a `done` older than its words — OPS-R102.

Histories are built in a temporary directory, each commit at a moment of its own, and
the scripts run in-process. Run:  python3 scripts/test_stale_done.py
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate  # noqa: E402
import stale_done  # noqa: E402
from test_release_train import Workspace, run_main  # noqa: E402

PAGE = "10-functional/b1.md"
OLD = "| **B1-R4** | A start MUST wait for the [guard](guard.md). |\n"
NEW = "| **B1-R4** | A start MUST wait for the [guard](guard.md) and the door. |\n"


class History(Workspace):
    """The specification beside one repository, each with a history that has a clock."""

    def setUp(self):
        super().setUp()
        self.clock = 1_700_000_000
        for path in (".", "checkouts/lf"):
            pathlib.Path(path).mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "init", "-q", "-b", "main", path], check=True, capture_output=True)
        pathlib.Path(".gitignore").write_text("checkouts/\n", encoding="utf-8")
        self.words(OLD)

    def commit(self, path, name, text, message="feat: thing", trailer="Spec: B1-R4"):
        self.clock += 100
        target = pathlib.Path(path) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        when = {"GIT_AUTHOR_DATE": f"@{self.clock} +0000", "GIT_COMMITTER_DATE": f"@{self.clock} +0000"}
        who = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", path, "add", "-A"], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", path, *who, "commit", "-q", "-m", message, "-m", trailer],
            check=True,
            capture_output=True,
            env={**os.environ, **when},
        )

    def words(self, text, page=PAGE):
        self.commit(".", page, text)

    def tracker(self, state="done", evidence="f", landed=""):
        pathlib.Path("checkouts/lf/f").write_text("a_test_that_was_read\n", encoding="utf-8")
        extra = f', landed = "{landed}"' if landed else ""
        self.commit(
            "checkouts/lf",
            "status.toml",
            f'requirement = [\n  {{ id = "B1-R4", state = "{state}", evidence = ["{evidence}"]{extra} }},\n]\n',
        )

    def entry(self, **change):
        fields = {
            "id": "B1-R4",
            "repo": "lf",
            "words": stale_done.digest(stale_done.ROW.match(NEW.strip())[2]),
            "read": "f::a_test_that_was_read",
            "why": "the test waits for the door as well",
            **change,
        }
        body = "".join(f'{k} = "{v}"\n' for k, v in fields.items() if v is not None)
        pathlib.Path(stale_done.STILL_MET).write_text(f"[[met]]\n{body}", encoding="utf-8")

    def gate(self, status="staged", *more):
        self.manifest("0.1.0", status=status)
        manifest = "70-operations/versions/0.1.0.toml"
        return run_main(
            gate, ["--manifest", manifest, "--repo", "lf=checkouts/lf", "--words", ".", *more]
        )


class TheGate(History):
    def test_a_done_written_after_its_words_is_met(self):
        self.tracker()
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertNotIn("before its words changed", said)

    def test_a_done_older_than_its_words_refuses_a_version_in_flight(self):
        self.tracker()
        self.words(NEW)
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertIn("::error::B1-R4: lf records it done on a row from before its words", said)
        self.assertIn("1 done row(s) older than their words", said)

    def test_it_is_named_and_refuses_nothing_while_the_goals_can_still_move(self):
        self.tracker()
        self.words(NEW)
        code, said = self.gate(status="planned")
        self.assertEqual(code, 0, said)
        self.assertIn("stale: B1-R4", said)
        self.assertNotIn("::error::", said)

    def test_the_verdict_a_parser_reads_carries_it(self):
        self.tracker()
        self.words(NEW)
        code, said = self.gate("staged", "--format", "json")
        self.assertEqual(code, 1)
        self.assertIn('"releasable": false', said)
        self.assertIn('"stale": ["B1-R4: lf', said)

    def test_new_evidence_on_the_row_settles_it(self):
        self.tracker()
        self.words(NEW)
        self.tracker(evidence="g")
        self.assertEqual(self.gate()[0], 0)

    def test_a_row_moved_without_changing_does_not(self):
        self.tracker()
        self.words(NEW)
        text = pathlib.Path("checkouts/lf/status.toml").read_text(encoding="utf-8")
        self.commit("checkouts/lf", "status.toml", "# moved\n" + text)
        self.assertEqual(self.gate()[0], 1)

    def test_an_address_and_white_space_are_no_words(self):
        self.tracker()
        self.words(OLD.replace("guard.md", "../other/guard.md").replace("MUST wait", "MUST  wait"))
        self.assertEqual(self.gate()[0], 0)

    def test_a_row_that_moves_to_another_page_keeps_its_age(self):
        self.tracker()
        pathlib.Path(PAGE).unlink()
        self.words(OLD, page="10-functional/b2.md")
        self.assertEqual(self.gate()[0], 0)

    def test_a_row_that_is_not_done_is_unmet_and_not_called_stale(self):
        self.tracker(state="partial")
        self.words(NEW)
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertIn("1 goal(s) unmet: B1-R4", said)
        self.assertNotIn("before its words changed", said)

    def test_a_shallow_specification_is_refused(self):
        self.tracker()
        self.words(NEW)
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", f"file://{pathlib.Path.cwd()}", "checkouts/spec"],
            check=True,
            capture_output=True,
        )
        self.manifest("0.1.0")
        code, said = run_main(
            gate,
            [
                "--manifest",
                "70-operations/versions/0.1.0.toml",
                "--repo",
                "lf=checkouts/lf",
                "--words",
                "checkouts/spec",
            ],
        )
        self.assertEqual(code, 2)
        self.assertIn("the specification is a shallow clone", said)


class ReadAgain(History):
    def setUp(self):
        super().setUp()
        self.tracker()
        self.words(NEW)

    def test_an_entry_naming_what_was_read_settles_it(self):
        self.entry()
        self.assertEqual(self.gate()[0], 0)

    def test_it_stops_counting_once_the_words_change_again(self):
        self.entry()
        self.words(NEW.replace("the door", "every door"))
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertIn("B1-R4: lf records it done", said)

    def test_an_entry_that_names_nothing_read_is_refused(self):
        for change in ({"read": None}, {"read": " "}, {"why": None}, {"by": "somebody"}):
            with self.subTest(change=change):
                self.entry(**change)
                code, said = self.gate()
                self.assertEqual(code, 1)
                self.assertIn("each with something in it", said)

    def test_what_was_read_has_to_be_there(self):
        for read in ("f::another_test", "nowhere.rs", "../../10-functional/b1.md"):
            with self.subTest(read=read):
                self.entry(read=read)
                code, said = self.gate()
                self.assertEqual(code, 1)
                self.assertIn(f"lf holds no {read}, so nothing was read", said)

    def test_an_entry_for_a_repository_nobody_searches_settles_nothing(self):
        self.entry(repo="elsewhere")
        self.assertEqual(self.gate()[0], 1)


class TheReport(History):
    ARGS = ("--repo", "lf=checkouts/lf")

    def version(self, name, status="planned"):
        self.manifest(name, status=status)
        path = pathlib.Path(f"70-operations/versions/{name}.toml")
        path.write_text(path.read_text(encoding="utf-8") + 'satisfied_in = ["lf", "gone"]\n', encoding="utf-8")

    def test_it_asks_of_the_version_after_the_last_released_one(self):
        self.tracker()
        self.words(NEW)
        self.version("0.9.0", status="released")
        self.version("0.10.0")
        self.version("0.11.0")
        code, said = run_main(stale_done, self.ARGS)
        self.assertEqual(code, 0)
        self.assertIn("## Done in 0.10.0, on a row older than its words", said)
        self.assertIn("- B1-R4: lf records it done", said)

    def test_it_says_so_where_there_is_nothing(self):
        self.tracker()
        self.version("0.10.0")
        self.assertIn("Nothing.", run_main(stale_done, self.ARGS)[1])

    def test_it_says_so_where_no_version_waits(self):
        self.version("0.9.0", status="released")
        code, said = run_main(stale_done, self.ARGS)
        self.assertEqual(code, 0)
        self.assertIn("No version is waiting", said)

    def test_a_tracker_it_cannot_read_is_an_answer_it_does_not_have(self):
        self.tracker()
        self.version("0.10.0")
        pathlib.Path("checkouts/lf/status.toml").write_text("requirement = [", encoding="utf-8")
        self.assertEqual(run_main(stale_done, self.ARGS)[0], 2)


class Before(History):
    """What a tracker held at a moment, where it held nothing that can be read."""

    def test_no_history_no_tracker_and_a_broken_one_hold_no_rows(self):
        lf = pathlib.Path("checkouts/lf")
        self.commit("checkouts/lf", "f", "x")
        self.assertEqual(stale_done.rows_at(lf, 1), {})
        self.assertEqual(stale_done.rows_at(lf, self.clock), {})
        self.commit("checkouts/lf", "status.toml", "requirement = [")
        self.assertEqual(stale_done.rows_at(lf, self.clock), {})


class TheWorkflows(unittest.TestCase):
    """The gate asks nothing it is not handed, so each run of it hands the words over."""

    def test_every_run_of_the_gate_reads_the_words_with_their_history(self):
        for name in ("execute-version", "prerelease-version", "state"):
            text = (HERE.parent / ".github/workflows" / f"{name}.yml").read_text(encoding="utf-8")
            with self.subTest(workflow=name):
                self.assertEqual(text.count("scripts/gate.py --manifest"), text.count("--words ."))
                self.assertIn("fetch-depth: 0", text)

    def test_the_nightly_report_asks_it_of_every_repository(self):
        text = (HERE.parent / ".github/workflows/state.yml").read_text(encoding="utf-8")
        self.assertIn('scripts/stale_done.py "${repos[@]}" >> STATE.md', text)


if __name__ == "__main__":
    unittest.main()
