#!/usr/bin/env python3
"""Coverage tests for check_followed — OPS-R86.

Run:  python3 scripts/test_check_followed.py
"""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_followed  # noqa: E402
import embedded_bundle  # noqa: E402

REGISTRY = """
[[repo]]
name = "sonarr"
org = "lemonfiber-plugins"
plugin = "sonarr"
image = true
[[repo]]
name = "komga"
org = "lemonfiber-plugins"
plugin = "komga"
image = true
[[repo]]
name = "door"
org = "lemonfiber-plugins"
plugin = "door"
image = false
[[repo]]
name = "lemonfiber-decline"
service = "decline"
[[repo]]
name = "lemonfiber-fence"
service = "fence"
"""
BUNDLE = {
    "plugin": [{"id": "sonarr"}, {"id": "decline"}, {"id": "door"}],
    "fence": {"tag": "0.20.0"},
}
RELEASE = "jobs:\n  release:\n    uses: lemonfiber/spec/.github/workflows/{file}@" + "0" * 40 + "\n"
CALLER = """# An example in a comment calls nothing:
#     uses: lemonfiber/spec/.github/workflows/first-party-bundle.yml@{commit}
jobs:
  bundle:
    uses: lemonfiber/spec/.github/workflows/first-party-bundle.yml@{commit} # v1.0.1
    with:
      pin: {pin}
"""


class Followed(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)
        subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
        self.old = self.held("the older\n")
        self.now = self.held("the newer\n")
        self.write("30-repos/repos.toml", REGISTRY)
        self.write("checkouts/sonarr/.github/workflows/release.yml", RELEASE.format(file="adapter-release.yml"))
        self.write(
            "checkouts/lemonfiber-decline/.github/workflows/release.yml",
            RELEASE.format(file="rust-service-release.yml"),
        )
        self.calls("sonarr", "adapter")
        self.calls("lemonfiber-decline", "image")

    def write(self, at: str, text: str) -> None:
        path = self.root / at
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def held(self, text: str) -> str:
        """The commit of this repository at which the workflow reads `text`."""
        self.write(check_followed.FOLLOWER, text)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "add", check_followed.FOLLOWER], check=True)
        subprocess.run([*git, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "c"], check=True)
        return subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    def calls(self, name: str, pin: str, commit: str = "") -> None:
        text = CALLER.format(commit=commit or self.now, pin=pin)
        self.write(f"checkouts/{name}/.github/workflows/bundle.yml", text)

    def judged(self, bundle: dict | Exception = BUNDLE) -> tuple[int, str]:
        said = io.StringIO()
        reads = {"side_effect": bundle} if isinstance(bundle, Exception) else {"return_value": (self.root, bundle)}
        with mock.patch.object(embedded_bundle, "read", **reads), contextlib.redirect_stdout(said):
            code = check_followed.main(["--core", "."])
        return code, said.getvalue()

    def refused(self, *said: str) -> None:
        code, printed = self.judged()
        self.assertEqual(code, 1, printed)
        for one in said:
            self.assertIn(one, printed)

    def test_each_plugin_the_bundle_pins_and_the_train_tags_is_followed(self):
        """Not the one it does not pin, the one that builds no image, or the fence, none of
        which has a checkout here."""
        self.assertEqual(
            self.judged(), (0, "the bundle follows each of the 2 plugins it pins and the train tags.\n")
        )

    def test_every_one_calling_nothing_is_refused_by_name(self):
        for name in ("sonarr", "lemonfiber-decline"):
            (self.root / f"checkouts/{name}/.github/workflows/bundle.yml").unlink()
        self.refused("sonarr: 0 jobs", "lemonfiber-decline: 0 jobs", "nothing is tagged (OPS-R86)")

    def test_one_calling_it_twice_is_refused(self):
        self.write("checkouts/sonarr/.github/workflows/again.yml", CALLER.format(commit=self.now, pin="adapter"))
        self.refused("sonarr: 2 jobs")

    def test_one_calling_an_older_workflow_or_none_that_can_be_read_is_refused(self):
        for commit in (self.old, "f" * 40, "main"):
            with self.subTest(commit):
                self.calls("lemonfiber-decline", "image", commit)
                self.refused(f"lemonfiber-decline: it calls first-party-bundle.yml at {commit[:12]}")

    def test_one_following_a_pin_its_release_does_not_open_is_refused(self):
        self.calls("sonarr", "image")
        self.calls("lemonfiber-decline", "adapter")
        self.refused(
            "sonarr: it follows the pin 'image', and its release opens 'adapter'",
            "lemonfiber-decline: it follows the pin 'adapter', and its release opens 'image'",
        )

    def test_one_with_no_checkout_is_refused(self):
        code, said = self.judged({"offered": [{"id": "komga"}]})
        self.assertEqual(code, 1)
        self.assertIn("::error::komga: it has no checkout to read\n", said)

    def test_a_bundle_that_cannot_be_read_is_refused(self):
        self.assertEqual(self.judged(embedded_bundle.Unread("no bundle")), (1, "::error::no bundle\n"))


if __name__ == "__main__":
    unittest.main()
