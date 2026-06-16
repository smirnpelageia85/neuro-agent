import json
import anthropic

_BATCH_SIZE = 10
# Ограничение объёма анализа ради скорости: дайджест всё равно показывает
# лишь ~20 материалов, а каждые 10 штук — это отдельный запрос к Claude (~8 сек).
# 40 материалов = 4 запроса = ~30-40 сек вместо 3 минут на 141 материале.
_MAX_ANALYZE = 40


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
            start, end = text.find("["), text.rfind("]") + 1
            results = json.loads(text[start:end]) if start != -1 and end > start else []

            result_map = {r["num"]: r for r in results}
            for j, item in enumerate(batch):
                r = result_map.get(j + 1, {})
                enriched = item.copy()
                enriched["sentiment"] = r.get("sentiment", "нейтрально")
                enriched["ai_summary"] = r.get("summary", item.get("summary", "")[:200])
                enriched["priority"] = r.get("priority", "средний")
                analyzed.append(enriched)
        except Exception as e:
            print(f"[Analyzer] Batch error: {e}")
            for item in batch:
                fallback = item.copy()
                fallback["sentiment"] = "нейтрально"
                fallback["ai_summary"] = item.get("summary", "")[:200]
                fallback["priority"] = "средний"
                analyzed.append(fallback)

    return analyzed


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
