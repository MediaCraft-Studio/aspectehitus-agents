import argparse
import json
import sys
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

from agents.coordinator import Coordinator


ROOT = Path(__file__).resolve().parent
STAGES_FILE = ROOT / "config" / "stages.json"
RULES_FILE = ROOT / "config" / "project_rules.md"
RESULTS_DIR = ROOT / "results"


def main():

    parser = argparse.ArgumentParser(
        description="Aspectehitus stage runner"
    )

    parser.add_argument(
        "stage",
        nargs="?",
        type=int
    )

    parser.add_argument(
        "--list",
        action="store_true"
    )

    parser.add_argument(
        "--overwrite",
        action="store_true"
    )

    args = parser.parse_args()

    with STAGES_FILE.open(
        "r", encoding="utf-8"
    ) as file:
        stages = json.load(file)

    if args.list:
        for stage in stages:
            print(
                f"{stage['id']}. "
                f"{stage['title']} "
                f"({stage['slug']})"
            )
        return

    if args.stage is None:
        parser.error("Укажи номер этапа от 1 до 7.")

    stage = next(
        (item for item in stages
         if item["id"] == args.stage),
        None
    )

    if stage is None:
        parser.error("Такого этапа нет.")

    if not RULES_FILE.exists():
        print("Ошибка: отсутствует project_rules.md")
        sys.exit(1)

    output_file = RESULTS_DIR / (
        f"{stage['id']:02d}-{stage['slug']}.md"
    )

    if output_file.exists() and not args.overwrite:
        print("Результат этого этапа уже существует:")
        print(output_file)
        print("Для повторного выполнения используй --overwrite")
        sys.exit(2)

    # Проверяем доступность локального сервера.
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:9931/health",
            timeout=3
        ) as response:
            if response.status != 200:
                raise RuntimeError("AI-сервер недоступен.")

    except Exception as error:
        print(f"Не удалось подключиться к AI-серверу: {error}")
        print("Проверь первое окно Terminal.")
        sys.exit(1)

    rules = RULES_FILE.read_text(encoding="utf-8")

    prompt = f"""
ВЫПОЛНИ ТОЛЬКО ОДИН ЭТАП ПРОЕКТА.

ЭТАП: {stage['title']}

УТВЕРЖДЁННЫЕ ПРАВИЛА ASPECTEHITUS:
{rules}

ЗАДАНИЕ:
{stage['task']}

ДОПОЛНИТЕЛЬНЫЕ ТРЕБОВАНИЯ:

1. Не переходи к следующим этапам проекта.
2. Учитывай только утверждённые правила.
3. Распредели работу между четырьмя ролями:
   ARCHITECT, DEVELOPER, TESTER, DOCUMENTARIAN.
4. Укажи ожидаемый результат этапа.
5. Укажи конкретные критерии приёмки.
6. Выдели неизвестные данные и риски.
7. Не придумывай сроки и бюджеты.
8. Не объявляй предложенные технологии утверждёнными.
9. Не утверждай, что код или система уже созданы.
10. Ответ должен быть самостоятельным и понятным без остальных этапов.

В конце укажи:
- Что подготовлено в рамках этого этапа.
- Что должен проверить владелец.
- Какие условия необходимы для перехода дальше.
"""

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print(f"\nЭТАП {stage['id']}: {stage['title']}")
    print("Координатор выполняет задание...\n")

    try:
        coordinator = Coordinator()
        answer = coordinator.ask(prompt)

    except RuntimeError as error:
        print(f"Ошибка выполнения: {error}")
        sys.exit(1)

    incomplete = (
        "[Ответ может быть неполным:" in answer
    )

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    document = f"""# {stage['title']}

**Проект:** Aspectehitus OÜ

**Этап:** {stage['id']} из 7

**Дата создания:** {timestamp}

**Статус:** {'ТРЕБУЕТ ПРОВЕРКИ — ответ может быть неполным' if incomplete 
else 'ЧЕРНОВИК — требуется проверка владельца'}

---

{answer}

---

## Контроль

Этот документ является результатом работы локальной языковой модели.

Он не означает, что программирование или тестирование
фактически выполнено.

Перед переходом к следующему этапу результат должен
быть проверен и утверждён владельцем проекта.
"""

    temporary_file = output_file.with_suffix(".tmp")

    temporary_file.write_text(
        document,
        encoding="utf-8"
    )

    temporary_file.replace(output_file)

    print("\nРЕЗУЛЬТАТ СОХРАНЁН:")
    print(output_file)

    if incomplete:
        print("\nВНИМАНИЕ: ответ может быть неполным.")
    else:
        print("\nЧерновик готов к проверке владельцем.")


if __name__ == "__main__":
    main()
