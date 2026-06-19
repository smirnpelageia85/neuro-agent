import json
import logging

import anthropic

from error_handler import classify_anthropic_error, log_llm_error

_BATCH_SIZE = 10
# Ограничение объёма анализа ради скорости: дайджест всё равно показывает
# лишь ~20 материалов, а каждые 10 штук — это отдельный запрос к Claude (~8 сек).
# 40 материалов = 4 запроса = ~30-40 сек вместо 3 минут на 141 материале.
_MAX_ANALYZE = 40


def _make_fallback(item: dict) -> dict:
    fallback = item.copy()
    fallback["sentiment"] = "нейтрально"
    fallback["ai_summary"] = item.get("summary", "")[:200]
    fallback["priority"] = "средний"
    return fallback


def _extract_json_array(text: str) -> list:
    """Найти первый полный JSON-массив в тексте, игнорируя лишний текст вокруг."""
    start = text.find("[")
    if start == -1:
        return []
    depth = 0
    in_string = False
    escape = False
    for i, ch in enumerate(text[start:], start):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return []
    return []


def analyze_items(items: list, api_key: str, governor_name: str) -> list:
    if not items:
        return []

    items = items[:_MAX_ANALYZE]
    client = anthropic.Anthropic(api_key=api_key)
    analyzed = []

    for i in range(0, len(items), _BATCH_SIZE):
        batch = items[i:i + _BATCH_SIZE]
        batch_text = "\n\n".join(
            f"[{j + 1}] ЗАГОЛОВОК: {item['title']}\nТЕКСТ: {item.get('summary', '')[:300]}"
            for j, item in enumerate(batch)
        )
        prompt = (
            f"Проанализируй следующие новости для губернатора Камчатского края ({governor_name}).\n\n"
            f"{batch_text}\n\n"
            "Для каждой новости по номеру дай:\n"
            "1. ТОНАЛЬНОСТЬ: позитив / негатив / нейтрально\n"
            "2. САММАРИ: 2-3 предложения на русском языке\n"
            "3. ПРИОРИТЕТ: высокий / средний / низкий\n\n"
            "Ответь строго в формате JSON-массива:\n"
            '[{"num": 1, "sentiment": "позитив", "summary": "...", "priority": "средний"}, ...]'
        )

        try:
            response = client.messages.create(
                model="claude-haiku-4-5",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text.strip()
            results = _extract_json_array(text)

            result_map = {r["num"]: r for r in results}
            for j, item in enumerate(batch):
                r = result_map.get(j + 1, {})
                enriched = item.copy()
                enriched["sentiment"] = r.get("sentiment", "нейтрально")
                enriched["ai_summary"] = r.get("summary", item.get("summary", "")[:200])
                enriched["priority"] = r.get("priority", "средний")
                analyzed.append(enriched)
        except Exception as e:
            llm_err = classify_anthropic_error(e)
            log_llm_error(llm_err, context="Analyzer batch")
            analyzed.extend(_make_fallback(item) for item in batch)

    return analyzed


def analyze_items_safe(items: list, api_key: str, governor_name: str) -> tuple[list, str | None]:
    """Вызвать analyze_items без выброса исключений.

    Возвращает (список материалов, сообщение об ошибке для пользователя или None).
    При ошибке возвращает fallback-список и русский текст ошибки.
    """
    try:
        return analyze_items(items, api_key, governor_name), None
    except Exception as e:
        llm_err = classify_anthropic_error(e)
        logging.error(f"[Analyzer] Fatal: {llm_err.dev_message}", exc_info=True)
        fallback = [_make_fallback(item) for item in items[:_MAX_ANALYZE]]
        return fallback, llm_err.user_message


def calculate_reputation(items: list) -> dict:
    if not items:
        return {"positive": 0, "negative": 0, "neutral": 0, "total": 0, "score": 50}

    counts = {"позитив": 0, "негатив": 0, "нейтрально": 0}
    for item in items:
        s = item.get("sentiment", "нейтрально")
        counts[s] = counts.get(s, 0) + 1

    total = sum(counts.values())
    score = round(counts["позитив"] / total * 100) if total > 0 else 50
    return {
        "positive": counts["позитив"],
        "negative": counts["негатив"],
        "neutral": counts["нейтрально"],
        "total": total,
        "score": score,
    }
