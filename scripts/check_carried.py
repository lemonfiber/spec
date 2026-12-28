#!/usr/bin/env python3
"""A release carries nothing older than its source — OPS-R101.

Some of what the core's release carries reaches it only through a pin a person moves:
the web app, embedded as a submodule; a first-party plugin that builds no image, pinned
in the bundle by revision; the catalogue itself. The goal gate reads each of those
repositories at its `main`, so a pin left behind shows nowhere: a goal reads as met by
work the release does not hold.

Each is read here at its pin and compared with its `main` over the paths
`30-repos/repos.toml` lists as `carried` for it, which are the ones that reach the
release. A `main` that differs in none of them is not ahead of the pin in anything.

- The web app's submodule pins a built tree, whose commit names the tag and the commit it
  was built from. Both are held to what the repository says they are.
- Every plugin the embedded bundle pins that the train does not tag is read at its
  revision. One the train tags is held to the tag by `check_bundle_pins.py`.
- An image built in a repository of its own (OPS-R93) is read at the commit the manifest
  of the plugin running it pins, and `image_inputs.py` answers whether that repository's
  `main` builds another. It is asked of the plugins this step tags, whose tags never
  move, and of the ones the train does not tag.
- In the step that tags the core, the catalogue is read at the commit the core embeds, and
  the web app names the digest of the contract its client was generated from, which has to
  be the digest of the contract the core publishes.

Usage:
  check_carried.py --core <core checkout> --step images|streams

Run from the spec checkout, after `train_step.py`, whose `tagging.txt` names what the
step tags. Every repository read is public and is cloned from its `main`.

Exit 0 = nothing carried is behind, 1 = something is, or it could not be read, 2 = usage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable

import embedded_bundle
import manifest_repos
import orgs
import submodule_pins
import train_step
from paths import within_cwd

#: Where a repository is cloned from.
FORGE = "https://github.com"
#: The repository building the web app the core embeds.
WEB = "lemonfiber-web"
#: The registry field listing the paths of a repository that reach the core's release.
CARRIED = "carried"
#: A path of that list: plain, or the one exclusion git reads, by the end of a name.
PATH = re.compile(
    r"\A(?:\w[\w.-]*(?:/\w[\w.-]*)*|:\(exclude,glob\)\*\*/\*(?:\.[a-z]+)+)\Z",
    re.ASCII,
)

#: What the commit of a built web app says of itself.
BUILT = re.compile(r"\AThe app as built at (v\d+\.\d+\.\d+), from ([0-9a-f]{40})\.\Z")
#: What the built app declares about itself, at its root.
DECLARED = "app.json"
#: The field of it naming the contract its client was generated from.
CONTRACT = "contract"
#: The contract the core publishes, and the part of it no client is generated from.
PUBLISHED = pathlib.Path("contract/web-api")
EXAMPLES = "examples"

#: The tag of an image published from a commit.
FROM_COMMIT = re.compile(r"\Amain-([0-9a-f]{12})\Z")
COMMIT = re.compile(r"\A[0-9a-f]{40}\Z")

MANIFEST = "plugin.toml"
IMAGE_INPUTS = pathlib.Path(__file__).resolve().parent / "image_inputs.py"
#: How many changed paths a refusal names before it counts the rest.
NAMED = 3


class Unread(Exception):
    """What could not be read; the message says what and why."""


def git(at: pathlib.Path, *args: str) -> str:
    """What one git command printed, or why it could not say."""
    done = subprocess.run(["git", "-C", str(at), *args], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        lines = done.stderr.strip().splitlines()
        raise Unread(lines[-1] if lines else f"git {args[0]} exited {done.returncode}")
    return done.stdout


class Sources:
    """Each repository's `main`, cloned once, and what the registry says of it."""

    def __init__(self, registry: dict, box: pathlib.Path):
        self.registry = registry
        self.box = box

    def clone(self, name: str) -> pathlib.Path:
        """The whole history of `name`, with no file contents until one is asked for."""
        into = self.box / name
        if not into.is_dir():
            address = f"{FORGE}/{orgs.full_name(self.registry, name)}.git"
            git(self.box, "clone", "--quiet", "--bare", "--filter=blob:none", "--", address, name)
        return into

    def head(self, name: str) -> str:
        """The commit the `main` of `name` is at."""
        return git(self.clone(name), "rev-parse", "HEAD").strip()

    def carried(self, name: str) -> list[str]:
        """The paths of `name` that reach the release, as the registry lists them."""
        entry = next((one for one in self.registry.get("repo", []) if one.get("name") == name), {})
        listed = entry.get(CARRIED)
        if not listed or not isinstance(listed, list):
            raise Unread(f"{manifest_repos.REGISTRY} lists no `{CARRIED}` path for it")
        for path in listed:
            if not isinstance(path, str) or not PATH.match(path):
                raise Unread(f"{manifest_repos.REGISTRY} lists {path!r} as `{CARRIED}`, which is no path this reads")
        return listed

    def behind(self, name: str, commit: str) -> list[str]:
        """What is wrong with carrying `name` at `commit`: nothing where its `main` differs
        from it in no path that reaches the release."""
        paths, clone, head = self.carried(name), self.clone(name), self.head(name)
        if not COMMIT.match(commit):
            raise Unread(f"it is pinned at {commit!r}, which is not a full commit")
        if commit not in git(clone, "rev-list", head).split():
            raise Unread(f"it is pinned at {commit[:12]}, which its main does not hold")
        moved = git(clone, "diff", "--no-renames", "--name-only", "-z", commit, head, "--", *paths)
        changed = [path for path in moved.split("\0") if path]
        if not changed:
            return []
        more = f" and {len(changed) - NAMED} more" if len(changed) > NAMED else ""
        named = f"{', '.join(changed[:NAMED])}{more}"
        return [f"the release carries it at {commit[:12]}, and its main at {head[:12]} has changed {named}"]


def pinned(core: pathlib.Path, name: str) -> str:
    """The commit the core pins the submodule `name` at."""
    declared = submodule_pins.declared(git(core, "show", "HEAD:.gitmodules"))
    paths = [path for held, path in declared if held == name]
    if len(paths) != 1:
        raise Unread(f"the core embeds it {len(paths)} times, not once")
    return git(core, "rev-parse", f"HEAD:{paths[0]}").strip()


def web_source(sources: Sources, built: str) -> str:
    """The commit the embedded app was built from, held to the tags it names."""
    clone = sources.clone(WEB)
    found = BUILT.match(git(clone, "log", "-1", "--format=%s", built).strip())
    if found is None:
        raise Unread(f"the core embeds {built[:12]}, which does not say what it was built from")
    release, source = found.groups()
    for tag, commit in ((f"built-{release}", built), (release, source)):
        held = git(clone, "rev-parse", f"refs/tags/{tag}^{{commit}}").strip()
        if held != commit:
            raise Unread(f"its tag {tag} names {held[:12]}, and the embedded app says {commit[:12]}")
    return source


def digest(contract: pathlib.Path) -> str:
    """The digest of the contract a client is generated from: of a line per file, its
    sha256 and its path, in the order of the paths."""
    files = sorted(path.relative_to(contract).as_posix() for path in contract.rglob("*") if path.is_file())
    lines = [
        f"{hashlib.sha256((contract / name).read_bytes()).hexdigest()}  {name}\n"
        for name in files
        if name.partition("/")[0] != EXAMPLES
    ]
    if not lines:
        raise Unread(f"the core publishes no contract at {PUBLISHED}")
    return "sha256:" + hashlib.sha256("".join(lines).encode()).hexdigest()


def generated_from(sources: Sources, built: str, core: pathlib.Path) -> list[str]:
    """What is wrong with the contract the embedded app's client was generated from."""
    try:
        declared = json.loads(git(sources.clone(WEB), "show", f"{built}:{DECLARED}"))
    except json.JSONDecodeError as broken:
        raise Unread(f"the embedded {DECLARED} cannot be read: {broken}") from broken
    named = declared.get(CONTRACT) if isinstance(declared, dict) else None
    if named is None:
        return [f"the embedded {DECLARED} does not name the contract its client was generated from"]
    published = digest(core / PUBLISHED)
    if named != published:
        return [f"its client was generated from the contract {named}, and the core publishes {published}"]
    return []


def web(sources: Sources, core: pathlib.Path, step: str) -> list[str]:
    """What is wrong with the web app the core embeds."""
    built = pinned(core, WEB)
    said = sources.behind(WEB, web_source(sources, built))
    return said + (generated_from(sources, built, core) if step == train_step.STREAMS else [])


def manifest_at(sources: Sources, name: str, commit: str) -> dict:
    """The manifest of the plugin `name` at a commit."""
    try:
        return tomllib.loads(git(sources.clone(name), "show", f"{commit}:{MANIFEST}"))
    except tomllib.TOMLDecodeError as broken:
        raise Unread(f"its {MANIFEST} cannot be read: {broken}") from broken


def own_image(sources: Sources, builder: str, manifest: dict) -> list[str]:
    """What is wrong with the image of `builder` that a plugin's `manifest` pins."""
    image = orgs.image_of(f"{orgs.CORE_ORG}/{builder}")
    running = [one for one in manifest.get("service", []) if one.get("image") == image]
    if not running:
        raise Unread(f"its manifest runs no {image}")
    clone, head = sources.clone(builder), sources.head(builder)
    said = []
    for service in running:
        found = FROM_COMMIT.match(str(service.get("tag")))
        if found is None:
            raise Unread(f"its {service.get('id')} runs {image} at {service.get('tag')!r}, which names no commit")
        commit = git(clone, "rev-parse", f"{found.group(1)}^{{commit}}").strip()
        done = subprocess.run(
            [sys.executable, str(IMAGE_INPUTS), "--before", commit, "--after", head],
            cwd=clone,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            raise Unread(f"{builder} cannot be read: {done.stderr.strip().removeprefix('::error::')}")
        if done.stdout.strip() != "no":
            said.append(
                f"its {service.get('id')} runs {image} from {commit[:12]}, and {builder}'s main at "
                f"{head[:12]} builds another"
            )
    return said


def by_hand(registry: dict, bundle: dict) -> dict[str, str]:
    """Every plugin the bundle pins that the train does not tag, with its revision."""
    trained = manifest_repos.train_plugins(registry)
    untagged = {
        plugin: name for name, plugin in manifest_repos.plugin_repos(registry).items() if name not in trained
    }
    return {
        untagged[str(pin.get("id"))]: str(pin.get("revision"))
        for pin in embedded_bundle.pins(bundle)
        if str(pin.get("id")) in untagged
    }


def questions(
    sources: Sources, core: pathlib.Path, bundle: dict, step: str, tagging: list[str]
) -> list[tuple[str, Callable[[], list[str]]]]:
    """Each repository this step reads, and the question asked of it."""
    held = by_hand(sources.registry, bundle)
    asked = [(WEB, lambda: web(sources, core, step))]
    asked += [(name, lambda name=name, at=at: sources.behind(name, at)) for name, at in held.items()]
    at = {**dict.fromkeys(tagging if step == train_step.IMAGES else [], "HEAD"), **held}
    asked += [
        (plugin, lambda by=by, plugin=plugin: own_image(sources, by, manifest_at(sources, plugin, at[plugin])))
        for by, plugin in manifest_repos.pinned_repos(sources.registry).items()
        if plugin in at
    ]
    if step == train_step.STREAMS:
        catalogue = embedded_bundle.CATALOGUE
        asked.append((catalogue, lambda: sources.behind(catalogue, pinned(core, catalogue))))
    return asked


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--core", required=True)
    ap.add_argument("--step", required=True, choices=(train_step.IMAGES, train_step.STREAMS))
    a = ap.parse_args(argv)
    core = within_cwd(a.core)
    if not train_step.TAGGING.is_file():
        print(f"::error::no {train_step.TAGGING}, which train_step.py writes: nothing says what this step tags")
        return 1
    tagging = train_step.TAGGING.read_text(encoding="utf-8").split()
    registry = tomllib.loads(manifest_repos.REGISTRY.read_text(encoding="utf-8"))
    try:
        _, bundle = embedded_bundle.read(core)
    except embedded_bundle.Unread as why:
        print(f"::error::{why}")
        return 1

    said, read = [], []
    with tempfile.TemporaryDirectory() as box:
        for name, question in questions(Sources(registry, pathlib.Path(box)), core, bundle, a.step, tagging):
            read.append(name)
            try:
                said += [f"{name}: {one}" for one in question()]
            except (Unread, orgs.Unknown) as why:
                said.append(f"{name}: {why}")
    for problem in said:
        print(f"::error::{problem}")
    if said:
        print("::error::the release would carry what its source has moved past; nothing is tagged (OPS-R101)")
        return 1
    print(f"nothing carried is behind its source: {', '.join(dict.fromkeys(read))}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
