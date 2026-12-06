#!/usr/bin/env python3
"""Fetch public Genshin and Roblox update feeds and write data/game-updates.json."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "game-updates.json"
GENSHIN_FEED = "https://genshin-feed.com/feed/rss-id-all-articles.xml"
ROBLOX_UPDATES = "https://devforum.roblox.com/c/updates/45.json"
HEADERS = {"User-Agent": "AL345-AutoUpdate/1.0 (+https://krakk-official.github.io/web/)"}


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read()


def clean_html(value, limit=260):
    value = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", value or "", flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    value = unescape(value)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:limit] + ("…" if len(value) > limit else "")


def iso_date(value):
    if not value:
        return ""
    try:
        dt = parsedate_to_datetime(value)
    except Exception:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def genshin_items():
    root = ET.fromstring(fetch(GENSHIN_FEED))
    channel = root.find("channel")
    if channel is None:
        return []
    result = []
    for item in channel.findall("item")[:10]:
        title = clean_html(item.findtext("title", ""), 150)
        link = (item.findtext("link", "") or "").strip()
        desc = clean_html(item.findtext("description", ""), 260)
        pub = iso_date(item.findtext("pubDate", ""))
        if title and link.startswith("https://"):
            result.append({
                "game": "GENSHIN", "title": title,
                "summary": desc or "Pengumuman terbaru Genshin Impact. Buka sumber untuk membaca rincian resmi.",
                "date": pub, "url": link,
                "source": "Feed berita dari pengumuman resmi HoYoverse",
                "label": "BERITA GENSHIN TERBARU"
            })
    return result


def roblox_items():
    payload = json.loads(fetch(ROBLOX_UPDATES).decode("utf-8"))
    topics = payload.get("topic_list", {}).get("topics", [])
    result = []
    for topic in topics[:10]:
        title = clean_html(topic.get("title", ""), 150)
        slug = topic.get("slug", "")
        topic_id = topic.get("id")
        if not title or not topic_id:
            continue
        url = f"https://devforum.roblox.com/t/{slug}/{topic_id}"
        excerpt = clean_html(topic.get("excerpt", ""), 260)
        date = topic.get("last_posted_at") or topic.get("created_at") or ""
        result.append({
            "game": "ROBLOX", "title": title,
            "summary": excerpt or "Pengumuman atau pembaruan terbaru dari forum resmi Roblox. Buka sumber untuk membaca rincian.",
            "date": iso_date(date), "url": url,
            "source": "Roblox Developer Forum — kategori Updates",
            "label": "UPDATE ROBLOX TERBARU"
        })
    return result


def main():
    old = {"items": []}
    if OUTPUT.exists():
        try:
            old = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except Exception:
            pass
    items = []
    errors = []
    for name, fn, key in (("Genshin", genshin_items, "GENSHIN"), ("Roblox", roblox_items, "ROBLOX")):
        try:
            fresh = fn()
            if fresh:
                items.extend(fresh)
            else:
                raise RuntimeError("sumber tidak mengembalikan item")
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
            items.extend([x for x in old.get("items", []) if x.get("game") == key])
    # Deduplicate by game + URL, retain order.
    seen, unique = set(), []
    for item in items:
        key = (item.get("game"), item.get("url"))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    output = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "items": unique[:20],
        "sourceErrors": errors
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(unique[:20])} update items to {OUTPUT}")
    if errors:
        print("Some sources failed; previous cached items were retained where available:")
        for error in errors:
            print(" -", error)


if __name__ == "__main__":
    main()
