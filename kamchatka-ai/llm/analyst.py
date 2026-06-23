import anthropic

from error_handler import safe_llm_call

ANALYST_SYSTEM = """Ты аналитик Губернатора Камчатского края.
Отвечай на вопрос тезисно (≤ 400 слов). У каждого факта — источник и дата.
В конце добавь: ⚠️ Данные из открытых источников. Для официальных цифр — запрос в профильное министерство."""


class Analyst:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def answer(
        self,
        question: str,
        context_items: list[dict],
        session_history: list[dict],
    ) -> str:
        context_block = "\n".join(
            f"[{it['source']}, {it.get('published', '')}] {it['text']}"
            for it in context_items
        )

        messages = list(session_history) + [
            {
                "role": "user",
                "content": (
                    f"Контекст (публикации за последние 48 часов):\n{context_block}"
                    f"\n\nВопрос: {question}"
                ),
            }
        ]

        async def _call() -> str:
            response = await self._client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1000,
                system=ANALYST_SYSTEM,
                messages=messages,
            )
            return response.content[0].text

        return await safe_llm_call(_call)
