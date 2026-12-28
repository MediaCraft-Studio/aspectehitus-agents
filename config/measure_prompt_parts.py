import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.coordinator import Coordinator
from agents.master_spec import load_master_spec

TOKENIZER = Path.home() / "AI/llama.cpp/build/bin/llama-tokenize"
MODEL = Path.home() / "AI/models/Qwen3.5-4B-Q4_K_M.gguf"

stages = json.loads(
    (ROOT / "config/stages.json").read_text(encoding="utf-8")
)
rules = (ROOT / "config/project_rules.md").read_text(encoding="utf-8")

stage = next(item for item in stages if item["id"] == 7)
sections = [4, 8, 9, 10, 11, 12, 27, 28, 29, 30, 32]

coordinator = Coordinator()

master = load_master_spec(sections)

instructions = f"""
ВЫПОЛНИ ТОЛЬКО ОДИН ЭТАП ПРОЕКТА.

ЭТАП: {stage['title']}

ЗАДАНИЕ:
{stage['task']}

ДОПОЛНИТЕЛЬНЫЕ ТРЕБОВАНИЯ:

1. Распредели задачи между ARCHITECT, DEVELOPER,
   TESTER и DOCUMENTARIAN.
2. Укажи результаты и критерии приёмки.
3. Выдели неизвестные данные и риски.
4. Не придумывай сроки и бюджеты.
5. Не утверждай, что работа фактически выполнена.
6. В конце укажи, что должен проверить владелец.
"""

user_content = f"""
УТВЕРЖДЁННЫЕ ПРАВИЛА ASPECTEHITUS:

{rules}

ЗАДАНИЕ:
{instructions}
"""

system_content = coordinator.SYSTEM_PROMPT + "\n\n" + master

full_prompt = (
    "<|im_start|>system\n"
    + system_content
    + "<|im_end|>\n"
    + "<|im_start|>user\n"
    + user_content
    + "<|im_end|>\n"
    + "<|im_start|>assistant\n"
)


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
    return len(ast.literal_eval(result.stdout.strip()))


parts = [
    ("Старый системный промпт", coordinator.SYSTEM_PROMPT),
    ("Выбранные разделы Master Spec", master),
    ("Сокращённые правила проекта", rules),
    ("Задание и инструкции этапа 7", instructions),
    ("Полное сообщение пользователя", user_content),
    ("Полный вход с ChatML", full_prompt),
]

print("АНАЛИЗ СОСТАВА ЗАПРОСА — ЭТАП 7")
print("-" * 65)

for title, content in parts:
    tokens = count_tokens(content)
    print(f"{title:42} {tokens:6} токенов")

print("-" * 65)
print("Контекст сервера: 4096 токенов")
print("Максимальная генерация: 350 токенов")
