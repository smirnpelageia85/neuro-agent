import httpx
import json
from app.config import settings

ПРОМПТ_АНАЛИЗА = """Ты — помощник по составлению официальных протоколов совещаний Администрации Камчатского края.

Проанализируй транскрипцию совещания и извлеки:
1. ПОРУЧЕНИЯ — каждое поручение: {{"ответственный": "ФИО и должность", "задача": "что сделать", "срок": "YYYY-MM-DD или null"}}
2. КРАТКУЮ СВОДКУ — абзац 150-200 слов для руководителя об итогах совещания

Отвечай ТОЛЬКО валидным JSON без markdown-блоков:
{{"assignments": [...], "summary": "..."}}

ТРАНСКРИПЦИЯ:
{text}"""


class AnalysisService:
    def __init__(self, test_mode: bool = None):
        self.test_mode = test_mode if test_mode is not None else settings.test_mode

    def analyze(self, transcript_text: str) -> dict:
        if self.test_mode:
            return self._mock_result()
        return self._call_ollama(transcript_text)

    def _call_ollama(self, text: str) -> dict:
        prompt = ПРОМПТ_АНАЛИЗА.format(text=text)
        try:
            resp = httpx.post(
                f"{settings.ollama_host}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
                timeout=120.0,
            )
            resp.raise_for_status()
            raw = resp.json()["response"].strip()
            if raw.startswith("```"):
                parts = raw.split("```")
                raw = parts[1] if len(parts) > 1 else raw
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw.strip())
        except Exception as e:
            return {"assignments": [], "summary": f"Ошибка AI-анализа: {e}", "error": str(e)}

    def _mock_result(self) -> dict:
        return {
            "assignments": [
                {
                    "ответственный": "Иванов Иван Иванович, Министр ЖКХ",
                    "задача": "Представить план по устранению отставания по программе капитального ремонта с указанием конкретных мер и ответственных исполнителей",
                    "срок": "2026-06-20",
                },
                {
                    "ответственный": "Петров Сергей Александрович, Министр финансов",
                    "задача": "Подготовить решение по дополнительному финансированию программы капитального ремонта на основании заявки Министерства ЖКХ",
                    "срок": "2026-06-25",
                },
            ],
            "summary": (
                "На совещании рассмотрена ситуация с реализацией программы капитального ремонта "
                "в Камчатском крае. По докладу Министра ЖКХ Иванова И.И. выполнение составляет "
                "67% от плана. Основная причина отставания — задержка поставок строительных "
                "материалов. Министр финансов Петров С.А. подтвердил готовность рассмотреть "
                "дополнительное финансирование при наличии соответствующей заявки. "
                "Губернатором даны два поручения: Иванову И.И. до 20 июня представить "
                "детальный план устранения отставания; Петрову С.А. до 25 июня подготовить "
                "решение по дополнительному финансированию. Контроль исполнения поручений "
                "возложен на сотрудников службы протокола."
            ),
        }
