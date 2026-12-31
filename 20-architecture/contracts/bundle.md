# Contract: `bundle.toml`

**Status:** Accepted

The interface between `lemonfiber` and the default bundle `lemonfiber-plugins` keeps.
Everything lemonfiber knows about the stack it ships comes from this file and the plugin
trees it pins: which profiles and forms there are, which first-party plugin fills each
capability by default, where each part sits, and the choices the stack makes on its
own behalf.

**Satisfies:** [B1-R1](../../10-functional/features/b-running/b1-forms.md),
[B1-R2](../../10-functional/features/b-running/b1-forms.md),
[B1-R3](../../10-functional/features/b-running/b1-forms.md),
[B1-R12](../../10-functional/features/b-running/b1-forms.md),
[B1-R15](../../10-functional/features/b-running/b1-forms.md),
[F2-R13](../../10-functional/features/f-extensibility/f2-service-catalogue.md),
[F2-R14](../../10-functional/features/f-extensibility/f2-service-catalogue.md),
[F9-R4](../../10-functional/features/f-extensibility/f9-bundled-capabilities.md),
[F14-R7](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R19](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)

---

## Why this file exists

Every bundled part is a first-party plugin in a repository of its own
([ADR-0041](../../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md)),
and the bundle is what pins them and what the binary embeds
([the submodule](../../30-repos/lemonfiber.md#the-submodule)).
A plugin manifest describes one part, in the vocabulary every author shares
([ADR-0043](../../00-overview/decisions/0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md)
§2). What is about the whole stack has no place in any one part: the profiles, the
forms, the services the catalogue no longer carries, which of two claimants the stack
chooses, and the links that are genuinely about one service. The bundle declares those,
and pins each part by the tree it was reviewed at
([why it is shaped this way](#why-it-is-shaped-this-way)).

A part enters the bundle before its adapter exists. Such a part is **assembled**:
lemonfiber builds the stack it ships from the bundle and the parts' copies, and an
assembled part's one service is a stack service in every respect, its in-process
adapter included. A part whose adapter has shipped is **installed** through the plugin
path, moving in place of the stack service it replaces (`ARCH-R299`). The bundle says
which, per part.

## File location

`bundle/bundle.toml` in `lemonfiber-plugins`, which the core pins as a submodule and
compiles in. Beside it, `bundle/plugins/<id>/` holds each pinned plugin's tree, copied
byte for byte from its origin at the pinned revision.

The stack lemonfiber ships is assembled from these and from nothing else
(`ARCH-R263`). It carries no `stack.toml`, no `include` list and no `services/` file, and
lemonfiber materialises none for it. The [stack manifest](stack-manifest.md) is the form
the assembly produces inside lemonfiber, and the format of a stack directory an operator
names with `--stack-dir` (`F1-R3`).

## Top-level structure

```toml
schema = 2

[[profile]]  # one per profile
[[form]]     # one per form
[[wiring]]   # a choice of filler, or a link by name
[[removed]]  # one per service the catalogue no longer carries
[[plugin]]   # one per part of the stack, ordered by id
[[offered]]  # one per first-party plugin the stack does not ship, ordered by id
[fence]      # the image a fenced service runs behind
[egress]     # the image a service declaring egress is carried out by
```

`schema` names the format generation. lemonfiber reads `2`, and refuses any other, naming
both (`ARCH-R265`).

## `[[profile]]`

```toml
[[profile]]
id          = "tv"
name        = "Television"
description = "Automated television acquisition"

[[profile]]
id          = "torrent"
name        = "Torrents"
description = "Torrent downloading, VPN-isolated"
protocol    = "torrent"

[[profile]]
id          = "notify"
name        = "Notifications"
description = "A self-hosted push channel"
beside      = true
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | Unique. The Compose profile lemonfiber writes its services into. |
| `name` | string | ✔ | Human-facing |
| `description` | string | ✔ | Shown in form previews |
| `protocol` | enum | | `usenet` \| `torrent`. Present only on a profile that cannot run without a configured provider. |
| `beside` | bool | | `true` on a profile that runs beside whichever forms run rather than being one of them. No form lists it. Absent is `false`. |

### `protocol` — what makes the intersection possible

[B1-R4](../../10-functional/features/b-running/b1-forms.md) requires a closure to be
intersected with the operator's configured protocols before anything starts, and
[B1-R15](../../10-functional/features/b-running/b1-forms.md) requires the profiles it
applies to to be declared rather than recognised by name. `protocol` is that
declaration. A profile that declares one cannot run unless the operator has configured
that provider; a profile that declares none is never narrowed away.

The consequence of getting this wrong is not cosmetic. A torrent profile started
without a configured VPN brings up the tunnel container with no credentials, and the
failure mode of a VPN that is not protecting anything is the one failure in this
product with consequences outside the machine.

### `beside` — a profile no form is for

A profile marked `beside` holds a service that runs alongside the stack whatever it is
running, such as the household's own push server (`B9-R11`). No form lists it, because
no form is for it: a form is what the operator asked for, and a push server alone is
nothing anybody asked to run. lemonfiber adds every beside profile to a plan once the
forms named, intersected with the configured protocols, leave at least one profile of
their own, and never otherwise. A beside profile counts toward neither a form's
availability nor whether anything is left to run, so `lemonfiber up dl` with no download
provider configured still has nothing to run, and the `dl` form still reads unavailable,
whether or not a beside service is installed (`ARCH-R410`).

## `[[form]]`

```toml
[[form]]
id          = "tv"
name        = "TV"
description = "Search, download and automate television"
profiles    = ["search", "usenet", "torrent", "tv", "subs", "proxy"]
composable  = true
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | Unique |
| `name` | string | ✔ | Human-facing |
| `description` | string | ✔ | One line, plain language |
| `profiles` | array | ✔ | The closure. Every entry MUST reference a declared profile. |
| `composable` | bool | | Default `true`. May be combined with other forms (`B1-R5`). |

A form's `profiles` list is the **complete** closure, written out. Dependencies are not
inferred: `tv` names `search` explicitly rather than lemonfiber deducing that Sonarr
needs indexers, because inference would require lemonfiber to understand each
service's semantics
([ADR-0002](../../00-overview/decisions/0002-profiles-and-forms.md)).

## `[[removed]]`

```toml
[[removed]]
id          = "readarr"
removed_in  = "0.1.0"
reason      = "Discontinued upstream in 2025. Its repository is archived, so the pin could only ever age."
replaced_by = "bindery"
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | The service the catalogue carried. No pinned plugin's id. |
| `removed_in` | string | ✔ | The version it went in |
| `reason` | string | ✔ | Why it went (`F2-R13`) |
| `replaced_by` | string | | The pinned plugin that took the job over, where one did |

## `[[wiring]]` — a choice of filler, or a link by name

```toml
[[wiring]]
by        = "bindery"
asks      = "indexer.search"
filled_by = "prowlarr"
why       = "Two services here answer as an indexer and one of them has to be the one this asks."

[[wiring]]
by  = "decline"
to  = "jellyfin"
why = "It makes three of Jellyfin's own calls, with a key lemonfiber minted for it alone."
```

An ask is the asker's: a part asks for a capability in its own manifest's
[`[[ask]]`](plugin-manifest.md#ask--what-a-plugins-service-asks-for), with `each` where
it reaches every filler, as any plugin does. A bundle wiring is one of the two things no
manifest may say (`F14-R9`, `F14-R22`):

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `by` | string | ✔ | The service whose wiring this is. A service of a pinned plugin, or `lemonfiber` for a capability the core asks for its own use (`F4-R31`). |
| `asks` | string | | The capability whose filler the stack chooses. Exactly one of this and `to`. The `[[ask]]` of `by`'s plugin MUST ask it, not `each`; for `lemonfiber`, the core asks one filler of it. |
| `filled_by` | string | ✔ with `asks` | The claimant the stack chooses. A service of a pinned plugin that provides the capability. |
| `to` | string | | The service named. The by-name exception (`F4-R12`). Exactly one of this and `asks`. |
| `why` | string | ✔ | Why this claimant was chosen, or why this is by name. Never blank. |

`provides` says what a service can do, and an ask says what a service needs.
[`F4-R1`](../../10-functional/features/f-extensibility/f4-capabilities.md)'s second
clause is that **the wiring asks for a capability rather than naming a service**, and
[`F9-R4`](../../10-functional/features/f-extensibility/f9-bundled-capabilities.md) is
that clause applied to the stack this project ships.

### `filled_by` — a choice, recorded, rather than a rule

Where two parts claim one capability and a part asks for one of them, somebody has to
choose. `F4-R8` says who: not install order, not precedence, not recency, but an
operator, and their choice is recorded.

`filled_by` is the stack making that choice for the stack it ships, in a file the
operator can read and with the reason beside it. It is a default, not a rule: the
operator substitutes by choosing another claimant, that change is journalled like any
other ([`F4-R10`](../../10-functional/features/f-extensibility/f4-capabilities.md)), and
it can be put back. A plugin's ask of the same capability is settled by the same choice
where the operator made none (`F14-R23`).

It is `why`-bearing for the same reason `to` is. A choice with no reason beside it is
indistinguishable from a rule somebody encoded, which is the thing `F4-R8` refuses.

### `to` — by name, and shown as by name

`F4-R12` keeps by-name wiring available and makes it visible as the exception it is.
`to` names a service, carries the reason, and anything that lists the stack's wiring
shows it as by-name rather than as an ask that happened to resolve to one candidate. A
link by name joins the service whose id it names, the first-party service holding that
reserved id once the part has moved in place (`ARCH-R301`), and never a service filling
the same capability under another id (`ARCH-R242`).

Each by-name link says why: it is a service configured in another's own terms, or
making another's own calls, so it is about that service. Everything else asks.

The torrent client's link to the tunnel is not here. It is
[`network.via`](plugin-manifest-service-network.md#inside-another-services-network--networkvia)
on the client's own service, an ask of `network.egress-guard`, so a substitute egress
guard takes the client inside its own network.

## `[fence]` — the image a fenced service runs behind

```toml
[fence]
image  = "ghcr.io/lemonfiber/fence"
tag    = "0.18.0"
digest = "sha256:9e1d…"
```

A service declaring [`network.fenced`](plugin-manifest-service-network.md#fenced-from-every-private-address--networkfenced)
runs inside a fence lemonfiber writes beside it (`ARCH-R363`), and this is the image that
fence runs. It is pinned here, beside the parts, because the fence is not a part: no
plugin declares it, and lemonfiber writes one for each fenced service. `image` is the
registry path without tag or digest, `tag` the human-readable name of the build, and
`digest` the `sha256:<64 hex>` of its multi-architecture index, which is what runs
(`E1-R1`). The table is required where any pinned plugin declares a fenced service or a
service taking `render`, whose group lemonfiber reads with it (`ARCH-R237`), and the
bundle's validation refuses its absence, naming the plugin. It is built by
[`lemonfiber-fence`](../../30-repos/lemonfiber-fence.md), whose every commit on `main`
publishes an image under `main-` and the commit's first twelve characters, and
`bundle-image-pin` moves this table to it, or writes the table where the bundle holds
none, on one rolling pull request here. So between releases `tag` names a commit, and
what runs is a real build held to its digest. The release train tags `lemonfiber-fence`
first, and `bundle-image-pin` moves the table to the image that tag published, in the
same release; the core's release tag is refused while the table names a commit, or any
release but the one being cut (`OPS-R94`).

## `[egress]` — the image a service declaring `egress` is carried out by

```toml
[egress]
image  = "ghcr.io/lemonfiber/egress"
tag    = "0.20.0"
digest = "sha256:4f1a…"
```

A service declaring [`egress`](plugin-manifest-service.md#reaching-out-through-an-egress--egress)
reaches outside the machine only through an egress service lemonfiber writes beside it
(`ARCH-R498`), and this is the image that egress service runs. It is pinned here for the
reason the fence is: no plugin declares it, and lemonfiber writes one for each service
that needs one. Its fields are the fence's. The table is required where any pinned plugin
declares a service with `egress`, and the bundle's validation refuses its absence, naming
the plugin. It is built by [`lemonfiber-egress`](../../30-repos/lemonfiber-egress.md),
pinned at a commit image between releases and at the image the train's tag published in
a release, moved by `bundle-image-pin` on a rolling pull request of its own (`OPS-R98`).

## `[[plugin]]` — each part, pinned

```toml
[[plugin]]
id           = "sabnzbd"
origin       = "https://github.com/lemonfiber-plugins/sabnzbd"
revision     = "4c1d0a7e9b2f3c5d6e8f0a1b2c3d4e5f6a7b8c9d"
manifest     = "sha256:2b9e…"
tree         = "sha256:7f04…"
fills        = ["download.usenet"]
stage        = "assembled"
profile      = "usenet"
last_release = "2026-09-30"

[[plugin]]
id           = "jellyfin"
origin       = "https://github.com/lemonfiber-plugins/jellyfin"
release      = "0.18.0"
revision     = "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b"
manifest     = "sha256:c310…"
tree         = "sha256:5ad2…"
fills        = ["media.serve", "identity.source"]
stage        = "installed"
profile      = "media"
last_release = "2026-10-02"
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | The plugin's `[plugin].id`, and the id of the service that takes the part's place: its one service where `assembled`, the service declaring `replaces` where `installed`. |
| `origin` | string | ✔ | The plugin's repository, as an `https` URL |
| `release` | string | | The tag the release train cut there, without the `v`. Absent where the revision was not tagged: a plugin that builds no image is never tagged, and a pre-release may pin one that does at a commit (`OPS-R86`). |
| `revision` | string | ✔ | The full commit whose tree is pinned, on the origin's default branch |
| `manifest` | string | ✔ | `sha256:<64 hex>` of `plugin.toml` at the revision |
| `tree` | string | ✔ | `sha256:<64 hex>` of the plugin's tree at the revision — see [the tree](#the-tree--what-a-pin-covers) |
| `fills` | array | ✔ | The capabilities it fills by default. Each one a service of the plugin provides or speaks. |
| `stage` | enum | ✔ | `assembled` \| `installed` — see below |
| `profile` | string | ✔ | The declared profile every service of the plugin sits in (`B1-R1`) |
| `last_release` | string | ✔ | `YYYY-MM-DD`. The **latest upstream release**, not the pinned one: an abandonment signal, kept by the reviewers who move the pin and refreshed when they do (`F2-R14`) |

A plugin **builds an image** where one of its services runs the image its own
repository publishes, `ghcr.io/lemonfiber-plugins/<id>` or one under it (`REPO-R112`): an adapter's, or
the plugin's own where its repository is the image's ([an image lemonfiber builds](../../30-repos/README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own)).
An upstream image lemonfiber builds in a repository of its own, which `repos.toml` marks
with `pinned_in`, is that repository's, and the plugin pins it at the image that
repository's `main` holds (`OPS-R93`). Only a plugin that builds an image is tagged by
the train, and where `release` is named every image it builds is tagged at that release
(`REPO-R92`).

The id is the service's because every name the stack already gives a part follows from
it: the container, the configuration directory `./config/<id>`, the settings and secret
namespaces, the materialised files and the journal's history. A part becoming a plugin
renames none of them.

### `stage` — assembled, or installed

| Stage | What lemonfiber does with it |
|-------|-------------------------------|
| `assembled` | Writes its one service into the stack it ships, as a stack service: the stack's origin, its setting names and the credential names of what it provides (`ARCH-R342`), every `[[secret]]` its plugin declares, one the operator enters held in the service id's namespace and one whose `of` names another service read from its holder (`ARCH-R275`), and its claims judged as a bundled service's (`F9-R2`). The plugin declares exactly one service, which speaks no contract, and every fixture its claims name lies under `recordings/<id>/`. |
| `installed` | Installs it through the plugin path offline from the embedded tree and settles it as its capabilities' default filler ([as an outsider's](#why-it-is-shaped-this-way)), offered by the `up` or `switch` that starts a form holding its profile (`ARCH-R298`); a stack running the part as its own service is moved in place by `lemonfiber update stack --confirm`, through the plugin path (§4, `ARCH-R299`). The service whose id is the plugin's declares `replaces` naming it, and keeps the stack's setting and secret names for it and the credential names of what it provides (`ARCH-R273`, `ARCH-R342`), and every link by name and choice of filler naming that id reaches it (`ARCH-R301`). |

The release whose bundle moves a part from `assembled` to `installed` is the release that
deletes its in-process adapter from the core. The move is one of the steps `lemonfiber
update stack` rehearses and shows, and the confirmed update takes it. Until an update is
confirmed, the stack keeps running the part's own service, assembled from the pin's copy
(one that declares `schedule` runs at its times, as a plugin's does),
what the deleted adapter filled stands unfilled, and `up` and the doctor name the move as
not yet taken. That kept service keeps every secret of its environment the operator
enters, declared as the copy declares it and held in the service id's namespace, so it
reads the value the plugin reads once the move is taken and the move asks for none again
(`ARCH-R275`). It keeps no secret lemonfiber mints at install, since nothing mints one
before the move. It carries no `joins` either: the siblings its copy's service names are
services only the plugin runs, so the stack keeps it without that link (`ARCH-R275`).
Where the part's adapter writes the configuration the kept service reads, the adapter
runs only once the move is taken, so the service starts without what that
configuration holds, the credentials it reaches other services with included, and `up`
names the adapter and says so beside the move on offer.

The media server is pinned `installed` before its move can be made: the move takes the
stack's own service out of the Compose project, which only the generated project can,
and the stack runs from the generated project only from the compose cutover. Until the
release that moves it, the stack keeps the media server's service as the copy of its
first-party plugin the bundle pins declares it, with that copy's claims and recordings
and its in-process adapter (`ARCH-R263`).

A part may be the first filler of a capability no service the stack ran before it filled,
as Trackarr is of `indexer.source`, which it makes a capability a bundled service declares
(`ARCH-R107`). Its service of the plugin's id declares `replaces` naming it as any installed
part's does (`ARCH-R266`), but no stack service of that id ever ran, so no update moves it
in place (`ARCH-R299`): every `up` or `switch` starting a form whose closure holds its
profile offers installing it wherever it is not installed and has not run on that machine,
and without the operator's yes starts nothing of the form (`ARCH-R298`). Installed, a
service of it waiting for a value only the operator holds is held back, named by status,
the doctor and each rehearsal, and fills nothing until the act that gives the value starts
it (`ARCH-R351`, `ARCH-R926`, `ARCH-R958`); [first-party plugins](../../30-repos/first-party-plugins.md)
says what Trackarr waits for and which forms offer it.

### Profiles and forms for a part

Every service of a pinned plugin sits in the profile its `[[plugin]]` names, whatever
the stage (`ARCH-R96`). A plugin manifest has no profile field, so a substitute and the
part it stands in for are declared in the same vocabulary, and the bundle is the one
place a profile is assigned. The plugin's `[plugin].forms` names exactly the forms whose
closure holds that profile, so what the manifest says it joins and what the bundle
starts agree.

## The tree — what a pin covers

A plugin's tree is every file the binary carries from it, at the paths its repository
holds them:

- `plugin.toml`;
- each service's starting files, under `config/<service id>/`
  ([starting files](plugin-manifest-service.md#starting-files--what-it-starts-with));
- every recording the manifest names, a claim's, a proof's or a contributed check's;
- `conformance/`, where the plugin speaks a contract.

`tree` is the SHA-256 of a listing of those files, one line per file, sorted by path
bytewise: the file's SHA-256 in lowercase hex, two spaces, its path relative to the
repository root with `/` between segments, and a line feed. The listing is what
`sha256sum` prints for the same files in that order, so any reader reproduces the
digest with standard tools (`ARCH-R267`).

`manifest` is the digest of `plugin.toml` alone. Both are pinned: `manifest` is what the
catalogue's signed index already names, and `tree` is what the binary carries.

The copy at `bundle/plugins/<id>/` is that tree, each file at its path in the plugin's
repository. A first-party plugin keeps its starting files at `config/<id>/` and its
recordings at `recordings/<id>/`, so every materialised file and every fixture keeps
its path when a part moves.

## `[[offered]]` — a first-party plugin the stack does not ship

```toml
[[offered]]
id           = "medusa"
origin       = "https://github.com/lemonfiber-plugins/medusa"
revision     = "a5e22904c7a7321a1528fc17b233aa09d32d49ac"
manifest     = "sha256:41d7…"
tree         = "sha256:0c9e…"
profile      = "tv"
last_release = "2026-10-21"
```

A first-party plugin that is no part of the stack lemonfiber ships: a second filler of
a capability a part already fills, which the operator installs in its place, the first
filler of a capability no part fills, as cross-seed is of `torrent.crossseed`, or a service the
stack runs beside its parts, filling nothing, as the stack's own push server is
(`B9-R11`). It is
pinned as a part is, by `id`, `origin`, `revision`, `manifest`, `tree`, `last_release`
and optionally `release`, each as [`[[plugin]]`](#plugin--each-part-pinned) states it,
and by the `profile` every service of it sits in, since the bundle is the one place a
profile is assigned. It names no `fills` and no `stage`: it fills nothing until the
operator chooses it, and nothing installs it until the operator asks, so no `up` or
`switch` offers it and no update moves it in. No service of it declares `replaces`. A
later revision of its plugin may, naming the plugin's own id, as the copy the bundle moves
to `installed` has to (`ARCH-R266`, `ARCH-R222`); installed while the bundle still offers
it, that service moves in place of nothing, since no stack service has the id.
Its copy lies at `bundle/plugins/<id>/` as a part's does, and the build embeds it in the
first-party set beside every part (`ARCH-R300`), so it is installed from the tree the
build carries, offline, as an `installed` part is (`ARCH-R374`), and its services' ids,
ports and hostnames are reserved as a part's are (`ARCH-R269`) (`ARCH-R394`). Its
services are no bundled service, so `F2-R5`'s licence rule, which the parts keep, does not
hold for it.

## The reserved register

The ids, the published ports and the proxy hostnames of every service a pinned plugin
declares, of either stage, are reserved, and so is every hostname the proxy's
configuration in its copy answers on (`ARCH-R269`). A service of any other plugin taking
one is refused, naming it and the part that holds it, except the first-party service
whose `replaces` names that id
([`replaces`](plugin-manifest-service.md#service--what-runs), `ARCH-R222`). Reading both
stages is what keeps a part's port reserved through its move: an installed part is still
the bundle's.

The plugin holding a reservation is known by its `[plugin].id`, so that id answers only
to its pin. A plugin whose id a pin names is installed and updated only where it is
first-party (`ARCH-R300`): from the tree this build embeds, or from the signed release the
pin names, at the pin's manifest and tree digests either way. Any other source of that id,
a path, a checkout, or a release the pin does not name, is refused, naming the id and
saying this build carries it (`ARCH-R374`). That closes impersonation for every rule that
passes over the holder.

## A plugin that is behind

A new lemonfiber pins new copies of its plugins, and the ones installed on a machine are
still at the copies the release before pinned. Such a part, or a plugin the bundle offers,
is **behind**. An update of lemonfiber itself moves none of them: each keeps running, in its
place and wired as it was, until the operator updates the stack.

That holds because a build trusts what an earlier release pinned as it trusts its own pins.
Beside them it embeds the id, the manifest digest and the tree digest of each plugin that
the bundle of an earlier release pinned, from the oldest release the build names. The list is
generated from the bundle at each released tag from that one on, and a check holds it to
those tags, so nobody types a digest in it. It says only that what is
installed is lemonfiber's own: an install or an update takes this build's copy alone
(`ARCH-R374`). A copy that must not be trusted any more is withdrawn by its id, its release
and the reason, and a plugin installed at it is a third party's from then on (`ARCH-R1001`).

`lemonfiber update stack` brings each one to this build's copy. It shows them beside the
images it would change, takes the one yes for all of them, makes its backup, and updates each
through the plugin path. What a new copy asks for beyond what the operator approved for the
old one is asked apart from that yes (`ARCH-R1002`). The two guards, the request gate and the
decline service, do not wait for it: the first act that writes the project and leaves the
stack running brings them along, as it makes their first move onto their plugins
(`ARCH-R1003`). Until a plugin is brought along, `up` and the doctor name it
(`ARCH-R1004`).

## Validation

Validation reports **every** violation in one pass, each naming its location (`F1-R9`).

| Rule | Failure |
|------|---------|
| `schema` is `2` | Both values named |
| Every `id` unique within its table | Duplicate named |
| Every `form.profiles` entry references a declared profile | Form and profile named (`B1-R12`) |
| No `form.profiles` entry names a profile declaring `beside` | Form and profile named (`ARCH-R410`) |
| `protocol` is a permitted value, on at most one profile per value | Profile and value named |
| Every `[[removed]]` carries `id`, `removed_in` and `reason`, and names no pinned plugin | Entry named (`F2-R13`) |
| A `replaced_by` names a pinned plugin | Entry and id named |
| Exactly one of `asks` and `to` on a wiring, with `why` not blank | Wiring named, with what it has (`ARCH-R268`) |
| `filled_by` with `asks` and nowhere else; no wiring carrying `asks` without it | Wiring named: an ask belongs in the asker's `[[ask]]` (`ARCH-R268`) |
| Every `by`, `to` and `filled_by` names a service of a pinned plugin, `by = "lemonfiber"` apart, and none names its own `by` | Wiring and id named |
| `by`'s plugin asks `asks` in its `[[ask]]`, not `each`, or `by` is `lemonfiber` and the core asks one filler of it for its own use | Wiring, service and capability named |
| `filled_by` provides or speaks the capability it is chosen for | Wiring, service and capability named (`F4-R8`) |
| No two wirings carry the same `by` and `asks`, or the same `by` and `to` | Both wirings named |
| Every `[[plugin]]` carries every required field, and `stage` is `assembled` or `installed` | Plugin and field named (`ARCH-R266`) |
| `revision` is 40 hex on the origin's default branch; `manifest` and `tree` are `sha256:<64 hex>` | Plugin and field named |
| `id` is the plugin's `[plugin].id` and the id of the service that takes the part's place | Plugin and both ids named (`ARCH-R266`) |
| An `assembled` plugin declares one service, speaking no contract, with every claim fixture under `recordings/<id>/` | Plugin named, with what it declares |
| An `installed` plugin's service whose id is the plugin's declares `replaces` naming it | Plugin named |
| `profile` is a declared profile, and `[plugin].forms` names exactly the forms whose closure holds it, or every form where `profile` is beside | Plugin, profile and forms named |
| Every `fills` entry is provided or spoken by a service of the plugin | Plugin and capability named |
| Every `[[offered]]` carries every field it requires and no `fills` or `stage`; no service of it declares `replaces`; `profile` is a declared profile, and `[plugin].forms` names exactly the forms whose closure holds it, or every form where `profile` is beside | Plugin and field named (`ARCH-R394`) |
| No id is both a `[[plugin]]` and an `[[offered]]` | The id named (`ARCH-R394`) |
| `last_release` is `YYYY-MM-DD` and not in the future | Plugin and value named (`F2-R14`) |
| Every part's `license` is an OSI licence, except where its `upstream` is under `https://github.com/lemonfiber/` and a service's image is under `ghcr.io/lemonfiber/`, where it is `Hippocratic-3.0` and nothing else | Plugin and licence named (`F2-R5`) |
| Every service of a pinned plugin declares `reaches` and `asks_for` | Plugin and service named (`F2-R10`, `ARCH-R270`) |
| No reserved id, port or hostname is taken twice across the pinned plugins | Each one and both plugins named (`ARCH-R269`) |
| The list of what earlier releases pinned is what the bundle at each released tag gives, from the oldest release the build names, and each withdrawn copy names an entry of it, with a reason | The release and the plugin named (`ARCH-R1001`) |
| A copy is the tree at the pinned revision, and its digests are the pin's | Plugin and the differing path named (`ARCH-R267`, `REPO-R92`) |

## Published schema

Each release of lemonfiber carries a JSON schema of `bundle.toml`,
`contract/bundle.schema.json`, generated from the types lemonfiber reads it into
(`ARCH-R172`).

## Why it is shaped this way

- **A first-party plugin is installed as an outsider's is.** Bringing up a form installs
  its first-party plugins through the plugin path, offline from the embedded trees, and
  settles each as its capability's default filler. Nothing about a first-party plugin
  bypasses validation, conformance or the trust gate, nor the operator's approval of a
  privileged shape it takes: the egress guard's, or `render` for the media server, is
  asked apart from the start's or the update's yes as any install asks it (`ARCH-R475`).
- **The stack is not a Compose file someone runs without lemonfiber.** Each part's
  description, starting files and recordings live in its plugin's repository, which is
  what stands on its own (`REPO-R95`). A fork of the stack is a fork of
  `lemonfiber-plugins` and of the plugins it pins.
- **Every part has its repository before its adapter.** A part's repository is the one
  description of it from the start: waiting for each adapter would keep a second
  description of every adapterless part, maintained twice until the last adapter
  shipped. The assembled stage is decided again if assembled parts outlive 0.18.0's
  release.
- **An install moves in place, on update.** A part moves in place of the stack's own
  service by the update that brings its pin, rehearsed and shown before it is made
  (`ARCH-R299`). Asking the operator to opt in to each move would keep
  two code paths until every install had switched, and a stack that never switched would
  keep an adapter the core deletes; moving fresh installs alone would keep every bundled
  adapter in the core until a later major. This is decided again if an update cannot
  move a part in place without losing data or a credential the part holds.
- **A part keeps every name it had.** Its plugin id is its service id, and a first-party
  service replacing a reserved id keeps the stack's setting, secret and credential names
  (`ARCH-R273`, `ARCH-R342`), so a move migrates nothing. Renaming credentials into the
  plugin's namespace would migrate every stored credential and its consumers for a
  rename that carries no meaning.
- **What is about the whole stack is the bundle's.** A profile, a form or a link by name
  declared in a plugin manifest would be a field only first-party manifests could use,
  trust deciding what a manifest may say, and a substitute could not stand in a part's
  profile without naming it (`ARCH-R265`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R263** | lemonfiber MUST assemble the stack it ships from the bundle it embeds and the plugin trees it pins, and from nothing else but the pass service, which it writes itself (`ARCH-R291`); and it MUST NOT carry or materialise a `stack.toml`, an `include` list or a `services/` file for it. |
| **ARCH-R265** | The default bundle MUST declare, in `bundle/bundle.toml` at `schema = 2`, every profile, form and removed service of the stack it ships, as `[[profile]]`, `[[form]]` and `[[removed]]` with the fields this contract states, and one `[[plugin]]` per first-party plugin that is a part of it, and MAY declare one `[[offered]]` per first-party plugin that is not; no plugin manifest MAY declare a profile, a form or a removed service; and lemonfiber MUST read `schema` 1 and 2 and MUST refuse any other, naming both. |
| **ARCH-R266** | Each `[[plugin]]` MUST name `id`, `origin`, `revision`, `manifest`, `tree`, `fills`, `stage`, `profile` and `last_release`, and MAY name `release`; `id` MUST be the plugin's own and the id of the service that takes the part's place; an `assembled` plugin MUST declare exactly one service, speaking no contract, whose claims' fixtures lie under `recordings/<id>/`; an `installed` plugin's service of that id MUST declare `replaces` naming it; every service of the plugin MUST sit in the declared profile `profile` names, and `[plugin].forms` MUST name exactly the forms whose closure holds it, or every form the bundle declares where that profile is beside (`ARCH-R410`); and each violation MUST be refused naming the plugin and the field. |
| **ARCH-R267** | `tree` MUST be the SHA-256 of a listing, sorted by path bytewise, of one line per file of the plugin's tree (`plugin.toml`, `config/<service id>/` for every service, every recording the manifest names, and `conformance/`), each line the file's SHA-256 in lowercase hex, two spaces, its path relative to the repository root and a line feed; and the catalogue's copy at `bundle/plugins/<id>/` MUST be that tree, each file at its path in the plugin's repository. |
| **ARCH-R268** | A bundle `[[wiring]]` MUST be either a choice of filler, naming `by`, `asks`, `filled_by` and `why`, where `by`'s plugin asks that capability in its `[[ask]]` and not `each`, or `by` is `lemonfiber` and the core asks one filler of it for its own use (`F4-R31`), and `filled_by` provides or speaks it, or a link by name, naming `by`, `to` and `why`; every service it names, `by = "lemonfiber"` apart, MUST be a pinned plugin's; and a wiring of any other shape, an ask without `filled_by` among them, MUST be refused naming the wiring. |
| **ARCH-R269** | The ids, published ports and proxy hostnames of every service a pinned plugin declares, `assembled` and `installed` alike, and every hostname the proxy's configuration in its copy answers on, MUST be reserved; a service of any other plugin taking one MUST be refused naming it and the plugin holding it, except a first-party service whose `replaces` names that id. |
| **ARCH-R275** | An `assembled` plugin's service MUST keep every `[[secret]]` its plugin declares, each written to that service's own secrets file as a plugin's is (`ARCH-R247`); a secret whose `of` names another service is a credential that crosses, and MUST be read from the store that holds it each time an entry naming it is written and MUST NOT be copied into the secret store (`ARCH-R277`); and of its secrets the secret store MUST hold only one the operator enters, in the service id's namespace as `<service id>:<secret id>`. |
| **ARCH-R298** | An `up` or `switch` that starts a form whose closure holds the profile of an `installed` pin, where that plugin is not installed and is not one the operator removed (`ARCH-R1123`), MUST offer installing the plugin from its embedded tree, offline, through the plugin path as any install is (`F6-R1`). Neither files that lie in the configuration directory of its service nor a container the engine holds of it MUST keep it from being offered; the reading says what the install meets there (`ARCH-R299`, `ARCH-R1106`). The offer MUST be rehearsable and MUST be answered with the agreement a plugin install takes, which a changed offer voids. Without the operator's yes, nothing of the form MUST be written or started. The stack's own description of a service an `installed` pin takes the place of serves the plan of a form, its estimates and the questions setup asks alone: lemonfiber MUST NOT write it into the project, MUST NOT start it, and MUST NOT settle an ask of a service it runs on it. In a stack read from a directory the operator named (`F1-R3`), a service that directory describes is the operator's own: it runs as described there, and no plugin is offered in its place. |
| **ARCH-R1123** | Removing a plugin the bundle pins `installed` MUST be remembered, beside the record of what is installed, until a plugin of that id is installed again, whatever installs it, or that record goes. While it is remembered, no act MAY start a service of that id, and none but an install the operator asks for by its name MAY offer or make its install: not an `up`, a `switch`, a start at boot, an update of the stack, a scheduled run or the putting back of an install or an update that failed. Every other service of the form MUST start, save one that runs inside that part's network, which stays stopped (`ARCH-R236`). An `up` or `switch` over a form that holds it, and its rehearsal, MUST name each part left out in one line with the command that installs it again, `lemonfiber plugin install <id>`, and MUST name beside it each service that starts and asks for a capability that part filled and nothing fills now; neither makes the act fail nor changes what it exits with. A start that names the service of such a part alone MUST be refused, naming that command. The reading of the removal, which the operator agrees to, MUST say that the part stays away from every later start and how it comes back, and MUST name each service that stops for want of it and each that loses its way to another. An install of it that is put back leaves what is remembered as it was. The doctor MUST NOT count its absence as a fault. A backup MUST carry the memory of it and a restore MUST bring it back. |
| **ARCH-R388** | The web API's `up` and `switch` actions MUST take `offer`, the name their rehearsal answers for the installs `ARCH-R298` offers, as the yes to those installs, on the terms the command line takes it: an offer that has moved MUST be refused with nothing installed, written or started. Where an install a start names could not be read, its rehearsal and its report MUST name that install with why and MUST answer no `offer`, and the start MUST be refused where an `offer` is carried to it. An `up` naming services MUST take no `offer`. |
| **ARCH-R475** | Where an install `ARCH-R298` offers, or an update `ARCH-R1002` makes, has a service take a shape, the rehearsal of the start or the update MUST name each such service with what the shape gives, and MUST install it only where the operator approved that shape for that service apart from the offer, written `<shape>@<service>`, as `ARCH-R238` holds for any install: agreeing to the offer MUST approve none of them, and an approval naming a shape that no install the start or update offers takes MUST be refused with nothing installed, written or started. A start whose install was not approved MUST be refused with nothing of the form written or started, and a plugin whose update was not approved MUST stay at its copy, each naming the service and why it needs the shape. The command line MUST ask each at a terminal apart from the offer and MUST take each as `--approve <shape>@<service>` on `up`, `switch` and `update stack`; the web API's `switch` and `update` actions, and its `up` where it takes `offer` (`ARCH-R388`), MUST take them as `approved` beside `offer`. |
| **ARCH-R299** | An install of a part the bundle pins `installed` over what this machine already holds of it MUST take the same container name, configuration directory, data and setting, secret and credential names (`ARCH-R273`). Where the engine holds a container of that service, whatever started it, the reading MUST name it among what the install stops (`F6-R8`), it MUST be left as it is until the operator says yes, and the install MUST take it off before it copies or starts anything (`ARCH-R1107`). |
| **ARCH-R471** | An install that is put back (`F6-R5`) MUST leave the part it was installing stopped, whatever ran of it before, and MUST say so with the command that installs it again; the next `up` or `switch` over a form holding it offers its install again (`ARCH-R298`), save for a part the operator removed (`ARCH-R1123`). An update that is put back MUST start the version it replaced only as it restores it, held to every check a start is held to. |
| **ARCH-R300** | lemonfiber MUST trust a plugin as first-party only at the id, the manifest digest and the tree digest its pin names, or, once it is installed, at the three an earlier release's pin of that same id named (`ARCH-R1001`). |
| **ARCH-R301** | A link by name or a choice of filler naming a reserved id MUST reach the first-party service whose `replaces` names it, and the checks that refuse a plugin service an id, port or hostname the running stack holds MUST pass over that service. |
| **ARCH-R394** | Each `[[offered]]` MUST name `id`, `origin`, `revision`, `manifest`, `tree`, `profile` and `last_release`, MAY name `release`, each as a `[[plugin]]` does, and MUST name neither `fills` nor `stage`; no service of it MAY declare `replaces`, every service of it MUST sit in the profile `profile` names, and `[plugin].forms` MUST name exactly the forms whose closure holds it, or every form the bundle declares where that profile is beside (`ARCH-R410`); no id MAY be both a `[[plugin]]` and an `[[offered]]`; and each violation MUST be refused naming the plugin and the field. The build MUST embed every `[[offered]]` pin and its tree in its first-party set as it does a part's, `ARCH-R269`, `ARCH-R300` and `ARCH-R374` MUST hold for it as for a pinned part, and lemonfiber MUST install it only where the operator asks, from that embedded tree, offline: no `up`, `switch`, update or other act MUST install, offer or move it on its own account. |
| **ARCH-R410** | A `[[profile]]` MAY declare `beside = true`, and no `[[form]]` MAY list a beside profile in its `profiles`, each violation refused naming the form and the profile. lemonfiber MUST add every beside profile to a plan only where the forms named, intersected with the configured protocols, leave at least one profile that is not beside, and MUST NOT count a beside profile toward a form's availability or toward whether anything is left to run. |
| **ARCH-R374** | A plugin whose `[plugin].id` a pin names MUST be installed or updated only at that pin's id, manifest and tree digests (`ARCH-R300`), from the tree the build embeds or the signed release the pin names; an install or update of that id from any other source MUST be refused naming the id and saying this build carries it, which undoing an update of it (`F6-R19`) is not: that puts back the copy that was installed here before, held to the digests its record holds; and the checks of the reserved register (`ARCH-R269`) MUST pass over the plugin of that id. |
| **ARCH-R1001** | A build MUST embed, beside its own pins, the id, the manifest digest and the tree digest at which the bundle of each earlier release, from the oldest the build names, pinned every `[[plugin]]` and `[[offered]]`. That list MUST be generated from the bundle at each released tag from that release on, and a check MUST fail where what is committed is not what those tags give, on every change to the list and before a release is cut. An installed plugin whose id this build pins, and whose id, manifest and tree are together one entry of the list, MUST be first-party as one at the pin's own digests is: handed credentials, wired, and kept in its place and its profile. An entry MUST count for nothing else: an install or an update of that id MUST take this build's copy alone (`ARCH-R374`). A copy MUST be withdrawable by id and release with a reason, and a plugin installed at a withdrawn copy MUST be third-party and named by the doctor with that reason. |
| **ARCH-R1002** | A plugin is behind where it is installed, its id is one this build pins, and its manifest or its tree is not the pin's. The rehearsal of `lemonfiber update stack` MUST name each plugin that is behind, with what its new copy would change, and the version it is updated from, and `lemonfiber update stack --confirm` MUST, once its backup is made, update each through the plugin update path from the tree the build embeds. Each update MUST take the confirmed update as its yes, and MUST be journalled as one operation and undone as one unit (`F6-R9`). What a new copy asks the operator to approve that they did not approve for the copy installed MUST be listed apart from the offer and taken as `--approve`, as `ARCH-R475` holds, and without it the plugin MUST stay at its copy. One that stays, or whose new copy does not hold and is put back, MUST be named with why, and MUST NOT keep the update from bringing the others along. Where what holds one back is an account that is not lemonfiber's, what is said of it MUST name the command that takes that account (`ARCH-R1106`) as the way on, and not only the proof that did not hold. An update narrowed to one service MUST bring along only the plugin of that service. |
| **ARCH-R1003** | A part filling `invite.decline` or `request.gate` that is behind MUST instead be updated by the first act that writes the stack's project and leaves the stack running (an `up`, `start`, `restart`, `switch` or start at boot, a confirmed update, a plugin install, update or removal, a choice of filler, a setting set or cleared, or a reset), and by no act that stops the stack, pulls images, watches it, uninstalls it or undoes a change, with no yes of its own, shown by that act's rehearsal and journalled as one operation of its own. It MUST stay behind, and be named with why, where its new copy asks for an approval, or does not hold, where the old one MUST be put back and the act MUST go on, so that no start ends without a guard over it; and it MUST be left to `lemonfiber update stack` where the operator has given its capability another filler. An undo of an update such an act made MUST be refused naming the release that made it. |
| **ARCH-R1004** | While a plugin is behind, `up`, `switch`, a start at boot and the doctor MUST name it, with the release its copy came from where the list of `ARCH-R1001` holds it, and MUST name `lemonfiber update stack` as what brings it along. A plugin being behind MUST NOT fail a start or a check. |

## Related

- [ADR-0046](../../00-overview/decisions/0046-the-stores-are-filled-once-at-the-cutover-and-a-secret-never-enters-the-journal.md) — an assembled part's secrets, and when the environment file is filed
- [lemonfiber](../../30-repos/lemonfiber.md#the-submodule) — the submodule the core embeds the bundle through, and why it is embedded
- [ADR-0002 Profiles and forms](../../00-overview/decisions/0002-profiles-and-forms.md)
- [plugin-manifest](plugin-manifest.md) — what each pinned plugin declares
- [stack-manifest](stack-manifest.md) — the form the bundle is assembled into, and a `--stack-dir` stack's format
- [lemonfiber-plugins](../../30-repos/lemonfiber-plugins.md) — where the bundle lives, and the CI that holds each copy to its origin
- [releasing](../../70-operations/releasing.md) — `OPS-R86`, which plugins the train tags and which it pins by revision alone
- [B1 Forms](../../10-functional/features/b-running/b1-forms.md) · [F9 Capabilities of the bundled services](../../10-functional/features/f-extensibility/f9-bundled-capabilities.md)
