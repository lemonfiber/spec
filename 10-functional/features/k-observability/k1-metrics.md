---
id: K1
title: Metrics & dashboards
kind: feature
area: K
audience: operator
status: accepted
maturity: built
priority: P2
labels: [observability, verification]
relates: [B3, G7]
---

# K1 — Metrics & dashboards

**Status:** Accepted · **Audience:** Operator · **Area:** K — Observability

---

## Purpose

Give the operator the open-source-native metrics and dashboards they would
otherwise assemble by hand — a collector, a time-series store, a dashboard and an
exporter for each app — wired, kept and proven rather than left as a weekend of
glue. The core collects and stores the metrics itself, so there is no collector
or store to install and keep in step. The live dashboard
([B3](../b-running/b3-dashboard.md)) answers "what is my stack doing right now?";
this answers "what has it been doing, and is it trending somewhere I should care
about?"

## Behaviour

### Nothing leaves the machine

Metrics are collected, stored and drawn on the household's own machine: by the
core, by the web surface, and by a renderer where the operator installs one. The
stack's operational data is never shipped to a proprietary or hosted
observability service, and the store a renderer reads is reachable only inside
the stack.

### The core scrapes exporters and keeps what it reads

A service declares the exporter it is scraped through, and an exporter for an app
that has none of its own is a plugin like any other service. The core scrapes
each one on a schedule and keeps the samples in its own store, so trends survive
a restart. The operator gets queue depth, throughput, error rates and resource
use over time, not just an instantaneous number.

### Everything is generated from the stack

Scrape targets and dashboards are generated from the stack's own definition, not
configured by hand. What is scraped, and the dashboards shown against it, come
back the same on a rebuilt or moved stack, and the next operator can read what is
watched without reverse-engineering a UI's saved state.

### Dashboards are drawn on the web surface, and in a renderer if one is installed

The core ships a curated set of dashboards that draw from the real exporters in
the stack, and answers each one as data for the web surface to draw. Adding a
service that has an exporter adds it to what is scraped and, where a dashboard
covers it, to that dashboard. An operator who prefers a renderer of their own,
such as Grafana, installs it as a plugin: its dashboards are provisioned from
the same generated files, read-only, and anything it saves outside them is drift.

### It proves the pipeline, not the container

A running exporter container proves nothing about whether useful metrics arrive.
The core asserts empirically:

- **Targets up** — each target answered its last scrape, not merely that its
  container is running.
- **Series present** — the series each exporter declares actually exist in the
  store, so an exporter that starts but emits nothing is caught.
- **Dashboards render** — every panel's query resolves against stored data rather
  than showing "No data", and a renderer's dashboards are the generated ones.

A target whose container is healthy but whose series are absent is a failure, and
is reported as one.

### Non-interactive equivalents exist

Regenerating targets and dashboards, and running the pipeline proof, are each
reachable as plain subcommands, so the scripter is never forced through a UI.

## States

| State | Meaning |
|-------|---------|
| `unconfigured` | No service in the stack declares an exporter, so nothing is scraped |
| `healthy` | All targets up, expected series present, dashboards rendering |
| `partial` | Scraping, but one or more targets down, series missing or panels empty; names which |
| `stale` | No sample is newer than two scrape intervals |
| `unconfigured-store` | Scraping, but the core's store cannot be written, so nothing is being kept |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Exporter present but the target is down | Report the target as down explicitly; a running exporter container MUST NOT be reported as a healthy target. |
| Metric series missing after an upstream version change | Fail the series-present check and name the missing series, rather than silently drawing an empty panel. |
| Metrics store disk growth | Enforce a retention bound and surface projected growth, so the store does not quietly fill the disk it is meant to watch. |
| Scrape target behind the VPN namespace | Scrape it across the correct network path; a target reachable only inside the tunnel MUST NOT be reported down for being unroutable from the wrong namespace. |
| Dashboard query references a renamed metric | Surface the broken panel on the render proof rather than shipping a dashboard that shows "No data" as if it were zero. |
| Scraping but the store cannot be written | Distinguish "scraping but not keeping" from "healthy"; a store that cannot be written is not a healthy pipeline. |
| A service with no available exporter | State that it is unmonitored rather than implying coverage; absence of an exporter is reported, not hidden. |
| Clock skew between the store and a renderer | Derive ranges from the core's one clock, so a panel never draws a gap or a future sample. |
| Operator edits a dashboard by hand, in a generated file or in a renderer | The generated files are authoritative; regenerating restores them and the hand-edit is reported as drift, not silently kept. |
| High-cardinality series from a busy stack | Bound the series each target may emit; drop and count the rest rather than degrade the whole pipeline. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **K1-R1** | Metrics MUST be collected, stored and drawn on the machine, by the core, the web surface and any renderer installed, using open-source components, and MUST NOT be shipped to a third party or a hosted observability plane. |
| **K1-R2** | The core MUST scrape the exporter each service in the stack here (`B1-R23`) declares, on a schedule. |
| **K1-R3** | Scrape targets MUST be generated from the stack's definition, not configured by hand. |
| **K1-R4** | Dashboards MUST be generated as files from the stack's definition; a renderer's dashboards MUST be provisioned from them read-only, and anything it saves outside them MUST be reported as drift. |
| **K1-R5** | The core MUST report each target as up only where it answered its last scrape, and MUST NOT treat a running exporter container as a healthy target. |
| **K1-R6** | The core MUST assert that the series each exporter declares are present in its store, catching an exporter that starts but emits nothing. |
| **K1-R7** | The core MUST ship a curated dashboard set and assert that every panel's query resolves against stored data rather than drawing empty, and, where a renderer is installed, that its dashboards are the generated ones. |
| **K1-R8** | Adding a service that has an exporter MUST add it to what is scraped, so coverage tracks the stack. |
| **K1-R9** | The core's metrics store MUST enforce a retention bound and MUST surface projected disk growth. |
| **K1-R10** | A target reachable only inside the VPN namespace MUST be scraped across the correct network path and MUST NOT be reported down for a namespace mismatch. |
| **K1-R11** | Scraping while the store cannot be written MUST be distinguished from a healthy pipeline. |
| **K1-R12** | A service in the stack here (`B1-R23`) with no available exporter MUST be reported as unmonitored rather than implied to be covered. One that is declared and is not in the stack here MUST be in no list, target, dashboard or proof, and asking for its dashboard by name MUST be answered that it has not been started here. |
| **K1-R13** | Regenerating targets and dashboards, and running the pipeline proof, MUST each be reachable non-interactively. |
| **K1-R14** | A failed target, series or render check MUST be distinguished from success, and each failure MUST carry a remedy ([G4](../g-ux/g4-error-model.md)). |

## Related

- [B3 Live dashboard](../b-running/b3-dashboard.md) — the instantaneous view this complements with history
- [G7 Health summary](../g-ux/g7-health-summary.md) — the single-line verdict metrics feed
- [K2 Uptime monitoring](k2-uptime.md) — the independent second opinion on reachability
- [C5 Storage](../c-trust/c5-storage.md) — the disk the metrics store must not quietly consume
- [Metrics contract](../../../20-architecture/contracts/capability-contracts-metrics.md) — what is scraped, kept and drawn, and the optional renderer
