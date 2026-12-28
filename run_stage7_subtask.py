import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.coordinator import Coordinator
from agents.master_spec import (
    build_evidence_context,
    find_evidence,
    load_master_spec,
    validate_master_spec,
)

TASKS_FILE = ROOT / "config" / "stage7_subtasks.json"
RESULTS_DIR = ROOT / "results"
OUTPUT_FILE = RESULTS_DIR / "07-public-pages.md"

TOKENIZER = Path.home() / "AI/llama.cpp/build/bin/llama-tokenize"
MODEL = Path.home() / "AI/models/Qwen3.5-4B-Q4_K_M.gguf"

HEALTH_URL = "http://127.0.0.1:9931/health"

CONTEXT_SIZE = 4096
OUTPUT_TOKENS = 1100
SAFETY_RESERVE = 120
MAX_INPUT_TOKENS = 2800
MAX_ATTEMPTS = 2


PARTS = [
    {
        "id": "01",
        "title": "Цель, границы и перечень публичных страниц",
        "sections": [4, 5],
        "evidence": [
            {"feature": "Состав первой версии сайта", "section": 4, "search_text": "В первую версию входят:"},
            {"feature": "Исключения первой версии", "section": 4, "search_text": "В первую версию НЕ входят:"},
            {"feature": "Основное меню", "section": 5, "search_text": "Основное меню:"},
            {"feature": "Выпадающее меню услуг", "section": 5, "search_text": "Раздел «Услуги» должен иметь выпадающее меню."},
            {"feature": "Отдельные страницы услуг", "section": 5, "search_text": "Каждая услуга получает отдельную страницу."},
        ],
        "min_words": 55,
        "required": ["границ", "страниц"],
        "task": """
Опиши цель и границы тестирования публичной части сайта.

Перечисли страницы сайта, указанные в Master Spec.
Для каждой страницы укажи, что именно проверяется
и какой результат ожидается.

Проверь согласованность структуры страниц и навигации.
Не придумывай дополнительные страницы, элементы меню,
способы навигации или функции, которых нет в спецификации.
Обязательно проверь наличие выпадающего меню раздела «Услуги».


ВАЖНО: 12 пунктов раздела 4 — это состав первой версии,
а не 12 публичных страниц. Публичные разделы перечислены
в основном меню раздела 5. CMS, административная панель
и управление заявками являются функциями, а не публичными страницами.
""",
    },
    {
        "id": "02",
        "title": "Мультиязычность и переключение языков",
        "sections": [5, 6],
        "evidence": [
            {"feature": "Русский язык", "section": 6, "search_text": "RU — русский."},
            {"feature": "Эстонский язык", "section": 6, "search_text": "ET — эстонский."},
            {"feature": "Английский язык", "section": 6, "search_text": "EN — английский."},
            {"feature": "Язык по умолчанию", "section": 6, "search_text": "Язык по умолчанию: русский."},
            {"feature": "Переключение языка", "section": 6, "search_text": "Пользователь может самостоятельно менять язык."},
            {"feature": "Утверждение переводов", "section": 6, "search_text": "Владелец проверяет и утверждает переводы"},
            {"feature": "Проверка перед публикацией", "section": 6, "search_text": "Нельзя автоматически публиковать"},
        ],
        "min_words": 55,
        "required": ["ru", "et", "en"],
        "task": """
Разработай план проверки мультиязычности сайта.

Проверь русскую, эстонскую и английскую версии:
полноту перевода, единообразие содержания,
корректность отображения текстов и переключение языка.

Русский язык является языком по умолчанию.
Проверь, что языковая версия не приводит к потере
содержания или нарушению структуры страниц.

Не выдумывай механизмы перевода и URL, которых нет в требованиях.


ВАЖНО: право проверки и утверждения переводов
принадлежит владельцу. Не заменяй владельца администратором
или другой ролью.
""",
    },
    {
        "id": "03",
        "title": "Адаптивность и визуальное отображение",
        "sections": [4, 5, 7],
        "evidence": [
            {"feature": "Верхняя навигация", "section": 5, "search_text": "Фиксированная верхняя навигация."},
            {"feature": "Фотографический экран", "section": 5, "search_text": "Главный фотографический экран."},
            {"feature": "Появление элементов", "section": 5, "search_text": "Предусмотреть плавное появление элементов."},
            {"feature": "Адаптивность", "section": 5, "search_text": "Дизайн должен быть адаптивным."},
            {"feature": "Отображение на компьютерах, планшетах и смартфонах", "section": 7, "search_text": "на компьютерах, планшетах и смартфонах."},
            {"feature": "Типографика", "section": 7, "search_text": "Качественная типографика."},
            {"feature": "Фотографии", "section": 7, "search_text": "Крупные фотографии."},
            {"feature": "Геометрия блоков", "section": 7, "search_text": "Чёткая геометрия блоков."},
            {"feature": "Навигация", "section": 7, "search_text": "Современная навигация."},
            {"feature": "Анимация", "section": 7, "search_text": "Сдержанная анимация."},
            {"feature": "Утверждение дизайна", "section": 7, "search_text": "Владелец утверждает финальный дизайн."},
        ],
        "min_words": 55,
        "required": ["компьютер", "планшет", "смартфон"],
        "task": """
Разработай план проверки адаптивности и визуального отображения.

Проверь сайт на компьютере, планшете и смартфоне.
Учитывай утверждённое визуальное направление,
структуру блоков, фотографии, заголовки и кнопки действий.

Проверь читаемость, расположение и доступность
основных элементов на разных размерах экранов.

Не выдумывай точные контрольные разрешения,
анимации, эффекты, Mobile First или иные
неподтверждённые дизайнерские решения.


ВАЖНО: не придумывай конкретные разрешения экранов,
модели устройств и требования к производительности анимации.
Любые дополнительные методики помечай как предложения,
а не как требования Master Spec.
""",
    },
    {
        "id": "04",
        "title": "Содержание сайта и поисковая оптимизация",
        "sections": [1, 2, 5, 6],
        "evidence": [
            {"feature": "Укладка плитки", "section": 2, "search_text": "Укладка тротуарной плитки."},
            {"feature": "Установка бордюров", "section": 2, "search_text": "2. Установка бордюров."},
            {"feature": "Цены материалов", "section": 2, "search_text": "Цены материалов публично не показываются."},
            {"feature": "Цены услуг", "section": 2, "search_text": "Для услуг допускаются ориентировочные цены"},
            {"feature": "SEO-метаданные при переводе", "section": 6, "search_text": "SEO-метаданные."},
        ],
        "min_words": 55,
        "required": ["seo", "услуг"],
        "task": """
Разработай план проверки содержания публичных страниц
и поисковой оптимизации.

Проверь названия услуг, их приоритеты,
достоверность сведений о компании и соответствие
содержания утверждённой структуре сайта.

Отдельно проверь отсутствие неподтверждённых
достижений, гарантий и характеристик.

Учитывай правило публичных цен:
ориентировочные цены услуг могут быть разрешены,
публичные цены материалов показывать нельзя.

SEO проверяй только в пределах подтверждённого требования
сохранять SEO-метаданные при переводе.
Не представляй техническое SEO, позиции в поиске
или результаты продвижения как утверждённые требования.


ВАЖНО: не утверждай, что для материалов разрешены
только определённые кнопки. Требование состоит в отсутствии
публичных цен материалов и предложении материалов через запрос расчёта.
""",
    },
    {
        "id": "05",
        "title": "Ответственность ролей и документирование дефектов",
        "sections": [4, 5, 6, 7],
        "min_words": 65,
        "required": [
            "ARCHITECT",
            "DEVELOPER",
            "TESTER",
            "DOCUMENTARIAN",
        ],
        "task": """
Распредели ответственность при тестировании публичных страниц
между четырьмя ролями:

ARCHITECT,
DEVELOPER,
TESTER,
DOCUMENTARIAN.

Для каждой роли укажи конкретные обязанности,
результаты и границы ответственности.

Опиши, как фиксировать найденные дефекты,
как указывать шаги воспроизведения,
ожидаемый и фактический результат,
а также как передавать дефект на исправление
и повторную проверку.

Не утверждай, что эти проверки уже выполнены.


ВАЖНО: распределение четырёх ролей — предложенная рабочая
процедура, а не подтверждённая структура должностей.
Не выдумывай название или наличие системы учёта дефектов.
""",
    },
    {
        "id": "06",
        "title": "Критерии приёмки, риски и решения владельца",
        "sections": [4, 5, 6, 7],
        "evidence": [
            {"feature": "Границы первой версии", "section": 4, "search_text": "В первую версию НЕ входят:"},
            {"feature": "Выпадающее меню услуг", "section": 5, "search_text": "Раздел «Услуги» должен иметь выпадающее меню."},
            {"feature": "Утверждение переводов", "section": 6, "search_text": "Владелец проверяет и утверждает переводы"},
            {"feature": "Проверка переводов перед публикацией", "section": 6, "search_text": "Нельзя автоматически публиковать"},
            {"feature": "Утверждение дизайна", "section": 7, "search_text": "Владелец утверждает финальный дизайн."},
            {"feature": "Адаптивность", "section": 5, "search_text": "Дизайн должен быть адаптивным."},
        ],
        "min_words": 65,
        "required": ["критерии приёмки", "риски", "владелец"],
        "task": """
Составь проверяемые критерии приёмки публичной части сайта.

Укажи условия, при которых проверка может считаться успешной,
какие дефекты необходимо исправить до публикации,
какие риски и открытые вопросы требуют внимания.

Отдельно перечисли решения и материалы,
которые должен проверить или утвердить владелец.

Различай критерии будущей проверки и фактически полученные
результаты. Не объявляй сайт готовым к публикации.


ВАЖНО: не называй все 12 пунктов первой версии публичными страницами.
Временные фотографии разрешены и не являются автоматическим
препятствием для публикации. Не искажающие реальные результаты
работ изображения обязательны.
""",
    },
]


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
        token_ids = ast.literal_eval(result.stdout.strip())
    except (ValueError, SyntaxError) as error:
        raise RuntimeError(
            "Не удалось прочитать результат токенизатора."
        ) from error

    if not isinstance(token_ids, list):
        raise RuntimeError("Неожиданный формат результата токенизатора.")

    return len(token_ids)


def build_prompt(part):
    sentinel = f"[[END_PART_{part['id']}]]"

    return f"""
ЧАСТЬ {part['id']} ИЗ 6.
Документ: план тестирования публичных страниц Aspectehitus OÜ.

НАЗВАНИЕ ЧАСТИ:
{part['title']}

ЗАДАНИЕ:
{part['task']}

ОБЯЗАТЕЛЬНЫЕ ПРАВИЛА:

1. Используй переданные разделы Master Spec.
2. Не выдумывай утверждённые функции и характеристики.
3. Если информации недостаточно, укажи это прямо.
4. Дополнительные идеи помечай как предложения владельцу.
5. Пиши конкретно, без повторения общих фраз.
6. Не утверждай, что тесты уже выполнены.
7. Подготовь законченную часть документа.
8. Не переходи к содержанию других частей.

9. Пиши компактно: ориентировочно 100–150 слов.
   Не повторяй одно требование разными словами.

В конце ответа на отдельной последней строке обязательно напиши:
{sentinel}

После этой строки не добавляй никакого текста.
""".strip()


def build_system_prompt(coordinator, sections, evidence_requirements=None):
    system = (
        coordinator.COMPACT_SYSTEM_PROMPT
        + "\n\n"
        + coordinator.QUALITY_RULES
        + "\n\n"
        + load_master_spec(sections)
    )

    if evidence_requirements:
        system += "\n\n" + build_evidence_context(evidence_requirements)

    return system


def measure_part(coordinator, part):
    system = build_system_prompt(
        coordinator,
        part["sections"],
        part.get("evidence"),
    )
    user = build_prompt(part)

    chat_prompt = (
        "<|im_start|>system\n"
        + system
        + "<|im_end|>\n"
        + "<|im_start|>user\n"
        + user
        + "<|im_end|>\n"
        + "<|im_start|>assistant\n"
    )

    return count_tokens(chat_prompt)


def validate_part(part, answer):
    if not answer or not answer.strip():
        return False, "Пустой ответ."

    if "[Ответ может быть неполным:" in answer:
        return False, "Модель достигла лимита генерации."

    lines = [line.strip() for line in answer.splitlines() if line.strip()]
    sentinel = f"[[END_PART_{part['id']}]]"

    if not lines or lines[-1] != sentinel:
        return False, "Отсутствует правильный маркер завершения."

    visible = "\n".join(lines[:-1]).strip()
    words = re.findall(r"\b[\wА-Яа-яЁё-]+\b", visible)

    if len(words) < part["min_words"]:
        return False, (
            f"Недостаточный объём: {len(words)} слов, "
            f"требуется не менее {part['min_words']}."
        )

    lower = visible.casefold()

    missing = [
        term for term in part["required"]
        if term.casefold() not in lower
    ]

    if missing:
        return False, f"Не отражены обязательные пункты: {missing}"

    return True, visible


def generate_part(coordinator, part):
    prompt = build_prompt(part)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(
            f"\nЧасть {part['id']}/6: {part['title']}"
            f" — попытка {attempt}/{MAX_ATTEMPTS}"
        )

        retry_prompt = prompt

        if attempt > 1:
            retry_prompt += """

ПОВТОРНАЯ ПОПЫТКА:
Предыдущий ответ не прошёл проверку завершённости.
Подготовь компактный, но законченный ответ.
Не пропускай обязательные пункты.
Обязательно поставь маркер завершения последней строкой.
"""

        answer = coordinator.ask_once(
            retry_prompt,
            spec_sections=part["sections"],
            max_tokens=OUTPUT_TOKENS,
            save_history=False,
            evidence_requirements=part.get("evidence") or None,
        )

        valid, detail = validate_part(part, answer)

        if valid:
            print("  Проверка части: OK")
            return detail

        print("  Ответ не принят:", detail)

    raise RuntimeError(
        f"Часть {part['id']} не прошла проверку после "
        f"{MAX_ATTEMPTS} попыток. Основной документ не изменён."
    )


def render_part_evidence(part):
    requirements = part.get("evidence") or []

    if not requirements:
        return """### Статус источников

Распределение обязанностей между ARCHITECT, DEVELOPER,
TESTER и DOCUMENTARIAN является предлагаемой рабочей
процедурой. Оно не представлено как утверждённая
структура должностей или прямое требование Master Spec.
"""

    lines = ["### Проверенные основания Master Spec", ""]

    for requirement in requirements:
        item = find_evidence(
            requirement["section"],
            requirement["search_text"],
        )
        lines.append(
            f'- **{requirement["feature"]}** — '
            f'раздел {item["section"]} '
            f'«{item["section_title"]}»: '
            f'«{item["quote"]}»'
        )

    return "\n".join(lines)


def build_document(results):
    if len(results) != len(PARTS):
        raise RuntimeError(
            f"Ожидалось {len(PARTS)} частей, получено {len(results)}."
        )

    timestamp = datetime.now(timezone.utc).isoformat()
    body = []

    for index, (part, answer) in enumerate(
        zip(PARTS, results),
        start=1,
    ):
        evidence = render_part_evidence(part)
        body.append(
            f"## {index}. {part['title']}\n\n"
            f"{answer}\n\n{evidence}"
        )

    combined = "\n\n---\n\n".join(body)

    document = f"""# 7.1 — Проверка публичных страниц

**Проект:** Aspectehitus OÜ

**Этап:** 7 — Тестирование и подготовка запуска

**Дата создания:** {timestamp}

**Статус:** ПОЛНЫЙ ЧЕРНОВИК — требуется проверка владельца

**Разделы Master Spec:** 1, 2, 4, 5, 6, 7

**Проверка источников:** цитаты извлекаются программно
из Master Spec; модель не формирует их самостоятельно.

---

{combined}

---

## Контроль документа

Документ является планом тестирования, созданным локальной языковой моделью.

Он не подтверждает фактическое выполнение тестов,
готовность сайта или разрешение на публикацию.

Результат должен проверить и утвердить владелец проекта.
"""

    return document

def validate_document(document):
    required_headings = [
        f"## {index}. {part['title']}"
        for index, part in enumerate(PARTS, start=1)
    ]

    missing_headings = [
        heading for heading in required_headings
        if heading not in document
    ]

    if missing_headings:
        raise RuntimeError(
            f"В итоговом документе отсутствуют части: {missing_headings}"
        )

    lower = document.casefold()

    required_global = [
        "architect",
        "developer",
        "tester",
        "documentarian",
        "критерии приёмки",
        "риски",
        "владелец",
    ]

    missing = [
        term for term in required_global
        if term not in lower
    ]

    if missing:
        raise RuntimeError(
            f"Итоговый документ не прошёл общую проверку: {missing}"
        )

    if "[ответ может быть неполным:" in lower:
        raise RuntimeError(
            "В итоговом документе обнаружен маркер неполного ответа."
        )


def save_atomically(document):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    temp_name = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=RESULTS_DIR,
            prefix=".07-public-pages-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_name = file.name
            file.write(document)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_name, OUTPUT_FILE)
        temp_name = None

    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def main():
    parser = argparse.ArgumentParser(
        description="Контролируемая генерация документа 7.1"
    )

    parser.add_argument(
        "task_id",
        nargs="?",
        help="Номер подзадачи: 7.1",
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="Показать подзадачи",
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Проверить структуру и размер запросов без генерации",
    )

    args = parser.parse_args()

    if args.list:
        for part in PARTS:
            print(f"7.1.{part['id']} — {part['title']}")
        return 0

    if args.task_id != "7.1":
        parser.error("Этот контролируемый запускатель сейчас настроен для 7.1.")

    if not TASKS_FILE.exists():
        raise FileNotFoundError(f"Не найден файл: {TASKS_FILE}")

    status = validate_master_spec()

    if not status["valid"]:
        raise RuntimeError(
            f"Master Spec не прошёл проверку: {status}"
        )

    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))

    if not any(item["id"] == "7.1" for item in tasks):
        raise RuntimeError("Подзадача 7.1 отсутствует в конфигурации.")

    if not TOKENIZER.exists() or not MODEL.exists():
        raise FileNotFoundError(
            "Не найден токенизатор или файл модели Qwen."
        )

    coordinator = Coordinator()

    print("ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА ШЕСТИ ЧАСТЕЙ")
    print(f"Контекст: {CONTEXT_SIZE}")
    print(f"Лимит ответа на часть: {OUTPUT_TOKENS}")
    print()

    for part in PARTS:
        tokens = measure_part(coordinator, part)
        remaining = CONTEXT_SIZE - tokens - OUTPUT_TOKENS - SAFETY_RESERVE

        print(
            f"{part['id']}. {part['title']}\n"
            f"   Вход: {tokens} токенов\n"
            f"   Резерв после ответа: {remaining} токенов"
        )

        if tokens > MAX_INPUT_TOKENS or remaining < 0:
            raise RuntimeError(
                f"Часть {part['id']} превышает допустимый контекст."
            )

    if args.check:
        print("\nВсе части помещаются в контекст.")
        print("Генерация не запускалась.")
        return 0

    if not OUTPUT_FILE.exists():
        raise RuntimeError(
            "Исходный файл 07-public-pages.md не найден. "
            "Автоматическая замена отменена."
        )

    old_document = OUTPUT_FILE.read_text(encoding="utf-8")

    if (
        "Ответ может быть неполным" not in old_document
        and "ТРЕБУЕТ ПРОВЕРКИ" not in old_document
    ):
        raise RuntimeError(
            "Существующий документ не помечен как неполный. "
            "Автоматическая замена отменена."
        )

    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("AI-сервер недоступен.")
    except Exception as error:
        raise RuntimeError(
            f"Не удалось подключиться к AI-серверу: {error}"
        ) from error

    results = []

    print("\nНАЧИНАЕМ ПОДГОТОВКУ ПОЛНОГО ДОКУМЕНТА 7.1")

    for part in PARTS:
        results.append(generate_part(coordinator, part))

    document = build_document(results)

    print("\n=== Финальная проверка документа ===")
    validate_document(document)

    print("Все шесть частей присутствуют.")
    print("Обязательные роли присутствуют.")
    print("Критерии приёмки и риски присутствуют.")
    print("Маркер неполного ответа отсутствует.")

    # Заменяем существующий документ только после всех проверок.
    save_atomically(document)

    print("\nСУЩЕСТВУЮЩИЙ ДОКУМЕНТ УСПЕШНО ОБНОВЛЁН:")
    print(OUTPUT_FILE)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, ValueError, FileNotFoundError) as error:
        print("\nОШИБКА:", error)
        print("Существующий документ не был заменён.")
        sys.exit(1)
