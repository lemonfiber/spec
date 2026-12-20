# Repo: `lemonfiber-request-gate`

**Status:** Accepted

The request gate: the one image through which the request service reaches the
\*arrs and the media server. Rust, one crate, one image.

**Implements:** [ADR-0032](../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md),
for `C6-R20` to `C6-R25` and `D1-R19` to `D1-R21`, and
[ADR-0057](../00-overview/decisions/0057-plex-serves-the-household-without-handing-out-its-owners-token.md),
for `C6-R27`, `C6-R28`, `ARCH-R380` and `ARCH-R383`, and
[ADR-0060](../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md),
for `C6-R29`, `C6-R30`, `ARCH-R386` and `ARCH-R387`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/request-gate`, which the stack runs as the
service `request-gate`. It publishes only its `request.gate` contract port, on loopback
for lemonfiber, answers only the request service on its routes, and builds each
call on its fixed list itself rather than forwarding what it was sent. It asks each
curator's adapter over `library.curate` with a request key the core mints for it, and
holds the media server's credential: a Jellyfin or an Emby key, or the request
service's own Plex account token. The request service holds only the gate's tokens,
or, linked to Plex in `owner` mode, a token of the account that claimed Plex, which
the gate checks at plex.tv. In `fronted` mode it also answers plex.tv's calls for the
request service. plex.tv's account read is its only egress, carried by the egress
service lemonfiber writes beside it, `request-gate-egress`, which runs
[`lemonfiber-egress`](lemonfiber-egress.md)'s image, holds nothing and answers nothing but
a tunnel to plex.tv's port 443, the one host the gate's manifest names; the gate itself
has no route off the host.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Rust binary crate, with the core's lints, deny policy and coverage floor, depending on the core's crates at a pinned core commit | The compose entry or its networks, which lemonfiber writes from the repository's `plugin.toml` (`ARCH-R224`) |
| One Dockerfile, ending on a distroless static base as a non-root user | Any credential: keys and token hashes arrive as files the core writes |
| The call list, and recordings proving it against the pinned Seerr and every supported line | Code shared with `lemonfiber-decline` |
| The containment ADR-0032 requires, stated as what it needs from the stack | |

## Releasing

On the train ([the train's two steps](../70-operations/releasing.md#the-trains-two-steps), `OPS-R86`).
Its entry in `repos.toml` carries `service = "request-gate"`, which is how the train
knows it. Every version that cuts the core cuts this repository and tags it at
`v<version>` before the core, and no pre-release tags it (`OPS-R86`). Each signed tag
builds `linux/amd64` and `linux/arm64` under one index with a software bill of
materials and a provenance attestation, and opens a pull request setting the service's
`tag` and `digest` in the repository's own `plugin.toml`, which the catalogue's bundle
takes at that release once it merges. The core is tagged at the same tag once the
bundle it embeds pins that release and that digest. Every commit on `main` is
published too, as `main-<commit>`, and that manifest's pin moves to it on a rolling
pull request, with every recording the manifest names taken again from the new image
and `proofs.json` written from them; a commit image is not a release and the bundle is
never moved to it (`OPS-R90`, `OPS-R91`). A commit that changes nothing but that pin,
its recordings, its proofs and its `targets.toml` publishes nothing. Nothing else is
published from a branch.
