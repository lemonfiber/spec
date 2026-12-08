# Contract: `plugin.toml` — `[[service]]`

**Status:** Accepted

Part of the [`plugin.toml` contract](plugin-manifest.md): each service a plugin runs,
declared field by field. The requirements this page describes are listed with the rest
of the contract's, under [Requirements](plugin-manifest.md#requirements).

## `[[service]]` — what runs

Declared in the one service model every Compose entry is written from
([ADR-0043](../../00-overview/decisions/0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md)).
A first-party plugin, a third-party plugin and [`stack.toml`](stack-manifest.md#service)
declare a service in the same fields, with the same types and the same validation, and
whether a plugin is first-party decides whether it may be installed and which
credentials reach it, never what it may say (`ARCH-R225`). The set of fields *is* the
set of things a service may ask for of the machine, which is the substance of ADR-0021:
it is wider than one shape, and still closed and typed.

**One or more, and the reason for more is not generality.** A plugin is one
thing an operator installs and one thing they remove, and that thing is often
two containers: a media server and the reader of its watch history, a service
and the sidecar that indexes it. The two differ in exactly the way the format
exists to record — one faces the household on `lan`, the other is an operator
surface with no business being reachable from the sofa; one is `important`,
the other `enhancing` — so a format permitting one forces the author to put both
halves on the wider tier, or to publish two plugins an operator then keeps in
step by hand. Neither is a thing to ask of somebody, and the second is how a
household ends up with an admin page on its network.

What more than one costs is three questions a single service never raised, and
each is answered rather than deferred:

- **Which service a hostname is about.** `[[wiring]]` names it, and is an array
  rather than a table for that reason alone.
- **Which service a proof or a contributed check asks.** Each names it, and must
  where the plugin declares more than one.
- **Which service answers for a capability.** Exactly one may declare a given
  core name — see below.

Service ids are unique within the manifest as well as across the stack, which
was not a rule anything could break while there was one of them. Two services
sharing an id is not a collision with anything installed; it is one name for two
containers, and every rule that reaches for a service *by* that name would reach
one of the two and say nothing about the other.

```toml
[[service]]
id     = "plex"
name   = "Plex"
image  = "docker.io/plexinc/pms-docker"
digest = "sha256:4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
tag    = "1.41.3.9314"
port   = 32400
bind   = "lan"
health = { kind = "http", path = "/identity", timeout_s = 90 }
criticality = "important"
media_types = ["movies", "tv"]
takes_data  = true
provides    = ["media.serve", "plex:direct-play"]
config_path = "/config"
shape       = "render"
memory_mib  = 600

[[service.mount]]
from = "transcode"
to   = "/transcode"

[service.env]
PLEX_CLAIM = { setting = "plex:claim-token", default = "" }
```

A service that has no network of its own, with a memory ceiling:

```toml
[[service]]
id            = "transmission"
name          = "Transmission"
image         = "lscr.io/linuxserver/transmission"
digest        = "sha256:0d2a7c9be1a3f4e6c8b5d7f9e1a3c5b7d9f1e3a5c7b9d1f3e5a7c9b1d3f5e7a9"
tag           = "4.0.6"
port          = 9091
bind          = "loopback"
criticality   = "core"
takes_data    = true
user_mode     = "puid-env"
mem_limit_mib = 512
network       = { via = "network.egress-guard" }

[service.env]
TRANSMISSION_WEB_HOME = "/usr/share/transmission/public_html"
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | ✔ | Unique within this manifest, across the stack **and** across every installed plugin. A collision is refused, naming both. |
| `name` | string | ✔ | Human-facing |
| `image` | string | ✔ | Registry path, without tag or digest |
| `digest` | string | ✔ | `sha256:…`. What actually runs. |
| `tag` | string | ✔ | The human-readable version the digest corresponds to. Recorded and shown; never resolved. |
| `built_on` | table | | Only on a service whose image is built on an upstream's: `image` (✔), that upstream image's registry path as its build names it, and `release` (✔), the upstream's release it was built from, as that image tags it. Refused where the image's build provenance records no such base (`ARCH-R446`). |
| `port` | integer | | The port it is published at on the host: its primary UI/API port. Omitted for a service that publishes nothing. |
| `bind` | enum | ✔ if `port` | `loopback` \| `lan` \| `proxied`. A **tier**, not an address, and every port the service publishes is published on it — see [ports](#ports--the-tier-is-lemonfibers-the-numbers-are-the-manifests). |
| `publish` | array of tables | | Each further port it publishes on its tier: `port`, on the host (✔), and `listens`, inside the container (default `port`). Only where `port` is declared. |
| `health` | table | | As `stack.toml`. Absent means lifecycle waits on container state only. |
| `criticality` | enum | ✔ | As `stack.toml`. `critical` only with `shape = "egress-guard"` — see below. |
| `reaches` | string | | Where this service's own requests go, as `stack.toml` declares it. Both this and `asks_for` or neither; a first-party plugin's service declares both (`F2-R10`, `ARCH-R270`). |
| `asks_for` | string | | What it asks for there, as `stack.toml` declares it. Never blank (`ARCH-R270`). |
| `media_types` | array | | Which media types it handles, in `stack.toml`'s vocabulary. Drives root-folder seeding, which is how a plugin's service is pointed at the library the stack already fills. An upstream an adapter fronts declares the media it files whenever the adapter speaks a contract asked once per media type, and an adapter declaring its own declares the same ones ([ARCH-R376](capability-contracts.md)). |
| `takes_data` | bool | | `true` if it needs the data root mounted at `/data`, from the operator's [storage setting](plugin-manifest.md#the-data-root--one-setting-every-data-mount). Default `false`. |
| `provides` | array | | The capabilities this service claims (`F4-R1`). Core names from the published vocabulary; a plugin's own MUST be namespaced (`F4-R4`). At most one service of a plugin may declare a given core name — see below. |
| `config_path` | string | | Where inside the container its configuration directory is mounted. Default `/config`. |
| `config_ro` | bool | | `true` to mount the configuration directory read-only. Default `false`. |
| `shares_config` | string | | Only where it `fronts`: an absolute path inside this adapter where the whole configuration directory of the service it fronts is mounted, so it writes that service's own files — see [`shares_config`](#shares_config--an-adapter-writing-its-upstreams-files) (`ARCH-R339`). |
| `rebuilt` | array | | Relative paths beneath its configuration directory it rebuilds when missing, a cache or a log, which every backup leaves out — see [`rebuilt`](#rebuilt--what-a-backup-leaves-out) (`ARCH-R338`). |
| `mount` | array of tables | | Each further path mounted from its own mount tree, `./mounts/<id>`, which lies apart from its configuration directory: `from` (✔), `to` (✔) and `ro` (default `false`) — see [mounts](#mounts--from-its-own-tree-and-nowhere-else). |
| `tmpfs` | array | | Absolute paths given scratch space in memory, empty whenever the container starts. |
| `env` | table | | Its environment: a variable's name to one of four typed kinds of value — see [environment](#environment--four-kinds-of-value). |
| `args` | array | | The arguments handed to the image's own entrypoint, for an image that runs nothing until it is told what to: one to sixteen constant strings, each 1 to 256 characters, none holding `$`, `{{` or a control character. Written as Compose `command`, each a literal. Absent means the image's own command (`ARCH-R407`). |
| `container_hostname` | string | | The name its container knows itself by, written as Compose `hostname`. One DNS label of lowercase letters, digits and hyphens, at most 63 of them, beginning with a letter, not ending with a hyphen, and none of `inf`, `infinity` and `nan`, so no program reading its own hostname as a value takes it for a number. Absent means the engine's own, which is drawn from the container's id and can read as one, as `77e670703184` does (`ARCH-R427`). |
| `user_mode` | enum or table | | `image` \| `puid-env` \| `uid` \| `{ uid_env = "<NAME>", gid_env = "<NAME>" }`. Who the container runs as. Default `image`, and `uid` where the service speaks a contract or is `confined` — see [who it runs as](#who-it-runs-as-and-how-tightly-it-is-held). |
| `posture` | enum | | `standard` \| `confined`. How tightly the container is held, as declared. Default `standard`. `confined` only where the plugin's own CI runs the image under it. |
| `memory_mib` | integer | | The memory it expects to need, in MiB. An estimate, summed into a form's footprint (`B1-R18`) and never written as a limit. |
| `mem_limit_mib` | integer | | The most memory the container may hold, in MiB, written as its limit. |
| `network` | table | | `{ via = "<capability>" }`: it runs inside the network of the service that fills that capability, and has none of its own — see [`network.via`](#inside-another-services-network--networkvia). `{ fenced = true }`: its own requests go to addresses others hand it, so it runs inside a fence that refuses every private address — see [`network.fenced`](#fenced-from-every-private-address--networkfenced). `{ internal = true }`: it reaches the stack's own services and nothing else, so it runs inside a fence that refuses everything outside its own networks — see [`network.internal`](#held-inside-the-stack--networkinternal). One of `via`, `fenced` and `internal`, never two. |
| `egress` | table | | The hosts outside the machine it reaches, and the only ones: lemonfiber writes an egress service beside it that carries it to those hosts and nowhere else, and gives it no route off the host of its own. `hosts` (✔), those it reaches whenever it runs; `opens`, those it reaches only while one setting or the Plex link's mode opens them; and `read_at`, the version of it they were read from — see [`egress`](#reaching-out-through-an-egress--egress) (`ARCH-R498`, `ARCH-R496`). Not beside `via`, `fenced`, `internal`, `speaks` or `bind = "loopback"`. |
| `listens` | integer | ✔ if `speaks`, or where it answers on a port other than `port` | The port it answers on inside the container: where `port` is published to, and where the services that ask and the proxy reach it, and lemonfiber where it declares no `contract`. Default `port`. |
| `contract` | integer | | Only where it `speaks`: the port it speaks its contracts on inside the container, published on the loopback interface alone and reached by lemonfiber and nothing else. Default `listens`. Declared apart from `listens` where the service also answers the household or another service, so neither reaches its contract routes (`ARCH-R343`). |
| `speaks` | array | | Each capability contract the service answers as an adapter, written `capability@major` from `contract/capabilities/index.json` (`ARCH-R200`), or `capability@major.minor` to name the minor it answers up to, read as minor `0` where none is named (`ARCH-R508`). A service that speaks a contract is asked over it, and no other way. See [capability-contracts.md](capability-contracts.md). |
| `upstream` | table | | Only where it `speaks`: each field of the `upstream.json` lemonfiber writes for this adapter, to `{ secret = "<id>" }` naming a secret the plugin holds, usually one it [mints](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held) (`ARCH-R317`). |
| `fronts` | string | | Only where it `speaks`: the plugin's own service this adapter stands in front of, the upstream it answers its contracts for. It names another service of the same plugin, one that speaks no contract, and its conformance recordings are taken against the digest that service is pinned by. Absent where the service is its own upstream, answering its contracts itself, and then its recordings are taken against its own pin (`ARCH-R344`). |
| `outside` | table | | Only where it `fronts`: each conformance case it is asked that reaches a host outside the stack, written `<capability>@<major>/<case>`, to that host, as `{ "owner.claim@1/claim-answers" = "plex.tv" }` where claiming exchanges the operator's code at plex.tv. `lemonfiber plugin record --check` leaves such a case as recorded rather than reaching that host from CI, names it with its host, and still requires its recording, which the author takes with `lemonfiber plugin record` (`ARCH-R367`). |
| `native` | string | | The API this service answers the stack's other services in, by the name those services know it by (`jellyfin`, `plex`, `emby`). Declared on the upstream an adapter `fronts`, where other services reach that upstream directly rather than through the adapter: a request service is set up against a media server in the media server's native API (`F14-R26`, `ARCH-R221`). |
| `certificate` | table | | A self-signed certificate lemonfiber makes for the service and writes beneath its configuration directory before it first starts: `key` (✔) and `certificate` (✔), relative paths, and `names` (✔), the host names it is made out to — see [`certificate`](#certificate--one-lemonfiber-makes-for-it) (`ARCH-R356`). Not on a service that provides `stream.guard`, which the core makes one for already. |
| `replaces` | string | | An id the [bundle reserves](bundle.md#the-reserved-register), of the service this service moves in place of: the same container name, configuration directory and data, so an install moves the bundled service rather than running beside it (`ARCH-R299`). It names the service's own id, and only that service may take the reserved id, port and hostname (`ARCH-R222`). Only a first-party plugin's install honours it (`F14-R29`), and the service keeps the stack's setting, secret and credential names for that id, so the move migrates none (`ARCH-R273`). |
| `shape` | enum | | `egress-guard` \| `render`. The one privileged shape lemonfiber writes for this service, from a closed set; each names who may declare it, and the operator approves it apart from the offer — see [shapes](#shapes--the-only-route-to-a-device-or-a-privilege) (`F14-R12`, `F14-R21`, `ARCH-R237`, `ARCH-R238`). |

### The image is named by digest

`F3-R8` requires a referenced image to be pinned. A tag is not a pin: it is a
name the publisher can repoint, so the image reviewed and the image run can
differ with nothing in the manifest changing. That is the same reasoning
[ADR-0009](../../00-overview/decisions/0009-action-pinning.md) applied to
workflow actions — *whoever can move the ref changes what every consumer runs,
unreviewed at the consumer* — and it applies with more force here, because the
consumer is an operator's home machine rather than a CI runner.

So `digest` is what lemonfiber writes into the generated entry, and `tag` is
carried beside it as the readable name. A manifest with a tag and no digest is
refused. Declaring a digest that does not correspond to the tag is not
detectable without reaching the registry and is not treated as though it were:
the digest is what runs, and the tag is a label on it.

A service whose image is built on an upstream's, such as a patched upstream image,
carries the tag of that build, which names the commit it was built from rather than
the upstream's release. `built_on` names the upstream image it is built on and the
release of it, which is the release an adapter in front of it supports. It is not
taken on trust: the build's provenance records each image the build started from by
name, tag and digest, and `lemonfiber plugin provenance` refuses a `built_on` that
names none of them (`ARCH-R446`).

### Ports — the tier is lemonfiber's, the numbers are the manifest's

A service declares `loopback`, `lan` or `proxied`. It cannot declare an address or a
host-facing interface, because a service that could write its own address could
place an admin surface on the LAN without touching anything
[C6](../../10-functional/features/c-trust/c6-web-security.md) inspects. lemonfiber
renders the tier to an interface for every service alike, and the tier policy
stays a property of the system rather than a request a manifest makes.

`proxied` is for a service the household reaches and lemonfiber talks to on this
machine, such as the stack's own push server. Its ports are published on the loopback
interface alone, where lemonfiber reaches it, and the household reaches it by name
through the proxy's TLS and no other way, so no credential it is sent crosses the
network in clear (`ARCH-R408`).

The numbers are the manifest's. `port` is where the service is published on the host
and `listens` where it answers inside its container, so an image answering on 8080 is
published at 8085 by declaring both, and one answering where it is published declares
`port` alone. A service publishing more than one port declares each further one in
`[[service.publish]]`, on the same tier: a door serving plain HTTP and TLS, a proxy
answering on 80 and 443.

```toml
port    = 8096
bind    = "lan"

[[service.publish]]
port = 8920
```

A port another service already publishes is refused, naming the port and both services
(`ARCH-R226`). A service that speaks a contract is also published at its contract port,
`contract` or `listens` where it declares none, on the loopback interface, at a port the
engine chooses, which is where lemonfiber reaches it. A service that also answers somebody
else, the household at a page or another service at an ask, declares `contract` apart
from `listens`: its contract port is then published on loopback alone, and no published
port, ask or proxy route reaches it (`ARCH-R343`).

```toml
port     = 5056
bind     = "lan"
listens  = 8080
contract = 8081
```

### `config_path` — where its own directory lands

What a service reaches of the host is fixed: the single data mount, the service's own
configuration directory, and its own mount tree (`ARCH-R227`). That is what makes
"what can this plugin reach" answerable from the format. It does not follow that the
configuration directory must land at `/config`, and assuming it did made a whole class
of image uninstallable.

`/config` is a LinuxServer.io convention, not a standard. Of the twenty bundled
services, five keep their configuration somewhere else: Homepage and Seerr at
`/app/config`, Caddy at a file under `/etc/caddy`, Jellyfin and Audiobookshelf
needing a second path beside the first.
A plugin whose image is any of those shapes would be generated a container mounting
a directory the application never reads — installing successfully, passing its health
probe, and losing everything it had written the moment the container was replaced.

So the target is data. The source is still lemonfiber's, and there is still exactly
one of it. What is permitted is narrow:

- a single absolute path, and not `/`;
- not `/data` and nothing beneath it, which would be a second mount over the
  library wearing a different name;
- no `..`, and no interpolation.

`config_ro = true` mounts it read-only, for an image that reads its configuration and
has no business changing it: the guarded door reads its routes there and writes
nothing.

### `shares_config` — an adapter writing its upstream's files

Some upstreams are configured only through files they read, with no API to set what the
core applies: a dashboard's layout, a request service's settings. The adapter in front
of one answers its contract by writing those files, so it needs the upstream's
configuration directory, and only that:

```toml
[[service]]
id            = "homepage-adapter"
fronts        = "homepage"
speaks        = ["dashboard.show@1"]
shares_config = "/upstream"
```

- **The whole directory, never a part of it.** lemonfiber mounts the configuration
  directory of the service `fronts` names, which lemonfiber made and no container can
  replace. A path inside it would be a source the upstream could swap for a link, which
  the engine follows each time it mounts, at boot with nothing of lemonfiber's running.
- **Its own upstream alone.** Only a service that `fronts` may declare it, and it shares
  the directory of that service, which is the same plugin's. Any other service declaring
  it is refused naming the field.
- **Held to what is declared.** The path is absolute, not `/`, not within `/data`, and no
  other mount's target. lemonfiber writes that one mount and no other into the
  upstream's directory, and the reading of an install or update says the adapter writes
  its upstream's files.

The adapter runs as the operator's uid (`F14-R27`), which is who owns the directory, so
nothing beyond the mount is granted for it.

### `rebuilt` — what a backup leaves out

A cache, a scratch area and a log are no part of what breaks, and they are the bulk of a
configuration directory: a media server's cache alone grows to tens of gigabytes. A
service names the paths it rebuilds when they are missing, each relative to its
configuration directory, and every backup leaves them out:

```toml
[[service]]
id      = "jellyfin"
rebuilt = ["cache", "log"]
```

Each is a relative path with no `..` and no interpolation, refused naming the path
otherwise. A path the service does not hold is skipped, and nothing beneath the
configuration directory is left out unless a manifest names it.

### `certificate` — one lemonfiber makes for it

A service that serves TLS of its own needs a certificate and its key in its
configuration directory before it first starts, and nothing outside the house signs the
names it is reached by. The service declares what it needs, and lemonfiber makes it:

```toml
[[service]]
id = "gateway"

[service.certificate]
key         = "tls/key.pem"
certificate = "tls/certificate.pem"
names       = ["gateway"]
```

- **Made once, by lemonfiber, before the first start.** A self-signed certificate made
  out to every name in `names`, its key written first and readable by its owner alone,
  then the certificate, each at its relative path beneath the configuration directory.
  Every later start presents the same pair; nothing renews it (`ARCH-R356`).
- **No program of the plugin's makes it.** A plugin ships data, and lemonfiber runs
  nothing the plugin ships to write a file of its own (`ARCH-R356`).
- **Paths that stay inside.** Each is relative, holds no `..` and interpolates nothing,
  the two differ, and neither is a path a starting file ships. A write that would leave
  the configuration directory through a link is refused, naming the path.
- **Recorded as it runs.** `lemonfiber plugin record` and a run proof write a throwaway
  pair made the same way into their throwaway copy (`ARCH-R295`, `ARCH-R284`).

A service that provides `stream.guard` declares none: the core makes the guarded door's
certificate itself, and a phone pins it by what the core states.

### Mounts — from its own tree, and nowhere else

A second path beside the first — Jellyfin's `/cache`, Audiobookshelf's `/metadata` —
is a mount whose source lies in the service's own mount tree, a directory lemonfiber
keeps beside its configuration directory rather than inside it:

```toml
[[service.mount]]
from = "cache"
to   = "/cache"

[[service.mount]]
from = "Caddyfile"
to   = "/etc/caddy/Caddyfile"
ro   = true
```

`from` is a relative path inside the service's own mount tree, a file or a directory,
and lemonfiber writes it as `./mounts/<id>/<from>`. An absolute path, a `..` or an
interpolation is refused, naming the mount, and so is a source lying inside another of
the service's sources. `to` is an absolute path and not `/`; on a service that takes data
it lies outside `/data`; and no two of the service's mounts share a target. So a further
mount widens nothing a reader has to judge: it is a place lemonfiber gave the service,
landing where the image reads it.

The tree is apart from the configuration directory because a container writes its
configuration directory. A source inside it would be a path the container could replace
with a link, and the engine follows a link whenever it mounts, including when it
restarts the container itself after the machine boots, when nothing of lemonfiber's runs
first. A source in a tree no container sees, except through that one mount, is a path no
container can change; and because no source lies inside another, what a container
writes through one mount never reaches the path of the next.

`tmpfs` reaches nothing of the host at all, and its targets are held to the same rules.
It is scratch space in memory, empty whenever the container starts and writable by
whoever the container runs as. The door keeps its working files there, so nothing it
writes outlives it.

**A service's state lives under its own two directories and nowhere else** (`ARCH-R228`).
There is no volume the engine keeps on a service's behalf: state somewhere the operator
cannot see is state a backup, a move and the question "what can this reach" all miss.
The proxy keeps its certificates and its own state in two such volumes today
(`caddy_data`, `caddy_config`), so the in-place move copies each into the proxy's
mount tree once, mounts them from there, and leaves the volumes as they were, so that
undoing the move finds them.

There is no field by which a mount reaches any other path on the host, but the one by
which an adapter shares its upstream's directory ([`shares_config`](#shares_config--an-adapter-writing-its-upstreams-files)). In particular
there is none for the engine's socket, which is root on the host, for a first-party
service as for anybody else's (`ARCH-R239`).

### Starting files — what it starts with

An image often needs a file before its first start that it would not write for itself: a
download client's settings with its folders already set, a quality sync's guides, a
dashboard's layout, the proxy's routes. A plugin ships such files in its own source,
under `config/<service id>/`, and lemonfiber writes each into that service's
configuration directory at the same relative path (`ARCH-R271`):

```
plugin-sabnzbd/
├── plugin.toml
└── config/
    └── sabnzbd/
        └── sabnzbd.ini      written to ./config/sabnzbd/sabnzbd.ini
```

- **Materialised, as every file lemonfiber writes for a stack is.** Each is recorded by
  content, and one the operator has changed is never overwritten without a diff and
  confirmation (`F1-R4`).
- **Bounded.** At most 64 files and 1 MiB in all per service. A starting file is
  configuration a reviewer reads, not a payload.
- **No symbolic link,** anywhere in the tree, and no path outside `config/<id>/` of a
  service the plugin declares. A link would be a write to wherever it points, decided by
  the plugin and followed on the operator's machine.

Any plugin may ship them, first-party or not: a substitute that needs a starting file
stands in for a part that has one on the same terms. They live in the plugin, not in the
core, because a second home for what describes a part drifts from its manifest.

#### What a scheduled service leaves behind, for a recording

A service that runs only at the times its `schedule` names is never started while its
adapter's cases are recorded: the adapter is asked over the throwaway copy of the
service's starting files alone (`ARCH-R296`). What its runs leave in its directory, a
quality sync's clone of the community guides among them, is then not there, and a case
whose answer is read from it records only that it is missing. A plugin ships those files
under `recordings/<service id>/files/`, at the paths a run leaves them, and
`lemonfiber plugin record` writes them into that copy before it starts the adapter
(`ARCH-R490`):

```
plugin-configarr/
└── recordings/
    └── configarr/
        └── files/
            └── repos/trash-guides/docs/json/…   what Configarr's run clones
```

- **For the recording alone.** Nothing installs them, no run proof sees them, and a
  bundle does not carry them: on a stack the service's own runs write them.
- **Only under a scheduled service.** A service that runs as long as the stack does is
  started for its recording and writes its own files.
- **Bounded, and with no symbolic link.** At most 1024 files and 8 MiB in all per service,
  since what a run leaves is larger than what a service starts with.

#### A secret in a starting file

An upstream that reads its key from its own settings file is given it there. A starting
file names a secret the plugin holds as `{{secret:<id>}}`, and lemonfiber writes the
value in its place. A service that keeps only a hash of its password is given the hash
it reads: `{{secret:<id>|pbkdf2}}` writes the salted PBKDF2-HMAC-SHA512 form, as
`@ByteArray(<salt>:<hash>)`, and `{{secret:<id>|bcrypt}}` the salted bcrypt form at
cost 10, as `$2b$10$<salt><hash>` (`ARCH-R316`, `ARCH-R406`):

```ini
# config/sabnzbd/sabnzbd.ini
api_key = {{secret:upstream-key}}
```

- **Only the plugin's own.** A placeholder names a `[[secret]]` whose `of` is one of the
  plugin's own services. A credential that crosses is another service's and stays out
  of this plugin's files.
- **Held as a secret is.** A file holding one is readable by the service's owner alone,
  and it is recorded, diffed and shown with the placeholder where the value is.
- **Text, and one syntax.** A file with a placeholder is UTF-8, and any other form, or a
  secret the manifest does not declare, is refused naming the file and the placeholder.
- **A few, and only through no link.** A service's files hold at most 16 placeholders in
  all: each is written at install and again whenever its secret is replaced, and a
  hashed form is a hundred thousand rounds of PBKDF2 or bcrypt at cost 10. A file
  holding one is written only where no link stands on the way to it, since the
  directory is one the container writes.
- **Replaced where it stands.** The service rewrites its own settings once it runs, so a
  replaced secret is not written from the template again. lemonfiber keeps the files as
  shipped, finds the line a placeholder is on by the text around it, and replaces the
  value there alone, keeping everything the service wrote; a file where that line is gone
  is refused by name, and the old value stays in force (`ARCH-R318`).

### Environment — four kinds of value

```toml
[service.env]
UMASK                 = "002"
SERVER_COUNTRIES      = { setting = "gluetun:countries", default = "Netherlands" }
DOMAIN                = { setting = "domain", default = "home.local" }
INDEXER_URL           = { url_of = "indexer.search" }
UN_SONARR_0_URL       = { url_of = "library.curate", files = "tv", native = "servarr" }
WIREGUARD_PRIVATE_KEY = { secret = "wireguard-key" }
```

| Value | Written as |
|-------|------------|
| A string, an integer or a boolean | A constant: the value exactly as declared |
| `{ setting = "<name>", default = <constant> }`, with `recorded_with` where only the operator holds it, `was` where an earlier release kept it in the stack's environment file, `one_of` where the service accepts only some values and `needs` where it is read only beside other settings' values | The operator's value for that setting, or the default where none is recorded; nothing where its `needs` are not met |
| `{ url_of = "<capability>" }`, with `files` and `native` where needed | `http://<service>:<port>`: the service the ask reaches, at the port it `listens` on |
| `{ secret = "<name>" }` | The value of the `[[secret]]` the manifest declares by that name, in a file of the service's own and never in the project |

A variable's name is upper-case letters, digits and `_`, and does not start with a
digit. `TZ`, `PUID` and `PGID` are lemonfiber's: it writes the operator's time zone into
every entry and the pair where `user_mode` asks for it, and a manifest naming one is
refused (`ARCH-R229`). So are the two variables a `user_mode` table names, in that
service's `env` (`ARCH-R372`).

**Nothing a manifest writes is interpolated.** Compose substitutes `${…}` from the
stack's environment file in any value, quoted or not. Every constant, every setting's
value and every secret is written with `$` doubled, so it reaches the container as exactly
itself, and no
value a manifest declares is written as a reference to that file (`ARCH-R230`). A value
that could name a variable there would be a field for reading whatever the file holds.

**A setting is the plugin's own, or one the core publishes.** A plugin's own is
namespaced with its id, as its own capabilities are (`gluetun:countries`), and a stack
service's with the service's id. The core publishes four, the same for every service:
`domain`, the operator's domain; `lan-host`, the address the household reaches the
machine at; `timezone`, the zone the stack runs in, which it also writes as `TZ`; and
`locale`, the house's language and region as a `language-REGION` tag, which setup asks for
(`A2-R19`). A setting in any other namespace is refused, naming it (`ARCH-R231`).

**A value only the operator holds is stood in for when recorded.** A setting or secret a
service needs to start or pass its health check, which lemonfiber cannot mint and only
the operator can supply, declares `recorded_with`: the stand-in `lemonfiber plugin
record` gives it in the operator's place. It is a constant that reaches no third party,
such as an address from a documentation range or the provider a service names `custom`,
or `minted`, 32 random bytes made for that run alone and written in base64. The recorder
runs the service with those stand-ins and never with an operator's value, and grants it
what its `shape` grants as lemonfiber runs it, so CI holds it to starting under its
posture, passing its health check and answering its probes, and skips nothing
(`REPO-R93`). Every recording taken that way says so in its note (`ARCH-R336`). The egress
guard dials a tunnel at a documentation address with keys made for the run; the tunnel
never comes up, and the guard still starts and answers what it is asked:

```toml
[service.env]
VPN_SERVICE_PROVIDER    = { setting = "gluetun:provider", default = "", recorded_with = "custom" }
WIREGUARD_ENDPOINT_IP   = { setting = "gluetun:endpoint-ip", default = "", recorded_with = "192.0.2.1" }
WIREGUARD_ENDPOINT_PORT = { setting = "gluetun:endpoint-port", default = "", recorded_with = "51820" }
WIREGUARD_PUBLIC_KEY    = { setting = "gluetun:endpoint-key", default = "", recorded_with = "minted" }
WIREGUARD_ADDRESSES     = { setting = "gluetun:addresses", default = "", recorded_with = "10.64.0.2/32" }
WIREGUARD_PRIVATE_KEY   = { secret = "wireguard-key" }

[[secret]]
id            = "wireguard-key"
of            = "gluetun"
why           = "Dial the tunnel to your VPN provider, which knows this machine by the key"
recorded_with = "minted"
```

**A setting names the values its service accepts.** `one_of` lists them: each entry is a
constant, or `{ values = [...], needs = {...} }`, values that are choices only where the
other settings `needs` names hold one of the values it lists. A setting's choices are
declared once in a manifest, on one reference, and hold wherever the manifest reads it.
`needs` on a reference, or on a [`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held),
names the settings under whose values the variable is written and the secret asked for
and written; where they are not met, neither is, and a secret already held is kept. A
setting `needs` names is one the same service reads, and its value is the operator's, or
the default where none is recorded (`ARCH-R348`, `ARCH-R349`). The egress guard runs
Gluetun over WireGuard or OpenVPN, and offers each provider only over what Gluetun runs it
over with what the guard can hand it, its lists of providers shortened here:

```toml
[service.env]
VPN_TYPE                = { setting = "gluetun:vpn-type", default = "wireguard", one_of = ["wireguard", "openvpn"] }
VPN_PORT_FORWARDING     = { setting = "gluetun:port-forwarding", default = "off", one_of = ["off", { values = ["on"], needs = { "gluetun:provider" = ["perfect privacy", "private internet access", "privatevpn", "protonvpn"] } }] }
PORT_FORWARD_ONLY       = { setting = "gluetun:port-forwarding", default = "off", needs = { "gluetun:provider" = ["private internet access", "protonvpn"] } }
WIREGUARD_ADDRESSES     = { setting = "gluetun:addresses", default = "", recorded_with = "10.64.0.2/32", needs = { "gluetun:vpn-type" = ["wireguard"] } }
WIREGUARD_ENDPOINT_IP   = { setting = "gluetun:endpoint-ip", default = "", recorded_with = "192.0.2.1", needs = { "gluetun:provider" = ["custom"] } }
WIREGUARD_PRIVATE_KEY   = { secret = "wireguard-key" }
OPENVPN_USER            = { secret = "openvpn-user" }

[service.env.VPN_SERVICE_PROVIDER]
setting       = "gluetun:provider"
default       = ""
recorded_with = "custom"
one_of        = [
    "fastestvpn", "ivpn", "mullvad", "nordvpn", "protonvpn", "surfshark", "windscribe",
    { values = ["airvpn", "custom"], needs = { "gluetun:vpn-type" = ["wireguard"] } },
    { values = ["expressvpn", "private internet access", "privatevpn"], needs = { "gluetun:vpn-type" = ["openvpn"] } },
]

[[secret]]
id            = "wireguard-key"
of            = "gluetun"
why           = "Dial the tunnel to your VPN provider, which knows this machine by the key"
recorded_with = "minted"
needs         = { "gluetun:vpn-type" = ["wireguard"] }

[[secret]]
id            = "openvpn-user"
of            = "gluetun"
why           = "Sign in to your VPN provider, which knows your account by this name"
recorded_with = "minted"
needs         = { "gluetun:vpn-type" = ["openvpn"] }
```

A table under `[service.env]` is the same reference written over several lines, for one
whose choices would not fit on one.

The manifest is held to them when it is validated: `one_of` is not empty and lists no
value twice, at most one reference to a setting declares it, a reference's `default` is
one of its setting's values unless it declares `recorded_with`, and every setting a
`needs` names is one the same service reads, other than the one the reference itself
reads, listing only values that setting's choices hold where it declares them. A
manifest failing any is refused naming the variable or the secret and the setting
(`ARCH-R348`).

**A value outside the choices is refused by name.** A setting's choices are the values
its `one_of` lists whose `needs` the other settings' values meet. Setting a value that is
not one of them, or a change that leaves another setting's recorded value outside its
own, is refused, naming the setting, the value and the choices it has. `settings set`
takes several settings in one act and checks them together, so the VPN type and the
provider move at once; `settings clear` takes several the same way (`ARCH-R350`).

**A service waits for what it needs, and says so.** A reference that declares
`recorded_with` names a value only the operator holds and the service needs to start
(`ARCH-R336`). Where its `needs` are met and no operator value is recorded, or where a
setting the service reads holds a value outside its choices, such as one filed from an
earlier release's environment file, lemonfiber writes the rest of the project and does
not start that service or any service that runs through it. Status, the doctor and each
rehearsal of an install, an update or a settings change name the service and each
setting or secret it waits for, never by value, with the choices where it has them; the
act that gives the last of them starts it (`ARCH-R351`). So a guard with no provider
waits, named, rather than restarting in a loop.

Settings live in the core's settings store, and the operator reads and changes them from
the command line, the web surface and the companion's operator screens alike, through
`lemonfiber settings` and [`GET /api/settings`](web-api.md#settings). Each change
is journalled and regenerates the entries that read it. A secret lives in the secret
store, never in the settings store (`ARCH-R248`). Neither is the stack's environment
file: the first run of the release that stops reading the stack's static Compose files
reads that file once, files every value the assembled parts and the published settings
read from it under their setting or secret, journals each, and lemonfiber does not read
the file for them again. A part's later move in place keeps those names (`ARCH-R273`),
so it migrates nothing. The file stays the one `lemonfiber config` reads and writes, for
lemonfiber's own keys such as `DATA_ROOT` and `PUID` (`ARCH-R249`).

**A setting names the key it was.** That filing reads each value from the key the
manifest names in its `was`, never from a list the core keeps: `{ setting =
"gluetun:countries", default = "Netherlands", was = "VPN_COUNTRIES" }` is filed from
`VPN_COUNTRIES`, and a [`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held)
declares its `was` the same way. `was` is a variable's name, held to the rules a
variable's name is, and two settings or secrets naming one key, across the stack and
every installed plugin, are refused naming both (`ARCH-R337`).

**A URL is an ask.** `url_of` names a core capability, as an `[[ask]]` does, and is
settled, shown and counted as one (`F14-R22` to `F14-R25`): the reading says what it
would reach, and a substitution rewrites it. It asks for one filler and never for
`each`, because a variable holds one address, so a variable naming a capability its
service asks `each` of is refused. `files` narrows the ask to the filler that files that
medium, which is how a service told about each curator in its own variable names each
one: one `url_of` for each, by the medium it files, never by its id. Two variables naming
one capability and medium, or a variable and an `[[ask]]` naming them, are one ask. While
nothing fills it, the variable is left out and the ask is reported unfilled (`F4-R9`). It
never names a service: that would be a link by name, which a plugin may not introduce
(`F4-R12`, `ARCH-R232`).

**An ask reaches the adapter, unless it says otherwise.** The core speaks contracts, so
what fills a capability is, by default, the service that speaks its contract. A service
that talks to the upstream in the upstream's own API says so with `native`, naming the API
the upstream declares (`native = "servarr"`), and its ask then reaches the service the
adapter `fronts`. An ask may name a list of APIs it talks in any of
(`native = ["jellyfin", "emby", "plex"]`), as the request gate does, and is then filled by an
upstream declaring any one of them, reached in the API that upstream declares. A filler
whose upstream declares none of them leaves the ask unfilled, naming every API it names. Where the filler speaks no contract, as the stack's own services do, the
ask reaches the filler itself (`ARCH-R253`).

**A secret is declared, held, and written apart.** `{ secret = "<name>" }` names a
[`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held) the manifest
declares: a value lemonfiber mints, one the operator enters, one its recipe captures,
or a credential `F14-R18` or `F14-R20` lets cross to it. lemonfiber writes it to an environment file of
the service's own, readable by the owner alone (`0600`), names that file in the entry,
and never writes the value into the project. Every rehearsal, reading and diagnostic
shows the variable and the secret's name, never its value (`ARCH-R247`). A crossing
credential is read from where it is held whenever the entry is written, never copied
(`ARCH-R277`), and the journal keeps a secret's fingerprint, never its value
(`ARCH-R276`).

### Who it runs as, and how tightly it is held

| `user_mode` | Written as |
|-------------|------------|
| `image` | No user: the image decides |
| `puid-env` | `PUID` and `PGID` set to the operator's uid and gid, for an image that drops to them itself |
| `{ uid_env = "<NAME>", gid_env = "<NAME>" }` | The two variables it names set to the operator's uid and gid, for an image that drops to them itself under names of its own. `puid-env` is this table naming `PUID` and `PGID`. |
| `uid` | The operator's uid and gid as the container's user |

The operator's uid and gid are `PUID` and `PGID`, each where the operator set it, and
otherwise the one owning the stack directory, which is who lemonfiber writes every
service's configuration as. A service that speaks a contract reads nothing but what
lemonfiber writes for it, so it runs as the stack directory's owner whatever `PUID` and
`PGID` say. Root is never the operator's uid: where root owns the stack directory, or its
owner cannot be read, the uid and gid are 1000 (`ARCH-R233`).

The `PUID`/`PGID` pair is a LinuxServer.io convention, and setting it on an image that
ignores it is a silent no-op that reads like a security control. So the manifest says
which kind of image it is, rather than lemonfiber asserting something about an image
nobody checked. An image that drops to the operator under other names, as Plex's reads
`PLEX_UID` and `PLEX_GID`, names them in the table, so its files and those of an adapter
running as the operator beside it have one owner (`ARCH-R372`). A service that speaks a contract is built for lemonfiber's, reads a key
written readable by the operator's uid alone, and is `uid` (`F14-R27`, `ARCH-R233`).

| `posture` | Written as |
|-----------|------------|
| `standard` | No privilege gained after start; every kernel capability dropped but `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETGID`, `SETUID` and `KILL`, the six an image needs to start as root, give its files to the operator and drop to them, and what its shape adds; at most 1024 processes |
| `confined` | All of `standard`, with a read-only root, no kernel capability at all, `user_mode = "uid"` and no shape. Its own network translates no address off the host, and where it publishes a port it runs behind a fence holding the rules of a service held inside the stack (`ARCH-R243`). |

`standard` is every service's, the stack's own and every plugin's, first-party and
third-party alike, and it is what lemonfiber already writes for a plugin's service
(`ARCH-R234`). `confined` is for an image that holds a credential administering another
service, as lemonfiber's own do.

**Posture is declared, and proved where the plugin is built.** A plugin's CI runs each
of its images under the posture its manifest declares, `standard` included, and a
manifest declares `confined` only where that run passes under it. So whether an image
survives six capabilities, or a read-only root and none, is answered where the image is
made. A bundled part's images are run so by its own repository's CI wherever a change
moves an image, its digest, its posture, its environment or its user (`REPO-R93`).
lemonfiber writes the posture declared and refuses nothing at run
time on account of it (`ARCH-R250`).

**`standard` binds no port below 1024.** None of its six capabilities is
`NET_BIND_SERVICE`, so a service that answers on a low port listens above 1024 and
publishes the low port to it. The proxy listens on 8080 and 8443 and publishes 80 and
443 to them, and its Caddyfile names both (`http_port`, `https_port`). An image whose
binary carries a file capability `standard` does not hold cannot start under it at any
port, and Caddy's image carries `NET_BIND_SERVICE` on its binary, so the proxy runs an
image its own repository rebuilds from Caddy's with that capability removed
([lemonfiber-caddy](../../30-repos/lemonfiber-caddy.md), `OPS-R93`). Adding
`NET_BIND_SERVICE` to `standard`, or a shape for low ports, would widen every service's
entry or add a privilege a reviewer has to judge, for a port number a published mapping
already gives.

`mem_limit_mib` is a ceiling and `memory_mib` an estimate, and they are two fields
because they answer two questions (`ARCH-R235`). The estimate is summed into what a form
would need and is never enforced: a figure that fits a media server idling would kill
it transcoding. The ceiling is written as the container's limit, for a service whose
upper bound is part of what makes it safe, such as one that answers a household page
and must not be able to exhaust the machine.

### Inside another service's network — `network.via`

```toml
network = { via = "network.egress-guard" }
```

Some services must have no network of their own. A torrent client inside the egress
guard's network namespace loses connectivity when the tunnel drops, rather than falling
back to the home address (`C2-R12`). `network.via` asks for that, by capability
(`ARCH-R236`):

- the service is written into the network namespace of the service that holds the
  tunnel: the filler, or where an adapter fills the capability, the upstream that adapter
  fronts, which takes the `egress-guard` shape. It has no network of its own;
- it starts only once that service reports healthy, one of the two start-order edges the
  format writes, the other a fenced service's on its fence;
- the ports it declares are published on that service's entry, on its own tier, since a
  container with no network of its own publishes nothing;
- it is an ask of the capability, settled, shown and counted as every ask is, so choosing
  another egress guard moves the service inside the one chosen.

The capabilities a service may take `via` are a closed set, and it holds
`network.egress-guard` alone. A service may not take `via` a capability it provides.
Starting the service starts the capability's filler first and waits until it is healthy,
whatever profile the filler sits in. That is the one start-order edge allowed to cross a
profile (`B1-R14`), because the client and the guard are two plugins and so two profiles.

The client never learns the forwarded port from the guard itself: the core asks the
guard's filler for it over `network.egress-guard` every minute while the stack runs (from
the hosted `watch` loop, and from the dashboard's gather while a surface is open), when the
stack starts and after every diagnosis whose VPN check ran, and sets it on the client over
`download.torrent` when it changes ([capability-contracts](capability-contracts.md#the-forwarded-port),
`ARCH-R251`). No script is mounted into the guard, and no endpoint is opened for it.

### Fenced from every private address — `network.fenced`

```toml
network = { fenced = true }
```

Some services fetch whatever address they are handed. A challenge solver drives a
browser to the page an indexer sits behind, and that browser follows redirects and loads
each resource the page names. An adapter can judge the address it is asked for, but not
where the browser goes next, so a page can lead it to the router, a NAS, another service
of the stack or a cloud's metadata address. `network.fenced` declares that, and
lemonfiber answers it with a fence rather than a check (`ARCH-R363`):

- **The fence is a container lemonfiber writes beside the service**, `<service>-fence`,
  from the `fence` image it pins. It holds the service's networks and published ports, and
  the service is written into its network namespace with none of its own, as a service
  taking `via` is.
- **At start the fence installs nftables rules in that namespace** and holds them. They
  refuse every new connection the service opens to each range lemonfiber's check on a
  name somebody else wrote refuses (loopback, the private and carrier-grade NAT ranges,
  link-local and metadata, the IETF, documentation and benchmarking ranges, multicast
  and reserved, IPv6 unique-local, link-local and site-local), read from the same list,
  to every IPv6 range whose addresses carry an IPv4 one (mapped, compatible, NAT64, 6to4
  and Teredo), and to each address of the engine's host lemonfiber hands it. Three things
  pass: every connection out of the namespace's own loopback interface to any address but
  `127.0.0.11`, which reaches nothing outside the namespace, so a service whose parts talk
  to each other over it runs; the engine's own resolver at `127.0.0.11` on port 53 alone,
  so names still resolve; and the answers to connections other services opened to it.
- **lemonfiber asks the engine for its host's addresses.** The host that matters is the
  one the engine's containers run on, which is not always the machine lemonfiber runs on:
  an engine can be reached over SSH, or run its containers in a virtual machine. So on
  every apply and every start lemonfiber runs the fence image's `fence addresses` once, in
  a throwaway container on the host's network with every capability dropped, a read-only
  root filesystem and no mount, and hands the fence what it answers. An address the host
  took since the last start is picked up by the next. Where the answer is empty, cannot be
  read or holds anything that is not an address, the fenced service does not start, and
  the start names why.
- **The fence refuses to start without the host's addresses.** A fence handed none could
  not refuse the host at an address no range covers.
- **The fence alone holds `NET_ADMIN`.** The service gains no privilege. Kernel
  capabilities belong to a process, so the service shares the namespace and cannot change
  its rules.
- **The service starts only once the fence reports healthy**, which it does once every
  rule is in place. A fence that restarts restarts the service, so the service never runs
  in a namespace whose rules were lost.
- **Where no fence can be written, the service does not start.** A service lemonfiber does
  not write a Compose entry for, such as a `host_managed` one, or an engine whose
  containers cannot hold nftables rules, is refused at start. The refusal names the service
  and says why. Starting it unfenced is never the fallback.

A service may not be both `fenced` and `via`, since each is a namespace of its own. Its
asks are settled and its networks joined as any service's are; the fence holds those
networks in its place.

### Held inside the stack — `network.internal`

```toml
network = { internal = true }
```

Some services have no business outside the stack at all. A dashboard asks the stack's
services whether they are up and draws a page; a page it is configured with, or a
widget it fetches, should never lead it to the router, the host or the internet.
`network.internal` declares that, and lemonfiber answers it with the same fence a fenced
service runs in, holding the opposite rules (`ARCH-R435`):

- **The fence is the one `network.fenced` writes**: `<service>-fence`, from the pinned
  `fence` image, holding the service's networks and published ports, alone holding
  `NET_ADMIN`, handed the engine's host's addresses on every apply and every start,
  healthy only once every rule is in place, restarting the service when it restarts, and
  refusing to start without the host's addresses.
- **Its rules pass only what is inside the stack.** A new connection the service opens
  passes to an address inside one of the namespace's own networks, save that network's
  gateway and every address of the engine's host, out of the namespace's own loopback
  interface to any address but `127.0.0.11`, and to the fence's own answer on port 53,
  and every other is refused, so the service reaches the services its asks join it to
  and resolves their names, and reaches neither the host, the network the host is on nor
  anywhere beyond it. The answers to connections others
  opened to it pass, so its published port and its proxy route answer.
- **lemonfiber asks the engine for the stack's networks.** It creates each network the
  namespace holds before the fence, asks the engine for each one's subnet and gateway,
  and hands them to the fence, so the rules name the subnets the engine actually gave
  rather than a guess. A network created again may be given another subnet, so the fence
  is created again with it. Where the engine names no subnet and gateway for one of them,
  or the answer cannot be read, the service does not start and the start names why; the
  fence refuses to start without them.
- **Only the stack's own names resolve.** The engine's resolver forwards a name it does
  not hold to the resolvers beyond the host, so a question it is asked is a way out of the
  stack. The fence answers the namespace's questions itself: it passes to the engine's
  resolver a question for the name of a service on one of the namespace's networks, which
  lemonfiber hands it, and answers every other refused without passing it on. Nothing in
  the namespace but the fence reaches the engine's resolver: the fence's own questions
  leave from sockets carrying a mark, which only a holder of `NET_ADMIN` or `NET_RAW` can
  set, so no container sharing the namespace but the fence holds either: the service
  never takes a shape granting one, and never provides a capability another service runs
  inside the network of.
- **Names resolve as written.** The fence's only DNS search domain is `.`, so a name the
  service asks for is never tried under the host's search domains, where a single label
  could resolve to something on the network the host is on.
- **Where no fence can be written, the service does not start**, as for a fenced
  service; starting it unheld is never the fallback.

A fence rather than a network the engine marks internal: the fence refuses the host by
the addresses lemonfiber hands it, where an internal network leaves what reaches the host
to the engine; the service keeps its published port and the networks its asks derive, so
nothing else in the stack changes for it; and the rules are the ones `network.fenced`
already proves. A service may be only one of `via`, `fenced` and `internal`.

### Reaching out through an egress — `egress`

```toml
[[service]]
id = "seerr"
# …

[service.egress]
read_at = "v3.5.2"
hosts   = [{ host = "api.themoviedb.org", read_from = ["server/api/themoviedb/index.ts:186"] }]

[[service.egress.opens]]
name      = "Plex sign-in"
plex_link = "owner"
hosts     = [{ host = "plex.tv", read_from = ["server/routes/auth.ts:90"] }]
```

A service that holds what others must not reach, or that the household reaches, keeps no
route off the host. Where it must still reach some hosts outside the machine, it names
them, and lemonfiber writes an egress service beside it that carries it there and nowhere
else (`ARCH-R498`):

- **It is the only way out.** The service declaring `egress` has no route off the host and no
  network of its own, and nothing of it is published on the host: the stack's proxy alone
  reaches it. Its egress service, `<service>-egress`, alone translates addresses off the
  host, and shares one network with that service and nothing else.
- **It is lemonfiber's own program.** The egress service runs the `egress` image the
  bundle pins, built by `lemonfiber-egress`, not an image a manifest names. It answers
  nothing but a tunnel to port 443 of a host it was handed, and the service it carries runs
  its own TLS through that tunnel, so it reads nothing it carries. It refuses a host standing
  for an address inside the machine or of the engine's host, handed as `EGRESS_HOST_ADDRESSES`.
- **It holds nothing worth taking.** It is confined, with no secret, configuration, mount,
  data, published port or contract. Its hosts arrive as `EGRESS_HOSTS`, computed on every
  apply, so a setting or the Plex link's mode changes what it carries at the next start.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `hosts` | array of tables | ✔ | The hosts it always reaches: each `host` (✔), a lowercase DNS name of at least two labels that is not and is not under a special-use name (`localhost`, `local`, `internal`, `lan`, `localdomain`, `home.arpa`, `test`, `invalid`, `example`, `onion` or `arpa`), and `read_from` (✔), one or more `path:line` places in the service's source where that host is reached. May be empty where every host is opened. |
| `opens` | array of tables | | Each set of hosts it reaches only while one condition holds: `name` (✔), the feature in the terms the operator reads; `hosts` (✔), as above; and exactly one of `settings`, one or more settings of the plugin's own, open where the operator set every one of them to `on` and closed where any is unset or anything else, and `plex_link`, a Plex link mode (`managed`, `owner` or `fronted`), open while the stack's Plex link is in that mode (`C6-R26`). |
| `read_at` | string | | The version of the service whose source the hosts were read from. Where declared it equals the service's `tag`, so moving its pin without reading its hosts again is refused. |

The doctor names each `opens` that is closed, by its `name`, and the setting or mode that
opens it, as information and not as a fault (`ARCH-R496`).

### Shapes — the only route to a device or a privilege

| Shape | Written as | Who may declare it |
|-------|------------|--------------------|
| `egress-guard` | `NET_ADMIN` added, and the `/dev/net/tun` device | The upstream an adapter of the same plugin fronts, where that adapter speaks `network.egress-guard`; a plugin's one service where it provides `network.egress-guard` itself, honoured only where the bundle assembles the plugin (`F14-R12`); in the stack, the service that provides `network.egress-guard` |
| `render` | The host's `/dev/dri` device, and the group that owns it on the host added to the container's groups | A service that provides `media.serve`, or the upstream an adapter of the same plugin fronts, where that adapter speaks it |

A shape is a name, never a list: no manifest names a kernel capability, a device or a
group (`ARCH-R237`). The render group is read from the host's device rather than
declared, because its id differs from machine to machine and a manifest naming one
would be naming a number it cannot know. The host is the engine's, so lemonfiber asks the
engine: on every apply and start it runs the pinned `fence` image as `fence render-group`
in a throwaway container that holds the host's `/dev/dri` read-only and nothing else. Where the host has no `/dev/dri`, as under
Docker Desktop or on a machine without a GPU, `render` is written as nothing and the
reading says the service runs without hardware transcoding.

The reading names every service taking a shape and what the shape gives it, and the
operator approves each apart from the offer, written `<shape>@<service>` (`F14-R21`,
`ARCH-R238`).

### `provides` — what it can do, in the vocabulary

`F4-R1` has services declare what they can do as named capabilities so that
wiring can ask for a capability rather than name a service. A plugin's service
declares them here, exactly as a bundled service declares them in `stack.toml`.

A core name comes from the published vocabulary (`F4-R2`) and means the
contracted thing that vocabulary defines; claiming one and failing its probes is
a verification failure and the plugin is not installed (`F4-R6`). A plugin's own
capability MUST be namespaced with the plugin's id — `komga:opds` — and is inert
until something asks for it (`F4-R4`).

The vocabulary is published as
[`capability-vocabulary.json`](capability-vocabulary.md) and is answerable from
the binary, so an author asking what they may claim asks the tool rather than a
document. A core name here with no [`[[claim]]`](plugin-manifest.md#claim--the-probes-a-core-name-is-demonstrated-by)
block binding its probes is refused: `F4`'s whole posture is that *a claim is
demonstrated, not asserted*, and a name in a list asserts. A capability the same service
[`speaks`](capability-contracts.md#speaking-a-contract) is demonstrated by its contract
instead: the live pass at install and its recordings are the evidence, and it carries no
`[[claim]]`.

### One service answers for a core capability, and a plugin's own may be shared

Something asks for a core capability by name and exactly one service answers.
Two services of one plugin declaring `media.serve` is not a choice an operator
could make — they installed one plugin — so there is nothing for them to resolve
and nothing for `F4-R8` to put in front of them. It is two answers to one
question, and it is refused when the manifest is read, naming the capability and
both services.

A plugin's own namespaced capability is not held to this. It is inert: nothing
asks for it and no published contract defines it, so two services both declaring
`plex:direct-play` is two true statements rather than a contest. Refusing it
would be refusing something with no consequence, which is the defect a stand-in
gate is warned against in the other direction.

### No `api`

A service names no in-process adapter. lemonfiber asks a plugin's service over the
contract it speaks (`F14-R3`), and a manifest whose service names `api` is refused as
naming a field the format does not have, naming `service <id>.api` (`ARCH-R272`). The
API an upstream answers the stack's other services in is its `native`.

A service speaking no contract is operated generically, as `F1-R10` and `F1-R11`
promise for a service lemonfiber does not know: whatever asks for a capability it
fills is told that nothing here can register it there, rather than being left
unwired without a word.

### `critical` comes with the egress guard's shape

`critical` means *its failure has consequences outside the machine*, and in the
bundled stack exactly one service holds it: the egress guard, whose failure exposes
the home address. It is not a severity a contributor assigns to their own work: the
classification drives how failures are reported and how hard lemonfiber tries to stop
the operator proceeding. So it is allowed with `shape = "egress-guard"` and nowhere
else, whoever wrote the plugin, and a substitute egress guard is as critical as the
guard it replaces. No `critical` at all would take from the egress guard the one
classification that reports its failure as leaving the machine. A service declaring it without that shape is refused, naming the
value, the shape it needs and the four available without it (`ARCH-R97`).

### The fields that are absent, and why

Some of these are fields `stack.toml` carries for the stack alone, and the rest are what
a Compose entry could say and the model does not. A manifest carrying one is refused by
name (`ARCH-R84`), rather than having it ignored:

| Field | Why a plugin may not declare it |
|-------|--------------------------------|
| `grants` | Kernel capabilities, by name. No manifest, the stack's included, names a capability, a device or a group: a service that needs one declares a [shape](#shapes--the-only-route-to-a-device-or-a-privilege), which lemonfiber writes, so nothing a manifest writes can widen what it is given. |
| `depends_on` | An ordering edge, by name. The one edge the format writes is [`network.via`](#inside-another-services-network--networkvia)'s, to whatever fills the capability it names, because a container inside another's network cannot start before that network exists; it is the edge that keeps torrent traffic inside the tunnel (`B1-R14`). Any other edge between services is a source of failures nobody can attribute, and one naming a service is a link by name. |
| `[[wiring]]` | The bundle's [choices of filler and links by name](bundle.md#wiring--a-choice-of-filler-or-a-link-by-name) — `by`, `asks`, `filled_by`, `to`: who is chosen for whom, and who names whom. **Not the [`[[wiring]]`](plugin-manifest.md#wiring--how-the-stacks-own-services-reach-one-service) below**, which is spelled the same and says something else: `hostname`, `dashboard_group` and `service`, naming where lemonfiber puts *this* plugin's service on the proxy and the dashboard. One is a link between two services; the other is one service's own address. Since `ARCH-R127` made the plugin's a list too, the spelling no longer tells them apart and the file it is written in is what does. A plugin declares what it can do in `provides`, is asked for by whatever already asks, and asks in [`[[ask]]`](plugin-manifest.md#ask--what-a-plugins-service-asks-for), by capability only. In particular it cannot introduce a **by-name** link, which is `F4-R12`'s third clause: a by-name wiring is the operator's exception to make and a plugin naming another service is reaching into wiring it does not own. |
| `host_managed` | Native-mode lifecycle is the operating system's (`B2-R15`). A plugin cannot install a system service. |
| `profile` | Assigned, not declared: by the [bundle](bundle.md#profiles-and-forms-for-a-part) for a first-party plugin, and `plugin-<id>` for any other ([what lemonfiber writes](plugin-manifest.md#what-lemonfiber-writes)). |
| `environment` | Free-form variables. A free-form pair is how a manifest would configure its way past what the format says it does, and a value carrying `${…}` would read the stack's environment file, credentials included. A service's environment is [`env`](#environment--four-kinds-of-value) instead, where every value is one of four typed kinds and nothing is interpolated. |
| `ports`, `volumes`, `networks`, `network_mode`, `devices`, `cap_add`, `user`, `privileged`, `entrypoint`, `command` | Compose's own keys. Each is what lemonfiber writes from the typed fields above or never writes at all, `command` from `args` alone and `entrypoint` never, and a manifest naming one is naming the output rather than declaring the service. |
| `last_release` | An abandonment signal maintained by the people reviewing the bundled pins, in the bundle beside each pin (`F2-R14`). Self-reported by a plugin it would signal nothing. |

## Related

- [plugin-manifest](plugin-manifest.md) — the rest of the contract, what lemonfiber writes from it, its validation and its requirements
- [stack-manifest](stack-manifest.md) — the vocabulary a plugin's service is declared in
- [bundle](bundle.md) — the ids a first-party `replaces` may name, and the profile its services sit in
- [ADR-0043](../../00-overview/decisions/0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md) — the one service model every Compose entry is written from
