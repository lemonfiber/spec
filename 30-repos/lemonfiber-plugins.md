# Repo: `lemonfiber-plugins`

**Status:** Accepted

The reviewed plugin catalogue. A register of where plugins are, and the revision of
each one that a person read.

It registers rather than holds. A plugin's manifest and its recordings belong to the
repository that publishes them, and a second copy here would be a second answer to
*what does this plugin declare* — with no way to tell which of the two an operator
installed. So an entry is an origin and a reviewed revision, and everything else is
read out of that revision when CI asks.

**Implements:** [F5-R1](../10-functional/features/f-extensibility/f5-plugin-catalogue.md)–[F5-R3](../10-functional/features/f-extensibility/f5-plugin-catalogue.md),
[F5-R10](../10-functional/features/f-extensibility/f5-plugin-catalogue.md),
[F5-R12](../10-functional/features/f-extensibility/f5-plugin-catalogue.md)

---

## Why this is a separate repo

It meets [the test for a repository of its own](README.md#why-each-artefact-has-a-repository-of-its-own) on every
count: its change rate is other people's rather than ours, its review style is reading a
stranger's data rather than reviewing our own code, and its release clock belongs to
whoever contributed last. Holding it inside `lemonfiber` would mean a binary release every
time somebody added a plugin, which is the coupling
[F1-R5](../10-functional/features/f-extensibility/f1-customisation.md) exists to prevent.

It is also the one repository in the org whose contributors are mostly **not** us, and
that changes what its CI is for. Everywhere else, CI protects a maintainer from their own
mistake. Here it is the first reviewer of an untrusted contribution, and it runs before a
human spends any attention.

## What's in it

```
lemonfiber-plugins/
├── plugins/
│   └── <id>.toml            where it is, and the revision that was read
├── bundle/
│   ├── bundle.toml          the default bundle: the stack's tables and each first-party plugin, pinned
│   ├── icons/               the pictures the dashboard shows, their sources, digests and licences
│   └── plugins/<id>/        a copy of each pinned plugin's tree, checked against its origin
├── registry/                the checks CI runs over an entry
├── targets.toml             the lemonfiber version the checks are held to
├── justfile
└── .github/
    ├── reader/              asks the release targets.toml names, copied from lemonfiber-plugins/template
    └── workflows/
```

One file per plugin, and **nothing in it that cannot be read as a diff** (`REPO-R60`).
No archives, no encoded blobs, no generated artefacts, and one exception: the
[pictures](#the-pictures), each held to a digest and a source. That constraint is what makes
human review possible at all, and it is the property
[F3-R10](../10-functional/features/f-extensibility/f3-stack-manifests.md) asks for.

An entry is short on purpose: an origin and a commit. The revision is the whole of what
review means here — a person read *that* tree, and moving the plugin forward is a pull
request moving the commit, which is the same person reading again. It is also what makes
[F5-R7](../10-functional/features/f-extensibility/f5-plugin-catalogue.md)'s *where it came
from, at which revision* answerable without the catalogue being where it came from.

The fixtures stay in the plugin's own repository and CI reads them there, at the pinned
revision, because the proofs it has to run (`F5-R13`) are the plugin's proofs against the
plugin's recordings. Reading them rather than copying them is also the only way the two
cannot drift.

## What its CI does

Three things, in order, before a human looks:

0. **Fetch.** The registered revision is fetched, and what is read out of it is data:
   the manifest, the recordings, and the release the plugin says it targets. Nothing in
   the registered repository is executed, here or ever (`REPO-R62`) — a catalogue that
   ran a stranger's script to find out whether the stranger's data was acceptable would
   be answering the question by doing the thing the question is about.
1. **Schema.** Every manifest is validated against the schema the binary publishes
   (`ARCH-R92`).
2. **Proofs.** Every declared proof runs against that plugin's recorded fixtures, and a
   contribution with a proof that is neither passed nor failing as declared is refused
   (`F5-R13`).
3. **Reach.** The declared pairs are checked statically — no undeclared flow, no address
   literal ([ADR-0022](../00-overview/decisions/0022-a-recipe-declares-pairs-not-lists.md)).

All three run the **same commands an author runs locally** — the plain subcommands
`F3-R13` already requires — from a pinned `lemonfiber` release named in the repository
(`REPO-R56`). A catalogue that validated
against a different build than the operator runs would be vouching for something it had
not tested.

Before a release reads what the bundled plugins declare, the repository names a full
commit of the core's `main` in the release's place, and its checks run from that commit,
built from source, as a first-party plugin's own checks do (`OPS-R89`). The bundle the
release embeds is checked by the build that release tags, which holds the commit. Once
that release is published, the repository names it instead of the commit.

## The review, and its honest limit

A human reads the diff and merges, which is possible precisely because a plugin is data.
What that buys is stated carefully in F5: a schema that was checked, proofs that ran, a
person who read it, and a signature tying what was fetched to what was reviewed.

What it does not buy is a reading of the **image**. A manifest is forty lines and a
container image is not reviewable by anybody, here or anywhere — which is why the image is
pinned by digest rather than vouched for
([ADR-0023](../00-overview/decisions/0023-a-pin-is-a-digest.md)).

**The reviewer is one person.** `security.md` already names that as a structural cap, and
an open contribution funnel through a single gate is this design's likeliest practical
failure. It is the reason `F5-R4` keeps an operator's own source on the same technical
terms: the catalogue is the curated lane, not the only road.

## Releases, and what a signature covers

The catalogue tags on its own clock and is **not a stream the version train cuts**
(`OPS-R59`). No `repos` list in `70-operations/versions/` names it — it appears there only in
`satisfied_in`, which tags nothing — and a plugin landing here
moves no version number in this organisation.

A release is signed (`F5-R3`), and the signature covers exactly what was reviewed
(`REPO-R57`). The signing capability is owed here before `L1-R2` delivers it for release
artefacts — one capability, two consumers, and the earlier consumer sets the date
([ADR-0023](../00-overview/decisions/0023-a-pin-is-a-digest.md)).

What is reviewed is the register, so what a release signs is an index of it: each
plugin id with its origin, the revision reviewed and the digest of its manifest there,
and a serial each release raises above the one before. Each entry also carries what an
operator choosing a plugin reads before installing it, taken from the manifest at the
reviewed revision: its `name`, `description`, `version` and `without_it`. The index
carries the date it was `published`, the committer date of the commit the release is
cut from, so two runs over one commit write the same bytes (`REPO-R108`).
A release workflow here writes `index.json`, signs it with cosign using the key held as
the `CATALOGUE_SIGNING_KEY` secret, and publishes both on the tag, and it fails rather
than publish an index it could not sign
([ADR-0034](../00-overview/decisions/0034-a-catalogue-release-is-signed-with-a-key-the-binary-carries.md)).

## The bundle

The default bundle is the set of first-party plugins every stack is built from
([bundle.toml](../20-architecture/contracts/bundle.md#why-it-is-shaped-this-way)).
It lives here, in `bundle/`, and the core embeds it by pinning this repository as a
submodule.

`bundle/bundle.toml` is the [bundle contract](../20-architecture/contracts/bundle.md)
at `schema = 2` (`REPO-R91`): the stack's profiles, forms, removed services, choices of
filler and links by name, and each first-party plugin with its origin, the revision
pinned, the digests of its manifest and its tree there, the capabilities it fills by
default, whether lemonfiber assembles or installs it, the profile it sits in and the
upstream's last release. Where the plugin builds an image, the pin also names the
release that tagged it.

It pins a revision rather than a tag because a manifest names its image by digest,
and that digest reaches the plugin's `main` through the pin pull request its release
opens after the tag. A plugin's `main` also pins images built from its own commits
(`OPS-R91`); where the bundle names a release, the revision's built images are tagged
at it. A plugin that builds no image is never tagged, and its revision and tree are the
whole pin (`OPS-R86`).

Beside it, `bundle/plugins/<id>/` is the plugin's tree at that revision, copied byte
for byte at the paths the plugin's repository holds them: its manifest, its starting
files, its recordings and its conformance. This is the one place the catalogue holds a
copy (`REPO-R60`). The binary compiles the bundle in and builds a stack offline, so it
needs the trees themselves and not their addresses. CI holds each copy to its origin
(`REPO-R92`): a copy that differs from the tree at the pinned revision is refused, so
the copy and the origin are one answer.

The pin of a plugin that builds an image moves with the release train (`OPS-R86`), not
with a contribution; the pin of one that builds none moves by a reviewed pull request
here. The catalogue's own releases and its register keep their own clock (`OPS-R59`). A
pinned revision may target a commit of the core's `main` rather than a release, and the
train refuses to tag the core unless the core commit it tags holds that commit
(`OPS-R89`).

### The pictures

`bundle/icons/` holds what the dashboard shows beside each service: `<service id>.png`
for each first-party service that has one, and `generic.png`, drawn for lemonfiber and
standing for no product, for the rest. The binary compiles the directory in with the
bundle, and the household's browsers get every picture from the stack and none from a
content network
([its picture](../20-architecture/contracts/plugin-manifest-wiring.md#its-picture--from-this-machine-never-from-outside)).

`bundle/icons/icons.toml` names, for each picture, the repository, the full commit and
the path it was copied from, its SHA-256 and its licence, and lists each first-party
service that shows the generic one. `generic.png` is copied from nowhere: the drawing it
was made from lies beside it. The licences and their copyright lines lie beside it
and go out with the binary. Most pictures are
[dashboard-icons](https://github.com/homarr-labs/dashboard-icons)', under Apache-2.0. A
logo stays its owner's trademark, shown to say which service a link opens and nothing
more. A picture is never fetched by a build: moving one is a reviewed pull request that
moves the file, its commit and its digest together (`REPO-R121`).

## What it never becomes

**Not a runtime dependency.** An installed plugin keeps working with this repository
unreachable, and installing from a named source still works (`F5-R10`). So the catalogue
publishes nothing that an installed plugin resolves while running (`REPO-R58`) — the
moment it did, every operator's stack would depend on this repository's availability.

**Not a service.** No backend, no database, no state beyond the repository (`REPO-R59`).
A catalogue that needed operating would be a second product, and it would be one this
project has said it does not build.

## Requirements

| ID | Requirement |
|----|-------------|
| **REPO-R54** | *Withdrawn — carried to [REPO-R60](lemonfiber-plugins.md) when the catalogue became a register of origins rather than a copy of what it registers. The number is not reused.* |
| **REPO-R55** | *Withdrawn — carried to [REPO-R61](lemonfiber-plugins.md) for the same reason: the checks are made against a fetched revision rather than against a copy held here. The number is not reused.* |
| **REPO-R56** | Those checks MUST run the same commands an author runs locally, from a `lemonfiber` release pinned and named in the repository, or, before a release reads what the bundled plugins declare, from a full commit of the core's `main` named in its place and built from source; once that release is published, the repository MUST name it instead. |
| **REPO-R57** | A catalogue release MUST be signed, and what the signature covers MUST be exactly what was reviewed. |
| **REPO-R58** | The catalogue MUST NOT publish anything an installed plugin resolves at run time. |
| **REPO-R59** | The catalogue MUST hold no service, no database and no state beyond the repository itself. |
| **REPO-R60** | The catalogue MUST register each plugin as an origin and the revision of it that was reviewed, MUST hold no copy of a registered plugin's manifest or recordings other than the bundle's copies (`REPO-R91`), and MUST contain nothing that cannot be reviewed as a readable diff but the pictures of `REPO-R121`. |
| **REPO-R61** | Its CI MUST fetch each registered revision and, from the data in that revision alone, validate the manifest against the published schema, run every declared proof against the plugin's recorded fixtures, and check its declared reach statically; a registration failing any of these MUST be refused before human review. |
| **REPO-R62** | The catalogue MUST NOT execute anything from a registered repository, and MUST read that repository as data only. |
| **REPO-R63** | Every catalogue release's index MUST carry a serial higher than every earlier release's, inside what the signature covers. |
| **REPO-R108** | Every catalogue release's index MUST carry, inside what the signature covers, the date it was published and, for each plugin, the `name`, `description`, `version` and `without_it` its manifest declares at the reviewed revision. |
| **REPO-R91** | The default bundle MUST be `bundle/bundle.toml` at `schema = 2`, as the bundle contract states it ([ARCH-R265](../20-architecture/contracts/bundle.md), [ARCH-R266](../20-architecture/contracts/bundle.md)); and the catalogue MUST hold each pinned plugin's tree, copied byte for byte from the pinned revision, at `bundle/plugins/<id>/` ([ARCH-R267](../20-architecture/contracts/bundle.md)). |
| **REPO-R92** | The catalogue's CI MUST refuse a bundle in which a copy differs from the tree fetched from its origin at the pinned revision, a pinned manifest or tree digest is not its copy's, a pin naming a release has a built image not tagged at it, the bundle fails the bundle contract's validation, or a pinned plugin fails a check `REPO-R61` holds a registration to. |
| **REPO-R124** | The catalogue's CI MUST run the conformance judge of the lemonfiber it targets (`ARCH-R217`) on the copy of every plugin the bundle pins, and MUST refuse a copy that judge refuses, naming the plugin and what the judge named. |
| **REPO-R125** | The catalogue's CI MUST ask the same of the copy of every plugin the bundle pins. For a part the bundle installs by itself it MUST refuse a copy that declares a contract below the lowest minor the core asks for (`ARCH-R1112`), naming the plugin, the contract and both minors; for a part the bundle only offers it MUST name the same and go on. |
| **REPO-R121** | The catalogue MUST hold the pictures the dashboard shows in `bundle/icons/`: PNG files each held to the bounds of [ARCH-R994](../20-architecture/contracts/plugin-manifest.md), `generic.png` among them, drawn for lemonfiber from a drawing held beside it. `icons.toml` there MUST name the SHA-256 of every picture, and the source repository, full commit, path and licence of each one but `generic.png`; each licence's text and notices MUST lie beside them, and the binary's release MUST carry them. A picture MUST be copied unchanged from a source whose licence allows shipping it with the binary. Its CI MUST refuse a picture `icons.toml` does not name, whose digest differs, or that is not the file its source holds at that commit and path, a name `icons.toml` holds with no file, and a service of a pinned plugin that has a dashboard entry and neither a picture nor a line there saying it shows the generic one. |

**Affected repos** (`GOV-R7`): `lemonfiber-plugins`.

## Related

- [F5 The plugin catalogue](../10-functional/features/f-extensibility/f5-plugin-catalogue.md) — what this repository is the implementation of
- [ADR-0023](../00-overview/decisions/0023-a-pin-is-a-digest.md) — signing, and why it arrives before `L1` owes it
- [ADR-0022](../00-overview/decisions/0022-a-recipe-declares-pairs-not-lists.md) — the reach its CI checks
- [releasing](../70-operations/releasing.md) — the streams this is deliberately not one of
