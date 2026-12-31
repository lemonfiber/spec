# ADR-0069: A secret a service waits for may be entered over the web API

**Status:** Accepted
**Date:** 2026-12-19
**Decided:** 2026-12-19, by the maintainer, Wessel Verheij: a secret a service waits for may be sent over the web API under the operator's token or session only, with the same `Origin`, `Host` and forgery guards as setup's answers; printing and replacing a credential stay at the terminal.
**Amended:** 2026-12-31 by [ADR-0075](0075-the-operators-own-administrator-may-be-given-over-the-web-api.md), which lets the operator's own administrator of a service be given over the web API where a value is held.
**Amends:** [ADR-0031](0031-a-plugin-and-a-choice-are-web-writes-a-credential-is-not.md), whose rule that a credential is not a web write keeps every credential but a secret nobody has entered yet, as [ADR-0037](0037-an-integration-key-is-minted-where-the-operator-proves-themself.md) keeps it for an integration key.

## Context

A service's environment may name a secret only the operator holds, such as the private key a
WireGuard guard dials its peer with. Until somebody gives it, the service is held back and
status names what it waits for (`ARCH-R351`). Setup's VPN step asks the guard filling
`network.egress-guard` at setup for its secrets, over the terminal and over setup's own web
endpoints alike. A plugin installed after setup has no such step: neither settings write takes
a secret (`ARCH-R256`), and `lemonfiber credentials` accepts no value. A guard put in the
bundle's place after setup therefore waits for its key for good.

ADR-0031 keeps printing and replacing a credential off the web API for two reasons: a value
printed over HTTP passes through caches, proxies and their logs, and a replacement is a write a
forged request could make against a credential the stack is working with.

## Decision

**A secret a service waits for is entered at the terminal and over the web API.**
`lemonfiber settings secret <secret>` reads the value from standard input alone, and the
action `settings-secret` takes it in the request's body alone (`ARCH-R942`).

1. **Only what is missing is taken.** The act takes a secret an installed service's environment
   names, that only the operator holds, that holds no value and that a service waits for now. A
   name nothing declares, a secret lemonfiber mints, one a recipe keeps, a credential granted
   from another service, and one already held are refused. No working credential can be
   swapped out by it, so the forged replacement ADR-0031 guards against is not one it can make.
2. **The operator alone, behind setup's guards.** The action admits the per-run token or an
   operator session, and passes the `Origin`, `Host` and forgery checks setup's answers pass,
   which already carry the secrets setup's VPN step asks for. A member, a key scoped to one, and
   a `read` or an `act` key are refused.
3. **The value goes one way.** It travels in a request body, never a path or a query. No
   answer, refusal, log line or journal entry carries it; the journal keeps the fingerprints of
   what it replaces and of itself, as setup's secrets are journalled.

**Printing and replacing a credential stay at the terminal**, as ADR-0031 decided.

## Consequences

### Positive

- A plugin installed after setup that needs a secret only the operator holds can be given it,
  from the terminal, the web console (`G11-R48`) or the app (`N25-R41`).
- The arm proving a WireGuard guard standing in for the bundle's gives it its key the way an
  operator would.

### Negative

- A secret's value crosses HTTP outside setup. The admission, the guards and the one-way rule
  above bound what that exposes.

### Neutral

- This act enters a secret that holds no value; replacing one that holds a value is not part
  of it.

## Revisit if

- A surface needs to replace a held secret over the web API.
- A secret the operator holds turns out to be needed by a service that is not waiting for it.
