import json
import re
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]

def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def valid_https(value):
    parsed = urlparse(value or "")
    return parsed.scheme == "https" and bool(parsed.netloc)

class PublicDataQualityTests(unittest.TestCase):
    def test_redeem_records_have_valid_unique_identity_and_evidence(self):
        payload = load_json("data/redeem-codes.json")
        self.assertIsInstance(payload.get("items"), list)
        seen = set()
        allowed = {"aktif", "ragu", "exp"}
        for item in payload["items"]:
            self.assertIn(item.get("status"), allowed)
            self.assertTrue(item.get("game"))
            code = item.get("code", "").strip()
            self.assertTrue(code)
            identity = (item["game"], code.upper())
            self.assertNotIn(identity, seen, f"duplicate redeem code: {identity}")
            seen.add(identity)
            self.assertTrue(valid_https(item.get("sourceUrl")), f"invalid source URL: {identity}")
            if item["status"] == "aktif":
                self.assertIs(item.get("verified"), True, f"unverified active code: {identity}")


    def test_redeem_public_copy_avoids_internal_review_wording(self):
        payload = (ROOT / "data/redeem-codes.json").read_text(encoding="utf-8").lower()
        forbidden = (
            "kandidat pantauan",
            "belum diuji",
            "belum di uji",
            "belum diuji al345",
            "status aktif tidak dijamin",
            "masih dicantumkan:",
            "belum diuji al345",
            "gunakan sumber resmi untuk konfirmasi akhir kode dan event",
        )
        for phrase in forbidden:
            self.assertNotIn(phrase, payload, f"internal wording leaked into public redeem data: {phrase}")

    def test_game_news_records_have_valid_dates_and_secure_links(self):
        payload = load_json("data/game-updates.json")
        datetime.fromisoformat(payload["generatedAt"].replace("Z", "+00:00"))
        self.assertIsInstance(payload.get("items"), list)
        for item in payload["items"]:
            self.assertTrue(item.get("game"))
            self.assertTrue(item.get("title"))
            self.assertTrue(valid_https(item.get("url")))
            self.assertTrue(valid_https(item.get("publisherUrl")))
            datetime.fromisoformat(item["date"].replace("Z", "+00:00"))
        for source in payload.get("sourceStatus", []):
            self.assertIn(source.get("status"), {"ok", "error"})
            self.assertGreaterEqual(source.get("count", 0), 0)

    def test_roblox_datasets_have_valid_stats_and_links(self):
        for path in ("data/roblox-trending.json", "data/roblox-watchlist.json"):
            payload = load_json(path)
            self.assertIsInstance(payload.get("items"), list)
            self.assertTrue(payload["items"], f"{path} must not be empty")
            for item in payload["items"]:
                self.assertTrue(item.get("name"))
                self.assertTrue(str(item.get("universeId", "")).isdigit())
                self.assertGreaterEqual(int(item.get("playing", 0)), 0)
                self.assertGreaterEqual(int(item.get("visits", 0)), 0)
                self.assertTrue(valid_https(item.get("url")))
                self.assertIn("roblox.com", urlparse(item["url"]).netloc)

    def test_genshin_spotlight_has_ordered_dates_and_secure_sources(self):
        payload = load_json("data/game-spotlight.json")
        genshin = payload["genshin"]
        self.assertTrue(genshin.get("version"))
        self.assertTrue(valid_https(genshin.get("versionUrl")))
        for event in genshin.get("events", []):
            start = datetime.fromisoformat(event["start"])
            end = datetime.fromisoformat(event["end"])
            self.assertLessEqual(start, end)
            self.assertTrue(valid_https(event.get("url")))

    def test_sitemap_urls_resolve_to_repository_pages(self):
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        urls = re.findall(r"<loc>(.*?)</loc>", sitemap)
        self.assertTrue(urls)
        for url in urls:
            path = urlparse(url).path.rstrip("/")
            if path.endswith("/web"):
                path = ""
            relative = path.split("/web", 1)[-1].lstrip("/")
            target = ROOT / relative if relative else ROOT / "index.html"
            self.assertTrue(target.is_file(), f"sitemap target missing: {url}")
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://krakk-official.github.io/web/sitemap.xml", robots)

if __name__ == "__main__":
    unittest.main()
