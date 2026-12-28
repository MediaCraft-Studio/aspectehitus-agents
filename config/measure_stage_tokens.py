import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.coordinator import Coordinator
from agents.master_spec import load_master_spec

TOKENIZER = Path.home() / "AI/llama.cpp/build/bin/llama-tokenize"
MODEL = Path.home() / "AI/models/Qwen3.5-4B-Q4_K_M.gguf"

STAGES_FILE = ROOT / "config/stages.json"
MAPPING_FILE = ROOT / "config/stage_spec_sections.json"
RULES_FILE = ROOT / "config/project_rules.md"

CONTEXT_SIZE = 4096
MAX_OUTPUT = Coordinator.MAX_TOKENS
SAFE_LIMIT = 3000


def count_tokens(prompt):
    command = [
        str(TOKENIZER),
        "-m", str(MODEL),
        "--stdin",
        "--ids",
    ]

    result = subprocess.run(
        command,
        input=prompt,
        text=True,
        capture_output=True,
        check=True,
        timeout=180,
    )

    try:
        token_ids = ast.literal_eval(result.stdout.strip())
    except (ValueError, SyntaxError) as error:
        raise RuntimeError(
            "Не удалось прочитать список токенов.\n"
            f"Вывод: {result.stdout[:500]}\n"
            f"Ошибка: {result.stderr[:500]}"
        ) from error

    if not isinstance(token_ids, list):
        raise RuntimeError("Токенизатор вернул неожиданный формат.")

    return len(token_ids)


def build_user_prompt(stage, rules):
    return f"""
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


def main():
    for path in (TOKENIZER, MODEL, STAGES_FILE, MAPPING_FILE, RULES_FILE):
        if not path.exists():
            raise FileNotFoundError(f"Не найден файл: {path}")

    stages = json.loads(STAGES_FILE.read_text(encoding="utf-8"))
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    rules = RULES_FILE.read_text(encoding="utf-8")

    coordinator = Coordinator()

    print("ИЗМЕРЕНИЕ КОНТЕКСТА QWEN")
    print(f"Контекст: {CONTEXT_SIZE} токенов")
    print(f"Максимальный ответ: {MAX_OUTPUT} токенов")
    print(f"Безопасный предел входа: {SAFE_LIMIT} токенов")
    print("-" * 100)

    for stage in stages:
        stage_id = str(stage["id"])
        section_ids = mapping[stage_id]

        system_content = (
            coordinator.SYSTEM_PROMPT
            + "\n\n"
            + load_master_spec(section_ids)
        )

        user_content = build_user_prompt(stage, rules)

        # Приближаем формат сообщений Qwen ChatML.
        chat_prompt = (
            "<|im_start|>system\n"
            + system_content
            + "<|im_end|>\n"
            + "<|im_start|>user\n"
            + user_content
            + "<|im_end|>\n"
            + "<|im_start|>assistant\n"
        )

        tokens = count_tokens(chat_prompt)

        initial_slack = CONTEXT_SIZE - tokens - MAX_OUTPUT

        # Запас на предыдущий фрагмент, инструкцию продолжения
        # и ещё один ответ максимальной длины.
        continuation_slack = (
            CONTEXT_SIZE
            - tokens
            - MAX_OUTPUT
            - 100
            - MAX_OUTPUT
        )

        status = (
            "OK"
            if tokens <= SAFE_LIMIT and continuation_slack >= 0
            else "НУЖНО СОКРАТИТЬ ИЛИ РАЗБИТЬ"
        )

        print(
            f"Этап {stage_id}: {stage['title']}\n"
            f"  Разделы Master Spec: {section_ids}\n"
            f"  Вход: {tokens} токенов\n"
            f"  Запас после первого ответа: {initial_slack}\n"
            f"  Запас для продолжения: {continuation_slack}\n"
            f"  Статус: {status}"
        )
        print("-" * 100)


if __name__ == "__main__":
    main()
