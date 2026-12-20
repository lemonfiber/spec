# Contract: `plugin.toml` — `[[wiring]]`

**Status:** Accepted

Part of the [`plugin.toml` contract](plugin-manifest.md): how the stack's own proxy and
dashboard reach one of a plugin's services. The requirements this page describes are
listed with the rest of the contract's, under
[Requirements](plugin-manifest.md#requirements).

## `[[wiring]]` — how the stack's own services reach one service

```toml
[[wiring]]
hostname = "comics"
dashboard_group = "Library"
dashboard_description = "Comics"
dashboard_icon = "komga.png"
```

Six fields, and none of them names a service outside this plugin. The bundle's
[`[[wiring]]`](bundle.md#wiring--a-choice-of-filler-or-a-link-by-name)
is the other kind: the stack's choices of filler and its links by name between parts;
this one is a plugin saying where its *own* entry goes, and lemonfiber writes
both the route and the panel from it.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `service` | string | ✔ where the plugin declares more than one service | Which of this plugin's services this is about. Default: the only one. |
| `hostname` | string | | The label in front of the operator's domain. A single DNS label — not a name, an address or a port. Default: the service's `id`. |
| `dashboard_group` | string | | Which group on the bundled dashboard it appears under. Default: the group the stack uses for its tier. |
| `dashboard_description` | string | | The line beside its entry on the dashboard, at most 60 characters on one line. Default: the manifest's `description`. |
| `dashboard_icon` | string | | The icon its entry shows, named from the dashboard's own icon set: a file name ending `.png`, `.svg` or `.webp`, or an `mdi-` or `si-` name, of lowercase letters, digits, `.` and `-` alone. Never an address: the page fetches nothing a plugin points it at. Default: `<service id>.png`. |
| `dashboard_hidden` | bool | | Whether the service has no entry on the dashboard. Default: `false`, an entry for every service with a port. |

**An array, and one entry per service at most.** A hostname is a fact about one
container rather than about a plugin, which only became visible once a plugin
could declare two: a default taken from the plugin's own id would have given two
services one address. A second wiring for the same service is refused naming the
service — it has one address and one panel.

A plugin that is installed and then has to be wired by hand is one the operator
has to do the work lemonfiber exists to do. The bundled stack puts a household
service behind Caddy and on Homepage; a plugin's service gets the same, written
by lemonfiber from what the manifest already declares — the id and port to reach
it on, the tier that decides whether it is reachable at all, and the description
that goes beside it.

**The tier governs, not the plugin.** Only `lan` and `proxied` services are proxied, because
the bundled policy is that an admin surface does not get a hostname — every
admin stanza in the shipped `Caddyfile` is commented out with what you would be
accepting written next to it. A `loopback` service gets no route, and there is
no field by which it can ask for one: a wiring giving one a `hostname` is
refused, naming the service and the tier that decides it. That is the same reasoning as `ARCH-R88`: a
plugin that could publish its own address could put an admin surface on the
household network without touching anything `C6` inspects.

**A link, not a widget.** The dashboard entry is an icon, a link and a description:
the ones the wiring names, or `<service id>.png` and the description the manifest
already carries. Every service with a port has one unless its wiring sets
`dashboard_hidden`. The entry of the filler of `media.serve` links to where the
household reaches it: through the filler of `stream.guard` where one runs, which then
has no entry of its own. A widget reads a service's API with a
credential, which means an adapter and a captured value — a recipe, arriving
with `F8`. A plugin gets the panel that needs nothing and waits for the one that
needs something.
