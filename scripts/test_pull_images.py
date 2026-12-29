#!/usr/bin/env python3
"""Pulling the images a workflow names: each one in turn, stopping at the first that could
not be, and saying whether what was named or the registry stopped it.

Run:  python3 scripts/test_pull_images.py
"""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

import imagetools
import pull_images

ONE = "ghcr.io/lemonfiber/fence:v0.18.0"
TWO = "ghcr.io/lemonfiber/door:v0.18.0"


class Main(unittest.TestCase):
    def ran(self, argv: list[str], *answers: str | Exception, given: str = "") -> tuple[int, list, str]:
        said = io.StringIO()
        with (
            mock.patch.object(imagetools, "pulled", side_effect=list(answers)) as pulled,
            mock.patch("sys.stdin", io.StringIO(given)),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(said),
        ):
            code = pull_images.main(argv)
        return code, [call.args[0] for call in pulled.call_args_list], said.getvalue()

    def test_every_image_named_is_pulled(self):
        self.assertEqual(self.ran([ONE, TWO], ONE, TWO), (0, [ONE, TWO], ""))

    def test_they_are_read_from_standard_input_where_a_dash_says_so(self):
        self.assertEqual(self.ran(["-"], ONE, TWO, given=f"{ONE}\n{TWO}\n"), (0, [ONE, TWO], ""))

    def test_none_on_standard_input_is_nothing_to_pull(self):
        self.assertEqual(self.ran(["-"]), (0, [], ""))

    def test_the_first_that_could_not_be_pulled_ends_it(self):
        for why in (imagetools.Absent("not found"), imagetools.Unanswered("did not answer")):
            with self.subTest(why=why):
                self.assertEqual(self.ran([ONE, TWO], why), (1, [ONE], f"::error::{why}\n"))

    def test_what_is_no_reference_is_usage(self):
        self.assertEqual(self.ran(["caddy"], imagetools.Unfit("no")), (2, ["caddy"], "::error::no\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
