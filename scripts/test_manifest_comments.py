#!/usr/bin/env python3
"""A manifest comment that says how far a goal has got is refused — OPS-R79.

The word list is narrow because the same words have other uses a manifest needs,
so both halves are driven: each state a sentence can claim for a requirement is
refused, and each ordinary use of those words — what a thing is built on, a
sentence that names no requirement, a word that is not a predicate — passes.
Stdlib unittest. Run:  python3 scripts/test_manifest_comments.py
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_manifest_comments as lint  # noqa: E402

#: The line naming the page of 0.2.0.
POINTER = f"# {lint.named('0.2.0')}\n"


def words(comment: str) -> list[str]:
    text = "".join(f"# {line}\n" for line in comment.splitlines()) + 'version = "0.1.0"\n'
    return [claim[1] for claim in lint.claims(lint.blocks(text))]


class ItRefusesAStateClaimedForARequirement(unittest.TestCase):
    def test_each_word_on_the_list(self):
        self.assertEqual(words("`A1-R1` is built."), ["is built"])
        self.assertEqual(words("`A1-R1` and `A1-R2` are met by the E2 work."), ["are met"])
        self.assertEqual(words("`ARCH-R9` and `ARCH-R10` are not met."), ["are not met"])
        self.assertEqual(words("`ARCH-R5` is part met in the core."), ["is part met"])
        self.assertEqual(words("`C1-R1` is done."), ["is done"])
        self.assertEqual(words("`C1-R1` is partial."), ["is partial"])
        self.assertEqual(words("`C1-R1` is already built in two places."), ["is already built"])
        self.assertEqual(words("`E2-R10` landed in `abc1234`."), ["landed in"])

    def test_a_sentence_wrapped_across_lines_is_read_whole(self):
        text = "# `A1-R1` and `A1-R2`\n# are\n# built.\n"
        self.assertEqual(lint.claims(lint.blocks(text)), [(2, "are built", "`A1-R1` and `A1-R2` are built.")])

    def test_a_long_sentence_is_quoted_short(self):
        long = "`A1-R1` is built, " + "and so on " * 30 + "end."
        quoted = lint.claims(lint.blocks(f"# {long}\n"))[0][2]
        self.assertTrue(quoted.endswith("…"))
        self.assertLessEqual(len(quoted), lint.QUOTED + 1)


class ItPassesTheOtherUsesOfThoseWords(unittest.TestCase):
    def test_what_a_thing_is_built_on(self):
        self.assertEqual(words("`F9-R2` and `F9-R5` are built on the contract."), [])
        self.assertEqual(words("Setup from the web (`G1-R14`) is built against the source."), [])
        self.assertEqual(words("`A1-R1` is built from the manifest."), [])

    def test_a_sentence_naming_no_requirement(self):
        self.assertEqual(words("The web surface is where these are built, so it is searched."), [])

    def test_a_word_that_is_not_a_predicate(self):
        self.assertEqual(words("`L3-R1` to `L3-R8` are the image, built by the release."), [])

    def test_the_next_sentence_does_not_borrow_an_identifier(self):
        self.assertEqual(words("`A1-R1` is here. The web surface is where these are built."), [])


class TheCommandLine(unittest.TestCase):
    def run_on(self, files):
        root = pathlib.Path(tempfile.mkdtemp())
        versions = root / lint.VERSIONS
        versions.mkdir(parents=True)
        for name, text in files.items():
            (versions / name).parent.mkdir(parents=True, exist_ok=True)
            (versions / name).write_text(text, encoding="utf-8")
        out = io.StringIO()
        saved = sys.argv
        sys.argv = ["check_manifest_comments.py", "--root", str(root)]
        try:
            with contextlib.chdir(root), contextlib.redirect_stdout(out):
                code = lint.main()
        finally:
            sys.argv = saved
        return code, out.getvalue()

    def test_a_root_outside_the_working_directory_is_refused(self):
        outside, out, saved = tempfile.mkdtemp(), io.StringIO(), sys.argv
        sys.argv = ["check_manifest_comments.py", "--root", outside]
        try:
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as refused:
                lint.main()
        finally:
            sys.argv = saved
        self.assertEqual(refused.exception.code, 2)
        self.assertIn("escapes the working directory", out.getvalue())

    def test_a_clean_train_passes(self):
        code, said = self.run_on({"0.1.0.toml": '# `A1-R1` asks for a form.\nversion = "0.1.0"\n'})
        self.assertEqual(code, 0)
        self.assertIn("1 manifests and 0 pages say why", said)

    def test_a_claim_is_named_with_its_file_and_line_and_where_it_belongs(self):
        code, said = self.run_on({"0.1.0.toml": 'version = "0.1.0"\n\n# `A1-R1` is built.\n'})
        self.assertEqual(code, 1)
        self.assertIn('0.1.0.toml:3: "is built"', said)
        self.assertIn("status.toml (OPS-R79)", said)

    def planned(self, comments, page="`A1-R1` asks for a form.\n", status="planned"):
        """A run on 0.2.0 in `status`, with `comments` above its fields and `page` beside it."""
        files = {"0.2.0.toml": comments + f'version = "0.2.0"\nstatus = "{status}"\ngoals = []\n'}
        if page is not None:
            files["0.2.0-why.md"] = page
        return self.run_on(files)

    def test_a_planned_manifest_keeps_its_count_its_page_and_what_writes_the_pins(self):
        for count in (
            "# 3 goals.\n",
            "# 3 goals, seeded from the roadmap milestone this version serves;\n# frozen at stage-version (OPS-R30).\n",
            "# 3 goals, seeded from the roadmap milestones this version serves;\n#\n",
            "# [pins] is written by release-finalize at publish (OPS-R35); left out while planned.\n",
            "",
        ):
            code, said = self.planned(count + POINTER)
            self.assertEqual(code, 0, said)
        self.assertIn("1 manifests and 1 pages say why", said)

    def test_a_reason_left_in_a_manifest_not_yet_released_is_refused(self):
        for status in ("planned", "staged", "in_progress", "releasable"):
            code, said = self.planned("# `A1-R1` asks for a form.\n" + POINTER, status=status)
            self.assertEqual(code, 1)
            self.assertIn('versions/0.2.0.toml:1: "`A1-R1` asks for a form." is a comment of its own', said)
            self.assertIn("0.2.0-why.md", said)

    def test_a_reason_behind_the_count_on_its_line_is_refused(self):
        code, said = self.planned("# 3 goals. `A1-R1` asks for a form.\n" + POINTER)
        self.assertEqual(code, 1)
        self.assertIn("is a comment of its own", said)

    def test_a_planned_manifest_naming_no_page_or_another_versions_is_refused(self):
        for comments in ("", POINTER.replace("0.2.0", "0.3.0")):
            code, said = self.planned(comments)
            self.assertEqual(code, 1)
            self.assertIn("no comment line reads", said)

    def test_a_page_that_is_not_there_is_refused(self):
        code, said = self.planned(POINTER, page=None)
        self.assertEqual(code, 1)
        self.assertIn("0.2.0-why.md is not there", said)

    def test_a_released_manifest_keeps_its_reasons_as_comments(self):
        for status in ("released", "yanked"):
            code, said = self.planned("# `A1-R1` asks for a form.\n", page=None, status=status)
            self.assertEqual(code, 0, said)

    def test_a_comment_after_a_value_is_refused_but_for_the_milestones_name(self):
        roadmap = {"../../00-overview/roadmap.md": "## M1 — Ecosystem glue\n"}
        for line, code in (
            ('milestone = "M1"   # Ecosystem glue\n', 0),
            ('milestone = "M1"   # `A1-R1` asks for a form.\n', 1),
            ('milestone = "M2"   # Ecosystem glue\n', 1),
            ('repos = ["a"] # Ecosystem glue\n', 1),
            ("repos = [\n  'a', # `A1-R1` asks for a form.\n]\n", 1),
            ('note = "a # in a string"\n', 0),
            ("note = 'a # in a string'\n", 0),
        ):
            files = {"0.2.0.toml": POINTER + line + 'status = "planned"\n', "0.2.0-why.md": "Why.\n"}
            came, said = self.run_on(files | roadmap)
            self.assertEqual(came, code, line + said)
            self.assertEqual("stands after a value" in said, code == 1)

    def test_a_released_manifest_keeps_a_comment_after_a_value(self):
        code, said = self.run_on({"0.1.0.toml": 'status = "released" # `A1-R1` asks for a form.\n'})
        self.assertEqual(code, 0, said)

    def test_the_template_is_read_as_an_example(self):
        code, said = self.run_on({"TEMPLATE.toml": '# Copy this.\nversion = "0.0.0"\nstatus = "planned"\n'})
        self.assertEqual(code, 0, said)

    def test_a_claim_on_a_page_is_named_with_its_line(self):
        page = "# Why\n\n- `A1-R1` asks for a form.\n- `A1-R2` and `A1-R3`\n  are built.\n"
        code, said = self.planned(POINTER, page=page)
        self.assertEqual(code, 1)
        self.assertIn('0.2.0-why.md:5: "are built"', said)

    def test_one_item_does_not_borrow_an_identifier_from_the_one_before(self):
        code, said = self.planned(POINTER, page="- `A1-R1` asks for a form\n- The web is where these are built.\n")
        self.assertEqual(code, 0, said)

    def test_no_manifests_is_not_a_pass(self):
        code, said = self.run_on({})
        self.assertEqual(code, 2)
        self.assertIn("no manifests", said)


if __name__ == "__main__":
    unittest.main()
