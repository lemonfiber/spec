#!/usr/bin/env python3
"""The report of where every goal stands says what the sources say — OPS-R76, OPS-R77.

Each verdict is driven from the state that earns it: a goal cited and recorded
done is met, cited and recorded nowhere is unmarked, recorded and cited nowhere
is uncited, cited by an open pull request is claimed — a draft one included —
and touched by nothing is open; a row recording it `partial` or `open` in any
searched repository holds it open, and names that repository. Then the reading that makes the report safe to
run against sibling checkouts: it reads a revision, never a working tree, so a
tracker edited and not committed changes nothing. Then what it cannot read: a
repository with no tracker, an unreadable one, a shallow clone, no checkout given
or a revision that is not there is named, and its goals read unknown unless
another repository shows them met. And the refusals: a manifest asked for that is
not there, a spec that is no checkout, a pull request file that is not JSON.

Stdlib unittest. Real git repositories in a temporary directory, because what is
read — a commit message, a file at a revision — is what a patched reader would
stop testing.
Run:  python3 scripts/test_goals.py
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import goals  # noqa: E402

LEGACY_HEADER = "| Deliverable | Spec | Status | Landing |\n|---|---|---|---|\n"


def run_main(argv):
    out = io.StringIO()
    saved = sys.argv
    sys.argv = ["goals.py", *argv]
    try:
        with contextlib.redirect_stdout(out):
            code = goals.main()
    finally:
        sys.argv = saved
    return code, out.getvalue()


class Train(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cwd = os.getcwd()
        os.chdir(self.tmp)
        pathlib.Path("70-operations/versions").mkdir(parents=True)
        self.manifest("0.2.0", "planned", ["A1-R1", "A1-R2", "A1-R3", "A1-R4", "A1-R5"], ["core", "app"])
        self.manifest("0.1.0", "released", ["A1-R9"], ["core"])
        (pathlib.Path("70-operations/versions") / "TEMPLATE.toml").write_text(
            'version = "X"\ngoals = []\n', encoding="utf-8"
        )
        self.repo(".", "Spec: GOV-R12")
        self.repo("core", "Spec: A1-R1, A1-R2")
        self.repo("app", "Spec: A1-R4")
        self.commit("app", "status.toml", "", "Spec: GOV-R12")
        self.commit("core", "status.toml", "", "Spec: GOV-R12")

    def tearDown(self):
        os.chdir(self.cwd)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def manifest(self, version, status, goal_ids, searched):
        listed = ", ".join(f'"{g}"' for g in goal_ids)
        where = ", ".join(f'"{r}"' for r in searched)
        pathlib.Path(f"70-operations/versions/{version}.toml").write_text(
            f'version = "{version}"\nstatus = "{status}"\nrepos = ["core"]\n'
            f"satisfied_in = [{where}]\ngoals = [{listed}]\n",
            encoding="utf-8",
        )

    def git(self, path, *args):
        return subprocess.run(
            ["git", "-C", path, *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    def repo(self, path, trailer):
        subprocess.run(["git", "init", "-q", path], check=True, capture_output=True)
        self.git(path, "config", "commit.gpgsign", "false")
        self.git(path, "config", "user.email", "t@t")
        self.git(path, "config", "user.name", "t")
        self.commit(path, "README", "x", trailer)

    def commit(self, path, name, text, trailer="Spec: GOV-R12"):
        (pathlib.Path(path) / name).write_text(text, encoding="utf-8")
        self.git(path, "add", name)
        self.git(path, "commit", "-q", "-m", f"feat: {name}", "-m", trailer)
        return self.git(path, "rev-parse", "HEAD")

    def checkouts(self):
        return ["--checkout", "core=core", "--checkout", "app=app"]

    def report(self, *extra):
        code, said = run_main([*self.checkouts(), "--json", "state.json", *extra])
        self.assertEqual(code, 0, said)
        data = json.loads(pathlib.Path("state.json").read_text(encoding="utf-8"))
        return {g["id"]: g for v in data["versions"] for g in v["goals"]}, data


class WhatAReaderIsTold(Train):
    def test_a_released_version_is_one_line_on_the_page(self):
        code, said = run_main([*self.checkouts(), "--markdown", "STATE.md"])
        self.assertEqual(code, 0, said)
        page = pathlib.Path("STATE.md").read_text(encoding="utf-8")
        self.assertIn("## 0.2.0 — planned", page)
        self.assertNotIn("## 0.1.0", page)
        self.assertIn("| 0.1.0 | released | 0 of 1 |", page)

    def test_the_format_the_sources_and_when(self):
        _, data = self.report()
        self.assertEqual(data["format"], goals.FORMAT)
        self.assertEqual(
            data["sources"],
            {
                "spec": self.git(".", "rev-parse", "HEAD"),
                "core": self.git("core", "rev-parse", "HEAD"),
                "app": self.git("app", "rev-parse", "HEAD"),
            },
        )
        self.assertRegex(data["generated_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertIsNone(data["versions"][0]["milestone"])

    def test_a_spec_that_is_no_checkout_is_refused(self):
        shutil.rmtree(".git")
        code, said = run_main([*self.checkouts(), "--json", "state.json"])
        self.assertEqual(code, 2)
        self.assertIn("spec:", said)
        self.assertFalse(pathlib.Path("state.json").exists())


class EachVerdictFromTheStateThatEarnsIt(Train):
    def test_the_five_verdicts(self):
        self.commit(
            "core",
            "status.toml",
            '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
            '[[requirement]]\nid = "A1-R3"\nstate = "done"\nevidence = ["README"]\n'
            '[[requirement]]\nid = "A1-R5"\nstate = "partial"\n'
            '[[requirement]]\nid = "Z9-R9"\nstate = "done"\nevidence = ["README"]\n',
        )
        prs = {
            "app": [
                {
                    "number": 7,
                    "url": "https://x/7",
                    "isDraft": True,
                    "body": "",
                    "commits": [{"message": "feat: x\n\nSpec: A1-R5"}],
                },
                {"number": 8, "url": "https://x/8", "isDraft": False, "body": "Spec: A1-R1", "commits": None},
            ]
        }
        pathlib.Path("prs.json").write_text(json.dumps(prs), encoding="utf-8")
        found, data = self.report("--prs", "prs.json")
        verdicts = {ident: g["verdict"] for ident, g in found.items()}
        self.assertEqual(
            verdicts,
            {
                "A1-R1": "met",
                "A1-R2": "unmarked",
                "A1-R3": "uncited",
                "A1-R4": "unmarked",
                "A1-R5": "claimed",
                "A1-R9": "open",
            },
        )
        self.assertEqual(found["A1-R5"]["partial_in"], ["core"])
        self.assertTrue(found["A1-R5"]["claims"][0]["draft"])
        self.assertEqual(
            [(v["version"], v["status"]) for v in data["versions"]],
            [("0.1.0", "released"), ("0.2.0", "planned")],
            "a released version is on the report, with its goals",
        )

    def test_a_row_in_another_state_in_any_searched_repository_holds_it_open(self):
        landing = self.git("core", "rev-parse", "HEAD")
        self.commit(
            "core",
            "status.toml",
            '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
            '[[requirement]]\nid = "A1-R2"\nstate = "done"\nevidence = ["README"]\n'
            f'[[requirement]]\nid = "A1-R3"\nstate = "done"\nevidence = ["README"]\nlanded = "{landing}"\n'
            '[[requirement]]\nid = "A1-R5"\nstate = "partial"\n',
        )
        self.commit(
            "app",
            "status.toml",
            '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
            '[[requirement]]\nid = "A1-R2"\nstate = "partial"\n'
            '[[requirement]]\nid = "A1-R3"\nstate = "open"\n'
            '[[requirement]]\nid = "A1-R4"\nstate = "partial"\n'
            '[[requirement]]\nid = "A1-R5"\nstate = "done"\nevidence = ["README"]\n',
        )
        found, _ = self.report()
        said = {ident: (g["verdict"], g["done_in"], g["held_in"]) for ident, g in found.items() if ident != "A1-R9"}
        self.assertEqual(
            said,
            {
                "A1-R1": ("met", ["core", "app"], []),
                "A1-R2": ("unmarked", ["core"], ["app"]),
                "A1-R3": ("unmarked", ["core"], ["app"]),
                "A1-R4": ("unmarked", [], ["app"]),
                "A1-R5": ("uncited", ["app"], ["core"]),
            },
        )
        self.assertEqual(found["A1-R2"]["partial_in"], ["app"])
        self.assertEqual(found["A1-R3"]["partial_in"], [], "an open row holds it and is not partial")
        run_main([*self.checkouts(), "--markdown", "STATE.md"])
        page = pathlib.Path("STATE.md").read_text(encoding="utf-8")
        self.assertIn("| Goal | Done in | Held open by |", page)
        self.assertIn("| A1-R2 | core | app |", page)

    def test_a_repository_with_a_share_and_no_row_holds_it_open(self):
        path = pathlib.Path("70-operations/versions/0.2.0.toml")
        path.write_text(
            path.read_text(encoding="utf-8") + '[shares]\nA1-R1 = ["core", "app"]\n', encoding="utf-8"
        )
        row = '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
        self.commit("core", "status.toml", row)
        found, _ = self.report()
        self.assertEqual((found["A1-R1"]["verdict"], found["A1-R1"]["missing_in"]), ("unmarked", ["app"]))
        run_main([*self.checkouts(), "--markdown", "STATE.md"])
        self.assertIn("| A1-R1 | core | app (no row) |", pathlib.Path("STATE.md").read_text(encoding="utf-8"))
        self.commit("app", "status.toml", row)
        found, _ = self.report()
        self.assertEqual((found["A1-R1"]["verdict"], found["A1-R1"]["missing_in"]), ("met", []))

    def test_a_row_naming_where_it_landed_stands_for_a_citation(self):
        sha = self.git("core", "rev-parse", "HEAD")
        self.commit(
            "core",
            "status.toml",
            f'[[requirement]]\nid = "A1-R3"\nstate = "done"\nevidence = ["README"]\nlanded = "{sha}"\n'
            '[[requirement]]\nid = "A1-R2"\nstate = "done"\nevidence = ["README"]\nlanded = "deadbeef"\n',
        )
        found, _ = self.report()
        self.assertEqual(found["A1-R3"]["verdict"], "met")
        self.assertEqual(found["A1-R2"]["landed_in"], [], "a commit the history lacks is nothing")

    def test_the_binary_markdown_tracker_is_read_while_it_is_kept(self):
        self.commit(
            "core",
            "IMPLEMENTATION-STATUS.md",
            LEGACY_HEADER + "| x | `A1-R2` | ✅ | landed in `abc1234` |\n| x | `A1-R4` | ☐ | y |\n",
        )
        self.commit("core", "status.toml", '[[milestone]]\nname = "M1"\n')
        found, _ = self.report()
        self.assertEqual(found["A1-R2"]["verdict"], "met")
        self.assertEqual(found["A1-R4"]["verdict"], "unmarked")

    def test_a_tracker_split_by_feature_is_read_whole(self):
        self.git("core", "rm", "-q", "status.toml")
        (pathlib.Path("core") / "status").mkdir()
        self.commit(
            "core",
            "status/A1.toml",
            'requirement = [{ id = "A1-R2", state = "done", evidence = ["README"] }]\n',
        )
        found, _ = self.report()
        self.assertEqual(found["A1-R2"]["verdict"], "met")

    def test_a_working_tree_edit_changes_nothing(self):
        (pathlib.Path("core") / "status.toml").write_text(
            '[[requirement]]\nid = "A1-R2"\nstate = "done"\nevidence = ["README"]\n', encoding="utf-8"
        )
        found, _ = self.report("--ref", "HEAD")
        self.assertEqual(found["A1-R2"]["verdict"], "unmarked")


class ThePage(Train):
    def test_markdown_groups_by_verdict_and_folds_what_is_met(self):
        self.commit(
            "core", "status.toml", '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
        )
        for n in range(5):
            self.commit("app", f"f{n}", "x", "Spec: A1-R4")
        code, page = run_main([*self.checkouts(), "--version", "0.2.0"])
        self.assertEqual(code, 0)
        self.assertIn("## 0.2.0 — planned", page)
        self.assertIn("5 goals: 2 unmarked, 2 open, 1 met.", page)
        self.assertIn("<details><summary>Met</summary>", page)
        self.assertIn("and 3 more", page)

    def test_both_files_are_written_when_asked(self):
        code, said = run_main([*self.checkouts(), "--markdown", "STATE.md", "--json", "s.json"])
        self.assertEqual((code, said), (0, ""))
        self.assertTrue(pathlib.Path("STATE.md").read_text(encoding="utf-8").startswith("# Where"))


class Refusals(Train):
    def assert_refused(self, argv, words):
        code, said = run_main(argv)
        self.assertEqual(code, 2)
        self.assertIn(words, said)

    def test_a_checkout_that_is_not_name_equals_path(self):
        self.assert_refused(["--checkout", "core"], "name=path")

    def test_a_version_with_no_manifest(self):
        self.assert_refused([*self.checkouts(), "--version", "9.9.9"], "no manifest for 9.9.9")

    def test_a_ref_git_would_read_as_an_option(self):
        self.assert_refused([*self.checkouts(), "--ref=--output=x"], "is not a revision")

    def test_git_is_handed_no_option_but_its_own(self):
        for value in ("--output=x", "-c", "", "ref with space"):
            with self.subTest(value=value), self.assertRaises(goals.Unread):
                goals.git(pathlib.Path("."), "log", value)
        self.assertEqual(goals.argument("main:status/0.1.0.toml"), "main:status/0.1.0.toml")
        self.assertEqual(goals.argument("--end-of-options"), "--end-of-options")

    def test_a_pull_request_file_that_is_not_json(self):
        pathlib.Path("prs.json").write_text("{", encoding="utf-8")
        self.assert_refused([*self.checkouts(), "--prs", "prs.json"], "::error::")


class WhatCouldNotBeRead(Train):
    """A repository that cannot be read is named, its goals read unknown unless
    another shows them met, and the report is still written."""

    def degraded(self, argv=None):
        code, said = run_main([*(argv or self.checkouts()), "--json", "state.json", "--markdown", "STATE.md"])
        self.assertEqual(code, 0, said)
        data = json.loads(pathlib.Path("state.json").read_text(encoding="utf-8"))
        found = {g["id"]: g["verdict"] for v in data["versions"] for g in v["goals"]}
        unread = {u["repo"]: u["reason"] for u in data["unread"]}
        return found, unread, data, said

    def test_a_readable_report_names_nothing_unread(self):
        _, unread, _, said = self.degraded()
        self.assertEqual(unread, {})
        self.assertNotIn("Not read", pathlib.Path("STATE.md").read_text(encoding="utf-8"))
        self.assertEqual(said, "")

    def test_a_repository_keeping_no_tracker(self):
        self.commit(
            "core", "status.toml", '[[requirement]]\nid = "A1-R1"\nstate = "done"\nevidence = ["README"]\n'
        )
        self.git("app", "rm", "-q", "status.toml")
        self.git("app", "commit", "-q", "-m", "chore: gone", "-m", "Spec: GOV-R12")
        found, unread, _, said = self.degraded()
        self.assertIn("app keeps no tracker", unread["app"])
        self.assertIn("::warning::app was not read", said)
        self.assertEqual(found["A1-R1"], "met", "met where it could be read is met")
        self.assertEqual(found["A1-R2"], "unknown", "the unread repository may record it done")
        self.assertEqual(found["A1-R9"], "open", "a version not searched there is unaffected")
        page = pathlib.Path("STATE.md").read_text(encoding="utf-8")
        self.assertIn("## Not read", page)
        self.assertIn("- **app**: app keeps no tracker", page)
        self.assertIn("### Unknown", page)

    def test_an_unreadable_tracker_adds_no_citation_either(self):
        self.commit("core", "status.toml", "[[requirement]\n")
        prs = {
            "core": [
                {"number": 3, "url": "https://x/3", "isDraft": True, "body": "Spec: A1-R9", "commits": []}
            ]
        }
        pathlib.Path("prs.json").write_text(json.dumps(prs), encoding="utf-8")
        found, unread, data, _ = self.degraded([*self.checkouts(), "--prs", "prs.json"])
        self.assertIn("status.toml", unread["core"])
        self.assertEqual(found["A1-R9"], "unknown", "a claim does not say a goal is not met")
        cited = {g["id"]: g["cited_in"] for v in data["versions"] for g in v["goals"]}
        self.assertEqual(cited["A1-R1"], [])

    def test_a_repository_searched_with_no_checkout(self):
        found, unread, data, _ = self.degraded(["--checkout", "core=core"])
        self.assertEqual(unread, {"app": "app: no checkout of it was given"})
        self.assertEqual(found["A1-R1"], "unknown")
        self.assertEqual(found["A1-R9"], "open")
        self.assertNotIn("app", data["sources"])

    def test_a_shallow_clone(self):
        shutil.move("app", "app-origin")
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", f"file://{pathlib.Path('app-origin').resolve()}", "app"],
            check=True,
            capture_output=True,
        )
        self.commit("app-origin", "later", "x")
        _, unread, _, _ = self.degraded()
        self.assertIn("shallow clone", unread["app"])

    def test_a_ref_that_is_not_there(self):
        found, unread, data, _ = self.degraded([*self.checkouts(), "--ref", "nowhere"])
        self.assertEqual(sorted(unread), ["app", "core"])
        self.assertIn("`nowhere` names no commit", unread["core"])
        self.assertEqual(set(found.values()), {"unknown"})
        self.assertEqual(list(data["sources"]), ["spec"])


if __name__ == "__main__":
    unittest.main()
