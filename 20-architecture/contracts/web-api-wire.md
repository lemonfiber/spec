# Contract: the web API on the wire

**Status:** Accepted

Part of the [web API contract](web-api.md): the particulars two clients must agree on to
talk to the same server — the token's header, the address, the heartbeat, resuming the
stream, a job's outcome, an action sent again, the payload's type, how an instant is
written, and which versions and words a client reads. The requirements it describes are listed with the rest of the contract's, under
[Requirements](web-api.md#requirements).

## The details two clients must agree on

A requirement that states an obligation without stating its mechanism gets two
implementations that both satisfy it and cannot talk to the same server. These are
the particulars, fixed so that no client has to invent them.

### The token

The header is **`X-Lemonfiber-Token`**. The binary prints the token when it starts
serving, and a client is given it by its caller — there is no discovery, no file to
read, and no default.

### The address

There is **no default port**. The binary chooses a free one unless told otherwise and
prints the whole address; a client is configured with that address rather than
assembling one.

A host name is accepted only if it resolves to a loopback address. Refusing the word
`localhost` outright is the wrong trade: it is what an operator types and what a
printed address may contain. Refusing a name that resolves *off* loopback is the
protection that matters, and resolving before connecting is what provides it.

Resolving provides it only where the connection goes to what was resolved. A name asked
for a second time may be answered otherwise, and one that stands for this machine over
IPv4 may stand for another over IPv6. So a client that resolves a name does it once and
connects to the addresses it checked, and gives a request that no pin holds to no proxy,
since a proxy decides where a request goes (`ARCH-R999`).

`sdk-ts` hands its request to the `fetch` its caller gave it, which resolves the name, and
never sees the answer. It judges the name instead. `localhost` is accepted everywhere: what
holds it on this machine is the platform's own resolver. A name under it, as
`stack.localhost`, is accepted in a browser alone, which is left to keep such names on this
machine; elsewhere the system's resolver may ask the network for one. Neither is a check
the client makes, so an address written in numbers is the one that needs nobody's word.

That protection is against a browser: a page the operator visits cannot read a
cross-origin response, but it can send a request the server acts on, and DNS
rebinding defeats a naive origin check. A page has no pin to offer and never
will, so for `sdk-ts` the rule stands unchanged.

A client that *can* be given a pin is in a different position. The companion is
deliberately not on this machine ([ADR-0017](../../00-overview/decisions/0017-the-companion-app-as-a-fourth-surface.md)),
and the identity question a loopback address answered by construction is answered
for it by the pinned certificate instead
([ADR-0025](../../00-overview/decisions/0025-nothing-leaves-this-machine-unpinned.md)).
So the address rule is a condition rather than a prohibition: loopback needs no
pin, anything else needs one, and there is no third case. `ARCH-R99` is written so
that the unsafe combination has no spelling — a non-loopback address is not a
setting that can be turned on and a pin forgotten, because the pin is what
produces the address.

### The heartbeat

The server emits a comment line at least every **15 seconds** when nothing else has
been sent. A client treats the stream as broken once **twice** that has passed in
silence, which tolerates one missed beat without pretending a dead connection is a
quiet one.

### The size of an event

A client holds a line until it ends and an event until a blank line does, so a stream that
ends neither would be held without a bound. One event's data, and one line that has not
ended, is 16,777,216 long at most; past that the client refuses the stream and names the
limit (`ARCH-R1000`). `sdk-rust` and `sdk-php` count the stream's bytes, `sdk-python` and
`sdk-ts` the characters they decode to. Each is counted on its own and given back as it
ends, so a stream may run for as long as it likes. Once an SDK's reader is held to
Lunarlight's vectors it counts bytes, and refuses at the two further points
[that page](../lunarlight.md#what-an-sdks-event-stream-reader-changes) lists.

### Resumption

Every event the run says carries an `id`. A client resuming sends the last one it saw as
`Last-Event-ID`, and the server replays from after it where it can, or restarts the
stream where it cannot. Either way everything the client still holds from before the
gap is stale until replaced — the resumption mechanism does not change what is
current, only what is retransmitted.

An id is the server run's own name followed by a count: every event the run says, of
any kind, takes the next number, so ids rise in the order things were said. What a run
can hand back is three things, each kept to its own bound so that none pushes another
out:

- **Records**, every one: the last 256 `step`, `log` and `alert` events said.
- **Lines, the newest of each item**: for each thing a `start` or a `pull` line is
  about, only its newest line, for the last 256 such items. A `start` line is about the
  work its job names, and the lines no job names are one item. A `pull` line is about
  the image or layer its first word names, within the work its job names. A line
  replaces the one its item said before, so a fetch that says hundreds of lines about
  one layer holds one; past 256 items, the item whose newest line is oldest goes.
- **Alerts**: every `alert` raised in the last 24 hours, at most the last 200, kept
  apart from the records, so an alert is handed back where the rest of the record no
  longer can be. They are kept for the run: a run that has ended hands back none.

A client resuming is sent, before anything said after it connected, every record said
after its id and the newest line of each item whose newest line was said after its id,
together in the order they were said, so the ids it is handed still rise and a client
cut off half way through a replay resumes from where the replay got to. An id from
another run, one this run has not reached, one that cannot be read, and one from before
something the run no longer holds — a record pushed out or an item gone — are all
answered the same way: the stream restarts and hands back nothing but the alerts
`ARCH-R281` keeps, because a replay with a hole in it would be presented as whole
(`ARCH-R455`). No other kind is ever handed
back: a `dashboard` or any other gathered figure is current only as the next gather
says it (`ARCH-R51`).

Before anything else, a client resuming is told whether what follows holds every alert
raised after its id, in one `replay` event whose `alerts` is `whole` or `partial`:

```
event: replay
data: {"api_version":1,"kind":"replay","data":{"alerts":"partial"}}
```

It is `partial` where an alert raised after the id is no longer kept, and where the
id is from another run, one this run has not reached, or one that cannot be read; then
the alerts kept are what follows. The `replay` event is said to that client alone and
is not said in the run: it carries no `id`, so the client's own stays where it was,
and it is never handed back. A client connecting without an id is told nothing of
alerts, because it is handed none (`ARCH-R281`).

### A job's outcome

```
GET    /api/jobs/<job>
DELETE /api/jobs/<job>
POST   /api/jobs/<job>/forget
```

The other end of the accepting reply. It is not named for a command, because it answers no
request the command line has: being answered with a name instead of an outcome is the web's
own arrangement, and this is the half that makes it an answer.

`DELETE` releases the name. For work with no ending of its own — a guard that holds until the
data location is lost — a browser has no interruption to send, so letting the name go is its
Ctrl-C, and what the container engine was already asked to do goes on exactly as it does when
a terminal is closed.

`POST /api/jobs/<job>/forget` lets the name go and leaves the work running. A browser that
stops watching work it did not mean to end forgets its name rather than releasing it. It is
answered with what asking would have answered at that moment, and from then on the name is
one this run never issued: asking about it, releasing it and forgetting it again are refused
as absent, while the work runs on to its end. What it says on the stream on the way still
arrives under its name, and what it ends with is kept nowhere a client can ask for it
(`ARCH-R464`). Forgetting does not keep work with no ending of its own alive: nothing can ask
about it any more, so a guard or a follow whose name was forgotten is let go once it has gone
unasked for between thirty minutes and an hour, as any other is (`N23-R12`).

**A name is answered to whoever started its work, and to the operator.** Each name is bound
to the caller whose request started the work: the operator, a household member by their id,
or a key by its name. The three routes answer that caller, and the operator, by the per-run
token or an operator session alike, whoever started the work. To anybody else each of them
answers exactly as it answers a name this run never issued, `404` under the same code, so a
caller is not told that work it did not start exists. A member's own session and a key scoped
to that member are two callers (`ARCH-R465`).

The standing is carried by the **status**, and the body is a document the client already
parses either way:

| Standing | Status | Body |
|---|---|---|
| Still in flight | `202` | the identical envelope the accepting reply carried, with `waiting`, a sentence, only while the work waits for another operation that holds the stack (`ARCH-R1025`) |
| Finished | `200` | the equivalent command's machine-readable output |
| Stopped on a failure | the status the failure warrants — `404` for something named that the stack does not have, `400` for a request asked wrongly, `409` for work that found other work holding the stack, `500` otherwise | the error envelope the failure renders |
| Ended before it finished | `200` | the `ended` envelope: the name, the action, and `ended`, which is `released`, `let-go` or `quiet` |
| Not a name this run issued, a name forgotten, or another caller's | `404` | a refusal, not the name repeated back, the same for all three |

Status rather than a field, because the alternative is a shape only this endpoint has — and a
second serialisation of an outcome the contract already describes is the drift `ARCH-R47`
exists to prevent.

Work that found other work holding the stack is none of the refusals above. Nothing it named
was missing, nothing about it was asked wrongly, and the machine did not fail: the stack does
one lifecycle operation at a time (`B6-R8`), and this one waited its turn and did not get it.
It is the one stopped job whose right answer is the same request sent again once the other
work is done, so it has a status of its own, `409`. Told `500`, a client words a failure of
the machine about a stack that was working and busy, and cannot do what `B6` asks of it —
show that another operation is in progress (`ARCH-R135`).

Work ended before it finished has no outcome to give, and it ended one of two ways. A
client released its name, or nothing asked about work with no ending of its own for long
enough and it was let go. The two are different news to whoever comes back to the name:
the first is somebody's decision, and the second is a guard that stopped guarding because
the screen watching it went away. So the answer says which, and neither is told as work
that finished or work still going (`ARCH-R132`).

It is a kind of its own, `ended`, rather than a field on `job`:

```json
{ "job": "9f2c41a07be35d18", "action": "watch", "ended": "let-go" }
```

So the kind alone tells the four standings apart: `job` is work still going, the command's own
kind is work that finished, `error` is work that stopped on a failure, and `ended` is work that
ended before it finished. A `job` that also meant "over" would be one kind with two meanings,
told apart only by the status beside it.

A follow of what services say has no outcome either, and ends a third way: the services it
follows stopped saying anything, because their containers stopped. Nobody decided it and it was
not let go, so it says neither. It says `quiet`, and a client tells it apart from a follow that
was released or let go without reading any status.

The stream is not the mechanism. A client that reconnects sends the last id it saw, and a
client connecting for the first time has none to send, so an event announcing the end reaches
only a client that was already listening when it happened — which is not the client the
accepting reply exists to serve. A tab closed mid-repair and reopened holds a name and nothing
else, and this is what it does with it.

Names do not outlive the run that issued them. Work in flight does not survive the process
doing it, so a record that outlived the run would describe jobs nothing is running; a name from
an earlier run is therefore one this run never issued.

### An action sent again

```
POST /api/actions/<name>
Idempotency-Key: <key>
```

A client that sent an action and heard nothing back cannot tell a request that never
arrived from an answer that never reached it. The safe thing for it to do is send the same
action again, and a stack that could not recognise the second send would restart twice or
pause twice. So an action request may carry an `Idempotency-Key` naming the attempt it is,
and a request without one is an attempt of its own (`ARCH-R165`). It serves the retry inside
one attempt and nothing longer (`N1-R42`, [ADR-0020](../../00-overview/decisions/0020-an-action-the-stack-did-not-receive-did-not-happen.md)).

The same key sent again by the same caller while its attempt is remembered is answered
with what the first send was answered with: the same job name for work that runs on, and
the same status and envelope for an action answered on the spot, a failure included. The
action runs once. A second send that arrives while the first is still being carried out
waits for the first one's answer rather than starting the action beside it (`ARCH-R166`).
The caller is whoever the guard admitted: the terminal's token, the operator, a household
member, or a key by its name.

A request refused before its action is reached — a body it cannot read, an action it does
not name, an argument refused, a caller not permitted — is not an attempt. Nothing ran, so
nothing is kept, and the same request sent again is ruled on again.

Work that ends without an answer — stopped, or fallen over — is answered `500` with a
code of its own, to the first send and to every send waiting on it, and its attempt is
forgotten: it reached no answer to give again, so the same key sent afterwards runs the
action again. A send never waits on an attempt that will not answer (`ARCH-R166`).

**A key names one attempt, so it names one action and its arguments.** The same key sent
with another action or other arguments is refused with its own code at `400`, and nothing
runs under it (`ARCH-R167`). A secret among the arguments counts as any other, so a corrected
password is another request and needs a key of its own; what is remembered of it is a digest
made under a key held in memory alone. Answering it with the first send's outcome would hand a client
an answer to a request it did not make, and running it would run two attempts under one
name.

What is remembered is held in memory and nowhere else, and does not outlive the run, as
the work it names does not. Each caller has their own, and how long and how many are the
operator's two settings, read again at every send so a change holds from the next one:

| Setting | Holds | Default | May be |
|---|---|---|---|
| `LEMONFIBER_IDEMPOTENCY_MINUTES` | how long an attempt is remembered from its first send | `30` | a whole number from 1 to 1440 |
| `LEMONFIBER_IDEMPOTENCY_KEYS` | how many attempts one caller has remembered at once | `256` | a whole number from 1 to 4096 |

Half an hour is the lease a job's name is kept for, so a second send answered with a name
is answered while that name can still be redeemed. Past the count, a caller's next attempt
lets go of that caller's oldest answered one, so one caller sending many keys never pushes
out another's. An attempt still being carried out is never let go, by age or for room:
letting it go would let its second send run the action beside it (`ARCH-R168`). Each
setting is changed as any setting is, and shown with where it came from (`A4-R13`).

A key is one to 255 visible ASCII characters, `!` to `~`, given once. Anything else — an
empty value, a longer one, a space, a character outside ASCII, the header given twice — is
refused with its own code at `400` before anything runs, because a key that cannot be read
the same way twice is one a second send could not be recognised by (`ARCH-R169`). The
header means nothing outside `/api/actions/<name>`.

### The payload's type

`data` differs by `kind`, so a client exposes it **typed by its kind** rather than as
an untyped value. Generated types make this ordinary rather than laborious: the kind
is the discriminator, and an untyped payload on the public surface means the
generation has not been used.

### A version, and a word

The client declares the `api_version` it speaks. Because the built app is embedded from a
pinned submodule ([ADR-0012](../../00-overview/decisions/0012-web-assets-embedded-at-build-time.md)),
`build.rs` validates that declaration against the binary **at compile time** — the same
protection `ARCH-R6` already gives the embedded stack's `schema_version`. A mismatched pair
cannot be released.

The runtime check remains, because a browser may hold a cached older app. A mismatch there
refuses plainly and says which versions are involved, rather than rendering a page whose
fields have quietly changed meaning.

**A word is not a version.** `api_version` stays one number while a closed set in a payload
gains a word: a state, an outcome, a kind of thing a service waits for. A client generated
against the older contract then meets a word it has no type for, under a version it speaks.
Refusing that answer turns every word the core adds into an outage of the whole screen, and
bumping `api_version` for each one would refuse every older client for a word most of them
never meet. So the client keeps the answer and says the word is one it has no word for
(`ARCH-R985`):

| Met in an answer of the version it speaks | The client |
|---|---|
| A word outside a closed set its contract names — an enum-like string, or the tag (`kind`, `state`, `outcome` and the like) that picks a variant — anywhere in the payload | Keeps the answer and every other entry; an SDK hands the value on as it came, and a surface shows it as one it has no word for |
| The envelope's `kind` or `api_version` | Refuses, under `ARCH-R55` and `ARCH-R63` |
| A required field missing, or a field of the wrong type | Refuses: the shape is wrong, not wider |

A word a surface has no word for can still decide what an act does: the privileged shape an
install's yes approves, the scope a credential is granted or ended by, whether a grant
crosses, what an undo does, when a recipe runs. Offering that yes would have the operator
agree to something neither of them can name, so the surface shows the word and the rest of
the answer and withholds that act, saying in its place that this app has to be updated to do
it (`ARCH-R985`).

### An instant

Every instant the web API carries is an integer: whole seconds since the Unix epoch,
`1970-01-01T00:00:00Z`, as a JSON number in a request, a response or an event, and as
its decimal digits in a link the core builds, such as the join link's `expires`
(`D6-R22`) and the key link's (`C10-R18`). There is no string form, no fraction and no
zone to read, so two clients compare two instants as numbers and agree. A command's
`--json` writes instants alike, since the web API answers with the command's own
envelope (`ARCH-R46`). A stamp a service wrote and lemonfiber passes on verbatim, such
as the one a container put on a log line, is that service's text rather than an instant
of lemonfiber's, and is labelled as such (`ARCH-R274`).

## Related

- [web-api](web-api.md) — the rest of the contract, and its requirements
- [web-api-getting-in](web-api-getting-in.md) — how a caller is admitted
