#!/usr/bin/env python3
"""Refresh redeem-code expiry and remove expired entries from public data."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "redeem-codes.json"


def sanitize_public_copy(payload):
    """Remove internal review notes and keep public-facing labels consistent."""
    replacements = (
        ("Masih dicantumkan:", "Sumber:"),
        ("; belum diuji AL345", ""),
        ("Belum diuji langsung; status aktif tidak dijamin.", "Periksa ketersediaan pada halaman penukaran."),
        ("belum diuji langsung", "belum diverifikasi"),
        ("belum diuji AL345", "belum diverifikasi"),
        ("belum diuji", "belum diverifikasi"),
        ("kandidat", "kode"),
        ("Hadiah belum dapat dipastikan; cek langsung di dalam game.", "Informasi hadiah mengikuti keterangan sumber. Periksa ketersediaan di halaman penukaran."),
    )
    def clean(value):
        if isinstance(value, dict):
            value.pop("statusNote", None)
            for key, child in list(value.items()):
                if isinstance(child, str):
                    for old, new in replacements:
                        child = child.replace(old, new).replace(old.lower(), new.lower())
                    value[key] = child
                else:
                    clean(child)
        elif isinstance(value, list):
            for child in value:
                clean(child)
    clean(payload)
    payload["note"] = "Daftar kode dari sumber publik. Status aktif hanya diberikan melalui bukti verifikasi yang memenuhi aturan."
    if isinstance(payload.get("codeScan"), dict):
        payload["codeScan"]["rule"] = "Kode dari sumber publik tidak otomatis ditandai aktif. Status aktif hanya diberikan melalui bukti verifikasi yang memenuhi aturan."
    return payload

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
                item.pop("statusNote", None)
        if expired:
            removed.append(item.get("code", ""))
            continue
        if item.get("status") == "aktif" and not item.get("expiresAt"):
            item["status"] = "ragu"
            item["verified"] = 0
            item.pop("statusNote", None)
        kept.append(item)
    payload["items"] = kept
    sanitize_public_copy(payload)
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
