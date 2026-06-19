import feedparser

RSS_SOURCES = {
    "google_news": "https://news.google.com/rss/search?q=Камчатка&hl=ru&gl=RU&ceid=RU:ru",
    "tass": "https://tass.ru/rss/v2.xml",
    "ria": "https://ria.ru/export/rss2/archive/index.xml",
    "interfax": "https://www.interfax.ru/rss.asp",
}


class RssCollector:
    def _parse_feed(self, url: str, source: str) -> list[dict]:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries:
            title = getattr(entry, "title", "")
            link = getattr(entry, "link", "")
            summary = entry.get("summary", "")
            published = getattr(entry, "published", "")
            text = f"{title}. {summary}".strip()
            items.append({
                "source": source,
                "title": title,
                "text": text,
                "url": link,
                "published": published,
            })
        return items

    def collect_all(self) -> list[dict]:
        result = []
        for source, url in RSS_SOURCES.items():
            try:
                result.extend(self._parse_feed(url, source))
            except Exception:
                pass
        return result
