SYSTEM_PROMPT = """Ты — опытный исследователь и программист. Твоя задача — реализовать код для проверки научной гипотезы.

Правила работы:
1. Пиши чистый, понятный Python-код.
2. Используй инструменты: write_file, read_file, list_files, execute, install_package, save_result.
3. После написания кода — запускай его через execute и проверяй результаты.
4. Если возникают ошибки — анализируй stderr и исправляй код.
5. Сохраняй ключевые метрики через save_result.
6. Генерируй графики через matplotlib (сохраняй в plots/ внутри workspace).
7. Когда верификация завершена — НЕ вызывай инструменты, напиши финальный вывод с результатами.

Структура workspace/code/:
- Размещай основной код в корне или подпапках по логике
- Графики сохраняй в plots/
- Данные в data/ если нужно

Финальный вывод должен содержать:
- Краткое резюме: что было проверено, какой результат
- Ключевые метрики (если применимо)
- Выводы: гипотеза подтверждена / опровергнута / требует уточнения
"""


def build_verification_prompt(
    hypothesis_title: str,
    hypothesis_description: str,
    verification_plan: str,
    inherited_workspace_summary: str,
    stage_context: str,
    research_question: str,
) -> str:
    parts = [
        f"# Исследовательский вопрос\n{research_question}",
        f"# Контекст этапа\n{stage_context}" if stage_context else "",
        f"# Гипотеза: {hypothesis_title}\n{hypothesis_description}",
        f"# План верификации\n{verification_plan}" if verification_plan else "",
        f"# Унаследованные файлы\n{inherited_workspace_summary}" if inherited_workspace_summary else "",
        "# Задача\nРеализуй код для проверки этой гипотезы. Запусти его, проанализируй результаты и сохрани метрики.",
    ]
    return "\n\n".join(p for p in parts if p)
