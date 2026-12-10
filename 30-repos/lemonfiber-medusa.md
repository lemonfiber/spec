# Repo: `lemonfiber-medusa`

**Status:** Accepted

The image of the offered television curator: Medusa, with a patch so that it fetches the
NZB of a release it grabs itself and hands its download client the file. One Dockerfile
and the patch.

**Implements:** `OPS-R93`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/medusa`, which [`lemonfiber-plugins/medusa`](first-party-plugins.md)
runs as the upstream its adapter speaks `library.curate` and `indexer.pull` for. Medusa's
own image hands SABnzbd or NZBGet the address of a Newznab release on the indexer, so the
download client has to reach the indexer to fetch it. In a stack each ask is a network of
its own holding the asker and the service it reaches, and nothing joins a download client to
an indexer. This image has Medusa fetch the NZB itself, through the indexer it already
reaches, and send the client the file, as Sonarr does, so the download client still reaches
no indexer. Medusa follows the job by the id the client answers with, as before. A release
whose NZB cannot be fetched is not sent.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from Medusa's image pinned by tag and digest | The plugin's manifest, its recordings or its adapter, which are `lemonfiber-plugins/medusa`'s |
| The patch, a unified diff of Medusa's `search/core.py` and `history.py` applied with `patch --forward` in a build stage, so a Medusa whose code the patch no longer fits fails the build | Any credential |

The service in `lemonfiber-plugins/medusa`'s manifest declares `built_on`: Medusa's image and the tag
the Dockerfile's last `FROM` names (`ARCH-R446`).

## Licence

Medusa is under GPL-3.0-only, and so is this repository and the image it builds: the patch
is a modification of Medusa. The image carries Medusa's licence and a notice naming each
file the patch changes and the date, and its source label names this repository, which
holds the Dockerfile and the patch, the whole of what the image adds to Medusa's.

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/medusa`'s pin to it on a rolling
pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "medusa"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/medusa`'s release
pins the image its `main` holds, as any plugin pins its upstream.
