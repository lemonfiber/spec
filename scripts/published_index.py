#!/usr/bin/env python3
"""One multi-architecture index published under each of a release's tags, or the one
already there taken only where this workflow is proved to have built it — OPS-R90.

Every workflow that joins its platform images under one index and attests it runs
this, so a tag is never moved and nothing found under a tag is attested unless this
run built it:

1. No tag is published: the index is made from this run's platform images under every
   tag, and attested.
2. A tag is published and its index is the one this run's platform images make, every
   descriptor and platform alike, as `imagetools create --dry-run` gives it from them in
   the order `create` takes them, as it is where the publish job alone runs again: it is
   attested.
3. A tag is published and its index is any other, as it is where the whole run goes
   again, since a build is not reproducible: nothing is attested. It is taken only where
   `gh attestation verify` proves the index and each platform image were built by the
   signing workflow from this repository at this ref and commit.
4. Anything else fails, naming the tag and the digest: tags naming different indexes, an
   index missing a platform, an image that does not verify, or a registry that did not
   answer, which is never read as holding nothing.

A tag missing beside one already published is written at the digest 2 or 3 took, byte
for byte, and nowhere else.

    published_index.py publish --image <i> --tag <t> [--tag <t>...] --digests <dir>
                               --repository <owner>/<name> --ref <ref> --sha <commit>
                               --signer <owner>/<repo>/.github/workflows/<file>

It writes `digest`, `amd64`, `arm64` and `attest` (`yes` or `no`) to `$GITHUB_OUTPUT`,
the index to the step summary, and, where it attests, each platform's SBOM to
`sbom-<arch>.spdx.json`.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

import imagetools

PLATFORMS = ("linux/amd64", "linux/arm64")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
REGISTRY = "ghcr.io"
INDEXES = (
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
)
#: The tag a dry run names, which it never writes.
DRY_RUN = "dry-run"
FAILURES = (
    imagetools.Absent,
    imagetools.Unanswered,
    imagetools.Unfit,
    urllib.error.URLError,
    subprocess.CalledProcessError,
)


class Refused(Exception):
    """Why nothing under the tags is published or taken."""


@dataclass(frozen=True)
class Held:
    """An index a registry holds: its digest, the index itself and each platform's image."""

    digest: str
    index: dict
    platforms: dict[str, str]


@dataclass(frozen=True)
class Decision:
    """What to do with the tags: `create`, `attest` the one held, `verify` it, or `refuse`."""

    act: str
    held: Held | None = None
    why: str = ""


def held_from(digest: str, index: dict) -> Held:
    """`index`, held at `digest`, with each platform's image in it."""
    return Held(
        digest=digest,
        index=index,
        platforms={
            f"{one['platform']['os']}/{one['platform']['architecture']}": one["digest"]
            for one in index.get("manifests", [])
            if one.get("platform", {}).get("os") not in (None, "unknown")
        },
    )


def decided(held: dict[str, Held | None], built: dict) -> Decision:
    """What publishing `built`, the index this run's platform images make, comes to where
    each tag holds what `held` says, or nothing."""
    present = {tag: one for tag, one in held.items() if one is not None}
    if not present:
        return Decision("create")
    if len({one.digest for one in present.values()}) != 1:
        named = ", ".join(f"{tag} at {one.digest}" for tag, one in sorted(present.items()))
        return Decision("refuse", why=f"the tags of one build name different indexes: {named}")
    tag, one = min(present.items())
    missing = [platform for platform in PLATFORMS if platform not in one.platforms]
    if missing:
        return Decision("refuse", one, f"{tag} at {one.digest} publishes no {', '.join(missing)}")
    return Decision("attest" if one.index == built else "verify", one)


class Registry(Protocol):
    def held(self, tag: str) -> Held | None: ...
    def built(self, sources: list[str]) -> dict: ...
    def create(self, tags: list[str], sources: list[str]) -> None: ...
    def tag(self, tag: str, digest: str) -> None: ...
    def verified(self, digest: str) -> str | None: ...


@dataclass(frozen=True)
class Taken:
    """The index under the tags, each platform's image in it, and whether to attest them."""

    held: Held
    attest: bool


def made(registry: Registry, tags: list[str], sources: list[str], built: dict) -> Taken:
    """The index made from `sources` under every one of `tags`, read back as this run's."""
    registry.create(tags, sources)
    after = decided({tag: registry.held(tag) for tag in tags}, built)
    if after.act != "attest" or after.held is None:
        raise Refused(f"the index made under {', '.join(tags)} is not the one this run built: {after.why}")
    return Taken(after.held, attest=True)


def proved(registry: Registry, tags: list[str], one: Held) -> None:
    """Refused unless the index and each platform image in it verify as this workflow's."""
    for digest in (one.digest, *(one.platforms[platform] for platform in PLATFORMS)):
        unproved = registry.verified(digest)
        if unproved is not None:
            raise Refused(
                f"{', '.join(tags)} hold {one.digest}, which this run did not build, and {digest} "
                f"is not proved built by this workflow from this commit: {unproved}"
            )


def completed(registry: Registry, tags: list[str], one: Held) -> None:
    """Every one of `tags` not yet published, written at `one` and read back there."""
    for tag in tags:
        if registry.held(tag) is not None:
            continue
        registry.tag(tag, one.digest)
        again = registry.held(tag)
        if again is None or again.digest != one.digest:
            raise Refused(f"{tag} was written at {one.digest} and reads back otherwise")


def published(registry: Registry, tags: list[str], sources: list[str]) -> Taken:
    """The index under every one of `tags`, made from `sources` or taken as `decided` says."""
    built = registry.built(sources)
    decision = decided({tag: registry.held(tag) for tag in tags}, built)
    if decision.act == "create":
        return made(registry, tags, sources, built)
    if decision.act == "refuse" or decision.held is None:
        raise Refused(decision.why or f"nothing is held under {', '.join(tags)} to take")
    if decision.act == "verify":
        proved(registry, tags, decision.held)
    completed(registry, tags, decision.held)
    return Taken(decision.held, attest=decision.act == "attest")


class Ghcr:
    """The registry, asked through `docker buildx imagetools` and written to as its API takes it."""

    def __init__(self, image: str, actor: str, token: str, proof: list[str]) -> None:
        self.image = image
        self.path = image.removeprefix(f"{REGISTRY}/")
        self.basic = base64.b64encode(f"{actor}:{token}".encode()).decode()
        self.proof = proof

    def held(self, tag: str) -> Held | None:
        try:
            descriptor = json.loads(imagetools.manifest(f"{self.image}:{tag}"))
        except imagetools.Absent:
            return None
        digest = str(descriptor.get("digest"))
        if not DIGEST.match(digest):
            raise Refused(f"{self.image}:{tag} is held at {digest!r}, which is no digest")
        return held_from(digest, json.loads(imagetools.raw(f"{self.image}@{digest}")))

    def built(self, sources: list[str]) -> dict:
        return json.loads(self.created([f"{self.image}:{DRY_RUN}"], sources, "--dry-run").stdout)

    def create(self, tags: list[str], sources: list[str]) -> None:
        self.created([f"{self.image}:{tag}" for tag in tags], sources)

    def created(self, references: list[str], sources: list[str], *asking: str) -> subprocess.CompletedProcess:
        unfit = [one for one in (*references, *sources) if not imagetools.REFERENCE.match(one)]
        if unfit:
            raise imagetools.Unfit(
                f"{unfit!r} are no image references under a registry, at a tag or a digest"
            )
        tagged = [flag for reference in references for flag in ("--tag", reference)]
        return subprocess.run(
            ["docker", "buildx", "imagetools", "create", *asking, *tagged, *sources],
            capture_output=True,
            text=True,
            check=True,
        )

    def tag(self, tag: str, digest: str) -> None:
        bearer = self.token()
        asked = urllib.request.Request(
            f"https://{REGISTRY}/v2/{self.path}/manifests/{digest}",
            headers={"Authorization": f"Bearer {bearer}", "Accept": ", ".join(INDEXES)},
        )
        with urllib.request.urlopen(asked, timeout=60) as answer:
            body, kind = answer.read(), answer.headers["Content-Type"]
        put = urllib.request.Request(
            f"https://{REGISTRY}/v2/{self.path}/manifests/{tag}",
            data=body,
            method="PUT",
            headers={"Authorization": f"Bearer {bearer}", "Content-Type": kind},
        )
        with urllib.request.urlopen(put, timeout=60) as answer:
            written = answer.headers.get("Docker-Content-Digest")
        if written != digest:
            raise Refused(f"{self.image}:{tag} was written as {written}, not {digest}")

    def token(self) -> str:
        asked = urllib.request.Request(
            f"https://{REGISTRY}/token?service={REGISTRY}&scope=repository:{self.path}:pull,push",
            headers={"Authorization": f"Basic {self.basic}"},
        )
        with urllib.request.urlopen(asked, timeout=60) as answer:
            return str(json.load(answer)["token"])

    def verified(self, digest: str) -> str | None:
        asked = subprocess.run(
            ["gh", "attestation", "verify", f"oci://{self.image}@{digest}", *self.proof],
            capture_output=True,
            text=True,
            check=False,
        )
        if asked.returncode == 0:
            return None
        said = (asked.stderr.strip() or asked.stdout.strip()).splitlines()
        return said[-1] if said else f"exit {asked.returncode}"


def proof(repository: str, ref: str, sha: str, signer: str) -> list[str]:
    """What `gh attestation verify` holds an image to: built on a hosted runner by `signer`
    from `repository` at `ref` and `sha`."""
    return [
        "--repo", repository,
        "--signer-workflow", signer,
        "--source-ref", ref,
        "--source-digest", sha,
        "--deny-self-hosted-runners",
    ]  # fmt: skip


def publish(args: argparse.Namespace) -> Taken:
    """The index under `args.tag`, with each platform's SBOM written where it is attested."""
    sources = [f"{args.image}@sha256:{one.name}" for one in sorted(args.digests.iterdir())]
    if len(sources) != len(PLATFORMS):
        raise Refused(f"expected {len(PLATFORMS)} platform digests, got {len(sources)}")
    registry = Ghcr(
        args.image,
        os.environ["ACTOR"],
        os.environ["GH_TOKEN"],
        proof(args.repository, args.ref, args.sha, args.signer),
    )
    taken = published(registry, args.tag, sources)
    if taken.attest:
        for platform in PLATFORMS:
            sbom = imagetools.inspected(
                f"{args.image}@{taken.held.digest}",
                "--format",
                f'{{{{ json (index .SBOM "{platform}").SPDX }}}}',
            )
            pathlib.Path(f"sbom-{platform.split('/')[1]}.spdx.json").write_text(sbom, encoding="utf-8")
    return taken


def reported(args: argparse.Namespace, taken: Taken) -> None:
    """`taken` written to the step's outputs, its log and its summary."""
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"digest={taken.held.digest}\n")
        out.write(f"amd64={taken.held.platforms['linux/amd64']}\n")
        out.write(f"arm64={taken.held.platforms['linux/arm64']}\n")
        out.write(f"attest={'yes' if taken.attest else 'no'}\n")
    said = "attested" if taken.attest else "taken as proved built by this workflow, and not attested again"
    print(f"{args.image} under {', '.join(args.tag)} is {taken.held.digest}, {said}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write(f"## {args.image}:{args.tag[-1]}\n\nIndex digest: `{taken.held.digest}`, {said}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    asked = parser.add_subparsers(dest="asked", required=True)
    publishing = asked.add_parser("publish")
    publishing.add_argument("--image", required=True)
    publishing.add_argument("--tag", action="append", required=True)
    publishing.add_argument("--digests", type=pathlib.Path, required=True)
    publishing.add_argument("--repository", required=True)
    publishing.add_argument("--ref", required=True)
    publishing.add_argument("--sha", required=True)
    publishing.add_argument("--signer", required=True)
    args = parser.parse_args(argv)
    try:
        taken = publish(args)
    except (Refused, *FAILURES) as refused:
        print(f"::error::{args.image} under {', '.join(args.tag)}: {refused}", file=sys.stderr)
        return 1
    reported(args, taken)
    return 0


if __name__ == "__main__":
    sys.exit(main())
