# Contract: `plugin.toml`

**Status:** Accepted

The interface between `lemonfiber` and a plugin. Everything lemonfiber will do
on a plugin's behalf comes from this file; it knows nothing about a plugin that
is not declared here.

**Satisfies:** [F3-R1](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R2](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R8](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R10](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R14](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R23](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R24](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R21](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R22](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F4-R1](../../10-functional/features/f-extensibility/f4-capabilities.md),
[F4-R4](../../10-functional/features/f-extensibility/f4-capabilities.md),
[F4-R14](../../10-functional/features/f-extensibility/f4-capabilities.md),
[F3-R17](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R18](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R31](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R33](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R34](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F3-R35](../../10-functional/features/f-extensibility/f3-stack-manifests.md),
[F1-R9](../../10-functional/features/f-extensibility/f1-customisation.md),
[F10-R12](../../10-functional/features/f-extensibility/f10-authoring.md)

---

## Why this file exists

[ADR-0021](../../00-overview/decisions/0021-a-plugin-is-data-and-lemonfiber-writes-its-container.md)
decided that a plugin is declarative data and that lemonfiber writes its Compose
entry rather than accepting one. This says what that data is.
[ADR-0043](../../00-overview/decisions/0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md)
made that data the one model every Compose entry is written from, the stack's own
services included.

It is a second manifest rather than a use of the first because the two describe
different things. [`stack.toml`](stack-manifest.md) describes **a whole stack** —
its profiles, its forms, and the complete set of services that constitute it. A
plugin describes **one addition to a stack that already exists**, and the
difference is not cosmetic: a fork replaces the stack and is the operator's own
work, unattributed and unjournalled ([F1-R3](../../10-functional/features/f-extensibility/f1-customisation.md));
a plugin is a stranger's work added to a running system, and every one of its
changes has to be attributable and reversible
([F7-R1](../../10-functional/features/f-extensibility/f7-plugin-provenance.md)).
Overloading one file with both verbs would mean a document whose meaning depends
on how it arrived.

## What this version covers

This describes the **additive** plugin: one that adds a service to a stack. That
is the whole of what a plugin is in the version that introduces the format, and
it is deliberately the smallest thing that is genuinely useful — a service that
runs, is health-gated, appears in status, is journalled and can be removed.

Recipes, the hosts they reach, the values they capture and the bundled settings they
override each add a block to this file in the version that introduces them. Every one of
those additions is **additive**: a manifest written against this version stays valid,
which is the property that lets the format get real use before `1.0.0` freezes it.

## File location

`plugin.toml`, at the root of a plugin's source — a git repository or a
directory. One plugin per source; a source declaring two is refused rather than
resolved, because "which one did I install" has no good answer.

## Top-level structure

```toml
schema_version = 1

[plugin]          # identity and provenance
[[service]]       # what runs — one or more
[[claim]]         # a core capability, and the probes that demonstrate it
[[ask]]           # a core capability one of its services asks for
[[wiring]]        # how the stack's own proxy and dashboard reach one service
[[proof]]         # what must hold before it is installed
[[contribution]]  # a row at a published extension point
[[recipe]]        # the ordered calls that configure what it installed (F8)
[[reach]]         # what stops working where a host its recipes reach is refused (G8-R16)
[[secret]]        # every value it will hold (F3-R17)
[[override]]      # every bundled thing it will change (F3-R18)
[requires]        # what the plugin needs of lemonfiber
```

`[[secret]]` and `[[override]]` are filled in by a manifest whose recipes capture
or change anything ([F8](../../10-functional/features/f-extensibility/f8-recipes.md)),
and are absent otherwise. `F3-R17` and `F3-R18` fail validation on an
*undeclared* secret or override, and a format with no place to declare one
cannot enforce that.

## `[plugin]` — identity and provenance

```toml
[plugin]
id          = "plex"
name        = "Plex Media Server"
version     = "1.2.0"
description = "Plays your library on TVs, phones and browsers"
without_it  = "Files on disk, no way to watch them"
upstream    = "https://github.com/plexinc/pms-docker"
license     = "Plex-EULA"
forms       = ["library", "full"]
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | Unique, lowercase. The name it is installed and journalled under. |
| `name` | string | ✔ | Human-facing |
| `version` | string | ✔ | Semver. The plugin's own content version, moved by its author. |
| `description` | string | ✔ | What it does *for the operator*, in the terms [F2-R1](../../10-functional/features/f-extensibility/f2-service-catalogue.md) asks of a bundled service |
| `without_it` | string | ✔ | The consequence of its absence (`F2-R2`) |
| `upstream` | string | ✔ | Project URL, so the operator can judge the thing rather than the wrapper |
| `license` | string | ✔ | SPDX identifier. **Not** required to be OSI-approved — see below. |
| `forms` | array | ✔ | Which forms the service joins. Every entry MUST name a form the stack declares (`ARCH-R96`). The core refuses an empty list, and refuses at install an entry the stack does not declare, naming it. |

`description` and `without_it` are required of a plugin for the same reason they
are required of a bundled service: the catalogue exists to convert an inventory
into a judgement about severity, and a plugin that appears in `lemonfiber ps`
without them puts a name in front of an operator and nothing else.

**The licence is declared but not constrained.** Every bundled service is
OSI-licensed, bar the images lemonfiber builds from its own code, which carry
lemonfiber's own licence, and `F2-R5` fails validation on anything else, because
the bundled set is a curated list this project stands behind. A plugin is not:
the operator chose it. Refusing to install proprietary software on somebody's
own machine would be `F1`'s objection exactly — the tool standing between an operator and
their stack. So the licence is **recorded and shown**, including on the
`lemonfiber plugins` read (`F7-R5`), and the operator decides. A plugin whose
licence is absent is refused; one whose licence is merely not open is installed
and said so.

**There is deliberately no `min_lemonfiber_version`.** `stack.toml` has one, and
a plugin has none on purpose: `F3-R21` requires an unmet requirement to be
refused by naming the capability rather than a version. See
[`[requires]`](#requires--what-the-plugin-needs-of-lemonfiber).

## `[[service]]` — what runs

Each service a plugin runs is declared in the one service model every Compose entry is
written from, in the fields `stack.toml` declares its own services in: the image by
digest, ports, mounts, environment, who it runs as, shapes and what it provides. The
whole of `[[service]]` is on [its own page](plugin-manifest-service.md).

## What lemonfiber writes

A plugin's service gets **its own profile**, named for the plugin, which is
added to the closure of each form the plugin declared (`ARCH-R96`). Its own
profile rather than an existing one, because a profile is the unit that starts
and stops together, and a stranger's service joining `tv` would mean
`lemonfiber up tv` could no longer be described without naming what is installed.

The core writes that profile as `plugin-<id>` and adds it to the closure of each form
the manifest names, so `lemonfiber up <form>` starts it beside that form's own profiles,
and naming no form starts every plugin that names a form the stack declares. An install
proves the plugin alone, starting its services by themselves; where none of its forms
is running, they are stopped again once it is installed, and the plugin waits until one
of its forms is started. A removal takes them down alone. A form the stack stops
declaring after the install is named in the plan of every start, with the plugin that
names it, and a plugin that names no other declared form does not start.

A first-party plugin's services sit in the profile the [bundle](bundle.md) assigns it
instead, assembled or installed, so a part keeps the profile it has as a stack service
and `lemonfiber up tv` starts the parts it always started (`ARCH-R96`). The manifest
names no profile either way: a substitute and the part it stands in for are declared in
the same vocabulary, and only the bundle places a part.

From the declarations of every service, the stack's and every plugin's, lemonfiber
generates one Compose project (`ARCH-R224`). Nothing in it is read from a file somebody
wrote: there is no fragment, no shared template and no overlay. For the Plex
declaration above, the entry is:

```yaml
plex:
  image: docker.io/plexinc/pms-docker@sha256:4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945
  profiles: [plugin-plex]
  restart: unless-stopped
  environment:
    TZ: ${TZ}
    PLEX_CLAIM: ""
  ports: ["${LAN_BIND}:32400:32400"]
  volumes:
    - ${DATA_ROOT}:/data
    - ./config/plex:/config
    - ./config/plex/transcode:/transcode
  security_opt: ["no-new-privileges:true"]
  cap_drop: [ALL]
  cap_add: [CHOWN, DAC_OVERRIDE, FOWNER, SETGID, SETUID, KILL]
  devices: ["/dev/dri:/dev/dri"]
  group_add: ["${RENDER_GID}"]
  pids_limit: 1024
```

Every line comes from one place:

| Line | From |
|------|------|
| `image` | `image` joined to `digest`; the tag is never written |
| `profiles` | The profile the bundle assigns a first-party plugin, `plugin-<id>` for any other, or a stack service's own `profile` |
| `restart`, `TZ` | Every entry alike |
| `PUID`, `PGID`, `user` | [`user_mode`](plugin-manifest-service.md#who-it-runs-as-and-how-tightly-it-is-held) |
| The rest of `environment` | [`env`](plugin-manifest-service-environment.md#environment--four-kinds-of-value), every value literal |
| `env_file` | The service's own secrets file, where `env` names a `secret` |
| `ports` | `port`, `listens` and `publish`, on the interface the tier renders, and the contract port on loopback; for a service taking `via`, on its filler's entry, and for a fenced service, on its fence's |
| `volumes` | The data mount where `takes_data`, from the [storage setting](#the-data-root--one-setting-every-data-mount); the configuration directory at `config_path`; each `mount` |
| `tmpfs` | `tmpfs` |
| `command` | `args`, each a literal (`ARCH-R407`) |
| `hostname` | `container_hostname`, a literal (`ARCH-R427`) |
| `extra_hosts` | `host.docker.internal` as the engine's host gateway, for a service speaking a capability whose contract has an `events` operation (`library.curate`, `media.serve`), which tells the core what happened there, and for a filler of `metrics.render`, which reads the core's metrics store, and for no other service (`ARCH-R409`, `ARCH-R548`) |
| `security_opt`, `cap_drop`, `cap_add`, `pids_limit`, `read_only` | `posture`, with what the shape adds |
| `mem_limit` | `mem_limit_mib` |
| `devices`, `group_add` | `shape` |
| `network_mode`, `depends_on`, `healthcheck` | [`network.via`](plugin-manifest-service-network.md#inside-another-services-network--networkvia) and [`network.fenced`](plugin-manifest-service-network.md#fenced-from-every-private-address--networkfenced); `depends_on` also each joined sibling a service waits for, and `healthcheck` a `command` [`health`](stack-manifest.md#health) in exec form (`ARCH-R952`) |
| `networks` | [Derived](#the-networks), never declared |

The only substitutions an entry carries are the variables lemonfiber writes itself: the
interface a tier renders, the data root, the operator's uid and gid, the time zone and
the render group. Everything a manifest supplied is written as a literal.

That is the whole of it. There is no field in `plugin.toml` that adds a line outside
that table, which is what makes "what can this service reach" answerable from the
format rather than from the instance; only the operator's own overlay changes it, and
it is shown as unvetted wherever it does.

The project is lemonfiber's output, not a file to edit: a service changes by changing
its manifest. An edit made to the generated project is a locally modified materialised
file, detected by content and never overwritten without a diff and confirmation
(`F1-R4`).

### The operator's overlay

An operator whose service needs something the model cannot say writes it in an overlay
of their own: one Compose file on their own machine, `overlay.yml` in lemonfiber's
configuration directory, which lemonfiber merges last, over the project it generated
(`ARCH-R252`). Its place is fixed rather than a setting: no key names a second file or
moves this one.
This is the escape hatch ADR-0021 §6 described, kept on the same terms: it is the
operator taking responsibility for their own machine with their eyes open, and never a
route a manifest can take on anybody's behalf.

- **It is never a plugin's.** No manifest, catalogue entry or bundle supplies one, and
  nothing lemonfiber installs writes to it (`ARCH-R85`). lemonfiber writes none of its
  own either: what standing beside an existing setup changes, its alternative ports, is
  an input the generator writes the published ports from
  ([A5](../../10-functional/features/a-getting-started/a5-migration.md)).
- **It is unvetted, and said so.** The doctor and every rehearsal name the overlay and
  each service it changes as unvetted, because nothing in it was held to the model.
- **It is journalled.** A change to it is recorded by content when lemonfiber next writes
  or starts the project, so what the machine ran is answerable afterwards.

lemonfiber also writes the stack's own wiring for a plugin's service, from the same
declaration and by the same argument — a plugin that supplies no Compose entry supplies
no proxy stanza and no dashboard entry either, and gets both written for it. The proxy
reaches a service at its `listens` port. For a `lan` or `proxied` service:

```caddyfile
comics.{$DOMAIN} {
    reverse_proxy plex:32400
}
```

```yaml
- Library:
    - Plex:
        href: http://{{HOMEPAGE_VAR_LAN_HOST}}:32400
        description: Plays your library on TVs, phones and browsers
```

A `loopback` service gets no proxy stanza — that is the bundled policy holding
rather than a limitation of the format. **It still gets a dashboard entry**, with
its `href` rendered from the tier rather than from the LAN host: the bundled
stack puts nine of them on Homepage today, Prowlarr and NZBHydra2 among them, and
a plugin's service is on the same terms as a bundled one in the same tier.

The tier decides the route and nothing else. Refusing the whole wiring for a
loopback service would refuse something lemonfiber accepts, which is why
`a_loopback_service_may_be_given_a_dashboard_group` passes and why the refusal
that does exist is narrower than this paragraph once said: a `loopback` service
given a `wiring.hostname` is refused, naming the service and the tier.

### The data root — one setting, every data mount

The data mount is written from one operator setting, the same for every service that
takes data: the `lemonfiber config` key `DATA_ROOT` (`ARCH-R240`). Its value says which
of the two it is:

| `DATA_ROOT` | The data mount |
|-------------|----------------|
| An absolute host path, a bind | That path, bound at `/data` |
| A path relative to the stack directory that stays inside it, a bind | That path within the stack directory, bound at `/data` |
| Unset | `./data` within the stack directory, bound at `/data` |
| `nfs://<server>/<export>`, an NFS export | One NFS volume the project shares, mounted at `/data`, with mount options lemonfiber fixes |

[ADR-0006](../../00-overview/decisions/0006-single-data-mount.md)'s rule holds by
construction: each service has one data mount and no second to declare, and the
setting decides where it comes from, never how many there are. The setting is a
location, not a storage mode: what that location can do is still found by making a
hardlink there (`C5-R2`).

A relative path is read from the stack directory, and one that leaves it or names the
stack directory itself is refused, naming it. The server is a host name or an address and the export an absolute path. Either is
refused, naming it, where it holds a comma, whitespace or anything else that would
change the mount options written. There is no overlay: a service added later takes the
same mount, which a hand-kept list of the services that take data did not guarantee.

An NFS export is not a path on this machine, so the doctor reports the storage mode as
`nas` and says the checks that read a host path (whether a hardlink can be made, the
space left, whether the location is present) are not run here rather than reporting
them as passed ([C5](../../10-functional/features/c-trust/c5-storage.md)).

### The networks

Every network in the project, and every service's place on it, is derived by lemonfiber from the settled asks
between capabilities, the stack's links by name and the pass service's one network (`ARCH-R241`). There is no
shared default network: two services share a network only where one of the rules below joins them, so every link
is one the wiring states. No manifest, first-party or third-party, names a network, a subnet or an address, and
none has a field in which to.

- **An ask is a network.** Each settled ask is a network of its own, joining the asking
  service and the service the ask reaches — the adapter, or the upstream where the ask is
  `native` or is of `dashboard.show` — with no route off the host. A link by name joins the service whose id it
  names: where a part has moved in place, the first-party service holding that reserved
  id (`ARCH-R301`), and never a service filling the same capability under another id
  (`ARCH-R242`).
- **A hostname and a status check are asks.** A service the proxy routes a hostname to asks `proxy.front`, and one
  whose dashboard entry is given a check asks `dashboard.show`. That network holds the page and the one service, not
  the page's adapter: the page asks each service it shows, and they gain no path to each other (`ARCH-R242`).
- **An adapter and its upstream are a private network.** Every adapter and the service
  it `fronts` share a network nothing else joins, with no route off the host. The core
  reaches the adapter at its contract port, published on the loopback interface, which
  is the third member `F14-R5` names (`ARCH-R243`).
- **A plugin's joined siblings are a private network.** Every service of a plugin that
  declares `joins`, and every service one names, share one network nothing else joins,
  with no route off the host (`ARCH-R917`).
- **A service's own network.** A service that publishes a port, or that is not confined,
  is on one network of its own carrying its ports and its route off the host. Where it is
  confined, that network translates no address off the host, and a confined service
  publishing nothing has none. A confined service publishing a port runs behind a fence
  holding the rules of a service held inside the stack, since its network still routes
  off the host through its gateway, so its port answers and it cannot reach out
  (`ARCH-R243`). A joined sibling, a service another of its plugin names in `joins`, has
  no network of its own, whatever its posture, and so no route off the host on any
  network: it publishes nothing and is on its plugin's network alone (`ARCH-R918`).
- **A service declaring `egress`** has no network of its own and no route off the host on
  any network, whatever its posture. Nothing of it is published on the host: the stack's
  proxy reaches it over the network of its `proxy.front` ask, and where the stack runs no
  proxy nobody does. The proxy answers it by its name where a domain is recorded, and, at
  the `lan` tier, on the household network at the port the service declares, which the
  proxy publishes in its place, answered by no name over plain HTTP (`ARCH-R520`); one at
  the `proxied` tier is reached by its name alone (`ARCH-R408`). The egress service lemonfiber writes beside it, while the hosts it would carry name at
  least one, is on a network of its own that translates addresses off the host, and on one
  network joining it and that service, with no route off the host, and on no other
  (`ARCH-R498`); while they name none there is no egress service, and the service has no
  route off the machine at all. While there is one, the service is pointed at it: lemonfiber hands it `HTTPS_PROXY` at the egress and a `NO_PROXY` naming
  the stack's own hosts, and a plugin whose application reads no such variable seeds the
  application's own proxy setting at the same address (`ARCH-R522`).
- **A service taking `via`** has no network: it is inside its filler's, and an ask it
  fills joins the service it is inside.
- **A fenced service** has no network either: its fence holds the networks it would have
  had, and every ask it makes or fills joins the fence (`ARCH-R363`). So does a service
  held inside the stack by `network.internal`, whose fence passes only what is inside
  those networks (`ARCH-R435`). Where `network.internal` names a setting, that holds while
  the setting is `on`, and the service is on networks of its own while it is `off`
  (`ARCH-R995`).
- **The pass service and the guard.** The core's pass service, where the guard asks about
  a live-stream pass (`ARCH-R291`), is on one network, which joins it and the
  `stream.guard` filler and nothing else, with no route off the host (`ARCH-R312`).

So a link the stack relies on is one its wiring states. Two the shipped stack made over
its shared network and never wrote down are asks: Prowlarr asks `indexer.proxy` of the
service that gets past an indexer's bot protection, and Bindery asks `download.usenet`
and `download.torrent` of the download clients, as the other curators do.

**Two addresses are fixed, because two trust decisions rest on them.** The media server
believes which client a request came from only where the guarded door says so, and the
door believes it only where the proxy says so. So lemonfiber fixes the address of the
`stream.guard` filler on the network of its ask of `media.serve`, and the addresses of it
and of the `proxy.front` filler on the network of its ask of `proxy.front`, each from a
subnet lemonfiber holds in which the engine assigns no other address. It tells the media
server the guard's address as the one proxy it trusts, and the guard the proxy's
(`ARCH-R244`).

**Every network names its subnet.** An engine draws a network that names none from its
own address pools, and a default install holds about thirty, fewer than one stack's
asks come to. So lemonfiber gives each network a `/29` of `10.80.0.0/16`, none inside
the two fixed subnets. A network the engine already holds for the project keeps the subnet
it holds there while that subnet is still such a `/29` and no other network keeps it, and
only a network the engine does not hold so is given one: the first free from a `/29`
chosen from its name. So networks coming or going move no network the engine holds,
and create none of them again, nor any container on one (`ARCH-R310`).

**lemonfiber creates every network itself.** Before a start runs anything, lemonfiber
creates each of the project's networks through the engine, under the name
`<project>_<network>`, labelled with the project and the network's name, with the subnet,
the range handed out, and whether it is internal and translates addresses, as the project
derives them. It writes each into the project as an existing network, which the program
running the project starts services on and never creates, so one model of the networks
serves every engine lemonfiber runs on. It reads each network's subnet and gateway back from
the engine. A network the engine already holds under that name, with those labels and that
shape, is kept as it is with every container on it, whichever program created it, so a
stack whose networks Compose created keeps them on its first start after an upgrade. One
held there in any other shape is disconnected from everything on it, taken away and created
again. lemonfiber decides which containers a start creates again, and the program running
the project creates only those that are missing: a container is created again where its
service's entry in the project, apart from the networks it joins, differs from the one it
was created from, which lemonfiber labels it with as a digest, or where it was on a network
created again. Every other running container is connected to each network its service
joins and disconnected from each it no longer joins, so installing a plugin that adds a
network to a running service restarts none. A start waits for each service it created
again to answer before it reports. lemonfiber takes away every network
of the project when the whole stack is taken down, and each one the project no longer
declares (`ARCH-R439`).

A container can be left behind the same way: the project stops declaring a service and the
engine goes on running it. A start takes away those lemonfiber writes itself and that hold
no data, an egress, a fence and the pass service (`ARCH-R439`). Any other may hold something
its owner wants, so `up` and the doctor name it with the command that removes it, and the
network it runs on is left to it (`ARCH-R1006`).

**lemonfiber makes every directory it mounts.** The engine makes a bind mount's missing
source itself, as its own user, so a directory it makes beneath the stack is one lemonfiber
can no longer write into. Before every start, where it looks for links on the way to each
mount source (`ARCH-R355`), lemonfiber makes each source under `./config` and `./mounts`
that is not there, as the user it runs as, journalled so a reversal takes it away, and
leaves one that is there as it stands, since the service it is mounted into may own it.
`./config`, `./mounts` and the directories under them on the way to a source are
lemonfiber's own: where one belongs to another user the start is refused as `LIFE-17`,
naming it, rather than leaving the next install unable to write beside it (`ARCH-R981`).

**One machine runs one stack.** A subnet is derived from the network's name alone, and the
two fixed subnets are the same in every project, so a second project on the machine names
the subnets the first holds and the engine refuses its networks. That is a limit lemonfiber
keeps rather than a fault: one machine runs one lemonfiber stack
([ADR-0052](../../00-overview/decisions/0052-a-curators-downloads-complete-into-one-folder-and-the-core-tells-each-part-what-it-holds.md)).

A plugin's service is placed by the same rules: a filler of an ask is on the network
that ask derives, whatever installed it, so a stand-in is reached over exactly the
networks the part it replaced was reached over and gains a route to nothing else
(`F9-R6`). Choosing which service fills an ask moves what that ask's network joins, so
the choice regenerates the project in the same journalled change as the setting, and a
choice and the reach it grants move together (`ARCH-R245`).

## `[[claim]]` — the probes a core name is demonstrated by

```toml
[[claim]]
capability = "media.serve"

[[claim.probe]]
id      = "guarded"
request = { method = "GET", path = "/api/v1/series" }
expect  = { status = 401 }
fixture = "fixtures/media-serve-guarded.json"

[[claim.probe]]
id      = "catalogue"
request = { method = "GET", path = "/api/v1/series" }
expect  = { status = 200, json_has_keys = ["content", "totalElements"] }
fixture = "fixtures/media-serve-catalogue.json"
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `capability` | string | ✔ | A core name, which MUST also appear in the service's `provides` |
| `probe[].id` | string | ✔ | Names a probe the capability declares. Every one of them, exactly once. |
| `probe[].request` | table | ✔ unless `run` | `method`, `path`, and optionally `accept` and `varies` — on this plugin's own service. See [what a request may ask for](#what-a-request-may-ask-for). |
| `probe[].run` | table | ✔ for a run probe | `args` and optionally `timeout_s`, as a [proof's run](plugin-manifest-proof.md#a-proof-that-runs-the-images-own-program). Only where the vocabulary declares the probe a run, which it does for `quality.sync` alone; exactly one of this and `request`. |
| `probe[].expect` | table | ✔ | What the answer must be. Within what the probe permits — see below. |
| `probe[].fixture` | string | ✔ | The recorded response. Required here where it is optional on a proof: a claim nobody can demonstrate without owning the service is a claim the catalogue's CI cannot check (`F5-R13`). |

**The vocabulary owns what must be shown; this owns where to ask.** A capability
is one contract with many claimants, each answering at a path of its own, so the
published probe declares the question, the statuses that answer it, and whether a
credential is needed — and the binding declares the method, the path and the
recorded response. A binding that leaves a probe unbound, names one the
capability does not declare, or carries an expectation weaker than the probe
requires is refused naming the probe (`ARCH-R109`).

**No service an adapter fronts is asked as the operator.** lemonfiber asks such a service
nothing itself: the credentials it holds for it are the ones it mints, and those reach
the adapter through `upstream.json` and nothing else of lemonfiber's, so a probe whose
vocabulary entry says `credential = "operator"` has no credential to be asked with. A
claim whose capability such a service provides, binding such a probe, is refused, naming
the probe and the adapter. What the probe would check is checked through the adapter
instead: its contract's conformance cases ask the adapter with its key (`ARCH-R302`).

`provides` and this are a declaration and its evidence rather than two lists. A
core name in `provides` with no claim is refused; a claim whose capability is not
in `provides` is refused; both name the other half.

A namespaced capability gets no claim block and cannot have one. There is no
published contract for it to satisfy — that is what *inert* means — and the
plugin's own `[[proof]]` entries are where it says what it can nevertheless
demonstrate.

## `[[ask]]` — what a plugin's service asks for

```toml
[[ask]]
service     = "subfinder"       # optional where the plugin declares one service
capability  = "library.curate"
each        = true              # every service that fills it, not one
media_types = ["tv", "movies"]  # only the fillers that file one of these
```

| Field | Type | Req | Meaning |
|---|---|---|---|
| `service` | string | | The plugin's own service that asks. Required where the plugin declares more than one service |
| `capability` | string | ✔ | A core name the published vocabulary carries |
| `each` | bool | | `true` to reach every service that fills it. Default `false`: one filler, settled by the operator's choice or the stack's own (`F14-R23`) |
| `native` | string or array | | The upstream's own API the service talks in, as the upstream declares it in its `native`, or a list of APIs it talks in any of (`["jellyfin", "emby", "plex"]`). The ask then reaches the upstream the filler's adapter `fronts` rather than the adapter, where that upstream declares the API or one of the list (`ARCH-R253`) |
| `media_types` | array | | The media, in `stack.toml`'s vocabulary, the service asks a filler of. The ask then reaches only the fillers that file at least one of them, an adapter by the `media_types` of the upstream it `fronts` (`F14-R22`). Default: every filler, whatever it files |

The bundle's [`[[wiring]]`](bundle.md#wiring--a-choice-of-filler-or-a-link-by-name) has
`filled_by`, `to` and `why`; an ask has none of them. A link by name is the exception the
bundle or the operator makes (`F4-R12`), and a manifest has nowhere to write one
(`F14-R22`).

## `[[wiring]]` — how the stack's own services reach one service

How the stack's own proxy and dashboard reach one of a plugin's services, its host name
and its dashboard entry. The whole of `[[wiring]]` is on [its own
page](plugin-manifest-wiring.md).

### What a request may ask for

A request is `method`, `path`, and — where the service needs asking — `accept`; where
its answer holds a value the service makes afresh on every run, `varies` names it.

```toml
request = { method = "GET", path = "/identity", accept = "application/json" }
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `method` | string | ✔ | |
| `path` | string | ✔ | On the service being asked. |
| `accept` | string | | One media type, sent as the request's `Accept` header. |
| `varies` | table | | Each place in the answer whose value the service makes afresh on every run, a JSON Pointer into the answer's JSON, to the shape that value is held to: an RE2 pattern matched against the whole value, a string or a number's JSON text. Never sent. |

**Why there is a field at all.** A service that answers XML unless a caller asks
for JSON cannot satisfy a capability whose probe requires a JSON assertion, and
before this there was nowhere to ask. Measured against
`plexinc/pms-docker@sha256:e0ab2739…`, the same path in the same second:

```
GET /identity                          GET /identity  (Accept: application/json)
Content-Type: text/xml;charset=utf-8   Content-Type: application/json
<MediaContainer size="0" …/>           {"MediaContainer":{"size":0, …}}
```

**Why it is one field and not a header map, which is the part worth reading
twice.** A probe declares who it is asked as, and `credential = "none"` on every
`guarded` probe has meant what it says partly because a manifest could present
nothing. A map of headers would turn that into a convention somebody has to
enforce, and it could not be enforced: a service may name its credential header
whatever it likes — `X-Plex-Token`, `X-Api-Key`, something nobody has seen — so
no list of refused names is ever closed. One named field keeps it a property of
the format instead. **A probe still cannot present a credential, because there
is nowhere to write one.** A plugin's own proof may send `headers` from a closed list
of named non-credential headers the core holds, and nothing else
([a proof may send a named header](plugin-manifest-proof.md#a-proof-may-send-a-named-header)).

A recipe's `[[recipe.step]].call` does carry a `headers` table, and the
asymmetry is deliberate rather than an oversight. A recipe runs with lemonfiber's
own authority, exists in order to carry a captured value to a destination, and
every flow it could produce is declared as a `[[recipe.pair]]` and checked before
a call is made. A probe has no such analysis and gates an install.

`accept` is **one** media type: `type/subtype`, optionally followed by
`; name=value` parameters. A list is refused — which representation came back
would then be the service's choice, and a recording is of one answer. A wildcard
is refused — it asks for nothing in particular, which is what a request with no
`accept` already says and says more plainly. What a media type may carry is
letters, digits and ``!#$%&'+-.^_`|~``; anything that would have to be quoted on
the wire is refused, because a value needing quoting is one a reviewer cannot
read as what arrives.

**`varies` names a value, never a shape.** A Plex server answers `/identity` with a
`machineIdentifier` of 40 hexadecimal digits it makes afresh on every run, so a
recording holding it would never be taken the same way twice:

```toml
request = { method = "GET", path = "/identity", accept = "application/json", varies = { "/MediaContainer/machineIdentifier" = "[0-9a-f]{40}" } }
```

`lemonfiber plugin record --check` holds the value at that one place to that shape and every
other value to exactly what was recorded; [what a recording is](plugin-manifest-proof.md#what-a-recording-is)
says how, and which places and shapes a request may name (`ARCH-R285`, `ARCH-R955`).

A credential an upstream makes afresh, as Trackarr makes each account's key, is a place of
the same kind, but its contract names it rather than the manifest: the operation publishes
each place its answer holds one as `x-lemonfiber-secret` (`ARCH-R327`). A recording writes
`<redacted>` there, and `--check` holds the place to a string that is not empty and nothing
more, so the place excuses the value of a credential and never a missing one, a value of
another type or a difference anywhere else. A recording that holds the credential written
out at that place is refused, naming the place and never the value (`ARCH-R983`).

## `[[proof]]` — what must hold before it is installed

A plugin declares the checks that must hold before it is installed: each a request, or a
run of the image's own program where the service answers none, what the answer is
expected to be, and the recording it is proved against. The whole of
`[[proof]]` is on [its own page](plugin-manifest-proof.md).

## `[[contribution]]` — a row in a register lemonfiber already runs

```toml
[[contribution]]
at        = "doctor.check"
id        = "komga:claimed"
title     = "Komga has an administrator, so nobody else can become one"
category  = "services"
request   = { method = "GET", path = "/api/v1/claim" }
expect    = { status = 200, json = { isClaimed = true } }
fixture   = "fixtures/api-v1-claim-claimed.json"
timeout_s = 10
why       = "An unclaimed Komga hands administrator to whoever asks first."

[[contribution]]
at     = "doctor.remedy"
id     = "komga:claim-it"
for    = "komga:claimed"
action = "Open Komga and create the administrator account"
why    = "Until somebody does, the first caller on the household network becomes it."
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `at` | string | ✔ | A point [`extension-points.json`](extension-points.md) publishes. One this build does not is refused by name, with the ones that exist. |
| `id` | string | ✔ | `<plugin-id>:<name>`. Namespaced, always (`F4-R16`). |
| … | | | Everything else is the row that point declares, and nothing else |

The fields are not enumerated here, and deliberately: the row belongs to the
point and the point is published, so restating it would be a second description
of a format that already has one — `F10-R2`'s objection, one level down. What is
fixed here is that a contribution is declared **in this block and nowhere else**,
and that it carries exactly the row its point declares.

What that buys is the property `F3-R26` is written for: nothing new evaluates a
contribution. The doctor already runs checks independently, bounds each one,
keeps `unverified` distinct from `pass`, and carries a remedy on anything that
does not pass. A contributed check is another row in that register, run on
exactly those terms and attributed to its plugin wherever it appears.

Every check carries at least one remedy (`F3-R34`). A check that can say
something is wrong and nothing about what to do has moved the work to the
operator rather than done it, and `C1-R2` has no exemption for a contributed
finding.

The row's `service` field is what a check names where the plugin declares more
than one, and it is required there: *the plugin's own service* is the default
and has no referent once there are two. A remedy asks nothing and names nothing.

**Contributing is a capability a manifest asks for by name.** Each published
point names the one a contribution there requires
([extension-points](extension-points.md#a-point-names-the-capability-it-is-taken-at)),
and a manifest carrying a contribution without asking for it is refused by naming
that capability — the same rule `recipe.run` gets below, and for the same reason:
a build that read a row it could not run and dropped it would install a plugin
whose declared behaviour is wider than its actual one.

## `[[recipe]]` — ordered calls, bounded by reading

A plugin may declare ordered calls that configure what it installed, each bounded by
what it reads, and run only when asked for by name. The whole of `[[recipe]]` is on [its
own page](plugin-manifest-recipe.md).

## `[[reach]]` — what refusing a host stops

```toml
[[reach]]
host  = "api.example.com"
stops = "New comics arrive without their covers."
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `host` | string | ✔ | A host outside the stack that one of the plugin's recipes calls or carries a value to, as `call.to` or `pair.to` writes it. |
| `stops` | string | ✔ | What stops working where the operator refuses that host, in one line, in the terms the operator reads. |

Each host outside the stack that a plugin's recipes reach is a request lemonfiber makes
on the plugin's behalf, and each is refused by itself, under the setting
`plugin.<id>.reach.<host>` (`G8-R16`). Its entry in the account of what leaves the
machine carries whether it is allowed, that setting, and what refusing it costs. The
core works the cost out from the recipes: every step that calls the host, and every step
that reads a value one of those steps captured or is guarded on one, by recipe and step.
Where a `[[reach]]` names the host, its `stops` leads the cost, in the author's words,
and the steps follow it. A `[[reach]]` is optional, because the steps are always stated.

A `[[reach]]` naming a host no recipe reaches, and two naming one host, are each refused
by name.

## `[[secret]]` and `[[override]]` — declared before they are held

A plugin declares every secret it holds, the ones lemonfiber mints for its own service
included, and every bundled thing it changes, before it holds or changes either. The
whole of `[[secret]]` and `[[override]]` is on [its own page](plugin-manifest-secret.md).

## `[requires]` — what the plugin needs of lemonfiber

```toml
[requires]
capabilities = ["service.add", "service.health.http"]
```

A plugin names what it needs. lemonfiber answers from the same set
`GET /api/capabilities` serves (`ARCH-R78`), and an unmet requirement is refused
by naming the capability, never by naming a version (`F3-R21`, `F6-R10`).

This is the companion's problem in a different costume, and it gets the same
answer for the same reason: a plugin written a year ago against a stack it has
never met keeps working for exactly as long as the things it actually uses still
exist, and when it stops working the message says which thing went. A version
number cannot say that, because it conflates "older" with "missing something you
needed".

## Reading a declaration lemonfiber does not recognise

**Unknown names are tolerated when reading an answer and refused when reading an
instruction.** The two rules point in opposite directions, deliberately, and
conflating them opens a hole:

| Reading | Rule | Why |
|---------|------|-----|
| A client reading the capability set a stack **offers** | `ARCH-R81` — MUST treat an unrecognised name as one it does not understand, and MUST NOT refuse the payload for containing it | The stack is describing itself. A newer stack knowing more words is normal, and refusing the whole answer over one of them turns every upgrade into an outage. |
| lemonfiber reading what a plugin **asks for** | `ARCH-R91` — MUST refuse, naming what was not recognised | The plugin is issuing instructions. Ignoring one you do not understand means a plugin's declaration is silently narrower than its behaviour — and since the declaration is the entire basis for saying what a plugin may do, a tolerated unknown is undetected reach. |

`ARCH-R81` reads as a general forward-compatibility principle, and it is one —
for answers. Applied to manifests it would mean a plugin could carry a field
this lemonfiber does not implement, have it skipped, and be installed on the
strength of a declaration that did not describe it.

Refusal is not the same as a parse failure, which is the distinction `F4-R14`
draws. An unrecognised field or value is named, alongside what was available,
and it is reported with every other violation in the same pass — not raised as
the first error a deserialiser happened to reach.

## The published schema

The schema is **generated from the types lemonfiber deserialises**, published
with every release, and never hand-written. This is
[ADR-0014](../../00-overview/decisions/0014-one-generated-contract-for-every-sdk.md)'s
principle applied a second time, and for its stated reason: *a schema that is
written is a claim about the server; a schema that is generated is a description
of it.*

A hand-written plugin schema would be a second description of this contract that
can disagree with the parser, and the disagreement would surface as a plugin
that validates in an author's editor and is refused on an operator's machine.

Publication is what makes authoring ordinary. A JSON Schema published at a
stable location gives completion, inline validation and hover documentation in
any editor that speaks it, in any language, with nothing to install and nothing
to keep in step. It is a better instrument than a library for the same job, and
there is only one of it.

## Validation

Every violation is reported in one pass, each naming its location, and a manifest that
fails any rule is refused outright. The rules and what each refusal names are on
[their own page](plugin-manifest-validation.md).

## Compatibility

`schema_version` is a monotonic integer naming the format generation, as it is
for [`stack.toml`](versioning.md). The **supported window is not the same**, and
the difference is the point.

`stack.toml`'s window is the current generation and one predecessor, which buys
a fork's maintainer one release cycle of overlap. That is the right trade for a
fork: one person, actively tracking, who will bump. It is the wrong trade for a
plugin ecosystem, where most authors are not watching and a plugin that was
finished is not abandoned. A two-generation window would quietly delete the long
tail of the catalogue at every second schema bump, and the operator's experience
of that is not "this plugin is old" but "my media server stopped".

So a plugin manifest generation is supported until it is **deprecated by
announcement and then removed**, never merely by being overtaken. In practice
the format is expected to stop moving well before the pressure arrives:
`schema_version` changes in place until the first release candidate
([versioning](versioning.md#before-the-first-release-candidate)), and everything
this version leaves for later is additive by design.

Capability negotiation carries what the window does not. A manifest that still
parses but asks for something that has gone is refused by naming the thing
(`ARCH-R90`) — which is the honest failure, and a different failure from being
unreadable.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R83** | A plugin MUST be described by a single `plugin.toml` at the root of its source, and lemonfiber MUST act on nothing about a plugin that is not declared there. |
| **ARCH-R84** | A plugin's service MUST be declared in the stack manifest's service vocabulary restricted to the fields this contract permits, and a field outside that set MUST be refused by name rather than ignored. |
| **ARCH-R85** | lemonfiber MUST generate the Compose entry for a plugin's service, and MUST NOT accept a Compose fragment, overlay, patch or merge key from a plugin. |
| **ARCH-R86** | *Superseded by [ARCH-R224](plugin-manifest.md) and [ARCH-R227](plugin-manifest.md): every entry is written from the one model and extends no template, and a service mounts its own configuration directory and paths from its own mount tree besides the data mount. The number is not reused.* |
| **ARCH-R87** | *Superseded by [ARCH-R239](plugin-manifest.md): no field reaches the engine's socket, a privileged container, a host namespace, an entrypoint or a command, and a capability, a device or a group comes only from a shape, while `user_mode` and `network.via` are typed fields of the model. The number is not reused.* |
| **ARCH-R88** | *Superseded by [ARCH-R226](plugin-manifest.md): the interface is lemonfiber's from the tier, and the host and container ports are the manifest's. The number is not reused.* |
| **ARCH-R89** | A plugin MUST declare the capabilities it requires of lemonfiber by name, and the manifest MUST NOT carry a minimum lemonfiber version. |
| **ARCH-R90** | An unmet requirement MUST be refused by naming the capability, and MUST NOT be refused by naming a version. |
| **ARCH-R91** | A declaration naming something this lemonfiber does not recognise MUST be refused, naming what was not recognised and what is available, and MUST NOT be ignored, skipped or tolerated. |
| **ARCH-R92** | The plugin manifest schema MUST be generated from the types lemonfiber deserialises, MUST be published with every release, and MUST NOT be hand-written. |
| **ARCH-R93** | Regenerating the published schema MUST produce no diff, and CI MUST fail if it does. |
| **ARCH-R94** | Manifest validation MUST report every violation in one pass, including unrecognised fields, unrecognised values and type faults, each named with its location. |
| **ARCH-R95** | A plugin's image MUST be named by digest, and a manifest naming an image by tag alone MUST be refused. |
| **ARCH-R96** | A first-party plugin's services MUST be placed in the profile the bundle assigns it, whatever its stage; any other plugin's service MUST be placed in a profile of its own, added to the closure of each form the manifest declares; and naming a form the stack does not declare MUST be refused by name. |
| **ARCH-R97** | A service MUST NOT declare a criticality of `critical` unless it declares `shape = "egress-guard"`, whoever wrote the plugin, and one that does MUST be refused naming the value, the shape it needs and the values available without it. |
| **ARCH-R100** | A plugin's service MUST be able to name the path inside its container at which its one configuration directory is mounted; that path MUST be validated as a single absolute path that is neither the root nor within the data root, and naming it MUST NOT change the number of mounts the generated entry carries. |
| **ARCH-R101** | *Superseded by [ARCH-R229](plugin-manifest.md): a service's environment is typed, four kinds of value and nothing else. The number is not reused.* |
| **ARCH-R102** | A plugin's service MUST declare the capabilities it claims in the manifest, a claim outside the published core vocabulary MUST be namespaced with the plugin's id, and a claim naming neither MUST be refused by name. |
| **ARCH-R103** | lemonfiber MUST generate the stack's own proxy and dashboard wiring for a plugin's service from what the manifest declares, on the same terms as a bundled service in the same binding tier, and MUST NOT accept a proxy stanza, dashboard entry or any other wiring fragment from a plugin. |
| **ARCH-R104** | A plugin MUST NOT be able to obtain a proxy hostname for a service bound to loopback, and the binding tier alone MUST decide whether a service is reachable by name. |
| **ARCH-R105** | A plugin's proofs MUST be declarable in the manifest, each naming what it asks and what the answer must be, and a manifest whose every proof constrains only a response status or only an exit status MUST be refused naming those proofs. |
| **ARCH-R116** | A core capability MUST be claimed by a `[[claim]]` block binding every probe the published vocabulary declares for it, the claimed name MUST also appear in the service's `provides`, and either half without the other MUST be refused naming both. |
| **ARCH-R117** | A recipe MUST be declarable in the manifest, and a manifest declaring one MUST name the capability that runs it in `[requires]`; a build not offering that capability MUST refuse the manifest by naming it rather than by parsing the block and skipping it. |
| **ARCH-R120** | A recorded response MUST be one file of readable data carrying the request it recorded and the answer to it, or the run it recorded and its result, and a field outside the published set MUST be refused by name rather than ignored. |
| **ARCH-R121** | A recording MUST name the image it was taken from by digest, that digest MUST be the one the manifest pins for the service being asked, and a recording naming another image MUST be refused rather than run against. |
| **ARCH-R122** | An assertion whose recording is absent, unreadable, or records a request or a run the assertion does not ask MUST be reported unproven, naming the recording, and MUST NOT be reported as passed or as failed. |
| **ARCH-R123** | A request in a manifest MUST be able to name the one representation it asks for, that field MUST hold a single media type and MUST be refused by name where it holds a list, a wildcard or anything else, and the manifest MUST have no field by which a request outside a recipe could carry a credential or any other header. |
| **ARCH-R124** | A recording MUST record the representation its request asked for, and the representation asked for MUST be part of whether a recording is of the request an assertion asks. |
| **ARCH-R125** | An expectation's key-wise constraint MUST take a place in the answer rather than a top-level name, written as a JSON Pointer (RFC 6901) extended with a single-entry list selector this contract defines, a key that does not begin with `/` MUST keep meaning the top-level member of that name, and a key naming no place MUST be refused by name rather than evaluated as a member that is absent. |
| **ARCH-R126** | A plugin MAY declare more than one service; every service id MUST be unique within the manifest, and at most one of a plugin's services MUST declare a given core capability, refused naming the capability and both services. |
| **ARCH-R986** | Every service id, of a plugin manifest's services and of a stack manifest's alike, MUST be one DNS label: 1 to 63 bytes, each an ASCII lowercase letter `a`-`z`, a digit `0`-`9` or a hyphen, the first and the last a letter or a digit, so a leading digit and two hyphens together are allowed. lemonfiber MUST refuse to install a plugin manifest declaring any other service id, as `PLUGIN-3` (`REFUSED`), naming the service; MUST refuse a stack manifest declaring one as it refuses any manifest that parses and breaks the contract, as `STACK-6` (`STACK_INVALID`), naming the service; the checks a plugin's own source is held to before release (`lemonfiber plugin` reading the manifest) MUST refuse it the same way; and a record of what is installed that holds any other service id MUST be refused as one this build did not write, as `PLUGIN-4` (`UNRECORDED`). |
| **ARCH-R555** | A service of a plugin or of the stack MUST NOT take the id `lemonfiber`, or an id written as it is once case and `-` or `_` are set aside. That id names lemonfiber's own log in a log read (`B4-R16`), so a service holding it would have its lines read as lemonfiber's own. A manifest declaring one MUST be refused, naming the service's `id`. |
| **ARCH-R127** | Wiring MUST be declared per service, a manifest declaring more than one service MUST name the service each wiring is about, and a service MUST NOT carry two. |
| **ARCH-R128** | A proof and a contributed check MUST name which of the plugin's services they ask where the plugin declares more than one, and one that does not MUST be refused by name rather than resolved to whichever service is read first. |
| **ARCH-R130** | A `[[proof]]` and a `doctor.check` row MUST be able to carry `expected`, a list of entries each naming a recording, the verdict `fails`, the constraint of its `expect` that fails there (with its place where the constraint is key-wise), and a reason. An entry missing any of them, naming a verdict other than `fails` or a recording that does not exist, naming a constraint or place its assertion's `expect` does not make, or naming a recording another entry of the same assertion names MUST be refused by name, and a `[[claim.probe]]` MUST have no such field. |
| **ARCH-R143** | A recipe step's call to a service of the stack's MUST be said to reach it in the API the installed plugin providing that service declares as its `native`, as declared, and in none where it declares none; lemonfiber MUST NOT publish a set of adapters of its own (`contract/adapters.json`). |
| **ARCH-R144** | A service speaking a contract MUST declare `listens`, the port it answers on inside the stack's network, and lemonfiber MUST reach it at that port, or at its `contract` port where it declares one ([ARCH-R343](plugin-manifest.md)), rather than at its published port or at a port named in lemonfiber's source. |
| **ARCH-R154** | *Superseded by [ARCH-R241](plugin-manifest.md)–[ARCH-R243](plugin-manifest.md): the networks are derived from the settled asks, and no compose file is read for them. The number is not reused.* |
| **ARCH-R155** | *Superseded by [ARCH-R245](plugin-manifest.md): a choice of filler regenerates the one project rather than each plugin's document. The number is not reused.* |
| **ARCH-R216** | A service that speaks a contract MAY name in `fronts` one other service of the same plugin that speaks none, and a manifest where it names itself, a service the plugin does not declare or one that speaks a contract MUST be refused by name; one that names none is its own upstream ([ARCH-R344](plugin-manifest.md)). |
| **ARCH-R221** | `native` MUST be one lowercase word and MUST be declared only on a service another service of the same plugin `fronts`, and a manifest declaring it anywhere else MUST be refused, naming the service. |
| **ARCH-R222** | `replaces` MUST name an id the bundle reserves ([ARCH-R269](bundle.md)), or the plugin's own id where the bundle pins that plugin `offered` ([ARCH-R394](bundle.md)), and MUST equal the id of the service declaring it; that service MAY take the reserved service's id, port and hostname, every other service MUST still be refused any of the three, and a manifest declaring `replaces` anywhere else MUST be refused, naming `service <id>.replaces`. |
| **ARCH-R224** | lemonfiber MUST write the Compose entry of every service it runs, the stack's own and every plugin's, from the one typed service model, as one generated project, and MUST NOT read a Compose file, fragment, template or overlay from the stack or from a plugin. |
| **ARCH-R225** | A first-party plugin's service, a third-party plugin's service and a stack service MUST be declared in the same closed set of container fields, with the same types and the same validation, and whether a plugin is first-party MUST NOT change which of those fields it may declare or how its entry is written. |
| **ARCH-R226** | A service MUST be published at `port` to its `listens` port, or to `port` itself where it declares none, and at each `[[service.publish]]` entry alike, every one on the interface its `bind` tier renders; a port another service publishes MUST be refused, naming the port and both services; and the manifest MUST have no field naming an address or an interface. |
| **ARCH-R227** | A service MAY mount its configuration directory read-only, MAY declare further mounts whose source is a relative path inside its own mount tree, `./mounts/<id>`, which lies apart from its configuration directory, read-only where it says so, and MAY declare `tmpfs` paths; a source that is absolute, holds `..`, interpolates or lies inside another of the service's sources, and a target that is not absolute, is `/`, lies within `/data` on a service that takes data or is another of its mounts' targets, MUST be refused naming the mount, and the manifest MUST have no field by which a mount reaches any other path on the host but an adapter's `shares_config` (`ARCH-R339`) and `rehearsal` (`ARCH-R554`). |
| **ARCH-R355** | Just before the core starts or restarts any service — a start, a restart, a streamed start, a switch before it stops anything, a plugin's install or update and the version an update puts back, each service an update starts, a settings change that recreates services, and a restart the core makes of its own accord — it MUST read the project on disk and look at every mount source the project writes from a configuration directory or a mount tree, `./config/<id>` and `./mounts/<id>`, at every step beneath the project directory without following a link; where the project or any such step is a link it MUST start nothing and refuse with `LIFE-11` (`MOUNT_LINKED`), naming the service and the path. The data root MUST NOT be looked at: it is the operator's own, and a link there is resolved (`C5-R13`). A stop or a removal MUST NOT be refused. A container the core starts to record a plugin's conformance or to lend an adapter MUST be refused, before the engine is asked, where a directory it is handed does not lie beneath the temporary directory or is reached through a link. |
| **ARCH-R980** | A settings change or a secret entered that gives the last value a service held back under `ARCH-R351` waits for MUST start that service, and each service `ARCH-R351` held back with it, only where a form holding it is running: where a service of the project is running, the stack has not been stopped since its last `up`, the forms that `up` named, or every form where it named none, hold the service's profile with the plugins that join them, and the service is not a part an `up` or a `switch` offers to install (`ARCH-R298`). Otherwise it MUST start nothing and MUST say that each such service starts with the next start of a form that holds it, and that start MUST start it as a first start (`ARCH-R982`), owed services among them. A settings change or a secret entered MUST NOT start a stack service standing in for a part the bundle installs that this machine has not installed and has not run: the install `ARCH-R298` offers is the only way that part comes to run. |
| **ARCH-R981** | Each time `ARCH-R355` looks at the mount sources of the project on disk before a start, the core MUST make each source beneath `./config` and `./mounts` that is not there, and every directory missing above it, itself as the user it runs as, through no link and journalled as made so a reversal takes it away, so the container engine never makes one as its own user; it MUST leave a source that is there as it stands, since the service it is mounted into may own it, save one still root's where lemonfiber runs as root ([ARCH-R1019](../platform-matrix.md#requirements)). Where `./config`, `./mounts`, a service's `./mounts/<id>` or a directory between that and a source is not the core's own user's, it MUST start nothing and refuse with `LIFE-17` (`MOUNT_UNOWNED`), naming the service and the directory, and the remedy MUST name handing that directory back to the user lemonfiber runs as. A rehearsal MUST make nothing, and a stop or a removal MUST NOT be refused. |
| **ARCH-R228** | A service's state MUST live under its own configuration directory and its own mount tree, and lemonfiber MUST NOT write a volume the engine keeps for a service, and MUST leave a volume the engine holds from an earlier entry as it is. What such a volume holds is carried over as `ARCH-R1117` says. |
| **ARCH-R229** | A service's environment MUST be declared in `[service.env]`, every value a constant, an operator setting with a default, the URL of a capability's filler, or a declared secret, and nothing else; a value of any other kind, and a manifest naming `TZ`, `PUID` or `PGID` there, MUST be refused naming the variable. |
| **ARCH-R230** | lemonfiber MUST write every constant, every setting's value and every secret so that Compose substitutes nothing in it, and MUST NOT write any value a manifest declares as a reference to the stack's environment file. |
| **ARCH-R231** | A setting MUST be one the core publishes, `domain`, `lan-host`, `timezone` or `locale`, or one in the declaring plugin's own namespace, a stack service's own id for a stack service, and any other MUST be refused naming it; lemonfiber MUST write the operator's value where one is recorded and the declared default otherwise. |
| **ARCH-R232** | `{ url_of = "<capability>" }` MUST name a core capability and MUST be an ask of one filler, narrowed by `files` to the filler that files that medium where it is given, one ask with every other variable or `[[ask]]` of the same service naming that capability and medium, held to every rule an `[[ask]]` is held to and settled, shown and counted as one, and a variable naming a capability its service asks `each` of MUST be refused; lemonfiber MUST write it as the URL of the service the ask reaches at the port that service listens on, and MUST leave the variable out, reporting the ask unfilled, while nothing fills it. |
| **ARCH-R233** | `user_mode` MUST be `image`, `puid-env`, `uid` or a table naming the variables its image reads the ids from (`ARCH-R372`), written respectively as no user, as `PUID` and `PGID` set to the operator's uid and gid, as the operator's uid and gid for the container's user, and as the two named variables set to the operator's uid and gid; a service that speaks a contract or whose posture is `confined` MUST be `uid`, and one that is not MUST be refused naming the service. The operator's uid and gid MUST be, for a service that speaks a contract, those owning the stack directory, and for any other service the operator's `PUID` and `PGID` where each is set and otherwise those owning the stack directory; where the stack directory is owned by root, each MUST be 1000, and where its owner cannot be read, 1000. |
| **ARCH-R372** | A `user_mode` table MUST be `{ uid_env = "<NAME>", gid_env = "<NAME>" }`, two different variables' names, neither `TZ` nor one the service's `env` declares, and anything else MUST be refused naming the service; lemonfiber MUST write the operator's uid into the first and gid into the second, and `puid-env` MUST be written as the table naming `PUID` and `PGID`. |
| **ARCH-R234** | The entry of every service a manifest declares, the stack's own and every plugin's, MUST be written with `posture = "standard"` unless it declares `confined`: gaining no privilege after it starts, holding no kernel capability but `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETGID`, `SETUID`, `KILL` and those its shape adds, and holding at most 1024 processes; a service whose `posture` is `confined` MUST in addition be written with a read-only root, no kernel capability at all and the `uid` user, and a confined service declaring a shape MUST be refused naming the service. |
| **ARCH-R235** | `mem_limit_mib` MUST be written as the container's memory limit, and `memory_mib` MUST be an estimate that is never written as a limit. |
| **ARCH-R236** | `network = { via = "<capability>" }` MUST name a capability from a closed set holding `network.egress-guard` alone and not one the service provides; lemonfiber MUST write the service into the network namespace of the service that fills it, or of the upstream that filler's adapter fronts where an adapter fills it, MUST start that filler first and start the service only once the filler reports healthy, whatever profile the filler sits in, MUST publish the service's ports on the filler's entry on the service's own tier, MUST give the service no network of its own, and MUST settle, show and count it as an ask of that capability. Where that ask settles on no one service, because none fills it, the guard was removed or several fill it and none is chosen, lemonfiber MUST NOT start the service, nor any service inside its network, MUST write it on no network, MUST stop it before a guard it runs inside is taken off, and MUST name it, in the act's answer, `status` and the doctor, as stopped for want of its guard, with the command that brings one; only the operator's choice of torrents without a VPN (`C2-R21`) lets it run without. The reading of an install or an update that would leave that capability contested MUST name each service that stops until somebody chooses, and why, and how to choose. The reading of a removal that stops such a service MUST name what is still coming down in it (`F6-R8`). That order holds only while lemonfiber starts them; the engine starts both at once after a restart of its own. So the service's program MUST NOT run before the network it runs in refuses everything that would leave it other than through the tunnel, whoever starts the containers. lemonfiber MUST write the start of each such service as `fence wait`, followed by the entrypoint the engine reads from the service's own image and then by the `args` its manifest declares (`ARCH-R407`), or by that image's own command where it declares none. `fence wait` is a program of the `fence` image the bundle pins, in a volume of the engine's that holds nothing else, filled from that image, named after its digest and mounted read-only at `/lemonfiber` in the service's container; that mount is lemonfiber's, a manifest can neither ask for it nor name a target inside it. It MUST start nothing until the guard answers on its own port, where its manifest names one, and the kernel itself refuses a packet sent out of each Ethernet interface of that network, over IPv4 and IPv6, a packet that lives for one hop; over IPv6, having no route out of an interface at all counts as a refusal, since an internal network has an address and no way out, while an address the kernel is still trying out does not. It MUST then become the program, with the same process id, user, environment and capabilities. Where that does not come within 60 seconds it MUST end without starting it, and the engine then tries again. While the guard is not healthy such a service is one that waits, not one that keeps restarting (`B2-R26`, `C1-R20`): `status`, a start and the doctor MUST name it as waiting for its guard, naming both, and a start MUST fail on the guard. Once the guard is healthy it is held to `B2-R26` and `C1-R20` as any other. Where the image's own start cannot be read, lemonfiber MUST NOT start the service and MUST say which and why. Where the `fence` image it runs has no `fence wait`, lemonfiber MUST NOT start the service, and MUST say that the image is too old and which command brings a newer one; the bundle MUST NOT pin such an image. The guard's network itself MUST let no packet live beyond this machine from the moment it exists, over IPv4 and, where it has an IPv6 address, over IPv6, until the guard runs the last rules lemonfiber hands it (`ARCH-R1050`), which are what lets them live. Before a start that would write the guard, lemonfiber MUST ask whether the engine's containers take the rule that lets them live, by running the guard's own image once for IPv4 and once for IPv6, each on no network in a throwaway container with no capability but `NET_ADMIN`, with the tool the guard itself would choose. A try that gives no answer MUST be read as not taken. Where they do not take it, lemonfiber MUST write the guard without it, MUST start the service behind `fence wait` alone, and MUST say so in the start's answer and in the doctor, save for a kind of address the guard's network is known to have none of. Once its rules stand, a guard declaring `last_rules` (`ARCH-R1050`) MUST refuse questions to the engine's own resolver, `127.0.0.11`. |
| **ARCH-R1074** | Before it starts a service whose start is written as `fence wait` (`ARCH-R236`), lemonfiber MUST ask the engine whether that service's image leads any mount to `/lemonfiber` by a link. It MUST ask of a container of that image that is created and never started, on no network, and taken away with its volumes after. It MUST ask at every step of `/lemonfiber` itself, of every path lemonfiber mounts in that service, and of every path the image declares as a volume. Where a link at such a step makes a mounted path or a volume land at `/lemonfiber`, beneath it or above it, or where `/lemonfiber` itself is a link, lemonfiber MUST NOT start the service, and MUST decide so before anything is started. An engine that does not answer MUST be read as not shown, never as no link, and the service MUST NOT be started. A path whose link leads elsewhere MUST NOT be refused. An answer MAY be kept for an image named by its digest and the paths asked. The refusal MUST name the service and the path, say that what is mounted there would take the place of the program that holds the service back until its network is closed, that nothing else was stopped and that no setting allows it, and name `lemonfiber plugin remove <plugin>`; a start that leaves the service out MUST say the same in its answer. A service that runs in no other service's network MUST NOT be asked about. A service's own files could hold such a link too, once it has run: a manifest whose service runs inside a guard's network or behind a fence, declared so or for being confined and published, MUST be refused as `PLUGIN-3` when it is read where it mounts anything beneath another path the service can write to: its configuration directory, a mount, the data mount, or the configuration it shares or rehearses in, where none is read-only. The refusal MUST name the field and both paths. |
| **ARCH-R919** | `network = { fronted = true }` MUST be declared only on a service that speaks `network.egress-guard` and `fronts` a service taking the `egress-guard` shape, and never beside `via`, `fenced` or `internal`; lemonfiber MUST write that service into the network namespace of the service it fronts, MUST give it no network of its own and no shape, device or kernel capability, MUST start it only once the service it fronts reports healthy, and MUST publish its contract port on that service's entry on the loopback interface alone. |
| **ARCH-R237** | A device, a group or an added kernel capability of a service a manifest declares MUST come only from a named shape in a closed set holding `egress-guard` and `render`; `render` MUST be declared only by a service that provides `media.serve` or by the upstream an adapter of the same plugin fronts where that adapter speaks it, refused naming `service <id>.shape` elsewhere, and MUST be written as the host's `/dev/dri` device with the group that owns it on the host added, or as nothing where the host has no `/dev/dri`, which the reading MUST say. The host is the engine's: lemonfiber MUST ask the engine for that group on every apply and every start that writes a service taking `render`, by running the `fence` image the bundle pins (`ARCH-R363`) as `fence render-group` once in a throwaway container with every capability dropped, a read-only root filesystem, the host's `/dev/dri` mounted read-only and no other mount, removed once it ends, which answers the id of the group that owns the host's render device or nothing where the host has none; where it answers nothing, cannot be run or read, or answers anything that is not a group id, lemonfiber MUST write `render` as nothing and the reading MUST say the service runs without hardware transcoding. |
| **ARCH-R363** | A service declaring `network = { fenced = true }` MUST NOT also take `via`. lemonfiber MUST write it into the network namespace of a fence container, `<service>-fence`, run from the `fence` image the bundle pins by digest; the fence MUST hold the service's networks and published ports and MUST alone hold `NET_ADMIN`. The fence is lemonfiber's own container rather than a service a manifest declares, so `ARCH-R234` and `ARCH-R237` do not hold it; it MUST be written with a read-only root, no kernel capability but `NET_ADMIN`, the image's own user, which is root inside its own namespace, no mount, no new privileges, at most 1024 processes and a memory limit of 32 MiB. At start the fence MUST install nftables rules refusing every new connection from that namespace to each range lemonfiber's check on a name somebody else wrote refuses, read from the same list, to every IPv6 range whose addresses carry an IPv4 one, and to each address of the engine's host lemonfiber hands it, while passing every new connection out of that namespace's own loopback interface to any address but `127.0.0.11`, which reaches nothing outside the namespace, the engine's resolver at `127.0.0.11` on port 53 alone, and the answers to connections other services opened. lemonfiber MUST ask the engine for those addresses on every apply and every start, by running the `fence` image's `fence addresses` once in a throwaway container on the host's network with every capability dropped, a read-only root filesystem, no mount, and removed once it ends, and MUST hand the fence what it answers, save that it MAY leave out an address the fence's rules refuse without being handed it, never leaving it none; where the answer is empty, cannot be read or holds anything that is not an address, lemonfiber MUST NOT start the fenced service and MUST name why. The fence MUST refuse to start where it is handed no address. The service MUST start only once the fence reports healthy with every rule in place. This MUST hold whoever starts the containers, the engine after a restart of its own or a crash of either among them, and without a lemonfiber process running: lemonfiber MUST write the start of the service as `fence wait`, as `ARCH-R236` writes it, which names no port here, so its program runs only once the kernel refuses what the fence refuses. While the fence is not healthy the service is one that waits for it, as `ARCH-R236` says. A fence that restarts alone leaves its service in a network that went away: nothing passes in or out of it. `ARCH-R1013` says how that is seen and what starts the service again; until then the service MUST NOT be given another network. lemonfiber MUST refuse to start a fenced service it cannot write inside a fence, such as one on an engine whose containers cannot hold nftables rules, naming the service and why, and MUST never start one unfenced. The one address and port `ARCH-R990` lets through pass ahead of these refusals, only while the operator allows it. |
| **ARCH-R989** | Before an `up`, a `switch` or a start at boot changes anything, lemonfiber MUST ask whether the engine's containers hold a fence's rules, as `ARCH-R363` asks it, where a service the start would run, a part it would install (`ARCH-R298`) among them, runs behind a fence. Where they do not, or the engine was not shown to hold them because it could not be asked, the fence's image could not be fetched, or the answer cannot be read, lemonfiber MUST refuse the start with `STACK-22` (`FENCE_UNHELD`, HTTP 409), before any part is installed, any file or network of the project is written and any container is stopped, removed or created, in two cases: where the start would install a part, and where a service it would hold back for want of a fence has a container on this machine. Containers already there MUST be left as they are. The refusal MUST name each service that needs a fence, MUST say whether the engine cannot hold the rules or could not be asked, and why, and MUST say that nothing was changed. In any other case the start holds back what `ARCH-R363` refuses and names it. No other change lemonfiber makes to the project, installing, updating or removing another plugin among them, MAY disconnect or remove a container held back for want of a fence that the change does not name. A rehearsal MUST ask nothing of the engine and MUST say, where a service would run behind a fence, that the start asks first. The doctor MUST ask the same without fetching the image, and MUST report `services.fence`: failed where the containers cannot hold the rules, naming each service that needs a fence and the remedy; unverified where the engine could not be asked or the image is not on this machine, saying why; passed where they hold them; and skipped where no service of the stack or of what is installed runs behind a fence. |
| **ARCH-R1005** | The doctor MUST read from the engine whether each running service the project places behind a fence runs in the network namespace of that fence's container, and that container is running, and MUST fail naming each service that does not, with `lemonfiber up` as the remedy. A start or a restart that leaves such a service as it is, one it does not reach or holds back for want of a fence (`ARCH-R989`), MUST name it in its report. |
| **ARCH-R1013** | A running service the project places in another service's network namespace is left behind where that service's container was started or created again since it was itself started: it then has no network at all until it is started again. lemonfiber MUST tell that from the network itself: from whose network the engine says the one is in, and from the addresses the `fence` image reads (`fence addresses`) in a throwaway container joined to the network namespace of each, run as `ARCH-R430` runs one. It MUST NOT take a connection that fails for it, nor the order in which the two were started, which a clock that jumps turns round. Where the addresses cannot be read, nothing MUST be started again on that account, and the doctor MUST report it unverified. A start or a restart that came up, a start at boot among them, MUST start again each such service it reaches, only once the service whose network it belongs in reports healthy, and MUST say which it started again and why. Where that service does not come to report healthy, the one left behind MUST be left as it is and named. It MUST NOT be given a network of its own at any moment. The doctor MUST fail naming each service left behind and whose network it lost, with `lemonfiber up` as the remedy. |
| **ARCH-R1006** | Where the engine holds a container labelled with the project whose service neither the project nor the operator's overlay declares, `up` and the doctor MUST name it with the command that removes it, and lemonfiber MUST NOT remove it itself, save the containers `ARCH-R439` has a start take away. A service of a plugin that is behind (`ARCH-R1002`), of one that is stopped, or that the project holds back MUST count as declared, and a container of a one-off run MUST NOT be named. The doctor's finding MUST be a warning, never a failure. A start MUST leave a network the project no longer declares where such a container runs on it, unless a network of the project needs its addresses, when the start MUST take it away and name the container it cut off. |
| **ARCH-R990** | A service that runs behind a fence, whether by `fenced`, by `internal` or by `ARCH-R243`, and that `ARCH-R409` gives `host.docker.internal`, reaches the core only where the operator allows its plugin to. lemonfiber MUST judge this by one rule, over what the act would record, for first-party and third-party plugins alike. An install, and an update that brings such a service, MUST be refused before anything is installed or written unless that act approves `core@<plugin>`; the refusal MUST name each such service, the capability that needs the core, that its fence refuses this machine, and that approval. An install that an `up`, a `switch` or a start at boot makes MUST NOT take that approval and MUST be refused. `plugin check` MUST report the combination as needing the operator's approval, and the bundle's check MUST refuse it of a `[[plugin]]`, which the stack installs itself, and not of an `[[offered]]` one, which only the operator installs. A manifest MUST NOT be able to ask for the approval or give it, and no setting MAY give it for more than one plugin. The approval MUST be recorded, journalled and undone as a grant is (`ARCH-R323`), with the services it was given for; an update that adds such a service MUST ask again. While it stands, the fence of each such service MUST be handed, as `LEMONFIBER_FENCE_CORE=<address>:<port>`, the IPv4 address the engine gives `host.docker.internal` and the port of the listener `ARCH-R409` names, MUST let a new TCP connection through to exactly those where its own hosts file gives `host.docker.internal` that one IPv4 address, and to nothing else its rules refuse, and MUST refuse to start where what it is handed is not one address and one port; and the service's port network MUST translate addresses off the host, one being made for a service that has none, so the fence alone holds the service there. Both MUST end with the approval, and the seed or `up` that draws another port MUST create the fence again. Where no run has served that listener on that port, where the hosts file gives the name another IPv4 address, none or more than one, or where the address is outside `10.0.0.0/8`, `100.64.0.0/10`, `172.16.0.0/12`, `192.168.0.0/16` and `0.0.0.0/8` save `0.0.0.0`, the fence MUST stay closed and seed MUST say why. While the listener is stopped the fence stays open to that one port of this machine, whatever else may listen there; the doctor MUST say so, and MUST name each fence open to another port than the one kept. Such a service MUST be handed the `host.docker.internal` address even where `LEMONFIBER_EVENTS_ADDRESS` is set. The credentials read, the doctor and the outbound inventory MUST show each approval, the inventory as reach that stays on this machine. `lemonfiber credentials revoke <plugin> core` MUST end it, dropping the keys the core minted as [`ARCH-R1020`](plugin-manifest-secret.md) says, and each fence MUST be created again closed, its service with it. `lemonfiber credentials grant <plugin> core` MUST give it to an installed plugin. An installed plugin without it, one installed by an earlier release among them, MUST stay installed and run behind the closed fence; seed MUST report its connection to the core `not-granted`, and the doctor MUST warn, naming the services and that command. |
| **ARCH-R435** | A service MAY declare `network = { internal = true }`, or name in place of `true` the setting that decides it (`ARCH-R995`), and MUST NOT then take `via`, be fenced, declare `egress_for`, take a shape granting `NET_ADMIN` or `NET_RAW`, or provide a capability another service runs inside the network of, each refused naming `service <id>.network`; no container sharing its network namespace, the service itself or any other joined to it, MAY hold `NET_ADMIN` or `NET_RAW`, which its fence alone holds, so nothing in that namespace but the fence can mark a socket. lemonfiber MUST write it into the network namespace of a fence as `ARCH-R363` writes a fenced service, and every requirement `ARCH-R363` places on the fence, its image, posture, limits, the host's addresses it is handed, its health, the service's start, held back as `ARCH-R363` holds it, what becomes of the service where the fence restarts alone, and the refusal to start a service it cannot write inside one, MUST hold for it, save its rules: at start the fence MUST install nftables rules refusing every new connection from that namespace except to an address inside the subnet of one of the namespace's own networks that is neither that network's gateway nor an address of the engine's host lemonfiber hands it, out of the namespace's own loopback interface to any address but `127.0.0.11`, and to the fence's own answer on port 53, while passing the answers to connections other services opened, and MUST hold them while it runs. The fence MUST answer the namespace's DNS questions itself, passing to the engine's resolver only a question for the name of a service on one of the namespace's networks, which lemonfiber MUST hand it, and answering every other question refused without passing it on, and MUST NOT let anything in the namespace but itself reach the engine's resolver. lemonfiber MUST create each of the namespace's networks before it creates the fence, MUST ask the engine for each one's subnet and gateway and hand them to the fence before it starts, and MUST create the fence again whenever one of those networks is created again; where the engine names no subnet and gateway for one of them, or an answer cannot be read, lemonfiber MUST NOT start the service and MUST name why, and the fence MUST refuse to start where it is handed none. lemonfiber MUST write the fence with `.` as its only DNS search domain, so a name the service asks for is resolved as written and never under the host's search domains. The one address and port `ARCH-R990` lets through pass ahead of these refusals, only while the operator allows it. |
| **ARCH-R995** | `network.internal` MAY hold, in place of `true`, a table of exactly `setting`, `description`, `on` and `off`: a setting in the declaring manifest's own namespace (`ARCH-R231`), what it is for, and what holding each value does, the last three held to the rules of a description (`ARCH-R940`). A manifest MUST be refused naming `service <id>.network` and the key where a key is missing, unknown or breaks those rules, or where a variable or another service of the manifest reads the setting. The setting MUST take `on` and `off` and no other value (`ARCH-R350`) and MUST be `off` where the operator recorded none. While it is `on`, lemonfiber MUST hold the service as `ARCH-R435` holds one declaring `true`; while it is `off`, it MUST write the service as one declaring no `network`. What `ARCH-R435` refuses beside `internal` MUST be refused whichever value the setting holds. Every reading of the settings MUST list it as it lists any setting of a service, read into `network.internal`, with its description and what each value does shown as `ARCH-R941` has a setting's and a choice's shown. |
| **ARCH-R996** | Before a change that moves a setting `network.internal` names (`ARCH-R995`) to `on` is recorded, lemonfiber MUST ask whether the engine's containers hold a fence's rules, as `ARCH-R989` asks it before a start. Where it was not shown that they do, lemonfiber MUST refuse the change with `STACK-22`, naming the service, whether the engine cannot hold the rules or could not be asked, and why, and saying that nothing was changed; the setting, the project and every container MUST be left as they were. The change's rehearsal MUST ask nothing of the engine, MUST say that the change asks first, and MUST carry what the manifest says the value does. A change to `off`, or one that clears the setting, MUST NOT depend on whether the engine holds a fence's rules. Either way lemonfiber MUST create a running service again as the setting then has it written, and MUST take away the fence of a service it no longer holds. Where the setting is `on` and a later start finds the engine no longer holding a fence's rules, that start is `ARCH-R989`'s to refuse, or `ARCH-R363`'s to hold the service back from, and MUST name the setting whose `off` lets the service run without a fence. |
| **ARCH-R949** | Run as `fence stack` and handed `LEMONFIBER_FENCE_REPORTED=refusals`, the fence MUST report each refusal on standard error, one line as the kernel hands it: `fence: refused question <name>` for each question it refuses for a name it was neither handed nor lets through, the name lowercase without its trailing dot, `.` for the root and `?` for a question it cannot read, and `fence: refused connection <address> <port>` for each new connection its rules refuse, `-` for a protocol with no port, read from the kernel's log of its rules; it MUST bind that log before any rule is in place, MUST exit without putting the rules in place where it cannot, MUST exit naming why with a line beginning `fence: the refusal log stopped:` where reading it fails or the kernel says entries were lost, and MUST write no other line beginning `fence: refused`. Handed also `LEMONFIBER_FENCE_PASSES`, entries `<name>:<port>` or `<name>:<port>:<answered>` separated by commas or spaces, each port written in decimal from 1 to 65535 and each name a host name or `*.` followed by a host name of at least two labels, which stands for every name one label beneath that suffix, it MUST look each name up once at start in its own `/etc/hosts`, without regard to case and on every line naming it, never in DNS, and MUST let a new TCP connection through to each address it finds there on that port alone, to a unicast address only, ahead of every refusal, carried to the same address on `<answered>` where the entry names one, and nothing else to that address. A question of type `A` or `AAAA` for a name one label beneath a suffix it was handed as `*.<suffix>` it MUST answer itself, never passing it on, with each address of that family its hosts file gives `*.<suffix>`, written as it is handed, under a time to live of 60 seconds, and with no address where the file gives none of that family; a question of any other type for such a name it MUST answer refused and MUST NOT report. Handed also `LEMONFIBER_FENCE_DISCOVERY`, entries `udp:<address>:<port>` or `igmp:<address>` separated by commas or spaces, it MUST drop each UDP datagram to such an address and port and each IGMP packet to such an address, before any refusal, never letting it through and never reporting it, and MUST drop nothing else for it. It MUST exit naming why, putting no rule in place, where `LEMONFIBER_FENCE_REPORTED` holds any other value, `LEMONFIBER_FENCE_PASSES` or `LEMONFIBER_FENCE_DISCOVERY` is handed without it, an entry does not read so, a discovery address is outside `224.0.0.0/24`, `239.255.255.250` and `255.255.255.255` or an `igmp` one is `255.255.255.255`, a name is in no line of the file, the same name and port are carried two ways, or an address is outside `0.0.0.0/8` save `0.0.0.0`, `10.0.0.0/8`, `100.64.0.0/10`, `172.16.0.0/12`, `192.168.0.0/16` and `fc00::/7`. `fence nftables reported` MUST bind the log, put in place under its probe table the rules `fence stack` holds with a let-through, a carried port, a dropped discovery of each kind and the refusals reported, read them back and take them away, printing `held` and exiting zero where all of that succeeded, printing why and exiting `1` where it did not, and exiting `2` on an argument it does not take; `fence health` MUST hold those rules whole as it holds the others. Handed neither setting, `fence stack` holds exactly the rules `ARCH-R435` names and writes no line beginning `fence: refused`. |
| **ARCH-R238** | An install or update whose plugin takes any shape MUST state in its reading each service taking it with what the shape gives, and MUST NOT act unless the operator approved that shape for that service apart from the offer, written `<shape>@<service>`, as `F14-R21` holds for the egress guard's. |
| **ARCH-R239** | The manifest MUST have no field by which a service could mount the engine's socket, run privileged, join the host's network, PID or IPC namespace, name an entrypoint or a command, or obtain a kernel capability, a device or a group other than through a shape. |
| **ARCH-R240** | The data root MUST be one operator setting, the `lemonfiber config` key `DATA_ROOT`, holding an absolute host path or a path relative to the stack directory that stays inside it (a bind), or `nfs://<server>/<export>` (an NFS export), and MUST be `./data` within the stack directory where it is unset; lemonfiber MUST write the single data mount of every service that takes data from it and from nothing else; a relative path that leaves the stack directory or names the stack directory itself, a server that is not a host name or an address, and an export that is not an absolute path or holds a character that would change the mount options written, MUST be refused naming it; and for an NFS export the doctor MUST report the storage mode as `nas` and MUST say the checks that read a host path were not run rather than report them passed. |
| **ARCH-R241** | lemonfiber MUST derive every network of the project and every service's place on it from the settled asks between capabilities, the stack's links by name and the pass service's network (`ARCH-R312`), MUST write no network shared by services that no rule of the derivation joins, and the manifest MUST have no field naming a network, a subnet or an address. |
| **ARCH-R242** | Each settled ask MUST be a network of its own joining the asking service and the service the ask reaches, with no route off the host; a service given a proxy hostname MUST ask `proxy.front` and one whose dashboard entry is given a check `dashboard.show`; an ask of `dashboard.show` MUST join the service whose page shows the panel list, the one its filler `fronts` or the filler itself where it fronts none, and MUST NOT join an adapter in front of it; an ask filled by a service taking `via` MUST join the service it is inside; and a link by name MUST join the service whose id it names, the first-party service holding that reserved id where the part has moved in place (`ARCH-R301`), and MUST NOT join a service filling the same capability under another id. |
| **ARCH-R243** | Every adapter that fronts a service MUST share with it a network no other service joins, with no route off the host, and the core MUST reach every service that speaks a contract at its contract port published on the loopback interface; a service that publishes a port or is not confined MUST be on a network of its own carrying its ports and its route off the host, translating no address off the host where it is confined, save while `ARCH-R990` lets it reach the core, save an egress service, save a service declaring `egress`, which publishes no port and has no network of its own (`ARCH-R498`), and save a joined sibling, which publishes no port and has no network of its own (`ARCH-R918`). Since a network carrying a published port routes off the host through its gateway even where it translates no address, lemonfiber MUST write each confined service that publishes a port, a contract port on the loopback interface among them, and is not held inside the stack into the network namespace of a fence as `ARCH-R435` writes a service held inside the stack, and every requirement `ARCH-R435` places on that fence, its rules, its answers to DNS questions and the refusal to start a service it cannot write inside one MUST hold for it; where such a service is fenced, its fence MUST hold those rules rather than the ones `ARCH-R363` names. |
| **ARCH-R422** | *Superseded by `ARCH-R498`:* an egress service is no longer one a manifest declares with `network.egress_for`; lemonfiber writes one beside each service declaring `egress`. |
| **ARCH-R498** | A service MAY declare `egress`, naming the hosts outside the machine it reaches, and MUST NOT then take `via`, be fenced, be held inside the stack, speak a contract or bind a port to `loopback`, each refused naming `service <id>.egress`. lemonfiber MUST publish none of its ports on the host, MUST give it no network of its own and no route off the host on any network, whatever its posture, and MUST let the household reach it only through the stack's proxy, over the network of its `proxy.front` ask, at the port it listens on, by its name where its tier is `lan` or `proxied`, and at the port the proxy publishes for it (`ARCH-R520`) where its tier is `lan`; where the stack runs no proxy, the reading MUST say that nobody reaches it. While the hosts lemonfiber would hand its egress service (`EGRESS_HOSTS`, `ARCH-R496`) name at least one, lemonfiber MUST write beside it an egress service, `<service>-egress`, run from the `egress` image the bundle pins by digest: confined, with a read-only root, no kernel capability, the image's own user, no mount, no secret, no published port, no new privileges, at most 64 processes and a memory limit of 32 MiB, answering on port 3128, on a network of its own translating addresses off the host and on one network joining it and that service and no other, with no route off the host, and on no other network, and MUST point the service at it (`ARCH-R522`). While those hosts name none, as where every host is in an `opens` that is closed, lemonfiber MUST write no egress service for it and point it at none, so the service has no route off the machine at all; the first apply after an `opens` that names a host is opened MUST write the egress service and point the service at it, and the first apply after the last such `opens` is closed MUST take the egress service away. The egress service is lemonfiber's own container rather than a service a manifest declares, a manifest naming a service `<id>-egress` beside a service `<id>` declaring `egress` MUST be refused naming both, and lemonfiber MUST NOT start a service declaring `egress` where the bundle pins no `egress` image, naming why. |
| **ARCH-R496** | `egress`'s `hosts` and each `opens`'s `hosts` MUST name each host as a lowercase DNS name of at least two labels beside one or more `path:line` places it was read from, and each `opens` MUST name a `name` and exactly one of `settings`, one or more settings in its plugin's own namespace, and `plex_link`, a Plex link mode; a host named twice in `hosts` or in one `opens`, a host that is one of the special-use names `localhost`, `local`, `internal`, `lan`, `localdomain`, `home.arpa`, `test`, `invalid`, `example`, `onion` and `arpa` or a name under one of them, a setting of another namespace or named twice in one `opens`, and a `read_at` other than the service's `tag` MUST each be refused naming `service <id>.egress` and the value, `read_at` naming both versions. lemonfiber MUST hand the egress service as `EGRESS_HOSTS` the hosts of `hosts` and of each `opens` that is open, sorted and comma-separated, an `opens` naming settings being open where the operator set every one of them to `on`, or to another spelling lemonfiber reads as on, and one naming a Plex link mode while the stack's link is in that mode, each host listed once, and MUST compute it again on every apply. lemonfiber MUST hand the egress service as `EGRESS_HOST_ADDRESSES` the addresses of the engine's host, asked for on every apply and every start as it asks for a fence's (`ARCH-R363`), and MUST NOT start the service declaring `egress` where the answer is empty, cannot be read or holds anything that is not an address, naming why. The egress image MUST answer nothing but `CONNECT` to port 443 of a host `EGRESS_HOSTS` names, matched exactly and without regard to case, MUST refuse every other request without opening a connection, and MUST refuse to start where `EGRESS_HOSTS` is unset or names no host or anything but such a name, or where `EGRESS_HOST_ADDRESSES` is unset or names no address or anything but an address. Before opening a tunnel it MUST resolve the host and, where any address the host stands for is a loopback, private, shared, link-local, unique-local, unspecified, multicast, broadcast, reserved, documentation or benchmarking address, or an IPv6 address carrying an IPv4 address that is one, or is one of the addresses `EGRESS_HOST_ADDRESSES` names, even beside an address that is none of these, MUST refuse the tunnel with `403`, naming that address, without opening a connection; otherwise it MUST connect only to the addresses it just checked, never to the name. The doctor MUST name, as information and not as a fault, each `opens` that is closed, by its `name` and the setting or mode that opens it. A setting an `opens` names MUST be listed, set, cleared and undone as any other setting of a service, read as `egress` by each service it opens hosts to (`ARCH-R254`) and `off` where the operator recorded none; a service whose variable already reads it at a default that is off MUST be listed once. Changing it MUST write each such service and its egress again, and its rehearsal MUST say which hosts it opens or closes, and to which service. Where nothing but an `opens` reads it, a value that reads as neither on nor off MUST be refused naming the setting and the value, and MUST change nothing. |
| **ARCH-R520** | Where the stack's proxy runs, lemonfiber MUST publish on the household tier, on the container of the service the `proxy.front` filler fronts, the `port` each service declaring `egress` at the `lan` tier declares, to the same port inside the proxy, and MUST hand the proxy that service's route with that port as the route's `lan` port, which the proxy MUST answer by no name, over plain HTTP, forwarding to that service alone. The service itself MUST still publish nothing (`ARCH-R498`), and one declaring `egress` at the `proxied` tier MUST get no such port, since that tier is reached by its name alone (`ARCH-R408`). Since every such port is published on the one proxy, reading the bundle MUST refuse two services declaring `egress` at the `lan` tier that declare one `port`, naming both. |
| **ARCH-R521** | lemonfiber MUST publish the ports of the service the `proxy.front` filler fronts, its `port` and each `publish`, only where a domain a network resolves is recorded, one not under `example`, `test`, `invalid` or `localhost`; with none, that service MUST publish only the `lan` ports of `ARCH-R520`. A domain recorded counts whatever it is, `home.local` included; the default the core falls back to where none is recorded does not. Where the proxy runs and no domain is recorded, the doctor MUST say, as information and not as a fault, that the proxy's own ports stay unpublished until a domain is recorded, naming the `domain` setting that records one. |
| **ARCH-R522** | lemonfiber MUST point a service declaring `egress` at its egress service while it writes one (`ARCH-R498`): it MUST hand the service `HTTPS_PROXY` set to `http://<service>-egress:3128` and a `NO_PROXY` naming every host inside the stack the service reaches, so a lookup outside the machine leaves through the egress and one inside the stack does not. A plugin whose application does not read `HTTPS_PROXY` MUST seed the application's own proxy setting at that same address, with local addresses and the same hosts bypassed. A stack test MUST prove that a lookup outside the machine by such a service leaves through its egress. |
| **ARCH-R244** | lemonfiber MUST fix the address of the `stream.guard` filler on the network of its ask of `media.serve`, and the addresses of it and of the `proxy.front` filler on the network of its ask of `proxy.front`, each from a subnet lemonfiber holds in which the engine assigns no other address, and MUST tell the media server's filler the guard's address as the one proxy it trusts and the guard the proxy's. |
| **ARCH-R310** | lemonfiber MUST name the subnet of every network of the project, so the engine draws none from its own address pools: each a `/29` of `10.80.0.0/16` and none inside a fixed subnet `ARCH-R244` names. A network the engine already holds for the project MUST keep the subnet it holds there while that subnet is still such a `/29` and no other network keeps it, so that it does not move when another network comes or goes; only a network the engine does not hold so MUST be given a subnet, the first that no network holds or keeps, counting on from a `/29` chosen from the network's name alone; one machine runs one lemonfiber stack, since a second project there names the same subnets. |
| **ARCH-R439** | lemonfiber MUST create every network of the project through the engine before a start runs any service, under the name `<project>_<network>`, labelled with the project and the network's name, with the subnet, the range handed out, and whether it is internal and translates addresses, as `ARCH-R241`, `ARCH-R244`, `ARCH-R310` and `ARCH-R312` derive them, and MUST write each into the project as an existing network that the program running the project never creates. It MUST read each one's subnet and gateway from the engine. It MUST keep a network the engine already holds under that name with those labels and that shape, with every container on it, whichever program created it; it MUST otherwise disconnect everything on that network, remove it and create it again. A start MUST create a service's container again only where the service's entry in the project, apart from the networks it joins, differs from the one the container was created from, which lemonfiber MUST label the container with as a digest, or where the container was on a network created again, and MUST have the program running the project create no other container again; it MUST connect every other running container to each network its service joins and disconnect it from each network it no longer joins. A start MUST wait, within its patience, for each service whose container it created again to answer, asked through the adapter in front of it where it has one, before it reports the start. It MUST remove every network of the project when the whole stack is taken down, and each network the project no longer declares, save one `ARCH-R1006` has it leave. A start that goes through MUST also take away the container of the pass service (`ARCH-R291`) where the project no longer runs one, as it does that of an egress or a fence the project no longer writes, and only one that is labelled with the project and with that service, runs lemonfiber's own image, and is declared by neither the project nor the operator's overlay; it MUST say in its report that live television does not play in a browser until a start can run the pass service again, and why this one could not. Where a network cannot be created or read, it MUST NOT start a service on it and MUST name the network and why. A rehearsal MUST create and remove nothing and MUST name each network a start would create, create again or remove, the container of the pass service it would take away, and each container `ARCH-R1006` names. |
| **ARCH-R312** | lemonfiber MUST put the pass service (`ARCH-R291`) on one network, joining it and the `stream.guard` filler and no other service, with no route off the host, and on no other network. |
| **ARCH-R313** | Every service with a port MUST have a dashboard entry unless its `[[wiring]]` sets `dashboard_hidden = true`; the entry of the filler of `media.serve` MUST link to the address the household reaches it at through the filler of `stream.guard` where one runs, and that guard MUST then have no entry of its own; a service's dashboard entry MUST show the `dashboard_description` and the `dashboard_icon` its `[[wiring]]` names, and the manifest's `description` and `<service id>.png` where it names none; a `dashboard_description` longer than 60 characters or holding a line break, and a `dashboard_icon`, or the icon a stack manifest's service names, that is not a file name of lowercase letters, digits, `.` and `-` ending `.png` MUST be refused naming the field. A name outside that grammar in the record of an install MUST be read as none named by a dashboard installed with `pictures` (`ARCH-R991`), and MUST stay as recorded for one installed without, until a copy of it that declares them is installed. |
| **ARCH-R991** | A plugin that provides `dashboard.show` MUST declare `pictures` on the service its speaker `fronts`, or on the speaker where it fronts none, an absolute path held to the rules of a mount's target (`ARCH-R227`), and MUST be refused naming the service where it does not; any other service declaring it MUST be refused naming the field. lemonfiber MUST mount `./mounts/<id>/pictures` there read-only and MUST write into it, before the service first starts, every picture of the set the binary carries (`REPO-R121`) and every installed plugin's own (`ARCH-R994`). It MUST write each file whole, so no reader finds half of one, MUST remove each file that is neither in the set the running release carries nor an installed plugin's own, and MUST restart a running service where a file was added, changed or removed, and not otherwise. |
| **ARCH-R992** | The core MUST give each entry of the panel list as its `icon` the name of a file in the directory `pictures` names, and MUST choose the picture the service's plugin ships for it (`ARCH-R994`), else the set's picture of the name the service's wiring gives or defaults to, else `generic.png`. |
| **ARCH-R993** | Neither the panel list the core sends, nor a page a first-party plugin ships or its adapter writes, MUST name a picture at another host, and a live test MUST load the page of each first-party filler of `dashboard.show` in a browser and fail on a request to any other host and on a picture that is not drawn. The documentation MUST say that no check judges this of a third-party filler, and that an icon a dashboard's owner writes into its files by hand may be asked for outside. |
| **ARCH-R994** | A plugin the bundle does not pin MAY ship `pictures/<service id>.png` for a service it declares. lemonfiber MUST judge it by its content: one that is not a regular file inside the plugin's source reached through no symbolic link, does not begin with the PNG signature, whose header does not give a width and a height from 16 to 1024 pixels, or that is larger than 128 KiB, and any other file under `pictures/`, MUST be refused naming the path. It MUST be kept under a name no picture of the set and no other service's picture has, and MUST be shown for its own service alone. |
| **ARCH-R245** | Choosing which service fills an ask MUST regenerate the project in the same journalled change as the setting. |
| **ARCH-R247** | `{ secret = "<name>" }` MUST name a `[[secret]]` the manifest declares, refused naming the variable otherwise; lemonfiber MUST write its value only to an environment file of the service's own readable by its owner alone (`0600`), named by the entry, MUST NOT write it into the project, and MUST show the variable and the secret's name, never its value, in every rehearsal, reading and diagnostic. |
| **ARCH-R931** | `{ secret = "<name>", within = "<url>" }` MUST write the URL `within` names with the secret's value in place of `{secret}`, every byte of the value but `A`-`Z`, `a`-`z`, `0`-`9`, `-`, `.`, `_` and `~` percent-encoded, and MUST hold and show that whole value as `ARCH-R247` holds a whole secret's: written only to the service's own environment file, never into the project, and shown in every rehearsal, reading and diagnostic as the variable, the secret's name and `within` with `{secret}` unwritten, never as a value. It names exactly one secret, and any secret the variable could read whole, since it widens nothing beyond what a whole-secret environment value already reaches and passes the same holding and grant checks. A `within` that is not a URL with a scheme, that holds `{secret}` other than exactly once, or that holds it anywhere but in the URL's user or password MUST be refused naming `service <id>.env.<variable>.within`, saying where `{secret}` is written. A recording MUST write it from the stand-in `recorded_with` or a minted value gives (`ARCH-R336`), and replacing the secret MUST write again every value carrying it and restart each service that reads one. |
| **ARCH-R248** | A setting MUST live in the core's settings store and a secret in the secret store; the operator MUST be able to read and change a setting from the command line, the web API and the companion's operator screens alike, and each change MUST be journalled and MUST regenerate every entry that reads it. |
| **ARCH-R249** | lemonfiber MUST NOT read a value that an assembled part or a setting the core publishes reads from the stack's environment file; the environment file MUST stay the file `lemonfiber config` reads and writes for lemonfiber's own keys, such as `DATA_ROOT` and `PUID`. |
| **ARCH-R250** | A plugin's CI MUST run each of its images under the posture its manifest declares, `standard` included, and a manifest MAY declare `posture = "confined"` only where that run passes under it; lemonfiber MUST write the posture a manifest declares and MUST NOT refuse to install, update or start a service on account of its posture. |
| **ARCH-R252** | lemonfiber MUST merge one operator-written overlay, `overlay.yml` in its own configuration directory, last, over the project it generates, and MUST NOT read an overlay from anywhere else; MUST NOT accept or write an overlay from a plugin, a catalogue, the bundle or itself, so standing beside an existing setup MUST record its alternative ports as a setting the generator writes the published ports from, journalled and reversible; MUST name the overlay and every service it changes as unvetted in the doctor and in every rehearsal; and MUST journal each change to it, by content, when it next writes or starts the project. |
| **ARCH-R253** | An ask and a `url_of` MUST reach the service that speaks the capability's contract, the filler itself where the filler speaks none, and the upstream that filler's adapter fronts only where the asker names that upstream's declared API in `native`; an ask's `native` MAY name one API or a list of APIs, and MUST then be filled by an upstream declaring any one of them, reaching it in the API it declares; an ask naming no API the filler's upstream declares MUST be reported unfilled, naming every API it names. |
| **ARCH-R270** | A plugin's service MAY declare `reaches` and `asks_for`, both or neither, with `asks_for` never blank, as a stack service declares them (`F2-R10`), and lemonfiber MUST list them in the inventory of what leaves the machine as it lists a stack service's; every service of a first-party plugin MUST declare both; a service declaring half the pair or a blank `asks_for` MUST be refused naming the service; and while a setting holds a service inside the stack (`ARCH-R995`), the inventory MUST say that the service reaches nothing outside the stack and name that setting, in place of its `reaches`. |
| **ARCH-R271** | A plugin MAY ship starting files for a service it declares under `config/<service id>/` in its source, and lemonfiber MUST write each into that service's configuration directory at the same relative path as a materialised file held to `F1-R4`; a file outside `config/<id>/` of a declared service, a symbolic link anywhere in the tree, and a service whose files number more than 64 or weigh more than 1 MiB in all MUST be refused, naming the path or the service. |
| **ARCH-R997** | `lemonfiber plugin check`, `lemonfiber plugin conform` and `lemonfiber plugin record`, the last before it starts anything, MUST refuse everything an install refuses of a plugin's starting files and of the `config/` tree they lie in (`ARCH-R271`, `ARCH-R316`, `ARCH-R356`, `ARCH-R406`, `ARCH-R963`), naming the same location for the same reason, beside whatever else they refuse of its manifest. |
| **ARCH-R1112** | The core MUST keep in one place, for each contract, the lowest minor it asks a filler for: the one below which the core cannot do what it asks that filler for. `lemonfiber plugin conform` MUST name each contract a plugin declares below that minor, with the minor it declares and the lowest the core asks for, and MUST NOT refuse the plugin for it. It MUST name apart, for each contract, each operation above the minor the plugin declares that the core can do without, and each field above it that the core leaves out and goes on without. |
| **ARCH-R272** | A stack or plugin manifest whose service names `api` MUST be refused as naming a field the format does not have, naming `service <id>.api`. |
| **ARCH-R273** | A first-party plugin's service whose `replaces` names a reserved id MUST be given the setting and secret names the stack gives the service of that id and the credential names the stack gives what it provides (`ARCH-R342`), and moving a part in place MUST NOT rename or migrate any of them. |
| **ARCH-R276** | Every credential lemonfiber holds, its own included, MUST be a secret held in the secret store and never in the stack's environment file: the indexer key and the Usenet password under `INDEXER_APIKEY` and `USENET_PASS`, an administrator's password lemonfiber minted under the name `ARCH-R342` gives it, and a rotation's pending replacement under that name followed by `_PENDING`; a credential found in the environment file MUST be moved into the store where the store holds none under its name, and a line equal to what the store holds MUST be removed. Where it cannot be moved, or differs from the one the store holds, lemonfiber MUST leave the line as it is and MUST NOT use it, and the command that finds it and `lemonfiber doctor` MUST name the setting and MUST say whether the stored one is in force, there is none or the store cannot be read, what stood in the way and how to put the new one in force, and MUST NOT show either value. A command MAY say so of a line that differs only once for each value; the doctor MUST say it each time. The journal MUST record a change to a secret by the keyed fingerprint of its value before and after the change, an HMAC-SHA256 under a random key only the secret store holds, made with the store and never journalled, shown or exported, and MUST NOT hold a secret's value, sealed or otherwise, nor a fingerprint anybody without that key can compute. The secret store MUST keep each secret's one previous value, and undoing the change MUST restore it only while the values the store holds match the fingerprints the entry recorded, and otherwise MUST say the secret must be replaced at the terminal, naming it. A secret an undone update minted is held as `ARCH-R1009` says. |
| **ARCH-R277** | A credential that crosses to a plugin's service (`F14-R18`, `F14-R20`) MUST be read from the store that holds it each time an entry naming it is written, and MUST NOT be copied into the secret store; replacing it MUST regenerate every entry that reads it. |
| **ARCH-R283** | A `[[proof]]` MAY declare `run` in place of `request`, and a `[[claim.probe]]` MUST declare `run` where the vocabulary declares its probe a run (`ARCH-R309`) and `request` otherwise, exactly one of the two: one to 64 arguments for the image's own entrypoint, each at most 4096 bytes with no NUL, and a `timeout_s` from 1 to 120, 30 where absent; a run's `expect` MUST use only `exit` and `stdout_starts_with`, a request's MUST use neither, and a contributed check declaring `run`, or a `[[claim.probe]]` declaring the kind its probe is not, MUST be refused naming it. |
| **ARCH-R284** | lemonfiber MUST perform a run in a new container from the image at the digest the manifest pins, never inside the running service, passing each argument as one argument to the image's entrypoint and starting no shell, with no network, as the user the service's `user_mode` writes, under the service's posture and memory limit, with a throwaway copy of the plugin's starting files for the service at its `config_path` where it declares one, holding a throwaway certificate where the service declares `certificate` (`ARCH-R356`), and no other mount, device or shape, and with the entry's constants, `TZ`, `PUID` and `PGID` as its only environment; it MUST stop the run at `timeout_s` and report it failed naming the limit, MUST read at most 64 KiB of standard output and judge no standard error, MUST remove the container when the run ends, MUST show what the run wrote with its control characters removed, and MUST report the proof unproven where the engine or the pinned image is not available. |
| **ARCH-R440** | A `[[proof]]`'s `request` MAY carry `headers`, a table from a header name to its value, each name one of a closed list the core holds, which holds `Target-URL` alone and grows only by a change to the core. lemonfiber MUST refuse at load a manifest whose proof names any other header, whose claim probe, contributed check or `health` probe carries `headers`, or whose header value carries a URL's user information or a run of 20 or more letters, digits, `-`, `_`, `+`, `/` and `=` holding both a letter and a digit. lemonfiber MUST send a proof's headers as declared wherever it asks the proof, MUST keep them in its recording's `request`, and MUST NOT take a recording as evidence for a request whose headers differ from those it was taken with. |
| **ARCH-R285** | `lemonfiber plugin record <path>` MUST write every recording the manifest names: each request proof's, claim probe's and contributed check's as `ARCH-R295` takes it, each conformance case as `ARCH-R296` takes it, and each run proof's by performing its run, bounded as `ARCH-R284` bounds it, and writing its recording: `recorded_from` as the manifest's pin, `run.args`, `result.exit` and the first 1 KiB of standard output, cut at a character boundary, as `result.stdout_starts_with`, keeping the `note` an author wrote; a recording MUST carry `request` and `response` or `run` and `result` and never both, and a recording whose `result` a fresh run does not reproduce byte for byte MUST be refused naming it; it MUST remove each recording under `conformance/` that no case it asked answers; it MUST take three options and no other: `--check`, under which it MUST take every recording again, MUST write and remove nothing, and MUST exit non-zero naming each recording that differs from what it took and each recording under `conformance/` that no case it asked answers, where a string in the shape of an identifier or a moment the service makes afresh on each run, a UUID, 32 hexadecimal digits or an RFC 3339 date and time, MUST differ only where its shape does, as it MUST inside a string that holds a JSON list or object, a value at a place its request names in `varies` MUST match the shape it names there in the recording and in the answer taken again and MAY otherwise differ, a value at a place a conformance case's answer with a 2xx status holds an instant, as the contract's schema of that operation's answer types it (`Instant`, `ARCH-R274`), MUST be a non-negative integer in the recording and in the answer taken again and MAY otherwise differ, every other value MUST match exactly whatever its shape, and wherever an answer holds the lower-case hexadecimal SHA-256 of a credential the run minted for a case, the recording MUST hold `{minted:sha256}` in its place and `--check` MUST hold what it takes again to it the same way, so an answer holding the hash of any other value differs; `--adapter <image>`, under which it MUST start each adapter the manifest names from that image as the engine already holds it in place of its pin, and MUST pull nothing; and `--built <image>`, under which it MUST start the service whose id is the plugin's, and perform each of that service's runs, from that image as the engine already holds it in place of its pin, MUST refuse the option where no such service is declared, where it is an adapter, whose image `--adapter` names, or where an adapter fronts it, whose recordings `--adapter` takes, and MUST pull nothing; the recordings a run given `--adapter` or `--built` writes MUST be taken again from the pin by the pull request that moves the pin to a published image, and held to it as `--check` holds them, before that pin ships. Under `--check` it MUST also ask each adapter it starts its `about` before any case, and MUST refuse it, exiting non-zero and naming what departs, where an install would refuse the releases it lists: none at the digest the upstream it `fronts` is pinned by, one at any other (`ARCH-R205`), or, where that upstream names `built_on`, of another release than `built_on.release` (`ARCH-R446`). A run without `--check` MUST NOT hold it to them, so an author can record again after an upstream moved with the adapter the manifest still pins. |
| **ARCH-R955** | A place a request names in `varies` MAY hold a JSON number where it MAY hold a string, and lemonfiber MUST hold that number to the shape named there by its JSON text as a recording writes it, wherever it holds such a place to its shape: at `plugin check` against the recording (`ARCH-R285`), as `plugin record` waits for an answer to settle (`ARCH-R295`), and under `--check` in the recording and in the answer taken again, so `[0-9]+` holds `1` and `2` and not `1.5`; a place holding a boolean, `null`, a list, an object or nothing MUST still be refused there as one holding no value of its shape. |
| **ARCH-R286** | A run proof MUST be judged wherever a request proof is: against its recording in the plugin's CI and in the release gate, live in the plugin's CI with the image under its posture, at install and at update, and by `lemonfiber plugin prove` and `plugin-prove`. |
| **ARCH-R430** | lemonfiber MUST ask a request proof of a service that publishes no port on the engine's host, wherever it judges one live (at install, at update and in `lemonfiber plugin prove`), from inside that service's network namespace: by running the `fence` image the bundle pins (`ARCH-R363`) as `fence ask <method> <port> <path>` once, in a throwaway container joined to the network namespace of the service's fence where the service is fenced and of the service itself otherwise, with every capability dropped, a read-only root filesystem, no mount, no new privileges and the fence's memory limit, removed once it ends; `fence ask` MUST ask `127.0.0.1` at that port alone, MUST follow no redirect, MUST read at most 64 KiB of the answer, and MUST print its status, its `content-type` and its body; lemonfiber MUST judge what it prints as it judges an answer at a published port, MUST publish no port for it, and MUST report the proof unproven, naming why, where the image cannot be run or what it prints cannot be read. |
| **ARCH-R287** | The doctor MUST perform a run proof only when the doctor is run, never on the gather that feeds the dashboard or the event stream, and only where no verdict is kept for the image's digest, the proof's arguments, the posture and user it ran under, the digest of the service's starting files and the running lemonfiber release; it MUST keep that verdict across restarts and report it with when it was reached, and MUST NOT pull an image for it. |
| **ARCH-R295** | `lemonfiber plugin record` MUST take a service's request recordings from one new container of the image at the digest the manifest pins, as the user its `user_mode` writes, under its posture and memory limit, with a throwaway copy of its starting files at its `config_path`, where the service declares `certificate` or provides a capability the core hands a certificate (`stream.guard`) a throwaway self-signed certificate and its key written where and as the core writes them for it (`ARCH-R356`), a throwaway data directory, the entry's constants, its settings and secrets as `ARCH-R336` has them written, and `TZ`, `PUID` and `PGID`, on a network of its own that no container joins but the plugin's adapter that `fronts` it, on which the service and that adapter each answer to its own service id as they do on the stack's network, with its `listens` port published on `127.0.0.1` alone, every container held inside a fence that lets nothing out of that network but the stand-ins the run answers (`ARCH-R947`); it MUST wait until the service's `health` passes within its `timeout_s`, MUST perform the service's first run as install performs it through the adapter that fronts it, MUST ask a probe whose vocabulary entry says `credential = "operator"` with the credential that first run left lemonfiber holding, which no service an adapter fronts has (`ARCH-R302`), and every other request with nothing the manifest does not write, each within 30 seconds, MUST keep an answer only once it has settled, asking the request again until two answers in a row are alike as `--check` holds a recording to what it takes again (`ARCH-R285`), and MUST refuse a request whose answers have not settled within those 30 seconds, naming the request and the place that kept changing with what the last two answers held there, each credential withheld, and MUST write each recording with `recorded_from` as that pin, the request as the manifest declares it, the status, the `content-type` and the body as parsed JSON or its first 1 KiB cut at a character boundary, keeping the `note` already at that path. |
| **ARCH-R296** | For a service the plugin's adapter `fronts`, `lemonfiber plugin record` MUST start that adapter from the digest the manifest pins for it, or from the image `--adapter` names (`ARCH-R285`), beside the service's container, as lemonfiber runs it and with the key it mints and the `upstream.json` it writes at install, or, where the service declares `schedule` ([ARCH-R431](plugin-manifest.md)), alone, starting no container of the service and waiting on no health of it, with the throwaway copy of the service's starting files mounted where the adapter's `shares_config` names, MUST ask it every case of each contract it speaks, the contracts in the order `speaks` lists them except that each comes after every contract whose answers its cases' placeholders read, and each one's cases in the order its `conformance.json` lists them, MUST record a case asked under the key that the first run already asked from the first run's last answer to it rather than ask it again, posting each case's `asked` with every placeholder in it filled as [capability-contracts.md](capability-contracts.md#what-a-case-asks) says, MUST record a case whose placeholder reads an answer that was `unsupported`, or a case of a contract the adapter does not speak, as answered `unsupported` (`ARCH-R334`), MUST fail the service at any other case whose placeholder it cannot fill, naming the case and the placeholder, and MUST write each to `conformance/<capability>@<major>/<case>.json` with `recorded_from` as the pin of the service it fronts (`ARCH-R217`). |
| **ARCH-R947** | `lemonfiber plugin record` MUST run every container it serves for a request recording (`ARCH-R295`) or a conformance case (`ARCH-R296`), each service, the adapter beside it, a rehearsal sibling (`ARCH-R554`) and a joined sibling (`ARCH-R917`), in the network namespace of a fence written as `ARCH-R435` writes one for a service held inside the stack, from the `fence` image the bundle pins by digest, the fence holding the recording's network and the ports `ARCH-R295` publishes; a container that runs inside another's network namespace MUST run inside that one's fence, and a container its shape grants `NET_ADMIN` (`ARCH-R237`) MUST run inside one too, the fence then holding it to its rules only as far as that container leaves them in place. lemonfiber MUST hand each fence the subnet and gateway of the recording's network; the names the run's containers answer to on it, as the only names it passes questions for; each stand-in the run answers, every party a case points its upstream at ([capability-contracts.md](capability-contracts.md), `ARCH-R321`, `ARCH-R326`) and every host a service names in `stand_ins` (`ARCH-R950`), as the only addresses outside that network it lets through; and `LEMONFIBER_FENCE_REPORTED=refusals` (`ARCH-R949`). It MUST start a container only once its fence reports healthy, and MUST give no container of the run a restart policy. Before it starts a fence, lemonfiber MUST run the image's `fence nftables reported` and `fence addresses` as `ARCH-R363` runs `fence nftables` and `fence addresses`; where the bundle pins no `fence` image, the probe does not answer `held` or the host's addresses are not known, it MUST take none of that service's recordings and MUST fail it at the step `fence`, naming why. A run proof still runs with no network (`ARCH-R284`), and an adapter lent for an import is no recording, which this does not hold. |
| **ARCH-R948** | While `lemonfiber plugin record` waits on a service's health, performs its first run or claim, asks a request or asks a case, with `--check` or without, each refusal a fence of that run reports, a question for a name or a new connection it refused (`ARCH-R949`), save a connection to an address reserved for documentation (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`), which reaches nothing anywhere and which a value a manifest records with may name, MUST fail that service at that step, naming the request or case being asked, or else the step, and each name or address refused, once each, in plain words, as `lookup-answers made radarr reach api.radarr.video, outside the recording, and a recorded run reaches nothing outside it`; a fence that exits while its service runs MUST fail the service at that step the same way, naming the fence's last line. A failed service has none of its recordings written (`ARCH-R295`). |
| **ARCH-R950** | A service MAY declare `stand_ins`, a table from each host outside the stack it reaches, a DNS name, or `*.` followed by a DNS name of at least two labels standing for every name one label beneath it that the service makes itself, to a JSON file beneath the plugin's source standing in for that host: `port`, the port the service reaches it on; `tls`, whether it reaches it over TLS; `headers`, each header every answer carries; and `answers`, each `{ method, path, query, status, body }` as a party's stand-in answers ([capability-contracts.md](capability-contracts.md), `ARCH-R326`), or with `text` in place of `body`, a body answered as it is written under the `Content-Type` the file's `headers` name, `query`, `body` and `text` optional, at most 64 KiB in all. A manifest MUST be refused at `plugin check`, naming the service and the entry, where a host is neither a DNS name nor `*.` followed by one of at least two labels, or is a name a party or a service of the plugin answers to, the file is absent, outside the plugin's source, not of that shape or larger, an answer holds both `body` and `text` or holds `text` where `headers` name no `Content-Type`, or `tls` is true and the service declares no `trusts`, the absolute path inside its container of the certificate bundle its image trusts; and, naming both, where two hosts the plugin's services reach on one port differ in `tls`, or one host reached on one port is stood in for by two different files, or a host reached on one port is one label beneath a `*.` host reached on that port. `lemonfiber plugin record` MUST answer the stand-ins of every host a run reaches on one port together, on one port it chooses on its own machine at the address its containers reach it by, each host from its own file by the name it is asked by, a name one label beneath a `*.` host from that host's file, over TLS the name the connection is opened for and otherwise the request's `Host` header, and a request naming no host it holds answered by none; MUST write each host into the service's fence's hosts file at that address, a `*.` host as it is written, and hand the fence `<host>:<port>:<chosen>` (`ARCH-R949`), MUST answer each request the host's file does not hold refused, as a party's stand-in does, and where `tls` is true MUST make for the run a throwaway certificate authority, whose certificate permits no name but those hosts and, for a `*.` host, the names beneath its suffix, and a certificate made out to the run's hosts reached over TLS, a `*.` host as it is written, answer over TLS with them, and mount a throwaway bundle holding that authority's certificate alone, read-only, at `trusts`, removing them with the service. Where a service fails after it started, `lemonfiber plugin record` MUST say, beside the last lines its container wrote, each request each stand-in it reached was asked, oldest first, at least the last 256 of each: its method, the address it asked at, its query, what its `Accept` header held, and the status the stand-in answered or that it was closed unanswered for asking a host the stand-in does not answer; and MUST NOT say a credential in one: a query value under a name that names a credential, a value standing without a name, a login and a path segment that reads as a key are withheld, every value the run withholds from its recordings is scrubbed, and no header but `Accept` is said. lemonfiber MUST write neither `stand_ins` nor `trusts` into a service it installs, updates or lends. |
| **ARCH-R956** | A service MAY declare `stand_in_env`, a table from the name of an environment variable to a host named in the `stand_ins` of that service or of the service it `fronts` (`ARCH-R950`). `lemonfiber plugin record` MUST start that service's container, in every run that takes a request recording (`ARCH-R295`) or asks a conformance case (`ARCH-R296`), with `--check` or without, with each such variable set to the address of that host's stand-in, written `<scheme>://<host>:<port>`: `https` where its file says `tls` and `http` otherwise, and the file's `port`. So a service that reads the host it reaches from a setting, rather than from its image, is pointed at the stand-in and at nothing else. A manifest MUST be refused at `plugin check`, naming `service <id>.stand_in_env.<name>`, where the name is not upper-case letters, digits and `_` starting with a letter or `_`, is a variable lemonfiber writes (`ARCH-R229`, `ARCH-R372`) or is declared in the same service's `env`, or where the host is in neither of those `stand_ins` or begins `*.`. lemonfiber MUST write no `stand_in_env` variable into a service it installs, updates or lends. |
| **ARCH-R957** | A service MAY declare `recorded_files`, a table from a path beneath its configuration directory to a file beneath the plugin's source. `lemonfiber plugin record` MUST write each such file, as it is, at that path into the throwaway copy of the service's starting files it starts the service over (`ARCH-R295`, `ARCH-R296`), before the service first starts, in every run that takes a request recording or asks a conformance case, with `--check` or without. So a setting an image reads only from a file it owns, as Plex's local network discovery in its `Preferences.xml`, holds the value a recording needs from the first start. A manifest MUST be refused at `plugin check`, naming `service <id>.recorded_files.<path>`, where the path or the file is empty, absolute or steps out through `..`, or where the service declares `schedule` (`ARCH-R431`), which is never started in a recording. `lemonfiber plugin record` MUST fail that service, naming the path, where a starting file or directory already lies at it, where the file is absent, is reached through a link or is not a plain file, or where it and the service's starting files together pass the starting files' bounds. lemonfiber MUST write no `recorded_files` file into a service it installs, updates or lends, and a bundle MUST NOT carry one. |
| **ARCH-R963** | A service MAY declare `recorded_replacements`, a table from the path beneath its configuration directory of a starting file the plugin ships for it to a file beneath the plugin's source. In every run that takes a request recording or asks a conformance case, with `--check` or without, `lemonfiber plugin record` MUST make the throwaway copy of that service's starting files it starts the service over (`ARCH-R295`, `ARCH-R296`) with each such file in place of the starting file at its path, each secret the file names written into it as `ARCH-R316` has it written into a starting file, and with the one value the rest of that run holds for it. So a setting an image reads only from a file the plugin already ships, as qBittorrent's peer discovery in its `qBittorrent.conf`, holds the value a recording needs from the first start. A manifest MUST be refused at `plugin check`, at install and by `lemonfiber plugin record` before it starts anything, naming `service <id>.recorded_replacements.<path>`, where the path or the file is empty, absolute or steps out through `..`, where the service declares `schedule` (`ARCH-R431`), where the plugin ships no starting file at the path, or where the file names a secret a starting file of the service may not name. `lemonfiber plugin record` MUST fail that service, naming the path, where the file is absent, is reached through a link or is not a plain file, and MUST fail it where its starting files pass their bounds with each replacement counted in place of what it replaces. A path in both tables is refused as `ARCH-R957` refuses a starting file. lemonfiber MUST write no `recorded_replacements` file into a service it installs, updates or lends, which starts over the starting file as the plugin ships it, and a bundle MUST NOT carry one. |
| **ARCH-R959** | A service MAY declare `discovery`, the link-local discovery it sends that no setting of its image stops: `udp`, each `<address>:<port>` it sends UDP datagrams to, and `igmp`, each address it sends IGMP to, each address in `224.0.0.0/24`, `239.255.255.250` or, under `udp` alone, `255.255.255.255`, and each port written in decimal from 1 to 65535. A manifest MUST be refused at `plugin check`, naming `service <id>.discovery.<key>` and the entry, where an entry does not read so, an address is outside those, an entry is named twice, the two hold more than 16 entries in all, or `discovery` holds any other key. `lemonfiber plugin record` MUST hand the fence of that service, and no other fence, its declaration as `LEMONFIBER_FENCE_DISCOVERY`, `udp:<address>:<port>` and `igmp:<address>` (`ARCH-R949`), so each such packet is dropped, reaching nothing and failing nothing, while every other packet the service sends to a multicast or broadcast address is still refused and fails it (`ARCH-R948`). Nothing lemonfiber installs, updates or lends reads `discovery`: inside the stack a fence refuses every multicast and broadcast address, declared or not (`ARCH-R435`). |
| **ARCH-R490** | A plugin MAY ship, under `recordings/<service id>/files/` in its source, the files a service that declares `schedule` ([ARCH-R431](plugin-manifest.md)) leaves in its configuration directory when it runs, and `lemonfiber plugin record` MUST write each, as it is and at the same relative path in place of any starting file there, into the throwaway copy of that service's starting files it mounts for the adapter that `fronts` it (`ARCH-R296`), before it starts that adapter; lemonfiber MUST NOT write them anywhere else, at install, in a run proof or in a recording of any other service, a bundle MUST NOT carry them, and `lemonfiber plugin record` MUST fail that service, naming the path or the service, where they lie under a service that declares no `schedule`, where a symbolic link or anything that is neither a file nor a directory stands anywhere in that tree, or where they number more than 1024 files or weigh more than 8 MiB in all. |
| **ARCH-R297** | `lemonfiber plugin record` MUST replace every credential its run made or read, an answer's credential its contract names among them (`ARCH-R327`), as made and URL-, base64- and JSON-encoded in either case, each container's id, hostname and addresses, and the name, kernel version and operating system the engine API reports for the machine it runs on, each wherever it appears, with `<redacted>` in every recording and in everything it prints, and MUST NOT write a recording still holding one; where a service's container, health, first run or any of its requests fails, or the engine or the pinned image is not available, it MUST write none of that service's recordings, leave those already there unchanged, go on to the next service and exit non-zero naming the service, the step and why with the last 50 lines of the container's log; a recording with no `note` yet MUST be written with an empty one and fail the run naming it; and it MUST remove every container and network it started whatever happened. |
| **ARCH-R983** | `lemonfiber plugin record` MUST take the places an answer holds a credential the upstream issues from the operation's contract alone, each place `ARCH-R327` has it name and publish as `x-lemonfiber-secret`, and never from the name of a field. At such a place it MUST write `<redacted>` only where the answer holds a string that is not empty, and MUST write any other value there as it is. `--check` MUST hold such a place in the answer taken again to a string that is not empty where the recording holds `<redacted>` there, comparing no more of its value, and where the recording holds anything else there MUST compare it with what it would write at that place, so a recording holding the credential written out is refused, naming the place and not the value, and MUST compare every other place of the answer as it compares a place no contract names, so a place named a credential excuses only the value of a credential and never a value of another type, a missing one, or a difference anywhere else in the answer. |
| **ARCH-R302** | A `[[claim]]` whose capability is provided by a service that an adapter of the same plugin `fronts` MUST NOT bind a probe whose vocabulary entry says `credential = "operator"`, and a manifest where one does MUST be refused naming the probe and the adapter; lemonfiber MUST NOT ask such a service anything with a credential it holds for it, MUST hold none for it but the secrets it mints for the plugin (`ARCH-R315`), MUST hand those to the adapter only through `upstream.json` (`ARCH-R317`) and to another plugin only as a credential that crosses (`F14-R18`, `F14-R20`), and MUST check what such a probe would check through the adapter's conformance cases (`ARCH-R296`). |
| **ARCH-R315** | A `[[secret]]` declaring `minted = true`, `minted = "password"`, `minted = "email"` or `minted = "name"` MUST have its value made by lemonfiber at install, before any service of the plugin first starts, from the operating system's random source: for `true`, as 32 lowercase hexadecimal characters; for `"password"`, as 32 characters holding at least one uppercase letter, one lowercase letter, one digit and one of `-`, `_`, `.` and `~`, and nothing else; for `"email"`, as 32 lowercase hexadecimal characters followed by `@<plugin id>.invalid`; for `"name"`, as 16 lowercase hexadecimal characters; held in the secret store as `<plugin id>:<secret id>`, journalled by fingerprint (`ARCH-R276`) and never shown; one whose `of` names no service of the plugin, or named by a capture, MUST be refused naming the secret; one declaring `"name"` that no adapter's `upstream` is handed as `username`, or that one is handed as any other field, MUST be refused naming the secret; where the plugin's service `replaces` a reserved id, the move MUST file under each minted secret the credential that service already answers to for the adapter's `upstream` field naming it, once, for `username` and `password`, the account lemonfiber set up on that service, and otherwise the credential read from the file the secret's `carried_from` names where it declares one, at the key it names, beneath that service's configuration directory and refused where it leads away, then the credential lemonfiber recorded for that service, minting one only where neither holds any; an install onto a service's data that is already there MUST file, in this order, what the operator gave (`ARCH-R1106`), what a removal kept (`ARCH-R1105`) and the credential read from the file `carried_from` names, minting one only where none of them holds any; and `plugin record` and a proof MUST mint a throwaway value for their own run. |
| **ARCH-R316** | lemonfiber MUST write a starting file's `{{secret:<id>}}` as the secret's value and `{{secret:<id>\|pbkdf2}}` as PBKDF2-HMAC-SHA512 of it over 100,000 iterations with a fresh 16-byte random salt, written `@ByteArray(<salt>:<hash>)` with both in base64; MUST write a file holding one readable by the service's owner alone (`0600`); MUST record it, and show it in every diff, rehearsal and reading, with the placeholder in place of the value; and MUST refuse a placeholder naming a secret the manifest does not declare or, save as this row allows a rehearsal, declares as another service's, a form other than `pbkdf2` and `bcrypt` (`ARCH-R406`), or one in a file that is not UTF-8, naming the file and the placeholder, and a service whose starting files hold more than 16 placeholders in all, naming the service; MUST write a file holding one only where no link stands on the way to it beneath the stack directory; and MUST accept, in a starting file of a service that an adapter of the same manifest names as its `rehearsal` (`ARCH-R554`), a placeholder naming a secret the manifest declares as that of the service this adapter `fronts`, and no other service's beside its own. |
| **ARCH-R317** | A service that `speaks` MAY declare `upstream`, each field to `{ secret = "<id>" }`; lemonfiber MUST write exactly those fields, each with its secret's value, to the adapter's `upstream.json` (`F14-R28`) at install and whenever one of them changes, MUST leave out a field whose secret only the operator holds while nobody has given it, writing it once it is given (`ARCH-R942`) and leaving it out again once that is undone, MUST NOT write the file without a secret it mints or another service's credential, MUST name in the answer of an install and of an update, and where the installed plugins are listed, each such secret the adapter runs without, what it is for and the command that gives it, and MUST refuse `upstream` on a service that speaks no contract, a field name that is not lowercase letters, digits and `_` starting with a letter, and a secret the manifest does not declare or declares as another service's, naming the service, the field and the secret. |
| **ARCH-R318** | lemonfiber MUST keep, as shipped, the starting files of every service whose files name a minted secret; replacing a minted secret MUST mint and hold a new value and, before it is called replaced, write it to every environment file and `upstream.json` that names it and, in every starting file whose kept copy names it, in place of the value on the line the text around the placeholder finds, keeping the rest of the file and deriving the hashed form afresh for `\|pbkdf2` and `\|bcrypt` (`ARCH-R406`), and MUST restart each running service that reads one as it starts, starting none that was not running. A minted secret that a service speaking `owner.claim@1` hands its upstream, and that neither the declared environment nor a starting file of any service of the plugin names, is held by the service's own data alone, where the claim put it: replacing it MUST be refused before anything is written, a rehearsal of the replacement MUST say so, and the value in force MUST stay. The refusal MUST name the service and MUST say that lemonfiber has no way to set another on it. Where a starting file as shipped holds nothing but one placeholder, that line is the one line of the file that is not blank, and it is not found where the file holds none or more than one. A running service whose starting file it writes MUST be stopped before that line is looked for and started only once the file is written, since the service may write the file itself as it stops; where that line is not found in a file, the replacement MUST be refused naming the file before anything is written, each service it stopped MUST be started again, and the old value MUST stay in force. A rehearsal of the replacement MUST name each service it would stop. Undoing a replacement MUST follow the same order, writing the old value to each environment file, `upstream.json` and starting file the replacement wrote, in a starting file in place of the new value on that same line and keeping the rest of the file, where the new value is the value itself or, for a hashed form, any hash of it in that form, one the service made again under a salt of its own included. It MUST be refused naming the file, before anything is written, where that line is not found, is found more than once or holds anything but the new value, with each service it stopped started again and the new value in force; a change anywhere else in the file MUST NOT refuse it; and a rehearsal of it MUST name each service it would stop. Where what runs cannot be read, a replacement and the undoing of one MUST be refused before anything is written, with the value in force kept, and a rehearsal of either MUST say so; a service that reads the value and is not known to have started on it MUST NOT be reported as holding it. |
| **ARCH-R406** | lemonfiber MUST write a starting file's `{{secret:<id>\|bcrypt}}` as bcrypt of the secret's value at cost 10 with a fresh 16-byte random salt, written in the modular crypt form `$2b$10$<salt><hash>`; every other rule `ARCH-R316` and `ARCH-R318` hold a hashed form to MUST hold for it as for `\|pbkdf2`, and a replaced secret MUST be hashed afresh with a fresh salt. A value of 72 bytes or more MUST be refused, naming the placeholder and never the value: bcrypt keys on at most 72 bytes, a value's own and a terminating NUL, so the hash of such a value would also match every value beginning with its first 72 bytes. |
| **ARCH-R407** | A service MAY declare `args`, one to sixteen strings lemonfiber MUST write, in order and each as a literal, as the Compose `command` handed to the image's own entrypoint, and MUST start the service with them wherever it runs it, `plugin record` and every live proof included; an empty list, more than sixteen entries, a value that is not a string, and an entry that is empty, is longer than 256 characters or holds `$`, `{{` or a control character MUST each be refused naming the service and the entry; lemonfiber MUST NOT write `command` from anything else and MUST NOT write `entrypoint`, save on a service it writes inside another's network, whose start is written as `ARCH-R236` says. |
| **ARCH-R427** | A service MAY declare `container_hostname`, which lemonfiber MUST write as the Compose `hostname` of its entry, a literal, and from nothing else; a value that is not one DNS label of lowercase letters, digits and hyphens of at most 63, that begins with anything but a letter, that ends with a hyphen, or that is `inf`, `infinity` or `nan` MUST be refused naming the service and the value; where none is declared, lemonfiber MUST NOT write `hostname`. |
| **ARCH-R431** | A service MAY declare `schedule = { setting = "<plugin>:<name>", default = "<when>" }`, which makes it a run-and-exit service: lemonfiber MUST NOT keep it running or give it a restart policy, and MUST run it to completion, removing its container once it exits, at each time the setting's value names, and once more wherever it would otherwise restart the service, after an apply among them; whether the stack's own or a plugin's, it MUST be run, at its times, in place of a restart and for a missed fire alike, only where its profile is one a form the stack's last start ran holds or joins, every form where that start named none, so a form the operator did not choose starts no container of it, and a change of the forms run MUST take effect at the next minute its job considers; the times MUST be fired by the host's scheduler, installed through the mechanism autostart uses (`B8-R2`): a systemd timer, a launchd job or a Task Scheduler task calling `lemonfiber run <service>` every minute, which MUST run the service only where a time the value names fell due since the last minute it considered, and otherwise exit at once and record nothing, so every host fires the same times in the same zone, and no container MUST be given the engine's socket for it; a fire while a run of the service is still going MUST be skipped and recorded as skipped; where at least one fire was missed while the machine or the stack was down, lemonfiber MUST run it once at the next start; the times MUST be read on the wall clock of the operator's time zone, the one lemonfiber writes as `TZ`, and the host's where none is set; its health MUST be the exit of its last run, and a run that exits non-zero MUST make it read unhealthy with the exit code, and to the operator alone the last lines of its log with every credential in them withheld, in the doctor, `ps` and every operator dashboard, the command line's, the web's and the companion's alike, MUST raise an alert to the operator, and MUST clear on the next run that exits zero, and no member MUST see any of it; a value that is not a five-field cron expression or one of `@hourly`, `@daily`, `@weekly` and `@monthly`, and a `schedule` on a service that `speaks`, publishes a port, declares `bind`, or is the filler of an ask, MUST be refused naming the service. An operation that stops services to copy, replace or take away their files MUST first wait, for a bounded time, for a run of them that is going, MUST refuse with nothing stopped where it does not end, and MUST keep them from running until it is done; a time that falls due meanwhile MUST be looked at again after. A stop that leaves a run of a service it was to stop going MUST name the run and the command that ends it, and MUST NOT fail for it. |
| **ARCH-R438** | The web API MUST offer the action `run`, taking `service`, which MUST be carried out as `lemonfiber run <service>` is carried out and MUST answer with the `ran` kind that command answers with; it MUST be callable by the operator alone, MUST be refused to a key of any scope and to a member, and a request naming no `service` MUST be refused naming the argument. |
| **ARCH-R443** | `lemonfiber run <service> --now` MUST run a run-and-exit service at once, whether or not one of its times fell due, as a fired run is run (`ARCH-R431`): under the same lock, so that where a run of it is still going it MUST run nothing and answer as held with that reason; where the stack is not running it MUST run nothing and answer as held with that reason; and a run it starts MUST be recorded as a fired run is, its health, alert and every time that fell due while it ran skipped as `ARCH-R431` says, answering with the `ran` kind as a run that fell due; under `--dry-run` it MUST run nothing and say it would run. The action `run` MUST take `now` and carry it out as `--now` is carried out, to the operator alone as `ARCH-R438` says. The host's scheduler MUST NOT call `--now`. Where an operation that stops services to copy, replace or take away their files holds the service, `run --now` MUST run nothing and answer as held, naming the operation. |
| **ARCH-R432** | Wherever lemonfiber asks a service's `http` health path itself, at install and update, in every live proof and in `lemonfiber plugin record`, it MUST read the service up where the path answers a status from 200 to 399, or refuses a caller presenting nothing with `401` or `403`, and not up on any other status or where nothing answers; the outside watcher's monitor of that path MUST read it by the same statuses (`ARCH-R433`), and so MUST the page of a first-party filler of `dashboard.show` where it shows an entry's check (`ARCH-R434`), each on the first answer, a redirect read by its own status and not followed. A first-party dashboard whose program reads statuses by a rule of its own that no setting changes MAY keep that rule where it reads up every status named here and down every status of 404 or above and a service that does not answer, as Homepage does, which also reads up the other statuses below 404 and follows a redirect to the answer behind it; its plugin's documentation MUST say so. |
| **ARCH-R408** | A service MAY declare `bind = "proxied"`, a tier beside `loopback` and `lan` that `ARCH-R104` lets decide whether it is reachable by name: lemonfiber MUST publish its `port` and every port its `[[service.publish]]` names on the loopback interface alone, MUST give it a proxy route at its hostname as it gives a `lan` service, reaching it at its `listens` port on the stack's network, and MUST NOT publish any of its ports on another interface; where the stack runs no proxy, the reading MUST say the service is reachable on this machine alone. |
| **ARCH-R322** | A `[[secret]]` whose `of` names a service outside its plugin MAY declare `for`, naming a capability a service of the same plugin `provides`; a third-party plugin's such secret MUST declare it, and an install or update MUST be refused, naming the secret, where a third-party plugin declares two such secrets for one capability or a `for` names a capability none of its services provides. |
| **ARCH-R323** | An install or update of a third-party plugin MUST name in its reading each credential that would cross to it as `<setting>@<plugin>`, with what it is for and the service whose credential it is, MUST take an approval or a decline of each by that name, MUST NOT act while one is neither approved nor declined in that act, and MUST NOT let a credential cross that the act did not approve; each grant given or ended MUST be journalled with the operation that gives or ends it, by credential and plugin and never by value, so undoing the operation ends or restores the grant. |
| **ARCH-R324** | `lemonfiber credentials revoke <plugin> <credential>` and the `credentials-revoke` action MUST end one grant by writing every entry and connection of the plugin again without the credential and restarting the plugin's services that read it, journalled as one operation undo reverses and taking an offer as a plugin write does (`ARCH-R146`); the plugin MUST stay installed with each capability the credential was for reported unfilled for that reason, and a plugin and credential with no grant between them MUST be refused, naming the grants the plugin holds, save `core`, which [`ARCH-R1020`](plugin-manifest-secret.md) answers. |
| **ARCH-R325** | The credentials read MUST list every grant with the credential it crosses: the plugin, the capability it is for and when it was approved, and no value. |
| **ARCH-R922** | Beside each grant its secrets ask (`ARCH-R322`), the reading of an install or update of a third-party plugin MUST name every credential a connection made for one of its asks would carry, as the core derives it from the wiring the act would leave and never from anything the plugin declares: each as `<setting>@<plugin>`, with the service whose credential it is, the plugin's service that asks and the capability it asks for, once for each credential and service whose it is; where the plugin's service is the request service that asks the identity source's filler, it MUST also name, as the setting that server's administrator's password is kept under, the username and password of the media server's administrator that `establish` carries (`ARCH-R915`), which MUST cross to it, and the request service MUST be signed in through the media server, only on that grant; an ask whose connections would carry no credential MUST name nothing. The act MUST refuse a wildcard and an approval or decline standing for more than one credential. A credential declined MUST NOT cross, the act MUST go on without it, and every connection it would have carried, and the request service's sign-in through the media server where it is that administrator's, MUST be reported `not-granted` by the seed, naming the credential and `lemonfiber credentials grant` as the cure, the credentials read listing it as waiting (`ARCH-R923`). |
| **ARCH-R923** | A grant MUST hold the credential's setting and the service whose credential it was when it was approved, and the credential MUST cross on it only while that service holds that setting: where the filler of what the plugin asks is replaced, or an ask reaches a service no grant names, as an `each` ask does a curator installed after, its credential MUST NOT cross on an earlier approval, under the same setting name or another. The credentials read MUST list each such credential as waiting, with the plugin, its service that asks, the capability and the service whose credential it is, and the seed MUST report its connection `not-granted` with the cure; `lemonfiber credentials grant <plugin> <setting>` and the `credentials-grant` action MUST be the act that approves one, rehearsed and taking an offer as `credentials-revoke` does (`ARCH-R324`), journalled as one operation undo reverses. An update of the plugin MUST name, of what its asks would carry, only the credentials no grant it holds covers, and MUST be refused while one of them is neither approved nor declined; a grant for an ask the updated plugin no longer makes MUST end with the update. A grant recorded without the service whose credential it is MUST count as none, never as one for any service: its credential MUST NOT cross, and MUST be listed as waiting and reported `not-granted` as one nobody approved is. |
| **ARCH-R924** | A grant MUST end when its plugin is removed, when the service whose credential it carries is removed or passed over for what the plugin asks, when it is revoked (`ARCH-R324`) and when the operation that gave it is undone, journalled with the operation that ends it; each end MUST write the plugin's secrets file and environment entries again without the credential and restart the plugin's services that read it, and the next seed MUST report each connection the credential carried `not-granted` with its cure (`ARCH-R922`); an entry a connection made inside the plugin's service MUST be left as it is. Where the operation undone is an install that also minted a secret for the plugin, its containers MUST be taken off the machine instead of restarted, and each of its files that remains MUST be written without either. Because lemonfiber cannot take back a copy a plugin's service already holds, the reading of every end MUST say that the plugin may still hold the credential and MUST offer `lemonfiber credentials --rotate <setting>` as the remedy, and lemonfiber MUST NOT rotate it unasked. |
| **ARCH-R925** | No reading, report, journal entry, log line or answer of the command line, the web API or the companion MUST carry the value of a credential a grant names; every grant asked, given, declined, waiting and ended MUST be held in one shape, which the command line renders and the web API answers as it is. |
| **ARCH-R945** | An operator credential the core hands a capability's filler over its contract, the Usenet login through `download.usenet`'s `set_provider` (`ARCH-R927`), named `USENET_PASS`, and the operator's indexer through `indexer.search`'s `add_indexer` (`ARCH-R937`), named `INDEXER_APIKEY`, MUST reach a third-party plugin's service, the filler or the service its adapter fronts, only on a grant whose owner is the operator. The reading of an install or update of a third-party plugin a service of which would fill that capability in the wiring the act leaves MUST name it as `<setting>@<plugin>`, as the operator's own, with the capability and that service, whether or not the settings hold it, and the act MUST take its approval or decline as every grant's (`ARCH-R323`); an update MUST name it only where no grant the plugin holds covers it (`ARCH-R923`). A grant MUST hold its owner, a service, named by `of`, or the operator, with no `of`, and every grant of a service's credential MUST carry `of` as before; the command line, the web API and the companion MUST read that owner. The credential MUST cross on an operator's grant only while a service of the plugin fills the capability, and the grant MUST end, as `ARCH-R924` ends one, once none does. |
| **ARCH-R946** | Where no grant covers an operator credential for a third-party plugin's filler (`ARCH-R945`), declined, never asked by an act before that rule, or ended, the core MUST NOT hand it to that filler: the seed MUST report the filler's connection `not-granted`, naming the credential and `lemonfiber credentials grant <plugin> <setting>`; a `lemonfiber config set` of the credential MUST report that filler not updated, saying why and naming that command; the credentials read MUST list it as waiting with the plugin, the service and the capability; and the doctor MUST warn of each such credential, saying that the plugin's service is not handed it until the operator approves it and naming that command. None of them MUST carry the credential's value. |
| **ARCH-R336** | A setting or secret whose operator value a service needs to start or pass its health check, and which lemonfiber cannot mint, MUST declare `recorded_with`: the stand-in `lemonfiber plugin record` gives it in the operator's place, either a constant that reaches no third party (an address from a documentation range, a provider the service names `custom`) or `minted`, 32 random bytes made for that run alone and written in base64. The recorder MUST run the service with those stand-ins and never with an operator's value. Every other setting a container it starts for a recording reads MUST hold its declared default (`ARCH-R231`), save `timezone` and `locale`, which MUST hold what the core publishes where nothing is recorded, as an install nobody changed holds them, and a setting or a secret whose `needs` those stand-ins and defaults leave unmet MUST NOT be written there, as an install does not write it (`ARCH-R349`); this holds for the service, each sibling it `joins`, the adapter that `fronts` it and that adapter's rehearsal, and not for a run, whose environment `ARCH-R284` fixes. The recorder MUST grant the service what its `shape` grants as lemonfiber runs it. Every recording taken with stand-ins MUST say so in its note, naming each variable that held one and none that held a default or was not written. The live run of `REPO-R93` MUST hold such a service to starting under its posture, passing its health check and answering each probe with the stand-ins, and MUST NOT skip it. |
| **ARCH-R933** | A recording, a proof that runs a service's own program and an adapter lent for an import MUST give a secret that declares neither `recorded_with` nor `minted` no value, as lemonfiber gives it none until the operator enters it: no environment variable and no `upstream.json` field MUST hold it, and a `{{secret:<id>}}` placeholder naming it in a starting file MUST be written as an empty string. A secret that declares `minted` MUST be minted for the run in its shape, and one that declares `recorded_with` MUST be given its stand-in. |
| **ARCH-R337** | *Withdrawn: a manifest names no key an earlier release kept a value under. The number is not reused.* |
| **ARCH-R338** | A service MAY declare `rebuilt`, relative paths beneath its configuration directory that it rebuilds when they are missing, and a path that is absolute, holds `..` or interpolates MUST be refused naming it; every backup MUST leave out exactly the paths each service's `rebuilt` names, but for the file an unmanaged guard keeps its guard in (`ARCH-R1038`), MUST skip one the service does not hold, and MUST NOT leave out anything beneath a configuration directory that no manifest names. |
| **ARCH-R356** | A service MAY declare `certificate`, a table of `key` and `certificate`, each a relative path beneath its configuration directory, and `names`, one to eight host names of lowercase letters, digits, `-` and `.`, each at most 253 characters; a path that is absolute, empty, holds `..` or interpolates, the two paths alike, a path a starting file of the service ships, a name outside that shape, and `certificate` on a service that provides `stream.guard`, whose certificate the core already makes, MUST be refused naming the field; before the service first starts, lemonfiber MUST make a self-signed certificate made out to every name in `names`, signed by nothing outside the house, and write its private key, readable by its owner alone, and then the certificate at those paths, each through no link and refused naming the path where a step to it leaves the configuration directory or is a link; it MUST keep both and present them unchanged on every later start, making them again only where neither is there and refusing to start the service, naming both, where only one is; it MUST NOT write the key to any log, journal, rehearsal or diagnostic, nor show it anywhere; and lemonfiber MUST NOT run a program a plugin ships to make or write either. |
| **ARCH-R339** | A service that `fronts` another MAY declare `shares_config`, an absolute path that is not `/`, does not lie within `/data` and is no other of its mounts' targets, and lemonfiber MUST mount the whole configuration directory of the service it fronts there, read-write, and no path inside that directory; a service that does not `fronts` declaring it MUST be refused naming the field, lemonfiber MUST write no other mount of one service's configuration directory into another's container but a `rehearsal` (`ARCH-R554`), and the reading of an install or update MUST say that the adapter writes its upstream's files. |
| **ARCH-R553** | A service that `takes_data` MAY declare `data_ro`, and lemonfiber MUST then mount the data root at `/data` read-only; a service declaring `data_ro` without `takes_data` MUST be refused naming the field. |
| **ARCH-R554** | An adapter that declares `shares_config` MAY declare `rehearsal`, naming by `service` a sibling service of the same plugin and by `at` an absolute path held to the rules `shares_config` is held to and not its path; lemonfiber MUST mount the sibling's whole configuration directory at `at`, read-write, and no path inside it, and MUST refuse naming the field a `rehearsal` beside no `shares_config`, one naming a service of another plugin or none, a sibling pinned to an image digest other than that of the service the adapter `fronts`, a sibling that speaks a contract or publishes a port, and a sibling that does not declare `network.internal = true` (`ARCH-R435`). |
| **ARCH-R917** | A service MAY declare `joins`, naming other services of the same plugin by id; lemonfiber MUST put every service of the plugin that declares `joins` and every service one names on one network that no service of another plugin or of the stack joins, with no route off the host, and MUST refuse, naming `service <id>.joins`, a name that is not another service of the same plugin and a name given twice. |
| **ARCH-R918** | A service another service of its plugin names in `joins` MUST NOT speak, provide or ask a capability, publish a port, declare `network` or `egress`, be named by a `[[wiring]]` or be fronted by an adapter, each refused naming `service <id>.joins` of the service naming it; lemonfiber MUST give it no network of its own, so it is on its plugin's network alone and has no route off the host on any network, and MUST write no fence for it. |
| **ARCH-R978** | A service MAY declare `with`, naming another service of the same plugin by id; lemonfiber MUST refuse, naming `service <id>.with`, a name that is no other service of the same plugin, the service's own id, and a `with` that, followed from service to service, comes back to a service it started from. |
| **ARCH-R979** | lemonfiber MUST start a service declared `with` another only where that one is started, MUST stop it whenever that one is stopped, and MUST hold it back wherever that one is held back, naming it as waiting for that one; it MUST hold back, with the service it is written beside, the fence or egress it writes beside a held service, and every joined sibling that every service naming it in `joins` is held. |
| **ARCH-R987** | A service a speaker of `owner.claim@1` claims, the service that speaker `fronts` or the speaker itself where it fronts none, MAY declare `accounts_in`, naming by id the other services of the same plugin whose mount trees keep the accounts that decide who holds it. lemonfiber MUST refuse to install a manifest, as `PLUGIN-3` (`REFUSED`), naming `service <id>.accounts_in`, where it names an id that is no service of the same plugin, the service's own id or a service declaring no `mount`, or where a service no speaker of `owner.claim@1` claims declares it, and the checks a plugin's own source is held to before release MUST refuse it the same way. Where `owner` answers `Theirs` for a service declaring `accounts_in`, seed's refusal of it and the doctor's report of it MUST say that only a part holding no account can be claimed, naming the service, and MUST name as the remedy removing the plugin, deleting the mount tree of each service `accounts_in` names, by its path on the machine, and installing the plugin again; where the service declares none, they MUST name as the remedy resetting the service's configuration and running `lemonfiber seed`. Each of these remedies MUST come after how the account is given, where `ARCH-R1106` takes it, and MUST be named as the one for an account the operator did not make. |
| **ARCH-R342** | lemonfiber MUST name each credential it records for a service of the stack or of a first-party plugin `<CAPABILITY>[_<QUALIFIER>][_<N>]_<ENDING>`: the capability the service provides first, in the order its manifest lists them, or `identity.source` for an administrator's password on the service filling it, in upper case with `_` for `.` and `-`; the qualifier, for `library.curate` the media type the service files first, for `media.serve` none on the service filling `identity.source` and the media type it serves first on any other, and none for any other capability; the ordinal `ARCH-R347` assigns; and the ending `API_KEY`, `PASSWORD`, `USERNAME` or `ADMIN_PASSWORD`. |
| **ARCH-R347** | Where two services of the stack or of first-party plugins would be given one credential name (`ARCH-R342`), each after the first, in the order they were installed, and for services already installed when names are first assigned in the order the stack lists them, MUST be given the ordinal `2`, `3` and so on after the qualifier; lemonfiber MUST record each ordinal with its service once, journalled, MUST NOT give it to another service while that one holds it, and MUST NOT move it when another service leaves. Where two services hold one ordinal for the same capability and qualifier all the same, lemonfiber MUST keep and read the credentials of neither under that name, and `lemonfiber doctor` MUST name those services and the setting that gives each an ordinal of its own. |
| **ARCH-R348** | A setting reference MAY declare `one_of`, the values its service accepts, each a constant or `{ values, needs }` naming values that are choices only where `needs` is met, and a setting reference or a `[[secret]]` MAY declare `needs`, a table from setting names to the values under which it is read; `one_of` MUST list at least one value and none twice and MUST be declared on at most one reference to a setting in a manifest, holding wherever the manifest reads that setting; a reference's `default` MUST be one of its setting's values unless the reference declares `recorded_with`; every setting `needs` names MUST be one the same service reads and not the one the reference reads, listing only values that setting's choices hold where it declares them; and a manifest failing any of these MUST be refused naming the variable or the secret and the setting. |
| **ARCH-R349** | `needs` MUST be met where every setting it names holds one of the values it lists, the operator's value or the default where none is recorded; where a reference's `needs` is not met lemonfiber MUST NOT write its variable, and where a secret's is not met lemonfiber MUST NOT ask for or write that secret and MUST keep a value already held. |
| **ARCH-R998** | A secret that declares `needs` MUST reach a service only through its environment or an adapter's `upstream`: a manifest whose starting file, or a file that stands in for one in a recording, names such a secret in a `{{secret:<id>}}` placeholder, in any form, MUST be refused naming the file, the placeholder and the secret, by an install and by each command `ARCH-R997` names. Where an adapter is handed such a secret in its `upstream`, the settings its `needs` names MUST be ones that adapter reads, held to `ARCH-R348`; `upstream.json` MUST leave the field out while the `needs` are not met, in an install, an update and a recording alike; and a change of a setting that turns them met or unmet MUST write `upstream.json` again and start the adapter again where it runs. A secret that declares both `minted` and `needs` MUST be minted at install and held, and MUST be written nowhere until its `needs` are met (`ARCH-R349`). |
| **ARCH-R940** | A setting reference MAY declare `description`, and an entry of its `one_of` MAY be written `{ value, description }`, with `needs` where the value is a choice only under it, describing that one value; a constant and a `{ values, needs }` entry MUST still be read as before. A description MUST be plain text of one paragraph, at most 280 characters, holding no line break, no tab, no control character and no character Unicode draws as nothing (its format characters and default-ignorable code points), and the reader of `stack.toml` and of `plugin.toml` alike MUST refuse any other, naming the reference and what a description holds. A setting MUST be described on at most one reference in a manifest, and a second description of it MUST be refused naming both references and that one is kept; a reference to a setting the core publishes (`ARCH-R231`) MUST NOT declare one. Where no reference describes a setting an `opens` of `egress` names (`ARCH-R496`), lemonfiber MUST describe it from each such `opens`: the service, its `hosts` and its `name`, without any character this row refuses in a description, and every other setting that has to be on too; and where no variable reads it, lemonfiber MUST give it the choices `on` and `off`, each saying what is then open or closed. That description MAY be longer than 280 characters. |
| **ARCH-R350** | A setting's choices MUST be the values its `one_of` lists whose `needs` the other settings' values meet; `lemonfiber settings set` and `settings clear`, and the web API's writes that take what they take, MUST take one or more settings in one act and check them together; a value outside its setting's choices, and an act that leaves another setting's recorded value outside its own, MUST be refused naming the setting, the value and the choices it has, and MUST change nothing. The same act MUST take the name of one or more secrets the filler of `network.egress-guard` signs in with, and MUST try them with the settings it moves before any of them is written: what is tried together MUST be kept together or not at all, also where the act is cut off, and one undo MUST put back all of it. A secret MUST be named without its value: the command MUST read each value from standard input alone, without echoing it at a terminal, one to a line in the order they are named, and the action from its request body alone. Where a value is given beside a secret's name on the command line, the act MUST be refused before anything else, saying that what is typed there may stay in the shell's history, and MUST NOT repeat the value. A change of the provider alone, while a login for the one before it is held, MUST be refused, giving the command that takes the provider and its login together. A login of which only one of two parts is given MUST be refused, naming both. |
| **ARCH-R1007** | A setting reference in a service's `env` MAY declare `reached_at = true`, saying that the variable holds the addresses the service answers at, each a host or `<host>:<port>`, with a comma between them. lemonfiber MUST write there, each once, in lower case and in this order: `localhost` with the port the service is published on; where the household reaches the service on a port, its own or the one the stack's proxy publishes in its place, the host of the address lemonfiber hands the household for it (`G5-R8`, `G5-R9`), read from what composes that address, and the address recorded as `lan-host` where another device could reach it, each with that port; `<hostname>.<domain>`, the name the stack's proxy answers the service at, where the recorded domain is one a network resolves; and then each entry of the operator's value, or of `default` where none is recorded. An IPv6 address MUST be written in brackets where a port follows it. The variable MUST be written again when any of these changes, and every reading of the settings MUST list the service among the readers of `lan-host` and `domain`. A manifest MUST be refused naming the variable where `reached_at` is anything but `true`, stands on a service the household does not reach, on more than one variable of a service, or beside `one_of`, `needs` or `recorded_with`, or where an entry of `default` is not a host name or an IP address, with or without a port, `*` among them. lemonfiber MUST NOT write `*` but where it is the operator's whole value, which MUST then be written alone, as recorded, and `lemonfiber settings set`, the web API's write and every listing of the setting MUST say that the service then answers at any address. A write MUST refuse any other value holding an entry that is not a host name or an IP address, with or without a port, naming the entry. Such an entry recorded before MUST be left out of the variable and named by every listing of the setting and by the doctor. |
| **ARCH-R462** | `lemonfiber settings set` and `lemonfiber settings clear` MUST name, beside each setting they move, the default it falls back to: a cleared setting as written again at its default, by its value or as `empty`; a setting at its default before the change as at its default, by its value; a value equal to its default as the same as its default; where the readers' defaults differ, each reader whose `needs` are met with its own; and where nothing declares one, that nothing is written for it. |
| **ARCH-R351** | Where a reference that declares `recorded_with` has its `needs` met and no operator value is recorded, where a secret that declares `recorded_with` has its `needs` met and holds no value, or where a setting a service reads holds a value outside its choices, lemonfiber MUST write the rest of the project and MUST NOT start that service, any service that runs through it, or any service declared `with` it (`ARCH-R979`); status, the doctor and each rehearsal of an install, an update or a settings change MUST name the service and each setting or secret it waits for, with the choices where it has them and never by value; and the act that gives the last of them MUST start the service where `ARCH-R980` lets it start, and otherwise leave it to the next start of a form that holds it. |
| **ARCH-R926** | A service held back under `ARCH-R351`, itself or as one running through a service held back, MUST fill no capability while it waits: lemonfiber MUST NOT offer it to any service asking for a capability it provides or ask it over any contract, and no connection a seed pass reports MUST name it as unfilled, unreached or skipped. The act that gives the last of what it waits for MUST offer it as any other filler, and one that takes a value it needs away again MUST hold it back and offer it to nobody once more. Status, the doctor and each rehearsal MUST still name it and what it waits for as `ARCH-R351` holds, and while it is in the stack here (`B1-R23`) it MUST stay among the services a seed pass watches and measures: whatever fills `status.watch` MUST be given its monitor, which shows it down while it waits, and its metrics MUST be derived as any other service's. |
| **ARCH-R932** | A secret handed to an adapter in its `upstream` MUST hold the adapter back under `ARCH-R351` as a secret a service reads in its environment holds that service back: where it declares `recorded_with`, has its `needs` met and holds no value, lemonfiber MUST NOT start the adapter or any service that runs through it, and status, the doctor and each rehearsal MUST name the adapter and the secret as `ARCH-R351` holds. |
| **ARCH-R958** | An install or an update of a plugin MUST start only the plugin's services `ARCH-R351` does not hold back, MUST ask only their proofs, and MUST record the plugin, where those hold, with the proofs of each service held back owed. A service owed a proof MUST be started only by a first start of it (`ARCH-R982`), which asks every proof owed it once it answers; where one does not hold, that start MUST report the proof and what it found, MUST stop the service again and MUST leave the value given in place, and the proofs stay owed; every other start MUST leave it held. |
| **ARCH-R976** | lemonfiber MUST mark each service an act stopped again because a proof owed it did not hold (`ARCH-R958`) with each such proof and what it came to, and each service such a proof did not hold for that the act could not stop again with those proofs and why it could not be stopped, and MUST keep each mark in the record of what is installed, so a restart of lemonfiber keeps it. The status read MUST carry each mark with the service it is on, over the web API and in `lemonfiber status`, and the web console MUST show it wherever it shows that service. Once a service marked as left running is stopped, its mark MUST become that of a service stopped again, with the proofs it named. A mark MUST be cleared once the proofs it names are asked again and hold; once an update starts the service and every proof the new version states holds, a proof the mark names that the new version no longer declares among them; once the service is removed, with its plugin or by an update that no longer declares it; and at no other time. Each proof a mark names, with what it came to, and why a service left running could not be stopped, MUST be given to the operator alone, by the per-run token or the operator's session: every other credential that reads the status read or what is installed, a key of any scope and a household member among them, MUST be told the service is marked and whether it stands stopped again or left running, and MUST NOT be given those proofs or that reason. `lemonfiber plugin prove <plugin>` MUST start, as a first start (`ARCH-R982`), each service of that plugin that is marked and owed a proof and does not run. Where anything else holds such a service back, it MUST refuse and start nothing, in the words a start naming that service is refused with. Where the engine does not say what runs, it MUST refuse and start nothing. One that still runs because it could not be stopped MUST be neither started nor restarted while it is marked: its owed proofs MUST be asked where it runs, and where one does not hold it MUST be stopped as the first attempt tried, saying so where that fails too. Until it is agreed to it MUST name each such service, whether it runs, and each proof it would ask, and MUST start, ask and stop nothing. Where no service of that plugin is marked with a proof owed, it MUST work as it did, and start nothing. `lemonfiber status` and the doctor MUST name that command for each marked service. |
| **ARCH-R977** | While a service carries a mark `ARCH-R976` keeps, `GET /api/capabilities` answered to a household member's session MUST say, for each of that member's acts the capability the service fills serves, of playing, asking for something, live TV and signing in, that it is not working right now, in a sentence written for the household (`G4-R16`), and MUST say nothing of an act the member may not do. Each sentence MUST say the operator has been told, and MUST name no service, proof, secret, setting or state of the stack (`G2-R16`, `N3-R10`). An act MUST be named only while such a mark stands. |
| **ARCH-R343** | A service that speaks a contract MAY declare `contract`, the port it speaks its contracts on inside its container, which MUST default to `listens`; lemonfiber MUST publish that port on the loopback interface alone, at a port the engine chooses, and MUST reach the service's contracts there and nowhere else; where it differs from `listens`, no published port, ask or proxy route MUST reach it; and a `contract` declared by a service that speaks nothing, or equal to the inside port of `port` or of a `[[service.publish]]` entry where it differs from `listens`, MUST be refused by name. |
| **ARCH-R344** | A service that speaks a contract and names no `fronts` MUST be its own upstream: `lemonfiber plugin record` MUST start it from the digest the manifest pins, or from the image `--adapter` names ([ARCH-R285](plugin-manifest.md)), as lemonfiber runs it and with the key it mints, MUST ask it every case of each contract it speaks as [ARCH-R296](plugin-manifest.md) asks an adapter, and MUST write each with `recorded_from` as its own pin; the live pass of `REPO-R93` MUST hold it to those recordings; and every release its `about` names (`F14-R13`) MUST be its own, at the digest its own recordings were taken from, and it MAY name none, since no image can carry its own digest. |
| **ARCH-R367** | *Withdrawn: a recorded run reaches nothing outside the recording, so no case is left as recorded; a case reaching a host outside the stack is taken against a stand-in for that host (`ARCH-R947`, `ARCH-R950`). The number is not reused.* |
| **ARCH-R446** | A service whose image is built on an upstream's image MAY declare `built_on`, the upstream image's registry path as `image` and the release it was built from as `release`; `lemonfiber plugin provenance` MUST refuse a `built_on` whose `image` and `release` the pinned image's build provenance does not record as an image the build started from, naming the service and what the provenance records; and an adapter that `fronts` such a service MUST name `built_on.release` as the upstream release it supports (`F14-R13`). |

## Related

- [ADR-0021](../../00-overview/decisions/0021-a-plugin-is-data-and-lemonfiber-writes-its-container.md) — the decision this contract implements
- [ADR-0048](../../00-overview/decisions/0048-a-part-without-a-port-is-proved-by-running-its-own-program.md) — a proof that runs the image's own program
- [plugin-manifest-proof](plugin-manifest-proof.md#what-a-recording-is) — every recording taken again by the core when a pin moves
- [ADR-0046](../../00-overview/decisions/0046-the-stores-are-filled-once-at-the-cutover-and-a-secret-never-enters-the-journal.md) — when the environment file is filed, and what the journal keeps of a secret
- [plugin-manifest-service](plugin-manifest-service.md) — what a plugin runs, field by field
- [stack-manifest](stack-manifest.md) — the vocabulary a plugin's service is declared in, and the whole-stack manifest this is not
- [bundle](bundle.md) — the profile a first-party plugin's services sit in, the ids it reserves, and the stack's choices and links by name
- [capability-vocabulary](capability-vocabulary.md) — the names `provides` may carry and the probes a `[[claim]]` binds
- [extension-points](extension-points.md) — the points a `[[contribution]]` is made at and the row each one takes
- [versioning](versioning.md) — the three version identifiers, and the window this one does not share
- [web-api](web-api.md) — `ARCH-R78`–`ARCH-R82`, the capability negotiation this reuses and the tolerance rule it inverts
- [F3](../../10-functional/features/f-extensibility/f3-stack-manifests.md) — what a plugin is
- [F7](../../10-functional/features/f-extensibility/f7-plugin-provenance.md) — what stays readable once one is installed
