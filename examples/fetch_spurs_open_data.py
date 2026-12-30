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
import ipaddress
import json
import math
import os
import socket
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = (
    "https://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1"
)
MAX_JSON_BYTES = 10 * 1024 * 1024  # 10 MiB hard ceiling for local and remote reads
MAX_REDIRECTS = 3
_BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".arpa")


def _is_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _validate_remote_url(url: str) -> urllib.parse.SplitResult:
    """Validate that ``url`` is a clean public HTTPS URL with no credentials or control characters."""
    if not isinstance(url, str) or not url or any(ch.isspace() or ord(ch) < 32 for ch in url):
        raise ValueError(f"Refusing malformed dataset URL: {url!r}")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise ValueError(f"Refusing non-HTTPS dataset URL: {url}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"Refusing dataset URL with embedded credentials: {url}")
    if parsed.query or parsed.fragment:
        raise ValueError(f"Refusing dataset URL with query or fragment: {url}")
    host = parsed.hostname.lower().rstrip(".")
    if not host or host == "localhost" or host.endswith(_BLOCKED_HOST_SUFFIXES):
        raise ValueError(f"Refusing non-public dataset host: {host!r}")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        # Reject single-label or all-numeric integer/octal/hex IPv4 obfuscations (e.g. 2130706433, 0x7f000001).
        if "." not in host:
            raise ValueError(f"Refusing unqualified dataset host: {host!r}") from None
        labels = host.split(".")
        if all(lbl.isdigit() or lbl.startswith("0x") for lbl in labels):
            raise ValueError(f"Refusing numeric dataset host literal: {host!r}") from None
    else:
        if not _is_public_ip(ip):
            raise ValueError(f"Refusing non-public dataset IP address: {host!r}")
    return parsed


def _assert_public_host(host: str, port: int) -> None:
    """Reject hostnames that resolve to loopback, private, link-local, or non-global IP addresses."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not infos:
        raise ValueError(f"Unable to resolve dataset host: {host!r}")
    for _family, _socktype, _proto, _canonname, sockaddr in infos:
        raw_ip = str(sockaddr[0]).split("%", 1)[0]
        ip = ipaddress.ip_address(raw_ip)
        if not _is_public_ip(ip):
            raise ValueError(f"Refusing dataset host resolving to non-public IP: {host!r}")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Redirect handler that re-validates every redirect target against SSRF rules."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved_url = urllib.parse.urljoin(req.full_url, newurl)
        parsed = _validate_remote_url(resolved_url)
        _assert_public_host(parsed.hostname or "", parsed.port or 443)
        return super().redirect_request(req, fp, code, msg, headers, resolved_url)


def _validate_filename(filename: str) -> str:
    if not filename or "/" in filename or "\\" in filename or filename in {".", ".."}:
        raise ValueError(f"Invalid dataset filename: {filename!r}")
    return filename


def _load_local_json(data_dir: Path, filename: str) -> dict[str, Any]:
    _validate_filename(filename)
    path = data_dir / filename
    if path.is_symlink():
        raise ValueError(f"Refusing to read symlinked dataset file: {path}")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        raise FileNotFoundError(f"Dataset file not found: {path}") from None
    except OSError as exc:
        raise ValueError(f"Refusing to open unsafe dataset file {path}: {exc}") from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"Refusing to read non-regular dataset file: {path}")
        if st.st_size > MAX_JSON_BYTES:
            raise ValueError(f"Dataset file exceeds {MAX_JSON_BYTES} byte limit: {path}")
        with os.fdopen(fd, "rb") as fh:
            fd = -1
            raw = fh.read(MAX_JSON_BYTES + 1)
    finally:
        if fd >= 0:
            os.close(fd)
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError(f"Dataset file exceeds {MAX_JSON_BYTES} byte limit: {path}")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected JSON object in {path}")
    return data


def _fetch_remote_json(base_url: str, filename: str, timeout: float) -> dict[str, Any]:
    _validate_filename(filename)
    if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError(f"Timeout must be a positive finite number (got {timeout!r})")
    _validate_remote_url(base_url.rstrip("/"))
    url = f"{base_url.rstrip('/')}/{filename}"
    parsed = _validate_remote_url(url)
    _assert_public_host(parsed.hostname or "", parsed.port or 443)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "spurs-open-data-example/1.0 (+https://github.com/meltoniallc/spurs-open-data)"},
    )
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    with opener.open(req, timeout=timeout) as resp:
        final_url = resp.geturl()
        if final_url:
            _validate_remote_url(final_url)
        content_length = resp.headers.get("Content-Length") if resp.headers else None
        if content_length is not None:
            try:
                if int(content_length) > MAX_JSON_BYTES:
                    raise ValueError(f"Remote dataset response exceeds {MAX_JSON_BYTES} byte limit: {url}")
            except ValueError as exc:
                if "byte limit" in str(exc):
                    raise
        raw = resp.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError(f"Remote dataset response exceeds {MAX_JSON_BYTES} byte limit: {url}")
    payload = json.loads(raw.decode("utf-8"))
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
        data_part = resolved / "data"
        candidate = data_part / "v1"
        if data_part.is_symlink() or candidate.is_symlink():
            raise ValueError(f"Refusing to traverse symlinked dataset directory under {resolved}")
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
            "classification": (case.get("manufacturerClassification") or {}).get("label") or "unknown",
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
