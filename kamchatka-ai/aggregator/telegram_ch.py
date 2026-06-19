from datetime import datetime, timezone, timedelta


class TelegramCollector:
    def __init__(self, client, channels: list[str]):
        """
        client — инициализированный Telethon TelegramClient (или None в тестах).
        channels — список username без @.
        """
        self._client = client
        self._channels = channels

    async def _fetch_channel(self, channel: str, since: datetime) -> list:
        """Получить сообщения из канала с момента since."""
        messages = []
        async for msg in self._client.iter_messages(channel, limit=100):
            if msg.date.replace(tzinfo=timezone.utc) < since:
                break
            if msg.text:
                messages.append(msg)
        return messages

    async def collect(self, hours: int = 12) -> list[dict]:
        since = datetime.now(tz=timezone.utc) - timedelta(hours=hours)
        result = []
        for channel in self._channels:
            try:
                messages = await self._fetch_channel(channel, since)
                for msg in messages:
                    result.append({
                        "source": f"@{channel}",
                        "text": msg.text,
                        "published": msg.date.strftime("%d.%m %H:%M"),
                    })
            except Exception:
                pass
        return result
