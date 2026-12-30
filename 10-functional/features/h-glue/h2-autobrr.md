---
id: H2
title: Announce-driven grabbing
kind: feature
area: H
audience: operator
status: accepted
maturity: building
priority: P1
labels: [wiring, queue, verification, notifications]
relates: [D1, C7]
---

# H2 — Announce-driven grabbing

**Status:** Accepted · **Audience:** Operator · **Area:** H — Ecosystem glue

---

## Purpose

The \*arr apps find releases by polling indexers on an interval — good enough for a
library, too slow for a contested release where the first grabbers take the
freeleech or the only seeded copy. An operator who wants a specific release the
instant it lands has to watch tracker announce channels by hand, which nobody can
sustain. Announce-driven grabbing watches the announce channels and feeds in real
time, matches each new line against filters the operator defines, and pushes the
matches straight to the download clients and \*arr apps the moment they appear —
turning a minutes-late poll into a sub-second reaction.

## Behaviour

### It watches announces in real time

The tool connects to the configured trackers' announce channels and feeds and
reads each release as it is announced, rather than waiting for the next poll
cycle. The operator sees which channels are connected and, for each, when it last
delivered a line — a silent channel and a connected-but-idle channel are not the
same thing.

### It matches releases against operator filters

Each announced release is tested against filters the operator makes in lemonfiber — resolution,
codec, group, size bounds, category, tracker. A match is pushed onward; a non-match
is dropped. The operator can see, for any recent announce, which filter caught it
or why none did.

### It hands matches to the download path

A matched release is delivered to its destination — a download client directly, or
the relevant \*arr app so the release is imported and tracked like any other grab.
Which destination a filter uses is part of the filter. Nothing is grabbed that no
filter selected.

### A filter is made in lemonfiber, and stays as it was made there

The operator makes, changes, switches and removes a filter in lemonfiber, which keeps it and
hands it to the watcher. A change made to it in the watcher's own screen is put back, and
every place that shows or edits the filter says so. Because lemonfiber keeps it, a filter is
in the stack's backup, and a change to it can be undone.

A filter somebody made in the watcher's own screen is theirs: lemonfiber shows it and never
changes it. The operator can make it lemonfiber's own by saving it there with a limit.
Trackers are added in the watcher's own screen, and so is what lemonfiber has no field for.

### It respects tracker limits

Filters carry limits so an eager rule cannot breach a tracker's snatch cap or grab
a burst it will be penalised for: a filter can cap grabs per window, and when a cap
is reached further matches are held rather than pushed. The operator is told a cap
was hit, not left to discover it from the tracker.

No filter is saved in lemonfiber without a limit: at most so many grabs in any hour, day or
week. The operator types the number, because lemonfiber knows no tracker's rules. The limit
holds exactly, however many matches arrive at the same moment: before each grab the watcher
asks lemonfiber's adapter, which counts, and without its yes nothing is grabbed. So while the
adapter is not running those filters grab nothing, and lemonfiber says so.

A filter made in the watcher's own screen has only the watcher's own limit, which a burst of
matches can pass, and lemonfiber says that beside it. One with no limit at all keeps running
and is marked as having none.

### It proves the wiring before trusting it

The tool proves the path rather than assuming a connected channel means working
grabs: it checks service health, validates each download-client connection by an
accepted-credential check, and re-processes a known real announce line through a
test filter to assert the match decision the operator expects — proving the filter
engine actually fires, not merely that the process is up. A configuration whose
test line does not produce the expected decision is reported as unproven.

### Connection health is surfaced, not hidden

Announce channels drop, get kicked, or go quiet. The tool surfaces each channel's
connection state and idle time so a dead channel is visible immediately, because a
silently disconnected announce watcher looks identical to a quiet night until a
missed release proves otherwise.

### Every step is scriptable

Reloading filters, replaying an announce line through the filter engine, and
running the wiring proof are each reachable non-interactively.

## States

| State | Meaning |
|-------|---------|
| `unconfigured` | No announce channels or filters defined yet |
| `ready` | Channels connected, filters loaded, wiring proven |
| `watching` | Connected and actively matching announces |
| `holding` | A filter's grab cap is reached; further matches held until the window rolls |
| `degraded` | One or more announce channels disconnected, or a download client failed its check |
| `disconnected` | No announce channel is currently connected |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Filter matches far more than expected (over-grabbing) | Enforce the filter's per-window cap and hold the surplus; report the cap hit rather than breaching the tracker. |
| Many announces arrive at once, exceeding a filter's limit | Apply the limit deterministically and hold or drop the overflow per the filter; never silently exceed it. A filter lemonfiber did not make has the watcher's own count alone, and is shown as one a burst can pass. |
| What counts a filter's grabs is not running | Grab nothing through the filters lemonfiber made, and say why. |
| A filter lemonfiber keeps is changed or removed in the watcher's own screen | Put it back as lemonfiber keeps it, and say what was put back. |
| A filter made in the watcher's own screen has no limit | Leave it running, mark it as having no limit, and neither save it nor switch it on until it has one. |
| Filter authored to match nothing (typo, impossible bound) | Surface that the filter has matched nothing over a window so a dead rule is visible, not assumed working. |
| Filter authored to match everything | Treat as a likely mistake worth flagging; still honour caps so an over-broad rule cannot flood a tracker. |
| Announce channel disconnected or kicked | Surface the channel as disconnected with its idle time; attempt reconnect and never present it as watching. |
| Announce line malformed or from an unknown tracker template | Skip the line and record it as unparsed rather than grabbing wrongly on a bad parse. |
| Download client unreachable when a match fires | Hold the match and report the destination as failed; do not drop a wanted release silently. |
| Two filters match the same release | Resolve deterministically (single grab) so the release is not fetched twice. |
| Snatch cap reached at the tracker itself | Honour the tracker's rejection and stop pushing to it rather than retrying into a penalty. |
| Credentials for a client rotated | Fail the client check loudly and hold pushes to it until re-proven. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **H2-R1** | The announce-watching service MUST be open-source and self-hostable; the tool MUST NOT depend on any hosted or proprietary announce or matching service. |
| **H2-R2** | The tool MUST wire the indexers, download clients, and the \*arr apps via their APIs, and MUST NOT require the operator to copy credentials between web interfaces. |
| **H2-R3** | Each announced release MUST be evaluated against the operator's filters in real time, and only filter matches MUST be pushed onward. |
| **H2-R4** | A matched release MUST be delivered to the destination its filter specifies — a download client or the relevant \*arr app. |
| **H2-R5** | The tool MUST prove the wiring empirically: service health, an accepted-credential check for each download-client connection, and re-processing of a known real announce line through a test filter asserting the expected match decision. |
| **H2-R6** | A configuration whose test announce line does not produce the expected match decision MUST be reported as unproven, never as ready. |
| **H2-R7** | Every filter saved or switched on in lemonfiber MUST carry a cap on grabs per time window, its number given by the operator and never filled in by lemonfiber. Reaching a cap MUST hold further matches rather than breach a tracker's snatch limit, and the cap of a filter lemonfiber made MUST hold exactly, matches announced at the same moment included; while what counts them is not running, such a filter MUST grab nothing and lemonfiber MUST say so. The cap of a filter lemonfiber did not make MUST be shown as one a burst can pass. |
| **H2-R8** | A tracker's own rejection of a grab MUST be honoured; the tool MUST NOT retry into a penalty. |
| **H2-R9** | Each announce channel's connection state and idle time MUST be surfaced so a disconnected watcher is visible immediately. |
| **H2-R10** | A malformed or unrecognised announce line MUST be recorded as unparsed and skipped, never grabbed on a bad parse. |
| **H2-R11** | A filter that has matched nothing over a window MUST be surfaced so a dead rule is visible rather than assumed working. |
| **H2-R12** | When two filters match one release, the tool MUST resolve to a single grab and MUST NOT fetch the release twice. |
| **H2-R13** | A download client that is unreachable when a match fires MUST cause the match to be held and reported, never silently dropped. |
| **H2-R14** | Reloading filters, replaying an announce line through the filter engine, and running the wiring proof MUST each be reachable non-interactively. |
| **H2-R15** | The operator MUST be able to make, change, switch on and off and remove a filter in lemonfiber, from the command line, the web console and the companion app alike (`G11-R69`, `N26-R28`). lemonfiber MUST keep it, MUST put it back where it was changed or removed in the watcher's own screen, saying what it put back, and MUST say wherever it is shown or edited that a change made there is overwritten. A filter MUST be held by a backup of the stack, and a change to one MUST be undoable (`E4-R2`). |
| **H2-R16** | A filter lemonfiber did not make MUST be shown and MUST NOT be changed, switched, removed or put back by lemonfiber. Saving it there, as the operator's own act and once they are told so, MUST make a copy that is lemonfiber's own and switch the original off, which MUST stay in the watcher's own screen with its content untouched; undoing that MUST remove the copy and switch the original on again. One without a cap MUST keep running, MUST be marked as having no limit wherever filters are shown, and MUST NOT be saved or switched on in lemonfiber until it has one. |

## Related

- [D1 Service auto-wiring](../d-content/d1-seed.md) — how indexers, clients, and \*arr apps are connected
- [C7 Queue health & stuck items](../c-trust/c7-queue-health.md) — where grabbed releases are tracked once handed off
- [H1 Cross-seeding](h1-cross-seed.md) — the complementary way the household maximises the same files
- [C8 Provider health & quota tracking](../c-trust/c8-provider-health.md) — tracker limits this must respect
