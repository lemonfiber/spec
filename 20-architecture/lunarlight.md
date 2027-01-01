# Lunarlight

**Status:** Accepted

Which of lemonfiber's code is Lunarlight's to hold, how it moves there, and what may
change for an operator when it does.

**Satisfies:** [P3](../00-overview/vision.md#p3--the-tool-proves-things-rather-than-assuming-them),
[ADR-0070](../00-overview/decisions/0070-code-that-is-not-about-a-media-stack-comes-from-lunarlight.md),
[ADR-0071](../00-overview/decisions/0071-one-generator-reads-openapi-for-every-sdk.md)

---

## What it is

[Lunarlight](https://github.com/nightworksio/lunarlight) is a kit of general components
by the same maintainer, in another organisation, under `MIT OR Apache-2.0`. lemonfiber takes
code from it, and its own licence stays what it is. Lunarlight never takes code from
lemonfiber's repositories and never names one.

Code belongs there when nothing in it is about a media stack: reading a cron line,
withholding a credential, writing a file whole, checking a certificate. What a quality
profile is, or how a curator is asked for its queue, stays here.

A part moves as soon as Lunarlight holds what it needs, in whichever version is being built.
`0.25.0` is the version by which every part has moved, between the last one that adds
features and [`1.0.0`](../70-operations/staging.md#what-a-version-number-means).

## What moves

Each row moves on its own. A row that waits moves once the commit of Lunarlight this
project pins holds what it waits for, or once what it waits for here is done. What each row
waits for was last read at Lunarlight's `e700bae671d04028dd98ce810e8befb797e4797d`, and for
Web Push, invisible characters and the `Host` and `Origin` guard at its
`3a4e75ec4591042bea97911ae6e676106ceedb0a`.

| What lemonfiber holds today | Lunarlight component | Waits for |
|---|---|---|
| Withholding credentials in text | `secret` | |
| Registry signature and provenance reads | `oci` | |
| The `.env` editor | `config` | |
| The contract stability check | `schema` | |
| Certificate pins, in the core, the decline service and the request gate | `egress` | |
| Cron lines and quiet hours | `schedule` | |
| Web Push | `webpush` | |
| Event streams: the core's writer, and the readers in `sdk-rust` and `sdk-ts` | `sse` | |
| Token hashes, comparisons in constant time, and the types that hide a secret when printed | `secret`, `token` | |
| Password hashes | `crypto` | |
| Sealing the sidecar's passes, and sessions | `crypto`, `session` | Proof here that what is sealed today still opens |
| Retry waits, plurals, "did you mean" | `problem`, `named` | |
| Invisible characters | `shown` | For the check of a plugin's text: the characters Unicode calls default-ignorable that are no format characters, such as the Hangul fillers |
| recyclarr's include reader, Plex's XML, the mark on a file lemonfiber wrote, bearer challenges, JSON Schema checks in tests | `yaml`, `xml`, `config`, `http`, `schema` | |
| The outbound HTTP client and its retries | `egress`, `http`, `pace` | The ports |
| Which addresses may be reached | `egress` | |
| The proxies that let a service out to named hosts | `egress` | |
| The web API's `Host` and `Origin` guard | `http` | A choice that admits `127.0.0.1` and `[::1]` alone on loopback, and always wants the port |
| The door's normal form of a target | `http` | |
| Device keys and the authenticator metadata | `webauthn` | The ports |
| Certificates | `crypto` | |
| The support bundle's redactor | `redact` | |
| The scrub of a recording | `redact` | A replacement chosen for each value, and a least length the caller chooses |
| Showing text that may hold control bytes | `shown` | |
| Sending a notification | `chat` | Reading Gotify's history; the ports |
| Rewriting recyclarr's and configarr's YAML | `yaml` | |
| Reading a secret from a file | `config` | |
| Writing files whole and confined, and the lifecycle lock | `files`, `claim` | The ports |
| Scratch directories in tests | `testkit` | Shared holders and a sweep of stale ones |
| The web server's frame, the plugin adapter's process, and replay by `Idempotency-Key` | `moth` | The ports |
| The contract generator and the four SDK generators | `moth-contract`, `codegen` | Proof here that it reads the core's OpenAPI document |
| This repository's scripts that read registries, versions and pins | `ask` | |
| The Prometheus reader and PromQL | `exposition`, `promql` | |
| Keyless Sigstore verification | `sigstore`, `tuf` | The ports |
| Installing a service under systemd, launchd or Task Scheduler | `daemon` | The ports |
| Wrapping text to a terminal | `shown` | |

## What stays

The doctor, the flat files state is kept in, the command line and the terminal interface,
jobs, the recording format, the wording the web and companion surfaces show, the error
model, and the PHP and Python SDKs' stream readers. The web API's contract is made from the
error model's own types, so another's would change the contract (`ARCH-R968`). Taking Lunarlight's reader would make everyone who
installs either SDK install a native extension with it, so each keeps its own and runs
Lunarlight's test vectors against it.

## What an SDK's event-stream reader changes

Every SDK's event-stream reader comes to read a stream as the HTML standard's sections
"Parsing an event stream" and "Interpreting an event stream" say, and as every case of
Lunarlight's `vectors/sse/parse` expects: `sdk-php` and `sdk-python` by changing their own
readers, `sdk-rust` and `sdk-ts` by taking Lunarlight's `sse`. Where a reader read it
otherwise, a caller of that SDK sees the difference this table lists, and nothing else.

| What the stream holds | What the reader does |
|---|---|
| An event with no `id` field | It carries the id the last `id` field set, in this event or any before it |
| An `id` field with no value | It clears the id, so the events after it carry none |
| An `id` field holding NUL | It is ignored, and the id before it stays |
| An `event` field with no value | The event is named `message` |
| A byte order mark | One, as the stream's first three bytes, is dropped; any other is read as text |
| A carriage return | It ends its line at once, the stream's last byte included; a line feed right after it is the same line end |
| Bytes that are not UTF-8 | Each sequence is read as U+FFFD, as the standard's decoder reads it |
| A `retry` field | Its value, ASCII digits alone and at most 2⁵³ − 1, is the reconnection time in milliseconds; any other value is ignored |
| A blank line | The id the events carry becomes the id to resume from, where a `Last-Event-ID` header can carry it: no control character, no space or tab at either end, and nothing past ASCII. Otherwise the last id a header could carry stays the one resumed from, and the events still carry the id the stream set |
| A line, an event's data, or both with the line being read, past a limit | The stream is refused at the byte that passes it, with an error naming which of the three limits it passed |

Three limits are counted in bytes of the stream: a line, its end not counted; an event's data,
its lines joined with `\n`; and what is held at once, the line being read and the data and name
of the event being gathered. A caller resuming from an id a `Last-Event-ID` header cannot carry
is refused before the stream is read.

## What may change for an operator

A move changes nothing an operator sees, except what this table lists. A difference found
while moving is a defect, or it is added here before the move lands.

| Setting | Before | After | What the operator is told |
|---|---|---|---|
| A cron line whose day of the month or day of the week is a step from a star, such as `0 0 */2 * 1` | The two day fields widen each other: odd days, and Mondays | They narrow each other, as Vixie cron reads them: Mondays that are odd days | A doctor finding (`ARCH-R969`) |
| A cron line that can never fire, such as one naming 30 February | Accepted, and never runs | Refused where it is set | A doctor finding (`ARCH-R969`) |
| Quiet hours that end inside the hour the clock repeats in autumn | Held again as the clock repeats the hour | Over once the end first passes | Nothing; it is one hour a year |
| A bandwidth limit written in `MB`, `GB` or `TB` | Refused | Read as powers of 1000, as SI has them; `MiB` and a bare `M` stay powers of 1024 | Nothing; no saved limit changes meaning (`ARCH-R970`) |
| A line of the environment file opening with `export` | Kept as it is and not read | Read as a setting | Nothing; lemonfiber writes no such line |
| A form named in another case, such as `TV` | Each capital counts as a slip, so the forms are listed | Case is not counted, so `tv` is suggested | Nothing; the suggestion is the better one |
| A mistyped form as near to two others | The shorter is suggested | The one the typed name begins is, where there is one; else the shorter | Nothing |
| A push endpoint whose address carries a login or is longer than 2048 bytes | Registered, and woken | Refused where it is registered; one already kept is no longer woken | Its delivery's failure says why, and that the phone registers again |
| A panel's query, or a renderer's | Read as the core's own PromQL read it | Read as [the query language](contracts/capability-contracts-metrics.md#the-query-language) says: more of Prometheus' language is answered, and a query past its bounds is refused | The refusal names the place in the query and why |

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R964** | A repository that takes code from Lunarlight MUST pin it by one full commit, the same for every crate and package it takes, until Lunarlight publishes a release that holds them. CI MUST fail where a dependency on it names a branch, a tag or a second commit. |
| **ARCH-R965** | Each row of [what moves](#what-moves) MUST land in pull requests of its own, with the tests of the behaviour it replaces passing and their assertions unchanged, except an assertion of a difference this page lists for [an operator](#what-may-change-for-an-operator) or for [a caller of an SDK's event-stream reader](#what-an-sdks-event-stream-reader-changes). A test of the replaced code's own internals goes with that code. |
| **ARCH-R966** | Once a row has moved, no lemonfiber repository may hold its own implementation of it, and a dependency only that implementation used MUST be gone. A test MUST fail where such a dependency comes back. |
| **ARCH-R967** | The core's ports for HTTP, the clock, randomness and files MUST be Lunarlight's, and the crates that define or implement them MUST NOT depend on `async-trait`. |
| **ARCH-R968** | A move MUST NOT change the web API's contract, the `--json` output, an exit code, an error code, or the text shown in place of a withheld value. The comparison with the last release's contract MUST report no change a move made. |
| **ARCH-R969** | After the update that changes how a cron line is read, the doctor MUST name every saved schedule that fires at other times than before or never fires, with the setting, when it fired before and when it fires now, until the operator saves the setting again or acknowledges the finding. |
| **ARCH-R970** | A bandwidth limit MUST read `kB`, `MB`, `GB` and `TB` as powers of 1000 and `KiB`, `MiB`, `GiB` and `TiB` as powers of 1024, and MUST refuse `KB`, which is written for both. Every limit that could be saved before MUST go on meaning what it did, a bare letter as a power of 1024 included. |
| **ARCH-R971** | A part that decides what is trusted, reached or withheld MUST, once moved, refuse and withhold at least everything it did before, and its pull request MUST run the replaced part's own refusal cases against the new one. |
| **ARCH-R972** | One generator, a feature of Lunarlight, MUST make the generated code of `sdk-ts`, `sdk-php`, `sdk-python` and `sdk-rust` from the core's OpenAPI document, and no SDK may keep a generator of its own ([ADR-0071](../00-overview/decisions/0071-one-generator-reads-openapi-for-every-sdk.md)). |
| **ARCH-R973** | An SDK MUST NOT require whoever installs it to install a native extension. `sdk-ts` MUST vendor the Lunarlight packages it takes at the commit it pins until they are published. `sdk-php` and `sdk-python` MUST each vendor every case of Lunarlight's `vectors/sse/parse` beside a `VERSION` file naming the full Lunarlight commit they were taken at, and their own readers MUST give every vendored case the answer it expects, as [what an SDK's event-stream reader changes](#what-an-sdks-event-stream-reader-changes) says: a test MUST run each vendored case after asserting how many there are, and CI MUST fail where the vendored copy differs from the cases at that commit. |
| **ARCH-R974** | Every Rust repository that takes code from Lunarlight MUST declare edition 2024 and at least the minimum Rust version Lunarlight declares, and build at the version it declares in CI (`Q-R17`). |
| **ARCH-R975** | `cargo-deny` MUST allow `https://github.com/nightworksio/lunarlight` as a git source only in a repository that takes code from Lunarlight, and MUST go on refusing every other git source outside this project's organisations (`Q-R32`). |

## Related

- [component-model](component-model.md) — the crates this code lives in today
- [ADR-0070](../00-overview/decisions/0070-code-that-is-not-about-a-media-stack-comes-from-lunarlight.md) — why it moves, and why into a version of its own
- [ADR-0071](../00-overview/decisions/0071-one-generator-reads-openapi-for-every-sdk.md) — one generator for the four SDKs
- [web-api artefact](contracts/web-api-artefact.md) — what the SDKs are generated from until then
