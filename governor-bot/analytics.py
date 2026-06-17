def weekly_stats(history: list[dict]) -> dict:
    scored = [r for r in history if r.get("reputation_score") is not None]
    if not scored:
        return {"average_score": None, "best_day": None, "worst_day": None, "trend": 0, "count": 0}

    scores = [r["reputation_score"] for r in scored]
    avg = round(sum(scores) / len(scores))
    best = max(scored, key=lambda r: r["reputation_score"])
    worst = min(scored, key=lambda r: r["reputation_score"])

    # Trend: difference between avg of newest 3 and avg of oldest 3 (history ordered newest first)
    # Use non-overlapping slices: cap window so recent and older don't share elements
    half = max(1, len(scored) // 2)
    window = min(3, half)
    recent = [r["reputation_score"] for r in scored[:window]]
    older = [r["reputation_score"] for r in scored[-window:]]
    trend = round(sum(recent) / len(recent) - sum(older) / len(older)) if len(scored) >= 2 else 0

    return {
        "average_score": avg,
        "best_day": {"date": best["date"], "score": best["reputation_score"]},
        "worst_day": {"date": worst["date"], "score": worst["reputation_score"]},
        "trend": trend,
        "count": len(scored),
    }


def should_alert(today_score: int, yesterday_score: int | None, threshold: int = 15) -> bool:
    if yesterday_score is None:
        return False
    return (yesterday_score - today_score) >= threshold


def format_week_message(history: list[dict], stats: dict) -> str:
    if stats["average_score"] is None:
        return "📊 *Аналитика за неделю*\n\nДанных пока недостаточно — дайджест должен выходить хотя бы несколько дней."

    avg = stats["average_score"]
    trend = stats["trend"]
    trend_str = f"↗️ +{trend}%" if trend > 0 else (f"↘️ {trend}%" if trend < 0 else "→ без изменений")
    avg_emoji = "🟢" if avg >= 60 else ("🔴" if avg < 40 else "⚪")

    lines = [
        "📊 *АНАЛИТИКА ЗА 7 ДНЕЙ*\n",
        f"{avg_emoji} Средняя репутация: *{avg}%*",
        f"Тренд: {trend_str}\n",
        "*Репутация по дням:*",
    ]
    for row in sorted(history, key=lambda r: r["date"]):
        score = row.get("reputation_score")
        if score is None:
            continue
        emoji = "🟢" if score >= 60 else ("🔴" if score < 40 else "⚪")
        try:
            from datetime import datetime
            dt = datetime.strptime(row["date"], "%Y-%m-%d")
            months = ["янв","фев","мар","апр","май","июн","июл","авг","сен","окт","ноя","дек"]
            date_label = f"{dt.day} {months[dt.month - 1]}"
        except Exception:
            date_label = row["date"]
        lines.append(f"  {date_label}: {emoji} {score}%")

    if stats["best_day"]:
        lines.append(f"\n🏆 Лучший день: {stats['best_day']['date']} ({stats['best_day']['score']}%)")
    if stats["worst_day"]:
        lines.append(f"⚠️ Сложный день: {stats['worst_day']['date']} ({stats['worst_day']['score']}%)")

    return "\n".join(lines)
