import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import scan_redeem_candidates as scanner

class RedeemCandidateScannerTests(unittest.TestCase):
    def test_separates_active_and_expired_codes(self):
        html = """
        <h2>Working codes</h2><ul><li><code>se237hey1</code></li><li>k0m3fvyza</li></ul>
        <h2>Expired codes</h2><ul><li><code>fa79ta3xz</code></li></ul>
        """
        active, expired = scanner.extract_section_codes(html, r"(?i)\b[a-z0-9]{8,16}\b")
        self.assertIn("se237hey1", active)
        self.assertIn("k0m3fvyza", active)
        self.assertIn("fa79ta3xz", expired)
        self.assertNotIn("fa79ta3xz", active)


    def test_ignores_navigation_expired_link_and_non_code_bold_titles(self):
        html = """
        <nav><a>Expired Codes</a></nav>
        <h2>Working Codes</h2>
        <li><code>se237hey1</code></li>
        <strong>Honkai</strong>
        <h2>Expired Codes</h2>
        <li><code>fa79ta3xz</code></li>
        """
        active, expired = scanner.extract_section_codes(html, r"(?i)\b[a-z0-9]{8,16}\b")
        self.assertIn("se237hey1", active)
        self.assertNotIn("Honkai", active)
        self.assertIn("fa79ta3xz", expired)


    def test_filters_instruction_words_and_regions(self):
        html = """
        <h2>Working codes</h2>
        <li>Choose</li><li>Brazil</li><li>SUB2CAPTAINMAUI</li>
        """
        active, _ = scanner.extract_section_codes(html, r"(?i)\b[a-z0-9_]{5,24}\b")
        self.assertEqual(active, {"SUB2CAPTAINMAUI"})


    def test_extracts_recent_page_date_and_ignores_future_event_date(self):
        html = "Updated on December 7th, 2026. Event ends December 29, 2026."
        found = scanner.extract_page_date(html, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(found.date().isoformat(), "2026-12-07")


    def test_google_news_rss_collects_only_allowed_recent_publishers(self):
        rss = """<rss><channel><item>
        <title>Free Fire redeem codes</title>
        <link>https://news.google.com/rss/articles/example</link>
        <pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate>
        <description>&lt;code&gt;ABCD1234EF56&lt;/code&gt;</description>
        <source url="https://www.rival.co.id">Rival</source>
        </item></channel></rss>"""
        source = {
            "game": "FF", "name": "Google News FF", "type": "google_news",
            "query": "Free Fire redeem codes when:7d",
            "allowedDomains": ["rival.co.id"],
            "pattern": r"\\b[A-Z0-9]{12}\\b"
        }
        def fake_fetch(url):
            if "news.google.com/rss/search" in url:
                return rss
            return "<h2>Working codes</h2>"
        reports = {}
        errors = []
        status = scanner.scan_google_news(source, reports, errors, fake_fetch, datetime(2026, 12, 7, 12, tzinfo=timezone.utc))
        self.assertEqual(status["status"], "ok")
        self.assertIn("ABCD1234EF56", reports[("FF", "")])
        self.assertEqual(errors, [])

    def test_requires_two_sources_before_adding_candidate(self):
        payload = {"items": []}
        reports = {
            ("ML", ""): {
                "se237hey1": {"active": {"Pocket Gamer"}, "expired": set(), "sourceUrls": ["https://example.com"]}
            }
        }
        added, _ = scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(added, 0)
        self.assertEqual(payload["items"], [])

    def test_new_candidate_stays_unverified_with_two_sources(self):
        payload = {"items": []}
        reports = {
            ("ML", ""): {
                "se237hey1": {"active": {"Pocket Gamer", "Dexerto"}, "expired": set(), "sourceUrls": ["https://example.com/a", "https://example.com/b"]}
            }
        }
        added, _ = scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(added, 1)
        self.assertEqual(payload["items"][0]["status"], "ragu")
        self.assertEqual(payload["items"][0]["verified"], 0)

if __name__ == "__main__":
    unittest.main()
