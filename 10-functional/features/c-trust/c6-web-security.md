---
id: C6
title: Web UI security & binding policy
kind: feature
area: C
audience: operator
status: accepted
maturity: building
labels: [security, web]
relates: [A7, B6, C1, D6]
---

# C6 — Web UI security & binding policy

**Status:** Accepted · **Audience:** Operator · **Area:** C — Trust & correctness

---

## Purpose

Serving a web UI turns lemonfiber into a network service. That web UI can start,
stop and reconfigure the entire stack, read logs, and reach every credential the
system holds. It is the most privileged surface in the product.

Meanwhile the household needs Jellyfin and Seerr reachable from the TV and
their phones. So "bind everything to loopback" is not achievable, and "bind
everything to the network" is not acceptable.

This feature defines which surfaces are exposed, to whom, and what must be true
before exposure is permitted.

## Behaviour

### The binding policy is two-tier

| Tier | Services | Default binding | Rationale |
|------|----------|-----------------|-----------|
| **Admin** | The \*arrs, SABnzbd, qBittorrent, Bindery, Prowlarr, NZBHydra2, lemonfiber's own UI | `127.0.0.1` | Full control over the system. Only the operator needs them. |
| **Household** | Jellyfin, Seerr, Calibre-Web-Automated, Audiobookshelf, Homepage | LAN | Useless if unreachable from a TV or phone. |

This is stronger than the common practice of binding everything to `0.0.0.0`,
which exposes every admin service — most with weak or disabled default
authentication — to every device on the network, including ones the operator
doesn't administer.

### What "LAN" means to a container, stated honestly

The admin tier is exact: `127.0.0.1`, and nothing else resolves to it.

The household tier cannot be, and pretending otherwise would be the dishonesty
this feature exists to avoid. A published container port takes a host address,
and the stack has no way to learn which of the host's addresses is the LAN one —
that varies by machine, changes with DHCP, and is different again on a laptop
that moves. So the household tier's default is every interface, and the operator
is told so plainly rather than being sold a precision that isn't there.

What the stack owes in exchange is a single, documented knob that narrows it — a
publish address the operator can pin to one interface — and a diagnostic that
reports what is *actually* listening rather than what was intended (`C6-R17`,
`C6-R13`). "Bound to the LAN" is the intent; "published on every interface unless
you say otherwise" is the fact, and the fact is what gets written down.

### A household service answers where the household opens it

Some services answer only the addresses they are told, and refuse a request that names
any other. That is a protection worth keeping: a page on the internet cannot have a
browser in the house read such a service by pointing a name of its own at it. But a
service told `localhost` alone is published to the house and answers nobody in it, and
nothing on the screen says why. So lemonfiber tells each one where the household reaches
it, and nothing more (`C6-R36`). An operator who opens it at another address adds that
address, and the ones lemonfiber gave stay.

### Admin exposure requires authentication, enforced by refusal

Binding lemonfiber's own UI beyond loopback is opt-in, and is **refused** unless
authentication is configured. Not warned about — refused. A warning that can be
clicked past is how unauthenticated control surfaces end up on networks.

If authentication is later removed while LAN-bound, the binding reverts to
loopback immediately.

### Honest about transport

On a LAN, lemonfiber serves plain HTTP unless the operator has arranged
otherwise. It says so, rather than implying protection it doesn't provide.

Self-signed TLS is available but **not enabled by default**: it trains operators
to click through certificate warnings, which is a worse security outcome than
honest HTTP on a trusted local network. The [Caddy overlay](../b-running/b1-forms.md)
provides real certificates for operators who want them.

### A certificate the companion pinned does not change quietly

A phone paired to this stack holds the fingerprint of the certificate it was
introduced to ([ADR-0018](../../../00-overview/decisions/0018-trusting-a-stack-over-the-local-network.md)),
and refuses a connection presenting a different one. That refusal is the point,
and it is indistinguishable — to the operator, at the moment it happens — from
an impostor on the network.

So replacing the certificate is an act the stack announces before it performs,
naming re-pairing as the consequence. The alternative is an alarm that fires for
routine maintenance, which is an alarm people learn to click through, and a
security control nobody reads is not one.

Where the stack is not the thing renewing — the [Caddy overlay](../b-running/b1-forms.md)
obtaining real certificates, which rotates on its own schedule — it cannot make
that promise, and says so when the pairing material is produced rather than
letting every paired device find out at the next renewal.

### Session handling is conservative

Sessions expire. Credentials are stored hashed with a modern password-hashing
function, never reversibly. Failed attempts are rate-limited. State-changing
requests are protected against cross-site request forgery.

None of this is novel; it's the standard set, and the specification records it so
that omission is a defect rather than an oversight.

### The web UI is not a proxy for admin services

lemonfiber's UI does not tunnel to Sonarr's web interface. Doing so would
effectively expose every admin service through one authenticated hole, and one
authentication bug would expose all of them.

### A household service holds another's administrative credential only for one operation

The tiers sort *surfaces*: whatever can control the stack sits at `127.0.0.1`. A
credential can cross that line without a surface doing so, and one does: the decline
service answers an invitation: it closes one the invitee refuses (`D6-R15`) or nobody
took up in time (`D6-R21`), and ends a one-time code after its first use (`D6-R32`). It
also lets an account in again 15 minutes after the media server locked it (`D6-R38`). It
sets no password with that credential; a chosen one is set as the person (`D6-R25`). It
faces the household and acts at any hour, and disabling or removing a Jellyfin account
needs a credential that is administrative there. No Jellyfin version offers anything
narrower
([ADR-0029](../../../00-overview/decisions/0029-a-household-service-declines-an-invitation-with-one-key.md)).

So the exception is narrow and stated. A household-tier service may hold such a
credential only where one operation must be answerable at household reach at any
hour. It holds that credential alone, performs that operation through a fixed set
of calls, and is confined: no data mount, a read-only root, no kernel
capabilities, and no network reach beyond the service it acts on and the port it
publishes. What the credential could do if stolen is stated beside it (`A7-R9`).

There is no other exception. Homepage does not hold the Jellyfin key: a dashboard
widget is not one operation that must answer at any hour, so Jellyfin's widget
shows no numbers.

### The request service reaches outside only through its egress

The request service faces the household, and with the request gate between it and the
curators and the media server, a compromise of it is bounded by what it can reach. Its
catalogue still needs the world: it lists titles from TheMovieDB, and in `owner` mode it
signs members in at plex.tv. So it has no route off the host of its own. It reaches
outside only through an egress service beside it, which answers nothing but a tunnel to
port 443 of a host its list names and carries the request service's own TLS, so it reads
nothing it carries. By default the list names `api.themoviedb.org`, and `plex.tv` while
the Plex link is in `owner` mode; in `fronted` mode plex.tv resolves to the gate
(`C6-R28`) and the list does not name it.

The request service's features that reach further, metadata from TheTVDB, ratings, the
Plex watchlist, the anime list and its own cache of artwork, are each an operator
setting, off by default, and opening one adds exactly that feature's hosts to the list;
the artwork TheTVDB serves is fetched only where both TheTVDB and the artwork cache are
open. The doctor names each feature that is closed and the setting that opens it, so a
missing rating reads as a choice and not a fault. Each host is read from the request
service's source at the version the stack pins, naming the file and line it was read
from, and moving that pin without reading them again fails the plugin's checks.

The request service is told through its adapter to reach those hosts through its egress
and the stack's own services directly, and which hosts its egress carries, so it fetches
artwork itself only where the artwork cache is open. It is told on every apply where what
it holds differs from what it would be told. Each such write is rehearsed and journalled
as the adapter's other writes are, and the request service is restarted after one that
changed anything, since it reads its proxy only as it starts.

### Jellyfin answers one origin

Jellyfin allows cross-origin requests from any origin by default, and an empty
allow-list means the same. The stack names one origin instead, the household
front door's (`G5`), and changes it when the front door's address changes.
Jellyfin's own web client is served from Jellyfin's origin and needs none, and the
decline page reaches Jellyfin only through its own origin, server-side.

### The policy is checked, not just configured

A [diagnostic check](c1-diagnostics.md) verifies actual bindings against the
policy. Configuration drift, a manual compose edit, or a service defaulting
differently after an upgrade must be detected — the check asks what is actually
listening, not what was intended.

## States

| State | Meaning |
|-------|---------|
| `loopback` | Admin surfaces on `127.0.0.1`; household surfaces on the LAN. Default. |
| `lan-admin` | lemonfiber's UI is LAN-bound with authentication configured |
| `refused` | LAN binding requested without authentication |
| `policy-violation` | An admin service found bound beyond loopback |
| `proxied` | Caddy overlay active; real certificates in use |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| LAN binding requested without auth | Refuse. Explain how to configure authentication. |
| Auth removed while LAN-bound | Revert to loopback immediately and state why. |
| An admin service found on `0.0.0.0` | Report as `policy-violation` with the service named and a remedy. |
| Operator deliberately exposes an admin service | Permitted with explicit acknowledgement; recorded so diagnostics stop reporting it as unintentional. |
| Weak password set | Enforce a minimum; state the reasoning without lecturing. |
| Repeated failed logins | Rate-limit and record. Report as a condition if sustained. |
| Docker publishes a port bypassing the host firewall | Warn — Docker's port publishing bypasses some host firewalls, which surprises operators who believe they're protected. |
| IPv6 present | Apply the same policy to IPv6 bindings. A loopback-only policy that leaves `::` open is not loopback-only. |
| Operator on an untrusted network (café, shared flat) | The LAN tier assumes a trusted network. State that assumption plainly. |
| Reverse proxy terminates TLS upstream | Detect and don't duplicate; trust forwarded headers only from configured sources. |
| Session active during a credential change | Invalidate existing sessions. |
| The certificate a companion pinned is about to be replaced | Announce it before replacing it, naming re-pairing as the consequence. A pinned device refuses afterwards, and a refusal nobody was warned about is read as a fault. |
| Renewal is performed by something the stack does not control | Say so at pairing. The stack cannot promise a warning it will not receive, and an unkeepable promise is worse than the absence of one. |
| Household service needs to be reachable but the network is untrusted | Explain the trade-off; do not silently expose. |
| A plugin adds a service that will listen | It declares which tier it belongs in, and lemonfiber assigns the address. A plugin that could write its own address could put an admin surface on the LAN without touching anything this feature inspects. |
| A household service needs another service's administrative credential | Only for one operation that must answer at any hour, held alone, through fixed calls, and confined (`C6-R20`). Anything else keeps to the admin tier. |
| The request service needs to reach the curators and the media server | Through the request gate, which holds the media server's credential and a request key on each curator's adapter, hands the request service only tokens of its own, answers a fixed list of calls and refuses the rest (`C6-R22`–`C6-R25`, `C6-R29`, `C6-R30`, [ADR-0032](../../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md), [ADR-0060](../../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md)). |
| The front door's address changes | Jellyfin's allowed origin changes with it (`C6-R21`). An empty list is never written, because Jellyfin reads it as every origin. |
| The address recorded for the household, or the domain, changes | Each service that answers only the addresses it is told is told the new one, and answers the old one no longer unless the operator named it (`C6-R36`). |
| A plugin's service is bound to the wrong tier | Caught the way every other wrong binding is caught: by checking what is actually listening against the policy (`C6-R13`), not by trusting what was declared. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **C6-R1** | Admin services MUST bind to loopback by default. |
| **C6-R2** | Household-facing services MUST bind to the LAN by default. |
| **C6-R3** | No **admin** service MAY bind to all interfaces by default. |
| **C6-R4** | LAN binding of lemonfiber's UI MUST be refused unless authentication is configured. |
| **C6-R5** | Removing authentication while LAN-bound MUST immediately revert to loopback. |
| **C6-R6** | lemonfiber MUST state plainly when it is serving unencrypted HTTP. |
| **C6-R7** | Self-signed TLS MUST NOT be enabled by default. |
| **C6-R8** | Stored authentication credentials MUST use a modern password-hashing function and MUST NOT be recoverable. |
| **C6-R9** | Sessions MUST expire, and MUST be invalidated on credential change. |
| **C6-R10** | State-changing requests MUST be protected against cross-site request forgery. |
| **C6-R11** | Failed authentication attempts MUST be rate-limited. |
| **C6-R12** | lemonfiber's UI MUST NOT proxy or tunnel to admin service interfaces. |
| **C6-R13** | Actual listening bindings MUST be verified against policy by a diagnostic check. |
| **C6-R14** | Binding policy MUST apply equally to IPv4 and IPv6. |
| **C6-R15** | Deliberate exposure of an admin service MUST require explicit acknowledgement and MUST be recorded. |
| **C6-R16** | Where Docker port publishing bypasses the host firewall, lemonfiber MUST warn. |
| **C6-R17** | The interface household services publish on MUST be operator-configurable through a single documented setting, and where it defaults to all interfaces that MUST be stated plainly alongside its consequences. Where that setting names one address other than `127.0.0.1` and other than every interface, each household port MUST also be published on `127.0.0.1`, the address lemonfiber reaches every service of the stack at from the machine it runs on. |
| **C6-R18** | A service an installed plugin adds MUST be bound by the tier lemonfiber assigns from the classification the plugin declared, and a plugin MUST NOT be able to declare an address, an interface or a published port mapping. |
| **C6-R19** | Replacing a certificate a companion may have pinned MUST be announced before it is replaced, naming re-pairing as the consequence; where renewal is performed by something lemonfiber does not control, that MUST be stated when the pairing material is produced rather than discovered at the next renewal ([ADR-0025](../../../00-overview/decisions/0025-nothing-leaves-this-machine-unpinned.md)). |
| **C6-R20** | A household-tier service MAY hold a credential that is administrative on another service only where answering an invitation, or letting a locked account in again, must be possible at any hour. It MUST then hold that credential alone, MUST do only that through a fixed set of calls, and MUST be confined: no data mount, a read-only root, no kernel capabilities, and no network reach beyond the service it acts on and the port it publishes. No other household-tier service MAY hold such a credential or an administrator's session on another service, save the request service holding a token of the Plex media server owner's own account where the operator opted in to it as `C6-R26` allows, and one that acts on another service's API MUST do so only through the request gate ([ADR-0032](../../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md)). |
| **C6-R21** | Jellyfin's cross-origin allow-list MUST name the household front door's origin and nothing else, MUST follow a change of that address, and MUST NOT be written empty or as a wildcard. |
| **C6-R22** | The request gate MUST publish no port but its `request.gate` contract port, on the loopback interface alone and reached by lemonfiber alone with the key it holds (`ARCH-R243`), and every call on a route it answers the request service on MUST present that route's token, save the calls ADR-0032 lists as answering to a member's own credential or to nobody's. Its network peers MUST be exactly the request service and what it reaches: the media server, the adapter of each curator filing series or films, and its egress service; never a curator. The request service MUST have no network path to any curator or any curator's adapter, and none toward the media server but to the media server's adapter, for its `identity.source` ask alone. This holds as well where nothing fills `request.gate`, or several do and none is chosen: the request service then runs with no way to a curator, and the start's answer, `status` and the doctor MUST name the gate that is missing and the command that brings one. The gate MUST be confined: no data mount, no engine socket, a read-only root, no kernel capabilities, no route off the host, a fence holding the rules `ARCH-R435` names, since it publishes its contract port (`ARCH-R243`), and no egress but plex.tv's `/users/account.json`, reached only as `C6-R27` and `C6-R28` name and only through the request gate's egress service, which MUST answer nothing but a tunnel to plex.tv's port 443, the gate's own TLS to plex.tv running through it (`ARCH-R498`) ([ADR-0032](../../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md), [ADR-0060](../../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md)). |
| **C6-R23** | The request gate MUST answer only the calls ADR-0032 and ADR-0060 list, by method and path, MUST build every upstream request itself from the parameters and body fields those lists name, checking each write's body against what the upstream holds, MUST refuse every other call without forwarding it, and MUST NOT pass an upstream administrator's session to the request service. |
| **C6-R24** | The request gate MUST hold the upstream credentials itself, holding for each curator only the request key `ARCH-R386` names and never the curator's own key, and MUST give the request service only tokens lemonfiber minted, one per upstream, save on the Plex route, where it admits what `C6-R27` names, kept by the gate only as hashes and by lemonfiber nowhere; each token MUST be rotatable, proven before the one it replaces is revoked, and revocable alone. |
| **C6-R25** | The request gate MUST record every call it refuses, but for one it holds back because of its media server's version, which `held_back` tells (`ARCH-R1138`), and every removal it forwards, with its time, route, method and path and never a token, a query string or a body, and a diagnostic check MUST report each since it last read the record. |
| **C6-R26** | The request service MUST be linked to a Plex media server in the mode the operator chooses, kept as `PLEX_LINK_MODE`: `managed` where absent, its owner the request service's own Plex account (`ARCH-R370`); `owner`, its owner the operator's own Plex account, signed in through Plex's own sign-in on its page so that the core never carries that account's token; or `fronted`, its owner the request service's own account, holding a gate token. Changing the mode MUST be rehearsed (`F13-R4`) and journalled (`E4-R1`); choosing `owner` MUST state in the rehearsal that a household-tier service would hold a token of the operator's whole Plex account, and what anything taking it over could then do, and MUST be confirmed by the operator. Entering or leaving `owner` for a request service already set up MUST be refused, naming that it would have to be set up again ([ADR-0057](../../../00-overview/decisions/0057-plex-serves-the-household-without-handing-out-its-owners-token.md)). |
| **C6-R27** | The request gate's Plex route MUST answer only the request service's reads of Plex that ADR-0057 lists, MUST build each upstream request with the request service's own Plex account token whatever was presented, and MUST admit, in `managed`, that account token's hash; in `owner`, a token plex.tv answers as the account that claimed Plex, asked of plex.tv's `/users/account.json` once per token and kept, with that answer, only as its hash; in `fronted`, the gate token. |
| **C6-R28** | In `fronted` mode the request service MUST resolve `plex.tv` and `discover.provider.plex.tv` to the request gate and MUST trust a certificate authority the core makes for the gate alone, whose certificate names only those hosts. The gate MUST answer the plex.tv calls ADR-0057 lists from what the core applies to it, giving each account it answers the address `<plex.tv id>@plex.invalid` and never one the household holds, MUST forward to plex.tv only `/users/account.json` presenting a token that is not its own, unchanged, as its only egress, and MUST refuse every other call unforwarded. |
| **C6-R29** | The request gate MUST answer the request service's Sonarr- and Radarr-shaped calls on a route named by the media type a curator files, `/tv` or `/movies`, by asking that curator's adapter the `library.curate` request operations (`ARCH-R385`) under its request key, as [ADR-0060](../../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md) maps each call: it MUST answer the system status, the tags, the episode list and the refresh of download tracking itself, MUST refuse a language profile read and an episode monitor write, MUST answer `404` for a title the curator does not hold, and MUST answer `503` naming the media type where the adapter answers a request operation `unsupported`. |
| **C6-R30** | Where the media server declares `native = "emby"`, the request gate MUST answer an Emby route under `/emby` in Emby's own API, on the call list and terms ADR-0032 sets for the Jellyfin route, with its key on Emby minted over `media.serve`, forwarding only to the majors of Emby the stack supports ([ADR-0060](../../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md)). |
| **C6-R31** | The request service MUST publish no port on the host, MUST be reached by the household only through the stack's proxy, by name where a domain is recorded and otherwise at the port the proxy publishes for it, 5055 ([`ARCH-R520`](../../../20-architecture/contracts/plugin-manifest.md), [`G5-R16`](../g-ux/g5-front-door.md)), MUST have no route off the host, whatever its posture, and MUST reach outside the machine only through its egress service (`ARCH-R498`), which MUST answer nothing but a tunnel to port 443 of a host its list names, the request service's own TLS running through it. The list MUST name `api.themoviedb.org`, MUST name `plex.tv` exactly while the Plex link is in `owner` mode (`C6-R26`), MUST name the hosts of each feature the operator opened under `C6-R32`, and MUST name nothing else. |
| **C6-R32** | Each feature of the request service that reaches a host outside the machine beyond its catalogue, metadata from TheTVDB, ratings, the Plex watchlist, the anime list and its own cache of artwork, MUST be one operator setting, off by default, whose opening adds exactly that feature's hosts to its egress service's list and whose closing takes them away (`ARCH-R496`); a host only two features together reach, the artwork TheTVDB serves, MUST be on the list only while both are open. The request service MUST fetch artwork itself only while the artwork cache is open. The doctor MUST name, as information and not as a fault, each such feature that is closed and the setting that opens it. |
| **C6-R33** | Each host of the request service's egress list MUST be read from the request service's source at the version the stack pins it at, naming each file and line it was read from, and the list MUST name that version; the plugin's checks MUST fail where the request service's pin names another version than the list was read at. |
| **C6-R34** | lemonfiber MUST tell the request service, through its adapter, to reach the hosts of its egress list through its egress service and every service of the stack it reaches directly, `plex.tv` and `discover.provider.plex.tv` among them in `fronted` mode, and which hosts its egress carries, on every apply where what the request service holds differs from what it would be told; each such write MUST be rehearsed (`F13-R4`) and journalled (`E4-R1`), and the request service MUST be restarted after a write that changed what it holds (`ARCH-R497`). |
| **C6-R35** | Replacing the certificate paired phones pin MUST be read before it is done. Asked bare, the core MUST replace nothing and MUST answer the certificate presented now in the form a phone compares (`N1-R73`), that every paired phone will refuse the machine until it is paired again (`C6-R19`), the device keys and push endpoints registered, that a browser reaching a surface over that certificate will meet a new one, and an offer naming the fingerprint to be replaced. The yes MUST carry that offer and the operator password in one request, and MUST be refused with a code of its own where the certificate changed since the offer; a bare confirm MUST NOT be a yes. Every surface that replaces it, the command line included, MUST go through that offer. A replacement MUST be journaled as not reversible, MUST raise an operator alert, and MUST answer the new pairing material (`N1-R62`), which the surface MUST show at once with its QR code (`G1-R15`). |
| **C6-R36** | A household service that answers only the addresses it is told MUST be told, without the operator setting anything, each address it is reached at: this machine's own name `localhost`; the address lemonfiber hands the household for it, the machine's own name on the local network among them where lemonfiber hands that out ([`G5-R8`](../g-ux/g5-front-door.md)); the address recorded as `lan-host`; and its own name under the recorded domain where that is one a network resolves ([`G5-R16`](../g-ux/g5-front-door.md)). The address handed out and the one told MUST be read from one place, so they never differ. It MUST be told beside them each address the operator names for it, and MUST be told them again when any of them changes. lemonfiber MUST NOT itself have it answer every address; an operator who does MUST be told what that opens ([`ARCH-R1007`](../../../20-architecture/contracts/plugin-manifest.md)). |
| **C6-R37** | Where the engine that runs the stack calls itself Docker's and its version is one Docker names as letting other machines on the local network reach a port published to `127.0.0.1` alone, setup, the doctor and the environment check MUST warn, naming the version found, the versions Docker names, each service of the stack published on this machine alone by the name people know it by, and that updating Docker to 28.3.3 or later cures it. It MUST NOT name a service the household can reach anyway. The warning MUST say how likely it is: the other machine has to be on the same local network, and somebody has to set up a route on it on purpose. It MUST be worded as what Docker says of those versions, never as this machine being open, since a distribution may have put the fix into an older version, and MUST NOT fail, stop or refuse anything. Two ranges count: versions before 28.0.0, and versions from 28.2.0 up to 28.3.2 where the engine says it works through firewalld, whose reload removes the protection (CVE-2025-54388). A version MUST be judged by its numbers whatever follows them, and a pre-release MUST count as before its release. The warning MUST NOT be given where the engine is Docker Desktop's or runs rootless: Docker says the second fault does not touch them, and no source says whether the first does. The warning MUST NOT be given where the version cannot be read, where the engine does not say it is Docker's, as with Podman, or where an engine in the second range does not say whether it works through firewalld. |

**Affected repos** (`GOV-R7`): `lemonfiber` writes every Compose entry
(`ARCH-R224`), so it publishes the household tier on a configurable address; it
reports the observed binding under `C6-R13`, and announces a certificate replacement
under `C6-R19` since it is the side that produces pairing material. Under `C6-R20`,
`lemonfiber-decline` builds a confined image, and `lemonfiber` runs it as its manifest
declares, gives Homepage no Jellyfin key, mints the service's key and does not publish
`JELLYFIN_API_KEY`. Under `C6-R21`, `lemonfiber` writes and checks Jellyfin's
allow-list. Under `C6-R22`–`C6-R25`, `lemonfiber-request-gate` builds its confined
image, and `lemonfiber` runs it as its manifest declares with Seerr off the default
network, mints the gate's tokens and writes its files. Under `C6-R31`–`C6-R34`,
`lemonfiber-egress` builds the egress image the gate and Seerr are carried out by,
`lemonfiber-plugins/seerr` declares the hosts Seerr reaches and its features' settings and writes
Seerr's proxy, and `lemonfiber` writes the list, keeps Seerr off every route off
the host, tells Seerr its proxy and restarts it, and names each closed feature. Under
`C6-R36`, `lemonfiber-plugins/homepage` declares which of its values holds the addresses
it answers, and `lemonfiber` writes them.

## Related

- [B6 Remote stack control](../b-running/b6-remote-stack.md) — the reason LAN binding exists
- [A7 Credential management](../a-getting-started/a7-credential-management.md)
- [D6 Household identity](../d-content/d6-household-identity.md) — who reaches household surfaces
- [C1 Diagnostics](c1-diagnostics.md) — binding verification
- [ADR-0025](../../../00-overview/decisions/0025-nothing-leaves-this-machine-unpinned.md) — why `C6-R19` exists, and what a pin permits
