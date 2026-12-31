---
id: D1
title: Service auto-wiring
kind: feature
area: D
audience: operator
status: accepted
maturity: building
labels: [seed, wiring]
relates: [A7, C9, D2, E3]
---

# D1 — Service auto-wiring

**Status:** Accepted · **Audience:** Operator · **Area:** D — Content & household

---

## Purpose

Connect the services to each other, so the operator never copies an API key
between two web interfaces.

A working stack requires roughly thirty connections: each \*arr needs both
download clients registered, each needs root folders, Prowlarr must push indexers
to every \*arr, Bazarr needs Sonarr and Radarr, Seerr needs Jellyfin plus
Sonarr and Radarr, Homepage needs an API key from all of them. Every one is
configured by hand, in a different UI, by copying a value from somewhere else.

That's the half-hour of clicking that defines the current experience — and it
must be redone from scratch after any configuration loss, which is why people are
afraid to touch a working stack.

## Behaviour

### Keys are read, not asked for

Each service generates its own API key on first start and writes it to its
configuration. lemonfiber reads them directly. The operator never sees or handles
them — the copying *is* the problem being solved.

**qBittorrent is the exception, and it runs the other way.** It mints a
*temporary* WebUI password on every start and asks for it to be replaced, so
there is nothing durable to read. lemonfiber therefore mints the WebUI account
itself when the torrent client's plugin is installed: the client starts with it,
and the adapter in front of it signs in with it, so the forwarded-port push and
every curator's registration reach the client through an account lemonfiber holds
(`D1-R16`). Without it the tunnel acquires a port on every connect and cannot
apply it, which reports as healthy and costs the operator the peer connectivity
port forwarding exists to buy.

**NZBHydra2 is the other exception.** It starts with no authentication at all, and in that
state it answers a read of its whole configuration to anyone who can reach it, including the
indexer accounts it holds and their keys. An indexer account is an account somebody paid
for. Loopback binding keeps the network out, but not every other container on the stack's
network, a plugin's among them. So lemonfiber claims it over `owner.claim@1`: its plugin mints
an administrator and a password and hands them to the adapter in front of it, and lemonfiber
asks that adapter to claim NZBHydra2 at install and on every seed. The plugin's proof shows a
read of the configuration presenting nothing is refused (`D1-R22`). The connections that
reach NZBHydra2 with its API key are not affected: the key is a separate credential, and
nothing that searches through it changes.

An NZBHydra2 installed over the data of one lemonfiber already set an administrator on
keeps it: the install files that account under the plugin's secrets, and every indexer,
setting and history it holds stays as it was (`D1-R23`). An operator who later turns
authentication off has made a choice. Seed keeps that choice and reports it as drift, like
any other value (`D1-R3`, `D1-R24`). The doctor still says when nobody holds it (`D1-R26`),
and a reset claims it back. One held by an administrator lemonfiber does not hold is reported
as refused, naming the plugin's secret. lemonfiber never turns authentication off, or
replaces the service's administrator, to get back in (`D1-R25`).

**Trackarr is the third.** Its first account becomes its administrator, and once that account
exists it closes its own registration. Published on the network at its port, a Trackarr nobody
has claimed is administered by whoever on that network registers first. So lemonfiber claims it
over `owner.claim@1`: its plugin mints the password of an administrator named `lemonfiber` and
the panic password Trackarr asks its first account for, and the adapter in front of it
registers that administrator through Trackarr's own sign-up. Trackarr waits for its announce
URL, so the start that follows that URL claims it as soon as it answers, as does any later start
that addresses it while it is not lemonfiber's (`ARCH-R982`), and
every seed claims it again (`D1-R29`). The key the indexer search reaches Trackarr's Torznab
API with is that administrator's own: the adapter reads it from Trackarr signed in as the
administrator, and the operator copies none. Trackarr pauses sign-ins to a name after enough
failed ones, so the adapter keeps the mark Trackarr gives a browser that signed in, which
Trackarr lets through that pause (`D1-R30`).

A Trackarr whose first account somebody else registered is theirs. lemonfiber registers no
second account, signs in as nobody else, sends no sign-in that would count as failed against
an account it did not register, and changes nothing in it; seed reports it as refused naming
the plugin's secret, the doctor names it and the remedy, and Trackarr is a source for nobody
until it is claimed, which only a Trackarr holding no account allows (`D1-R31`). Its accounts
are rows in its database, whose directory a removal leaves, so an administrator you made is
given to lemonfiber when Trackarr is installed (`ARCH-R1106`). For one you did not make, the
remedy is removing Trackarr, deleting that directory, which the doctor names, and installing
it again (`ARCH-R987`).

### The wiring graph

| From | To | What |
|------|-----|------|
| lemonfiber | qBittorrent | **WebUI account** — minted at install, handed to the client and its adapter |
| lemonfiber | NZBHydra2 | **Authentication** — an administrator set, its password generated and recorded |
| lemonfiber | SABnzbd, NZBGet | **Usenet provider account** — the login the operator gave, set at the provider's host and read back (`ARCH-R928`) |
| SABnzbd, qBittorrent | Sonarr, Radarr, Lidarr, Bindery | Download client registration with categories |
| Prowlarr | Sonarr, Radarr, Lidarr | Indexer sync (native app sync) |
| Prowlarr | Bindery | Indexer endpoints, made by Bindery from the Prowlarr it is handed |
| Root folders | Every \*arr | Per media type, under `/data/media` |
| Sonarr, Radarr | Bazarr | Subtitle provider wiring |
| Jellyfin | Seerr | **Identity source** — one household account |
| Sonarr, Radarr | Seerr | Request fulfilment targets |
| Every service | Homepage | API keys for live widgets |
| Recyclarr | Sonarr, Radarr | Quality profile synchronisation |

> **Bindery is wired differently.** Prowlarr's app sync supports a fixed set of
> Servarr applications and Bindery isn't among them. It is handed Prowlarr itself
> instead, and makes a Torznab or Newznab indexer of its own from each one
> Prowlarr holds.

**This table is a promise, not an illustration** (`D1-R18`). Every row of it is a
connection the operator is entitled to have made for them, and a row nothing makes
is a stack that starts, reports healthy, and quietly does not work — because each of
these is exactly the step whose absence is invisible until somebody asks for
something and nothing happens.

That is not hypothetical. Two of these rows were declared here and obliged by no
acceptance criterion, and both turned out never to have worked: the request
service's identity was refused on every run it ever made, and the download client
was refused by SABnzbd. Both had passing tests, because a test over a fake proves
what the author believed the service wanted rather than what it wants. Neither had
a criterion, so nothing counted them as missing.

A row added to this table therefore arrives already obliged, and one that cannot be
made yet belongs in the prose as an asymmetry — the way Bindery does above — rather
than sitting in the table unmade.

### Jellyfin as household identity is wired unconditionally

Connecting Seerr's authentication to Jellyfin is one API call and it's the
difference between a household member having one account or two. It is never
optional.

### The fulfilment targets decide what can be asked for

Seerr does not discover the \*arrs; it is told about them. Until it is, a request
reaches nothing — the household asks, the ask is accepted, and no downloader ever
hears about it, which is the failure mode this whole feature exists to prevent.

The second half matters as much as the first. Seerr offers what its configured
targets can deliver, so registering only the \*arrs actually in the stack is what
makes [D4](d4-request-flow.md)'s promise true: television is not offered where
Sonarr is not running. Registering one that is absent would offer the household a
thing that cannot arrive.

A target keeps the quality profile and root folder it fetches at while the curator it
reaches holds them, so a choice the operator made in Seerr stands. One the curator does
not hold is replaced with the one a new registration is given. A change of curator
needs it: the target at a route names the profile and folder of the curator that
fulfilled it before, and the request gate refuses a request at a profile or folder the
curator it asks does not hold.

### Idempotent, and drift-aware

Running seed twice changes nothing. Crucially, it does **not** re-assert values
the operator has since changed — that's [C9](../c-trust/c9-drift.md), and it's
what makes seed safe to run on a stack someone has tuned.

### Partial success is reported precisely

Some services will be unavailable — not in the active form, still starting,
unhealthy. Seed wires what it can, reports exactly what it couldn't and why, and
is re-runnable to complete the rest. It does not fail wholesale because Lidarr
isn't running.

### Verified, not assumed

After writing, each connection is read back. "Registered SABnzbd in Sonarr" means
Sonarr was asked and confirmed it.

### Fast enough to be routine

The target is under a minute. Seed being cheap is what makes configuration
disposable — and disposable configuration is what makes the stack safe to
experiment with.

### On the companion

Seed makes the thirty connections, and the companion may run it
([N7](../n-companion/n7-moving-in.md)). That is safe from a phone for two
reasons this feature already requires: a second run with nothing changed writes
nothing (`D1-R2`), and a value the operator set is kept rather than overwritten
(`D1-R3`). `N7-R15` offers the run and shows each connection in the state it
ended in; `N7-R16` forbids offering to overwrite the operator's value.

*Partial success is reported precisely* is the property that has to survive a
small screen. `N7-R1` requires what could not be carried shown with a reason for
each, and not subordinated to a success message — twenty-eight connections of
thirty is a success by any count, and the two that failed are the entire content
of the report. Because seed is re-runnable, `N7-R9` requires a run that carried
nothing told apart from one that has not run; with no shell to check, those look
identical.

*Verified, not assumed* is what gives the app something honest to render. Where a
connection was read back it is sound; where it could not be read back, `N7-R7`
requires that shown as its own answer rather than as sound, because an
unverifiable wiring rendered green is worse than showing nothing. Where the stack
attaches a severity, `N7-R8` requires both what would break and what would put it
right — away from the machine, the second is the only half that can be acted on.

Idempotence is not rehearsal. Running seed twice changing nothing is a property
of the operation; a run that deliberately writes nothing is a rehearsal, and
`N7-R10` holds it to the labelling `N6-R1` requires everywhere else.

### The request service reaches the curators through a gate

Seerr is household tier, and a key to a curator or to the media server is administration
of that service. So the connections *curator → Seerr* and *media server → Seerr* are
made through the request gate
([ADR-0032](../../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md)).
Seerr is registered with each curator at the gate's route for the media type it files
and holds a token lemonfiber minted for that route; the gate asks the curator's adapter
over `library.curate` with a request key of its own and holds no curator's key
([ADR-0060](../../../00-overview/decisions/0060-the-request-gate-asks-a-curator-over-its-contract.md),
`D1-R19`). Once Seerr is initialised, lemonfiber speaks to it with Seerr's own key, and
the administrator's password the initialising sign-in carried is rotated (`D1-R20`). It
is sent again each time the household moves to another media server, to sign Seerr's
owner in there, as a new password that is replaced right after (`D1-R32`). A stack whose
Seerr already holds the keys has them taken back, each move proved through Seerr before
anything is revoked (`D1-R21`).

## States

Per connection:

| State | Meaning |
|-------|---------|
| `pending` | Not yet attempted |
| `wired` | Written and read back successfully |
| `already-wired` | Present and correct; no action taken |
| `drifted` | Present but differing from lemonfiber's baseline — preserved |
| `noted` | Something the operator is told that is no fault and that no run changes; it says what to do. It changes neither the exit code nor the overall verdict of a seed, on any surface |
| `skipped` | Prerequisite service unavailable |
| `failed` | Attempted and rejected |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Service still starting | Wait briefly, then `skipped` with a note that re-running will complete it. |
| Service in the stack but not the active form | `skipped`, not `failed`. Expected and normal. |
| NZBHydra2 found without authentication | Turn it on, keeping everything it holds; read the indexers back. |
| The operator turned NZBHydra2's authentication off | Keep it, report it as drift, and the doctor reports the exposure; a reset turns it back on. |
| The recorded NZBHydra2 password is missing or refused | Report it as refused, naming the setting; never turn authentication off to get back in. |
| NZBHydra2's health check reads a page authentication now guards | The stack's check reads a path NZBHydra2 answers without a credential, so turning authentication on never reads as unhealthy. |
| A claim leaves a part `Open`, or leaves a part lemonfiber has not recorded as claimed held by nobody once it has settled, or its adapter does not answer | Stop that service again with each service started `with` it, report the claim as failed saying why, and exit non-zero, as a reset that could not claim a part back does: a part nobody holds answers whoever on the network registers first (`ARCH-R982`). |
| The adapter of a part lemonfiber recorded as claimed cannot confirm who holds it within the patience | Leave it running and keep the record, report its claim as one that could not be checked, naming the service, its adapter and why, and exit non-zero as a failed seed does, never as `LIFE-18` or `LIFE-19`; stop it only where it answers `Open` and the claim then fails (`ARCH-R982`). |
| A part lemonfiber recorded as claimed is stopped, as one is that a switch to another service replaced | `skipped`, not `failed`: name it as not running and not asked, and keep its record. Where the engine does not say whether it runs, ask who holds it as of one that runs (`ARCH-R982`). |
| The part was claimed under an earlier install of its plugin, or an update changed it, and its adapter cannot confirm who holds it | Its record does not hold for this install: treat it as one lemonfiber has not recorded as claimed, and stop it (`ARCH-R982`). |
| A part claimed against an account outside the house still waits for the operator's code | Where it runs all the same, report it `Open` naming that code, stop it again with each service started `with` it, and exit non-zero; an install never starts it, and says where the code is shown and which command enters it (`ARCH-R329`, `ARCH-R982`). |
| A part the seed could not claim cannot be stopped either | Raise `LIFE-19`, naming the service and why it could not be stopped (`ARCH-R982`). |
| API key not yet generated | Service hasn't completed first start. Wait, then skip. |
| Service rejects a value | Report the service's own error message; don't paraphrase it into something vaguer. |
| Root folder path doesn't exist | Create it if within the data root; refuse and explain if outside. |
| Operator changed a wired value | Preserve it ([C9](../c-trust/c9-drift.md)); report as drift, don't revert. |
| Download client already registered under a different name | Detect by connection details, not by label. Don't create duplicates. |
| Seed run before any content exists | Fine. Wiring is independent of content. |
| Seerr already using local accounts | Report the conflict; switching identity sources affects existing users, so it needs consent. |
| Two \*arrs claiming the same root folder | Refuse and explain — this causes import conflicts later. |
| Service upgraded with a changed API | Detect the version and report unsupported rather than writing something malformed. |
| Seed interrupted partway | Safe. Each connection is independent; re-running completes the rest. |
| A media server lemonfiber does not run | Wire it once the operator connected it ([somebody's own media server](../../../20-architecture/somebodys-own-media-server.md)). |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **D1-R1** | Service API keys MUST be read from service configuration, never requested from the operator. |
| **D1-R2** | Seed MUST be idempotent; a second run with no changes MUST make no writes. |
| **D1-R3** | Seed MUST NOT overwrite values that have drifted from lemonfiber's baseline. |
| **D1-R4** | Each connection MUST be read back and verified after writing. |
| **D1-R5** | Unavailable prerequisites MUST produce `skipped`, not `failed`. |
| **D1-R6** | Partial completion MUST report exactly which connections were not made and why, and MUST be resumable by re-running. |
| **D1-R7** | Seerr MUST be configured to authenticate against Jellyfin. |
| **D1-R8** | Existing connections MUST be detected by connection details rather than label, to avoid duplicates. |
| **D1-R9** | Root folders MUST be created when within the data root, and refused with an explanation when outside it. |
| **D1-R10** | Two \*arrs sharing a root folder MUST be refused with an explanation. |
| **D1-R11** | Service-reported errors MUST be surfaced verbatim rather than paraphrased. |
| **D1-R12** | An unsupported service API version MUST be reported rather than written to. |
| **D1-R13** | Interruption MUST leave every completed connection intact and valid. |
| **D1-R14** | A full seed against a healthy stack SHOULD complete within 60 seconds. |
| **D1-R15** | Bindery MUST be handed the indexer search itself, its address and its key, and the Torznab and Newznab endpoints it searches over MUST be those it makes from it; that it is not among the applications Prowlarr syncs MUST be documented in-product. |
| **D1-R16** | lemonfiber MUST mint the torrent client's WebUI account at install, hand it to the client before it first starts and to the adapter in front of it, and MUST NOT leave the client on the temporary password it makes for itself. |
| **D1-R17** | Each curator that fulfils requests MUST be registered with the request service as a fulfilment target, and one absent from the stack MUST NOT be; where a target the request service holds fetches at a quality profile or files into a root folder that the curator it reaches does not hold, as where another curator has come to fulfil its media type, that one MUST be replaced with the one a target registered anew with that curator is given, and one the curator holds MUST be kept as the target holds it. |
| **D1-R18** | Every connection named in the wiring graph MUST be made where the services at both ends are in the stack, and each MUST be proven against the service that received it rather than against a stand-in for it. |
| **D1-R19** | The request service MUST reach each fulfilling curator and the media server only through the request gate: each curator MUST be registered with it at the gate's route for the media type it files and with the token lemonfiber minted for that route, never with the curator's own key, and it MUST be left holding no media server API key and no media server administrator's session ([ADR-0032](../../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md)). |
| **D1-R20** | Once the request service is initialised, lemonfiber MUST authenticate to it with the request service's own API key, and MUST hand the media server administrator's password neither to it nor to the adapter in front of it, save where its owner has yet to sign in through the media server (`ARCH-R1056`, `D1-R32`); a filler that does not declare that read counts as one whose owner has, and where one that declares it does not answer, the password MUST NOT be handed over and seeding MUST report why. Before it hands that password over, the initialising sign-in included, lemonfiber MUST write down that a replacement is owed, and MUST NOT hand it over where that cannot be written or where it keeps no such password. It MUST replace the password right after, whatever the sign-in came to and whatever was done with the password. A replacement that was not made MUST be made first thing by the next seed, and the doctor MUST name it until then. |
| **D1-R21** | Where the request service is found holding a credential of an \*arr or of Jellyfin, lemonfiber MUST move it to the request gate and prove the move through the request service before revoking anything, MUST then revoke or rotate every credential the request service held, and MUST report any consumer the rotation could not update. |
| **D1-R22** | lemonfiber MUST claim NZBHydra2 over `owner.claim@1` at install and on every seed, with an administrator and a password its plugin mints and hands to the adapter in front of it (`ARCH-R328`, `ARCH-R329`), and the plugin MUST prove that a read of its configuration presenting nothing is refused. |
| **D1-R23** | Where NZBHydra2 is installed over the data of one lemonfiber set an administrator on, the install MUST file that administrator and password under its plugin's secrets (`ARCH-R315`) and MUST NOT remove or change any indexer, setting or history the service holds. |
| **D1-R24** | Where NZBHydra2 that lemonfiber claimed is found open again, seeding MUST keep it and report it as drift, and a reset MUST claim it back. |
| **D1-R25** | Where NZBHydra2 is held by an administrator other than the one lemonfiber holds, seeding MUST report it as refused naming the plugin's secret, and MUST NOT turn the service's authentication off or replace its administrator. |
| **D1-R26** | The doctor MUST report an NZBHydra2 that nobody holds or that somebody else holds, naming the service and that a seed or a reset claims it. |
| **D1-R27** | Where Plex is the media server, seeding MUST link the request service to it in the mode `C6-R26` names, through the request gate (`C6-R27`), and the doctor MUST report on every run the mode, whose Plex account the request service's owner is, whether members can sign in to its page with Plex, and in `owner` mode, as a standing notice, that it holds a token of the operator's own Plex account ([ADR-0057](../../../00-overview/decisions/0057-plex-serves-the-household-without-handing-out-its-owners-token.md)). |
| **D1-R28** | Where Plex is the media server, a household member MUST be able to ask for a title through lemonfiber's own surfaces, which ask the request service on their behalf, in every mode; the request service's own page MUST offer members Plex sign-in only in `owner` and `fronted`. Where an ask lemonfiber keeps for approval waits for a title, another member's ask for that title that would wait for approval MUST join it: that member MUST be told only that it waits for approval, never who else asked; approving it MUST fulfil every member on it; declining it or letting it expire MUST tell each member on it, dropping none; and the operator MUST see it as one ask naming every member on it. Where the request service holds another member's request for a title that waits for approval, a member's ask for it MUST likewise be told only that it waits for approval, MUST be fulfilled where that request is approved, and where that request is declined MUST be asked for as their own, or read as declined with why where it cannot be, never dropped. |
| **D1-R29** | lemonfiber MUST claim Trackarr over `owner.claim@1` at each first start of it (`ARCH-R982`) and on every seed (`ARCH-R329`), with an administrator named `lemonfiber` whose password and panic password its plugin mints and hands to the adapter in front of it, registered through Trackarr's own sign-up while Trackarr holds no account at all, and MUST register no account where Trackarr holds one. |
| **D1-R30** | Trackarr's adapter MUST hand on, as the key of the Torznab API `indexer.source` answers, the key of the administrator lemonfiber claimed, read from Trackarr signed in as that administrator; while Trackarr is anything but `Ours` it MUST hand on no key, and the plugin MUST declare no key the operator gives. The adapter MUST keep, in its own configuration, the mark Trackarr sets on a sign-in as that administrator, and present it with each sign-in, so that failed sign-ins others send under that name do not pause its own. |
| **D1-R31** | Where Trackarr's administrator is an account lemonfiber did not register, seeding MUST report it as refused naming the plugin's secret; the adapter MUST NOT register, sign in as, change or remove any account Trackarr holds, and MUST NOT send a sign-in Trackarr would count as failed against an account lemonfiber did not register; the indexer search MUST be handed no Torznab API of it; and the doctor MUST report it, naming the service, that only a Trackarr holding no account can be claimed, and as the remedy removing Trackarr, deleting the directory its database keeps its accounts in, which the doctor names by its path, and installing Trackarr again (`ARCH-R987`). |
| **D1-R32** | Where the chosen media server is another than the one the request service signs its household in through, seeding MUST first point the request service at the chosen one, and then sign its owner in again through it as the account it already is. The password that sign-in carries MUST be a new one, which the chosen media server took just before, and MUST be replaced again right after it, whatever the sign-in came to: accepted, refused, cut off or unanswered (`D1-R20`). Where the media server cannot be asked or does not take the new password, the sign-in MUST NOT be made, and seeding MUST report that. Each time, the password in force MUST be kept until the media server has taken the one that replaces it; a replacement after the sign-in that fails MUST be reported as failed and made on the next seed. A request service whose owner has no account of a media server MUST be left as it is and reported. |
| **D1-R33** | Where the request service cannot sign a household in through the chosen media server, the rehearsal of that choice MUST say so before the yes and before anything else, naming both, where the request service declares the media servers it signs in through (`ARCH-R1043`), and MUST say that it is not known where it declares none, and seeding MUST report it as failed, naming both and what to do: choose another request service or another media server. It MUST NOT be reported as unmatched. |
| **D1-R34** | Before the yes to a choice that moves the household to another media server, the rehearsal MUST name each member whose requests stay behind in the request service and how many: every request already decided, and with it the message that it has arrived. Where the request service does not answer, it MUST say that this is not known. |
| **D1-R35** | While a part is closed because lemonfiber does not hold it yet (`ARCH-R1044`), `up`, an update, a setting changed or a secret entered that starts it, `status` and `doctor` MUST each name it, say that nobody in the household can reach it yet and why, and name the command that opens it: `lemonfiber seed`, or what the last seed said must be done first. A part closed so MUST NOT be reported as failed or as running for the household. Where the household would look for it, on its front page, on a bundled dashboard and in the app, it MUST be shown as not ready yet, in the household's words and with no link, and never as broken; a dashboard that cannot say that MUST leave it out until it is open. |

## Related

- [C9 Drift detection](../c-trust/c9-drift.md) — what protects operator edits
- [A7 Credential management](../a-getting-started/a7-credential-management.md) — service-generated keys
- [D2 Quality presets](d2-quality-presets.md) — what Recyclarr syncs
- [E3 Backup & restore](../e-maintenance/e3-backup-restore.md) · [J6 Recovery](../../journeys/j6-recovery.md)
