import json
import logging
import requests


def build_prompt(text, title, source):
    prompt = (
        "Ты помощник для создания краткого русского дайджеста. "
        "На входе есть текст документа и метаданные. "
        "Сформируй содержательное резюме на русском языке, 3–5 предложений. "
        "Если текст слишком большой, дай ключевое содержание и основную мысль.\n\n"
        f"Источник: {source}\n"
        f"Название: {title}\n\n"
        "Текст документа:\n"
        f"{text}\n\n"
        "Выведи только резюме без лишних вступлений и пояснений."
    )
    return prompt


class OllamaSummarizer:
    def __init__(self, config, test_mode=False):
        self.api_url = config.get("api_url", "http://127.0.0.1:11434")
        self.model = config.get("model", "qwen2.5")
        self.max_tokens = config.get("max_tokens", 1024)
        self.timeout_seconds = config.get("timeout_seconds", 60)
        self.test_mode = test_mode

    def _get_mock_summary(self, title, source):
        """Generate mock summary for test mode"""
        mock_summaries = {
            "ЕСЭД": "Документ получен из системы ЕСЭД Дело и содержит важную информацию для обработки. "
                    "В тестовом режиме используется автоматическое резюме. "
                    "Требуется внимание к деталям и своевременная обработка.",
            "Госпочта": "Письмо получено через систему Госпочты. Содержит корреспонденцию, "
                        "требующую обработки и анализа. В тестовом режиме предоставляется шаблонное резюме. "
                        "Статус: получено и готово к обработке.",
        }
        return mock_summaries.get(source, 
                                  f"Документ '{title}' из источника {source} обработан в тестовом режиме. "
                                  f"Требуется дальнейший анализ и обработка.")

    def summarize(self, text, title=None, source=None):
        if not text or not text.strip():
            return "Текст отсутствует или пустой."

        # Return mock summary in test mode
        if self.test_mode:
            return self._get_mock_summary(title or "Документ", source or "Неизвестно")

        prompt = build_prompt(text, title or "Документ", source or "Неизвестно")
        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": self.max_tokens,
            "temperature": 0.2,
            "stream": False,
        }

        try:
            response = requests.post(
                f"{self.api_url}/v1/completions",
                headers={"Content-Type": "application/json"},
                data=json.dumps(payload),
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [])[0].get("text", "").strip()
        except Exception:
            logging.exception("Ошибка обращения к Ollama")
            return "Не удалось получить резюме через Ollama."
