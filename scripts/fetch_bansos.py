#!/usr/bin/env python3
"""
Ambil berita bansos Nganjuk dari Google News RSS,
simpan ke bansos.json.
"""

import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# ===== KONFIGURASI =====
KEYWORDS = '"bansos Nganjuk" OR "PKH Nganjuk" OR "BPNT Nganjuk" OR "bantuan pangan Nganjuk"'
MAX_ITEMS = 10
OUTPUT_FILE = "bansos.json"

RSS_URL = (
    "https://news.google.com/rss/search?q="
    + urllib.parse.quote(KEYWORDS)
    + "&hl=id&gl=ID&ceid=ID:id"
)


def strip_html(text: str) -> str:
    """Hapus tag HTML dari judul/summary."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def guess_tag(title: str) -> tuple[str, str]:
    """Tebak kategori berdasarkan judul."""
    t = title.lower()
    if any(k in t for k in ["penipuan", "tipu", "dicairkan", "hilang", "waspada", "modus"]):
        return ("waspada", "WASPADA")
    if "nganjuk" in t:
        return ("lokal", "LOKAL")
    return ("nasional", "NASIONAL")


def fetch_rss() -> list[dict]:
    req = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; KRAKK-Nganjuk-Bot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()

    root = ET.fromstring(raw)
    items = []

    for item in root.iter("item"):
        title = strip_html(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or ""
        source_el = item.find("source")
        source = strip_html(source_el.text) if source_el is not None else "Google News"

        # Ringkasan: description sering hanya berisi link, jadi kita pakai judul sbg ringkasan
        desc = strip_html(item.findtext("description") or "")
        # Buang nama sumber & link yang biasanya menempel di description
        desc = re.sub(r"\s*" + re.escape(source) + r"\s*$", "", desc).strip()
        summary = desc if desc and desc != title else "Klik untuk membaca berita selengkapnya."

        try:
            dt = parsedate_to_datetime(pub)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            tanggal = dt.strftime("%d %b %Y %H:%M")
        except Exception:
            tanggal = ""

        tag, tag_label = guess_tag(title)

        items.append(
            {
                "title": title,
                "summary": summary,
                "link": link,
                "source": source,
                "date": tanggal,
                "tag": tag,
                "tagLabel": tag_label,
            }
        )

        if len(items) >= MAX_ITEMS:
            break

    return items


def main() -> None:
    try:
        items = fetch_rss()
        if not items:
            print("⚠️ Tidak ada berita ditemukan. bansos.json tidak diubah.")
            return

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        print(f"✅ {len(items)} berita disimpan ke {OUTPUT_FILE}")

    except Exception as e:
        print(f"❌ Gagal mengambil berita: {e}")
        # Biarkan file lama tetap ada; jangan timpa dengan kosong
        raise SystemExit(1)


if __name__ == "__main__":
    main()
