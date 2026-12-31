# ADR-0072: The personal link opens an invited account, and its name alone opens nothing

**Status:** Accepted
**Date:** 2026-12-28
**Amended** 2026-12-29 by [D6-R43](../../10-functional/features/d-content/d6-household-identity.md), by the maintainer: where a host outside the stack holds the accounts, as with Plex, an invitation is a share with the account the person has there, with no personal link and no one-time code.
**Decided:** 2026-12-28, by the maintainer, Wessel Verheij: an invitation is accepted at a personal link, with a one-time code beside it only where the operator asks for one; a television signed in with the code stays signed in, and the link stays good until its window closes; the page may be served unencrypted at home and says so; a reset signs everybody out of the request service only where the operator says a device is lost.
**Amends:** [ADR-0029](0029-a-household-service-declines-an-invitation-with-one-key.md): what an invitation is (Context), the page (§1), how a claim is told (§2), what a lapse does (§2a), and what the service may do (§2b).

## Context

An invited account had no password. Signing in with its name and nothing else succeeded,
and the first to set a password had the account. Measured on Jellyfin 10.11.11 on
2026-12-28, on a whole stack: anybody on the home network who knows or guesses the name
signs in at the media server's household address and at the request service, sees every
library, and can set the first password, after which the invited person's own link is
refused. An account that was reset stood open the same way.

What the media servers do with a first password was measured on throwaway containers of
Jellyfin 12.4 and Emby 4.11.0.28:

| Question | Jellyfin | Emby |
|---|---|---|
| An account made with a password in one call | Yes | The password is ignored; it takes a second call |
| Forcing a new password at the first sign-in | Nothing in its API does | Nothing in its API does |
| Two people changing the password at once | Both are answered `204`, one password works | The same |
| A person's change that names a wrong current password | `403` | `204` |
| The account's other sessions after a change of password | Refused | Refused |
| Its sessions after `ResetPassword` | Go on | Go on |
| Whether an account has a password at all | Not said: its answer is `true` for every account | Said |
| Refusing the password while a session goes on | The sign-in provider set to the server's own `InvalidAuthProvider` | The lockout date set in the future |

## Decision

**An invited or reset account holds a random password nobody is told. The invitation
carries a personal link, a web address of its own at a page the decline service serves,
where the person chooses their password or declines.**

1. **The interim password.** The core draws 32 random bytes, or the one-time code where
   the operator asked for one, gives them to the media server as the account's password
   and keeps them nowhere it could read them back. The decline service is handed them
   encrypted under a key derived from the invitation's secret, with the secret's
   SHA-256. Neither opens the account without the link.
2. **The claim is the person's own act.** The service decrypts the interim password with
   the secret the page's address carries, signs in as the person and sets the password
   they chose. The administrator's key sets no password. A claimed account therefore
   always carries the media server's own mark that somebody signed in to it.
3. **One service decides every claim, one at a time.** Neither media server refuses the
   second of two changes. The app's claim, which the core takes at `POST /api/session`,
   is handed to the same service.
4. **Whether an account was claimed is recorded, not read from the password.** The
   service records each claim, begun and finished, and the core keeps a copy. *Has no
   password* means one thing from now on: anybody gets in.
5. **The one-time code is the interim password in a form a person can type**, so it
   works at the media server's own sign-in, a television included. The service ends it
   within 15 seconds of its first use, where the media server answers each request within
   half a second and one look at every account takes no more than five, and otherwise with
   the first look the server answers whole. It leaves that session signed in.
6. **A reset ends every session at once.** It sets a new interim password in place of
   taking the password off. On Jellyfin `InvalidAuthProvider` answers a change of
   password `204` and changes nothing, so an account under it is switched off and moved
   to the server's own password provider in one write, and switched on once the server
   took the password.
7. **What the service does with its key grows by a few fields.** It makes no call that
   ADR-0029 §2b does not name. The policy it writes back may differ in `IsDisabled`, and
   also in the sign-in provider, the number of wrong passwords allowed and the number
   counted on Jellyfin, or the lockout date on Emby. Signing in, setting the password
   and signing out are done with the person's own interim password.

## Alternatives considered

| Option | Why it lost |
|---|---|
| **Leave the account without a password, say so and shorten the window** | It narrows the hole and does not close it. |
| **The service sets the password with its key** | It needs no interim password, and is an administrator setting a member's password, which `D6-R25` forbids. It also leaves no mark on the account that somebody came, on which a removal rests. |
| **The code works on the page only** | It would be no use on a television before a phone was used, which is what it is for. |
| **Serve the page with a certificate of the stack's own** | The browser warns that the site is not safe, and the person learns to click past it (`C6-R7`). The password it protects crosses the same network readable at the next sign-in at the media server. |
| **Encrypt the password in the page with script** | It stops a listener and not somebody who can change the page, and the next sign-in shows the password all the same. |
| **An administrator's reset through the personal link** | The page would let whoever holds the link become an administrator, and the service that serves it touches no administrator's account except to lift a lock. |

## Consequences

### Positive

- Knowing somebody's name opens nothing.
- Every invitation has a link, whether or not the web surface was ever served encrypted.
- A reset signs a lost device out of the media server and lemonfiber.

### Negative

- The decline service receives a chosen password for the length of one request. Somebody
  who takes the service over can read the passwords chosen while they hold it, beside
  what its key already gives them (ADR-0029 §6).
- On the home network without a certificate, the link and the chosen password can be
  read by somebody listening, as every sign-in at the media server's own address can.
- The link's secret is part of its address, so it stays in the history of the browser
  that opened it. It opens nothing once a password is chosen or its window has closed.
- Whoever holds the link first can use it. The person then reads that it was used, and
  the operator sees when.
- On Emby an account stands open between the call that makes it and the one that gives
  it its password. Somebody signed in in between is signed out by the second.
- An administrator's new password is shown to the operator, who passes it on. On
  Jellyfin the account is no administrator while it is reset; a reset cut off half-way
  leaves it so until the same command runs again, which gives the right back.

### Neutral

- A television that was signed in with the code is signed out when the person chooses
  their password.

## Revisit if

- A supported media server can force a new password at the first sign-in, or takes a
  password change only from the one who came first.
- Remote access (`I1`) makes the page reachable from outside the household network.
