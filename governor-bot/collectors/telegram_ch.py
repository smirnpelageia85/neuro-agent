import asyncio
from datetime import datetime, timedelta, timezone


def collect_telegram(api_id: int, api_hash: str, phone: str,
                     channels: list, hours_back: int = 24) -> list:
    if not channels:
        return []
    try:
        return asyncio.run(_fetch_channels(api_id, api_hash, channels, hours_back))
    except Exception as e:
        print(f"[Telegram] Collector error: {e}")
        return []


async def _fetch_channels(api_id: int, api_hash: str,
                          channels: list, hours_back: int) -> list:
    from telethon import TelegramClient
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    items = []

    async with TelegramClient("avacha_session", api_id, api_hash) as client:
        for channel in channels:
            try:
                entity = await client.get_entity(f"@{channel}")
                async for msg in client.iter_messages(entity, limit=50):
                    if msg.date < cutoff:
                        break
                    if msg.text and len(msg.text.strip()) > 20:
                        title = msg.text[:100].replace("\n", " ").strip()
                        items.append({
                            "title": title,
                            "url": f"https://t.me/{channel}/{msg.id}",
                            "summary": msg.text[:500],
                            "source": f"Telegram @{channel}",
                            "type": "telegram",
                            "published": str(msg.date),
                        })
            except Exception as e:
                print(f"[Telegram] Channel @{channel} error: {e}")

    return items


if __name__ == "__main__":
    import sys
    if "--auth" in sys.argv:
        from config import load_config
        cfg = load_config()
        from telethon.sync import TelegramClient
        with TelegramClient("avacha_session", cfg["telegram"]["api_id"],
                            cfg["telegram"]["api_hash"]) as client:
            client.start(phone=cfg["telegram"]["phone"])
            print("Аутентификация прошла успешно. Файл avacha_session.session создан.")
