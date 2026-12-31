---
id: D6
title: Household identity & invitations
kind: feature
area: D
audience: both
status: accepted
maturity: building
labels: [household, security]
relates: [C6, D1, D4, D7, D8, G6]
---

# D6 — Household identity & invitations

**Status:** Accepted · **Audience:** Both · **Area:** D — Content & household

---

## Purpose

Get everyone else in the home an account, without the operator learning Jellyfin's
user administration.

Adding a household member currently means: open Jellyfin, find user management,
create a user, set a password, decide library access and parental limits, then
tell the person their credentials over a messaging app — which is both awkward
and a poor way to handle a password.

The operator does this a handful of times, always from a cold start, always
having forgotten where the settings are.

## Behaviour

### One account per person, covering everything

A household member's Jellyfin account is their identity for both watching
(Jellyfin) and requesting (Seerr, authenticating against it). One credential,
created once.

### Invitations rather than credential handover

The operator creates an invitation; the household member sets their own password.

```
$ lemonfiber invite ana
  ✓ ana is invited — the link works once, for 48 hours

  Send this:
  http://192.168.1.20:5056/invitation/5d1c…

  [QR code]

  They choose their password there, or say they would rather not. After that they sign in as `ana` at http://192.168.1.20:8096
```

With `--code` the answer also carries a one-time code, ten letters they can type with
their name on a television before they have opened the link.

**The page is answered by the stack, never by a process that lives only as long as an
operator's session.** `lemonfiber ui` keeps nothing running once the operator closes it
(`G1-R5`), so an invitation that only worked while it did would stop working the moment
the operator went to bed. What matters is how long the process lives, not who built it:
the decline page is served by a lemonfiber-built image that the stack runs under its
restart policy
([ADR-0029](../../../00-overview/decisions/0029-a-household-service-declines-an-invitation-with-one-key.md)).
Accepting and declining are the same page, and the stack serves it from a service it
keeps running under its restart policy, beside the household front door and at the same
binding tier ([C6](../c-trust/c6-web-security.md)), which is where the invitee already
is. The front door itself is Seerr or Jellyfin, and lemonfiber adds no route to either.

**A refusal is the invitation's standing.** The page declines the one invitation
its address names and nothing else. The service answering it disables the account
at once, so it can no longer be signed in to or claimed, and keeps the refusal
until the core next reads the household, which reports the invitation as
`declined` rather than `expired`. A declined account is kept, disabled, until the
operator removes it or re-issues the invitation: it is not swept when 48 hours
pass, because a refusal is something the operator should see before it goes.

**The name alone opens nothing.** What `invite` does is create the account (`D6-R12`
says so plainly — an invitation issued while Seerr is down still creates it) with a
random password nobody is told, and record that nobody has claimed it. The personal link
is what opens it: its page changes that password into the one the person chooses, acting
as the person. It is claimed once, because one service makes every claim, one at a time;
and it expires because an account lemonfiber made and nobody claimed within 48 hours is
removed rather than left standing
([ADR-0072](../../../00-overview/decisions/0072-the-personal-link-opens-an-invited-account.md)).

**Where the accounts are held outside the stack, the invitation is a share.** Plex keeps
its accounts at plex.tv, so there is no password here to choose or to change. The
operator names the account the person has there, the media server is shared with it, and
the person accepts at that host. There is no personal link, no QR code and no one-time
code, and a reset is refused, saying where the password is changed (`D6-R43`).

**The page is as private as the home network is.** Without a certificate of the
household's own, what is typed on it can be read by somebody listening on that network,
as every sign-in at the media server's own address can. The page says so, and a
household with a name and a certificate gets the encrypted address without asking.

**A one-time code is for a television.** It is the account's password for a moment, in a
form somebody can type with a remote. The operator asks for it and sees it, which makes
it the weakest of the ways in, so it is never made unasked and ends itself after its
first use. The television stays signed in. Until the link's window closes, whoever holds
the link can still choose the password; after that the person watches on that television
alone until the operator reissues the invitation.

**The stack takes an invitation back when its window closes**, whether or not a
lemonfiber process is running, because a way in that waits for the operator's next
command stands open for as long as the operator is away. The decline service checks once
a minute. An account lemonfiber made and nobody was ever seen in is removed; any other is
switched off and kept: one somebody has been in, because it holds what they watched, and
one that was there before lemonfiber offered it, because lemonfiber did not make it.
It removes an account only where a read made just before the removal shows the account
is the one the invitation names, made by lemonfiber, under the same issue time, with no claim recorded, no
administrator's rights and nobody ever seen in it; anything else, or a read that does
not answer, switches it off or leaves it as it is. The core reports an invitation taken
back either way as `expired`, and never as an account that went missing
([ADR-0029](../../../00-overview/decisions/0029-a-household-service-declines-an-invitation-with-one-key.md)
§2a).

**An invitation also opens the app.** Beside the personal link, the core mints a join
link: the companion's own address for this invitation, in the app's own scheme,
`lemonfiber://join`. It carries what the app needs to reach the house and know it — the
address pairing material names, the fingerprint of the certificate that address
presents, and the stack's identifier — with the name the person signs in as, when the
link stops being good, and the invitation's secret. A phone that opens it adds the
house, asks the person to choose a password, and lands them on Home
([N3](../n-companion/n3-household-companion.md), `N3-R26`).

The secret is the invitation in the app's hands, and the personal link carries the same
one (`D6-R23`). It lets the person choose their password through the core, once, within
the invitation's window, acting as their own account at the media server and never as
the administrator. The core keeps it only as a hash on the offer, so a copy of the
record claims nothing, and every new offer or reissue mints a new one. Somebody already
in the house is given a link with no secret: it adds the house to their phone, and they
sign in with the password they have.

The link is the app's own scheme rather than a web address on the house, because a house
on the home network has no public name and no publicly trusted certificate, and a phone
opens a web address in an app only for names fixed when the app was built and checked
over the internet. A scheme opens on any network, with nothing reached first. On a phone
without the app it opens nothing, which is why the invitation always carries the
personal link.

Where the web surface has not been served encrypted on the network, the core has no
address a phone could pin, so the invitation is made all the same, without a join link,
and says why. It never composes an address to fill the gap.

The operator never chooses or transmits someone else's password.

The QR code matters more than it looks: the recipient is usually holding the
phone they'll watch on, and typing a LAN URL and credentials on a phone keyboard
is exactly the friction that makes people give up.

### Access is decided at invitation, in plain terms

Which libraries, and any age limit ([D8](d8-parental-controls.md)) — asked as
"what should Ana be able to see?", not as a permissions matrix.

### Household members are listed and manageable in one place

Who exists, what they can access, when they last watched, and what they've
requested — without opening two web UIs.

### Removal is complete and honest

Removing someone revokes access to both Jellyfin and Seerr, and states what
happens to their watch history and outstanding requests. Partial removal — no
longer able to watch but requests still arriving — is a confusing state to leave
behind.

What the removal says about watch history is part of its machine-readable answer,
beside the requests it counts, so a surface that is not the terminal states it in
the stack's words rather than its own (`D6-R18`). And the yes to a removal is the
offer its reading answered, not a bare confirmation: reading what removing somebody
costs and agreeing to it are two requests, and between them a request can be made
or an account can change. The removal builds the offer again from what the services
hold when it runs and refuses by name where anything moved, so a yes agrees to the
cost that was read (`D6-R17`).

### LAN-only, and said plainly

Household access works on the home network. Watching from elsewhere is not
supported in 1.0 ([B7 deferred](../README.md#b--running-it)), and the invitation
states this rather than letting someone discover it at a friend's house.

### On the companion

*Access is decided at invitation, in plain terms* becomes several requirements,
because an invitation sent from a phone is the one most likely to be sent without
its terms being read ([N9](../n-companion/n9-who-gets-in.md)). `N9-R5` requires
an invitation to state what it grants — libraries, filtering, unrated material,
and whether requests may be made — **before** it is sent, and `N9-R6` requires it
to state when it lapses.

Afterwards, `N9-R7` requires two outcomes kept apart: lapsed unaccepted, and
declined by the invitee (`D6-R16`). From the operator's end they look identical —
nobody arrived — and each has a different next move, which is the argument
[D9](d9-pipeline-trace.md) makes about content that never appeared, applied to
people.

*LAN-only, and said plainly* becomes `N9-R9`: where something works only on the
household network, the app says so. That matters more here than anywhere else,
because the app is the thing most likely to be held at a friend's house.

*Removal is complete and honest* is where rounding does the most damage. `N13-R1`
requires how far a revocation reached shown as *everywhere*, *media-server-only*
or *nothing*, and `N13-R2` forbids rendering the middle one as complete
([N13](../n-companion/n13-taking-away.md)). That middle state is precisely the
one this feature refuses to leave behind — and flattening it into *removed* is
how it gets left behind anyway. `N13-R19` carries `D6-R9` to the phone: what
removal does to watch history and to requests is stated before it is agreed to,
with every finding in the stack's words.

### A member's name, and a member who is nobody in particular

A member's session is answered with the member's display name as the media
server holds it, so a surface can greet them without asking. The operator can
also be answered with what a member invited with the household's defaults would
be told and could watch — the household's default access and allowance, read
for nobody — so the member's side can be seen without reading any member's
requests or watch history.

## States

Per household member:

| State | Meaning |
|-------|---------|
| `invited` | Invitation issued, not yet accepted |
| `expired` | Invitation lapsed unused |
| `declined` | The invitee refused the invitation on the page its personal link opens |
| `active` | A password of their own was chosen, or a one-time code opened the account |
| `restricted` | Active with content or library limits |
| `suspended` | Access temporarily withdrawn; account retained |
| `removed` | Access revoked everywhere |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Invitation link intercepted on the LAN | Single-use and short-lived. Whoever opens it first can choose the password. The person then reads that it was used and tells the operator, who sees when; reissuing signs the other out. |
| Invitation expires unused | The stack takes it back within a minute: an account lemonfiber made and nobody was seen in is removed, and any other is switched off, an account that was there before included. The core reports it as `expired`. Re-issuable without recreating the account definition. |
| Invitee declines | The account is disabled at once and can no longer be claimed. The core reports the invitation as `declined` rather than `expired`, and the account stays, disabled, until the operator removes it or re-issues the invitation. |
| Personal link opened after it was used or lapsed | Says that it was used, or that it is no longer open, and changes nothing (`D6-R34`). |
| The stack is stopped when the invitee opens the personal link | Nothing answers, as with the sign-in address. The invitation stays `invited` until it lapses. |
| Invitee sets a weak password | Enforce a minimum; keep the message brief and non-lecturing. |
| Person already has a Jellyfin account | Detect and offer to grant Seerr access rather than creating a duplicate. |
| Seerr unavailable at invitation time | Create the Jellyfin account and complete the Seerr link when it returns; report the partial state. |
| Household member forgets their password | The operator reissues their invitation. They never see or set the password themselves. |
| Removal with outstanding requests | State what happens to in-flight requests before confirming. |
| Removal with watch history | Ask whether to retain or delete it; deleting is irreversible. |
| Operator invites someone while the stack is stopped | Requires Jellyfin running; say so rather than failing obscurely. |
| Two people share a device | Supported — Jellyfin handles multiple profiles on one client. |
| Invitee on a device that can't scan QR | The URL is always shown alongside. |
| Join link forwarded to, or intercepted by, somebody else | Whoever opens it first and can reach the house may claim that one account within its window, as with the personal link. It carries no credential to any other account, nothing of the operator, and nothing usable off the household network. The operator sees the account claimed in the household; declining or removing it is the remedy. |
| Join link opened after the account was claimed | The claim is refused, saying that the invitation was used already. The app still adds the house until the link lapses, and the person signs in with their password. |
| Join link opened after it lapsed | The app refuses it before reaching the house, and the core refuses a claim on a lapsed offer whatever the link says: the core's record decides, not the link. |
| Join link text replaced on the way | A channel that can rewrite the invitation can point somebody at another house to set a password there. That is the trust the personal link already rests on; it is stated, not mitigated. |
| Web surface not served encrypted on the network | The invitation is made with its personal link and without a join link, and says why there is none. |
| Somebody types a member's password wrong five times | The media server locks the account. Nobody can sign in with it for 15 minutes, what is playing goes on, and then it is open again (`D6-R38`). |
| Two people use the link and the code at the same moment | The one who chooses a password has the account, and the other is signed out. |
| A phone or tablet is lost | The operator reissues and says that a device is lost: the person is signed out everywhere, and everybody signs in again at the request service. |
| An invitation was open when this version was installed | Its account has no password and stands open as before, for what is left of its 48 hours, after which it is taken back. The doctor and the household listing name it, and reissuing closes it at once (`D6-R36`). |
| Household member should also be an operator | Out of scope. lemonfiber has a single operator; a second person needs host access. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **D6-R1** | A household member MUST require only one account, serving both watching and requesting. |
| **D6-R2** | The operator MUST NOT set, choose or learn another person's password. There are two exceptions. One is a one-time code (`D6-R31`): lemonfiber MAY draw one at random where the operator asks for it, and the operator MAY pass it on. The other is the new password of another administrator of the media server who is reset (`D6-R10`): drawn at random, shown once, for the operator to pass on and for that administrator to change. |
| **D6-R3** | Invitations MUST be single-use and MUST expire. Choosing a password by any way an invitation carries MUST end every other way it carries. |
| **D6-R4** | Invitations MUST be presented as both a URL and a QR code, the personal link (`D6-R29`) first. |
| **D6-R5** | Library access and any age limit MUST be selectable at invitation time in plain language. The answer MUST say what the media server holds of the libraries, the age limit and unrated material, read after it was written, and never what was asked for in its place. Where the two differ, lemonfiber MUST write it once more and read it again before it says so. A limit stands where the media server lets the person watch no more than was asked; no age limit at all, every library, and anything the server cannot name MUST count as more. An age no higher than the one asked MUST count as standing, also where the server names no certificates. A higher one MUST count as the same where the server names its certificates and none of them lies between the two ages, and as more where one does; where the server names none, a higher age MUST count as not known. Where it holds less than was asked, the limit stands, and the answer MUST say what is less and MUST NOT advise trying again. An invitation that is new, renewed or a share (`D6-R43`) and for which any of these three limits was asked MUST NOT be handed out while that limit does not stand or cannot be read, and the answer MUST say why and that the same command starts it again. Somebody already in the household MUST keep their account, and the answer MUST then say that the limit does not stand, or that it could not be read, and how to set it again. Where no limit was asked, nothing MUST be held up over one. |
| **D6-R6** | An existing Jellyfin account MUST be detected and reused rather than duplicated. |
| **D6-R7** | Household members MUST be listable with their access, activity and requests in one place. |
| **D6-R8** | Removal MUST revoke access in both Jellyfin and Seerr. Somebody MUST be said to be removed only once the media server was read again and no longer holds them, after one more try where it did, and nothing MUST be taken from the request service before that is known. A removal that was begun and not finished MUST be finished by the same command, also where the media server no longer holds the person. Until then the household listing and the doctor MUST name it with that command, and an invitation under the same name MUST be refused with it, before anything is made. Who was being removed MUST be told by the id of the account they had and never by the name alone: somebody new under that name MUST NOT be taken for them, and the command MUST then name that id. |
| **D6-R9** | Removal MUST state the effect on watch history and outstanding requests before confirming. |
| **D6-R10** | Except where a host outside the stack holds the accounts, where a reset is refused (`D6-R43`), the operator MUST be able to issue a password reset without learning the password, save for another administrator's, as below. A reset MUST make every earlier password of the account worthless and MUST end every session of that person at the media server and at lemonfiber at the moment it is issued, not when a new password is chosen. At that same moment every `member:<account>` key for that account (`C10-R1`), whoever minted it, MUST be revoked, and the answer MUST say so, or that it could not be done and a program holding one still gets in. It MUST work on an account that is switched off and on one lemonfiber never invited. Where the new offer cannot be written down, the reset MUST NOT change anything. Where the media server does not finish it, the refusal MUST say until when the account stands unless the reset is finished, and that no password opens it after that. For an administrator of the media server other than the one lemonfiber signs in as, a reset MUST set a random password instead of making a personal link, MUST show it to the operator once, on the command line, and MUST NOT write it to the journal, a log, a notice, an export or any answer that is kept or given again; with `--json` it is in the answer of that run and nowhere else; a reset of such an account asked anywhere else MUST be refused before anything changes, naming `lemonfiber reissue <name>`. The operator MUST be told to pass it on and that the person changes it at the media server. Where a reset gave the administrator's right back that an earlier one, cut off, still owed, the answer MUST say that the account is an administrator again, because lemonfiber cannot tell whether somebody took that right away on purpose in between. The account lemonfiber signs in as MUST be refused, saying that it is that account. |
| **D6-R11** | Invitations MUST state that access is limited to the home network. |
| **D6-R12** | An invitation issued while Seerr is unavailable MUST still create the Jellyfin account and complete the link later, reporting the partial state. |
| **D6-R13** | Expired invitations MUST be re-issuable without redefining the member. |
| **D6-R14** | lemonfiber MUST NOT grant household members any access to lemonfiber itself. |
| **D6-R15** | An invitation MUST offer the invitee a refusal of that invitation only, on the page its personal link opens (`D6-R29`), served by a service the stack keeps running under its restart policy beside the household front door, at the household binding tier, and never by a process whose lifetime is an operator's session — the CLI, the TUI or `lemonfiber ui` (`G1-R5`); who built the serving image does not matter. |
| **D6-R16** | A refusal MUST make the invitation unclaimable at once, MUST be kept by the stack until the core reads it, and the core MUST report it as the invitation's standing, `declined`, told apart from one that lapsed (`expired`). |
| **D6-R17** | Reading what removing a household member costs MUST answer with an offer naming what it read; the removal MUST take that offer as its yes, alike at the command line and over the web API (`ARCH-R48`), MUST build it again from what the media server and the request service hold when it runs, and MUST be refused, naming what moved, where the two differ. A bare `confirm` MUST NOT be a yes to a removal over the web API (`N13-R7`). |
| **D6-R18** | The `removal` envelope MUST state what removing the person does to their watch history, in the stack's words, in the reading before the removal and in the answer after it runs, so that no surface writes that statement itself (`D6-R9`, `N13-R19`). |
| **D6-R19** | The core MUST answer a member's session with the member's display name as the media server holds it. |
| **D6-R20** | The core MUST answer the operator's session with what a member invited with the household's default access and allowance would be told and could watch, and MUST NOT read or name any member's requests, allowance or watch history to answer it. |
| **D6-R21** | When an invitation's window closes, the stack MUST take it back without a lemonfiber process running: an account lemonfiber made for an invitation and nobody was ever seen in MUST be removed, and any other MUST be switched off and kept: one somebody has been in, and one that was there before lemonfiber offered it, by a reset or by an invitation. Whether lemonfiber made an account MUST be told by its own record of the offer under the account's id, carried over when the same account is offered or reset again, and never by its name; where that does not say, lemonfiber did not make it. An account opened with a one-time code (`D6-R32`) MUST be left as it is, and its personal link MUST stop working. An account MUST be removed only where reads made just before the removal show that the core's invitation table names it under the same issue time as one lemonfiber made, that it is not an administrator, that no claim of it is recorded, finished or begun, that no change of its password is recorded after it was issued, and that the media server holds neither a last sign-in nor a last activity for it; on any other answer, or none, it MUST be switched off or left as it is. An account the table does not name MUST be left as it is, and where it opens without a password it MUST be named to the operator as `D6-R36` says. An account the media server lets another provider sign in MUST count as claimed, a provider lemonfiber set itself to end a one-time code or to hold a lock excepted. A declined invitation MUST NOT be taken back. That an account was switched off or removed MUST be said only once it was read back, after one more try where it did not stand; where it still does not, or cannot be read, the answer MUST say that the account can still be opened, or that this is not known. The core MUST report an invitation taken back this way as `expired`, and MUST NOT report a removed one as an account that went missing. |
| **D6-R22** | Every invitation that is not a rehearsal MUST carry a join link where the web surface has last been served encrypted on the network and its certificate and address can be read. The link MUST be `lemonfiber://join?` followed by these parameters, percent-encoded and no others: `address`, `fingerprint`, `stack`, `expires` and `name`, and `claim` exactly where the standing is `made`, `waiting` or `reset`. `address`, `fingerprint` and `stack` MUST be what pairing material carries at that moment (`N1-R18`, `N1-R48`, `N1-R62`), and the core MUST NOT build the address itself; `expires` MUST be the moment the offer lapses, or for `joined` the moment the invitation's hours from now run out, written as every instant is, in whole seconds since the Unix epoch ([ARCH-R274](../../../20-architecture/contracts/web-api.md)); `name` MUST be the account's name as the media server holds it; `claim` MUST be the invitation's secret, at least 128 random bits minted for this offer. |
| **D6-R23** | The core and the service that serves the page MUST keep an invitation's secret only as a hash. The personal link and the join link's `claim` MUST carry the same secret. Offering the same person again, or reissuing, MUST mint a new one, and an older one MUST stop claiming anything. |
| **D6-R24** | Where no join link can be made (`D6-R22`), the invitation MUST still be made, MUST carry its personal link and no join link, and MUST say why there is no join link in words every surface can show, naming no command (`N1-R76`). A rehearsal MUST carry no link, no code and no such sentence, because it mints none. |
| **D6-R27** | Where the media server the household watches from holds no invited members, since the service filling `media.serve` and the one filling `identity.source` are not of one media server, `lemonfiber invite` and the action `invite` MUST be refused before any account, link or address is made. The refusal MUST name the media server chosen, MUST say that people sign in there with an account made in that server itself, and MUST give the address it is reached at. `GET /api/capabilities` MUST answer the action `invite` as `unconfigured` meanwhile. No surface MAY offer an invitation that would be refused so: the end of setup, the console and the app MUST say in its place where people make their account. Members invited before MUST be left as they are. |
| **D6-R25** | A claim MUST be refused unless the secret's hash is on the offer standing for that account, the offer has not lapsed and has not been declined, no claim of the account is recorded since that offer, and the account is not switched off and not an administrator. Every claim, from the page or from the app, MUST be made by the service that serves the page, one at a time, so that of two at once exactly one succeeds. A claim that succeeds MUST set the password the person chose on their own account at the media server, acting as that account and never as the administrator; MUST spend the secret; and, made in the app, MUST open a member session. A claim of which it is not certain whether it set the password MUST leave the offer open. Where it did set it, only that password MUST be taken with the invitation from then on, and another one MUST be answered with that the one chosen before counts; where it did not, the next one typed MUST be set. A claim that succeeded while a device may still be signed in with the password from before MUST say so, and how to sign it out. The operator MUST NOT be able to read or set the chosen password (`D6-R2`). |
| **D6-R26** | A chosen password shorter than the minimum the core enforces for its own credential MUST be refused, naming that minimum, briefly and without lecturing. The page and the app's claim MUST hold the same minimum. |
| **D6-R28** | Except where a host outside the stack holds the accounts (`D6-R43`), an account made or reset for an invitation MUST hold a random password from the moment it can be signed in to, or, where the media server takes no password with a new account, from the next call after it was made. lemonfiber MUST NOT show or log that password, and MUST keep it only encrypted under the invitation's own secret, which it does not keep. An invited or reset account's name without a password MUST open it nowhere: not at the media server, the household's address, the proxy, the request service or lemonfiber. |
| **D6-R29** | Except where a host outside the stack holds the accounts (`D6-R43`), every invitation that is not a rehearsal and not `joined` MUST carry a personal link: a web address for that invitation alone, at the household address the core hands out for the service that serves its page, or under the household's own name where that name answers, when the invitation is made, over HTTPS with a certificate for that name from a public authority. That MUST be judged against the public roots lemonfiber carries and never against what this machine was told to trust, since a root the operator added here is on none of the household's phones. The core MUST NOT build the address from a guess. The page MUST name who the invitation is for, MUST let the person choose their password or decline, and MUST be served whether or not a lemonfiber process runs and whether or not the web surface was ever served encrypted. Opening the page MUST change nothing. Because its address carries the invitation's secret, every answer on it MUST forbid storing it and naming it to another site, and the page MUST load nothing from elsewhere; the service that serves it, the stream guard and the stack's proxy MUST NOT write that address to any log, also where the proxy publishes the page under the household's own name. Where no service serves such a page, the invitation or reset MUST be refused before an account is made or reset, a rehearsal of it included, naming what to install and the whole command, also where a join link could be made or a one-time code was asked for: the app's claim and the end of a code are that same service's. |
| **D6-R30** | The page MUST say, before a password is typed, whether what is typed crosses the network encrypted. Where the household's name answers with such a certificate (`D6-R29`), the invitation MUST carry that address and no unencrypted one, and otherwise the unencrypted one. Where that unencrypted address only sends a browser on to another, the invitation or reset MUST be refused before an account is made or reset, saying so and what ends it, because the link would open for nobody. |
| **D6-R31** | An invitation or a reset MUST carry a one-time code only where the operator asked for one in that act. The code MUST be ten letters drawn at random from the nineteen lower-case letters that are neither a vowel nor `l` or `y`, MUST be shown once, in the answer to that act, in two groups of five with the words that the space is not typed, and MUST NOT be logged or kept in a form lemonfiber can read back without the invitation's secret. It MUST work at the media server's own sign-in, as that account's password, before the link was ever opened. |
| **D6-R32** | A one-time code MUST stop opening the account within 15 seconds of the first sign-in with it where the media server answers each request within half a second and one look at every account takes no more than five, and otherwise with the first look the server answers whole; and it MUST stop at once when a password is chosen, the invitation is declined, reissued or its window closes. The session it opened MUST go on, and the personal link MUST stay good until its window closes, so the person can still choose a password of their own; choosing one ends that session as it ends every other. The core MUST record that the code was used and when. lemonfiber's own sign-in MUST NOT open a session on a code, and MUST answer that a password has to be chosen first. A password from before a reset that was not finished MUST NOT open a session there either, and MUST NOT be called a one-time code: the answer MUST say that a new link is needed. |
| **D6-R33** | Wrong passwords offered at any door MUST NOT keep an invited person from using their personal link, and MUST NOT switch off an account whose invitation is open. |
| **D6-R34** | The page MUST answer every address whose secret it does not hold, and every one whose invitation lapsed or was replaced, in one and the same way: that the invitation is no longer open, and to ask whoever sent it. It MUST NOT say whether an account or a person exists, and MUST NOT ask the media server before the secret is known. It MUST NOT say more to anybody who does not present the invitation's own secret, and to somebody who does it MUST say which of these holds: that it was used already, and to tell whoever sent it where that was not them; that it was declined; or that the media server cannot be reached now, that nothing changed, and to try again. |
| **D6-R35** | The household listing MUST say of each person whose invitation is open when it was made and until when its link is good, and of each person how they get in: a password of their own, with when and by which way it was chosen where that is recorded; a one-time code and no password of their own yet, with when the code was used and until when their link is good, or that the link has run out and `lemonfiber reissue` gives a new one; or no password at all, which lets in anybody who knows the name. Where neither the media server, nor lemonfiber's record, nor the doctor's last try (`D6-R36`) says whether an account has a password, or where a record cannot be read, it MUST be said as not known, and MUST NOT be shown as any of these. Of a person whose account a host outside the stack holds (`D6-R43`) the listing MUST say, in place of how they get in, whether they accepted, and MUST name that host. |
| **D6-R36** | The doctor MUST name every account that opens without a password, whoever made it, say that anybody who knows the name can sign in to it, and name `lemonfiber reissue <name>` as the way to close it, or, for the administrator lemonfiber signs in as, that a password is set at the media server. Where the media server does not say whether an account has a password, a doctor run somebody started MUST find out by signing in to each account once without one, at most once an hour for each, and MUST say in that run that it tries each account once without a password, and that this counts at the media server as a sign-in, under `--json` on standard error (`G1-R7`); a run on a schedule and a rehearsal MUST NOT try any, and an account with an open invitation MUST NOT be tried. Such a try MUST NOT count as somebody having used the account: what the media server says of its last sign-in and last activity MUST be read before the try and kept, and lemonfiber MUST go by that wherever it says or judges whether and when somebody used the account, until the media server names a later moment than the try. An account that could not be tried MUST be named as not known, with why, and never as safe. The household listing MUST say the newest answer with when it was found, and MUST NOT try any account itself. Where a host outside the stack holds the accounts (`D6-R43`), the doctor MUST NOT try any of them, MUST say once that they are held at that host and that whether one opens without a password cannot be told here, and MUST NOT say that none does. |
| **D6-R37** | The answer to a reset MUST say of the media server, lemonfiber and the request service whether that person was signed out there, is still signed in there, or that it could not be told. An ordinary reset MUST leave the request service's sessions as they are. Where the operator says that a device is lost, the reset MUST sign everybody out of the request service, and MUST say before it is agreed to that the whole household signs in there again; an ordinary reset's answer MUST name that way. Where a host outside the stack holds the account (`D6-R43`), the answer for a lost device MUST be the one that row gives. |
| **D6-R38** | An account the media server itself locked for wrong passwords MUST be let in again 15 minutes after the lock, without a lemonfiber process running, with its count of wrong passwords at none, and MUST NOT take a password in between. The time MUST be counted from the lock, not from when it was noticed. Sessions that were open MUST go on once the lock was noticed, within seconds of the sign-in that caused it. An account MUST NOT be let in this way unless the media server's own record says it locked it and its count of wrong passwords explains that; an account somebody switched off, before the lock was noticed or at any time after it, MUST stay off wherever that can be told. Where it cannot be told whether the server or somebody switched the account off, it MUST stay off. An administrator's account MUST be let in again the same way. The administrator lemonfiber made for itself MUST hold a password drawn at random and MUST NOT be locked by wrong passwords where the media server lets an account be exempt; `lemonfiber seed` MUST put that back where it was changed, for that account alone, and MUST say that it did, and MUST say so where that account is still switched off, with who switches it on. A stop half-way MUST NOT leave an account closed: the lock MUST be finished at the service's next start, `lemonfiber doctor --fix` MUST open an account left closed past its time where what was set aside is recorded, MUST start the service again where it does not answer, and MUST NOT put back anything it does not know. A media server that lifts its own lock MUST be left to do so; a sign-in of lemonfiber's own that is refused because the account is closed (`ARCH-R1111`) MUST be said as locked, as switched off, or as one of the two where the server does not tell which, with who opens the account and how, and MUST count as not answered and never as a wrong password. It MUST be tried once more after the end the server gives, and never before it; where the server gives none, it MUST NOT be tried again until somebody runs a command that needs it. Where the filler speaks a lower minor, lemonfiber MUST say that the account may be locked. `lemonfiber reissue <name>` MUST end a lock at once. |
| **D6-R39** | The household listing MUST say of a locked account that it was locked for wrong passwords, when, and until when nobody can sign in with it, that sessions that were open go on, and that `lemonfiber reissue <name>` gives a new way in at once. It MUST say of one that stays off because lemonfiber could not tell, that it is off, why it could not be told, and that switching it on at the media server lets the person in. The doctor MUST name both; MUST name an account left closed past its time, an administrator's first, with `lemonfiber doctor --fix`; MUST name an account the media server refuses to let the stack open again, since when, and an account no password opens for no recorded reason, both with `lemonfiber reissue <name>`; MUST say that an entry of the media server's log about a lock could not be read, so that somebody may stay locked out unnamed; MUST say since when the stack could not look for locks, where it cannot, and that an account locked in that time stays off until `lemonfiber reissue <name>` or somebody switches it on at the media server; and MUST name an account that was locked three times or more within a day as one somebody may be guessing at, lemonfiber's own administrator included. Somebody signing in MUST NOT be told any of this; their answer stays that of a wrong password. |
| **D6-R40** | The doctor MUST NOT say of a key lemonfiber made at the media server that it has not been used, or that its use is accounted for, where the media server does not date every use of a key. It MUST say in its place, as information and not as a check that passed, that lemonfiber cannot tell on this media server when a key is used, so a stolen key would not show here. |
| **D6-R41** | The doctor MUST name every account that is switched on and that the media server never locks after wrong passwords, an administrator's first, and MUST say that its password can be guessed at without end by whoever can reach the media server. The account lemonfiber itself signs in as MUST be left out: its password is drawn at random (`D6-R38`), and a number would let anybody lock lemonfiber out. An account whose invitation is open MUST be left out too, since it has no number on purpose until that is over, unless it is an administrator's, whose number the decline service does not put back. For six minutes after its invitation is over, because the window closed or its person chose a password, such an account MUST still be left out, so that the decline service, which puts the number back once the person is in and after five minutes at the latest, has the time for it. Where who has an open invitation, or who just chose a password, cannot be read or is not told, the doctor MUST say that it is not known, and MUST name nobody. Where it is not known whether the media server locks an account after wrong passwords, the doctor MUST NOT name it as one it never locks, and MUST say that it is not known and why; a media server that locks by a rule of its own and keeps no number per account MUST be said to do so. `lemonfiber doctor --fix` MUST offer to have the media server lock those accounts after five wrong passwords, and MUST ask before it does, naming each account and saying what follows: whoever types five wrong passwords locks that account for a while, and whether the stack lets it in again by itself after 15 minutes or leaves it locked until the operator opens it. Where this version of the media server never locks and no number makes it, the doctor MUST say so and that a later version does, and `--fix` MUST offer nothing. A number that is there MUST stay as it is, whoever chose it. Nothing MUST be changed without that yes. |
| **D6-R42** | An account on a connected media server that lemonfiber did not make MUST NOT be changed, reset, switched off, unlocked or tried without a password unless the operator names it in that act and was told that it was there before lemonfiber, and MUST NOT be removed by lemonfiber at all: removing that person takes away only what lemonfiber gave them. A session on such an account MUST NOT be opened for anybody but the person who signed in to it, the operator included. Inviting a name that is taken there MUST change nothing, MUST answer that the person signs in with the password they have, and MUST carry no link and no code. The household listing MUST say of each such person that they were there already. |
| **D6-R43** | Where the service filling `identity.source` declares that a host outside the stack holds the accounts it answers for (`accounts_at`, `ARCH-R1021`), an invitation MUST share the media server with the account the person has there. It MUST carry no password, no personal link, no join-link `claim` and no one-time code, and MUST name that host as where they accept it. Asking for a one-time code MUST be refused before anything is made. Whether they accepted MUST be read from what that service says of them, never from a password. Where a share that is still open cannot be offered again, its earlier offer MUST go on standing, and where lemonfiber had made no offer on it, none MUST be recorded. Where an open share already stood that lemonfiber did not make, the rehearsal, the reading before a yes where `invite` asks one, and the answer MUST say so, and that it is taken back with the offer when that lapses. A share that was accepted before the invitation MUST NOT be taken back by a lapse. A reset MUST be refused with nothing changed, naming that host as where the account and its password are changed, how the person is taken out of the household and what that does to their account (`D6-R44`). Where a device is lost and the operator agreed to it, everybody MUST be signed out of the request service and that person of lemonfiber, every `member:<account>` key for that account (`C10-R1`) MUST be revoked, and the answer MUST say that nothing here signs the device out of that account, that whoever has it can go on watching while the share stands, and how to end that. Where a session at lemonfiber cannot be ended, or whose it is cannot be told, the answer MUST say that in its place. The household listing MUST say of each such person whether they accepted, and MUST name that host. |
| **D6-R44** | Before somebody is taken out of the household, the reading before the yes, its rehearsal and the answer MUST say what becomes of their account where it is held (`ARCH-R1073`): that it is deleted there, that only their access ends and the account stays theirs, or that this cannot be told and the account may be deleted. Where it is or may be deleted, they MUST say that inviting the person again may not bring the same account back. Every answer that names taking somebody out as a way to go on MUST say the same. |
| **D6-R45** | Before an invitation, or a reset, that hands out a personal link makes or changes anything, lemonfiber MUST ask the service that serves its page whether that service reaches the media server (`ARCH-R1113`). On any answer but `answered` it MUST refuse, saying that nothing was made or reset, naming the media server, and naming the way on: to start that server, or `lemonfiber seed`. A rehearsal MUST say the same. Where the service speaks a lower minor, lemonfiber MUST ask the container engine whether the service and that media server share a network, MUST refuse in the same way where they do not, and MUST go on where the engine cannot say, and the answer MUST then say that this could not be checked. It MUST NOT tell that from the project it wrote itself. |

## Related

- [D4 Household request flow](d4-request-flow.md) — what the account is for
- [D7 Approval & quotas](d7-approval-quotas.md) · [D8 Parental controls](d8-parental-controls.md)
- [D1 Service auto-wiring](d1-seed.md) — the identity connection
- [G6 Client apps](../g-ux/g6-client-apps.md) — getting them watching
- [C6 Web security](../c-trust/c6-web-security.md) — the binding tier they reach
