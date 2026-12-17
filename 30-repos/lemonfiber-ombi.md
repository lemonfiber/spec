# Repo: `lemonfiber-ombi`

**Status:** Accepted

The image of the request service standing in for Seerr: Ombi, reaching The Movie Database
over https. One Dockerfile and a one-line patch.

**Implements:** `OPS-R93`, `ARCH-R522`. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/ombi`, which [`lemonfiber-plugins/ombi`](first-party-plugins.md)
runs as the upstream its adapter speaks `request.intake` for. Ombi v4.53.10 asks The Movie
Database at `http://api.themoviedb.org/3/`, so the key it sends there travels readable, and
a request in plain http is one the egress refuses, since the egress tunnels and reads nothing
it carries (`ARCH-R522`). This image has Ombi ask `https://api.themoviedb.org/3/`, through the
egress like any other lookup outside the machine, and changes nothing else of Ombi.

The image starts Ombi itself, as uid and gid 1000 unless it is run as another user, rather
than through linuxserver.io's init, which runs as root, so `lemonfiber-plugins/ombi` runs it
with `user_mode = "uid"` (`ARCH-R233`). Ombi rewrites its `index.html` as it starts and goes
on where that user may not write it, so the image leaves the file as Ombi's image has it.

Ombi ships as one .NET single-file executable holding every assembly it runs. The image
rebuilds the one assembly the change is in, `Ombi.Api.External`, from the commit Ombi's
release was built from, with the .NET SDK that built it, and writes it over the same
assembly inside the executable, at the offset the executable's own bundle manifest names.
The rebuild is the same size as the release's assembly, so the manifest is left as it is.
The build fails unless the rebuild without the patch is byte for byte the assembly in the
release, and unless the bytes it overwrites are that assembly.

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from Ombi's image pinned by tag and digest, building the assembly in a stage from the .NET SDK image pinned by tag and digest | The plugin's manifest, its recordings or its adapter, which are `lemonfiber-plugins/ombi`'s |
| The patch, a unified diff of `TheMovieDbApi.cs`'s `BaseUri`, applied with `git apply` in that stage, so an Ombi whose code the patch no longer fits fails the build | Any credential |

The service in `lemonfiber-plugins/ombi`'s manifest declares `built_on`: Ombi's image and the
tag the Dockerfile's last `FROM` names (`ARCH-R446`).

## Licence

Ombi is under GPL-2.0-only, and so is this repository and the image it builds: the patch is
a modification of Ombi. The image carries a notice beside Ombi naming the file the patch
changes and the assembly it rebuilds, and its source label names this repository, which
holds the Dockerfile and the patch, the whole of what the image adds to Ombi's.

## Releasing

Every commit on `main` that changes what the image is built from builds `linux/amd64`
and `linux/arm64` under one index with a software bill of materials and a provenance
attestation, tagged `main-<commit>`, and moves `lemonfiber-plugins/ombi`'s pin to it on a rolling
pull request there, with every recording its manifest names taken again from the new
image (`OPS-R93`). Its entry in `repos.toml` carries `pinned_in = "ombi"`, which
is how that is known. The train never tags this repository: `lemonfiber-plugins/ombi`'s release
pins the image its `main` holds, as any plugin pins its upstream.
