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
        
        # Ini filter super ketat di akhir
        filtered_items = []
        for item in items:
            judul = item['title'].lower()
            # Wajib ada kata nganjuk, dan buang tahun 2023/2024/2025
            if "nganjuk" in judul and not re.search(r"202[0-5]", judul):
                filtered_items.append(item)
                
        # Kalau kosong, kita isi array kosong
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered_items, f, ensure_ascii=False, indent=2)
            
        print(f"✅ {len(filtered_items)} berita valid disimpan.")
        
    except Exception as e:
        print(f"❌ Gagal: {e}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
