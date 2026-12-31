"""Integrity and schema validation tests for spurs-open-data (stdlib unittest)."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_V1 = ROOT / "data" / "v1"
FEEDS_DIR = ROOT / "feeds"
BADGES_DIR = ROOT / "badges"
OG_DIR = ROOT / "og"
EXAMPLES_DIR = ROOT / "examples"

_DISALLOWED_PUBLIC_TOKENS = (
    ".".join(("checklist", "meltonia", "com")),
    "-".join(("meltonia", "card", "atlas")),
    "-".join(("meltonia", "automation")),
    "-".join(("meltonia", "cockpit")),
    "-".join(("meltonia", "harness")),
    "-".join(("meltonia", "operator", "console")),
    "".join(("melton", "ite")),
    "-".join(("comps", "daily")),
    "-".join(("meltonia", "continuity")),
)
_SHA256_LINE_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")
_LOCAL_PATH_RE = re.compile(
    r"(?i)(?:file://|(?<![A-Za-z0-9_])/(?:Users|home|root|etc)/|[A-Z]:\\\\(?:Users|Windows|Program Files)|\\\\\\\\wsl)"
)
_CREDENTIAL_PREFIX_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_\-])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}|"
    r"(?<![A-Za-z0-9_\-])sk-[A-Za-z0-9_\-]{20,}|"
    r"(?<![A-Za-z0-9_\-])gh[pousr]_[A-Za-z0-9]{20,}|"
    r"(?<![A-Za-z0-9_\-])github_pat_[A-Za-z0-9_]{30,}|"
    r"(?<![A-Za-z0-9_\-])xox[baprs]-[A-Za-z0-9\-]{10,}|"
    r"(?<![A-Za-z0-9_\-])(?:AKIA|ASIA)[0-9A-Z]{16}\b|"
    r"(?<![A-Za-z0-9_\-])shp(?:at|ss|ca|pa)_[a-fA-F0-9]{32}|"
    r"(?<![A-Za-z0-9_\-])AIza[0-9A-Za-z_\-]{35}|"
    r"(?<![A-Za-z0-9_\-])glpat-[A-Za-z0-9_\-]{20,}|"
    r"(?<![A-Za-z0-9_\-])npm_[A-Za-z0-9]{30,}|"
    r"(?<![A-Za-z0-9_\-])hf_[A-Za-z0-9]{20,}|"
    r"(?<![A-Za-z0-9_\-])xai-[A-Za-z0-9_\-]{20,}|"
    r"-----BEGIN [A-Z0-9 ]{0,40}PRIVATE KEY(?: BLOCK)?-----"
    r")"
)
_SVG_ACTIVE_RAW_RE = re.compile(
    r"(?i)(?:<\s*(?:[a-z0-9_-]+:)?(?:script|foreignObject)\b"
    r"|\bon[a-z]+\s*="
    r"|javascript:"
    r"|vbscript:"
    r"|<!(?:DOCTYPE|ENTITY)\b"
    r"|(?:xlink:)?href\s*=\s*[\"']\s*(?:https?:|//|javascript:))"
)


def _load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path} must parse to a JSON object"
    return data


def _load_example_client_module():
    script = EXAMPLES_DIR / "fetch_spurs_open_data.py"
    spec = importlib.util.spec_from_file_location("fetch_spurs_open_data", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DatasetIntegrityTest(unittest.TestCase):
    def test_all_json_files_parse_cleanly(self):
        json_files = sorted(DATA_V1.glob("*.json")) + sorted(FEEDS_DIR.glob("*.json"))
        self.assertGreaterEqual(len(json_files), 6)
        for path in json_files:
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                data = _load_json(path)
                self.assertTrue(data, f"{path} should not be empty")

    def test_openapi_spec_is_valid_3_1(self):
        raw_text = (DATA_V1 / "openapi.json").read_text(encoding="utf-8")
        raw_lower = raw_text.lower()
        for token in _DISALLOWED_PUBLIC_TOKENS:
            self.assertNotIn(token, raw_lower, f"Disallowed token leaked in openapi.json: {token}")
        spec = json.loads(raw_text)
        self.assertTrue(str(spec.get("openapi", "")).startswith("3.1."))
        self.assertEqual(spec["info"]["license"]["identifier"], "CC-BY-4.0")
        self.assertIn("/data/v1/summary.json", spec["paths"])
        self.assertIn("/data/v1/releases.json", spec["paths"])
        self.assertIn("/data/v1/ghost-index.json", spec["paths"])
        self.assertIn("/data/v1/glossary.json", spec["paths"])
        self.assertIn("/data/v1/openapi.json", spec["paths"])
        # Every documented path must correspond to a static file hosted in this repository.
        for api_path in spec["paths"]:
            self.assertNotIn("{", api_path, f"Unhosted templated path in openapi.json: {api_path}")
            target = (ROOT / api_path.lstrip("/")).resolve()
            self.assertTrue(target.is_relative_to(ROOT.resolve()))
            self.assertTrue(target.is_file(), f"Documented OpenAPI path missing from repo: {api_path}")
        self.assertTrue(spec["components"]["schemas"])
        server_urls = [srv["url"] for srv in spec.get("servers", [])]
        self.assertTrue(server_urls)
        for url in server_urls:
            self.assertTrue(url.startswith("https://"))

    def test_summary_reconciles_with_releases_ghost_index_and_glossary(self):
        summary = _load_json(DATA_V1 / "summary.json")
        releases = _load_json(DATA_V1 / "releases.json")
        ghost = _load_json(DATA_V1 / "ghost-index.json")
        glossary = _load_json(DATA_V1 / "glossary.json")

        self.assertEqual(summary["schemaVersion"], 1)
        self.assertEqual(summary["apiVersion"], "v1")
        self.assertEqual(
            summary["license"], "https://creativecommons.org/licenses/by/4.0/"
        )

        totals = summary["totals"]
        self.assertEqual(totals["players"], len(summary["players"]))
        self.assertEqual(totals["releases"], releases["totalReleases"])
        self.assertEqual(totals["releases"], len(releases["releases"]))
        self.assertEqual(totals["printings"], releases["totalPrintings"])
        self.assertEqual(
            totals["printings"],
            sum(item["itemCount"] for item in releases["releases"]),
        )
        self.assertEqual(
            totals["printings"],
            sum(player["itemCount"] for player in summary["players"]),
        )
        self.assertEqual(
            totals["designs"],
            sum(item["designCount"] for item in releases["releases"]),
        )
        self.assertEqual(
            totals["designs"],
            sum(player["designCount"] for player in summary["players"]),
        )
        self.assertEqual(totals["glossaryTerms"], glossary["termCount"])
        self.assertEqual(totals["glossaryTerms"], len(glossary["terms"]))

        gi_summary = summary["ghostIndex"]
        self.assertEqual(gi_summary["totalTracked"], ghost["counts"]["total"])
        self.assertEqual(gi_summary["publishedCount"], ghost["counts"]["published"])
        self.assertEqual(gi_summary["candidateCount"], ghost["counts"]["candidate"])
        self.assertEqual(gi_summary["publishedCount"], len(ghost["cases"]))
        self.assertEqual(gi_summary["candidateCount"], len(ghost["candidates"]))
        self.assertEqual(
            gi_summary["totalTracked"],
            len(ghost["cases"]) + len(ghost["candidates"]),
        )

    def test_json_feed_v1_1_integrity(self):
        releases = _load_json(DATA_V1 / "releases.json")
        feed = _load_json(FEEDS_DIR / "releases.json")
        self.assertEqual(feed["version"], "https://jsonfeed.org/version/1.1")
        self.assertEqual(len(feed["items"]), len(releases["releases"]))
        self.assertTrue(feed["feed_url"].startswith("https://"))
        self.assertTrue(feed["home_page_url"].startswith("https://www.meltonia.com/"))

    def test_rss_xml_feeds_parse_and_match_counts(self):
        releases = _load_json(DATA_V1 / "releases.json")
        ghost = _load_json(DATA_V1 / "ghost-index.json")

        xml_files = sorted(FEEDS_DIR.glob("*.xml"))
        self.assertGreaterEqual(len(xml_files), 2)
        item_counts: dict[str, int] = {}
        for path in xml_files:
            with self.subTest(feed=path.name):
                root = ET.fromstring(path.read_text(encoding="utf-8"))
                self.assertEqual(root.tag, "rss")
                self.assertEqual(root.attrib.get("version"), "2.0")
                channel = root.find("channel")
                self.assertIsNotNone(channel)
                items = channel.findall("item")
                self.assertGreater(len(items), 0)
                item_counts[path.name] = len(items)

        self.assertEqual(item_counts["releases.xml"], len(releases["releases"]))
        self.assertEqual(item_counts["ghost-index.xml"], len(ghost["cases"]))

    def test_svg_badges_and_og_cards_parse_as_valid_svg(self):
        badge_svgs = sorted(BADGES_DIR.glob("*.svg"))
        og_svgs = sorted(OG_DIR.glob("*.svg"))
        all_svgs = sorted({*badge_svgs, *og_svgs, *ROOT.rglob("*.svg")})
        self.assertGreaterEqual(len(badge_svgs), 2)
        self.assertGreaterEqual(len(og_svgs), 1)
        for path in all_svgs:
            with self.subTest(svg=path.relative_to(ROOT).as_posix()):
                raw_text = path.read_text(encoding="utf-8")
                self.assertIsNone(
                    _SVG_ACTIVE_RAW_RE.search(raw_text),
                    f"Active or external SVG construct detected in {path}",
                )
                root = ET.fromstring(raw_text)
                self.assertTrue(
                    root.tag == "svg" or root.tag.endswith("}svg"),
                    f"Expected <svg> root in {path}, got {root.tag}",
                )
                self.assertTrue(root.attrib.get("viewBox") or root.attrib.get("width"))
                for elem in root.iter():
                    local_tag = elem.tag.rsplit("}", 1)[-1].lower()
                    self.assertNotIn(
                        local_tag,
                        {"script", "foreignobject"},
                        f"Disallowed <{local_tag}> element in {path}",
                    )
                    for attr_name, attr_val in elem.attrib.items():
                        local_attr = attr_name.rsplit("}", 1)[-1].lower()
                        self.assertFalse(
                            local_attr.startswith("on"),
                            f"Disallowed event handler attribute {local_attr!r} in {path}",
                        )
                        val_lower = attr_val.strip().lower()
                        self.assertNotIn(
                            "javascript:",
                            val_lower,
                            f"Disallowed javascript: URI in {path}",
                        )
                        if local_attr in {"href", "src"}:
                            self.assertFalse(
                                val_lower.startswith(("http://", "https://", "//", "javascript:", "data:")),
                                f"Disallowed external/active {local_attr}={attr_val!r} in {path}",
                            )

    def test_json_and_xml_files_contain_no_local_paths_or_credentials(self):
        data_files = (
            sorted(DATA_V1.glob("*.json"))
            + sorted(FEEDS_DIR.glob("*.json"))
            + sorted(FEEDS_DIR.glob("*.xml"))
            + sorted(BADGES_DIR.glob("*.svg"))
            + sorted(OG_DIR.glob("*.svg"))
            + [
                ROOT / name
                for name in ("README.md", "llms.txt", "CHANGELOG.md", "CITATION.cff", "SECURITY.md", "SHA256SUMS")
            ]
        )
        self.assertGreaterEqual(len(data_files), 28)
        for path in data_files:
            self.assertTrue(path.is_file(), f"Required public file missing: {path}")
            with self.subTest(file=path.relative_to(ROOT).as_posix()):
                text = path.read_text(encoding="utf-8")
                lower = text.lower()
                self.assertIsNone(
                    _LOCAL_PATH_RE.search(text),
                    f"Local filesystem path leaked in {path}",
                )
                self.assertIsNone(
                    _CREDENTIAL_PREFIX_RE.search(text),
                    f"Credential-shaped token prefix found in {path}",
                )
                for token in _DISALLOWED_PUBLIC_TOKENS:
                    self.assertNotIn(
                        token,
                        lower,
                        f"Disallowed private or retired token ({token}) leaked in {path}",
                    )

    def test_sha256sums_manifest_integrity(self):
        manifest_path = ROOT / "SHA256SUMS"
        self.assertTrue(manifest_path.is_file(), "SHA256SUMS must exist at repository root")
        expected_files = sorted(
            path.relative_to(ROOT).as_posix()
            for path in (
                *DATA_V1.glob("*.json"),
                *FEEDS_DIR.glob("*.json"),
                *FEEDS_DIR.glob("*.xml"),
                *BADGES_DIR.glob("*.svg"),
                *OG_DIR.glob("*.svg"),
            )
        )
        lines = [line for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        seen_paths: list[str] = []
        for line in lines:
            match = _SHA256_LINE_RE.match(line)
            self.assertIsNotNone(match, f"Malformed SHA256SUMS line: {line!r}")
            expected_digest, rel_path = match.group(1), match.group(2)
            target = (ROOT / rel_path).resolve()
            self.assertTrue(target.is_relative_to(ROOT.resolve()))
            self.assertFalse((ROOT / rel_path).is_symlink(), f"Symlink in SHA256SUMS: {rel_path}")
            self.assertTrue(target.is_file(), f"SHA256SUMS target missing: {rel_path}")
            actual_digest = hashlib.sha256(target.read_bytes()).hexdigest()
            self.assertEqual(actual_digest, expected_digest, f"SHA-256 mismatch for {rel_path}")
            seen_paths.append(rel_path)

        self.assertEqual(seen_paths, expected_files, "SHA256SUMS must cover all published dataset, feed, badge, and OG files in sorted order")

    def test_readme_llms_and_badge_match_summary_counts(self):
        summary = _load_json(DATA_V1 / "summary.json")
        totals = summary["totals"]
        printings_str = f"{totals['printings']:,}"
        designs_str = f"{totals['designs']:,}"
        releases_str = f"{totals['releases']}"

        for doc_name in ("README.md", "llms.txt"):
            doc_path = ROOT / doc_name
            self.assertTrue(doc_path.is_file(), f"{doc_name} must exist at repository root")
            text = doc_path.read_text(encoding="utf-8")
            with self.subTest(doc=doc_name):
                self.assertIn(summary["catalogVersion"], text)
                self.assertIn(printings_str, text)
                self.assertIn(designs_str, text)
                self.assertIn(releases_str, text)

        badge_svg = (BADGES_DIR / "spurs-checklist-count.svg").read_text(encoding="utf-8")
        self.assertIn(f"{printings_str} printings · {totals['releases']:,} sets", badge_svg)

    def test_citation_cff_metadata(self):
        citation_path = ROOT / "CITATION.cff"
        self.assertTrue(citation_path.is_file(), "CITATION.cff must exist at repository root")
        text = citation_path.read_text(encoding="utf-8")
        summary = _load_json(DATA_V1 / "summary.json")
        expected_version = summary["catalogVersion"].split("-", 1)[0]

        for required_line in (
            "cff-version: 1.2.0",
            "type: dataset",
            'title: "San Antonio Spurs Basketball Card Open Dataset"',
            f'version: "{expected_version}"',
            "license: CC-BY-4.0",
            'repository-code: "https://github.com/meltoniallc/spurs-open-data"',
            'url: "https://www.meltonia.com/pages/checklist"',
            'name: "Meltonia LLC"',
        ):
            self.assertIn(required_line, text)

    def test_example_client_local_dir(self):
        script = EXAMPLES_DIR / "fetch_spurs_open_data.py"
        self.assertTrue(script.is_file(), "examples/fetch_spurs_open_data.py must exist")

        summary = _load_json(DATA_V1 / "summary.json")
        ghost = _load_json(DATA_V1 / "ghost-index.json")

        text_run = subprocess.run(
            [sys.executable, "-B", str(script), "--local-dir", str(ROOT)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(text_run.returncode, 0, msg=text_run.stderr)
        self.assertIn(summary["catalogVersion"], text_run.stdout)
        self.assertIn(f"{summary['totals']['printings']:,} printings", text_run.stdout)
        self.assertIn(f"{summary['totals']['designs']:,} designs", text_run.stdout)
        self.assertIn(f"{summary['totals']['releases']} releases", text_run.stdout)
        self.assertIn("GI-WEM-001", text_run.stdout)

        json_run = subprocess.run(
            [sys.executable, "-B", str(script), "--local-dir", str(ROOT), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(json_run.returncode, 0, msg=json_run.stderr)
        payload = json.loads(json_run.stdout)
        self.assertEqual(payload["catalogVersion"], summary["catalogVersion"])
        self.assertEqual(payload["totals"]["printings"], summary["totals"]["printings"])
        self.assertEqual(payload["totals"]["designs"], summary["totals"]["designs"])
        self.assertEqual(payload["totals"]["releases"], summary["totals"]["releases"])
        self.assertEqual(payload["ghostIndex"]["published"], ghost["counts"]["published"])
        self.assertEqual(len(payload["ghostIndex"]["cases"]), len(ghost["cases"]))

    def test_example_client_security_guards(self):
        client = _load_example_client_module()

        # SSRF / unsafe URL rejection
        for bad_url in (
            "http://raw.githubusercontent.com/meltoniallc/spurs-open-data/main/data/v1",
            "file:///etc/passwd",
            "https://127.0.0.1/data/v1",
            "https://localhost/data/v1",
            "https://169.254.169.254/latest/meta-data",
            "https://[::1]/data/v1",
            "https://10.0.0.1/data/v1",
            "https://user:pass@raw.githubusercontent.com/data/v1",
            "https://raw.githubusercontent.com/data/v1?x=1",
            "https://raw.githubusercontent.com/data/v1#frag",
            "https://2130706433/data/v1",
            "https://internal-host/data/v1",
        ):
            with self.subTest(bad_url=bad_url):
                with self.assertRaises(ValueError):
                    client._validate_remote_url(bad_url)

        # Invalid timeouts rejected
        for bad_timeout in (0.0, -5.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                client._fetch_remote_json(client.DEFAULT_BASE_URL, "summary.json", bad_timeout)

        # DNS resolution to private IP rejected
        fake_loopback = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
        with mock.patch.object(client.socket, "getaddrinfo", return_value=fake_loopback):
            with self.assertRaises(ValueError):
                client._fetch_remote_json("https://example.com/data/v1", "summary.json", 5.0)

        # Oversized remote response rejected
        fake_public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

        class _FakeResp(io.BytesIO):
            headers = {}

            def geturl(self):
                return "https://example.com/data/v1/summary.json"

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class _FakeOpener:
            def open(self, req, timeout=None):
                return _FakeResp(b"{" + b" " * (client.MAX_JSON_BYTES + 16) + b"}")

        with (
            mock.patch.object(client.socket, "getaddrinfo", return_value=fake_public),
            mock.patch.object(client.urllib.request, "build_opener", return_value=_FakeOpener()),
        ):
            with self.assertRaises(ValueError):
                client._fetch_remote_json("https://example.com/data/v1", "summary.json", 5.0)

        # Redirect to HTTP or loopback rejected by _SafeRedirectHandler
        handler = client._SafeRedirectHandler()
        req = client.urllib.request.Request("https://example.com/data/v1/summary.json")
        for bad_redir in ("http://example.com/x", "https://127.0.0.1/x", "https://169.254.169.254/x"):
            with self.assertRaises(ValueError):
                handler.redirect_request(req, None, 302, "Found", {}, bad_redir)

        # Local symlink and oversized file rejected
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            real = tmp_dir / "real.json"
            real.write_text('{"ok": true}', encoding="utf-8")
            link = tmp_dir / "summary.json"
            symlink_created = False
            if os.name == "posix":
                os.symlink(real, link)
                symlink_created = True
            else:
                try:
                    os.symlink(real, link)
                    symlink_created = True
                except OSError:
                    symlink_created = False
            if symlink_created:
                with self.assertRaises(ValueError):
                    client._load_local_json(tmp_dir, "summary.json")

            big = tmp_dir / "big.json"
            big.write_bytes(b"{" + b" " * 32 + b"}")
            with mock.patch.object(client, "MAX_JSON_BYTES", 10):
                with self.assertRaises(ValueError):
                    client._load_local_json(tmp_dir, "big.json")


if __name__ == "__main__":
    unittest.main()
