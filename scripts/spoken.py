#!/usr/bin/env python3
"""What each service of a first-party plugin that speaks a contract says it speaks, held
to its manifest — ARCH-R508, REPO-R120.

    spoken.py --repository <owner/name> [--directory .] [--built] [--within 60]
              [--base <commit>] [--pull-head <commit>]

Every service of `plugin.toml` that declares `speaks` is started as lemonfiber runs an
adapter: as the runner's own uid, read-only, with no capabilities, its configuration
directory holding only a key made for the run, mounted read-only where `config_path`
says. Its `about` is asked under that key at the port it speaks its contracts on, and the
contracts it names are held to the ones its `speaks` names, minor included, as a set: the
comparison an install makes, which refuses the adapter otherwise.

Nothing the manifest holds reaches `docker run` unchecked: the image is a registry path
and the digest `sha256:` and 64 hexadecimal digits, the port a whole number from 1 to
65535, `config_path` and each `tmpfs` an absolute path other than `/` holding no `..`,
no interpolation and neither docker's `:` nor `,`, and `args` up to sixteen constant
arguments (ARCH-R407); a service holding anything else is refused, naming it, before
docker is handed any of it, and `--` ends docker's options before the image. The
container gets no capability and no new privilege, its root is read-only, and it is on
docker's default network, which the port published on the loopback needs.

A service that runs the image this repository builds (REPO-R112, `orgs.py`) is started
from the image this tree builds, tagged `first-party-live-built`: built already where
`--built` says so, and otherwise built here from the tree's `Dockerfile` where it holds
one. Every other service is started from the image and digest its manifest pins.

A tree that builds an adapter, a `Dockerfile` beside a `Cargo.toml`, in which no service
that speaks a contract runs the image this repository builds, is refused: nothing would
hold that adapter to the manifest. The one exception is the change that adds the adapter,
whose base commit builds none: a manifest names an image by the digest it was published
under, and `main` publishes the adapter's first image only once that change merges. That
revision is let through, says it ships nothing, and its other services are asked as ever.
A tree in which no service speaks a contract and that builds no adapter is not asked
anything, and says so.

The base is read from git alone. Where `--pull-head` names a pull request's head, the
checkout is the merge of that head into its base branch, and the base is that merge's
first parent: what the change would land on, though the base branch moved after the pull
request branched from it. Otherwise it is `--base`, what the branch held before a push or
a merge group, where the checkout's history holds it. A run that names neither, a push
that made its branch or rewrote it, a checkout that is not that merge, and one without the
history leave no base to read, and the adapter is refused, saying which.

`--directory` names a directory under the working directory, and its `plugin.toml`,
`Dockerfile` and `Cargo.toml` are read only where each resolves beneath it.

Exit 0 = every service says what its manifest names, 1 = one says otherwise, cannot be
asked, or an adapter built here is held to nothing (each named on standard error),
2 = usage or a manifest that cannot be read.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import orgs

ABOUT = "/lemonfiber/adapter/v1/about"
KEY_FILE = "lemonfiber.key"
#: What the image this tree builds is tagged, here and by the workflow's step that builds it.
BUILT = "first-party-live-built"
LOGGED = 20

#: A component of an image's path, as the distribution reference grammar spells one.
COMPONENT = r"[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*"
#: An image's registry path, without tag or digest: an optional registry host and port,
#: then one or more path components. It begins with a letter or a digit, so it is never
#: read as an option.
NAME = re.compile(rf"(?:[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::[0-9]+)?/)?{COMPONENT}(?:/{COMPONENT})*")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
#: What a path handed to docker may not hold: the separators of `-v` and `--tmpfs`, and
#: control characters.
UNSAFE = re.compile(r"[:,\x00-\x1f\x7f]")
#: What a push that made its branch names as the commit before it.
NONE_BEFORE = re.compile(r"0*")


class Unasked(Exception):
    """Why a service's `about` could not be asked."""


class Unread(Exception):
    """Why the commit a change is made on could not be read."""


def speakers(manifest: dict) -> list[dict]:
    """Every service of `manifest` that speaks a contract, in the order it declares them."""
    return [one for one in manifest.get("service", []) if one.get("speaks")]


def contract_port(service: dict) -> int | None:
    """The port `service` speaks its contracts on inside its container."""
    return next((service[key] for key in ("contract", "listens", "port") if key in service), None)


def path(raw: object) -> bool:
    """Whether `raw` is a path the manifest permits a container (`config_path`, `tmpfs`):
    absolute, not `/`, holding no `..` and no interpolation, and nothing docker would read
    as a separator."""
    return (
        isinstance(raw, str)
        and raw.startswith("/")
        and raw != "/"
        and ".." not in raw.split("/")
        and "$" not in raw
        and UNSAFE.search(raw) is None
    )


def argument(raw: object) -> bool:
    """Whether `raw` is one of the constant arguments a manifest may hand its image's
    entrypoint (ARCH-R407)."""
    return (
        isinstance(raw, str)
        and 1 <= len(raw) <= 256
        and "$" not in raw
        and "{{" not in raw
        and re.search(r"[\x00-\x1f\x7f]", raw) is None
    )


def unfit(service: dict) -> str | None:
    """What of `service` cannot be handed to `docker run` as it stands, or none where all
    of it can."""
    port = contract_port(service)
    args = service.get("args", [])
    tmpfs = service.get("tmpfs", [])
    if not isinstance(service.get("image"), str) or NAME.fullmatch(service["image"]) is None:
        return f"its image {service.get('image')!r} is not a registry path"
    if not isinstance(service.get("digest"), str) or DIGEST.fullmatch(service["digest"]) is None:
        return f"its digest {service.get('digest')!r} is not sha256: and 64 lowercase hexadecimal digits"
    if port is None:
        return "it declares no port it speaks its contracts on"
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return f"its port {port!r} is not a whole number from 1 to 65535"
    if not path(service.get("config_path", "/config")):
        return f"its config_path {service.get('config_path')!r} is not a path it may mount at"
    if not isinstance(tmpfs, list) or not all(path(one) for one in tmpfs):
        return f"its tmpfs {tmpfs!r} is not a list of paths it may mount at"
    if not isinstance(args, list) or len(args) > 16 or not all(argument(one) for one in args):
        return f"its args {args!r} are not up to sixteen constant arguments (ARCH-R407)"
    return None


def differs(declared: list[str], said: list[str]) -> str | None:
    """How what a service says it speaks differs from what its manifest names, or none
    where the two are one set."""
    if set(declared) == set(said):
        return None
    return f"it says it speaks {sorted(set(said))}, and plugin.toml names {sorted(set(declared))}"


def docker(*arguments: str) -> subprocess.CompletedProcess[str]:
    """`docker` run with `arguments`, what it said kept."""
    return subprocess.run(["docker", *arguments], capture_output=True, text=True, check=False)


def published(container: str, port: int) -> int:
    """The port of this host's loopback that the port `port` of `container` is reached at."""
    answered = docker("port", container, f"{port}/tcp")
    for line in answered.stdout.splitlines():
        host, _, at = line.strip().partition(":")
        if host == "127.0.0.1" and at.isdigit():
            return int(at)
    raise Unasked(f"its port {port} was published nowhere on 127.0.0.1")


def running(container: str) -> bool:
    """Whether `container` is still running."""
    return docker("inspect", "-f", "{{.State.Running}}", container).stdout.strip() == "true"


def last_said(container: str) -> str:
    """The last lines `container` wrote."""
    logged = docker("logs", "--tail", str(LOGGED), container)
    return (logged.stdout + logged.stderr).strip()


def about(port: int, key: str) -> tuple[int, object]:
    """The status and the body `about` answers on this host's loopback at `port` under `key`."""
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{ABOUT}", headers={"Authorization": f"Bearer {key}"}
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as answer:
            return answer.status, json.loads(answer.read())
    except urllib.error.HTTPError as refused:
        return refused.code, None


def answered(container: str, port: int, key: str) -> tuple[int, object, str]:
    """What `about` answers the adapter in `container` once, and how to name it."""
    try:
        status, body = about(published(container, port), key)
    except (OSError, ValueError, http.client.HTTPException) as unanswered:
        return 0, None, f"no answer ({unanswered})"
    return status, body, f"{status}"


def speaks_in(body: object) -> list[str]:
    """The contracts an `about` answering `body` names."""
    speaks = body.get("speaks") if isinstance(body, dict) else None
    if not isinstance(speaks, list) or not all(isinstance(one, str) for one in speaks):
        raise Unasked("its about named no list of contracts under `speaks`")
    return speaks


def said_by(container: str, port: int, key: str, within: float) -> list[str]:
    """The contracts the adapter in `container` names in its `about`, asked within
    `within` seconds of its start."""
    deadline = time.monotonic() + within
    while True:
        if not running(container):
            raise Unasked(f"it stopped before it answered; it said:\n{last_said(container)}")
        status, body, last = answered(container, port, key)
        if status == 200:
            return speaks_in(body)
        if time.monotonic() >= deadline:
            raise Unasked(f"its about did not answer 200 within {within:g}s; the last answer was {last}")
        time.sleep(1)


def ask(image: str, service: dict, within: float) -> list[str]:
    """What `service`, started from `image` as lemonfiber runs an adapter, says it speaks."""
    wrong = unfit(service)
    if wrong is not None:
        raise Unasked(wrong)
    port = contract_port(service)
    configuration = pathlib.Path(tempfile.mkdtemp(prefix="spoken-"))
    key = secrets.token_hex(24)
    (configuration / KEY_FILE).write_text(key, encoding="utf-8")
    (configuration / KEY_FILE).chmod(0o600)
    container = f"spoken-{secrets.token_hex(6)}"
    started = docker(
        "run", "-d", "--name", container,
        "--user", f"{os.getuid()}:{os.getgid()}",
        "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        *[part for path in service.get("tmpfs", []) for part in ("--tmpfs", path)],
        "-v", f"{configuration}:{service.get('config_path', '/config')}:ro",
        "-p", f"127.0.0.1::{port}",
        "--", image, *service.get("args", []),
    )  # fmt: skip
    try:
        if started.returncode != 0:
            raise Unasked(f"it could not be started from {image}: {started.stderr.strip()}")
        return said_by(container, port, key, within)
    finally:
        docker("rm", "-f", container)
        shutil.rmtree(configuration, ignore_errors=True)


def beneath(root: pathlib.Path, raw: str) -> pathlib.Path | None:
    """`raw` resolved, where it lies under `root`; none where it leads out of it."""
    path = (root / raw).resolve()
    return path if path.is_relative_to(root) else None


def built_here(root: pathlib.Path) -> bool:
    """Whether the image the `Dockerfile` under `root` builds was built, as [`BUILT`]."""
    done = subprocess.run(
        ["docker", "build", "-q", "-t", BUILT, "."], cwd=root, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        print(f"the image this tree builds could not be built:\n{done.stderr.strip()}", file=sys.stderr)
    return done.returncode == 0


def read(directory: str) -> tuple[pathlib.Path, dict, bool] | int:
    """The tree under `directory`, its manifest, and whether it builds an adapter, or the
    exit status where it cannot be read."""
    root = beneath(pathlib.Path.cwd().resolve(), directory)
    found = root and beneath(root, "plugin.toml")
    dockerfile = root and beneath(root, "Dockerfile")
    crate = root and beneath(root, "Cargo.toml")
    if not found or not dockerfile or not crate:
        print(f"{directory} leads out of the working directory", file=sys.stderr)
        return 2
    try:
        manifest = tomllib.loads(found.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as unread:
        print(f"plugin.toml could not be read: {unread}", file=sys.stderr)
        return 2
    return root, manifest, dockerfile.is_file() and crate.is_file()


def holds(service: dict, image: str, within: float) -> bool:
    """Whether `service`, started from `image`, says it speaks what its manifest names,
    each answer said."""
    try:
        said = ask(image, service, within)
    except Unasked as why:
        print(f"service {service['id']}: its about could not be asked: {why}", file=sys.stderr)
        return False
    wrong = differs(service["speaks"], said)
    if wrong is not None:
        print(f"service {service['id']}: {wrong} (ARCH-R508)", file=sys.stderr)
        return False
    print(f"service {service['id']} says it speaks {sorted(set(said))}, as plugin.toml names them")
    return True


def git(root: pathlib.Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """`git` run under `root` with `arguments`, what it said kept."""
    return subprocess.run(["git", *arguments], cwd=root, capture_output=True, text=True, check=False)


def base_of(root: pathlib.Path, base: str, pull_head: str) -> str:
    """The commit the change checked out at `root` is made on: the first parent of the merge
    of `pull_head` where a pull request's head is named, and otherwise `base`, as the
    history of the checkout names it."""
    if pull_head:
        parents = git(root, "rev-parse", "HEAD^@").stdout.split()
        if len(parents) != 2 or parents[1] != pull_head:
            raise Unread(f"the checkout is not the merge of the pull request's head {pull_head} into its base")
        return parents[0]
    if NONE_BEFORE.fullmatch(base):
        raise Unread("this run names no commit it changes from")
    history = git(root, "rev-list", "HEAD").stdout.split()
    if base not in history:
        raise Unread(f"{base} is not in the history this checkout holds")
    return history[history.index(base)]


def built_at(root: pathlib.Path, commit: str) -> bool:
    """Whether `commit` builds an adapter in the directory `root`."""
    listed = git(root, "ls-tree", "--name-only", "--end-of-options", commit, "Dockerfile", "Cargo.toml")
    if listed.returncode != 0:
        raise Unread(f"{commit} cannot be read in this checkout: {listed.stderr.strip()}")
    return len(listed.stdout.split()) == 2


def added(root: pathlib.Path, base: str, pull_head: str, image: str) -> bool:
    """Whether the tree at `root`, no speaking service of which runs `image`, the adapter it
    builds, is the change that adds that adapter, said either way."""
    unrun = f"this tree builds an adapter, and no service of plugin.toml that speaks a contract runs {image}"
    try:
        commit = base_of(root, base, pull_head)
        before = built_at(root, commit)
    except Unread as why:
        print(
            f"{unrun}; only the change that adds the adapter may leave it so, and whether this is that "
            f"change cannot be told: {why} (REPO-R120)",
            file=sys.stderr,
        )
        return False
    if before:
        print(
            f"{unrun}, so nothing holds what it says it speaks to the manifest; only the change that adds the "
            f"adapter may leave it so, and {commit}, which this changes, builds one already (REPO-R120)",
            file=sys.stderr,
        )
        return False
    said = (
        f"this change adds an adapter that no service of plugin.toml runs, so this revision ships nothing: no "
        f"train tag publishes it, and every later change is refused until a service runs {image} (REPO-R120)"
    )
    print(f"::warning::{said}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write(f"### This revision ships nothing\n\n{said[0].upper()}{said[1:]}.\n")
    return True


def all_hold(speaking: list[dict], ours: list[dict], built: bool, within: float) -> bool:
    """Whether every service of `speaking` says what its manifest names, each asked though one
    before it says otherwise: from the image built here where it is one of `ours` and
    `built` says there is one, and from its pin otherwise."""
    held = True
    for one in speaking:
        image = BUILT if one in ours and built else f"{one['image']}@{one['digest']}"
        held = holds(one, image, within) and held
    return held


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repository", required=True)
    parser.add_argument("--directory", default=".")
    parser.add_argument("--built", action="store_true")
    parser.add_argument("--within", type=float, default=60.0)
    parser.add_argument("--base", default="")
    parser.add_argument("--pull-head", default="")
    asked = parser.parse_args(argv)
    tree = read(asked.directory)
    if isinstance(tree, int):
        return tree
    root, manifest, builds_adapter = tree
    own = orgs.image_of(asked.repository.lower())
    speaking = speakers(manifest)
    ours = [one for one in speaking if own is not None and one.get("image") == own]
    image_built = own or "the image this repository builds"
    if builds_adapter and not ours and not added(root, asked.base, asked.pull_head, image_built):
        return 1
    if not speaking:
        print("No service of plugin.toml speaks a contract, so no adapter is asked what it speaks.")
        return 0
    built = asked.built
    if ours and not built and (root / "Dockerfile").is_file():
        if not built_here(root):
            return 1
        built = True
    return 0 if all_hold(speaking, ours, built, asked.within) else 1


if __name__ == "__main__":
    sys.exit(main())
