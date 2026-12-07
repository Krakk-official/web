
#!/usr/bin/env python3
"""AL345 automatic game news updater."""

import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "game-updates.json"

GENSHIN_FEEDS = [
    "https://genshin-feed.com/feed/rss-id-all-articles.xml",
    "https://genshin-feed.com/feed/rss-en-all-articles.xml",
]

ROBLOX_UPDATES = "https://devforum.roblox.com/c/updates/45.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 AL345-AutoUpdate/2.0"
}


def fetch(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def clean_html(value, limit=260):
    value = re.sub(
        r"<script\b.*?</script>|<style\b.*?</style>",
        " ", value or "", flags=re.I | re.S
    )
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
            dt = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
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


def feed_link(element):
    for child in element:
        if local_name(child.tag) == "link":
            href = child.attrib.get("href", "")
            if href.startswith("https://"):
                return href

            text = "".join(child.itertext()).strip()
            if text.startswith("https://"):
                return text

    return ""


def parse_genshin_feed(xml_data):
    root = ET.fromstring(xml_data)
    entries = [
        element for element in root.iter()
        if local_name(element.tag) in ("item", "entry")
    ]

    results = []

    for entry in entries[:10]:
        title = clean_html(child_text(entry, {"title"}), 150)

        link = feed_link(entry)
        if not link:
            link = child_text(entry, {"link"})

        description = child_text(
            entry, {"description", "summary", "content"}
        )

        date = child_text(
            entry, {"pubdate", "published", "updated"}
        )

        if title and link.startswith("https://"):
            results.append({
                "game": "GENSHIN",
                "title": title,
                "summary": clean_html(description)
                or "Pengumuman terbaru Genshin Impact. "
                   "Buka sumber untuk membaca rincian.",
                "date": iso_date(date),
                "url": link,
                "source": "Genshin Impact News Feed",
                "label": "BERITA GENSHIN TERBARU"
            })

    return results


def genshin_items():
    errors = []

    for feed_url in GENSHIN_FEEDS:
        try:
            data = fetch(feed_url)
            results = parse_genshin_feed(data)

            if results:
                print(
                    "Genshin berhasil: "
                    + feed_url
                )
                return results

            errors.append(feed_url + ": feed kosong")

        except Exception as exc:
            errors.append(
                feed_url + ": "
                + type(exc).__name__ + ": " + str(exc)
            )

    raise RuntimeError(" | ".join(errors))


def roblox_items():
    payload = json.loads(
        fetch(ROBLOX_UPDATES).decode("utf-8")
    )

    topics = payload.get(
        "topic_list", {}
    ).get("topics", [])

    results = []

    for topic in topics[:10]:
        title = clean_html(topic.get("title", ""), 150)
        slug = topic.get("slug", "")
        topic_id = topic.get("id")

        if not title or not topic_id:
            continue

        url = (
            "https://devforum.roblox.com/t/"
            + str(slug) + "/" + str(topic_id)
        )

        results.append({
            "game": "ROBLOX",
            "title": title,
            "summary": clean_html(topic.get("excerpt", ""))
            or "Pengumuman terbaru dari Roblox Developer Forum.",
            "date": iso_date(
                topic.get("last_posted_at")
                or topic.get("created_at", "")
            ),
            "url": url,
            "source": "Roblox Developer Forum — Updates",
            "label": "UPDATE ROBLOX TERBARU"
        })

    if not results:
        raise RuntimeError("Roblox tidak mengembalikan item")

    return results


def main():
    old = {"items": []}

    if OUTPUT.exists():
        try:
            old = json.loads(
                OUTPUT.read_text(encoding="utf-8")
            )
        except Exception:
            pass

    items = []
    errors = []

    sources = [
        ("Genshin", genshin_items, "GENSHIN"),
        ("Roblox", roblox_items, "ROBLOX")
    ]

    for name, function, game_key in sources:
        try:
            fresh = function()
            items.extend(fresh)
            print(name + ": " + str(len(fresh)) + " item")

        except Exception as exc:
            message = (
                name + ": "
                + type(exc).__name__ + ": " + str(exc)
            )
            errors.append(message)
            print(message)

            # Keep previously collected data if a source fails.
            items.extend([
                item for item in old.get("items", [])
                if item.get("game") == game_key
            ])

    seen = set()
    unique = []

    cutoff = datetime.now(timezone.utc) - timedelta(days=180)

    for item in items:
        # Never publish stale or undated entries as current game updates.
        try:
            published = datetime.fromisoformat(
                str(item.get("date", "")).replace("Z", "+00:00")
            )
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
            if published < cutoff:
                continue
        except (TypeError, ValueError):
            continue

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

    OUTPUT.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("Total data tersimpan:", len(unique[:20]))

    # A green workflow must mean every configured source succeeded.
    # Keep the successful sources' data, but fail the run if any source failed.
    if errors:
        raise SystemExit("Sumber gagal: " + " | ".join(errors))


if __name__ == "__main__":
    main()
