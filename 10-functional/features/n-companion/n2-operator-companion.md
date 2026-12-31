---
id: N2
title: The operator's companion
kind: feature
area: N
audience: operator
status: accepted
maturity: building
priority: P1
labels: [mobile, ux, verification]
requires: [N1, C1, C3, G7]
relates: [B2, B4, B5, C2, C7, C8, D5, E1, E4, F14]
---

# N2 — The operator's companion

**Status:** Accepted · **Audience:** Operator · **Area:** N — Companion

---

## Purpose

What the operator opens the app to find out, and what they can do about it
without going to the machine.

The ordering is deliberate and is the whole design: **is anything wrong**, then
**what**, then **may I fix it from here**. A dashboard that leads with statistics
answers a question nobody opened the app to ask.

This is the surface where lemonfiber's own difference shows most: the product
already knows what is wrong in plain language, already knows what would put it
right, already asks before changing anything, and already records what it did so
it can be undone ([C1](../c-trust/c1-diagnostics.md),
[C3](../c-trust/c3-auto-remediation.md)). None of that is invented here. This
feature renders it on a phone.

## Behaviour

### It opens on the answer, not on the data

The first screen is the overall verdict ([G7](../g-ux/g7-health-summary.md)) —
healthy, degraded, broken, or unknown — and unknown is a first-class answer
rather than a blank. Beneath it is what is wrong, worst first.

### A finding carries its remedy, and the remedy is offered

Every problem lemonfiber raises carries a code, what it means in plain language,
and what to do ([G4](../g-ux/g4-error-model.md)). The meaning and what to do are
on the finding; the code is one step away, available and not leading (`G4-R4`).
A finding about a service carries its code to the log view its card opens, where
it is said above the lines, and a finding about the machine, which has no log to
open, carries it in the detail at the foot of its card.

Where the product can put it right itself, the repair is offered here on the
same terms it is offered anywhere: what it would do, what else changes, whether
it can be undone, and a confirmation before it happens.

A repair is never carried out because the operator tapped the finding.

### The stack's life is controllable

Starting, stopping and restarting, by form or by service
([B2](../b-running/b2-lifecycle.md)). A destructive or disruptive action asks
first, and says what it disturbs and how long for — as the stack reported it. The
stack answers that with a bound where it has one and with *open-ended* where it
does not (`B2-R16`), and the app states whichever it was given. It does not
estimate: a duration worked out in the app would be a guess at something the stack
knows and the app does not, wrong in exactly the cases an operator most needs it,
and wrong silently, because nothing on either side would ever compare it to what
happened.

**What a stop would interrupt is said before it is agreed to.** Stopping a form or a
service takes its download clients with it, and a download at ninety-four per cent does
not always resume where it left off. So before a stop, an update or a configuration
change is agreed to, the app asks the stack what is still coming down inside what it
would stop (`ARCH-R447`). It names each download with how far along it is and which kind
of client holds it, and it offers letting them finish first beside going ahead now
(`N2-R42`). Where nothing is coming down, it adds nothing. The waiting is the stack's:
the app sends the action with `wait` and follows it to its end. Going ahead with an
update is sent with `interrupt`, since the stack refuses an update that is told neither
(`E1-R12`).

### A start says what it is waiting for, in the stack's words

A start is not waited for by the request that asked for it: the stack answers
with a name for the work, and what the start is doing arrives afterwards on the
event stream, as lines of the `start` kind: how long it will take services away
for, and then which services it is still waiting on and how far into its time it
is ([B2](../b-running/b2-lifecycle.md) `B2-R2`). Each line replaces the one
before, because only the newest says what the wait is waiting for now.

While a start the operator asked for runs, those lines are what the app shows. A
bar or a spinner of the app's own in their place would say that something is
happening, which the operator knew, and hide what, which is the only thing they
opened the screen to learn.

### Images can be fetched ahead of a start

A start fetches whatever images it is missing before it can start anything, and
on a slow line that is the longest part of it. Fetching them ahead of the start
lets the operator choose when that happens, so the app offers it on its own
(`B2-R12`). What it came to is the stack's answer to a lifecycle command.

Before it runs, the app says that it may take long and may use a lot of the line.
It gives no figure for either: nothing the stack says bounds a fetch, and
`B2-R16`'s answer for a pull over an unknown connection is that it is
open-ended.

### An update is a decision, not a number

Whether the stack is current is an answer, and the app opens on it the way it
opens on everything else here ([E1](../e-maintenance/e1-stack-updates.md)). An
operator holding a phone is not comparing version strings; they are deciding
whether tonight is the night.

So what is offered is what the decision needs. That a release is user-facing is
the distinction that matters on this surface — a change somebody in the house
will notice is a different decision from a patch nobody will — and a release
that has been withdrawn is not an update at all. Applying one asks first, and
says which services it would change, because an update of eight services and an
update of one are different evenings.

**Undoing is part of the offer, and the two ways of undoing are not
interchangeable.** A rollback puts the previous version back; a restore puts
back what was there ([E4](../e-maintenance/e4-rollback.md)). Which one is
available is the stack's answer per service, and an app that flattened them into
*undo* would be promising a thing it cannot tell it has. Where the stack named
neither, nothing is offered — an undo that is not there is worse than none,
because it is what somebody agreed to the update on the strength of.

**What was read is what is agreed to.** Applying an update, and restarting
what the operator asked about, carry back the offer the stack answered with
when the operator read what each would do ([web API](../../../20-architecture/contracts/web-api.md)).
Between reading and agreeing a release can arrive or a service can change, and
an agreement that named nothing would be spent on whatever stands by then. The
stack refuses an offer that has moved, and the app reads it again and offers
what it says now, as it does for a repair.

Afterwards, each service says how it ended, and *not fetched*, *not started* and
*not reached* are three different evenings too: one is a network, one is the
service, one is the machine. A single *failed* would send an operator looking in
the wrong place.

### A part that moves in place is its own change

A release can run a part of the stack as a plugin where this machine still runs
it as the stack's own service. Moving it in place keeps its container, its
configuration, its data and its credentials, and a confirmed update is what
takes it ([F14](../f-extensibility/f14-every-part-is-a-plugin.md) `F14-R29`,
`ARCH-R299`). That changes what answers for the part, not only its version, so
the confirmation names each move on its own: the stack's own service, and the
plugin that would take its place.

Afterwards each move says how it ended: taken, or not taken and why, in the
stack's words. A move not taken leaves the service running as it was, which is
not the same as a service the update failed.

A start takes no move. Where moves are on offer, what a start came to names
each the same way and says that an update takes it, so an operator who only
started the stack does not read the part as already moved.

One of lemonfiber's own guards is moved onto its plugin by the first act that
writes the stack and leaves it running, for good and with no yes of its own
(`ARCH-R299`). Wherever an act's rehearsal or account names such a move, the app
names each the same way, says it takes no yes and is not undone, and names a guard
the act could not move as still on offer, with the stack's reason.

A plugin that is installed already, from an earlier release's copy, takes no
service's place: an update brings it from its version to this release's copy
(`ARCH-R1002`). The app says so wherever it names one, in the confirmation, in
what the update came to, after a start, and for a guard.

### What a start or an update left as it was

A start can leave something running that is not as the stack is written: a service
outside its fence (`ARCH-R1005`), a container of a service the stack no longer has
(`ARCH-R1006`), or live TV in a browser gone because the pass service was taken
away. An update can leave services stopped: one it started only to prove it, and
one the stack holds back. The app names each with what came of the act (`N2-R44`),
since nothing else on that screen says it.

### A start can offer to install a part

A start on a machine that has never run a part the bundle installs offers to
install that part's plugin from this build, offline, before anything of the form
is written (`ARCH-R298`). The start's rehearsal names each install it offers, by
the plugin, with the stack's reason where its install could not be read, and a
start sent with no yes writes and starts nothing and says the same. The
start's one yes carries its offer back and installs them all. Where the stack
takes no such agreement for a start over the web API, the app offers no yes for a
start that names an install and says it is agreed at the terminal; a start naming
an install that could not be read offers no yes either, and says why.

### A privileged shape is approved on its own

Where a start, a switch or an update would have a service take a privileged shape,
the egress guard's or `render`, its rehearsal names each such service and what the
shape gives (`ARCH-R475`). The operator approves each apart from the offer, as a
plugin's install asks it (`N25-R11`): agreeing to the offer approves none of them.
A start whose install was not approved is refused, and a move that was not approved
stays on offer, each saying which service and why it needs the shape (`N2-R43`).

### A start says which services run without the render devices

A service taking `render` is written with the host's render devices and the group
that owns them, which the stack asks the engine for on every start that writes it
(`ARCH-R237`). Where the host answers no group, or the stack could not ask, the
service is written without them and runs with no hardware transcoding. What a
start came to names each such service, with the stack's reason the group was not
asked or not kept, so the operator knows why playback converts in software.

### The things that go wrong while nobody is watching

Downloads that are stuck ([C7](../c-trust/c7-queue-health.md)), a provider out of
allowance or refusing a login ([C8](../c-trust/c8-provider-health.md)), a disk
filling ([D5](../d-content/d5-disk-space.md)), a tunnel that is up with no
forwarded port ([C2](../c-trust/c2-vpn-verification.md)). These are the ones
worth carrying in a pocket, because each is invisible until something the
household wanted does not arrive.

### Logs are readable, not tailed

A phone is a bad terminal. Logs are offered as a bounded, searchable read for a
named service ([B4](../b-running/b4-logs.md)) rather than as an endless stream,
and the app says it is showing a window rather than everything.

### Requests waiting on the operator

A household member's request that needs a decision is surfaced here, with enough
to decide on ([D7](../d-content/d7-approval-quotas.md)). Approving from a phone
is the case this whole surface justifies itself with.

### What the household is playing now

The operator can see every session the media server is playing: who is watching,
the title or the series, season and episode, on which device, and whether it is
paused. The list follows the stack's `playing` event, so it stays current without
the operator asking, says so plainly when nothing is playing, and says when it
last heard where the stream has stopped. It is the operator's: a member is never
shown it, nor anybody else's session.

### A service that runs on a schedule

Some services run to completion at the times their setting names, and stop until
the next one ([ARCH-R431](../../../20-architecture/contracts/plugin-manifest.md)).
Between runs such a service is not running, and that is neither stopped nor
broken. The operator sees each one the stack reports: how its last run ended, when
it started and ended, whether a run is going now, how many times fell due while a
run was still going, and whether this machine's scheduler holds its job. A run
that failed shows its exit code and the last lines it wrote, as the stack hands
them with every credential withheld. One that has not run yet says so, and is
neither a success nor a failure. None of it reaches a member.

The operator can run one now rather than wait for its next time
([ARCH-R443](../../../20-architecture/contracts/plugin-manifest.md)). The app asks
once, naming the service, and then shows what the stack answered: how the run
ended, or why nothing ran, such as a run of it still going.

### What it does not do

Nothing here edits a credential's value, but for the operator's own administrator of a
service (`N25-R52`). The app can report that a credential is refused and offer the
reconciliation lemonfiber already has; it is not a place to type a provider password
into over a LAN.

### Seeing what the household sees

The operator runs everything a member uses, so the operator can open the member's
application as a member would meet it: the household's default access and
allowance, in the member theme, marked as a preview. It is nobody in particular.
A named member's requests and what they watched stay theirs.
It opens from *View as member* in the operator's menu
([N28](n28-finding-your-way.md)).

The preview is read only. Asking for something from it would be a real request
made under the operator, so the control that asks is drawn and cannot be used,
and a note beside it says a preview cannot ask.

## States

| State | Meaning |
|-------|---------|
| Healthy | Nothing is wrong. The app says so plainly rather than showing an empty list. |
| Degraded | Something is wrong and the stack is serving. Findings are listed worst first. |
| Broken | Something is wrong and the stack is not serving. |
| Unknown | Checks could not be run or could not answer. Never reported as healthy. |
| Repairing | A confirmed repair is running. Progress is shown; the screen does not claim completion until the core reports it. |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| A repair is offered and the stack becomes unreachable before it is confirmed | The confirmation is refused rather than queued. A repair the operator agreed to against one reading must not run against a different one. |
| A finding's repair needs a service the app cannot reach | Reported as the core reports it, rather than offered and failed. |
| Two repairs are offered for one finding | Both are shown with what each does. The app does not choose. |
| A disruptive check is available | It is offered only with what it disturbs and for how long stated first. |
| The verdict is unknown because the engine is down | Reported as the engine being down, which is a different remedy from a check that failed. |
| A log window is requested for a service that is not running | The absence is stated; an empty window is not shown as though the service were quiet. |
| Something is running on the machine that the stack does not declare | Named and shown apart from the stack's own services, with no verb offered against it. The app did not start it and cannot say what it is for. |
| An update would make a change that cannot be undone | Said in the confirmation, against the service it is true of, before the operator agrees. Undoing the update afterwards will not put this back. |
| A move in place an update tried was not taken | The service keeps running as the stack's own, and the outcome says why against that service and plugin. The move is not reported as a service the update failed. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **N2-R1** | The app MUST open on the overall verdict, and MUST render `unknown` as its own answer rather than as healthy or as an absence. |
| **N2-R2** | Findings MUST be ordered by severity, worst first. |
| **N2-R3** | Every finding shown MUST carry its plain-language meaning and its remedy, in the words the core produced. Its code MUST be available from it and MUST NOT lead (`G4-R4`): a finding about a service MUST carry its code to the log view it opens, and a finding about the machine MUST carry it in the detail at the foot of the finding. |
| **N2-R4** | Where the core offers a repair, the app MUST offer it, and MUST state what it does, what else it affects, and whether it can be undone, before asking for confirmation. |
| **N2-R5** | A repair MUST NOT be carried out without an explicit confirmation distinct from the act of viewing the finding. |
| **N2-R6** | A repair confirmed against one reading MUST NOT be carried out if the reading has changed; the app MUST refuse and re-offer. |
| **N2-R7** | The app MUST offer start, stop and restart by form and by service. |
| **N2-R8** | A disruptive action MUST state what it disturbs, and MUST state the bound on the disturbance the stack reported or that the stack reported none (`B2-R16`), before it is confirmed. The app MUST NOT estimate a duration of its own. |
| **N2-R9** | Stuck downloads, provider health, disk pressure and VPN verification MUST each be reachable. |
| **N2-R10** | Logs MUST be offered as a bounded, searchable read, MUST name the service, and MUST state that the view is a window rather than the whole. |
| **N2-R11** | Requests awaiting a decision MUST be surfaced with enough to decide on, and MUST be approvable and refusable from the app. |
| **N2-R12** | The app MUST NOT offer to set or change a credential's value, a secret a service waits for (`N25-R41`) and the operator's own administrator of a service (`N25-R52`) excepted. |
| **N2-R13** | A reading older than the current session MUST carry its age wherever it is shown, including on the opening verdict. |
| **N2-R14** | Where the contract does not carry something a requirement here asks the app to state, the app MUST NOT substitute a value of its own; the gap MUST be raised against the contract (`N1-R17`) and the requirement MUST be answered there. |
| **N2-R15** | The app MUST report where the stack stands on updates — current, with updates available, or how the last update ended — as the stack reported it ([E1](../e-maintenance/e1-stack-updates.md)), and MUST NOT derive that answer by comparing version strings of its own. Whether the release notes match the running build is a separate fact (`N14-R7`) and MUST NOT be reported as the stack's standing. |
| **N2-R16** | Where an update is pending, the app MUST distinguish a release the household will notice from one it will not, and MUST NOT present a withdrawn release as an update. |
| **N2-R17** | Applying an update MUST be confirmed before it runs, and the confirmation MUST name the services it would change. |
| **N2-R18** | The app MUST report how an applied update ended for each service, and MUST distinguish *updated*, *not fetched*, *not started* and *not reached* from one another rather than reporting a single failure. |
| **N2-R19** | Where an update can be undone, the app MUST say which way it can be undone — a rollback and a restore are not one offer — and MUST NOT offer undoing where the stack named neither. |
| **N2-R20** | The app MUST NOT apply an update the stack did not report as pending, and MUST NOT offer to apply one where the stack reported the version in use is current. |
| **N2-R21** | Where the stack reports containers running on the machine that its own configuration does not declare, the app MUST make them reachable, MUST name each and state what it is running, and MUST NOT present one as part of the stack or offer a verb against it. |
| **N2-R22** | Where the stack reports that a change an update would make cannot be undone, the confirmation MUST say so before it is agreed to, and MUST name the services it is true of. |
| **N2-R23** | While a start the operator asked for runs, the app MUST show what the stack says it is waiting for, from the `start` lines on the event stream, and MUST NOT put a progress indicator of its own in their place (`B2-R2`). |
| **N2-R24** | The app MUST offer fetching a form's images ahead of starting it, and before the fetch runs MUST say that it may take long and may use a lot of the line, without putting a duration or a size of its own on either (`B2-R12`, `B2-R16`, `N2-R8`). What the fetch came to MUST be shown from the stack's answer. |
| **N2-R25** | The operator MUST be able to open the member's application as a member with the household's default access and allowance would see it, drawn in the member theme from what the core answers for such a member (`D6-R20`). It MUST be marked as a preview on every screen, and MUST NOT show a named member's requests, allowance or watch history. |
| **N2-R26** | The member's application opened as a preview (`N2-R25`) MUST NOT send any request, allowance spend or other change to the stack. A control that would do so on a member's own session MUST be drawn and MUST NOT be usable, with a note saying a preview cannot do it. |
| **N2-R27** | A confirmed update and a confirmed restart MUST carry back the offer the stack answered with when the operator was shown what each would do (`ARCH-R164`). Where the stack refuses the agreement because that offer has moved, the app MUST NOT report it as a failure, MUST read again what the action would do, and MUST offer that for a fresh agreement, as for a repair (`N2-R6`, `ARCH-R142`). |
| **N2-R28** | The operator MUST be able to see what the household is playing now. It MUST list every session the media server reports. Each session MUST name the member, the title or the series, season and episode, the device, and whether it is paused. The list MUST be kept current from the stack's `playing` event without the operator asking again. It MUST say plainly when nothing is playing, and MUST say when it last heard where the stream has stopped. A member MUST NOT be shown this list or any other member's session. |
| **N2-R29** | The operator MUST be able to choose, for the whole household and for each member, what happens to what they ask for and how many requests a period allows, in the stack's words (`D7-R1`, `D7-R2`). The change MUST be rehearsed first and the rehearsal MUST show what would change, labelled as a rehearsal (`N6-R1`); only a separate act MUST apply it. Naming only a limit MUST leave the policy as it is, and naming only a policy MUST leave the limit as it is. It MUST be offered only on the operator's side. |
| **N2-R30** | Where the stack warns about a choice rather than a fault, the app MUST offer accepting it, and before it is accepted MUST show what the stack says the choice costs and MUST take an explicit confirmation distinct from viewing the finding (`N2-R5`). An accepted warning MUST stay readable as accepted and MUST NOT be presented as resolved (`G7-R14`). The app MUST NOT offer accepting a fault, or a warning the stack does not raise in that answer. It MUST be offered only on the operator's side. |
| **N2-R31** | Where the stack reports moves in place an update would take (`ARCH-R299`), the update's confirmation MUST name each one, the stack's own service and the plugin that would take its place, apart from the services the update would change (`N2-R17`), before it is agreed to. Where the stack names the version a plugin is updated from (`ARCH-R1002`), the confirmation MUST instead name it as an update from that version to this release's copy, never as taking a service's place, with each service the update moves to another version, a step the stack refuses with its reason, and, where the installed copy was withdrawn, why. |
| **N2-R32** | The app MUST report what became of each move in place an applied update tried, as taken or as not taken, and where one was not taken MUST state why in the stack's words. A move MUST NOT be reported as how a service took the update (`N2-R18`). A plugin updated, or not, MUST be reported the same way, as updated from its version to this release's copy or as staying at that version. |
| **N2-R33** | Where what a start came to names moves in place on offer (`ARCH-R299`), the app MUST name each one, the stack's own service and the plugin that would take its place, and MUST say that a start does not take it and an update does. A plugin named as behind (`ARCH-R1004`) MUST be named the same way, by the version it is installed at. |
| **N2-R34** | Where an act's rehearsal or account names one of lemonfiber's own guards moved onto its plugin (`ARCH-R299`), the app MUST name each, the stack's own service and the plugin that takes its place, and MUST say the move takes no yes of its own and is not undone; a guard the act could not move MUST be named as still on offer with the stack's reason. A guard updated from an installed copy (`ARCH-R1003`) MUST be named as updated from that version to this release's copy, never as taking a service's place. |
| **N2-R35** | Where a start's rehearsal, or what a start came to, names parts it would install from this build (`ARCH-R298`), the app MUST name each by its plugin and, where its install could not be read, give the stack's reason, and where the start wrote and started nothing for want of a yes, MUST say so. |
| **N2-R36** | A start's yes MUST carry back the offer its rehearsal named, and MUST NOT be offered where an install it names could not be read, the app saying why. Where the stack takes no offer for a start over the web API, the app MUST NOT offer a yes for a start whose rehearsal names an install, and MUST say it is agreed at the terminal. |
| **N2-R37** | Where what a start came to names services taking `render` that it wrote without the host's render devices, the app MUST name each, say it runs without hardware transcoding, and give the stack's reason the group owning those devices was not asked or not kept, in the stack's words (`ARCH-R237`). |
| **N2-R38** | The operator's list of what the household asked for and the news feed MUST name a request by the reference the core gives it, MUST send that reference unchanged to approve or decline it, and the news feed MUST list requests newest asked first, in the core's order. |
| **N2-R39** | The operator MUST be able to see each run-and-exit service the stack reports (`ARCH-R431`) by its name, with its health as the stack answers it, as not run yet, succeeded or failed; when its last run started and ended; whether a run of it is going now; how many times fell due while a run was still going; and whether this machine's scheduler holds its job. A failed run MUST show its exit code, or say it ended without one where the stack gives none, and the last lines of its log as the stack gives them. A service not run yet MUST NOT be shown as succeeded or as failed, and a service between runs MUST NOT be shown as stopped or broken. |
| **N2-R40** | A member MUST NOT be shown a run-and-exit service, any of its runs, its log or an offer to run it, and the operator's preview of the member's side (`N2-R25`) MUST NOT show them either. |
| **N2-R41** | The operator MUST be able to run a run-and-exit service now (`ARCH-R443`). The app MUST ask for one explicit confirmation naming the service before it sends `run` with `now`, and MUST then show what the stack answered: how the run ended, with its exit code and last lines where it failed (`N2-R39`), or, where nothing ran, the stack's reason in its own words. It MUST NOT show the service as run, or its health as changed, before the stack answers. |
| **N2-R42** | Before an action that takes `wait` is agreed to, the app MUST name each download still coming down inside what that action would stop, with how far along it is and the kind of client holding it, as the stack answers (`ARCH-R447`). These actions are a stop, by form or by service; an update; and a configuration change. The app MUST offer letting the downloads finish first, beside going ahead now, and going ahead MUST say that they will be interrupted (`A6-R11`). Going ahead with an update MUST be sent as `interrupt`, without which the stack refuses it (`E1-R12`). Where the stack names no download and no such client, the app MUST add nothing. Each client the stack names in `unread` MUST be named beside them, saying that it cannot be told whether anything is downloading there, with both choices offered as for a download. Where the stack cannot be asked, the app MUST say it could not find out and MUST still offer the action. Each session the stack names in `watching` MUST be named beside the downloads, saying that it will be cut off, and where the stack gives `watching_unread` the app MUST say that it cannot be told whether anybody is watching. |
| **N2-R43** | Where the rehearsal of a start, a switch or an update states `taking[]`, the app MUST show each service that takes a privileged shape with what the shape gives; the operator MUST approve each one apart from the offer, agreeing to the offer MUST approve none of them, and the yes MUST send `<shape>@<service>` in `approved` for exactly the services approved. A start whose install was not approved is refused and a move that was not approved stays on offer, and the app MUST say which service was not approved and why it needs the shape (`ARCH-R475`, `N25-R11`). |
| **N2-R44** | What a start or a restart came to MUST name each service the stack says it left running outside its fence, and MUST say what that means and that a start of the whole stack cures it (`ARCH-R1005`). What a start came to MUST name each container of a service the stack no longer has, with the command that removes it and whether it was cut off from its network, and MUST NOT offer to remove it (`ARCH-R1006`, `N2-R21`); and MUST say, in the stack's words, what the household misses where the start took the pass service away. It MUST name each service that waits for its guard, as not started yet, with that guard where the stack lists it among its services, and each guard whose services are held back by the waiting program alone (`ARCH-R1050`), with those services, as a remark and not as a fault. What an update came to MUST name each service it stopped again because it did not run before, and each it stopped for its backup and did not start again, with the stack's reason. Where the stack names none of these, the app MUST add nothing. It MUST be shown to the operator alone. |
| **N2-R45** | Where the stack refuses what the operator asked of it, or the work stops on a problem, the app MUST show the stack's own summary and what it means, what it names, and every remedy it gives, in the stack's order. It MUST NOT show one remedy as the only one where the stack gives more. |
| **N2-R46** | What a backup, an adoption or an uninstall came to MUST name each part the stack says its backup holds nothing of, and MUST say so where the stack says no backup was made (`E3-R21`). The app MUST NOT show either outcome as fully done. |
| **N2-R47** | Before an update of the stack is agreed to, the app MUST name each service the stack says it stops (`interrupts`), and MUST say that they stop while the backup is made where the stack says it makes one (`backs_up`). It MUST name, for each update of a plugin, the services that stop once more for it (`moves[].interrupts`), and MUST say that nothing answers at the household's names meanwhile where the stack names the service that answers at them (`proxy`). Where the stack names nothing, the app MUST add nothing. |
| **N2-R48** | Before a restore is agreed to, the app MUST show the date of the backup and each kind the stack says differs since it was made (`would.returns`, `E3-R24`), with whether it stays out or comes back, each name the stack gives with whether it was taken away or changed, or that the stack can't tell which, and the number where the stack keeps no names. Where the stack says it can't tell for a kind, the app MUST show that with the stack's reason, and MUST NOT show it as nothing changed. A kind the app has no word for MUST be shown with its names, and MUST NOT be left out. Where the backup holds the household's accounts, it MUST say how the stack will tell who left the household, whom lemonfiber removed since, what the stack can't tell with its reason, and that whoever joined since the backup was made has to be invited again (`would.household`, `E3-R25`). The yes MUST carry the agreement of exactly the listing that was shown; where the stack refuses it because that listing moved, the app MUST show the new one and ask again. The app MUST NOT offer the yes while it can't show the listing. Once the restore is done, the app MUST name each person kept out and whether they were removed or switched off (`kept_out`), and MUST offer, for each who was switched off, the step the stack names that switches the account on again, agreed to for one person at a time. Where that step also takes their password away, the app MUST say so before the yes, and that they get a new invitation. It MUST show the stack's command only where the app has no action of its own for it, and the stack's words alone where it names no command. Where it could not be told who left, the app MUST say so with the stack's reason (`household_untold`), and MUST NOT say that everybody who left was kept out. It MUST name each person who needs a new invitation (`invite_again`). Where the backup holds the household's accounts, the app MUST say before the yes that every member signs in with the password they had when the backup was made; once the restore is done, it MUST name each member the stack gives whose password of today no longer works (`older_password`, `E3-R28`), and MUST say that the media server may not remember every change. All of this MUST stay findable after that screen is closed, from the stack's own reading of the household (`E3-R25`), until the stack no longer names it. After a restore of the whole stack the app MUST show each command the stack names as going on as it was (`done.outdated`, `E3-R27`) with its command, and MUST say of the console (`ui`) that it has to be stopped and started again; it MUST NOT work that out itself. Where the restore set aside what a cut-off update of a plugin had kept (`set_aside`, `ARCH-R1010`), the app MUST name the plugin and the directory, and MUST say that nothing of that update is put back, that the directory can hold passwords, and that it may be deleted once it is not needed. What was set aside MUST be findable after the screen is closed, among what the stack's checks find, for as long as the stack reports it there. Where a media server the operator runs is connected, the app MUST name, before the yes to a restore of the whole stack and once it is done, each thing lemonfiber made at that server and leaves there, with why it stays, how it is removed by hand and whether it was found (`elsewhere`, `ARCH-R1104`). A member MUST NOT be shown any of this. |
| **N2-R49** | Where a stop, a switch of forms or an uninstall succeeded and the stack names scheduled runs that go on after it (`still_going`, `ARCH-R431`), the app MUST name each one beside what the act came to, and MUST show what ends it. It MUST show this as a remark: it MUST NOT show the act as failed or unfinished because of it, and MUST NOT leave it out because the act succeeded. After an uninstall it MUST be on the screen that says what the uninstall came to, since the stack may no longer answer after it. |
| **N2-R50** | Where the stack says an act succeeded but a step after it did not come through (`unsettled`, `F6-R20`), the app MUST name each such step beside what the act came to, with the stack's own reason and remedy, and MUST NOT show the act as fully done. It MUST NOT offer a way to try again that the stack did not name. Where the act failed and the stack names such steps, the failure MUST be shown first and as a failure, and each step apart from it, as left by what was done before it failed; it MUST NOT say that the act succeeded. |
| **N2-R51** | What a switch of forms came to MUST show everything the app shows of what a start came to, wherever the stack gives it on the switch's answer: what a start names under `N2-R33`, `N2-R37`, `N2-R44` and `N25-R49`, the ports that clash, the operator's own edits the stack found, and how the stack stands afterwards. It MUST show them in the same words and the same way as after a start, beside what the switch stopped, started and kept. Where the stack gives nothing of these, the app MUST add nothing. |
| **N2-R52** | Once a restore is done, the app MUST show what is left for the operator to do, beside what the restore came to, in the stack's words. It MUST name each service whose files came back as another user's (`stranded`, `A4-R15`), with the commands the stack gives, in the order it gives them, and MUST say that they come before the stack is started; what could not be read MUST be shown as not known, and MUST NOT be shown as fine. It MUST show each key that works again (`keys_again`) with the command that revokes it. It MUST name each key and each uncollected code that no longer opens anything, or of which the stack can't tell, with what gives a new one (`core_keys`, `core_keys_unread`, `claims_revoked`), and each file that no longer runs with the rights it had (`raised`). Each command MUST be exactly as the stack gives it, and one the operator can copy, one by one. The app MUST say that these commands are typed on the machine itself, not on the phone. While anything of `stranded` or `keys_again` is there, the app MUST NOT show the restore as fully done, and MUST NOT show it as failed. Where the stack names nothing of these, the app MUST add nothing. It MUST say where the services' files and the keys that work again can be found once that screen is closed: the files among what the stack's checks find (`storage.service-files`), and the keys in the list of keys, which does not say which of them came back. A member MUST NOT be shown any of this. |
| **N2-R53** | Before an update of the stack or of a plugin is agreed to, the app MUST say, for each part whose data the update changes, until when it can be undone and what is then set aside, or why it can't be and whether restoring the backup leads back, in the stack's words (`E1-R3`). Where the stack says nothing of this, the app MUST add nothing. |
| **N2-R54** | Where a restore waits for the yes to who comes back (`E3-R32`), the app MUST show every name in the same view as that yes, those that administer the media server first, and beside them each that comes back switched off, with why and the command that gives a new way in, and MUST send the offer of exactly the names it showed (`ARCH-R1071`). It MUST offer keeping somebody out beside each name that says `may_keep_out`, with a yes of its own, and MUST read the list and its offer again after it. It MUST say that nobody can sign in before the yes, and that the yes starts nothing, so the stack is started afterwards. It MUST NOT take this yes together with the one to the restore, and MUST show it until it is given, not only in the restore's own answer. A refusal MUST be shown with the stack's reason, and nothing of this MUST be shown to a member. |
| **N2-R55** | The app MUST let the operator, and nobody else, connect a media server they run themselves, let lemonfiber in to it, change its address and disconnect it, and MUST show how it stands as `GET /api/media-server` answers. It MUST NOT suggest, complete or build an address, and MUST show the SHA-256 of a certificate no public authority vouches for whole and in the comparable form of `N1-R51`, with a switch of its own, off, before it is sent as agreed to (`ARCH-R1065`). Before the yes to connecting, to another address and to disconnecting it MUST show everything the stack's offer names (`ARCH-R1054`, `ARCH-R1061`, `ARCH-R1063`), each service that stops or starts again with what is still downloading there, and, before connecting, that nobody can watch through the stack until the server lets lemonfiber in; the yes MUST name the server and carry the offer it was read under. Where connecting or disconnecting makes the request service start over, the app MUST say that its requests, the people it knows and the settings made in it by hand are forgotten, that everybody is invited again, and that a backup is made first; that MUST have a switch of its own, off, and neither MUST be offered until it is on. The app MUST show the code to approve, also as a QR code, with when it ends, and MUST show it again from what the stack answers where the operator left the app or closed it meanwhile. It MUST offer signing in with a name and a password only where the server offers no code; the password MUST NOT be kept on the phone, logged or shown again. Where the stack is still connecting, changing the address or disconnecting, the app MUST follow that and MUST NOT offer to start it again. Before disconnecting it MUST name each person lemonfiber made an account for, each staying unless the operator says otherwise, and where the server does not answer it MUST offer to try later or to forget the connection, naming what is then left there. Where a command has to run on another computer, the app MUST first name the kinds of computer it does not run on, and MUST send the operator to the web console on that computer for it, saying that the app goes on once that computer has called; it MUST NOT show, hand on or draw the command (`ARCH-R1067`, `ARCH-R1069`). The address the household opens MUST also be a QR code. The app MUST show each media folder of the stack with the path asked about at that server, the libraries there that read it, and whether that server sees it, as `folders` answers (`ARCH-R1098`): an empty folder as one that cannot be told yet, and one that was not asked about as that, neither as not seen. It MUST let the operator give the path that server knows the stack's media folder under. Where the stack answers `half-left` or `returning`, the app MUST show which it is and what is left there, MUST offer finishing the disconnection, and MUST offer forgetting the connection only in `half-left`; in `returning` it MUST also say that nobody can watch through the stack until it is done (`ARCH-R1108`). A refusal MUST be shown in the stack's words with what to do next. A household member MUST NOT be shown any of this. |
| **N2-R56** | What a start, a restart or a switch of forms came to MUST name, in the app, each service that did not stay up, in one of three ways: that it keeps restarting, that it failed and is not running, or that it had not yet stayed up when the wait for it ended, which MUST NOT be said as restarting or as failed. A way the app does not know MUST be shown as one it does not know. Beside each it MUST show what the stack says of the disk and the last lines the service wrote, where the stack gives them, as plain text and never as markup. Such an act MUST NOT be shown as succeeded (`B2-R26`). Wherever the app shows how the stack stands, it MUST name each disk the stack says is low, in the stack's order, with what the disk holds, where it is and how much is free, said as not read where the stack gives no figure (`D5-R8`). It MUST name each process `status` says may still run from an act that was stopped (`B6-R16`). Where the stack gives none of these, the app MUST add nothing. It MUST be shown to the operator alone. |
| **N2-R57** | Where the stack says of a privileged shape a plugin takes that the network of its guard cannot be kept closed (`ARCH-R1050`), the app MUST show that beside the approval of that shape, before the yes, for an install, an update, a move and each install a start or a switch offers. It MUST show the same where the stack says it of a choice of what fills a capability, in the reading before the yes and in what the choice came to, and wherever the app shows how the stack stands, for as long as the stack says it. It MUST show each as text, in the stack's own words, as a remark and not as a fault, and to the operator alone. Where the stack says nothing of it, the app MUST add nothing. |
| **N2-R58** | Where the stack says it, the app MUST show what an act costs beyond the act itself, in the reading before the yes where the stack answers one and in what the act came to. Of a choice of what fills a capability it MUST name each part that stops and each that starts, by what people call them. Of such a choice, a start, a restart and a switch of forms it MUST name each stopped service whose container is created again before it starts, and MUST say that what it stored stays; of one that still runs it MUST say that it has had no network since the service it runs inside stopped and that what it was doing is interrupted, and MUST NOT say that it did not answer. Of a start that names fewer forms it MUST show what lemonfiber then stops looking after, with the start that keeps it (`B1-R23`). Of every act that says it, it MUST show what became of the outside watcher's monitors, each one lost with its history or kept back among them (`K2-R15`). It MUST show the stack's sentences in the stack's own words, and all of this to the operator alone. Where the stack says nothing of it, the app MUST add nothing. |

## Notes

**What the contract carries for `N2-R23` and `N2-R24`.** Checked against the core's
`contract/web-api/`, its event stream and the actions its HTTP route
accepts.

| Row | Carried | Not carried |
|---|---|---|
| `N2-R23` | `start` lines on `GET /api/events`, each a bare sentence, carried as state so the newest replaces the one before | Which start a line belongs to. A line carries no job name, so where two starts run at once the app shows what the stack says without being able to say which start said it |
| `N2-R24` | The `pull` action, which takes `forms` and answers with a job; its outcome is `lifecycle`, with `action`, `command`, `plan` and `status` | **A bound for a fetch.** `status.disturbs` answers for starting, stopping, stopping after downloads, restarting and switching, and not for fetching, so `B2-R16`'s bound-or-open-ended is not on the wire for a pull. **Progress while it runs.** Nothing is said on the event stream while a pull runs; the lines `docker compose pull` prints are the command line's alone, under the `pull` kind, so `B2-R12`'s visible progress does not reach the app |

The gaps in bold are the contract's to close, and until they are `N2-R14` applies:
the app says what its rows require and substitutes no figure of its own.

## Related

- [N1](n1-companion-app.md) — connecting, and what the app may claim
- [C1](../c-trust/c1-diagnostics.md), [C3](../c-trust/c3-auto-remediation.md) — the findings and repairs rendered here
- [G7](../g-ux/g7-health-summary.md) — the verdict this opens on
- [G4](../g-ux/g4-error-model.md) — the words a problem is given
- [D7](../d-content/d7-approval-quotas.md) — the requests waiting
