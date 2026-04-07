# HypoEngine — Quickstart

## Установка
```bash
pip install -e .
```

## Настройка (.env)
```bash
HYPO_ANTHROPIC_API_KEY=sk-ant-...
HYPO_OPENAI_API_KEY=sk-...
HYPO_DEFAULT_PROVIDER=anthropic
HYPO_DEFAULT_MODEL=claude-opus-4-5
```

---

## Проект
```bash
hypo project create "Вопрос исследования"          # создать проект
hypo project create "..." --name myproj             # с явным именем
hypo project list                                    # список проектов
hypo project open <name>                             # переключиться
hypo project info                                    # инфо о текущем проекте
hypo status                                          # статус + пайплайн
```

## Этапы пайплайна
```bash
hypo stage add "Метрики" --mode single              # single-этап (без ветвления)
hypo stage add "Предобработка" --mode tree          # tree-этап с деревом гипотез
hypo stage list                                      # список этапов
hypo stage show 0                                    # детали этапа по номеру
hypo stage show <id>                                 # по ID
hypo stage reorder <id> --position 2                # изменить порядок
hypo stage remove <id>                               # удалить этап
```

## Дерево гипотез
```bash
hypo tree show                                       # весь пайплайн
hypo tree show --stage 1                             # дерево конкретного этапа
hypo tree show --summary                             # компактный вид таблицей
hypo tree generate --stage 1                         # сгенерировать через LLM
hypo tree generate --stage 1 --num 6                 # задать кол-во гипотез
hypo tree generate --stage 2 --upstream <hyp_id>     # с upstream-гипотезой
hypo tree generate --stage 1 --parent <hyp_id>       # добавить дочерние к узлу
hypo tree export --output pipeline.md                # экспорт в markdown
```

## Гипотезы (вручную)
```bash
hypo hyp add "Название" --stage 1                    # добавить гипотезу
hypo hyp add "..." --stage 1 --parent <id>           # дочерняя
hypo hyp add "..." --stage 2 --upstream <id>         # с upstream-ссылкой
hypo hyp list --stage 1                              # список гипотез этапа
hypo hyp list --stage 1 --status verified            # фильтр по статусу
hypo hyp show <id>                                   # детали гипотезы
hypo hyp edit <id> --title "..." --description "..." # редактировать
hypo hyp status <id> active                          # сменить статус
hypo hyp freeze <id>                                 # заморозить ветку
hypo hyp unfreeze <id>                               # разморозить
hypo hyp delete <id> --stage 1                       # удалить
hypo hyp merge <id1> <id2> --stage 1                 # слить две гипотезы
hypo hyp analyze <id> --stage 1                      # LLM-анализ ветки
hypo hyp suggest --stage 1                           # предложить новые гипотезы
```

## Верификация (запуск CodeAgent)
```bash
hypo run verify <hyp_id> --stage 1                   # верифицировать гипотезу
hypo run verify <id> --stage 1 --max-iter 30         # больше итераций агента
hypo run verify <id> --stage 1 --provider openai     # с другим LLM
hypo run stage 1                                     # запустить все draft-гипотезы этапа
hypo run stage 1 --status active                     # по статусу
```

## Ветки и синхронизация
```bash
hypo branch diff <id1> <id2> --stage1 1             # diff двух веток
hypo branch sync <src_id> <dst_id> --from-stage 1 --to-stage 2  # скопировать файлы
hypo branch resync <id> --stage 2                   # подтянуть upstream
```

## Feature Flags
```bash
hypo flags list                                      # список флагов
hypo flags set use_pca true                          # установить флаг
hypo flags toggle use_pca                            # переключить
hypo flags delete use_pca                            # удалить
```

## Отчёты
```bash
hypo report show <id> --stage 1                     # отчёт гипотезы
hypo report stage 1                                  # сводный отчёт по этапу
hypo report compare "id1,id2,id3" --stage 1         # сравнить гипотезы
hypo report best --stage 1 --metric accuracy         # лучшая по метрике
```

---

## Типичный workflow ML-исследования

```bash
# 1. Создать проект
hypo project create "Лучший классификатор для Iris dataset"

# 2. Добавить этапы
hypo stage add "Метрика качества" --mode single
hypo stage add "Предобработка" --mode tree
hypo stage add "Классификатор" --mode tree

# 3. Сгенерировать гипотезы (или добавить вручную)
hypo tree generate --stage 0    # single — одна гипотеза
hypo tree generate --stage 1    # 4 гипотезы предобработки
hypo tree generate --stage 2 --upstream <best_prep_hyp_id>

# 4. Верифицировать
hypo run verify <id> --stage 0
hypo run stage 1                 # все draft-гипотезы

# 5. Просмотр результатов
hypo tree show
hypo report compare "id1,id2" --stage 1
hypo report best --stage 2 --metric accuracy

# 6. Развить лучшую ветку
hypo hyp analyze <best_id> --stage 2
hypo tree generate --stage 2 --parent <best_id> --num 3

# 7. Синхронизировать удачные решения
hypo branch sync <src_id> <dst_id> --from-stage 1 --to-stage 2
```

## Использование feature flags в сгенерированном коде

```python
from hypo_engine.branch.flags import get_flags
flags = get_flags("projects/my_project")

if flags["use_standard_scaler"]:
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
else:
    from sklearn.preprocessing import MinMaxScaler
    scaler = MinMaxScaler()
```
