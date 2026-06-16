import feedparser
from datetime import datetime, timedelta


_DEFAULT_FEEDS = [
    {"url": "https://www.rbc.ru/rss/news", "name": "РБК", "type": "federal"},
    {"url": "https://tass.ru/rss/v2.xml", "name": "ТАСС", "type": "federal"},
    {"url": "https://kam24.ru/rss.xml", "name": "Kam24", "type": "regional"},
    {"url": "https://www.kamchatka.gov.ru/rss/", "name": "Правительство Камчатки", "type": "regional"},
]


def fetch_rss(hours_back: int = 24, feeds: list = None) -> list:
    feeds = feeds or _DEFAULT_FEEDS
    cutoff = datetime.utcnow() - timedelta(hours=hours_back)
    items = []

    for feed_cfg in feeds:
        try:
            feed = feedparser.parse(feed_cfg["url"])
            for entry in feed.entries:
                pub = entry.get("published_parsed") or entry.get("updated_parsed")
                if pub:
                    entry_dt = datetime(*pub[:6])
                    if entry_dt < cutoff:
                        continue
                items.append({
                    "title": entry.get("title", "").strip(),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", "")[:500],
                    "source": feed_cfg["name"],
                    "type": feed_cfg["type"],
                    "published": str(pub) if pub else "",
                })
        except Exception as e:
            print(f"[RSS] Error fetching {feed_cfg['name']}: {e}")

    return items
