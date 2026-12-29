---
id: D4
title: Household request flow
kind: feature
area: D
audience: household
status: accepted
maturity: building
labels: [household]
relates: [D1, D6, D7, D8, D11, G6]
---

# D4 — Household request flow

**Status:** Accepted · **Audience:** Household · **Area:** D — Content & household

---

## Purpose

Let everyone else in the home ask for something and then watch it, without ever
encountering lemonfiber.

This is the only feature whose primary audience is not the operator. For a
partner, a housemate, or a teenager, **the product is Seerr and Jellyfin** —
they will never see a terminal, a form, or a diagnostic. Their entire experience
is: search for something, tap request, and later it's there.

If that experience is poor, the operator hears about it constantly, and the whole
stack is judged a failure regardless of how well it's engineered.

## Behaviour

### One account, one place to ask

A household member signs in with their Jellyfin account — the same credentials
that let them watch. Seerr authenticates against Jellyfin
([D1](d1-seed.md)), so there is no second registration.

### The loop is closed for the requester

The failure mode to avoid is the request disappearing into silence. From the
requester's side:

| Stage | They see |
|-------|----------|
| Requested | Confirmation that it was received |
| Approved / declined | The outcome, and a reason if declined |
| Processing | That it's being worked on |
| Available | That it's ready, and where to watch it |

Seerr sends these. lemonfiber's job is to ensure it's configured to,
because the default of silence is what generates "did you get my request?" —
which is precisely the interruption the operator installed this to avoid.

### What can be requested reflects what's actually configured

Requesting television is meaningless if Sonarr isn't running. The request surface
reflects the active configuration, so a household member is never offered
something the stack cannot deliver.

### Failures are communicated, not swallowed

A request that can't be fulfilled — nothing available, repeated download failure,
too new — must reach the requester. Silence is read as being ignored, and the
requester's next move is to ask the operator in person.

### The operator sees household activity

Pending requests, and anything failing to fulfil, surface in lemonfiber's
dashboard. The operator shouldn't need to open Seerr to know something needs
attention.

### A second request is refused, not merged

The request service holds one request per thing, by the person who asked first. A
second person asking is told it is already coming rather than being added to it, so
there is no list of requesters to notify when it lands — they find it there, the way
they would find anything else in the library.

This was written the other way round, as deduplication with every requester notified
on availability. Nothing in the stack keeps a second requester to notify, and
lemonfiber cannot add one: it does not handle requests, it configures the service
that does. A requirement no part of the product can be held to is one that reads as
met by nobody looking, so it says what actually happens instead.

What is preserved is the part that matters to the person asking: they are answered
rather than left wondering, and they are not made to wait on a request that silently
went nowhere.

### The household never touches lemonfiber

No lemonfiber account, no lemonfiber URL, no awareness that it exists. The
boundary is deliberate: household members should be unable to affect the stack's
operation even accidentally.

### A member searches and asks on their own account

A member's own session searches and asks through the core, which checks their
allowance and their limits before the request reaches the request service. A
search offers only what that member may watch and ask for, and each title says
whether it is here, already asked for, or may be asked for. The session is the
member's media-server account ([D6](d6-household-identity.md)); there is still no
lemonfiber account.

### Music and books are asked for through the core

The request service carries series and films alone. Music and books are asked for
through the core itself, which is their intake: a member's search reaches each curator
filing them over its own contract, `music.curate` or `books.curate`, and an ask goes from
the core to that curator, journalled. A member asks for an album or a whole artist, and
for a book, a whole author or a series, each found by the curator's own lookup and named
by its reference there, its name, its artist or author, its year and its cover. The
member sees one search and one ask whatever carries them, and is never told which.

## States

Per request:

| State | Meaning |
|-------|---------|
| `submitted` | Received, awaiting decision |
| `auto-approved` | Approved under policy ([D7](d7-approval-quotas.md)) |
| `approved` | Approved by the operator |
| `declined` | Refused, with a reason |
| `processing` | Handed to an \*arr, being acquired |
| `available` | In the library and playable |
| `failed` | Could not be fulfilled; reason communicated |
| `partially-available` | Some of a series present |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Requested item already in the library | Say so immediately and link to it, rather than accepting a redundant request. |
| Item not yet released | Accept and mark as awaiting release, with the date. Don't fail something that simply hasn't happened yet. |
| Nothing available at the configured quality | Communicate that specifically — not a generic failure. The operator may want to relax the preset. |
| Request fails repeatedly | Notify the requester and surface to the operator. Don't retry silently forever. |
| Requester exceeds quota | Explain the limit and when it resets ([D7](d7-approval-quotas.md)). |
| Series requested where some seasons exist | Support partial requests; don't force re-acquiring what's present. |
| Requester lacks permission for that content type | The option shouldn't be offered. Never offer then refuse. |
| Household member removed | Their requests remain visible to the operator with the requester marked as removed. |
| Seerr unreachable | Surface as a service failure to the operator. The household simply can't request — an outage, but not data loss. |
| Two people request the same thing | The second is refused as already requested, and told so. They watch it when it lands, like anyone else. |
| Item available but Jellyfin hasn't scanned | Trigger a scan before marking available, so "ready" is true when stated. |
| Requester has no notification target | Status is visible in Seerr regardless; the loop closes on next visit. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **D4-R1** | Household members MUST authenticate with their Jellyfin account; no separate registration MAY be required. |
| **D4-R2** | Requesters MUST be informed at submission, decision, and availability. |
| **D4-R3** | A request that cannot be fulfilled MUST communicate that to the requester with a reason. |
| **D4-R4** | The request surface MUST offer only content types the active configuration can deliver. |
| **D4-R5** | Content already in the library MUST be reported as such rather than accepted as a request. |
| **D4-R6** | Unreleased content MUST be accepted and marked awaiting release, not failed. |
| **D4-R7** | "Nothing available at the configured quality" MUST be communicated to the operator distinctly from a generic failure. A member is told it has not been found yet, in the core's household sentence (`G4-R16`). |
| **D4-R8** | Pending and failing requests MUST surface in lemonfiber's dashboard. |
| **D4-R9** | Household members MUST NOT require any lemonfiber account or access. |
| **D4-R10** | A request for something already requested MUST NOT create a second request, and the person asking MUST be told it is already on its way. |
| **D4-R11** | Partial series requests MUST be supported without re-acquiring existing content. |
| **D4-R12** | A library scan MUST complete before a request is reported available. |
| **D4-R29** | A request service lemonfiber sets up MUST learn by itself of what the media server holds, what was there before anybody asked for anything included. A member MUST NOT be told that something has arrived which was there before anybody asked for it; and whoever asked for something MUST be told once it is there. The seed MUST call `follow_arrivals` (`ARCH-R1051`) once the request service reaches its media server, again once the household has moved to another, and on every later seed, naming as lemonfiber's own only the targets that stand at the request gate's route for their medium: the core registers none anywhere else. Where the answer names anything else it switched on, the seed MUST take that into its own answer and MUST call once more with those names as `heard`, and a second call that fails MUST NOT fail the seed. That gate stands in every form of the stack that has a request service, whichever media server the household watches from; where the operator took it away, the core registers no target, and the seed says that nothing the household asks for is sent on. What was left as it was MUST be said, naming it and why. |
| **D4-R13** | Content a requester lacks permission for MUST NOT be offered. |
| **D4-R14** | Repeated fulfilment failure MUST stop retrying silently and MUST notify both requester and operator. |
| **D4-R15** | A member's search, and every list of titles offered to a member to ask for, MUST be answered by the core under that member's limits, and MUST NOT offer a title the member may not watch or ask for (`D8-R8`, `D8-R9`). Each title MUST say whether it is here, already asked for, or may be asked for (`D4-R5`, `D4-R10`). |
| **D4-R16** | A member MUST be able to ask for a title through lemonfiber's web API on their own session. The core MUST check the member's allowance and limits before the request reaches the request service, and MUST answer with what became of it in the household's words (`G4-R16`). |
| **D4-R17** | A member's search MUST be answered one page at a time, in an order that holds from one page to the next, each page carrying where the next begins until there is none, so a client loads the next as the member reaches it; no title MUST appear on two pages of one search. |
| **D4-R18** | Which kinds of title a member's search covers MUST be the kinds the stack can deliver now (`D4-R4`), decided by the core and said in its answer; the member MUST NOT be offered a kind to choose. |
| **D4-R19** | A title a member's search finds with no certification MUST have its certification looked up by the core before it is offered, and where none is found it MUST be treated as unrated under that member's unrated policy (`D8-R5`), never as allowed. |
| **D4-R20** | A member's ask MUST be an action of the web API, rehearsed before it is sent so the member is told what it would leave of their allowance and whether it waits for approval, and sent with an `Idempotency-Key` so a retry after no answer asks once (`ARCH-R165`); `request.intake` MUST carry the search and the ask as operations of its own. |
| **D4-R22** | A member MUST be able to search for and ask for music and books wherever the stack runs a curator speaking `music.curate` or `books.curate` (`ARCH-R395`, `ARCH-R396`), through the same search and ask as series and films (`D4-R15`, `D4-R16`, `D4-R20`): the core MUST answer the search from each such curator's own lookup and send the ask to that curator, journalling it, and `request.intake` MUST NOT carry either. A music title MUST be an album or an artist, and a book title a book, an author or a series, each named by the curator's reference for it, its name, its artist or author, its year and its cover, and said to be here, already asked for, or may be asked for. |
| **D4-R23** | An ask for a whole artist, a whole author or a series MUST wait for the operator's approval whatever the household's policy; an ask for an album or a book MUST follow the policy as an ask for a series or a film does (`D7-R16`). |
| **D4-R21** | Every request a member or the operator reads MUST name the title it asks for, a request still awaiting approval included: where no library holds the title yet, the core MUST name it from the request service's own record of that title. A request neither can name MUST still be shown and decidable, and MUST NOT make the rest of the reading unreadable. |
| **D4-R24** | The core MUST answer a read of which kinds a member may ask for now, each with the units it is asked for in: series and films where the request service is filled, music or books where a curator speaking `music.curate` or `books.curate` is settled, with only the units that curator answers for, and nothing the member's policy would refuse outright; the member and their entitlement MUST be checked as the search checks them, with the same refusals. |
| **D4-R25** | A music or book candidate's cover MUST be served through the poster read, under the same setting and size cap as a film's poster, and a kept ask's cover MUST be served by its reference after the search that found it is gone, a member reading only their own asks' covers and the operator any; the core MUST decide which hosts a cover may be fetched from, and the app MUST NOT load a cover's address itself. |
| **D4-R26** | A kept ask for music or books that its curator now holds MUST be reported on the household list as here, or partly here for an artist, an author or a series held only in part, with when the core first saw it held; the core MUST learn it by reading the ask's candidate back from its curator, and MUST raise no alert of its own for it: a client that wakes its member on an arrival does so from that list. |
| **D4-R27** | Each title a member's search offers MUST carry a token the core signs with secret material only it holds, binding that member, the title's kind and id and an expiry an hour on, and the member's ask MUST be able to hand it back. Where an ask hands back a valid token for the title it names and the title then comes back unknown, the core MUST look it up again twice, pausing briefly before each, and where it is still unknown MUST tell the member it could not be checked just now and to try again, never that there is no such title, with the operator not told; an ask with no token, or one that is invalid, lapsed or another member's, MUST still be refused as no such title (`D8-R9`). The core MUST write nothing about a member's searches to keep this. |
| **D4-R28** | A title of music or books a member's search finds MUST say it is approximate where its curator answered its candidate `approximate` (`ARCH-R913`), and MUST NOT where it did not, so a member knows an author, an artist or a series offered was put together from what the search found rather than held by the curator as itself. |

## Related

- [D6 Household identity](d6-household-identity.md) — how members get accounts
- [D7 Approval & quotas](d7-approval-quotas.md) — the decision policy
- [D8 Parental controls](d8-parental-controls.md) — what each member may request
- [D1 Service auto-wiring](d1-seed.md) — the Jellyfin identity connection
- [G6 Client apps](../g-ux/g6-client-apps.md) — where they watch
