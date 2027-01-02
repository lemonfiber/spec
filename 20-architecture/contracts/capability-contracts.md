# Contract: capability contracts

**Status:** Accepted

What the core asks of whatever fills a capability, and how an adapter answers.

**Satisfies:** [F14-R1](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R3](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R4](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R5](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R6](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R8](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R10](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R11](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md),
[F14-R13](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)

---

## Why this file exists

[ADR-0041](../../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md)
moves every service's behaviour out of lemonfiber's process. What the core used to call
in-process, on a port with one implementation, it now asks over HTTP of an adapter
container a plugin ships. The capability vocabulary
([capability-vocabulary.md](capability-vocabulary.md)) says what a service can do. This
says how it is asked to do it, so one adapter can stand in for another without the core
knowing either.

## The artefacts

The core generates one OpenAPI document per capability and major from the port types it
calls, the way it generates the web API's:

```text
contract/capabilities/<capability>/v<major>/openapi.json
contract/capabilities/<capability>/v<major>/operations/<operation>.json
contract/capabilities/<capability>/v<major>/conformance.json
contract/capabilities/<capability>/v<major>/holds.json
contract/capabilities/<capability>/v<major>/index.json
contract/capabilities/index.json
```

- The OpenAPI document is normative for every path, request and answer. Each operation
  is described in a document of its own under `operations/`, which states its size bound
  and its time bound.
- `conformance.json` lists the cases an adapter's recordings and its live pass must
  answer, and what each one asks.
- `holds.json` lists each kind of thing a filler of the contract holds, and whether the
  contract carries it from one filler to another ([below](#what-a-filler-holds)).
- A capability's `index.json` lists each of its documents with its digest.
- The top `index.json` lists every capability, the majors the core speaks, and the
  capability's own index with its digest.

Nothing here is written by hand. A difference between the types and the published
documents fails the build, as for the web API.

## Speaking a contract

A service says what it speaks, in its manifest:

```toml
[[service]]
id     = "plex-adapter"
speaks = ["media.serve@1", "identity.source@1"]
listens = 8080
```

`speaks` names a capability and a major the core speaks. A service that speaks a
contract also `provides` that capability, so it can be chosen to fill it as any other
service is. Its contract is what demonstrates it: the live pass at install and the
conformance suite's recordings stand where a `[[claim]]`'s probes stand for a service
that speaks none, and it binds no probes for that capability. Whichever
service settles as the filler, the core asks it over the contract it speaks and over
nothing else. A service that speaks none is run and watched, and nothing asks it
anything.

**An upstream asks; the adapter in front of it answers.** A plugin's `[[ask]]` names the
part that asks, which is the upstream a person thinks of as asking, not the adapter
that `fronts` it. The core pairs such an ask by the contracts that adapter speaks and
asks the adapter, and its report names the upstream (`ARCH-R335`).

## Paths, keys and answers

- **Paths.** Every operation is at
  `/lemonfiber/<capability>/v<major>/<operation>`, on the adapter's contract port: its
  `contract`, or the port it `listens` on where it declares none (`ARCH-R343`).
- **Where.** The core runs on the host, so it reaches an adapter on the host's loopback
  interface. lemonfiber publishes the adapter's contract port on `127.0.0.1` alone and
  names no host port, so the engine gives it a free one. The core asks the engine which
  port that is before it asks the adapter anything, and reaches the adapter nowhere else.
  Nothing off the machine can reach it, and the plugin's key guards it from everything
  on the machine.
- **Key.** Every request carries `Authorization: Bearer <key>`. The key is minted by the
  core for that plugin alone and written to the adapter's configuration directory as
  `lemonfiber.key` before it starts. An adapter refuses any request without it
  (`401`).
- **Who it runs as.** lemonfiber writes every service that speaks a contract to run as
  the operator's uid and gid, and writes `lemonfiber.key` readable by that uid alone, so
  an adapter reads its key and nothing else on the machine can (`F14-R27`).
- **The request key.** An adapter speaking `library.curate` for series or films is also
  asked by the request gate, under a second key the core mints for the gate on that
  adapter and writes beside the first as `request.key`, readable by the same uid alone.
  The adapter admits it on the request operations alone and answers it `disallowed` on
  every other operation (`ARCH-R386`).
- **The upstream's credential.** Where the upstream needs a credential lemonfiber keeps,
  lemonfiber writes it beside the key as `upstream.json`, a JSON object of named strings,
  each time it creates, rotates or moves that credential. The adapter's `upstream` names
  those fields and the secret each holds, which is one lemonfiber mints and seeds into
  the upstream before its first start (`ARCH-R315`, `ARCH-R317`). The adapter reads it on each
  use and never writes it (`F14-R28`).
- **Answers.** A success answers `200` with the operation's JSON body, or `204` where
  it has none. A refusal answers a problem document
  (`application/problem+json`) whose `type` is one of the contract's declared
  refusals, so the core maps it to its own code without reading prose.
- **Bounds.** An answer is at most 1 MiB unless the operation declares a larger bound,
  and must arrive within 15 seconds unless the operation declares a longer one. Outside
  either, the call fails closed. `request` of `books.curate@1` declares 60 seconds,
  because a curator asked for a book or an author fetches its record from the metadata
  sources it reads before it answers (`ARCH-R396`).
- **Untrusted.** Every answer is decoded against the operation's schema. An unknown
  field, a wrong type, a missing required field or an undeclared status is a
  nonconforming answer. It is refused, it is not read, and the plugin's conformance
  standing records it.

## What every adapter answers

| Operation | What it is for |
|---|---|
| `GET /lemonfiber/adapter/v1/about` | Which contracts and majors it speaks, each with the minor it declares where it declares one and exactly as its manifest names them (`ARCH-R508`), the operations it offers of each (`ARCH-R1092`), the upstream it fronts, and the upstream releases it supports, each with the digest its recordings were taken from (`F14-R13`) |
| `GET /lemonfiber/adapter/v1/ready` | Whether its upstream answers, for health; for an upstream that serves no address its adapter can ask, whether the upstream's configuration directory is there |

## The capabilities

The operations below are the ports the core calls today, grouped by the capability that
asks for them. Their shapes are the generated documents' alone.

| Capability | Operations |
|---|---|
| `identity.source` | First-run state; create the administrator; the household's accounts; one account by name; an account's standing and limits; invite, with the password the account starts with; reset, which sets such a password and ends the account's sessions; withdraw; when an invitation was sent; libraries; ratings; the country its ratings are named for; replace the administrator's password; allow; claimable; whether an account opens without a password; suspend; end a lock on an account; whose password was changed since a moment; sessions for an account; whether devices sign in by code; sign a member in by a code an outside service shows, and who that code signed in |
| `media.serve` | The guard and the locations (below); holdings for an account; what is playing; a title; a title's poster or backdrop for an account; part-way; record progress; open a device's session for an account; approve a code a device shows for an account; sign a device out; has an item; rescan; how many seasons and episodes each series holds; refresh one item; trust a proxy; allow origins; mint, list, date and revoke a key for an app, and list what it holds under an app's name that is no key it made; an app's account and the server itself as the outside service holding its accounts knows them; serve the internal TLS port with the core's certificate; `events`: tell the core what the server did (below); live TV: the channels an account may watch, tune a channel for an account and untune it (below); `allow_origins`: every origin a browser may read it from (below); `sessions`: each session playing now; `played`: a page of the plays its playback reporting holds since an instant (below) |
| `library.curate` | Identity; download clients (register, update, set a field, test, list, forget); root folders (register, list); quality profiles; run a command; whether anything is wanted, read without searching; hardlinks (read, set); records and carry; catalogue lookup, plan, add and indexer count; releases for a quality; apply a music format; `custom_formats`, `remove_custom_format` and `matched`: the custom formats and the scores its profiles give them, removing one, and the formats a release matches ([the quality sync page](capability-contracts-quality-sync.md#proving-a-quality-sync)); queue; pipeline (library, find, history, queue, parts, stuck); requests (a title by its catalogue reference, the titles held, one title held, request, search, remove, what is downloading); what it holds below its cutoff; `events`: tell the core what its upstream did (below); `files` and `delete_files`: a title's files with their sizes, and some of them deleted with what each was of no longer monitored and the title kept followed, which cleanup asks ([the library cleanup page](capability-contracts-cleanup.md)) |
| `download.usenet`, `download.torrent` | Transfers; pulling, stop, resume; throttled, restrain, moving; moved; `file_under`: each category and its completed folder; `filed`: every category and the completed folder it holds for it (below); seeding and letting a completed download go, and the port it takes peers on (read, set) (`download.torrent`); usenet accounts, each with the host, port, TLS and username it is reached with from minor `1`, and `set_provider`: the provider account the settings name, from minor `1` (`download.usenet`, [the Usenet provider page](capability-contracts-usenet-provider.md)) |
| `indexer.search` | Register, list, test and re-key an application; indexers; aggregators (list, add); challenge solvers (list, add); torznab feeds; `add_indexer`: a Torznab indexer added by name, address, key and categories, from minor `3`, and with `protocol`, Torznab or Newznab, from minor `5`; `remove_indexer`: an indexer the core added, by name under its tag, from minor `5` ([the indexer source page](capability-contracts-indexer-source.md)) |
| `indexer.source` | `identity`; `torznab`: the Torznab API it serves, by its address, key and categories ([the indexer source page](capability-contracts-indexer-source.md)) |
| `indexer.proxy` | Solve a challenge; whether it answers |
| `request.intake` | Establish an owner; initialised; configure identity; answers; search a page of titles a member may ask for; what one title is, its certification in a country and where its poster is published; ask on a member's behalf or as its owner; requests, each with the id its title is found by; link members; member for an account; requesting; approval first; remove a member; telling and tell; fulfilment targets (list, add, move, test, and the quality profile and root folder one fetches at: read, set); the media server link (read, set); asking (read, set); left; quota; approves own; decide; what a member may ask for, and hold and release it; whether it has an owner, and whether that owner has yet to sign in; follow what arrives; reachable; notices; the name it files a media server key it mints for itself under; the route out (read, set); end every session |
| `subtitles.fetch` | Watching; watch; `languages`, `held_languages`, `providers` and `use_providers`: the household's language profile, the one held, and the providers in use; `fetch`, `missing`, `placed`, `flag` and `forget`: a fetch for one item, what lacks a wanted language, what was placed, a placement flagged and an item's subtitles removed ([the subtitles page](capability-contracts-subtitles.md)) |
| `torrent.crossseed` | `paths`: the link directory and every source root; `search`: start a pass, or a dry run of one; `pass` and `matches`: the last pass and what it matched; `credentials`: the torrent client's and each indexer's; `test_match`: an item the torrent client holds searched for, adding nothing; `test_file`: a file of the core's own matched where the client holds nothing ([the cross-seeding page](capability-contracts-cross-seed.md)) |
| `release.announce` | `channels`, `filters`, `held` and `unparsed`: what the announce watcher is connected to, what each filter has done, the matches held and the lines it could not read; `destinations`: each download destination's credential; `choices` and `use_filters`: what a filter can be made of, and every filter lemonfiber keeps; `reload`; `replay`: an announce line's decision, grabbing nothing; `test_line`: a known line of a tracker through a filter of the test's own, grabbing nothing ([the announce page](capability-contracts-announce.md)) |
| `metrics.render` | `dashboards`: each dashboard the renderer holds and its panels' queries, held to the files the core generates ([the metrics page](capability-contracts-metrics.md)) |
| `network.egress-guard` | Whether the tunnel is up; the forwarded port; `secure`: hold the guard to the control credential its adapter was handed, where it runs a control server |
| `proxy.front` | Apply a routing table (household names, upstreams, the port a route is also answered on by no name over plain HTTP, TLS mode and certificate files); the table it serves; reload |
| `dashboard.show` | Apply a panel list (groups of entries and the page's widgets, below); the list it shows |
| `quality.sync` | Apply profiles to a curator; what it last applied; `edited`: the hand-edited configuration `reapply` would replace and what it would write in its place, both whole, written nothing; `reapply`: write the profiles over that edit and answer the configuration it replaced and what it wrote; `intended`: the custom formats and profiles the catalogue gives a preset, written nothing ([the quality sync page](capability-contracts-quality-sync.md#proving-a-quality-sync)) |
| `archive.extract` | `watch`: every curator at once, each named by the media type it files, with its address, its key and its download folder, which is whom a finished extraction is handed back to, in place of those it watches; `working`: what it is extracting now |
| `stream.guard` | Apply a guard: the media server filler's declaration verbatim, where the upstream and the adapter are, the one proxy address the guard trusts and the pass service's address, where it asks about a live-stream pass (below), and the SHA-256 of each key it refuses; the guard it enforces, all of it read back; each try with a key it refuses; the certificate it presents |
| `invite.decline` | `hold`: the media server key it acts with, the API that server answers in, the address of its internal TLS port, from minor `2` whose locks it may take over, and the SHA-256 of each certificate that port may present; `held`: that key's SHA-256, the API, the address, from minor `2` whose locks it may take over, and the certificates' it holds; `apply the invitations it may act on`: each invitation's secret hash, its account, the name the account was made under, when it was issued, when it lapses, its interim password encrypted, whether that is a one-time code and from minor `2` that the account is to be kept, and the least length a chosen password may have; `refusals`: each invitation declined; `lapses`: each invitation taken back when its window closed; `page`: where it serves the page an invitation is answered on; `claim`: a password chosen for an invitation; `claims`: each claim, and each one-time code used; and `locks`: each account the media server locked for wrong passwords, and since when it could not look |
| `music.curate` | What a member asks for of music, below: look up albums or artists by words; ask for one; the units it answers for and the profiles an ask is made with |
| `books.curate` | What a member asks for of books, below: look up books, authors or series by words; ask for one; the units it answers for and the profiles an ask is made with |
| `request.gate` | Apply the routes it admits, for each curator and the media server (a Plex route where Plex is the media server, an Emby route where Emby is), each with the path segment it answers under and the upstream's supported majors; the routes it admits, each credential by its SHA-256; `admit tokens`: the token hashes one route admits, its credential left as it is; `record`: every refusal and forwarded removal since an entry, and how many it no longer holds; `held_back`, from minor `1`: each route it holds back because of its media server's version (`ARCH-R1138`) |

The capability types are neutral: none names a product. A curator is referred to by the
media type it files, never by its id.

## The guard and the locations

A filler of `media.serve` answers `GET /lemonfiber/media.serve/v1/declared` with:

- **The byte paths.** Path patterns under which the upstream serves bytes for an item,
  each with where the item's id sits, the shape an id has apart from the pattern, and
  the paths the pattern covers that name no item. A request whose item has another
  shape is answered `403`, and one on an exempt path is passed as any other path is, as
  Jellyfin's `/Videos/ActiveEncodings` and `/Videos/MergeVersions` are. Where the
  upstream names the item in a query value rather than in the path, as Plex's photo
  transcoder names it in `url` and its video transcoder in `path`, the byte path names
  that parameter and a pattern holding one group named `item` that finds the item in the
  value. The guard reads that value percent-decoded once, answers `403` to a request
  carrying it more than once, under another spelling, not at all, or with a value the
  pattern does not match whole or that still holds a `%`, and asks the question about the
  item the group holds (`ARCH-R365`).
- **The question.** The request the guard makes to decide a byte request: a method and a
  path template with `{item}`, sent to the upstream or to the adapter, and the statuses
  that mean "may", "may not", "no session" and "not from there". A question sent to the
  adapter is `GET /lemonfiber/media.serve/v1/may?space={space}&item={item}`, carrying the
  member's token as the declaration presents it to the upstream and no key of the
  plugin's; the adapter answers it only by asking its upstream with that token, never with
  a credential of its own, so the member's own limits decide, and answers one that carries
  no token, or a token its upstream refuses, as no session. Each byte path of such a
  declaration names `space`, the kind of id its item is, because an upstream may number
  two kinds alike: Plex numbers the parts of an item's file and its library items each
  with plain digits, so a part asked about as an item could be one the member may not see
  that shares its number with one they may. The guard asks with the space of the byte
  path the request is on, and the adapter answers a space it does not know as may not.
  Plex serves an item's file under the id of a part of it, which no question to Plex
  takes, so its adapter finds the item a part belongs to in Plex's library as the
  member's token reads it, and a part that library holds no item for may not be served
  (`ARCH-R366`).
- **The refused paths.** Path patterns the guard answers `403` to without asking
  anything, because no question about an item covers them: a picture the upstream finds
  by a name rather than an id, such as an artist's, a genre's, a music genre's, a
  person's or a studio's, and a splash screen composed from every library. A request a
  live-stream path covers is decided by that path, on a pass for the live stream it
  names, even where a refused path matches it too, so a declaration can refuse a whole
  route and leave the live streams under it to their live-stream paths alone; any other
  request a refused path matches is answered `403` (`ARCH-R444`).
- **The parameters that name another item.** For each byte path, the query parameters
  under which the upstream serves an item other than the one in the path, each marked
  refused or asked. A request carrying a refused one is answered `403`, as Jellyfin's
  `itemId` and `LiveStreamId` are. An asked one carries the shape the item it names
  has; the guard asks the question about that item as well as the item in the path, as
  for a trickplay playlist's `MediaSourceId`, and refuses it given twice, under another
  spelling or in another shape (`ARCH-R304`).
- **The token.** How a member's `Authorization: Bearer <token>` is presented to the
  upstream: as is, rewritten to a header template, or moved to a query parameter. The
  shape a token must have is a pattern. A request whose `Authorization` header names
  the bearer scheme with anything but one space and a token of that shape after it is
  answered `403` on every path, the scheme read in any case and after any leading
  space, and nothing is asked or forwarded, so nothing a client writes after `Bearer`
  reaches the upstream. The query parameters the upstream also reads a token from are named, as
  Jellyfin's `ApiKey` and `api_key` are, and so are the request headers it also reads
  one from, as Plex's `X-Plex-Token` is. The guard reads a token from every one of
  those places and from the bearer header, carries the one it read into the question,
  and refuses a request carrying different tokens in two of them, a token in one of them
  more than once or under another spelling, or one in another shape: what the upstream
  acts as is then always the token the guard checked, and the guard strips none
  silently. The same token in two places, as a Plex client sends it in a header and in
  the query, is one token. A Jellyfin client presents its token inside an
  `Authorization: MediaBrowser` header naming its client and device too, which the
  declared template does not hold; where the question goes to the upstream it carries
  that header itself and so asks as the client, and such a value is read as no token,
  but where the question goes to the adapter, which is given the token alone, it is
  refused (`ARCH-R368`).
- **The live-stream paths.** Path patterns under which the upstream serves a live
  stream's bytes, its playlists and segments included, each with where the live stream's
  id sits and the shape that id has. Where the upstream names the live stream in a query
  value of its transcoding routes rather than in the path, as Jellyfin names it in
  `LiveStreamId`, the live-stream path names that parameter. Such a path covers a request
  on it only where the request carries that parameter under any spelling, so an item's
  playlist on the same route, which names no live stream, is held to the byte paths; on
  a request it covers, the guard reads the parameter as it reads an item in a query
  value: decoded once, carried once under its declared spelling, its value matched whole
  by the shape and holding no `%`, and anything else is refused. The upstream serves such
  a route for the item its path names too, so the guard also asks its item question about
  that item with the session the member's client carries beside the pass, and a pass for
  one live stream reaches no item the member could not have had already. A route can also
  name a live stream in a second parameter, as Plex's transcoder names the live session it
  reads in `path` beside the session it serves in `session`. The live-stream path then
  names that parameter too, with a shape holding the live stream's id, and a request
  whose second parameter names another live stream than the first is refused, so a pass
  for one live stream never has another transcoded. Where that parameter is the one a byte
  path on the same route finds its item in, it names the live stream and no item, and the
  item question is not asked; in every other case it is (`ARCH-R417`). They are what a pass is asked about: the core hands
  them to the pass service, and the live stream a request names is the one a live-stream
  path places in its path.
- **The locations.** Templates for an item's stream, poster and backdrop, with
  `{base}` and `{item}`, built by the core against the household address and the guard's
  TLS port, and, from minor `4`, for the playlist a browser plays an item from, built
  against the address the front door serves the guard at (`ARCH-R419`). From minor `4`
  the stream and playlist templates may also name `{play}`, which the core fills with a
  fresh random id of 32 lower-case hex digits for each location it states, so no two
  plays share the server's transcoding of an item.
- **The ports.** The port the upstream listens on, the upstream's own encrypted port
  where a household client expects it, and, for a filler of `identity.source`, the
  internal TLS port it serves with the certificate the core makes for it, where every
  service the core hands a media server credential reaches it (`ARCH-R345`). The core
  writes that certificate as a PKCS#12 with an empty password at `lemonfiber/internal.p12`
  beneath the upstream's configuration directory, readable by the operator's uid alone,
  and `serve TLS` hands the adapter its path inside the upstream's container and its
  SHA-256; the adapter makes its upstream serve the internal TLS port with it, and says it
  is served now only where a handshake to that port already presents that SHA-256
  (`ARCH-R346`). The core makes a new certificate where the one kept is not made out to
  the service the media server runs as, and the operator replaces it from every surface
  that changes a setting (`ARCH-R353`, `ARCH-R354`).

The core builds every location a member is given from the templates (`F14-R10`). A
declaration that admits a byte path without a question, or a template whose host is not
`{base}`, is refused at install.

## What the guard is applied

The core gives the filler of `stream.guard` one envelope (`apply a guard`), holding four
things and nothing else:

- **The declaration**, verbatim, as the media server's filler answered `declared`.
- **Where the upstream and the adapter are.** The address at which the guard reaches the
  media server, and the media server filler's adapter where it speaks the contract, each
  on the network the core's topology fixes for its ask of `media.serve` (`ARCH-R244`).
  The question goes to the one the declaration names, at that address.
- **The proxy it trusts.** The one address the guard believes when a request says which
  client it came from: the `proxy.front` filler's fixed address (`ARCH-R244`).
- **Where it asks about a pass.** The address of the core's pass service, at which it
  asks about a live-stream pass (below, `ARCH-R291`).

The guard enforces exactly what the envelope holds: the declaration unaltered and nothing
added to it. `the guard it enforces` answers the whole envelope back as the guard holds
it ([ADR-0050](../../00-overview/decisions/0050-a-contract-hands-its-filler-all-it-enforces-and-reads-back-no-secret.md), `ARCH-R207`, `ARCH-R303`).

## On pages of their own

- [The quality sync page](capability-contracts-quality-sync.md): putting a preset back over
  a hand edit, and proving a quality sync from the curator's own answers
- [The live TV page](capability-contracts-live-tv.md): what the core asks of a media
  server's live TV, how it is answered over Plex, and the pass a live stream's bytes are
  served on
- [The playback statistics page](capability-contracts-playback.md): what the media server is
  asked of what is played on it, the record the core keeps of each member's viewing, what it
  keeps while history is off or hidden, and the proof
- [The library cleanup page](capability-contracts-cleanup.md): how the core chooses what may
  be removed, the plan confirmed once and checked again at apply, how a curator deletes a
  title's files and keeps wanting it, and the proof
- [The metrics page](capability-contracts-metrics.md): the exporter a service declares, the
  core's own store, the dashboards it generates and answers as data, the optional renderer
  provisioned from them, and the proof
- [The subtitles page](capability-contracts-subtitles.md): the language profile, the provider
  allow-list, the wiring proof, a member's flag and an orphaned subtitle
- [The request gate page](capability-contracts-request-gate.md): the routes the filler of
  `request.gate` admits, what a curator and a member reach through it, and what a filler
  tells the core
- [The music and books page](capability-contracts-music-and-books.md): what a curator of music or of
  books is asked for a member, and how an ask is undone
- [The request service's identity page](capability-contracts-request-identity.md): the owner
  a request service is established with, the credential it finishes its setup with, how it
  is linked to Plex, and the key it mints for itself
- [What a plugin offers](capability-contracts-offers.md): how a plugin states which operations it does
- [The facets page](capability-contracts-facets.md): the two contracts the core asks of
  every service that speaks them, never choosing among fillers: claiming a part that belongs
  to whoever claims it first, opting its account out of what the outside service collects,
  and pulling an indexer source's indexers into a curator

## The completed folders

Both download clients file a completed download under one folder per category,
`/data/downloads/complete/<category>`, so a curator's downloads land in one folder
whichever client fetched them
([ADR-0052](../../00-overview/decisions/0052-a-curators-downloads-complete-into-one-folder-and-the-core-tells-each-part-what-it-holds.md)).
`file_under` hands the filler of `download.usenet` or `download.torrent` each category and
its completed folder, and `filed` answers every category the client holds and the
completed folder it files that category under.

The seed tells every download client its completed folders this way, over its contract,
and reads each back with `filed`. A client holding a folder for a category other than the one lemonfiber last filed
there holds the operator's choice, and the seed keeps it and reports it drifted, as it does
every seeded value (`D1-R3`). The extractor is handed the folder `filed` reads back, not
the one lemonfiber wrote (`ARCH-R306`, `ARCH-R311`).

## A download client taken back

A curator keeps every download client it was told about until something removes it. Once
another service fills the download ask a client filled, the curator still holds the old
one, tries it on every pass and reports that it cannot reach it. So the seed takes back
each download client lemonfiber added once no service filling a download ask of that
curator answers where it pointed.

`forget_download_client`, of `library.curate@1` from minor `5`, takes the id the curator
gave a client, as `download_clients` answers it, and answers `204` once the curator holds
no client by that id, where it held none already too.

The seed keeps, beside what it last wrote into each service, every download client it
created in a curator: the id the curator gave it and the host and port it was made for. It
asks `forget_download_client` only for a client it kept that the curator still holds at
that host and port, where no service filling a download ask of that curator answers, as its
filler declares. A client the operator added, or one the operator held before lemonfiber
came and an adopt pass took on, was never created by lemonfiber, so it is never taken back;
nor is one the operator pointed somewhere else. A filler whose credential is not in hand yet
still declares where it answers, so it is not taken back either. A curator that does not
answer `download_clients` has nothing taken back that run.

Each client taken back is reported `taken-back`, and the seed lets its record of it go; a
rehearsed seed reports it `would-take-back` and takes nothing back. A curator answering `unsupported` keeps the client,
and the seed reports it `skipped` with a warning naming the client left behind. Any other
refusal, such as a curator that will not let a client go while an indexer is pinned to it,
fails that one wiring with what the curator said. Neither stops the rest of the seed
(`ARCH-R445`).

## Whether the tunnel is up

`up` answers whether the egress guard's tunnel carries traffic now. A guard that runs a
control server, as Gluetun does, says so over it, and its adapter asks it there. A guard
that runs none, such as linuxserver.io's WireGuard image, has nobody to ask, so its adapter
sits inside the guard's network namespace with no privilege of its own
([`network.fronted`](plugin-manifest-service-network.md#inside-the-guard-it-fronts--networkfronted))
and reads the tunnel's interface there: the tunnel is up where the interface exists and the
bytes it has received grew within the last 210 seconds (`ARCH-R920`).

An interface can exist with nothing behind it, so its existence alone says nothing, and
received bytes are what only a live peer adds. An idle tunnel still receives: the guard
writes a persistent keepalive of 25 seconds for every peer, and WireGuard makes a new
session well before the old one's keys are refused. A session's keys are refused 180 seconds
after it was made (reject-after time); the next keepalive goes out within 25 seconds of that,
asks for a new session, and the peer's answer arrives within the rekey timeout of 5 seconds.
So a live peer is heard from at least every 180 + 25 + 5 = 210 seconds, and the window is that
sum rather than a figure of its own.

Measured on 2026-12-17 against a WireGuard peer in a container, idle but for the keepalive:
where the guard began the session, its received bytes grew every 116 to 134 seconds; where
the peer began it, first after 174 seconds and then every 123 to 127; once the peer was
stopped, they did not grow again in the 246 and 276 seconds watched.

**The core asks `up` before it compares addresses.** The VPN check (`lemonfiber doctor --only
vpn`) and the dashboard's VPN panel each ask the filler of `network.egress-guard` `up` over its
contract first. Where it answers `false`, the check reports the tunnel down as its one finding,
`vpn.tunnel-up` failing with `VPN-9`, naming the guard that said so, and the panel reads
unavailable for that reason; neither then asks a container for its public address, since a
tunnel carrying nothing has no exit to compare. Where the guard answers `true`, both go on to the
comparison as before. Where it cannot be asked, or answers outside its contract, both go on to
the comparison and say so: the check beside it as `vpn.tunnel-up` unverified, the panel in its
`guard_unasked` sentence, which is null otherwise (`ARCH-R943`).

## The forwarded port

Where the egress guard's provider forwards a port, a torrent client inside the guard has
to take peers on it, and the port changes whenever the tunnel reconnects. The guard's
filler answers it as an operation of `network.egress-guard`: the port forwarded now, or
none. The core asks for it every minute while the stack runs, when the stack starts, and
after a reconnect the doctor observes, and acts when the answer differs from the last: it
sets the port, over `download.torrent`, on every filler of that capability running inside
the guard (`network.via`), and sets it back to none when forwarding ends, so a client
re-acquires a port correctly after a reconnect. Where it could not set the port, it says
the port was not passed rather than failing silently (`ARCH-R251`).

One pass does all of it, at one interval, and two processes run it each minute: the
hosted `watch` loop, for as long as the stack runs, and the dashboard's gather, while a
surface is open. A stack with neither has its port checked at the next thing that runs.
When the stack starts, and after every diagnosis whose VPN check ran against a running
stack, the pass compares the guard's port with each client's peer port and sets it where
they differ, whatever the last answer was. That is the reconnect the doctor observes: the
diagnosis fixes a client off the forwarded port itself, journals it and says so, and
offers no separate repair for it.

Nothing is mounted into the guard for this, no endpoint is opened for it to call, and the
guard holds no credential of the client's: the port crosses through the core, contract to
contract, so a substitute guard or a substitute client takes part on the same terms.

## Securing the guard

An egress guard's own control server answers the adapter only under a credential the guard
reads when it starts. lemonfiber mints that credential and hands it to the adapter in its
upstream credential file (`F14-R28`); `secure` is the operation that makes the guard hold
it. The adapter writes what the guard reads and answers `205` where the guard takes it up
only on its next start, so the core restarts the guard (`ARCH-R341`), and `204` where the
guard already holds it. A guard that runs no control server holds no credential: its
plugin hands its adapter none, its adapter answers `204`, and the core says the guard has
no control server to hold. The core asks `secure` after the guard's plugin is installed or
updated, after every start of the guard, and after it rotates the credential, so a
rotated credential or a hand-edited file is put right without anybody asking.

## The libraries a media server watches

A library somebody made themselves, or one made before, keeps the watching it has:
lemonfiber changes no library it did not add (`ARCH-R1052`). Its own server's settings
turn it on.

## What a media server holds under an app's name

`astray` lists what the media server holds under an app's name that its filler did not
make or no longer records: on Plex, a managed Home account titled for the app that the
adapter has no record of making, as when the adapter's configuration directory was
lost or somebody took the name. It is read, never acted on. A key for an app is minted,
listed, dated and revoked only as one the filler made, and what `astray` answers is left
for the operator. Each is answered with where in the media server it is removed, in the
words the server's own screens use, and the doctor tells the operator that (`ARCH-R373`).

What an app's key is, as the outside service that holds the media server's accounts knows
it, is read with `account`: on Plex, the managed account's plex.tv id, uuid, user name and
title. The core reads it for the request service's own account and applies it to the
gate's Plex route in `fronted` mode. A server whose accounts no outside service holds
answers it `unsupported`. It is `media.serve@1`'s from minor `2`, since `astray` took minor
`1` (`ARCH-R381`).

What the server itself is, as that outside service lists it, is read with `listed_as`: on
Plex, the server's name and machine identifier. The core reads it on every seed and applies
it to the gate's Plex route in `fronted` mode, which answers plex.tv's resources and users
with it. A server whose accounts no outside service holds answers it `unsupported`. It is
`media.serve@1`'s from minor `2`, beside `account` (`ARCH-R384`).

## Signing in by a code

An identity source whose accounts an outside service holds, as plex.tv holds Plex's,
signs a member in by a code that service shows them, never by a password.
`sign_in_by_code` makes a code at that service for the device it is named, and answers
the code's id, the code, where the member approves it and when it lapses.
`signed_by_code` answers, for that id, the member the approved code proved, once the
account is one `household` answers, and nothing while the code waits, once it lapses or
where the account is no member. Such a source answers `whoever` `unsupported`, and
`standing` asks the outside service with the token `signed_by_code` answered, then reads
the account in the household again. No member's password passes through lemonfiber or
the adapter. The id is the one handle on a token to come, so the core keeps it for the
session or device that asked for the code, asks with it for them alone, logs it nowhere
and lets it go after the exchange that answers a member or at the code's lapse. A source
that holds its accounts itself answers both `unsupported`. Both operations are
`identity.source@1`'s from minor `1`, so a source recorded before them passes their
cases as `not-known` (`ARCH-R375`, `ARCH-R377`).

## A Plex household

`identity.source` over Plex reads the household as the Home accounts of the account that
claimed the server and the plex.tv accounts its libraries are shared with, never the
request service's own account (`ARCH-R371`). A member signs in by a plex.tv code approved
at `plex.tv/link`, checked against that household (`ARCH-R377`). What an account may watch
is said in Plex's own terms (`ARCH-R378`):

| Operation | Answered over Plex |
|---|---|
| `ratings` | The certificates Plex's libraries hold, each at the age the plugin's own table holds it at for the country `country` answers. Plex keeps no ages, so the table is the plugin's. Where it does not hold that country, none, and the core names the certificates from its own mapping and says in the answer that they are lemonfiber's, not the server's |
| `country` | The country of the plex.tv account that claimed the server |
| `allow`, `claimable` | On a share: the libraries, and a content-rating filter admitting only the certificates at or under the age limit where unrated content is held back, or refusing those above it where it is let through. On a Home account: the libraries, and the restriction profile nearest at or under the age limit |
| `suspend` | The share or Home account kept, open to no library, until `allow` opens them |
| `sessions` | The account's sessions the server lists as playing |
| `startup_completed` | Whether the server is claimed |
| `create_admin`, `replace_admin_password` | `unsupported`: the server's setup is `owner.claim`'s, and its owner's password is plex.tv's |
| `signs_devices_in` | True |

## Decline, extraction and the dashboard

- **Decline.** `hold` gives the filler of `invite.decline` the one media server key it
  acts with, the API that server answers in, the address of its internal TLS port, and
  the SHA-256 of each certificate that port may present: one, or the old and the new
  while the core replaces it. The filler reaches the media server only at that port and
  accepts no other certificate (`ARCH-R345`). `held` answers the key's SHA-256, never
  its value, the API, the address, and the SHA-256 of each certificate it holds.
  `apply the invitations it may act on` gives it every invitation it may act on, open or
  just lapsed, each as its secret's hash, its account, the name the account was made
  under (which the page names), when it was issued, when it lapses, its interim password
  encrypted (`ARCH-R1032`) and whether that is a one-time code, with the least length a
  chosen password may have. Whether an account was claimed it reads from its own record
  (`ARCH-R1031`). It answers no other invitation; an account the media server locked it
  lets in again without one (`ARCH-R1037`). The page a personal link opens is the
  filler's own (`D6-R29`, `ARCH-R307`). The decline service's plugin declares its table
  of invitations under `rebuilt`, so no backup holds an old link; its refusals, lapses,
  claims and locks stay in a backup. A lock whose time has passed when a backup comes
  back is lifted at the service's start: it puts the sign-in provider and the wrong
  passwords allowed back where they still are what it wrote, and never switches the
  account on. An account a restore switched off stays off, and `locks` says `left-off`.
- **Extraction.** `watch` gives the filler of `archive.extract` every curator at once, in
  place of those it watches, each named by the media type it files, with the curator's
  address, its key and its download folder: the completed folder the download clients hold
  for the curator's category, as `filed` reads it back. The
  filler extracts what lands there and hands each finished extraction back to that curator
  itself, so the core makes no call for it. `working` answers what it is extracting now
  (`ARCH-R306`).
- **The dashboard.** The core applies the panel list to the filler of `dashboard.show`
  over its contract. `apply a panel list` gives the filler groups of entries, each entry a
  name, an icon, a link and a description, with an optional reachability check and an
  optional widget, and the widgets along the page. An icon is the name of a file lemonfiber
  put where the dashboard serves
  [its pictures](plugin-manifest-wiring.md#its-picture--from-this-machine-never-from-outside)
  from, so the page asks no other host for one (`ARCH-R992`, `ARCH-R993`). Every widget
  is one the core names: a page widget, the machine's resources or a web search box, or a
  per-entry widget. The search box sends a search to the address the core setting
  `LEMONFIBER_DASHBOARD_SEARCH` holds, the terms appended to it, and to DuckDuckGo where
  none is recorded ([settings](web-api.md#settings)). None reads a credential, so the
  dashboard holds none (`C6-R20`). `the list it shows` answers the list applied
  (`ARCH-R308`). From minor `1`, the list carries `hosts`, every name the stack's network
  reaches a service by that an entry's check is given at, and the filler asks no other
  host for a status (`ARCH-R434`). A check reads up by the statuses lemonfiber itself reads
  a health path up by, a service that asks its caller to sign in among them (`ARCH-R432`).

## The indexer's challenge solver

Some indexer sites stand behind bot protection, and an indexer reaches them only through a
challenge solver: a headless browser that fetches the page and hands back what it found.
FlareSolverr answers in an API of its own, and Byparr answers in the same API, so both
declare `native = "flaresolverr"` on the service their adapter fronts. From minor `1`,
`proxies` of `indexer.search@1` lists the solvers the indexer fetches through, each with
its name, address, the API it is asked in and the tag that sends an indexer site through
it, and `add_proxy` adds one by name, address, API and tag; the indexer tests a solver
before it saves it. Where the indexer's ask for `indexer.proxy` names that API, seed tells
the indexer the solver under the tag `lemonfiber-solver`, at the address the solver
listens on the stack's network. The tag sends nothing through the solver until an indexer
site carries it, and which sites need it is the operator's call, so seed gives the tag to
none. While it records, `lemonfiber plugin record` answers the solver at the host the case
names in the FlareSolverr API, as it answers the requests an indexer tests a solver with
and nothing more (`ARCH-R428`).

## What a filler holds

Each contract declares the kinds of thing a filler of it holds that lemonfiber does not
write into it, and so would not write into a replacement: what the household and the
operator made in it. A kind lemonfiber seeds into every filler, such as a download client
registered with a curator or a route applied to the proxy, is not one: the seed writes
it again into whatever fills the capability next. Each kind is declared with a stable
id, the words a rehearsal names it in, and whether the contract carries it from one
filler to another. A kind is carried only where an operation of the contract reads it
from one filler and writes it into another, as `records and carry` does for a curator.

| Capability | Holds | Carried |
|---|---|---|
| `identity.source` | Accounts and their passwords; invitations still open | None |
| `media.serve` | Libraries as the operator arranged them; watch history and progress; devices signed in | None |
| `library.curate` | Followed series, films, artists and authors; indexers; quality profiles edited by hand; download history | Followed series, films, artists and authors; indexers |
| `download.usenet`, `download.torrent` | Transfers in progress and finished; torrents seeding | None |
| `indexer.search` | Indexers added by hand; search history | None |
| `indexer.source` | Its torrents, accounts and announces | None |
| `indexer.proxy` | Nothing | None |
| `request.intake` | Requests and their history | None |
| `subtitles.fetch` | Subtitles fetched and their history; language choices made by hand | None |
| `torrent.crossseed` | Its record of the matches it decided; the exclusions set by hand | None |
| `release.announce` | Filters made in its own screen and announce channels set by hand; its release log | None |
| `metrics.render` | Dashboards and datasources saved outside the files the core generates, which are drift | None |
| `network.egress-guard` | Nothing | None |
| `proxy.front` | Certificates it obtained | None |
| `dashboard.show` | Nothing | None |
| `quality.sync` | A configuration edited by hand | None |
| `archive.extract` | Nothing | None |
| `stream.guard` | Nothing | None |
| `invite.decline` | Refusals, lapses, claims, codes used and locks it recorded | None |
| `request.gate` | Its record of refusals and forwarded removals | None |

The declaration is generated from the contract's types and published as `holds.json`
beside the contract's other documents, so it moves with the contract's major. Adding a
kind is a minor change; removing one, or one no longer carried, changes the major.

A substitution's rehearsal (`F14-R11`) reads what does not carry over from these
declarations and from no list kept per part. For the part a substitution stops, it names
each kind every capability that part fills declares held, less each kind the substituted
capability's contract carries where the part and its replacement both speak that
contract. A part that fills a second capability takes what that capability holds with it,
since the substitution stops the whole part (`ARCH-R362`).

## Conformance

A plugin's repository holds a recording for every case in the capability's
`conformance.json`. Each recording is the request the case makes and the adapter's answer,
taken against the upstream at the digest the adapter declares, as a claim's recordings
are ([ARCH-R120](plugin-manifest.md) onward).

- **Where.** By convention, beside the manifest: `conformance/<capability>@<major>/<case>.json`,
  one file per case. The manifest lists none of them; the cases come from the published
  `conformance.json`, so a missing recording is named by its case.
- **Against what.** The upstream is the service the adapter names in `fronts`, or the
  service itself where it names none and answers its contracts itself, as the decline
  service and the request gate do. Every recording names the digest the manifest pins for
  that service, and one naming another is refused rather than judged (`ARCH-R344`).
- **Judged as the core reads.** A recorded answer is held to its operation exactly as a
  live one is: the same schema, status set and size bound.

- `lemonfiber plugin record` takes them, asking the adapter at its pin in front of a fresh
  container of the upstream at its pin ([ARCH-R296](plugin-manifest.md)). A pull request
  asks the adapter it built instead, and holds the recordings to what that adapter
  answers without writing them ([ARCH-R285](plugin-manifest.md)).
- `lemonfiber plugin conform` judges the recordings without running anything.
- A plugin's own tests call the same judge, from the crate the core publishes it in, and
  keep no copy of it. Called from a test, it also fails where it read nothing: a contract a
  service speaks of which no recording was read, a name a service speaks that no published
  contract is named, and a manifest where no service speaks a contract. The same crate
  compares the contracts an adapter's `about` names with the ones its service names in the
  manifest, as install compares them, so a plugin's tests keep no copy of that either
  (`ARCH-R988`).
- The shared plugin gate runs `lemonfiber plugin conform` on every first-party plugin, which
  is what holds the recordings of one whose repository holds no code, as Door's, whose image
  is built from `lemonfiber-door` (`ARCH-R988`). A contract that is spoken and has no
  recording is refused there as its cases, unrecorded, and a name no published contract is
  named as the manifest's own refusal. A manifest in which no service speaks a contract and
  that keeps no recordings has nothing to judge, and the gate says so.
- Install repeats a live pass of the cases marked `live` against the running adapter.

### What a case asks

Each case in `conformance.json` carries `asked`: the body it posts, a value of its
operation's request type that the core declares beside the operation, so every adapter
speaking the contract is recorded answering the same questions. A case asked without
the key posts `{}`. `lemonfiber plugin record` asks the cases after the first run, each
contract's cases in the order its `conformance.json` lists them and the contracts in the
order the adapter's `speaks` lists them, except that a contract is asked after every
contract whose answers its cases' placeholders read. The upstream's first run happens
once, so a case asked under the key that the first run already asked is not asked again:
its recording is the first run's last answer to it.

A string in `asked` that is exactly one of these placeholders is filled before the case
is posted; any other string is posted as written.

| Placeholder | Filled with |
|---|---|
| `{minted}` | A credential minted for this case alone from the core's random source |
| `{upstream:<field>}` | `<field>` of the `upstream.json` the adapter holds, as the first run wrote it |
| `{minted:upstream:<field>}` | A credential minted for this case, written to `upstream.json` as `<field>` once the adapter answers the case with a success, as the core writes a credential the adapter replaced |
| `{<capability>@<major>/<case>#<pointer>}` | The string at the JSON pointer `<pointer>` in the answer to that case, asked earlier in the same run |

**A minted credential's hash is recorded as a placeholder.** A contract may answer a
credential by its SHA-256 rather than echo it, as `request.gate`'s `admitted` and
`invite.decline`'s `held` do. A credential minted for a case is fresh on every run, so its
hash is too. Wherever an answer holds the lower-case hexadecimal SHA-256 of a credential
the run minted, the recording holds `{minted:sha256}` in its place, and `--check` writes
what it takes again the same way. A recording therefore proves the hash is of the
credential the case handed over: the hash of any other value stays as written and differs
from one run to the next ([ARCH-R285](plugin-manifest.md)).

**A case bound to a kind of media is asked once for each kind.** An operation of
`library.curate` that takes a kind of media — a `Kind`, a `Record` or a root folder's media
type — publishes one case per kind it takes, named `<operation>-answers-<media type>`, each
asking what that kind's case asks. An adapter is asked, and judged on, the cases of the
media types the upstream it fronts files (`media_types`), so a curator of films records
what it does with films rather than refusing television (`ARCH-R320`).

**`has_item` has a case of its own beside one for each other kind.** `has_item` of
`media.serve@1` has one case asking `movies` of every media server, whatever it serves,
and from minor `6` one case for each other kind it takes, named
`has_item-answers-<media type>` and asked of a media server declaring that media type. So
a listening server records what it holds of audiobooks and podcasts, and a media server
recorded against an earlier minor is held to none of them (`ARCH-R466`). Comics joins at
minor `7` the same way, its case asked of a media server declaring `comics`, so a comic
server recorded against minor `6` is held to none of it (`ARCH-R472`).

**So the upstream declares the media it files.** An adapter speaking a contract whose
cases are asked once for each kind fronts an upstream that declares `media_types`; an
adapter that declares its own declares the same ones. An upstream declaring none would be
asked none of those cases, and one declaring others would be asked other ones, so the
manifest is refused naming the `[[service]]` to declare them on. `lemonfiber plugin
record`, `plugin conform` and `plugin record --check` each refuse it (`ARCH-R376`).

**The download client the cases register is a real one.** `register_download_client`'s
case names the client in the native API of the download filler the bundle ships,
`sabnzbd`, as the core names the clients it registers. A curator tests a client before it
saves one and refuses one that does not answer, so while it records a curator
`lemonfiber plugin record` answers at the host the case names itself: reached from the
upstream's container alone, it answers the queries a curator tests a SABnzbd client
with, and nothing more. So the cases after it find a client the curator holds
(`ARCH-R321`).

**So is every other party the cases point the upstream at.** A case that hands the
upstream an identity source names its protocol as `jellyfin`, the native API of the media
server the bundle ships, and one that hands it a curator names the curator of series.
While it records, `lemonfiber plugin record` answers each party at the host and port the
cases name, reached from the upstream's container alone, in that party's native API, as
it answers what the upstream asks of it and nothing more, each on a port of its own. The
identity source signs in the owner the case names, whatever password the case minted for
it, makes and lists a key under the name it was asked to make one for, says which server
it is, and lists two accounts, the owner and the member the cases link. The curator
answers in the native API of the curator of series the queries an upstream tests a
curator with before it saves one, its release in every answer. So the state a later case
reads is the state install makes, from the cases alone, and no plugin seeds an upstream
for its recordings (`ARCH-R326`).

Every value a placeholder fills is a credential or an identifier the run made, so it is
scrubbed from every recording and from everything the run prints as `ARCH-R297` scrubs
the credentials a run makes. A placeholder naming a case not yet asked, a pointer the
answer does not hold, a value there that is not a string or a field `upstream.json` does
not hold fails the service at that case, naming the case and the placeholder
([ARCH-R296](plugin-manifest.md)).

**An answer holding a credential says where.** An operation whose answer holds a
credential the upstream issues, such as a session's token or a key it mints, names each
place in its answer that holds one as a JSON pointer, `""` where the whole answer is one,
and its contract document publishes them as `x-lemonfiber-secret`. `lemonfiber plugin
record` scrubs the value at each as it scrubs a credential its run read, so a token no
later case reads is redacted all the same (`ARCH-R327`).

A plugin whose recordings or live pass fail a case does not fill the capability, and
the refusal names the case. The first-party adapters are judged by the same runner
against the same cases. The stream guard's recorded byte cases are `stream.guard`'s
conformance suite.

## What a speaker cannot do

An operation the upstream an adapter fronts cannot perform answers `unsupported`.
Conformance passes it, and the core treats the operation as not offered for that filler,
by the answer's type alone (`ARCH-R334`).

**A case that reads nothing is not offered either.** A case whose placeholder reads the
answer to a case that was answered `unsupported`, or to a case of a contract the adapter
does not speak, is not asked: `lemonfiber plugin record` records it as answered
`unsupported`, conformance passes it, and install's live pass does not ask it. So a media
server that is not the household's identity source answers every case naming one of the
household's members `unsupported` (`ARCH-R334`).

## Applied, in force after a restart

An upstream that reads what it is applied only when it starts cannot put it in force at
once. An operation that answers `204` may answer `205` instead: applied, and in force
once the upstream restarts. The core then restarts the service the adapter fronts,
journalled as any restart of a service is, asks that adapter nothing else until `ready`
answers, and says in its report that the upstream restarted. Conformance passes either
answer, and a rehearsal says the upstream may restart (`ARCH-R341`).

## Versioning

A contract's major changes only when an operation is removed or its meaning changes.
Adding an optional field or an operation is a minor change the core speaks without a new
major. A recording no case answers and a case no recording answers both fail a speaker's
conformance (`ARCH-R334`).

**An added operation holds only the speakers recorded since.** Each operation carries
the minor of its major it was added at, the operations a major was published with being
at `0`. A speaker is held to a recording for every case of every operation at or below
the highest minor among the operations its recordings answer, and a case of an operation
above it passes as answered `not-known`: the speaker was recorded against a core from
before the operation existed. A speaker recorded again is asked every case, so the next
recording holds it to the added operation. At run time an adapter built before the
operation answers it `not-known` too, since the adapter kit answers so for an operation
it does not know, of a capability and major it speaks. `unsupported` says something
else: the operation is known and not offered (`ARCH-R375`). So a recording that answers
`unsupported` above the minor the speaker names is refused: that minor is too low.

**An added field carries its minor too.** A field a request or an answer gained after the
major was published carries the minor it was added at, declared once on the field and
published on it in the operation's document as `x-lemonfiber-since`. A major's highest minor
counts fields as it counts operations and their cases, so `books.curate@1` reaches minor `2`
by a candidate's `approximate` (`ARCH-R913`) and `library.curate@1` minor `8` by an item's
`reference` (`ARCH-R493`). A field adds no conformance case: an adapter built before it
leaves it out, and the core reads it as not told (`ARCH-R914`).

**A field's form widens at a minor too.** A field a curator answered as an integer may take
text from a minor, the text form carrying that minor on its own schema, as
`library.curate@1` minor `11` and `subtitles.fetch@1` minor `3` do with the curator's own ids
(`ARCH-R954`). The core reads
the integer an adapter declaring a lower minor answers as its decimal text and asks that
adapter back with the integer it answered, so the adapter is asked as it always was; a case
posts the value as text from that minor and as the integer to an adapter declaring a lower
one.

**A speaker may name the minor it speaks.** A service writes a contract as
`capability@major.minor`, as `media.serve@1.9`, to say it knows every operation and
field of that major up to that minor, and its adapter's `about` names it the same way.
`capability@major` is read as minor `0`. Every first-party manifest names its contracts
as `capability@major`, and a release before the one that reads a minor refuses any other
form (`ARCH-R200`), so a plugin names a minor only once the lemonfiber it pins reads
one. The core keeps the minor with the contract when it installs the plugin. What the
service offers of them is [stated apart](capability-contracts-offers.md), and an action
that needs one operation is listed only where it is offered (`ARCH-R511`). The core
still asks a speaker every operation its contract holds, one that does not know it
answers `not-known` (`ARCH-R1091`), and a speaker that names a minor and cannot do one
of that minor's operations answers it `unsupported` (`ARCH-R508`, `ARCH-R509`,
`ARCH-R510`).

**Each release commits the index it published.** `contract/capabilities/released.json`
names, for every capability, each major the release listed and the operations each held.
The version bump rewrites it from the index the release publishes, and refuses to where
a major it already names would lose an operation. A test holds the index the core
generates to it on every pull request, so an operation dropped under an unchanged major
fails CI rather than reaching a plugin, but for one a row names before 1.0, and a major
retired outright passes only beside a higher major of the same capability. `release-tag`
refuses a tag while the file differs from the index. A change of meaning, which no check
can tell, is judged in review (`ARCH-R211`).

The core speaks every major listed in `index.json`. When a second major arrives,
the first stays spoken until it is deprecated by announcement and then removed, as [versioning.md](versioning.md) holds for a plugin manifest.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R199** | The core MUST generate an OpenAPI document and a conformance list per capability and major from the port types it calls, the list naming for each case the `asked` it posts, and a difference between the types and the published documents MUST fail the build. |
| **ARCH-R200** | A manifest's `speaks` MUST name only capabilities and majors listed in `contract/capabilities/index.json`, and an unlisted one MUST be refused by name. |
| **ARCH-R201** | Every operation MUST be at `/lemonfiber/<capability>/v<major>/<operation>` on the adapter's contract port, `contract` or `listens` where it declares none ([ARCH-R343](plugin-manifest.md)), and every request MUST carry the plugin's key as a bearer token, save the guard's question to a `media.serve` adapter, which carries the member's token alone (`ARCH-R366`). |
| **ARCH-R202** | The core MUST mint each plugin's key from its own random source, write it to the adapter's configuration directory before the adapter starts, and use it for no other plugin. |
| **ARCH-R203** | An answer outside its operation's schema, status set or size bound MUST be refused, MUST NOT be read, and MUST be recorded against the plugin's conformance standing. One that comes after its operation's time bound MUST be refused and MUST NOT be read, and MUST NOT be recorded: that call fails alone, and the plugin stays in use (`F14-R16`). |
| **ARCH-R204** | A refusal MUST be a problem document whose `type` the contract declares, and the core MUST map it to a code without reading its prose. |
| **ARCH-R205** | Every adapter MUST answer `about` and `ready`, and `about` MUST list the upstream releases it supports, each with the digest its recordings were taken from; a service that speaks for itself MAY list none ([ARCH-R344](plugin-manifest.md)). |
| **ARCH-R206** | A filler of `media.serve` MUST answer `declared` with its byte paths, each with where the item's id sits, in its path or in a query value ([ARCH-R365](capability-contracts.md)), and the space that id is in where its question goes to its adapter ([ARCH-R366](capability-contracts.md)), the shape an id has and the paths under it that name no item, its question, sent to the upstream or to its adapter ([ARCH-R366](capability-contracts.md)), its token presentation with the query parameters and the request headers the upstream also reads a token from, each header named with letters, digits and `-` ([ARCH-R368](capability-contracts.md)), its refused paths, the query parameters on each byte path that name another item, each marked refused or asked with the shape of the item an asked one names, its location templates and its ports, and a declaration that admits a byte path without a question, or whose template host is not `{base}`, MUST be refused at install. |
| **ARCH-R207** | The core MUST give the filler of `stream.guard`, inside the envelope `apply a guard` carries (`ARCH-R303`), the media server filler's declaration unaltered and nothing added to it, except that a media server kept off the household MUST be given in its place a closed declaration that serves no bytes, asks no question and refuses every path, and MUST build every location a member is given from the declared templates. |
| **ARCH-R208** | A plugin MUST hold a recording for every case its capabilities' conformance lists, taken at the digest its adapter declares, and `lemonfiber plugin conform` MUST judge them without running anything. |
| **ARCH-R209** | Install MUST run the live conformance cases against the running adapter, and a failed case MUST keep the plugin from filling the capability and MUST be named. |
| **ARCH-R210** | No capability type MUST name a product, and a curator MUST be referred to by the media type it files. |
| **ARCH-R211** | A contract's major MUST change only when an operation is removed or its meaning changes, and the core MUST speak every major its index lists. Each release MUST commit the index it published, CI MUST refuse an index that drops an operation that index holds without moving the contract's major, and a change of meaning, which no check can tell, MUST be judged in review. Before 1.0, an operation MAY leave its major without a new one where a row of this specification names that operation and the major it leaves. The check MUST let go exactly the operations so named, and that exception MUST be gone before a release is tagged whose index no longer holds them. |
| **ARCH-R212** | An adapter's contract port MUST be published on `127.0.0.1` alone with no host port named, and the core MUST read the host port the engine gave it from the engine and MUST NOT reach an adapter at any other address. |
| **ARCH-R213** | A service that speaks a capability's contract MUST also provide that capability, and a manifest where one does not MUST be refused by name; that capability MUST be demonstrated by its contract and MUST NOT require a `[[claim]]`. A facet (`ARCH-R331`) is spoken and never provided. |
| **ARCH-R214** | Where the service filling a capability speaks that capability's contract, the core MUST ask it over the contract alone and MUST NOT reach it through an adapter of its own. |
| **ARCH-R217** | A plugin's conformance recordings MUST sit at `conformance/<capability>@<major>/<case>.json` beside its manifest, one per case of each contract it speaks, each in the recording format of `ARCH-R120` and naming the digest the manifest pins for the service its adapter `fronts`, or for the adapter itself where it fronts none ([ARCH-R344](plugin-manifest.md)), and `lemonfiber plugin conform` MUST judge each recorded answer as the core reads a live one and MUST name each case whose recording is absent, unreadable, of another request or of another digest, or carries no note of its author's, an empty `note` or one holding only the sentence `lemonfiber plugin record` writes naming its stand-ins (`ARCH-R285`), and each file under `conformance/` that answers no case an adapter of the plugin is asked; an install or update MUST refuse, and the core MUST NOT build with, a plugin any of these names, as `F14-R6` refuses a failing case. |
| **ARCH-R251** | The core MUST ask the filler of `network.egress-guard` for the forwarded port every minute while the installed guard runs or a surface shows the dashboard, at every start, the one at boot included, and after a reconnect the doctor observes; where the answer differs from the last, it MUST set it over `download.torrent` on every filler of that capability that takes `network.via` that guard, and MUST set it back to none when forwarding ends; where it could not set it, it MUST say the port was not passed rather than fail silently, and nothing MUST be mounted into the guard and no endpoint opened for it. The hosted `watch` loop MUST run that pass every minute for as long as the stack runs and the dashboard's gather MUST run the same pass at the same interval while a surface is open; after every diagnosis whose VPN check ran against a running stack the core MUST run one pass that sets the port on each client whose peer port differs from the guard's, journalled and said, and the doctor MUST NOT offer a separate repair for it. |
| **ARCH-R291** | The core MUST generate the key it issues live-stream passes with, and MUST confirm a pass only through its pass service: the lemonfiber binary of the running release, run as a service of the project with `lemonfiber pass`, holding the key read-only and answering only on the network it shares with the `stream.guard` filler (`ARCH-R312`); the key MUST NOT leave lemonfiber's own processes and the guard MUST NOT hold it, and the guard MUST ask the pass service about a pass on every request for a live stream's bytes (`D11-R13`). |
| **ARCH-R292** | A live-stream pass MUST travel in one fixed place in one spelling, held to an exact shape, and the guard MUST refuse a request carrying it anywhere else, under another spelling or in another shape. Before it asks the core, the guard MUST hold the request to the normal form it holds an item's byte route to (one canonical path, no byte the forward would re-escape, one spelling of each parameter it reads), and MUST ask about exactly the bytes it forwards. |
| **ARCH-R303** | `apply a guard` MUST carry the media server filler's declaration verbatim, where the guard reaches the media server and, where it speaks the contract, its filler's adapter, on the network the core's topology fixes (`ARCH-R244`), the one proxy address the guard trusts (`ARCH-R244`) and the pass service's address, at which it asks about a live-stream pass (`ARCH-R291`), and the SHA-256 of each key it refuses (`ARCH-R1038`), and nothing else, and `the guard it enforces` MUST answer all of it back as the guard holds it. |
| **ARCH-R304** | The filler of `stream.guard` MUST answer `403` to a request on a declared refused path no live-stream path covers ([ARCH-R444](capability-contracts.md)) without asking anything, and to a request on a byte path carrying a query parameter that path's declaration marks refused; for one carrying a parameter marked asked, it MUST ask the declared question about the item that parameter names as well as the item in the path and forward only where both answers are "may", and MUST refuse that parameter given more than once or in a shape the question cannot take. |
| **ARCH-R1045** | What a media server declares for `stream.guard` MUST refuse every path of its own first setup, which only the core asks, over the stack's network: `/Startup` and all beneath it on Jellyfin and on Emby. |
| **ARCH-R305** | Each route `apply the routes it admits` gives the filler of `request.gate` MUST hold the path segment it answers under, its upstream's address, which for a curator's route is its adapter's, the upstream's majors the stack supports, the credential the gate presents to that upstream, which for a curator's route is the request key, the SHA-256 hash of each token the gate admits on it and, on the media server's route, the SHA-256 of each certificate the media server's internal TLS port may present ([ARCH-R345](capability-contracts.md)), and the gate MUST refuse a token whose hash no applied route holds, and every call but its health with `403` while no route is applied; `the routes it admits` MUST answer each credential's SHA-256, in lower-case hexadecimal, and MUST NOT answer its value. |
| **ARCH-R306** | `watch` MUST give the filler of `archive.extract` every curator at once, in place of those it watches, and, for each curator named by the media type it files, that curator's address, its key and its download folder, the completed folder the download clients hold for the curator's category as `filed` reads it back (`ARCH-R311`), and the filler MUST hand each finished extraction back to that curator itself; `working` MUST answer what it is extracting now, and the contract MUST have no operation by which the core hands an extraction back. |
| **ARCH-R307** | `hold` MUST give the filler of `invite.decline` the media server key it acts with, the API the media server answers in as its plugin declares it (`native`), the address of its internal TLS port, from minor `2` whose locks it may take over there ([ARCH-R1037](capability-contracts.md)), and the SHA-256 of each certificate that port may present, the old and the new both while the core replaces it ([ARCH-R345](capability-contracts.md)), and `held` MUST answer that key's SHA-256, in lower-case hexadecimal, the API, the address, from minor `2` whose locks it may take over and the SHA-256 of each certificate it holds, and MUST NOT answer the key's value; `apply the invitations it may act on` MUST give it each invitation as its secret's hash, its account, the name the account was made under, when it was issued, when it lapses, its interim password encrypted under the secret, and whether that password is a one-time code, from minor `2` also that the account is to be kept (`keep`), sent only where lemonfiber did not make it, with the least length a chosen password may have, and it MUST act on no invitation the core did not apply since it started. The page an invitation's personal link opens MUST be the filler's own (`D6-R29`). It MUST NOT remove an account it was told to keep. Where the filler does not speak minor `2`, an invitation or a reset that would hand it such an account MUST be refused before anything changes, naming the plugin to update. |
| **ARCH-R358** | `request.gate@1` MUST carry `admit tokens`, replacing the token hashes one route admits and leaving every credential it holds as it is, and `record`, answering every refusal and forwarded removal after the entry the core names, each with its sequence number, when, the route, the method, the path and whether it was refused or removed, and how many entries after that one it no longer holds; the core MUST keep where it last read and MUST read the gate's record only through `record` (`C6-R25`), and MUST rotate a token through `admit tokens` (`C6-R24`). |
| **ARCH-R359** | `invite.decline@1` MUST carry `refusals`, answering each invitation declined as its token's hash, its account and when; `lapses`, answering each invitation taken back as its window closed as its token's hash, its account, the name the account was made under, when it was issued, when it was taken back and whether its account was removed, switched off or left with why; `claims` (`ARCH-R1031`); `locks` (`ARCH-R1037`); and `page`, answering the path under which the filler serves the page an invitation is answered on, with `{token}` where the token goes; the core MUST read the service's records only through `refusals`, `lapses`, `claims` and `locks` and MUST build an invitation's personal link from `page` (`D6-R29`). |
| **ARCH-R360** | The core MUST replace the media server key the filler of `request.gate` or `invite.decline` holds only over its contract, handing the replacement in `apply the routes it admits` or `hold` and proving it by the SHA-256 `the routes it admits` or `held` answers before it revokes the key it replaced, and MUST read no file and ask no route of the filler's for it; where the operator asks to see that key, the core MUST answer its own copy. |
| **ARCH-R308** | The core MUST apply the panel list to the filler of `dashboard.show` over its contract; `apply a panel list` MUST give the filler groups of entries, each a name, an icon, the name of a file in the directory the filler's `pictures` names (`ARCH-R992`), a link and a description with an optional reachability check and an optional widget, and the page's widgets; every widget, on the page or on an entry, MUST be one the core names, the page's being the machine's resources and a web search box, and none MUST read a credential (`C6-R20`); the search box MUST send a search to the address the core setting `LEMONFIBER_DASHBOARD_SEARCH` holds, or to `https://duckduckgo.com/?q=` where none is recorded, and a value of that setting that is not an absolute `https` or `http` address MUST be refused naming the setting; `the list it shows` MUST answer the list applied. |
| **ARCH-R434** | From minor `1`, `apply a panel list` of `dashboard.show@1` MUST carry `hosts`: every name the stack's network reaches one of its services by that the core gives an entry's check at, each a service's id or its network host; every entry's check the core gives MUST name a host in `hosts`, and the filler MUST NOT ask any address for a status, an entry's check or a status page's URL alike, whose host is not in `hosts`, so the dashboard reaches nothing off the stack's network for one. |
| **ARCH-R311** | `file_under` MUST hand the filler of `download.usenet` and of `download.torrent` each category and its completed folder, `/data/downloads/complete/<category>` for both, and `filed` MUST answer every category the client holds and the completed folder it files that category under; the seed MUST tell every download client its completed folders this way, through its in-process adapter where the client is an assembled part and over its contract where a plugin fills the capability, MUST read each back with `filed`, and where a client holds a folder for a category other than the one lemonfiber last filed there MUST keep it and report it drifted (`D1-R3`). |
| **ARCH-R921** | A download client of `library.curate@1` MUST, from minor `10`, take an optional `completed`, the folder lemonfiber files its category's completed downloads under, `/data/downloads/complete/<category>` (`ARCH-R311`), in `register_download_client` and `update_download_client`, and `download_clients` MUST answer it with each client the curator holds one for. The seed MUST hand it to a curator whose filler declares minor `10` or higher and MUST leave it out for any other, so an adapter naming a lower minor is handed every client as it was before. Where a client the curator holds is answered with no `completed`, or with the folder the seed last handed it there while the category's folder is now another, the seed MUST hand the folder through `update_download_client`, with the category the curator holds for that client, and MUST record it with its baseline, the operator doing nothing; where it is answered with a folder that is neither, the seed MUST keep it and report it drifted (`D1-R3`). A curator that finds a finished download where its download client reports it MUST ignore `completed`, naming it as ignored where its adapter reads a client; one that finds it through a folder of its own MUST take that folder as `completed` names it, and MUST refuse a client handed without it `unsupported`, saying that a newer lemonfiber hands the folder. |
| **ARCH-R954** | From minor `11` of `library.curate@1` every id a curator gives to what it holds of its media, a title or item, a part of one, a queue entry and a file, MUST be the curator's own id as opaque, non-empty text, in every operation that takes one and every answer that carries one: `item_history`, `item_queue`, `item_parts`, `held_title`, `search`, `remove`, `unqueue`, `grab`, `files` and `delete_files`, and the ids `library`, `find_items`, `item_parts`, `item_history`, `item_queue`, `stuck_items`, `titles`, `held_title`, `request`, `downloading`, `files`, `delete_files`, `lookup` (`held_as`) and `add` answer; a quality profile's and a custom format's id stay integers. From minor `3` of `subtitles.fetch@1` the curator's id an item names, in `fetch`, `placed`, `flag`, `forget` and `missing`, MUST be the same opaque text. The core MUST NOT read such an id for a number. It MUST read an integer an adapter declaring a lower minor answers as its decimal text and MUST ask that adapter back with the integer it answered, so an adapter naming a lower minor is asked as before; it MUST hand a subtitle finder declaring a lower minor than `3` only an id its curator answered as an integer, and a conformance case MUST post such an id as text from the minor that takes it and as an integer to an adapter declaring a lower minor. A trace MUST name each curator whose library it could not read as one the item could not be traced through, and where no curator it read holds the item while one could not be read, MUST NOT say that nobody asked for it (`D9-R10`, `D9-R15`, `N8-R9`). |
| **ARCH-R319** | `request.intake@1` MUST declare `establish`, taking an identity source as `configure_identity` does, with the credential `ARCH-R915` gives it, and answering `204` once the upstream holds an owner and answers the adapter's upstream credential, `204` where it already did, having first signed that owner in again through the source where the owner's account is one of a media server and the media server the upstream now reaches does not hold it, and a refusal as `configure_identity` is refused otherwise; the core MUST ask it each time it sets up the request service's identity, before any other operation of the contract, and `lemonfiber plugin record` MUST ask it as the contract's first case. |
| **ARCH-R1041** | Where `link_members` of `request.intake@1` names a member the upstream holds no account for, the filler MUST make one, and MUST carry over to it from an account the upstream held for them at another media server what that account may ask for, its limits and its requests still waiting, only where all of these hold: the media server the upstream now reaches does not hold that account's id, exactly one account on it has that account's name and it is the member named, and the upstream holds exactly one such account. It MUST NOT carry over any right but what an ordinary member may ask for and whether that is approved without asking, and never from an owner or an administrator. The account left behind MUST keep the requests already decided and MUST NOT be able to sign in or ask for anything. In any other case nothing MUST be carried over. |
| **ARCH-R1042** | Where another media server fills `media.serve` than before, the core MUST, once the gate and the request service reach the chosen one, revoke at each media server installed here that it left every key filed under the name of the filler of `request.gate` and under the name `minted_as` of `request.intake` answers. Where such a server cannot be asked, as while it is stopped, the core MUST say so when it moves, naming that server, those names and where a key is taken away in it, and MUST revoke them on the first seed that can ask it again. Where the household goes back to a server it left, each key the gate or the request service reaches it with MUST be a new one, and every earlier one filed under those names MUST be revoked once they reach it with the new one. Where a media server is installed on data it left behind, the first seed that can ask it MUST revoke every such key it finds there, other than the ones in use. A key there that is filed under any other name MUST NOT be touched. |
| **ARCH-R1043** | A service that provides `request.intake` MAY declare `signs_in_through`, the media servers its upstream signs a household in through, each by the name its `native` gives it; and MUST declare only what a recording of its adapter or a live run shows. A manifest MUST be refused, naming the field, where another service declares it, where the list is empty or names one twice, and where it names a media server lemonfiber knows no API of: any but `jellyfin`, `emby` and `plex`. An ask of `identity.source` by a service that declares it, or by the upstream such a service fronts, counts as unfilled where what fills it answers in none of them, and its wiring stays as it is: where a choice of what fills `identity.source` or `request.intake` would bring that about, the rehearsal MUST say so before anything else it says, naming both, that nobody in the household can ask for anything after it, and each other installed request service and media server that would fit, save the one the choice replaces; MUST carry it in the offer and in the answer beside what the choice leaves unfilled (`F4-R11`), so an offer made before that changed holds no longer; and MUST NOT refuse the choice. Once made, the seed reports it as `D1-R33` says. It MUST NOT be said where the request service is in none of the forms the household runs, nor of a choice that does not bring it about. Where the request service declares no list, the rehearsal MUST say that it is not known whether the household can sign in. |
| **ARCH-R320** | An operation of `library.curate@1` that takes a kind of media MUST publish one conformance case per media type it takes, named `<operation>-answers-<media type>`, and an adapter MUST be asked and judged on exactly the cases of the media types its upstream's `media_types` names. |
| **ARCH-R321** | `register_download_client` MUST save the client it is handed, and its conformance case MUST name the client's protocol as the native API of the download filler the bundle ships, `sabnzbd`; while it records a curator, `lemonfiber plugin record` MUST answer at the host the case names, reachable from the upstream's container alone, the queries a curator tests a SABnzbd client with, and nothing more. |
| **ARCH-R445** | `library.curate@1` MUST declare `forget_download_client` from minor `5`, taking the id a curator gave a download client as `download_clients` answers it and answering `204` once the curator holds no client by that id, where it held none already too; its conformance case MUST ask it for an id the curator holds no client by. The seed MUST keep, with its baseline, each download client it creates in a curator, by the id the curator gave it and the host and port it was made for. On every seed that is not a rehearsal, the core MUST ask `forget_download_client` of a curator for each client it kept there that the curator still answers in `download_clients` at the host and port it was made for, where no service filling a download ask of that curator answers as its filler declares, and for no other client; it MUST report each one taken back `taken-back` and let its record of it go, MUST report one a rehearsal would take back `would-take-back` and take none back, MUST take nothing back from a curator that does not answer `download_clients`, MUST report a curator answering `unsupported` as `skipped` with a warning naming the client left in it, MUST report any other refusal as that wiring failed with what the curator said, and MUST NOT stop the seed for any refusal of it. |
| **ARCH-R326** | A conformance case that hands the upstream an identity source MUST name its protocol as `jellyfin`, and one that hands it a curator MUST name the curator of series; while it records, `lemonfiber plugin record` MUST answer at each host and port the cases name, each party on a port of its own, reachable from the upstream's container alone, in that party's native API: for the identity source, the sign-in of the owner the case names, a key made and listed under the name it was asked to make one for, what server it is, and a list of accounts holding that owner and the member the cases link; for the curator, the queries an upstream tests a curator with before it saves one, its release in every answer; and nothing more. |
| **ARCH-R327** | Each operation whose answer holds a credential the upstream issues MUST name every place its answer holds one as a JSON pointer, `""` where the whole answer is one, its contract document MUST publish them as `x-lemonfiber-secret`, and `lemonfiber plugin record` MUST scrub the value at each as a credential its run read (`ARCH-R297`). |
| **ARCH-R365** | A byte path in a `media.serve` declaration MAY name, in place of an item group in its path pattern, a query parameter and a pattern holding one group named `item` that finds the item in that parameter's value; the filler of `stream.guard` MUST read that value percent-decoded once, MUST answer `403` to a request on that path carrying the parameter more than once, under another spelling or not at all, or with a value the pattern does not match whole or that still holds a `%`, and MUST otherwise ask the declared question about the item the group holds as it asks about an item in a path. |
| **ARCH-R366** | A `media.serve` declaration's question addressed to its adapter MUST be `GET /lemonfiber/media.serve/v1/may?space={space}&item={item}`, each of its byte paths MUST then name `space`, the kind of id its item is, as lowercase letters, digits and `-`, at most 32 characters, and a byte path of a declaration whose question goes to the upstream MUST NOT name one, a declaration breaking either refused at install; the filler of `stream.guard` MUST send it about each item a request on a byte path names, with that byte path's space, carrying the member's token as the declaration presents it to the upstream and no other credential; and the adapter MUST answer it without the plugin's key, only by asking its upstream with that token and never with a credential of its own, MUST answer `404` to a space it does not know, MUST answer `401` where no token came or its upstream refuses it, MUST answer `502` where its upstream cannot be asked, which the filler of `stream.guard` MUST treat as a refusal, and MUST answer nothing else on that path. |
| **ARCH-R368** | The filler of `stream.guard` MUST read a member's token from every place the declaration names the upstream reading one from: the bearer header, the header the token is presented in, each query parameter and each request header the declaration names; MUST answer `403` to a request carrying different tokens in two of those places, a token in one of them more than once or under another spelling, or one not of the declared shape, the same token byte for byte in several of them being one token; MUST answer `403` on every path, asking and forwarding nothing, to a request whose `Authorization` header names the bearer scheme, in any case and after any leading space, with anything but one space and a token of the declared shape after it; MUST, on a byte path whose question goes to the upstream, read a value in the header the token is presented in that neither its template nor a declared field (`ARCH-R1039`) holds as no token there, because that question carries the request's own headers and so asks as whoever the upstream will act as, and MUST refuse such a value on a byte path whose question goes to the adapter; MUST carry the token it read into the question as the declaration presents it; and MUST NOT strip a token from a request it passes on. |
| **ARCH-R369** | `media.serve@1` MUST declare `furnish`, taking each media type the stack files with the folder the media server reads it at beneath the data root's `media/<type>`, adding a library for each type whose folder exists and that no library reads, never renaming, re-pointing or removing a library, and answering for each type whether a library now reads it, a type the media server does not take answered not held; the core MUST ask it at install's first run and on every seed once `owner.claim` answers `Ours` ([ADR-0057](../../00-overview/decisions/0057-plex-serves-the-household-without-handing-out-its-owners-token.md)). |
| **ARCH-R1052** | A library an adapter adds when asked `furnish` MUST be one its media server watches for changes on disk, so what a curator imports is found without anybody asking, save the first title in a folder that held nothing: a media server may leave such a folder unwatched until it has looked at it, so nothing MAY promise that title sooner than its next scheduled look (`ARCH-R1053`). An adapter MUST ask for that where the server takes it for one library, and where the server takes it only for all of them MUST turn it on, limited to the folder that changed where the server offers that, only when it adds the first library the server holds. It MUST leave watching as it is for every library it did not add. Where the media server cannot watch a folder at all, this requirement asks nothing of it, and its schedule (`ARCH-R1053`) is what finds a title. |
| **ARCH-R1053** | A media server whose library lemonfiber's plugin sets and that can look on a schedule MUST be given a schedule of every 12 hours, or, where it cannot watch a folder, the most frequent one it offers that looks no more than once an hour, since a disk that passes on no changes is otherwise read only at its next start. |
| **ARCH-R463** | The media types the core hands `furnish` MUST be those the stack's curators file together with those the service filling `media.serve` declares in its own `media_types`, each one of the manifest's media types and once; the core MUST make the folder beneath the data root's `media/<type>` for each before asking, so a media server whose media no curator files is furnished a library for each type it serves. It MUST put no file in such a folder, so that a folder holding nothing still reads as empty to a curator that checks for a disk that is not mounted. |
| **ARCH-R466** | `TitleKind` MUST take `audiobooks` and `podcasts` beside `tv`, `movies`, `music` and `books`, each written as the manifest's media type it names; `has_item` of `media.serve@1` MUST take them from minor `6`, keeping its own case and adding at that minor a case for each kind but `movies`, asked of a media server declaring that kind's media type; a media server MUST answer `has_item` for audiobooks or podcasts from its own audiobook or podcast library; a curator MUST refuse either as unsupported, and no operation of `library.curate@1` publishes a case for them. |
| **ARCH-R472** | `TitleKind` MUST take `comics` beside the kinds `ARCH-R466` names, written as the manifest's media type `comics`; `has_item` of `media.serve@1` MUST take it from minor `7`, adding at that minor the case `has_item-answers-comics`, asked of a media server declaring `comics`; a media server MUST answer `has_item` for comics from its own comic library; a curator MUST refuse comics as unsupported, and no operation of `library.curate@1` publishes a case for it. |
| **ARCH-R370** | On a media server whose accounts plex.tv holds, a `media.serve` key for an app MUST be a managed account in the Plex Home of the account that claimed the server, named for the app and shared every library: `mint` creating it and answering its account token once, `filed_as` and `dated` reading the Home's accounts named for the app, `answers_to` asking the server with the token, and `revoke` removing the account. |
| **ARCH-R371** | `identity.source` over a Plex media server MUST read the household as the Home accounts of the account that claimed it and the plex.tv accounts its libraries are shared with, never the request service's own account; an invitation MUST share the libraries with the plex.tv account it names, and taking it back or withdrawing a member MUST remove that share, or the Home account where the member is one. |
| **ARCH-R373** | `media.serve@1` MUST declare `astray`, taking an app's name and answering each key or account the media server holds under that name that its filler did not make or no longer records, by its id, the name it is held under and where in the media server it is removed, never its secret; nothing MUST act on what it answers. The doctor MUST ask it for every app the core mints a key for, on every run, and MUST report each it answers, saying in plain words that the media server holds it, that lemonfiber did not make it or no longer knows it and leaves it alone, and where in the media server to remove it; it MUST report nothing where `astray` answers none, and MUST say so where a filler answers it `unsupported`. |
| **ARCH-R375** | Every operation of a contract major MUST carry the minor it was added at, `0` for those the major was published with; conformance MUST hold a speaker to a recording for every case of every operation at or below the highest minor among the operations its recordings answer, and MUST pass a case of an operation above that minor as answered `not-known`, and MUST refuse a recording that answers `not-known` for an operation at or below the minor the speaker names; a speaker that knows an operation MUST name a minor that holds it, save one it answers ahead, and conformance MUST refuse a recording that answers `unsupported` for an operation above the minor the speaker names; the adapter kit MUST answer an operation it does not know, of a capability and major it speaks, `not-known`, and never `unsupported` or `unknown-operation`, and MUST answer the same to an operation above the minor the speaker names, whatever the adapter's own code would answer, so that such a speaker counts as one that does not know it; an adapter MAY name in its own declaration, one by one, operations it answers ahead of that minor, which the kit MUST let through; those MUST NOT stand in what the speaker states, and MUST NOT be named so any more once its minor holds them; `unsupported` MUST say that the operation is known and not offered. |
| **ARCH-R376** | An adapter speaking a contract that publishes a conformance case per media type MUST front an upstream whose `media_types` names at least one media type, and where the adapter declares `media_types` of its own they MUST be the upstream's; a manifest that does not MUST be refused naming the upstream `[[service]]` and the `media_types` to declare on it, and `lemonfiber plugin record`, `plugin conform` and `plugin record --check` MUST each refuse it. |
| **ARCH-R377** | `identity.source@1` MUST declare `sign_in_by_code` and `signed_by_code` at minor `1`: the first taking a device and answering a code issued by the outside service that holds the source's accounts, with the code's id, where the member approves it and when it lapses; the second taking that id and answering the member the code proved, with a token, only once it is approved and the account is one `household` answers, and nothing while it waits, once it lapses or for an account that is no member. A source whose accounts an outside service holds MUST answer `whoever` `unsupported`, and its `standing` MUST ask that service with the token and read the account in the household again; no member's password MUST pass through lemonfiber or the adapter. A source that holds its accounts itself MUST answer both `unsupported`. Over Plex, the code is a plex.tv PIN approved at `plex.tv/link`. The core MUST keep the id `sign_in_by_code` answers bound to the session or the device that asked for the code, MUST ask `signed_by_code` with it for that session or device alone and hand it to no other caller, MUST log it nowhere, and MUST let it go after the first exchange that answers a member or once the code lapses. The core MUST limit the codes asked for per source a caller cannot choose, the authenticated session where there is one and the client's network address otherwise, to a number waiting at once and a number asked for in a period, each a setting, refusing past either while every other source is still issued codes; an adapter MUST NOT let codes asked for under device ids a caller chooses push out another device's waiting code, and MUST refuse a new code while as many wait as it holds. |
| **ARCH-R1028** | `identity.source@1` MUST declare `opens_without_password` at minor `2`: taking one account's id, and answering `opens` where signing in to it without a password opened a session, `asks` where that was refused, or `untried` with why. The adapter MUST tell it by signing in once, as a device of its own that is the same each time, and never by what the server reports of the account. It MUST answer `untried`, without trying, for an account that is switched off or locked, that is not there, whose sign-in the server hands to anything but its own passwords, whose limit of wrong passwords is one, or whose count or limit does not read as a number it knows; and `untried` where the answer was neither. Why MUST tell apart an account that is off, one that is locked, one closed so that no password opens it, and one whose sign-in an outside service answers, the last with the name the server has for that service. A limit that means no limit, or that means the server's own, is a number it knows. A session the try opens MUST be ended at once, and its token MUST NOT be logged, answered or kept. The try MUST NOT lock the account and MUST leave its count of wrong passwords as it was. Where the count is above zero the adapter MUST lower it by one before the try, which a refusal then makes right again without another write; where it was zero, or where the sign-in opened and the server put the count back to zero, the adapter MUST put the number back afterwards. Before each write it MUST read the account again and MUST change the count alone; it MUST write nothing to an account that is switched off or locked by then, but where the count it lowered itself has to go back. A wrong password somebody else typed meanwhile MUST stay counted, but for one that falls between that reading and the write, since these servers take the whole policy or none of it. Before it changes anything the adapter MUST note the account and its count in a file beneath its configuration directory, readable by its user alone, and MUST let the note go once the count stands. Where the note cannot be written it MUST answer `untried`. A note it finds when it starts, or before a next try, MUST be settled first: the count put back to the number noted where the account is still there and was not locked since, and nothing else of it. Where the account is gone or was locked since, the note MUST go with nothing written. While that has not succeeded it MUST try nobody and MUST answer `untried`, saying so. From the same minor `suspend` MUST also put the account's count of wrong passwords at none, also where the account is switched off already, and MUST let a note of a try on that account go before it does, so that nothing that ends a lock lets the account in again. A try that opens leaves the mark of a sign-in on the account, which cannot be taken off. A caller MUST NOT ask it of an account whose invitation from lemonfiber nobody took up yet, MUST NOT ask it while it rehearses, and MUST take `untried` as not known. A source whose accounts an outside service holds MUST answer `unsupported`. |
| **ARCH-R1029** | An adapter MUST answer `startup_completed` only from what the server itself says or keeps. Where what answers is a page shown while the server starts, or an answer that does not say whether the first run is done, the adapter MUST answer `unavailable`. |
| **ARCH-R1030** | `identity.source@1` MUST carry, from minor `3`, `invite` with the password the account starts with, and `reset`, taking an account, a password and whether the account is owed the administrator's right, which MUST leave the account with that password and, where it is owed that right, as an administrator, every earlier password refused and every session of the account at the media server ended. It MUST refuse, changing nothing, an account that is an administrator without its being owed the right. Where the media server ignores a password given with a new account, the adapter MUST set it in its next call and MUST take the account back where that fails. `claim` and `unclaim` MUST leave `identity.source@1` without a new major (`ARCH-R211`). A source whose accounts an outside service holds MUST answer `reset` `unsupported`. On Jellyfin the provider that refuses every password answers a change of password and makes none. So `reset` MUST move an account under it to the server's own password provider, and MUST switch the account off in that same write, with or without a record of what signed it in before. It MUST set the password while the account is off, MUST switch it on only once the server took the password, and MUST then prove it by a sign-in that it ends again; where that sign-in is refused, it MUST switch the account off again and fail. Cut off at any step, the account MUST be left off or with the new password, never open without one, and the same `reset` again MUST finish it. Jellyfin switches no administrator off. So for an administrator `reset` MUST first take that right away, MUST go on only once the media server did, and MUST give it back as the last step, after the new password is proven. Where the media server refuses to take it away, `reset` MUST change nothing and MUST say so. A media server that sets an administrator's password in one step MUST NOT have the right taken away. An account an outside provider signs in MUST be left with that provider and answered as one whose password is not kept at the media server. Where a hold on the account is recorded, the core MUST lift it with `unhold` first, so that `reset` meets the provider that is the account's own. An account's `claimed` MUST say only whether it has a password, or is signed in by a provider that is not the server's own, or that the media server does not say; a provider set to end a one-time code or to hold a lock MUST NOT count as one. From the same minor it MUST also carry `unhold`, taking an account and what a hold on it set aside as `locks` answers it (`ARCH-R1037`), which puts that sign-in provider and that number of wrong passwords allowed back on an account no password opens, and changes nothing else. It MUST refuse a provider that takes no password or that the media server does not name, MUST change nothing on an account that is not held, and MUST NOT choose a provider itself. From the same minor it MUST also carry `passwords_changed`, taking a moment and answering each account whose password the media server's own record says was changed since, with when, and whether that record reaches back to before that moment. It MUST read the record whole or fail, and MUST answer `unsupported` where the record does not say whose password was changed. The core MUST NOT take a failure, or a record that does not reach back, for nobody having changed a password. From minor 4 each account MUST say in `locks` after how many wrong passwords the media server locks it, or that it never does, or that it never does and no number makes it. An adapter MUST say so where the media server locks by a rule of its own and keeps no number per account, and MUST leave `locks` out where it does not know and while the account is held closed after a lock or a one-time code, whose number is set aside for that while. `lock_after`, taking an account and a number of at least one, MUST have the media server lock an account it never locks after that many, MUST put its count of wrong passwords at none in the same write, so that the ones counted before do not lock it at the next, and MUST change nothing else of it. It MUST read the account again just before that write. An account that has a number already MUST keep it, and be answered as done. An account that is held closed MUST be refused, saying so, with nothing changed. A media server that keeps no number per account or does not lock by it, and a source whose accounts an outside service holds, MUST answer `unsupported`. |
| **ARCH-R1073** | `identity.source@1` MUST carry for each account, from minor `4`, `taken_out`, what `withdraw` does to that account where it is held: `deleted`, `kept` where only its access ends, or `not-known`. An adapter MUST answer `deleted` or `kept` only where the service's own documentation or a recorded call shows it for that kind of account, and `not-known` otherwise; an account answered without the field MUST be read as `not-known`. The `removal` envelope (`D6-R18`) and `GET /api/household` MUST carry it. |
| **ARCH-R1111** | `identity.source@1` MUST carry, from minor `5`, the refusal `closed` and the operation `never_lock`. An adapter that fills it MUST refuse as `closed`, on every operation it signs in for, those of `media.serve` among them, what it cannot do because the account it signs in with is locked or switched off; it MUST refuse `whoever` so where the account asked about is, and `replace_admin_password` only where nothing was changed yet. It MUST say which of the two where the server tells them apart, until when where the server itself gives an end, and who opens the account and where. It MUST NOT answer `closed` where the server only says that it refused the password, and a filler of any other capability MUST NOT answer it. Somebody signing in to an account that is `closed` MUST be told no more than that the name or the password was not recognised (`N3-R18`). `never_lock` MUST take one account's id, take the limit of wrong passwords off that account and forget those counted, in one write, and change nothing else of it, whether it is switched on among that; where the account has no limit it MUST write nothing. It MUST refuse an account that does not administer the server, and MUST answer `unsupported` where the server keeps no such limit per account. |
| **ARCH-R1031** | `invite.decline@1` MUST carry, from minor `1`, `claim`, taking an invitation's secret and a chosen password and answering that it was claimed, that it was used already, that it is not open, that the password is too short with the least length, or that the media server did not answer and nothing changed; from minor `3` also `claimed-not-alone`, claimed while a device signed in with the password from before may still be; `not-certain`, where it could not be made certain whether the password was set, and the invitation stays open; and `earlier`, where the password was not set because one chosen with this invitation before is the one that counts; and `claims`, answering each claim as its secret's hash, its account, the name, when, whether it came from the page or over the contract, and whether it was begun or finished, and each one-time code used with its account and when. The filler MUST write that a claim was begun before it changes the account, MUST make one claim at a time, MUST answer `claims` without asking the media server, and MUST log neither a secret nor a password. After `not-certain` the filler MUST go on trying the password itself and MUST begin no try later than five minutes after that answer, by a clock nobody sets. It MUST hold the password in memory alone, only until the last of those tries has ended, and where another is typed meanwhile only the newest. |
| **ARCH-R1075** | From minor `2` of `invite.decline@1`, a filler MUST take invitations handed over without `claimed`, which says how the media server tells a claimed account. A filler below it is always handed that field. The core MUST go on handing it over for as long as the decline service the bundle pins speaks a minor below `2`. Each invitation MUST carry its interim password, encrypted as `ARCH-R1032` has it. |
| **ARCH-R1113** | `invite.decline@1` MUST carry, from minor `3`, `reaches`, taking nothing and answering how the filler stands with the media server it was handed: `answered` where that server answered and took the key the filler holds, `refused` where it answered and did not take it, `silent` where it did not answer, and `unheld` where the filler was handed no key or no server yet. The filler MUST tell it by asking that server one thing with that key when it is asked, MUST sign in to nothing and change nothing for it, and MUST NOT answer from what it found earlier. |
| **ARCH-R1032** | An interim password MUST be handed to the filler of `invite.decline` only encrypted with an authenticated cipher under a key derived from the invitation's secret with HKDF-SHA-256 and bound to the account and the issue time, so that it opens for no other invitation. The core and the filler MUST NOT keep the secret. |
| **ARCH-R1033** | The filler of `invite.decline` MUST write back an account's policy whole, changed in no field but these: switched off (`D6-R16`, `D6-R21`), and switched on only for an account the media server locked itself (`D6-R38`); and, to end a one-time code, to lift that ending for a claim, to keep wrong passwords from standing in a claim's way, or to hold and lift a lock (`D6-R32`, `D6-R33`, `D6-R38`), the sign-in provider, the wrong passwords allowed and those counted on Jellyfin, or, for the first three, the lockout date on Emby. On Emby it MUST NOT write an account switched on, whatever the server's log or lockout date says: an account that is switched off is locked there too after enough wrong passwords. It MUST act on the media server that fills `identity.source`, whether that answers in Jellyfin's API or Emby's. The core MUST put it on one network with that server and with no other media server, following whichever server fills `identity.source` also where the bundle names another, and on no such network where a host outside the stack holds the accounts (`D6-R43`). It MUST, whenever another server fills `identity.source`, move it to that server's network, hand it a key and the address of that server and withdraw its key at the one before, and MUST name a key it could not withdraw, with the server it was left at and how to remove it there by hand. The doctor MUST go on naming that key until it is seen to be gone or the operator says it is, with `lemonfiber doctor --accept`. The doctor MUST ask that same server about the service's key, and MUST NOT say there is no media server to ask while one fills `identity.source`. The core MUST say of a service it could not hand them to that invitations cannot be answered or taken back. |
| **ARCH-R1034** | The core MUST keep `accesses.json` beside its invitations: when it last read the filler's `claims`, and by account id the account's name, its last claim with when, by which way (`page`, `app` or `media-server`) and whether it was begun or finished, its last one-time code used with when, its last reset with when, and the doctor's last try without a password (`D6-R36`) with when, what it answered, and the last sign-in and last activity read before it. It MUST write a reset before it touches the password, and MUST read `claims` at every reading of the household, at every invitation and reset, and before it stops the stack. A file it cannot read MUST NOT be taken for an empty one. A restore MUST keep this machine's record and take the backup's only where this machine keeps none. Before it resets an administrator the core MUST write there, by account id, that the account is owed that right and since when, and MUST NOT reset it where that cannot be written or the file cannot be read. It MUST ask `reset` for the right for every account that is owed it, whatever the media server says the account is at that moment, and MUST take the note away only once the reset answered that it finished, or, outside a reset, once the media server answers that the account is an administrator: a reset cut off before the right was taken away, or on a media server that sets the password in one step, owes nothing any more. Where the note cannot be written, the refusal MUST say that nothing was changed. The doctor MUST name each account that is owed the right and that the media server says is no administrator, since when, with `lemonfiber reissue <name>`. |
| **ARCH-R1035** | `request.intake@1` MUST carry, from minor `4`, `end_sessions`, which makes the request service forget every session, everybody's, from its next start on, and is asked while the service stands stopped. A filler MUST refuse it, changing nothing, while its service still answers and where what it would change cannot be read or is not what it expects, MUST change nothing but what holds the sessions, and MUST answer `unsupported` where it cannot do it. The core MUST ask it only for a reset of a lost device (`D6-R37`), after the password is changed, and for a restore that brings back sessions from before a reset. It MUST say before that is agreed to that the request service is away for a moment and that everybody signs in there again; MUST stop the service before it asks and start it again whatever was answered, except one that stood stopped before, which stays so; and MUST say that everybody is signed out there only where the filler answered and the service has answered since that start. Otherwise it MUST say that it is not known, and what to do. |
| **ARCH-R1040** | `request.intake@1` MUST declare `may_ask` from minor `4`, taking one member and answering, without writing anything, what `hold_requests` would take from them now, in the shape `hold_requests` answers, and nothing taken for an owner, a member already held back and an account the service does not hold. An adapter that cannot read it MUST answer `unsupported`. |
| **ARCH-R1046** | `request.intake@1` MUST declare `owned` from minor `4`, answering whether the upstream has an owner, read from what the upstream answers without any key, so that a refused key is never taken for a part nobody owns. An adapter that cannot tell MUST answer `unsupported`, which closes nothing. |
| **ARCH-R1056** | `request.intake@1` MUST declare `owner_due` from minor `4`, taking an identity source without a credential and answering whether the service's owner has yet to sign in through it, so that `establish` needs their name and password. It MUST sign nobody in. An adapter that cannot say MUST answer `unsupported`. |
| **ARCH-R1051** | `request.intake@1` MUST declare `follow_arrivals` from minor `4`, taking the targets the core registered itself and `heard`, the names of what it switched on that the core has said already, and answering what it switched on, and what it left as it was with why, and MUST name there anything else it switched on to put the upstream right; it MUST forget only the names in `heard`, MUST go on naming the others at each call, and MUST ignore a name it did not give out, without refusing the call. The adapter MUST have the upstream look in each library of films or of series at the media server it reaches, and scan each target it was given; MUST switch on only a library it has not seen before, keeping which it has seen for each media server apart, by the identity that server gives itself, so that one the operator switched off stays off and one of another media server never counts as seen; MUST have the upstream go through a whole library once as it switches that library on, and not again on a later call; and MUST NOT change a target it was not given or a library of anything else. Where what it has seen of a media server is lost while the upstream already lists libraries of that server, it MUST switch none of them on and say so. An adapter whose upstream needs none of it MUST answer that nothing was switched on. |
| **ARCH-R1037** | `invite.decline@1` MUST carry, from minor `1`, `locks`, answering each account the media server locked for wrong passwords as its id, its name, when it was locked, until when no password opens it, and how it stands: `held`, `lifted`, `left-off` where somebody switched it off meanwhile, or `not-told` with why it could not be told; for one that is `held` also what it set aside, the sign-in provider and the wrong passwords allowed; and answering `unsupported` where the media server lifts its own lock. The filler MUST record a lock, with the fields it sets aside, before it writes the account's policy, MUST finish a lock it finds in that record after a restart, MUST answer `locks` without asking the media server, and MUST keep each lock for 30 days. It MUST NOT need the core, nor an invitation, to take over or lift one. It MUST look for locks every ten seconds, also while the media server does not answer, with at least a second between the end of one look and the start of the next and one question out at a time, asking only for lock entries, from a moment it moves on by itself and that is never more than two hours back while the media server answers, and meeting none twice, and MUST answer with `locks` since when it could not look. It MUST answer with each lock since when the media server has refused to let that account be read or written, MUST go on with every other account meanwhile, MUST answer each entry of the server's log about a lock that it could not read, and MUST answer as `not-told` each account no password opens for which nothing records why, which it MUST NOT open. From minor `2` the core MUST tell it whose locks it may take over: everybody's, or those of the accounts it names. It MUST leave a lock of any other account as it is and write nothing to that account, MUST finish a hold that stands even where its account is named no longer, and the core MUST name nobody where it cannot read its own record. A media server lemonfiber does not run MUST NOT be connected where the filler does not speak that minor. |
| **ARCH-R1038** | From minor `1` of `stream.guard@1`, `apply a guard` MUST carry the SHA-256 of each key lemonfiber made at the media server for the fillers of `invite.decline` and `request.gate`, and the filler MUST answer `403`, asking and forwarding nothing, to every request on any of its household ports that carries one of those keys anywhere in its target or in any header, as it came or with percent-encoding undone. It MUST compare in constant time, MUST NOT be handed a key itself, and MUST treat every other token as it did. The core MUST hand it a new key's SHA-256 before it hands that key to the service, a change of the media server's filler included, and MUST stop the change and say so where a filler lemonfiber manages cannot be told. It MUST remember the SHA-256 of every key it made at a media server, also once the key is revoked, and MUST name each of them to the filler, since a restored backup makes a revoked key valid again. It MAY let go of the oldest above a published bound, first of those no media server lists, and MUST say so when it does; the filler MUST look for at least that many. A restore that puts back a filler lemonfiber manages MUST leave it holding nothing to enforce, whatever the archive holds, so that it lets nobody in until the guard is applied again, and MUST say so with the command that applies it. The filler's plugin MUST declare the file it keeps the guard in as `rebuilt`. The first start after a restore that finds the filler running, and a seed, MUST `apply` the guard again; where a start cannot, it MUST say so with the command that does, `status` and the doctor MUST say it for as long as it lasts, and the next start MUST try again. A filler the operator marked as unmanaged (`F1-R7`) MUST be told nothing, a backup MUST hold what it keeps (`ARCH-R338`), a restore MUST take nothing of its state away and MUST say that lemonfiber did not touch it, and that it lets nobody in where the archive holds no guard for it, and a seed and a key's replacement MUST go on; the seed, the replacement and the doctor MUST say that this guard was not told, that the key works through it unless its operator has it refuse the key, and the key's SHA-256, never the key. A filler that declares minor `0` MUST be handed neither the keys' SHA-256 nor a declared field, a key's change MUST go on without it, and the doctor MUST say that it does not refuse lemonfiber's own keys. From the same minor `tried` MUST answer each such try as the key's SHA-256, the address it came from, when it was first and last made and how often, at most 100 of them with the newest kept; the filler MUST write that record at most once a minute, and MUST NOT keep, answer or log a key or any other token. The doctor MUST name each try, say which service's key it is and name the command that replaces it, and MUST say that a use of a key inside the stack's networks or on this machine is not seen. |
| **ARCH-R1039** | From minor `10` of `media.serve@1` a declaration MUST name every place its upstream reads a token from, each held to the recordings of the pinned release, and MAY name one as a field of a header: the header, the schemes it is read under and the field. Jellyfin's MUST name the `Token` field of `Authorization` and of `X-Emby-Authorization`, the headers `X-Emby-Token` and `X-MediaBrowser-Token`, and the parameters `ApiKey` and `api_key`; Emby's MUST name `X-Emby-Authorization` among its own. The filler of `stream.guard` MUST read a declared field as the upstream does, quoted or not and percent-decoded once, MUST answer `403` where a header names that field more than once, and MUST hold the token it finds there against every other place as `ARCH-R368` says. An empty field, or one whose value is not of the token's shape, MUST be read as no token on a path that asks no question, so that a client signing in is not turned away, and MUST be refused beside a token in another place and on a byte path. |
| **ARCH-R378** | `identity.source` over Plex MUST answer `ratings` with the certificates Plex's libraries hold, each at the age the plugin's own table holds it at for the country `country` answers, and with none where that table does not hold the country, so the core names its own mapping and says in the answer that it is lemonfiber's; `country` with the country of the plex.tv account that claimed the server; `allow` and `claimable` by writing, on a share, the libraries and a content-rating filter admitting only the certificates at or under the age limit where unrated content is held back or refusing those above it where it is let through, and on a Home account the libraries and the restriction profile nearest at or under the age limit; `suspend` by keeping the share or Home account open to no library until `allow` opens them; `sessions` with the account's sessions the server lists as playing; `startup_completed` with whether the server is claimed; `signs_devices_in` with true; and `create_admin` and `replace_admin_password` `unsupported`. |
| **ARCH-R379** | An identity source `request.intake`'s `establish` and `configure_identity` carry MUST take its credential as optional. Where Plex is the media server it MUST name the protocol `plex`, the request gate's Plex route, served at a bare host and port, as where it is, and as its credential the key the request service's owner signs in with: the request service's own managed account token in `managed` mode, the gate token in `fronted` mode, and none in `owner` mode, where `establish` MUST answer `204` once the operator's own sign-in has made the owner and MUST be refused naming that sign-in until then; a filler MUST sign its upstream in with the key and then point it at the route. `link_members` MUST import the members plex.tv lists on the owner by their Plex ids and MUST answer `unsupported` where the request service then holds none of them by Plex id; `member_for` and `requesting` MUST find a member by their Plex id and answer none for one it holds no account for, for whom the core MUST ask as the request service's owner. Over Plex, `media_server_link` MUST answer the route with an empty key, and `link_media_server` MUST write the route's host, port and encryption and MUST refuse a key or a path, naming that the request service reaches Plex with its owner's token. |
| **ARCH-R423** | `request.intake@1`'s `ask` MUST take its member as optional, and a filler MUST file an ask carrying none as the account its own credential is, the request service's owner. Where the core asks for a member the request service holds no account for (`ARCH-R379`), it MUST ask carrying none, MUST keep the request's id beside that member's id at the media server, MUST count each such request toward that member's allowance as an ask of their own, and, for a member whose asks wait for approval, MUST file nothing at once but keep the ask itself on the household's list of asks waiting for approval, among the others (`D7-R16`) and named there by a reference it keeps as `tv-<n>` or `movies-<n>`, filing it as the owner only once it is approved, and filing nothing where it is declined or expires. Another such ask for a title the core already keeps a waiting ask for MUST join that ask rather than be kept apart: the core MUST keep each member on it with the seasons they asked for and what it counts toward their allowance, MUST answer each as waiting for approval without naming any other member on it, MUST file it once where it is approved, for every season any member on it asked for, keeping the request beside each of them, and MUST close it for every member on it, each told on their own line of the household list, where it is declined or expires. Where a member asks for a title, or seasons of it, that only another member's request the request service holds waiting for approval asks for, the core MUST NOT answer it as on its way: it MUST keep the ask beside that request, by the member's id, the request's id and the seasons, MUST answer it as waiting for approval without naming who made that request, and MUST count it toward the member's allowance on top of what the request service counts while it waits. Where that request is approved, the core MUST keep it beside the member as theirs too; where it is declined or gone, the core MUST ask for the member's own on its next reading of the household or expiry run, as any ask of theirs is asked, and where that cannot be asked MUST list the member's ask as declined with why. The operator's line for that request MUST name each member kept beside it. |
| **ARCH-R961** | For a member whose asks wait for approval, the core MUST file nothing at the request service when they ask, whatever account it holds for them: it MUST keep the ask itself on the household's list of asks waiting for approval, joined, counted, named, approved, declined and expired as `ARCH-R423` keeps an ask for a member the request service holds no account for, and MUST file it as the request service's owner, keeping the request beside the member, only once the operator approves it. The core MUST NOT rely on any request service's own approval rules to hold an ask back. The ask of a member whose asks arrive without approval MUST be filed at once, as their own account where the request service holds one and as `ARCH-R423` says where it holds none. |
| **ARCH-R424** | An identity source `request.intake`'s `establish` and `configure_identity` carry MUST carry `members_sign_in`, whether the request service's own page offers members sign-in through the identity source; where Plex is the media server the core MUST carry it false in `managed` and true in `owner` and `fronted` (`D1-R28`). A filler MUST set its page to offer that sign-in exactly where it is true, on every call, and MUST still sign its owner in with the credential carried where it is false. |
| **ARCH-R380** | Where Plex is the media server, `apply the routes it admits` MUST give the filler of `request.gate` one Plex route in place of the media server's route. The gate MUST answer it in Plex's own API at port `32400`, with no path segment. It MUST hold the request service's own managed account token as its credential (`ARCH-R370`), the SHA-256 of each certificate Plex's internal TLS port may present, and the `PLEX_LINK_MODE` (`C6-R26`). In `managed` it MUST hold that token's hash as the one token admitted. In `owner` it MUST hold the plex.tv account id `claimed_by` answers (`ARCH-R382`). In `fronted` it MUST hold the gate token's hash, the request service's own account as `account` answers it (`ARCH-R381`), each household member as its plex.tv id and its name, as `identity.source`'s `household` answers them, and the server's name and identifier as `listed_as` answers them (`ARCH-R384`); the gate MUST answer each member with this server's identifier. The core MUST hand the gate the route kind for the API the media server declares as its `native`, among those the gate's ask names (`ARCH-R253`): the Plex route where it declares `plex`, the Emby route where it declares `emby` (`ARCH-R387`), and the Jellyfin route where it declares `jellyfin`. The core MUST apply it on every seed. |
| **ARCH-R381** | `media.serve@1` MUST declare `account` from minor `2`, answering, for a key filed under an app, that app's account as the outside service holding the media server's accounts knows it: on Plex, the managed account's plex.tv id, uuid, user name and title. It MUST answer `unsupported` on a server whose accounts no outside service holds, and MUST NOT answer a token. |
| **ARCH-R383** | In `fronted` mode the core MUST resolve `plex.tv` and `discover.provider.plex.tv` to the request gate for the request service alone, as network aliases of the gate on the network the two share, written into the project in that mode only. It MUST make a certificate authority for the gate alone, and a certificate signed by it naming only those two hosts. It MUST write that certificate and its key beneath the gate's configuration directory at `plex-tv/certificate.pem` and `plex-tv/key.pem`, readable by the operator's uid alone, and the authority's certificate beneath the request service's configuration directory at `plex-tv/authority.pem`, named to it in `NODE_EXTRA_CA_CERTS` (`C6-R28`). Leaving `fronted` MUST take the aliases and the authority's certificate away. |
| **ARCH-R384** | `media.serve@1` MUST declare `listed_as` from minor `2`, answering the media server as the outside service holding its accounts lists it: on Plex, the server's name and machine identifier. It MUST answer `unsupported` on a server whose accounts no outside service holds. |
| **ARCH-R385** | `library.curate@1` MUST declare `catalogued`, `titles`, `held_title`, `request`, `search`, `remove` and `downloading` from minor `1`, each taking a kind of media, `tv` or `movies`, and naming a title by its TheTVDB id for a series and its TMDB id for a film, as `lookup` MUST answer a series' and a film's reference too, as the section on a curator's requests says. `request` MUST add a title it does not hold monitoring the seasons named and no other, MUST monitor a title it holds with the seasons named and every unmonitored episode of them, changing nothing else, and MUST refuse a root folder or a quality profile the curator does not hold; once the curator has taken a request the adapter MUST carry it to its end, also where its caller has gone, and where that takes longer than the caller waits it MAY answer before the end, with the title as the curator's catalogue names it, the id the curator holds or will hold it under and the seasons asked for as monitored, and MUST then say a failure that follows in its own log; `remove` MUST remove the title with its files and exclude nothing from a later import. The core MUST NOT ask any of them ([ADR-0060](../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md)). |
| **ARCH-R397** | `library.curate@1` and `media.serve@1` MUST carry `events` as the section on telling the core what happened says, at a minor of each; an adapter asked it MUST send the core, at the address and with the key it was handed and pinning the certificate digest it was handed, each `imported`, `failed` and `health` event from a curator and each `health` and `added` event from the media server, and nothing else; asked with no address it MUST stop; an event MUST NOT name a member, an account or what anybody is watching. |
| **ARCH-R411** | From the minor after the one carrying `events`, `events` of `library.curate@1` and `media.serve@1` MUST take `every`, the poll interval in whole seconds, and MUST answer how the adapter hears its upstream, `push` or `poll`, with the interval where it polls; an adapter MUST push where its upstream's own notification connection is configured or configurable without installing anything into it, enabling a paid feature or turning on a notification type that carries what anybody watches, and MUST poll otherwise; a push MUST be accepted only at a path carrying a random secret the adapter made for that connection and MUST be checked against the upstream's own API before it is sent on; seed MUST say beside each `events` wiring which way the filler hears and, where it polls, how often. |
| **ARCH-R412** | An adapter asked `events` MUST keep a cursor, the upstream's own position of the newest happening it has sent, in a file beneath its configuration directory, written only after the core answered the send; a first ask with no cursor MUST set it at the upstream's newest happening and send nothing older; a cursor the upstream no longer holds MUST move to its newest happening, logged; after time away it MUST send everything after the cursor, oldest first, with no limit on how far back; an adapter hearing by push MUST also read its upstream's history from the cursor on its own start and once a day, and send what push missed; asked with no address, digest or key it MUST drop the cursor; the core MUST ask `every` from `LEMONFIBER_EVENTS_POLL`, 60 where unset, refusing a value outside 15 to 3600 naming the setting. |
| **ARCH-R413** | Until its upstream's `events` lands as `ARCH-R411` and `ARCH-R412` state, an adapter whose contract carries `events` MAY answer it `unsupported`, with a sentence naming why that upstream cannot tell the core what happened yet; seed MUST report that filler's wiring unmatched with that sentence, and the stack's adapters MUST land their `events` in this order, one train at a time: Jellyfin, Emby, Medusa, then Lidarr, Bindery, Sonarr, Radarr, Plex, Audiobookshelf and Navidrome. |
| **ARCH-R414** | The pipeline reads of `library.curate@1` (library, find, history, queue, parts and stuck), its queue (`downloading`, `unqueue`, `grab` and `search`), `titles` and `probe_releases`, and `has_item` of `media.serve@1`, MUST take the media kinds `music` and `books` beside `tv` and `movies`, at a minor of each, their conformance cases for `music` and `books` added at that minor, while `request`, `lookup` and `add` keep `tv` and `movies` alone; a curator of music MUST answer them with the album as the item and a curator of books with the book, each by its own reference, and MUST refuse a kind it does not file as unsupported; a media server MUST answer `has_item` for music or books from its own music or book library, and MAY answer it `unsupported` for them until its adapter's own train lands; the core MUST open every curator filing music or books for the trace, queue health and the stuck list as it opens one filing films or series, and MUST read a media server's `unsupported` there as not known rather than not held. |
| **ARCH-R428** | From minor `1`, `indexer.search@1` MUST declare `proxies`, listing the challenge solvers the indexer fetches through, each with its name, address, the API it is asked in and the tag that sends an indexer site through it, and `add_proxy`, adding one by name, address, API and tag; where the filler of `indexer.proxy` declares `native = "flaresolverr"` and the indexer's ask for it names that API, seed MUST tell the indexer the solver through `add_proxy` under the tag `lemonfiber-solver`, at the address the solver listens on the stack's network, MUST report the pair already wired where `proxies` lists a solver at that address under that tag, MUST NOT add one in a rehearsal, MUST leave the pair unpaired where the indexer answers `unsupported`, and MUST NOT give the tag to any indexer site; while it records, `lemonfiber plugin record` MUST answer the solver at the host the case names in the FlareSolverr API, as it answers the requests an indexer tests a solver with and nothing more. |
| **ARCH-R429** | A service that names its own API with `native` and is the upstream an adapter of its plugin filling `indexer.proxy` fronts MUST declare `network = { fenced = true }`, because the indexer hands it the addresses it fetches directly, past the adapter's screen; `lemonfiber plugin claims` and install MUST refuse a manifest where it does not, and seed MUST leave an indexer and an unfenced solver unpaired, saying why. |
| **ARCH-R390** | `status.watch@1` MUST declare `reachable`, `monitors`, `provision`, `retire` and `check_in` as the section on the outside watcher says; `provision` MUST be idempotent by its tag, leaving one monitor for a tag provisioned twice, and `provision`, `retire` and `check_in` MUST NOT touch a monitor holding no tag or a tag outside `lemonfiber:`, save the one `ARCH-R1024` lets a filler tag; an adapter whose monitor cannot be configured MUST answer `provision`, `retire` and `check_in` `unsupported` rather than claim a monitor it did not make ([ADR-0061](../../00-overview/decisions/0061-the-outside-watcher-is-a-capability-the-core-provisions.md), [ADR-0062](../../00-overview/decisions/0062-a-job-checks-in-to-the-outside-watcher-over-its-contract.md)). |
| **ARCH-R433** | From minor `1`, `provision` of `status.watch@1` MUST take `accepted` for an `http` monitor: the statuses that read it up, as inclusive ranges, and the filler MUST read such a monitor up on those statuses alone; the core MUST give the monitor of a critical service's health path the statuses `ARCH-R432` reads up, and the monitor of a household entry point the statuses from 200 to 399 alone, since a refusal there is the door's rather than the service's. A `keyword` monitor is one `monitors` may answer; the core MUST NOT ask `provision` for one, since a provision names no word to look for, and a filler asked for one MUST refuse it, saying so. |
| **ARCH-R1024** | From minor `2`, `status.watch@1` MUST declare `provision_all` as the section on the outside watcher says: one call naming every monitor lemonfiber wants held and every tag it wants gone. The filler MUST answer every tag named exactly once: with the monitor holding it, with that none holds it any more, with that it is not held yet, or with that it is refused, the last two with why; one it refuses MUST NOT keep it from the others. It MUST leave a monitor it already holds as asked as it is, MUST NOT touch a monitor whose tag the call does not name, holding no tag or a tag outside `lemonfiber:` included, save one it made itself for a tag the call names and could not give its tag, which it MAY tag and hold only where exactly one monitor has its name, an id that was not there before it was asked for, and every setting asked for, and MUST refuse a call that names a tag twice, having touched nothing. A filler whose upstream reads its monitors from a file MUST write that file at most once a call and wait for it to be read at most once. Where it is not read in that time, every monitor the call changed MUST be answered as not held yet, with why, and never as held. A filler MUST carry out one `provision`, `provision_all` or `retire` at a time, so none loses what another wrote. The core MUST hand the watcher its monitors in one `provision_all`, and only where the filler answers it `unsupported` in one `provision` or `retire` each; either way it MUST keep what its record held of a monitor that was refused or is not held yet, and MUST name each such one, and why. The core MUST name, in the report of the pass, each monitor that carries the name of one of lemonfiber's tags and holds no tag, and MUST leave it as it is. |
| **ARCH-R391** | From minor 2, `transfers` of `download.torrent@1` and `download.usenet@1` MUST answer each item's id in the client, the category it is filed under, its state (`downloading`, `stalled`, `metadata`, `error`, `queued` or `paused`) and, where the client tells it, when it was added; the core MUST pair a curator's queue entry with a client's item by that id alone, never by name, and MUST classify an item of a speaker of an earlier minor from the curator's view alone, saying so ([ADR-0063](../../00-overview/decisions/0063-the-queue-heals-by-strikes-over-the-curator-and-the-client.md)). |
| **ARCH-R392** | From minor 3, `downloading` of `library.curate@1` MUST answer each entry's queue id, the id `unqueue` takes, beside the download client's id for it; the core MUST pair an entry with the client's item by the client's id, and MUST act on it by the queue id alone ([ADR-0063](../../00-overview/decisions/0063-the-queue-heals-by-strikes-over-the-curator-and-the-client.md)). |
| **ARCH-R389** | `library.curate@1` MUST, from minor `2`, answer each item `stuck_items` names with the curator's id for its queue entry, the title's id and the release's fingerprint, the SHA-256 of the curator's own identity for the release in lower-case hexadecimal, and MUST declare `unqueue`, taking a kind and a queue entry's id and whether to blocklist, which removes the entry from the download client holding it, blocklists its release where asked and answers its fingerprint, and `grab`, taking a kind, a title's id and a fingerprint, which lifts that release's blocklist entry, searches the indexers for the title and grabs the release whose fingerprint matches, answering `gone` where none does. The core MUST ask `unqueue` and `search` only as `C7-R16` acts and `grab` only to put that act back, and MUST keep the fingerprint and never the release's identity. |
| **ARCH-R425** | `library.curate@1` MUST, from minor `4`, declare `cutoff_unmet`, taking a kind of media, `tv`, `movies` or `music`, and answering how many items of that kind it holds a file for that falls below the cutoff of the quality profile the item is held under, an episode, a film or an album as the item, and their runtime summed in whole seconds; `search_upgrades` MUST take `music` beside `tv` and `movies` from the same minor; a curator MUST refuse a kind it does not file as unsupported, for either. The core MUST state each kind's upgrade cost as that runtime times the bytes per hour of the preset or music format in force for the kind, as `{"bytes": n}`, and as `{"unknown": why}` where the curator does not speak minor `4`, refuses or cannot be reached, and a confirmed upgrade MUST ask the curator of each kind it costs, music among them, to re-search (`D2-R15`). |
| **ARCH-R386** | The core MUST mint a request key for the filler of `request.gate` on the adapter of each curator filing `tv` or `movies`, write it to that adapter's configuration directory as `request.key` readable by the operator's uid alone, and hand it to the gate as that curator's route's credential; the adapter MUST admit it on `catalogued`, `titles`, `held_title`, `request`, `search`, `remove`, `downloading`, `quality_profiles`, `root_folders` and `lookup` alone and answer `disallowed` to it on every other operation. It MUST be rotated as a gate token is, the new key admitted beside the old until the request service's test of the route proves it, and the gate MUST hold no curator's own key. |
| **ARCH-R387** | Where the media server declares `native = "emby"`, `apply the routes it admits` MUST give the filler of `request.gate` an Emby route in place of the Jellyfin route, answered under `emby` in Emby's own API, with the gate's key on Emby minted over `media.serve`, the SHA-256 of each certificate Emby's internal TLS port may present and the majors of Emby the stack supports, and the identity source `request.intake`'s `establish` and `configure_identity` carry MUST name the protocol `emby` and that route. |
| **ARCH-R951** | The filler of `request.gate` MUST read the token a call on a route presents from every form the route's upstream takes it in: on a curator's route the `apikey` query parameter and the `X-Api-Key` header, and on the Jellyfin or Emby route the `Token` field of an `Authorization: MediaBrowser` header and the `X-MediaBrowser-Token` and `X-Emby-Token` headers. A call presenting two tokens that differ, in one form or across forms, MUST be answered `401`, as a call without the route's token is, and none of them MUST reach the upstream: the gate builds the upstream call itself, presenting its own credential alone ([ADR-0032](../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md) §3). |
| **ARCH-R953** | The filler of `request.gate` MUST admit `GET /Users/{id}/Items` on the Jellyfin route, under the route's token, with `{id}` letters, digits and hyphens only, as the library read a request service's content sync makes, and only where `IncludeItemTypes` is `Movie`, `Series` or `Episode`. It MUST build the call upstream under the gate's own key from no parameter but `IncludeItemTypes`, `Recursive` where it is `true`, `isMissing` where it is `false`, `SortBy` where it is `SortName`, `SortOrder` where it is `Ascending`, `Fields` where it is `ProviderIds,MediaStreams Overview,ParentId` or `ProviderIds,ParentId,MediaStreams`, `startIndex` and `limit` where each is a whole number, and `ParentId` where it is letters, digits and hyphens only, each only where it was sent, matched without regard to case and sent as written here, and MUST add `EnableUserData=false`, so the answer carries the library's titles and their ids and no account's play state. A named parameter sent with any other value or twice, a call without `IncludeItemTypes`, and the call on the Emby route MUST each be refused with `403` and recorded, as every call off the list is; every other parameter is dropped ([ADR-0032](../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md) §3). |
| **ARCH-R334** | An operation the upstream an adapter fronts cannot perform MUST be answered `unsupported`; conformance MUST pass it, and the core MUST treat the operation as not offered for that filler, by the answer's type alone; a case whose placeholder reads the answer to a case answered `unsupported`, or to a case of a contract the adapter does not speak, MUST NOT be asked, MUST be recorded as answered `unsupported`, and MUST NOT be asked by install's live pass. |
| **ARCH-R335** | An ask made by a service that an adapter of the same plugin `fronts` MUST be paired by the contracts that adapter speaks, the core MUST ask that adapter for it, and every report of the pairing MUST name the upstream. |
| **ARCH-R345** | The filler of `identity.source` MUST serve an internal TLS port, named in its `media.serve` declaration, with a certificate the core makes for its service name and no authority outside the house signs; every service the core hands a media server credential, the filler of `invite.decline` through `hold` and the filler of `request.gate` through its media server route, MUST reach the media server only at that port and MUST accept only a certificate whose SHA-256 the core handed it with that credential; and the core MUST replace that certificate by handing each such service the new certificate's SHA-256 beside the old, then serving the new one, restarting the media server where it reads its certificate only at start, and withdrawing the old SHA-256 only once each such service has reached the media server with the new. Where lemonfiber does not run the media server, the line that stands in its place serves that port and holds that certificate. |
| **ARCH-R346** | `serve TLS` MUST give the filler of `media.serve` the path, inside the container of the upstream it fronts, of the PKCS#12 the core wrote with an empty password at `lemonfiber/internal.p12` beneath that upstream's configuration directory, readable by the operator's uid alone and holding the certificate of [ARCH-R345](capability-contracts.md), and that certificate's SHA-256; the adapter MUST make its upstream serve the internal TLS port its declaration names with that certificate, answering `204` only where a handshake to that port already presents a certificate with that SHA-256, `205` where the upstream serves it only once it restarts ([ARCH-R341](capability-contracts.md)), and `unsupported` where its upstream serves no internal TLS port; and the core MUST count a holder of a media server credential as having reached the media server with a new certificate once that holder answers the new certificate's SHA-256 among those it holds, `held` for the filler of `invite.decline` and `the routes it admits` for the filler of `request.gate`, and the media server answers `ready` after serving it. |
| **ARCH-R353** | Before the stack starts, the core MUST replace the media server's internal certificate as [ARCH-R345](capability-contracts.md) replaces it wherever the certificate kept is not made out to the service name the filler of `identity.source` runs as. |
| **ARCH-R354** | The credentials read MUST list the media server's internal certificate by the SHA-256 of the certificate in force, never its key; the operator MUST be able to replace it as [ARCH-R345](capability-contracts.md) replaces it from the command line (`lemonfiber credentials --rotate`), the web API (`internal-certificate-replace`) and the companion's operator screens alike ([ARCH-R248](plugin-manifest.md)); each rehearsal MUST name every holder handed the new SHA-256 and whether the media server restarts, answering an offer the replacement takes, and each replacement MUST be journalled. |
| **ARCH-R314** | The core MUST draw a live-stream key and an item key from its pass key with HKDF-SHA256. A live-stream pass MUST name the member it was issued to and the moment it lapses and MUST carry an HMAC-SHA256 under the live-stream key over the live stream it is for, that member and that moment; an item pass MUST seal with AES-256-GCM under the item key, behind a nonce drawn for it, the member and a session token on the member's own account, bound to the item it is for and the moment it lapses; both MUST be written in base64url without padding but for the moment, and MUST lapse five minutes after they are issued, save where the core renewed them: a renewal MUST hold the same pass good to a later moment, written in a renewals file the core keeps beside the key, naming each renewed pass by its MAC's or its sealed part's SHA-256 and never by the pass, which the pass service MUST read on every question and the core MUST clear of a removed member's passes at once; a pass MUST travel in the `lfpass` query parameter; the media server filler's declaration MUST carry the live-stream paths, each a path pattern with where the live stream's id sits, in the path or in one query parameter, and the shape that id has, and the core MUST hand them and the byte paths to the pass service; the pass service MUST answer `GET /pass`, asked with the forwarded request named in `X-Forwarded-Uri`, with `204` where the pass in that request's `lfpass` is good for the live stream a live-stream path places in that request, or opens for the item a byte path places in it with that session's token in `Lemonfiber-Session`, and has not lapsed, and with `403` otherwise, a request neither covers included; it MUST run `ghcr.io/lemonfiber/lemonfiber` at the running release pinned by the digest resolved when the project is written, and a build no image was published for MUST write the project without it and say so. |
| **ARCH-R417** | A live-stream path of `media.serve`'s declaration MAY name the query parameter its live stream is found in; such a path MUST cover a request on it only where the request carries that parameter under any spelling, and a request it does not cover MUST be held to the other live-stream paths and the byte paths; on a request it covers, the guard MUST read that parameter decoded once, MUST refuse a request carrying it more than once or under another spelling, or with a value the stream's shape does not match whole or that still holds a `%`, and MUST ask the pass service about the live stream that value names; because the upstream serves such a route for the item its path names as well as the live stream, the guard MUST also ask its item question about the item a byte path places in that request, with the member's session the request carries beside its pass, and MUST refuse the request where no byte path places an item in it, no session is carried, or the answer is not that the member may have it; a live-stream path MAY also name further query parameters that must name the same live stream, each with a shape holding a group named `stream`, and on a request it covers the guard and the pass service MUST refuse it unless each of them is carried exactly once under its declared spelling, decoded once, holding no `%`, matched whole by its shape, with its group equal to the live stream the path names; where such a parameter is the one a byte path covering the request finds its item in, and it names that live stream, it names no item, so that byte path places none in the request and the guard MUST NOT ask its item question about it, and in every other case the guard MUST ask it as above; a live-stream path that names its parameter MAY also hold a group named `stream` in its pattern, and the guard and the pass service MUST refuse a request on it whose group and parameter name different live streams; where they name the same, the path names that live stream and no item, so where no byte path covers the request the guard MUST NOT refuse it for want of an item and MUST NOT ask its item question. |
| **ARCH-R418** | The guard MUST take `lfpass` off every request it forwards, MUST write the request's pass, and on a live-stream pass the live stream's declared parameter as the request carried it, into every address of a playlist it serves on a pass that is relative or at its own origin, writing nothing into an address at another origin, bounding what it writes and changing nothing else; it MUST present a member's session a request on a live-stream path carries beside its pass to the upstream as it does on a byte path; it MUST ask the pass service about a request on a byte path carrying `lfpass` in place of reading a member's token from it, refusing one carrying both, and MUST ask its item question with the session `Lemonfiber-Session` answers and present it to the upstream, writing it nowhere else; neither the guard nor the pass service MUST log a pass or a session. |
| **ARCH-R474** | The core MUST draw a third key, a browser's live-stream key, from its pass key with HKDF-SHA256, so that no kind of pass is good as another; a browser's live-stream pass MUST seal with AES-256-GCM under that key, behind a nonce drawn for it, the member and a session token on the member's own account, bound to the live stream it is for and the moment it lapses, written as an item pass is and lapsing and renewed as a live-stream pass is (`ARCH-R314`, `D11-R12`); the pass service MUST answer `204` with that session's token in `Lemonfiber-Session` only for a request on a live-stream path that names its live stream in the declared query parameter of a transcoding route (`ARCH-R417`) where the pass opens for exactly that live stream and has not lapsed, and `403` for it on any other live-stream path, on a byte path and otherwise; the guard MUST ask its item question with that session and present it to the upstream as `ARCH-R418` says. |
| **ARCH-R444** | The filler of `stream.guard` MUST decide a request a declared live-stream path covers by that path, asking the pass service about the live stream it names, even where a declared refused path matches it too, and MUST answer `403` without asking anything to every other request a refused path matches; a declaration MAY so refuse a whole route and leave each live stream under it to the live-stream path that covers it alone. |
| **ARCH-R419** | `media.serve`'s declaration MUST carry from minor `4` the template of the playlist a browser plays an item from, with `{base}` and `{item}`, and the stream and playlist templates MAY name `{play}`, which the core MUST fill with a fresh random id of 32 lower-case hex digits for each location it states; the core MUST build the playlist against the address the stack's front door serves the guard at, with a certificate a browser trusts, and MUST state no browser location where the front door serves no route to the guard. |
| **ARCH-R421** | `media.serve@1` MUST declare `channels`, `tune` and `untune` from minor `4`: `channels` answering, for one member, the live TV channels their own account may watch, each with its id, name, number and the programme on it now with its title, certificate and end, and none where their account may not watch live TV, never read from the adapter's own credential's view; `tune` opening one channel's live stream on that member's account where it may watch it, and answering the id it is closed by and the paths of the tuner's own stream and of a transcoded playlist, each covered by a live-stream path of the declaration, and nothing where it may not; `untune` closing a live stream by that id; and `allow_origins` replacing every origin a browser may read the server from with the ones it is given, never none and never a wildcard, which the core MUST set to the front door's origin and the console's, as `lemonfiber ui` records the console's when it starts. A server without live TV MUST answer all three `unsupported`. |
| **ARCH-R436** | `media.serve@1` MUST declare `guide` from minor `5`, taking one member and `hours`, a whole number from 1 to 168, and answering, for each channel `channels` answers that member, the programmes the server's guide holds on it from now across that many hours, the programme on now first, each with its title, certificate, start and end in whole Unix seconds, read from the member's own standing as `channels` is and never from the adapter's own credential's view, and no programme past where the guide ends; from minor `6` it MUST leave out each programme the server's own policy keeps from the member's own account, as its maximum parental rating and blocked tags do on Jellyfin and Emby and a share's television filter and a Home account's restriction profile do on Plex, and MUST answer with each channel `until`, the end of the last programme the server's guide holds on it inside those hours before any programme is left out, or none where it holds none; a server without live TV MUST answer it `unsupported`. |
| **ARCH-R497** | `request.intake@1` MUST declare `route_out`, answering the proxy its upstream reaches hosts outside the machine through, as `http://<host>:<port>` or none, the hosts that proxy carries it to, and the hosts it reaches without it, and `set_route_out`, taking all three, writing the proxy and the hosts reached without it into its upstream as its own settings, turning off each of its upstream's own fetches from a host the proxy does not carry it to and on each from one it does, and answering `204`; a `set_route_out` naming no proxy carries it to no host, so it turns off every one of its upstream's own fetches from a host outside the machine and leaves each host it reaches without the proxy reached. Where its upstream declares `egress` (`ARCH-R498`), the core MUST, on every apply, ask `route_out` and, only where the answer differs, ask `set_route_out` with the upstream's egress service as the proxy, at the port the egress image answers on, the hosts that egress service is handed (`ARCH-R496`), and, as reached without it, every service sharing a network with the upstream and every name the stack resolves for it to another service (`ARCH-R383`), and MUST then restart the upstream, which reads its proxy only as it starts; it MUST journal each such write, and a rehearsal MUST ask `route_out` alone and name what it would write (`C6-R34`). |
| **ARCH-R340** | `request.intake@1` MUST declare `minted_as`, answering the name under which the upstream files a media server key it mints for itself, or `unsupported` where it mints none; once the request service reaches the media server through the gate, the core MUST revoke every key the media server holds under the name `minted_as` answers, and MUST NOT name a request service's key by any name of its own. |
| **ARCH-R341** | An operation that answers `204` MAY answer `205`, meaning applied and in force once the upstream restarts, and conformance MUST pass either; on `205` the core MUST restart the service the adapter `fronts`, journalled as a restart of that service, MUST ask that adapter nothing else until `ready` answers, and MUST say the upstream restarted, and a rehearsal of an operation that may be answered so MUST say the upstream may restart. |
| **ARCH-R357** | `network.egress-guard@1` MUST carry `secure`, answering `204` where the guard already holds the control credential its adapter was handed, `205` where it takes it up at its next start, and `204` where the guard runs no control server and so holds no control credential, its plugin then handing its adapter none; where the guard's plugin hands its adapter no control credential, the core MUST say the guard has no control server to hold rather than that it holds the credential; the core MUST ask it after the guard's plugin is installed or updated, after every start of the guard and after it rotates that credential, and MUST hold the answer to `ARCH-R341`. |
| **ARCH-R920** | Where the filler of `network.egress-guard` runs no control server, its adapter MUST take `network = { fronted = true }` and answer `up` from the tunnel's interface in that namespace: `true` only where the interface exists and the bytes it has received grew within the last 210 seconds, the sum of WireGuard's reject-after time of 180 seconds, the persistent keepalive of 25 seconds and the rekey timeout of 5 seconds, and `false` otherwise; the guard MUST write that persistent keepalive for every peer of its tunnel. |
| **ARCH-R943** | The VPN check and the dashboard's VPN panel MUST ask the filler of `network.egress-guard` `up` over its contract before anything else they ask: where it answers `false`, the check MUST report only the finding `vpn.tunnel-up`, failing with `VPN-9` and naming that guard, the panel MUST read unavailable saying the guard reports its tunnel down, and neither MUST then ask any container for its public address; where it answers `true` each MUST go on as it would without asking; where the guard cannot be asked or answers outside its contract, each MUST go on as it would without asking, the check MUST add `vpn.tunnel-up` as unverified saying the guard could not be asked, and the panel MUST carry that sentence as `guard_unasked`, which MUST be null otherwise. |
| **ARCH-R361** | `quality.sync@1` MUST carry `edited`, answering without writing anything the hand-edited configuration of its upstream that `reapply` would replace, as that configuration's path, the whole of what is on disk and the whole of what `reapply` would write in its place, each at most 64 KiB, or nothing where the configuration is the adapter's own; and `reapply`, writing the profiles it is handed over that edit and answering the configuration it replaced and what it wrote in the same shape, or nothing, and whether the profiles are in force now or once the upstream restarts; the core MUST mask each text itself, top to bottom with every parent key in view, before anything reads it, taking out every value it keeps as a secret and every value under a key naming a credential and showing a text it cannot read line by line by its keys alone, MUST make the diff it shows from the two masked texts and from no diff an adapter answers, MUST show it on a rehearsal, MUST ask `reapply` only on the operator's agreement and only through `lemonfiber quality reapply`, MUST, in a run that holds the curators to the preset where `edited` answers an edit, leave that edit in place, say it was kept and name `lemonfiber quality reapply`, MUST hold an answer of in force once the upstream restarts to `ARCH-R341` as it holds a `205`, and MUST NOT write the quality sync's configuration itself. |
| **ARCH-R476** | `quality.sync@1` MUST declare `intended` from minor `1`, taking one curator held to its preset as `apply` does and answering, read from the community catalogue as the sync holds it and with nothing written, each custom format that preset holds the curator to by name, each quality profile by name with its minimum and cutoff scores and the score it gives each format, and the instant the sync last ran against that curator, or none where it never has; where the catalogue cannot be read it MUST answer that, with the reason, and never a partial or an empty catalogue. |
| **ARCH-R477** | `library.curate@1` MUST declare `custom_formats`, `remove_custom_format` and `matched` from minor `6`: `custom_formats` answering every custom format the curator holds by id and name, and every quality profile by id and name with its minimum and cutoff scores and the score it gives each format; `remove_custom_format` removing one custom format by its id; and `matched` taking a release's title and answering the custom formats the curator matches it against by name and the quality profile of the title it parses it as, or none where it parses it as nothing it holds. A curator without custom formats MUST answer all three `unsupported`. |
| **ARCH-R478** | The core MUST make a quality sync's diff itself, per curator, from `custom_formats` and `intended` and from no diff an adapter answers: each format and profile to create, each score to update with what the curator holds and what the catalogue gives, and, only where `LEMONFIBER_QUALITY_PRUNE` is `on`, each custom format the curator holds that `intended` does not name, every one listed and removed through `remove_custom_format`; it MUST ask both before it writes, report a curator that does not answer, refuses its key or whose catalogue cannot be read and leave it untouched while it goes on with the others, answer the diff and write nothing on a rehearsal, and record the diff in the journal before an apply writes, whether or not one was rehearsed; where the sync holds no preset for a curator yet and its catalogue cannot be read, the core MUST still hand it the preset once the curator answers, recording in the journal before it writes the preset handed and that the catalogue could not be read, so no diff was made, and its proof MUST answer that curator waiting until the sync has run (`ARCH-R479`). An undo of a run MUST put back whole a preset recorded as handed with no diff, writing nothing, since nothing was written to the curator, and MUST refuse a run holding a recorded diff, naming the curator. |
| **ARCH-R479** | The core's proof of a quality sync MUST read `custom_formats` again and hold it to `intended`; while the sync has not run since lemonfiber last wrote its configuration for a curator it MUST answer that curator waiting for the sync, proven nothing, with when the sync last ran; once it has, it MUST answer the curator `in-sync` where every format is present and every profile gives each the score the catalogue does, and otherwise `failed`, naming each format absent, each profile referencing a format the curator lacks and each score with what was expected and what was read, whatever every write answered; a curator whose `custom_formats` the read-back could not read, because it did not answer or refused, MUST be answered `unreached` with why, proven nothing, and never `failed` or `in-sync`; a read-back that diverges after one that confirmed the selection, with no write by lemonfiber between, MUST be answered `conflict`, naming what moved, and the core MUST NOT write that curator on its own until the operator applies again. |
| **ARCH-R480** | The core MUST explain a release's score from `matched` and `custom_formats`: each format the release matches with the score the profile it answers gives it, their total, and how that total stands against that profile's minimum and cutoff scores. |
| **ARCH-R482** | `subtitles.fetch@1` MUST declare `languages`, `providers` and `use_providers` from minor `1`: `languages` taking the household's language profile as ISO 639-1 codes in preference order, or none, holding the finder to seek exactly those in that order and answering the list it held before; `providers` answering each provider the finder offers by name, whether it needs a paid tier, whether it needs an account, and its state, `working`, `rate-limited` with the instant it may be asked again, `unavailable` with why, `refused` with why or `off`; and `use_providers` taking the names to use and switching every other off. |
| **ARCH-R483** | `subtitles.fetch@1` MUST declare `fetch`, `missing`, `placed`, `flag` and `forget` from minor `1`, an item being a title a curator files named by its kind and the curator's id for it: `fetch` fetching one item's wanted languages now and answering each subtitle placed by language, provider and file, and each wanted language found none for with why, never a language the profile does not name; `missing` answering each tracked item lacking a wanted language and which; `placed` answering what was placed for one item; `flag` removing one placement, keeping it from being placed again for that item and fetching that language again, answering what replaced it or why none; and `forget` removing every subtitle placed for one item. Placed is only what the finder's own record says it fetched for that item: `placed` MUST answer that and nothing else, and neither `flag` nor `forget` MAY remove any other subtitle file. Where the record does not say, the file MUST stay, and a file changed since the finder placed it, or one the finder cannot tell is still as it placed it, MUST stay. A finder without one of them MUST answer it `unsupported`. From minor `4` it MUST declare `placements`, answering every subtitle its own record says it fetched that is still as it placed it, by item, language, provider, file and the instant it recorded placing it, and leaving out a file changed since and one it cannot tell is still as it placed it. |
| **ARCH-R484** | The core MUST hand a subtitle finder the household's language profile, read from `LEMONFIBER_SUBTITLE_LANGUAGES` and refusing a code that is not ISO 639-1, and ask no fetch while it is unset; and MUST hand `use_providers` every provider `providers` answers needs neither a paid tier nor an account, plus only those needing an account that the operator named in `LEMONFIBER_SUBTITLE_PROVIDERS`, never one needing a paid tier, skipping a `refused` provider until it answers `working` again and asking a `rate-limited` one nothing before the instant it names. |
| **ARCH-R485** | The core's proof of a subtitle finder MUST read `providers`, `watching` for every curator and `languages`, and make a test fetch for an item the core picks from what a watched curator files with a file on disk and a wanted language not yet placed; it MUST answer the finder `unconfigured` while no provider is in use or a curator is not watched, `no-profile` while the profile is unset, `degraded` while a provider in use is `refused`, `rate-limited` or `unavailable`, `unproven` while no test fetch has placed a subtitle in a wanted language, whether none has run or the last placed none, and `ready` only once the test fetch placed one; and it MUST hand each provider the core skips as `refused` to the finder once, keeping in use each that then answers `working` (`H4-R7`). |
| **ARCH-R486** | The guard MUST read, at a pace of its own of once per settle interval and never within a seed pass, the library of each curator a subtitle finder answers `watching` at that curator's address, and MUST ask `forget` for an item only once two of those reads at least a settle interval apart, after one that held it, have each answered without it; the settle interval MUST be the minutes the operator records in `LEMONFIBER_SUBTITLE_SETTLE_MINUTES`, a whole number from 15 to 10080, and one hour where none is recorded, and a value outside that MUST be refused with a message naming the setting; it MUST NOT act on a read that failed or that answered no item at all, MUST start over for an item a later read holds again, and MUST ask again at a later read a `forget` that failed. At least every fifteen minutes, and before each of those reads, it MUST ask each such finder `placements` and keep, for each file answered, the item, the instant and a digest of what the file holds, a new one only where the finder still answers it after the file was read. Once an item has settled gone it MUST, after asking `forget`, remove each file kept for it whose content still has that digest, following no link and only beneath the data location, and MUST leave every other. It MUST neither keep nor remove a file whose name does not end in `.srt`, `.ass`, `.ssa` or `.vtt`, in any case, nor any file for a finder whose own service does not have the library mounted writable by its plugin's installed record, each checked again right before a removal. It MUST neither ask nor remove anything for an item whose catalogue reference the curator holds under another id, and MUST itself remove nothing for an item its curator answered no catalogue reference for. What it says of a removal MUST be what it found on disk before and after. |
| **ARCH-R489** | `subtitles.fetch@1` MUST declare `held_languages` from minor `1`, answering the language profile the finder holds now as ISO 639-1 codes in preference order, or none, and writing nothing; a rehearsal of the hand-over (`ARCH-R484`) MUST show what it answers as what the finder holds beside the profile it would hand, and a finder answering it `unsupported` as `not told`. |
| **ARCH-R491** | `library` and `find_items` of `library.curate@1` MUST, from minor `7`, answer with each item `has_file`, whether the curator holds a file of it on disk, for a title with parts a file of any of them, and MAY leave it out where the upstream does not say; the core MUST read an item answered without it as not told, never as holding no file, so an answer of an adapter built before minor `7` is read as it was, and MUST NOT pick an item not told for a subtitle finder's test fetch (`ARCH-R485`). |
| **ARCH-R492** | `holdings` and `title` of `media.serve@1` MUST, from minor `8`, answer with each item the catalogue reference the server holds for it: a film its TMDB id, a series its TheTVDB id, and an episode its series' TheTVDB id with its season and episode numbers; and MAY leave out any of them the server does not hold. The core MUST read an item answered without one as not told, so an answer of an adapter built before minor `8` is read as it was. |
| **ARCH-R493** | `library` and `find_items` of `library.curate@1` MUST, from minor `8`, answer with each item the catalogue reference the curator holds for it, a series its TheTVDB id and a film its TMDB id, as `ARCH-R385` names a title, and MAY leave it out where the curator holds none; the core MUST read an item answered without it as not told. |
| **ARCH-R494** | An item of `subtitles.fetch@1` MUST, from minor `2`, take an optional `episode`, its season and episode numbers, naming one episode of a series the curator files; `fetch`, `placed`, `flag` and `forget` given an item naming an episode MUST act on that episode alone, a finder that cannot act on one episode MUST answer such an item `unsupported`, and a finder built before minor `2` refuses it as a field it does not read; a finder MUST NOT act on the whole series for it. The core MUST refuse a member's flag of an episode (`ARCH-R488`) where the finder answers such an item `unsupported` or refuses it, flagging nothing. |
| **ARCH-R508** | A service MAY write a contract it speaks as `capability@major.minor`, naming a minor no higher than the highest minor that major's operations, their cases and their fields carry (`ARCH-R914`), and the core MUST read `capability@major` as minor `0`; a manifest naming a higher minor, or naming one contract at two minors, MUST be refused by name. The adapter's `about` MUST name each contract exactly as its manifest does, minor included, and an install MUST refuse an adapter whose `about` names them otherwise. |
| **ARCH-R509** | The core MUST keep, for every installed service that speaks a contract, the minor it declares for it, read as minor `0` where it names none and for a record kept before minors were, and what it states it offers (`ARCH-R1092`), and MUST match a contract by capability and major whatever minor is named. |
| **ARCH-R510** | Conformance MUST hold a speaker that names a minor to a recording for every case of every operation at or below that minor, and MUST NOT pass a case of such an operation as answered `not-known` for being newer than the speaker's recordings (`ARCH-R375`). |
| **ARCH-R988** | A plugin's own tests MUST be able to hold its recordings to the one conformance judge of `ARCH-R217`, called from the crate the core publishes it in, and every first-party plugin's tests MUST call it rather than keep a copy of it. A first-party plugin whose repository holds no code of its own, and so no tests, is held to that judge by its CI instead: the shared plugin gate MUST run `lemonfiber plugin conform`, by the lemonfiber its `targets.toml` names, on every first-party plugin, and MUST refuse a change under which it does not conform. Called so, the judge MUST also name each contract a service of the plugin speaks of which no recording was read, each name a service speaks that no published contract is named, and a manifest in which no service speaks a contract, so that it never passes having read nothing; what `lemonfiber plugin conform`, install, update and the core's build refuse MUST NOT change with it. The same crate MUST compare the contracts an adapter's `about` names with the ones its service names in the manifest exactly as install compares them (`ARCH-R508`), so a plugin's tests keep no copy of that comparison either. |
| **ARCH-R914** | A field of a request or an answer of an operation that its major gained after minor `0` MUST carry the minor it was added at, declared once on the field and published on it in the operation's document as `x-lemonfiber-since`; a major's highest minor MUST count every field's minor as it counts each operation's and each case's (`ARCH-R375`), so a service may name that minor (`ARCH-R508`); a field MUST be optional to an answer or a request of a speaker that names a lower minor, read as not told where it is left out, and MUST NOT add a conformance case of its own. The core MUST NOT send a speaker a field, or a text form of one, added after the minor it names. A field that was required and that its major lets a request or an answer leave out from a minor MUST carry that minor, declared once on the field and published on it as `x-lemonfiber-optional-since`; a major's highest minor MUST count it as it counts an added field's; the core MUST send the field to a speaker that names a lower minor and MUST refuse, before anything is sent, a request to it that leaves the field out; and a recording MUST be taken with the field where the speaker names a lower minor and without it otherwise. |
| **ARCH-R1091** | Where what the core asks of a speaker is newer than the minor it names, the core MUST answer with one failure for every capability, `SEED-6`, which names the plugin to update and carries the field or operation and both minors in its detail. It MUST say "The installed `<plugin>` does not do this yet, so nothing was changed." with the remedy "Update `<plugin>`, then try again." For a field, or a text form of one, it MUST answer so before anything is sent. An operation MUST still be asked, save where a requirement says that a speaker below its minor is not asked (`ARCH-R526`, `ARCH-R530`, `ARCH-R1087`). Where one that is not asked is refused for it, it MUST be answered with this failure. One that was asked MUST be answered so only where the speaker answered it `not-known`. A speaker that answered `unsupported` MUST NOT be said to be behind, whatever minor it names; an answer that did not come, came late or did not read MUST NOT be answered so. A caller that treats an operation as not offered MUST treat this failure the same way. A surface that shows something else in place of what the plugin does not do yet MUST learn that from a read, such as `GET /api/capabilities` (`ARCH-R511`), and MUST NOT ask the operation to find out. |
| **ARCH-R499** | `media.serve@1` MUST declare `approve_code` from minor `9`, taking a member's account and a code a device's media-server app shows, approving that code at the media server for that account alone as the media server's administrator may, and answering whether it was approved, never a token or a session; a code the server does not hold or has let lapse MUST be answered as not approved, a code it has approved already MUST be answered so where the server's answer is told apart from its own failure and otherwise MUST be answered as that failure, and a server that cannot approve a code another device shows MUST answer `unsupported`. Over Jellyfin it is Quick Connect's authorisation for that account, where Jellyfin 10.11 answers a code approved already with the `500` and body it answers its own failure with, so that is answered as a failure; recorded on every supported major ([ADR-0028](../../00-overview/decisions/0028-a-supported-major-is-data-proved-by-its-own-recordings.md)). |
| **ARCH-R362** | Every capability contract MUST declare, generated from its types and published as `holds.json` beside its other documents, each kind of thing a filler of it holds that lemonfiber does not seed, each with a stable id, the words a rehearsal names it in, and whether an operation of the contract carries it from one filler to another; and the rehearsal of a substitution MUST name, for the part it stops, each kind every capability that part fills declares held, less each kind the substituted capability's contract carries where the part and its replacement both speak that contract, read from those declarations and from no list kept per part. |

## Related

- [ADR-0041](../../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md)
- [ADR-0050](../../00-overview/decisions/0050-a-contract-hands-its-filler-all-it-enforces-and-reads-back-no-secret.md): what the guard, the gate, decline, extraction and the dashboard are applied
- [ADR-0052](../../00-overview/decisions/0052-a-curators-downloads-complete-into-one-folder-and-the-core-tells-each-part-what-it-holds.md): the completed folders, the dashboard's asker and the pass service
- [F14](../../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md)
- [capability-vocabulary.md](capability-vocabulary.md): what each capability is, and its probes
- [plugin-manifest.md](plugin-manifest.md): where `speaks` is declared
- [web-api.md](web-api.md): the generation this mirrors
