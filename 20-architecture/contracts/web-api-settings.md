# Contract: the web API's settings

**Status:** Accepted

Part of the [web API contract](web-api.md): the values the operator sets for the
services and for the core, the closed list of the core's own, the two writes that change
them, and the one write that enters a secret only the operator holds. The requirements
it describes are listed with the rest of the contract's, under
[Requirements](web-api.md#requirements), apart from those of the descriptions, under
[Requirements](#requirements) below.

## Settings

```
POST /api/actions/settings-set      POST /api/actions/settings-clear
POST /api/actions/settings-secret
```

A setting is a value a service's environment reads from the operator rather than from its
manifest: one the core publishes for every service, such as the operator's domain, or one
in a plugin's own namespace, such as the countries an egress guard may exit from
([plugin-manifest](plugin-manifest-service-environment.md#environment--four-kinds-of-value)). The settings live in
the core's settings store, and `GET /api/settings` reads them as `lemonfiber settings --json`
does. Each setting carries its name; whose it is, the core's or a plugin's; each service that
reads it and the variable it is read into, or in its place `schedule`, `egress` or
`network.internal` where the setting names when the service runs, opens hosts outside the
machine to it (`ARCH-R496`) or holds it inside the stack (`ARCH-R995`); the default its
manifest declares, or for one of the core's own settings the value the core reads while
none is recorded; and the operator's value where one is recorded, so a value still at its default is told apart from one
somebody set to the same text (`ARCH-R254`). A setting that declares choices carries each
value with the `needs` it is a choice under and whether it is one now; each reference
carries its `needs` and whether they are met; and each service waiting for a setting or a
secret is named with what it waits for, as status names it (`ARCH-R351`, `ARCH-R352`).

**Every setting says what it is for.** A setting carries `description` and each of its
choices its own, where one is declared: a service's from its manifest, the hosts it opens
where nothing else describes one an `opens` names (`ARCH-R940`), and one of the core's
own from the closed list below, which describes every one of them and every choice it offers.
The command line shows a setting's beside it wherever it lists the setting or asks for it,
a service held back waiting for it included, and a choice's in `lemonfiber settings` and
wherever setup asks for the setting, as the web console and the app show them. A
description is shown as text alone, whatever it holds (`ARCH-R940`, `ARCH-R941`).

The same read lists each secret a service's environment names, with whose it is, the services
that read it, where its value came from (the operator, a recipe or a granted credential) and
whether one is held. It never carries the value: the shape it is built from has no field one
could go in, as the credentials read has none (`ARCH-R256`).

Only the operator is answered. A member, a key scoped to one, and a `read` or an `act` key are
refused, because a setting is how the machine is run and the household never sees it.

## The core's own settings

**The core's own settings are a closed list, and this is it.** Beside the settings a
service's environment reads, the settings store holds the ones the core itself reads,
each read back as the core's:

| Core setting | What it holds |
|--------------|---------------|
| `LEMONFIBER_DEVICE_KEY_APPS` | The identities of the operator's own builds a device key may come from, none where none is recorded (`ARCH-R262`) |
| `LEMONFIBER_DEVICE_KEY_AUTHENTICATORS` | The authenticator models (AAGUIDs) a browser's device key may come from, comma-separated, none where none is recorded (`C10-R36`) |
| `LEMONFIBER_DASHBOARD_SEARCH` | The address the dashboard's web search box sends a search to, the terms appended to it: an absolute `https` or `http` address, `https://duckduckgo.com/?q=` where none is recorded (`ARCH-R308`) |
| `LEMONFIBER_GUIDE_HOURS` | How many hours from now the live TV guide answers each channel's programmes across: a whole number from 1 to 168, 12 where none is recorded (`D11-R17`) |
| `LEMONFIBER_SIGN_IN_CODES_WAITING` | How many codes to sign a member in by one source may have waiting at once: a whole number from 1 to 100, 3 where none is recorded (`ARCH-R441`) |
| `LEMONFIBER_SIGN_IN_CODES_PER_PERIOD` | How many codes to sign a member in by one source may ask for in each period: a whole number from 1 to 1000, 10 where none is recorded (`ARCH-R441`) |
| `LEMONFIBER_SIGN_IN_CODES_PERIOD` | That period, in whole minutes from 1 to 1440, 15 where none is recorded (`ARCH-R441`) |
| `LEMONFIBER_SIGN_IN_CODES_BY_ADDRESS` | `on` to refuse finishing a sign-in by a code from a network address other than the one that asked for it, `off` where none is recorded (`ARCH-R441`) |
| `LEMONFIBER_BACKUP_LIMIT` | How fast a backup writes at most: a whole number of MiB per second from 1 to 100000, or `off`, `off` where none is recorded. A restore is never held to it (`E3-R18`) |
| `LEMONFIBER_COPY_STALLED_MINUTES` | How many minutes a running backup or restore may write nothing before it reads `stalled`: a whole number from 1 to 1440, 5 where none is recorded (`E3-R19`) |
| `LEMONFIBER_PLUGIN_UNDO_DAYS` | How long the version of a plugin from before its latest update is kept, so the update can be undone: a whole number of days from 1 to 3650, `history` for as long as the change record holds the update, or `0` to keep none once an update holds, so none can be undone; `history` where none is recorded (`ARCH-R1008`) |
| `domain` | The domain the household's names are under: labels of letters, digits and hyphens joined by dots, `home.local` where none is recorded (`ARCH-R231`) |
| `LEMONFIBER_LOCALE` | The house's language and region as one `language-REGION` tag, published to every service as `locale`, `en-US` where none is recorded (`A2-R19`) |
| `PLEX_LINK_MODE` | How the request service is linked to Plex: `managed`, `owner` or `fronted`, `managed` where none is recorded (`C6-R26`) |
| `LEMONFIBER_MEMBER_HISTORY` | `off` to keep no viewing history per member and answer none, `on` where none is recorded (`H8-R16`) |
| `LEMONFIBER_METRICS_KEEP_DAYS` | How many days of metrics the core's store keeps, from 1 to 365, 30 where none is recorded (`ARCH-R546`) |
| `LEMONFIBER_PLAYBACK_KEEP_DAYS` | How many days of plays and daily totals are kept, from 1 to 3650, 365 where none is recorded (`ARCH-R535`) |
| `LEMONFIBER_CLEANUP` | `held` to pause library cleanup, drawing plans but applying none, `on` where none is recorded (`ARCH-R543`) |
| `LEMONFIBER_CLEANUP_IDLE_DAYS` | How many days without a play keep an item from being a cleanup candidate, from 30 to 3650, 180 where none is recorded (`ARCH-R539`) |
| `LEMONFIBER_BROWSER_PUSH` | `on` to let browsers register to be woken through their vendor's push service, which leaves the self-hosted posture through that vendor, `off` where none is recorded (`ARCH-R504`) |
| `LEMONFIBER_SUBTITLE_LANGUAGES` | The household's subtitle language profile: ISO 639-1 codes, comma-separated, in preference order; none where none is recorded, and no subtitle is fetched until one is (`H4-R3`, `ARCH-R484`) |
| `LEMONFIBER_CROSS_SEED_EXCLUDED` | The indexers kept out of cross-seeding, by the name the indexer manager gives each, comma-separated; none where none is recorded (`H1-R12`, `ARCH-R1083`) |
| `LEMONFIBER_ANNOUNCE_SILENCE_DAYS` | How many days an enabled announce filter may match nothing before it reads `silent`: a whole number from 1 to 90, 7 where none is recorded (`ARCH-R529`) |
| `LEMONFIBER_USENET_CONNECTIONS` | How many connections a Usenet account lemonfiber adds to a download client opens: a whole number from 1 to 500, 8 where none is recorded (`ARCH-R944`) |
| `LEMONFIBER_MEDIA_FOLDER_THERE` | The path the operator's own media server knows the stack's media folder under, a whole path of at most 1024 characters; none where none is recorded (`ARCH-R1098`) |
| `LEMONFIBER_SUBTITLE_PROVIDERS` | The subtitle providers needing an account that the operator opts into, by name, comma-separated; none where none is recorded (`H4-R1`, `ARCH-R484`) |
| `LEMONFIBER_SUBTITLE_SETTLE_MINUTES` | How many minutes apart the libraries a subtitle finder watches are read, and how long an item stays missing before its subtitles are removed: a whole number from 15 to 10080, 60 where none is recorded (`H4-R13`, `ARCH-R486`) |
| `LEMONFIBER_QUALITY_PRUNE` | `on` to have a quality sync remove each custom format a curator holds that the household's preset does not name, every one listed first, `off` where none is recorded (`H3-R7`, `ARCH-R478`) |

Every other `LEMONFIBER_*` key is `lemonfiber config`'s, read by `GET /api/config`. Each
command refuses the other's names, naming the command that takes the name, so one name
has one writer (`ARCH-R278`).

The two writes take what `lemonfiber settings set` and `lemonfiber settings clear` take:

| Action | Arguments | Answers |
|--------|-----------|---------|
| `settings-set` | `values`, `dry_run`, `offer` | `settings` |
| `settings-clear` | `settings`, `dry_run`, `offer` | `settings` |
| `settings-secret` | `secret`, `value` | `settings` |

`values` is a table of one or more settings to the value each is set to, and `settings`
a list of one or more settings. Each act checks them together, so the settings whose
choices depend on each other move at once, and a value outside its setting's choices, or
an act that leaves another setting's value outside its own, is refused naming the
setting, the value and the choices it has (`ARCH-R350`).

`settings-clear` takes the operator's value away, so the declared default is written again.
Each rehearsal names every entry the change regenerates and every service it restarts, and
answers an offer; the write takes that offer and refuses where what it would change moved since,
naming what moved, as the plugin writes do (`ARCH-R146`). Each write is journalled (`ARCH-R255`).

Each setting an answer moves carries `default`, what it falls back to while it holds no operator
value: the core's own value for one of the core's settings, the one default every reader whose
`needs` are met declares, each such reader's own where they differ, or none where nothing
declares one. A cleared setting is read with the value written again, a setting set to its
default with that said, and a reader whose `needs` are unmet is listed with `met: false`. The
default is part of what the offer answers, so a yes given before it moved is refused naming it,
and the journal keeps the default as it was at the act (`ARCH-R461`). The command line says the
same beside each setting it moves (`ARCH-R462`).
A value is written as exactly itself: nothing in it is substituted (`ARCH-R230`).

**A secret is not written by either settings write.** Naming a secret to `settings-set`
or `settings-clear` is refused, naming it (`ARCH-R256`). A secret only the operator
holds, which a service's environment names and which nobody has entered, holds that
service back until it is given (`ARCH-R351`). The operator gives it with `lemonfiber
settings secret <secret>`, which reads the value from standard input alone, asked for
without being shown at a terminal, and never from an argument, so it never reaches a
shell's history. The secret is named as the settings read and a service held back name
it. Only a secret an installed service's environment or an adapter's `upstream` names,
that only the operator holds, that holds no value and that a service is waiting for now,
or an adapter runs without until it is given, is taken: a name nothing declares, a
secret lemonfiber mints, one a recipe keeps, a credential granted from another service
and one already held are each refused, naming the secret and why, so this enters what is
missing and replaces nothing. The value is kept in the secret store and journalled by
the fingerprints of what it replaces and of itself, as setup keeps the secrets it is
given, and every running service that reads it is restarted. The answer names the
secret, whose it is, that a value is now held and each service restarted; neither it nor
any refusal, log line or journal entry carries the value (`ARCH-R942`).

The same act is the web API's `settings-secret`, taking `secret` and `value` in the request's
body alone: a value in a path or a query is refused before it is read, and a request carrying
one is never logged with it. It admits the operator alone, by the per-run token or an operator
session, behind the guards setup's answers pass (`Origin` and `Host` against the bound address,
and the cross-site forgery check); a member, a key scoped to one, and a `read` or an `act` key
are refused. Printing and replacing a credential stay at the terminal
([ADR-0069](../../00-overview/decisions/0069-a-secret-a-service-waits-for-may-be-entered-over-the-web-api.md),
amending [ADR-0031](../../00-overview/decisions/0031-a-plugin-and-a-choice-are-web-writes-a-credential-is-not.md)).
The web console and the app each offer it beside the service held back for it (`G11-R48`,
`N25-R41`).

The settings ride the operator's event stream as their envelope, a `settings` event, sent when
a client connects and whenever one changes, and only to the operator, by the per-run token or
an operator session: never on a member's stream and never to a key of any scope, so the stream
tells nobody what the read refuses them (`ARCH-R257`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R941** | `GET /api/settings`, `lemonfiber settings --json` and the `settings` event MUST carry each setting's `description` and each choice's, where one is declared: a service's setting's from its manifest (`ARCH-R940`), and one of the core's own from the closed list of them, which MUST describe every core setting and every choice one offers under the same rules. The command line MUST show a setting's description beside it wherever it lists the setting or asks for it, `lemonfiber settings` and each service held back waiting for it among them, and a choice's beside that choice in `lemonfiber settings` and wherever setup asks for the setting; a service waiting for a setting, and each question setup asks of a setting, MUST carry the setting's description with it, and each choice a question offers its own. Every surface MUST show a description as text alone: it MUST NOT read markup in it, make a link of an address in it or fetch anything it names. |
| **ARCH-R942** | `lemonfiber settings secret <secret>` and `POST /api/actions/settings-secret` MUST enter the value of a secret an installed service's environment or an installed adapter's `upstream` names, that only the operator holds, and either holds no value and is one a service is waiting for or an adapter runs without until it is given (`ARCH-R317`), or is one the filler of `network.egress-guard` signs in with, held or not, which MUST be tried before it is kept (`A3-R1`) and MUST leave the one in force where it is until then; and MUST refuse, naming the secret and why, a name no installed service declares, one asked for only under settings that do not hold what it `needs`, a secret lemonfiber mints, one a recipe keeps, a credential granted from another service, and any other that already holds a value, naming the command that replaces it, or that none does; the command MUST read the value from standard input alone, without echoing it at a terminal, and the action from its request body alone, refusing one given in a path or a query; the action MUST admit the operator alone, by the per-run token or an operator session, behind the `Origin`, `Host` and forgery guards setup's answers pass, and MUST refuse a member, a key scoped to one, and a `read` or an `act` key; each MUST keep the value in the secret store, journal it by the fingerprints of what it replaces and of itself, and restart every running service that reads it; each answer MUST name the secret, whose it is, that a value is held and each service restarted, and no answer, refusal, log line or journal entry MUST carry the value. |

## Related

- [The web API](web-api.md) — the contract this page is part of
- [Plugin manifest: a service](plugin-manifest-service.md) — the settings a service's environment reads
