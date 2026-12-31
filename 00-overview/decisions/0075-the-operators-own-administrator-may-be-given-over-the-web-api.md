# ADR-0075: The operator's own administrator of a service may be given over the web API

**Status:** Accepted
**Date:** 2026-12-31
**Decided:** 2026-12-31, by the maintainer, Wessel Verheij: the account of an administrator the operator made on a service may be given over the web API as at the terminal, when its plugin is installed and when its password was changed at the service. Every other replacement, and all printing, of a credential stays at the terminal.
**Amends:** [ADR-0069](0069-a-secret-a-service-waits-for-may-be-entered-over-the-web-api.md), whose rule that only a secret holding no value is entered over the web API keeps every credential but this one.

## Context

lemonfiber claims a service that belongs to whoever comes to it first, and makes its administrator. Somebody who already has such a service has an administrator of their own in its data, so the claim finds it taken and the install is put back. The one way on was deleting that data. The operator decided that this account can be given instead (`F6-R22`).

ADR-0069 lets a secret be entered over the web API only where nothing is held, so that a forged request cannot swap out a credential the stack works with. Two cases fall outside it. At an install, lemonfiber mints the secret this account takes the place of. On an installed part whose password the operator changed at the service, a value is held, and it opens nothing any more.

## Decision

**The operator's own administrator of a service is given at the terminal and over the web API**: with `plugin-install`, in `inputs`, and with `settings-secret` (`ARCH-R1106`, `ARCH-R942`).

1. **Only what the service itself signs in is kept.** The value is tried against the service, as its administrator, before anything is kept. One it refuses changes nothing. A forged request can therefore put nothing in force but a password that already opens that service as its administrator.
2. **Only this kind of secret.** It is the administrator of a part claimed over `owner.claim@1`, of a plugin from the bundle or the catalogue. Any other credential that is held is replaced at the terminal, and every credential is printed there alone.
3. **The operator alone, behind setup's guards**, as ADR-0069 has it: the per-run token or an operator session, with the `Origin`, `Host` and forgery checks. A member, a key scoped to one, and a `read` or an `act` key are refused.
4. **It is warned about, not refused, where the connection is not encrypted.** The console says, before it is sent, that the password can be read on the way, and names the terminal as the other way. It says nothing where the page is opened on the machine itself. The app reaches a stack on another machine only encrypted (`ARCH-R99`). ADR-0069 sets no condition on encryption either.
5. **The value goes one way.** It travels in a request's body. No answer, refusal, log line or journal entry carries it, and what is kept to answer a request that is sent again holds no part of it that could be guessed back.
6. **Guessing is bounded.** At an install each try costs a whole install. On an installed part, where none stands in between, the act refuses to try more after five refusals within fifteen minutes, at the terminal and over the web API together. That bounds what falls on a service that keeps no count of its own.

## Alternatives considered

| Option | Why it lost |
|--------|-------------|
| **Terminal only** | Whoever installs from the console or the app is told to go to a terminal in the middle of it, for a password they have at hand. |
| **Any held credential over the web API** | A key or a password of the stack's own would be swapped by whoever forged a request. For most of them nothing says beforehand whether the new value works. |

## Consequences

### Positive

- Nobody has to delete a library's accounts and history to have lemonfiber run it.
- Installing with an existing account is the same on every surface (`G1-R1`).

### Negative

- A password the operator chose, perhaps used elsewhere too, crosses HTTP. On a stack reached without HTTPS it can be read on the way by whoever is on that network.
- The plugin is handed that password, as it has to be. Which one it is, and from where, is said before it is sent.

### Neutral

- Which credentials are printed, and where, does not change.

## Revisit if

- A plugin from another source has to take an account over.
- A service lets a session or a key take the place of its administrator's password.
