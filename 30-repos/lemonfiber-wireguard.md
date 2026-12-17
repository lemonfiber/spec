# Repo: `lemonfiber-wireguard`

**Status:** Accepted

The image of the egress guard standing in for Gluetun: linuxserver.io's WireGuard image,
writing its tunnel's configuration and a kill switch as it starts and reporting healthy once
both are in place. One Dockerfile and a start script.

**Implements:** `OPS-R93`, `ARCH-R920`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/wireguard`, which
[`lemonfiber-plugins/wireguard`](first-party-plugins.md) runs as the upstream its adapter
speaks `network.egress-guard` for from inside its network namespace (`ARCH-R919`).
linuxserver.io's image brings its tunnels up once, as it starts, from the configuration files
it finds then, and has no health check. An adapter inside its namespace starts only once it
reports healthy, so the adapter cannot write the configuration the image reads, and Compose
refuses to wait for a health the image never reports. This image writes the configuration
itself, before linuxserver.io's image looks for it, and reports healthy once the kill switch
is in place and the configuration is written; the adapter only reads the tunnel's interface,
and `up` says whether the tunnel is (`ARCH-R920`).

As it starts, the image:

- refuses, before any tunnel is up, everything that would leave its network namespace other
  than through the tunnel: over IPv4 and IPv6 alike, only the loopback interface, the tunnel's
  interface, WireGuard's own packets to the peer and the answers to connections made to it
  pass. The rules stay when the tunnel fails to come up and when its interface goes away, so
  nothing leaves outside the tunnel then either;
- writes the tunnel's configuration from the settings and secrets the plugin hands it in its
  environment, readable by root alone, with a persistent keepalive of 25 seconds for every
  peer (`ARCH-R920`) and the resolver the settings name, which is asked through the tunnel
  alone. The peer's endpoint is an address, never a name, since resolving a name would leave
  outside the tunnel.

Its health check reads the kill switch back, over IPv4 and IPv6, and that the configuration
is written: an image run without `CAP_NET_ADMIN` cannot put the kill switch in place, writes
no configuration and is never healthy. A service routed through the guard (`network.via`) may
therefore start while the tunnel is down, and reaches nothing, by name or by address, over
either IP version, until it is up.

It logs no key, its health check prints nothing it was handed, and no key is in any layer of
the image.

## Why it starts as root

The image starts as root, with no `USER` in its Dockerfile, and the plugin runs it so. Bringing
a tunnel's interface up and writing the kill switch need `CAP_NET_ADMIN`, which the guard's
`egress-guard` shape grants, and the engine gives a container's process that capability only
where it runs as uid 0: a container run as any other user holds no effective capability
whatever its bounding set allows, and every service runs with `no-new-privileges`, which drops
the capabilities a file would grant at exec. Sonar's `S6471` raises this on the Dockerfile, and
the finding is accepted for this reason, that one finding on this repository alone. Decided by
the user, 2026-12-17.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from linuxserver.io's WireGuard image pinned by tag and digest, adding the start script linuxserver.io's image runs before its own services and the health check | The plugin's manifest, its recordings or its adapter, which are `lemonfiber-plugins/wireguard`'s |
| The start script and the tests that start the image beside a WireGuard peer and hold it to the kill switch, the resolver, the keepalive and the configuration's mode, and hold a service sharing its namespace to reaching nothing while no peer answers | Any key: the tunnel's keys are secrets the plugin's manifest names |

The service in `lemonfiber-plugins/wireguard`'s manifest declares `built_on`: linuxserver.io's
WireGuard image and the tag the Dockerfile's `FROM` names (`ARCH-R446`).

## Licence

linuxserver.io's WireGuard image is under GPL-3.0-only, and the image carries it unmodified
under that licence, the start script beside it. The Dockerfile and the script are under
GPL-2.0-only, the licence in this repository's `LICENSE`.

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/wireguard`'s pin to it on a
rolling pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "wireguard"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/wireguard`'s
release pins the image its `main` holds, as any plugin pins its upstream.
