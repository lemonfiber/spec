# Contract: subtitles

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of a subtitle
finder beyond watching the curators, how the household's language profile and the provider
allow-list reach it, how its wiring is proved, and how a placed subtitle is flagged and an
orphan removed. The requirements it describes are listed with the rest of the contract's,
under [Requirements](capability-contracts.md#requirements).

## The language profile and the providers

The language profile is one household setting, `LEMONFIBER_SUBTITLE_LANGUAGES`, unset until
the operator sets it (`H4-R3`): the wanted languages as ISO 639-1 codes, comma-separated, in
preference order. The core reads it, refuses a code that is not one, and hands the list to
the finder through `languages`, of `subtitles.fetch@1` from minor `1`, which holds the finder
to seek exactly those languages in that order, or none where the profile is unset, and
answers the list it held before. `held_languages` answers the list the finder holds now and writes nothing, so a rehearsal shows what the finder holds beside what it would be handed; a finder answering it `unsupported` is shown as `not told`. While the profile is unset the core asks no fetch and
reports `no-profile` (`H4-R4`).

`providers` answers each provider the finder offers: its name, whether it needs a paid tier,
whether it needs an account, and its state, `working`, `rate-limited` with the instant it may
be asked again, `unavailable` with why, `refused` where its credential is not taken, with
why, or `off`. Which providers need no paid tier is the plugin's declaration, read from that
answer; the core keeps no list of its own. `use_providers` takes the names the finder is to
use and switches every other off. The core hands it every provider that needs no paid tier
and no account, and of those that need an account only the ones the operator named in
`LEMONFIBER_SUBTITLE_PROVIDERS`, comma-separated, with the account held as a secret; a
provider that needs a paid tier is never handed over (`H4-R1`). A `refused` provider is
skipped, and so switched off, until the wiring proof hands it to the finder once more and it answers `working`, and a `rate-limited` one is
reported as such and asked nothing until the instant it names (`H4-R7`, `H4-R8`, `H4-R9`).

## Fetching, and what was placed

An item is one title a curator files, named by the kind it files it as and the curator's
own id for it, and, from minor `2`, where it is one episode of a series, that episode's
season and episode numbers. `fetch`, `placed`, `flag` and `forget` given an item naming an
episode act on that episode alone; a finder that cannot act on one episode answers such an
item `unsupported`, a finder built before minor `2` refuses it as a field it does not read,
and neither acts on the whole series (`ARCH-R494`). From minor `3` the curator's id is the
opaque text the curator names the title by, as `library.curate@1` takes it from minor `11`;
a finder declaring a lower minor is handed only an id its curator answered as an integer,
as that integer (`ARCH-R954`). `fetch` takes one item and fetches its wanted languages now, answering each
subtitle it placed, by language, provider and the file beside the media, and each wanted
language it found none for, with why; it never places a language the profile does not name
(`H4-R11`). `missing` answers each item the finder tracks that lacks a wanted language, and
which. `placed` answers what the finder placed for one item, so a second fetch replaces a
subtitle rather than piling another beside it (`H4-R10`). `flag` takes one placement,
removes that subtitle, keeps the finder from placing the same one again for that item, and
fetches that language again, answering what it placed in its place or why none. `forget`
takes one item and removes every subtitle the finder placed for it. From minor `4`,
`placements` answers, for everything the finder holds, each subtitle it fetched that is still
as it placed it, with its item and when that was recorded; one changed since is left out. A
finder without one of these operations answers it `unsupported`.

## Proving the wiring

The proof is the finder's own answers: each provider's state from `providers`, every
curator watched from `watching`, the profile held from `languages`, and a test fetch. The
core picks the test item itself, from what a watched curator files with a file on disk and
a wanted language the finder has not placed, asks `fetch` for it, and holds the proof to a
subtitle placed in a wanted language; the operator names no item (`H4-R5`). The finder is
`unconfigured` while no provider is in use or a curator is not watched, `no-profile` while
the profile is unset, `degraded` while a provider in use is `refused`, `rate-limited` or
`unavailable`, `unproven` while no test fetch has placed a subtitle in a wanted language,
whether none has run or the last placed nothing, and `ready` only once the test fetch placed
one; a finder that cannot complete a test fetch is never `ready` (`H4-R6`).

## A member flags a subtitle

A household member flags a subtitle from their own session: the title as their shelf names
it, and the language, in household words: the household's subtitle languages by name alone,
as `GET /api/subtitles/languages` answers them to the member, the operator's profile staying
the source of truth (`ARCH-R495`). The core resolves the title through that
member's own shelf, refuses a title the member's shelf does not hold, finds the curator's
item by catalogue reference, an episode naming its season and episode numbers in the item,
asks `placed` for it and `flag` for the placement in that language, refusing where the finder
answers that item `unsupported` or refuses it, and answers the member that a new one is
being looked for, or that none was placed for it, with nothing technical in either answer
(`H4-R12`). A member never names a placement, a provider or a file.

## An orphaned subtitle

The core reads the library of each curator the finder watches at a pace of its own, once per
settle interval, and never within a seed pass: a seed pass is asked for by the operator or by a setting
changing, so two of them can come seconds apart and prove nothing about whether an item is
gone, and the item ids are only the finder's to forget where the finder answers `watching` at
that curator's address. An item is forgotten only once two of those reads at least a settle
interval apart, after one that held it, have each answered without it; the core then asks `forget` for
it, so no subtitle is left beside media the library no longer has (`H4-R13`). A read that
failed, or that answered no item at all, as a curator restarting may, changes nothing; an item
a later read holds again starts over, so a partial read forgets nothing; and a `forget` that
failed is asked again at a later read. The settle interval is the operator's setting,
`LEMONFIBER_SUBTITLE_SETTLE_MINUTES`: a whole number of minutes from 15 to 10080, an hour where
none is recorded; a value outside that is refused with a message naming the setting.

A finder drops a title, and its own record of it, moments after the curator does, so by the
time an item has settled gone `forget` may find nothing. The core therefore keeps what
`placements` answered while the title was held, with a digest of each file, and removes the
files that are still the same itself. What the finder answers, and what the core kept of it,
is not taken at its word: a file is kept or removed only where its name is a subtitle's and
where the finder's own service can write the library. The core checks no title's folder, so a
finder can name a subtitle of another title; it can write there itself, and gains nothing by
it. A finder declaring a lower minor is only asked `forget`, and the core says no more than
that it was asked.

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H4](../../10-functional/features/h-glue/h4-subtitles.md) — subtitles
- [Settings](web-api-settings.md) — the core settings the profile and the opted-in providers are
