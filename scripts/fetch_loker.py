#!/usr/bin/env python3
import json, re, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import timezone

KEYWORDS = '"loker Nganjuk" OR "lowongan kerja Nganjuk" OR "rekrutmen Nganjuk" OR "lowongan Nganjuk"'
MAX_ITEMS = 15
OUTPUT_FILE = "loker_news.json"

RSS_URL = (
    "https://news.google.com/rss/search?q="
    + urllib.parse.quote(KEYWORDS)
    + "&hl=id&gl=ID&ceid=ID:id"
)

def strip_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()

def fetch_rss():
    req = urllib.request.Request(
        RSS_URL, 
        headers={"User-Agent": "Mozilla/5.0 (compatible; KRAKK-Bot/1.0)"}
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
        
        desc = strip_html(item.findtext("description") or "")
        desc = re.sub(r"\s*" + re.escape(source) + r"\s*$", "", desc).strip()
        summary = desc if desc and desc != title else "Klik untuk membaca berita selengkapnya."
        
        try:
            dt = parsedate_to_datetime(pub)
            if dt.tzinfo is None: 
                dt = dt.replace(tzinfo=timezone.utc)
            tanggal = dt.strftime("%d %b %Y")
        except Exception:
            tanggal = ""
            
        items.append({
            "title": title,
            "summary": summary,
            "link": link,
            "source": source,
            "date": tanggal
        })
        
        if len(items) >= MAX_ITEMS:
            break
            
    return items

def main():
    try:
        items = fetch_rss()
        
        filtered_items = []
        # Daftar situs/kota yang beritanya sering nyasar dan tidak relevan
        situs_luar = ["magetan", "malang", "surabaya", "kediri", "blitar", "madiun", "jakarta", "jatim", "jawa"]
        
        for item in items:
            judul = item['title'].lower()
            sumber = item['source'].lower()
            
            # 1. Judul wajib mengandung "nganjuk"
            # 2. Buang berita tahun lama (2020-2025)
            # 3. Buang kalau sumbernya dari situs luar kota yang tidak relevan
            if "nganjuk" in judul and not re.search(r"202[0-5]", judul) and not any(kota in sumber for kota in situs_luar):
                filtered_items.append(item)
                
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered_items, f, ensure_ascii=False, indent=2)
            
        print(f"✅ {len(filtered_items)} berita loker Nganjuk berhasil disimpan.")
        
    except Exception as e:
        print(f"❌ Gagal: {e}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
