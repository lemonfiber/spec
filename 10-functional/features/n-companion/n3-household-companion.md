---
id: N3
title: The household's companion
kind: feature
area: N
audience: household
status: accepted
maturity: building
priority: P2
labels: [mobile, household, ux]
requires: [N1, D4, D6]
relates: [D7, D8, D11, G5, G6, G9]
---

# N3 — The household's companion

**Status:** Accepted · **Audience:** Household · **Area:** N — Companion

---

## Purpose

The other half of the same application, for the people who did not build the
stack and should never have to think about it.

A household member wants three things: to ask for something, to know whether it
is coming, and to find it when it arrives. They do not want a dashboard, and they
must never be shown a control that would let them stop the stack.

This exists in one app with [N2](n2-operator-companion.md) rather than as a
second product because a household is not two populations — the operator is
usually also a member, and asking somebody to install two apps to watch a film
and to fix the machine that serves it is a worse answer than asking who is
signing in.

## Behaviour

### The credential decides the application

A household identity ([D6](../d-content/d6-household-identity.md)) signs in and
gets this. An operator signs in and gets [N2](n2-operator-companion.md) as well.
There is no setting that switches between them, and no build that contains only
one.

A member signs in on the same screen the operator does, with their household
account's name and password. The operator leaves the name empty and types the
machine's own password. The app does not ask which of the two somebody is: the
stack decides from what was offered. A refusal does not say which of the two was
not recognised, because the stack does not say either (`N3-R18`).

### Signing in by a code

Some houses keep their members' accounts with an outside service, as a Plex
household's are kept by plex.tv. A member of such a house has no password the house
knows, and signs in by a code that service approves instead (`ARCH-R377`). Nothing
the phone can read before signing in says which kind of house it is, so the
sign-in screen offers both ways to a member: a name and password, and a code
(`N3-R42`). Once one of them lets the member in, the phone remembers it for that
house and leads with it next time.

A first-time member of a code house who types a password is refused as a wrong
password would be, since the house says no more than that. So a refused password
is shown with the code way right beside it, saying that some houses sign in with a
code instead (`N3-R43`). The other way round, a house that signs in with a password
says so when asked for a code, and the screen goes back to the password.

Asking for a code shows the code, a button that opens the page where the member
approves it, the same page as a QR code for approving it on another device, and
when the code lapses. While that screen is in front of them, the app asks the
house every three seconds whether the code was approved, and lands on Home once it
was (`N3-R44`). A code that lapsed, or one the house no longer waits on, is shown
in the house's words with a way to ask for a new one. None of it names the
outside service.

### Entitlement is the core's answer, never a hidden button

What a member may do is decided by the core and rendered here. The app does not
implement a permission model of its own, and a control absent from this
application is absent because the core said so.

That distinction matters the day it is wrong: a bug that shows a control must
still be refused by the core, and never merely by the app having drawn it.

### Asking for something

A member searches, finds a title, and asks for it ([D4](../d-content/d4-request-flow.md)).
What happens next is stated honestly at the point of asking: whether it needs
approval, and whether they have allowance left
([D7](../d-content/d7-approval-quotas.md)).

Somebody who has run out is told so before they ask, not after.

An author, an artist or a series the core says was put together from what the search
found, rather than held by the house's curator as itself, carries a quiet note that it
is approximate ([D4](../d-content/d4-request-flow.md)). The note is the core's answer;
the app never decides on its own that a title is approximate.

### Four tabs, and nothing technical behind any of them

A member's app is Home, Search, Requests and Profile. Home leads with their own
titles: what they were watching, what arrived that they asked for, and what is on
its way. A title's page has one primary action, and its label is the title's
state: Play, Ask, Waiting for approval, On its way, Out on a date. Nothing a member
sees names a service, a size or how the stack stands, and the stack is *the house*
([G2](../g-ux/g2-plain-language.md)); a failure reads as what it means to them, in
the core's words. Where nothing arrives from the house for the core to voice —
the house cannot be reached, its certificate is not the one the phone was paired
with, or it speaks a version this app does not — the app says so in a household
sentence of its own, such as *Can't reach the house right now*, and does not
present it as the house's words. What a title is, its artwork and where it plays
from are the core's answers
([D11](../d-content/d11-watching-what-the-house-holds.md)).

### Knowing whether it is coming

A request they made carries its state in their terms — waiting on somebody,
approved and being fetched, here, or refused with the reason that was given. Not
a pipeline stage, and not a percentage that means nothing to them.

### Finding it when it arrives

The app plays it. A member who asked for something and was told it had arrived
should be able to watch it where they are standing, and an app that hands them to
a second application they must also install is a household product that stops
short of the thing the household wanted.

The stream comes from the media server over the local network, which is what a
media server is built to serve and what the pairing already knows the address of.
Away from home, playback is declined and says so — the same shape as asking for
something new while the stack is unreachable, and an honest refusal beats a
spinner that never resolves.

**What the player may not do is the whole of what it must get right.** It renders
what the core says a member may watch and holds no second copy of it, so an age
limit is never enforced twice and never disagrees with itself. It implements no
part of asking, approving or allowance. A client the household already uses stays
a first-class way to watch ([G6](../g-ux/g6-client-apps.md)); this is a second
way, not a replacement for one.

**What a member hears and reads is theirs to choose.** From Profile a member
picks the language they want to hear (the title's original, Dutch or English)
and the subtitles they want: none, or one of the languages the household has
subtitles in, by the names the house gives them. Where the house cannot be asked
which those are, Profile still offers none and the language already chosen, and
says the house did not say. The phone keeps the choice
for that member on that house and hands it to the player each time a title
opens. The house is not told: it is a setting of the phone in their hand, not of
the household. A title with no sound in the chosen language plays its own
default sound, and one with no subtitles in it plays with none: subtitles in a
language nobody asked for are a screen covered in words they cannot read. It is
never refused for either.

**A device of theirs is let in from the phone.** Where the house can approve the
code a device's own app shows, Profile offers watching on another device: one
field for that code, and the answer in household words, that the device may play
now or why not. Where the house cannot approve one, Profile does not offer it.
Nothing on it names a token, a session or the media server
([D11](../d-content/d11-watching-what-the-house-holds.md)).

**A wrong subtitle is theirs to flag.** Where the house can take a flag, a film or
an episode on a member's shelf offers saying its subtitles are wrong: the member
picks the language from the household's subtitle languages, by the names the house
gives them, and the answer is in household words, that a new one is being looked
for or that there were none in that language to replace. Nothing on it names a
placement, a provider, a file or a language code
([H4](../h-glue/h4-subtitles.md)).

### Live TV, where the house offers it

Where the house lets a member watch live TV, Home carries a *Live TV* shelf after
their own titles: each channel the core lists for them, with what is on now, and
*See all*, which opens the full guide. Where the core lists no channel for them,
the shelf is not there at all, rather than empty, and no fifth tab appears for it.

The guide is every channel's programmes over the window the core answers, laid
out as a grid to scroll through in time and across channels. The window is the
core's: the operator chooses how far it reaches, and the core leaves out what is
outside the member's limits. The app draws what came back and nothing more, so it
neither widens the window nor filters it a second time
([D11](../d-content/d11-watching-what-the-house-holds.md)).

A channel plays the way a title does. The player takes the tuner's own stream
where the phone can decode it and the house's converted stream where it cannot,
and renews the pass it plays on before it lapses. When the house will not renew
it, because the member's limits now rule it out, live TV was switched off for
them, or the house cannot be reached, the picture stops when the pass lapses, the
member reads why in the house's words, and a way back to the channels is offered.
Nothing tries again behind their back. Away from home, a channel is declined in
the same words as a title.

### When something the house runs was stopped

A service the operator's own change started can be stopped again because a check on it
did not hold, or left running because it could not be stopped. While the core marks it,
a member is told which of their own acts is not working right now, playing, asking for
something, live TV or signing in, in the core's household sentence, and that the operator
has been told. The service, the check and the change are never named.

### What a member is never shown

No lifecycle controls, no logs, no credentials, no other member's requests, no
diagnostics. Where a member's own request failed for a reason that is really a
stack fault, they are told it did not work and that the operator has been told —
never given the operator's error.

### Parental controls are honoured, not re-implemented

What a member may watch or ask for is already decided
([D8](../d-content/d8-parental-controls.md)). The app renders those limits and
does not hold a second copy of them.

## States

| State | Meaning |
|-------|---------|
| Signed in as a member | The household application. |
| Signed in as the operator | Both applications, with the operator's surface reachable. |
| No allowance left | Asking is declined with when it resets, before a search happens rather than after. |
| Request waiting | Somebody has to approve it, and the app says so. |
| Request refused | Refused, carrying the reason that was given. |
| Request fulfilled | Here, and playable where they are standing. |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| The stack is unreachable | Their own requests are shown from the last read, marked with when. Asking for something new is declined rather than queued, because a queued request is a promise the app cannot keep. |
| Something the house runs was stopped, or left running, because a check on it did not hold | The member is told, in the core's words, which of their own acts is not working right now and that the operator has been told. No service is named. |
| A member's request failed because the stack is broken | They are told it did not work and that the operator has been told. They are not shown the fault. |
| Nothing arrives from the house: it cannot be reached, its certificate is not the one paired, or it speaks a version this app does not | The app's own household sentence, such as *Can't reach the house right now*, with no technical term, and not presented as the house's words. |
| A member is also the operator | One sign-in, both applications. They are not asked to choose a mode. |
| A title is already held | Said so before they ask for it again. |
| A member is removed from the household while signed in | The next call is refused by the core, and the app returns to signed-out rather than continuing to render what it had. |
| A join link names a house the phone holds under another certificate | Refused, saying the invitation does not match the house on this phone. An invitation is not pairing, and a link anybody can forward never replaces what the phone pinned. |
| The house a join link names presents a different certificate | Refused, saying the invitation could not reach the house it names and to ask whoever sent it for a new one. Re-pairing is not offered to a member. |
| Parental limits hide a title | It is not shown. The app does not display a title it then refuses to request. |
| The media server cannot be reached while away from home | Play is shown and not usable, saying that watching works at home. Nothing buffers and nothing is queued. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **N3-R1** | The application a person is given MUST be decided by the identity that signed in, and MUST NOT be a setting or a separate build. |
| **N3-R2** | The app MUST NOT implement its own permission model; what a member may do MUST be the core's answer. |
| **N3-R3** | A control a member is not entitled to MUST be refused by the core if it is ever reached, and MUST NOT rely on the app having omitted it. |
| **N3-R4** | Before a member asks for something, the app MUST state whether it needs approval and whether they have allowance left. |
| **N3-R5** | A member whose allowance is spent MUST be told before asking, with when it resets. |
| **N3-R6** | A member's own requests MUST carry their state in household terms, and MUST NOT expose pipeline internals. |
| **N3-R7** | A refused request MUST carry the reason that was given. |
| **N3-R8** | *Withdrawn.* The app plays media. What this row protected is stated by `N3-R14`, `N3-R15` and `N3-R16`. |
| **N3-R9** | A member MUST NOT be shown lifecycle controls, logs, credentials, diagnostics, or another member's requests. |
| **N3-R10** | Where a member's request failed because of a stack fault, the app MUST tell them it did not work and that the operator has been told, or, where the answer does not say that, that they can tell whoever runs the house, and MUST NOT show them the fault. Where a call succeeds and its answer tells the member of a fault of the stack, the operator MUST be told exactly as of a refusal, and that answer MUST NOT clear a fault told before. Where the operator could not be told, the member MUST be asked to tell them. |
| **N3-R11** | Parental limits MUST be rendered from the core's answer, and the app MUST NOT hold a second copy of them. |
| **N3-R12** | While the stack is unreachable, asking for something new MUST be declined rather than queued. |
| **N3-R13** | An identity removed from the household MUST result in a signed-out app at the next refused call, and MUST NOT continue to render what was already loaded. |
| **N3-R14** | What a member may watch MUST be the core's answer; the player MUST NOT hold a second copy of a library, an age limit or an entitlement. |
| **N3-R15** | Where the media server cannot be reached, playback MUST be declined with the reason, and MUST NOT be queued or shown as buffering. |
| **N3-R16** | The player MUST NOT implement request, approval or allowance logic of its own. |
| **N3-R17** | A refusal whose code says the household could not be asked MUST be reported to the operator as the media server not answering, and to a member as their library not answering right now, in the core's household sentence (`G4-R16`). It MUST NOT sign the member out, and MUST NOT be reported as the account lacking entitlement (`ARCH-R138`). |
| **N3-R18** | A member MUST be able to sign in to a stack from the app with their household account's name and password, on the same screen the operator signs in on, and a refusal MUST NOT say which of the two was not recognised. Whatever the reason a name and password are not accepted, an account that is locked or switched off among them (`ARCH-R1111`), the app and the console's sign-in page MUST answer in the same words, and MUST NOT let anybody tell from them that an account exists or how it stands. Those words MAY end with "If you are sure of both, wait a few minutes and try again, or ask whoever invited you.", always or never. |
| **N3-R19** | A member's application MUST have a bottom bar of exactly four tabs (Home, Search, Requests and Profile), and MUST have no side menu. Profile MUST hold *Switch house*, App settings, and *Remove this house from the phone*. The tab whose screen is on view, or the tab the screen on view belongs to, MUST be the only one marked current (`G3-R17`). |
| **N3-R20** | Every sentence a member's screen shows about the stack that the core voices MUST be the core's household sentence (`G4-R16`), rendered and not composed (`N3-R2`). Where the core cannot voice an obstacle because nothing from the house arrives — the house cannot be reached, its certificate does not match the one paired (`N1-R20`), or it speaks a version this app does not (`N1-R13`) — the app MUST show its own household sentence, in plain words with no technical term (`G2-R16`), and MUST NOT present it as the house's own words. A sentence about the phone itself (no network, the local network refused, nowhere to keep a stack) MUST be the app's own, in household words (`G2-R16`). The conditions `N1-R10` tells apart MUST each reach a member as a sentence and a remedy of its own. |
| **N3-R21** | A member MUST be able to search for a title and ask for it from the app. A search MUST show only what the core answers under that member's limits (`D8-R8`). Before the member asks, the title MUST say, in the core's words, whether it is already here, already on its way, needs approval, and what it leaves of their allowance (`N3-R4`, `N3-R5`, `D4-R5`, `D4-R10`, `D7-R15`). The ask MUST be the core's action. |
| **N3-R22** | A title's page MUST carry one primary action whose label follows the title's state as the core answers it: *Play* where it is here and playable from where the phone is; *Play*, not usable, with the reason beside it, where it is here and cannot be played from where the phone is (`N3-R15`); *Ask* where it may be asked for; and otherwise the state itself (waiting for approval, on its way, out on a date, or not available), shown as the action and not usable. The action MUST NOT be hidden in any state. |
| **N3-R23** | Home MUST lead with the member's own titles: what they were part-way through, what they asked for that has arrived, and what they asked for that is on its way. Everything else on Home comes after those. A shelf with nothing in it MUST NOT be drawn. |
| **N3-R24** | Every title MUST carry its name as text. Where the core serves no artwork for a title, it MUST be drawn as a poster lettered with its name. |
| **N3-R25** | A member MUST be able to choose, from Profile, the language they hear (the title's original, Dutch or English) and the subtitles they read: none, or one of the household's subtitle languages, offered by the names `GET /api/subtitles/languages` answers (`ARCH-R495`) and kept by the language's ISO 639-1 code. Where that read cannot be answered, Profile MUST still offer none and the language already chosen, and MUST say in household words that the house did not say which languages it has. The choice MUST be kept on the phone for that member on that house, MUST be handed to the player each time a title is opened, and MUST NOT be sent to the house. Where a title offers no sound in the chosen language it MUST play the stream's own default sound, and where it offers no subtitles in the chosen language it MUST play with none; it MUST NOT be refused or reported as a fault for either. |
| **N3-R26** | Somebody invited MUST have a way in of their own: open the invitation, sign in, and land on Home, in at most three steps, each saying which it is, in words that name no part of the system. An invitation opened on a phone that holds no house MUST lead straight to it. |
| **N3-R27** | The app MUST open `lemonfiber://join` links (`D6-R22`), from the platform and from its own scanner, and MUST refuse one with a parameter missing, a parameter it does not know, or an `expires` in the past, saying in household words that the invitation cannot be used and to ask whoever sent it for a new one. |
| **N3-R28** | Opening a join link on a phone that holds no house MUST add the house from it, pinned to its fingerprint (`N1-R19`), MUST ask the person to choose a password for its `name` where it carries `claim`, or to sign in where it does not, MUST claim or sign in through the core, and MUST land on Home, in at most three steps (`N3-R26`). On a phone that holds the link's `stack` under the same fingerprint, it MUST go straight to choosing a password, or to signing in where the claim is spent or absent. |
| **N3-R29** | A join link whose `stack` the phone holds under a different fingerprint MUST be refused and MUST NOT replace the pin: an invitation is not pairing (`N1-R63`), and a link a stranger can forward MUST NOT re-pin a house. The refusal MUST say, in household words, that the invitation does not match the house on this phone. |
| **N3-R30** | A connection opened from a join link whose certificate does not match the link's fingerprint MUST be refused, as `N1-R20` refuses one; the member MUST be told that the invitation could not reach the house it names and to ask whoever sent it for a new one, and MUST NOT be offered re-pairing. |
| **N3-R31** | A member MUST be able to search for music and books, and ask for an album, an artist, a book, an author or a book series, from the Search tab, through the same search and ask as films and series, wherever the core answers for them (`D4-R22`). |
| **N3-R32** | The app MUST NOT offer a season choice for music or books, and MUST NOT state on its own that an ask waits for approval: that is the core's sentence, including for a whole artist, author or series (`D4-R23`). |
| **N3-R33** | A member's request MUST name what it is in household words (album, artist, book, author, book series, film, series) and when it was asked, where the core says. |
| **N3-R34** | The Search tab MUST offer a kind or unit of title only where the core's answer lists it as askable for that member (`D4-R24`), and MUST NOT offer one the core does not list. |
| **N3-R35** | Home MUST show a member's music and book asks on its shelves of their own asks (`N3-R23`). One that has arrived MUST be drawn as here with no Play action (`D4-R26`), and MUST say where to find it in words that name no service. |
| **N3-R36** | A member MUST be able to choose, from Requests, which of the ways the operator offered the household tell them that something they asked for has arrived, and MUST NOT be offered the choice where none is offered. That notification MUST be the core's (`N17-R9`); the app MUST NOT raise one of its own. |
| **N3-R37** | Where the core lists channels a member may watch (`D11`), Home MUST show a Live TV shelf after the member's own shelves (`N3-R23`), each channel with what is on it now, and a *See all* that opens the guide. Where the core lists none, the shelf MUST NOT be drawn, and the app MUST NOT add a tab for live TV (`N3-R19`). |
| **N3-R38** | The guide MUST show every channel the core lists with its programmes over the window the core answers, as a grid a member can scroll in time and across channels, and MUST NOT widen, narrow or filter that window itself (`D11`). |
| **N3-R39** | A channel MUST play the tuner's stream where the phone's player can decode it and the transcoded playlist otherwise, the player deciding, and the app MUST renew the pass it plays on before it lapses (`D11`). |
| **N3-R40** | Where the core refuses to renew a pass, or cannot be reached to renew it, playback MUST stop when the pass lapses, the app MUST show why in the core's household sentence, or in one of its own where nothing arrives from the house, and MUST offer a way back to the channels. It MUST NOT retry on its own. |
| **N3-R41** | Away from home, playing a channel MUST be declined in the same words as playing a title. |
| **N3-R42** | Wherever a member signs in to an account rather than choosing a password for one (`N3-R28`), the app MUST offer both signing in with a name and password and signing in by a code (`ARCH-R441`). It MUST lead with the way that last let a member in on that house, kept on the phone for that house as `N3-R25` keeps a member's languages, and with the password until either has. |
| **N3-R43** | A refused password MUST be shown with the way to sign in by a code beside it, saying that some houses sign in with a code instead. A code asked of a house that signs in with a password MUST be answered with the house's sentence and the password way. Neither MUST name a service. |
| **N3-R44** | Signing in by a code MUST show the code as the core answers it, with a way to copy it; the place to approve it as a button that opens it and as a QR code drawn from it (`ARCH-R220`); and when it lapses. While that screen is shown, and only then, the app MUST ask the core every three seconds whether the code was approved, and MUST land on Home once the core answers a session. A lapsed code, or a code the core no longer waits on, MUST be shown in the core's household sentence with a way to ask for a new code, and asking too soon MUST say how long to wait (`ARCH-R138`). The handle the core answers MUST be kept in memory only, never stored, logged or put in an address, and nothing on the screen MUST name a service. |
| **N3-R45** | A title MUST play through the grant the core gave this device, at the location the core states for it ([ADR-0027](../../../00-overview/decisions/0027-a-member-plays-what-the-core-authorised.md)), and MUST NOT play on a pass carried in an address: the app MUST NOT send `play`, which answers a browser such a pass (`ARCH-R420`). |
| **N3-R46** | Where `GET /api/capabilities` lists `device-approve` for the member (`ARCH-R511`), Profile MUST offer watching on another device: one field for the code that device's own app shows, sent with `device-approve` (`D11-R21`), and in household words that the device may play now or, in the core's sentence, why not, a code that let no device in, a media server that cannot approve one and too many codes asked (`D11-R22`) among them. It MUST NOT show a token, a session, the media server's name or any step at the media server, and MUST NOT offer it where capabilities does not list `device-approve`. |
| **N3-R47** | The app MUST say the member's client is in use with `spoke` (`ARCH-R909`) when it is opened or brought back to the foreground and every 24 hours while it stays open, and MUST NOT send it from a wake in the background, so the grant it plays on holds while the phone is used and lapses once it is not (`D11-R23`). |
| **N3-R48** | A title a member's search finds MUST carry a quiet note that it is approximate, beside what it is, where the core answers it `approximate` (`D4-R28`), and MUST NOT where the core leaves it out. The app MUST NOT decide on its own that a title is approximate. |
| **N3-R49** | Where `GET /api/capabilities` lists `subtitle-flag` for the member and `GET /api/subtitles/languages` names at least one language (`ARCH-R495`), a film and every episode on the member's shelf MUST offer flagging its subtitle as wrong: the member picks one of those languages by its name, and the app sends `subtitle-flag` with the title or episode by the identifier the shelf lists it under and that name (`ARCH-R488`, `H4-R12`). It MUST say in household words that a new subtitle is being looked for, that none was placed in that language, or, where the house refused the flag, that it could not be flagged. It MUST NOT show a placement, a provider, a file or a language code, MUST NOT offer it on a series as a whole, and MUST NOT offer it where either read does not allow it. |
| **N3-R50** | Where `GET /api/capabilities` says one of the member's acts is not working right now because a service it needs was stopped again, or left running, after a proof did not hold (`ARCH-R977`), the app MUST tell the member so where that act is offered, in the core's household sentence (`N3-R20`), and MUST NOT say it of an act the core does not name. It MUST NOT name a service, or show a proof, a secret or a setting (`N3-R9`). |
| **N3-R51** | Where a claim is refused because the invitation was used already, the app MUST say so in household words and to tell whoever sent it where that was not them, apart from an invitation that is no longer open. Where a member signs in with a one-time code, the app MUST ask them to open their invitation's link and choose a password, and MUST NOT show the code as a wrong password. Where nothing changed because the house could not be asked, the app MUST say that and offer to try again, with the password typed not kept. Where it is not certain whether the password was set, the app MUST say so, MUST tell the person to sign in with it first, and where that does not work to open the invitation again and type the same password. Where one chosen before counts, the app MUST say that the one just typed was not set, and what to do where nobody knows the earlier one. |

## Related

- [N1](n1-companion-app.md) — connecting, and what the app may claim
- [D4](../d-content/d4-request-flow.md) — the request flow rendered here
- [D6](../d-content/d6-household-identity.md) — who is signing in
- [D7](../d-content/d7-approval-quotas.md), [D8](../d-content/d8-parental-controls.md) — allowance and limits
- [G6](../g-ux/g6-client-apps.md), [G9](../g-ux/g9-mobile-handoff.md) — the clients this hands off to
