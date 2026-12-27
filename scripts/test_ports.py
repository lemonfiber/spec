#!/usr/bin/env python3
"""`ports.py`: no two first-party plugins publish one port — REPO-R122.

Run:  python3 scripts/test_ports.py
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
from unittest import mock

import ports

GRAFANA = '[[service]]\nid = "grafana"\nport = 3030\nlistens = 3000\n'
TRACKARR = '[[service]]\nid = "trackarr"\nport = 3030\n\n[[service]]\nid = "trackarr-tracker"\n\n[[service.publish]]\nport = 6969\n'
SILENT = '[[service]]\nid = "byparr"\nlistens = 8191\n'


def gone(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://raw.invalid", code, "said", {}, io.BytesIO())


class Ports(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.asked: list[str] = []
        self.held: dict[str, list] = {}

    def answer(self, url: str, timeout: int):
        repository = url.removeprefix("https://raw.githubusercontent.com/").removesuffix("/main/plugin.toml")
        self.asked.append(repository)
        said = self.held.get(repository, [gone(404)])
        one = said.pop(0) if len(said) > 1 else said[0]
        if isinstance(one, Exception):
            raise one
        return contextlib.closing(io.BytesIO(one.encode("utf-8")))

    def judged(
        self, manifest: str | None, repository: str = "lemonfiber-plugins/grafana", base: str = ""
    ) -> tuple[int, str]:
        if manifest is not None:
            (self.root / "plugin.toml").write_text(manifest, encoding="utf-8")
        said = io.StringIO()
        with (
            mock.patch("urllib.request.urlopen", self.answer),
            mock.patch("time.sleep") as self.waited,
            contextlib.redirect_stdout(said),
            contextlib.redirect_stderr(said),
        ):
            status = ports.main(["--repository", repository, "--directory", str(self.root), "--base", base])
        return status, said.getvalue()

    def test_a_port_another_plugin_publishes_is_refused_naming_both(self):
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        status, said = self.judged(GRAFANA)
        self.assertEqual(status, 1)
        self.assertIn("service grafana publishes 3030, the port lemonfiber-plugins/trackarr publishes trackarr on", said)

    def test_a_further_published_port_is_a_port_like_any_other(self):
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        self.assertEqual(self.judged('[[service]]\nid = "grafana"\n[[service.publish]]\nport = 6969\n')[0], 1)

    def test_a_port_no_other_publishes_passes_and_what_it_listens_on_inside_is_no_port_it_publishes(self):
        self.held["lemonfiber-plugins/homepage"] = ['[[service]]\nid = "homepage"\nport = 3000\n']
        status, said = self.judged(GRAFANA)
        self.assertEqual(status, 0)
        self.assertIn("publishes 3030.", said)

    def test_a_service_taking_the_others_place_takes_its_port(self):
        instead = GRAFANA + 'replaces = "trackarr"\n'
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        self.assertEqual(self.judged(instead)[0], 0)
        self.held["lemonfiber-plugins/grafana"] = [instead]
        self.assertEqual(self.judged(TRACKARR, "lemonfiber-plugins/trackarr")[0], 0)

    def test_it_is_held_to_every_other_first_party_plugin_and_never_to_itself(self):
        self.held["lemonfiber-plugins/grafana"] = [GRAFANA]
        self.assertEqual(self.judged(GRAFANA, "LemonFiber-Plugins/grafana")[0], 0)
        self.assertNotIn("lemonfiber-plugins/grafana", self.asked)
        self.assertLessEqual(
            {"lemonfiber-plugins/trackarr", "lemonfiber/lemonfiber-decline", "lemonfiber/lemonfiber-request-gate"},
            set(self.asked),
        )
        self.assertNotIn("lemonfiber/lemonfiber", self.asked)

    def test_a_plugin_publishing_nothing_asks_nobody(self):
        status, said = self.judged(SILENT)
        self.assertEqual(status, 0)
        self.assertIn("It publishes no port it did not publish before.", said)
        self.assertEqual(self.asked, [])

    def committed(self, manifest: str) -> str:
        git = ("git", "-c", "user.name=test", "-c", "user.email=test@invalid", "-c", "commit.gpgsign=false")
        if not (self.root / ".git").exists():
            subprocess.run(["git", "init", "--quiet"], cwd=self.root, check=True)
        (self.root / "plugin.toml").write_text(manifest, encoding="utf-8")
        subprocess.run(["git", "add", "plugin.toml"], cwd=self.root, check=True)
        subprocess.run([*git, "-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "c"], cwd=self.root, check=True)
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def test_a_port_published_before_the_change_is_not_the_changes_and_asks_nobody(self):
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        base = self.committed(GRAFANA)
        self.committed(GRAFANA + 'tag = "moved"\n')
        self.assertEqual(self.judged(None, base=base), (0, "It publishes no port it did not publish before.\n"))
        self.assertEqual(self.asked, [])

    def test_a_port_the_change_adds_is_held_and_one_it_kept_is_not(self):
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        base = self.committed(GRAFANA)
        self.committed(GRAFANA + "[[service.publish]]\nport = 6969\n")
        status, said = self.judged(None, base=base)
        self.assertEqual(status, 1)
        self.assertIn("publishes 6969", said)
        self.assertNotIn("publishes 3030", said)

    def test_a_base_holding_no_manifest_published_nothing(self):
        self.held["lemonfiber-plugins/trackarr"] = [TRACKARR]
        self.committed(GRAFANA)
        subprocess.run(["git", "mv", "plugin.toml", "other.toml"], cwd=self.root, check=True)
        base = self.committed_away()
        self.committed(GRAFANA)
        self.assertEqual(self.judged(None, base=base)[0], 1)

    def committed_away(self) -> str:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@invalid", "-c", "commit.gpgsign=false",
             "-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "c"], cwd=self.root, check=True,
        )
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def test_one_that_cannot_be_read_is_asked_again(self):
        self.held["lemonfiber-plugins/trackarr"] = [gone(503), "not = [toml", TRACKARR]
        self.assertEqual(self.judged(GRAFANA)[0], 1)

    def test_one_that_can_never_be_read_leaves_the_question_unanswered(self):
        self.held["lemonfiber-plugins/trackarr"] = [gone(503)]
        status, said = self.judged(GRAFANA)
        self.assertEqual(status, 2)
        self.assertIn("lemonfiber-plugins/trackarr's plugin.toml could not be read: HTTP Error 503", said)
        self.assertEqual([one.args[0] for one in self.waited.call_args_list], [2, 4, 8, 16])

    def test_a_manifest_of_its_own_that_cannot_be_read_is_said(self):
        self.assertEqual(self.judged(None)[0], 2)


if __name__ == "__main__":
    unittest.main()
