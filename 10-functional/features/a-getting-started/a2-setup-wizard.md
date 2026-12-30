---
id: A2
title: Setup wizard
kind: feature
area: A
audience: operator
status: accepted
maturity: building
labels: [ux, wiring]
requires: []
relates: [A1, A3, A4, G1, G4]
---

# A2 — Setup wizard

**Status:** Accepted · **Audience:** Operator · **Area:** A — Getting started

---

## Purpose

Turn "clone a compose file and hope" into a guided conversation that ends in a
working stack. This is the feature the product is judged on: if setup fails or
confuses, nothing else in the catalogue matters.

The wizard's job is not merely to collect values. It is to **make decisions the
operator cannot reasonably make themselves**, by detecting the environment,
testing assumptions, and only asking questions whose answers it genuinely cannot
determine.

## Behaviour

### It runs when there's nothing to run

Invoking lemonfiber with no configuration present offers setup. It is never a hidden
command the operator has to discover.

### Every question earns its place

A question is asked only if all three hold:

1. lemonfiber cannot determine the answer by detection.
2. The answer changes behaviour.
3. The operator can plausibly answer it.

This is why timezone and the house's locale are *detected and confirmed* rather than asked, why
PUID/PGID is asked **only on native Linux** (elsewhere it's meaningless).
A question the operator can't answer is not thoroughness; it's abdication.

### Steps

| # | Step | Asks or detects |
|---|------|-----------------|
| 1 | Welcome | Nothing. States what's about to happen and roughly how long. |
| 2 | Environment preflight | Detects OS, Docker presence, Compose version, daemon reachability; the time zone and the house's locale, each detected from the host and confirmed ([below](#the-houses-zone-and-locale-are-the-hosts-confirmed)) |
| 3 | Protocols | Usenet, torrents, or neither |
| 4 | Prerequisites | [A1](a1-prerequisites.md) — the account checklist, derived from the protocol choice |
| 5 | VPN | Whether a VPN carries the torrents, asked only where torrents were chosen; where one does, the egress guard's settings and secrets ([below](#the-vpn-is-asked-for-from-what-the-egress-guard-accepts)) |
| 6 | Data location | Proposes a default; **empirically tests hardlinks** ([C5](../c-trust/c5-storage.md)) |
| 7 | Credentials | [A3](a3-credential-validation.md) — validated as entered |
| 8 | Quality preference | [D2](../d-content/d2-quality-presets.md) — plain language, not custom formats |
| 9 | Library serving | Whether to run Jellyfin |
| 10 | Household | Whether others will use it; drives [D6](../d-content/d6-household-identity.md) |
| 11 | In the background | Whether to bring the stack back after a restart ([B8](../b-running/b8-autostart.md)), and whether to keep watch ([B10](../b-running/b10-hosting.md)); both no beforehand |
| 12 | Review | Complete summary. **Nothing has touched disk yet.** |
| 13 | Apply | Writes config, creates directories, materialises stack files |
| 14 | Start | Pulls images with progress, starts the chosen form, waits for health |
| 15 | Wire | [D1](../d-content/d1-seed.md) — connects everything via API |
| 16 | Finish | Prints URLs; offers the [first-content walkthrough](../d-content/d3-first-content.md) |

### The VPN is asked for from what the egress guard accepts

Where torrents are chosen and a VPN carries them, the VPN step asks for the egress
guard's settings from the choices its manifest declares
([plugin-manifest](../../../20-architecture/contracts/plugin-manifest-service-environment.md#environment--four-kinds-of-value)):
first each setting that declares choices, each after the settings its choices need, so
the VPN type comes before the provider and the provider offers only those the guard runs
over that type; then each setting and secret the guard needs to start that those answers
make needed, such as the WireGuard key or the OpenVPN username and password, and none
they leave unneeded. The step stays one step: its one answer carries every setting and
secret given, so a resumed setup finds it answered whole or not at all. A stack set up
with a VPN starts its guard with a provider it runs (`A2-R18`).

### Nothing is written until Review is confirmed

Steps 1–12 are read-only. The operator can abandon at any point and leave no
trace beyond a resumable progress file. This matters because a half-applied
setup is worse than none — it produces a state nobody designed.

### Time is set honestly

Image pulls are multiple gigabytes. Step 1 states the expected duration, and
step 14 shows real per-image progress. Silent multi-minute waits read as a hang
and prompt operators to kill the process mid-write.

### It is resumable, not restartable

Quitting mid-wizard preserves answers. Returning resumes at the same step. The
operator is never made to re-answer twelve steps because step 13 failed.

### A started stack is wired before setup finishes

Containers that run and know nothing of each other are not a working stack: the
download clients are not in the automation apps, the indexers are not in the
search, and the first request goes nowhere. Step 15 is what makes them one stack.
It wires the services exactly as [`seed`](../d-content/d1-seed.md) does, and it says
what it did with each connection, made, skipped or failed, before Finish prints
anything (`A2-R17`). A stack that did not start is not wired, because there is
nothing yet to answer the calls.

A setup that leaves a connection to be made is not finished, and says so. It ends as
`seed` would, and its last line names what is not connected yet and says to run
`lemonfiber seed`. The walk through a first film or series is not offered then, since it
would fail on what is missing. Until a `seed` leaves nothing, each `up` says in one line
how many connections are still to be made.

### The house's zone and locale are the host's, confirmed

The zone the stack runs in is the one its services keep their clocks in, which lemonfiber
writes into every container as `TZ`. Setup proposes the host's own, the zone the host's
clock keeps, or `Europe/Amsterdam` where the host names none the time zone database
holds, and the operator confirms it or gives another. A name the database does not hold
is refused, naming the setting. A non-interactive setup takes the proposal. lemonfiber
records it as `TZ`, and the core publishes it to every manifest as the setting `timezone`
(`A2-R20`, `ARCH-R231`).

The house's locale is its language and region, written as a `language-REGION` tag such as
`nl-NL`. Services that present the house to the outside, such as a challenge solver's
browser, read it, so they say what the time zone already says about where the house is.
Setup proposes the host's own, read from `LANG` (`nl_NL.UTF-8` proposes `nl-NL`), or
`en-US` where the host names none that is such a tag, and the operator confirms it or
gives another. A value that is not a `language-REGION` tag is refused, naming the shape. A
non-interactive setup takes `--locale`, or the proposal where it is absent. lemonfiber
records it as `LEMONFIBER_LOCALE`, the operator changes it later with `lemonfiber settings
set` and in the console's settings, and the core publishes it to every manifest as the
setting `locale` (`A2-R19`, `ARCH-R231`).

### On the companion

The companion does not offer this, and the reason is not squeamishness: a phone
cannot perform the act that makes a phone able to perform acts
([N1-R4](../n-companion/n1-companion-app.md)). But *not offered* and *not there*
are different things, and `N15-R2` requires an operator who reaches first-run
setup from the app to be declined with that reason rather than to meet an absence
([N15](../n-companion/n15-the-words.md)). An absence reads as a defect, and the
operator's next move is to go looking for the version that has it.

What this wizard settled stays readable. `N15-R1` requires those answers shown as
facts about the stack — this is the time zone, this is where the library lives —
and forbids treating the act of showing them as offering setup. Reading what was
decided is not deciding it again. A rule against offering first-run setup that
also hid its outcome would leave an operator unable to find out what their own
stack had been configured to do, which is not what `N1-R4` declines.

The web API serves none of those facts in a form a surface can read as facts.
`GET /api/setup` answers with the wizard's standing: whether setup is on offer, and
a plan of what applying would write rather than what the stack holds. The `setup`
document that states the data root, the protocols and the service user is written
only by the command line, and the configuration listing says a value is the
operator's without saying whether setup wrote it.
`A2-R16` is the read that answers both questions `N15` asks: what setup settled,
and whether this stack is set up at all.

## States

| State | Meaning |
|-------|---------|
| `absent` | No configuration; wizard offered |
| `in-progress` | Partially answered, nothing applied. Resumable. |
| `reviewing` | All answers collected, awaiting confirmation |
| `applying` | Writing config and starting services. The only non-atomic phase. |
| `applied` | Configuration on disk and valid |
| `failed-apply` | Apply was interrupted. **Must be recoverable, not wedged.** |

`failed-apply` is the dangerous state and gets explicit handling: on next run
lemonfiber detects the partial state, reports exactly what was written, and offers to
resume, roll back, or start over.

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Docker not installed | Platform-specific install instructions and exit. Never a stack trace. |
| Docker installed but daemon stopped | Distinguish from "not installed" — the remedies differ entirely (start Docker Desktop vs. install it). |
| Compose version too old | Name the found version, the required version, and the upgrade path. |
| Chosen data location can't hardlink | Explain the consequence in concrete terms (slower imports, double disk, broken seeding), then offer: choose elsewhere, or continue in copy mode. Never silently degrade. |
| Data location already contains media | Detect it, don't overwrite. Offer to adopt it as the existing library — this is the [migration](a5-migration.md) path. |
| Port already bound | Name the conflicting process where the OS permits, and offer a remap. |
| Interrupted during `applying` | On next run, detect and offer resume / roll back / start over. |
| Image pull fails partway | Retry the failed image only. Don't restart the whole pull. |
| A service fails its health check | Report *which*, show its logs inline, and offer to continue without it where the form permits. |
| Operator declines both protocols | Valid — a library-only configuration. Skip all download-related steps entirely. |
| Run non-interactively (piped/CI) | Fail with a clear message naming what would have been asked, and point at the flag-driven equivalent. Never hang waiting on stdin. |
| Configuration already exists | Don't offer setup. Point at [A4 reconfiguration](a4-reconfiguration.md) instead. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **A2-R1** | Invoking lemonfiber with no configuration MUST offer setup without requiring a subcommand. |
| **A2-R2** | Steps preceding Review MUST NOT write to disk, except a resumable progress file and what trying a VPN login takes (`A3-R1`): the images the stack pins for it, which setup MUST name with their size before it downloads them, and one container that is removed when the try ends and writes nothing of the answers to disk. Where setup is left before Review, nothing of the try but those images MAY remain. |
| **A2-R3** | Review MUST show every value that will be written before anything is applied. |
| **A2-R4** | Progress MUST survive quitting, and the wizard MUST resume at the step reached. |
| **A2-R5** | lemonfiber MUST NOT ask any question whose answer it can reliably detect. |
| **A2-R6** | PUID/PGID MUST be requested only where file ownership is user-visible (native Linux Docker). |
| **A2-R7** | *Withdrawn: a media server the operator runs may be connected on every platform ([ADR-0073](../../../00-overview/decisions/0073-somebodys-own-media-server-is-connected-never-run.md)). The number is not reused.* |
| **A2-R8** | Hardlink capability MUST be tested empirically, never inferred from filesystem name. |
| **A2-R9** | "Docker absent" and "Docker present but unreachable" MUST produce distinct messages and remedies. |
| **A2-R10** | An interrupted apply MUST be detected on next run and MUST offer resume, roll back, or start over. |
| **A2-R11** | Image pull progress MUST be shown per image, with an expected-duration statement beforehand. |
| **A2-R12** | Declining both protocols MUST be a supported path that skips all download configuration. |
| **A2-R13** | In a non-interactive context, the wizard MUST fail with a message naming the required flags, and MUST NOT block on stdin. |
| **A2-R14** | When configuration already exists, lemonfiber MUST direct the operator to reconfiguration rather than re-running setup. |
| **A2-R15** | Total elapsed time for an operator with prerequisites in hand SHOULD be under 15 minutes ([NFR](../../../00-overview/vision.md#what-success-looks-like)). |
| **A2-R16** | The web API MUST serve what setup settled — the data root, the protocols and the service user — read from the configuration as it stands, together with whether this stack is set up, on a read that offers no setup and changes nothing (`N15-R1`, `N15-R2`). |
| **A2-R17** | After the start step, setup MUST wire the stack as `seed` does ([D1](../d-content/d1-seed.md)), waiting for a service still starting as `seed` waits, and report each connection made, skipped or failed before it finishes; a stack that did not start is not wired. Where a connection is still to be made after that, setup MUST NOT end as a success: it MUST end with the exit status `seed` gives, and its last line MUST name what is not connected yet and the command that finishes it. A later start MUST say, while connections are left to be made, that they are and the same command. |
| **A2-R18** | Where a VPN carries the torrents, setup MUST ask for each setting of the filler of `network.egress-guard` that declares `one_of`, each after every setting its choices' `needs` name, offering only the values that are choices under the answers before it, and then for each setting and secret that declares `recorded_with` whose `needs` those answers meet, and MUST NOT ask for one whose `needs` they leave unmet (`ARCH-R348` to `ARCH-R351`). |
| **A2-R19** | Setup MUST ask for the house's locale as a `language-REGION` tag, proposing the host's own from `LANG`, or `en-US` where the host names none, and MUST refuse any other shape, naming it; a non-interactive setup MUST take `--locale` or the proposal. lemonfiber MUST record the answer as `LEMONFIBER_LOCALE`, which the operator MUST be able to change with `lemonfiber settings set` and in the console's settings, and the core MUST publish it to manifests as the setting `locale` (`ARCH-R231`). |
| **A2-R20** | Setup MUST ask for the zone the stack runs in, proposing the zone the host's clock keeps, or `Europe/Amsterdam` where the host names none the time zone database holds, and MUST refuse a name the database does not hold, naming the setting; a non-interactive setup MUST take the proposal. lemonfiber MUST record the answer as `TZ`, and the core MUST publish it to manifests as the setting `timezone` (`ARCH-R231`). |
| **A2-R21** | Where setup ends with nothing a browser can play from, the last screen of the wizard MUST say so once, beside inviting the household, with how to set it up later, and MUST NOT hold setup open for it. |
| **A2-R22** | Setup and `config set` MUST refuse 0 as the user or the group the services run as, saying that 0 is root and that each service would have root's rights over everything it is given, and MUST name what to give instead: the user and group of whoever runs it, or 1000 where that is root. The doctor MUST name a 0 that was put in the settings by hand. |
| **A2-R23** | Setup MUST ask two questions, each answered no beforehand on every surface: whether lemonfiber brings the stack back when this machine starts (`B8-R1`), and whether lemonfiber keeps watch in the background. Beside each it MUST say what does not happen after a no. Beside the second it MUST say that Docker starts first after a restart, so that something can be written in the first minutes. Once the answers are written, a yes to the first MUST install the start at boot and a yes to the second the guard, each as `lemonfiber hosting install` installs it (`B10-R7`, `B10-R8`), and nothing else MUST be installed. The outcome MUST say of each whether it is installed and runs, or why it could not be installed, or, after a no, what does not happen and the command that installs it. A job that could not be installed MUST NOT fail setup. A non-interactive setup MUST take the answers from `--autostart` and `--watch`, and MUST read one not given as a no and say so in its outcome, never refuse for it. Where setup is answered again before it has finished, or runs where a job of this installation still stands, a no MUST take that job off and a yes MUST install it anew. |
| **A2-R24** | Before its plan is agreed to, setup MUST say on every surface that offers setup where the disk the data location is on is mounted and how much is free there, as the doctor's space check reads it (`C5`), and MUST say so plainly where that is the disk the system runs from. A location that does not exist yet MUST be read by its nearest parent that does. Where the disk cannot be read, setup MUST say that instead. Setup MUST NOT refuse a location, nor guess that another disk was meant, on this ground. A non-interactive setup MUST say the same before it writes anything, and the web API MUST serve the reading with the setup report. |

## Related

- [A1 Prerequisites](a1-prerequisites.md) · [A3 Credential validation](a3-credential-validation.md)
- [A4 Reconfiguration](a4-reconfiguration.md) — changing answers later
- [G1 Interface tiers](../g-ux/g1-interface-tiers.md) — the wizard renders in TUI and web
- [G4 Error model](../g-ux/g4-error-model.md) — how every failure above is presented
- [J1 First run](../../journeys/j1-first-run.md)
