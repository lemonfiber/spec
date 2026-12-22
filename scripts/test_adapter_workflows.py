#!/usr/bin/env python3
"""`adapter-rust.yml` and `adapter-image.yml`: an adapter's crate and image checked by the
one copy of each a plugin calls (REPO-R119), the coverage gate leaving out only what the
repository names, and the image's adapter found from the crate.

Run:  python3 scripts/test_adapter_workflows.py
"""

from __future__ import annotations

import os
import pathlib
import stat
import subprocess
import unittest

import workflow_steps
import yaml

WORKFLOWS = pathlib.Path(__file__).resolve().parent.parent / ".github/workflows"
RUST = WORKFLOWS / "adapter-rust.yml"
IMAGE = WORKFLOWS / "adapter-image.yml"
COVERED = "Every line the tests can reach, reached"


def loaded(workflow: pathlib.Path) -> dict:
    return yaml.safe_load(workflow.read_text(encoding="utf-8"))


class Called(unittest.TestCase):
    def test_each_is_called_with_nothing_and_reads_only(self):
        for workflow in (RUST, IMAGE):
            with self.subTest(workflow=workflow.name):
                read = loaded(workflow)
                self.assertEqual(read[True], {"workflow_call": None})
                self.assertEqual(read["permissions"], {"contents": "read"})
                self.assertNotIn("concurrency", read)

    def test_the_crate_is_held_to_every_check_a_plugin_requires(self):
        self.assertEqual(set(loaded(RUST)["jobs"]), {"fmt", "clippy", "test", "coverage", "deny", "msrv"})
        self.assertEqual(set(loaded(IMAGE)["jobs"]), {"image"})

    def test_every_job_is_bounded_in_time_and_keeps_no_credential(self):
        for workflow in (RUST, IMAGE):
            for name, job in loaded(workflow)["jobs"].items():
                with self.subTest(workflow=workflow.name, job=name):
                    self.assertEqual(job["timeout-minutes"], 30)
                    checkout = job["steps"][0]
                    self.assertTrue(checkout["uses"].startswith("actions/checkout@"))
                    self.assertIs(checkout["with"]["persist-credentials"], False)


class Coverage(workflow_steps.Scratch):
    """The gate's command, with `cargo` standing in to say what it was asked."""

    def setUp(self):
        super().setUp()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        cargo = bin_dir / "cargo"
        cargo.write_text('#!/bin/sh\nprintf "%s|" "$@" >> "$ASKED"\necho >> "$ASKED"\nexit "${FAILS:-0}"\n')
        cargo.chmod(cargo.stat().st_mode | stat.S_IEXEC)
        self.path = f"{bin_dir}:{os.environ['PATH']}"

    def asked(self, fails: int = 0) -> tuple[int, list[str]]:
        asked = self.root / "asked"
        env = {"PATH": self.path, "ASKED": str(asked), "FAILS": str(fails)}
        done = subprocess.run(
            ["bash", "-c", workflow_steps.step(RUST, "coverage", COVERED)],
            cwd=self.root,
            env=env,
            capture_output=True,
            check=False,
        )
        return done.returncode, asked.read_text(encoding="utf-8").splitlines()

    def test_what_the_repository_names_is_left_out(self):
        (self.root / ".config").mkdir()
        (self.root / ".config/coverage-skipped").write_text("src/main\\.rs\n")
        self.assertEqual(
            self.asked(),
            (0, ["llvm-cov|--locked|--ignore-filename-regex|src/main\\.rs|--fail-under-lines|100|"]),
        )

    def test_a_repository_naming_nothing_leaves_nothing_out(self):
        self.assertEqual(self.asked(), (0, ["llvm-cov|--locked|--fail-under-lines|100|"]))

    def test_a_gate_not_met_names_its_lines_and_fails(self):
        status, asked = self.asked(fails=1)
        self.assertEqual(status, 1)
        self.assertEqual(asked[1], "llvm-cov|report|--show-missing-lines|")


class Binary(workflow_steps.Scratch):
    """The adapter the image runs, as the crate names it."""

    def binary(self, crate: str) -> str:
        (self.root / "Cargo.toml").write_text(crate)
        output = self.root / "output"
        subprocess.run(
            ["bash", "-c", workflow_steps.step(IMAGE, "image", "The binary the crate builds")],
            cwd=self.root,
            env={"PATH": os.environ["PATH"], "GITHUB_OUTPUT": str(output)},
            check=True,
            capture_output=True,
        )
        return output.read_text(encoding="utf-8").strip()

    def test_the_first_binary_the_crate_declares(self):
        crate = '[package]\nname = "sonarr-adapter"\n[[bin]]\nname = "sonarr"\npath = "src/main.rs"\n'
        self.assertEqual(self.binary(crate), "binary=sonarr")

    def test_the_package_where_it_declares_none(self):
        self.assertEqual(self.binary('[package]\nname = "radarr-adapter"\n'), "binary=radarr-adapter")

    def test_the_health_check_and_the_refusal_run_that_binary_and_read_what_the_kit_says(self):
        steps = loaded(IMAGE)["jobs"]["image"]["steps"]
        health, refused = steps[-2]["run"], steps[-1]["run"]
        self.assertIn('docker exec adapter-check "/${BINARY}" health', health)
        self.assertIn("the plugin's key could not be read", refused)


if __name__ == "__main__":
    unittest.main()
