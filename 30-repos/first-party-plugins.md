# Repos: the first-party plugins

**Status:** Accepted

One page for every bundled part's repository, and for each first-party plugin the bundle
offers rather than ships. Each is a first-party plugin, written in the same manifest as
anybody's, pinned by the default bundle and embedded in the binary.

**Implements:** [ADR-0041](../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md)
and [the bundle's shape](../20-architecture/contracts/bundle.md#why-it-is-shaped-this-way),
for [F14-R7](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)
and [F14-R15](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md).
The manifest is [plugin.toml](../20-architecture/contracts/plugin-manifest.md) and the
pin is [bundle.toml](../20-architecture/contracts/bundle.md).

---

## Which repositories

Every bundled part has a repository of its own, named `plugin-` followed by the id of
the stack service it takes the place of, which is also its plugin id. The container,
the configuration directory, the settings and the journal therefore keep their names
when a part's source moves. `30-repos/repos.toml` lists each with `plugin = "<id>"` and
says with `image` whether it builds an image.

| Repository | The part | Builds an image |
|---|---|---|
| `lemonfiber-plugins/prowlarr` | the indexer manager, with its adapter | yes |
| `lemonfiber-plugins/flaresolverr` | the solver that gets past an indexer's bot protection | no |
| `lemonfiber-plugins/nzbhydra2` | the Usenet indexer search, with its adapter | yes |
| `lemonfiber-plugins/trackarr` | the indexer source, a private BitTorrent tracker, with its adapter | yes |
| `lemonfiber-plugins/sabnzbd` | the Usenet download client, with its adapter | yes |
| `lemonfiber-plugins/gluetun` | the egress guard | no |
| `lemonfiber-plugins/qbittorrent` | the torrent client, with its adapter | yes |
| `lemonfiber-plugins/sonarr` | the television curator, with its adapter | yes |
| `lemonfiber-plugins/radarr` | the film curator, with its adapter | yes |
| `lemonfiber-plugins/lidarr` | the music curator, with its adapter | yes |
| `lemonfiber-plugins/bindery` | the book curator, with its adapter | yes |
| `lemonfiber-plugins/bazarr` | the subtitle fetcher, with its adapter | yes |
| `lemonfiber-plugins/recyclarr` | quality sync | no |
| `lemonfiber-plugins/unpackerr` | archive extraction | no |
| `lemonfiber-plugins/seerr` | the request service, with its adapter | yes |
| `lemonfiber-plugins/calibre-web-automated` | the book library | no |
| `lemonfiber-plugins/audiobookshelf` | the audiobook server, with its adapter | yes |
| `lemonfiber-plugins/navidrome` | the music server | no |
| `lemonfiber-plugins/homepage` | the dashboard | no |
| `lemonfiber-plugins/jellyfin` | the media server, with its adapter | yes |
| `lemonfiber-plugins/door` | the guarded door | no |
| `lemonfiber-plugins/caddy` | the proxy | yes |

`lemonfiber-plugins/trackarr` brings Trackarr, a private BitTorrent tracker the household runs
itself, as the first filler of `indexer.source`, which no other part fills. The bundle pins it
`installed` in the `search` profile, so its adapter is the bundled service declaring
`indexer.source` ([ARCH-R107](../20-architecture/contracts/capability-vocabulary.md)) and a
third-party plugin may provide that capability as it may any other. The closures of the
`search`, `hunt`, `tv`, `movies`, `music`, `books`, `auto` and `full` forms hold that profile,
and those of `dl`, `library` and `proxy` do not. An `up` or `switch` starting any of those
eight forms on a machine where Trackarr is not installed and was not removed offers installing it
from the tree the build carries, rehearsed and agreed to as any install is, and without the
operator's yes writes and starts nothing of the form; one starting `dl`, `library` or `proxy`
alone offers nothing ([ARCH-R298](../20-architecture/contracts/bundle.md)). Trackarr runs as
four programs beside its adapter: its application, the service `trackarr`, which serves the
Torznab API and declares `replaces` naming it as every installed part's service of the
plugin's id does ([ARCH-R266](../20-architecture/contracts/bundle.md)); its tracker; and the
PostgreSQL database and the cache those two keep their state in, a Redis-compatible store run
from an image under an OSI-approved licence, as every bundled service's is
([F2-R5](../10-functional/features/f-extensibility/f2-service-catalogue.md)). The application
and the tracker name the database and the cache in `joins`, so those are reached by those two
alone and have no route off the host
([`joins`](../20-architecture/contracts/plugin-manifest-service.md#siblings-on-one-network--joins)).
Installed, the database and the cache start. The application is held back until the operator
sets the announce URL, `trackarr:announce-url`, the tracker's address as peers outside the
machine reach it, and the tracker and the adapter, each declared `with` the application, wait
beside it; status, the doctor and each rehearsal name it and what it waits for
([ARCH-R351, ARCH-R979](../20-architecture/contracts/plugin-manifest.md)). Until the URL is
given Trackarr is a source for nobody, and the act that gives it starts what waited where a
form holding Trackarr runs, or leaves it to that form's next start
([ARCH-R980](../20-architecture/contracts/plugin-manifest.md)); that start claims Trackarr,
asks its proofs and hands Trackarr to the indexer search
([ARCH-R926, ARCH-R958](../20-architecture/contracts/plugin-manifest.md),
[ARCH-R982](../20-architecture/contracts/capability-contracts-facets.md)). Trackarr publishes
no image, so the repository builds the application's and the tracker's from Trackarr's source
at its release tag, each named after its service under the plugin's own,
`ghcr.io/lemonfiber-plugins/trackarr/<service>` (`REPO-R112`). Its adapter speaks
`owner.claim` and `indexer.source` in front of the application: it claims Trackarr's first
account, the administrator, with the password and panic password the plugin mints, and hands on
the Torznab API Trackarr serves with that administrator's key, which it reads from Trackarr
signed in as it, so the operator copies no key
([D1-R29, D1-R30, D1-R31](../10-functional/features/d-content/d1-seed.md)). It builds an adapter
image, so the train tags it.

Two parts keep the repositories they already have:
[`lemonfiber-decline`](lemonfiber-decline.md) and
[`lemonfiber-request-gate`](lemonfiber-request-gate.md) each declare their service in a
`plugin.toml` of their own beside the image they build (`REPO-R94`).

`lemonfiber-plugins/ntfy` is a first-party plugin the bundle offers and does not ship, pinned as an
`[[offered]]` and installed only where the operator asks
([ARCH-R394](../20-architecture/contracts/bundle.md)). It runs the stack's own push
server, ntfy, the self-hosted channel offered first for notifications
([B9-R11](../10-functional/features/b-running/b9-notification-backends.md)), and builds
no image. Its repository is held to everything below as a part's is.

`lemonfiber-plugins/emby` and `lemonfiber-plugins/medusa` are offered the same way, each a second filler of what a
part fills: Emby in Jellyfin's place as the media server and identity source, and Medusa in
Sonarr's as the television curator. `lemonfiber-plugins/medusa` runs `lemonfiber-medusa`'s image as its
upstream, which it pins (`OPS-R93`): Medusa rebuilt so that it fetches the NZB of a release
it grabs itself and hands its download client the file, as Sonarr does, so the download
client reaches no indexer. `lemonfiber-plugins/plex` puts Plex in the media server's place and
is neither shipped nor offered: the operator installs it from its repository. Each builds an
adapter image, so the train tags it, and each repository is held to everything below as a
part's is.

`lemonfiber-plugins/transmission`, `lemonfiber-plugins/nzbget` and `lemonfiber-plugins/byparr` are offered the same way, each a
second filler of what a part fills: Transmission in qBittorrent's place as the torrent client,
NZBGet in SABnzbd's as the Usenet download client, and Byparr in FlareSolverr's as the solver
an indexer's bot protection is passed with. `lemonfiber-plugins/byparr` runs `lemonfiber-byparr`'s
image as its upstream, which it pins (`OPS-R93`): Byparr with its browser's launch counter off.
Each builds an adapter image, so the train tags it, and each repository is held to everything
below as a part's is.

`lemonfiber-plugins/dashy` is offered the same way, Dashy in Homepage's place as the dashboard. It runs
`lemonfiber-dashy`'s image as its upstream, which it pins (`OPS-R93`), and builds an adapter
image, so the train tags it, and its repository is held to everything below as a part's is.

`lemonfiber-plugins/traefik` is offered the same way, Traefik in Caddy's place as the proxy. It runs
Traefik's own image, pinned by tag and digest, and builds an adapter image, so the train tags
it, and its repository is held to everything below as a part's is.

`lemonfiber-plugins/configarr` is offered the same way, Configarr in Recyclarr's place as quality sync. It
runs Configarr's own image as a scheduled service, which runs to completion at the times its
schedule names, and builds an adapter image, so the train tags it, and its repository is held
to everything below as a part's is.

`lemonfiber-plugins/cross-seed` and `lemonfiber-plugins/autobrr` are offered the same way, each filling a
capability no part fills: cross-seed as the cross-seeding tool over `torrent.crossseed`
([H1](../10-functional/features/h-glue/h1-cross-seed.md)), and autobrr as the announce watcher
over `release.announce` ([H2](../10-functional/features/h-glue/h2-autobrr.md)). Each runs its
upstream's image, which it pins, beside a second instance of it: cross-seed's rehearsal instance
answers a dry run ([ARCH-R532](../20-architecture/contracts/capability-contracts-cross-seed.md)),
and autobrr's decider answers a replay
([ARCH-R531](../20-architecture/contracts/capability-contracts-announce.md)). Each builds an
adapter image, so the train tags it, and each repository is held to everything below as a part's
is.

`lemonfiber-plugins/grafana` holds Grafana as the metrics renderer over `metrics.render`
([K1](../10-functional/features/k-observability/k1-metrics.md)), which an operator installs
where the dashboards the web surface draws are not enough. It runs `lemonfiber-grafana`'s image
as its upstream, which it pins (`OPS-R93`), its dashboards and its datasource provisioned
read-only from the files the core generates and its queries answered by the core's store
([ARCH-R548](../20-architecture/contracts/capability-contracts-metrics.md)). It is held inside
the stack, so it reaches neither the internet nor the household's network, and its queries reach
the core only where the operator approves `core@grafana`
([ARCH-R990](../20-architecture/contracts/plugin-manifest.md)). It is offered the same way. It
builds an adapter image, so the train tags it, and its repository is held to everything below as a
part's is.

`lemonfiber-plugins/perses` puts Perses in the metrics renderer's place in Grafana's stead, the
substitute that proves `metrics.render`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered. It draws only what the core provisions: everybody, its administrator
too, reads and nobody saves, and its sign-up is off, so its one account is the administrator
lemonfiber mints. It is held inside the stack as Grafana is, and reaches the core only where the
operator approves `core@perses`. It builds an adapter image, so the train tags it, and
its repository is held to everything below as a part's is.

`lemonfiber-plugins/uptime-kuma` puts Uptime Kuma in the outside watcher's place, filling `status.watch`
([ADR-0061](../00-overview/decisions/0061-the-outside-watcher-is-a-capability-the-core-provisions.md)),
and is offered the same way, in the `watch` profile, which runs beside whichever forms run.
It builds an adapter image, so the train tags it, and its repository is held to everything
below as a part's is.

`lemonfiber-plugins/gatus` puts Gatus in the outside watcher's place in Uptime Kuma's stead,
the substitute that proves `status.watch`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
offered the same way, in the `watch` profile too. Its adapter provisions the monitors
lemonfiber asks for by writing the configuration file Gatus reloads, and records a job's
check-in on the external endpoint that holds its tag. It builds an adapter image, so the train tags it, and its
repository is held to everything below as a part's is.

`lemonfiber-plugins/ombi` puts Ombi in the request service's place in Seerr's stead, the
substitute that proves `request.intake`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered either. It runs `lemonfiber-ombi`'s image as its upstream, which it
pins (`OPS-R93`), Ombi reaching The Movie Database over https so its lookups leave through the
egress. Its adapter makes Ombi's first run itself, for a local
administrator of its own that nobody signs in as, writes the key lemonfiber minted as the one
Ombi answers its API to, and turns Ombi's analytics off. It builds an adapter image, so the
train tags it, and its repository is held to everything below as a part's is.

`lemonfiber-plugins/lazylibrarian` puts LazyLibrarian in the book curator's place in Bindery's
stead, the substitute that proves `books.curate`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered either. LazyLibrarian starts from a configuration written once at
install, holding the key lemonfiber minted as the one its API answers to and an account
lemonfiber minted for its web interface, with its telemetry off; nothing writes it while
LazyLibrarian runs. Its adapter speaks `library.curate` and `books.curate` through that API, and
answers what the API cannot do as unsupported. LazyLibrarian hands SABnzbd the indexer's
address of each NZB, which SABnzbd, with no network to the indexer, cannot fetch, and its one
setting for handing over a copy of its own serves that copy at an address with no login. So the repository builds
LazyLibrarian's own image on linuxserver.io's, patched to fetch each NZB itself and upload it
to SABnzbd, and to serve none, as `ghcr.io/lemonfiber-plugins/lazylibrarian/lazylibrarian`
(`REPO-R113`). It builds an adapter image, so the train tags it, and its repository is held
to everything below as a part's is.

`lemonfiber-plugins/jackett` puts Jackett in the indexer source's place in Trackarr's stead, the
substitute that proves `indexer.source`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered either. Its adapter hands on the Torznab API Jackett serves for
every indexer it holds at once, with the key Jackett answers it to and each category those
indexers serve, and refuses the API while Jackett holds no indexer, since it then serves no
category. It sets a password lemonfiber minted on Jackett's web interface, which is open to
whoever reaches it until one is set, and reads Jackett's key and release behind it. It builds an
adapter image, so the train tags it, and its repository is held to everything below as a part's
is.

`lemonfiber-plugins/droppedneedle` puts DroppedNeedle in the music curator's place in Lidarr's
stead, the substitute that proves `music.curate`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered. DroppedNeedle takes no key it is given, so its adapter makes
its first run itself, for an administrator lemonfiber minted, and keeps the one full-access API
key it then creates owner-only in its configuration. Its adapter speaks `library.curate` and
`music.curate` through that API, and answers what the API cannot do as unsupported. It builds an
adapter image, so the train tags it, and its repository is held to everything below as a part's
is.

`lemonfiber-plugins/sublarr` puts Sublarr in the subtitle finder's place in Bazarr's stead, the
substitute that proves `subtitles.fetch`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered either. Sublarr starts with the key lemonfiber minted as the one its
API answers to, handed to it in its environment. Its adapter speaks `subtitles.fetch` through
that API, writes the household's languages into one language profile every title falls back to,
and never switches Sublarr's translation on, so a language no provider has a subtitle in stays
missing. It builds an adapter image, so the train tags it, and its repository is held to
everything below as a part's is.

`lemonfiber-plugins/wireguard` puts WireGuard in the egress guard's place in Gluetun's stead,
the substitute that proves `network.egress-guard`
([F14-R31](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)), and is
neither shipped nor offered either. It runs `lemonfiber-wireguard`'s image as its upstream,
which it pins (`OPS-R93`): linuxserver.io's WireGuard image, which holds the tunnel and takes
the `egress-guard` shape, writing the tunnel's configuration from the operator's settings as it
starts, with a persistent keepalive for the peer and a kill switch refusing everything that
would leave other than through the tunnel. Its adapter writes nothing of the tunnel's: it sits
inside the image's network namespace with no privilege of its own (`ARCH-R919`), answering
`up` from the tunnel's interface (`ARCH-R920`). It forwards no
port, so `forwarded` answers none, and runs no control server, so `secure` answers that there
is nothing to hold (`ARCH-R357`). It builds an adapter image, so the train tags it, and its
repository is held to everything below as a part's is.

## What each holds

| Path | What it is |
|---|---|
| `plugin.toml` | The manifest: the part's service, its claims, asks and proofs |
| `config/<id>/` | The part's starting files, written into its configuration directory ([ARCH-R271](../20-architecture/contracts/plugin-manifest.md)) |
| `recordings/<id>/` | The recordings its claims and proofs name, each taken from the pinned image, and under `files/` what a scheduled part's runs leave, which its adapter's cases are recorded over ([ARCH-R490](../20-architecture/contracts/plugin-manifest.md)) |
| `conformance/` | Where the plugin speaks a contract, the cases it is held to |
| `targets.toml` | The core release, or the core commit on `main`, it is validated and proved against (`OPS-R89`) |
| `images/<service>/` | Where it builds an image for another service of its plugin: a `Dockerfile` whose `ARG VERSION` names the upstream release it builds, from that upstream's source (`REPO-R112`) or on that upstream's image with the repository's own patches (`REPO-R113`) |

The catalogue's copy of a part reproduces these paths, so every materialised file
keeps its path (`ARCH-R267`). A part
with no adapter declares one service, the bundle assembles it into the stack the core
ships, and its in-process adapter is the core's; the release whose bundle installs the
part deletes that adapter (`ARCH-R266`).

The adapters in front of Sonarr, Radarr, Lidarr and Prowlarr take the client they share
from [`adapter-kit-servarr`](adapter-kit-servarr.md) at a commit, and hold only what their
own upstream alone answers (`REPO-R99`). The adapters in front of Jellyfin and Emby take
the client of their API family and what both answer alike from
[`adapter-kit-jellyfin`](adapter-kit-jellyfin.md) at a commit (`REPO-R115`).

## What its CI runs

- **The manifest**, against the schema the core it targets publishes.
- **Its claims and proofs**, against its recordings, and every image digest resolved on
  both platforms.
- **Its conformance recordings**, held to the core's one judge by `lemonfiber plugin
  conform`, at the lemonfiber `targets.toml` names, whether or not the repository holds tests
  that call that judge themselves
  ([ARCH-R988](../20-architecture/contracts/capability-contracts.md)).
- **Its published ports**: each one a change adds is held to be published by no other
  first-party plugin on its `main`, unless one of the two services `replaces` the other
  (`REPO-R122`, `scripts/ports.py`). A change that adds none asks nobody. The bundle's
  register reserves the ports of the plugins it pins alone (`ARCH-R269`).
- **Each image under its posture**, the image started under what its manifest declares,
  healthy and answering its probes ([ARCH-R250](../20-architecture/contracts/plugin-manifest.md)),
  and each run proof run live, wherever a change moves a service's image, digest,
  posture, environment or user (`REPO-R93`).
- **Its recordings, taken again from the commit**: the image built from the plugin's own
  `Dockerfile` wherever it has one, and `lemonfiber plugin record --check` at the
  lemonfiber `targets.toml` names held to every recording committed beside the manifest
  ([ARCH-R285](../20-architecture/contracts/plugin-manifest.md)), given that image as
  `--adapter` where a service of the plugin `fronts` one, or where the plugin's own
  service speaks a contract itself and runs that image, and as `--built` where no
  service speaks a contract and the plugin's own service runs the image published from
  that `Dockerfile`, or, before its first pin, exactly the image and digest its last
  `FROM` builds on; a revision recorded so ships nothing, and neither a train tag nor
  the bundle takes it (`scripts/first_pin.py`). Before any recording, each service that
  speaks a contract is started as lemonfiber runs an adapter, from the image built from
  the commit where it runs the repository's own image and from its pin otherwise, and its
  `about` is held to the manifest: the contracts it names, minor included, are the ones its
  `speaks` names, the comparison an install makes (`REPO-R120`, `scripts/spoken.py`). An
  adapter that no such service runs is refused, except in the change that adds it (below).
  A change to what the adapter answers is recorded with
  `lemonfiber plugin record --adapter <that image>` in the same pull request, and the pull request that moves the adapter's pin to the image its
  `main` published holds every recording to that pin. The plugin holds no recorder of its
  own.
- **Its adapter's crate and image**, where it builds an adapter, through `spec`'s
  `adapter-rust` and `adapter-image` and no copy of either: the crate's format, lints and
  tests, every line outside `src/main.rs` reached by a test, its dependency policy and the
  toolchain it promises; the image built, run as lemonfiber runs it and answering its own
  health check under the plugin's key, and refusing to start where it cannot read that key
  (`REPO-R119`). Its recordings are taken again by `first-party-plugin`'s `live` job alone.
- **The images it builds for its other services**, each one a pull request changes built
  on both platforms and published by nothing, so a patch whose lines are gone fails before
  it merges; `main` publishes them through `nested-image` (`REPO-R112`, `REPO-R113`).
- **The organisation's shared hooks**, as `shared/adoption.toml` states them.
- **Its upstream pins**, moved every week by `upstream-pins` where its manifest runs an
  upstream's image (below).

An adapter reaches its manifest in two changes, since a manifest names an image by the
digest it was published under and only `main` publishes one. The first adds the crate and
its `Dockerfile`, on a base that builds no adapter; it says it ships nothing, every service
is recorded from its pin, and its merge publishes the adapter's first image. The second
adds the adapter's service at that digest. Any other change is refused until the manifest
runs the adapter, a fix to the adapter among them (`REPO-R120`).

A repository that builds an image also builds and publishes it from every commit on its
`main` and from each train tag (`OPS-R90`, `OPS-R91`). `manifest-pin` moves the
manifest's pin to each, with every recording taken again from the new image as an
upstream's pin is below. Its tag, `main-<commit>` or the train's version, does not name
the release of what it is built on, so where a service declares `built_on`, the tag the
`Dockerfile`'s last `FROM` names is that release: `first-party-image` reads it from the
`Dockerfile` it built and hands it to `manifest-pin`, which writes it into
`built_on.release` and into each proof of that service expecting the release it was
built on, the way an upstream's release moves below, so `caddy.version` expects
`v2.11.8` and a space once `lemonfiber-caddy` builds on `caddy:2.11.8`; and a commit that changes nothing but the pin, its recordings,
its proofs and its `targets.toml` publishes no image. The proxy's image is Caddy's,
rebuilt with the file capability removed, so it starts under `standard` ([lemonfiber-caddy](lemonfiber-caddy.md)), and
the guarded door's is a Rust service of its own (ADR-0056); each is built in a
repository of its own and pinned in its plugin's (`OPS-R93`).

## How its upstream pins move

A plugin whose manifest runs an image built in neither organisation (`REPO-R112`) calls `spec`'s
reusable `upstream-pins` workflow on a weekly schedule (`REPO-R98`).
lemonfiber's own images move when their repository publishes one (`OPS-R90`).

| Step | What happens |
|---|---|
| Which tag | The newest the registry publishes in the pinned tag's spelling and major, so `v3.41.3` follows `v3.40.0`, a fixed build such as `4.0.21.3020-ls327` follows `4.0.20.3014-ls326`, and a major is never crossed (`E1-R10`) |
| Which digest | The tag's multi-architecture index, publishing `linux/amd64` and `linux/arm64` (`E1-R1`). The tags are read newest first, and a newer one whose index lacks either is passed over and named as a warning. A digest that moved under the same tag is a rebuild, and is taken |
| Which release | An upstream may spell a pre-release exactly as it spells a release, as Emby does. The call then sets `releases` to the repository on GitHub whose releases decide, `MediaBrowser/Emby.Releases` for Emby: a tag is taken only where that repository lists it as a release that is neither a draft nor a pre-release, so a pin already on a pre-release stays until a newer full release is out, though the upstream may have removed that pre-release from its list. A newer tag that is none is named as a warning. Where the releases cannot be read, or hold not one tag of the pinned tag's spelling and major, nothing is taken and the run fails naming the image |
| What is written | Each service running the image gets the new `digest` and `tag`, through the rewrite `manifest-pin` uses for lemonfiber's own images. Where the release the tag names moves, its dotted numbers without the tag's prefix and suffix, so `v3.8.0` names `3.8.0`, a proof asking a service that runs the image expects the new release wherever it expected the old one, written whole, in its `stdout_starts_with`, its `body_starts_with` or a string value of its `json`, so it goes on proving exactly the release pinned: `Configarr Version: v1.39.2` becomes `Configarr Version: v1.40.0` as `1.39.2` becomes `1.40.0`. Nothing else in `plugin.toml` changes: a comment, a `why`, a `json` member's name, a longer number such as `11.39.2` and another service's proof keep the old release |
| Its recordings | Taken again by `lemonfiber plugin record` at the lemonfiber `targets.toml` names, and `proofs.json` written from them (`ARCH-R285`) |
| Who writes it | The image runs and lemonfiber is built in a job holding no secret; the job holding the release App's token works the move out again from the registry and main's manifest, and commits only plain files: the manifest with exactly that move, byte for byte, `proofs.json`, and recordings the manifest names taken from that pin |
| Its pull request | One rolling branch per image, `upstream-pin/<the first service running it>`, opened or edited through `rolling-pull-request` (`OPS-R87`) |
| When it merges | Armed where no recording still names the image it replaces and no proof's expectation was left naming the old release, and merged once the required checks pass on its commit; otherwise disarmed, naming each recording and proof left behind. An expectation is left as written where it names the old release only through an escape, such as `\u0031.39.2`, or at a place whose replacement would change more than it: the release cannot be replaced there with certainty. A proof that fails at the new release fails the plugin check, which names it |
| While a train waits | Disarmed, and armed by the first run after, while the repository carries the tag of the version its manifest declares, no pull request from the train's pin branches (`release/adapter-pin`, `release/image-pin`) has merged since that tag's commit, and `lemonfiber` carries no tag of that version. The image the tag published lists the upstream release its manifest pinned at the tag, and the bundle takes the plugin at the merge of the train's own pin, so an upstream pin merged first leaves the bundle a manifest that image does not match; a published tag never moves (`OPS-R90`), so no later build can repair it. `execute-version` disarms every upstream pin in each repository its first run tags |

An image the repository builds on an upstream's (`REPO-R113`) is moved by the same call
(`REPO-R114`), in two steps. `upstream-pins` moves its base, the `Dockerfile`'s
`ARG VERSION` and the digest its last `FROM` pins and nothing else, by the rules above, on
a rolling branch of its own, `upstream-base/<service>`, worked out from `main`'s
`Dockerfile` and the registry in the one job holding the release App's token, which runs
nothing of the repository's. That pull request builds the image with the repository's
patches and records nothing. Once it merges, `nested-image` publishes the image and
moves every service of the manifest running it to the tag and digest published through
`manifest-pin`, and the `built_on.release` of each built on the upstream image to the
release the `Dockerfile` names, with every recording taken again, on
`release/nested-pin/<service>`. A
service first runs the image by a reviewed change of its own; after that it follows
the upstream unattended.

One mover holds each upstream's pin: the plugin's own call of `upstream-pins`.

Recording again is part of moving a pin, because a recording naming any digest but the
manifest's pin is refused (`ARCH-R121`, `ARCH-R217`). Moving the pin and listing the
stale recordings would leave every bump red until somebody recorded by hand, and the
bot's next rebuild of the branch would discard what they pushed. Dependabot's docker
manager edits no `plugin.toml`, records nothing and rebuilds its own branches. A recorder
in `spec`, or in the plugin template's reader, would hold a first-run recipe for every
part, written a second time beside the adapters that already perform each first run, so
the recordings are taken by `lemonfiber plugin record`
([what a recording is](../20-architecture/contracts/plugin-manifest-proof.md#what-a-recording-is)).

## Releasing

Only a repository that builds an image is a stream the train cuts: every version that
cuts the core cuts it and tags it before the core, and no pre-release tags it
(`OPS-R86`). So are `lemonfiber-decline` and `lemonfiber-request-gate`. One whose image is the
upstream's is never tagged. The bundle pins it by revision and the digest of its tree,
and the pin moves by a reviewed pull request on the catalogue
([lemonfiber-plugins](lemonfiber-plugins.md)).

## Requirements

| ID | Requirement |
|----|-------------|
| **REPO-R93** | A first-party plugin's CI MUST run each image its manifest runs under the posture the manifest declares, `standard` unless it declares `confined` ([ARCH-R234](../20-architecture/contracts/plugin-manifest.md)), and MUST refuse a change under which one fails to start, to pass its health check or to answer its probes. It MUST run them where a change moves a service's image, digest, posture, environment or user, decided by a job-level `if:` on what change detection found, never by a workflow's `paths:` filter. |
| **REPO-R94** | Every bundled part MUST have a repository of its own in the `lemonfiber-plugins` organisation named `<id>`, `<id>` being both its plugin id and the id of the stack service it takes the place of, listed in `30-repos/repos.toml` with `org = "lemonfiber-plugins"`, `plugin = "<id>"` and `image` saying whether it builds an image ([ADR-0067](../00-overview/decisions/0067-first-party-plugins-live-in-an-organisation-of-their-own.md)); decline and the request gate MUST instead declare their service in a `plugin.toml` in `lemonfiber-decline` and `lemonfiber-request-gate`. |
| **REPO-R95** | A first-party plugin's repository MUST hold `plugin.toml` at its root, its starting files under `config/<id>/`, the recordings its claims and proofs name under `recordings/<id>/`, `conformance/` where it speaks a contract, and `targets.toml`. |
| **REPO-R96** | A first-party plugin's CI MUST validate its manifest against the schema the core it targets publishes, judge its claims and proofs against its recordings, resolve every image digest on both platforms, and run each image under the posture its manifest declares, recording each run proof again and refusing a recording the run does not reproduce. |
| **REPO-R97** | A first-party plugin's repository that builds an image MUST be a stream the train tags; one that builds none MUST NOT be tagged, and the bundle MUST pin it by revision and tree digest alone. |
| **REPO-R98** | A first-party plugin's repository whose manifest runs an image not under `ghcr.io/lemonfiber/` or `ghcr.io/lemonfiber-plugins/` MUST call `spec`'s `upstream-pins` workflow on a weekly schedule, and that workflow MUST move each such image's pin to the newest tag its registry publishes in the pinned tag's spelling and major whose index publishes `linux/amd64` and `linux/arm64`, resolved to the digest of that multi-architecture index (`E1-R1`), naming each newer tag it passes over, and to a digest that moved under the same tag, and MUST NOT cross a major (`E1-R10`); where the call names the repository on GitHub whose releases decide, which a repository whose upstream spells a pre-release as it spells a release MUST do, that workflow MUST take only a tag that repository lists a release of that is neither a draft nor a pre-release, a digest that moved under the pinned tag included, naming each newer tag it passes over for it, and MUST take nothing, and MUST fail naming the image, where the releases cannot be read whole or hold not one tag of the pinned tag's spelling and major; each image MUST move on a rolling branch of its own with every recording taken again by `lemonfiber plugin record` at the lemonfiber its `targets.toml` names and `proofs.json` written from them, opened or edited through `rolling-pull-request` (`OPS-R85`, `OPS-R87`); the image MUST run and lemonfiber MUST be built in a job holding no secret, and the job holding the release App's token MUST run nothing that job wrote, MUST work the move out again from the manifest on `main` and the registry, and MUST commit only plain files, read through no link: that manifest with exactly that move, `proofs.json`, and recordings the manifest names taken from exactly that pin; that move MUST also replace the release the old tag names, its dotted numbers without the prefix and suffix the tag is spelled with, by the release the new tag names at every place it is written whole in the `stdout_starts_with`, the `body_starts_with` or a string value of the `json` of the expectation of a proof asking a service that runs the image, moving such a value only where every place it names that release is written in the manifest so that replacing it changes that value and nothing else, and MUST change nothing else in the manifest; the pull request MUST be armed to merge only where no recording still names the image it replaces and no such value was left naming the old release, decided by that job alone, and disarmed, naming each, where one does.; while the repository carries the tag `v<version>` of the version its manifest declares, no pull request from the release train's pin branches has merged since that tag's commit and `lemonfiber` carries no tag of that version, the pull request MUST NOT be armed and MUST be disarmed, and `execute-version` MUST disarm every open upstream pin pull request in each repository its first run tags, since the image that tag published lists the upstream release pinned at the tag and a published tag never moves (`OPS-R90`). |
| **REPO-R113** | A first-party plugin's repository MAY further publish, for a service of its plugin whose upstream publishes an image, one image built on that upstream image with the repository's own patches, named after the service under the repository's, `ghcr.io/lemonfiber-plugins/<id>/<service>`, the service `<id>` included where the repository builds an adapter, since `<id>-adapter` then runs the repository's own image. It MUST be built from `images/<service>/Dockerfile`, whose one `ARG VERSION` names the upstream release and whose last `FROM` names that upstream image at that release, pinned by its digest, and that build MUST fail wherever a line a patch replaces is not found exactly once. Until the manifest names it, the service MAY run the upstream image it is built on; a repository MUST NOT build an image so on one lemonfiber builds. |
| **REPO-R114** | A first-party plugin's repository that builds an image on an upstream's (`REPO-R113`) MUST call `spec`'s `upstream-pins` workflow on a weekly schedule, and that workflow MUST move that image's base, the `Dockerfile`'s one `ARG VERSION` and the digest its last `FROM` pins and nothing else, to the tag and digest `REPO-R98` would move a pin of that upstream image to, by its rules, on a rolling branch of its own, `upstream-base/<service>`, opened or edited through `rolling-pull-request` and armed to merge, worked out from the `Dockerfile` on `main` and the registry in the one job holding the release App's token, which MUST run nothing of the repository's; a `Dockerfile` under `images/` that cannot be read as one MUST fail the run. `nested-image` MUST, once it has published an image from a commit on `main`, move every service of `plugin.toml` running that image to the `<release>-<commit>` tag and digest it published through `manifest-pin`, and the `built_on.release` of each one whose `built_on.image` is the upstream image the `Dockerfile` patches to that `<release>`, with every recording taken again, on one rolling branch for each image, `release/nested-pin/<service>`, and MUST build each image a pull request changes, publishing nothing and holding no token. |
| **REPO-R112** | A first-party plugin's repository MUST publish at most one image named after the repository, `ghcr.io/lemonfiber-plugins/<id>`, run by its service `<id>-adapter` where it builds an adapter and by its service `<id>` otherwise, and MAY further publish, for each other service of its plugin whose upstream publishes no image, one image built from that upstream's source and named after the service under the repository's, `ghcr.io/lemonfiber-plugins/<id>/<service>`. Every reader that names the repository an image is built in MUST read `ghcr.io/lemonfiber/lemonfiber` as built in `lemonfiber/lemonfiber`, `ghcr.io/lemonfiber/<id>` as built in `lemonfiber/lemonfiber-<id>`, `ghcr.io/lemonfiber-plugins/<id>` and `ghcr.io/lemonfiber-plugins/<id>/<service>` as built in `lemonfiber-plugins/<id>`, and every other image as an upstream's ([ADR-0067](../00-overview/decisions/0067-first-party-plugins-live-in-an-organisation-of-their-own.md)). |
| **REPO-R119** | A first-party plugin's repository that builds an adapter MUST check its crate by calling `spec`'s `adapter-rust` workflow and its image by calling `spec`'s `adapter-image` workflow, MUST hold no copy of either, and MUST leave taking its recordings again to `first-party-plugin`'s `live` job; a kit adapters take MUST check its crate by calling `adapter-rust`. |
| **REPO-R120** | A first-party plugin's CI MUST start each service of its manifest that speaks a contract as lemonfiber runs an adapter, from the image built from the commit where the service runs the image its repository builds (`REPO-R112`) and from the image and digest its manifest pins otherwise, MUST ask its `about` under a key made for the run, and MUST refuse a change under which the contracts that `about` names are not, as a set, the ones the service's `speaks` names, minor included ([ARCH-R508](../20-architecture/contracts/capability-contracts.md)), naming both; under which a service's `about` cannot be asked, naming why; or under which the repository builds an adapter, a `Dockerfile` beside a `Cargo.toml`, that no service speaking a contract runs, unless the change is the one that adds the adapter, whose base commit builds none. That base MUST be read from git alone: the first parent of the merge a pull request's run checks out, and otherwise the commit the branch or the merge group held before; where it cannot be read the change MUST be refused, saying why. The revision that adds the adapter MUST say it ships nothing, and a train tag of a revision whose manifest names no service speaking a contract MUST publish no adapter. It MUST ask before it takes any recording again; a workflow that takes the recordings again only to propose them need not, since the pull request proposing them is asked before it merges. |
| **REPO-R122** | A first-party plugin's CI MUST refuse a change under which a service of its manifest publishes a port, by `port` or `publish`, that the manifest did not publish at the commit the change is made on and that a service of another first-party plugin publishes in the manifest that plugin's repository holds on its `main`, naming both services and the port, unless one of the two `replaces` the other; where that commit cannot be read it MUST hold every port. It MUST read every repository of `lemonfiber-plugins`, and every other repository that holds a first-party plugin's manifest, from `30-repos/repos.toml`, whether or not the bundle pins it, and where one that holds a manifest cannot be read it MUST fail, saying so, rather than pass. |

**Affected repos** (`GOV-R7`): every `lemonfiber-plugins/<id>` repository listed above, `lemonfiber-decline` and `lemonfiber-request-gate`.

## Related

- [ADR-0041](../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md) — every part is a plugin, and the core speaks contracts
- [bundle.md](../20-architecture/contracts/bundle.md) — how the bundle pins each of these
- [adapter-kit-servarr](adapter-kit-servarr.md) — the client the Servarr adapters share
- [adapter-kit-jellyfin](adapter-kit-jellyfin.md) — what the Jellyfin and Emby adapters share
- [lemonfiber-plugins](lemonfiber-plugins.md) — where the bundle lives, and the CI that holds each copy to its origin
- [releasing](../70-operations/releasing.md) — `OPS-R86`, `OPS-R90`, `OPS-R91`
- [plugin-manifest-proof](../20-architecture/contracts/plugin-manifest-proof.md#what-a-recording-is) — how `lemonfiber plugin record` takes every recording again when a pin moves
