import anthropic

ALERT_SYSTEM = """Ты формируешь экстренное уведомление для Губернатора Камчатского края.
Формат строго:
🔴/🟡 УРОВЕНЬ — Источник

Суть: [одна строка]
Масштаб: [районы, охват]
Рекомендуемые действия: [1-2 пункта]

Источник: [источник], ДД.ММ ЧЧ:ММ

Без воды. Только факты."""


class AlertFormatter:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def format_mchs_alert(self, post_text: str, level: str, published: str) -> str:
        emoji = "🔴" if level == "ТРЕВОГА" else "🟡"
        prompt = f"Уровень: {level}\nПост МЧС:\n{post_text}\nВремя: {published}"

        response = await self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            system=ALERT_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
