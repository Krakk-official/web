#!/usr/bin/env python3
"""AL345 public game-news updater. No redeem codes are inferred or generated."""
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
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
    ("Free Fire", "FF", '"Free Fire" (Winterlands OR Frey OR event) (site:freefiremobile.com OR site:ff.garena.com)',
     ("freefiremobile.com", "ff.garena.com")),
    ("MLBB", "ML", 'site:en.moonton.com/news "Mobile Legends"',
     ("moonton.com",)),
    ("PUBG Mobile", "PUBG", '"PUBG MOBILE" ("V4.8" OR update OR event) site:pubgmobile.com',
     ("pubgmobile.com",)),
    ("Genshin Impact", "GENSHIN", '"Genshin Impact" (site:hoyoverse.com OR site:hoyolab.com)',
     ("hoyoverse.com", "hoyolab.com")),
    ("Honkai Star Rail", "HSR", '"Honkai: Star Rail" ("Version 4.8" OR "Traveler from the Film Reel" OR update) (site:hoyoverse.com OR site:hoyolab.com)',
     ("hoyoverse.com", "hoyolab.com")),
]

def fetch(url):
    """Fetch with retries for rate limits, transient HTTP errors and truncated responses."""
    request = urllib.request.Request(url, headers=HEADERS)
    last_error = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            last_error = exc
            retryable = exc.code == 429 or exc.code in (500, 502, 503, 504)
            if not retryable or attempt == 4:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = min(max(int(retry_after), 2), 30)
            except (TypeError, ValueError):
                delay = min(2 ** (attempt + 1), 20)
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead) as exc:
            last_error = exc
            if attempt == 4:
                raise
            delay = min(2 ** (attempt + 1), 20)
        print("Gangguan jaringan", type(last_error).__name__, "- ulangi dalam", delay, "detik:", url)
        time.sleep(delay)
    raise RuntimeError("fetch retry exhausted") from last_error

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
        if game == "ML" and "mobile legends" not in title.lower() and "mlbb" not in title.lower():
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

def parse_moonton_news(html_data):
    """Parse the official MOONTON newsroom without relying on Google News indexing."""
    html_text = html_data.decode("utf-8", errors="replace") if isinstance(html_data, bytes) else str(html_data)
    results = []
    pattern = re.compile(
        r"""<a\b[^>]*href=["'](?P<href>(?:https://en\.moonton\.com)?/news/\d+\.html)["'][^>]*>(?P<body>.*?)</a>""",
        re.I | re.S
    )
    for match in pattern.finditer(html_text):
        body = match.group("body")
        parts = [
            clean_html(part, 500)
            for part in re.split(r"</(?:div|p|h[1-6]|span|li)>", body, flags=re.I)
        ]
        parts = [part for part in parts if part]
        date_index = next((i for i, part in enumerate(parts) if re.search(r"20\d{2}/\d{2}/\d{2}", part)), None)
        if date_index is not None:
            date_match = re.search(r"20\d{2}/\d{2}/\d{2}", parts[date_index])
            date_text = date_match.group(0)
            title_parts = [re.sub(r"^20\d{2}/\d{2}/\d{2}\s*", "", part).strip() for part in parts[date_index:]]
            title_parts = [part for part in title_parts if part]
            title = next((part for part in title_parts if "mobile legends" in part.lower() or "mlbb" in part.lower()), "")
            summary = next((part for part in title_parts if part and part != title), "")
        else:
            context = html_text[max(0, match.start() - 2600):min(len(html_text), match.end() + 1400)]
            date_matches = list(re.finditer(r"20\d{2}/\d{2}/\d{2}", context))
            if not date_matches:
                continue
            anchor_offset = match.start() - max(0, match.start() - 2600)
            nearest = min(date_matches, key=lambda item: abs(item.start() - anchor_offset))
            date_text = nearest.group(0)
            title = clean_html(body, 500)
            summary = ""
        title = clean_html(title, 180)
        if "mobile legends" not in title.lower() and "mlbb" not in title.lower():
            continue
        try:
            published = datetime.strptime(date_text, "%Y/%m/%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        href = match.group("href")
        url = href if href.startswith("https://") else "https://en.moonton.com" + href
        results.append({
            "game": "ML", "title": title,
            "summary": summary or "Pengumuman resmi MOONTON Games untuk Mobile Legends: Bang Bang.",
            "date": published.isoformat(), "url": url,
            "source": "MOONTON Games — News resmi",
            "publisherUrl": "https://en.moonton.com/news/index.html",
            "label": "PENGUMUMAN RESMI MOONTON"
        })
    cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    unique = {}
    for item in results:
        if datetime.fromisoformat(item["date"]) >= cutoff:
            unique[item["url"]] = item
    if not unique:
        raise RuntimeError("halaman resmi MOONTON tidak memuat artikel MLBB dalam 90 hari terakhir")
    return sorted(unique.values(), key=lambda item: item["date"], reverse=True)[:8]

def moonton_news():
    page = fetch("https://en.moonton.com/news/index.html")
    return parse_moonton_news(page)


def indexed_news(game, query, domains):
    freshness_date = (datetime.now(timezone.utc) - timedelta(days=30)).date().isoformat()
    fresh_query = query + " after:" + freshness_date
    params = urllib.parse.urlencode({"q": fresh_query, "hl": "id", "gl": "ID", "ceid": "ID:id"})
    xml_data = fetch(GOOGLE_NEWS + params)
    items = parse_google_news_feed(xml_data, game, domains)
    cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    items = [
        item for item in items
        if datetime.fromisoformat(item["date"].replace("Z", "+00:00")) >= cutoff
    ]
    if not items:
        raise RuntimeError("tidak ada artikel dari domain resmi dalam 90 hari terakhir")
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
    cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    results = [
        item for item in results
        if datetime.fromisoformat(item["date"].replace("Z", "+00:00")) >= cutoff
    ]
    if not results:
        raise RuntimeError("Roblox tidak mengembalikan item dalam 90 hari terakhir")
    return results[:10]

def extract_roblox_games(node):
    """Recursively extract chart rows; Roblox's public Discover response can nest them."""
    found = []
    if isinstance(node, dict):
        universe_id = node.get("universeId") or node.get("universe_id")
        if universe_id:
            found.append(node)
        for value in node.values():
            found.extend(extract_roblox_games(value))
    elif isinstance(node, list):
        for value in node:
            found.extend(extract_roblox_games(value))
    return found

def roblox_trending_items():
    session_id = uuid.uuid4().hex
    base = "https://apis.roblox.com/explore-api/v1/"
    params = urllib.parse.urlencode({
        "sessionId": session_id, "device": "computer", "country": "all"
    })
    sorts_payload = json.loads(fetch(base + "get-sorts?" + params).decode("utf-8"))
    sorts = sorts_payload.get("sorts", [])
    wanted = {"top-trending", "up-and-coming"}
    selected = [
        row for row in sorts
        if (row.get("sortId") or row.get("token")) in wanted
    ]
    if not selected:
        raise RuntimeError("Roblox Discover tidak mengembalikan chart Top Trending/Up-and-Coming")

    candidates = []
    for sort in selected:
        sort_id = sort.get("sortId") or sort.get("token")
        query = urllib.parse.urlencode({
            "sessionId": session_id, "sortId": sort_id,
            "device": "computer", "country": "all", "maxRows": 50
        })
        payload = json.loads(fetch(base + "get-sort-content?" + query).decode("utf-8"))
        candidates.extend(extract_roblox_games(payload))

    unique = {}
    for row in candidates:
        uid = row.get("universeId") or row.get("universe_id")
        if uid:
            unique[str(uid)] = row
    if not unique:
        raise RuntimeError("Chart Roblox tidak berisi universeId game")

    ids = list(unique.keys())[:50]
    stats_url = "https://games.roblox.com/v1/games?" + urllib.parse.urlencode({
        "universeIds": ",".join(ids)
    })
    stats_payload = json.loads(fetch(stats_url).decode("utf-8"))
    stats = stats_payload.get("data", [])
    if not stats:
        raise RuntimeError("Roblox tidak mengembalikan detail game untuk chart")
    results = []
    for game in stats:
        uid = str(game.get("id", ""))
        source_row = unique.get(uid, {})
        place_id = game.get("rootPlaceId")
        if not game.get("name") or not place_id:
            continue
        results.append({
            "name": game["name"],
            "universeId": uid,
            "playing": int(game.get("playing") or source_row.get("playerCount") or 0),
            "visits": int(game.get("visits") or 0),
            "genre": game.get("genre") or source_row.get("genreL1") or "Tidak tersedia",
            "url": "https://www.roblox.com/games/" + str(place_id),
            "source": "Roblox Discover public chart",
            "sort": source_row.get("sortId") or "Top Trending / Up-and-Coming"
        })
    results.sort(key=lambda item: item["playing"], reverse=True)
    if not results:
        raise RuntimeError("Tidak ada game Roblox yang memiliki data publik lengkap")
    return results[:15]


ROBLOX_WATCHLIST = [
    {"name": "Blox Fruits", "universeId": "994732206", "placeId": "2753915549"},
    {"name": "Grow a Garden", "universeId": "7436755782", "placeId": "126884695634066"},
    {"name": "Blade Ball", "universeId": "4777817887", "placeId": "13772394625"},
    {"name": "Brookhaven RP", "universeId": "1686885941", "placeId": "4924922222"},
    {"name": "Pet Simulator 99", "universeId": "3317771874", "placeId": "8737899170"},
]

def update_roblox_watchlist():
    path = ROOT / "data" / "roblox-watchlist.json"
    previous = {"items": []}
    if path.exists():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        ids = [item["universeId"] for item in ROBLOX_WATCHLIST]
        url = "https://games.roblox.com/v1/games?" + urllib.parse.urlencode({"universeIds": ",".join(ids)})
        payload = json.loads(fetch(url).decode("utf-8"))
        by_id = {str(item.get("id")): item for item in payload.get("data", [])}
        items = []
        for watched in ROBLOX_WATCHLIST:
            game = by_id.get(watched["universeId"])
            if not game:
                continue
            updated = iso_date(game.get("updated", ""))
            items.append({
                "name": watched["name"],
                "universeId": watched["universeId"],
                "placeId": watched["placeId"],
                "playing": int(game.get("playing") or 0),
                "visits": int(game.get("visits") or 0),
                "updatedAt": updated,
                "description": clean_html(game.get("description", ""), 320),
                "url": "https://www.roblox.com/games/" + watched["placeId"],
                "source": "Roblox public Games API"
            })
        if len(items) != len(ROBLOX_WATCHLIST):
            missing = [g["name"] for g in ROBLOX_WATCHLIST if g["universeId"] not in by_id]
            raise RuntimeError("Detail game tidak ditemukan: " + ", ".join(missing))
        result = {
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "source": "Roblox public Games API",
            "sourceError": "",
            "items": items
        }
        print("Roblox watchlist: " + str(len(items)) + " game terpantau")
    except Exception as exc:
        result = {
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "source": "Roblox public Games API",
            "sourceError": type(exc).__name__ + ": " + str(exc),
            "items": previous.get("items", [])
        }
        print("PERINGATAN Roblox watchlist: " + result["sourceError"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def update_roblox_trending():
    path = ROOT / "data" / "roblox-trending.json"
    previous = {"items": []}
    if path.exists():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        items = roblox_trending_items()
        payload = {
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "source": "Roblox Discover public chart API",
            "sourceError": "",
            "items": items
        }
        print("Roblox trending: " + str(len(items)) + " game")
    except Exception as exc:
        payload = {
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "source": "Roblox Discover public chart API",
            "sourceError": type(exc).__name__ + ": " + str(exc),
            "items": previous.get("items", [])
        }
        print("PERINGATAN Roblox trending: " + payload["sourceError"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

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
            fresh = moonton_news() if game == "ML" else indexed_news(game, query, domains)
            items.extend(fresh)
            successes.append(name)
            source_status.append({"game": game, "name": name, "status": "ok", "count": len(fresh)})
            print(name + ": " + str(len(fresh)) + " artikel terbaru")
        except Exception as exc:
            message = name + ": " + type(exc).__name__ + ": " + str(exc)
            errors.append(message)
            source_status.append({"game": game, "name": name, "status": "error", "count": 0, "message": str(exc)})
            print(message)
            cached = [item for item in old.get("items", []) if item.get("game") == game]
            if game == "ML":
                cached = [item for item in cached if not any(term in item.get("title", "").lower() for term in ("academy", "tutorial", "punishment", "cheating"))]
            items.extend(cached)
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

    # Keep hand-checked official announcements across automated refreshes.
    items.extend(
        item for item in old.get("items", [])
        if isinstance(item, dict) and item.get("curated") is True
    )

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
        normalized_title = re.sub(r"\s+", " ", item.get("title", "").lower()).strip()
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
    update_roblox_trending()
    update_roblox_watchlist()
    if errors:
        print("PERINGATAN: sebagian sumber tidak tersedia; data game lain tetap disimpan. " + " | ".join(errors))
        return 1 if not successes else 0
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
