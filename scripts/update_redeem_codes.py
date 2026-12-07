#!/usr/bin/env python3
"""Refresh redeem-code expiry and remove expired entries from public data."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "redeem-codes.json"

def refresh(payload, now=None):
    now = now or datetime.now(timezone.utc)
    kept = []
    removed = []
    for item in payload.get("items", []):
        expiry = item.get("expiresAt")
        expired = item.get("status") == "exp"
        if expiry:
            try:
                deadline = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                expired = expired or deadline <= now
            except (TypeError, ValueError):
                item["status"] = "ragu"
                item["verified"] = 0
                item["statusNote"] = "Format tanggal kedaluwarsa tidak valid; status perlu pemeriksaan manual."
        if expired:
            removed.append(item.get("code", ""))
            continue
        if item.get("status") == "aktif" and not item.get("expiresAt"):
            item["status"] = "ragu"
            item["verified"] = 0
            item["statusNote"] = "Tidak ada tenggat resmi yang tersimpan; status aktif tidak dapat dipastikan."
        kept.append(item)
    payload["items"] = kept
    payload["generatedAt"] = now.astimezone(timezone.utc).isoformat()
    payload["expiredRemoved"] = len(removed)
    return payload

def main():
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    refresh(payload)
    DATA.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kode tersisa: {len(payload.get('items', []))}; kode expired dihapus: {payload.get('expiredRemoved', 0)}")

if __name__ == "__main__":
    main()
