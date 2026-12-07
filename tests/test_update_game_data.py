import sys
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_game_data as updater

class FeedParserTests(unittest.TestCase):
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

    def test_roblox_watchlist_has_five_named_experiences(self):
        names = {item["name"] for item in updater.ROBLOX_WATCHLIST}
        self.assertEqual(names, {"Blox Fruits", "Grow a Garden", "Blade Ball", "Brookhaven RP", "Pet Simulator 99"})
        self.assertEqual(len(updater.ROBLOX_WATCHLIST), 5)

    def test_rejects_missing_publisher(self):
        xml = b"""<rss><channel><item><title>Unknown</title><link>https://news.google.com/rss/articles/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
        self.assertEqual(updater.parse_google_news_feed(xml, "PUBG", ("pubgmobile.com",)), [])

if __name__ == "__main__":
    unittest.main()
