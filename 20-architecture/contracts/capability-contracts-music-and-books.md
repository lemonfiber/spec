# Contract: a member's music and books

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks a curator of music
or of books when a member asks for an album, an artist, a book, an author or a series, and how
such an ask is undone. Its requirements are listed under [Requirements](#requirements) below.

## A member's music and books

`music.curate@1` and `books.curate@1` carry what a household member asks for of music and
of books, which the request service does not carry (`D4-R22`). The core asks them on the
member's behalf, under the key its install minted for the core. Everything else a curator
of either does, its download clients, folders, queue and pipeline, stays on
`library.curate@1`, whose title operations stay series and films alone. Each operation
takes a unit: for music an `album` (a release group) or an `artist`, for books a `book`, an
`author` or a `series`. A candidate is named by a reference the curator's adapter gives it,
a string, which the adapter may compose from what its curator knows the candidate by, so that
`candidate` can find it again, with its name, its artist or author, its year, a cover where it has one, for a
book the format the household files it in, and its state: `here` where the house holds all of
it, `partly-here` where it holds some of an artist, an author or a series, `asked` where the
curator already wants it, or `may-ask`.

From minor `2` of each, a candidate also carries `approximate`, true where the curator's adapter
derived it from what a lookup found of another unit, such as an author from the books found,
rather than its curator holding it in its catalogue as itself. Its name, the titles its state
counts and whether `candidate` finds it again are then only as complete as that lookup. It is
left out where false, which is every candidate of an adapter declaring a minor before `2`, and
the core passes it to the member's search unchanged.

| Operation | Answers or does |
|---|---|
| `lookup` | A page of candidates of one unit found by words, each with where the next page begins until there is none |
| `candidate` | One candidate of one unit by the curator's reference for it, as `lookup` would answer it, or nothing where its catalogue holds no such reference |
| `request` | Asks for one candidate by its unit and reference, at a root folder and the profiles it holds, monitoring an album or a book alone, or every one of an artist, an author or a series and those that come later, then searching where asked; answers the candidate as it now stands |
| `profiles` | The units of its medium it answers for as it is configured now, and the root folders and the profiles a request may name: quality, and for music metadata |
| `remove` | Removes one candidate it holds by its unit and reference with its files, excluding nothing from a later import: an album or a book alone, or an artist, an author or a series with every title of theirs it holds; an artist or an author `request` added only to hold an album or a book goes with it where nothing else of theirs is held |
| `files` | From minor `3`, where the files are that `remove` would delete for one candidate, by its unit and reference: each a file, or a folder that goes whole, by its path as the curator sees it, or nothing where it holds none |

A request naming a root folder or a profile the curator does not hold is refused, as is
one whose reference its catalogue does not hold, and a `remove` of a candidate it does not
hold.

The core journals every ask it sends, whether at once or once the operator approves it.
Undoing one asks `remove` for it where the curator held none of it before the ask, and
takes the ask the core keeps off the household list. Before it does, the core asks
`files`, counts what is there itself and says how many go, and looks again afterwards
(`E4-R15`); an ask for the rest of an artist, an author or a series held in part is
journalled with nothing to undo, and the history says so.

A curator that cannot carry an ask exactly as asked MAY carry it as near as it can, and its
plugin MUST say how in its documentation: a request it cannot make without searching searches,
and a series whose later books it can follow only through each author's own series follows them
that way. A unit it cannot answer at all, or cannot answer as it is configured, is refused as
unsupported, with a sentence naming what it lacks, and is left out of the units `profiles`
answers.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R395** | `music.curate@1` MUST declare `lookup`, `candidate`, `request`, `profiles` and `remove`, and from minor `3` `files` (`ARCH-R1100`), as the section on a member's music and books says, with the units `album` and `artist` and each reference a string; a curator filing music MAY speak it, and the core MUST ask nothing of music through `library.curate@1`'s title operations. |
| **ARCH-R396** | `books.curate@1` MUST declare `lookup`, `candidate`, `request`, `profiles` and `remove`, and from minor `3` `files` (`ARCH-R1100`), as the section on a member's music and books says, with the units `book`, `author` and `series`, each reference a string and each candidate naming the format the household files it in, and `request` declaring a 60-second deadline; a curator filing books MAY speak it, and the core MUST ask nothing of books through `library.curate@1`'s title operations. |
| **ARCH-R1099** | From minor `3`, `music.curate@1` and `books.curate@1` MUST each publish four cases that are asked in order, after every other case: `request` for the first candidate its own `lookup` found, asking for no search; `candidate`, which MUST answer it as `asked`; `remove`; and `candidate` again, which MUST show that it was removed and is answered as one that may be asked for. These cases show that the title is no longer wanted there; they do not show that a file is deleted. |
| **ARCH-R1100** | From minor `3`, `music.curate@1` and `books.curate@1` MUST declare `files`, answering for a unit and a reference where the files are that `remove` would delete: each a file, or a folder that goes whole, by its path as the curator sees it. Where it holds no file of it, the answer MUST be empty. Where it is not known where the files are, or `remove` would leave some of them standing, the adapter MUST refuse, saying so, and MUST NOT answer with an empty list, a guess or a part of them; lemonfiber MUST then say that the number is not known before it asks for a yes to anything that deletes files. |
| **ARCH-R913** | From minor `2`, `music.curate@1` and `books.curate@1` MUST let a candidate carry `approximate`, a boolean left out where false, as the section on a member's music and books says: an adapter MUST set it where it derived the candidate from what a lookup found of another unit rather than its curator holding the candidate in its catalogue as itself, and MUST NOT set it otherwise. |

## Related

- [capability-contracts-request-gate](capability-contracts-request-gate.md) — the routes a curator and a member reach the media server and the request service by
- [D4](../../10-functional/features/d-content/d4-request-flow.md) — what a member may ask for
