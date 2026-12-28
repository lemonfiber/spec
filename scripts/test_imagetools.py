#!/usr/bin/env python3
"""Asking a registry through `docker buildx imagetools inspect`: a registry is called
empty only where it says so, and one that did not answer is asked again before the
reference could not be checked.

Run:  python3 scripts/test_imagetools.py
"""

from __future__ import annotations

import subprocess
import unittest
from unittest import mock

import imagetools

REFERENCE = "ghcr.io/lemonfiber/fence:v0.18.0"
DESCRIPTOR = '{"digest": "sha256:' + "a" * 64 + '"}\n'
HELD = subprocess.CompletedProcess([], 0, stdout=DESCRIPTOR, stderr="")
ABSENT = subprocess.CompletedProcess([], 1, stdout="", stderr=f"ERROR: {REFERENCE}: not found\n")
LIMITED = subprocess.CompletedProcess(
    [], 1, stdout="", stderr="ERROR: unexpected status: 429 Too Many Requests\n"
)
SILENT = subprocess.CompletedProcess([], 1, stdout="", stderr="")


class Manifest(unittest.TestCase):
    def asked(self, *answers: subprocess.CompletedProcess) -> tuple[str | Exception, int, list]:
        with (
            mock.patch.object(imagetools.subprocess, "run", side_effect=list(answers)) as run,
            mock.patch.object(imagetools.time, "sleep") as sleep,
        ):
            try:
                said: str | Exception = imagetools.manifest(REFERENCE)
            except (imagetools.Absent, imagetools.Unanswered) as why:
                said = why
        return said, run.call_count, [call.args[0] for call in sleep.call_args_list]

    def test_what_the_registry_holds_is_its_descriptor(self):
        self.assertEqual(self.asked(HELD), (DESCRIPTOR, 1, []))

    def test_a_reference_the_registry_holds_none_of_is_absent_at_once(self):
        said, asked, waits = self.asked(ABSENT)
        self.assertIsInstance(said, imagetools.Absent)
        self.assertEqual((str(said), asked, waits), (f"ERROR: {REFERENCE}: not found", 1, []))

    def test_a_rate_limit_that_lifts_is_asked_again(self):
        self.assertEqual(self.asked(LIMITED, HELD), (DESCRIPTOR, 2, [imagetools.FIRST_WAIT_S]))

    def test_a_registry_that_never_answers_could_not_be_checked(self):
        said, asked, waits = self.asked(*[LIMITED] * imagetools.ATTEMPTS)
        self.assertIsInstance(said, imagetools.Unanswered)
        self.assertEqual(
            str(said),
            f"{REFERENCE} could not be checked: its registry did not answer in {imagetools.ATTEMPTS} "
            "attempts (ERROR: unexpected status: 429 Too Many Requests)",
        )
        self.assertEqual(asked, imagetools.ATTEMPTS)
        self.assertEqual(
            waits, [imagetools.FIRST_WAIT_S * imagetools.BACKOFF**at for at in range(imagetools.ATTEMPTS - 1)]
        )

    def test_a_failure_that_says_nothing_names_its_exit(self):
        said, _, _ = self.asked(*[SILENT] * imagetools.ATTEMPTS)
        self.assertIn(f"in {imagetools.ATTEMPTS} attempts (exit 1)", str(said))

    def test_raw_asks_for_what_the_registry_holds_as_it_holds_it(self):
        with mock.patch.object(imagetools.subprocess, "run", return_value=HELD) as run:
            self.assertEqual(imagetools.raw(REFERENCE), DESCRIPTOR)
        self.assertEqual(
            run.call_args.args[0], ["docker", "buildx", "imagetools", "inspect", REFERENCE, "--raw"]
        )

    def test_a_reference_that_could_read_as_an_option_never_reaches_docker(self):
        for reference in ("-o", "--output=x", "ghcr.io/a/b", "ghcr.io/a/b:--x", "ghcr.io/a/b@sha256:zz"):
            with (
                self.subTest(reference=reference),
                mock.patch.object(imagetools.subprocess, "run") as run,
                self.assertRaises(imagetools.Unfit),
            ):
                imagetools.manifest(reference)
            run.assert_not_called()


class Pulled(unittest.TestCase):
    """An image is taken as a registry is asked: again where the registry puts it off, for
    at least as long as it names, and never again where it says it holds none."""

    PINNED = "ghcr.io/lemonfiber/fence@sha256:" + "a" * 64
    HELD = subprocess.CompletedProcess([], 0, stdout=PINNED + "\n", stderr="")

    def pulled(self, *answers: subprocess.CompletedProcess) -> tuple[str | Exception, list, list]:
        with (
            mock.patch.object(imagetools.subprocess, "run", side_effect=list(answers)) as run,
            mock.patch.object(imagetools.time, "sleep") as sleep,
        ):
            try:
                said: str | Exception = imagetools.pulled(self.PINNED)
            except (imagetools.Absent, imagetools.Unanswered) as why:
                said = why
        return said, [call.args[0] for call in run.call_args_list], [call.args[0] for call in sleep.call_args_list]

    @staticmethod
    def put_off(named: str) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(
            [], 1, stdout="", stderr=f"error from registry: retry-after: {named}, allowed: 44000/minute\n"
        )

    def test_it_is_pulled_once_where_the_registry_answers(self):
        self.assertEqual(
            self.pulled(self.HELD), (self.PINNED + "\n", [["docker", "pull", "--quiet", self.PINNED]], [])
        )

    def test_a_pull_put_off_is_asked_again_after_at_least_the_wait_the_registry_names(self):
        for named, waited in (
            ("157.237µs", imagetools.FIRST_WAIT_S),
            ("129.044\u03bcs", imagetools.FIRST_WAIT_S),
            ("250ms", imagetools.FIRST_WAIT_S),
            ("30s", 30),
            ("1m3s", 63),
            ("40", 40),
            ("1h", imagetools.LONGEST_WAIT_S),
            ("soon", imagetools.FIRST_WAIT_S),
            ("30fortnights", imagetools.FIRST_WAIT_S),
            ("30s30", 60),
            ("30s-ish", 30),
            ("30s_30s", imagetools.FIRST_WAIT_S),
        ):
            with self.subTest(named=named):
                said, asked, waits = self.pulled(self.put_off(named), self.HELD)
                self.assertEqual((said, len(asked), waits), (self.PINNED + "\n", 2, [waited]))

    def test_an_image_the_registry_holds_none_of_is_not_asked_for_again(self):
        said, asked, waits = self.pulled(ABSENT)
        self.assertIsInstance(said, imagetools.Absent)
        self.assertEqual((len(asked), waits), (1, []))

    def test_a_registry_that_puts_every_pull_off_did_not_answer_and_its_words_are_kept(self):
        said, asked, _ = self.pulled(*[self.put_off("1s")] * imagetools.ATTEMPTS)
        self.assertIsInstance(said, imagetools.Unanswered)
        self.assertIn("retry-after: 1s, allowed: 44000/minute", str(said))
        self.assertEqual(len(asked), imagetools.ATTEMPTS)

    def test_a_registry_that_refuses_access_is_not_asked_again(self):
        for words in (
            "Error response from daemon: error from registry: denied",
            "Error response from daemon: Head https://ghcr.io/v2/x/manifests/1: unauthorized",
            "unexpected status from HEAD request: 403 Forbidden",
            "pull access denied for x, repository does not exist or may require authorization",
        ):
            with self.subTest(words=words):
                refused = subprocess.CompletedProcess([], 1, stdout="", stderr=words + "\n")
                said, asked, waits = self.pulled(refused)
                self.assertIsInstance(said, imagetools.Refused)
                self.assertIn(words, str(said))
                self.assertEqual((len(asked), waits), (1, []))

    def test_an_image_of_the_default_registry_is_pulled_by_its_one_name(self):
        with mock.patch.object(imagetools.subprocess, "run", return_value=self.HELD):
            for reference in ("caddy:2.11.6", "qmcgaw/gluetun@sha256:" + "b" * 64):
                self.assertEqual(imagetools.pulled(reference), self.PINNED + "\n")

    def test_what_could_read_as_an_option_never_reaches_docker(self):
        for reference in ("--all-tags", "caddy", "caddy:--x", "caddy@sha256:zz", ""):
            with (
                self.subTest(reference=reference),
                mock.patch.object(imagetools.subprocess, "run") as run,
                self.assertRaises(imagetools.Unfit),
            ):
                imagetools.pulled(reference)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
