# Contract: announce-driven grabbing

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of an announce
watcher, the filler of `release.announce`, how its channels, filters and held matches are read,
how an announce line is replayed without a grab, and how the wiring is proved against a real
line ([H2](../../10-functional/features/h-glue/h2-autobrr.md)). Its requirements are listed under
[Requirements](#requirements) below.

## Wiring it

`use_destinations` takes every download client and curator the watcher may deliver to, by name,
the protocol it speaks, host, port and credential, and a curator with the media it files, the
list replacing what the watcher holds; it takes `dry_run` and answers `unchanged`, `changed` or
`on-restart`, the last where the watcher takes it up only once it starts again, changing nothing
given `dry_run`. The core restarts the watcher where it answers `on-restart`, and settles it on every wiring pass, so the operator copies no credential between web
interfaces (`H2-R2`). Each tracker's announce key is the operator's, entered once as a secret
setting of the watcher's plugin, which the adapter writes into the watcher.

## The filters lemonfiber makes

`choices` answers what a filter can be made of: the trackers the watcher holds, the destinations
`use_destinations` gave it, and the resolutions, sources and codecs it knows. `use_filters` takes
every filter lemonfiber keeps, whole, and settles the watcher on them: one it does not hold is
made, one that differs is written over, and one lemonfiber made and no longer keeps is removed.
It knows its own by the id the core gives each, so a filter somebody made in the watcher's own
screen is never touched, whatever its name (`H2-R16`), but for one thing: giving such a filter
a limit in lemonfiber makes a copy that is lemonfiber's own, and `switch_original` switches the
original off, its content untouched. The original goes off before the copy works, and an undo takes
the copy away before the original works again, so a watcher that stops answering in between leaves
one of them grabbing or neither, never both (`ARCH-R1088`). It answers each as it left it, and one
made half way is left off.

A filter carries a name, whether it is on, its trackers, one destination, its cap, and what a
release has to be: words in its name and words not in it, titles, years, resolutions, sources,
codecs, groups wanted and not wanted, the smallest and largest size, categories, freeleech
alone, and the order it is asked in. It has no field for a program, a script, a web address or
a webhook. That is a boundary and not an omission: a watcher's right to write a filter can be a
right to run programs, as autobrr's is, so what the contract cannot say, lemonfiber cannot be
made to do (`ARCH-R1085`).

A plugin that declares only minor `0` of `release.announce@1` makes no filters. The core then refuses
to save, switch or remove one, saying the installed plugin does not do this yet and to update it,
and each screen shows that in place of the form (`ARCH-R1087`).

The core keeps the filters and hands them over when one is saved, on every wiring pass and at
each hourly wake, so what was changed in the watcher's own screen is put back (`ARCH-R1086`). The adapter looks
at its own filters every minute between those, since one changed there may no longer ask it.

## Holding a cap exactly

autobrr looks at a filter's count before it notes the grab it is about to make, and handles each
announcement apart from the others, so matches of one moment each see room. The adapter therefore
counts for the filters lemonfiber made. Each asks it before a grab, by one call the adapter itself
writes to its own fixed address on the stack's network, and nothing is grabbed without its yes.
The adapter gives the places out one at a time and keeps each before it says yes, so a restart
forgets none. A destination often turns a release down, a curator that does not want it above
all, so a place is given back once the watcher records that, and only then (`ARCH-R1090`).

## What it is watching

`channels` answers each announce channel the watcher is configured for, by its network and its
name, with the tracker it announces, `connected` or `disconnected`, and the instant it last
delivered a line, or none (`H2-R9`). `filters` answers each filter by name: whether it is
enabled, the destination it delivers to, its cap as grabs per window with the window's length,
or none, the grabs inside the window now, whether it holds at its cap, the instant it last
matched, or none, the id the core gave it where lemonfiber made it, and how many of its settings
the contract has no field for (`H2-R7`). `held` answers each match held, with its filter, its release, and
why: `capped`, or the destination that did not answer, with why (`H2-R13`). A watcher that
refuses a line at its filter's cap rather than holding it answers no match `capped`, and its cap
is read from `filters` alone. `unparsed` answers how many lines the watcher recorded as unparsed
and skipped since it started (`H2-R10`).
`destinations` answers each download destination's credential, `accepted` or `refused` with why,
by the name `use_destinations` gave it.

A filter that matched nothing over the silence window is `silent`, so a dead rule is seen
(`H2-R11`). The window is `LEMONFIBER_ANNOUNCE_SILENCE_DAYS`, seven days where none is recorded.

## Replaying a line

`reload` reads the filters again and answers those loaded. `replay` takes an announce line, the
tracker it was announced on and, optionally, one filter, and answers the decision the watcher
makes of it: the one filter that caught it, two catching it resolving to one (`H2-R12`), or for
each filter why it did not, or `unparsed`. It grabs nothing, ever: a replay is a question about
the filters, and a grab nobody watched arrive could breach a cap the line already counted
against (`H2-R7`, `H2-R8`). A watcher that cannot decide a line without grabbing it answers
`replay` `unsupported`.

## Proving it

`test_line` takes a tracker and runs a known announce line of it, one the watcher's own
definition of the tracker carries, through a filter of the test's own that wants that release,
grabbing nothing, and answers the line, the test's filter and the decision. It waits for no real
match and needs none of the operator's filters, so the core runs the proof by itself at the end of
every wiring pass, and again at each hourly wake while it does not hold. The core holds the proof
`working` only where the upstream answers, every destination is accepted, a tracker is set up and
each tracker's line is caught by the test's filter (`H2-R5`); anything short of that is
`unproven`, saying which, and never ready (`H2-R6`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R527** | `release.announce@1` MUST declare `channels`, `filters`, `held`, `unparsed` and `destinations` from minor `0`, beside `use_destinations` (`ARCH-R551`): `channels` answering each announce channel by its network and name, with the tracker it announces, `connected` or `disconnected`, and the instant it last delivered a line, or none; `filters` answering each filter by name, whether it is enabled, its destination, its cap as grabs per window with the window's length in seconds or none, the grabs inside the window now, whether it holds at its cap, the instant it last matched or none, and from minor `1` the watcher's own id for it, the id the core gave it where `use_filters` made it (`ARCH-R1084`), whether its cap holds exactly (`ARCH-R1090`), what it asks of a release as far as `use_filters` has a field for it, and how many settings it holds that `use_filters` has none for, by number and never by value; `held` answering each match held with its filter, its release, and `capped` where the watcher holds a match at its filter's cap, or the destination that did not answer with why, a watcher that refuses a line at its filter's cap rather than holding it answering no match `capped` and its cap read from `filters` alone; `unparsed` answering how many lines it recorded unparsed and skipped since it started; and `destinations` answering each download destination's credential, `accepted` or `refused` with why, by the name `use_destinations` gave it. |
| **ARCH-R528** | `release.announce@1` MUST declare `reload` and `replay` from minor `0` and `test_line` from minor `1`: `reload` reading the filters again and answering those loaded; `replay` taking an announce line, the tracker it was announced on and an optional filter, and answering the decision, the one filter that caught it, or for each filter why it did not, or `unparsed`, grabbing nothing and holding no cap against it, and answering `unsupported` where the watcher cannot decide a line without grabbing; and `test_line` taking a tracker and running a known announce line of it through a filter of the test's own that wants the release the line names, answering the line, that filter and the decision, or none where the watcher knows no line of that tracker, grabbing nothing, holding no cap against it, and leaving the operator's filters as they are. `last_matched` MUST leave `release.announce@1` without a new major (`ARCH-R211`). |
| **ARCH-R529** | The core MUST answer a filter `silent` where it is enabled and has matched nothing over the silence window, the days the operator records in `LEMONFIBER_ANNOUNCE_SILENCE_DAYS`, a whole number from 1 to 90, and seven where none is recorded, refusing a value outside that with a message naming the setting; a filter loaded less than a window ago MUST be judged from when it was loaded. |
| **ARCH-R530** | The core's proof of announce-driven grabbing MUST read `ready`, `destinations` and `channels`, ask `test_line` of each tracker the channels announce, and answer `working` only where the upstream answers, every destination is `accepted`, a tracker is set up and each tracker's line is caught by the test's filter; otherwise `unproven`, saying which did not hold, no tracker being set up included, and `unknown` where they could not be asked. A watcher that declares no minor `1` MUST be asked none of it and MUST read `unproven`, saying that it cannot be tested yet and which operation it does not declare. The core MUST run it by itself at the end of every wiring pass that is not a rehearsal, and at each hourly wake while it is not `working`, waiting for no real match. The automation's state MUST be `unproven` while the proof is not `working`, never `ready`; `disconnected` where no channel is connected; `degraded` where a channel is disconnected or a destination refused; `holding` where a filter holds at its cap; `watching` where a channel delivered a line in the last hour; and `ready` otherwise. |
| **ARCH-R531** | A filler whose watcher cannot decide a line without grabbing MUST answer `replay` and `test_line` from a decider beside it: a second instance of the watcher holding no download destination and reaching nothing outside the stack, its announce network kept enabled and unreachable so it never opens a second connection to a tracker, holding the operator's indexers and filters mirrored in the plugin's own state with every filter's actions replaced by one call back to the adapter naming the filter. The replay MUST be bounded in time, a line no filter called back for within the bound answering that no filter caught it; and a test MUST prove that a line a filter matches reaches no download client. |
| **ARCH-R1133** | Where a watcher already holds a download client under a name `use_destinations` hands it (`ARCH-R551`) that its adapter did not add, the adapter MUST take it over where there is exactly one and its kind, address, port and account are exactly those it is handed. Whether it is reached over TLS is part of its address. Where there are two or more, or any of the four differs, it MUST refuse as it does otherwise, naming each. One that is switched off MUST be refused, saying which client it is, that it is switched off, and the two ways on: switch it on, or rename it so that lemonfiber makes its own. On one it takes over it MUST write what it is handed and nothing else. Its record MUST say that the client was taken over: where lemonfiber lets go of that destination later, the client MUST stay and MUST be named, since somebody may have made it by hand. Where two clients have that name then, neither MAY be removed. From minor `1` `destinations` MUST answer each one left there as `left`, and lemonfiber MUST show it with how to remove it where nobody uses it. The report of an undo of the adapter MUST name each destination added since the update, that the older adapter may refuse it, and what to remove in the watcher. |
| **ARCH-R1084** | `release.announce@1` MUST declare `choices`, `use_filters` and `switch_original` from minor `1`. `choices` MUST answer the trackers the watcher holds, each destination by the name `use_destinations` gave it, a curator told from a download client, and the resolutions, sources and codecs it knows. `use_filters` MUST take every filter the core keeps, each with the id the core gave it, its name, whether it is on, one or more trackers, one destination, its cap as grabs per `hour`, `day` or `week`, and, each optional, words its release name holds or does not hold, titles, years, resolutions, sources, codecs, groups wanted and not wanted, smallest and largest size in bytes, categories, whether it takes freeleech alone, and its priority. It MUST require the cap, take `dry_run`, and settle the watcher on exactly those of the filters it made: making, writing over whole or removing each, a new one switched on only once it is stored whole. It MUST count a cap over the last hour, day or week and not from a calendar's start, and MUST answer each filter `unchanged`, `made`, `put-back`, `removed`, or `refused` with why. `switch_original` MUST take the watcher's own id of one filter it did not make, whether that is to be on, and the id the core gave the filter made from it, MUST change nothing of it but that, and MUST answer whether it is there and whether it is on, refusing a filter the adapter made. |
| **ARCH-R1085** | `use_filters` MUST refuse a field it does not know, and neither it nor any other operation of `release.announce@1` MUST have a field for a program, a script, a web address, a webhook, a path or a setting of the watcher's own passed on as written. An adapter MUST write into the watcher only what a filter's own fields say, the one delivery to its destination and the one call of `ARCH-R1090`, MUST take out of a filter it made every other action and outside check, and MUST NOT write to, switch or remove a filter it did not make, save its on and off by `switch_original` (`ARCH-R1084`). Nothing the operator gives MUST reach a field the watcher expands a template in. Tests MUST prove against the pinned watcher that an original taken over holds byte for byte what it held but for being off, and that undoing the take-over switches it on again. The time of its last change, which the watcher itself writes whenever a filter is switched, MAY differ too, and the test MUST name being on or off and that time as the only two things that do. Tests MUST also prove that a filter it writes carries exactly that one call and no program, script or other address, and that one of its filters found carrying any other is put back. The key it writes with MUST be held in its memory alone, MUST be made with no right beyond what the contract's operations use, and MUST be deleted from the watcher when the adapter stops and at its next start where it could not be; removing the plugin MUST stop the adapter while the watcher still answers. |
| **ARCH-R1086** | The core MUST keep the filters the operator makes in its own configuration directory, MUST journal every change to one (`E4-R1`) so that none stands without its entry, whatever fails or ends between the two, and MUST hand them to the filler of `release.announce` with `use_filters` once one is saved, switched, removed or put back by an undo, on every wiring pass and at each hourly wake. Where the filler answers `put-back`, the core MUST say on the next read which filter was put back and when. The filters MUST stay kept where the filler is removed, and MUST be handed to the one that fills the capability next. |
| **ARCH-R1087** | Before it keeps a filter, the core MUST refuse, changing nothing: one without a cap (`ANNOUNCE.NO_FILTER_LIMIT`), or with one that is not a whole number from 1 per `hour`, `day` or `week` (`ANNOUNCE.BAD_LIMIT`); one with no name or a name over 100 characters, no tracker, more than 50 values in one list, a value over 100 characters, a name or a value holding a character no surface shows, a filter more than the 200 the core keeps, a smallest size above its largest, or a value `choices` does not hold, naming the field (`ANNOUNCE.BAD_FILTER`); a name drawn like one another filter holds, but for the original it was made from (`ARCH-R1088`), or like the test's filter's (`ANNOUNCE.FILTER_NAME_TAKEN`); a tracker or a destination the watcher does not hold, naming it (`ANNOUNCE.NO_SUCH_TRACKER`, `ANNOUNCE.NO_SUCH_DESTINATION`); one whose revision is no longer the one the caller gives (`ANNOUNCE.FILTER_CHANGED`), a switch and a removal included; any filter saved or switched on, or named that the core does not keep, while the watcher cannot be asked what it holds (`ANNOUNCE.WATCHER_UNANSWERED`); and a new one where the machine supplies no randomness to make its id of (`ANNOUNCE.NO_FILTER_ID`), never keeping it under a weaker id. Where the installed plugin declares a minor below `use_filters`', the core MUST refuse a save, a switch and a removal, changing nothing, with the one refusal every capability gives for what the installed plugin does not do yet (`ARCH-R1091`), naming the plugin and saying to update it, and each screen MUST show that in place of the form. A filter the core keeps MUST be switched off or removed whether or not the watcher answers, and MUST be answered and read as not handed over until it is. An undo MUST be refused where it would leave two filters whose names are drawn alike. A filter that asks nothing of a release beyond its tracker, a word any text matches included, MUST be kept with a warning that it takes everything announced there. |
| **ARCH-R1088** | Saving a filter lemonfiber did not make MUST make a copy that is lemonfiber's own, only on the operator's own act and with a cap as any filter, and MUST switch the original off with `switch_original` and change nothing else of it. Before the operator's yes the core MUST answer, changing nothing, that the original is switched off and stays in the watcher's own screen, and how many of its settings do not come along. The filter kept, its journal entry and what is answered of it MUST name the original, by the watcher's own id, its name and whether it was on, on every later change too; and an original a kept filter was made from MUST be refused a second time with `ANNOUNCE.ALREADY_TAKEN_OVER`. lemonfiber MUST never have both grab: the copy MUST be handed over only once the watcher answered that the original is off, and an undo MUST remove the copy, and switch the original on again where it was on only once the watcher answered that the copy is gone. A step the watcher did not answer MUST be taken again on every wiring pass and at each hourly wake until it is done, what is still to be done being kept and said wherever the filter is read. Once done, neither step MUST be taken again: an original that is gone, or that somebody switched on again, MUST be said on the next pass and left as it is. Switching or removing a filter lemonfiber did not make MUST be refused with `ANNOUNCE.NOT_OURS`. |
| **ARCH-R1090** | The cap of a filter `use_filters` made MUST hold exactly. Where the watcher's own count can be passed by matches of the same moment, the adapter MUST count: each such filter MUST carry one call to the adapter before a grab, which the adapter writes itself, to its own fixed address on the stack's network with a token minted for the plugin, and which nothing the operator or the core gives can change. Each MUST carry the watcher's own cap beside it, and the adapter MUST look at the filters it made at least once a minute and put back one that no longer is as it wrote it. The watcher MUST be set to grab nothing where the call is refused, fails or is not answered, and the adapter MUST answer no where it cannot decide within its bound, cannot keep the count, or does not know the filter. It MUST decide the calls of one filter one at a time, MUST keep each place given before it answers yes, so the count survives a restart, MUST count anew from the watcher's own log where nothing is kept, and MUST give a place back only where that log says the destination turned the release down. A test MUST prove against the pinned watcher that of 20 matches at once under a cap of 1 exactly one is grabbed, and none while the adapter does not run. While the adapter does not answer, `GET /api/announce` MUST answer each filter the core keeps as `held` for that reason and the proof MUST NOT be `working`, saying that nothing is grabbed through them. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H2](../../10-functional/features/h-glue/h2-autobrr.md) — announce-driven grabbing
- [The web API's automations](web-api-the-automations.md) — the read and the actions that serve it
