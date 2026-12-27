# Repo: `lemonfiber-byparr`

**Status:** Accepted

The image of the offered challenge solver: Byparr, with its browser's launch counter off and
asking for nothing outside as it starts. One Dockerfile and a patch of one file.

**Implements:** `OPS-R93`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/byparr`, which [`lemonfiber-plugins/byparr`](first-party-plugins.md)
runs as the upstream its adapter speaks `indexer.proxy` for. The browser Byparr starts fetches
a file from GitHub at every launch, whose downloads its maker counts launches by, so GitHub
sees the house's address each time, and Byparr has no setting for it. This image starts that
browser with the count off.

It turns off as well what else the browser asks for by itself and no page can see: Firefox's
reports to Mozilla, its lookups of the region and the city it is in, Mozilla's studies, the new
tab page's stories, advertisements, weather and picture, and the listings of its own add-ons.
Byparr no longer looks up the house's public address where its time zone and language are set
and it has no proxy, as lemonfiber runs it, since nothing uses the answer. The image's health
check asks Byparr for the description of its API, where Byparr's own opens google.com.

What keeps the browser safe on the pages it is sent to stays on, Firefox's settings and Safe
Browsing's lists, and so does what a page may notice missing: the H.264 codec, the Widevine
module, which only the amd64 browser fetches, the push connection and the checks of what the
network can do. Byparr passes a challenge by looking like a browser a person uses, so nothing
is turned off that a page could tell.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from Byparr's image pinned by tag and digest | The plugin's manifest, its recordings or its adapter, which are `lemonfiber-plugins/byparr`'s |
| The patch, a unified diff of Byparr's `src/utils.py` applied with `git apply` in a build stage, so a Byparr whose code the patch no longer fits fails the build | Any credential |
| A check run in that stage, which composes the preferences Byparr would start its browser with and fails the build where one is not as the patch sets it, where Byparr starts a browser in a second place, or where the browser no longer has the switch or names another address of its maker | The browser, which is Byparr's image's and is not modified |
| A test that starts the image on a network with no way out and holds the hosts it asks for to the ones left on | |

The service in `lemonfiber-plugins/byparr`'s manifest declares `built_on`: Byparr's image and the
tag the Dockerfile's last `FROM` names (`ARCH-R446`).

## Licence

Byparr is under GPL-3.0, and so is this repository and the image it builds: the patch is a
modification of Byparr. The image carries a notice beside Byparr naming the file the patch
changes, and its source label names this repository, which holds the Dockerfile and the patch,
the whole of what the image adds to Byparr's.

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/byparr`'s pin to it on a rolling
pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "byparr"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/byparr`'s release
pins the image its `main` holds, as any plugin pins its upstream.
