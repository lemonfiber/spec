# Repo: `lemonfiber-dashy`

**Status:** Accepted

The image of the offered dashboard: Dashy, changed so that its server reaches only the
addresses its page names and pings nothing, its page asks no other host for a version, a
theme or a script, and its system information reads as its widget expects. One
Dockerfile, a patch of the server and a script that edits the built page.

**Implements:** `OPS-R93`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/dashy`, which [`lemonfiber-plugins/dashy`](first-party-plugins.md)
runs as the upstream its adapter speaks `dashboard.show` for. Dashy's own image answers
anybody who reaches the page: `/cors-proxy` forwards any request to any address, and
`/status-check` and `/ping-check` reach any host. On a page the household reaches without
signing in, that is a way into every service on the stack's internal network. This image
holds `/cors-proxy` and `/status-check` to the addresses the page names (each entry's
status check and each status-page widget's two addresses), and its `/ping-check` refuses
every host.

Dashy's own server and page also ask on their own account: the server for Dashy's latest
version each time it starts, the page's debug panel for the same, and seven of its themes
for a background or a script. None of them is asked here. The page's icons are the
[pictures lemonfiber puts in its container](../20-architecture/contracts/plugin-manifest-wiring.md#its-picture--from-this-machine-never-from-outside)
(`ARCH-R993`), which is the plugin's doing and changes nothing in this image: a `conf.yml`
its owner writes by hand may still name an icon set, and the browser then asks for it.

Dashy's `/system-info` answers without the `success` its system information widget looks
for, and with the free memory as a fraction where the widget reads a percentage, so the
widget shows an error. This image answers both as the widget reads them.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from Dashy's image pinned by digest | The plugin's manifest, its recordings or its adapter, which are `lemonfiber-plugins/dashy`'s |
| `dashy.patch`, a unified diff of Dashy's server applied with `patch --forward` in a build stage, so a Dashy whose code the patch no longer fits fails the build | Any credential |
| `outside.sh`, run in the same stage over the built page: it takes out each request to another host the page makes by itself, and fails the build where Dashy no longer holds what it edits, or where the server or a stylesheet names a host it does not know | The pictures, which the binary carries |

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/dashy`'s pin to it on a rolling
pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "dashy"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/dashy`'s release
pins the image its `main` holds, as any plugin pins its upstream.
