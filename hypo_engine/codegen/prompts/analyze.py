def build_analysis_prompt(
    hypothesis_title: str,
    execution_log: str,
    metrics: dict,
) -> str:
    metrics_str = "\n".join(f"  {k}: {v['value']}" for k, v in metrics.items()) if metrics else "  (нет сохранённых метрик)"
    return f"""Проанализируй результаты верификации гипотезы: "{hypothesis_title}"

Лог выполнения:
{execution_log[-3000:] if len(execution_log) > 3000 else execution_log}

Сохранённые метрики:
{metrics_str}

На основе этих данных:
1. Подтверждена ли гипотеза? (да / нет / частично)
2. Какие ключевые выводы?
3. Что стоит исследовать дальше?

Дай краткий структурированный ответ.
"""
