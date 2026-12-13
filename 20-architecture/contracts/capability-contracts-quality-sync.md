# Contract: the quality sync

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of a quality
sync and of the curators it holds to the household's preset, how a hand edit is put back, and
how a sync is proved from the curator's own answers. The requirements it describes are listed
with the rest of the contract's, under [Requirements](capability-contracts.md#requirements).

## Putting a preset back over a hand edit

An operator who has edited the quality sync's configuration by hand keeps that edit: `apply`
leaves it, the preset is reported `customised` (`D2`), and a run that holds the curators to
the preset says the edit was kept and names `lemonfiber quality reapply`. Putting the preset back over it
is the operator's explicit act, agreed to against the lines it loses. `edited` answers that
edit without writing anything: the configuration's path, the whole of what is on disk and
the whole of what `reapply` would write in its place, or nothing where the configuration is
the adapter's own. Each text is at most 64 KiB. The core trusts neither: it masks each one
top to bottom with every parent key in view, every value it keeps as a secret and every
value under a key naming a credential taken out, and a text it cannot read line by line
shown by its keys alone. It then makes the diff itself from the two masked texts, and a
rehearsal shows that diff. `reapply` writes the profiles over the edit and answers the
configuration it replaced and what it wrote, in the same shape and masked the same way,
and whether the profiles are in force now or once the upstream restarts, which the core
holds as it holds a `205` (`ARCH-R341`). The core asks `reapply` only on the operator's
agreement and writes the quality sync's configuration itself nowhere.

## Proving a quality sync

An accepted write is not a present, correctly scored custom format (`H3-R4`), and the sync
that wrote is not the one to ask whether it stuck. So the core holds the two sides apart.
`intended`, of `quality.sync@1` from minor `1`, takes one curator held to its preset, as
`apply` does, and answers what the community catalogue, as the sync holds it, gives that
preset: each custom format by name, and each quality profile by name with its minimum and
cutoff scores and the score it gives each format, and the instant the sync last ran against
that curator, or none where it never has. It writes nothing. Where the catalogue cannot be
read it answers that, with the reason, and never a partial or an empty catalogue (`H3-R8`).

The curator answers the other side through `library.curate@1` from minor `6`.
`custom_formats` answers every custom format it holds by id and name, and every quality
profile by id and name with its minimum and cutoff scores and the score it gives each
format. `remove_custom_format` removes one by its id. `matched` takes a release's title and
answers the custom formats the curator matches it against by name, and the quality profile
of the title it parses it as, or none where it parses it as nothing it holds. A curator
without custom formats answers all three `unsupported`.

The core makes the diff itself from the two reads, per curator: each format and profile the
curator lacks is created, each score that differs is updated from what it holds to what the
catalogue gives, and, only where `LEMONFIBER_QUALITY_PRUNE` is `on`, each custom format the
curator holds that `intended` does not name is removed, every one listed (`H3-R3`, `H3-R7`).
A rehearsal answers that diff and writes nothing. An apply records the same diff in the
journal before it writes, whether or not one was rehearsed (`H3-R13`). A sync that holds no
preset for a curator yet and has not fetched its catalogue is still handed the preset once the
curator answers: the journal records the preset handed and that the catalogue could not be
read, so no diff was made, and the curator reads waiting until the sync has run (`ARCH-R478`). Before either, the
core asks the curator's `custom_formats`, which proves it answers and takes its key, and
`intended`, which proves the catalogue is read; a curator that fails is reported and left
untouched, and the others go on (`H3-R6`, `H3-R11`).

A sync runs on its own schedule, so the proof is a read: it reads `custom_formats` again and
holds it to `intended`. While the sync has not run since lemonfiber last wrote its
configuration for that curator, the curator is waiting for it, proven nothing either way, and
the read says when the sync last ran. Once it has, the curator is `in-sync` where every format is present and every profile gives
each the score the catalogue does, and `failed` otherwise, naming each format absent, each
profile referencing a format the curator lacks, and each score with what was expected and
what was read (`H3-R5`, `H3-R9`). A curator whose custom formats the read-back could not read,
because it did not answer or refused, is `unreached`, with why: proven nothing either way, and
never `failed`, which is kept for scores that did not stick. A read-back that diverges after one that confirmed the
selection, with no write by lemonfiber between, is a `conflict`: something else writes the
curator. The core reports it, names what moved, and writes nothing on its own until the
operator applies again (`H3-R10`).

A release's score is explained from the same reads: the formats `matched` names, each with
the score the profile it answers gives it, their total, and how that total stands against
the profile's minimum and cutoff (`H3-R12`).

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H3](../../10-functional/features/h-glue/h3-quality-sync.md) — quality-profile sync
- [D2](../../10-functional/features/d-content/d2-quality-presets.md) — the presets it holds the curators to
