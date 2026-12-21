# Decision log: September 2026

**Status:** Accepted

Every decision the maintainer made in September 2026, in the order it was made, and where it
now lives in this specification. How a decision is recorded is in the
[decision log](decision-log.md).

---

## 2026-09-29

| Decision | Where it lives |
|---|---|
| What the phone keeps: a separate 32-byte data key in the platform keychain at its narrowest accessibility; AES-256-GCM through Laravel's `Encrypter` with that key, never the app-wide key; the payload sealed and the bookkeeping (kind, read time, shape version, a keyed hash of the stack) queryable | [ADR-0035](../00-overview/decisions/0035-what-the-phone-keeps-and-how.md), [N27](../10-functional/features/n-companion/n27-what-the-phone-keeps.md) |
| Readings kept per stack (health, what runs, updates, household), read only until a fresh reading arrives; repair offers never kept; preferences kept (lock period, notification kinds, where you were, stack order) | [N27](../10-functional/features/n-companion/n27-what-the-phone-keeps.md) |
| Markers for what is new on updates, household requests and findings, filterable per stack and in a What's new list by kind and stack | [N27](../10-functional/features/n-companion/n27-what-the-phone-keeps.md) |
| Kept readings live for 1–365 days or until the stack is forgotten, per phone, default 30; readings in an old shape are discarded and preferences migrated | [N27](../10-functional/features/n-companion/n27-what-the-phone-keeps.md) |
| Without secure storage nothing is kept between launches, and the settings screen says why; a lost key wipes the unreadable store and leaves pairings in place | [N27](../10-functional/features/n-companion/n27-what-the-phone-keeps.md) |
| Storage lives inside the module that owns it (`src/Internal/Store` and its own migrations), behind a port that module declares; no module exists only to keep data | [ADR-0035](../00-overview/decisions/0035-what-the-phone-keeps-and-how.md) |
| Finding your way (N28): the bottom bar is hidden on screens that are not tabs; Doing and Logs count as Services; Allowance is an operator screen with the full menu; the switcher is a bottom sheet; sign-in shows the switcher only; What's new and the settings rows are placeholders until N27 fills them; menu items push their screen; the drawer comes from each stack screen through the shared trait | [N28](../10-functional/features/n-companion/n28-finding-your-way.md) |
| Short state words and menu labels in English and Dutch, as approved in the N28 work | [N28](../10-functional/features/n-companion/n28-finding-your-way.md) |
| Navigation and controls carry one- or two-word labels with an icon, and sentences only where something is explained | Not yet a requirement: the plain-language pass over the app's wording needs a voice rule |

## 2026-09-30

| Decision | Where it lives |
|---|---|
| Every refusal carries a structured, machine-readable reason, and the status stays `403` | [ARCH-R138, ARCH-R139](../20-architecture/contracts/web-api.md), [N1-R75](../10-functional/features/n-companion/n1-companion-app.md), [N3-R17](../10-functional/features/n-companion/n3-household-companion.md) |
| N28: the Dutch group headings are Huishouden · Toegang · Machine · Instellingen · Hulp; a placeholder screen says "This isn't in this version of the app yet." / "Dit zit nog niet in deze versie van de app."; the ☰ screen-reader label is "Menu" | [N28](../10-functional/features/n-companion/n28-finding-your-way.md) |

## Related

- [Decision log](decision-log.md)
- [Change lifecycle](change-lifecycle.md)
- [Architecture decision records](../00-overview/decisions/README.md)
