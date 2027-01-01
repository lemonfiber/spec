---
id: G5
title: The front door
kind: feature
area: G
audience: both
status: accepted
maturity: building
labels: [cli, ux]
relates: [C6, D4, D6, G6]
---

# G5 — The front door

**Status:** Accepted · **Audience:** Both · **Area:** G — Cross-cutting UX

---

## Purpose

Answer, with exactly one answer, the question *"what link do I send my partner?"*

The stack presents at least four plausible entry points: Homepage (a dashboard of
everything), Seerr (where you ask for things), Jellyfin (where you watch),
and lemonfiber's own web UI (where you administer). Without a decision, the
operator improvises — usually by sending several links with an explanation, which
is precisely the complexity this product exists to remove.

Nothing else in the catalogue picks one. This feature does.

## Behaviour

### Two doors, one per audience

| Audience | Front door | Why |
|----------|-----------|-----|
| **Household** | **Seerr** | Where you ask for things *and* the link onward to watching. Requires an account they already have. |
| **Operator** | **lemonfiber** (TUI or web UI) | Everything operational, one place |

Seerr rather than Jellyfin for the household is the non-obvious call.
Jellyfin is where they watch, but Seerr is where they *start* — it's the
place a request begins, it links to Jellyfin for playback, and it shows the status
of what they asked for. Sending someone to Jellyfin leaves them with no way to
ask for anything.

### Homepage is the operator's index, not a front door

Homepage links every service and shows live status — genuinely useful to the
operator, and meaningless to a household member, who should never see qBittorrent
exists.

It's an operator convenience, not an entry point, and is never given to the
household.

### The invitation carries the right link

[Invitations](../d-content/d6-household-identity.md) contain the household front door,
the personal link, where the person chooses a password or declines, and nothing else —
the addresses, a QR code, and what to do on arrival. The operator doesn't have to decide
what to send, because lemonfiber decides.

### The address is stable and shown

The household front door is a LAN address, and lemonfiber shows it prominently —
after setup, on the dashboard, and in invitations. Where mDNS makes a friendly
name available, that's preferred over a raw IP, since IPs change and a broken
bookmark is a support request.

### What a service is to the household is the contract in front of it

Seerr and Jellyfin are what the bundled stack ships, not what the door looks for. A
service is where asking begins because the adapter in front of it speaks
`request.intake`, and it is a library because the adapter in front of it speaks
`media.serve`. Its name and the API it answers in decide nothing, so a substitute
speaking the same contract is the door the same way. The guard in front of the media
server is met as the library it guards, under that library's name, because that is
where the household arrives through it.

Not every media server is somewhere to begin. One whose adapter declares only shelf
media (`music`, `books`, `comics`, `audiobooks` and `podcasts`) holds one kind of media
and is reached from the library, so it is a shelf. A media server declaring any other
media type is a library, and so is one declaring none. A part that takes the place of one
of the stack's services is reached on the port that service was published on.

### Configuration reflected honestly

If Seerr isn't running, there is no household front door, and lemonfiber says
so rather than pointing at something absent. In a library-only configuration
Jellyfin becomes the household door — there's nothing to request.

### The operator's door never leads to the household's

lemonfiber's UI links out to services for convenience; household surfaces never
link back to administration. A household member following links should never
arrive somewhere they can change the stack's behaviour.

### On the companion

*Two doors, one per audience* is a fact the app has to carry rather than
summarise. `N9-R10` requires the front door to show what each address faces and
why ([N9](../n-companion/n9-who-gets-in.md)) — an operator holding one screen
with two addresses on it needs to know which one belongs in an invitation, and
*the address* is not an answer when there are two.

The same requirement carries the mDNS distinction. A friendly name available
because mDNS offered one, and an address the operator chose, are not
interchangeable: one can change when the network does. `N9-R10` requires the app
to say whether what it is showing was chosen or derived, rather than presenting
both as equally settled.

*Configuration reflected honestly* is the case `N9-R11` exists for. A door that
does not exist because Seerr is not running, and a door the app could not read,
are different answers — and on a surface with nothing else to check against, the
second quietly becomes the first.

## States

| State | Meaning |
|-------|---------|
| `established` | Household front door running and reachable |
| `library-only` | Jellyfin is the household door; no request surface |
| `none` | No household-facing services; operator-only configuration |
| `unreachable` | Front door configured but not currently responding |
| `stranded` | Front door responding, and nothing on the host can say where another device would reach it |

A container that runs is not a household that gets in. The media server can answer on this machine while the guard in front of it cannot reach it, and
then every request at the address an invitation names fails while everything reads as running. So the household's way in is asked, not inferred.

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Seerr not in the active form | No household front door. Say so; don't point at Jellyfin as a substitute without explaining the difference. |
| Library-only configuration | Jellyfin is the door; invitations reflect that. |
| Host IP changes | Prefer an mDNS name where available; detect the change and update what's shown. |
| mDNS unavailable on the network | Fall back to the IP, and note that it may change. |
| Household member bookmarks Jellyfin directly | Fine. The front door is a starting point, not a gate. |
| Operator wants a different front door | Configurable, with the consequence stated. |
| Caddy overlay active | The front door becomes the friendly hostname; invitations use it. |
| Front door unreachable from a device | Distinguish "service down" from "device can't reach the network". The host can tell two of these apart and reports them as separate states — `unreachable` where the service is not answering, `stranded` where it is answering and the host has no address to be reached at. It cannot test a particular device, so a door reported `established` that a device still cannot open is that device's side of it, and saying which state the door is in is what lets anybody tell. |
| Household member finds an admin service | Loopback binding ([C6](../c-trust/c6-web-security.md)) means they can't. If they can, that's a policy violation and MUST be reported. |
| Multiple households or address ranges | Out of scope; a single LAN is assumed. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **G5-R1** | Exactly one household front door MUST be defined at any time. |
| **G5-R2** | A service fronted by an adapter speaking `request.intake` MUST be the household front door where one exists ([`G5-R15`](g5-front-door.md)). |
| **G5-R3** | Where no service is fronted by an adapter speaking `request.intake`, the library MUST be the household front door ([`G5-R15`](g5-front-door.md)). |
| **G5-R4** | Where no household-facing service is running, lemonfiber MUST state that there is no front door rather than substituting one silently. |
| **G5-R5** | Homepage MUST NOT be presented as a household front door. |
| **G5-R6** | *Superseded by [G5-R14](g5-front-door.md): an invitation carries the address that declines it beside the front door. The number is not reused.* |
| **G5-R7** | The front door address MUST be shown after setup, on the dashboard, and in invitations. |
| **G5-R8** | A friendly mDNS name MUST be preferred over a raw IP where available. |
| **G5-R9** | Where only an IP is available, lemonfiber MUST note that it may change. |
| **G5-R10** | Household-facing surfaces MUST NOT link to administrative surfaces. |
| **G5-R11** | A change of host address MUST be detected and reflected. |
| **G5-R12** | The front door MUST be configurable, with consequences stated. |
| **G5-R13** | "Service unreachable" MUST be distinguished from "network unreachable". |
| **G5-R14** | Invitations MUST contain the personal link ([`D6-R29`](../d-content/d6-household-identity.md)), the household address to sign in at afterwards, where the core mints one the join link the companion opens ([`D6-R22`](../d-content/d6-household-identity.md)), where the operator asked for one the one-time code (`D6-R31`), and nothing else. |
| **G5-R15** | What a service is to the household MUST be judged by the contract the adapter in front of it speaks, and never by its name or the API it answers in. A service whose adapter speaks `request.intake` is where asking begins. One whose adapter speaks `media.serve` is a shelf, never the front door, where every media type the adapter declares is shelf media (`music`, `books`, `comics`, `audiobooks`, `podcasts`), and is the library otherwise, including where it declares none. |
| **G5-R16** | Where a household service is reached only through the stack's proxy ([`ARCH-R498`](../../../20-architecture/contracts/plugin-manifest.md)), its address MUST be `https://<label>.<domain>` where a domain a network resolves is recorded, and otherwise `http://<host>:<port>` at the port the proxy publishes for it ([`ARCH-R520`](../../../20-architecture/contracts/plugin-manifest.md)), the host chosen as for any other address (`G5-R8`, `G5-R9`), and only while the proxy runs. The door, setup's answer, the dashboard's panels and Jellyfin's cross-origin allow-list ([`C6-R21`](../c-trust/c6-web-security.md)) MUST each name that one address. |
| **G5-R17** | On every run the doctor MUST ask the media server for its page where the household asks for it, presenting no credential: through the stream guard, on the port the household asks at, where the media server publishes to this machine alone, and at the media server's own port where it is published to the household and the guard passes it nothing. It MUST ask where the media server runs, and the guard as well where it asks through one. It MUST fail where the guard answers that it could not reach the media server, that it was not answered in time, or that it holds nothing to enforce, and where nothing answers at the address asked. The finding MUST name the media server as what the household cannot reach, and the way out with its command. Where what it asks through does not run, or is still starting, the check MUST say so and judge neither. `status` MUST ask the same, and while the answer is such a failure MUST show as unhealthy the service that did not answer, the guard or the media server, and MUST NOT call the stack active, whatever the engine says of the containers. Where no answer came within the short wait `status` allows itself, it MUST leave the service as the engine says; the doctor, which waits longer, is what fails on it. |
| **G5-R18** | Where the service filling `media.serve` is published to the household itself, the front door MUST name that service at its own address as where the household watches, and MUST NOT name the stream guard, which passes it nothing. Exactly one address MUST be named as where the household watches. |

## Related

- [D4 Household request flow](../d-content/d4-request-flow.md) — what's behind the door
- [D6 Household identity](../d-content/d6-household-identity.md) — invitations
- [G6 Client apps](g6-client-apps.md) — where they go next
- [C6 Web security](../c-trust/c6-web-security.md) — the binding tiers underneath
