# spurs-open-data

[![CI](https://github.com/meltoniallc/spurs-open-data/actions/workflows/ci.yml/badge.svg)](https://github.com/meltoniallc/spurs-open-data/actions/workflows/ci.yml)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](LICENSE)

![SPURS Checklist: 7,215 printings · 228 sets](badges/spurs-checklist-count.svg)
![Ghost Index: 9 published cases](badges/ghost-index-cases.svg)

**Evidence-led CC-BY-4.0 open dataset for San Antonio Spurs basketball cards: structured checklists, Ghost Index research dossiers, the 476-term Hobby Atlas glossary, an OpenAPI 3.1 schema, and RSS 2.0 / JSON Feed 1.1 feeds.**

Published by [Meltonia](https://www.meltonia.com). Zero personally identifiable information (zero-PII); strictly public sports-card reference metadata.

## Verified Dataset Snapshot

Read directly from [`data/v1/summary.json`](data/v1/summary.json) (catalog version `2026.12.13-manufacturer.12-883a761fd743`, generated `2026-12-13T00:00:00.000Z`):

| Metric | Verified Count | Source File |
| --- | ---: | --- |
| **Cataloged Printings** | **7,215** | [`data/v1/summary.json`](data/v1/summary.json), [`data/v1/releases.json`](data/v1/releases.json) |
| **Unique Designs** | **4,993** | [`data/v1/summary.json`](data/v1/summary.json), [`data/v1/releases.json`](data/v1/releases.json) |
| **Cataloged Releases** | **228** | [`data/v1/releases.json`](data/v1/releases.json) |
| **Structured Player Catalogs** | **3** | Victor Wembanyama (`100` releases / `2,810` printings), Dylan Harper (`73` / `3,457`), Stephon Castle (`55` / `948`) |
| **2026–27 Season Spotlight** | **174** printings | `4` unique releases (`2026-27-topps`, `2026-27-topps-chrome`, `2026-27-topps-hoops`, `2026-27-topps-now`), `12` player-release entries |
| **Ghost Index Dossiers** | **10** tracked | `9` published cases (`6` SSP set family, `3` classification not established) + `1` unpublished candidate ([`data/v1/ghost-index.json`](data/v1/ghost-index.json)) |
| **Hobby Atlas Glossary Terms** | **476** | [`data/v1/glossary.json`](data/v1/glossary.json) |
| **Matched Storefront References** | **80** | Public in-stock linked storefront matches (`totals.inStockLinked`) |

### Null-Means-Unknown Doctrine

Unsourced print runs, serial limits, grader populations, physical sightings, and case assessments are always published explicitly as `null` or `not_assessed` — never invented as `0` or inferred from missing records.

## Live Collector Web Tools

- [**SPURS Checklist**](https://www.meltonia.com/pages/checklist) — Interactive Spurs Players Unified Rookie Sets checklist (`Own` / `Need` / `Watching` / `Not Chasing`) covering Victor Wembanyama, Stephon Castle, Dylan Harper, and Carter Bryant.
- [**The Ghost Index**](https://www.meltonia.com/pages/ghost-index) — Evidence-led rare card investigation ledger keeping verified sightings, official checklist records, and unresolved questions strictly distinct.
- [**The Ladder Room**](https://www.meltonia.com/pages/ladder-room) — Live inventory grouped by card design and ordered scarcest-first along each parallel ladder.
- [**Meltonia Hobby Atlas**](https://www.meltonia.com/pages/hobby-atlas) — Plain-English card-collecting reference definitions and glossary.

## Repository Contents

### Versioned JSON API & OpenAPI 3.1 (`data/v1/`)

- [`data/v1/summary.json`](data/v1/summary.json) — Top-level counts, player summaries, season breakdown, 2026–27 spotlight, and Ghost Index totals.
- [`data/v1/releases.json`](data/v1/releases.json) — All 228 player-release entries sorted newest-first with counts, verification status, and source links.
- [`data/v1/ghost-index.json`](data/v1/ghost-index.json) — Unified Ghost Index evidence ledger separating 9 published cases and 1 unpublished candidate.
- [`data/v1/glossary.json`](data/v1/glossary.json) — 476-term Meltonia Hobby Atlas glossary with canonical `#term-{id}` anchors.
- [`data/v1/openapi.json`](data/v1/openapi.json) — OpenAPI 3.1.0 machine-readable schema.

### Syndication Feeds (`feeds/`)

- **Releases (RSS 2.0):** [`feeds/releases.xml`](feeds/releases.xml) (`https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/feeds/releases.xml`)
- **Releases (JSON Feed 1.1):** [`feeds/releases.json`](feeds/releases.json) (`https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/feeds/releases.json`)
- **Ghost Index Cases (RSS 2.0):** [`feeds/ghost-index.xml`](feeds/ghost-index.xml) (`https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/feeds/ghost-index.xml`)

### Badges, Open Graph Previews, Checksums & LLM Discovery

- [`badges/spurs-checklist-count.svg`](badges/spurs-checklist-count.svg) & [`badges/ghost-index-cases.svg`](badges/ghost-index-cases.svg)
- [`og/`](og/) — 12 static SVG preview cards (3 player summaries + 9 published Ghost Index dossiers)
- [`SHA256SUMS`](SHA256SUMS) — Deterministic SHA-256 checksum manifest covering all 22 published JSON, feed, badge, and OG SVG artifacts
- [`llms.txt`](llms.txt) — Machine-readable LLM discovery index for this open dataset

## Quickstart

### Fetch with `curl`

```bash
# Catalog summary & counts
curl -sSf https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1/summary.json | jq '.totals, .ghostIndex'

# Releases, Ghost Index dossiers, Glossary, and OpenAPI 3.1 schema
curl -sSf https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1/releases.json | jq '.releases[:3]'
curl -sSf https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1/ghost-index.json | jq '.counts'
curl -sSf https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1/glossary.json | jq '{termCount, sample: .terms[:3]}'
curl -sSf https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1/openapi.json | jq '{openapi, title: .info.title}'
```

### Fetch with Python (stdlib only — zero dependencies)

```python
import json
import urllib.request

BASE = "https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1"

def fetch_json(name: str) -> dict:
    with urllib.request.urlopen(f"{BASE}/{name}", timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))

summary = fetch_json("summary.json")
releases = fetch_json("releases.json")
ghost_index = fetch_json("ghost-index.json")
glossary = fetch_json("glossary.json")
openapi = fetch_json("openapi.json")

print("Catalog:", summary["catalogVersion"])
print("Totals:", summary["totals"])
print("Releases loaded:", len(releases["releases"]))
print("Ghost Index published cases:", len(ghost_index["cases"]))
print("Glossary terms:", len(glossary["terms"]))
print("OpenAPI version:", openapi["openapi"])
```

## Validation

Every pull request and push to `main` validates JSON structure, OpenAPI 3.1 metadata, cross-file count reconciliation, RSS 2.0 / JSON Feed 1.1 formatting, and SVG XML well-formedness using Python's standard library:

```bash
python3 -B -m unittest discover -s tests -v
```

## Attribution, Scope & License

- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). When reusing or adapting this dataset, please attribute **Meltonia LLC** with a link to `https://www.meltonia.com/pages/checklist` or this repository.
- **Scope & Privacy:** Zero-PII public basketball-card hobby reference dataset. Contains no customer records, personal data, or private pricing formulas.
- **Disclaimer:** Meltonia LLC is an independent sports-card dealer in San Antonio, TX — not affiliated with or endorsed by the NBA, the San Antonio Spurs, Panini, or Topps.

## Related Meltonia Open Source

- [`meltoniallc/echo-dag`](https://github.com/meltoniallc/echo-dag) — Zero-dependency Python 3.10+ 4-layer Merkle DAG, static prompt-injection quarantine, and submodular skill fusion for AI coding agents.
- [`meltoniallc/pre-merge-gate`](https://github.com/meltoniallc/pre-merge-gate) — Zero-dependency Python pre-merge gate with commit/tree-SHA verified local CI receipts and branch-protection checks.
