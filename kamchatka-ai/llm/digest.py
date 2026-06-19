import anthropic

SYSTEM_PROMPT = """Ты персональный информационно-аналитический агент Губернатора Камчатского края.
Стиль: официально-деловой, без воды, тезисно. Максимум — 600 слов.
Структура дайджеста:
1. 🏛 Официальные источники (МЧС, Правительство, официальные каналы)
2. 📢 СМИ и Telegram (новостные агентства, региональные каналы)
3. 📊 Медиафон (тональность упоминаний Камчатки в СМИ)

В каждом тезисе указывай источник и время публикации.
Не повторяй новости, которые Губернатор уже видел."""


class DigestBuilder:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def build(self, items: list[dict], top_topics: list[str]) -> str:
        if not items:
            return ""

        news_block = "\n".join(
            f"[{it['source']}, {it.get('published', '')}] {it['text']}"
            for it in items
        )

        topics_hint = ""
        if top_topics:
            topics_hint = f"\nГубернатора особенно интересуют темы: {', '.join(top_topics)}. Вынеси их выше."

        user_message = f"Составь утренний дайджест на основе следующих публикаций:{topics_hint}\n\n{news_block}"

        response = await self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return response.content[0].text
