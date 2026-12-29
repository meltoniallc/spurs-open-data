# Changelog

All notable dataset snapshots and schema updates to `spurs-open-data` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Dataset releases use calendar version tags matching the catalog snapshot date (`vYYYY.MM.DD`).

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
