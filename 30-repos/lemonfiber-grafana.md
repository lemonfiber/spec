# Repo: `lemonfiber-grafana`

**Status:** Accepted

The image of the offered metrics renderer: Grafana, with every setting that would reach
off the machine turned off. One Dockerfile.

**Implements:** `OPS-R93`, `K1-R1`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/grafana`, which [`lemonfiber-plugins/grafana`](first-party-plugins.md)
runs as the upstream its adapter speaks `metrics.render` for. Grafana's own image reports
usage to Grafana Labs, checks grafana.com for its own and its plugins' updates, fetches a
news feed and avatars, and installs plugins from grafana.com when it starts. A household's
metrics are kept on this machine and never sent off it (`K1-R1`), so this image starts
Grafana with each of those turned off, sign-up and anonymous access off with them, and
changes no file of Grafana's.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from Grafana's image pinned by tag and digest, setting those defaults in its environment | The plugin's manifest, its recordings, its dashboards or its adapter, which are `lemonfiber-plugins/grafana`'s |
| | Any credential: the administrator's password is a secret the plugin's manifest mints |

The service in `lemonfiber-plugins/grafana`'s manifest declares `built_on`: Grafana's image and the
tag the Dockerfile's `FROM` names (`ARCH-R446`).

## Licence

Grafana is under AGPL-3.0-only, and the image carries it unmodified under that licence. The
Dockerfile is under the licence in this repository's `LICENSE`.

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/grafana`'s pin to it on a rolling
pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "grafana"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/grafana`'s release
pins the image its `main` holds, as any plugin pins its upstream.
