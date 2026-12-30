# Contract: what a plugin offers

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): how a plugin states which
operations of a contract it offers, how that statement is kept true, and what the core reads
it for ([ADR-0074](../../00-overview/decisions/0074-a-plugin-states-which-operations-it-offers.md)). Its requirements are listed under
[Requirements](#requirements) below.

## Knowing an operation and offering it

A minor says what an adapter knows. An adapter that names `media.serve@1.9` knows every
operation and field up to minor `9`. It can still refuse one of those operations whatever it is
asked, because its upstream has nothing like it. Such an operation is known and not offered.

A refusal that depends on what is asked is another thing. A media server that lets a device in
by its code offers that, though it refuses while its administrator has it switched off. Whether
one call succeeds is learned from the call.

## Where it is stated

The author lists in the adapter's code each operation it refuses, with the reason. The adapter
kit works out the rest, answers `about` with it, and refuses the listed operations itself, so
an adapter cannot list an operation as refused and answer it. The manifest carries the same
statement on the service that `speaks`:

```toml
speaks = ["media.serve@1.9"]

[service.offers."media.serve@1"]
operations = ["channels", "title"]

[service.offers."media.serve@1".unshown]
channels = "live TV needs a licence the recorded server does not have"
```

`unshown` names those of the `operations` that the plugin's recordings cannot show, each with
the reason. `about` carries it too. The core never reads it for what the plugin does.

## Requirements

Normative.

| ID | Requirement |
|---|---|
| **ARCH-R1092** | An adapter's `about` MUST state, for each contract it speaks, every operation it offers. It offers each operation at or below the minor it names, save one it refuses whatever is asked and whatever its upstream's release, licence or settings. An operation above that minor MUST NOT be stated. `about` MUST also name each operation it offers that its plugin's recordings cannot show, with the reason. |
| **ARCH-R1093** | The adapter kit MUST derive that statement from one declaration in the adapter, which lists each operation it refuses with the reason, and MUST itself answer `unsupported`, with that reason, for each one listed. It MUST give an adapter's tests a check that fails where an operation the declaration offers is refused in every case, or one it lists as refused is answered. |
| **ARCH-R1094** | A manifest MUST carry the same statement in `offers`, on the service that `speaks`: for each contract the `operations` it offers and, in `unshown`, those its recordings cannot show, each with the reason. Every name and reason in it MUST be plain text as `ARCH-R940` holds a description, and an operation the contract does not hold MUST be refused. An install, an update and a proof MUST refuse a plugin whose adapter states otherwise, naming each difference. |
| **ARCH-R1095** | Conformance MUST refuse a recording that answers an operation the manifest does not offer; an offered operation whose every recording is `unsupported`, unless `unshown` names it; and an operation `unshown` names that a recording answers, or that is not offered. Wherever a plugin is proved, each operation in `unshown` MUST be named with its reason. |
| **ARCH-R1096** | Where the core has to know beforehand whether a service offers an operation, it MUST read that from what the service states, never from the minor it names and never by asking the operation. It MUST read a service that states nothing as offering nothing; the doctor and `status` MUST then say that the plugin offers nothing until it is updated, with the command that updates it. |
| **ARCH-R1097** | The minor a service names MUST mean only that its adapter knows every operation and every field up to it. |

## Related

- [capability-contracts](capability-contracts.md) — the contracts, their conformance and their versioning
- [plugin-manifest-service](plugin-manifest-service.md) — where `speaks` and `offers` are declared
