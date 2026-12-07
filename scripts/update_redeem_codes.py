#!/usr/bin/env python3
"""Refresh expiry labels for curated redeem codes without inventing or validating codes."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "redeem-codes.json"

def refresh(payload, now=None):
    now = now or datetime.now(timezone.utc)
    for item in payload.get("items", []):
        expiry = item.get("expiresAt")
        if expiry:
            try:
                deadline = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                if deadline <= now:
                    item["status"] = "exp"
                    item["statusNote"] = "Melewati batas waktu yang diumumkan; bukan hasil uji penukaran."
            except (TypeError, ValueError):
                item["status"] = "ragu"
                item["statusNote"] = "Format tanggal kedaluwarsa tidak valid; status perlu pemeriksaan manual."
        elif item.get("status") == "aktif":
            # Never call a code active without a dated source and a current expiry check.
            item["status"] = "ragu"
            item["statusNote"] = "Tidak ada tenggat resmi yang tersimpan; status aktif tidak dapat dipastikan."
    payload["generatedAt"] = now.astimezone(timezone.utc).isoformat()
    return payload

def main():
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    refresh(payload)
    DATA.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    expired = sum(1 for item in payload.get("items", []) if item.get("status") == "exp")
    uncertain = sum(1 for item in payload.get("items", []) if item.get("status") == "ragu")
    print(f"Kode diproses: {len(payload.get('items', []))}; kedaluwarsa berdasarkan tenggat: {expired}; belum terverifikasi: {uncertain}")

if __name__ == "__main__":
    main()
