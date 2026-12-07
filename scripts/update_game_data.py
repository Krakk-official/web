#!/usr/bin/env python3
"""AL345 public game-news updater. No redeem codes are inferred or generated."""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "game-updates.json"
ROBLOX_UPDATES = "https://devforum.roblox.com/c/updates/45.json"
HEADERS = {"User-Agent": "Mozilla/5.0 AL345-AutoUpdate/3.0"}
GOOGLE_NEWS = "https://news.google.com/rss/search?"

# Google News is used only as an index. Results are accepted only when the
# publisher URL belongs to the game's official website domain.
SOURCES = [
    ("Free Fire", "FF", "site:freefiremobile.com OR site:ff.garena.com",
     ("freefiremobile.com", "ff.garena.com")),
    ("MLBB", "ML", "site:mobilelegends.com",
     ("mobilelegends.com",)),
    ("PUBG Mobile", "PUBG", '"PUBG MOBILE" site:pubgmobile.com',
     ("pubgmobile.com",)),
    ("Genshin Impact", "GENSHIN", '"Genshin Impact" (site:hoyoverse.com OR site:hoyolab.com)',
     ("hoyoverse.com", "hoyolab.com")),
    ("Honkai Star Rail", "HSR", '"Honkai: Star Rail" (site:hoyoverse.com OR site:hoyolab.com)',
     ("hoyoverse.com", "hoyolab.com")),
]

def fetch(url):
    request = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or exc.code in (500, 502, 503, 504)
            if not retryable or attempt == 3:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = min(max(int(retry_after), 2), 30)
            except (TypeError, ValueError):
                delay = 2 ** (attempt + 1)
            print("HTTP", exc.code, "- ulangi dalam", delay, "detik:", url)
            time.sleep(delay)
    raise RuntimeError("fetch retry exhausted")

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
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except Exception:
            return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()

def local_name(tag):
    return tag.split("}")[-1].lower()

def child_text(element, names):
    for child in element:
        if local_name(child.tag) in names:
            return "".join(child.itertext()).strip()
    return ""

def allowed_publisher(source_url, domains):
    try:
        host = (urlparse(source_url).hostname or "").lower()
        return any(host == domain or host.endswith("." + domain) for domain in domains)
    except Exception:
        return False

def parse_google_news_feed(xml_data, game, domains):
    root = ET.fromstring(xml_data)
    entries = [node for node in root.iter() if local_name(node.tag) == "item"]
    results = []
    for entry in entries:
        title = clean_html(child_text(entry, {"title"}), 150)
        link = child_text(entry, {"link"})
        pub_date = child_text(entry, {"pubdate"})
        publisher_url = ""
        publisher_name = ""
        for child in entry:
            if local_name(child.tag) == "source":
                publisher_url = child.attrib.get("url", "")
                publisher_name = "".join(child.itertext()).strip()
                break
        if not title or not link.startswith("https://") or not allowed_publisher(publisher_url, domains):
            continue
        publisher_host = (urlparse(publisher_url).hostname or "").lower()
        if publisher_host == "dl.dir.freefiremobile.com" or "situs resmi" in title.lower():
            continue
        if publisher_host.endswith("hoyolab.com"):
            expected = "genshin impact" if game == "GENSHIN" else "honkai"
            if expected not in publisher_name.lower():
                continue
        if not iso_date(pub_date):
            continue
        results.append({
            "game": game, "title": title,
            "summary": "Terindeks dari penerbit resmi " + (publisher_name or publisher_url) + ". Buka tautan untuk detail.",
            "date": iso_date(pub_date), "url": link,
            "source": "Google News index • " + (publisher_name or publisher_url),
            "publisherUrl": publisher_url,
            "label": "BERITA RESMI TERINDEKS"
        })
    return results[:8]

def indexed_news(game, query, domains):
    params = urllib.parse.urlencode({"q": query, "hl": "id", "gl": "ID", "ceid": "ID:id"})
    xml_data = fetch(GOOGLE_NEWS + params)
    items = parse_google_news_feed(xml_data, game, domains)
    cutoff = datetime.now(timezone.utc) - timedelta(days=180)
    items = [
        item for item in items
        if datetime.fromisoformat(item["date"].replace("Z", "+00:00")) >= cutoff
    ]
    if not items:
        raise RuntimeError("tidak ada artikel dari domain resmi dalam 180 hari terakhir")
    return items

def roblox_items():
    payload = json.loads(fetch(ROBLOX_UPDATES).decode("utf-8"))
    topics = payload.get("topic_list", {}).get("topics", [])
    results = []
    for topic in topics:
        title = clean_html(topic.get("title", ""), 150)
        slug, topic_id = topic.get("slug", ""), topic.get("id")
        date = iso_date(topic.get("last_posted_at") or topic.get("created_at", ""))
        if not title or not topic_id or not date:
            continue
        results.append({
            "game": "ROBLOX", "title": title,
            "summary": clean_html(topic.get("excerpt", "")) or "Pengumuman dari Roblox Developer Forum.",
            "date": date,
            "url": "https://devforum.roblox.com/t/" + str(slug) + "/" + str(topic_id),
            "source": "Roblox Developer Forum — Updates",
            "publisherUrl": "https://devforum.roblox.com",
            "label": "UPDATE ROBLOX TERBARU"
        })
    cutoff = datetime.now(timezone.utc) - timedelta(days=180)
    results = [
        item for item in results
        if datetime.fromisoformat(item["date"].replace("Z", "+00:00")) >= cutoff
    ]
    if not results:
        raise RuntimeError("Roblox tidak mengembalikan item dalam 180 hari terakhir")
    return results[:10]

def main():
    old = {"items": []}
    if OUTPUT.exists():
        try:
            old = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except Exception:
            pass
    items, errors, successes, source_status = [], [], [], []
    for name, game, query, domains in SOURCES:
        try:
            fresh = indexed_news(game, query, domains)
            items.extend(fresh)
            successes.append(name)
            source_status.append({"game": game, "name": name, "status": "ok", "count": len(fresh)})
            print(name + ": " + str(len(fresh)) + " artikel terbaru")
        except Exception as exc:
            message = name + ": " + type(exc).__name__ + ": " + str(exc)
            errors.append(message)
            source_status.append({"game": game, "name": name, "status": "error", "count": 0, "message": str(exc)})
            print(message)
            items.extend(item for item in old.get("items", []) if item.get("game") == game)
    try:
        fresh = roblox_items()
        items.extend(fresh)
        successes.append("Roblox")
        source_status.append({"game": "ROBLOX", "name": "Roblox", "status": "ok", "count": len(fresh)})
        print("Roblox: " + str(len(fresh)) + " artikel terbaru")
    except Exception as exc:
        message = "Roblox: " + type(exc).__name__ + ": " + str(exc)
        errors.append(message)
        source_status.append({"game": "ROBLOX", "name": "Roblox", "status": "error", "count": 0, "message": str(exc)})
        print(message)
        items.extend(item for item in old.get("items", []) if item.get("game") == "ROBLOX")

    cutoff = datetime.now(timezone.utc) - timedelta(days=180)
    seen, unique = set(), []
    for item in items:
        try:
            published = datetime.fromisoformat(str(item.get("date", "")).replace("Z", "+00:00"))
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
            if published < cutoff:
                continue
        except (TypeError, ValueError):
            continue
        normalized_title = re.sub(r"\\s+", " ", item.get("title", "").lower()).strip()
        key = (item.get("game"), normalized_title)
        if key not in seen:
            seen.add(key)
            unique.append(item)

    output = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "successfulSources": successes,
        "sourceStatus": source_status,
        "sourceErrors": errors,
        "items": unique[:60]
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Sumber berhasil:", ", ".join(successes) or "tidak ada")
    print("Total data tersimpan:", len(output["items"]))
    if errors:
        raise SystemExit("Sumber gagal: " + " | ".join(errors))

if __name__ == "__main__":
    main()
