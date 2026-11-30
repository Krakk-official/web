import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
import feedparser
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; KRAKKNewsBot/1.0)"
}

FEEDS = [
    ("Nganjuk", "https://news.google.com/rss/search?q=Nganjuk&hl=id&gl=ID&ceid=ID:id"),
    ("Nganjuk", "https://news.google.com/rss/search?q=site%3Aradarnganjuk.jawapos.com&hl=id&gl=ID&ceid=ID:id"),
    ("Jawa Timur", "https://news.google.com/rss/search?q=Jawa+Timur&hl=id&gl=ID&ceid=ID:id"),
]

def clean_text(value):
    if not value:
        return ""
    return re.sub(r"\s+", " ", BeautifulSoup(value, "html.parser").get_text(" ", strip=True))

def find_image(soup, page_url):
    for key, attr in [
        ("property", "og:image"),
        ("name", "twitter:image"),
        ("property", "twitter:image"),
    ]:
        tag = soup.find("meta", attrs={key: attr})
        if tag and tag.get("content"):
            return urljoin(page_url, tag["content"])

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text())
            stack = data if isinstance(data, list) else [data]

            while stack:
                item = stack.pop()
                if isinstance(item, dict):
                    image = item.get("image")
                    if isinstance(image, str):
                        return urljoin(page_url, image)
                    if isinstance(image, dict) and image.get("url"):
                        return urljoin(page_url, image["url"])
                    if isinstance(image, list):
                        stack.extend(image)
                    stack.extend(
                        value for value in item.values()
                        if isinstance(value, (dict, list))
                    )
                elif isinstance(item, list):
                    stack.extend(item)
        except Exception:
            pass

    return None

def get_article_data(url):
    try:
        response = requests.get(
            url, headers=HEADERS, timeout=15, allow_redirects=True
        )
        response.raise_for_status()

        page_url = response.url
        soup = BeautifulSoup(response.text, "html.parser")

        title_tag = soup.find("meta", property="og:title")
        desc_tag = soup.find("meta", property="og:description")

        title = (
            title_tag.get("content", "").strip()
            if title_tag else ""
        )
        summary = (
            desc_tag.get("content", "").strip()
            if desc_tag else ""
        )

        if not title and soup.title:
            title = clean_text(soup.title.get_text())

        if not summary:
            paragraph = soup.find("p")
            if paragraph:
                summary = clean_text(paragraph.get_text())

        image = find_image(soup, page_url)

        return {
            "url": page_url,
            "title": title,
            "summary": summary[:350],
            "image": image,
            "source": urlparse(page_url).netloc.replace("www.", ""),
        }
    except Exception as error:
        print("Gagal membuka artikel:", url, error)
        return None

def main():
    articles = []
    seen = set()

    for category, feed_url in FEEDS:
        print("Membaca sumber:", category)
        feed = feedparser.parse(feed_url)

        for entry in feed.entries[:15]:
            link = entry.get("link", "")
            if not link or link in seen:
                continue

            seen.add(link)
            article = get_article_data(link)

            if not article:
                continue

            if not article["title"]:
                article["title"] = clean_text(entry.get("title", ""))

            if not article["summary"]:
                article["summary"] = clean_text(
                    entry.get("summary", "")
                )[:350]

            if not article["title"] or not article["url"]:
                continue

            article["category"] = category
            article["published"] = entry.get("published", "")
            articles.append(article)

            time.sleep(0.5)

    # Berita Nganjuk ditampilkan lebih dahulu.
    articles.sort(
        key=lambda item: (
            item["category"] != "Nganjuk",
            item["published"]
        ),
        reverse=False
    )

    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "items": articles[:30]
    }

    with open("news.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print("Selesai. Jumlah berita:", len(result["items"]))

if __name__ == "__main__":
    main()
