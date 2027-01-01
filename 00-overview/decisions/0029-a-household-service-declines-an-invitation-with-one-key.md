# ADR-0029: A household service declines an invitation, holding one media-server key and nothing else

**Status:** Accepted
**Date:** 2026-09-25
**Decided:** 2026-09-25, by the maintainer, Wessel Verheij: with the D6-R15 rewording, the new C6 requirement, CorsHosts naming the household front-door origin, and Homepage holding no Jellyfin key. Revised 2026-10-05, by the maintainer: the service also takes back every invitation whose window closes, removing an account nobody was ever seen in with `DELETE /Users/{id}` under five guards read just before the call, and switching off one somebody has been in (§2a).

**Amended** by [ADR-0050](0050-a-contract-hands-its-filler-all-it-enforces-and-reads-back-no-secret.md): §5. The key reaches the decline service over `invite.decline`'s `hold`, and the invitations over `apply the invitations it may decline`, each as its token's hash, its account and when it lapses; `held` answers the key's fingerprint, never its value.

**Amended** by [ADR-0054](0054-a-media-server-credential-crosses-the-stack-only-over-tls-the-core-pins.md): §6. The key reaches Jellyfin only over an internal TLS port with a certificate the core makes, whose SHA-256 the core hands the service with the key.

**Amended** by [ADR-0072](0072-the-personal-link-opens-an-invited-account.md): an invited account holds a password nobody is told, the page takes a chosen password as well as a refusal, a claim is read from the record, and the guards and fields of §2a and §2b change with it.

**Amended** 2026-12-28, by the maintainer: an account the server locked for wrong passwords is let in again after 15 minutes (§2c), and the household's address refuses the keys lemonfiber made for its own services (§4a), whose use no media server can be asked about (§4).

## Context

`D6-R15` gives every invitation a decline address, `G5-R14` puts it in the
invitation beside the front door, and `D6-R16` requires three things of a refusal:

- It makes the invitation unclaimable **at once**.
- The stack keeps it until the core reads it.
- The core reports it as `declined`, apart from `expired`, which is what `N9-R7`
  asks the companion to show.

Neither repository implements any of it. The core has no invitation decline, and
the stack has no service to answer the address.

**What an invitation is, on the server.** An invitation is a Jellyfin account with
no password. Signing in with its name and an empty password succeeds, and setting
a password from that session claims it. Both hold on 10.10.3, 10.11.11 and 12.1,
measured on 2026-09-25. The core dates an invitation from what it recorded when it
made the offer, and from Jellyfin's activity log. An invitation stands for 48 hours
(`D6-R3`).

**What makes an account unclaimable, measured on all three lines:**

| Act | Answer |
|-----|--------|
| `POST /Users/{id}/Policy` with only `IsDisabled` | 400. `AuthenticationProviderId` and `PasswordResetProviderId` are required. |
| The same, with the full policy read back and `IsDisabled=true` | 204 |
| Signing in to the disabled account | 403 |
| A token the account already held | 401 |
| An administrator authorising a Quick Connect code for the disabled account | 200. The session it issues answers 401 on every authorised endpoint. |
| Writing `IsDisabled=false` again | Sign-in succeeds again |
| Disabling an administrator | 403, *"Administrators cannot be disabled."* |
| A member disabling their own account | 403 |

Disabling is an administrator's act. No credential narrower than an administrator
can perform it on any line measured.

**The credentials Jellyfin offers.** An API key from `/Auth/Keys` is full
administration on all three lines. It creates users, writes policies, reads the
server configuration and lists every other key. The key entity has no scope at
`v10.10.3` or at `v12.1`. The only token forms all three lines accept are the
`Authorization: MediaBrowser … Token="…"` header and the `?ApiKey=` query
parameter. 12.1 refuses `X-Emby-Token` and
`?api_key=` by default ([ADR-0028](0028-a-supported-major-is-data-proved-by-its-own-recordings.md)).

The core already mints one key, named `lemonfiber`, and publishes it as
`JELLYFIN_API_KEY` to Homepage's environment. Homepage is bound to the LAN.

**Cross-origin reads.** `CorsHosts` defaults to `["*"]` on all three lines, and a
preflight from any origin is allowed. Two further answers, measured on 10.10.3 and
12.1:

- **An explicit list closes it at once**, with no restart. An unlisted origin gets
  no `Access-Control-Allow-Origin`, and a listed one gets exactly its own.
- **An empty list does not close it.** It is read as `*` on all three lines.

A decline page on its own port is a different origin from Jellyfin.

**The tensions:**

- **`D6-R15` says the page is served "never by a lemonfiber process (`G1-R5`)".**
  The reason given is lifetime: `lemonfiber ui` keeps nothing running, so an
  address it answered would stop answering when the operator closed it. The
  wording also reads as authorship, and would forbid an image lemonfiber builds
  even when the stack runs it under its restart policy.
- **C6 puts full control at `127.0.0.1`.** Its tier table reasons that
  administrative surfaces are only the operator's. This service faces the
  household, and has to hold a credential that is administrative on the media
  server.
- **`C6-R12` refuses a proxy to administrative interfaces**, because *one
  authentication bug would expose all of them*.

## Decision

**A lemonfiber-built decline service, pinned by digest and run by the stack at the
household tier, answers the decline address. It holds one Jellyfin API key minted
for it alone. It disables the invited account the moment the invitee refuses, and
records the refusal for the core. When an invitation's window closes it takes the
invitation back: it removes an account nobody was ever seen in, and switches off one
somebody has been in. The browser only ever talks to the service's own origin, so
the stack closes Jellyfin's CORS. A declined account is kept, disabled, until the
operator acts.**

### 1. The service

- **Its image.** A lemonfiber-built image with its own repository, build and publish
  pipeline. The stack manifest pins it by digest (`E1-R1`) like any service.
- **Where it runs.** `bind = "lan"`, in the front door's profile, restarted by the
  stack's policy.
- **What it serves.** Its own origin answers exactly four routes:

| Route | Answer |
|-------|--------|
| `GET /invitation/{secret}` | The page the personal link opens: who is invited, where a password is chosen or the invitation declined, or that it was used, declined or is no longer open (`D6-R15`, `D6-R29`). It changes nothing. |
| `POST /invitation/{secret}/password` | The chosen password |
| `POST /invitation/{secret}/decline` | The refusal |
| `GET /health` | Whether it is running. The key is proved once after each change to the key file, not on every poll. |

- **What it does unasked.** Once a minute it reads the invitation table for invitations
  whose window has closed, and takes each back (§2a). Every ten seconds it looks for
  accounts the server locked for wrong passwords (§2c), and for a one-time code somebody
  signed in with ([ADR-0072](0072-the-personal-link-opens-an-invited-account.md)). No
  route starts it, and nothing a browser sends reaches it.

### 2. What a refusal does, in order

1. Hash the secret the address carries and look it up in the invitation table the core
   wrote. If it is unknown or has lapsed, say the invitation is no longer open and
   change nothing.
2. Read the account with `GET /Users/{id}`. Refuse if it is an administrator, or if it
   has been claimed. A claim it recorded itself, finished or begun, is a claim
   ([ADR-0072](0072-the-personal-link-opens-an-invited-account.md), `ARCH-R1031`), and
   so is a `UserPasswordChanged` entry for the account in
   `GET /System/ActivityLog/Entries`, later than the issue time in the table. The
   service reads that log whole: the server gives a hundred entries where no number is
   named, newest first, and says nothing of the rest. Where the log no longer reaches
   back to the issue time, no entry in it means nothing, and the refusal is not carried
   out.
3. Write the policy back in full with `IsDisabled=true` (`POST /Users/{id}/Policy`).
   From that answer on, the account cannot be signed in to (`D6-R16`).
4. Record the refusal in the service's own state directory: the invitation, the
   account and the time. That record is what *kept by the stack until the core
   reads it* refers to.
5. Answer the page. A second refusal of the same invitation says it is already
   declined, and writes nothing.

### 2a. What a lapse does

Once a minute the service reads the table. An invitation whose lapse time has
passed, that nobody declined, and that the service has not yet taken back is taken
back in this order:

1. Read the account with `GET /Users/{id}`, and whether it was claimed since the issue
   time, read as a refusal reads it. A claimed account, one opened with a one-time code
   (`D6-R32`), one that signs in through another provider than the server's own, an
   administrator, an account already disabled, and one the server no longer holds are
   left as they are. A provider the service set itself, to end a one-time code or to
   hold a lock, is not another provider.
2. Read the table again, just before the call. The row must still name the same
   account under the same issue time; where it does not, the core has offered the
   account again, and the account is left as it is.
3. Remove the account with `DELETE /Users/{id}` only where every one of these holds
   on the reads of steps 1 and 2:

   | Guard | Read from |
   |-------|-----------|
   | The id is one the core's table names | The table |
   | It is not an administrator | `Policy.IsAdministrator` |
   | Nobody chose a password on it | The service's record holds no claim of the invitation, finished or begun, and no `UserPasswordChanged` entry for the account is later than the issue time. Whether the server says it has a password tells nothing: every invited account has one ([ADR-0072](0072-the-personal-link-opens-an-invited-account.md)). The log must reach back to before the issue time: it still holds an entry older than that. The server cuts it at its old end alone, and the operator can set how many days it keeps. |
   | Nobody has ever been seen in it | Neither `LastLoginDate` nor `LastActivityDate` is set |
   | The issue time and the account id still match the table's row | The second read of the table, and the `Id` the account answers with |

4. Otherwise, where the account is unclaimed and switched on, switch it off: write its
   policy back in full with `IsDisabled=true`. That is a reset nobody took up, or an
   account a guard left in doubt. **Nothing is removed on doubt**: a guard that fails,
   or a read that does not answer, switches the account off or leaves it as it is, and a
   read that does not answer is tried again a minute later. Where the server does not
   answer whether an account somebody was in was claimed, the service waits for an hour
   after the lapse at most, and then switches the account off and keeps it: its
   invitation has ended. Where the server answers and does not say, it switches the
   account off at once. A member who did choose a password then gets a new way in with
   `lemonfiber reissue <name>`.
5. Record the outcome in the service's own state directory, beside the refusals:
   the invitation, the account, its name, the issue time, the time, and whether it
   was removed, switched off, or left as it was and why. A recorded invitation is
   not taken back again. That record is how the core tells an account taken back
   at its lapse from one that vanished for another reason.

A declined invitation is never taken back: §3 keeps it for the operator.

### 2b. What the service may do, and nothing else

The service makes six calls to Jellyfin and no others: `GET /Users/{id}`, `GET /Users`
once for each record of holds it starts (§2c), `GET /System/ActivityLog/Entries`,
`POST /Users/{id}/Policy`, `DELETE /Users/{id}`, and `GET /System/Info` for the one
proof after a key change. It acts only on account ids the core's table names, and on an
account the server itself locked (§2c). Its whole effect on the server is one of these
changes to such an account, and the ones ADR-0072 adds for a one-time code:

- **`IsDisabled` from `false` to `true`**, on a refusal, or at a lapse.
- **A lock lifted**, as §2c says: `IsDisabled` from `true` to `false`, with the sign-in
  provider, the wrong passwords allowed and the wrong passwords counted.
- **The account removed**, at a lapse, and only under the five guards of §2a.

It never switches an account back on except one the server locked for wrong passwords
(§2c), never changes any other field, and never removes an account a refusal names.

### 2c. An account the server locked for wrong passwords is let in again after 15 minutes

After as many wrong passwords as the account allows, Jellyfin switches the account off
itself. Its answer then looks the same as an account the operator switched off, and
nothing on the server switches it on again. Anybody who reaches a sign-in page could
keep a member out that way. Emby lifts its own lock after a minute, so the service does
nothing there. lemonfiber's own administrator can be locked that way for a minute by
anybody who knows its name: an open session and a key go on, and a sign-in of
lemonfiber's own waits (`D6-R38`).

**When it looks.** Every ten seconds the service asks the server for `UserLockedOut`
entries alone, from a moment it moves on by itself: once that is more than two hours
back, it becomes one hour back. So an entry dated up to an hour before others it has met
is met too, as where the machine's clock was set back by an hour, and a busy house's log
is not read whole every ten seconds. It keeps the number of each entry it has met, and
meets none twice. One question is out at a time. Where the server does not
answer, it goes on asking every ten seconds and says since when it could not look: a
one-time code has to end soon after its first use, also right after the server came back
(`D6-R32`). One question at a time costs a silent server one failed call a look. How
somebody signs in, and through which address, makes no difference to it.

**How the two are told apart.** Jellyfin writes a `UserLockedOut` entry for the account
in `GET /System/ActivityLog/Entries` only where it switched off, itself, an account that
was on. An operator's switch-off writes none. The service takes an account for locked
only where every one of these holds:

| Guard | Read from |
|-------|-----------|
| The server says it locked this account | A `UserLockedOut` entry with the account's id |
| The lock is fresh, so hardly anybody could have switched the account off in its place unseen | The entry's date is no more than two minutes ago, and not in the future |
| The account is off | `Policy.IsDisabled` |
| The wrong passwords explain it | `Policy.InvalidLoginAttemptCount` is at least `Policy.LoginAttemptsBeforeLockout`, and that is more than none |
| Nobody else keeps it closed | No refusal, and no invitation taken back at its lapse, is recorded for the account's present offer |

**What it does.** It first writes the lock to its own record, with the provider and the
number of wrong passwords allowed that it is about to set aside. It then takes the
server's lock over as one of its own: in one write of the policy it switches the account
on, sets the sign-in provider to the server's `InvalidAuthProvider`, allows any number
of wrong passwords and puts the count back to none. No password opens the account then,
and a session that was open goes on. Fifteen minutes after the date of the server's
entry it writes the provider and the number allowed back. The same write puts the count
of wrong passwords at none again, because those offered in the meantime are counted too
and the next wrong one would lock the account at once. This second write, which lifts
the hold, never switches an account on.

**Locked again during a hold.** An account has one hold at a time. Where somebody opens
it by hand and the server locks it again, the same hold goes on until fifteen minutes
after the newer lock. What it puts back is what signed the account in before, never the
provider that takes no password.

**From then on, off means the operator.** The server's own lock and an operator's
switch-off use the same field, so while the account is off nobody could say which it is.
Because the service moves its waiting to another field within seconds, an account that
is found off at any later time was switched off by somebody else. It then stays off; the
service writes back only the provider and the number allowed, and records it. A provider
or a number that is no longer what the service wrote was changed by somebody else, and
stays as it is.

**What it does when it cannot tell.** Where one of the guards fails for an account that
has a `UserLockedOut` entry and is off, the account stays off, the service records that
it could not tell and why, and the household listing and the doctor say so. A lock that
fell while the service was not running is one of those. A read that does not answer is
tried again ten seconds later, for as long as the lock is fresh. A record it cannot read
is set aside, never taken for an empty one, and no lock is taken over until a new one
can be written.

**An administrator is the one exception to staying away from administrators.** The
service never touches an administrator's account, except to take over and lift a lock
the server itself put on it, and then in these four fields alone: `IsDisabled`, the
sign-in provider, the wrong passwords allowed and the wrong passwords counted. Otherwise
anybody at home could keep the operator out with five wrong passwords.

**A service that stops half-way.** Because the record is written first, the service
finishes every lock in it when it starts, before it does anything else, an
administrator's first. Where the service answers and an account in its record stays
closed past its time, the doctor names it, an administrator's first, and
`lemonfiber doctor --fix` puts back what the record says was set aside, through the
media server's adapter. Where the service does not answer, nothing says what that was,
so nothing is put back: `lemonfiber doctor --fix` starts the service again, which
finishes every lock itself. Where it does not come back, the doctor says that somebody
who was locked out may stay so, and that `lemonfiber reissue <name>` gives a new way in.
The same command is the way in for an account no password opens and no record explains.
The adapter signs in as the administrator lemonfiber made for itself. Its password is
drawn at random and no number of wrong passwords locks it, so nobody can close the way
the repair takes.

**One account holds up nobody else.** Where the server answers and refuses to let one
account be read or written, the service notes since when, tries it again at every pass,
and carries every other account on. The same goes for an entry of the server's log it
cannot read: it notes the entry's number and counts the ones around it. Only what holds
for every account ends a pass: a server that does not answer or answers 502, 503 or 504,
as one that is starting does, and one that answers 401 because it does not know the
service's key.

**Where the record of holds is lost,** a held account would stay shut for good: no
password opens it, and nothing says what signed it in before. So with every new record
the service asks the server once for its accounts, and notes each one that takes no
password and that no hold accounts for. It opens none of them. What signed the account
in before is not known, and an account another provider signed in may have no password
at the server: put back on the server's own provider, its name alone could open it.
`lemonfiber reissue <name>` gives the person a new way in.

**What is left.** An operator who switches an account off through lemonfiber, or a
restore that does, also puts its count of wrong passwords at none, so the service leaves
it off even seconds after a lock (`ARCH-R1028`). An operator who does it at the media
server itself, in the seconds between the server's lock and the service's next look,
leaves nothing on the server that tells. That account is let in again. The household
listing shows each lock while it stands, so the operator sees it and can switch the
account off after that, which holds. The server takes an account's policy only as a
whole. An account an operator switches off in the moment between the service's read and
its write is switched back to how it was read. That holds for every policy the service
writes, and nothing on its side can close it.

### 3. A declined account is kept, disabled, until the operator acts

Three rules replace the 48-hour lapse for a declined account:

- **Neither sweep takes it.** An account with a refusal record is never taken back
  at its lapse, by the service or by the core.
- **The core reads its standing from the record and the account together:**

| Refusal record | Account | Reported as |
|----------------|---------|-------------|
| Present | Disabled and unclaimed | `declined` (`D6-R16`, `N9-R7`) |
| Absent | Disabled | `suspended`: disabled by the operator, or by the server's own lockout where the service could not tell (§2c). A lock the service took over is not `suspended`: the listing says until when nobody can sign in. |
| Present | Still enabled, because the write failed | `declined`, not yet enforced. The core disables it on that read, as it holds the administrator's session. |

An invitation taken back at its lapse is read from the core's own offer record and the
lapse record:

| Offer the core holds | Lapse record | Account | Reported as |
|----------------------|--------------|---------|-------------|
| Lapsed | Any | Disabled and unclaimed | `expired`, not `suspended`, whoever switched it off |
| Any | Removed, for that offer | Gone | `expired`, until the core records its next offer. Never reported as an account that went missing. |
| Any | No removal for that offer | Gone | Nothing: the core does not report it |

- **The operator decides what happens next.** They remove it (`D6-R8`), or re-issue it
  (`D6-R13`). Re-issuing re-enables the account and resets it, with a new secret.

### 4. The credential is a dedicated API key, not the administrator's password

The core mints the key with its administrator session, using
`POST /Auth/Keys?App=lemonfiber-decline`, and uses it for nothing else. It is not
narrower than the password: no line offers anything narrower. It wins on
containment:

- **It can be revoked alone.** Revoking it disturbs neither the core, nor Seerr's
  owner sign-in, nor Homepage.
- **It has one consumer.**
- **Jellyfin lists it by name**, so an operator reading Jellyfin's own key list
  can see what holds it.
- **Its use cannot be told.** Jellyfin 10.11.11 and 12.4 list a last-used date for a key
  and never write it. Emby 4.11.0.28 dates a key's first use and did not move that date
  for uses more than three minutes later. No list of sessions or devices, no log and no
  activity entry of any of the three names a key that was used. The service uses it for
  a refusal, for an invitation taken back at its lapse, for a claim or a one-time code
  (ADR-0072), for looking for locks and lifting them (§2c), and for the one proof after
  a key change. The doctor therefore says that a stolen key would not show there
  (`D6-R40`), and does not say that the key has not been used.

The service sends it in `Authorization: MediaBrowser … Token="…"`, the one scheme
every supported line accepts.

### 4a. The door refuses the keys lemonfiber made for its own services

The decline service and the request gate reach the media server inside the stack, at its
internal TLS port. Neither has a reason to come in at the household's address. So the
stream guard, on its plain and its encrypted port alike, answers `403` to a request that
carries one of their keys, whatever it asks for, and passes nothing on.

**It looks everywhere, not in a list of places.** Jellyfin 10.11.11 and 12.4 take a
token from the `Token` field of `Authorization`, with its value percent-encoded or not,
and from `ApiKey` in the query. With the older ways switched on, as they are by default
on 10.11.11, they also take it from the `Token` field of `X-Emby-Authorization`, from
`X-Emby-Token`, from `X-MediaBrowser-Token` and from `api_key` in the query, and
`Authorization` may then name the scheme `Emby`. The guard passes most of a request's
headers on unread. It therefore looks for a value of a key's shape anywhere in the
address and in every header, as it came and with percent-encoding undone, and compares
its SHA-256 with those it was handed.

**It never holds a key.** It is handed the SHA-256 of each and compares in constant
time.

**No gap while a key changes.** A new key's SHA-256 is handed to the guard before the
service is handed the key, and the old one's stays until the media server no longer
holds that key. That is so for a rotation, for a service that goes, and where another
media server takes over. Where the guard cannot be told, the change stops there and says
so.

**It writes down each try**: which of the keys, from which address, when first, when
last and how often. It keeps at most a hundred such lines and writes them at most once a
minute, so many tries fill neither the disk nor the list, and it never writes a key or a
token. The doctor names each try as a key in somebody else's hands, with the command
that replaces that key.

**Every other token is treated as before**, a key the operator made by hand included.

**It knows every place a token can sit.** A media server's declaration names each place
the server reads a token from, a field inside a header included, which Jellyfin's and
Emby's own apps use. The guard reads the token there, so it sees two that disagree and
refuses the request. It strips none silently (`ARCH-R368`).

**What the door guards, and what it leaves to the media server.** The guard answers for
the bytes: the paths a declaration names, on which the media server would hand out a
stream, a picture or a file without asking who is there. On every other path it judges
no item and passes the request on, and what a member may read there is the media
server's own judgement. It counts no streams. lemonfiber sets no limit on how many a
member may play at once, and how Emby counts them for one an operator set there is not
known.

**What it does not see.** A key used from inside the stack's own networks, or on this
machine at the media server's own port, does not pass the guard. The doctor says so.

### 5. Hand-over and rotation (`A7`)

**Hand-over.** The core writes the key to a file in the service's configuration
directory, owner-only (`A7-R8`), mounted read-only. It is not passed as an environment
variable, because `docker compose config` and `docker inspect` print the environment,
which `A7-R3` refuses. The core writes a second read-only file at each invitation: the
invitation table, holding each invitation's secret only as a hash, with its account id,
issue time and lapse time, and its interim password encrypted under that secret. The
records of refusals, lapses, claims and locks are the only things the service writes.
The key joins the credential inventory: *Jellyfin decline key — used by the decline
service — generated by lemonfiber* (`A7-R1`).

**Rotation** follows `A7-R4` to `A7-R6`:

1. Mint a new key.
2. Write it to the file.
3. The core proves the new key authenticates (`GET /System/Info` with it), and
   the service, which reads the file on each use, reports on its health route that
   it holds the new key.
4. Only then delete the old key with `DELETE /Auth/Keys/{key}`.

If the new key fails, the old one stays. Removing the service revokes its key.

### 6. Containment, and what a compromise yields

**What a stolen key yields.** The key is full Jellyfin administration. With it an
attacker can:

- read every library and account;
- create an administrator;
- reopen CORS;
- install a Jellyfin plugin, which runs as code in the Jellyfin container. That
  container mounts the data root read-write.

A compromise of this service reaches Jellyfin, and through Jellyfin the library.
It does not yield the core's administrator password, another service's
credential, the engine or the host.

**What is contained.** Everything around the key limits what code inside the
decline container can reach. None of it makes the key weaker.

| Measure | What it removes |
|---------|-----------------|
| One network shared only with Jellyfin, plus the network its published port needs. It is not on the network the administrative services share. | Reaching the \*arrs, the download clients or any other service |
| Read-only root filesystem, non-root user, every kernel capability dropped, `no-new-privileges` | Persisting or escalating inside the container |
| No data-root mount, no engine socket, no mount except its configuration directory: key (read-only), invitation table (read-only), the records of §5 (read-write) | Reading the library or controlling the stack directly |
| A memory limit, and a rate limit on `POST` | Using it to exhaust the host, or to guess tokens quickly |
| 128-bit random tokens, held only as hashes | Recovering a live token from the service's files |
| Six fixed server-side calls (§2b), all but the list of accounts (§2c) on account ids from the core's table and accounts the server locked itself (§2c) only, and no route that forwards. `DELETE /Users/{id}` is the one call type a lapse adds, and it is made only under the five guards of §2a. | Using it as a general path into Jellyfin, which is `C6-R12`'s concern |
| Removal only of an account nobody was seen in or chose a password on, that has no administrator's rights, named by the core's table under the issue time it still holds | Using the service to remove somebody's account, or what they watched with it |

**Egress.** Compose cannot stop a container on a bridge network from reaching the
internet. The service needs no egress, and where the engine can refuse it, it is
refused. Where the engine cannot, the table above is the whole of the
containment, and the doctor says so (`A7-R9`).

### 7. Same origin, and Jellyfin's CORS closed

**The page reaches Jellyfin only through its own origin.** A refusal is made of
the calls in §2 alone: the service makes them server-side, for the one account a
valid token names, and passes nothing else through. The browser
never calls Jellyfin.

**The stack then closes Jellyfin's CORS.** At seed, the core writes `CorsHosts` as
an explicit list, round-tripping the full server configuration the way it
round-trips a policy. It reads the result back, and the doctor checks what
Jellyfin answers to a preflight from an unlisted origin (`C6-R13`).

**The list is never empty**, because an empty list reopens CORS on every line
measured. It names the household front door's origin, the address `G5` publishes:
Seerr's, or Jellyfin's own in a library-only form. Nothing else needs it. Jellyfin's
web client is served from Jellyfin's own origin and needs no CORS, and Seerr reaches
Jellyfin server-side. When the front door's address changes (`G5-R11`), the list
changes with it.

### 8. Two clarifications this proposes

**`D6-R15`.** Replace *"never by a lemonfiber process (`G1-R5`)"* with:

> never by a process whose lifetime is an operator's session — the CLI, the TUI or
> `lemonfiber ui` (`G1-R5`); a service the stack runs under its restart policy
> answers it, whoever built its image.

The requirement is about lifetime, and the wording should say so.

**C6's tier.** A new requirement, beside `C6-R2`:

> A household-tier service MAY hold a credential that is administrative on another
> service only where one operation must be answerable at household reach at any
> hour. It MUST then hold that credential alone, MUST perform only that operation
> through a fixed set of calls, and MUST be confined as `C6` states: no data
> mount, a read-only root, no kernel capabilities, and no network reach beyond the
> service it acts on and the port it publishes.

It has no exception. Homepage holds the core's own `lemonfiber` key today, which
is administrator-equivalent, at the LAN tier, for a dashboard widget. That is not
one operation answerable at any hour, so under this requirement Homepage stops
holding it: the core no longer publishes `JELLYFIN_API_KEY` to Homepage's
environment, and Jellyfin's widget shows no numbers, as a widget without a key
already does.

### 9. Across majors (ADR-0028)

The calls a refusal makes, and the header scheme, answered identically on 10.10.3,
10.11.11 and 12.1. Because the core's table gives it each invitation's issue time, it
reads a claim the same way on every line, and takes nothing for it from a line's
profile. `DELETE /Users/{id}` has yet to be proved against a recording. It still reads
which line is running, and refuses to act on a line outside the window. Its recordings
join the matrix, and CI runs its calls against every supported line.

## Alternatives considered

| Option | Why it lost |
|--------|-------------|
| **A static page acting through the unclaimed account's own session.** It signs in with the empty password, writes a marker to `DisplayPreferences`, then sets a throwaway password. No administrator credential is involved. It works on all three lines: the empty-password sign-in, the preferences write and the member's own password write each answer 200 or 204. | It refuses by claiming. During the refusal, and for the whole of its effect, the account is enabled and signed in, holding a password nobody knows. *Unclaimable* then rests on that secret never being learned, not on the server refusing the account. The core would read a set password as `active`, and on 12.x, where the password state is not reported, it could not tell a refusal from an acceptance without reading every member's preferences. The marker sits in a store the member can write. The browser has to reach Jellyfin directly, so CORS stays open. |
| **A page that only records the refusal, and the core acts later** | The account stays claimable until the core next runs. That can be days away (`G1-R5`), and `D6-R16` says *at once*. |
| **Create the account only when the invitee accepts** | It conflicts with what an invitation is. D6 makes the account the invitation, `D6-R5` decides access when inviting, `D6-R10` resets by returning an account to unclaimed, `D6-R12` creates the account while Seerr is down, and lemonfiber#763 confirms what an invitation grants before the account is made. Acceptance would also need a lemonfiber process running at whatever hour the invitee accepts. |
| **Hold the administrator's password instead of a key** | It is the same power, and revoking or rotating it disturbs the core, Seerr's owner and every other consumer at once. |
| **Reuse the existing `lemonfiber` key** | A second consumer of a shared key cannot be revoked without breaking the first, and Jellyfin's key list could no longer say which service used it. |
| **A general reverse proxy to Jellyfin under the page's origin** | It is the single hole `C6-R12` refuses, and a bug in the proxy exposes the whole API with the service's key behind it. |
| **The page as a Jellyfin plugin** | It would be code lemonfiber ships into the media server, running with the server's full rights, rebuilt for each major's runtime. It is more power than this service holds, not less. |
| **Have the door, the request gate and the core tell the service of each refused sign-in** | Two more keys and a change in four parts, and a house where the media server is reached past the door would not notice a lock. Looking every ten seconds costs the server a few milliseconds. |
| **Leave the account off for the fifteen minutes and switch it on then** | An operator who switches the account off within that time changes nothing on the server, so the service would switch their account back on. Taking the lock over into another field leaves one meaning for *off*. It also keeps the member's television playing. |

## Consequences

### Positive

- A refusal takes effect the moment it is made, whether or not any lemonfiber
  process is running. Jellyfin enforces it at sign-in and on every held token.
- An invitation stops being claimable at Jellyfin within a minute of its window
  closing, whether or not any lemonfiber process is running.
- `declined` is reported apart from `expired` and from the operator's own
  `suspended`, from facts the stack keeps.
- Jellyfin's CORS is closed, which it is not today.
- The key is dedicated, named, dated and revocable alone.

### Negative

- A new image, repository and publish pipeline, and the vulnerabilities that come
  with them.
- An administrator-equivalent credential sits in a service that faces the
  household. A compromise of that service can reach the library through a Jellyfin
  plugin install. The containment narrows the path to Jellyfin and does not narrow
  what Jellyfin allows.
- Egress is refused only where the engine can refuse it.
- A declined account stays on the server until the operator acts, where an
  expired one is taken back.
- The service can remove an account. The guards confine that to an account nobody
  was ever seen in, so what a wrong removal costs is a re-issue, but it is a call
  that cannot be undone.
- A guesser gets as many tries every quarter of an hour as an account allows wrong
  passwords, five by default: at most 480 a day.
- A stolen key that is used from inside the stack or on this machine is not noticed.
- Closing CORS breaks any browser client served from an origin the list does not
  name.
- Homepage's dashboard loses its Jellyfin widget's numbers, because Homepage
  stops holding an administrator-equivalent key.

### Neutral

- The decline address stays on the household network, like the sign-in address
  beside it (`D6-R11`).

## Revisit if

- Jellyfin offers an API key or role narrower than administration that can disable
  an account.
- A lemonfiber process gains a persistent, household-reachable lifetime, which
  would reopen the question of which process answers the address.
- Remote access (`I1`) makes the decline address reachable off the household
  network.
- A supported line changes how a disabled account's sessions or Quick Connect
  authorisations are refused.

## Related

- [D6 Household identity](../../10-functional/features/d-content/d6-household-identity.md):
  `D6-R15`, `D6-R16` and what an invitation is
- [G5 The front door](../../10-functional/features/g-ux/g5-front-door.md): `G5-R14`
- [N9 Who gets in](../../10-functional/features/n-companion/n9-who-gets-in.md): `N9-R7`
- [C6 Web security](../../10-functional/features/c-trust/c6-web-security.md): the
  tiers, `C6-R12` and `C6-R13`
- [A7 Credential management](../../10-functional/features/a-getting-started/a7-credential-management.md):
  the inventory and rotation
- [G1 Interface tiers](../../10-functional/features/g-ux/g1-interface-tiers.md): `G1-R5`
- [ADR-0028](0028-a-supported-major-is-data-proved-by-its-own-recordings.md): lines and
  profiles
