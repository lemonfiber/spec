#!/usr/bin/env python3
"""One multi-architecture index published under each of a release's tags, or the one
already there taken only where this workflow is proved to have built it — OPS-R90.

Every workflow that joins its platform images under one index and attests it runs
this, so a tag is never moved and nothing found under a tag is attested unless this
run built it:

1. No tag is published: the index is made from this run's platform images under every
   tag, and attested.
2. A tag is published and its index holds exactly this run's platform images, as it
   does where the publish job alone runs again: it is attested.
3. A tag is published and its index holds other images, as it does where the whole run
   goes again, since a build is not reproducible: nothing is attested. It is taken only
   where `gh attestation verify` proves the index and each platform image were built by
   the signing workflow from this repository at this ref and commit.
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


class Refused(Exception):
    """Why nothing under the tags is published or taken."""


@dataclass(frozen=True)
class Held:
    """An index a registry holds: its digest, every manifest it lists and each platform's."""

    digest: str
    manifests: frozenset[str]
    platforms: dict[str, str]


@dataclass(frozen=True)
class Decision:
    """What to do with the tags: `create`, `attest` the one held, `verify` it, or refuse."""

    act: str
    held: Held | None = None
    why: str = ""


def held_from(digest: str, index: dict) -> Held:
    """`index`, held at `digest`, as the manifests it lists and each platform's."""
    listed = index.get("manifests", [])
    return Held(
        digest=digest,
        manifests=frozenset(str(one.get("digest")) for one in listed),
        platforms={
            f"{one['platform']['os']}/{one['platform']['architecture']}": one["digest"]
            for one in listed
            if one.get("platform", {}).get("os") not in (None, "unknown")
        },
    )


def decided(held: dict[str, Held | None], built: frozenset[str]) -> Decision:
    """What publishing `built`, every manifest this run's platform images list, comes to
    where each tag holds what `held` says, or nothing."""
    present = {tag: one for tag, one in held.items() if one is not None}
    if not present:
        return Decision("create")
    digests = {one.digest for one in present.values()}
    if len(digests) != 1:
        named = ", ".join(f"{tag} at {one.digest}" for tag, one in sorted(present.items()))
        return Decision("refuse", why=f"the tags of one build name different indexes: {named}")
    tag, one = min(present.items())
    missing = [platform for platform in PLATFORMS if platform not in one.platforms]
    if missing:
        return Decision("refuse", one, f"{tag} at {one.digest} publishes no {', '.join(missing)}")
    if one.manifests == built:
        return Decision("attest", one)
    return Decision("verify", one)


class Registry(Protocol):
    def held(self, tag: str) -> Held | None: ...
    def built(self, sources: list[str]) -> frozenset[str]: ...
    def create(self, tags: list[str], sources: list[str]) -> None: ...
    def tag(self, tag: str, digest: str) -> None: ...
    def verified(self, digest: str) -> str | None: ...


@dataclass(frozen=True)
class Taken:
    """The index under the tags, each platform's image in it, and whether to attest them."""

    held: Held
    attest: bool


def published(registry: Registry, tags: list[str], sources: list[str]) -> Taken:
    """The index under every one of `tags`, made from `sources` or taken as `decided` says."""
    built = registry.built(sources)
    decision = decided({tag: registry.held(tag) for tag in tags}, built)
    if decision.act == "refuse":
        raise Refused(decision.why)
    if decision.act == "create":
        registry.create(tags, sources)
        made = {tag: registry.held(tag) for tag in tags}
        after = decided(made, built)
        if after.act != "attest" or after.held is None:
            raise Refused(
                f"the index made under {', '.join(tags)} is not the one this run built: {after.why}"
            )
        return Taken(after.held, attest=True)
    one = decision.held
    if one is None:
        raise Refused(f"nothing is held under {', '.join(tags)} to take")
    if decision.act == "verify":
        for digest in (one.digest, *(one.platforms[platform] for platform in PLATFORMS)):
            unproved = registry.verified(digest)
            if unproved is not None:
                raise Refused(
                    f"{', '.join(tags)} hold {one.digest}, which this run did not build, and {digest} "
                    f"is not proved built by this workflow from this commit: {unproved}"
                )
    for tag in tags:
        if registry.held(tag) is None:
            registry.tag(tag, one.digest)
            again = registry.held(tag)
            if again is None or again.digest != one.digest:
                raise Refused(f"{tag} was written at {one.digest} and reads back otherwise")
    return Taken(one, attest=decision.act == "attest")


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

    def built(self, sources: list[str]) -> frozenset[str]:
        listed: set[str] = set()
        for source in sources:
            index = json.loads(imagetools.raw(source))
            if index.get("mediaType") in INDEXES or "manifests" in index:
                listed.update(str(one.get("digest")) for one in index.get("manifests", []))
            else:
                listed.add(source.rsplit("@", 1)[1])
        return frozenset(listed)

    def create(self, tags: list[str], sources: list[str]) -> None:
        tagged = [flag for tag in tags for flag in ("--tag", f"{self.image}:{tag}")]
        subprocess.run(["docker", "buildx", "imagetools", "create", *tagged, *sources], check=True)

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    asked = parser.add_subparsers(dest="asked", required=True)
    publish = asked.add_parser("publish")
    publish.add_argument("--image", required=True)
    publish.add_argument("--tag", action="append", required=True)
    publish.add_argument("--digests", type=pathlib.Path, required=True)
    publish.add_argument("--repository", required=True)
    publish.add_argument("--ref", required=True)
    publish.add_argument("--sha", required=True)
    publish.add_argument("--signer", required=True)
    args = parser.parse_args(argv)
    sources = [f"{args.image}@sha256:{one.name}" for one in sorted(args.digests.iterdir())]
    try:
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
    except (Refused, imagetools.Unanswered, urllib.error.URLError, subprocess.CalledProcessError) as refused:
        print(f"::error::{args.image} under {', '.join(args.tag)}: {refused}", file=sys.stderr)
        return 1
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
