#!/usr/bin/env python3
"""`check_carried.py`: a release carries nothing older than its source (OPS-R101).

Stdlib unittest. The forge is a directory of git repositories, and the core one that
pins them; nothing is fetched from the network.
Run:  python3 scripts/test_check_carried.py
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
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import check_carried  # noqa: E402
import embedded_bundle  # noqa: E402

GIT = (
    "git",
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "tag.gpgsign=false",
    "-c",
    "core.hooksPath=/dev/null",
)
REGISTRY = """\
[[repo]]
name = "lemonfiber"

[[repo]]
name = "lemonfiber-web"
carried = ["src", ":(exclude,glob)**/*.test.ts"]

[[repo]]
name = "lemonfiber-plugins"
carried = ["bundle"]

[[repo]]
name = "door"
org = "lemonfiber-plugins"
plugin = "door"
image = false
carried = ["plugin.toml"]

[[repo]]
name = "caddy"
org = "lemonfiber-plugins"
plugin = "caddy"
image = true

[[repo]]
name = "lemonfiber-door"
pinned_in = "door"

[[repo]]
name = "lemonfiber-caddy"
pinned_in = "caddy"
"""


def git(at: pathlib.Path, *args: str) -> str:
    return subprocess.run([*GIT, *args], cwd=at, capture_output=True, text=True, check=True).stdout.strip()


class Forge(unittest.TestCase):
    """A forge, a core pinning what it holds, and nothing behind."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)
        here = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, here)
        self.forge = self.root / "forge"
        patched = mock.patch.object(check_carried, "FORGE", f"file://{self.forge}")
        patched.start()
        self.addCleanup(patched.stop)
        self.registry(REGISTRY)
        pathlib.Path("tagging.txt").write_text("caddy\n", encoding="utf-8")

        self.core = self.repo("checkouts/lemonfiber")
        self.put(self.core, "contract/web-api/index.json", "{}\n")
        self.put(self.core, "contract/web-api/examples/one.json", "1\n")
        self.published = check_carried.digest(self.core / "contract/web-api")

        self.web = self.hosted("lemonfiber/lemonfiber-web")
        self.put(self.web, "src/main.ts", "one\n")
        self.commit(self.web)
        self.build("v1.0.0", {"api_version": 1, "contract": self.published})

        for name in ("door", "caddy"):
            image = self.hosted(f"lemonfiber/lemonfiber-{name}")
            self.put(image, "Dockerfile", "FROM scratch\nCOPY bin /bin\n")
            self.put(image, "bin/tool", "one\n")
            built = self.commit(image)
            plugin = self.hosted(f"lemonfiber-plugins/{name}")
            self.put(plugin, "plugin.toml", self.manifest(name, f"main-{built[:12]}"))
            self.commit(plugin)
        self.door = self.forge / "lemonfiber-plugins/door.git"
        self.revision = git(self.door, "rev-parse", "HEAD")

        self.catalogue = self.hosted("lemonfiber/lemonfiber-plugins")
        self.put(self.catalogue, "bundle/bundle.toml", "schema = 2\n")
        self.embed("assets/plugins", "lemonfiber-plugins", self.commit(self.catalogue))

    def registry(self, text: str) -> None:
        pathlib.Path("30-repos").mkdir(exist_ok=True)
        pathlib.Path("30-repos/repos.toml").write_text(text, encoding="utf-8")

    def manifest(self, name: str, tag: str) -> str:
        return f'[[service]]\nid = "{name}"\nimage = "ghcr.io/lemonfiber/{name}"\ntag = "{tag}"\n'

    def repo(self, where: str) -> pathlib.Path:
        path = self.root / where
        path.mkdir(parents=True)
        git(path, "init", "--quiet", "--initial-branch=main")
        return path

    def hosted(self, name: str) -> pathlib.Path:
        return self.repo(f"forge/{name}.git")

    def put(self, repo: pathlib.Path, name: str, text: str) -> None:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")

    def commit(self, repo: pathlib.Path, message: str = "a change") -> str:
        git(repo, "add", "--all", "--", ".")
        git(repo, "commit", "--quiet", "--allow-empty", "-m", message)
        return git(repo, "rev-parse", "HEAD")

    def build(self, release: str, declared: object, said: str = "", raw: str | None = None) -> str:
        """Tag the web app and what was built from it, and have the core embed that."""
        source = git(self.web, "rev-parse", "HEAD")
        git(self.web, "tag", "-f", release)
        git(self.web, "checkout", "--quiet", "--orphan", "built")
        git(self.web, "rm", "-r", "--quiet", "--cached", ".")
        self.put(self.web, "app.json", json.dumps(declared) if raw is None else raw)
        git(self.web, "add", "--", "app.json")
        git(self.web, "commit", "--quiet", "-m", said or f"The app as built at {release}, from {source}.")
        built = git(self.web, "rev-parse", "HEAD")
        git(self.web, "tag", "-f", f"built-{release}")
        git(self.web, "checkout", "--quiet", "--force", "main")
        git(self.web, "branch", "-D", "--quiet", "built")
        (self.web / "app.json").unlink(missing_ok=True)
        self.embed("assets/web", "lemonfiber-web", built)
        return built

    def embed(self, path: str, name: str, commit: str) -> None:
        held = self.core / ".gitmodules"
        text = held.read_text(encoding="utf-8") if held.is_file() else ""
        if path not in text:
            held.write_text(
                f'{text}[submodule "{path}"]\n\tpath = {path}\n\turl = https://github.com/lemonfiber/{name}.git\n',
                encoding="utf-8",
            )
        git(self.core, "add", "--", ".gitmodules", "contract")
        git(self.core, "update-index", "--add", "--cacheinfo", f"160000,{commit},{path}")
        git(self.core, "commit", "--quiet", "--allow-empty", "-m", "embed")

    def ran(self, step: str = "streams", bundle: dict | None = None) -> tuple[int, str]:
        held = {"plugin": [{"id": "door", "revision": self.revision}, {"id": "caddy", "revision": "0" * 40}]}
        out = io.StringIO()
        with (
            mock.patch.object(embedded_bundle, "read", return_value=(self.core, bundle or held)),
            contextlib.redirect_stdout(out),
        ):
            code = check_carried.main(["--core", "checkouts/lemonfiber", "--step", step])
        return code, out.getvalue()

    def refused(self, said: str, step: str = "streams", bundle: dict | None = None) -> str:
        code, out = self.ran(step, bundle)
        self.assertEqual(code, 1, out)
        self.assertIn(said, out)
        self.assertIn("nothing is tagged (OPS-R101)", out)
        return out


class Current(Forge):
    """What passes."""

    def test_each_step_passes_where_every_pin_is_its_main(self):
        code, out = self.ran("images")
        self.assertEqual((code, out), (0, "nothing carried is behind its source: lemonfiber-web, door, caddy.\n"))
        code, out = self.ran("streams")
        self.assertEqual(
            (code, out), (0, "nothing carried is behind its source: lemonfiber-web, door, lemonfiber-plugins.\n")
        )

    def test_a_main_that_moved_in_nothing_carried_is_not_ahead(self):
        for repo, name in (
            (self.web, "docs/page.md"),
            (self.web, "src/main.test.ts"),
            (self.door, ".github/workflows/gates.yml"),
            (self.catalogue, "README.md"),
            (self.forge / "lemonfiber/lemonfiber-door.git", "README.md"),
        ):
            self.put(repo, name, "moved\n")
            self.commit(repo)
        self.assertEqual(self.ran()[0], 0)

    def test_a_change_taken_back_is_not_one(self):
        self.put(self.web, "src/main.ts", "two\n")
        self.commit(self.web)
        self.put(self.web, "src/main.ts", "one\n")
        self.commit(self.web)
        self.assertEqual(self.ran()[0], 0)


class Behind(Forge):
    """What is refused as older than its source."""

    def test_a_web_app_built_before_its_main_changed(self):
        for number in range(5):
            self.put(self.web, f"src/{number}.ts", "new\n")
        self.commit(self.web)
        for step in ("images", "streams"):
            with self.subTest(step):
                out = self.refused("has changed src/0.ts, src/1.ts, src/2.ts, src/3.ts, src/4.ts", step)
                self.assertIn("::error::lemonfiber-web: the release carries it at", out)

    def test_a_plugin_no_train_moves(self):
        self.put(self.door, "plugin.toml", (self.door / "plugin.toml").read_text() + "# moved\n")
        self.commit(self.door)
        for step in ("images", "streams"):
            with self.subTest(step):
                self.refused("door: the release carries it at", step)

    def test_an_image_built_apart_from_a_plugin_no_train_moves(self):
        image = self.forge / "lemonfiber/lemonfiber-door.git"
        self.put(image, "bin/tool", "two\n")
        self.commit(image)
        for step in ("images", "streams"):
            with self.subTest(step):
                self.refused("door: its door runs ghcr.io/lemonfiber/door from", step)

    def test_an_image_built_apart_is_asked_of_a_plugin_only_before_its_tag(self):
        image = self.forge / "lemonfiber/lemonfiber-caddy.git"
        self.put(image, "bin/tool", "two\n")
        self.commit(image)
        self.refused("caddy: its caddy runs ghcr.io/lemonfiber/caddy from", "images")
        self.assertEqual(self.ran("streams")[0], 0)

    def test_the_catalogue_is_asked_only_before_the_core_is_tagged(self):
        self.put(self.catalogue, "bundle/bundle.toml", "schema = 3\n")
        self.commit(self.catalogue)
        self.refused("lemonfiber-plugins: the release carries it at")
        self.assertEqual(self.ran("images")[0], 0)

    def test_a_client_generated_from_another_contract(self):
        for declared, said in (
            ({"api_version": 1}, "does not name the contract"),
            (["contract"], "does not name the contract"),
            ({"contract": "sha256:00"}, "from the contract sha256:00, and the core publishes " + self.published),
        ):
            with self.subTest(said):
                self.build("v1.0.0", declared)
                self.refused(said)
                self.assertEqual(self.ran("images")[0], 0)


class Unreadable(Forge):
    """What cannot be read is refused and never passed over."""

    def test_a_registry_that_lists_no_path_or_one_this_does_not_read(self):
        listed = 'carried = ["plugin.toml"]'
        for instead, said in (
            ("", "lists no `carried` path"),
            ('carried = "plugin.toml"', "lists no `carried` path"),
            ("carried = [1]", "lists 1 as `carried`"),
            ('carried = ["../plugin.toml"]', "lists '../plugin.toml' as `carried`"),
            ('carried = [":(top)src"]', "lists ':(top)src' as `carried`"),
        ):
            with self.subTest(instead):
                self.registry(REGISTRY.replace(listed, instead))
                self.refused(f"door: 30-repos/repos.toml {said}")

    def test_a_pin_that_is_no_commit_its_main_holds(self):
        for revision, said in (("main", "not a full commit"), ("0" * 40, "which its main does not hold")):
            with self.subTest(revision):
                self.refused(said, bundle={"offered": [{"id": "door", "revision": revision}]})

    def test_a_repository_that_does_not_answer_or_is_not_registered(self):
        shutil.rmtree(self.catalogue)
        self.refused("lemonfiber-plugins: ")
        self.registry(REGISTRY.replace('name = "lemonfiber-web"', 'name = "elsewhere"'))
        self.refused("holds no repository named 'lemonfiber-web'")

    def test_a_core_that_does_not_embed_the_web_app(self):
        held = self.core / ".gitmodules"
        held.write_text(held.read_text().replace("lemonfiber-web.git", "another.git"), encoding="utf-8")
        self.commit_core()
        self.refused("lemonfiber-web: the core embeds it 0 times, not once")

    def commit_core(self) -> None:
        git(self.core, "add", "--", ".gitmodules")
        git(self.core, "commit", "--quiet", "-m", "moved")

    def test_an_app_that_does_not_say_what_it_was_built_from(self):
        self.build("v1.0.0", {}, said="An app.")
        self.refused("does not say what it was built from")

    def test_an_app_whose_tag_names_another_commit(self):
        self.commit(self.web)
        git(self.web, "tag", "-f", "v1.0.0")
        self.refused("its tag v1.0.0 names")

    def test_an_app_declaring_nothing_that_can_be_read(self):
        self.build("v1.0.0", {}, raw="{")
        self.refused("the embedded app.json cannot be read")

    def test_a_core_that_publishes_no_contract(self):
        shutil.rmtree(self.core / "contract/web-api")
        self.refused("the core publishes no contract at contract/web-api")

    def test_a_manifest_that_does_not_say_which_image_it_runs(self):
        for text, said in (
            ("[", "its plugin.toml cannot be read"),
            ("", "its manifest runs no ghcr.io/lemonfiber/door"),
            (self.manifest("door", "v1.0.0"), "at 'v1.0.0', which names no commit"),
        ):
            with self.subTest(said):
                self.put(self.door, "plugin.toml", text)
                self.revision = self.commit(self.door)
                self.refused(f"door: {said}" if said.startswith("its") else said)

    def test_an_image_repository_whose_dockerfile_is_gone(self):
        image = self.forge / "lemonfiber/lemonfiber-door.git"
        (image / "Dockerfile").unlink()
        self.commit(image)
        self.refused("door: lemonfiber-door cannot be read")

    def test_a_git_that_fails_and_says_nothing(self):
        done = subprocess.CompletedProcess([], 3, "", "")
        with mock.patch.object(subprocess, "run", return_value=done), self.assertRaises(check_carried.Unread) as why:
            check_carried.git(self.root, "status")
        self.assertEqual(str(why.exception), "git status exited 3")

    def test_a_run_no_step_was_settled_for(self):
        pathlib.Path("tagging.txt").unlink()
        code, out = self.ran()
        self.assertEqual(code, 1)
        self.assertIn("nothing says what this step tags", out)

    def test_a_bundle_that_cannot_be_read(self):
        out = io.StringIO()
        with (
            mock.patch.object(embedded_bundle, "read", side_effect=embedded_bundle.Unread("no bundle")),
            contextlib.redirect_stdout(out),
        ):
            self.assertEqual(check_carried.main(["--core", "checkouts/lemonfiber", "--step", "images"]), 1)
        self.assertEqual(out.getvalue(), "::error::no bundle\n")


if __name__ == "__main__":
    unittest.main()
