import http.client
import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import xml.etree.ElementTree as ET
import urllib.parse
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_game_data as updater

class FeedParserTests(unittest.TestCase):
    def test_fetch_retries_truncated_http_response(self):
        with patch.object(
            updater.urllib.request,
            "urlopen",
            side_effect=[http.client.IncompleteRead(b"partial"), io.BytesIO(b"complete")]
        ) as mocked, patch.object(updater.time, "sleep"):
            self.assertEqual(updater.fetch("https://example.com/feed"), b"complete")
            self.assertEqual(mocked.call_count, 2)

    def test_indexed_news_limits_search_to_recent_month(self):
        item = {
            "game": "FF", "title": "Official event", "summary": "Official",
            "date": datetime.now(timezone.utc).isoformat(),
            "url": "https://ff.garena.com/en/article/1750",
            "source": "Free Fire official", "publisherUrl": "https://ff.garena.com",
            "label": "PENGUMUMAN RESMI"
        }
        with patch.object(updater, "fetch", return_value=b"<rss/>") as mocked, patch.object(
            updater, "parse_google_news_feed", return_value=[item]
        ):
            result = updater.indexed_news("FF", "site:ff.garena.com", ("ff.garena.com",))
        self.assertEqual(result, [item])
        query = urllib.parse.parse_qs(urllib.parse.urlparse(mocked.call_args.args[0]).query)["q"][0]
        self.assertIn("after:", query)

    def test_accepts_official_publisher_domain(self):
        xml = b"""<rss><channel><item><title>Official patch</title><link>https://news.google.com/rss/articles/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate><source url="https://www.pubgmobile.com/">PUBG MOBILE</source></item></channel></rss>"""
        items = updater.parse_google_news_feed(xml, "PUBG", ("pubgmobile.com",))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["game"], "PUBG")

    def test_rejects_unofficial_publisher_domain(self):
        xml = b"""<rss><channel><item><title>Fake patch</title><link>https://news.google.com/rss/articles/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate><source url="https://fake-pubgmobile.com/">Fake publisher</source></item></channel></rss>"""
        self.assertEqual(updater.parse_google_news_feed(xml, "PUBG", ("pubgmobile.com",)), [])

    def test_extracts_nested_roblox_chart_rows(self):
        payload = {"sortContent": {"games": [{"universeId": 123, "playerCount": 456}, {"other": {"universe_id": 789}}]}}
        rows = updater.extract_roblox_games(payload)
        ids = {str(row.get("universeId") or row.get("universe_id")) for row in rows}
        self.assertEqual(ids, {"123", "789"})


    def test_parses_official_moonton_mlbb_news(self):
        html = b"""<html><div class="news"><span>2026/12/04</span><a href="/news/402.html">MOONTON Games brings another Nickelodeon classic to MLBB as Avatar headlines Friend Fest 2026</a></div></html>"""
        items = updater.parse_moonton_news(html)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["game"], "ML")
        self.assertEqual(items[0]["url"], "https://en.moonton.com/news/402.html")
        self.assertEqual(items[0]["date"], "2026-12-04T00:00:00+00:00")

    def test_ignores_non_mlbb_moonton_news(self):
        html = b"""<html><div><span>2026/12/04</span><a href="/news/401.html">MOONTON announces Magic Chess Go Go collaboration</a></div></html>"""
        with self.assertRaises(RuntimeError):
            updater.parse_moonton_news(html)

    def test_roblox_watchlist_has_five_named_experiences(self):
        names = {item["name"] for item in updater.ROBLOX_WATCHLIST}
        self.assertEqual(names, {"Blox Fruits", "Grow a Garden", "Blade Ball", "Brookhaven RP", "Pet Simulator 99"})
        self.assertEqual(len(updater.ROBLOX_WATCHLIST), 5)

    def test_rejects_missing_publisher(self):
        xml = b"""<rss><channel><item><title>Unknown</title><link>https://news.google.com/rss/articles/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
        self.assertEqual(updater.parse_google_news_feed(xml, "PUBG", ("pubgmobile.com",)), [])

    def test_main_succeeds_when_some_sources_work_and_keeps_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "game-updates.json"
            def indexed(game, query, domains):
                if game == "FF":
                    return []
                raise RuntimeError("source unavailable")
            with (
                patch.object(updater, "OUTPUT", output),
                patch.object(updater, "indexed_news", side_effect=indexed),
                patch.object(updater, "moonton_news", return_value=[]),
                patch.object(updater, "roblox_items", return_value=[]),
                patch.object(updater, "update_roblox_trending"),
                patch.object(updater, "update_roblox_watchlist"),
            ):
                self.assertEqual(updater.main(), 0)
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(saved["sourceErrors"])
            self.assertIn("Free Fire", saved["successfulSources"])
            self.assertTrue(any(row["status"] == "error" for row in saved["sourceStatus"]))

    def test_main_preserves_curated_official_items_when_sources_succeed(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "game-updates.json"
            curated = {
                "game": "PUBG", "title": "Official curated notice",
                "summary": "Verified official update.",
                "date": datetime.now(timezone.utc).isoformat(),
                "url": "https://www.pubgmobile.com/en-US/news.shtml",
                "source": "PUBG MOBILE — official",
                "publisherUrl": "https://www.pubgmobile.com",
                "label": "PENGUMUMAN RESMI", "curated": True
            }
            output.write_text(json.dumps({"items": [curated]}), encoding="utf-8")
            with (
                patch.object(updater, "OUTPUT", output),
                patch.object(updater, "indexed_news", return_value=[]),
                patch.object(updater, "moonton_news", return_value=[]),
                patch.object(updater, "roblox_items", return_value=[]),
                patch.object(updater, "update_roblox_trending"),
                patch.object(updater, "update_roblox_watchlist"),
            ):
                self.assertEqual(updater.main(), 0)
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(any(item.get("curated") for item in saved["items"]))

    def test_main_returns_failure_when_any_source_is_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "game-updates.json"
            with (
                patch.object(updater, "OUTPUT", output),
                patch.object(updater, "indexed_news", side_effect=RuntimeError("offline")),
                patch.object(updater, "moonton_news", side_effect=RuntimeError("offline")),
                patch.object(updater, "roblox_items", side_effect=RuntimeError("offline")),
                patch.object(updater, "update_roblox_trending"),
                patch.object(updater, "update_roblox_watchlist"),
            ):
                self.assertEqual(updater.main(), 1)
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(saved["sourceErrors"])
            self.assertTrue(all(row["status"] == "error" for row in saved["sourceStatus"]))

if __name__ == "__main__":
    unittest.main()
