#!/usr/bin/env python3
"""Zero-dependency Python 3.10+ client for meltoniallc/spurs-open-data.

Loads ``data/v1/summary.json`` and ``data/v1/ghost-index.json`` either from a
local repository checkout (``--local-dir``) or from live raw GitHub URLs.

Usage:
  python3 examples/fetch_spurs_open_data.py --local-dir .
  python3 examples/fetch_spurs_open_data.py --local-dir . --json
  python3 examples/fetch_spurs_open_data.py
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = (
    "https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1"
)


def _load_local_json(data_dir: Path, filename: str) -> dict[str, Any]:
    path = data_dir / filename
    if path.is_symlink():
        raise ValueError(f"Refusing to read symlinked dataset file: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected JSON object in {path}")
    return data


def _fetch_remote_json(base_url: str, filename: str, timeout: float) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/{filename}"
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"Refusing non-HTTPS dataset URL: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "spurs-open-data-example/1.0 (+https://github.com/meltoniallc/spurs-open-data)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise TypeError(f"Expected JSON object from {url}")
    return payload


def load_dataset(
    *,
    local_dir: Path | None = None,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return ``(summary, ghost_index)`` dicts from local disk or HTTPS."""
    if local_dir is not None:
        resolved = local_dir.resolve()
        candidate = resolved / "data" / "v1"
        data_dir = candidate if candidate.is_dir() else resolved
        return (
            _load_local_json(data_dir, "summary.json"),
            _load_local_json(data_dir, "ghost-index.json"),
        )
    return (
        _fetch_remote_json(base_url, "summary.json", timeout),
        _fetch_remote_json(base_url, "ghost-index.json", timeout),
    )


def build_report(summary: dict[str, Any], ghost_index: dict[str, Any]) -> dict[str, Any]:
    """Build a compact structured overview combining summary and Ghost Index."""
    totals = summary["totals"]
    gi_counts = ghost_index["counts"]
    published_cases = [
        {
            "caseId": case["caseId"],
            "player": case["player"],
            "title": case["title"],
            "classification": case["manufacturerClassification"]["label"],
            "sightingsCount": case["sightingsCount"],
        }
        for case in ghost_index.get("cases", [])
    ]
    return {
        "catalogVersion": summary["catalogVersion"],
        "generatedAt": summary["generatedAt"],
        "license": summary["license"],
        "totals": {
            "players": totals["players"],
            "releases": totals["releases"],
            "printings": totals["printings"],
            "designs": totals["designs"],
            "glossaryTerms": totals["glossaryTerms"],
        },
        "players": [
            {
                "id": player["id"],
                "player": player["player"],
                "releases": player["releaseCount"],
                "printings": player["itemCount"],
                "designs": player["designCount"],
            }
            for player in summary.get("players", [])
        ],
        "ghostIndex": {
            "total": gi_counts["total"],
            "published": gi_counts["published"],
            "candidate": gi_counts["candidate"],
            "cases": published_cases,
        },
    }


def format_report(report: dict[str, Any]) -> str:
    """Format the structured overview as plain text."""
    totals = report["totals"]
    ghost = report["ghostIndex"]
    lines = [
        f"Catalog Version: {report['catalogVersion']}",
        f"Generated At:    {report['generatedAt']}",
        f"License:         {report['license']}",
        (
            "Totals:          "
            f"{totals['printings']:,} printings | "
            f"{totals['designs']:,} designs | "
            f"{totals['releases']} releases | "
            f"{totals['players']} players | "
            f"{totals['glossaryTerms']} glossary terms"
        ),
        "",
        "Players:",
    ]
    for player in report["players"]:
        lines.append(
            f"  - {player['player']}: {player['printings']:,} printings "
            f"across {player['releases']} releases ({player['designs']:,} designs)"
        )
    lines.extend(
        [
            "",
            (
                f"Ghost Index:     {ghost['published']} published cases, "
                f"{ghost['candidate']} candidate ({ghost['total']} tracked)"
            ),
        ]
    )
    for case in ghost["cases"]:
        sightings = "unknown" if case["sightingsCount"] is None else str(case["sightingsCount"])
        lines.append(
            f"  - {case['caseId']} | {case['player']} | {case['title']} "
            f"[{case['classification']}; sightings={sightings}]"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Load and inspect summary.json and ghost-index.json from spurs-open-data.",
    )
    parser.add_argument(
        "--local-dir",
        type=Path,
        default=None,
        help="Read dataset files from a local checkout (directory containing data/v1/ or data/v1 itself).",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"HTTPS base URL for remote data/v1 files (default: {DEFAULT_BASE_URL}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="HTTP request timeout in seconds for remote fetches (default: 30).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON output instead of human-readable text.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = build_parser().parse_args(argv)
    try:
        summary, ghost_index = load_dataset(
            local_dir=args.local_dir,
            base_url=args.base_url,
            timeout=args.timeout,
        )
        report = build_report(summary, ghost_index)
    except (OSError, TypeError, ValueError, KeyError, json.JSONDecodeError, urllib.error.URLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
