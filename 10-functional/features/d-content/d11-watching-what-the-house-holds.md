---
id: D11
title: Watching what the house holds
kind: feature
area: D
audience: household
status: accepted
maturity: building
priority: P2
labels: [household, security, network]
requires: [D6, D8, G5]
relates: [B1, D4, G10, N3]
---

# D11 — Watching what the house holds

**Status:** Accepted · **Audience:** Household · **Area:** D — Content & household

---

## Purpose

What a member needs from the stack to find a film, see what it is and play it,
on their own account and under their own limits.

[N3](../n-companion/n3-household-companion.md) and
[G10](../g-ux/g10-household-web.md) are the two surfaces a member plays on. Both
render what the core answers and decide nothing themselves, so everything they
draw about a title — its artwork, what it is, how far through it a member got,
where it streams from — has to be an answer the core gives. This feature is
those answers, and the grant and the guard that keep each one to the member who
asked ([ADR-0027](../../../00-overview/decisions/0027-a-member-plays-what-the-core-authorised.md)).

## Behaviour

### A grant on the member's own account

A member's paired client asks the core for a grant for the device it plays on,
named by an id the client keeps. The core, as the media server's administrator,
signs that device in for the member's own user and answers the session's token
to the client once; it keeps no copy, and the client speaks to no media-server API
of its own. The session is the member's, so every question asked with
it is answered under the member's age limit and library access
([D8](d8-parental-controls.md)). Nobody learns the member's password
([D6](d6-household-identity.md)). A grant lasts thirty days from the last time the
member's client said it is in use, which it says with the `spoke` action when it is
opened or brought back to the foreground and every 24 hours while it stays open, and
never from a wake in the background, so a phone in use keeps playing and one left in a
drawer stops. Nothing else a member asks renews it, no read and no other action. The
core ends it when it lapses and at once when the member is removed from the household.

The core keeps, for each member, the device ids it signed sessions in under for them,
for a grant and for a browser's play, and those are the sessions it ends: never one
because the media server lists it as the member's. A member who signs in to the media
server's own app, under whatever device id, keeps that session when their grant lapses,
and nobody can have the core end a session it did not open. An id is forgotten once
the media server confirms its session ended, and every id of a member who leaves is
forgotten with them.

### The front door guards every byte

The media server answers its byte endpoints — a stream, a segment, a subtitle,
an item's image — without asking who is there. So every one of them is reached
only through a guard the stack keeps in front of the media server, in every form
that serves it ([B1](../b-running/b1-forms.md), [G5](../g-ux/g5-front-door.md)).
Before it passes a request on, the guard asks the media server whether the
session presented may see that item. An item it may not see, a session that is
absent, ended or wrong, and a question that is not answered are all refusals.
The media server's own port is not published to the household beside it.

A client presents its session as `Authorization: Bearer <token>`, in no media
server's own form, so the app a member plays in does not change with the server
behind the door. The guard puts a token of exactly the shape the media server
issues into the server's own form before it asks, and refuses a request carrying
anything else after `Bearer`, on every path, passing none of it on, so a client
cannot add to what the media server is told.

The guard serves over TLS with a certificate the core makes for it, so no
authority outside the house is asked for one, and the core states the fingerprint of
that certificate beside every location it gives there. A client pins the door the way
it pins the stack.

### Where each title's pictures and stream are

For each title the core lists for a member, it states where its poster and
backdrop are served at the guarded door, and where the title streams from. Each
location is built from the household address the stack publishes for the media
server, so a client never puts one together. Where the core does not know that
address, it states no location and says why. Only an item's own images are
located: a person's, a genre's or a studio's image is not an item's bytes, and
the guard's question does not reach it.

### What a title is, and how far through it a member got

A title's details — what it is about, how long it runs, its genres, its
certificate, when it came out, and a series' seasons and episodes — are answered
as the member's own session reads them, so a title outside their limits is
answered as absent. What a member was part-way through, and how far, is answered
the same way.

### How far a member got

A player tells the core how far through a title the member is, as it plays, when it
is paused or moved, and when it stops. The core hands that to the media server as the
member's own progress and keeps no copy, so what a member was part-way through is the
media server's answer on every device they play on.

### Live TV, on a pass the core issues

A live stream is not an item the guard can ask about. The media server serves the
bytes of whichever live stream a request names, under any item, and answers its item
question for a channel even to a member it does not let watch live TV. So the guard
refuses every live stream's bytes on an item's route, and a member watches a channel
only through the core.

The member's client asks the core which channels it may watch, and the core answers
those the media server lets the member watch live TV on, each with the programme on it
now, leaving out a channel whose programme now is outside the member's limits
([D8](d8-parental-controls.md)). The client asks the core to play one. The core asks
the media server whether the member's own account may watch live TV and that channel,
never what the administrator's may, and reads the programme on it now against the
member's limits. Where both allow it, the core opens the live stream as the member and
answers the client where its bytes are at the guarded front door, as the tuner sends
them and transcoded as a playlist, each with a pass naming that live stream and that
member, which lapses five minutes after it is issued or when the programme admitted on
the channel ends, whichever is sooner. For a member a limit holds back, a programme with
no known end is admitted for one minute at a time. A player keeps asking at the address
it started from, so the client renews the pass it holds before it lapses rather than
taking a new one: the core asks both questions again each time and, where both still
allow it, holds the same pass good for as long again. A programme outside the member's
limits that follows one inside them is therefore not served past its start. The member's paired
client presents its own session beside the pass, and the guard hands that session to the
media server as it does for an item, so the media server's own live TV switch applies
too.

The guard asks the core, on every request for a live stream's bytes, its playlists and
segments included, whether the pass it carries is good for exactly that live stream,
and serves nothing the core does not confirm. A transcoded live stream is named in a
query parameter of the media server's own transcoding routes, so the guard reads the
live stream there, in the one parameter the media server declares for it, and nowhere
else on an item's route. The key the pass is made with never leaves lemonfiber's own
processes: the core issues passes, and its pass service, beside the guard, confirms
them ([ARCH-R291](../../../20-architecture/contracts/capability-contracts.md)). The core
closes the live stream when its pass lapses unrenewed, when the client says it stopped,
and at once when the member is removed.

### A browser plays on a pass that holds its session

A browser can neither pin the guarded door's certificate nor keep a member's session
out of the page's reach. So a member's browser asks the core to play one title, and the
core opens a session on the member's own account for that browser, as it does for a
paired client's grant, and answers where the title streams from at the stack's front
door, which presents a certificate the browser trusts, with a pass for that title and
that member. The session's token is sealed inside the pass, readable only with the key
that never leaves lemonfiber's own processes, and the core keeps no copy. The pass
lapses five minutes after it is issued, and the browser renews it before then, so the
core holds the same pass, and the session it seals, good for five minutes more.

On every request on that title's byte routes carrying a pass, the guard asks the pass
service, which confirms the pass is for the item the request names and has not lapsed,
and only then hands the guard the session, which the guard asks its item question with
and presents to the media server as it does a session a client presents. A pass for one
title opens no other, and the session is ended with the member's other sessions when
they are removed and lapses as a grant does.

### A browser watches live TV on a pass that holds its session

A member's browser watches a channel the way their paired client does, through the core
and on a pass, at the stack's front door rather than the guarded one. The browser asks
the core to play one channel; the core asks the media server the same two questions it
asks for a paired client, whether the member's own account may watch live TV and that
channel and whether the programme on it now is within the member's limits, and where
both allow it opens the live stream as the member and answers where its transcoded
playlist is at the stack's front door. The tuner's own stream is not answered to a
browser: a page plays a playlist, and the transcoded one is the only one it is given.

The pass names that live stream and that member and lapses exactly as a paired client's
live-stream pass does. It also seals a session on the member's own account, opened for
that browser as a title's browser pass opens one, because the guard asks its item
question with the member's session on the transcoding routes and a browser has no
session it can present. The session's token is readable only with the key that never
leaves lemonfiber's own processes, and the core keeps no copy. The browser renews the
pass before it lapses; the core asks both questions again each time and, where both
still allow it, holds the same pass good for as long again. The core closes the live
stream when its pass lapses unrenewed, when the browser says it stopped, and at once
when the member is removed, and ends the session with it.

On every request for that live stream's playlists and segments, the guard asks the pass
service, which confirms the pass is for exactly the live stream the request names and has
not lapsed, and only then hands the guard the session, which the guard asks its item
question with and presents to the media server, so the media server's own live TV switch
applies too. A browser's live-stream pass opens no title and no other live stream, and is
refused on the tuner's own stream.

## States

| State | Meaning |
|-------|---------|
| Granted | The member's client holds a session on the member's own account. |
| Lapsed | Thirty days passed with no word from the member's client; the session is refused at the server and at the door. |
| Revoked | The member was removed; every session their devices held is ended. |
| Located | A title carries where its artwork and stream are served. |
| Unlocated | The core does not know the household address, and the title says why. |
| Tuned | A live stream the core opened for a member, served on passes it renews. |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| The household address is not known | No location is stated for any title, and each says why. Playback is declined on the surface. |
| A title has no artwork | No artwork location is stated for it, and the core answers its picture as absent. The surface draws its name. |
| A browser shows a member's shelf | It reads each picture from the core with the member's own session, because it can neither present a session to the door nor pin the door's certificate. |
| A picture is not an image, or is larger than 2 MiB | The core answers it as absent rather than passing it on. |
| A member asks for an item outside their libraries by id | The door refuses it, because the media server says the session cannot see it. |
| A request presents no session | The door refuses it. |
| The media server does not answer the door's question | The door refuses the request rather than passing it through. |
| A member is removed mid-film | Their sessions are ended, and the next byte the door is asked for is refused. |
| A member without live TV asks to play a channel | The core refuses it and opens nothing. |
| A request names a live stream on an item's route | The door refuses it, whatever item is in the path. |
| A live stream's bytes are asked for with a lapsed pass, a pass for another live stream, or none | The door refuses them. |
| The core does not answer the door's question about a pass | The door refuses the request rather than passing it through. |
| A live stream's pass is not renewed before it lapses | The core closes the live stream on the media server. |
| The programme on a tuned channel moves outside the member's limits | The next renewal is refused, and the live stream is closed when its pass lapses. |
| A transcoded live stream is named anywhere but its one declared parameter | The door refuses the request. |
| A browser's pass is presented on another title's route | The pass service refuses it, and the door asks nothing of the media server. |
| A browser's pass is altered in any part | The pass service cannot open it and refuses it. |
| The door presents a certificate other than the one the core stated | A client refuses it. |
| A browser's live-stream pass is presented for the tuner's own stream | The pass service refuses it, and the door asks nothing of the media server. |
| A browser's live-stream pass is presented on a title's byte route | The pass service refuses it: a live-stream pass opens no title. |
| A browser closes the page while a channel plays | The pass lapses unrenewed and the core closes the live stream and ends the session it sealed. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **D11-R1** | A member's paired client MUST be able to obtain a grant to play on the member's own media-server account for a device it names, authorised by the core without anybody learning the member's password and answered to the client once with the session's token, which the core MUST NOT keep. The core MUST end it when it lapses and when the member is removed (`D6-R8`). |
| **D11-R2** | Every byte the media server serves for an item, its images included, MUST pass a guard that asks the media server whether the presented session may see that item, and MUST be refused where it may not, where no session is presented, or where the answer does not come. The media server's own port MUST NOT be published to the household beside the guard. The guard MUST accept a session presented as `Authorization: Bearer <token>`, MUST carry nothing written after the token over to the media server, and MUST refuse, on every path and passing nothing on, a request carrying after `Bearer` anything but a token of the shape the media server issues. |
| **D11-R3** | The core MUST state, for each title it lists for a member, where its poster and backdrop are served at the guarded front door, built from the household address the stack publishes for the media server. It MUST state nothing where it does not know that address, and MUST NOT state the location of an image that is not an item's own. |
| **D11-R4** | The core MUST answer a title's details (overview, runtime, genres, certificate, release date, and seasons and episodes) as the member's own session reads them, and MUST answer a title outside the member's limits as absent (`D8-R9`). |
| **D11-R5** | The core MUST answer what a member was part-way through, with how far through each was, as the member's own session reads it. |
| **D11-R6** | Each title a member may watch MUST carry the location that streams it at the guarded front door where the core knows the household address and the title streams, and MUST carry the reason in its place where it does not. |
| **D11-R7** | The guarded front door MUST serve over TLS, and every location the core states at it (`D11-R3`, `D11-R6`) MUST be answered beside the fingerprint of the certificate the door presents, so that a client pins the door as it pins the stack (`N1-R22`). |
| **D11-R8** | The core MUST accept, from a member's paired client, how far through a title the member is and whether they finished it, and MUST hand it to the media server as that member's own playback progress, keeping no copy of its own. |
| **D11-R9** | The core MUST serve a title's poster and backdrop to the member whose shelf holds it, read from the media server as that member, at `GET /api/held/{id}/poster` and `GET /api/held/{id}/backdrop`. It MUST answer only an `image/*` body of at most 2 MiB, marked `Cache-Control: private`, MUST keep no copy, and MUST answer a title outside the member's limits, or a picture the media server does not hold, as absent. |
| **D11-R10** | The core MUST serve the poster of a title a member's search offered and the house does not hold, to that member alone, fetched by the core from the location the request service gave for that title and nowhere else, `image/*` only, at most 2 MiB, with `Cache-Control: private`; it MUST refuse a location that is not HTTPS or that resolves to a loopback, private or link-local address, and the member's client MUST NOT be sent to the catalogue's host. |
| **D11-R11** | A member's paired client MUST be able to watch a live TV channel only through the core, which MUST open the channel's live stream on the member's behalf only where the media server answers that the member's own account may watch live TV and that channel, never as the administrator's account may, and the programme on it is within the member's limits (`D8-R9`). The core MUST answer a member the channels they may watch, each with its programme now, leaving out one whose programme now is outside their limits. The guard's item question MUST NOT stand in for either answer. |
| **D11-R12** | The core MUST answer the client the location of the live stream's bytes at the guarded front door, as the tuner sends them and as a transcoded playlist, each with a pass the core issued for that live stream and that member alone, which lapses five minutes after it is issued or when the programme admitted on it ends as `channels` answered it, whichever is sooner, and one minute after where a limit holds the member back and no end of that programme is known; it MUST renew a pass, holding that same pass good for as long again, only after asking both questions of `D11-R11` again, and MUST close the live stream when its pass lapses unrenewed, when the client says it stopped, or when the member is removed (`D6-R8`). |
| **D11-R13** | The guard MUST serve a live stream's bytes, its playlists and segments included, only to a request whose pass the core confirms, asked of the core on every such request, for exactly the live stream the request names, and MUST refuse one whose pass is absent, lapsed or not confirmed, or where the core does not answer. A live stream's bytes MUST NOT be served on an item's byte route (`D11-R2`), save that a transcoded live stream MUST be served on the media server's transcoding routes where the live stream is named in the one query parameter the media server declares for it, on its pass and only where the guard's item question, asked with the member's session, says the member may have the item the route names, and on no other route or parameter. |
| **D11-R14** | The core MUST answer a member's browser, for one title the member may watch, where it streams from at the stack's front door, with a pass for that title and that member that lapses five minutes after it is issued and seals a session on the member's own account, opened for that browser as a grant is (`D11-R1`), so that the session's token is readable only with the key the pass is made with; the core MUST NOT keep the token, MUST renew a pass, holding that same pass good for five minutes more, only for the member and the title it names, and MUST end the session when the member is removed. |
| **D11-R15** | The guard MUST accept a browser's pass only on the byte routes of the title it names, asked of the pass service on every request, and MUST ask its item question with the session the pass service hands it and present that session to the media server as it does a session a client presents; it MUST refuse a pass that is lapsed, altered, for another title or not confirmed, or where the pass service does not answer, and MUST write the session only into the request it forwards and the question it asks, and log neither the pass nor the session. |
| **D11-R16** | The guard MUST write a request's pass into every address of a playlist it serves on that pass that is relative or at the guard's own origin, and, on a live-stream pass, the live stream's parameter as the request carried it where the live stream is named in one, so a player fetching the playlist's parts carries both unaltered; it MUST write nothing into an address at another origin, MUST bound what it writes, and MUST change nothing else of the playlist. |
| **D11-R17** | The core MUST answer a member a guide: for each channel `D11-R11` answers them, the programmes on it from now across the guide window, each with its title, certificate, start and end, leaving out each programme outside the member's limits as a gap, and the end of the last programme the media server's guide holds inside the window, whether or not it is outside the member's limits, so a window longer than the guide reaches no further than the guide does; the window MUST be the whole number of hours from 1 to 168 the core setting `LEMONFIBER_GUIDE_HOURS` holds, 12 where none is recorded, which only the operator sets, and a value of that setting outside that range or that is not a whole number MUST be refused naming the setting. |
| **D11-R18** | The core MUST answer a member's browser, for one channel, only where both questions of `D11-R11` allow it, the location of the live stream's transcoded playlist at the stack's front door and never the tuner's own stream, with a pass for that live stream and that member alone that lapses as `D11-R12` says and seals a session on the member's own account, opened for that browser as a grant is (`D11-R1`), so that the session's token is readable only with the key the pass is made with; the core MUST NOT keep the token, MUST renew the pass, holding that same pass good for as long again, only after asking both questions of `D11-R11` again, and MUST close the live stream and end the session when the pass lapses unrenewed, when the browser says it stopped, or when the member is removed (`D6-R8`). |
| **D11-R19** | The guard MUST accept a browser's live-stream pass only on the media server's transcoding routes, for exactly the live stream named in the one query parameter the media server declares for it, asked of the pass service on every request, and MUST ask its item question with the session the pass service hands it and present that session to the media server as it does a session a client presents; it MUST refuse the pass on the tuner's own stream, on an item's byte route and for another live stream, and where it is lapsed, altered or not confirmed or the pass service does not answer, and MUST log neither the pass nor the session. |
| **D11-R20** | The core MUST keep, for each member, every device id it opened a session under on that member's own account for a grant or a browser's play (`D11-R1`, `D11-R14`), and when that member's grant lapses or they are removed MUST end the sessions under those ids and no other, never a session because the media server lists it as the member's, so that no member can have the core end a session it did not open, their own or anybody else's; it MUST forget an id once the media server confirms its session ended, MUST keep one it could not end so that the next run asks again, and MUST forget every id of a member who is removed (`D6-R8`). |
| **D11-R21** | A member MUST be able to let a device of theirs play on their own media-server account by typing, on a surface their own session holds, the code that device's media-server app shows. The core MUST approve that code at the media server for the asking member's own account alone (`ARCH-R499`), so the session opened is the member's, with the member's limits, and ends when their access is revoked (`D6-R8`); it MUST NOT approve a code for any other account, and MUST NOT learn, answer, log or keep the session's token, which the media server hands the device itself. Where the media server's filler cannot approve a code a device shows, the core MUST refuse with a code of its own, and a member's surface MUST NOT offer it. Every approval MUST be journaled naming the member, never the code. |
| **D11-R22** | The core MUST limit the codes one member asks to approve to `LEMONFIBER_SIGN_IN_CODES_PER_PERIOD` within `LEMONFIBER_SIGN_IN_CODES_PERIOD`, refusing past it with `429` and how long is left (`ARCH-R138`), and MUST refuse a code the media server does not hold or has let lapse with one code, telling neither apart. A code the media server has approved already MUST be refused the same way where its answer is told apart from the media server's own failure, and otherwise MUST be reported as that failure, never as a code it does not hold. |
| **D11-R23** | A member's grant to play MUST lapse thirty days after it was last renewed, and the core MUST renew it only when the member's client says it is in use with `spoke` (`ARCH-R909`), never on a read or on any other action. |
| **D11-R24** | Where a browser can play nothing from the stack ([`ARCH-R1017`](../../../20-architecture/contracts/web-api.md)), a household member's page MUST offer no control that plays, live TV included, and MUST say that watching in this browser isn't set up here, once, with where the household does watch: the media server's address as the invitation gives it, and its QR code. It MUST NOT name a domain, a proxy, a certificate or a service, and MUST NOT say that the operator has been told. |
| **D11-R25** | lemonfiber MUST NOT send a member anything, on a notification service they chose or to a phone they registered, unless their account stands and is switched on at the service that holds the household's accounts. It MUST ask that service before it sends members what they are owed, whichever way somebody left and whether or not lemonfiber was told of it; one answer MUST serve everything sent to members within 15 seconds, and MUST NOT be used after that. What is owed to somebody whose account is gone or switched off MUST be dropped; the phone and the choice of somebody who is switched off MUST stay, so that they are told again once they are switched on. Where that service does not answer, lemonfiber MUST NOT send a member anything, MUST keep what is owed, and MUST say with the failed deliveries that it waits and why. When lemonfiber removes a member, it MUST take away every phone they registered and their place among the members a notification service tells, with what they were still owed. The removal MUST name, before it is agreed to and once it is done, each notification service the member was told on, and MUST say that somebody who added its shared address to a device of their own goes on seeing what is sent there, and how to change that address. |
| **D11-R26** | Where lemonfiber does not run the media server, the household MUST be able to watch in lemonfiber's own app and page through the stream guard, on the member's own session and within their limits, as on a server of the stack's own. Where the guard's usual port is taken on this machine, lemonfiber MUST choose another once, keep it, and state it in every location. Where that server cannot open a session for a member's device, lemonfiber MUST say so when it is connected and in the doctor, naming the setting there that allows it, MUST NOT switch it on itself, and MUST offer no control that plays. A server that does not answer MUST be told apart, for a member, from a film they may not see and from a house that cannot be reached. |

## Related

- [ADR-0027](../../../00-overview/decisions/0027-a-member-plays-what-the-core-authorised.md) — the grant and the guard, and what was proved
- [D6](d6-household-identity.md) — who the member is, and removing them
- [D8](d8-parental-controls.md) — the limits the member's own session carries
- [G5](../g-ux/g5-front-door.md) — the household address the locations are built from
- [D4](d4-request-flow.md) — asking for what is not here yet
- [N3](../n-companion/n3-household-companion.md), [G10](../g-ux/g10-household-web.md) — the surfaces that play it
