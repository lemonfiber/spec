# Repo: `lemonfiber-egress`

**Status:** Accepted

The image of the egress: a small service that carries one service of the stack to the
hosts outside the machine it names, and nowhere else. Rust, one crate, one image.

**Implements:** `ARCH-R496`, `ARCH-R498` and `OPS-R98`, for `C6-R22` and `C6-R31`. Its
place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/egress`, which lemonfiber runs beside each service that
declares [`egress`](../20-architecture/contracts/plugin-manifest-service.md#reaching-out-through-an-egress--egress),
as `<service>-egress`: `request-gate-egress` beside the request gate and `seerr-egress`
beside Seerr. It listens on port 3128 and answers nothing but `CONNECT` to port 443 of a
host its `EGRESS_HOSTS` names, matched exactly, and the service it carries runs its own
TLS through that tunnel, so it reads nothing it carries. Every other request is refused
without a connection being opened. It refuses to start where `EGRESS_HOSTS` is unset,
names no host, or names anything but a lowercase DNS name of at least two labels.

A listed host is resolved before its tunnel is opened, and the tunnel is refused with
`403`, naming the address, where any address the host stands for is inside the machine
or a network of its own: loopback, private, shared, link-local, unique-local,
unspecified, multicast, broadcast, reserved, documentation or benchmarking, an IPv6
address carrying an IPv4 address that is one, or an address of the engine's host, which
lemonfiber hands it as `EGRESS_HOST_ADDRESSES` and without which it refuses to start. A
public address beside such an address does not pass. The tunnel connects to the addresses just checked, never to the name, so
an answer that changes in between cannot carry the service inside. The ranges are read
from the core's `lemonfiber-outward`, so the egress, the fence and the core's own check
on a name refuse the same ones (`ARCH-R496`).

The service it carries has no route off the host, so this is its only way out. The hosts
it is handed are the manifest's, the ones always reached and those a setting or the Plex
link's mode opens, which lemonfiber computes on every apply (`ARCH-R496`).

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Rust binary crate, with the core's lints, deny policy and coverage floor | Any plugin's manifest, or the hosts any service reaches, which are its manifest's |
| Tests that start it and prove a listed host tunnelled, a listed host standing for an address inside refused, and every other request refused unforwarded | Any credential, configuration directory or mount |
| One Dockerfile, ending on a distroless static base as a non-root user | Code shared with the services it carries |

## Releasing

It is on the release train, as the fence is (`OPS-R98`). Its `release` workflow calls
spec's `rust-service-release` with `pins: bundle`, because no plugin's manifest declares
the egress. Every commit on `main` publishes a commit image under `main-<commit>`, and
`bundle-image-pin` moves the bundle's `[egress]` table to it, writing the table where the
bundle holds none, on one rolling pull request in `lemonfiber-plugins`. A tag the train
cuts publishes the tag, and the same pull request moves the table to the image it
published, which the core's release requires. Each image is built for `linux/amd64` and
`linux/arm64` under one index, with a software bill of materials and a provenance
attestation. Its entry in `repos.toml` carries `service = "egress"`, which is how the
train knows it.
