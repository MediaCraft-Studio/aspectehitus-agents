import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.master_spec import load_master_spec

TOKENIZER = Path.home() / "AI/llama.cpp/build/bin/llama-tokenize"
MODEL = Path.home() / "AI/models/Qwen3.5-4B-Q4_K_M.gguf"

TASKS_FILE = ROOT / "config/stage7_subtasks.json"

CONTEXT_SIZE = 4096
OUTPUT_RESERVE = 700
SAFE_INPUT_LIMIT = 3000

SYSTEM_PROMPT = """
Ты — Главный координатор цифровой экосистемы Aspectehitus OÜ.

Работай на русском языке.

Главный источник требований — предоставленные разделы
MASTER PROJECT SPECIFICATION.

Не изменяй утверждённые требования.
Не выдумывай факты, цены, сроки, бюджеты и характеристики.
Отличай утверждённые решения от предложений и открытых вопросов.
Не заявляй, что программирование или тестирование выполнено,
если фактическое выполнение не подтверждено.
Окончательное утверждение решений принадлежит владельцу.

Распределяй проектные задачи между ролями:
ARCHITECT, DEVELOPER, TESTER, DOCUMENTARIAN.

Подготовь конкретный, самостоятельный и проверяемый результат.
""".strip()


def count_tokens(content):
    result = subprocess.run(
        [
            str(TOKENIZER),
            "-m", str(MODEL),
            "--stdin",
            "--ids",
        ],
        input=content,
        text=True,
        capture_output=True,
        check=True,
        timeout=180,
    )

    try:
        ids = ast.literal_eval(result.stdout.strip())
    except (ValueError, SyntaxError) as error:
        raise RuntimeError(
            f"Не удалось прочитать токены: {result.stdout[:300]}"
        ) from error

    if not isinstance(ids, list):
        raise RuntimeError("Токенизатор вернул неожиданный формат.")

    return len(ids)


def main():
    for path in (TOKENIZER, MODEL, TASKS_FILE):
        if not path.exists():
            raise FileNotFoundError(f"Не найден файл: {path}")

    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))

    print("ИЗМЕРЕНИЕ ШЕСТИ ПОДЗАДАЧ")
    print(f"Контекст: {CONTEXT_SIZE} токенов")
    print(f"Резерв ответа: {OUTPUT_RESERVE} токенов")
    print(f"Безопасный предел входа: {SAFE_INPUT_LIMIT} токенов")
    print("=" * 90)

    all_ok = True

    for task in tasks:
        master_context = load_master_spec(task["sections"])

        user_content = f"""
ПОДЗАДАЧА: {task['id']} — {task['title']}

ЗАДАНИЕ:
{task['task']}

ТРЕБОВАНИЯ К РЕЗУЛЬТАТУ:

1. Опиши понимание задачи и её границы.
2. Распредели задачи между четырьмя ролями.
3. Укажи конкретные результаты работы.
4. Укажи проверяемые критерии приёмки.
5. Перечисли риски и недостающие данные.
6. Отделяй предложения от утверждённых решений.
7. Укажи, что должен проверить и утвердить владелец.
8. Не переходи к другим подзадачам.
""".strip()

        system_content = SYSTEM_PROMPT + "\n\n" + master_context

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
        slack = CONTEXT_SIZE - tokens - OUTPUT_RESERVE

        ok = tokens <= SAFE_INPUT_LIMIT and slack >= 0

        if not ok:
            all_ok = False

        status = "OK" if ok else "НУЖНО СОКРАТИТЬ"

        print(f"\n{task['id']} — {task['title']}")
        print(f"  Разделы Master Spec: {task['sections']}")
        print(f"  Вход: {tokens} токенов")
        print(f"  Место после резерва ответа: {slack} токенов")
        print(f"  Статус: {status}")

    print("\n" + "=" * 90)
    print(
        "ИТОГ:",
        "Все подзадачи помещаются в безопасный предел."
        if all_ok
        else "Некоторые подзадачи требуют дополнительного разделения."
    )


if __name__ == "__main__":
    main()
