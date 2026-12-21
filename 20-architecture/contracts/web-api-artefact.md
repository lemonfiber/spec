# Contract: the web API artefact

**Status:** Accepted

Part of the [web API contract](web-api.md): the machine-readable artefact the core
generates from the types it serialises, what it carries, and how it reaches an SDK.
The requirements it describes are listed with the rest of the contract's, under
[Requirements](web-api.md#requirements).

## Shapes are generated; semantics are not

Two SDKs hand-writing this contract would be two sources of truth for it, and a third would
be a third. So the **shapes** — fields, types, optionality, permitted enum values — are
generated from the server's own `serde` types into one artefact that every SDK consumes
([ADR-0014](../../00-overview/decisions/0014-one-generated-contract-for-every-sdk.md)).

The artefact describes what the server answers with, kind by kind. It does not describe what
a request carries: the body each setup step takes — an answer to one of the wizard's
questions, the choice a recovery takes — and the actions `POST /api/actions/<name>` accepts,
with the arguments each takes and the consent it asks for, are the server's types and no
published shape. A client that sends one copies it from the server's source, and nothing
holds that copy to the server. `ARCH-R133` puts the request bodies in the artefact, and
`ARCH-R134` the actions, so that a client generates both as it generates the kinds.

Nor did it describe where anything is asked for. Every SDK held its own list of the reads,
written by hand and checked against the [`## Reading`](web-api.md#reading) block of the
contract, which is a fourth copy of a table the surface already routes by. `ARCH-R159` puts the reads in the artefact: each path the
surface serves a read at, the query parameters it takes and whether each may be given more
than once, and the kind it answers with, or that it answers with a file. They are generated
from the tables the surface routes and refuses by, so a read the surface gains is a read every
client generates.

Nor do the reads and the actions make up every route. A key is revoked, a phone's hardware key and
its wake address are removed, a job is released and forgotten, and setup is walked at routes
that are neither, and the reads a module serves of its own, such as the keys and the
capabilities, are not in the table. `ARCH-R467` puts every route in the artefact as `routes`:
each by its method and its path as the surface routes it, `{name}` and `{job}` left as they
are, with the body it takes where it takes one and the kinds it answers with, `DELETE` routes
included. The list is generated from what the surface routes by, and a route the surface serves
that the list does not name fails CI, so a route the surface gains is one every client finds
there rather than in the server's source.

A schema says what a value looks like and not whether it may be shown. A session's token, a
key and a password look like any other string, so an SDK generating a shape's debug output
from its schema alone prints them. `ARCH-R962` marks each property whose value is a secret
with `"x-lemonfiber-secret": true`, generated from the server's own types, and every SDK
leaves a marked value out of what a shape is debugged, logged or printed as.

Everything in the contract that a schema cannot express stays there, in prose, and every SDK
implements it and tests it: the heartbeat, resumption that does not present pre-gap values as
current, the token's placement, and the refusal on mismatch. **The
[contract](web-api.md) is normative for what the surface means; the artefact is normative for
what it looks like.** Neither restates the other.

### The refusals it lists

A refusal's body is a kind the artefact already describes, `error`, and a problem's `code` is
a string there, because the core raises hundreds of codes and most of them reach a client
only to be shown. The few that a client branches on are the codes a refusal carries, so the
artefact lists those beside the kinds, keyed by code, one file per code family:

```json
"refusals": {
  "ADMIT-4": {
    "name": "NOT_ADMITTED",
    "status": 403,
    "description": "Raised when a request carried no token or session this run admits."
  }
}
```

- `name` is the code's name in the core's registry.
- `status` is the one status the refusal is answered with.
- `description` is the registry's own line about it.

An SDK generates a typed list from this, a value per code, and reads a refusal's code into
it. A code the list does not name reads as none (`ARCH-R138`). No SDK and no client keeps a
hand-written copy of the list: a copy is a second place to update, and the one that was not
updated is the one that reads a new refusal as an old one.

The list is additive in the way the kinds are. A code is added when the core begins to
refuse with it, and it keeps its spelling and its number for good. Adding one leaves
`api_version` alone.

A refusal that says the operator's yes no longer matches what they agreed to is one a client
branches on, whatever route ends with it. A repair, a restore or a replacement takes the offer
its reading answered as its yes, and refuses it when what it would act on has moved since
(`N2-R6`, `A5-R13`). That refusal is how a client knows to read again and offer the new
answer, rather than report a failure, so its code is listed here beside the web API's own. It
ends long-running work rather than a request, so it carries the status the work is answered
with when its name is redeemed, which a client reads beside the code, as it reads any other.

## What else each release publishes

The kinds, reads, actions and refusals are what a client generates code from. Five more
things are published beside them, each generated from what the core already holds, so that
no reader keeps a hand-written copy of something the server knows.

**The event stream.** `GET /api/events` sends events whose payloads are the server's types
like any kind's. The artefact describes each event kind the stream emits with the schema of
its payload, and the interval the heartbeat keeps (`ARCH-R61`), so a client generates the
events it handles as it generates the kinds it reads (`ARCH-R173`). The index carries them as
`events`: `heartbeat_seconds`, and `kinds`, each event kind to the file of its envelope's
schema, whether a newer one replaces an older one (`state`) or each one is kept (`record`), and
who hears it: `anyone` the stream admits, the `operator` alone, a `read` or `act` key alone
(`key`), or the operator and such a key (`operator-and-keys`). The core declares the stream's kinds as one
closed list, and the stream can say nothing that list does not name, so the description comes
from the types the stream sends rather than from a second list kept beside them.

**Examples.** A schema says what may be sent; an example says what is. The artefact carries
one example for each kind, each read and each action, taken from the core's golden test
fixtures rather than written for the page, and CI validates every example against its schema,
so an example that has stopped being true fails a build rather than a reader (`ARCH-R174`). A
harness runs each command against the core's fixture fakes and writes what it answered:
`examples/kinds/<kind>.json` is an envelope of that kind, and `examples/actions/<action>.json`
is the arguments an action was sent with and the envelope it answered. A read answers with a
kind, so its example is that kind's.

**The code registry.** Every code the core raises has a family, a name, a severity, the exit
code the command line ends with, the HTTP status the web API answers with, a summary, what it
means, what to do about it, what a household member's session is told in their place and
whether it is a fault of the stack, and the version it appeared in. The core publishes that registry
as `contract/codes.json`, generated from the registry it raises from, and the reference page
`reference/error-codes.md` is generated from that file. The refusals list above is the part
of it a client branches on; the registry is the whole of it, for the reader who is shown a
code and asks what it means (`ARCH-R175`).

**What changed.** Each release attaches `contract-diff.json`: every kind, definition, read,
action, refusal and event that release's artefact added, removed or changed against the
previous release's. An SDK reading the diff knows what taking the release means before it
regenerates, and the documentation shows it per release (`ARCH-R176`). The previous release's
artefact is committed under `contract/released/` by the version bump, copied from that
release's tag, and the diff is a generated file, `contract/contract-diff.json`, which CI
refuses when it differs from what the two artefacts generate. So `release-contract` attaches a
file the tagged tree already holds, and the job holding the write token builds nothing.

**OpenAPI.** Tools that read OpenAPI and nothing else are given
`contract/web-api.openapi.json`, generated from the artefact, and CI refuses it when it
differs from what the artefact generates. The artefact stays the source; the OpenAPI
document is a rendering of it (`ARCH-R177`). It is one self-contained OpenAPI 3.1 document,
every definition inlined under `components/schemas` rather than referred to in `defs/`, since
many OpenAPI tools do not follow a reference into another file, and OpenAPI 3.1 takes the
artefact's JSON Schemas as they are. From `0.25.0` the SDKs are generated from an OpenAPI
document the server's types generate
([ADR-0071](../../00-overview/decisions/0071-one-generator-reads-openapi-for-every-sdk.md)).

## How the artefact reaches an SDK

An SDK does not ask the server for the contract while it builds. It carries a copy. A build
that fetched would depend on a host being reachable, and two builds of the same commit could
produce different types.

So the artefact travels as a **vendored copy pinned to an exact revision**. `lemonfiber`
publishes it with every release; an SDK fetches it once, records the revision it came from
beside the copy, and every build after that reads only what is on disk. Taking a contract
change then becomes a deliberate act that arrives as a diff somebody reads, rather than
something that happens to a build nobody was watching.

The artefact is a directory, `contract/web-api/`, so that no file in it outgrows a reader:

- `index.json` carries `api_version` and names every other file: `kinds` maps each kind to
  its file, `actions` maps each action to its file, `bodies` and `routes` each map a path to
  its file, `refusals` maps each code family to its file, `key_callable` and `reads` each
  name the file holding that list, `events` describes the event stream, `examples` maps
  each kind and each action to its example's file, and `household_words` names the file of
  what a member's surface may not show.
- `kinds/<kind>.json` is the schema of the envelope carrying that kind.
- `actions/<action>.json` is one action, with the arguments it takes and the consent it asks for.
- `bodies/<path>.json` is the schema of the body the routes at one path take, and
  `routes/<path>.json` is the list of the routes served at one path, each by its method. A
  file is named by the path past `/api/`, its segments joined by a dash and its braces
  dropped. The routes the surface serves are the ones those files list between them.
- `defs/<Name>.json` is one definition. Every definition is here, whether one kind carries it
  or nine, so a definition several kinds share is written once.
- `refusals/<FAMILY>.json` is the refusals of one code family, `ADMIT` or `LIFE`, keyed by
  code as the list above shows.
- `key-callable.json` and `reads.json` are the lists the index names.
- `household-words.json` is what a member's surface may not show: the parts the bundle pins and
  the services it pins none for, the terms, the size units, the marks that show an address or a
  rate, each name lemonfiber declares (`G2-R14`) with what it names, and examples of text a
  version, an address or a rate makes unfit for a member, each with what it names. Every surface that
  draws a member's screens holds its own words to it, so the list is written once (`ARCH-R442`).
- `examples/kinds/<kind>.json` and `examples/actions/<action>.json` are the examples.

A `$ref` is a path to a definition's file, resolved against the file it appears in:
`../defs/Remedy.json` from a kind, `Code.json` from another definition. A definition's name is
its file's name, and it describes one shape wherever it is reached. Each release carries the
directory as one archive, `web-api.contract.tar.gz`, with `web-api/` at its root.

The pin is a revision rather than a version number because a revision names exactly one
artefact: the vendored bytes can always be checked against what that revision served, which
is what makes the copy verifiable rather than merely present.

Three guards sit either side of the copy, and a fifth reads every reference in it. Regenerating from it must produce no diff, so a
stale generated tree fails CI rather than shipping. Generation refuses an artefact whose
`api_version` it does not implement, naming both versions and writing nothing — types that
compile and lie are worse than a build that stops, and a refusal that does not say which two
versions disagreed sends somebody looking for what it already knew.

The third guard is about the artefact's own legibility, and it is the one nothing suggested
until it was needed. An artefact can be valid, generated, pinned, regenerated without a diff,
and still not be read the same way twice — which is worse than being unreadable, because
nothing stops. A `$ref` beside a constraint is that shape: a draft-07 reader discards what
accompanies a reference, a 2020-12 reader applies both, and the draft a schema declares says
nothing about which of the two a generator happens to be.

It reached both SDKs once. A verdict carrying a diagnosis was described as a reference to the
diagnosis sitting beside the property naming the verdict. The TypeScript generator kept the
property and dropped the reference, so both such verdicts became a type holding the verdict's
name and none of the diagnosis — no summary, no meaning, no remedies. The PHP generator kept
the reference and dropped the property, so both became the diagnosis with nothing to say which
verdict it belonged to: two verdicts collapsed into one shape, and five arrived as four. Each
discarded exactly what the other kept, and both produced output that compiled and analysed
clean, which is why neither side said so.

So the artefact is held to one reading, and a generator meeting a shape that has two refuses it
rather than choosing. An annotation is not a constraint — a described reference means one thing
to every reader, and stays ordinary company.

The artefact keeps, too, to the JSON Schema keywords every generator reads. Two structures
flattened into one object are described with `allOf`: a generator that refuses the keyword stops
taking releases, and one that reads only part of it writes a type that compiles without the
fields it left out. So the core's build fails on a keyword outside that set, before a release
carries it, and such a structure is carried as a field of its own.

The fourth guard is the same failure one step along: an artefact every reader agrees about, in
which two authorities have chosen one name. A generator writes names of its own beside the ones
the artefact gives it — the object every kind hangs off, the union of every kind the server may
send, the envelope each kind carries, one type per kind. Where it flattens a kind's definitions
into a single scope, those two sets share that scope, and nothing holds them apart.

It reached one SDK once. The `plugins` kind gained a definition named `Kind` — *the kind of
value a key must hold*, five and closed — while the TypeScript generator writes `Kind` for the
union of every kind the server may send. Both were emitted. The compiler reports a duplicate
identifier in a generated file, the union becomes an error type, and every use of it fails
somewhere else: a literal kind is not assignable to `Kind`, a type parameter cannot index
`ByKind`, a payload arrives `unknown`. Six errors across three files, one of them generated and
two of them never touched, and not one of them naming a contract. The PHP SDK never saw it,
because it inlines a kind's definitions into an alias scoped to one class — which is why this
is a rule about the artefact rather than about whichever generator happens to flatten.

So a definition's name is its own, and where a generator has already claimed one, generation
says so at the point it would collide rather than leaving it to whatever the output does next.
The name moves in the artefact: the names a generator writes are an SDK's published surface,
and moving one of those instead would break every caller to spare the producer a rename.

The fifth guard is about a reference that leads nowhere. A generator that cannot resolve a
`$ref` still has a field to describe, and the cheapest description is a type that accepts
anything: it compiles, it analyses clean, and every value of that field reaches a caller
unchecked. So generation refuses a reference it cannot resolve, naming the reference and the
file it appears in, and writes nothing. A copy taken half-read, a definition missing from it,
or a reference in a form the generator does not follow all stop the build where they are,
rather than surfacing later as a field nothing checks (`ARCH-R170`).

## The envelope's own fields

A kind's schema describes the envelope as a whole: `api_version`, `kind` and `data`, and beside
them `host`, the machine an answer is about where it is not the one lemonfiber runs on, and
`job`, the work that said a line ([live state](web-api-live-state.md)). The generated types
describe `data`. The envelope around it is read by each SDK's own code, generated in one SDK
and written by hand in another, and a field that code does not name is dropped without a sound:
the document parses, the types check, and the caller never learns what the server sent. A
client tying a line to the job it started cannot do it through an SDK that dropped `job`, and
nothing it can see says why.

So an SDK hands its caller every top-level property any kind's schema declares, and its CI
compares the two: every property of every `kinds/<kind>.json` in the vendored copy against the
fields its envelope carries, failing on any the envelope lacks (`ARCH-R454`). A field the
server adds to the envelope then reaches each SDK as a red build on the pin that carries it,
rather than as a gap a client finds by going without it.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R962** | The contract artefact MUST mark every property of a shape it describes whose value is a secret, a session's token, a key, a password or a credential an upstream issues, with `"x-lemonfiber-secret": true` beside the property's type, generated from the server's own types, and a test of the core MUST fail where a property it holds as secret is not marked. Every SDK MUST leave a marked property's value out of what its generated shape is debugged, logged or printed as. |

## Related

- [web-api](web-api.md) — the contract the artefact describes, and its requirements
- [ADR-0014](../../00-overview/decisions/0014-one-generated-contract-for-every-sdk.md) — one generated contract for every SDK
- [sdk-ts](../../30-repos/sdk-ts.md), [sdk-php](../../30-repos/sdk-php.md), [sdk-python](../../30-repos/sdk-python.md) — the SDKs generated from it
