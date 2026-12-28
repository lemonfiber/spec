# Per-repo specifications

**Status:** Accepted

The diagram, the repository table and the sentence counting it are generated
from [`repos.toml`](repos.toml) by
[`scripts/gen_repos.py`](../scripts/gen_repos.py) — edit the registry, not the
page. `just repos` rewrites them and `just generated` refuses a hand edit. The
prose around them is written by hand.

Where [20-architecture](../20-architecture/) describes the system, this section
describes each repository — its structure, its rules, and what is specific to
working inside it.

---

## The repos

```mermaid
flowchart TD
    spec["spec<br/>canonical"]
    gh[".github<br/>community health files"]

    subgraph impl[Implementation]
        lemonfiber["lemonfiber<br/>Rust binary"]
        web["lemonfiber-web<br/>the web surface"]
        companion["lemonfiber-native<br/>the phone surface"]
        sdk["sdk-ts<br/>the TypeScript client"]
        sdkphp["sdk-php<br/>the PHP client"]
        sdkpy["sdk-python<br/>the Python client"]
        sdkrs["sdk-rust<br/>the Rust client"]
        homeassistant["integration-home-assistant<br/>lemonfiber in Home Assistant"]
        mcp["integration-mcp<br/>lemonfiber for AI assistants"]
        decline["lemonfiber-decline<br/>the decline service"]
        gate["lemonfiber-request-gate<br/>the request gate"]
        caddyimage["lemonfiber-caddy<br/>the proxy's image"]
        doorimage["lemonfiber-door<br/>the guarded door"]
        dashyimage["lemonfiber-dashy<br/>the offered dashboard's image"]
        medusaimage["lemonfiber-medusa<br/>the offered television curator's image"]
        grafanaimage["lemonfiber-grafana<br/>the metrics renderer's image"]
        ombiimage["lemonfiber-ombi<br/>the request service's image standing in for Seerr"]
        wireguardimage["lemonfiber-wireguard<br/>the egress guard's image standing in for Gluetun"]
        byparrimage["lemonfiber-byparr<br/>the offered challenge solver's image"]
        fenceimage["lemonfiber-fence<br/>the fence"]
        egressimage["lemonfiber-egress<br/>the egress"]
        plugins["lemonfiber-plugins<br/>the reviewed catalogue"]
        servarrkit["adapter-kit-servarr<br/>what the Servarr adapters share"]
        musickit["adapter-kit-music<br/>what the music curators' adapters share"]
        jellyfinkit["adapter-kit-jellyfin<br/>what the Jellyfin and Emby adapters share"]
        tap["homebrew-tap<br/>generated formula"]
        docs["website-docs.lemonfiber.app<br/>the documentation text"]
        lfdev["tool-lfdev<br/>the developer command line"]
        brand["brand<br/>design tokens"]
        parts["lemonfiber-plugins/*<br/>forty-four first-party plugins"]
    end

    web -->|submodule, pinned| lemonfiber
    sdk -->|pinned| web
    lemonfiber -->|contract artefact| sdk
    lemonfiber -->|contract artefact| sdkphp
    companion -->|pinned; every call goes through it| sdkphp
    lemonfiber -->|contract artefact| sdkpy
    lemonfiber -->|contract artefact| sdkrs
    lemonfiber -->|pinned by commit; the substitute proof drives a stack through it| sdkrs
    homeassistant -->|vendored at a pinned commit| sdkpy
    mcp -->|vendored at a pinned commit| sdkpy
    caddyimage -->|image pinned by the caddy plugin| parts
    doorimage -->|image pinned by the door plugin| parts
    dashyimage -->|image pinned by the dashy plugin| parts
    medusaimage -->|image pinned by the medusa plugin| parts
    grafanaimage -->|image pinned by the grafana plugin| parts
    ombiimage -->|image pinned by the ombi plugin| parts
    wireguardimage -->|image pinned by the wireguard plugin| parts
    byparrimage -->|image pinned by the byparr plugin| parts
    plugins -->|submodule, pinned; the bundle embedded| lemonfiber
    plugins -->|bundle pins a revision and its tree| parts
    lemonfiber -->|release CI generates| tap
    spec -->|board snapshot| lfdev
    servarrkit -->|taken by commit by the Servarr adapters| parts
    musickit -->|taken by commit by the music curators' adapters| parts
    jellyfinkit -->|taken by commit by the Jellyfin and Emby adapters| parts
    gh -.->|inherited by| impl
    spec -.->|governs all| impl
```

| Repo | Spec | Language | What's specific about it |
|------|------|----------|--------------------------|
| `spec` | [../README.md](../README.md) | Markdown | This repository — canonical, and cited by every change to the rest |
| `lemonfiber` | [lemonfiber.md](lemonfiber.md) · [lemonfiber-tui.md](lemonfiber-tui.md) · [lemonfiber-reference.md](lemonfiber-reference.md) | Rust | Three surfaces, one core; the submodule; the build |
| `lemonfiber-web` | [lemonfiber-web.md](lemonfiber-web.md) | TypeScript | Two surfaces, one component library; draws the API, implements nothing |
| `lemonfiber-native` | [lemonfiber-native.md](lemonfiber-native.md) | PHP | The fourth surface, and the first that does not run on the machine it operates |
| `sdk-ts` | [sdk-ts.md](sdk-ts.md) | TypeScript | Owns the stream's hard parts so no consumer reimplements them |
| `sdk-php` | [sdk-php.md](sdk-php.md) | PHP | The same contract, implemented as a peer rather than translated |
| `sdk-python` | [sdk-python.md](sdk-python.md) | Python | An asynchronous and a synchronous client over one generated contract |
| `sdk-rust` | [sdk-rust.md](sdk-rust.md) | Rust | An asynchronous client over one generated contract, behind a transport the caller may replace |
| `integration-home-assistant` | [integration-home-assistant.md](integration-home-assistant.md) | Python | The first program to hold an integration key rather than a person's credential |
| `integration-mcp` | [integration-mcp.md](integration-mcp.md) | Python | Every tool generated from the contract, so an assistant can do nothing the web API does not offer |
| `lemonfiber-decline` | [lemonfiber-decline.md](lemonfiber-decline.md) | Rust | An image the stack runs, declared in a plugin.toml of its own; holds one Jellyfin key and answers the household |
| `lemonfiber-request-gate` | [lemonfiber-request-gate.md](lemonfiber-request-gate.md) | Rust | An image the stack runs, declared in a plugin.toml of its own; holds the \*arr keys and publishes only its contract port, on loopback |
| `lemonfiber-caddy` | [lemonfiber-caddy.md](lemonfiber-caddy.md) | Dockerfile | Caddy rebuilt without its file capability, listening on 8080 and 8443; the caddy plugin runs it as its upstream and pins it |
| `lemonfiber-door` | [lemonfiber-door.md](lemonfiber-door.md) | Rust | The guard on every byte the media server serves, speaking stream.guard itself; the door plugin runs its image and pins it |
| `lemonfiber-dashy` | [lemonfiber-dashy.md](lemonfiber-dashy.md) | Dockerfile | Dashy with its outbound endpoints held to the addresses its page names and its ping removed; the dashy plugin runs it as its upstream and pins it |
| `lemonfiber-medusa` | [lemonfiber-medusa.md](lemonfiber-medusa.md) | Dockerfile | Medusa fetching the NZB of what it grabs itself and handing its download client the file; the medusa plugin runs it as its upstream and pins it |
| `lemonfiber-grafana` | [lemonfiber-grafana.md](lemonfiber-grafana.md) | Dockerfile | Grafana with its reporting, update checks, news feed, plugin preinstall and avatars turned off, so it sends nothing off the machine; the grafana plugin runs it as its upstream and pins it |
| `lemonfiber-ombi` | [lemonfiber-ombi.md](lemonfiber-ombi.md) | Dockerfile | Ombi reaching The Movie Database over https, the one assembly that asks it rebuilt from the release's commit; the ombi plugin runs it as its upstream and pins it |
| `lemonfiber-wireguard` | [lemonfiber-wireguard.md](lemonfiber-wireguard.md) | Dockerfile | linuxserver.io's WireGuard image writing its tunnel's configuration and a kill switch as it starts and reporting healthy once both are in place; the wireguard plugin runs it as its upstream and pins it |
| `lemonfiber-byparr` | [lemonfiber-byparr.md](lemonfiber-byparr.md) | Dockerfile | Byparr with its browser's launch counter off, asking for nothing outside as it starts; the byparr plugin runs it as its upstream and pins it |
| `lemonfiber-fence` | [lemonfiber-fence.md](lemonfiber-fence.md) | Dockerfile | The fence a fenced service runs behind, refusing every private address it opens; the bundle pins its image |
| `lemonfiber-egress` | [lemonfiber-egress.md](lemonfiber-egress.md) | Rust | The one way out of a service with no route off the host, tunnelling to the hosts its manifest names alone; the bundle pins its image |
| `lemonfiber-plugins` | [lemonfiber-plugins.md](lemonfiber-plugins.md) | TOML | Reviewed and signed, and never a runtime dependency |
| `lemonfiber-plugins/jellyfin` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's media server: an adapter image in front of Jellyfin, so the train tags it |
| `lemonfiber-plugins/prowlarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the indexer manager, Prowlarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/flaresolverr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the solver that gets past an indexer's bot protection, FlareSolverr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/nzbhydra2` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the Usenet indexer search, NZBHydra2: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/sabnzbd` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the Usenet download client, SABnzbd: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/gluetun` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the egress guard, Gluetun, and the one part taking the egress-guard shape: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/qbittorrent` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the torrent client, qBittorrent, run inside the egress guard's network: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/sonarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the television curator, Sonarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/radarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the film curator, Radarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/lidarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the music curator, Lidarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/bindery` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the book curator, Bindery: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/bazarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the subtitle fetcher, Bazarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/recyclarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for quality sync, Recyclarr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/unpackerr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for archive extraction, Unpackerr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/seerr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the request service, Seerr: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/calibre-web-automated` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the book library, Calibre-Web Automated: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/audiobookshelf` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the audiobook server, Audiobookshelf: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/navidrome` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the music server, Navidrome: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/homepage` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the dashboard, Homepage: an adapter image in front of the upstream's, which is pinned by revision, so the train tags it |
| `lemonfiber-plugins/door` | [first-party-plugins.md](first-party-plugins.md) | TOML | The bundle's part for the guarded door: the manifest running lemonfiber-door's image, which it pins; builds no image, so the bundle pins its revision |
| `lemonfiber-plugins/caddy` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the proxy: the adapter speaking proxy.front beside lemonfiber-caddy's image, which it pins; builds the adapter's image, so the train tags it |
| `lemonfiber-plugins/emby` | [first-party-plugins.md](first-party-plugins.md) | Rust | Emby as the media server and identity source, which the bundle offers and does not ship: an adapter image in front of the upstream's, so the train tags it |
| `lemonfiber-plugins/medusa` | [first-party-plugins.md](first-party-plugins.md) | Rust | Medusa as the television curator, which the bundle offers and does not ship: the adapter speaking library.curate and indexer.pull beside lemonfiber-medusa's image, which it pins; builds the adapter's image, so the train tags it |
| `lemonfiber-plugins/plex` | [first-party-plugins.md](first-party-plugins.md) | Rust | Plex as the media server, which the bundle neither ships nor offers: an adapter image in front of the upstream's, so the train tags it |
| `lemonfiber-plugins/transmission` | [first-party-plugins.md](first-party-plugins.md) | Rust | Transmission as the torrent client, which the bundle offers and does not ship: an adapter image in front of the upstream's, so the train tags it |
| `lemonfiber-plugins/nzbget` | [first-party-plugins.md](first-party-plugins.md) | Rust | NZBGet as the Usenet download client, which the bundle offers and does not ship: an adapter image in front of the upstream's, so the train tags it |
| `lemonfiber-plugins/byparr` | [first-party-plugins.md](first-party-plugins.md) | Rust | Byparr as the solver for an indexer's bot protection, which the bundle offers and does not ship: the adapter speaking indexer.proxy beside lemonfiber-byparr's image, which it pins; builds the adapter's image, so the train tags it |
| `lemonfiber-plugins/ntfy` | [first-party-plugins.md](first-party-plugins.md) | TOML | The stack's own push server, ntfy, which the bundle offers and does not ship; its image is the upstream's, pinned by revision |
| `lemonfiber-plugins/dashy` | [first-party-plugins.md](first-party-plugins.md) | Rust | Dashy as the dashboard, which the bundle offers and does not ship: the adapter speaking dashboard.show beside lemonfiber-dashy's image, which it pins; builds the adapter's image, so the train tags it |
| `lemonfiber-plugins/traefik` | [first-party-plugins.md](first-party-plugins.md) | Rust | Traefik as the proxy, which the bundle offers and does not ship: the adapter speaking proxy.front beside the upstream's image, which it pins; builds the adapter's image, so the train tags it |
| `lemonfiber-plugins/configarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | Configarr as quality sync, which the bundle offers and does not ship: an adapter image in front of the upstream's, which runs on a schedule and is pinned by revision, so the train tags it |
| `lemonfiber-plugins/uptime-kuma` | [first-party-plugins.md](first-party-plugins.md) | Rust | Uptime Kuma as the outside watcher, which the bundle offers and does not ship: an adapter image in front of the upstream's, so the train tags it |
| `lemonfiber-plugins/gatus` | [first-party-plugins.md](first-party-plugins.md) | Rust | Gatus as the outside watcher, which the bundle offers and does not ship, standing in for Uptime Kuma: the adapter speaking status.watch beside the upstream's image, provisioning its monitors through the configuration file it reloads, so the train tags it |
| `lemonfiber-plugins/ombi` | [first-party-plugins.md](first-party-plugins.md) | Rust | Ombi as the request service, which the bundle neither ships nor offers, standing in for Seerr: the adapter speaking request.intake beside lemonfiber-ombi's image, which it pins, through the API Ombi answers to the key lemonfiber minted, so the train tags it |
| `lemonfiber-plugins/jackett` | [first-party-plugins.md](first-party-plugins.md) | Rust | Jackett as an indexer source, which the bundle neither ships nor offers, standing in for Trackarr: the adapter speaking indexer.source beside the upstream's image, handing on the Torznab API of every indexer Jackett holds, so the train tags it |
| `lemonfiber-plugins/trackarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | The bundle's part for the indexer source, Trackarr, a private BitTorrent tracker: the adapter speaking indexer.source beside the upstream's images, which this repository builds, handing on the Torznab API Trackarr serves, so the train tags it |
| `lemonfiber-plugins/lazylibrarian` | [first-party-plugins.md](first-party-plugins.md) | Rust | LazyLibrarian as the book curator, which the bundle neither ships nor offers, standing in for Bindery: the adapter speaking library.curate and books.curate beside the upstream's image, through the API LazyLibrarian answers to the key lemonfiber minted, so the train tags it |
| `lemonfiber-plugins/droppedneedle` | [first-party-plugins.md](first-party-plugins.md) | Rust | DroppedNeedle as the music curator, which the bundle neither ships nor offers, standing in for Lidarr: the adapter speaking library.curate and music.curate beside the upstream's image, through the API key the adapter mints for itself on the first run it makes, so the train tags it |
| `lemonfiber-plugins/sublarr` | [first-party-plugins.md](first-party-plugins.md) | Rust | Sublarr as the subtitle finder, which the bundle neither ships nor offers, standing in for Bazarr: the adapter speaking subtitles.fetch beside the upstream's image, through the API Sublarr answers to the key lemonfiber minted, with translation never switched on, so the train tags it |
| `lemonfiber-plugins/wireguard` | [first-party-plugins.md](first-party-plugins.md) | Rust | WireGuard as the egress guard, which the bundle neither ships nor offers, standing in for Gluetun: the adapter speaking network.egress-guard inside the namespace of lemonfiber-wireguard's image, which it pins and which holds the tunnel and its kill switch, so the train tags it |
| `lemonfiber-plugins/cross-seed` | [first-party-plugins.md](first-party-plugins.md) | Rust | cross-seed as the cross-seeding tool, which the bundle offers and does not ship: the adapter speaking torrent.crossseed beside the upstream's image and a rehearsal instance for a dry run, so the train tags it |
| `lemonfiber-plugins/autobrr` | [first-party-plugins.md](first-party-plugins.md) | Rust | autobrr as the announce watcher, which the bundle offers and does not ship: the adapter speaking release.announce beside the upstream's image and a decider for a replay, so the train tags it |
| `lemonfiber-plugins/grafana` | [first-party-plugins.md](first-party-plugins.md) | Rust | Grafana as the metrics renderer, which the bundle offers and does not ship: the adapter speaking metrics.render beside lemonfiber-grafana's image, which it pins, held inside the stack and provisioned read-only from the dashboards the core generates, so the train tags it |
| `lemonfiber-plugins/perses` | [first-party-plugins.md](first-party-plugins.md) | Rust | Perses as the metrics renderer in Grafana's stead, the substitute that proves metrics.render, which the bundle neither ships nor offers: the adapter speaking metrics.render beside the upstream's image, held inside the stack, provisioned from the dashboards the core generates and saving nothing, so the train tags it |
| `adapter-kit-servarr` | [adapter-kit-servarr.md](adapter-kit-servarr.md) | Rust | One copy of the Servarr client, taken by each Servarr adapter at a commit |
| `adapter-kit-music` | [adapter-kit-music.md](adapter-kit-music.md) | Rust | One copy of music.curate as a music curator answers it, taken by each music curator's adapter at a commit |
| `adapter-kit-jellyfin` | [adapter-kit-jellyfin.md](adapter-kit-jellyfin.md) | Rust | One copy of the Jellyfin-family client and the contracts as Jellyfin and Emby answer them alike, taken by each of their adapters at a commit |
| `homebrew-tap` | [homebrew-tap.md](homebrew-tap.md) | Ruby | Generated; exists so `brew` works |
| `website-docs.lemonfiber.app` | [website-docs.md](website-docs.md) | Markdown | The documentation's own pages, rendered at lemonfiber.app/docs; nothing here builds a site |
| `tool-lfdev` | [tool-lfdev.md](tool-lfdev.md) | Python | Every write is a pull request under the person's own credentials |
| `brand` | [brand.md](brand.md) | CSS/SVG | Tokens are generated; the marks are not open |
| `.github` | this page | Markdown | Org-wide community health files; no spec of its own |

Those seventy-five are the repositories this specification governs, which is not the
same as every repository in the organisation and is no longer close to it. A
plugin is a repository too, and where one comes from is the reviewed catalogue's
to answer ([F5](../10-functional/features/f-extensibility/f5-plugin-catalogue.md))
rather than this register's — so the org has repositories this file does not list,
on purpose, and the sentence says so rather than making a claim nothing checks. A
first-party plugin is listed, because the bundle the core embeds pins it
([first-party plugins](first-party-plugins.md)), and the release train cuts it with
the core where it builds an image ([OPS-R86](../70-operations/releasing.md)).

`.github` carries the community health files GitHub serves for a repo that does
not define its own — the code of conduct, the security policy, the issue templates
and the org profile — so a sibling repo inherits them rather than copying them
([tooling](../40-quality/tooling.md)).

## Why each artefact has a repository of its own

An artefact with its own change rate, review style and release clock earns a repository
of its own, and the project is not a monorepo. The specification changes when a
decision is made and is reviewed as prose. The core changes with feature work and is
reviewed as Rust, with tests and a CI matrix. The catalogue changes when somebody
contributes a plugin and is reviewed as a stranger's data. Each repository above is
there because it passes that test.

`homebrew-tap` is the floor: `brew tap lemonfiber/tap` resolves only to a repository
named `homebrew-tap`, so the organisation is more than one repository whatever else is
decided ([homebrew-tap](homebrew-tap.md)).

What the split gives:

- each repository's CI is proportionate to its risk, where one repository would make
  every change pay for the most expensive pipeline and ship on one clock;
- an issue lands in the repository it is about, without triage;
- the specification is citable and versioned apart from any implementation.

What it costs, accepted:

- **Version skew.** A change spanning two repositories takes two pull requests, and a
  user could pair incompatible versions. The core embeds the stack it ships at build
  time and the build refuses a pairing it cannot read, so the common case is a compile
  error rather than a runtime one ([the submodule](lemonfiber.md#the-submodule),
  [versioning](../20-architecture/contracts/versioning.md#where-skew-is-caught)).
- Cross-repository changes need coordination.
- Each repository carries its own CI configuration, licence files and issue templates,
  to keep aligned.

This is decided again if cross-repository coordination visibly slows development.

## An image lemonfiber builds has a repository of its own

Each image lemonfiber builds for the stack has a repository of its own, named
`lemonfiber-` followed by the id of the service it runs, and the image carries that id
as its name: `lemonfiber-decline` builds `ghcr.io/lemonfiber/decline`, and
`lemonfiber-request-gate` builds `ghcr.io/lemonfiber/request-gate`. One name, three
places: an operator who reads `decline` in `lemonfiber status`, in `docker ps` or in the
stack finds the repository by prefixing it, and the reverse holds for a contributor. A
later lemonfiber-built service follows the same rule, and its id is chosen with that in
mind. A first-party plugin's adapter image is built in the plugin's own repository
instead (`REPO-R94`), and so is the image of another of its services whose upstream
publishes none, named under the plugin's (`REPO-R112`), or one built on its upstream's
image with the plugin's own patches (`REPO-R113`).

`repos.toml` names the service in the repository's `service` field, which is how the
release train knows it (`OPS-R86`); a version manifest lists it in `repos` like any
other stream and marks it no further. A repository building an image that a first-party
plugin runs as its upstream is named for that plugin's id and carries `pinned_in`
instead (`OPS-R93`).

**What such a repository holds.** It builds exactly one image and publishes it by
digest, from commits on its `main` (`OPS-R90`, `OPS-R93`) and, where the train cuts it,
from the train's tags
([the train's two steps](../70-operations/releasing.md#the-trains-two-steps)).

- Where the service is lemonfiber's own code, **one Rust binary crate**, under the
  core's toolchain, lints, `cargo-deny` policy and coverage floor, through the same
  shared workflows, so the `Q-R` rows apply to it as they do to `lemonfiber`. It may
  depend on the core's library crates, such as `lemonfiber-error` and
  `lemonfiber-ports`, through a git dependency pinned to one core commit. The pin moves
  to the commit the train is releasing, so the image and the core it ships with agree
  on every type they share.
- **One Dockerfile.** For lemonfiber's own code, a multi-stage build ending on a
  distroless static base as a non-root user, with no shell and no package manager. An
  image lemonfiber builds may also be an upstream's, rebuilt, as the proxy's is from
  Caddy's with the file capability removed, under the upstream's licence.
- **Its recordings.** The upstream calls it makes are proved against every supported
  line by recordings, and CI runs them against the pinned upstream images
  ([ADR-0028](../00-overview/decisions/0028-a-supported-major-is-data-proved-by-its-own-recordings.md)).
- **What it needs from the stack, stated.** Its documentation names the networks,
  mounts, capabilities and limits its decision requires, and its Compose entry is the
  service its `plugin.toml` declares, which lemonfiber writes (`REPO-R94`).

**The core's crates are shared; nothing else is.** Two such repositories never depend on
each other, and there is no shared crate between them: a change made for the gate never
ships in the decline service's build. A third lemonfiber-built service reopens a library
of their own.

**Governed as every other repository.** Each is listed in `repos.toml` with a page here,
adopts the shared hooks through `shared/adoption.toml`, carries the
organisation's rulesets and required checks, and takes updates through Dependabot
([ADR-0016](../00-overview/decisions/0016-dependabot-over-renovate.md)) with every action
pinned to a SHA ([ADR-0009](../00-overview/decisions/0009-action-pinning.md)). Where the
train cuts it, its version is the train's, and the bundle records which version of each
it pins.

Why a repository per image:

- **Each image is a trust boundary of its own.** The decline service faces the household
  and holds one media-server key; the request gate publishes only its contract port, on
  loopback for lemonfiber, and holds the
  \*arr keys. A compromise of either is bounded by what that one holds, and keeping their
  source apart keeps that boundary where an auditor can see it: each credential's code
  lives in one repository, and a review, an audit or a CVE response reads exactly that.
- **They change for different reasons.** A request service's release that changes its
  \*arr calls changes the gate and nothing else; a media server line that changes how a
  policy is written changes the decline service; a vulnerability in one is patched,
  released and re-pinned without touching the other.
- **One repository building both** would couple them: a workspace-wide dependency bump
  rebuilds and re-releases both, and a review of the gate's call list sits beside the
  household-facing page.
- **Crates in `lemonfiber`** would put container publishing and more trust boundaries in
  the core's CI, and each service's review beside the core's.
- **A shared service kit from the start** serves two consumers with a few hundred lines
  of scaffolding, and becomes another repository and a coupling point before anything
  has shown what is genuinely shared.
- **Bare names** such as `request-gate` read, in the organisation's listing, as
  third-party projects beside `lemonfiber-plugins/*`, and drop the link to the service id; **longer
  names** break the one-name rule, or name a current upstream in something meant to
  outlive it.
- **A repository of their own for decline and the request gate as plugins**
  (`plugin-decline`, `plugin-request-gate`) would add two repositories and their CI for
  two images that already have repositories, release lanes and recordings, so each
  declares its service in a `plugin.toml` of its own (`REPO-R94`).

The cost: more repositories to govern, small scaffolding written more than once, and a
fix to one of these images reaching operators only with a version of the train. This is
decided again if the organisation adopts a registry other than GHCR, or if the signing
mechanism of [ADR-0023](../00-overview/decisions/0023-a-pin-is-a-digest.md) §6 changes
what a publish must attach.

## The `REPO-R` namespace

Per-repo requirements use `REPO-R##` — obligations specific to one repository's
structure or tooling, distinct from behaviour (`A2-R4`), architecture (`ARCH-R1`),
governance (`GOV-R2`) and quality (`Q-R1`).

## The relationships that matter

**`lemonfiber-plugins` → `lemonfiber` (submodule).** `lemonfiber` embeds a
pinned commit of the catalogue and builds the stack it ships from its default bundle
and the copy of each first-party plugin it pins
([bundle.toml](../20-architecture/contracts/bundle.md)). They version independently;
the pin says exactly which stack a given binary ships.

**`lemonfiber` → `homebrew-tap` (generation).** `lemonfiber`'s release CI regenerates the
formula once the Homebrew publish job is enabled at `0.24.0` (`L1-R3`). The tap is
downstream of every `lemonfiber` release and is otherwise inert.

**The repositories → lemonfiber.app (read on GitHub).** The site in
`nightworksio/lemonfiber-euclid`, a project outside this organisation, renders
lemonfiber.app from what these repositories publish. The documentation at `/docs`
is `website-docs.lemonfiber.app`'s text, with the pages `lemonfiber`, the SDKs,
the integrations, the catalogue `lemonfiber-plugins` and the template
`lemonfiber-plugins/template` write about themselves; the specification at `/docs/spec` is this repository; the contributor
pages are `.github`'s policies, `brand`'s and `lemonfiber`'s `.docs/`, and the
READMEs of `lemonfiber`, its two other surfaces, the three SDKs, `brand` and
`homebrew-tap`; and the roadmap is the board snapshot
([board snapshot](../70-operations/board-format.md)). Nothing is copied: a wrong
sentence is fixed in the repository that holds it.

**`spec` → `tool-lfdev` (the board snapshot).** `lfdev` answers from the same
snapshot the roadmap renders.

**Everything ← `spec` (governance).** No change to any of them lands without
citing this repository ([50-governance](../50-governance/)).

**`lemonfiber` → the SDKs (generation).** `lemonfiber` emits one contract artefact
from its own `serde` types; `sdk-ts` and `sdk-php` generate their types from it
and hand-write only behaviour ([ADR-0014](../00-overview/decisions/0014-one-generated-contract-for-every-sdk.md)).

## The one property to remember per repo

- **`lemonfiber`** — logic cannot render. The core crate has no UI dependency, so a
  surface can never grow behaviour of its own.
- **`lemonfiber-plugins`** — the stack is data. The bundle pins every part, and the
  project lemonfiber writes from it runs under plain `docker compose`, which is what
  makes adopting the tool reversible.
- **`homebrew-tap`** — nobody writes it by hand. It holds a placeholder until the
  publish job turns it into generated output, and exists only because Homebrew
  requires a repo of that name.
- **`website-docs.lemonfiber.app`** — text, not a site. It holds the
  documentation's own pages and nothing that builds or publishes them.

## Related

- [20-architecture](../20-architecture/) — the system across repos
- [40-quality](../40-quality/) — the standards all code is held to
- [50-governance](../50-governance/) — how change enters each repo
