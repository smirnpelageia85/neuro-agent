import feedparser
from datetime import datetime, timedelta


# Проверено вживую 17.06.2026 — оставлены только реально работающие ленты.
# Telegram-каналы читаются через RSS-мост tg.i-c-a.su (my.telegram.org не нужен).
_DEFAULT_FEEDS = [
    # Федеральная повестка
    {"url": "https://www.rbc.ru/rss/news", "name": "РБК", "type": "federal"},
    {"url": "https://tass.ru/rss/v2.xml", "name": "ТАСС", "type": "federal"},
    # Камчатка
    {"url": "https://kamchatka.aif.ru/rss/all.php", "name": "АиФ-Камчатка", "type": "regional"},
    {"url": "https://41.mchs.gov.ru/deyatelnost/press-centr/novosti/rss", "name": "МЧС Камчатки", "type": "regional"},
    # Telegram-каналы через RSS-мост
    {"url": "https://tg.i-c-a.su/rss/ejdailyru", "name": "Telegram @ejdailyru", "type": "federal"},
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
