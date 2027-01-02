---
id: B2
title: Lifecycle control
kind: feature
area: B
audience: operator
status: accepted
maturity: building
labels: [cli]
requires: [G7]
relates: [B1, B3, B8]
---

# B2 — Lifecycle control

**Status:** Accepted · **Audience:** Operator · **Area:** B — Running it

---

## Purpose

Start, stop, restart and inspect the stack — whole forms or individual services —
without the operator needing to know Docker.

This is the most-used feature in the product. It must be fast, predictable, and
honest about what actually happened. "Started" must mean the thing is *usable*,
not merely that a container process exists.

## Behaviour

### Starting is health-gated, not process-gated

A container reaching "running" says nothing about whether the application inside
it has finished initialising. The \*arrs take several seconds to open their
databases and bind their ports; Jellyfin takes longer on first run.

Starting therefore waits for each service to report **healthy**, and reports
progress per service. An operator told "started" who then gets connection refused
has been lied to.

The same holds where the core brings services up again after a change it wrote to the
project, as choosing a substitute with `wiring fill` and changing a setting do: each
service it starts, and each the engine created again, is waited on until it is healthy
and, where an adapter stands in front of it, until that adapter says its upstream
answers. One that does not within the bound is named, with why, rather than reported
brought up, so whatever asks it next is not the first to find out.

### Progress reaches every surface, and says whose it is

A terminal shows what the container engine writes while it pulls and while it
starts, and what the wait after it is still waiting for. A start or a fetch asked
for over the web API is answered with a job name and nothing else, so everything it
says afterwards comes down the event stream (`B2-R18`). One stream carries every
job's lines, so a line a job said names that job; a surface following the start it
asked for tells that start's lines from another's by the name it was answered with,
not by when they happen to arrive (`B2-R19`).

### A registry's rate limit is waited out, a bounded number of times

A registry that hands out images may refuse one for its rate limit, and the container
engine says so in its own words: `error from registry: retry-after:`, with the wait the
registry asked for, or a status of 429 in another wording. That is the one failure where
running the same command again a little later is what an operator would do, so the core
does it for them: it waits and runs the command again, at most three more times, and
says each wait as it starts it. Where the registry is still refusing after the last try,
the refusal says so plainly (`B2-R22`).

The engine may also fail to fetch an image the stack pins by its digest: it says `failed
to resolve reference` naming that digest, or a request for a manifest the digest names
failed on the way, as `failed to do request` with a TLS handshake that timed out. A
digest names one image for good, so a registry that cannot be reached for it now may
well answer a moment later: the core runs the command again, at most three more times, a
little later each time, and says each wait. Where it is still not fetched after the last
try, the command is reported as the engine answered it, its own account of the image
kept, with how often it was tried (`B2-R24`). An image named by its tag is not tried
again, since a tag that resolves to nothing names no image to wait for.

A download can also be cut off halfway through a layer, by the household's own line as
well as by the registry: the engine says `failed to copy:` and what ended the read, or
`short read:`. It names no image there, so the core runs the command again, with the
same tries and waits, only where every image the command's output names is pinned by its
digest (`B2-R24`). The same holds for any other request to a registry that its server
failed or that never got an answer, the one for a token among them. The engine says
`failed to copy:` of a disk that is full too, so what may be tried again is what is
listed, never everything that begins so. Every other failure is reported the first time,
because running again a command that failed for another reason only delays the report.

A start also runs an image itself, to ask the engine what it can hold before it changes
anything. The core names that image, so it counts as the one the engine could not fetch
where the engine names none. Once every try for it has failed, a later question of the same
start is asked once and waits for nothing (`B2-R24`).

### Every operation states what it will affect before doing it

Stopping `hunt` while `tv` is also running stops eight services, every one of
which `tv` still needs. The operator sees the affected list first.

### How long it will be disturbed, where that can be said honestly

The operator deciding whether to restart `hunt` now or after dinner is asking one
question: *how long will this be down for?* The stack can answer it in one of two
ways, and only one of them is a duration.

Where the operation has a **bound** — a stop grace period, a health-check timeout,
the wait a start gives a service before it gives up on it — that bound is a real
number the stack already holds, and it is what gets stated. Where it does not — a
teardown that lets downloads finish, a pull over an unknown connection, a start
waiting on a service doing an hour of work it was in the middle of — there is no
honest figure, and the operation says so rather than producing one.

What is refused is the middle: an estimate nobody can check. A duration guessed
from an average is wrong in exactly the cases the operator most needs it — a large
library mid-scan, a slow disk — and wrong silently, because nothing afterwards
compares it to what happened. "Up to ninety seconds" and "as long as the downloads
take" are both answers somebody can plan around. "About a minute", where a minute
was never measured, is not.

This is stated by the stack rather than worked out by whatever is displaying it.
A surface that estimates is a second opinion with less to go on, and there is no
version of that which is better than the first one being honest.

Fetching a form's images is one of these operations. It stops nothing, and it is
the one whose length depends entirely on the line: what it waits on is the images
coming down, and the status reading says so beside what starting, stopping and
restarting disturb, so a surface away from the machine can say before a fetch that
it may take long and use a lot of the line without putting a figure on either
(`B2-R17`).

### Individual services are addressable

Restarting one wedged service must not require restarting the form. Operations
apply to a form, a list of services, or everything.

### Operations are idempotent

Starting an already-running form is a no-op that reports as such, not an error
and not a restart. Stopping something already stopped likewise.

### Order is derived, not configured

Because [no `depends_on` crosses a profile boundary](../../../00-overview/decisions/0002-profiles-and-forms.md),
services can start in any order. Where genuine ordering exists — qBittorrent
requiring Gluetun's network namespace — it lives within a single profile and is
handled by Compose.

The corollary matters for stopping: the VPN must be stopped **last**, since
tearing down Gluetun first would drop qBittorrent's networking out from under it.

### The underlying command is always inspectable

`--dry-run` prints the exact `docker compose` invocation without executing it.
This serves debugging, learning, and the operator who wants to run it themselves
([ADR-0001](../../../00-overview/decisions/0001-docker-compose-as-engine.md)).

### Status answers "is it working", not "is it running"

Per-service status distinguishes: not created, created but stopped, starting,
healthy, unhealthy, restart-looping, and stopped-with-error. "Up" is not a
status — it's an ambiguity.

A container a start created and that never ran is not stopped. lemonfiber never
creates a container without starting it, so one left created is a start that did
not happen — most often because something it depends on never became ready — and
it is reported as `failed`. Reported as stopped, it would read as something the
operator turned off, and a form holding it would stop counting as brought the
moment the operator asked for it.

### A start that did not complete says what did not come back

A start can fail before anything settles: the engine refuses it, or a dependency
never becomes ready and the service that needs it is left created. The report
still names the state of every service the start addressed, and of the services
those depend on, read once when the start ends rather than waited for. A failed
start that says nothing about any service reads as one where nothing fell short,
which is the opposite of what happened. See [G7](../g-ux/g7-health-summary.md) for the
one-line rollup.

## States

Per service:

| State | Meaning |
|-------|---------|
| `absent` | No container exists |
| `stopped` | Exists, not running |
| `starting` | Running, health check not yet passing |
| `healthy` | Running and passing health checks |
| `unhealthy` | Running but failing health checks |
| `crash-looping` | Repeatedly exiting and restarting |
| `failed` | Exited non-zero and not restarting, or created by a start and never run |

Per form: `inactive`, `partial` (some services healthy), `active` (all healthy),
`degraded` (running with at least one failure).

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Docker daemon unreachable | Detect before attempting anything; distinguish from "container failed to start". |
| Service never becomes healthy | Bounded wait, then report the timeout with that service's last log lines inline. Don't hang forever, don't silently give up. |
| Service crash-loops | Detect the loop rather than reporting "starting" indefinitely. Show the exit code and recent logs. |
| Stopping while downloads are active | Report what's in flight and offer to wait. SABnzbd and qBittorrent both resume, but the operator should choose knowingly. |
| Port conflict on start | Name the port, the service, and the conflicting process where the OS allows. |
| A start or a restart names a service held back until the operator gives what it needs (`ARCH-R351`) | Start nothing and refuse as `STACK-21`, naming the service and everything it waits for, never by value; a proof owed it that did not hold refuses as `STACK-19` first. |
| A start would run a service behind a fence on an engine whose containers cannot hold a fence's rules, or that could not be asked, and it would install a part or leave out a service already on this machine (`ARCH-R989`) | Change nothing and refuse as `STACK-22`, naming each such service and why; what runs keeps running. |
| A restart reaches a service waiting for one whose container was never created, as after an update and before the first start | Restart nothing and refuse as `LIFE-20`, naming each such service and what it waits for, and saying to run `lemonfiber up` first; a restart that does not reach one goes ahead. |
| Image missing locally | Pull it, with progress. Don't fail with "no such image". |
| Image pull fails | Report which image and why; leave already-started services running. |
| A registry refuses an image for its rate limit | Wait and run the command again, at most three more times, saying each wait; then refuse as `LIFE-16`. |
| The engine cannot fetch an image pinned by its digest | Wait and run the command again, at most three more times, saying each wait; then report the engine's own account. Never run again on any other failure. |
| A dependency never becomes ready, and the service needing it is left created | Report the dependency as it stands and the service as `failed`, not stopped, and keep counting the form the operator asked for. |
| A service in the form waits for a value only the operator holds | Start the rest, wait only on what was started, and name the waiting service with what it waits for; the act that gives the value starts it where its form is running, and the form's next start starts it otherwise, each running the same first start: health, claim, then owed proofs (`ARCH-R980`, `ARCH-R982`). |
| A part lemonfiber recorded as claimed is brought up or addressed, and its adapter cannot confirm who holds it within the patience | Leave it running, refuse nothing for it, keep the record, and name it in the report as one the start could not check, with its service, its adapter and why; an unavailable answer is waited out as `Settling` is. It is stopped only where it answers `Open` and the claim then fails, and its record changes only on a definite answer; a seed or a reset does the same and still fails (`ARCH-R982`). |
| A part was claimed under an earlier install of its plugin, or an update changed it or what it is bound to, and its adapter cannot confirm who holds it | Its record does not hold for this install, so it is a part lemonfiber has not recorded as claimed: unsure is not held, and it is stopped as any unclaimed part is; a claim or a definite `Ours` records it again (`ARCH-R982`). |
| An `up` installs a part claimed against an account outside the house, and no code is given | That `up` starts neither the part nor its adapter, and names what they wait for, where the code is shown and the command that enters it, as any install does (`ARCH-R329`); entering the code starts the part and claims it, and a later start, seed or reset that finds it running and `Open` with no code stops it, naming the code (`ARCH-R982`). |
| A part a start could not claim, stopping it again fails too | Raise `LIFE-19` in place of `LIFE-18`, naming each service still running, its adapter, why it could not be claimed and why it could not be stopped (`unstopped`), and exit as a failure; `LIFE-18` is raised only where every such part was stopped (`ARCH-R982`). |
| A first start of a held-back service, or a start that addresses one running while its part is not lemonfiber's, cannot claim the part in front of it | Stop that service and each service started `with` it, keep what the operator gave, and report each one's adapter and why: a settings change refuses as `LIFE-18`; a start of a form names each under `unclaimed`, leaves the rest of the form running and exits as `LIFE-18`. The next start of a form that holds it claims it again. A part somebody else holds is reported and left running (`ARCH-R982`). |
| A directory the stack mounts from, or one above it under `./config` or `./mounts`, is not there | Make it as the user lemonfiber runs as before the start, never leaving it to the engine, which would make it as its own (`ARCH-R981`). |
| `./config`, `./mounts` or a directory under them above a mount source belongs to another user | Start nothing and refuse as `LIFE-17`, naming the directory and whose it must be. |
| The start command itself fails | Read every addressed service and its dependencies once, and report each one's state; never report that no service fell short. |
| Stopping a shared service | Refuse if another active form requires it; name that form. |
| Gluetun stopped while qBittorrent runs | Stop qBittorrent first. Ordering within the `torrent` profile is enforced. |
| Restart requested for a media server lemonfiber does not run | Say that it is the operator's own, and leave it as it is (`B2-R15`). |
| Operation issued while another is in progress | Serialise. Report that an operation is running rather than racing. |
| Asked how long a disturbance will last, with no bound to give | Say it is open-ended and what it is waiting on. Do not produce a figure nothing measured. |
| Disk full at start | Detect and report as a disk problem, not a container failure — the remedies are entirely different. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **B2-R1** | Starting MUST wait for health, not merely for the container to run, before reporting success. |
| **B2-R2** | Per-service progress MUST be shown during start. |
| **B2-R3** | Every operation MUST list the services it will affect before acting. |
| **B2-R4** | Operations MUST be addressable to a form, a service list, or everything. |
| **B2-R5** | Operations MUST be idempotent, and a no-op MUST report as such rather than erroring. |
| **B2-R6** | Stopping MUST stop the VPN last where a download client depends on its network namespace. |
| **B2-R7** | Stopping a service still required by another active form MUST be refused, naming that form. |
| **B2-R8** | A service that fails to become healthy MUST time out within a bounded period and MUST surface its recent logs. |
| **B2-R9** | Crash-looping MUST be reported distinctly from `starting`. |
| **B2-R10** | Status MUST distinguish at minimum: absent, stopped, starting, healthy, unhealthy, crash-looping, failed. |
| **B2-R11** | `--dry-run` MUST print the exact underlying command without executing it. |
| **B2-R12** | Missing images MUST be pulled with visible progress rather than producing an error. |
| **B2-R13** | Stopping with active downloads MUST report them and offer to wait. A download client that would be stopped and does not say what it is downloading MUST be named, saying that it cannot be told whether anything there is interrupted, before the act goes on. An act told to wait MUST say which client it waits for, and MUST wait until that client says that nothing is coming down or no longer runs. Where it has said nothing for five minutes in a row, the act MUST be refused, name that client and the options to wait again and to go ahead, and change nothing. Where nobody can answer a question, none MUST be asked and the stop MUST go ahead, naming in its report what it interrupted: stopping is what was asked for, and a script or a shutdown relies on it, whereas an update or a change of a setting stops something as a side effect and is refused (`E1-R12`, `A4-R4`). |
| **B2-R14** | Concurrent lifecycle operations MUST be serialised, not raced. |
| **B2-R15** | A media server lemonfiber does not run MUST report as the operator's own, with its address and whether it answers, and MUST NOT be started, stopped, restarted or updated by lemonfiber. |
| **B2-R16** | Every operation MUST state, before it acts, whether the disturbance it causes is bounded — naming that bound — or open-ended, and MUST NOT leave a surface to estimate it. |
| **B2-R17** | The status reading's `disturbs` MUST carry an entry for fetching a form's images, stating that fetch as open-ended and naming what it waits on as the images coming down the line, so that a surface can say before a fetch that it may take long and use a lot of the line without estimating either (`B2-R16`, `N2-R24`). |
| **B2-R18** | The lines the container engine writes while pulling images MUST reach the web API's event stream as `pull` events, for a fetch and for a start that pulls, as they reach a terminal (`B2-R12`, `N2-R24`). |
| **B2-R19** | A `start` or `pull` line on the event stream said by work a job names MUST carry that job's name, as the work's accepting reply carried it, so that a surface can tie each line to the start or fetch it asked for (`B2-R2`, `N2-R23`). |
| **B2-R20** | A start that did not complete MUST report the state of every service it addressed and of the services those depend on, read once when it ends and without waiting for any of them to settle, and MUST NOT report that no service fell short (`B2-R3`, `N16-R6`). |
| **B2-R21** | A container a start created and that never ran MUST be reported as `failed`, not `stopped`, and a form holding it MUST go on counting as brought (`B2-R10`). |
| **B2-R22** | Where the container engine's output for a start, a fetch or a one-off run the core makes, a plugin's install and update among them, says a registry refused an image for its rate limit (`error from registry: retry-after:`, a status of 429, `toomanyrequests` or a pull rate limit), the core MUST run that command again, at most three more times, waiting before each 30, 60 and then 120 seconds or the longer wait the registry named, never more than 300 seconds, and MUST say each wait to the operator as it starts it, naming the rate limit, how long and which try follows; it MUST NOT run a command again for any other failure than this and `B2-R24`. Where the last try is refused for the rate limit too, a start, fetch or run MUST be refused as `LIFE-16`, naming the engine's line and the number of tries, a start refused because a one-off run of the core's own (`B2-R24`) could not be made MUST carry `LIFE-16` as the cause beneath its own refusal, a plugin's install MUST carry `LIFE-16` as the cause beneath its own refusal, and a plugin's update MUST name `LIFE-16` and the rate limit in why it stopped. |
| **B2-R23** | Where the core brings running services up again after a change it wrote to the project, a substitution chosen with `wiring fill` and a changed setting among them, it MUST wait, within a bounded period, for each service it starts and each the engine created again to become healthy and, where an adapter stands in front of it, for that adapter's `ready` to answer that its upstream answers, before it reports the change applied, and MUST name each one that did not, with why, rather than report it brought up (`B2-R1`, `B2-R8`). |
| **B2-R24** | Where the container engine's output for a start, a fetch or a one-off run the core makes, a plugin's install and update among them, says it could not fetch an image pinned by its digest, either as `failed to resolve reference` naming a reference carrying `@sha256:` or as a request that failed for an address naming a manifest by its digest (`/manifests/sha256:`, or its referrers: `/referrers/sha256:` or the `sha256-` tag they are listed under), whatever the transport said of it, a TLS handshake timing out among them, the core MUST run that command again, at most three more times, waiting before each 10, 20 and then 40 seconds, and MUST say each wait to the operator as it starts it, naming that an image pinned by its digest could not be fetched, how long and which try follows; it MUST NOT do so for an image named by its tag. Where every image the command's output names carries `@sha256:`, the core MUST run the command again in the same way, under the same tries and waits, where that output says a layer's download was cut off: `failed to copy:` followed by a failed read from the registry's connection, by a stream on it that the registry ended, by an unexpected end, by a request that failed on the way or by a status of 5xx, or `short read:`; or that any other request to a registry, one for a token among them, was answered with a status of 5xx, timed out, was refused or reset its connection, ended unexpectedly or could not resolve its name for the moment; it MUST NOT do so where the copy or the request failed for any other reason, a full disk, a refused login and a layer the registry does not hold among them, nor where the output names an image by its tag or names none. For a one-off run the core makes of one image through the engine's own interface, the image the core names for that run counts as the only one the output names, and so does the image of a fetch for which the core names one; the core MUST run such a run again only where the engine could not fetch that image, and MUST NOT where the run's container was created. Copying a volume the engine keeps ([ARCH-R228](../../../20-architecture/contracts/plugin-manifest.md)) through a container the core creates of one image counts as such a run, for this and for `B2-R22`. Where the last try of such a run failed, the core MUST NOT wait again for the same image within the same act. Each of this and `B2-R22` counts its own tries. Where the last try fails to fetch it too, the command MUST be reported as the engine answered it, with how often it was tried, and a plugin's install refused for its service not starting MUST carry the engine's own account as its detail. |
| **B2-R25** | A start MUST NOT wait on a service the stack holds back for a value only the operator holds (`ARCH-R351`), nor on any service that runs through one or is declared `with` one (`ARCH-R979`), and MUST NOT count either as a service that fell short; its report MUST name each, with every setting and secret it waits for, never by value (`B2-R1`, `B2-R8`). |
| **B2-R26** | A start MUST NOT succeed where a service it started keeps restarting, has stopped, also with exit code 0, though it is to keep running, or had not yet stayed up when the wait for it ended, and MUST say which of the three it is. It MUST name the service, give the last lines the service wrote with every secret withheld, and say that the disk is too full where it is. A service that restarts and then stays up is not that. Those lines are for the operator alone (`C10-R41`). |
| **B2-R27** | Before `down`, `restart`, `switch`, an update of the stack or of a plugin, a plugin's removal, a restore, choosing another media server or an uninstall stops the media server, the filler of `stream.guard` where the household reaches that server through it and not by a port of the server's own, or the line to a media server lemonfiber does not run (`ARCH-R1064`), also where it stops along with another service, lemonfiber MUST look who is watching. At a terminal it MUST name each before anything stops, with what they watch, on which device and whether it is paused, and MUST ask whether to go ahead, in one question with the downloads it names; an act that already asks for a yes MUST name them in that question and MUST NOT ask a second. A no MUST change nothing. Where nobody can answer a question, an update of the stack or of a plugin MUST be refused as `E1-R12` has it, naming `--interrupt`, or `interrupt` over the web API, as what goes ahead, which a plugin's update MUST take too, and every other of these acts MUST go ahead with what it was told. Somebody whose session is paused MUST be named but MUST NOT have an act refused, since a player can stand paused for days. Waiting MUST be offered for downloads alone. An act that goes ahead MUST look again just before it stops anything and MUST name in its report who was cut off. A seed, and adopting changes, that starts the media server again, for whatever reason, MUST look just before that and not when it begins. Run on its own at a terminal, it MUST ask there, once for all such restarts of that run, MUST NOT hold the stack while the question stands, and MUST read again what it is about to change once it holds the stack anew (`B6-R15`). A no MUST leave the media server running, and the report MUST say what waits for the restart, what does not work until then, that any later one takes it up, and which command does it now. The question MUST say beforehand what a no leaves not working, by what people do and not by the names of parts, such as that invitations do not work until then, and MUST name only what this stack has. Where nobody can answer, it MUST go on. A seed that is part of another act MUST NOT ask: the question of that act MUST cover it. An `up` that stops or restarts the running media server, by itself or through its seed, or whose seed may, MUST look before it takes the stack, MUST ask at a terminal and go on where nobody can answer, naming in its report who was cut off. Where only its seed restarts that server, a no MUST let the `up` go on without that restart, as a no to the seed does. Where the `up` itself makes that server's container anew, a no MUST end the `up` with nothing changed, saying so. Where both hold it MUST ask one question, and a no MUST end it. The question MUST say which of the two a no does. A stop that is found only once the `up` holds the stack MUST NOT be asked about any more and MUST be named in the report with who was cut off. Where a seed is read before it runs, the reading MUST say that the media server restarts, or that it may where that cannot be told, and MUST NOT say so where it does not; the console and the app MUST say it where they offer the seed. Where it cannot be read whether anybody is watching, or that is not answered within five seconds, lemonfiber MUST say so and go on as the act otherwise would. Where nobody is watching, or the act stops none of those services, it MUST NOT ask for this. Where the act stops the proxy and none of those services, it MUST say that people outside the house may be cut off, and MUST name nobody, since the media server does not say who reaches it that way. One look MUST serve every act that names who is watching, a change of a setting (`A4-R4`) among them. Those names MUST be told to the operator alone and MUST NOT be written to a log or the journal. |

## Related

- [B1 Forms](b1-forms.md) — what a lifecycle operation applies to
- [B3 Dashboard](b3-dashboard.md) — where state is observed
- [B8 Autostart](b8-autostart.md) — lifecycle across reboots
- [G7 Health summary](../g-ux/g7-health-summary.md) — the one-line rollup
