---
id: N21
title: Asking somebody in
kind: feature
area: N
audience: operator
status: accepted
maturity: building
priority: P2
labels: [mobile, household, ux]
requires: [N1, D6]
relates: [N3, N9, N13, N4]
---

# N21 — Asking somebody in

**Status:** Accepted · **Audience:** Operator · **Area:** N — Companion

---

## Purpose

[D6](../d-content/d6-household-identity.md) exists so an operator never learns
the media server's user administration. The moment it is for is a person on the
sofa asking how they get on — and the thing the operator has in their hand at
that moment is a phone.

[N9](n9-who-gets-in.md) already says what an invitation must state before it is
sent: what it grants, when it lapses, and whether it works away from home.
[N13](n13-taking-away.md) says what taking somebody out must say. This page is
the acts between them: **inviting, handing the invitation over, letting somebody
set a new password, and asking again** — each of which the stack performs over
the same route the other surfaces use.

## Behaviour

### Inviting is offered here, in the stack's terms

A person is named, and given libraries, an age limit and a choice about material
the media server has no rating for. Those are the whole decision, in the words
the stack uses for them, and nothing about how the media server stores any of it
is asked for or shown.

### The invitation is the stack's address, handed over by the operator

What the person needs is one link and how long it is good. The stack builds the address
from what the machine is called on the network, and the app hands that address over as
it came — as text, and as a code another phone can scan from this one's screen. It
builds no address of its own, and it sends nothing itself: the operator hands it over
through the device's own sharing, to whomever they choose.

The page the link opens is also where the person declines. Where the stack mints a join
link (`D6-R22`), the text carries it too, so somebody with the app is taken straight
into it. Each address is offered as a code of its own, labelled with what it opens, and
the first code is the join link where there is one, otherwise the invitation's own
address (`N21-R11`). Where the stack says why there is no join link, that sentence
travels with the invitation (`N21-R12`).

An address that is a number can stop working when a router hands the number to
something else, and the stack says so with the invitation. That caution goes
wherever the address goes.

### What was found is an answer, and four answers are not one

Offering somebody an account twice is ordinary. The stack says what it found: a new
account made, an invitation already standing, a person who has already joined, or a new
way in to an account that was already theirs. Each means a different thing to say to the
person, and none of them is a failure. *Already joined* shown as *invited* sends
somebody a link to an account they have been using for a year.

### Watching and asking can arrive separately

The account a person watches with and the one they ask with live on two services,
and the second can be down while the first is not. Where the stack made the first
and could not yet tell the second, the person can watch and cannot yet ask, and
the app says exactly that. It is neither done nor failed: the next run finishes it
without anybody having to remember.

### A new password is theirs to choose

Where somebody has lost the way into their account, the stack makes the old password
worthless, signs the person out at once, and hands back an invitation to send, whose
page is where they choose the next one. The app offers that act. It never shows, sets or
carries a password, because the operator is not supposed to know one (`D6-R2`).

### An account that runs the media server is not a household member's

The stack refuses to reset the account it signs in with, and the app shows that refusal
with its reason rather than hiding the person from the list.

### What lapsed on the way past is said, in two words

An invitation stands for a window, and one nobody claimed in time is withdrawn on
the way past: the next invitation the stack is asked for sweeps it, and a rehearsed
one names what that sweep would take. What becomes of the account depends on whose
it was. An account lemonfiber made and nobody ever took up is removed, and the stack
names it under `withdrawn`. An account somebody had been in, or one that was there before
lemonfiber offered it, is switched off and kept, because removing it would take away what
they watched, or what lemonfiber did not make;
the stack names it under `suspended`, and offering it again or reissuing it switches
it back on.

Both are invitations the stack withdrew, which is what `N21-R10` asks to be shown.
They arrive on the answer to `invite`, and are shown with it. An operator who
invited somebody last week and hears nothing learns from this whether the account
is gone or waiting to be reissued.

### A rehearsed invitation made nothing

As everywhere (`N6-R1`). Here it decides whether somebody has an account.

## States

| State | Meaning |
|-------|---------|
| Made | An account was made; the address is ready to hand over. |
| Waiting | An invitation already stood for this person; it is the one to send. |
| Joined | They are already in the household. Nothing is sent. |
| Reset | Their old password no longer works and they were signed out; the link is ready to hand over. |
| Not yet asking | They can watch, and the request service has not been told yet. |
| Refused | The stack refused, with its reason. |
| Unknown | The answer could not be read. Never rendered as sent. |

## Edge cases

- **An invitation asked for twice in an evening.** *Waiting* is shown, with the
  same address, and not a second invitation.
- **Invited while the request service is down.** *Made* and *not yet asking*
  together, shown as both.
- **A person the stack cannot find by that name.** The refusal names the name
  that was asked for.
- **Handing over declined by the platform's sharing.** Nothing was sent, and the
  address is still on screen to hand over another way.
- **A reset that lapsed.** The account is switched off and kept, and is shown as
  `suspended` on the answer it arrived on, apart from an offer that was removed.

## Requirements

| ID | Requirement |
|----|-------------|
| **N21-R1** | The app MUST offer inviting a person, with libraries, an age limit and what happens to unrated material chosen in the stack's terms, and MUST NOT ask for or show anything in the media server's own terms (`D6-R5`). |
| **N21-R2** | An invitation MUST be handed over as the personal link the stack gave (`D6-R29`), both as text and as a code another device can scan, and the app MUST NOT construct, shorten or alter an address of its own (`D6-R4`). |
| **N21-R3** | Handing an invitation over MUST be an act of the operator's through the device's own sharing, and the app MUST NOT send an invitation to anybody itself. |
| **N21-R4** | Where the stack carries a caution about the address, it MUST be shown with the address and MUST travel with it when it is handed over. |
| **N21-R5** | What the stack found MUST be shown as the standing it gave — *made*, *waiting*, *joined* or *reset* — and *joined* and *reset* MUST NOT be presented as a new invitation (`D6-R6`). |
| **N21-R6** | Where an account was made and the request service has not been told, the app MUST say that the person can watch and cannot yet ask, and MUST NOT present the invitation as complete or as failed (`D6-R12`). |
| **N21-R7** | The app MUST offer resetting a member's way in so they can choose a new password, and MUST NOT show, set, accept or transmit a password, a one-time code the operator asked for excepted (`D6-R2`, `D6-R10`, `D6-R31`). |
| **N21-R8** | A refusal about a person MUST be shown with the stack's reason and the name that was asked for, and MUST NOT be rendered as an error to retry. |
| **N21-R9** | A rehearsed invitation MUST be labelled as a rehearsal (`N6-R1`), and MUST NOT be presented as an account that exists. |
| **N21-R10** | Invitations the stack withdrew on the way past MUST be shown with the answer they arrived on, and MUST NOT be dropped. |
| **N21-R11** | The text handed over MUST carry the personal link and, after it, the join link (`D6-R22`) where the stack gives one, each as the stack gave it with what it is for (`G5-R14`). Each MUST also be offered as a code another device can scan, labelled with what it opens, and the first code shown MUST be the join link where there is one, otherwise the personal link. |
| **N21-R12** | Where the stack says why an invitation carries no join link (`D6-R24`), the app MUST show that sentence with the invitation, and MUST NOT present the invitation as failed. |
| **N21-R13** | Where the stack answers the action `invite` as `unconfigured` ([`D6-R27`](../d-content/d6-household-identity.md)), the app MUST offer no invitation, and MUST show in its place the stack's own words on where people make their account, with the address as text and as a code another device can scan. |
| **N21-R14** | Who is in the household MUST be shown with every remark the stack makes about it (`noted`), in the stack's words. An account the stack says nobody has claimed MUST NOT be shown as somebody who is in the household. A member MUST NOT be shown any of this. |
| **N21-R15** | The app MUST offer asking for a one-time code with an invitation or a reset, as a choice that is off, saying that whoever reads the code can use it. A code given MUST be shown once, as letters to type and never as a code to scan, with the words that it is not shown again, MUST NOT be kept on the phone, and MUST be put into the text handed over only where the operator chooses that (`D6-R31`). |
| **N21-R16** | The app's household list MUST show the operator how each person gets in, in the stack's words (`way_in`, `D6-R35`): that somebody is on a one-time code without a password of their own, since when, and until when their link is good or that it has run out, with reissuing beside it; that an invitation is open and until when; when and by which way a password was chosen; and that an account has no password and lets in anybody who knows its name (`D6-R36`). It MUST show that an account is locked after wrong passwords and until when, and one that stays off because the stack could not tell why (`D6-R39`). What the stack does not know MUST be shown as not known. A member MUST NOT be shown any of this. |
| **N21-R17** | Before a reset the app MUST offer to say that a device is lost, saying that everybody then signs in again at the request service. After it, the app MUST show where the person was signed out, where they are still signed in and where that is not known, each in the stack's words (`signed_out`, `D6-R37`), and MUST NOT show the reset as having signed them out everywhere where one of them says otherwise. Where the stack answers that no new way in can be made (`device-shut-out`), the app MUST show why, what happens instead and what that means for the person, in the stack's words, before its yes, and MUST NOT call it a reset. |

## Notes

**What the contract carries.** `invitation` answers the `invite` and `reissue`
actions; `invite` takes a name, libraries, an age limit and a word about unrated
material, and `reissue` takes a name.

| Row | Carried | Not carried |
|---|---|---|
| `N21-R1` | The `invite` action's `libraries`, `age_limit` and `unrated`; `applied` on the answer says what was written | The libraries there are to choose from, as a list to pick in. `household` names each member's libraries, not the set a new member could be given |
| `N21-R2` | `link` | — |
| `N21-R3` | — | Nothing is needed: handing over is the device's act, not the stack's |
| `N21-R4` | `caution` | — |
| `N21-R5` | `standing`: `made`, `waiting`, `joined`, `reset` | `declined` (`D6-R16`), which `N9-R7` also waits on |
| `N21-R6` | `linked`: `made`, `not-yet`, `not-tried` | — |
| `N21-R7` | `reissue`, answered with an `invitation` whose standing is `reset` | — |
| `N21-R8` | The refusal, as `error` | — |
| `N21-R9` | `rehearsed` | — |
| `N21-R10` | `withdrawn`: offers nobody took up, removed. `suspended`: accounts somebody had been in, or that were there before lemonfiber offered them, not claimed in time, switched off and kept. On a rehearsal, each names what would be | — |
| `N21-R11` | `link`, `join` | — |
| `N21-R12` | `unjoinable`, why there is no join link | — |
| `N21-R14` | `noted` on the reading of the household, each remark in the stack's words | — |
| `N21-R15` | `code` | — |
| `N21-R16` | `way_in`, `chosen`, `code_used`, `invited_at`, `link_until`, `locked`, `own_account`, `accepted`, `taken_out` | — |
| `N21-R17` | `signed_out` | — |

**`D6-R13` is not a row here.** An offer nobody claimed is withdrawn, and
withdrawal removes an account lemonfiber made, so there is no member left to re-issue to without
naming their access again. `reissue` makes an *existing* account claimable. Asking
again after a lapse is `invite`, which takes the access afresh — and nothing on the
wire keeps what the lapsed invitation granted to offer back. A lapsed reset is the
exception: its account is kept, switched off, and `reissue` switches it back on.

## Related

- [N1](n1-companion-app.md) — parity, and what the app may claim
- [N9](n9-who-gets-in.md) — what an invitation states before it is sent
- [N13](n13-taking-away.md) — taking somebody out
- [N3](n3-household-companion.md) — what the person sees once they are in
- [N4](n4-native-integration.md) — the device's own sharing, and what a notification may say
- [D6](../d-content/d6-household-identity.md) — household identity and invitations
