# Contract: metrics

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): how a service declares the
exporter it is scraped through, how the core scrapes each one and keeps what it reads in its own
store, how dashboards are generated and answered as data, how an optional renderer is provisioned
from them and reads the store without holding dashboards of its own, and how the pipeline is
proved ([K1](../../10-functional/features/k-observability/k1-metrics.md)). Its requirements are
listed under [Requirements](#requirements) below.

## What is scraped

The core collects and stores metrics itself; no collector service stands between it and the
exporters. A service declares the exporter it is scraped through on its own `[[service]]`, in
`stack.toml` for a bundled service and in `plugin.toml` for a plugin's:

```toml
metrics = { port = 9707, path = "/metrics", series = ["sonarr_queue_total", "sonarr_system_status"] }
```

`port` and `path` are where the exporter answers inside the stack, and `series` names the series
it is expected to emit, which the proof holds it to. An exporter that runs beside the service it
reads, such as one for a \*arr app, is a service of its own that declares it, so exporter images
stay plugins. The scrape targets are derived from the services settled in the stack and are
never written by hand: a service settled with an exporter is a target, one settled without is
`unmonitored`, and one taken out of the stack stops being scraped (`K1-R3`, `K1-R8`, `K1-R12`).

Where a service answers its own metrics only at the address the household reaches it on,
or says nothing there of what it does, its adapter declares the exporter in its place,
on the port it speaks its contracts on, which is published on loopback alone and which
no route is made to. The adapter passes on only the series it names, or answers counts
of its own under `lemonfiber_<service>_`, and no person, title, device or address is in
either. Where the service could not be read it answers no page, so what is not known is
never drawn as nought. The service is then not `unmonitored`, and the dashboard carries
its name.

## The store

The core scrapes every target every 30 seconds. It runs on the host, so each declared `metrics.port`
is published on `127.0.0.1` at a port the engine chooses, as an adapter's contract port is, and a
service running inside another's network, the VPN namespace among them, has it published on the
entry of the service whose network it shares. The core finds that port through the engine and
scrapes `http://127.0.0.1:<port><path>`, so a target inside the VPN namespace is reached through the
namespace and never reported down for being asked from outside it (`K1-R2`, `K1-R10`). An exporter
answers without a key, so any process on this machine can read the metrics it serves; nothing off
the machine can.

The scraping is a job: `lemonfiber metrics scrape`, which the machine's service manager hosts once
it is installed with `lemonfiber hosting install metrics`, and which checks in at each wake under
`lemonfiber:job:metrics`
([ADR-0062](../../00-overview/decisions/0062-a-job-checks-in-to-the-outside-watcher-over-its-contract.md)).
Beside what a target emits, the core records for it the series `up`, 1 where it answered the scrape
and 0 where it did not, and `scrape_duration_seconds`, as Prometheus does.

What it reads goes into an append-only time-series store in the core's own data directory, beside
nothing any service holds: one file per target per day, appended to at each scrape, its timestamps
and values compressed and an index of the series it holds beside them. No storage service and no
embedded database stand behind it, and a day's files are deleted whole once they are older than the
days kept. It is kept for `LEMONFIBER_METRICS_KEEP_DAYS`, a whole number from 1 to 365 and 30 where
none is recorded, and its projected growth is the last seven days' bytes per day carried over the
days kept (`K1-R9`). A target emitting more than 10 000 series keeps its first 10 000, and the rest
are dropped and counted rather than slowing every other target. Where the store cannot be written,
the core keeps scraping and answers `unconfigured-store`, never `healthy` (`K1-R11`).

## The dashboards

The curated dashboards are files the core generates from the stack's definition, one per dashboard,
each panel a query over stored series: one dashboard per service that declares `metrics`, a panel
per series it declares, a series its exporter types `counter` drawn as its rate over five minutes,
per minute, and any other as it is, and one `stack` dashboard of each target's `up` and
`scrape_duration_seconds`. A panel names its lines by the fewest labels that tell them apart, so a
reader sees `film` and `album` rather than every label they share. It keeps those labels while they
still do, and never goes back to labels that once did not, so a service that comes and goes does not
change the dashboards each time. No two lines stand under one name. Its title is its series' name in
words, with the unit where the name says one, and the panel of `up` says that 1 is up and 0 is down.
Adding a service with an exporter adds its dashboard. Regenerating writes them again, and a
generated file changed by hand is reported as drift and put back (`K1-R4`). The core answers each
dashboard as data, its panels with their series over a range, and the web surface draws them; no
surface holds a copy of a dashboard's queries.

Each dashboard has an address on the web surface, which the core forms and hands out with the
reading: the address pairing material carries, then `/metrics/<name>`. A phone or another device
opens it as it is given. Where the web surface has not been served encrypted on the household
network there is no such address, and the reading says why instead.

A renderer is optional. A filler of `metrics.render`, such as Grafana installed as a plugin, has its
dashboards and its datasource provisioned from the generated files: `metrics.render@1` declares
`provision` from minor `0`, which takes every generated dashboard, its name, its title and each
panel's query, and the datasource, the query address, the key the core minted for the renderer and
the SHA-256 digest of the certificate the web surface presents, to pin. It takes `dry_run` and
answers `unchanged`, `changed` or `on-restart`, and the adapter writes what it is handed as the
renderer's own provisioning, read-only, so regenerating overwrites it. Which series count up, and
which labels tell their lines apart, is known only once a service was scraped, so a scrape that
changes a generated dashboard provisions the renderer again. The key crosses only that
call, and the core leaves it in no file. A renderer reads its datasource again at every start, and
Grafana drops a credential its provisioning file leaves out, so the key stands in that one file of
the renderer's own, which its owner alone can read. The renderer reads the store through the query
endpoint the core serves at `/api/metrics/query`, which takes Prometheus' HTTP API paths beneath
it: the instant and range queries, `/api/v1/query` and `/api/v1/query_range`, and the reads of the labels
and series held, `/api/v1/labels`, `/api/v1/label/<name>/values` and `/api/v1/series`, each with
Prometheus' parameters, in the address or, but for a label's values, posted as a form, and answered
with its JSON, on the address an adapter tells the core what happened at:
`https://host.docker.internal:<port>`, or `LEMONFIBER_EVENTS_ADDRESS` where it is set (`ARCH-R409`).
The endpoint answers only the key minted for the renderer, whose scope reaches that endpoint and
nothing else, the datasource trusts no certificate but the one pinned, and the renderer is given
`host.docker.internal` as the engine's host gateway. Nothing it reads is sent off the machine
(`K1-R1`). `metrics.render@1` also declares `dashboards` from minor `0`, answering each dashboard
the renderer holds and its panels' queries, so a dashboard it saved outside the generated files, or
one changed from them, is drift.

## The query language

A panel's query and the renderer's are PromQL as Prometheus 3.17 documents it, read and
answered by Lunarlight's `promql` component over the core's store: the whole stable language,
each function and operator answering as Prometheus' documentation of it says, with Prometheus'
warnings and infos beside an answer over its HTTP API. That includes duration expressions, such
as `[5m * 2]`, the `anchored` and `smoothed` modifiers, the operators `bitand`, `bitor` and
`bitxor`, and a metric or label name written unquoted with a dot or a letter of any script.

What Prometheus evaluates only behind a flag is refused with Prometheus' `bad_data`, naming it:

- what it has behind `promql-experimental-functions`: the functions
  `double_exponential_smoothing`, `end`, `histogram_quantiles`, `info`, `integral`,
  `mad_over_time`, `max_of`, `min_of`, `range`, `sort_by_label`, `sort_by_label_desc`, `start`,
  `start_timestamp`, `step`, `ts_of_first_over_time`, `ts_of_last_over_time`,
  `ts_of_max_over_time` and `ts_of_min_over_time`, and the aggregations `limitk` and
  `limit_ratio`; `start()` and `end()` after `@`, and `step()`, `range()`, `min_of` and `max_of`
  in a duration expression, are not these and are evaluated;
- the modifiers `fill`, `fill_left` and `fill_right` of a binary operation, behind
  `promql-binop-fill-modifiers`.

The store keeps float samples alone. `histogram_quantile` and `histogram_fraction` read a
classic histogram's buckets; `histogram_avg`, `histogram_count`, `histogram_sum`,
`histogram_stddev` and `histogram_stdvar`, and the trim operators `</` and `>/`, read native
histograms alone and answer nothing, as Prometheus' do for a float.

Where a feature flag changes how Prometheus answers what it evaluates without one, the core
answers as Prometheus does with the flag off: `promql-delayed-name-removal`,
`type-and-unit-labels`, `use-start-timestamps` and `promql-native-histograms-as-classic`.

A query is bounded, and one that would need more is refused and never cut short:

| Refused with | Past |
|---|---|
| `bad_data`, before the store is read | 16 KiB of text, 128 expressions deep, 100 regular expressions, 1 MiB for each of those compiled, or 11 001 steps |
| `execution` | 50 000 series of a selector or an answer, 10 million samples read and worked out, 500 million looked at in windows, or 50 million bytes of labels read by regular expressions |
| `timeout` | 2 minutes |

## The proof

The proof holds where every target answered its last scrape, every series a target declares is
present in the store, and every panel's query resolves against stored data rather than rendering
empty; and, where a renderer is settled, where the dashboards it holds are the generated files.
It names each target down, each series missing and each panel that resolves nothing (`K1-R5`,
`K1-R6`, `K1-R7`, `K1-R14`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R545** | A `[[service]]` in `stack.toml` or `plugin.toml` MAY declare `metrics`, with the `port` and `path` its exporter answers on inside the stack and the `series` it is expected to emit. The core MUST derive the scrape targets from the services settled in the stack here (`B1-R23`), MUST scrape each service settled with `metrics` and MUST answer each one settled without it `unmonitored`, save one that an adapter settled with `metrics` `fronts`, and MUST NOT take a target from anywhere but the stack's definition. An exporter a first-party adapter declares MUST answer no page where the service it fronts could not be read, and MUST NOT answer a person, a title, a device or an address. |
| **ARCH-R546** | The core MUST scrape every target every 30 seconds from the hosted job `lemonfiber metrics scrape`, which checks in under `lemonfiber:job:metrics`, over the network path the stack's topology gives that service: each declared `metrics.port` published on `127.0.0.1` at a port the engine chooses, on the entry of the service whose network it shares where it runs inside another's, and scraped there, MUST record for each target `up` and `scrape_duration_seconds` as Prometheus does, and MUST keep what it reads in an append-only time-series store in its own data directory, one file per target per day with its timestamps and values compressed and an index of its series, with no storage service or embedded database, deleting a day's files whole once older than the days kept, for `LEMONFIBER_METRICS_KEEP_DAYS`, a whole number from 1 to 365 and 30 where none is recorded, refusing a value outside that with a message naming the setting. It MUST answer the store's projected growth as the last seven days' bytes per day over the days kept, MUST keep at most 10 000 series per target, dropping and counting the rest, and MUST answer `unconfigured-store` while the store cannot be written. |
| **ARCH-R547** | The core MUST generate each curated dashboard as a file from the stack's definition, each panel a query over stored series: one dashboard per service that declares `metrics`, a panel per series it declares, a series its exporter types `counter` drawn as its rate over five minutes, per minute, and any other as it is, and a `stack` dashboard of each target's `up` and `scrape_duration_seconds`. A panel MUST draw a line for each value of the fewest labels that tell the series' lines apart: one label where one does, two where two do, every label that differs where no two do, and the target's `job` where there is one line or a line would have no name; it MUST keep the labels it drew by while they still tell the lines apart, MUST NOT go back to labels that once did not, and MUST NOT draw two lines under one name. A panel MUST be titled in the words of its series' name, without its service's, with the unit where the name ends in `_seconds` or `_bytes` and with `per minute` for a counter, and the panels of `up` and `scrape_duration_seconds` MUST say what they measure, `up` with what 1 and 0 mean. The core MUST name and title the dashboard of an exporter an adapter declares after the service the adapter `fronts`, unless that service is a target itself or another target fronts it too, where each keeps the id of the service that declares it, MUST write them again on regenerating, and MUST answer a generated file changed by hand as drift and put it back on regenerating. It MUST answer each dashboard as data, its panels with their series over a range, for the web surface to draw. |
| **ARCH-R548** | `metrics.render@1` MUST declare `dashboards` from minor `0`, answering each dashboard the renderer holds and its panels' queries, and `provision` from minor `0`, taking every generated dashboard and the datasource (the query address, the key minted for the renderer and the digest of the web surface's certificate to pin) with `dry_run`, and answering `unchanged`, `changed` or `on-restart`. Where a filler of `metrics.render` is settled, the core MUST provision its dashboards and its datasource from the generated files through `provision`, read-only, overwriting them on regenerating and, where a scrape changes a generated dashboard, provisioning them again from the scraping job, MUST NOT leave the renderer's key in any file of its own, and MUST answer a dashboard it holds outside them or changed from them as drift. The core MUST serve the store to it at `/api/metrics/query` on the address `ARCH-R409` gives an adapter for `events`, which a renderer behind a fence reaches only as `ARCH-R990` allows, answering Prometheus' instant and range queries and its reads of the label names, a label's values and the series held, at Prometheus' HTTP API paths beneath it, each by `GET`, and all but a label's values by a form `POST` of at most 64 KiB as well, only to a key the core mints for the renderer, whose scope reaches that endpoint and nothing else; the datasource MUST be provisioned with the certificate the web surface presents as the only one it trusts. An adapter MUST write that key in no file but the renderer's own provisioning, readable by its owner alone. A query MUST be PromQL as Prometheus documents it, read and answered by Lunarlight's `promql` component over the core's store as Prometheus' documentation of each function and operator says, and what the contract lists as refused MUST be refused with `bad_data`, naming it. |
| **ARCH-R549** | The core's proof of the metrics pipeline MUST answer `working` only where every target answered its last scrape, every series a target declares is present in the store, every panel's query resolves against stored data and, where a renderer is settled, the dashboards it holds are the generated files; otherwise `unproven`, naming each target down, series missing and panel resolving nothing; and `unknown` where the store could not be read. The pipeline's state MUST be `unconfigured` where no service declares `metrics`, `unconfigured-store` while the store cannot be written, `stale` where no sample is newer than two intervals, `partial`, naming which, while the proof is not `working`, and `healthy` otherwise. |
| **ARCH-R930** | Each dashboard `GET /api/metrics` lists MUST carry `address`, where the web surface draws it: the address pairing material carries (`N1-R47`) followed by `/metrics/<name>`, the dashboard's name written as one path segment, percent-encoded. Where the web surface has not been served encrypted to the household network, no dashboard MUST carry one, and the reading MUST carry `unaddressed`, saying in words any surface can show why there is no address and how to serve the surface so there is one. The web surface MUST draw the dashboard named at that path (`G11-R45`), and a client MUST open the address as it is given and MUST NOT form one (`N26-R19`). |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [K1](../../10-functional/features/k-observability/k1-metrics.md) — metrics and dashboards
- [The `[[service]]` table](plugin-manifest-service.md) — where `metrics` is declared
- [The web API's automations](web-api-the-automations.md) — the reads and the actions that serve it
