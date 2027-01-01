"""`first-party-plugin.yml`'s own steps: what counts as a change the verdict reads, the
reader taken into a plugin that carries none, the record the run writes, and the
lemonfiber handed from the verdict to the live run."""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import yaml

WORKFLOW = pathlib.Path(__file__).resolve().parent.parent / ".github/workflows/first-party-plugin.yml"
GIT = (
    "git",
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.hooksPath=/dev/null",
)


def step(job: str, named: str | None = None, number: int | None = None) -> str:
    """The `run` of one step of the workflow, by its name or its position."""
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"][job]["steps"]
    chosen = steps[number] if named is None else next(one for one in steps if one.get("name") == named)
    return chosen["run"]


class WhatChanged(unittest.TestCase):
    """The `what changed` step says `code=false` only where nothing the verdict reads changed."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main"], cwd=self.root, check=True)
        self.commit({"README.md": "x\n"})
        self.base = self.head()

    def commit(self, files: dict[str, str]) -> None:
        for path, content in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "--all"], cwd=self.root, check=True)
        subprocess.run([*GIT, "commit", "--quiet", "--allow-empty", "-m", "c"], cwd=self.root, check=True)

    def head(self) -> str:
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True)
        return done.stdout.strip()

    def code(self, base: str, directory: str = ".") -> str:
        output = self.root / ".output"
        env = {"PATH": os.environ["PATH"], "BASE": base, "DIRECTORY": directory, "GITHUB_OUTPUT": str(output)}
        subprocess.run(
            ["bash", "-c", step("scope", number=1)], cwd=self.root, env=env, check=True, capture_output=True
        )
        said = output.read_text(encoding="utf-8")
        output.unlink()
        return said.strip()

    def test_documentation_alone_is_not_judged_again(self):
        self.commit({"README.md": "y\n", "docs/a.md": "z\n", "LICENSE": "l\n", "status.toml": "s\n"})
        self.assertEqual(self.code(self.base), "code=false")

    def test_the_manifest_a_recording_or_a_starting_file_is_judged(self):
        for path in ("plugin.toml", "recordings/x/a.json", "config/x/a.ini", "targets.toml"):
            with self.subTest(path=path):
                self.commit({path: path})
                self.assertEqual(self.code(self.base), "code=true")

    def test_a_workflow_is_judged(self):
        self.commit({".github/workflows/plugin.yml": "on: push\n"})
        self.assertEqual(self.code(self.base, "part"), "code=true")

    def test_only_the_named_directory_is_read_where_one_is_named(self):
        self.commit({"plugin.toml": "elsewhere\n", "part/README.md": "doc\n"})
        self.assertEqual(self.code(self.base, "part"), "code=false")
        self.commit({"part/plugin.toml": "here\n"})
        self.assertEqual(self.code(self.base, "part/"), "code=true")

    def test_no_base_to_compare_against_is_judged(self):
        self.assertEqual(self.code(""), "code=true")
        self.assertEqual(self.code("0" * 40), "code=true")


class TheReader(unittest.TestCase):
    """The reader is taken into the plugin, and a plugin carrying its own is refused."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        taken = self.root / ".first-party-reader" / ".github" / "reader"
        taken.mkdir(parents=True)
        (taken / "reader.py").write_text("print('reader')\n", encoding="utf-8")
        self.plugin = self.root / "part"
        self.plugin.mkdir()

    def take(self) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.environ["PATH"],
            "READER": ".github/reader",
            "TAKEN": str(self.root / ".first-party-reader"),
        }
        script = step("plugin", "The reader is this workflow's, and the plugin carries none")
        return subprocess.run(
            ["bash", "-c", script], cwd=self.plugin, env=env, capture_output=True, text=True
        )

    def test_the_reader_is_taken_in_and_its_checkout_removed(self):
        done = self.take()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((self.plugin / ".github" / "reader" / "reader.py").is_file())
        self.assertFalse((self.root / ".first-party-reader").exists())

    def test_a_plugin_carrying_its_own_reader_is_refused(self):
        (self.plugin / ".github" / "reader").mkdir(parents=True)
        done = self.take()
        self.assertEqual(done.returncode, 1)
        self.assertIn("carries no Python of its own", done.stdout)


class TheRecord(unittest.TestCase):
    """The committed `proofs.json` is the one the run writes, and an uncommitted one is refused."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main"], cwd=self.root, check=True)
        reader = self.root / ".github" / "reader"
        reader.mkdir(parents=True)
        (reader / "reader.py").write_text(
            "import pathlib\npathlib.Path('proofs.json').write_text('{\"proofs\": []}\\n')\n",
            encoding="utf-8",
        )

    def proved(self) -> subprocess.CompletedProcess:
        script = step("plugin", "Every claim, proof and contributed check, against its recording")
        env = {"PATH": os.environ["PATH"]}
        return subprocess.run(
            ["bash", "-e", "-c", script], cwd=self.root, env=env, capture_output=True, text=True
        )

    def committed(self, content: str) -> None:
        (self.root / "proofs.json").write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "proofs.json"], cwd=self.root, check=True)
        subprocess.run([*GIT, "commit", "--quiet", "-m", "p"], cwd=self.root, check=True)

    def test_an_uncommitted_record_is_refused(self):
        done = self.proved()
        self.assertEqual(done.returncode, 1)
        self.assertIn("proofs.json is not committed", done.stdout)

    def test_the_record_the_run_writes_passes(self):
        self.committed('{"proofs": []}\n')
        self.assertEqual(self.proved().returncode, 0)

    def test_a_record_the_run_does_not_write_is_refused(self):
        self.committed('{"proofs": ["stale"]}\n')
        done = self.proved()
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not what this run writes", done.stdout)


class Conforms(unittest.TestCase):
    """Every plugin's conformance recordings are held to `plugin conform`, by the lemonfiber
    the reader holds, and the job fails where it does (ARCH-R988)."""

    NAMED = "Every conformance recording, held to the core's one judge"

    def conforms(self, verdict: int, held: bool = True) -> tuple[int, list[str], str]:
        root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        said = root / "said"
        lemonfiber = root / "a lemonfiber"
        lemonfiber.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$@" > "{said}"\necho judged\nexit {verdict}\n', encoding="utf-8"
        )
        lemonfiber.chmod(0o755)
        reader = root / ".github" / "reader"
        reader.mkdir(parents=True)
        answer = f"return {str(lemonfiber)!r}" if held else "raise SystemExit('no lemonfiber')"
        (reader / "reader.py").write_text(f"def binary():\n    {answer}\n", encoding="utf-8")
        done = subprocess.run(
            ["bash", "-e", "-c", step("plugin", self.NAMED)],
            cwd=root,
            env={"PATH": os.environ["PATH"], "READER": ".github/reader"},
            capture_output=True,
            text=True,
        )
        asked = said.read_text(encoding="utf-8").splitlines() if said.exists() else []
        return done.returncode, asked, done.stdout

    def test_the_judge_is_asked_of_the_plugins_own_directory_and_heard(self):
        self.assertEqual(self.conforms(0), (0, ["plugin", "conform", "."], "judged\n"))

    def test_a_plugin_that_does_not_conform_fails_the_job(self):
        self.assertEqual(self.conforms(1), (1, ["plugin", "conform", "."], "judged\n"))

    def test_a_run_that_holds_no_lemonfiber_judges_nothing_and_fails(self):
        self.assertEqual(self.conforms(0, held=False), (1, [], ""))

    def test_it_runs_for_every_plugin_whatever_the_steps_before_it_found(self):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["plugin"]["steps"]
        names = [one.get("name") for one in steps]
        judging = steps[names.index(self.NAMED)]
        self.assertEqual(judging["if"], "${{ success() || failure() }}")
        self.assertNotIn("continue-on-error", judging)
        self.assertGreater(
            names.index(self.NAMED), names.index("The lemonfiber targets.toml names, and what it says of this plugin")
        )


class HandedToLive(unittest.TestCase):
    """The live run reads with the lemonfiber the verdict read with, kept in `.lemonfiber/`."""

    def setUp(self):
        jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
        self.uploaded = next(
            one
            for one in jobs["plugin"]["steps"]
            if one.get("uses", "").startswith("actions/upload-artifact@")
        )
        self.downloaded = next(
            one
            for one in jobs["live"]["steps"]
            if one.get("uses", "").startswith("actions/download-artifact@")
        )

    def test_the_hidden_directory_the_reader_keeps_it_in_is_uploaded(self):
        self.assertTrue(self.uploaded["with"]["path"].endswith("/.lemonfiber/"))
        self.assertIs(self.uploaded["with"]["include-hidden-files"], True)

    def test_a_verdict_that_kept_none_says_so(self):
        self.assertEqual(self.uploaded["with"]["if-no-files-found"], "error")

    def test_the_live_run_takes_what_the_verdict_kept(self):
        self.assertEqual(self.downloaded["with"]["name"], self.uploaded["with"]["name"])


class TheStandIn(unittest.TestCase):
    """What the image a plugin's Dockerfile builds stands in for: its adapter where a service
    fronts one, the plugin's own service where nothing speaks a contract and that service
    runs this repository's own image or, before its first pin, exactly the image and digest
    the Dockerfile's last FROM builds on, and nothing otherwise."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        docker = self.bin / "docker"
        docker.write_text('#!/bin/sh\necho "$@" >> "$(dirname "$0")/asked"\n', encoding="utf-8")
        docker.chmod(0o755)
        self.plugin = self.root / "part"
        self.plugin.mkdir()
        (self.plugin / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")

    def stands_in(self, manifest: str, repository: str = "lemonfiber-plugins/door") -> tuple[str, bool]:
        (self.plugin / "plugin.toml").write_text(manifest, encoding="utf-8")
        output = self.root / ".output"
        output.write_text("", encoding="utf-8")
        tooling = self.root / ".spec-tooling"
        (tooling / "scripts").mkdir(parents=True, exist_ok=True)
        for script in ("first_pin.py", "orgs.py"):
            shutil.copy(pathlib.Path(__file__).with_name(script), tooling / "scripts")
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "REPOSITORY": repository,
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(self.root / ".summary"),
            "TOOLING": str(tooling),
        }
        script = step("live", "The image this tree builds")
        done = subprocess.run(
            ["bash", "-c", script], cwd=self.plugin, env=env, capture_output=True, text=True
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        said = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").split())
        self.unpinned = said.get("unpinned") == "true"
        self.assertTrue(tooling.exists(), "the tooling is kept for the step that asks each adapter")
        return said.get("as", ""), (self.bin / "asked").exists()

    def test_a_part_built_here_stands_in_for_its_own_service(self):
        for plugin in ("request-gate", "decline"):
            with self.subTest(plugin=plugin):
                manifest = f"""[plugin]
id = "{plugin}"

[[service]]
id    = "{plugin}"
image = "ghcr.io/lemonfiber/{plugin}"
"""
                self.assertEqual(self.stands_in(manifest, f"LemonFiber/lemonfiber-{plugin}"), ("built", True))
                self.assertFalse(self.unpinned)

    def test_an_adapter_built_here_stands_in_for_the_adapter_that_fronts(self):
        manifest = """[plugin]
id = "caddy"

[[service]]
id    = "caddy"
image = "ghcr.io/lemonfiber/caddy"

[[service]]
id     = "caddy-adapter"
image  = "ghcr.io/lemonfiber-plugins/caddy"
fronts = "caddy"
speaks = ["proxy.front@1"]
"""
        self.assertEqual(self.stands_in(manifest, "lemonfiber-plugins/caddy"), ("adapter", True))

    def test_an_image_of_the_plugins_name_built_in_the_other_organisation_is_not_built_here(self):
        manifest = """[plugin]
id = "door"

[[service]]
id    = "door"
image = "ghcr.io/lemonfiber/door"
"""
        self.assertEqual(self.stands_in(manifest, "lemonfiber-plugins/door"), ("", False))
        self.assertEqual(self.stands_in(manifest, "lemonfiber/lemonfiber-door"), ("built", True))

    def test_an_adapter_the_manifest_does_not_run_yet_stands_in_for_nothing(self):
        manifest = """[plugin]
id = "homepage"

[[service]]
id    = "homepage"
image = "ghcr.io/gethomepage/homepage"
"""
        self.assertEqual(self.stands_in(manifest, "lemonfiber-plugins/homepage"), ("", False))

    def test_another_organisations_image_of_the_same_name_is_not_built_here(self):
        manifest = """[plugin]
id = "decline"

[[service]]
id    = "decline"
image = "ghcr.io/someone-else/decline"
"""
        self.assertEqual(self.stands_in(manifest, "lemonfiber/lemonfiber-decline"), ("", False))

    def test_a_part_that_speaks_a_contract_from_its_own_image_is_recorded_from_the_image_built_here(self):
        manifest = """[plugin]
id = "decline"

[[service]]
id     = "decline"
image  = "ghcr.io/lemonfiber/decline"
speaks = ["invite.decline@1"]
"""
        self.assertEqual(self.stands_in(manifest, "lemonfiber/lemonfiber-decline"), ("adapter", True))

    UPSTREAM = "sha256:" + "3a" * 32

    def before_its_first_pin(self, dockerfile: str, digest: str) -> tuple[str, bool]:
        (self.plugin / "Dockerfile").write_text(dockerfile, encoding="utf-8")
        return self.stands_in(f"""[plugin]
id = "door"

[[service]]
id     = "door"
image  = "caddy"
digest = "{digest}"
""")

    def test_a_part_before_its_first_pin_stands_in_where_it_pins_what_its_dockerfile_builds_on(self):
        for dockerfile in (
            f"FROM caddy:2.11.6@{self.UPSTREAM}\nUSER 1000:1000\n",
            f"from --platform=$BUILDPLATFORM caddy@{self.UPSTREAM} AS door\n",
            f"FROM golang:1@sha256:{'0' * 64} AS build\nRUN true\nFROM caddy:2.11.6@{self.UPSTREAM}\n",
        ):
            with self.subTest(dockerfile=dockerfile):
                self.assertEqual(self.before_its_first_pin(dockerfile, self.UPSTREAM), ("built", True))
                self.assertTrue(self.unpinned)
                self.assertIn("ships nothing", (self.root / ".summary").read_text(encoding="utf-8"))

    def test_the_same_image_at_another_digest_is_not_what_the_dockerfile_builds_on(self):
        self.assertEqual(
            self.before_its_first_pin(f"FROM caddy:2.11.6@{self.UPSTREAM}\n", "sha256:" + "3b" * 32),
            ("", False),
        )

    def test_a_dockerfile_that_builds_on_no_digest_or_on_another_image_last_stands_in_for_nothing(self):
        for dockerfile in (
            "FROM caddy:2.11.6\n",
            f"FROM caddy:2.11.6@{self.UPSTREAM} AS build\nFROM scratch\n",
            f"FROM ghcr.io/someone-else/caddy@{self.UPSTREAM}\n",
        ):
            with self.subTest(dockerfile=dockerfile):
                self.assertEqual(self.before_its_first_pin(dockerfile, self.UPSTREAM), ("", False))

    def test_a_part_that_speaks_a_contract_is_recorded_from_its_pin_even_before_it(self):
        (self.plugin / "Dockerfile").write_text(f"FROM caddy:2.11.6@{self.UPSTREAM}\n", encoding="utf-8")
        manifest = f"""[plugin]
id = "door"

[[service]]
id     = "door"
image  = "caddy"
digest = "{self.UPSTREAM}"
speaks = ["stream.guard@1"]
"""
        self.assertEqual(self.stands_in(manifest), ("", False))


class ItsPorts(unittest.TestCase):
    """The ports a plugin publishes are held to every other first-party plugin's before
    anything is started, with the registry they are listed in (REPO-R122)."""

    NAMED = "Every port the change publishes, which no other first-party plugin publishes"

    def test_it_is_asked_for_this_repository_and_fails_the_job_where_a_port_is_taken(self):
        for verdict in (0, 1, 2):
            with self.subTest(verdict=verdict):
                root = pathlib.Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, root, True)
                (root / "tooling" / "scripts").mkdir(parents=True)
                (root / "tooling" / "scripts" / "ports.py").write_text(
                    f"import sys\nprint(*sys.argv[1:])\nsys.exit({verdict})\n", encoding="utf-8"
                )
                env = {
                    "PATH": os.environ["PATH"],
                    "REPOSITORY": "lemonfiber-plugins/grafana",
                    "BASE": "",
                    "PULL_HEAD": "3a3a",
                    "TOOLING": str(root / "tooling"),
                }
                done = subprocess.run(
                    ["bash", "-e", "-c", step("live", self.NAMED)], cwd=root, env=env, capture_output=True, text=True
                )
                self.assertEqual((done.returncode, done.stdout), (verdict, "--repository lemonfiber-plugins/grafana --base  --pull-head 3a3a\n"))

    def test_the_script_and_the_registry_are_taken_before_and_nothing_is_started_yet(self):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["live"]["steps"]
        names = [one.get("name") for one in steps]
        tooling = names.index("The workflow's own tooling, at the commit it runs")
        self.assertLessEqual(
            {"scripts/ports.py", "scripts/orgs.py", "30-repos/repos.toml"},
            set(steps[tooling]["with"]["sparse-checkout"].split()),
        )
        self.assertLess(tooling, names.index(self.NAMED))
        self.assertLess(names.index(self.NAMED), names.index("The image this tree builds"))


class WhatItPulls(unittest.TestCase):
    """Every image a recording is taken from is pulled before any recording is, but for the
    one the tree built, a registry that puts it off is asked again, and the workflow's own
    tooling is gone afterwards."""

    NAMED = "Every image the recordings are taken from"
    MANIFEST = f"""[plugin]
id = "door"

[[service]]
id     = "door"
image  = "ghcr.io/lemonfiber/door"
digest = "sha256:{'a' * 64}"

[[service]]
id     = "door-adapter"
image  = "ghcr.io/lemonfiber-plugins/door"
digest = "sha256:{'b' * 64}"
fronts = "door"
"""
    OWN = "ghcr.io/lemonfiber/door@sha256:" + "a" * 64
    ADAPTER = "ghcr.io/lemonfiber-plugins/door@sha256:" + "b" * 64

    ALONE = MANIFEST.replace('fronts = "door"\n', "").replace("door-adapter", "door-store")
    SPEAKING = ALONE.replace('id     = "door"\n', 'id     = "door"\nspeaks = ["invite.decline@1"]\n')
    BUILT = "FROM docker.io/library/debian:13\n"

    def pulls(
        self, manifest: str = MANIFEST, builds: bool = True, own: str = "lemonfiber-plugins/door", refused: int = 0
    ) -> tuple[int, list[str], bool]:
        root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        (root / "plugin.toml").write_text(manifest, encoding="utf-8")
        if builds:
            (root / "Dockerfile").write_text(self.BUILT, encoding="utf-8")
        tooling = root / ".spec-tooling"
        (tooling / "scripts").mkdir(parents=True)
        for script in ("first_pin.py", "imagetools.py", "orgs.py", "pull_images.py"):
            shutil.copy(pathlib.Path(__file__).with_name(script), tooling / "scripts")
        waits = tooling / "scripts" / "imagetools.py"
        waits.write_text(waits.read_text(encoding="utf-8").replace("FIRST_WAIT_S = 5", "FIRST_WAIT_S = 0"), encoding="utf-8")
        (root / "bin").mkdir()
        docker = root / "bin" / "docker"
        docker.write_text(
            '#!/bin/sh\nasked="$(dirname "$0")/asked"\necho "$*" >> "$asked"\n'
            f'if [ "$(wc -l < "$asked")" -le {refused} ]; then\n'
            '  echo "error from registry: retry-after: 157.237µs, allowed: 44000/minute" >&2\n  exit 1\nfi\n',
            encoding="utf-8",
        )
        docker.chmod(0o755)
        env = {"PATH": f"{root / 'bin'}:{os.environ['PATH']}", "REPOSITORY": own, "TOOLING": str(tooling)}
        done = subprocess.run(
            ["bash", "-c", step("live", self.NAMED)], cwd=root, env=env, capture_output=True, text=True
        )
        asked = root / "bin" / "asked"
        said = asked.read_text(encoding="utf-8").splitlines() if asked.exists() else []
        return done.returncode, [one.removeprefix("pull --quiet ") for one in said], tooling.exists()

    def test_every_image_but_the_one_built_here_is_pulled(self):
        for named, asked, pulled in (
            ("nothing is built", {"builds": False}, [self.OWN, self.ADAPTER]),
            ("the adapter is", {}, [self.OWN]),
            ("the service is", {"manifest": self.ALONE, "own": "lemonfiber/lemonfiber-door"}, [self.ADAPTER]),
            ("a service that speaks is", {"manifest": self.SPEAKING, "own": "lemonfiber/lemonfiber-door"}, [self.ADAPTER]),
        ):
            with self.subTest(named):
                self.assertEqual(self.pulls(**asked), (0, pulled, False))

    def test_a_pull_the_registry_puts_off_is_asked_again(self):
        self.assertEqual(self.pulls(refused=2), (0, [self.OWN] * 3, False))

    def test_a_registry_that_never_answers_fails_the_job(self):
        self.assertEqual(self.pulls(builds=False, refused=9), (1, [self.OWN] * 4, False))

    def test_the_scripts_it_runs_are_checked_out(self):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["live"]["steps"]
        tooling = next(one for one in steps if one.get("with", {}).get("path") == ".spec-tooling")
        self.assertLessEqual(
            {f"scripts/{one}.py" for one in ("first_pin", "imagetools", "orgs", "pull_images")}, set(tooling["with"]["sparse-checkout"].split())
        )


class WhatItSpeaks(unittest.TestCase):
    """Each service that speaks a contract is asked its `about` before any recording is
    taken, from the image the step before built where it built one, and the workflow's
    own tooling is kept for the pull after it, and gone where it stopped (REPO-R120)."""

    def asks(self, built: str, verdict: int) -> tuple[int, list[str], bool]:
        root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        tooling = root / ".spec-tooling"
        (tooling / "scripts").mkdir(parents=True)
        said = root / "said"
        (tooling / "scripts" / "spoken.py").write_text(
            f"import sys\nopen({str(said)!r}, 'w').write('\\n'.join(sys.argv[1:]))\nsys.exit({verdict})\n",
            encoding="utf-8",
        )
        env = {
            "PATH": os.environ["PATH"],
            "REPOSITORY": "lemonfiber-plugins/sonarr",
            "TOOLING": str(tooling),
            "BUILT": built,
            "BASE": "",
            "PULL_HEAD": "3a3a",
        }
        done = subprocess.run(
            ["bash", "-c", step("live", "What each service that speaks a contract says it speaks")],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
        )
        return done.returncode, said.read_text(encoding="utf-8").split("\n"), tooling.exists()

    def test_the_image_built_here_is_handed_on_and_the_tooling_kept(self):
        self.assertEqual(
            self.asks("first-party-live-built", 0),
            (0, ["--repository", "lemonfiber-plugins/sonarr", "--built", "--base", "", "--pull-head", "3a3a"], True),
        )

    def test_where_nothing_was_built_none_is_handed_on(self):
        self.assertEqual(
            self.asks("", 0),
            (0, ["--repository", "lemonfiber-plugins/sonarr", "--base", "", "--pull-head", "3a3a"], True),
        )

    def test_it_is_told_the_commit_each_event_changes_from_and_the_history_is_checked_out(self):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["live"]["steps"]
        asking = next(one for one in steps if one.get("name") == "What each service that speaks a contract says it speaks")
        self.assertEqual(asking["env"]["BASE"], "${{ github.event.merge_group.base_sha || github.event.before }}")
        self.assertEqual(asking["env"]["PULL_HEAD"], "${{ github.event.pull_request.head.sha }}")
        self.assertEqual(steps[0]["with"], {"persist-credentials": False, "fetch-depth": 0, "filter": "blob:none"})

    def test_an_adapter_saying_otherwise_fails_the_job_and_the_tooling_still_goes(self):
        status, _, kept = self.asks("first-party-live-built", 1)
        self.assertEqual((status, kept), (1, False))

    def test_the_image_handed_on_is_tagged_as_the_script_asks_it(self):
        import spoken

        self.assertIn(f"docker build -q -t {spoken.BUILT} .", step("live", "The image this tree builds"))
        self.assertIn(f"image={spoken.BUILT}", step("live", "The image this tree builds"))

    def test_it_is_asked_before_any_recording_is_taken(self):
        steps = [one.get("name") for one in yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["live"]["steps"]]
        self.assertLess(
            steps.index("What each service that speaks a contract says it speaks"),
            steps.index("Every recording, taken again from them"),
        )
        self.assertGreater(steps.index("What each service that speaks a contract says it speaks"), steps.index("The image this tree builds"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
