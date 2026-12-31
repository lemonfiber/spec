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

A service id is one DNS label of lowercase letters, digits and hyphens, at most 63 of them,
beginning and ending with a letter or a digit, so `2fauth` is one and `My_Service` is not:
it names the container on the stack's network, the directory its configuration is kept in
and the entry it is written under, and `Komga` and `komga` would be two directories on a
disk that minds case and one on a disk that does not (`ARCH-R986`).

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
| `id` | string | ✔ | Unique within this manifest, across the stack **and** across every installed plugin. A collision is refused, naming both. One DNS label: 1 to 63 lowercase ASCII letters, digits and hyphens, beginning and ending with a letter or a digit (`ARCH-R986`). |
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
| `data_ro` | bool | | Only where it `takes_data`: `true` to mount the data root read-only (`ARCH-R553`). Default `false`. |
| `provides` | array | | The capabilities this service claims (`F4-R1`). Core names from the published vocabulary; a plugin's own MUST be namespaced (`F4-R4`). At most one service of a plugin may declare a given core name — see below. |
| `config_path` | string | | Where inside the container its configuration directory is mounted. Default `/config`. |
| `config_ro` | bool | | `true` to mount the configuration directory read-only. Default `false`. |
| `shares_config` | string | | Only where it `fronts`: an absolute path inside this adapter where the whole configuration directory of the service it fronts is mounted, so it writes that service's own files — see [`shares_config`](#shares_config--an-adapter-writing-its-upstreams-files) (`ARCH-R339`). |
| `writes` | array | | Required beside `shares_config` and nowhere else: each file it writes there, relative to it, or `<directory>/*.<ending>`, which go back with the adapter on an undo; empty where it only sets lines in a file that is not its own — see [`shares_config`](#shares_config--an-adapter-writing-its-upstreams-files) (`ARCH-R1132`). |
| `rehearsal` | table | | Only beside `shares_config`: `{ service = "<id>", at = "<path>" }`, a sibling service of the same plugin standing in as its upstream's rehearsal instance, whose whole configuration directory is mounted at `at` — see [`rehearsal`](#rehearsal--a-second-instance-the-adapter-configures) (`ARCH-R554`). |
| `rebuilt` | array | | Relative paths beneath its configuration directory it rebuilds when missing, a cache or a log, which every backup leaves out — see [`rebuilt`](#rebuilt--what-a-backup-leaves-out) (`ARCH-R338`). |
| `mount` | array of tables | | Each further path mounted from its own mount tree, `./mounts/<id>`, which lies apart from its configuration directory: `from` (✔), `to` (✔), `ro` (default `false`), one of `spared` and `state` (✔, `ARCH-R1130`), and `index` (`ARCH-R1131`) — see [mounts](#mounts--from-its-own-tree-and-nowhere-else). |
| `pictures` | string | ✔ if the plugin provides `dashboard.show` | Only on the service whose page the household opens, the one the speaker of `dashboard.show` `fronts` or the speaker itself where it fronts none: the absolute path inside the container its page's pictures are served from, where lemonfiber mounts them read-only — see [its picture](plugin-manifest-wiring.md#its-picture--from-this-machine-never-from-outside) (`ARCH-R991`). |
| `tmpfs` | array | | Absolute paths given scratch space in memory, empty whenever the container starts. |
| `env` | table | | Its environment: a variable's name to one of four typed kinds of value — see [environment](#environment--four-kinds-of-value). |
| `args` | array | | The arguments handed to the image's own entrypoint, for an image that runs nothing until it is told what to: one to sixteen constant strings, each 1 to 256 characters, none holding `$`, `{{` or a control character. Written as Compose `command`, each a literal. Absent means the image's own command (`ARCH-R407`). |
| `container_hostname` | string | | The name its container knows itself by, written as Compose `hostname`. One DNS label of lowercase letters, digits and hyphens, at most 63 of them, beginning with a letter, not ending with a hyphen, and none of `inf`, `infinity` and `nan`, so no program reading its own hostname as a value takes it for a number. Absent means the engine's own, which is drawn from the container's id and can read as one, as `77e670703184` does (`ARCH-R427`). |
| `user_mode` | enum or table | | `image` \| `puid-env` \| `uid` \| `{ uid_env = "<NAME>", gid_env = "<NAME>" }`. Who the container runs as. Default `image`, and `uid` where the service speaks a contract or is `confined` — see [who it runs as](#who-it-runs-as-and-how-tightly-it-is-held). |
| `posture` | enum | | `standard` \| `confined`. How tightly the container is held, as declared. Default `standard`. `confined` only where the plugin's own CI runs the image under it. |
| `memory_mib` | integer | | The memory it expects to need, in MiB. An estimate, summed into a form's footprint (`B1-R18`) and never written as a limit. |
| `mem_limit_mib` | integer | | The most memory the container may hold, in MiB, written as its limit. |
| `needs_free_mib` | integer | | How much must be free, in MiB, on each disk its configuration directory and its `volume` mounts lie on, for it to start at all (`D5-R15`). |
| `data` | table | | What it asks of data that is already there: `from` (✔), the oldest version whose data it takes, and `asked`, where one that runs says its version — see [`data`](#older-data--data) (`ARCH-R1047`). |
| `network` | table | | `{ via = "<capability>" }`: it runs inside the network of the service that fills that capability, and has none of its own — see [`network.via`](plugin-manifest-service-network.md#inside-another-services-network--networkvia). `{ fenced = true }`: its own requests go to addresses others hand it, so it runs inside a fence that refuses every private address — see [`network.fenced`](plugin-manifest-service-network.md#fenced-from-every-private-address--networkfenced). `{ internal = true }`: it reaches the stack's own services and nothing else, so it runs inside a fence that refuses everything outside its own networks; `{ internal = { setting, description, on, off } }`: it does so while the operator holds that setting `on` (`ARCH-R995`) — see [`network.internal`](plugin-manifest-service-network.md#held-inside-the-stack--networkinternal). `{ fronted = true }`: only on an adapter speaking `network.egress-guard` that `fronts` the service holding the tunnel, which it then runs inside, with no network of its own — see [`network.fronted`](plugin-manifest-service-network.md#inside-the-guard-it-fronts--networkfronted). One of `via`, `fenced`, `internal` and `fronted`, never two. |
| `joins` | array | | Other services of the same plugin, by id, that share one network with it which nothing else joins, with no route off the host: a database or a cache only its own plugin's services reach. A service it names is a joined sibling, which speaks, provides, asks and publishes nothing and has no network of its own — see [`joins`](#siblings-on-one-network--joins). |
| `with` | string | | Another service of the same plugin, by id, that this one runs only beside: it starts only where that one starts, stops with it, and waits wherever that one waits, as a tracker that reads tables only its application creates runs with that application — see [`with`](#running-beside-another--with). |
| `accounts_in` | array | | Only on a service a speaker of `owner.claim@1` claims, the service it `fronts` or the speaker itself where it fronts none: other services of the same plugin, by id, each declaring a `mount`, whose mount trees keep the accounts that decide who holds it, as a database keeps an application's. Where somebody else holds it, lemonfiber first names how its account is given (`ARCH-R1106`), and then, for an account the operator did not make, the remedy: removing the plugin, deleting those trees and installing it again — see [`accounts_in`](#where-its-accounts-are-kept--accounts_in) (`ARCH-R987`). |
| `accounts_at` | string | | Only on a service that speaks `identity.source@1`: the DNS name of the host outside the stack that holds the accounts it answers for, named in its `reaches` too. Left out, its plugin's own data holds them, and an undo or a restore that puts older data back keeps out whoever left since (`ARCH-R1021`). |
| `own` | table | | The service may be one the operator runs instead (`ARCH-R1070`): `from`, the oldest version it is connected at; `majors`, every major its recordings prove; `told_at`, the `path` at which it states who it is to somebody who has not signed in, and where in that JSON its `id`, `version` and `name` are, each a JSON pointer. Only on a service an adapter speaking `server.connect@1` fronts. |
| `egress` | table | | The hosts outside the machine it reaches, and the only ones: lemonfiber writes an egress service beside it that carries it to those hosts and nowhere else, while it has at least one to carry it to, and gives it no route off the host of its own. `hosts` (✔), those it reaches whenever it runs; `opens`, those it reaches only while one setting or the Plex link's mode opens them; and `read_at`, the version of it they were read from — see [`egress`](#reaching-out-through-an-egress--egress) (`ARCH-R498`, `ARCH-R496`). Not beside `via`, `fenced`, `internal`, `speaks` or `bind = "loopback"`. |
| `listens` | integer | ✔ if `speaks`, or where it answers on a port other than `port` | The port it answers on inside the container: where `port` is published to, and where the services that ask and the proxy reach it, and lemonfiber where it declares no `contract`. Default `port`. |
| `contract` | integer | | Only where it `speaks`: the port it speaks its contracts on inside the container, published on the loopback interface alone and reached by lemonfiber and nothing else. Default `listens`. Declared apart from `listens` where the service also answers the household or another service, so neither reaches its contract routes (`ARCH-R343`). |
| `speaks` | array | | Each capability contract the service answers as an adapter, written `capability@major` from `contract/capabilities/index.json` (`ARCH-R200`), or `capability@major.minor` to name the minor it answers up to, read as minor `0` where none is named (`ARCH-R508`). A service that speaks a contract is asked over it, and no other way. See [capability-contracts.md](capability-contracts.md). |
| `offers` | table | ✔ if `speaks` | For each contract it speaks, written `capability@major`, a table of `operations`, those it offers, and `unshown`, those of them its recordings cannot show, each to the reason. It is what its adapter's `about` states (`ARCH-R1094`). See [what a plugin offers](capability-contracts-offers.md). |
| `upstream` | table | | Only where it `speaks`: each field of the `upstream.json` lemonfiber writes for this adapter, to `{ secret = "<id>" }` naming a secret the plugin holds, usually one it [mints](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held) (`ARCH-R317`). |
| `fronts` | string | | Only where it `speaks`: the plugin's own service this adapter stands in front of, the upstream it answers its contracts for. It names another service of the same plugin, one that speaks no contract, and its conformance recordings are taken against the digest that service is pinned by. Absent where the service is its own upstream, answering its contracts itself, and then its recordings are taken against its own pin (`ARCH-R344`). |
| `stand_ins` | table | | Each host outside the stack the service reaches, a DNS name, or `*.` and a DNS name of at least two labels for every name one label beneath it that the service makes itself, as `*.<hash>.plex.direct` for the name Plex makes from its own address, to a JSON file beneath the plugin's source that stands in for it while `lemonfiber plugin record` takes its recordings, which reach nothing outside the recording: the `port` it reaches the host on, whether over `tls`, the `headers` every answer carries and the `answers`, each `{ method, path, query, status, body }`, or `text` in place of `body`, answered as written under the `Content-Type` its `headers` name, as `{ "api.radarr.video" = "stand-ins/api.radarr.video.json" }`. Recording only: no service lemonfiber installs is written with it (`ARCH-R950`). |
| `trusts` | string | ✔ if a `stand_ins` file says `tls` | The absolute path inside the container of the certificate bundle its image trusts, where `lemonfiber plugin record` mounts a throwaway bundle holding only the authority its TLS stand-ins answer under. Recording only (`ARCH-R950`). |
| `stand_in_env` | table | | Each environment variable `lemonfiber plugin record` sets to the address of a stand-in, to the host it stands in for, named in the `stand_ins` of this service or of the service it `fronts`: `http://<host>:<port>`, or `https://` where the stand-in answers over TLS, as `{ MUSICBRAINZ_MIRROR = "api.brainzmash.cc" }` on an adapter that points its upstream's MusicBrainz source, a setting the upstream keeps in its own database, at the stand-in. No name it holds is in the service's `env`. Recording only: no service lemonfiber installs, updates or lends is written with it (`ARCH-R956`). |
| `recorded_files` | table | | Each path beneath the service's configuration directory to a file beneath the plugin's source that `lemonfiber plugin record` writes there before the service first starts, as `{ "Library/Application Support/Plex Media Server/Preferences.xml" = "recording/plex/Preferences.xml" }` holding `GdmEnabled="0"`, so Plex starts with local network discovery off. No starting file lies at the path. Not on a service that declares `schedule`. Recording only: no service lemonfiber installs, updates or lends is written with it (`ARCH-R957`). |
| `recorded_replacements` | table | | Each starting file the plugin ships for the service, by its path beneath the service's configuration directory, to a file beneath the plugin's source that `lemonfiber plugin record` starts the service over in its place, as `{ "qBittorrent/qBittorrent.conf" = "recording/qbittorrent/qBittorrent.conf" }` holding `Session\DHTEnabled=false`, so qBittorrent starts with peer discovery off. It names its secrets as the starting file does, and each is written into it the same way. A starting file lies at the path. Not on a service that declares `schedule`. Recording only: a service lemonfiber installs, updates or lends starts over the starting file as shipped (`ARCH-R963`). |
| `discovery` | table | | The link-local discovery the service sends that no setting of its image stops, which `lemonfiber plugin record` has its fence drop rather than fail the service for: `udp`, each `<address>:<port>` it sends UDP datagrams to, and `igmp`, each address it sends IGMP to, only within `224.0.0.0/24`, `239.255.255.250` and, under `udp`, `255.255.255.255`, as `{ udp = ["239.255.255.250:1900", "255.255.255.255:65001"], igmp = ["224.0.0.22"] }` on Plex, which searches for UPnP devices and SAT>IP and HDHomeRun tuners whatever its settings say. Recording only: nothing lemonfiber installs, updates or lends reads it (`ARCH-R959`). |
| `native` | string | | The API this service answers the stack's other services in, by the name those services know it by (`jellyfin`, `plex`, `emby`). Declared on the upstream an adapter `fronts`, where other services reach that upstream directly rather than through the adapter: a request service is set up against a media server in the media server's native API (`F14-R26`, `ARCH-R221`). |
| `signs_in_through` | array | | Only on a service that `provides` `request.intake`: the media servers its upstream signs a household in through, by the name each declares in its `native` (`["jellyfin", "emby"]`). Read before the household agrees to another media server; it opens no way to one, as an ask's `native` does (`ARCH-R1043`). |
| `certificate` | table | | A self-signed certificate lemonfiber makes for the service and writes beneath its configuration directory before it first starts: `key` (✔) and `certificate` (✔), relative paths, and `names` (✔), the host names it is made out to — see [`certificate`](#certificate--one-lemonfiber-makes-for-it) (`ARCH-R356`). Not on a service that provides `stream.guard`, which the core makes one for already. |
| `replaces` | string | | An id the [bundle reserves](bundle.md#the-reserved-register), or the plugin's own id where the bundle [offers the plugin](bundle.md#offered--a-first-party-plugin-the-stack-does-not-ship), of the service whose place this service takes: the same container name, configuration directory and data, so an install takes over what is there rather than running beside it (`ARCH-R299`). It names the service's own id, and only that service may take the reserved id, port and hostname (`ARCH-R222`). Only a first-party plugin's install honours it (`F14-R29`), and the service keeps the stack's setting, secret and credential names for that id, so the install migrates none (`ARCH-R273`). |
| `shape` | enum | | `egress-guard` \| `render`. The one privileged shape lemonfiber writes for this service, from a closed set; each names who may declare it, and the operator approves it apart from the offer — see [shapes](#shapes--the-only-route-to-a-device-or-a-privilege) (`F14-R12`, `F14-R21`, `ARCH-R237`, `ARCH-R238`). |
| `last_rules` | string | | Only on a service whose shape is `egress-guard`: the absolute path of the file its image runs firewall commands from after its own rules. lemonfiber writes the file and mounts it read-only, so the guard's network stays closed until its last rule stands (`ARCH-R236`, `ARCH-R1050`). |
| `metrics` | table | | `{ port, path, series }`: the exporter it is scraped through, on `port` and `path` inside the stack, and the series it is expected to emit. `port` is published on `127.0.0.1` at a port the engine chooses, on the entry of the service whose network it shares where it runs inside another's, and the core scrapes it there. A service settled without it is `unmonitored` ([metrics](capability-contracts-metrics.md), `ARCH-R545`). |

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
writes        = ["services.yaml", "widgets.yaml", "lemonfiber-panels.json"]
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
- **It names what it writes.** `writes` lists each file it writes there, its own records
  among them, or every file of one ending in a directory, as `dashboards/*.json`; never a
  whole directory (`ARCH-R1132`). A file in which it only sets lines of its own stays out,
  and where nothing else is left it says `writes = []`. An undo of the adapter alone leaves the
  service behind it as it is; an older adapter could then find a record it cannot read, or
  take the newer one's page for a change by hand. So these files, and no others, go back
  with the adapter.

The adapter runs as the operator's uid (`F14-R27`), which is who owns the directory, so
nothing beyond the mount is granted for it.

### `rehearsal` — a second instance the adapter configures

An upstream that cannot rehearse a request on its own is rehearsed by a second instance beside
it, configured only through its files, as the first is. The adapter configures both, so it
needs the second's configuration directory as well:

```toml
[[service]]
id            = "cross-seed-adapter"
fronts        = "cross-seed"
speaks        = ["torrent.crossseed@1"]
shares_config = "/upstream"
rehearsal     = { service = "cross-seed-rehearsal", at = "/rehearsal" }
```

- **A sibling and nothing more.** `service` names another service of the same plugin, pinned
  to the same image digest as the service `fronts` names, speaking no contract, publishing
  no port, and held inside the stack by `network.internal = true`. A sibling breaking any of
  these is refused naming the field.
- **The whole directory, read-write.** lemonfiber mounts the sibling's whole configuration
  directory at `at`, held to the rules `shares_config` is held to and not its path, and no
  path inside it.
- **It may hold the key of the service it stands in for.** The adapter presents one
  credential to both instances, so a starting file of the sibling may name a secret declared
  as the service's that the adapter `fronts`, and no other service's (`ARCH-R316`). A
  replaced key is written into the sibling's file as into the upstream's, and both restart
  with it (`ARCH-R318`).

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

### Older data — `data`

```toml
[service.data]
from  = "12"
asked = { path = "/System/Info/Public", field = "Version" }
```

A service whose new version converts what an older one wrote says the oldest version whose
data it takes. Older data is refused before anything is stopped, written or started, with
what to do instead (`ARCH-R1048`), and the version is known or the act is refused
(`ARCH-R1049`).

### Mounts — from its own tree, and nowhere else

A second path beside the first — Jellyfin's `/cache`, Audiobookshelf's `/metadata` —
is a mount whose source lies in the service's own mount tree, a directory lemonfiber
keeps beside its configuration directory rather than inside it:

```toml
[[service.mount]]
from  = "cache"
to    = "/cache"
state = "pictures and transcoded parts it makes again"

[[service.mount]]
from  = "Caddyfile"
to    = "/etc/caddy/Caddyfile"
ro    = true
state = "the routes lemonfiber writes"
```

`from` is a relative path inside the service's own mount tree, a file or a directory,
and lemonfiber writes it as `./mounts/<id>/<from>`. An absolute path, a `..` or an
interpolation is refused, naming the mount, and so is a source lying inside another of
the service's sources. `to` is an absolute path and not `/`; on a service that takes data
it lies outside `/data`; and no two of the service's mounts share a target. So a further
mount widens nothing a reader has to judge: it is a place lemonfiber gave the service,
landing where the image reads it.

Every mount says whose files lie there (`ARCH-R1130`). `spared = true` says that what the
people of the house put into it lies there and nowhere else, as the books of a library do.
An undo, an update that does not hold and a removal leave it as it is (`ARCH-R1119`).
`state = "..."` says in one line what the service keeps there for itself, which an undo puts
back with the version it belongs to. What tells them apart: `spared` is for files that
stand by themselves, `state` for what only makes sense together with that version of the
service. Asking whether something could be made again if it went helps, and misleads for a
database: it cannot be made again, and still has to go back with its version. A mount that
says neither, or both, is refused.

`index` names the file the service finds the others by, as Calibre's `metadata.db`
(`ARCH-R1131`).

A service that runs inside another's network also gets `/lemonfiber`, read-only: a
volume holding the one program that waits until that network is shut (`ARCH-R236`). A
path a service mounts anything at MUST NOT be `/lemonfiber` or lie beneath it, and MUST
be written in plain steps, with no empty step, `.` or `..`.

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
cannot see is state a backup, an install over it and the question "what can this reach" all miss.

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

- **Only the service's own.** A placeholder names a `[[secret]]` whose `of` is the service
  the file is for. The one exception is the sibling an adapter names as its
  [`rehearsal`](#rehearsal--a-second-instance-the-adapter-configures), whose files may also
  name a secret of the service that adapter `fronts`. A credential that crosses is another
  service's and stays out of this plugin's files.
- **None that declares `needs`.** A starting file is written once, and a setting that
  changes later does not write it again, so a secret read only under some settings'
  values goes in the service's environment or an adapter's `upstream` (`ARCH-R998`).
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
  is refused by name, and the old value stays in force. A running service is stopped
  first and started again after, because some write their settings as they stop and would
  put the old value back (`ARCH-R318`). A file shipped with nothing but one placeholder
  has no text around it, and its one line that is not blank is the line.
- **Undone on the same line.** Undoing a replacement looks only at that line, since many
  services rewrite the rest of the file as they run. It puts the old value back there where
  the line still holds the new one, or a hash of it the service made again under its own
  salt, and is refused by name where the line is gone, stands twice or holds anything else
  (`ARCH-R318`).
- **Refused where what runs is unknown.** Where the container engine does not answer, nobody
  can say which service runs on the value, so a replacement and its undo are refused and
  nothing changes. A service whose file is written and that is not known to have started on
  it is named with what starts it, never as holding the new value (`ARCH-R318`).
- **Refused before it is published.** `lemonfiber plugin check`, `plugin conform` and
  `plugin record` refuse of a plugin's starting files what an install refuses, so its
  author reads it before an operator does (`ARCH-R997`).

### Environment — four kinds of value

A service's environment, and the four kinds of value a variable may hold, are on
[their own page](plugin-manifest-service-environment.md).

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

### Whose network it runs in — `network`

Inside another service's, inside a fence of its own, or inside the guard it fronts: the
four forms are on [their own page](plugin-manifest-service-network.md).

### Siblings on one network — `joins`

```toml
[[service]]
id    = "trackarr"
joins = ["trackarr-postgres", "trackarr-redis"]
```

Some upstreams run as several programs that reach each other and nobody else: an
application and the database and cache it keeps its state in. No ask joins them, since
none of them fills a capability for the others, and a plugin introduces no link by name to
a service the stack or another plugin runs (`F4-R12`). `joins` states a link inside the
plugin instead, as `rehearsal` names a sibling (`ARCH-R917`):

- **One network, the plugin's own.** Every service of a plugin that declares `joins`, and
  every service one names, is on one network, which no service of another plugin or of
  the stack joins, with no route off the host. Two services that each declare `joins`
  reach each other on it, so an application reaches its tracker's private port without
  either naming the other.
- **In a network namespace of its own.** A service declaring `joins` shares its network
  namespace with no service outside its plugin. It takes neither `network.via` nor
  `network.fronted`, and no service runs inside its network: it neither provides nor
  speaks `network.egress-guard` as its own upstream, and no adapter speaking it `fronts`
  it. Every service in one namespace is on each network that namespace joins, so any of
  these would put its siblings in reach of services of another plugin or of the stack;
  each is refused naming `service <id>.joins`. A service declaring `network.internal`
  or `network.fenced` runs inside a fence of its own, which nothing else shares, so it
  may declare `joins`.
- **Only its own plugin's.** A name is another service of the same plugin, never the
  service itself, and each is named once; anything else is refused naming
  `service <id>.joins`.
- **A joined sibling is reached and nothing more** (`ARCH-R918`). A service another names
  in `joins` speaks, provides and asks nothing, publishes no port, declares neither
  `network` nor `egress`, is named by no `[[wiring]]`, so the proxy routes no hostname to
  it and no panel shows it, and no adapter `fronts` it. It has no network of its own, so
  it is on the plugin's network alone and has no route off the host on any network: a
  database answers its siblings and can reach nothing, with no fence written for it. A
  manifest breaking any of these is refused naming `service <id>.joins` of the service
  naming it.
- **Started once its siblings are up.** A service declaring `joins` starts only once each
  sibling it names that declares a `command` health is healthy, in the stack and in a
  recording alike, so an application's first start does not race its database's
  (`ARCH-R952`).

### Running beside another — `with`

```toml
[[service]]
id   = "trackarr-tracker"
with = "trackarr"
```

Some programs of one upstream are of no use without another: a tracker that answers from
tables its application creates on first start reads nothing until that application has
run. `with` states that, inside the plugin, as `joins` states a shared network
(`ARCH-R978`):

- **Only its own plugin's.** It names another service of the same plugin, never the
  service itself, and the services `with` links never come back round to where they
  started; anything else is refused naming `service <id>.with`. Every service of a plugin
  sits in one profile, so the two are in every form together.
- **Started, stopped and held with it** (`ARCH-R979`). lemonfiber starts the service only
  where the one it names is started, stops it whenever that one is stopped, and holds it
  back wherever that one is held back, waiting for what that one waits for (`ARCH-R351`),
  for a proof owed it (`ARCH-R958`), or for a fence or an egress that cannot be written.
  The fence or the egress lemonfiber writes beside a held service is held with it, and a
  joined sibling every service naming it in `joins` is held with them, so a database runs
  for nobody nowhere.
- **The plugin's alone.** The service the stack keeps for an `installed` part until its
  move carries no `with` (`ARCH-R275`); the plugin runs both services, and the stack only
  the one.

### Where its accounts are kept — `accounts_in`

```toml
[[service]]
id          = "trackarr"
joins       = ["trackarr-postgres", "trackarr-valkey"]
accounts_in = ["trackarr-postgres"]
```

A part claimed over `owner.claim@1` is claimable only while it holds no account, so a part
somebody else holds is freed by taking away the accounts it holds. Most keep them in their
own configuration directory, and resetting that frees them. Some keep them in another
service of their plugin: Trackarr's are rows in its Postgres, whose data lies in that
service's mount tree, which a removal leaves standing where it holds files (`F6-R7`), and
which a reinstall then finds again. `accounts_in` names where they are (`ARCH-R987`):

- **Only its own plugin's, and only what keeps files.** It names other services of the same
  plugin, never the service itself, each declaring a `mount`, and it is declared only on a
  service a speaker of `owner.claim@1` claims; anything else is refused at install as
  `PLUGIN-3`, naming `service <id>.accounts_in`.
- **The remedy names the trees.** Where `owner` answers `Theirs` for the service, seed's
  refusal and the doctor say that only a part holding no account can be claimed, name first
  how its account is given (`ARCH-R1106`), and then, for an account the operator did not
  make, name as the remedy removing the plugin, deleting the mount tree of each service it names, by
  its path on the machine, and installing the plugin again.
- **Absent, the remedy is the configuration.** A service declaring none is freed by
  resetting its configuration and running `lemonfiber seed`, the remedy seed and the doctor
  name for it.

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
else, while it has at least one host to carry it to (`ARCH-R498`):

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
- **It is there only while it has somewhere to go.** Where `hosts` is empty and every
  `opens` is closed, lemonfiber writes no egress service and points the service at none, so
  the service has no route off the machine at all, rather than an egress that would refuse
  to start on an empty list. The first apply after an `opens` that names a host is opened
  writes it; the first apply after the last is closed takes it away.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `hosts` | array of tables | ✔ | The hosts it always reaches: each `host` (✔), a lowercase DNS name of at least two labels that is not and is not under a special-use name (`localhost`, `local`, `internal`, `lan`, `localdomain`, `home.arpa`, `test`, `invalid`, `example`, `onion` or `arpa`), and `read_from` (✔), one or more `path:line` places in the service's source where that host is reached. May be empty where every host is opened. |
| `opens` | array of tables | | Each set of hosts it reaches only while one condition holds: `name` (✔), the feature in the terms the operator reads; `hosts` (✔), as above; and exactly one of `settings`, one or more settings of the plugin's own, open where the operator set every one of them to `on` and closed where any is unset or anything else, and `plex_link`, a Plex link mode (`managed`, `owner` or `fronted`), open while the stack's Plex link is in that mode (`C6-R26`). |
| `read_at` | string | | The version of the service whose source the hosts were read from. Where declared it equals the service's `tag`, so moving its pin without reading its hosts again is refused. |

The doctor names each `opens` that is closed, by its `name`, and the setting or mode that
opens it, as information and not as a fault (`ARCH-R496`).

A setting an `opens` names needs no variable that reads it: it is listed among the
plugin's settings, `off` until the operator sets it, saying which hosts it lets which
service reach and for what, and `lemonfiber settings set` takes it. Where a variable of
the service reads it too, its reference may describe it and declare its choices
(`ARCH-R940`).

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
| `depends_on` | An ordering edge, by name. The one edge the format writes is [`network.via`](plugin-manifest-service-network.md#inside-another-services-network--networkvia)'s, to whatever fills the capability it names, because a container inside another's network cannot start before that network exists; it is the edge that keeps torrent traffic inside the tunnel (`B1-R14`). Any other edge between services is a source of failures nobody can attribute, and one naming a service is a link by name. |
| `[[wiring]]` | The bundle's [choices of filler and links by name](bundle.md#wiring--a-choice-of-filler-or-a-link-by-name) — `by`, `asks`, `filled_by`, `to`: who is chosen for whom, and who names whom. **Not the [`[[wiring]]`](plugin-manifest.md#wiring--how-the-stacks-own-services-reach-one-service) below**, which is spelled the same and says something else: `hostname`, `dashboard_group` and `service`, naming where lemonfiber puts *this* plugin's service on the proxy and the dashboard. One is a link between two services; the other is one service's own address. Since `ARCH-R127` made the plugin's a list too, the spelling no longer tells them apart and the file it is written in is what does. A plugin declares what it can do in `provides`, is asked for by whatever already asks, and asks in [`[[ask]]`](plugin-manifest.md#ask--what-a-plugins-service-asks-for), by capability only. In particular it cannot introduce a **by-name** link, which is `F4-R12`'s third clause: a by-name wiring is the operator's exception to make and a plugin naming another service is reaching into wiring it does not own. |
| `profile` | Assigned, not declared: by the [bundle](bundle.md#profiles-and-forms-for-a-part) for a first-party plugin, and `plugin-<id>` for any other ([what lemonfiber writes](plugin-manifest.md#what-lemonfiber-writes)). |
| `environment` | Free-form variables. A free-form pair is how a manifest would configure its way past what the format says it does, and a value carrying `${…}` would read the stack's environment file, credentials included. A service's environment is [`env`](#environment--four-kinds-of-value) instead, where every value is one of four typed kinds and nothing is interpolated. |
| `ports`, `volumes`, `networks`, `network_mode`, `devices`, `cap_add`, `user`, `privileged`, `entrypoint`, `command` | Compose's own keys. Each is what lemonfiber writes from the typed fields above or never writes at all, `command` from `args` and `entrypoint` never, save on a service that runs inside another's network, where lemonfiber writes its own waiting program ahead of the image's own start (`ARCH-R236`), and a manifest naming one is naming the output rather than declaring the service. |
| `last_release` | An abandonment signal maintained by the people reviewing the bundled pins, in the bundle beside each pin (`F2-R14`). Self-reported by a plugin it would signal nothing. |

## Requirements

The contract's other rows are in [the manifest contract](plugin-manifest.md#requirements).

| ID | Requirement |
|----|-------------|
| **ARCH-R1021** | A service that speaks `identity.source@1` MAY declare `accounts_at`, the DNS name of the host outside the stack that holds the accounts it answers for; one that declares none holds them in its plugin's own data. lemonfiber MUST refuse to install a manifest, as `PLUGIN-3` (`REFUSED`), naming `service <id>.accounts_at`, where the service does not speak that contract, where the value is no DNS name or is not named in what the service `reaches`; and MUST refuse one whose recording of `whoever` does not answer `unsupported`, as [ARCH-R377](capability-contracts.md#requirements) asks of such a source, as the failed conformance case it is. |
| **ARCH-R1047** | A service MAY declare `data`, with `from`, the oldest version whose data it takes, read against versions as image tags are compared, and optionally `asked`, a `path` on the service's own port and the `field` of its answer in which one that runs says its version without anybody signing in. A manifest whose `from` is above the service's own `tag` MUST be refused, naming `service <id>.data.from`. Absent, lemonfiber MUST ask nothing of data that is already there. The core MUST name no service and no version here: what it says comes from the service's name and this table. |
| **ARCH-R1048** | Before anything is stopped, written or started, every act that starts a service declaring `data.from` (`ARCH-R1047`) on data that is already there MUST know the version that wrote it (`ARCH-R1049`) and MUST refuse where that is older: adopting a setup, an update of a plugin or of the stack, a restore of one service, and an installation over a directory a removed plugin left. The refusal MUST name the service, the version found and the oldest it takes, and MUST say that nothing was changed and what ran goes on running; that data lemonfiber wrote itself, by its own record, cannot be taken over by this version, and that any other data is kept by updating it where it is now to at least that version, after a copy of it, and running this again; and that starting afresh instead loses the accounts and what was watched in it, and does not touch the household's own files. The refusal MUST say where the old data is and that lemonfiber deletes none of it. A restore of a whole stack and the undoing of an update MUST NOT be refused by this, since each brings back the versions that wrote the data together with it. Adopting a setup that is refused MUST also say that it can be left running as it is, or updated to at least that version first. An update of the stack that holds such a service MUST be refused whole, before anything is stopped or backed up, and MUST name every service that stands in the way in one answer, each with how to go on without its data: remove its plugin, which leaves the data, move the directory it names out of the way, then update. |
| **ARCH-R1049** | The version that wrote a service's data MUST be taken, in this order, from the server that runs on the very directory the act is about, at `data.asked`; from what lemonfiber wrote down of the version it last started on that directory; and from the tag of the container that stands there, where that names a version. A server that runs on any other directory says nothing here. lemonfiber MUST write that version down before the container starts, MUST put the earlier one back where an update is turned back or undone, MUST keep it when a plugin is removed, and MUST note it in each backup, for each service in it. For a restore of one service only the version its backup notes counts; a backup that notes none is refused, saying that it does not tell which version wrote this service's data, so this service alone cannot be put back from it, and that a restore of the whole stack can. Where the server does not run and what is written down and the tag name different versions, the act MUST be refused naming both; where none of the three says it, the act MUST be refused. Either refusal changes nothing and MUST say how to go on: start the server as it is and run this again. lemonfiber MUST NOT guess a version, and there MUST be no way to go on without one. |

## Related

- [plugin-manifest](plugin-manifest.md) — the rest of the contract, what lemonfiber writes from it, its validation and its requirements
- [stack-manifest](stack-manifest.md) — the vocabulary a plugin's service is declared in
- [bundle](bundle.md) — the ids a first-party `replaces` may name, and the profile its services sit in
- [ADR-0043](../../00-overview/decisions/0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md) — the one service model every Compose entry is written from
