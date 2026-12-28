import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

from agents.master_spec import MASTER_SPEC_FILE

TOKENIZER = Path.home() / "AI/llama.cpp/build/bin/llama-tokenize"
MODEL = Path.home() / "AI/models/Qwen3.5-4B-Q4_K_M.gguf"

SECTION_IDS = [4, 8, 9, 10, 11, 12, 27, 28, 29, 30, 32]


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


text = MASTER_SPEC_FILE.read_text(encoding="utf-8")

pattern = re.compile(r"(?m)^# (\d+)\.\s+(.+?)\s*$")
matches = list(pattern.finditer(text))

sections = {}

for index, match in enumerate(matches):
    number = int(match.group(1))

    end = (
        matches[index + 1].start()
        if index + 1 < len(matches)
        else len(text)
    )

    sections[number] = {
        "title": match.group(2),
        "content": text[match.start():end].strip(),
    }


print("ПОРАЗДЕЛЬНЫЙ ПОДСЧЁТ ТОКЕНОВ")
print("=" * 75)

total = 0

for number in SECTION_IDS:
    if number not in sections:
        raise ValueError(f"Не найден раздел {number}")

    section = sections[number]
    tokens = count_tokens(section["content"])
    total += tokens

    print(
        f"{number:02d}. {section['title'][:43]:43} "
        f"{tokens:5d} токенов"
    )

print("=" * 75)
print(f"Сумма отдельных разделов: {total} токенов")

print("\nДОПОЛНИТЕЛЬНО:")

header_tokens = count_tokens(
    "# КОНТЕКСТ ИЗ MASTER PROJECT SPECIFICATION\n"
    "Используй выбранные разделы как источник требований проекта."
)

print(f"Короткая вводная загрузчика: {header_tokens} токенов")
