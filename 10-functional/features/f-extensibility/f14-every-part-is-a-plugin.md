---
id: F14
title: Every part is a plugin
kind: feature
area: F
audience: operator
status: accepted
maturity: building
priority: P1
labels: [extensibility, wiring, verification, security]
requires: [F3, F4, F8, F9]
relates: [F2, F5, F6, F7, D11, D6, B1, G5]
---

# F14 — Every part is a plugin

**Status:** Accepted · **Audience:** Operator · **Area:** F — Extensibility

---

## Purpose

Let a household run what it chooses, in every part of its stack, and have what it chose
work as fully as the part it replaced. Plex instead of Jellyfin means members still sign
in through the request service, still see their own shelves under their own limits, still
play through the guarded door on their phones, and still pick up where they left off.
Traefik instead of Caddy means every household name still answers. A guard of the
operator's choosing means the same cases are still refused.

The model since [F3](f3-stack-manifests.md) and [F4](f4-capabilities.md) can settle a
plugin as the filler of a capability, but it cannot make the plugin work. Behaviour lives
in adapters compiled into the core, and the core names the parts it ships. This feature
moves every part's behaviour behind a published contract, so the core holds no code for
any service, and every part, first-party or not, is a plugin
([ADR-0041](../../../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md)).

A part's name can still appear in the core where it is not about the part. Three parts
are named for what they do — the front door, the decline service and the request gate —
and the core owns those words for the capabilities. A native API is named after the
application that defined it, and a service is told about another in that API. And a
household is told which app to install on a television or a phone by the product's own
name. None of these is code that works only with one service.

## Behaviour

### A capability is a contract

Each capability the vocabulary names has a published, versioned contract: HTTP and JSON,
generated from the core's port types the way the web API's documents are. The contract
is what the core asks of whatever fills the capability. For the media server, that is
the household's accounts and limits, setup, titles and seasons, what a member was
part-way through, the grant, progress, the byte guard and the locations a member is
given. A service says which contracts it speaks, and the core holds one client per
contract and nothing about any product.

### A part is its upstream and its adapter

A plugin that fills a capability brings two containers. One runs the upstream, such as
Plex's server. The other is the plugin's adapter, which speaks the contract and
translates to the upstream. The adapter's code runs in its own container, never in
lemonfiber's process ([F3-R6](f3-stack-manifests.md)). The core reaches it with a key
minted for that plugin alone, on a network shared only by the core, the adapter and its
upstream. Every answer is held to the contract's schema and bounded in size and time, and
anything else is refused.

### The bundled parts are plugins too

Jellyfin, the curators, the download clients, the indexers, the request service, the
subtitle fetcher, the proxy, the dashboard, the egress guard, the helpers and
lemonfiber's own guards are each a first-party plugin in a repository of their own. They
are installed, updated, removed and validated the way any other plugin is. The bundle
says which first-party plugin fills each capability until the operator chooses otherwise,
and it travels inside the binary, so a first install needs no network.

A part has its repository before it has its adapter. A part without one is assembled by
the bundle into the stack lemonfiber ships, as a stack service reached through its
in-process adapter and filling its capabilities through its claims; the release whose
bundle installs it runs it from its plugin alone and deletes that adapter
([bundle](../../../20-architecture/contracts/bundle.md#why-it-is-shaped-this-way)).

### Every part has a capability, and something asks for it

The proxy, the dashboard, quality sync, archive extraction, the stream guard, decline and
the request gate join the vocabulary. Every capability is asked by something in the
bundle or by the core over its contract, so every part has a slot a substitute can fill:
the core asks quality sync, archive extraction, the stream guard and decline, which no
service of the bundle queries
([ADR-0051](../../../00-overview/decisions/0051-a-fresh-claimant-answers-its-probe-and-the-core-asks-what-nothing-else-does.md)),
and applies the dashboard's panel list
([ADR-0052](../../../00-overview/decisions/0052-a-curators-downloads-complete-into-one-folder-and-the-core-tells-each-part-what-it-holds.md)).
A plugin may ask for capabilities
too, which lets a substitute stand in for a part that itself asks. No plugin links to
another by name.

A plugin's service asks in the manifest's `[[ask]]`, naming a core capability and, where it
wants every service that fills it rather than one, `each`. `media_types` narrows an ask to
the fillers that file one of the media it names, so a request gate that routes only series
and films reaches the curators of those and no other. Nothing in an ask can name the
service that answers it. A plugin's ask is settled as the stack's own asks of that capability
are: against everything installed that claims it, by the operator's choice, and otherwise by the
stack's own choice. A credential reaches the asker only through the gate in
[Credentials between plugins](#credentials-between-plugins). The wiring lists a plugin's asks
after the stack's, each naming the plugin. An install or update states what each of its asks
would reach before it acts.

### The guard follows the media server

The media server's filler declares how its bytes are guarded: which paths carry them,
what question decides whether a session may have them, which paths are refused without
asking, which query parameters name another item, and in what form a member's token is
presented. The stream guard's filler enforces exactly that, with the one proxy address it
trusts and where it asks the core about a live-stream pass beside it. Every location a member is
given, the stream and the pictures alike, is built from templates the filler declares, so
a member's app works the same against any media server.

### A substitution replaces

Choosing a filler stops the part it replaces and takes it out of its form. Its
configuration and data stay where they were, and the choice is journalled, so undoing it
brings back the choice and the part as they were. The rehearsal says what does not carry
over, read from the contracts rather than written per part: each contract declares the
kinds of thing its filler holds and which of them it carries to another filler, so the
rehearsal names each kind a capability of the stopped part holds that the substituted
capability's contract does not carry. A curator's followed titles and indexers cross by
its `records and carry`; its download history does not. Accounts the old media server held are not accounts on the new one, and
progress stays where it was recorded. Asking the household's members back is offered as
part of the change.

A curator stands in for the media it files. Choosing one for `library.curate` takes out of
its form every other curator whose every media type the chosen one files, and leaves every
other curator running: choosing a second curator of series stops the first, and the
curators of films, music and books keep filing theirs. Every ask of `library.curate`,
those asking for every curator included, then reaches the chosen curator in its place. A
curator that files some of the chosen one's media and others besides would either leave
two curators on one root folder or leave its other media with nothing filing them, so the
choice is refused, naming that curator, what both file and what only it files. Undoing the
choice brings the stopped curator back as it was, and choosing it again is a choice like any
other, held to the same rule.

### The egress guard's shape

The egress guard needs to manage the network and open a tunnel, which no other plugin may
do. The upstream an egress guard adapter fronts may declare `shape = "egress-guard"`, and
the core writes its entry as every plugin's entry with network administration and the
tunnel device added and nothing else. A first-party egress guard the bundle assembles
is one service that provides the capability itself and takes the shape, and only the
assembly honours that form. The adapter stays unprivileged. The reading names
each service taking the shape, and the operator approves each one apart from the offer,
on every install and update that takes it. It is one of a closed set of named shapes,
beside the media server's `render` for hardware transcoding
([plugin-manifest](../../../20-architecture/contracts/plugin-manifest-service.md#shapes--the-only-route-to-a-device-or-a-privilege)).

### Each slot is proved by a substitute

Every capability has a substitute beside its first-party filler, built to the same
contract and run end to end against its pinned upstream: installed, its first-run flow
run, held to the conformance suite, substituted, the features its capability serves
exercised, and undone. The capabilities a second plugin already fills are proved first,
each by a substitute standing in for the bundle's choice. No curator takes every media
type, so a curator is proved by another standing in for a type both declare.

| Capability | The bundle's choice | Proved by |
|---|---|---|
| `media.serve` | Jellyfin | Emby for films and series, Navidrome for music, Audiobookshelf for audiobooks |
| `identity.source` | Jellyfin | Emby |
| `indexer.search` | Prowlarr | NZBHydra2 |
| `library.curate` | Sonarr, for series | Medusa, for series |

Every other capability follows as its substitute is built. There are six exceptions:
`archive.extract`, `torrent.crossseed`, `invite.decline`, `request.gate` and
`stream.guard`, because no second filler of any of them exists, and `release.announce`,
because no maintained one does. A capability no plugin declares in `provides` has no filler
to stand in for, and is exempt for as long as none declares it. The exemption ends by itself
once a plugin declares the capability, and never covers one a plugin the bundle pins or offers
declares. So `indexer.source`, which Trackarr declares as a part of the bundle, is proved by
Jackett standing in for it, and `metrics.render`, which Grafana declares as a plugin the bundle
offers, by Perses. The two facets,
`owner.claim` and `indexer.pull`, are spoken by every service that answers them and have
no filler to stand in for. Each is proved instead by being spoken by more than one plugin.

Plex runs in the proof unclaimed, with no plex.tv account. Its run proves install and the
reading that names it `Open` and asks for its claim code, and nothing past them. What a
Plex claimed against plex.tv does is proved by no run: the claim with the operator's code
(`ARCH-R364`), the household and its sign-in over Plex (`ARCH-R371`, `ARCH-R377`), its
ratings (`ARCH-R378`), the account that claimed it (`ARCH-R382`), and the request gate's
Plex route and its stand-in for plex.tv (`C6-R27`, `C6-R28`). Each still binds.

### Credentials between plugins

Wiring hands credentials from one part to another: a curator's key to the subtitle
finder, the media server's to the request service. A credential lemonfiber holds
reaches a plugin's service only where it is that plugin's own, or where the plugin is
first-party and the credential is the stack's or another first-party plugin's.

A plugin is first-party only where this build embeds it in its first-party set: its id,
the digest of its manifest and the digest of its tree, as the signed default bundle names
them at the release the build pins. Anything else is third-party however it was
installed, a reviewed catalogue entry included. Until the bundle is embedded, the set is
empty and nothing is first-party.

A third-party substitute may be granted one named credential for a capability it fills.
The grant is part of the install or update offer and needs the operator's approval; it
is journalled, can be revoked, and is shown on the credentials surface. Without a grant,
nothing crosses to it.

## States

| State | Meaning |
|---|---|
| `conforming` | The adapter answers every operation of the contracts it speaks as the suite requires |
| `nonconforming` | An operation answered outside the contract; the plugin does not fill that capability until a live proof it passes clears the record |
| `substituted` | The operator's chosen filler serves the capability; the part it replaced is stopped, its data kept |
| `restored` | A substitution was undone; the part it replaced runs again with its data |

## Edge cases

| Situation | Behaviour |
|---|---|
| An adapter answers with a field the contract does not have, or a body larger than the bound | Refused as nonconforming for that call; the call fails closed and nothing reads the answer |
| An adapter takes a call and is cut off, or answers too late | The call fails; nothing is recorded against the plugin, and the next call is made as if it had not been |
| The stream guard's question goes unanswered | The byte request is refused, as it is for the first-party guard |
| A substitute's adapter speaks an older major of a contract the core no longer speaks | Refused at install, naming the contract and the majors the core speaks |
| The operator undoes a substitution after members used the substitute | The part that was replaced comes back with its data; what members did on the substitute stays on the substitute |
| A service that is neither the upstream of an egress guard adapter nor a plugin's one service providing `network.egress-guard` declares the privileged shape | Refused at validation, naming `service <id>.shape` |
| A plugin whose one service provides `network.egress-guard` and takes the shape is installed | Refused at install, naming `service <id>.shape`: only the bundle's assembly honours that form |
| An adapter claims an upstream release it has no recordings for | Refused at install, naming the release |
| A plugin recorded nonconforming is proved again and fails | The record stays, and the proof names each case that failed |
| A plugin's ask names a namespaced capability, its own or another plugin's | Refused at validation naming `ask <service>.capability`: a namespaced capability carries the id of the plugin it belongs to, so asking for one names a plugin |
| A plugin's ask names a service the plugin does not declare | Refused at validation naming the service and the services declared |
| A plugin asks for a capability nothing installed claims | Listed as unfilled, naming the plugin's service as what asked (F4-R9) |
| A plugin asks for one filler of a capability several claim and the operator chose none | Settled by the stack's own choice for that capability, as the stack's ask is; contested only where the stack has none (F4-R8) |
| A plugin's service asks for a capability it provides | Refused at validation naming the service and the capability: nothing asks itself |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **F14-R1** | Every capability in the vocabulary MUST have a published, versioned contract generated from the core's port types, and the core MUST reach every service only through a contract it speaks. |
| **F14-R2** | The core MUST hold no code specific to any service, and an architecture check MUST refuse a bundled service's name in core code outside the bundle, except a name that is also a word the core owns for a capability or concept (the front door, `invite.decline`, `request.gate`), the name of a native API (`ARCH-R18`), a product's name in words telling a household what to install on its own devices, and a name an earlier release or its service wrote, read only by a journalled migration or for a stack being upgraded. |
| **F14-R3** | A service MUST declare the contracts it speaks, and a manifest MUST NOT name an in-process adapter. |
| **F14-R4** | Every answer from an adapter MUST be held to its contract's schema and bounded in size and time, and an answer outside them MUST be refused and MUST NOT be read. |
| **F14-R5** | The core MUST reach an adapter only with a key minted for that plugin alone, on a network shared only by the core, the adapter and its upstream, and an adapter MUST NOT be given a credential lemonfiber holds for anything else. |
| **F14-R6** | A plugin MUST NOT fill a capability unless its adapter conforms to that capability's contract, proved by recordings against its pinned upstream and by a live conformance pass at install; an install or update MUST refuse a plugin any case of whose contracts fails or has no recording, first-party adapters MUST be held to the same suite, and the core MUST NOT build while a first-party adapter the bundle pins leaves a case of a contract it speaks failing or unrecorded; a first-party plugin the bundle assembles, which has no adapter, MUST fill a capability only through its claims, each proved against its recordings as `F9-R2` holds a bundled service's. |
| **F14-R7** | Every part of the bundle MUST be a first-party plugin, installed, updated, removed and validated by the path any plugin takes, and the bundle and its first-party manifests MUST be embedded in the binary. |
| **F14-R8** | The vocabulary MUST name `proxy.front`, `dashboard.show`, `quality.sync`, `archive.extract`, `stream.guard`, `invite.decline` and `request.gate`, each with a contract, and every capability in the vocabulary MUST be asked by something in the bundle or by the core over its contract. |
| **F14-R9** | A plugin MAY ask for capabilities and MUST NOT link to a service by name. |
| **F14-R10** | The stream guard's filler MUST enforce the guard the media server's filler declares, and every location the core gives a member MUST be built from templates the media server's filler declares. |
| **F14-R11** | Substituting a filler MUST stop the part it replaces and take it out of its form while keeping its configuration and data, and MUST journal the choice; undoing it MUST restore the choice and bring that part back with its configuration and data; and the rehearsal MUST say what does not carry over, read from the contracts ([ARCH-R362](../../../20-architecture/contracts/capability-contracts.md)): each kind of thing a capability the stopped part fills declares its filler holds, less each kind the substituted capability's contract carries where the part and its replacement both speak it; where the capability is `library.curate`, the part a curator the operator chooses replaces MUST be every other curator each of whose media types the chosen one files, a curator's media types being those of the upstream it fronts where it is an adapter, every ask of `library.curate`, one asking for every filler included, MUST reach none of those, and a curator filing none of the chosen one's media types MUST NOT be stopped; choosing a curator MUST be refused, changing nothing, where another curator files both one of its media types and a media type it does not, naming that curator, the media types both file and those only that curator files; where the capability is `media.serve`, the part a media server the operator chooses replaces MUST be every other media server that serves films or series and each of whose media types is served by the chosen one or by a media server that serves neither films nor series and is published to the household itself; every other media server MUST NOT be stopped; choosing a media server MUST be refused, changing nothing, where the filler of `media.serve` now serves films or series and the chosen one serves neither, or where a media type that filler serves would be served neither by the chosen one nor by a media server that serves neither films nor series and is published to the household itself, naming that filler, the media types left with nothing to serve them and, where this build carries one, what to install first; undoing a choice MUST NOT be refused for the media it leaves; and a part an earlier choice stopped that this rule does not stop MUST start again, with its configuration and data, at the next start of a form that holds it. |
| **F14-R12** | A plugin's service MAY declare `shape = "egress-guard"` only where it is the upstream an adapter of the same plugin fronts and that adapter speaks `network.egress-guard`, or where it is the plugin's one service and provides `network.egress-guard` itself, which lemonfiber MUST honour only where the bundle assembles the plugin and MUST refuse at install and update naming `service <id>.shape`; any other service declaring it MUST be refused at validation naming `service <id>.shape`; and lemonfiber MUST write that service's entry as every plugin's entry plus exactly the `NET_ADMIN` capability and the `/dev/net/tun` device, and MUST write neither for any other service. |
| **F14-R13** | An adapter MUST declare the upstream releases it supports, each proved by its own recordings, an install or update MUST refuse a plugin whose adapter lists a release at a digest other than the one its recordings were taken from, and the core MUST NOT compare versions. |
| **F14-R14** | `media.serve`, `indexer.search`, `library.curate` and `identity.source`, each of which a second plugin fills, MUST each be proved by a substitute other than its first-party filler, run end to end against its pinned upstream through install, its first-run flow, conformance, substitution, the features the capability serves, and undo, `library.curate` by one curator substituting another for a media type both declare; a substitute whose upstream is claimed against an account outside the house MUST also be run unclaimed through install and the reading that names it `Open`. |
| **F14-R15** | Every first-party plugin MUST live in a repository of its own, every first-party adapter MUST be built on the adapter kit, and every image a first-party plugin builds MUST be published from every commit on its repository's `main` and by the release train (`OPS-R90`). |
| **F14-R16** | An answer outside a contract MUST be recorded against the plugin with the capability, the operation, why and when, and a plugin recorded nonconforming for a capability MUST NOT fill it until it passes a live proof run after the record; updating it, installing it again and proving it again MUST each run that proof, and a passing proof MUST clear its records. A call no whole answer came to, because the adapter was not reached, was cut off once it had taken the call, or did not answer in time, is no answer: the call MUST fail and MUST NOT be recorded. |
| **F14-R17** | The installed plugins as `lemonfiber plugin installed` and `GET /api/plugins` answer them MUST name, for each plugin, every capability it is recorded nonconforming for, with the operation, why and when, and nothing a member is shown MUST name it. An act that cannot go on because a plugin is recorded nonconforming, and `lemonfiber seed`, `status` and the doctor, MUST name the plugin, the capability, why and since when, and `lemonfiber plugin prove <plugin>`, and MUST NOT say only that it cannot be asked. |
| **F14-R18** | A credential lemonfiber holds MUST reach a plugin's service only where it is that plugin's own, where the plugin is first-party and the credential is the stack's, or where both the plugin and the credential's owner are first-party. |
| **F14-R19** | A plugin MUST be first-party only where the build embeds its id, the digest of its manifest and the digest of its tree in its first-party set, as the signed default bundle names them at the release the build pins, or, once it is installed, as the bundle of an earlier release named that same id (`ARCH-R1001`); any other plugin MUST be third-party however it was installed. |
| **F14-R20** | A third-party plugin MAY be granted one named credential for a capability it fills, and each credential a connection made for one of its asks would carry, as the core derives it; each grant MUST be part of the install or update offer and approved by the operator credential by credential, MUST hold the service whose credential it is and let no other service's credential cross, MUST be journalled and revocable, and MUST be shown on the credentials surface, and without a grant no credential MUST cross to it. |
| **F14-R21** | An install or update whose plugin takes the egress guard's shape MUST state in its reading each service taking it with the capability and the device it is given, MUST NOT act unless the operator approved that shape for that service apart from the offer, written `egress-guard@<service>`, and MUST refuse an approval naming a service that does not take it. |
| **F14-R22** | A plugin's service MAY ask for a core capability in the manifest's `[[ask]]`, naming the capability and optionally `each` and `media_types`; an ask naming `media_types` MUST reach only the fillers that file at least one of those media, an adapter by the media the upstream it fronts files; the manifest MUST have no field by which an ask names the service that fills it, and an ask naming a capability outside the published core vocabulary, a namespaced one included, naming a service the plugin does not declare, naming a capability its own service provides, or naming `media_types` that are empty, repeat a medium or name one outside `stack.toml`'s vocabulary MUST be refused at validation, naming the ask and what it named. |
| **F14-R23** | A plugin's ask MUST be settled as the stack's own asks of that capability are: against every installed claimant, by the operator's choice where one is recorded, otherwise by the stack's own choice for that capability, and otherwise contested or unfilled; every connection made for it MUST hand a credential only where F14-R18 or F14-R20 lets it cross, and its asker MUST join exactly the network that ask derives ([ARCH-R242](../../../20-architecture/contracts/plugin-manifest.md)) and no other on its account. |
| **F14-R24** | The wiring, as `lemonfiber wiring` and `GET /api/wiring` answer it, MUST carry every installed plugin's asks after the stack's, each with the origin of the service that asks, and a plugin's asks MUST be counted wherever the stack's are: in what nothing fills, in what a substitution changes, and in what an install would leave contested. |
| **F14-R25** | An install or update reading MUST state every ask the plugin's services would make, each with what it would reach and how that would be settled; its offer MUST be named over those asks as a part of its own, and an answer to a reading whose asks have since moved MUST be refused naming that part. |
| **F14-R26** | Where the media server is a plugin's service that speaks `identity.source`, its first-run setup MUST go over that contract with an administrator's password lemonfiber mints and keeps under that server's own setting, and the request service's `establish` MUST be given that password, and its `configure_identity` the key `ARCH-R915` names, each with the stack-network address and the `native` API of the service the adapter `fronts`; where that service declares no `native` API, the setup MUST NOT be attempted and the run MUST say so, naming the plugin. lemonfiber MUST record a password it mints for a first run under the server's pending setting before asking, as `F14-R30` does for a rotation; MUST put it in place, as the password lemonfiber holds for the server and the one its adapter signs in with, only once the adapter answers that the server took it; and MUST give a first run that is still waiting the password already pending for it rather than another. Which of two passwords the server takes, where a run was cut off between them, MUST be asked of the server before anything else signs in. Where it takes neither, both MUST be kept, the server MUST NOT be asked again until one of the two is recorded anew, and the operator MUST be told so by the act itself, `status` or the doctor, with what gives lemonfiber a password that works again: where one is set in the media server, and the command that records it. |
| **F14-R27** | lemonfiber MUST write the entry of every plugin service that speaks a contract to run as the operator's uid and gid, as the stack's own images run, and MUST write the key it asks that service with readable by that uid alone; a service that speaks none MUST be written with the user its `user_mode` names ([ARCH-R233](../../../20-architecture/contracts/plugin-manifest.md)). |
| **F14-R28** | Where an adapter's upstream needs a credential lemonfiber keeps, lemonfiber MUST be the only writer of it: it MUST write it into the adapter's configuration directory as `upstream.json`, a JSON object of named strings readable by the operator's uid alone, whenever it creates, rotates or moves that credential, and the adapter MUST read it there and MUST NOT write it. |
| **F14-R29** | An install or update MUST honour a service's `replaces` only where the plugin is first-party, which takes the place of the service the bundle reserves under that id, under the same container name, configuration directory and data; a third-party plugin declaring `replaces` MUST be refused at install and update, naming the service. |
| **F14-R30** | Where the media server is a plugin's service that speaks `identity.source`, rotating its administrator's password MUST go over that contract: lemonfiber MUST record the replacement under the server's pending setting before asking, MUST hand the adapter the replacement alone, MUST promote it and rewrite the adapter's upstream credential only once the adapter answers that the server took it, and MUST leave the password in force unchanged wherever the adapter refuses. |
| **F14-R31** | Every capability `F14-R14` does not name MUST be proved by a substitute other than its first-party filler, as `F14-R14` proves the capabilities it names. This holds for all but `archive.extract`, `torrent.crossseed`, `invite.decline`, `request.gate` and `stream.guard`, for which no second filler exists, `release.announce`, for which no maintained second filler exists, and a capability no plugin declares in `provides`, for which no filler exists to stand in for; that last exemption MUST hold only while no plugin declares the capability in `provides`, and MUST NOT cover a capability a plugin the bundle pins or offers declares, so `indexer.source`, which Trackarr declares, and `metrics.render`, which Grafana declares, MUST be proved. `owner.claim` and `indexer.pull` are facets that no filler is chosen for (`ARCH-R331`), so each MUST instead be spoken by at least two plugins, held by a test that names them. |
| **F14-R32** | `proxy.front`, `dashboard.show` and `quality.sync`, each of which a second plugin fills, MUST each be proved by the substitute named here in place of its first-party filler, as `F14-R14` proves the capabilities it names: `proxy.front` by `lemonfiber-plugins/traefik` for `lemonfiber-plugins/caddy`, `dashboard.show` by `lemonfiber-plugins/dashy` for `lemonfiber-plugins/homepage`, and `quality.sync` by `lemonfiber-plugins/configarr` for `lemonfiber-plugins/recyclarr`. |
| **F14-R33** | A substitution run MAY put two substitutes in place at once, each for a capability of its own, and MUST then prove the features the two serve together end to end as `F14-R14` proves one; `library.curate` by `lemonfiber-plugins/medusa` with `download.usenet` by `lemonfiber-plugins/nzbget` MUST be proved so, through install, first-run, conformance, both substitutions, a release Medusa snatches reaching NZBGet's queue and its status read back, and undo. |
| **F14-R34** | An install or update reading MUST name, before the yes, what each service of the plugin gets at beyond its own configuration and data: the library and whether it can change files in it, the files of another service, each port it publishes and who can reach it, the internet, another service's network, and any device or right of this machine. That a service can reach the other devices of the home network, or starts as a user its image chooses, MUST be said on an install as well, once for the plugin, naming the services, the first in the words "can reach the other devices in your home". An update's reading MUST name of these only what is new and what is taken away, and MUST say nothing of them where neither changes. That changes nothing in what is stated and approved apart from the offer (`F14-R21`, `ARCH-R238`, `ARCH-R990`). A surface MUST show an access of a kind it does not know. |

## Related

- [ADR-0041](../../../00-overview/decisions/0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md): the decision this feature carries out
- [F3](f3-stack-manifests.md): plugin manifests, and code that never runs in lemonfiber's process
- [F4](f4-capabilities.md): the capability vocabulary, fillers and substitution
- [F8](f8-recipes.md): first-run flows, which capture what an adapter is given
- [F9](f9-bundled-capabilities.md): the bundled parts' capabilities, which become first-party plugins
- [D11](../d-content/d11-watching-what-the-house-holds.md): the guard and the locations a member is given
