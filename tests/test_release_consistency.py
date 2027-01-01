"""Check exact release identities and counts across the public catalog surfaces."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def release_index(rows):
    index = {}
    for row in rows:
        key = (row["playerId"], row["releaseId"])
        if key in index:
            raise ValueError(f"Duplicate player/release: {key}")
        index[key] = row
    return index

class ReleaseConsistencyTest(unittest.TestCase):
    def test_summary_per_player_matches_release_rows(self):
        summary = read_json("data/v1/summary.json")
        release_data = read_json("data/v1/releases.json")
        self.assertEqual(summary["catalogVersion"], release_data["catalogVersion"])
        self.assertEqual(summary["generatedAt"], release_data["generatedAt"])
        rows = release_index(release_data["releases"])
        players = {row["id"]: row for row in summary["players"]}
        self.assertEqual(len(players), len(summary["players"]))
        self.assertEqual({player for player, _ in rows}, set(players))
        for player, expected in players.items():
            with self.subTest(player=player):
                group = [row for (pid, _), row in rows.items() if pid == player]
                self.assertEqual(len(group), expected["releaseCount"])
                for field in ("itemCount", "designCount", "inStockCount"):
                    self.assertEqual(sum(row[field] for row in group), expected[field])

    def test_json_feed_matches_release_identity_and_fields(self):
        releases = release_index(read_json("data/v1/releases.json")["releases"])
        feed = read_json("feeds/releases.json")["items"]
        rows = release_index(item["_meltonia"] for item in feed)
        self.assertEqual(set(rows), set(releases))
        for key, release in releases.items():
            with self.subTest(release=key):
                for field in ("season", "manufacturer", "status", "itemCount", "designCount",
                              "inStockCount", "sourceUrl", "chunkUrl"):
                    self.assertEqual(rows[key][field], release[field])
        for item in feed:
            data = item["_meltonia"]
            key = (data["playerId"], data["releaseId"])
            self.assertEqual(item["id"], f"spurs-checklist:release:{key[0]}:{key[1]}")
            self.assertEqual(item["url"], releases[key]["liveUrl"])

    def test_index_rejects_duplicate_identity(self):
        row = {"playerId": "p", "releaseId": "r"}
        with self.assertRaisesRegex(ValueError, "Duplicate player/release"):
            release_index([row, row])
