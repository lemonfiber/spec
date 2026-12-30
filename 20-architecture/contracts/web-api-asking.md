# Contract: what a member may ask for, on the web API

**Status:** Accepted

Part of the [web API contract](web-api.md): how a member of the household searches for a title
the house does not hold yet and asks for it, and each way that is refused. The requirements it
describes are listed with the rest of the contract's, under
[Requirements](web-api.md#requirements).

## Searching and asking

```
GET /api/askable?…       GET /api/askable/{id}/poster?…       POST /api/actions/ask
```

`/api/askable` is a member's search for titles the house does not hold yet, answered by the
core under that member's limits (`D4-R15`), as `lemonfiber household search --json` answers.
It takes `term`, the words searched for, two to a hundred characters once trimmed and refused
outside that as `WISH-1`; `after`, the place a previous page said the next one begins at,
refused as `WISH-2` where it is not one a page answered; and `member`, which the operator names
and a member's own request has replaced with themselves, as the held shelf does. A member, the
operator and a key scoped to a member are answered; a `read` or an `act` key is not, because
every search is a live question to the request service and to the catalogue behind it.

- **Where the titles come from.** The core asks whatever fills `request.intake`, over the
  contract where it speaks it and through the bundled adapter otherwise. The client asks the
  core and nothing else.
- **Which kinds.** The kinds a running curator can deliver now, decided by the core and named in
  the answer's `kinds` (`D4-R4`, `D4-R18`). Nothing to fetch with is refused as `WISH-4`.
- **Under whose limits.** A title with no certification is looked up for the country the media
  server's own rating table is named for, which `identity.source` answers as `country`; one
  still uncertified is held to the member's unrated policy and is never let through by default
  (`D4-R19`, `D8-R5`). A title outside the member's limits is left out, never shown as
  unavailable (`D8-R9`).
- **One page at a time.** A page holds the titles in the request service's order and `next`,
  the place the following page begins, absent on the last; no title is on two pages of one
  search (`D4-R17`).
- **What each title says.** Its id, kind, title, year where known, where it stands (`here`,
  `partly-here`, `on-its-way` or `askable`, `D4-R5`, `D4-R10`), and `approximate`, true where its
  curator put it together from what the search found, else left out (`D4-R28`). No title carries
  where its artwork is; the core serves it (`D11-R10`). Each carries `found`, a token the core signs
  binding the member, kind, id and an expiry an hour on, for the ask to hand back (`D4-R27`).
- **What the member may ask for.** Beside the titles, `asking`: what their period allows and has
  left of each kind and when it next frees up, as the household read says it, and `approval`, a
  household sentence saying whether what they ask for waits for whoever runs the house.

`/api/askable/kinds` takes `member` as the search does, answered to the same callers with the
same refusals, and says which kinds that member may ask for now, each with the units a title of
it is asked for in (`D4-R24`): series and films where a curator of them runs, with no units, and
music or books where a curator speaking `music.curate` or `books.curate` is settled, in the units
its `profiles` answers. A kind the member's allowance takes none of is left out.

`/api/askable/{id}/poster` is the poster of a title a page offered, named by its id in the path
and its `kind` as a parameter, with `member` as the search takes it and answered to the same
callers. It answers bytes rather than an envelope, as the held shelf's pictures do: an `image/*`
body of at most 2 MiB marked `Cache-Control: private` (`D11-R10`). The core fetches it from the
location the request service gave for that title, and only where that location lies beneath the
one catalogue address the account of what leaves this machine names, over HTTPS, with no
credentials, its host resolved and refused where it stands for a loopback, private or link-local
address, and no redirect followed; the member's client is never sent to the catalogue. A title
outside the member's limits is refused as `WISH-3`, as an ask is; one with no poster, a poster
that is not a raster image or is larger, and an operator who switched posters off
(`LEMONFIBER_REACH_POSTERS`, `G8-R5`) are answered as `WISH-13`.

For music and books it takes `unit` beside `kind`, as the search does, and the id is the
curator's reference: it answers that candidate's cover (`D4-R25`), read back from its curator,
under the same setting and size cap. A cover lies wherever the curator says, so the core fetches
it from any host, but only over HTTPS with no credentials, its host resolved and refused where it
stands for a loopback, private, link-local or otherwise non-public address, and no redirect
followed. Each host it fetched a cover from is named under the posters entry of the account of
what leaves this machine.

`/api/requests/{reference}/poster` is the cover of an ask for music or books the core keeps,
named by its reference (`music-3`), served after the search that found it is gone and fetched as
a candidate's cover is. It takes `member`: a member's own request has replaced it with themselves
and reads only the covers of their own asks, the operator reads any, and a `read` or an `act` key
is not answered. A reference no kept ask goes by, or one another member made, is refused as
`WISH-3`.

`ask` takes `id` and `kind`, as a page of `/api/askable` named the title, `found` as that page
gave it, `seasons` for a series
(none names every season not already here or on its way, `D4-R11`), `name`, which the operator
names and a member's own request has replaced with themselves, and `dry_run`. It answers now,
never with a job, in the `asked` envelope `lemonfiber household ask --json` writes (`D4-R16`,
`D4-R20`):

- **The rehearsal comes first.** Under `dry_run` it checks everything the ask would and sends
  nothing, answering what the ask would leave of the member's allowance in titles of each kind,
  never as a size (`D7-R15`), and whether it would wait for approval.
- **The limits and the allowance are checked before the request service is asked.** An id the
  member's search could not have offered them, outside their limits or unknown, is refused as
  `WISH-3`, the same answer for both, so an ask reveals nothing a search would hide (`D8-R9`).
- **A title just found is looked up again.** An ask handing back a valid `found` for the title it
  names that then comes back unknown is looked up twice more, a short pause before each, and is
  refused as `WISH-15` with `Retry-After` where it is still unknown, never as `WISH-3`; with no
  `found`, or one invalid, lapsed or another member's, it is `WISH-3` (`D4-R27`).
- **One ask per title.** A title already on its way is answered `on-its-way` and nothing is
  created (`D4-R10`); one already here is refused as `WISH-5` (`D4-R5`). A title not out yet is
  asked for and says it will arrive once it is (`D4-R6`).
- **What it answers.** `outcome` is `asked`, `waiting` or `on-its-way`; `leaves` is what is left
  of each kind afterwards, absent for a kind nothing limits; `said` is the household sentence for
  all of it.
- **Sent once.** A client sends every ask with an `Idempotency-Key`, so an ask retried after no
  answer is carried out once (`ARCH-R165`).

Every refusal of any of the three carries a household sentence and a remedy beside its code, and names no
service, size, address or state of the stack (`G4-R16`):

| Code | Status | Refused because |
|---|---|---|
| `WISH-1` | `400` | the words searched for are fewer than two or more than a hundred characters |
| `WISH-2` | `400` | `after` is not a place a page answered |
| `WISH-3` | `404` | no title this member may ask for goes by that id and kind |
| `WISH-4` | `409` | the house cannot fetch that kind, or anything, right now |
| `WISH-5` | `409` | the title is already here |
| `WISH-6` | `409` | the member has asked for all their allowance lets them, until it frees up |
| `WISH-7` | `503` | the house has no room for new things, told as the house's and never as the member's limit (`D7-R15`) |
| `WISH-8` | `503` | the request service or the media server did not answer, with the operator told |
| `WISH-9` | `503` | the house has no request service or media server to ask |
| `WISH-10` | `400` | a season named is not one the title has, or seasons were named for a film |
| `WISH-11` | `400` | the operator named nobody |
| `WISH-12` | `404` | nobody in the household goes by the member named |
| `WISH-13` | `404` | the title has no picture to show |
| `WISH-14` | `409` | the member's asks wait for a yes and go through whoever runs the house, so nothing was asked for |
| `WISH-15` | `503` | a title the member's own search just found could not be looked up again, so they are asked to try again |
| `WISH-16` | `503` | asking is not ready for the household yet (`ARCH-R1044`), and nothing was searched or asked for |

`WISH-16` stands in place of `WISH-8` while lemonfiber's own record says that the request service
is closed to the household. It is told only where that service did not answer, or refused
lemonfiber's key, before anything was searched or asked for: it could not be reached, or did not
answer for the member's allowance, a title's lookup or a search's first page. A member reads
"Asking isn't ready yet. Nothing was searched or asked for." and "Try again a little later.", with
no `Retry-After`, and a client shows it as not ready yet and never as broken (`D1-R35`). An ask the
closed service takes is placed as any other. Once an ask may have been placed or a page was read,
and wherever another service does not answer, the refusal is `WISH-8`.

Why asking was not working is the operator's to read and nobody else's. Each cause a
`WISH-8` or a `WISH-16` folds has a code of its own in the registry's `ASKING` family: the stack's
description not read, nowhere to keep asks, the request service or the media server not
reached, the household, a member's limits or their allowance not read, a search, a lookup
or an ask not answered, an ask neither approved nor held for approval, a member's account
not linked, an ask not written down, a curator not answering, and a picture not reached.
The core keeps the cause's code and the moment, and nothing else about the failure: an
upstream error can carry an address holding a key, a header or the body of an answer, so
none of it is kept. `lemonfiber doctor` reads them under `services.household-asking`,
warning with every cause kept from the last day, each by its code, the sentence the registry
declares for it, how many times it happened and when last, and passing where none was kept.
The member's refusal is the one it was, and no answer or event a member reads
carries a cause or its code (`ARCH-R470`).

## Related

- [web-api-getting-in](web-api-getting-in.md) — who is answered and who is refused
- [web-api-wire](web-api-wire.md) — the particulars two clients must agree on
