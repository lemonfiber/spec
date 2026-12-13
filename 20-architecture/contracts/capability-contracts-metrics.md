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

## The store

The core scrapes every target every 30 seconds, over the network path its topology already gives
that service, so a target inside the VPN namespace is reached through the namespace and never
reported down for being asked from outside it (`K1-R2`, `K1-R10`). What it reads goes into an
append-only time-series store in the core's own data directory, beside nothing any service
holds. It is kept for `LEMONFIBER_METRICS_KEEP_DAYS`, a whole number from 1 to 365 and 30 where
none is recorded, and its projected growth is the last seven days' bytes per day carried over
the days kept (`K1-R9`). A target emitting more than 10 000 series keeps its first 10 000, and
the rest are dropped and counted rather than slowing every other target. Where the store cannot
be written, the core keeps scraping and answers `unconfigured-store`, never `healthy` (`K1-R11`).

## The dashboards

The curated dashboards are files the core generates from the stack's definition, one per
dashboard, each panel a query over stored series; adding a service with an exporter adds its
panels where a dashboard covers it. Regenerating writes them again, and a generated file changed
by hand is reported as drift and put back (`K1-R4`). The core answers each dashboard as data, its
panels with their series over a range, and the web surface draws them; no surface holds a copy
of a dashboard's queries.

A renderer is optional. A filler of `metrics.render`, such as Grafana installed as a plugin, has
its dashboards and its datasource provisioned from the generated files, read-only, and
regenerating overwrites them. It reads the store through a query endpoint the core serves in the
Prometheus query language, reachable only on the stack's own network, never published to the
host and never sent off the machine (`K1-R1`). `metrics.render@1` declares `dashboards` from
minor `0`, answering each dashboard the renderer holds and its panels' queries, so a dashboard
it saved outside the generated files, or one changed from them, is drift.

## The proof

The proof holds where every target answered its last scrape, every series a target declares is
present in the store, and every panel's query resolves against stored data rather than rendering
empty; and, where a renderer is settled, where the dashboards it holds are the generated files.
It names each target down, each series missing and each panel that resolves nothing (`K1-R5`,
`K1-R6`, `K1-R7`, `K1-R14`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R545** | A `[[service]]` in `stack.toml` or `plugin.toml` MAY declare `metrics`, with the `port` and `path` its exporter answers on inside the stack and the `series` it is expected to emit. The core MUST derive the scrape targets from the services settled in the stack, MUST scrape each service settled with `metrics` and MUST answer each one settled without it `unmonitored`, and MUST NOT take a target from anywhere but the stack's definition. |
| **ARCH-R546** | The core MUST scrape every target every 30 seconds over the network path the stack's topology gives that service, and MUST keep what it reads in an append-only time-series store in its own data directory, for `LEMONFIBER_METRICS_KEEP_DAYS`, a whole number from 1 to 365 and 30 where none is recorded, refusing a value outside that with a message naming the setting. It MUST answer the store's projected growth as the last seven days' bytes per day over the days kept, MUST keep at most 10 000 series per target, dropping and counting the rest, and MUST answer `unconfigured-store` while the store cannot be written. |
| **ARCH-R547** | The core MUST generate each curated dashboard as a file from the stack's definition, each panel a query over stored series, MUST write them again on regenerating, and MUST answer a generated file changed by hand as drift and put it back on regenerating. It MUST answer each dashboard as data, its panels with their series over a range, for the web surface to draw. |
| **ARCH-R548** | `metrics.render@1` MUST declare `dashboards` from minor `0`, answering each dashboard the renderer holds and its panels' queries. Where a filler of `metrics.render` is settled, the core MUST provision its dashboards and its datasource from the generated files, read-only, overwriting them on regenerating, MUST answer a dashboard it holds outside them or changed from them as drift, and MUST serve its store to it through a Prometheus-compatible query endpoint reachable only on the stack's own network, never published to the host. |
| **ARCH-R549** | The core's proof of the metrics pipeline MUST answer `working` only where every target answered its last scrape, every series a target declares is present in the store, every panel's query resolves against stored data and, where a renderer is settled, the dashboards it holds are the generated files; otherwise `unproven`, naming each target down, series missing and panel resolving nothing; and `unknown` where the store could not be read. The pipeline's state MUST be `unconfigured` where no service declares `metrics`, `unconfigured-store` while the store cannot be written, `stale` where no sample is newer than two intervals, `partial`, naming which, while the proof is not `working`, and `healthy` otherwise. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [K1](../../10-functional/features/k-observability/k1-metrics.md) — metrics and dashboards
- [The `[[service]]` table](plugin-manifest-service.md) — where `metrics` is declared
- [The web API's automations](web-api-the-automations.md) — the reads and the actions that serve it
