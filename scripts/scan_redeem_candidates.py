#!/usr/bin/env python3
"""Discover community-reported redeem-code candidates; never marks them active."""
import json
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus, urlparse
from datetime import datetime, timezone, timedelta
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "redeem-codes.json"
HEADERS = {"User-Agent": "Mozilla/5.0 AL345-CodeWatch/1.0"}
STOPWORDS = {
    "active", "confirmed", "working", "codes", "reward", "copy", "free",
    "expired", "verified", "updated", "checked", "today", "redeem",
    "mobile", "legends", "pubg", "roblox", "blox", "fruits", "grow",
    "garden", "blade", "ball", "code", "codes", "game", "games",
    "experience", "diamonds", "diamond", "spin", "spins", "current",
    "added", "listed", "reported", "source", "page", "status", "latest",
    "new", "rewards", "works", "work", "valid", "used", "use", "check",
    "miracle", "summon", "scrolls", "minutes", "minutes", "hours", "days",
    "beli", "stat", "reset", "boost", "cosmetic", "uncommon", "pack",
    "choose", "scroll", "press", "enter", "tap", "claim", "click", "open",
    "start", "select", "settings", "button", "menu", "step", "player",
    "brazil", "turkiye", "turkey", "global", "regional", "region", "server",
    "anime", "fisch", "simulator", "pets", "pet"
}

SOURCES = [
    {"game": "FF", "name": "Google News FF", "type": "google_news", "query": "Free Fire redeem codes today when:7d", "allowedDomains": ["rival.co.id", "surabayainside.com", "viv.co.id", "journalarta.com", "duniagames.co.id", "medcom.id", "tribunnews.com", "androidponsel.com", "infotoday.id", "gadgetbridge.com", "gadgetsnow.indiatimes.com", "gizbot.com", "sundayguardianlive.com", "as.com", "meristation.com"], "pattern": r"\b[A-Z0-9]{12}\b", "maxArticles": 8},
    {"game": "FF", "name": "rival.co.id", "url": "https://www.rival.co.id/22321/kode-redeem-ff-free-fire-hari-ini-7-desember-2026-garena-belum-rilis-kode-baru-ini-daftar-desember-yang-masih-bisa-dicoba", "pattern": r"\b[A-Z0-9]{12}\b", "requireFreshness": True},
    {"game": "FF", "name": "surabayainside.com", "url": "https://www.surabayainside.com/47655/kode-redeem-ff-free-fire-hari-ini-7-desember-2026-belum-ada-kode-baru-dari-garena-ini-daftar-yang-masih-bisa-dicoba", "pattern": r"\b[A-Z0-9]{12}\b", "requireFreshness": True},
    {"game": "ML", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/mobile-legends-bang-bang/redeem-codes/", "pattern": r"(?i)\b[a-z0-9]{8,16}\b"},
    {"game": "ML", "name": "Dexerto", "url": "https://www.dexerto.com/gaming/mobile-legends-bang-bang-codes-ml-diamonds-magic-dust-1740586/", "pattern": r"(?i)\b[a-z0-9]{8,16}\b"},
    {"game": "ML", "name": "BuffBuff", "url": "https://buffbuff.com/id/blog/mobile-legends-bang-bang-redeem-codes", "pattern": r"(?i)\b[a-z0-9]{8,16}\b"},
    {"game": "PUBG", "name": "PUBGMLiteGuide", "url": "https://pubgmliteguide.com/pubg-mobile-redeem-code-today/", "pattern": r"\b[A-Z0-9]{10,16}\b"},
    {"game": "PUBG", "name": "Mobile Gamesror", "url": "https://mobile.gamesror.com/codes/pubg-mobile", "pattern": r"\b[A-Z0-9]{10,16}\b"},
    {"game": "PUBG", "name": "BuffBuff", "url": "https://buffbuff.com/id/blog/pubg-mobile-redeem-code", "pattern": r"\b[A-Z0-9]{10,16}\b"},
    {"game": "ROBLOX", "experience": "Blox Fruits", "name": "RBXScoop", "url": "https://rbxscoop.com/blox-fruits/codes/", "pattern": r"(?i)\b[a-z0-9_]{5,24}\b"},
    {"game": "ROBLOX", "experience": "Blox Fruits", "name": "GuildMeta", "url": "https://guildmeta.com/roblox/blox-fruits-codes", "pattern": r"(?i)\b[a-z0-9_]{5,24}\b"},
    {"game": "ROBLOX", "experience": "Grow a Garden", "name": "RBXScoop", "url": "https://rbxscoop.com/grow-a-garden/codes/", "pattern": r"(?i)\b[a-z0-9_]{6,20}\b"},
    {"game": "ROBLOX", "experience": "Grow a Garden", "name": "GuildMeta", "url": "https://guildmeta.com/roblox/grow-a-garden-codes", "pattern": r"(?i)\b[a-z0-9_]{6,20}\b"},
    {"game": "ROBLOX", "experience": "Blade Ball", "name": "RBXScoop", "url": "https://rbxscoop.com/blade-ball/codes/", "pattern": r"\b[A-Z0-9_]{5,24}\b"},
    {"game": "ROBLOX", "experience": "Blade Ball", "name": "Codblox", "url": "https://codblox.com/en/codes/blade-ball", "pattern": r"\b[A-Z0-9_]{5,24}\b"},
]

def clean_text(value):
    value = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", value or "", flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", unescape(value)).strip()

def fetch_page(url):
    request = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError("fetch retry exhausted")

def code_blocks(html):
    """Read code-like elements, table cells, and list rows with their positions."""
    blocks = []
    tag_pattern = re.compile(
        r"<(?P<tag>code|td|li)\b[^>]*>(?P<body>.*?)</(?P=tag)>",
        re.I | re.S
    )
    for match in tag_pattern.finditer(html):
        text = clean_text(match.group("body"))
        if text:
            blocks.append((match.start(), text, match.group("tag").lower()))
    span_pattern = re.compile(
        r"""<span\b[^>]*class=["'][^"']*(?:code|redeem|token)[^"']*["'][^>]*>(.*?)</span>""",
        re.I | re.S
    )
    for match in span_pattern.finditer(html):
        text = clean_text(match.group(1))
        if text:
            blocks.append((match.start(), text, "span"))
    return sorted(blocks, key=lambda item: item[0])

def heading_positions(html, markers):
    positions = []
    for match in re.finditer(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", html, flags=re.I | re.S):
        heading = clean_text(match.group(1)).lower()
        if any(marker in heading for marker in markers):
            positions.append(match.start())
    return positions


def extract_section_codes(html, pattern):
    """Return candidates split by actual section headings, not navigation text."""
    active_positions = heading_positions(html, ("working codes", "active codes", "redeem codes", "kode redeem"))
    expired_positions = heading_positions(html, ("expired codes", "expired code", "kode kedaluwarsa"))
    active_start = min(active_positions) if active_positions else 0
    expired_start = min(expired_positions) if expired_positions else len(html)
    if expired_start <= active_start:
        expired_start = len(html)
    active, expired = set(), set()
    regex = re.compile(pattern)
    for position, block, tag in code_blocks(html):
        if position < active_start:
            continue
        target = expired if position >= expired_start else active
        if tag in ("li", "td"):
            first = re.match(r"^[^A-Za-z0-9]*([A-Za-z0-9_]{5,28})", block)
            candidates = [first.group(1)] if first else []
        else:
            candidates = regex.findall(block)
        for candidate in candidates:
            code = candidate.strip()
            if code.lower() in STOPWORDS or code.isdigit():
                continue
            if len(code) < 5 or len(code) > 28:
                continue
            target.add(code)
    return active, expired

def extract_page_date(html, now=None):
    """Find the latest non-future date on a code page for freshness checks."""
    now = now or datetime.now(timezone.utc)
    text = clean_text(html)
    candidates = []
    months = {
        "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
        "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7,
        "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
        "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12,
        "december": 12, "januari": 1, "februari": 2, "maret": 3, "april": 4,
        "mei": 5, "juni": 6, "juli": 7, "agustus": 8, "september": 9,
        "oktober": 10, "november": 11, "desember": 12
    }
    for match in re.finditer(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b", text):
        try:
            candidates.append(datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)), tzinfo=timezone.utc))
        except ValueError:
            pass
    for match in re.finditer(r"\b(\d{1,2})[-/](\d{1,2})[-/](20\d{2})\b", text):
        try:
            candidates.append(datetime(int(match.group(3)), int(match.group(2)), int(match.group(1)), tzinfo=timezone.utc))
        except ValueError:
            pass
    for match in re.finditer(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?[,]?\s+(20\d{2})\b", text, re.I):
        month = months.get(match.group(1).lower())
        if month:
            try:
                candidates.append(datetime(int(match.group(3)), month, int(match.group(2)), tzinfo=timezone.utc))
            except ValueError:
                pass
    for match in re.finditer(r"\b(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})\b", text, re.I):
        month = months.get(match.group(2).lower())
        if month:
            try:
                candidates.append(datetime(int(match.group(3)), month, int(match.group(1)), tzinfo=timezone.utc))
            except ValueError:
                pass
    candidates = [date for date in candidates if date <= now + timedelta(days=1)]
    return max(candidates) if candidates else None


def scan_google_news(source, reports, errors, fetcher, now):
    query = quote_plus(source["query"])
    rss_url = "https://news.google.com/rss/search?q=" + query + "&hl=id&gl=ID&ceid=ID:id"
    rss = fetcher(rss_url)
    root = ET.fromstring(rss)
    scanned = 0
    domains_seen = set()
    seen_links = set()
    rss_items = root.findall(".//item")
    allowed_items = 0
    observed_domains = set()
    for item in rss_items:
        source_node = item.find("source")
        publisher_url = source_node.attrib.get("url", "") if source_node is not None else ""
        domain = urlparse(publisher_url).netloc.lower().removeprefix("www.")
        if domain:
            observed_domains.add(domain)
        if not domain or not any(domain == allowed or domain.endswith("." + allowed) for allowed in source["allowedDomains"]):
            continue
        allowed_items += 1
        link = (item.findtext("link") or "").strip()
        if not link or link in seen_links:
            continue
        seen_links.add(link)
        published = None
        pub_date = item.findtext("pubDate")
        if pub_date:
            try:
                published = parsedate_to_datetime(pub_date).astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                published = None
        if published and (now - published).total_seconds() > 14 * 86400:
            continue
        try:
            article_html = fetcher(link)
        except Exception as exc:
            errors.append("Google News " + domain + ": " + str(exc))
            continue
        page_date = extract_page_date(article_html, now) or published
        if not page_date or (now - page_date).total_seconds() > 14 * 86400:
            continue
        active, expired = extract_section_codes(article_html, source["pattern"])
        description = clean_text(item.findtext("description") or "")
        article_text = clean_text(article_html)
        token_pattern = re.compile(source["pattern"])
        description_codes = {
            code for code in token_pattern.findall(description)
            if code.lower() not in STOPWORDS and not code.isdigit()
        }
        article_codes = {
            code for code in token_pattern.findall(article_text)
            if code.lower() not in STOPWORDS and not code.isdigit()
        }
        active.update(description_codes)
        active.update(article_codes)
        key = (source["game"], source.get("experience", ""))
        bucket = reports.setdefault(key, {})
        for code in active:
            entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": []})
            entry["active"].add(domain)
            entry["sourceUrls"].append(link)
        for code in expired:
            entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": []})
            entry["expired"].add(domain)
            entry["sourceUrls"].append(link)
        if active or expired:
            scanned += 1
            domains_seen.add(domain)
    return {
        "game": source["game"], "experience": source.get("experience", ""),
        "source": "Google News RSS", "status": "ok" if scanned else "empty",
        "rssItems": len(rss_items), "allowedPublisherItems": allowed_items,
        "articlesScanned": scanned, "publishers": sorted(domains_seen),
        "observedDomains": sorted(observed_domains)[:10]
    }


def scan(sources=None, fetcher=fetch_page, now=None):
    sources = sources or SOURCES
    now = now or datetime.now(timezone.utc)
    reports = {}
    status = []
    errors = []
    for source in sources:
        key = (source["game"], source.get("experience", ""))
        try:
            if source.get("type") == "google_news":
                status.append(scan_google_news(source, reports, errors, fetcher, now))
                continue
            html = fetcher(source["url"])
            page_date = extract_page_date(html, now)
            if source.get("requireFreshness"):
                if not page_date:
                    status.append({"game": source["game"], "experience": source.get("experience", ""), "source": source["name"], "status": "stale_or_unknown", "message": "tanggal pembaruan halaman tidak ditemukan"})
                    continue
                age_days = (now - page_date).total_seconds() / 86400
                if age_days > 14:
                    status.append({"game": source["game"], "experience": source.get("experience", ""), "source": source["name"], "status": "stale", "lastUpdated": page_date.date().isoformat()})
                    continue
            active, expired = extract_section_codes(html, source["pattern"])
            bucket = reports.setdefault(key, {})
            for code in active:
                entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": []})
                entry["active"].add(source["name"])
                entry["sourceUrls"].append(source["url"])
            for code in expired:
                entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": []})
                entry["expired"].add(source["name"])
                entry["sourceUrls"].append(source["url"])
            status.append({"game": source["game"], "experience": source.get("experience", ""), "source": source["name"], "status": "ok", "lastUpdated": page_date.date().isoformat() if page_date else "tidak diketahui", "activeCandidates": len(active), "expiredCandidates": len(expired)})
        except Exception as exc:
            message = source["name"] + ": " + type(exc).__name__ + ": " + str(exc)
            errors.append(message)
            status.append({"game": source["game"], "experience": source.get("experience", ""), "source": source["name"], "status": "error", "message": str(exc)})
    return reports, status, errors

def apply_reports(payload, reports, now=None):
    now = now or datetime.now(timezone.utc)
    checked = now.strftime("%-d %b %Y UTC")
    items = payload.setdefault("items", [])
    index = {(item.get("game"), item.get("experience", ""), item.get("code", "").lower()): item for item in items}
    added = 0
    updated = 0
    for (game, experience), codes in reports.items():
        for code, evidence in codes.items():
            active_sources = sorted(evidence["active"])
            expired_sources = sorted(evidence["expired"])
            source_urls = list(dict.fromkeys(evidence["sourceUrls"]))
            existing = index.get((game, experience, code.lower()))
            if len(expired_sources) >= 2 and len(expired_sources) > len(active_sources):
                if existing:
                    existing["status"] = "exp"
                    existing["verified"] = 0
                    existing["statusNote"] = "Dua sumber kode memasukkan kode ini ke daftar kedaluwarsa; bukan hasil uji akun AL345."
                    existing["checkedAt"] = checked
                    updated += 1
                continue
            if len(active_sources) < 2:
                continue
            source_label = " + ".join(active_sources) + "; laporan pihak ketiga, belum diuji AL345"
            if existing:
                existing["source"] = source_label
                existing["sourceUrl"] = source_urls[0]
                existing["sourceCount"] = len(active_sources)
                existing["lastReportedAt"] = now.isoformat()
                existing["checkedAt"] = checked
                if existing.get("status") != "exp":
                    existing["status"] = "ragu"
                    existing["verified"] = 0
                    existing["statusNote"] = "Muncul di minimal dua daftar komunitas. Belum diuji langsung; status aktif tidak dijamin."
                updated += 1
            else:
                item = {
                    "game": game, "code": code,
                    "reward": "Hadiah belum dapat dipastikan; cek langsung di dalam game.",
                    "status": "ragu", "verified": 0,
                    "checkedAt": checked, "lastReportedAt": now.isoformat(),
                    "source": source_label, "sourceUrl": source_urls[0],
                    "sourceCount": len(active_sources),
                    "statusNote": "Ditemukan di minimal dua daftar komunitas, tetapi AL345 belum menguji penukaran. Tidak dijamin aktif."
                }
                if experience:
                    item["experience"] = experience
                items.append(item)
                index[(game, experience, code.lower())] = item
                added += 1
    payload["codeScan"] = {
        "checkedAt": now.isoformat(),
        "sources": status if (status := payload.get("_scan_status")) else [],
        "errors": payload.get("_scan_errors", []),
        "newCandidates": added,
        "updatedCandidates": updated,
        "rule": "Kode baru hanya ditambahkan bila muncul di minimal dua sumber; semua kandidat tetap BELUM TERVERIFIKASI."
    }
    payload.pop("_scan_status", None)
    payload.pop("_scan_errors", None)
    return added, updated

def main():
    try:
        payload = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception:
        payload = {"items": []}
    reports, status, errors = scan()
    payload["_scan_status"] = status
    payload["_scan_errors"] = errors
    added, updated = apply_reports(payload, reports)
    payload["generatedAt"] = datetime.now(timezone.utc).isoformat()
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Pemindaian kode selesai. Kandidat baru:", added, "| diperbarui:", updated)
    print("Sumber berhasil:", sum(1 for item in status if item["status"] == "ok"), "/", len(status))
    for error in errors:
        print("PERINGATAN:", error)

if __name__ == "__main__":
    main()
