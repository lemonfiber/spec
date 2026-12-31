# Contract: getting in to the web API

**Status:** Accepted

Part of the [web API contract](web-api.md): how a caller is admitted, by the per-run
token, a session or an integration key, and the limit wrong answers meet. The
requirements it describes are listed with the rest of the contract's, under
[Requirements](web-api.md#requirements), apart from the one under
[Requirements](#requirements) below.

## Getting in

```
POST /api/session
```

The per-run token answers one question — *is this the machine's own operator* — and it
answers it by having been printed on the terminal that started the process. That is the
population loopback already answers for, so while the surface is loopback-bound it is the
whole of what admission needs to be. It is no use at all to somebody holding a phone, and
being reachable from a phone is the entire case for binding beyond loopback
([C6](../../10-functional/features/c-trust/c6-web-security.md)).

So there is a second way in, and exactly one: the operator's own password, exchanged
**once** for a session. The password is not sent again — verifying it is deliberately
expensive, and a credential re-sent on every request is a credential with more chances to
leak.

The request body is `{ "password": … }`. The reply is the envelope, `kind: "admission"`,
carrying the session's own secret and the moment it stops being one, and for a member's
session the member's id as `member` and their display name as the media server holds it as
`name`, read when the session opens; a sign-in whose name cannot be read is refused as one the
media server could not confirm (`D6-R19`). That secret travels in
`X-Lemonfiber-Token`, exactly as the per-run token does, so the surface has **one credential
header** to read and a client has one thing to hold rather than two.

| Refused because | Status |
|---|---|
| The password was wrong, or none is configured | `401` |
| Too many wrong answers lately | `429`, saying how long is left |
| The password was right and this machine would not supply the bytes a session's secret is drawn from | `500`, under a code of its own, and no session begun |

**An invitation is claimed at the same door.** The body
`{ "name": …, "password": …, "claim": … }` is a claim
([D6-R25](../../10-functional/features/d-content/d6-household-identity.md)): `claim` is
the secret the invitation's join link carries, and `password` is the one the person
chose. The core hands both to the service that serves the invitation's page, which sets
the password as the person, one claim at a time, and then opens their session. The reply
is the same `admission` envelope. A claim is counted against the same attempts as a
sign-in. An invitation that is not open, whether its secret is unknown, lapsed or
declined, is refused `401` under one code, so a guess learns nothing about which; one
that was used already has a code of its own, which only its own secret earns, so the
person learns that somebody was first; a password shorter than the minimum is refused
under a code of its own naming it. The token travels in the body, never in a URL the
core receives (`ARCH-R219`).

The `invitation` envelope carries `join`, the link the companion opens, and where it carries
none for a reason other than a rehearsal, `unjoinable`, saying why in words every surface can
show (`ARCH-R218`). No envelope carries a drawn code: a surface draws a QR code from the
address or link it was given, exactly as given (`ARCH-R220`,
[G1-R15](../../10-functional/features/g-ux/g1-interface-tiers.md)).

`401` is the doors' alone. A wrong password is answered where it was offered, so a client
reading `401` knows that the password it just sent is the thing to change. Every other
refusal, including a session this run no longer admits, answers `403`, and what tells a
client that signing in again would help is the refusal's code, not its status.

### A member signs in by a code

```
POST /api/session/code
```

A household whose accounts an outside service holds, as plex.tv holds a Plex household's,
signs a member in by a code that service shows them, never by a password (`ARCH-R377`).
This path is that sign-in's. Like `/api/session` it answers a request carrying no token,
and the request must still say it came from where this server is listening.

`{}` asks for a code. The core draws a device id of its own, asks the identity source's
`sign_in_by_code` for it, and answers `kind: "sign-in-code"` carrying `code`; `approve_at`,
where the member approves it, which a surface shows as a link and draws as a QR code
(`ARCH-R220`); `lapses_at`; and `waiting`, a handle of 128 random bits the core drew. The
id the source answered never leaves the core. It is kept against the handle, the device and
the session the request carried, where it carried one; it is logged nowhere, and let go
after the exchange that answers a member or once the code lapses.

`{ "waiting": … }` finishes. While the code waits, the answer is the same kind carrying
`waiting` and `lapses_at` and no code. Once the member has approved it and the source
answers a member of the household, the answer is the `admission` envelope `POST /api/session`
answers a member, and the handle is spent. A handle that is unknown, lapsed or spent, or
sent with a session other than the one that asked, is refused `401` under one code, so a
guess learns nothing about which. With `LEMONFIBER_SIGN_IN_CODES_BY_ADDRESS` on, a handle
sent from a network address other than the one that asked is refused the same way; it is
off where none is recorded, so a phone that moves from Wi-Fi to mobile data while the member
approves keeps its sign-in. The handle travels in the body, never in a URL the core
receives. A household that holds its own accounts is refused an ask under a code of its own,
saying its members sign in with a password.

Asking is limited per source a caller cannot choose: the session the request carries, and
the address it came from otherwise, an IPv6 address counted by the `/64` network it is on. A source may have `LEMONFIBER_SIGN_IN_CODES_WAITING`
codes waiting at once, and ask for `LEMONFIBER_SIGN_IN_CODES_PER_PERIOD` in each
`LEMONFIBER_SIGN_IN_CODES_PERIOD`. Past either it is answered `429`, saying how long is
left in `Retry-After` as [wrong answers](#wrong-answers-are-counted) are, while every other
source is still issued codes. Finishing is not counted (`ARCH-R441`).

### An integration key

A program that runs beside the stack for months, such as Home Assistant, holds neither the
per-run token nor a session. It holds a key the operator minted for it under a name and
with one scope, `read`, `act` or `member:<account>`
([C10](../../10-functional/features/c-trust/c10-integration-keys.md),
[ADR-0037](../../00-overview/decisions/0037-an-integration-key-is-minted-where-the-operator-proves-themself.md)).

A key travels in `X-Lemonfiber-Token`, so the surface still reads one credential header. It
survives a restart, is refused exactly as a wrong token is once revoked, and is accepted
from another machine only over the TLS its pin verifies. The actions an `act` key may call
are published in the contract, and every other action is refused to a key, naming its
scope.

Minting and revoking are the one credential write the web API takes. Only an operator
session may make them, minting asks for the password in the same request, and the secret
appears once, in the mint reply, beside the stack's address and certificate pin.

```
GET    /api/keys
POST   /api/keys
DELETE /api/keys/{name}
```

`POST /api/keys` takes `{ "name": …, "scope": …, "purpose": …, "password": … }`. The reply
is the envelope under its own kind, carrying the secret, the pin, and the address where the
stack has been served encrypted on the network. It is sent with `Cache-Control: no-store`,
as every reply here is. `GET /api/keys` lists the keys without their secrets, and
`DELETE /api/keys/{name}` revokes one. A key is refused at all three, whatever its scope.

**A key may be minted as a claim instead**, for a program on a device with a camera.
`POST /api/keys` with `"claim": true` mints the key without handing over its secret: the
reply carries `link`, a key link with the stack's `address`, its certificate `fingerprint`,
the `stack`, when the claim `expires` and the `claim` itself, and the listing shows the key
as waiting to be collected ([C10-R18](../../10-functional/features/c-trust/c10-integration-keys.md)).
The program collects it once, within ten minutes, at

```
POST /api/keys/claim
```

with `{ "claim": … }`, over the TLS the fingerprint verifies. The reply is the key envelope
carrying the secret, its name, its scope and the pin, sent with `Cache-Control: no-store`.
The claim travels in the body, never in a URL the core receives. A claim that is unknown,
spent or lapsed is refused `401` under one code, so a guess learns nothing about which, and
it counts against [the limit wrong passwords meet](#wrong-answers-are-counted). Collecting a
key alerts the operator with the key, its purpose and where it was collected from; a key
nobody collects is revoked when its claim lapses. A surface draws the link as a QR code
(`ARCH-R220`) and shows it only until its screen is left, so a photograph of it is worth one
collection inside ten minutes, which the operator is told about.

**A phone may prove the operator with a device key instead of the password**
([ADR-0044](../../00-overview/decisions/0044-a-phone-proves-the-operator-with-a-device-key.md),
`ARCH-R258` to `ARCH-R261`). An operator session registers the public half of a P-256 key
pair the phone holds in its hardware, and lists and revokes the ones registered:

```
GET    /api/device-keys
POST   /api/device-keys
DELETE /api/device-keys/{name}
POST   /api/device-keys/{name}/challenge
```

`POST /api/device-keys` takes `{ "name": …, "public_key": …, "attestation": …, "password": … }`:
the public half as its SubjectPublicKeyInfo in base64url, and the platform's attestation of
where the key lives, an object tagged by `platform`:

| `platform` | Beside it | What it carries |
|---|---|---|
| `android` | `chain` | The key attestation chain, each certificate's DER in base64url, the key's own certificate first |
| `ios` | `object` | The App Attest attestation object's CBOR in base64url |

On iOS the phone attests with the SHA-256 of exactly the bytes `public_key` decodes to as
the client data hash, hashed once, so the attestation covers that public half and no other. The core verifies the attestation
against the platform roots in its build, sending nothing out to do it, and only for an app
it trusts: the official NightWorksIO companion, or a build named in the setting
`LEMONFIBER_DEVICE_KEY_APPS` (`ARCH-R262`). It answers the `device-key` envelope:
the name, the fingerprint of the public half, its `backing`, `strongbox`, `enclave` or
`tee`, and when it was registered. On iOS `enclave` means the genuine app placed the key in
the Secure Enclave: App Attest vouches for the app, not for the key. A missing attestation,
one that does not verify, one placing the key in software and one from an app the core does
not trust are each refused under a code of their own. `GET /api/device-keys`
answers `device-keys`, each with its backing and last use, and `DELETE /api/device-keys/{name}` revokes
one. `POST /api/device-keys/{name}/challenge` answers `device-challenge`: a fresh `challenge`
and when it `expires`, one minute on, good for one mint from that session with that device
key.

A mint then carries `{ "device": …, "challenge": …, "signature": … }` in place of
`password`. The signature is ECDSA over SHA-256 of the UTF-8 lines
`lemonfiber-mint/1`, the challenge, the name, the scope, the purpose and `claim` or `key`,
each ended by a line feed, in base64url, so a challenge signed for one mint proves no other.
A device key not registered, a challenge that does not stand and a signature that does not
verify are each refused under a code of their own; the last counts against
[the limit wrong passwords meet](#wrong-answers-are-counted). A key minted this way is listed
with `proved_by`, the device key that proved it (`ARCH-R293`), and revoking that device key
leaves the key standing. None of these routes is open to
a member session or a key, and a signature admits nothing but the mint it was made for.

A household member reaches the same three routes for keys of their own. Their mint names
`member:` and themselves as the scope and gives their own password, which the media server
checks as it checks their sign-in, counted against the same limits; it is refused with a
code of its own while the operator has not turned `LEMONFIBER_MEMBER_KEYS` on. Their listing
holds only the keys scoped to them, they revoke only those, and a key that is not theirs is
answered as one that does not exist. Turning the setting off stops members minting, not
revoking.

A key's secret begins with `lfk_`, so the guard can tell a value shaped like a key from a
token or a session without looking it up. That is what it counts: a value shaped like a key
that matches no key counts against [the limit wrong passwords meet](#wrong-answers-are-counted).
A revoked or orphaned key is refused as a wrong token is and not counted. While the limit
holds, a request carrying a value shaped like a key is answered `429` before the value is
checked.

A key presented from another machine over plain HTTP, or over a connection whose origin
cannot be placed, is refused before it is checked, with a code of its own: the remedy is to
connect over the TLS the pin verifies, not to send a different key.

The actions a key may call are published in the artefact as `key_callable`. Each entry
names the action, says whether it disturbs the running system, says whether it takes
`dry_run`, so a client can rehearse it first and offer the real call after, and says whether
calling it again with the same arguments leaves the stack as one call did, so a client can
tell a person whether repeating it is safe (`ARCH-R160`). That is read by where the stack ends
up, not by whether the work is done again: a second restart takes the services down a second
time and leaves them running, as the first did, so a restart is idempotent; an update moves to
whatever is newest by the time it is called, so it is not. Whether it takes
`dry_run` is read from the core's own account of each command rather than written beside the
list. The list starts as:

```
POST /api/actions/restart          POST /api/actions/diagnose
POST /api/actions/update           POST /api/actions/downloads-pause
POST /api/actions/downloads-resume
```

**A rehearsal of one of these answers an offer, and the real call may carry it back.** The
rehearsal of each action that takes `dry_run` answers, beside what it would do, an offer built
from what it read, as the plugin writes' rehearsals do. A call carrying that offer builds it
again from what is there now and is refused where the two differ, naming what moved, with a
problem code the artefact lists among its refusals: a restart rehearsed against one set of
services is not carried out against another, and an update rehearsed against one release is not
carried out against the next. A call carrying no offer acts as it does without one, because
these are calls a program makes on a schedule as well as after asking somebody, and none of them
installs anything a rehearsal would have to be read for. `key_callable` says, entry by entry,
whether an action answers an offer, so a client knows which of its calls can carry one
(`ARCH-R164`).

An `act` key asking for any other action is refused, naming its scope, and a `read` key is
refused every action.

### The session

A session **expires**, on an absolute clock rather than on use: a window left open all week
is not evidence that whoever opened it is still there. It is also void the moment the
password changes — which is what makes changing the password a way to end a session
somebody else is holding, rather than only a way to stop the next one.

Neither is a rule a client may keep its own version of. The server refuses an expired or
voided session exactly as it refuses a wrong one, with the same status, sentence and code.
A client that cached the verdict would be a second opinion about who is admitted. Sessions
live only as long as the process that opened them, so a session from an earlier run is
refused the same way too. A client holding one learns only that what it carries is no
longer admitted, and the remedy is to sign in again. Naming which secret failed would tell
somebody guessing which one to keep guessing at.

### A browser's worker holds a wake secret as a cookie

A page holds its session in memory, and only for as long as its tab is open. A browser's
service worker can read neither, and it is what is woken when the stack wakes the browser
([G11-R40](../../10-functional/features/g-ux/g11-operator-web-console.md),
[G10-R23](../../10-functional/features/g-ux/g10-household-web.md)). So the core hands a
browser a second secret as a cookie the page's script cannot read: a **wake secret**, drawn
afresh at each sign-in, bound to that session, and good for the two things a woken worker
does and nothing else (`ARCH-R901`).

It is not the session's own secret, because a cookie is a host's, not an origin's. A
browser sends a host-only cookie to every port on the host it was set by, and the host a
surface is reached at is a host the stack serves much else on: without the friendly
hostnames, each service answers on a port of the same machine
([F2](../../10-functional/features/f-extensibility/f2-service-catalogue.md)), so the
browser would hand the cookie to the media server, the curators, the downloaders and every
plugin's interface it is pointed at. `HttpOnly` keeps it from those pages' scripts, not
from those servers, and a server holding a cookie's value can replay it with whatever
`Origin` it likes. So what the cookie carries may only confirm a wake that session's
browser was sent and read what that wake said, which the alert's other deliveries carry
too (`ARCH-R901`, `ARCH-R904`).

The cookie is `__Host-lemonfiber-wake`. The prefix holds it to `Secure`, `Path=/` and no
`Domain`, so a sibling host cannot plant or overwrite it; it is also `HttpOnly` and
`SameSite=Strict`, and its `Max-Age` runs to the moment its session stops being one. Every
successful sign-in sets it: `POST /api/session`, and `POST /api/session/code` once it
answers `admission`. Over plain HTTP it is set only where the connection arrived on a
loopback address. Chromium and Firefox keep a `Secure` cookie set over plain HTTP on
`localhost` and on `127.0.0.1`; WebKit keeps neither, so a Safari reaching the surface over
plain HTTP holds no wake secret, and its worker shows the household's fixed sentence and
confirms nothing, as `G11-R40` says of a worker no session reads for (`ARCH-R902`).

The wake secret admits `POST /api/actions/push-woken` (`ARCH-R505`) and
`GET /api/wakes/{id}` (`ARCH-R506`) as the session it is bound to, and every other route
reads no cookie at all. Where a request carries `X-Lemonfiber-Token`, that header is the
credential it presented and the cookie is not read, whether the header is admitted or
refused (`ARCH-R903`). The cookie admits a request only where its `Origin`, where it carries
one, is the surface's own, and its `Sec-Fetch-Site`, where it carries one, is `same-origin`
(`ARCH-R904`). No `GET` or `HEAD` changes anything, for any credential (`ARCH-R905`), and
that includes a member's grant to play: `POST /api/actions/spoke` is the one request that renews
it, taken from a member session or a key naming a member and refused to the operator and to a
key naming nobody, and it answers `renewed` with the day the grant holds until (`ARCH-R909`).
Confirming a wake by the cookie also takes `X-Lemonfiber-Session: cookie`, a header a page
on another origin cannot add without the surface's leave, which it never gives; without it
the request is refused under a code of its own, and nothing is confirmed (`ARCH-R906`).

```
DELETE /api/session
```

It ends the session the request presents and answers with the cookie cleared, under
`kind: "signed-out"` carrying `ended`, whether a session this run held was ended; a
request presenting none is answered the same way with `ended` false, so signing out
twice is not an error. A wake secret whose session has expired, been voided by a change of password, or
that this run never drew is refused as an unknown session is, and the answer clears the
cookie, so a browser stops sending a secret nothing admits (`ARCH-R907`). Two runs reached
at the same loopback name share one cookie, and the newest sign-in's replaces the other's.

What that leaves is stated rather than hoped away. A service on the surface's host that
reads the cookie from a request the browser sent it can replay the wake secret: it can
confirm a wake falsely, which marks that sign-in's browser endpoint proven
(`ARCH-R402`, `ARCH-R505`) though the browser never showed it, and it can read what each wake
sent to that sign-in's endpoints said in the last 24 hours. It can do nothing else, and it
cannot find a wake it was not told of: every wake id is drawn from at least 128 random
bits (`ARCH-R908`), so a wake secret enumerates nothing.

### Wrong answers are counted

Failed answers are rate-limited, and the limit is on the surface rather than on the caller's
address: there is one password, and choosing a new source address per attempt is the
ordinary shape of the attack. The refusal says how long is left, in whole seconds, in
`Retry-After` and in its problem's `retry_after` alike (`ARCH-R138`), so a client waits
rather than retrying into the limit and extending it.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1036** | The actions `invite` and `reissue` MUST take `with_code`, whether a one-time code is wanted, false where it is not given; `reissue` MUST take `lost`, whether a device is lost, false where it is not given, and MUST be read and agreed to in every form (`ARCH-R1116`), its reading saying who is signed out where. `GET /api/household` MUST carry for each member `way_in`: `password`, `code`, `open` or `not-known`, or `invited` where nobody got in yet; `chosen`, when and by which way the password was chosen, `code_used`, `invited_at` and `link_until`, and `tried_at`, when the doctor last tried the account where what is said rests on that try, each absent where it does not apply or is not recorded; `locked`, with when, until when and how it stands (`ARCH-R1037`), where the account is locked or was left off because it could not be told; and the sentence the stack says about each (`D6-R35`, `D6-R39`), which MUST hold no moment: a surface shows each moment from its field. A member MUST NOT be answered any of this. For a member whose account a host outside the stack holds (`D6-R43`), `way_in` and what goes with it MUST be absent but for `invited_at`, and the member MUST carry `own_account`, the name of that host, and `accepted`, whether they accepted; an invitation there MUST carry `own_account` as well. |
| **ARCH-R1116** | Over the web API `reissue` without an `offer` MUST answer what the reset comes to, with the `offer` that agrees to it, and MUST change nothing, in every form: an ordinary one, one with a one-time code and one for a lost device. Only that `offer` sent back MUST carry it out, and a bare `confirm` MUST be refused. The `offer` MUST cover the account, what was asked, where the person would be signed out and which act it agrees to, and MUST count for no other. One that no longer fits MUST reset nobody and MUST be refused, naming what moved and saying to read again: the refusal MUST NOT carry the reading, and a client MUST ask for it anew. Where a device is lost and no new way in can be made, the kind MUST be `device-shut-out` instead of `invitation`, with `name`, `why` no new way in can be made, `does`, `said`, `rehearsed` and, on the reading alone, `offer`. `does` MUST be `switch-off`, where the person's account is switched off, or `end-here`, where the media server does not answer or a host outside the stack holds the account. For `end-here` lemonfiber MUST end what it holds open for that person itself and ask the request service to sign everybody out, and `said` MUST name that everybody signs in there again, that the lost device may still get in at the media server, and how that is ended. Once done, the same kind MUST be answered with `rehearsed` false. Where the media server does not confirm a switching off that was agreed to, the answer MUST be a refusal that also says what was done on lemonfiber's own side. Where nobody has that name, where a media server that answers does not know that person, where the stack runs no media server, and for an administrator of the media server (`D6-R10`), it MUST be refused without an `offer`. The command line MUST ask its own question and MUST take no `offer`. |
| **ARCH-R1071** | The actions `household-agree` and `household-keep-out` MUST take `offer`, and `household-keep-out` a `name` as well (`E3-R32`). Without `offer`, or with `dry_run`, each MUST answer what it would do and its offer, and change nothing; `household-agree` then MUST answer `names`, each with `name`, `administers` and `may_keep_out`, and `kept_out`, each account kept out, with `name`, `how`, `again` as the command that gives a new way in where one does, and `why` where it could not be told whether it has a password. With it, each MUST act only where that offer is the one standing now: one over other names, those of `kept_out` among them, MUST be refused as `RESTORE-20` (`CHOICE_MOVED`, HTTP 400, as every offer that no longer holds is), where no restore waits for a yes, or the list holds no such name, the refusal is `RESTORE-18` (`NOT_NAMED`, HTTP 404), and keeping out an account `E3-R32` does not let go is refused as `RESTORE-19` (`CHOICE_REFUSED`, HTTP 409), with why. Each MUST answer the kind `household-choice`, whose `choice` is `agree` or `keep-out`, to an operator session alone, and MUST refuse a member session and every key. The answer of a restore and of a start MUST carry the names as `household_back`, who is kept out as `kept_out` and why the media server stays stopped as `household_shut`, and the household's reading MUST carry them as `after_restore.back` and `after_restore.kept_out`, until the yes. |
