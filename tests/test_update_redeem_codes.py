import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_redeem_codes as updater

class RedeemExpiryTests(unittest.TestCase):
    def test_expired_code_is_removed_from_public_feed(self):
        payload = {"items": [{"code": "OLD", "status": "aktif", "expiresAt": "2026-12-06T00:00:00Z"}, {"code": "NEW", "status": "ragu"}]}
        updater.refresh(payload, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual([item["code"] for item in payload["items"]], ["NEW"])
        self.assertEqual(payload["expiredRemoved"], 1)

    def test_future_code_is_not_promoted_or_downgraded(self):
        payload = {"items": [{"code": "FUTURE", "status": "ragu", "expiresAt": "2026-12-08T00:00:00Z"}]}
        updater.refresh(payload, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(payload["items"][0]["status"], "ragu")

    def test_active_without_expiry_remains_active(self):
        payload = {"items": [{"code": "UNKNOWN", "status": "aktif"}]}
        updater.refresh(payload, datetime(2026, 12, 7, tzinfo=timezone.utc))
        self.assertEqual(payload["items"][0]["status"], "aktif")

if __name__ == "__main__":
    unittest.main()
