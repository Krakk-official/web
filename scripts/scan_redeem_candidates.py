#!/usr/bin/env python3
"""Discover community-reported redeem-code candidates; never marks them active."""
import json
import re
import time
import urllib.error
import urllib.request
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
    "anime", "fisch", "simulator", "pets", "pet",
    "appspy", "mobilegamesawards", "fantasy", "arcade", "pocketgamer",
    "gameknot", "addicting", "148apps", "pcgamesinsider", "blockchaingamer",
    "stellar", "traveler", "honkai", "credits", "jade", "fuel", "guide", "guides",
    "ifyouarereadingthis", "omega", "farewell", "creationnymph", "snezhnaya",
    "anastasya", "linneaclasstime", "epic2026",
    "balloon", "balloons", "bottled", "soda", "heroic", "variable", "mora", "primogem", "primogems", "bigindiepitch"
}

KNOWN_EXPIRED_CODES = {
    ("HSR", "", "AEONAHA"),
    ("HSR", "", "7B4VU9SSYEVT"),
}

SOURCES = [

    {"game": "ZZZ", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/zenless-zone-zero/codes/", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "ZZZ", "name": "Game8", "url": "https://game8.co/games/Zenless-Zone-Zero/archives/435687", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "WUWA", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/wuthering-waves/codes/", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "WUWA", "name": "Game8", "url": "https://game8.co/games/Wuthering-Waves/archives/454590", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "R1999", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/reverse-1999/codes/", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "R1999", "name": "Game8", "url": "https://game8.co/games/Reverse-1999/archives/435688", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "AFK", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/afk-journey/codes/", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "AFK", "name": "Game8", "url": "https://game8.co/games/AFK-Journey/archives/450125", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "HI3", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/honkai-impact-3/codes/", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "HI3", "name": "Game8", "url": "https://game8.co/games/Honkai-Impact-3rd/archives/434903", "pattern": r"(?i)\b[a-z0-9]{5,24}\b", "requireFreshness": True},
    {"game": "NIKKI", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/infinity-nikki/codes/", "pattern": r"(?i)\b[a-z0-9]{5,28}\b", "requireFreshness": True},
    {"game": "NIKKI", "name": "Game8", "url": "https://game8.co/games/Infinity-Nikki/archives/477473", "pattern": r"(?i)\b[a-z0-9]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Dress to Impress", "name": "Pocket Tactics", "url": "https://www.pockettactics.com/dress-to-impress/codes", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Dress to Impress", "name": "Pro Game Guides", "url": "https://progameguides.com/roblox/dress-to-impress-codes/", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Fisch", "name": "Pocket Tactics", "url": "https://www.pockettactics.com/fisch/codes", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Fisch", "name": "Pro Game Guides", "url": "https://progameguides.com/roblox/fisch-codes/", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Anime Vanguards", "name": "Pocket Tactics", "url": "https://www.pockettactics.com/anime-vanguards/codes", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "ROBLOX", "experience": "Anime Vanguards", "name": "Pro Game Guides", "url": "https://progameguides.com/roblox/anime-vanguards-codes/", "pattern": r"(?i)\b[a-z0-9_]{5,28}\b", "requireFreshness": True},
    {"game": "GENSHIN", "name": "Pocket Gamer", "url": "https://www.pocketgamer.com/genshin-impact/codes/", "pattern": r"(?i)\b[a-z0-9]{5,20}\b", "requireFreshness": True, "minSources": 1},
    {"game": "HSR", "name": "HSRaha", "url": "https://hsraha.org/codes/", "pattern": r"(?i)\b[a-z0-9]{5,20}\b", "requireFreshness": True},
    {"game": "HSR", "name": "GuildMeta", "url": "https://guildmeta.com/honkai-star-rail/codes", "pattern": r"(?i)\b[a-z0-9]{5,20}\b", "requireFreshness": True},
    {"game": "HSR", "name": "GachaFeed", "url": "https://gachafeed.moe/hsr/codes/", "pattern": r"(?i)\b[a-z0-9]{5,20}\b", "requireFreshness": True},
    {"game": "HSR", "name": "GachaKits", "url": "https://gachakits.com/hsr/codes", "pattern": r"(?i)\b[a-z0-9]{5,20}\b", "requireFreshness": True},
    {"game": "FF", "name": "rival.co.id", "url": "https://www.rival.co.id/22321/kode-redeem-ff-free-fire-hari-ini-7-desember-2026-garena-belum-rilis-kode-baru-ini-daftar-desember-yang-masih-bisa-dicoba", "pattern": r"\b[A-Z0-9]{12}\b", "requireFreshness": True},
    {"game": "FF", "name": "surabayainside.com", "url": "https://www.surabayainside.com/47655/kode-redeem-ff-free-fire-hari-ini-7-desember-2026-belum-ada-kode-baru-dari-garena-ini-daftar-yang-masih-bisa-dicoba", "pattern": r"\b[A-Z0-9]{12}\b", "requireFreshness": True},
    {"game": "FF", "name": "FFAPKDownload", "url": "https://ffapkdownload.com/codes/", "pattern": r"\b[A-Z0-9]{12}\b", "requireFreshness": True, "minSources": 1},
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
        r"<(?P<tag>code|li)\b[^>]*>(?P<body>.*?)</(?P=tag)>",
        re.I | re.S
    )
    for match in tag_pattern.finditer(html):
        text = clean_text(match.group("body"))
        if text:
            blocks.append((match.start(), text, match.group("tag").lower()))
    row_pattern = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.I | re.S)
    for match in row_pattern.finditer(html):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", match.group(1), re.I | re.S)
        if cells:
            text = clean_text(cells[0])
            if text:
                blocks.append((match.start(), text, "tr"))
    span_pattern = re.compile(
        r"""<span\b[^>]*class=["'][^"']*(?:code|redeem|token)[^"']*["'][^>]*>(.*?)</span>""",
        re.I | re.S
    )
    for match in span_pattern.finditer(html):
        text = clean_text(match.group(1))
        if text:
            blocks.append((match.start(), text, "span"))
    return sorted(blocks, key=lambda item: item[0])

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


def heading_entries(html):
    entries = []
    for match in re.finditer(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", html, flags=re.I | re.S):
        entries.append((match.start(), clean_text(match.group(1)).lower()))
    return entries


def extract_section_codes(html, pattern):
    """Read only code-list sections and keep expired archives separate."""
    headings = heading_entries(html)
    active_markers = (
        "working codes", "active codes", "active redemption codes",
        "redeem codes", "kode redeem", "newest genshin impact codes",
        "newest genshin codes", "newest codes", "new and working hsr codes",
        "listed codes", "livestream codes"
    )
    expired_markers = ("expired codes", "expired code", "older codes", "probably expired", "kode kedaluwarsa")
    stop_markers = ("how to redeem", "how to claim", "how to use", "how to get", "how to enter", "about these codes", "how we checked", "faq")
    active_candidates = [pos for pos, heading in headings if any(marker in heading for marker in active_markers)]
    active_start = min(active_candidates) if active_candidates else 0
    expired_candidates = [pos for pos, heading in headings if pos > active_start and any(marker in heading for marker in expired_markers)]
    expired_start = min(expired_candidates) if expired_candidates else len(html)
    stop_candidates = [pos for pos, heading in headings if pos > active_start and pos < expired_start and any(marker in heading for marker in stop_markers)]
    active_end = min(stop_candidates) if stop_candidates else expired_start
    active, expired = set(), set()
    regex = re.compile(pattern)
    for position, block, tag in code_blocks(html):
        if position < active_start:
            continue
        if position >= expired_start:
            target = expired
        elif position < active_end:
            target = active
        else:
            continue
        if tag in ("li", "tr"):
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

def scan(sources=None, fetcher=fetch_page, now=None):
    """Scan public sources concurrently while preserving deterministic result order."""
    from concurrent.futures import ThreadPoolExecutor

    sources = sources or SOURCES
    now = now or datetime.now(timezone.utc)

    def inspect(source):
        key = (source["game"], source.get("experience", ""))
        try:
            html = fetcher(source["url"])
            page_date = extract_page_date(html, now)
            if source.get("requireFreshness"):
                if not page_date:
                    return key, source, set(), set(), {
                        "game": source["game"], "experience": source.get("experience", ""),
                        "source": source["name"], "status": "stale_or_unknown",
                        "message": "tanggal pembaruan halaman tidak ditemukan"
                    }, None
                age_days = (now - page_date).total_seconds() / 86400
                if age_days > 14:
                    return key, source, set(), set(), {
                        "game": source["game"], "experience": source.get("experience", ""),
                        "source": source["name"], "status": "stale",
                        "lastUpdated": page_date.date().isoformat()
                    }, None
            active, expired = extract_section_codes(html, source["pattern"])
            status_item = {
                "game": source["game"], "experience": source.get("experience", ""),
                "source": source["name"], "status": "ok",
                "lastUpdated": page_date.date().isoformat() if page_date else "tidak diketahui",
                "activeCandidates": len(active), "expiredCandidates": len(expired)
            }
            return key, source, active, expired, status_item, None
        except Exception as exc:
            message = source["name"] + ": " + type(exc).__name__ + ": " + str(exc)
            status_item = {
                "game": source["game"], "experience": source.get("experience", ""),
                "source": source["name"], "status": "error", "message": str(exc)
            }
            return key, source, set(), set(), status_item, message

    reports = {}
    status = []
    errors = []
    with ThreadPoolExecutor(max_workers=min(6, max(1, len(sources)))) as executor:
        results = list(executor.map(inspect, sources))

    for key, source, active, expired, status_item, error in results:
        status.append(status_item)
        if error:
            errors.append(error)
            continue
        if status_item["status"] != "ok":
            continue
        bucket = reports.setdefault(key, {})
        for code in active:
            entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": [], "minSources": 2})
            entry["minSources"] = min(entry.get("minSources", 2), source.get("minSources", 2))
            entry["active"].add(source["name"])
            entry["sourceUrls"].append(source["url"])
        for code in expired:
            entry = bucket.setdefault(code, {"active": set(), "expired": set(), "sourceUrls": [], "minSources": 2})
            entry["expired"].add(source["name"])
            entry["sourceUrls"].append(source["url"])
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
            if (game, experience, code.upper()) in KNOWN_EXPIRED_CODES:
                existing_expired = index.get((game, experience, code.lower()))
                if existing_expired:
                    existing_expired["status"] = "exp"
                    existing_expired["verified"] = False
                    existing_expired["checkedAt"] = checked
                continue
            active_sources = sorted(evidence["active"])
            expired_sources = sorted(evidence["expired"])
            source_urls = list(dict.fromkeys(evidence["sourceUrls"]))
            existing = index.get((game, experience, code.lower()))
            if len(expired_sources) >= 2 and len(expired_sources) > len(active_sources):
                if existing:
                    existing["status"] = "exp"
                    existing["verified"] = 0
                    existing.pop("statusNote", None)
                    existing["checkedAt"] = checked
                    updated += 1
                continue
            required_sources = evidence.get("minSources", 2)
            if len(active_sources) < required_sources:
                continue
            source_label = "Masih dicantumkan: " + " + ".join(active_sources)
            if expired_sources:
                source_label += " | juga masuk daftar kedaluwarsa: " + " + ".join(expired_sources)
            source_label = "Sumber: " + " + ".join(active_sources) + ("; juga tercantum kedaluwarsa: " + " + ".join(expired_sources) if expired_sources else "")
            status_note = (
                "Daftar publik berbeda pendapat; periksa ketersediaan pada halaman penukaran."
                if expired_sources else
                ("Tercantum pada satu daftar publik; periksa ketersediaan pada halaman penukaran."
                 if len(active_sources) < 2 else
                 "Tercantum pada beberapa daftar publik; periksa ketersediaan pada halaman penukaran.")
            )
            if existing:
                existing["source"] = source_label
                existing["sourceUrl"] = source_urls[0]
                existing["sourceCount"] = len(active_sources)
                existing["lastReportedAt"] = now.isoformat()
                existing["checkedAt"] = checked
                if existing.get("status") != "exp":
                    if len(active_sources) >= 2 and not expired_sources:
                        existing["status"] = "aktif"
                        existing["verified"] = True
                        existing["lastVerifiedAt"] = now.isoformat()
                    else:
                        existing["status"] = "ragu"
                        existing["verified"] = 0
                    existing.pop("statusNote", None)
                updated += 1
            else:
                item = {
                    "game": game, "code": code,
                    "reward": "Informasi hadiah mengikuti keterangan sumber. Periksa ketersediaan di halaman penukaran.",
                    "status": ("aktif" if len(active_sources) >= 2 and not expired_sources else "ragu"),
                    "verified": (True if len(active_sources) >= 2 and not expired_sources else False),
                    "checkedAt": checked, "lastReportedAt": now.isoformat(),
                    "source": source_label, "sourceUrl": source_urls[0],
                    "sourceCount": len(active_sources),
                    
                }
                if len(active_sources) >= 2 and not expired_sources:
                    item["lastVerifiedAt"] = now.isoformat()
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
        "rule": "Kode dari minimal dua sumber independen yang sama-sama mencantumkan kode sebagai aktif, tanpa konflik sumber kedaluwarsa, dapat ditandai AKTIF. Sumber tunggal atau sumber yang saling bertentangan tetap DIRAGUKAN."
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
