# ADR-0067: First-party plugins live in an organisation of their own, named by their service

**Status:** Accepted
**Date:** 2026-12-10
**Decided:** 2026-12-10, by the maintainer, Wessel Verheij:

- every first-party plugin's repository, the template included, lives in the GitHub
  organisation `lemonfiber-plugins`, named by the plugin's id without a prefix:
  `lemonfiber-plugins/sonarr`, `lemonfiber-plugins/template`;
- the image a plugin's repository builds is named after that repository,
  `ghcr.io/lemonfiber-plugins/<id>`;
- the catalogue `lemonfiber-plugins`, the adapter kits and every image repository
  `lemonfiber-<id>` stay in `lemonfiber`;
- the move is one cutover after `0.19.2`, for `0.20.0`, with no alias: no name, image or
  address of the old layout is kept working, and the images already published under
  `ghcr.io/lemonfiber/` stay as they are.

**Amended** by `REPO-R112`: §2 and §4. A plugin repository may further build, for each other
service of its plugin whose upstream publishes no image, one image named after that service
under its own, `ghcr.io/lemonfiber-plugins/<id>/<service>`, read as built in
`lemonfiber-plugins/<id>`.

**Amended** by `REPO-R113`: §2. Under the same name it may build, for a service whose upstream
publishes an image, one on that image with its own patches, the service `<id>` included where
`<id>-adapter` runs its own image.

**Amends**:

- [ADR-0041](0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md): §4, each
  bundled part's repository is `lemonfiber-plugins/<id>`, not `plugin-<id>`.
- [Repos](../../30-repos/README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own):
  a first-party plugin's image is `ghcr.io/lemonfiber-plugins/<id>`, built in
  `lemonfiber-plugins/<id>`; `ghcr.io/lemonfiber/<id>` keeps meaning the image
  `lemonfiber-<id>` builds.

## Context

Thirty-four of the `lemonfiber` organisation's repositories are first-party plugins,
each named `plugin-<id>`: one per bundled or offered part, and the template. The prefix
is what sets them apart in one listing from the product's own repositories, the SDKs,
the sites and the image repositories `lemonfiber-<id>`.

Each plugin repository that has an adapter publishes it as `ghcr.io/lemonfiber/<crate>`,
the crate being `<id>-adapter`. The service running it has the id `<id>-adapter`,
because the plugin's id is the id of the stack service it takes the place of
(`REPO-R94`), that service runs the upstream, and a stack holds each service id once.

Three readers take meaning from an image's name under `ghcr.io/lemonfiber/`: spec's
`first_pin.py`, which decides whether a built part may ship, and the catalogue's
`registry/keyed.py` and `registry/parts.py`, which name the repository an image is built
in, and so the identity its signature is checked against (`F5-R17`). Each reads
`ghcr.io/lemonfiber/<id>` as the image `lemonfiber-<id>` builds and every other image
there as the plugin's own.

One GitHub App, the release train, is installed in every organisation a workflow of the
train writes to. An installation token reaches one organisation only.

## Decision

1. **The organisation.** `lemonfiber-plugins` holds every first-party plugin's
   repository and nothing else. A repository is named by the plugin's id alone, the id
   of the stack service it takes the place of; the template is `template`. The
   organisation groups them, so the prefix says nothing the owner does not.
2. **One image per plugin repository, named after it.** A plugin repository builds at
   most one image, `ghcr.io/lemonfiber-plugins/<id>`: its adapter where it has one, run
   by the service `<id>-adapter`, and otherwise the image of its service `<id>`, as a
   built part's is. `adapter-release` names the image after the repository it runs in,
   never after the crate.
3. **The crate and the service keep `<id>-adapter`.** The crate is the adapter's code,
   and its binary is what a process list shows; naming it `<id>` would name it after the
   upstream it stands in front of. The service id cannot be `<id>`, which the upstream's
   service holds in the same stack (`REPO-R94`), and the capability vocabulary, the
   credentials and the recordings already name `<id>-adapter`.
4. **An image's name says which repository builds it.** For each image lemonfiber
   builds:

   | Image | Built in | What it is |
   |---|---|---|
   | `ghcr.io/lemonfiber/lemonfiber` | `lemonfiber/lemonfiber` | the core |
   | `ghcr.io/lemonfiber/<id>` | `lemonfiber/lemonfiber-<id>` | a stack service's image, or an upstream lemonfiber rebuilds for the plugin `<id>` (`OPS-R93`) |
   | `ghcr.io/lemonfiber-plugins/<id>` | `lemonfiber-plugins/<id>` | the plugin `<id>`'s own image |

   Any other image is an upstream's. The proxy shows why the owner is part of the
   rule: `ghcr.io/lemonfiber/caddy` is Caddy rebuilt by `lemonfiber-caddy`, and
   `ghcr.io/lemonfiber-plugins/caddy` is the caddy plugin's adapter, which runs beside
   it. `first_pin.py`, `keyed.py` and `parts.py` read an image by this table, each under
   tests for both organisations and for the four plugins whose upstream lemonfiber
   rebuilds: caddy, dashy, medusa and door.
5. **What the two organisations share.** Spec's shared workflows, its registry
   `30-repos/repos.toml`, which names each repository's organisation, the maintainers,
   the labels and the release train App. A workflow mints the App's token for the
   organisation it writes to: a plugin's release asks the catalogue in `lemonfiber` for
   its pin with a token for `lemonfiber`, and an image repository in `lemonfiber` moves
   its plugin's pin with a token for `lemonfiber-plugins`. Each repository carries its own
   branch protection and rulesets, since the free plan has no organisation rulesets.
6. **The cutover.** Every plugin repository is transferred and renamed at once after
   `0.19.2` is tagged. Spec's registry, the catalogue's bundle, the core's substitutes
   and every reference move with it, and each plugin's first release in the new
   organisation publishes its image there for the catalogue to pin. Nothing reads the
   address GitHub forwards from an old name. A lemonfiber before `0.20.0` keeps the
   images its bundle pinned under `ghcr.io/lemonfiber/`, which are not removed.

## Alternatives considered

| Option | Why it lost |
|---|---|
| Keep the plugins in `lemonfiber` | Thirty-four of the organisation's repositories are plugins, and a prefix is the only thing grouping them. |
| Move them and keep the prefix, `lemonfiber-plugins/plugin-sonarr` | The organisation already says what the prefix says. |
| Keep the image's crate-derived name, `ghcr.io/lemonfiber-plugins/sonarr-adapter` | One name for the repository and the image is the rule the image repositories already follow: an operator who reads `sonarr` finds both. |
| Rename each crate to `<id>` so `adapter-release` keeps naming the image after the crate | The adapter's binary and crate would carry the upstream's name, and a crate rename would touch every adapter's lock file and the adapter kits' consumers to say less than the repository does. |
| A window in which both layouts work | Two names for one repository is two answers to who builds an image, which is the question a signature's identity rests on. Nothing has been promised to a lemonfiber before `1.0`. |

## Consequences

### Positive

- A plugin's repository, its image and its id are one name.
- The image's owner says which repository builds it, so the identity a signature is
  checked against is read from the image alone.

### Negative

- Every plugin's first `0.20.0` image is a new package, published and made public once.
- A lemonfiber before `0.20.0` that updates its plugins from the catalogue after the
  cutover reads origins it was never built against.
- Two organisations to keep settings, secrets and the App's installation alike in.

### Neutral

- SonarCloud projects are keyed `<owner>_<repo>`, so each plugin's project is a new one
  in the SonarCloud organisation bound to `lemonfiber-plugins`.

## Revisit if

- A plugin repository needs to build a second image.
- GitHub offers organisation rulesets or shared secrets across organisations on the plan
  in use, so one organisation's settings could govern both.
