#!/usr/bin/env python3
"""Which repositories a version cuts, and which its goal gate searches — OPS-R58.

Two questions that used to be one list, and were not the same question. `repos`
is what a version *cuts*: execute tags every one of them, so a name in it is a
release. The gate asks something else — where the work satisfying the goals
landed — and read `repos` for want of anywhere better to look.

It costs both ways round. `0.10.0` names only `lemonfiber`, and `ARCH-R55` is
cited only in `lemonfiber-web`: its gate calls that goal unmet for a reason that
has nothing to do with the work. `0.9.0` avoided that by putting `lemonfiber-web`
in `repos` — and so declared a release stream it cuts nothing from. Nobody has
been hurt by that yet only because the last version to go through
`execute-version` was `0.7.0` and everything since was tagged by hand; the first
one that does not will tag `lemonfiber-web`, whose `publish.yml` fires on a
version tag and would publish a build nobody asked for.

So a manifest may say `satisfied_in`, and where it does not, the streams it cuts
are searched: the two coincide for every version so far, and a default that keeps
them coinciding is the one that needs no migration.

A version that cuts a repository building one of the stack's own images is cut
in two steps (OPS-R86): those repositories are tagged first, and the rest once
the bundle the core embeds pins what those tags published. The registry, not the
manifest, says which repositories those are: a `[[repo]]` entry in
`30-repos/repos.toml` carrying `service` builds the image of that stack service.
Whether a repository builds an image is a fact about the repository, and every
version that cuts it reads the same answer.

A first-party plugin's repository is tagged in that first step too, where it
builds an image (OPS-R86): a `[[repo]]` entry carrying `plugin` is `<id>` in the
`lemonfiber-plugins` organisation (ADR-0067), and says with `image` whether it builds one. One that builds none is never tagged:
the bundle pins it by revision and tree digest (REPO-R97). A repository carrying
`service` is a first-party plugin that builds an image too, its id the service's.
A tag on any of them publishes the images the bundle pins at that release, and
every version that cuts the core cuts each of them, so a manifest not yet released
that names the core and leaves one out is refused.

Usage:
  manifest_repos.py --version X.Y.Z --for cut|searched|images|plugins|others
Prints one repository per line; `images` prints `<repo>\t<service>\t<image>`,
`plugins` prints `<repo>\t<id>`. `images`, `plugins` and `others` together are
`cut`, and any of them may be empty. Exit 0 = printed, 1 = no such manifest, a
registry entry that breaks 30-repos/README.md or OPS-R86, or a manifest that cuts the
core without a first-party plugin, 2 = usage.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tomllib

from orgs import PLUGINS_ORG
from patterns import STATES
from patterns import VERSION as VERSION_RE

VERSIONS_DIR = pathlib.Path("70-operations/versions")
REGISTRY = pathlib.Path("30-repos/repos.toml")

#: What a version cuts. Every name here is tagged at execute.
CUT = "repos"
#: Where its goals were satisfied. Naming one here tags nothing.
SEARCHED = "satisfied_in"

#: The repositories a version ships and its goal gate does not read, each with the reason
#: (OPS-R104).
NOT_READ = "not_read"

#: The registry field naming the stack service a repository builds the image of.
SERVICE = "service"
#: Where every image lemonfiber builds is published (30-repos/README.md).
IMAGE_HOME = "ghcr.io/lemonfiber"
#: What a repository building a service's image is called (30-repos/README.md).
REPO_PREFIX = "lemonfiber-"
#: What a repository holding code that adapters share is called (30-repos/README.md).
KIT_PREFIX = "adapter-kit-"
#: A stack service id. It becomes part of an image reference handed to docker,
#: so it is held to lowercase words joined by single dashes.
SERVICE_ID = re.compile(r"\A[a-z0-9]+(?:-[a-z0-9]+)*\Z")

#: The registry field naming the plugin repository that runs the image a repository
#: builds as its upstream and moves its pin (OPS-R93).
PINNED_IN = "pinned_in"
#: The registry field naming the first-party plugin a repository publishes.
PLUGIN = "plugin"
#: The registry field naming the organisation a repository is in.
ORG = "org"
#: A plugin id, as a plugin's manifest and the catalogue write it.
PLUGIN_ID = re.compile(r"\A[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
#: The registry field saying whether a first-party plugin's repository builds an image,
#: which is what makes it a stream the train tags (OPS-R86).
BUILDS = "image"

#: The field marking a stable release, the one version that locks no goal (OPS-R30).
STABLE = "stable"

#: The core's repository: the one whose releases carry the changelog, and whose
#: every version cuts each first-party plugin.
CORE = "lemonfiber"
#: The states after which a manifest is a record rather than a plan.
SETTLED = STATES[STATES.index("released") :]


def cut(data: dict) -> list[str]:
    """The release streams this version tags."""
    return [str(name) for name in data.get(CUT, [])]


def searched(data: dict) -> list[str]:
    """The repositories the goal gate reads commit messages from.

    Falls back to the streams rather than to nothing: a manifest that says
    nothing is every manifest written before this existed, and searching none of
    them would report every goal unmet — a gate that fails loudly for a reason
    that is not true is no better than one that passes quietly for a reason that
    is not either.
    """
    named = data.get(SEARCHED)
    if not named:
        return cut(data)
    return [str(name) for name in named]


def unjudgeable(data: dict, name: str) -> str | None:
    """Why a manifest's goals cannot be judged, or None where they can (OPS-R30).

    A version locking nothing is a manifest somebody has not finished, and a gate
    reading it would pass over nothing. A stable release locks nothing on purpose,
    because it releases what the version before it shipped, and says so with
    `stable = true`; a goal on it is a feature in the release that promises none.
    """
    goals = [str(goal) for goal in data.get("goals", [])]
    if data.get(STABLE) is True:
        if goals:
            return (
                f"{name} is a stable release and locks {', '.join(goals)}; "
                "a stable release locks no goal (OPS-R30)"
            )
        return None
    if not goals:
        return f"{name} locks no goals and is not marked `{STABLE} = true` (OPS-R30)"
    return None


def image_repos(registry: dict) -> dict[str, str]:
    """Every governed repository that builds a stack image, mapped to its service.

    An entry whose name is not `lemonfiber-<service>`, or whose service is not a
    service id, is refused rather than skipped: skipped, it would be cut with the
    core in one step, which is the release OPS-R86 rules out.
    """
    found = {}
    for entry in registry.get("repo", []):
        if SERVICE not in entry:
            continue
        name, service = str(entry.get("name", "")), str(entry[SERVICE])
        if not SERVICE_ID.match(service):
            sys.exit(f"::error::{REGISTRY}: {name}'s {SERVICE} {service!r} is not a service id")
        if name != f"{REPO_PREFIX}{service}":
            sys.exit(
                f"::error::{REGISTRY}: {name} builds {service!r}, so 30-repos/README.md names it "
                f"{REPO_PREFIX}{service}"
            )
        found[name] = service
    return found


def plugin_repos(registry: dict) -> dict[str, str]:
    """Every governed repository that publishes a first-party plugin, mapped to its id.

    Refused rather than skipped where the name is not the id, the repository is not in
    the plugins' organisation, the id is not a plugin id, the entry also builds a stack service, or it does not say with
    `image = true` or `false` whether it builds an image: skipped, it would be cut
    with the core in one step, and the bundle would pin a release not yet tagged.
    """
    found = {}
    for entry in registry.get("repo", []):
        if PLUGIN not in entry:
            continue
        name, plugin = str(entry.get("name", "")), str(entry[PLUGIN])
        if not PLUGIN_ID.match(plugin):
            sys.exit(f"::error::{REGISTRY}: {name}'s {PLUGIN} {plugin!r} is not a plugin id")
        if name != plugin:
            sys.exit(f"::error::{REGISTRY}: {name} publishes {plugin!r}, so it is named {plugin}")
        if entry.get(ORG) != PLUGINS_ORG:
            sys.exit(f"::error::{REGISTRY}: {name} publishes {plugin!r}, so it is in {ORG} = {PLUGINS_ORG!r}")
        if SERVICE in entry:
            sys.exit(f"::error::{REGISTRY}: {name} carries both {SERVICE} and {PLUGIN}")
        if not isinstance(entry.get(BUILDS), bool):
            sys.exit(
                f"::error::{REGISTRY}: {name} carries {PLUGIN} and does not say "
                f"`{BUILDS} = true` or `{BUILDS} = false`"
            )
        found[name] = plugin
    return found


def pinned_repos(registry: dict) -> dict[str, str]:
    """Every repository building the image a first-party plugin runs as its upstream,
    mapped to the plugin's repository, which moves the pin (OPS-R93).

    Refused rather than skipped where the plugin's repository is not a first-party
    plugin's, the name is not `lemonfiber-<plugin id>`, or the entry also carries
    `service` or `plugin`: either would have the train cut it, which it never does.
    """
    plugins = plugin_repos(registry)
    found = {}
    for entry in registry.get("repo", []):
        if PINNED_IN not in entry:
            continue
        name, pinned = str(entry.get("name", "")), str(entry[PINNED_IN])
        if pinned not in plugins:
            sys.exit(
                f"::error::{REGISTRY}: {name}'s {PINNED_IN} {pinned!r} is no first-party plugin's repository"
            )
        if name != f"{REPO_PREFIX}{plugins[pinned]}":
            sys.exit(
                f"::error::{REGISTRY}: {name} builds the upstream of {pinned}, so it is "
                f"named {REPO_PREFIX}{plugins[pinned]}"
            )
        if SERVICE in entry or PLUGIN in entry:
            sys.exit(
                f"::error::{REGISTRY}: {name} carries {PINNED_IN} beside {SERVICE} or "
                f"{PLUGIN}, and the train cuts no repository it names"
            )
        found[name] = pinned
    return found


def train_plugins(registry: dict) -> dict[str, str]:
    """The first-party plugins whose repository builds an image, which the train tags:
    every repository building a stack service's image, by its service, and every
    plugin's repository saying `image = true`."""
    building = {str(entry.get("name", "")) for entry in registry.get("repo", []) if entry.get(BUILDS) is True}
    return {
        **image_repos(registry),
        **{name: plugin for name, plugin in plugin_repos(registry).items() if name in building},
    }


def images(data: dict, registry: dict) -> list[tuple[str, str, str]]:
    """The stack images this version tags first, as (repo, service, image)."""
    built = image_repos(registry)
    return [(name, built[name], f"{IMAGE_HOME}/{built[name]}") for name in cut(data) if name in built]


def plugins(data: dict, registry: dict) -> list[tuple[str, str]]:
    """The first-party plugins this version tags first, as (repo, id)."""
    published = train_plugins(registry)
    return [(name, published[name]) for name in cut(data) if name in published]


def first(data: dict, registry: dict) -> list[str]:
    """Every stream this version tags before the core, the image repositories among them."""
    return [name for name, _ in plugins(data, registry)]


def others(data: dict, registry: dict) -> list[str]:
    """The streams this version tags once the core embeds what the first step published."""
    early = set(first(data, registry))
    return [name for name in cut(data) if name not in early]


def unlisted_plugins(data: dict, registry: dict) -> list[str]:
    """The first-party plugins building an image that a manifest not yet released cuts
    the core without (OPS-R86)."""
    named = cut(data)
    if data.get("status") in SETTLED or CORE not in named:
        return []
    return [name for name in train_plugins(registry) if name not in named]


def shipped(registry: dict) -> list[str]:
    """Every repository a version that cuts the core ships code or a manifest of beside
    the core's own: each first-party plugin, each image a service runs or a plugin pins,
    and each adapter kit (OPS-R104)."""
    kits = [str(entry["name"]) for entry in registry["repo"] if str(entry["name"]).startswith(KIT_PREFIX)]
    return [*image_repos(registry), *plugin_repos(registry), *pinned_repos(registry), *kits]


def not_read(data: dict) -> dict[str, str]:
    """Each repository the manifest says its goal gate does not read, with the reason."""
    return {str(name): str(reason) for name, reason in data.get(NOT_READ, {}).items()}


def owes_reading(data: dict) -> bool:
    """Whether a manifest answers for every repository it ships: one not yet released
    that cuts the core (OPS-R104)."""
    return data.get("status") not in SETTLED and CORE in cut(data)


def unread(data: dict, registry: dict) -> list[str]:
    """The repositories a manifest ships, does not have searched, and gives no reason for."""
    if not owes_reading(data):
        return []
    named = {*searched(data), *(name for name, reason in not_read(data).items() if reason.strip())}
    return [name for name in shipped(registry) if name not in named]


def unlisted(missing: list[str]) -> str:
    """What is wrong with a manifest that cuts the core without `missing`."""
    return (
        f"cuts {CORE} and not {', '.join(missing)}; every version that cuts the core "
        "cuts each first-party plugin that builds an image (OPS-R86)"
    )


def manifest_for(version: str) -> pathlib.Path:
    """The manifest path for a validated version, built from a constant base."""
    if not VERSION_RE.match(version):
        sys.exit(f"::error::version must be X.Y.Z, got {version!r}")
    path = (VERSIONS_DIR / f"{version}.toml").resolve()
    if not path.is_relative_to(VERSIONS_DIR.resolve()):
        sys.exit(f"::error::path escapes {VERSIONS_DIR}")  # pragma: no cover
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument(
        "--for", dest="asked", required=True, choices=("cut", "searched", "images", "plugins", "others")
    )
    a = ap.parse_args()

    path = manifest_for(a.version)
    if not path.is_file():
        print(f"::error::no manifest at {path}", file=sys.stderr)
        return 1
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if a.asked in ("images", "plugins", "others"):
        registry = tomllib.loads(REGISTRY.read_text(encoding="utf-8"))
        cut_pinned = [name for name in cut(data) if name in pinned_repos(registry)]
        if cut_pinned:
            print(
                f"::error::{path.name} cuts {', '.join(cut_pinned)}, which the train never "
                "cuts: the plugin running each image pins it (OPS-R93)",
                file=sys.stderr,
            )
            return 1
        missing = unlisted_plugins(data, registry)
        if missing:
            print(f"::error::{path.name} {unlisted(missing)}", file=sys.stderr)
            return 1
        listed = {"images": images, "plugins": plugins}
        rows = (
            ["\t".join(row) for row in listed[a.asked](data, registry)]
            if a.asked in listed
            else others(data, registry)
        )
        if rows:
            print("\n".join(rows))
        return 0
    names = cut(data) if a.asked == "cut" else searched(data)
    # A version that cuts nothing is a manifest somebody has not finished. Said
    # here rather than left for whichever `while read` loop iterates over an
    # empty file and reports success for having done nothing.
    if not names:
        print(f"::error::{path.name} names no repositories to {a.asked}", file=sys.stderr)
        return 1
    print("\n".join(names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
