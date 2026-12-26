"""What each service that speaks a contract says it speaks, held to its manifest, from the
image this tree builds where it runs this repository's own — ARCH-R508, REPO-R120."""

from __future__ import annotations

import contextlib
import http.server
import io
import json
import os
import pathlib
import shutil
import tempfile
import threading
import unittest
from typing import ClassVar
from unittest import mock

import spoken

OWN = "ghcr.io/lemonfiber-plugins/sonarr"
DIGEST = "sha256:" + "3a" * 32
UPSTREAM = "lscr.io/linuxserver/sonarr"

#: A `docker` that answers as each test sets it up, keeping every call it is given.
FAKE_DOCKER = """#!/usr/bin/env python3
import json, os, pathlib, sys
here = pathlib.Path(__file__).parent
with open(here / "asked", "a", encoding="utf-8") as kept:
    kept.write(json.dumps(sys.argv[1:]) + "\\n")
verb = sys.argv[1]
if verb == "run":
    if os.environ.get("FAKE_RUN_FAILS"):
        print("no such image", file=sys.stderr)
        sys.exit(125)
    print("started")
elif verb == "port":
    print(os.environ.get("FAKE_PORT", ""))
elif verb == "inspect":
    print(os.environ.get("FAKE_RUNNING", "true"))
elif verb == "logs":
    print("adapter: the plugin's key could not be read")
elif verb == "build":
    sys.exit(int(os.environ.get("FAKE_BUILD", "0")))
"""


class About(http.server.BaseHTTPRequestHandler):
    """An adapter's `about`, answering what the test it serves sets."""

    answers: ClassVar[list[tuple[int, bytes]]] = []
    keys: ClassVar[list[str]] = []

    def do_GET(self):
        type(self).keys.append(self.headers.get("Authorization", ""))
        status, body = type(self).answers[0] if len(type(self).answers) == 1 else type(self).answers.pop(0)
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        return


def answering(*speaks: str) -> tuple[int, bytes]:
    return 200, json.dumps({"speaks": list(speaks), "upstream": "Sonarr", "releases": []}).encode()


def service(sid: str, image: str, speaks: list[str] | None = None, **more: object) -> str:
    lines = [f'[[service]]\nid = "{sid}"\nimage = "{image}"\ndigest = "{DIGEST}"']
    if speaks is not None:
        lines.append("speaks = " + json.dumps(speaks))
    lines += [f"{key} = {json.dumps(value)}" for key, value in more.items()]
    return "\n".join(lines) + "\n"


def adapter(speaks: list[str], **more: object) -> str:
    return '[plugin]\nid = "sonarr"\n' + service("sonarr", UPSTREAM) + service(
        "sonarr-adapter", OWN, speaks, listens=8080, fronts="sonarr", **more
    )


class Spoken(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        bin_ = self.root / "bin"
        bin_.mkdir()
        (bin_ / "docker").write_text(FAKE_DOCKER, encoding="utf-8")
        (bin_ / "docker").chmod(0o755)
        self.asked_file = bin_ / "asked"
        self.tree = self.root / "tree"
        self.tree.mkdir()
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), About)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        About.answers, About.keys = [answering("indexer.pull@1.1", "library.curate@1.11")], []
        self.env = {
            "PATH": f"{bin_}:{os.environ['PATH']}",
            "FAKE_PORT": f"[::1]:1\n127.0.0.1:{server.server_address[1]}",
        }
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)

    def held(self, manifest: str, *argv: str, files=("Dockerfile", "Cargo.toml"), **env: str):
        (self.tree / "plugin.toml").write_text(manifest, encoding="utf-8")
        for name in files:
            (self.tree / name).write_text("", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, {**self.env, **env}),
            mock.patch.object(spoken.time, "sleep"),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            status = spoken.main(["--repository", "lemonfiber-plugins/sonarr", "--directory", "tree", "--within", "0", *argv])
        return status, out.getvalue(), err.getvalue()

    def asked(self) -> list[list[str]]:
        return [json.loads(line) for line in self.asked_file.read_text(encoding="utf-8").splitlines()]

    def run_of(self) -> list[str]:
        return next(one for one in self.asked() if one[0] == "run")

    def test_an_adapter_saying_what_its_manifest_names_holds(self):
        status, out, err = self.held(adapter(["indexer.pull@1.1", "library.curate@1.11"]), "--built", "built-here")
        self.assertEqual(status, 0, err)
        self.assertIn("service sonarr-adapter says it speaks ['indexer.pull@1.1', 'library.curate@1.11']", out)
        self.assertEqual(len(About.keys), 1)
        self.assertRegex(About.keys[0], r"^Bearer [0-9a-f]{48}$")

    def test_an_adapter_naming_a_major_where_its_manifest_names_a_minor_is_refused_naming_both(self):
        About.answers = [answering("indexer.pull@1", "library.curate@1")]
        status, _, err = self.held(adapter(["indexer.pull@1.1", "library.curate@1.11"]), "--built", "built-here")
        self.assertEqual(status, 1)
        self.assertIn(
            "service sonarr-adapter: it says it speaks ['indexer.pull@1', 'library.curate@1'], "
            "and plugin.toml names ['indexer.pull@1.1', 'library.curate@1.11'] (ARCH-R508)",
            err,
        )

    def test_it_is_run_from_the_built_image_as_lemonfiber_runs_an_adapter(self):
        self.held(
            adapter(["indexer.pull@1.1", "library.curate@1.11"], tmpfs=["/tmp"], args=["serve"], config_path="/settings"),
            "--built",
            "built-here",
        )
        run = self.run_of()
        self.assertEqual(run[-3:], ["--", "built-here", "serve"])
        self.assertEqual(run[run.index("--user") + 1], f"{os.getuid()}:{os.getgid()}")
        for flag in ("--read-only", "no-new-privileges", "127.0.0.1::8080"):
            self.assertIn(flag, run)
        self.assertEqual(run[run.index("--cap-drop") + 1], "ALL")
        self.assertEqual(run[run.index("--tmpfs") + 1], "/tmp")
        self.assertTrue(run[run.index("-v") + 1].endswith(":/settings:ro"))
        self.assertIn(["rm", "-f", run[run.index("--name") + 1]], self.asked())
        self.assertFalse(pathlib.Path(run[run.index("-v") + 1].split(":")[0]).exists(), "the key is gone")

    def test_a_service_running_another_image_is_run_from_its_pin(self):
        manifest = '[plugin]\nid = "door"\n' + service("door", "ghcr.io/lemonfiber/door", ["indexer.pull@1.1", "library.curate@1.11"], listens=8080)
        status, _, err = self.held(manifest, files=())
        self.assertEqual(status, 0, err)
        self.assertEqual(self.run_of()[-1], f"ghcr.io/lemonfiber/door@{DIGEST}")

    def test_the_contract_port_is_asked_before_the_one_it_listens_on(self):
        self.held(adapter(["indexer.pull@1.1", "library.curate@1.11"], contract=9090), "--built", "built-here")
        self.assertIn("127.0.0.1::9090", self.run_of())

    def test_where_no_image_is_handed_in_the_one_this_tree_builds_is_built_and_asked(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1", "library.curate@1.11"]))
        self.assertEqual(status, 0, err)
        self.assertEqual(self.asked()[0][:4], ["build", "-q", "-t", spoken.BUILT_HERE])
        self.assertEqual(self.run_of()[-1], spoken.BUILT_HERE)

    def test_an_image_that_cannot_be_built_is_refused(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), FAKE_BUILD="1")
        self.assertEqual(status, 1)
        self.assertIn("could not be built", err)

    def test_an_adapter_no_service_runs_is_refused_rather_than_held_to_nothing(self):
        status, _, err = self.held('[plugin]\nid = "sonarr"\n' + service("sonarr", UPSTREAM))
        self.assertEqual(status, 1)
        self.assertIn(f"no service of plugin.toml that speaks a contract runs {OWN}", err)
        self.assertFalse(self.asked_file.exists())

    def test_an_adapter_built_in_a_repository_that_builds_no_image_by_name_is_refused_too(self):
        (self.tree / "plugin.toml").write_text('[plugin]\nid = "x"\n', encoding="utf-8")
        for name in ("Dockerfile", "Cargo.toml"):
            (self.tree / name).write_text("", encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = spoken.main(["--repository", "someone/else", "--directory", "tree"])
        self.assertEqual(status, 1)
        self.assertIn("runs the image this repository builds", err.getvalue())

    def test_a_tree_that_builds_no_adapter_and_speaks_nothing_asks_nothing_and_says_so(self):
        status, out, _ = self.held('[plugin]\nid = "sonarr"\n' + service("sonarr", UPSTREAM), files=("Dockerfile",))
        self.assertEqual(status, 0)
        self.assertIn("no adapter is asked", out)
        self.assertFalse(self.asked_file.exists())

    def test_an_adapter_that_stops_is_refused_with_what_it_said(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b", FAKE_RUNNING="false")
        self.assertEqual(status, 1)
        self.assertIn("it stopped before it answered; it said:\nadapter: the plugin's key could not be read", err)

    def test_an_adapter_that_cannot_be_started_is_refused(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b", FAKE_RUN_FAILS="1")
        self.assertEqual(status, 1)
        self.assertIn("it could not be started from b: no such image", err)
        self.assertEqual(self.asked()[-1][:2], ["rm", "-f"])

    def test_an_about_refused_until_the_wait_ends_is_refused_with_the_last_answer(self):
        About.answers = [(401, b"")]
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b")
        self.assertEqual(status, 1)
        self.assertIn("its about did not answer 200 within 0s; the last answer was 401", err)

    def test_an_about_that_answers_after_a_refusal_is_asked_again(self):
        About.answers = [(503, b""), answering("indexer.pull@1.1")]
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b", "--within", "5")
        self.assertEqual(status, 0, err)
        self.assertEqual(len(About.keys), 2)

    def test_nothing_answering_is_refused_naming_why(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b", FAKE_PORT="127.0.0.1:1")
        self.assertEqual(status, 1)
        self.assertIn("the last answer was no answer (", err)

    def test_a_port_published_nowhere_on_the_loopback_is_refused(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b", FAKE_PORT="0.0.0.0:5")
        self.assertEqual(status, 1)
        self.assertIn("its port 8080 was published nowhere on 127.0.0.1", err)

    def test_an_about_naming_no_list_of_contracts_is_refused(self):
        for body in (b'{"speaks": "indexer.pull@1"}', b'{"speaks": [1]}', b"[]"):
            with self.subTest(body=body):
                About.answers = [(200, body)]
                status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b")
                self.assertEqual(status, 1)
                self.assertIn("its about named no list of contracts under `speaks`", err)

    def test_an_about_that_is_not_json_is_waited_on_as_no_answer(self):
        About.answers = [(200, b"not json")]
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built", "b")
        self.assertEqual(status, 1)
        self.assertIn("no answer (", err)

    def test_a_service_declaring_no_port_cannot_be_asked(self):
        manifest = '[plugin]\nid = "door"\n' + service("door", "ghcr.io/lemonfiber/door", ["stream.guard@1"])
        status, _, err = self.held(manifest, files=())
        self.assertEqual(status, 1)
        self.assertIn("service door: its about could not be asked: it declares no port", err)

    def test_a_directory_leading_out_or_a_manifest_that_cannot_be_read_is_a_usage_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(spoken.main(["--repository", "a/b", "--directory", ".."]), 2)
        self.assertEqual(self.held("[plugin\n")[0], 2)

    def refused(self, manifest: str, *argv: str) -> str:
        status, _, err = self.held(manifest, *argv, files=())
        self.assertEqual(status, 1, err)
        self.assertFalse(self.asked_file.exists(), "docker is never started with it")
        return err

    def door(self, **more: object) -> str:
        fields = {"image": "ghcr.io/lemonfiber/door", "digest": DIGEST, "speaks": ["stream.guard@1"], "listens": 8080, **more}
        return '[plugin]\nid = "door"\n[[service]]\nid = "door"\n' + "".join(
            f"{key} = {json.dumps(value)}\n" for key, value in fields.items()
        )

    def test_an_image_that_would_be_read_as_an_option_is_refused_before_docker_runs(self):
        for image in ("--privileged", "-v /:/host", "ghcr.io/x/y:tag", "ghcr.io/x/y@" + DIGEST, "Upper"):
            with self.subTest(image=image):
                self.assertIn(f"its image {image!r} is not a registry path", self.refused(self.door(image=image)))

    def test_a_digest_that_is_not_one_is_refused(self):
        for digest in ("sha256:abc", "--privileged", "sha512:" + "3a" * 64, "SHA256:" + "3A" * 32):
            with self.subTest(digest=digest):
                self.assertIn("is not sha256: and 64 lowercase hexadecimal digits", self.refused(self.door(digest=digest)))

    def test_a_port_that_is_not_one_is_refused(self):
        for port in (0, 65536, -1, "8080", True, "--privileged"):
            with self.subTest(port=port):
                self.assertIn("is not a whole number from 1 to 65535", self.refused(self.door(listens=port)))

    def test_a_path_docker_would_read_otherwise_is_refused(self):
        for at in ("/config:rw", "config", "/", "/a/../b", "/x,size=1g", "/${HOME}", "/a\nb"):
            with self.subTest(at=at):
                self.assertIn("is not a path it may mount at", self.refused(self.door(config_path=at)))
                self.assertIn("is not a list of paths it may mount at", self.refused(self.door(tmpfs=[at])))
        self.assertIn("is not a list of paths", self.refused(self.door(tmpfs="/tmp")))

    def test_arguments_the_manifest_may_not_hand_its_image_are_refused(self):
        for args in (["$HOME"], ["{{x}}"], [""], ["a" * 257], ["a\tb"], ["x"] * 17, "serve", [1]):
            with self.subTest(args=args):
                self.assertIn("are not up to sixteen constant arguments (ARCH-R407)", self.refused(self.door(args=args)))

    def test_a_built_image_that_is_no_reference_is_a_usage_error(self):
        status, _, err = self.held(adapter(["indexer.pull@1.1"]), "--built=-v /:/host")
        self.assertEqual(status, 2)
        self.assertIn("is not an image reference", err)


class Reference(unittest.TestCase):
    def test_a_registry_path_with_a_tag_a_digest_or_both_is_one(self):
        for raw in ("postgres", "first-party-live-built", "ghcr.io/lemonfiber-plugins/plex:main-c9ec3f02b244",
                    f"localhost:5000/a/b@{DIGEST}", f"a/b:1.2@{DIGEST}"):
            with self.subTest(raw=raw):
                self.assertTrue(spoken.reference(raw))

    def test_anything_else_is_not(self):
        for raw in ("-v", "--privileged", "a:", "a@sha256:1", "a b", ":tag", None, "a/-b", "a:-x"):
            with self.subTest(raw=raw):
                self.assertFalse(spoken.reference(raw))


class Differs(unittest.TestCase):
    def test_order_and_repetition_do_not_matter_and_a_minor_does(self):
        self.assertIsNone(spoken.differs(["a@1", "b@1.2"], ["b@1.2", "a@1", "a@1"]))
        self.assertIsNotNone(spoken.differs(["a@1.1"], ["a@1"]))
        self.assertIsNotNone(spoken.differs(["a@1"], ["a@1", "b@1"]))


if __name__ == "__main__":
    unittest.main()
