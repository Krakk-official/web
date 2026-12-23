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



    def test_reads_only_code_list_headings_and_first_table_column(self):
        html = """
        <h2>Intro</h2><li>AppSpy</li>
        <h2>Active redemption codes</h2>
        <table><tr><td>NS4DU8AAGXBP</td><td>50 Stellar Jade</td></tr></table>
        <h2>How to redeem</h2><li>Traveler Guide</li>
        <h2>Expired codes</h2><table><tr><td>OLD123456789</td><td>Expired reward</td></tr></table>
        """
        active, expired = scanner.extract_section_codes(html, r"(?i)\b[a-z0-9]{5,20}\b")
        self.assertEqual(active, {"NS4DU8AAGXBP"})
        self.assertEqual(expired, {"OLD123456789"})

    def test_extracts_recent_page_date_and_ignores_future_event_date(self):
        html = "Updated on December 7th, 2026. Event ends December 29, 2026."
        found = scanner.extract_page_date(html, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(found.date().isoformat(), "2026-12-07")



    def test_treats_older_probably_expired_section_as_expired(self):
        html = """
        <h2>No active codes reported today</h2>
        <h2>Older codes, probably expired</h2>
        <li><code>ABCD1234EF56</code></li>
        """
        active, expired = scanner.extract_section_codes(html, r"\b[A-Z0-9]{12}\b")
        self.assertEqual(active, set())
        self.assertEqual(expired, {"ABCD1234EF56"})

    def test_scan_processes_multiple_sources_and_keeps_shared_evidence(self):
        sources = [
            {"game": "ML", "name": "Source A", "url": "https://a.example/codes", "pattern": r"\b[A-Z0-9]{8}\b"},
            {"game": "ML", "name": "Source B", "url": "https://b.example/codes", "pattern": r"\b[A-Z0-9]{8}\b"},
        ]
        html = "<h2>Working codes</h2><li>ABCD1234</li>"
        reports, status, errors = scanner.scan(
            sources=sources,
            fetcher=lambda url: html,
            now=datetime(2026, 12, 20, tzinfo=timezone.utc)
        )
        self.assertEqual(len(status), 2)
        self.assertEqual(errors, [])
        evidence = reports[("ML", "")]["ABCD1234"]
        self.assertEqual(evidence["active"], {"Source A", "Source B"})
        self.assertEqual(evidence["minSources"], 2)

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




    def test_expired_tracker_does_not_lower_active_source_threshold(self):
        payload = {"items": []}
        reports = {
            ("FF", ""): {
                "ABCD1234EF56": {
                    "active": {"rival.co.id"}, "expired": {"FFAPKDownload"},
                    "sourceUrls": ["https://example.com/a", "https://example.com/expired"],
                    "minSources": 2
                }
            }
        }
        added, _ = scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(added, 0)
        self.assertEqual(payload["items"], [])

    def test_new_game_and_roblox_experience_sources_are_configured(self):
        configured = {(s["game"], s.get("experience", "")) for s in scanner.SOURCES}
        for game in ("ZZZ", "WUWA", "R1999", "AFK", "HI3", "NIKKI"):
            self.assertIn((game, ""), configured)
        for experience in ("Dress to Impress", "Fisch", "Anime Vanguards"):
            self.assertIn(("ROBLOX", experience), configured)

    def test_known_expired_override_blocks_repromotion(self):
        self.assertIn(("HSR", "", "AEONAHA"), scanner.KNOWN_EXPIRED_CODES)
        self.assertIn(("HSR", "", "7B4VU9SSYEVT"), scanner.KNOWN_EXPIRED_CODES)

    def test_known_scraper_honeypot_and_generic_words_are_rejected(self):
        self.assertIn("ifyouarereadingthis", scanner.STOPWORDS)
        self.assertIn("omega", scanner.STOPWORDS)
        self.assertIn("farewell", scanner.STOPWORDS)

    def test_single_trusted_tracker_adds_candidate_as_unverified(self):
        payload = {"items": []}
        reports = {
            ("FF", ""): {
                "ABCD1234EF56": {
                    "active": {"FFAPKDownload"}, "expired": set(),
                    "sourceUrls": ["https://ffapkdownload.com/codes/"], "minSources": 1
                }
            }
        }
        added, _ = scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(added, 1)
        self.assertEqual(payload["items"][0]["status"], "ragu")
        self.assertEqual(payload["items"][0]["sourceCount"], 1)

    def test_conflicting_active_and_expired_sources_remain_doubtful(self):
        payload = {"items": [{"game": "FF", "code": "ABCD1234EF56", "status": "ragu", "verified": 0}]}
        reports = {
            ("FF", ""): {
                "ABCD1234EF56": {
                    "active": {"rival.co.id", "surabayainside.com"},
                    "expired": {"FFAPKDownload"},
                    "sourceUrls": ["https://example.com/a", "https://example.com/b"]
                }
            }
        }
        scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(payload["items"][0]["status"], "ragu")
        self.assertNotIn("statusNote", payload["items"][0])

    def test_two_independent_active_sources_promote_candidate(self):
        payload = {"items": []}
        reports = {
            ("ML", ""): {
                "se237hey1": {"active": {"Pocket Gamer", "Dexerto"}, "expired": set(), "sourceUrls": ["https://example.com/a", "https://example.com/b"]}
            }
        }
        added, _ = scanner.apply_reports(payload, reports, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(added, 1)
        self.assertEqual(payload["items"][0]["status"], "aktif")
        self.assertEqual(payload["items"][0]["verified"], 1)

if __name__ == "__main__":
    unittest.main()
