"""Integrity and schema validation tests for spurs-open-data (stdlib unittest)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_V1 = ROOT / "data" / "v1"
FEEDS_DIR = ROOT / "feeds"
BADGES_DIR = ROOT / "badges"
OG_DIR = ROOT / "og"
EXAMPLES_DIR = ROOT / "examples"


def _load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path} must parse to a JSON object"
    return data


class DatasetIntegrityTest(unittest.TestCase):
    def test_all_json_files_parse_cleanly(self):
        json_files = sorted(DATA_V1.glob("*.json")) + sorted(FEEDS_DIR.glob("*.json"))
        self.assertGreaterEqual(len(json_files), 6)
        for path in json_files:
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                data = _load_json(path)
                self.assertTrue(data, f"{path} should not be empty")

    def test_openapi_spec_is_valid_3_1(self):
        spec = _load_json(DATA_V1 / "openapi.json")
        self.assertTrue(str(spec.get("openapi", "")).startswith("3.1."))
        self.assertEqual(spec["info"]["license"]["identifier"], "CC-BY-4.0")
        self.assertIn("/data/v1/summary.json", spec["paths"])
        self.assertIn("/data/v1/releases.json", spec["paths"])
        self.assertIn("/data/v1/ghost-index.json", spec["paths"])
        self.assertIn("/data/v1/glossary.json", spec["paths"])
        self.assertIn("/data/v1/openapi.json", spec["paths"])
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
        self.assertGreaterEqual(len(badge_svgs), 2)
        self.assertGreaterEqual(len(og_svgs), 1)
        for path in badge_svgs + og_svgs:
            with self.subTest(svg=path.relative_to(ROOT).as_posix()):
                root = ET.fromstring(path.read_text(encoding="utf-8"))
                self.assertTrue(
                    root.tag == "svg" or root.tag.endswith("}svg"),
                    f"Expected <svg> root in {path}, got {root.tag}",
                )
                self.assertTrue(root.attrib.get("viewBox") or root.attrib.get("width"))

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
        self.assertIn("7,090 printings", text_run.stdout)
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
        self.assertEqual(payload["ghostIndex"]["published"], ghost["counts"]["published"])
        self.assertEqual(len(payload["ghostIndex"]["cases"]), len(ghost["cases"]))


if __name__ == "__main__":
    unittest.main()
