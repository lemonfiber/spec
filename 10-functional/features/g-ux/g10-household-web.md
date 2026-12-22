---
id: G10
title: The household's web surface
kind: feature
area: G
audience: household
status: accepted
maturity: building
priority: P2
labels: [web, household, ux]
requires: [D4, D6, G1]
relates: [D7, D8, G5, G6, N3]
---

# G10 — The household's web surface

**Status:** Accepted · **Audience:** Household · **Area:** G — Cross-cutting UX

---

## Purpose

The same household surface as the companion, in a browser, for the people who
will not install an app.

[N3](../n-companion/n3-household-companion.md) describes what a household member
needs: to ask for something, to know whether it is coming, and to watch it when
it arrives. Nothing about those three is particular to a phone. A member at a
laptop, on a television's browser, or on a borrowed device has the same three
needs and no way to meet them, because the web surface today is the operator's
console and stops there.

[G1](g1-interface-tiers.md) already says every action is available from every
surface and that no surface implements behaviour of its own. This says what that
means for the person who is not the operator: the browser is not a lesser
household surface, and a member who opens it is not asked to install something
before they can be helped.

## Behaviour

### Signing in decides what is shown

One form. A household identity signs in through the same door as the operator
([D6](../d-content/d6-household-identity.md)), and what is drawn afterwards is
decided by who signed in rather than by an address, a mode or a build.

An operator who is also a member sees both and moves between them. This is the
same sentence [N3](../n-companion/n3-household-companion.md) makes about the
companion, and for the same reason: a household is not two populations.

### Entitlement is the core's answer

What a member may do is read from what the core sent. The browser holds no
permission model, computes no role, and hides nothing on its own authority — a
control it may not use is one the core has said so about, and a control it never
received is one the core narrowed away before answering.

### What a member reaches

Their own requests, in household words. What they may ask for, with approval and
allowance stated before they ask. What the household holds. And playing it.

Find asks for every kind of title the member may ask for, music and books among
them, in the units each is asked in. An author, an artist or a series the core says
was put together from what the search found carries a quiet note that it is
approximate, as it does on the companion. Where to watch is the front door in
household words, each address also a scannable code, and an address that will not
answer from where they are is left out. "Tell me when…" lists the ways the operator
offers by their household names, for the member to tick. Their own requests that
changed since they last looked are marked new, and what they looked at is kept in
their browser alone, never on the stack.

### Playing it

The stream comes from the media server over the local network. Away from that
network it is declined, saying so, rather than buffering against something it
cannot reach.

**The browser plays on a pass, through the front door.** A page can neither pin the
guarded door's certificate nor keep a member's session out of its own script's reach.
So the player asks the core to play a title and is answered an address at the stack's
front door, which presents a certificate the browser trusts, carrying a short-lived
pass for that title alone ([D11](../d-content/d11-watching-what-the-house-holds.md)).
It hands that address to the player unchanged, asks for a new pass before the one it
holds lapses, and never holds the member's media server session itself.

**A member is handed the service that faces them, not the one that happens to be
the door.** A household reaches two: somewhere to ask for things, and somewhere
to watch them. Which of those is the *front* door is an arrangement the operator
made, and a member with a question about watching does not care. So both are
offered, each with its own address and its own standing — and where one cannot
be reached from where they are, that is said rather than an address handed over
that will not answer.

**What the player may not do is the whole of what it must get right.** It renders
what the core says a member may watch and holds no second copy of it, so an age
limit is never enforced twice and never disagrees with itself. It implements no
part of asking, approving or allowance. A client the household already uses stays
a first-class way to watch ([G6](g6-client-apps.md)); this is a second way, not a
replacement for one.

### Live TV, where the house offers it

Where the house lets a member watch live TV, the surface lists the channels the core
lists for them, each with what is on it now, and offers the full guide from there.
Where the core lists no channel for them, live TV is not there at all, rather than
empty. The guide is every channel's programmes over the window the core answers,
each programme the core leaves out shown as a gap; the window is the core's, so the
surface neither widens it nor filters it a second time
([D11](../d-content/d11-watching-what-the-house-holds.md)).

A member plays a channel the way they play a title: the player asks the core to play it
and is answered the channel's transcoded playlist at the stack's front door, carrying a
short-lived pass for that live stream alone. It hands that address to the player
unchanged, asks the core to renew the pass before it lapses, tells the core it stopped
when the member leaves the channel, and never holds the member's media server session
itself. Where the core refuses, because the member may not watch that channel or the
programme on it now is outside their limits, the surface says so in the household's
words and plays nothing.

### When something the house runs was stopped

A service the operator's own change started can be stopped again because a check on it
did not hold, or left running because it could not be stopped. While the core marks it,
the capabilities read answered to the member's session says which of their own acts is
not working right now: playing, asking for something, live TV or signing in. Wherever
the surface offers one of those, it says so there, in the core's household sentence, with
what the member can do and that the operator has been told. The service, the check and
the change are never named, and once a read no longer names an act, the surface no longer
says it of that act.

### What a member is never shown

No lifecycle controls, no logs, no credentials, no diagnostics, no other member's
requests. Where a member's own request failed for a reason that is really a stack
fault, they are told it did not work and that the operator has been told — never
given the operator's error.

### On the companion

This feature exists for the people who will not install an app, which makes it
the one place where the companion has to be careful about what it claims to be.

The app is *a* way in, not *the* way in. That is the argument
[G6](g6-client-apps.md) already makes about players — a client the household
already uses stays first-class, and a second way is not a replacement for one —
and it applies to this surface for the same reason. A member handed an
invitation should reach the household without being asked to install anything,
so `N9-R5` requires the invitation to state what it grants before it is sent,
and `N9-R10` requires the front door to show what each address faces and why
([N9](../n-companion/n9-who-gets-in.md)).

Both doors travel, not just the one the operator thinks of as the front.
Somewhere to ask for things and somewhere to watch them are two services, and
which of them is *the* address is an arrangement a member with a question about
watching does not care about. The app offers both, each with its own standing,
on the same terms this page sets for the browser.

Where a member reads one surface and then the other, the two must not disagree —
which is not a matter of keeping them in step but of neither holding an opinion.
`N3-R2` and `N3-R14` forbid the app a permission model or a second copy of what
a member may watch, exactly as this page forbids the browser one. An age limit
enforced in two places is an age limit that will eventually contradict itself,
and the household member is the one who finds out.

## States

| State | What is shown |
|-------|---------------|
| Signed out | The one form, and nothing about the stack. |
| Signed in as a member | Their requests, what they may ask for, what is held, and what plays. |
| Signed in as an operator who is also a member | Both, and a way between them. |
| Nothing has been asked for yet | What to do first, not an empty table. |
| Refused a control | Said, not omitted. A screen that omits is a screen that reads as broken. |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| The stack is unreachable | Their own requests are shown from the last read, marked with when. Asking for something new is declined rather than queued. |
| The media server cannot be reached from this network | Playback is declined, saying the stack cannot be reached from here. Nothing buffers and nothing is queued. |
| A member is removed from the household while signed in | The next call is refused by the core, and the surface returns to signed-out rather than continuing to render what it had. |
| The person signs out while the stack cannot be reached | The tab forgets the sign-in anyway, and the form says the house could not be told, so the sign-in keeps working elsewhere until it runs out. |
| A member opens an address that is not theirs | Refused in the core's words, rather than answered with an empty page. |
| Parental limits hide a title | It is not shown. The surface does not display a title it then refuses to request. |
| The core lists no channel for the member | Live TV is not shown, neither empty nor as a way to it. |
| Something the house runs was stopped, or left running, because a check on it did not hold | Wherever the surface offers an act the core names, the member is told, in the core's words, that it is not working right now and that the operator has been told. No service is named. |
| The programme on a playing channel moves outside the member's limits | The core refuses the next renewal; the surface stops the player and says why. |
| The browser is on a phone | The same surface, sized for it. Not a second design and not a prompt to install something. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **G10-R1** | What the web surface shows MUST be decided by the identity that signed in, and MUST NOT be a setting, an address or a separate build. |
| **G10-R2** | The web surface MUST NOT implement its own permission model; what a member may do MUST be the core's answer. |
| **G10-R3** | A control a member is not entitled to MUST be refused by the core if it is ever reached, and MUST NOT rely on the surface having omitted it. |
| **G10-R4** | A member MUST be able to see their own requests, ask for something, see what the household holds, and play it. |
| **G10-R12** | Where the household reaches a service that faces them, the surface MUST be able to hand them its address, whether or not that service is the front door. |
| **G10-R13** | Where a service a member is handed to cannot be reached from where they are, the surface MUST say so, and MUST NOT present an address it knows will not answer. |
| **G10-R14** | The player MUST play a title from the address the core answers for it at the stack's front door with the pass in it (`D11-R14`), unchanged, MUST ask the core for a new pass before the one it holds lapses, and MUST NOT hold a media server session or token of the member's. |
| **G10-R5** | Before a member asks for something, the surface MUST state whether it needs approval and whether they have allowance left. |
| **G10-R6** | What a member may watch MUST be the core's answer. The surface MAY render it, and MUST NOT compute, cache or enforce a second copy of it. |
| **G10-R7** | Where the media server cannot be reached, playback MUST be declined with the reason, and MUST NOT be queued or shown as buffering. |
| **G10-R8** | The player MUST NOT implement request, approval or allowance logic of its own. |
| **G10-R9** | A member MUST NOT be shown lifecycle controls, logs, credentials, diagnostics, or another member's requests. |
| **G10-R10** | A refusal MUST be shown as a refusal, and MUST NOT be rendered as an empty result. |
| **G10-R11** | An identity removed from the household MUST result in a signed-out surface at the next refused call, and MUST NOT continue to render what was already loaded. |
| **G10-R15** | Find MUST offer asking for each kind of title `GET /api/askable/kinds` lists for the member, with the units each is asked in, and MUST send the kind and unit chosen (`ARCH-R426`); it MUST NOT offer a kind the read does not list. |
| **G10-R16** | The surface MUST show the member where to watch from `GET /api/front-door` (`ARCH-R416`) in household words, each address as a link and as a scannable code (`G1-R15`), and MUST leave out an address the read says is `not-here`. |
| **G10-R17** | The surface MUST offer "Tell me when…" from `GET /api/notify/mine` (`ARCH-R405`): each way the operator offers by its household name, whether this member receives on it, ticked or unticked with `notify-choose`, and whether this member's phone is registered. |
| **G10-R18** | The surface MUST mark as new each of the member's own requests that changed since this browser last showed it, and MUST keep what was shown in this browser alone; nothing about what a member looked at MAY be sent to or kept on the stack (`ARCH-R140`). |
| **G10-R19** | Where `GET /api/channels` lists channels for the member (`ARCH-R420`), the surface MUST show each with the programme on it now and MUST offer the guide from them; where it lists none, the surface MUST NOT show live TV at all, neither an empty list nor a way to it. |
| **G10-R20** | The guide MUST show every channel `GET /api/guide` answers (`ARCH-R437`) with its programmes in the order they start, each programme the read leaves out shown as a gap and nothing shown past `guide_until`, and MUST NOT widen, narrow or filter the window itself (`D11-R17`). |
| **G10-R21** | The player MUST play a channel from the transcoded playlist the core answers for it at the stack's front door with the pass in it (`D11-R18`), unchanged, MUST ask the core to renew that pass before it lapses and tell the core it stopped when the member leaves the channel, MUST say in household words why where the core refuses to play it or to renew its pass and play nothing more, and MUST NOT hold a media server session or token of the member's. |
| **G10-R22** | Where the core can approve a code a device shows for the member (`ARCH-R500`), the surface MUST offer watching on another device: one field for the code that device shows, sent with `device-approve`, and in household words that the device may play now or why not. It MUST NOT show a token, a session, the media server's name or any step at the media server, and MUST NOT offer it where the core cannot approve a code. |
| **G10-R23** | While browser waking is on (`ARCH-R504`), the surface MUST offer the member to be told on this device when something they asked for is ready, registering this browser as their own endpoint with the stack's public key (`ARCH-R503`) and waking it as `G11-R40` says, and MUST NOT show a push service, an endpoint or a key; while it is off the surface MUST NOT offer it. |
| **G10-R24** | Every signed-in surface, a member's, the operator's console and the first-run setup wizard alike, MUST offer signing out. Signing out MUST ask the core to end the session with `DELETE /api/session` (`ARCH-R907`), MUST forget what the tab holds whatever the core answers or whether it answers at all, and MUST return to the one form saying the person signed out. |
| **G10-R25** | A member's surface MUST say it is in use with `spoke` (`ARCH-R909`) when the page is opened or shown again and every 24 hours while it stays open, and MUST NOT send it from its worker, so the grant its browser plays on holds while the page is used and lapses once it is not (`D11-R23`). |
| **G10-R26** | Find MUST show a quiet note that a title is approximate, beside what it is, where `GET /api/askable` answers it `approximate` (`D4-R28`), and MUST NOT where the read leaves it out. The surface MUST NOT decide on its own that a title is approximate. |
| **G10-R27** | Where `GET /api/capabilities` answered to the member's session says one of the member's acts, playing, asking for something, live TV or signing in, is not working right now because a service it needs was stopped again, or left running, after a proof did not hold (`ARCH-R977`), the surface MUST say so wherever it offers that act, in the core's household sentence and remedy (`G4-R16`), MUST NOT say it of an act the read does not name, and MUST NOT say it of an act once a read no longer names it. It MUST NOT name a service, or show a proof, a secret, a setting or any state of the stack (`G10-R9`). |

## Related

- [N3](../n-companion/n3-household-companion.md) — the same surface, as an app
- [D4](../d-content/d4-request-flow.md) — the request flow rendered here
- [D6](../d-content/d6-household-identity.md) — who is signing in
- [G1](g1-interface-tiers.md) — every action from every surface
- [G6](g6-client-apps.md) — the clients a household already watches on
- [D11](../d-content/d11-watching-what-the-house-holds.md) — the channels and the guide a member is answered
