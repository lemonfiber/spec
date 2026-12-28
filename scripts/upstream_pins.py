#!/usr/bin/env python3
"""Move each upstream image a `plugin.toml` pins to the newest release of its major — REPO-R98.

An upstream image is one built in no repository of lemonfiber's two organisations, as
`orgs.py` reads an image (REPO-R112): lemonfiber's own images move when their repository
publishes one (`OPS-R90`, `OPS-R91`). For each upstream image this
finds the newest tag its registry publishes that

  - is spelled the way the pinned tag is spelled: the same prefix, the same number of
    dotted numbers and the same suffix, so `v3.41.3` follows `v3.40.0` and `4.5.5`
    follows `4.5.1`, while `12.0-rc7`, `4.0.16-develop` and `4.5.5.1234-ls200` are
    other spellings and are never taken. A fixed build tag, one ending in `-ls` and its
    build's number, follows only another: the numbers in its suffix and its build
    number count after its version, so `4.0.20.3014-ls327` follows `4.0.20.3014-ls326`
    and `5.2.5_v2.0.15-ls480` follows `5.2.4_v2.0.15-ls479`;
  - has the same first number as the pinned tag, which is its major. A major carries
    breaking changes and is the operator's decision (`E1-R10`), so a pin never crosses
    one here;
  - has a multi-architecture index publishing both `linux/amd64` and `linux/arm64`
    (`E1-R1`, `F2-R6`). The tags are read newest first, and each newer one whose index
    lacks a platform is passed over and named as a warning.

Where `--releases owner/name` names the repository on GitHub whose releases decide, a tag
is taken only where that repository lists a release of exactly that tag and marks it
neither a draft nor a pre-release, because some upstreams spell a pre-release as they
spell a release. A newer tag it lists as a pre-release or does not list is passed over and
named as a warning, and so is a rebuild of a pinned tag that is no full release. The pinned
tag itself may be gone from the list, as an upstream removes a pre-release a later one
follows, and a newer full release is still taken. Where its releases cannot be read, or it
lists not one tag of the pinned tag's spelling and major, nothing is taken and the image is
named as a problem: what a tag is spelled like never decides in their place.

The tag taken is resolved to the digest of that index. A tag that stays where it is can
still move: publishers rebuild a release on a patched base under the same tag, and the
digest follows that rebuild too.

A proof that runs the image's own program, or asks its service, may expect it to name
its release. The release a tag names is its dotted numbers, without the prefix and the
suffix it is spelled with, so `v3.8.0` names `3.8.0` and `4.0.21.3020-ls327` names
`4.0.21.3020`. Where the move names another release, every place a proof asking a
service that runs the image expects the old one, written whole, expects the new one
instead, as `plugin_pin.release_targets` and `plugin_pin.moved_text` write it, so the
proof goes on proving exactly the release that is pinned. Nothing else in the manifest
changes, and a proof left as written is named on the pull request, which is then not
armed to merge.

    upstream_pins.py plan     --manifest plugin.toml                JSON: each pin that would move, each problem
    upstream_pins.py apply    --manifest plugin.toml --image <i>    move it; JSON: the move, or null
    upstream_pins.py artifact --manifest plugin.toml --image <i>    `name=` the bump travels under
    upstream_pins.py admit    --manifest plugin.toml --image <i> --bump <dir> --move-out <move.json>
    upstream_pins.py message  --move move.json --log <url> [--root .]
    upstream_pins.py base     --manifest plugin.toml --service <s>  move its image's base; JSON: the move, or null
    upstream_pins.py base-message --move move.json --log <url>

`plan`, `apply`, `admit` and `base` take `--releases <owner/name>` too; empty is not given.

An image a plugin's repository builds on an upstream's under `images/<service>/`
(REPO-R113) moves its base by the same rules (REPO-R114): `plan` names each such move
under `bases`, and `base` writes it into that Dockerfile, its one `ARG VERSION=` and the
digest its last `FROM` pins and nothing else, on a rolling branch of its own,
`upstream-base/<service>`. Nothing is recorded for it: plugin.toml runs the image
`nested-image` publishes once the change merges, and that publish proposes it to the
manifest with every recording taken again.

The recordings are taken again and staged by `pin_bump.py`, in the job holding no
secret. `admit` runs in the job that holds the App's token and trusts none of what that
job wrote. It works the move out again from main's manifest and the registry, and
admits the bump only as `pin_bump.admitted_files` does. Only then is any of it written
into the checkout, and each path written is printed.

`message` writes the commit message to standard output and the pull request's title,
body and whether it may merge to `$GITHUB_OUTPUT`, from the move `admit` worked out and
the recordings in the checkout alone.

Every path named on the command line must lie inside the working directory, and no file
is read or written through a link (`paths.plain_read`, `paths.plain_write`).

Exit 0 = done, 1 = an image could not be read or moved (named on standard error), 2 = usage.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tomllib

import nested_images
import orgs
import paths
import pin_bump
import plugin_pin
import registry
import upstream_releases

#: The platforms an index must publish to be taken.
REQUIRED = {("linux", "amd64"), ("linux", "arm64")}
#: A fixed build's suffix, as LinuxServer.io writes one.
BUILD = re.compile(r"-ls\d+\Z")
#: The rolling branch each image's pin moves on, after the first service running it.
BRANCH = "upstream-pin/"
SERVICE_ID = re.compile(r"\A[a-z0-9][a-z0-9-]{0,62}\Z")
#: The rolling branch an image built on an upstream's moves its base on, before its service.
BASE_BRANCH = "upstream-base/"
#: The most of a Dockerfile read.
DOCKERFILE_LIMIT = 64 * 1024
#: The name a bump travels between the two jobs under, before its first service's id.
ARTIFACT = "upstream-pin-"
#: What a bump that cannot be committed as it stands raises.
Refused = plugin_pin.Refused
#: What the commit and the pull request cite.
CITED = "Spec: REPO-R98, E1-R1, E1-R10, ARCH-R121"
#: What a base's commit and pull request cite.
CITED_BASE = "Spec: REPO-R114, REPO-R113, E1-R1, E1-R10"


def upstream(image: str) -> bool:
    """Whether an image is an upstream's rather than one lemonfiber builds."""
    return orgs.built_in(image) is None


def version_of(tag: str) -> tuple[str, tuple[int, ...], str] | None:
    """A tag's prefix, numbers and suffix, or None for a tag with no number in it.

    The prefix is everything before the first digit; the numbers are the run of digits
    and single dots after it; the suffix is whatever follows the last number. Read by
    hand rather than by a pattern, so a long tag costs one pass.
    """
    start = next((at for at, char in enumerate(tag) if char.isdigit()), None)
    if start is None:
        return None
    numbers, current, at = [], "", start
    while at < len(tag):
        char = tag[at]
        if char.isdigit():
            current += char
        elif char == "." and current and at + 1 < len(tag) and tag[at + 1].isdigit():
            numbers.append(int(current))
            current = ""
        else:
            break
        at += 1
    numbers.append(int(current))
    return tag[:start], tuple(numbers), tag[at:]


def release_of(tag: str) -> str:
    """The release a tag names: its dotted numbers as written, without its prefix and
    suffix; empty for a tag with no number in it."""
    read = version_of(tag)
    if read is None:
        return ""
    prefix, _, suffix = read
    return tag[len(prefix) : len(tag) - len(suffix)]


def ordered(tag: str) -> tuple[str, int, str, tuple[int, ...]] | None:
    """How a tag is spelled and where it sorts: its prefix, how many numbers its version
    has, its suffix with every number in it written 0, and the numbers it sorts by.

    A fixed build tag's suffix is read for its numbers too, its build's last, because
    each build has a suffix of its own; any other tag's suffix is part of its spelling.
    """
    read = version_of(tag)
    if read is None:
        return None
    prefix, numbers, suffix = read
    if not BUILD.search(suffix):
        return prefix, len(numbers), suffix, numbers
    counted = tuple(int(number) for number in re.findall(r"\d+", suffix))
    return prefix, len(numbers), re.sub(r"\d+", "0", suffix), numbers + counted


def alike(current: str, tags: list[str]) -> dict[str, tuple[int, ...]]:
    """Each tag spelled like `current` and in its major, with the numbers it sorts by."""
    mine = ordered(current)
    if mine is None:
        return {}
    found = {}
    for tag in tags:
        theirs = ordered(tag)
        if theirs is not None and theirs[:3] == mine[:3] and theirs[3][0] == mine[3][0]:
            found[tag] = theirs[3]
    return found


def in_major(current: str, tags: list[str]) -> list[str]:
    """Each tag spelled like `current`, in its major and newer than it, newest first, then
    `current` itself."""
    keys = alike(current, [*tags, current])
    newer = [tag for tag in keys if keys[tag] > keys[current]]
    return [*sorted(newer, key=keys.__getitem__, reverse=True), current]


def newest_in_major(current: str, tags: list[str]) -> str:
    """The newest tag spelled like `current` and in its major; `current` if none is newer."""
    return in_major(current, tags)[0]


def pins(manifest: dict) -> tuple[dict[str, dict], list[str]]:
    """Each upstream image the manifest runs, with its pin and its services, and each
    image whose services disagree on its pin, which this does not move."""
    found: dict[str, dict] = {}
    apart: list[str] = []
    for service in manifest.get("service", []):
        image = service.get("image", "")
        if not upstream(image):
            continue
        held = found.setdefault(
            image, {"tag": service.get("tag", ""), "digest": service.get("digest", ""), "services": []}
        )
        held["services"].append(str(service.get("id", "")))
        if (held["tag"], held["digest"]) != (
            service.get("tag", ""),
            service.get("digest", ""),
        ) and image not in apart:
            apart.append(image)
    for image in apart:
        del found[image]
    return found, apart


class Decided:
    """The releases of the repository named to decide which tags are full releases, read once
    and only where a pin asks; with none named, every tag is taken as it is spelled."""

    def __init__(self, repository: str) -> None:
        self.repository = repository
        self.read: tuple[upstream_releases.Releases, str] | None = None

    def releases(self) -> tuple[upstream_releases.Releases, str]:
        """What the repository lists, or why it could not be read."""
        if self.read is None:
            self.read = upstream_releases.listed(self.repository)
        return self.read

    def refused(self, tags: list[str]) -> str:
        """Why none of `tags`, every one in one spelling and major, may be taken, or nothing."""
        if not self.repository:
            return ""
        releases, problem = self.releases()
        if problem:
            return problem
        if any(tag in releases for tag in tags):
            return ""
        return f"{self.repository} lists no release of any tag in its spelling and major"

    def early(self, tag: str) -> str:
        """Why `tag` is no full release, or nothing."""
        if not self.repository or self.releases()[0].get(tag):
            return ""
        if tag in self.releases()[0]:
            return f"{self.repository} lists it as a pre-release"
        return f"{self.repository} lists no release of it"


def move_of(image: str, held: dict, decided: Decided) -> tuple[dict | None, str, list[str]]:
    """Where an image's pin would move, None where it stays, or why it cannot be read, and
    each newer tag passed over, for publishing too few platforms or for being no full release.

    The tags are read newest first, and the first whose index publishes every platform
    in `REQUIRED`, and that `decided` says is a full release, is taken (`REPO-R98`, `E1-R1`).
    """
    first = held["services"][0]
    if not SERVICE_ID.match(first):
        return None, f"{image}: {first!r} is not a service id to name a branch after", []
    published, problem = registry.tags(image)
    if problem:
        return None, f"{image}: its tags could not be listed: {problem}", []
    if refused := decided.refused([held["tag"], *alike(held["tag"], published)]):
        return None, f"{image}: {refused}, so nothing is taken", []
    skipped: list[str] = []
    for tag in in_major(held["tag"], published):
        early = decided.early(tag)
        if early and tag != held["tag"]:
            skipped.append(f"{image}: {registry.printable(tag)} is not taken: {early}")
            continue
        digest, platforms, problem = registry.resolve(image, tag)
        if problem:
            return None, f"{image}: {tag} could not be resolved: {problem}", skipped
        if missing := REQUIRED - platforms:
            listed = ", ".join(f"{os_}/{arch}" for os_, arch in sorted(missing))
            skipped.append(f"{image}: {tag} does not publish {listed}, so it is not taken (F2-R6)")
            continue
        if (tag, digest) == (held["tag"], held["digest"]):
            return None, "", skipped
        if early:
            skipped.append(f"{image}: the rebuild of {tag} is not taken: {early}")
            return None, "", skipped
        return (
            {
                "image": image,
                "services": held["services"],
                "branch": f"{BRANCH}{first}",
                "from": {"tag": held["tag"], "digest": held["digest"]},
                "to": {"tag": tag, "digest": digest},
            },
            "",
            skipped,
        )
    return None, f"{image}: no tag from {held['tag']} on publishes every platform, so it stays", skipped


def plan(manifest: dict, only: str = "", releases: str = "") -> tuple[list[dict], list[str], list[str]]:
    """Every upstream pin that would move, every image that could not be read, and every
    newer tag passed over, for publishing too few platforms or for being no full release
    where the repository `releases` names decides."""
    decided = Decided(releases)
    found, apart = pins(manifest)
    problems = [
        f"{image}: its services are pinned apart, so it is moved by hand"
        for image in apart
        if not only or image == only
    ]
    moves: list[dict] = []
    skipped: list[str] = []
    for image, held in found.items():
        if only and image != only:
            continue
        move, problem, passed = move_of(image, held, decided)
        skipped += passed
        if problem:
            problems.append(problem)
        if move:
            moves.append(move)
    return moves, problems, skipped


def bases(root: pathlib.Path) -> tuple[dict[str, dict], list[str]]:
    """Each image under `images/` built on an upstream's, by its service, with the image,
    tag and digest its Dockerfile pins, and each Dockerfile that could not be read as one.
    An image built from its upstream's source has no base here."""
    beneath = root / nested_images.IMAGES
    if beneath.is_symlink() or not beneath.is_dir():
        return {}, []
    found: dict[str, dict] = {}
    problems: list[str] = []
    for directory in sorted(beneath.iterdir()):
        relative = f"{nested_images.IMAGES}/{directory.name}/{nested_images.DOCKERFILE}"
        if not SERVICE_ID.match(directory.name):
            problems.append(f"{relative}: {directory.name!r} is not a service id to name a branch after")
            continue
        try:
            text = paths.plain_read(root, relative, DOCKERFILE_LIMIT).decode("utf-8")
            based = nested_images.base(text, nested_images.release(text))
        except (OSError, ValueError, nested_images.Refused) as why:
            problems.append(f"{relative}: {registry.printable(why)}")
            continue
        if based is not None:
            found[directory.name] = {**based, "services": [directory.name], "dockerfile": relative}
    return found, problems


def base_plan(
    root: pathlib.Path, only: str = "", releases: str = ""
) -> tuple[list[dict], list[str], list[str]]:
    """Every base under `images/` that would move, every one that could not be read, and
    every newer tag passed over, as `plan` passes one over; only `only`'s where it names a
    service."""
    decided = Decided(releases)
    found, unread = bases(root)
    mine = f"{nested_images.IMAGES}/{only}/"
    problems = [problem for problem in unread if not only or problem.startswith(mine)]
    moves: list[dict] = []
    skipped: list[str] = []
    for service, held in found.items():
        if only and service != only:
            continue
        move, problem, passed = move_of(held["image"], held, decided)
        skipped += passed
        if problem:
            problems.append(problem)
        if move:
            moves.append({**move, "branch": f"{BASE_BRANCH}{service}", "dockerfile": held["dockerfile"]})
    return moves, problems, skipped


def base_described(move: dict, log: str) -> tuple[str, str]:
    """The pull request's title and body for a base's move."""
    service = move["services"][0]
    was, now = move["from"], move["to"]
    built = f"`{move['dockerfile']}` is built on {move['image']}:{now['tag']}, at {now['digest']}"
    if was["tag"] == now["tag"]:
        title = f"chore(pins): images/{service} on {now['tag']} rebuilt"
        said = f"{built}: the same release, published again."
    else:
        title = f"chore(pins): images/{service} on {was['tag']} -> {now['tag']}"
        said = f"{built}, the newest release in the major {was['tag']} belongs to."
    said += (
        "\n\nThis pull request builds it on both platforms with the repository's patches, and fails where "
        "a line a patch replaces is gone. Merged, it is published, and the service running it is proposed "
        f"the new image with every recording taken again. Moved by {registry.printable(log)}"
    )
    return title, "\n".join([said, "", CITED_BASE, pin_bump.SIGNED])


def released(text: str, move: dict) -> tuple[str, dict[str, list[str]]]:
    """`text`, a manifest the move's pin is already written in, with the release the move
    leaves replaced by the one it takes in each expectation of a proof asking a service
    the move moves, as `plugin_pin.moved_text` writes it; and the ids of the proofs moved
    and of those left as written."""
    was, now = release_of(move["from"]["tag"]), release_of(move["to"]["tag"])
    targets = plugin_pin.release_targets(tomllib.loads(text), move["services"], was, now)
    written, taken, left = plugin_pin.moved_text(text, targets, was, now)
    return written, {"moved": plugin_pin.named(text, taken), "held": plugin_pin.named(text, left)}


def moved_manifest(main_text: str, move: dict) -> tuple[str, dict]:
    """Main's manifest with the move written, its pin and the release its proofs expect,
    and the move with the proofs it moved and left as they were."""
    pinned, _ = plugin_pin.pinned(main_text, move["image"], move["to"]["tag"], move["to"]["digest"])
    written, proofs = released(pinned, move)
    return written, {**move, "proofs": proofs}


def artifact_of(main_text: str, image: str) -> str:
    """The name the bump of `image` travels between the two jobs under, from main's manifest."""
    found, _ = pins(tomllib.loads(main_text))
    if image not in found or not SERVICE_ID.match(found[image]["services"][0]):
        raise Refused(f"main's manifest runs {image} at no one pin under a service id")
    return f"{ARTIFACT}{found[image]['services'][0]}"


def admitted(
    main_text: str, image: str, bump: pathlib.Path, releases: str = ""
) -> tuple[dict, dict[str, bytes]]:
    """The move and the files a staged bump may commit, or `Refused` naming why.

    Nothing in `bump` is trusted: it was written by a job that ran the plugin's image and
    built lemonfiber. So the move is not read from it. It is worked out here, from main's
    manifest, the registry and the releases of the repository `releases` names, by the rules
    the plan used, and the files are then held to it by `pin_bump.admitted_files`.
    """
    moves, problems, _ = plan(tomllib.loads(main_text), image, releases)
    if not moves:
        raise Refused(
            f"the registry moves {image} nowhere now: {'; '.join(problems) or 'its pin is the newest'}"
        )
    written, move = moved_manifest(main_text, moves[0])
    return move, pin_bump.admitted_files(written, main_text, move, bump)


def described(move: dict, left: list[str], log: str) -> tuple[str, str, bool]:
    """The pull request's title and body for a move, and whether it may merge itself."""
    names = ", ".join(move["services"])
    was, now = move["from"], move["to"]
    if was["tag"] == now["tag"]:
        title = f"chore(pins): {names} {now['tag']} rebuilt"
        said = (
            f"{move['image']}:{now['tag']} was published again, and its index is now {now['digest']}. "
            "The release is the same; the build is newer."
        )
    else:
        title = f"chore(pins): {names} {was['tag']} -> {now['tag']}"
        said = (
            f"{move['image']}:{now['tag']} is the newest release in the major {was['tag']} belongs to, "
            f"and its index is {now['digest']}."
        )
    said += pin_bump.releases_said(
        move["proofs"], release_of(was["tag"]), release_of(now["tag"]), move["image"]
    )
    body, clean = pin_bump.body_of(said, left, log, CITED)
    return title, body, clean and not move["proofs"]["held"]


def asked_message(args: argparse.Namespace) -> int:
    return pin_bump.message(args, described)


def asked_artifact(args: argparse.Namespace) -> int:
    print(f"name={artifact_of(pin_bump.manifest_text(args.manifest)[1], args.image)}")
    return 0


def asked_admit(args: argparse.Namespace) -> int:
    root, text = pin_bump.manifest_text(args.manifest)
    move, files = admitted(text, args.image, paths.plain_directory(args.bump), args.releases)
    pin_bump.admit_into(root, files, move, args.move_out)
    return 0


def asked_base(args: argparse.Namespace) -> int:
    root, _ = pin_bump.manifest_text(args.manifest)
    moves, problems, skipped = base_plan(root, args.service, args.releases)
    for problem in skipped + problems:
        print(f"::warning::{problem}", file=sys.stderr)
    if not moves:
        print("null")
        return 1 if problems else 0
    move = moves[0]
    text = paths.plain_read(root, move["dockerfile"], DOCKERFILE_LIMIT).decode("utf-8")
    written = nested_images.rebased(text, move["to"]["tag"], move["to"]["digest"])
    paths.plain_write(root, move["dockerfile"], written.encode())
    print(json.dumps(move, indent=2))
    return 0


def asked_base_message(args: argparse.Namespace) -> int:
    title, body = base_described(json.loads(pin_bump.read(args.move, pin_bump.MOVE_LIMIT)), args.log)
    print(f"{title}\n\n{body}")
    pin_bump.output({"title": title, "body": body, "clean": "yes"})
    return 0


def asked_plan(args: argparse.Namespace) -> int:
    root, text = pin_bump.manifest_text(args.manifest)
    moves, problems, skipped = plan(tomllib.loads(text), getattr(args, "image", ""), args.releases)
    if args.asked == "plan":
        based, unread, passed = base_plan(root, releases=args.releases)
        problems, skipped = problems + unread, skipped + passed
    for problem in skipped + problems:
        print(f"::warning::{problem}", file=sys.stderr)
    if args.asked == "plan":
        print(
            json.dumps({"moves": moves, "bases": based, "problems": problems, "skipped": skipped}, indent=2)
        )
        return 0
    if not moves:
        print("null")
        return 1 if problems else 0
    written, move = moved_manifest(text, moves[0])
    paths.plain_write(root, pin_bump.MANIFEST_FILE, written.encode())
    print(json.dumps(move, indent=2))
    return 0


ASKED = {
    "message": asked_message,
    "artifact": asked_artifact,
    "admit": asked_admit,
    "plan": asked_plan,
    "apply": asked_plan,
    "base": asked_base,
    "base-message": asked_base_message,
}
#: Each subcommand's options beyond `--manifest`, which the four that read a manifest take.
OPTIONS = {
    "plan": (),
    "apply": ("--image",),
    "artifact": ("--image",),
    "admit": ("--image", "--bump", "--move-out"),
    "base": ("--service",),
}
#: The subcommands that work a move out, which the repository deciding on releases is named to.
DECIDING = ("plan", "apply", "admit", "base")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    asked = parser.add_subparsers(dest="asked", required=True)
    for name, options in OPTIONS.items():
        one = asked.add_parser(name)
        for option in ("--manifest", *options):
            one.add_argument(option, required=True)
        if name in DECIDING:
            one.add_argument("--releases", default="")
    message = asked.add_parser("message")
    message.add_argument("--move", required=True)
    message.add_argument("--log", required=True)
    message.add_argument("--root", default=".")
    based = asked.add_parser("base-message")
    based.add_argument("--move", required=True)
    based.add_argument("--log", required=True)
    args = parser.parse_args(argv)
    try:
        return ASKED[args.asked](args)
    except (OSError, ValueError, nested_images.Refused) as why:
        print(f"::error::{why}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
