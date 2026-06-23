from openai import AsyncOpenAI

from error_handler import safe_llm_call, make_raw_digest

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MODEL = "anthropic/claude-sonnet-4-5"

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
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=OPENROUTER_BASE_URL,
        )

    async def build(self, items: list[dict], top_topics: list[str]) -> str:
        if not items:
            return ""

        news_block = "\n".join(
            f"[{it['source']}, {it.get('published', '')}] {it['text']}"
            for it in items
        )

        topics_hint = ""
        if top_topics:
            topics_hint = (
                f"\nГубернатора особенно интересуют темы: {', '.join(top_topics)}. "
                "Вынеси их выше."
            )

        user_message = (
            f"Составь утренний дайджест на основе следующих публикаций:"
            f"{topics_hint}\n\n{news_block}"
        )

        async def _call() -> str:
            response = await self._client.chat.completions.create(
                model=MODEL,
                max_tokens=1500,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            )
            return response.choices[0].message.content

        return await safe_llm_call(_call, fallback=make_raw_digest(items))
