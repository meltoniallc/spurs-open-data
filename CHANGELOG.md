# Changelog

All notable dataset snapshots and schema updates to `spurs-open-data` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Dataset releases use calendar version tags matching the catalog snapshot date (`vYYYY.MM.DD`).

## [Unreleased] - 2026-12-31

Refreshed public dataset to catalog snapshot `2026.12.13-manufacturer.12-883a761fd743` (generated `2026-12-13T00:00:00.000Z`).

### Changed

- **Versioned JSON dataset (`data/v1/`)**:
  - Updated `data/v1/summary.json` and `data/v1/releases.json` from **7,090** printings / **211** releases / **4,868** designs to **7,215** cataloged printings across **228** releases and **4,993** unique designs covering Victor Wembanyama (`100` releases / `2,810` printings), Dylan Harper (`73` / `3,457`), and Stephon Castle (`55` / `948`).
  - Expanded the 2026–27 Season Spotlight from `114` printings (`2` unique releases) to **174** printings across `4` unique releases (`2026-27-topps`, `2026-27-topps-chrome`, `2026-27-topps-hoops`, `2026-27-topps-now`) and `12` player-release entries, plus added newly verified 2025–26 Topps and Bowman Sapphire entries.
  - Updated `data/v1/glossary.json` (`sourceMd5: 1ca4cf48bad3a920c137811df27b5a86`) with enriched collector nuance notes across the 476 Hobby Atlas terms.
  - Refreshed `data/v1/ghost-index.json`, `data/v1/openapi.json`, RSS 2.0 / JSON Feed 1.1 feeds (`feeds/`), status badges (`badges/`), and player Open Graph preview SVGs (`og/`).
- **Validation suite (`tests/test_dataset_integrity.py`)**:
  - Replaced hardcoded snapshot printing counts with dynamic assertions against `data/v1/summary.json` so future catalog refreshes validate strictly without brittle literals.

### Added

- Deterministic `SHA256SUMS` checksum manifest covering all 22 published JSON, feed, badge, and OG SVG artifacts, verified in CI.
- Public LLM discovery index (`llms.txt`) synchronized with `data/v1/summary.json`.

## [2026.12.13] - 2026-12-29

Initial public CC-BY-4.0 release of `spurs-open-data` for catalog snapshot `2026.12.13-manufacturer.12-a4ca5b936414` (generated `2026-12-13T00:00:00.000Z`).

### Added

- **Versioned JSON dataset (`data/v1/`)**:
  - `data/v1/summary.json` and `data/v1/releases.json`: **7,090** cataloged printings across **211** releases and **4,868** unique designs covering Victor Wembanyama (93 releases / 2,746 printings), Dylan Harper (70 / 3,432), and Stephon Castle (48 / 912), including the 2026–27 Season Spotlight (114 printings across `2026-27-topps` and `2026-27-topps-hoops`).
  - `data/v1/ghost-index.json`: **9** published Ghost Index research dossiers (6 SSP set family, 3 classification not established) plus **1** unpublished candidate following the Null-Means-Unknown doctrine.
  - `data/v1/glossary.json`: **476** Hobby Atlas glossary terms with canonical `#term-{id}` anchors.
  - `data/v1/openapi.json`: OpenAPI 3.1.0 machine-readable schema for all `data/v1/` endpoints.
- **Syndication feeds (`feeds/`)**:
  - RSS 2.0 feeds (`feeds/releases.xml`, `feeds/ghost-index.xml`) and JSON Feed 1.1 (`feeds/releases.json`).
- **Visual metadata assets (`badges/`, `og/`)**:
  - SVG status badges and 12 static Open Graph SVG preview cards (3 player summaries and 9 published Ghost Index cases).
- **Developer & research standards**:
  - Zero-dependency Python 3.10+ stdlib example client (`examples/fetch_spurs_open_data.py`) supporting both `--local-dir` and live raw GitHub fetches.
  - Dataset citation metadata (`CITATION.cff`), security & data provenance policy (`SECURITY.md`), and cross-OS integrity test suite (`tests/test_dataset_integrity.py`).

[2026.12.13]: https://github.com/meltoniallc/spurs-open-data/releases/tag/v2026.12.13
