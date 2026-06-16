from datetime import datetime, timedelta
from googleapiclient.discovery import build


_QUERIES = [
    "Камчатка новости",
    "Петропавловск-Камчатский",
    "Солодов губернатор Камчатка",
]


def fetch_youtube(api_key: str, hours_back: int = 24, queries: list = None) -> list:
    queries = queries or _QUERIES
    try:
        youtube = build("youtube", "v3", developerKey=api_key)
        published_after = (datetime.utcnow() - timedelta(hours=hours_back)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        items = []
        seen_ids = set()

        for query in queries:
            try:
                response = (
                    youtube.search()
                    .list(
                        part="snippet",
                        q=query,
                        type="video",
                        publishedAfter=published_after,
                        order="date",
                        maxResults=5,
                        relevanceLanguage="ru",
                    )
                    .execute()
                )
                for item in response.get("items", []):
                    video_id = item["id"]["videoId"]
                    if video_id in seen_ids:
                        continue
                    seen_ids.add(video_id)
                    snippet = item["snippet"]
                    items.append({
                        "title": snippet["title"],
                        "url": f"https://youtube.com/watch?v={video_id}",
                        "summary": snippet.get("description", "")[:300],
                        "source": f"YouTube · {snippet['channelTitle']}",
                        "type": "video",
                        "published": snippet["publishedAt"],
                    })
            except Exception as e:
                print(f"[YouTube] Query '{query}' error: {e}")

        return items
    except Exception as e:
        print(f"[YouTube] Collector error: {e}")
        return []
