# Contract: `plugin.toml` — validation

**Status:** Accepted

Part of the [`plugin.toml` contract](plugin-manifest.md): the rules a manifest is held
to before anything in it is acted on, and what each refusal names. The requirements this
page describes are listed with the rest of the contract's, under
[Requirements](plugin-manifest.md#requirements).

## Validation

Every violation is reported in one pass, each naming its location (`F3-R22`,
`F1-R9`). This includes the faults a strict deserialiser would otherwise raise
one at a time — an unknown field, an unknown enum value, a wrong type — because
a third-party manifest is far likelier to carry several of them than a
first-party one, and fixing a manifest one error per run is a guessing game.

| Rule | Failure |
|------|---------|
| `schema_version` supported | Both versions named |
| Every required field present | Field and its table named |
| No field outside the permitted set | Field named, with the permitted set |
| No unrecognised enum value | Value named, with the values available |
| `plugin.id` not already installed | Both origins named (`F5-R12`) |
| `service.id` collides with no other service in this manifest, the stack, or an installed plugin | Both named |
| `service.id` is one DNS label of lowercase letters, digits and hyphens, at most 63, beginning and ending with a letter or a digit (`ARCH-R986`) | Service named |
| No port the service publishes (`port`, each `publish.port`, and a `via` service's on its filler) is one another service publishes | Port and both services named |
| `publish` only where `port` is | Service named |
| `wiring.hostname` is not a name the stack's own proxy is written to answer on | Name given |
| At most one service declares a given core capability | Capability and both services named |
| `digest` present and well-formed | Service named |
| `bind` present when `port` is | Service named |
| `criticality` is `critical` only where `shape` is `egress-guard` | Value named, with the shape it needs and the four available without it (`ARCH-R97`) |
| `reaches` and `asks_for` declared together or not at all, `asks_for` not blank where declared | Service and the declared half named (`F2-R10`, `ARCH-R270`) |
| Every starting file lies under `config/<id>/` of a declared service, no path in the tree is a symbolic link, and no service's files number more than 64 or weigh more than 1 MiB in all | Path or service named, with the bound (`ARCH-R271`) |
| `certificate` names two different relative paths beneath the configuration directory, with no `..`, no interpolation and no starting file at either, and one to eight host names, on a service that does not provide `stream.guard` | `service <id>.certificate` named, with what is permitted (`ARCH-R356`) |
| `replaces` names an id the bundle reserves, or the plugin's own id where the bundle offers it, and the declaring service's own | `service <id>.replaces` named (`ARCH-R222`) |
| `data.from` is not above the service's own `tag` | `service <id>.data.from` named (`ARCH-R1047`) |
| `license` present | Plugin named |
| Every `forms` entry names a declared form, checked at install against the stack it joins | Both named |
| Every `[[reach]]` names a host a recipe calls or carries a value to, once, with a `stops` line | Host named |
| Every entry in `requires.capabilities` is offered | Capability named, never a version |
| `config_path` is one absolute path, not `/`, and outside the data root | Path named, with what is permitted |
| Every `mount.from` is a relative path inside the service's own mount tree, `./mounts/<id>`, with no `..`, no interpolation and none inside another of its sources | Mount named, with what is permitted |
| `writes` is declared exactly where `shares_config` is, and each of its paths is relative, with no `..` and no interpolation, and names a file or `<directory>/*.<ending>`, never a directory (`ARCH-R1132`) | Service and path named |
| Every `mount` says exactly one of `spared = true` and a `state` that is not empty (`ARCH-R1130`) | Service and mount named, with the two ways to say it |
| Every `mount.to` and `tmpfs` entry is an absolute path, not `/`, outside `/data` where the service takes data, and no other mount's target | Mount named, with what is permitted |
| `pictures` is declared by exactly one service of a plugin that provides `dashboard.show`, the one its speaker fronts or the speaker itself, and by none of any other plugin, and is held to `mount.to`'s rules | Service named, with what is permitted (`ARCH-R991`) |
| `dashboard_icon` is a file name of lowercase letters, digits, `.` and `-` ending `.png` | Value named (`ARCH-R313`) |
| Every file under `pictures/` is `<service id>.png` of a declared service, a regular file reached through no symbolic link, a PNG by its signature, 16 to 1024 pixels wide and high by its header, and at most 128 KiB | Path named, with the bound (`ARCH-R994`) |
| Every `env` name is a variable's name and none of `TZ`, `PUID` and `PGID` | Variable named |
| A `user_mode` table names two different variables' names, neither `TZ` nor one the service's `env` declares | Variable named |
| Every `env` value is a constant, `{ setting, default }`, `{ url_of }` (with `files` and `native` only) or `{ secret }`, and nothing else | Variable named, with the four kinds |
| `args`, where declared, holds one to sixteen entries, each a string of 1 to 256 characters holding no `$`, no `{{` and no control character | Service named, with the entry (`ARCH-R407`) |
| `container_hostname`, where declared, is one DNS label of lowercase letters, digits and hyphens, at most 63 of them, beginning with a letter and not ending with a hyphen, and none of `inf`, `infinity` and `nan` | Service named, with the name and what it breaks (`ARCH-R427`) |
| Every `{ secret }` names a `[[secret]]` the manifest declares | Variable and secret named |
| A `minted` secret's `of` names one of the plugin's own services, and no capture names it | Secret named |
| `minted` is `true`, `"password"`, `"email"` or `"name"` | Secret named, with the four |
| `minted = "name"` stands only on a secret an adapter's `upstream` is handed as `username`, and as nothing else | Secret named |
| `lapses_s` is a positive whole number of seconds, declared only beside `recorded_with`, on a secret that is neither `minted` nor `carried_from`, whose `of` names a service an adapter speaking `owner.claim@1` fronts and whose id that adapter's `upstream` names | Secret named, with what is missing |
| Every `{{secret:<id>}}` in a starting file names a `[[secret]]` the manifest declares whose `of` is the service the file lies under or, where an adapter names that service as its `rehearsal`, the service this adapter `fronts` (`ARCH-R316`), its form is absent, `pbkdf2` or `bcrypt` (`ARCH-R406`), and the file is UTF-8; no service's files hold more than 16 placeholders in all | File and placeholder, or service, named |
| `upstream` is declared only on a service that `speaks`, every field name is lowercase letters, digits and `_` starting with a letter, and every value is `{ secret }` naming a `[[secret]]` the manifest declares whose `of` is one of the plugin's own services | Service, field and secret named |
| Every `stand_ins` host is a DNS name, or `*.` followed by one of at least two labels, that no party and no service of the plugin answers to, its file sits beneath the plugin's source and holds `port`, `tls`, `headers` and `answers` in their shapes within 64 KiB, no answer holding both `body` and `text` nor `text` without a `Content-Type` in `headers`, and a service whose file says `tls` declares `trusts`, an absolute path; the hosts the plugin's services reach on one port all say `tls` alike, one host on one port has one file, and no host on a port is one label beneath a `*.` host on that port (`ARCH-R950`) | Service and entry named |
| Every `stand_in_env` name is upper-case letters, digits and `_` starting with a letter or `_`, is no variable lemonfiber writes and is not in the same service's `env`, and every host it names is in the `stand_ins` of that service or of the service it `fronts` and does not begin `*.` (`ARCH-R956`) | Service and variable named |
| Every `recorded_files` path and file is a relative path that does not step out through `..`, on a service that declares no `schedule` (`ARCH-R957`) | Service and path named |
| Every `recorded_replacements` path and file is a relative path that does not step out through `..`, on a service that declares no `schedule`, the plugin ships a starting file at each path, and each file names only secrets a starting file of that service may name (`ARCH-R963`) | Service and path named |
| Every `discovery` entry reads `<address>:<port>` under `udp` and `<address>` under `igmp`, each address within `224.0.0.0/24` or `239.255.255.250`, or `255.255.255.255` under `udp`, each port from 1 to 65535, no entry twice and 16 at most in all, and `discovery` holds no other key (`ARCH-R959`) | Service, key and entry named |
| Every `files` names a medium in `stack.toml`'s vocabulary, and only on `url_of` | Variable named, with the media |
| Every `[[ask]]`'s `media_types` lists at least one medium, each in `stack.toml`'s vocabulary and none twice | Ask named, with the media |
| Every `setting` is one the core publishes or in the plugin's own namespace | Setting named, with the namespace required |
| Every `one_of` lists at least one value and no value twice, at most one reference to a setting declares it, and a reference's `default` is one of its setting's values unless it declares `recorded_with` | Variable and setting named, with the values (`ARCH-R348`) |
| Every setting a `needs` names is one the same service reads and not the one the reference reads, and lists only values its choices hold where it declares them | Variable or secret named, with the setting (`ARCH-R348`) |
| `reached_at` is `true`, on one variable at most of a service the household reaches, beside no `one_of`, `needs` or `recorded_with`, and its `default` holds only host names and IP addresses, each with or without a port, with a comma between them | Variable named, with what was found (`ARCH-R1007`) |
| No `{{secret:<id>}}` in a starting file, or in a file that stands in for one in a recording, names a secret that declares `needs`, and every setting the `needs` of a secret in an adapter's `upstream` names is one that adapter reads | File, placeholder and secret named, or secret and setting (`ARCH-R998`) |
| Every `url_of` names a core capability its service does not ask `each` of, and is held to every rule an `[[ask]]` is | Variable and capability named |
| `user_mode` is `uid` where the service speaks a contract or is `confined` | Service named |
| A `confined` service declares no `shape` | Service named |
| `memory_mib`, `mem_limit_mib` and `needs_free_mib` above zero where declared | Service named |
| A `command` health holds `run`, held as `args` is, and no `path`, and no other kind holds `run` | `service <id>.health` named (`ARCH-R952`) |
| `with` names another service of the same plugin, not the service itself, and no chain of `with` comes back to where it started | `service <id>.with` named (`ARCH-R978`) |
| `offers` is declared only on a service that `speaks`, and names each contract it speaks and no other, `capability@major`. Its `operations` are at or below the minor the service names for that contract, and `unshown` names only operations that `operations` holds, each with a reason that is not empty. An operation the contract does not hold is refused. Contract names, operation names and reasons are plain text as `ARCH-R940` holds a description: at most 280 characters, with no line break, no tab, no control character and none Unicode draws as nothing, those that turn the direction of text among them | `service <id>.offers` named, with the contract and the operation (`ARCH-R1094`) |
| `accounts_in` is declared only on a service a speaker of `owner.claim@1` claims, and names other services of the same plugin, not the service itself, each declaring a `mount` | `service <id>.accounts_in` named, as `PLUGIN-3` (`ARCH-R987`) |
| `accounts_at` is declared only on a service that speaks `identity.source@1`, is a DNS name, and is named in that service's `reaches` | `service <id>.accounts_at` named, as `PLUGIN-3` (`ARCH-R1021`) |
| `own` is declared only on a service an adapter of the same plugin speaking `server.connect@1` fronts. Its `from` is whole numbers separated by dots, its `majors` hold the major of `from`, its `told_at.path` begins with `/` and holds no space, `?` or `#`, and `told_at.id`, `told_at.version` and `told_at.name` are each a JSON pointer to a part of the answer, never to the whole of it | `service <id>.own` named, with the key and what it breaks (`ARCH-R1070`) |
| `network.via` names a capability in its closed set, one the service does not provide | Service and capability named, with the set |
| `network` declares `via` or `fenced`, never both | Service named |
| `network.internal` is `true` or a table of `setting`, `description`, `on` and `off` and nothing else: a setting in the manifest's own namespace that no variable and no other service of the manifest reads, and three texts a description may hold (`ARCH-R940`) | `service <id>.network` named, with the key and what it breaks (`ARCH-R995`) |
| `shape` is declared only where that shape permits | `service <id>.shape` named |
| Every `provides` entry is a published core name or namespaced with the plugin's id | Capability named, with the namespace required |
| Every `[[proof]]` carries `id`, `title`, `expect`, `why` and exactly one of `request` and `run` | Proof and field named |
| At least one `[[proof]]` constrains the body or the output rather than only the status or the exit | Every status-only proof named |
| A `run` carries one to 64 `args`, each at most 4096 bytes with no NUL, and a `timeout_s`, where given, from 1 to 120; only a `[[proof]]` carries one | Proof and field named |
| A run's `expect` uses only `exit` and `stdout_starts_with`, and a request's uses neither | Assertion and key named |
| Every `expected` entry carries `fixture`, `verdict`, `constraint` and `reason`, its `verdict` is `fails`, and its `fixture` names a recording that exists | Assertion, entry and field named |
| Every `expected` entry names a constraint its assertion's `expect` makes, with a `place` exactly where that constraint is key-wise | Assertion, entry and constraint named, with the constraints the assertion makes |
| No two `expected` entries of one assertion name the same recording | Assertion and recording named |
| `wiring.hostname` is a single DNS label | Value named |
| A `loopback` service declares no `wiring.hostname` | Service named, and the tier that governs |
| Every `[[wiring]]`, `[[proof]]` and contributed check names a declared service, and names one where the plugin declares more than one | Name given, with the services declared |
| No service is wired twice | Service named |
| Every `[[ask]]` names a declared service, and names one where the plugin declares more than one | Name given, with the services declared |
| Every `ask.capability` is a core name the published vocabulary carries | Capability named: a namespaced one as naming a plugin, a removed one with its generation, an unknown one with the names carried |
| No service asks for the same capability twice | Service and capability named |
| No service asks for a capability it provides | Service and capability named; nothing asks itself |
| `request.accept` is one media type, not a list and not a wildcard | Value named, with what is permitted |
| Every expectation key names a place an answer could hold | Key named, with what is wrong with it |
| Every secret captured is one `[[secret]]` declared (`F3-R17`) | Value and its origin named |
| Every bundled thing changed is one `[[override]]` declared (`F3-R18`) | Setting and its owner named |
| A third-party plugin's `[[secret]]` whose `of` names a service outside it declares `for`, naming a capability one of its services provides, and no two name one capability (`ARCH-R322`) | Secret named, with the capability and the plugin's own |
| Every core name in `provides` has a `[[claim]]`, and every `[[claim]]` a name in `provides` | Both halves named |
| Every probe a claimed capability declares is bound, and no other | Probe named, with the ones it declares |
| Every binding's status and body constraint are within what its probe permits | Probe named, with what it requires |
| No claim whose capability a service an adapter of the plugin `fronts` provides binds a probe whose vocabulary entry says `credential = "operator"` (`ARCH-R302`) | Probe and adapter named |
| Every `[[contribution]].at` names a published extension point | Point named, with those that exist |
| Every contributed identity is namespaced, and none is one the point records as bundled | Both named |
| Every `doctor.check` carries a `doctor.remedy` naming it | Check named |
| A `[[recipe]]` is declared and `requires.capabilities` does not name `recipe.run` | Capability named, never a version |
| Every `{{name}}` in a call is an earlier capture or an input, and a pair carries it to that call's `to` (`F8-R5`) | Value and destination named |
| No `{{name}}` in a call's `to`, or in its `path` but for a query value (`F8-R2`) | Step and field named |
| No `{{name}}` in a header's name (`F8-R2`) | Step and header named, as `PLUGIN-33` |
| Every call's `path` is a plain absolute path (`F8-R2`) | Step named, with what is wrong with it, as `PLUGIN-37` |
| A recipe `on = "claim"` is declared only where a service of the plugin speaks `owner.claim@1` (`F8-R21`) | Recipe named, as `PLUGIN-53` |
| Every `origin` is one of the four, and agrees with where the value comes from (`F8-R3`) | Value named, with both origins |
| A credential-store value, and every capture from a call that carried or read one, is carried, by a pair or a `{{name}}`, or read by a guard, only to the service it belongs to, and any other capture from a service in this stack only to that service or by a pair releasing it (`F8-R16`) | Value, the service it is held to and the destination named |
| A pair's `release` is on a capture from a service in this stack, by a call that carried and read no credential-store value, carried to another destination, and nowhere else (`F8-R16`) | Pair named |
| Every credential-store input's `of` is a service of the stack's whose credential lemonfiber holds, never one of this plugin's own (`F8-R3`) | Input and service named |
| `input[].secret` is a boolean, and only on an `operator` input | Input named |
| Every `to` is a service in this stack with a published port, or a DNS name of two labels or more (`F8-R4`, `F8-R8`) | Destination named |
| Every `when` names an earlier step or an earlier value | Guard and name given |
| Every `retry` is within the published bounds | Bound named |
| Every `capture.from` is an expectation key or `header.<name>` | Key named, with what is wrong with it |

A manifest that fails any of these is refused outright — never partly applied,
never applied on the strength of the parts that did parse (`F3-R2`).
