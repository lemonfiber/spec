# Contract: `plugin.toml` — `[[secret]]` and `[[override]]`

**Status:** Accepted

Part of the [`plugin.toml` contract](plugin-manifest.md): the secrets a plugin holds and
the bundled things it changes, each declared before it is held. The requirements this
page describes are listed with the rest of the contract's, under
[Requirements](plugin-manifest.md#requirements), but for those at the end of this page.

## `[[secret]]` and `[[override]]` — declared before they are held

```toml
[[secret]]
id   = "api-key"
of   = "komga"
why  = "Read the library counts the dashboard panel shows"

[[secret]]
id   = "series-key"
of   = "sonarr"
for  = "subtitle.find"
why  = "Read the series it finds subtitles for"

[[secret]]
id     = "upstream-key"
of     = "sabnzbd"
minted = true
why    = "The key the adapter signs in to SABnzbd with"
carried_from = { file = "/config/sabnzbd.ini", format = "ini", key = "misc.api_key" }

[[override]]
id   = "homepage.services"
why  = "Add its own entry to the bundled dashboard"
```

`F3-R17` fails validation on a secret captured but not declared, and `F3-R18` on
a bundled thing changed but not declared. Both need somewhere to declare one.

A secret a service's
[`env`](plugin-manifest-service-environment.md#environment--four-kinds-of-value) names
is declared here too. Its value is one lemonfiber mints, one a recipe captures, a
credential `F14-R18` or `F14-R20` lets cross to the plugin, or, where none of those
supplies it, one the operator enters at install without it being shown. One declaring
neither `minted` nor `recorded_with` holds no value until the operator enters it, and a
recording, a proof running the service's own program and an adapter lent for an import
give it none either: no variable or `upstream.json` field holds it, and a placeholder
naming it in a starting file is written empty (`ARCH-R933`). Whatever its source, it
reaches the container only through the service's own secrets file (`ARCH-R247`). One
only the operator can enter that the service needs to start declares `recorded_with`,
the stand-in a recording runs it with
([`ARCH-R336`](plugin-manifest-service-environment.md#environment--four-kinds-of-value)).
One the service needs only beside some settings' values declares `needs`, as a setting
reference does: the egress guard's WireGuard key is asked for only where
`gluetun:vpn-type` is `wireguard`, and its OpenVPN username and password only where it
is `openvpn`. Where `needs` is not met, nobody is asked for the secret and it is not
written, though a value already held is kept (`ARCH-R349`); where it is met and no value
is held, the service waits for it, named (`ARCH-R351`). A secret handed to an adapter in
its `upstream` holds the adapter back as one in a service's environment holds that
service (`ARCH-R932`), and its field is left out of `upstream.json` while its `needs`
are not met. One the adapter does not need to start, which declares neither `minted` nor
`recorded_with`, holds nothing back: the adapter runs without its field until the
operator gives it, and an install says so (`ARCH-R317`). A starting file names no secret
that declares `needs`: it is written once, before a setting changes, and a hash of a
value nobody gave is a password anybody can use (`ARCH-R998`). A value captured or
entered is held in the secret store in the plugin's namespace, as `<plugin id>:<secret
id>`. An assembled part's plugin id is its service's, so the egress guard's key is
`gluetun:wireguard-key` whether the bundle assembles the part or installs it. Of an
assembled part's secrets, only one the operator enters is held in the store; one whose
`of` names another service, as the curators' keys Unpackerr and Recyclarr declare do, is
a credential that crosses (`ARCH-R275`).

**A minted secret is lemonfiber's to make.** `minted = true` declares a credential the
plugin's own service is given rather than one it hands out: lemonfiber makes the value
at install, before any of the plugin's services first starts, as 32 lowercase hex
characters from the operating system's random source, and holds it in the secret store
as `<plugin id>:<secret id>`. `minted = "password"` declares one for a service whose own
rules refuse a value of one character class, as an administrator password often is: 32
characters from the same source, holding at least one uppercase letter, one lowercase
letter, one digit and one of `-`, `_`, `.` and `~`, which every environment file, URL and
form takes as written. `minted = "email"` declares one for a service whose own rules refuse an
account name that is not an email address, as Komga's administrator is: 32 lowercase hex
characters from the same source, then `@<plugin id>.invalid`, a domain no mail is ever
delivered to (RFC 2606), so what the credentials read shows is exactly what signs in.
`minted = "name"` declares one for a service whose own rules refuse an account name as long
as a key, as Trackarr takes at most 20 characters: 16 lowercase hex characters from the same
source. Only a secret handed to an adapter as `username` declares it.
Nobody is asked for it and nothing shows it. It reaches the
service through its `env` (`{ secret }`) or a [starting file](plugin-manifest-service.md#a-secret-in-a-starting-file),
and the adapter that `fronts` the service through its `upstream`. A minted secret's `of`
names the plugin's own service it is the credential of, and no recipe captures it. A part installed
over the data its service already has keeps the credential its service already answers to, secret by secret, by the adapter's
`upstream` field each one fills: a `username` or `password` is the account lemonfiber set up
on the service, and any other is the credential the service wrote itself, read from where
the secret's `carried_from` says. The install files each under its secret once, after what the
operator gave and what a removal kept (`ARCH-R315`).

**A part claimed against an account outside the house takes a code that lapses.** A
service that is made the household's by a code an outside account issues, as a Plex
server is claimed with the code plex.tv shows its owner, declares that code as a
`[[secret]]` with `lapses_s`, the seconds it holds once issued, and `recorded_with`, the
stand-in `plugin record` hands it. lemonfiber cannot mint it and does not keep it: the
operator enters it, without it being shown, only at an act that asks `claim` of that
part while it is `Open`, and it reaches the adapter that fronts the service through its
`upstream` alone. Once that claim answers, or once `lapses_s` has passed since it was
entered, it is removed from the secret store and from `upstream.json`, and a later act
finding the part `Open` asks for a fresh one. The credential the service then writes for
itself is read by the adapter from the configuration directory it shares
([`ARCH-R339`](plugin-manifest-service.md)), and never crosses a call (`ARCH-R364`).

**`tried` says how a secret the operator enters is tried before it is kept.** It declares
one request, which lemonfiber makes from where the service stands and reads nothing but the
status of (`ARCH-R1080`). One that declares none is kept and shown as not tried
(`ARCH-R1081`).

```toml
[[secret]]
id    = "thetvdb-key"
of    = "medusa-adapter"
why   = "Look up series on TheTVDB"
tried = { url = "https://api4.thetvdb.com/v4/login", json = { apikey = { secret = "thetvdb-key" }, pin = { secret = "thetvdb-pin" } }, taken = [200], refused = [401] }

[[secret]]
id    = "thetvdb-pin"
of    = "medusa-adapter"
why   = "Sign in to TheTVDB with a key that asks for a PIN"
tried = { with = "thetvdb-key" }
```

| Field | What it holds |
|-------|---------------|
| `url` | The one address asked, over `https`, at a DNS name |
| `headers` | Header names and their values |
| `json` | One object of names and values, sent as `application/json`; the request is a `POST` where it is given and a `GET` where it is not |
| `taken`, `refused` | The statuses that say each: one or more of each, none in both, none below 200 or from 300 to 399 |
| `with` | In place of all of these, the secret of the same service whose request this one is part of |

A value is a string or `{ secret = "<id>" }`, with `within` where the secret stands inside a
longer value, as in `Bearer {secret}`.

**`carried_from` says where a service that was here before keeps its own credential.**
`file` is a path inside the replaced service's container, beneath its `config_path`; `format` is `xml`,
`json`, `yaml` or `ini`; `key` is the dotted path to the value in that file:
`Config.ApiKey`, `main.apiKey`, `auth.apikey`, or for `ini` the section and entry,
`misc.api_key`. An install over that service's data reads the file from the service's configuration directory on the
host and refuses one that leads away. Where it holds no value, the install takes the
credential lemonfiber recorded for the service, and mints one only where neither holds any.
A secret whose service writes no credential of its own, as one lemonfiber minted and
handed it, declares none and is carried as the credential lemonfiber recorded. `plugin record` and a proof mint a throwaway one for
their own container, as they take a throwaway copy of its starting files.

**A credential that crosses is read where it is held.** One `F14-R18` or `F14-R20` lets
cross is not copied into the secret store. lemonfiber reads it from the store that holds
it each time it writes an entry naming it, so replacing it regenerates every entry that
reads it, and no stale copy is left behind (`ARCH-R277`).

**A credential the stack records is named for what it reaches, never for its service.**
A key or password lemonfiber keeps for a service of the stack or of a first-party plugin
is named `<CAPABILITY>[_<QUALIFIER>][_<N>]_<ENDING>`:

- **The capability** the service provides first, in the order its manifest lists them,
  in upper case with `_` for `.` and `-`; an administrator's password on the service
  filling `identity.source` is named for `identity.source`.
- **The qualifier** the capability's contract tells its fillers apart by: for
  `library.curate` the media type the service files first, for `media.serve` none on the
  service filling `identity.source` and the media type it serves first on any other, and
  none for any other capability.
- **An ordinal**, `2` and onwards, only where two services would take one name: each
  after the first, in the order it was installed, recorded with the service once and
  kept while it is installed (`ARCH-R347`).
- **The ending**: `API_KEY`, `PASSWORD`, `USERNAME` or `ADMIN_PASSWORD`.

So the curator filing television keeps its key as `LIBRARY_CURATE_TV_API_KEY`, the torrent
client's password is `DOWNLOAD_TORRENT_PASSWORD`, the media server's administrator
password is `IDENTITY_SOURCE_ADMIN_PASSWORD` and an audiobook server's is
`MEDIA_SERVE_AUDIOBOOKS_PASSWORD`. A plugin's own setting and secret names keep its id as
their namespace (`gluetun:wireguard-key`), and so does what a third-party plugin's own
services hold: the plugin chose that id, and it is the plugin's to keep.

**A third-party plugin is granted what crosses to it.** A `[[secret]]` whose `of` names
another service declares `for`, the capability one of the plugin's own services provides
that the credential is needed to fill. A third-party plugin declares at most one such
secret for each capability it fills; a manifest declaring two for one capability, or a
`for` naming a capability none of its services provides, is refused at install and
update, naming the secret (`ARCH-R322`). A first-party plugin may leave `for` out,
because `F14-R18` lets the stack's credentials cross to it whole.

What crosses to a third-party plugin is a grant, and the operator gives it. The install
or update reading names each credential that would cross as `<setting>@<plugin>`, with
what it is for and the service whose credential it is; the credential is named by its
setting, as the [credentials read](web-api.md) lists it, never by value. The act takes an
approval (`--approve LIBRARY_CURATE_TV_API_KEY@comics`) or a decline
(`--decline LIBRARY_CURATE_TV_API_KEY@comics`) of each, and refuses while any is neither
(`ARCH-R323`). An update names every grant its secrets ask again and takes none over
unapproved: one the operator leaves out stops crossing when the update is made. Each grant given or ended is journalled with the operation that gives or
ends it, by credential and plugin, so undoing that operation ends or restores the grant. A
granted credential crosses as one `F14-R18` lets cross does: read where it is held, into
the plugin's secrets file and into each connection an ask of the plugin makes to the
service whose credential it is.

**An ask names what it would carry.** A third-party plugin's asks are granted as its
secrets are, and what they would carry is derived by the core, never declared: the core
settles each ask against the wiring the act would leave, and names every credential a
connection made for it would carry, once for each credential and service whose it is,
with the plugin's service that asks and the capability it asks for. A request service
asking the identity source is set up by signing in through the media server as its
administrator (`ARCH-R915`), so where it is a third-party plugin's the install or update
also names the username and password of that administrator, under the setting the
password is kept under, and the request service is signed in through the server only
once that is approved; declined, it is set up without it and its sign-in is reported
`not-granted` with the cure. An ask whose connections would carry no credential names
nothing. Each is approved or declined by its
own name; no wildcard and no one approval stands for more than one. A credential
declined does not cross, the install or update goes on without it, and each connection
it would have carried is reported `not-granted` by the seed with the cure, and it waits
on the credentials read as a later one does (`ARCH-R922`).

**A grant is for one service's credential.** A grant holds the setting and the service
whose credential it was when the operator approved it, and the credential crosses on it
only while that service holds that setting. Settings are named for what a service
reaches (`ARCH-R342`), so a curator replacing another for the same media type is handed
the same setting name; its credential still does not cross on the approval given for the
one it replaced. Nor does the credential of a service an `each` ask comes to reach after
the act, a curator installed later. Each waits: the credentials read lists it as
waiting, with the plugin, its service that asks, the capability and the service whose
credential it is; the seed reports its connection `not-granted`; and
`lemonfiber credentials grant <plugin> <setting>` and the `credentials-grant` action
approve it, rehearsed and taking an offer as a revoke does. An update names, of what its
asks would carry, only what no grant it holds covers, and is refused while any of it is
neither approved nor declined; a grant for an ask the updated plugin no longer makes ends
with the update. A grant recorded without the service whose credential it is counts as
none: nothing crosses on it, and what it would have carried waits like any other
(`ARCH-R923`).

**What an ended grant leaves.** A grant ends when its plugin is removed, when the service
whose credential it carries is removed or passed over, when it is revoked, and when the
operation that gave it is undone. lemonfiber writes the plugin's secrets file and
environment entries again without the credential and restarts its services that read it,
and the next seed reports each connection the credential carried `not-granted` with its
cure. An install that is undone and had also minted a secret for the plugin takes the
plugin's containers off instead: the secret they start on goes back with it, so nothing is
left to restart them on, and each file of the plugin that remains is written without either
credential. The entry a connection made inside the plugin's service is left as it is: no
capability contract deletes one. lemonfiber cannot take back a copy the plugin's service
already keeps, in that entry or elsewhere in its own database or configuration, so every
end says that the plugin may still hold the credential and offers
`lemonfiber credentials --rotate <setting>`; lemonfiber does not rotate it unasked, since
a rotation restarts the credential's owner and everything else that holds it
(`ARCH-R924`). No reading, report, journal entry or log line carries a granted
credential's value, and the command line, the web API and the companion read one shape
of every grant asked, given, declined, waiting and ended (`ARCH-R925`).

**An operator credential is granted to the filler it is handed to.** The core hands two
credentials the operator gave to a capability's filler over its contract: the Usenet login,
through `download.usenet`'s `set_provider`, named by its password's setting `USENET_PASS`,
and the operator's indexer, through `indexer.search`'s `add_indexer`, named
`INDEXER_APIKEY`. The stack's own services and a first-party plugin's are handed them
whole. A third-party plugin's service, the filler or the service its adapter fronts, is
handed one only on a grant whose owner is the operator: the install or update that would
leave a service of the plugin filling the capability names it as `USENET_PASS@<plugin>` or
`INDEXER_APIKEY@<plugin>`, as the operator's own, with the capability and that service,
whether or not the settings hold it yet, and takes its approval or decline as every
grant's; an update names it only where no grant the plugin holds covers it. A grant says
whose credential it carries: a service's, which `of` names, or the operator's, with no
`of`, and the command line, the web API and the companion say an operator's credential is
the operator's own. The credential crosses on such a grant only while a service of the
plugin fills the capability; once none does, removed or passed over for another, the grant
ends as every grant does, and a plugin chosen again waits for a fresh approval
(`ARCH-R945`). Declined, never asked, as for a plugin installed before this rule, or ended,
the credential is withheld: the core hands that filler nothing, the seed reports it
`not-granted`, a `lemonfiber config set` of the credential reports it not updated, the
credentials read lists it as waiting and the doctor warns of it, each saying why and naming
`lemonfiber credentials grant <plugin> <setting>` (`ARCH-R946`).

**A grant is revoked at the credentials surface.** `lemonfiber credentials revoke
<plugin> <credential>` and the `credentials-revoke` action end one grant: every entry and
connection of the plugin is written again without the credential, the plugin's services
that read it restart, and the whole is journalled as one operation that undo reverses.
It is rehearsed and takes an offer as a plugin write does. The plugin stays installed,
and each capability the credential was for is reported unfilled for that reason; a
plugin and credential with no grant between them are refused, naming the grants the
plugin holds (`ARCH-R324`). The credentials read lists every grant beside the credential
it crosses: the plugin, the capability it is for and when it was approved, with no value
(`ARCH-R325`).

**Every credential lemonfiber holds is a secret.** The indexer key and the Usenet password
the operator enters, an administrator's password lemonfiber mints and a rotation's pending
replacement are held in the secret store, under `INDEXER_APIKEY`, `USENET_PASS`, the name
`ARCH-R342` gives the password, and that name followed by `_PENDING`, and never in the
stack's environment file. One somebody writes into that file is moved into the store
(`ARCH-R276`).

**The journal holds a secret's keyed fingerprint, never its value.** A secret's change
is journalled with the keyed fingerprint of the value before and after it, an
HMAC-SHA256 under a random key only the secret store holds, made with the store and
never journalled, shown or exported, so a journal that travels without the store says
nothing about any value; never with the value, sealed or otherwise, and never with a
fingerprint anybody without that key can compute. The secret store
keeps each secret's one previous value. Undoing the change restores it only while the
values held still match the fingerprints the entry recorded; otherwise the undo says the
secret must be replaced at the terminal, naming it (`ARCH-R276`).

**What counts as capturing, and what counts as changing.** A recipe is
declarable before it is runnable and its block is where both verbs are written,
so both rules are decided by reading the manifest rather than by watching one
run:

| Declared | Held to |
|----------|---------|
| `[[secret]]` | every `[[recipe.step]].capture` |
| `[[override]]` | every `[[recipe.step]].call` whose method is not one that only asks and whose `to` is a service the stack ships |

A secret is matched on the captured value's **name** and nothing else. `of` and
a capture's `origin` both answer *whose*, and they answer it in different
vocabularies — one names a service, the other a kind of source — so holding them
to each other would be inventing a correspondence this contract does not state,
and refusing manifests for not keeping it. What both do name is the value. A
capture whose name no `[[secret]]` carries is refused, naming the value and its
origin.

Every captured value, rather than the ones that look like credentials. There is
no field saying which is which and there should not be: a library id read back
from a first-run flow is a value the plugin now holds and can carry somewhere,
and a format in which the author decides what is worth declaring is one where
the interesting cases are the ones nobody declared.

An override names an owner and what of theirs, and the **owner** is the half a
call can be held to by reading, because a path is a route on a service rather
than the name of a setting. Three destinations, and only one of them is this: a
call to one of the plugin's own services changes what the plugin installed and
is what a recipe is for; a call to a DNS name outside the stack leaves the
machine and is declared as a host rather than as an override; a call to a
service the stack ships is refused, naming the call and the service, unless an
`[[override]]` names that owner. The verbs that change are written as the
complement of the ones that only ask, so a verb added to what a call may use is
a change its author has to declare rather than one nobody is told about.

So both blocks are absent from a manifest declaring no recipe, and are filled in
one that declares a recipe which captures or changes anything. An earlier
reading of this section — that both are in practice always absent until `F8`
arrives in `0.18.0` — held only while a recipe could not be written down at all.
They are in the format for the reason they always were: a rule that cannot be
stated for want of a field is not being enforced, and adding the field later
would make every manifest written against this version wrong.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1018** | A credential entered over the one held with `lemonfiber config set` MUST be put in force as a replacement is ([`ARCH-R318`](plugin-manifest.md)): each running service that reads it as it starts, and each running inside the network of one, MUST be stopped before the value is written and started again after, starting none that was not running. The answer MUST name each service that reads it with whether it holds the new value, and each that did not come up again with why and `lemonfiber up --service <id>`. A rehearsal, and a change that waits for a yes, MUST name each service it would stop. Where one will not stop, the value MUST NOT be written and everything stopped MUST be started again. Where what runs cannot be read, a credential that a service of the stack or of a plugin is reached with MUST NOT be replaced so, nor such a replacement undone: each MUST be refused before anything is written, with the value in force kept, and a rehearsal of either MUST say so. What the operator signs in to a VPN with (its key, the key shared beside it, its user name and password) MUST NOT be written then, over one that is held or where none is, since only a tunnel it opens proves it (`A3-R13`): it MUST be refused with the value in force kept, saying that the container engine has to answer before it can be tried. Any other credential the operator brings from outside the machine (the indexer's key, the Usenet password), any other secret entered where none is held and a setting MUST still be written then; the answer, its rehearsal and the reading a yes is given to MUST say that what runs could not be read, with why, and MUST name each service that reads it, which may go on without the new value, with `lemonfiber up --service <id>`. Undoing a credential so entered MUST restart each running service that reads it. A yes given to a reading that named other services to restart than stand when it is answered MUST be refused, saying that this is what changed. |
| **ARCH-R1020** | Every key the core makes for a plugin's service, with which it tells the core events ([`ARCH-R409`](web-api.md)) or reads its metrics (`ARCH-R548`), MUST be in the inventory `lemonfiber credentials` gives (`A7-R1`) for as long as it opens anything, as the files of keys hold it and not as the record of installed plugins does, whether or not the service runs behind a fence and whether or not lemonfiber manages it: by the plugin and the service it was made for and by what it opens, never by its value, and with the command that revokes it. A key of a service nothing installed here brings MUST be listed as that, and `lemonfiber credentials revoke <service> core`, by the service's own name, MUST drop it. Where a file of keys cannot be read the inventory MUST say so and why, and no other credential's rotation or revoke MAY be refused for it. `lemonfiber credentials revoke <plugin> core` MUST drop every such key of the plugin, whether or not the plugin holds the approval [`ARCH-R990`](plugin-manifest.md) names, which the command ends too where it does; it grants nothing, so it MUST NOT ask for an approval. Its answer MUST say, in this order: that the old keys open nothing any more; what each service cannot do until it has a new one; what gives it one: `lemonfiber seed`, or letting the service through again where the revoke ended its approval, or nothing where the operator declared it unmanaged; and that an operator who wants it to last declares the service unmanaged first. Removing a plugin and undoing its install MUST drop that key before anything of the plugin is taken away, and an update to a version whose service no longer asks for one before the update is recorded. Where an update that dropped a key is put back, the version put back MUST be given a new key, or the answer MUST say that `lemonfiber seed` gives it one. A dropped key MUST be refused from the next request on, and nothing MAY bring it back: undoing the removal or installing the plugin again MUST have a new one made. Where a key cannot be dropped, the act MUST NOT be reported as a success, and MUST name the service, that its key may still open what it opened, and what to do. A service the operator declares unmanaged MUST keep its key until it is revoked, its plugin removed or a backup of the whole stack restored. Restoring a backup that holds lemonfiber's own configuration MUST drop every one of these keys in the copy it makes, before the first rename ([`ARCH-R1012`](service-files.md)), so one that is turned back drops none, and MUST say what each service cannot do until it has a new one and what gives it one, as a revoke says it. A restore of one service MUST drop none of these keys. Where that service comes back with a key that was replaced since the backup, or where that cannot be told, the restore MUST say so by the service's name, with what gives it a new one, as a revoke says it. |
| **ARCH-R1079** | A `[[secret]]` MAY declare `tried`, the one request that tells whether its value is accepted. lemonfiber MUST refuse the manifest as `PLUGIN-3`, naming `secret <id>.tried`, where: the secret is minted, lapses, crosses from another service, or is not read by the plugin's own service its `of` names; `url` is not `https` at a DNS name with neither user, query nor fragment, names a host that service's `reaches` does not name as a whole word, whatever its case, or, where the service declares `egress`, one that its `egress` does not carry it to; a value stands anywhere but in a header or in `json`; a value names a secret of another service or one no `[[secret]]` declares, or the secret itself is in none; a status is in both lists, is outside 200 to 599 or is a redirect; or the service declares `egress` and needs the secret to start (`recorded_with`), since the egress runs only beside a service that has started. It MUST also refuse it where: `url` is not written exactly as it is asked, which is `https://`, the host in lower case as a DNS name of at least two labels, a port only where it is not 443, and a path with no `.` or `..` part and with every character a URL encodes already encoded, where a path of `/` alone may be left off; `taken` or `refused` is empty; a header's name is empty or holds anything but ASCII letters, digits and hyphens; a string, or the `within` a secret stands in, holds a control character; a `within` does not hold `{secret}` exactly once; or `with` names the secret itself, one no `[[secret]]` declares, one of another service, one that declares no request of its own, or one whose request leaves this secret out. No field MAY put a secret in a URL. |
| **ARCH-R1080** | lemonfiber MUST make the request `tried` declares before it keeps the value, once, from a container of the `fence` image it runs for that alone and never from the core or the engine's host. That container MUST stand where the service stands: inside the guard's network where the service runs in one, and only once every way out of it but the tunnel is refused (`ARCH-R236`); otherwise on the service's own networks, behind the rules its fence holds it to where it runs behind one, and through its egress where it declares one. It MUST hold no other secret, no mount and no capability but the one its own rules need. The value MUST reach it over standard input alone, and MUST NOT be in its arguments, its environment, what the engine says of it, a log, an error or the journal. It MUST connect only to a public address of the host named, MUST hold the host to its certificate, MUST follow no redirect, MUST end within `TRIED_WITHIN`, 20 seconds from connecting to the answer's last byte read, MUST read and discard at most `ANSWER_MOST`, 16 KiB, of the answer, of which only the status is used, and MUST say nothing else of it. The container MUST be removed by its name, with everything it wrote, whether the request ends, fails or runs past `TRIED_WITHIN`. A rehearsal MUST ask nothing and MUST say what would be asked and of which host. |
| **ARCH-R1081** | A status `tried` lists as taken MUST have the value kept as `tried`. One it lists as refused MUST NOT be kept, MUST leave the value in force where one is, and MUST be answered as `rejected`. Any other status, no answer, and a network the request cannot be made from MUST be answered as `unreachable`, with why and what to do, and the value MUST NOT be kept (`A3-R13`). Where the request holds another secret whose `needs` are met and that holds no value, nothing can be asked yet: the value MUST be kept as `not-tried`, naming the other, and the request MUST be made when the last of them is entered; where it is then refused, that last one MUST NOT be kept, and the answer MUST say that either can be the wrong one. A secret whose `needs` are not met MUST be left out of the request. A secret only the operator enters that declares no `tried` MUST be kept as `not-tried`. The settings read, the command line, the web API and the companion MUST show each secret the operator enters as `tried`, `not-tried` with why, or `refused` where the last value entered was refused and none is held. What is recorded MUST be bound to the value by its keyed fingerprint (`ARCH-R276`), so a value put back by an undo or a restore is shown as `tried` only where that very value was, and MUST never hold the value. |
| **ARCH-R1105** | Removing a plugin MUST keep each secret lemonfiber minted for a service whose configuration directory or mount tree still holds a file, and MUST forget every other secret of the plugin, one the operator gave among them. What is kept MUST lie in the secret store, apart from every secret in force, with the source the plugin was installed from and the paths of that data. But for the install that takes it up and the credentials read that lists it, nothing MAY read it; it MUST be written into no other file and MUST be redacted wherever a held secret is. An install of a plugin of that id MUST take it up only where the plugin removed and the one installed are both first-party (`ARCH-R374`) or name the same source, and otherwise MUST leave it where it is and MUST say whose data lies there. It MUST be taken away from there only once that install is recorded, so an install that is put back loses none of it. An account the operator gives (`ARCH-R1106`) goes before one kept. That data counts as gone only where lemonfiber can read its place and finds no file there. Where the data root is not there or no longer on the mount it was kept on (`B8-R17`), or a path cannot be read, it MUST NOT count as gone: what was kept MUST stay kept, at the removal as well, MUST be listed as kept with why its data could not be seen, and MUST NOT be minted afresh. Once the data is gone, the credentials read MUST NOT list what was kept for it, the next act that writes to the stack MUST forget it, and an install MUST mint afresh. An act of lemonfiber that deletes that data MUST forget it in the same act, after the data. The reading and the report of the removal MUST name each secret kept, with where its data is, and each secret of the operator's that is forgotten. The credentials read MUST list each one kept as kept, with the plugin and the paths, that nothing uses it until the plugin is installed again, and that deleting the data drops it. It MUST be printed at the terminal alone, as any credential is, and a replacement of it MUST be refused. |
