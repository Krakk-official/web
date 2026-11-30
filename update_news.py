
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
import feedparser
from bs4 import BeautifulSoup
from googlenewsdecoder import gnewsdecoder

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
}

FEEDS = [
    (
        "Nganjuk",
        "https://news.google.com/rss/search?q=Nganjuk&hl=id&gl=ID&ceid=ID:id",
    ),
    (
        "Nganjuk",
        "https://news.google.com/rss/search?q=site%3Aradarnganjuk.jawapos.com&hl=id&gl=ID&ceid=ID:id",
    ),
    (
        "Jawa Timur",
        "https://news.google.com/rss/search?q=Jawa+Timur&hl=id&gl=ID&ceid=ID:id",
    ),
]

def clean_text(value):
    if not value:
        return ""
    return re.sub(
        r"\s+",
        " ",
        BeautifulSoup(str(value), "html.parser").get_text(" ", strip=True)
    ).strip()


def decode_google_url(url):
    """Mengubah tautan Google News menjadi tautan artikel penerbit."""
    if "news.google.com" not in url:
        return url

    try:
        result = gnewsdecoder(url, interval=1, timeout=20)

        if result and result.get("success"):
            real_url = result.get("decoded_url", "")
            if real_url and "news.google.com" not in real_url:
                return real_url

    except Exception as error:
        print("Gagal menerjemahkan tautan Google:", error)

    return None


def get_meta(soup, property_name):
    tag = soup.find("meta", property=property_name)
    if not tag:
        tag = soup.find("meta", attrs={"name": property_name})

    if tag and tag.get("content"):
        return tag["content"].strip()

    return ""


def find_image(soup, page_url):
    # Foto utama dari metadata halaman artikel.
    for name in ("og:image", "twitter:image"):
        image = get_meta(soup, name)
        if image:
            image = urljoin(page_url, image)
            if image.startswith(("http://", "https://")):
                return image

    # Cadangan: foto dari data terstruktur artikel.
    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        try:
            data = json.loads(script.string or script.get_text())
            stack = data if isinstance(data, list) else [data]

            while stack:
                item = stack.pop()

                if isinstance(item, dict):
                    image = item.get("image")

                    if isinstance(image, str):
                        return urljoin(page_url, image)

                    if isinstance(image, dict):
                        image_url = image.get("url") or image.get("contentUrl")
                        if image_url:
                            return urljoin(page_url, image_url)

                    if isinstance(image, list):
                        stack.extend(image)

                    stack.extend(
                        value for value in item.values()
                        if isinstance(value, (dict, list))
                    )

                elif isinstance(item, list):
                    stack.extend(item)

        except Exception:
            continue

    return None


def get_article_data(url):
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20,
            allow_redirects=True,
        )
        response.raise_for_status()

        page_url = response.url
        host = urlparse(page_url).netloc.lower()

        # Jangan menyimpan halaman Google sebagai artikel.
        if "google.com" in host or "google.co" in host:
            return None

        soup = BeautifulSoup(response.text, "html.parser")

        title = get_meta(soup, "og:title")
        summary = get_meta(soup, "og:description")

        if not title and soup.title:
            title = clean_text(soup.title.get_text())

        if not summary:
            summary = get_meta(soup, "description")

        if not summary:
            paragraph = soup.find("p")
            if paragraph:
                summary = clean_text(paragraph.get_text())

        title = clean_text(title)
        summary = clean_text(summary)

        # Tolak judul kosong atau judul halaman Google.
        if not title or title.lower() in ("google news", "google"):
            return None

        image = find_image(soup, page_url)

        return {
            "url": page_url,
            "title": title,
            "summary": summary[:400],
            "image": image,
            "source": host.replace("www.", ""),
        }

    except Exception as error:
        print("Gagal mengambil artikel:", url, error)
        return None


def main():
    articles = []
    seen_urls = set()

    for category, feed_url in FEEDS:
        print("Membaca berita:", category)

        feed = feedparser.parse(feed_url)

        for entry in feed.entries[:20]:
            google_url = entry.get("link", "")
            if not google_url:
                continue

            # Terjemahkan tautan Google News lebih dahulu.
            article_url = decode_google_url(google_url)

            if not article_url:
                print("Tautan tidak berhasil diterjemahkan.")
                continue

            if article_url in seen_urls:
                continue

            seen_urls.add(article_url)

            article = get_article_data(article_url)

            if not article:
                continue

            # Jika metadata penerbit tidak menyediakan ringkasan,
            # gunakan ringkasan dari RSS sebagai cadangan.
            if not article["summary"]:
                article["summary"] = clean_text(
                    entry.get("summary", "")
                )[:400]

            article["category"] = category
            article["published"] = entry.get("published", "")

            articles.append(article)

            print("Berhasil:", article["title"])
            time.sleep(1)

    # Berita Nganjuk didahulukan.
    articles.sort(
        key=lambda item: (
            item["category"] != "Nganjuk",
            item.get("published", "")
        ),
        reverse=False,
    )

    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "items": articles[:30],
    }

    with open("news.json", "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print("================================")
    print("Pembaruan berita selesai.")
    print("Jumlah artikel:", len(articles))
    print(
        "Artikel dengan foto:",
        sum(1 for item in articles if item.get("image"))
    )
    print("================================")


if __name__ == "__main__":
    main()
