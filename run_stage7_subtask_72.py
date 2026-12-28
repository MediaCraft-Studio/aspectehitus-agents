#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import hashlib
import time
import json
import os
import re
import tempfile
import urllib.request

from pathlib import Path
from datetime import datetime, timezone

import run_stage7_subtask as base

ROOT = Path(__file__).resolve().parent
TASKS_FILE = ROOT / "config" / "stage7_subtasks.json"
RESULTS_DIR = ROOT / "results"
OUTPUT_FILE = RESULTS_DIR / "07-materials-catalog.md"
CHECKPOINT_FILE = RESULTS_DIR / ".07-materials-catalog-progress.json"
REQUEST_TIMEOUT = 900
REQUEST_ATTEMPTS = 2

SECTIONS = [4, 8, 27]
CONTEXT_SIZE = 4096
OUTPUT_TOKENS = 800
SAFETY_RESERVE = 120
MAX_INPUT_TOKENS = 2900
MAX_ATTEMPTS = base.MAX_ATTEMPTS

PARTS = [
    {
        "id": "01",
        "title": "Категории, поиск и фильтры",
        "min_words": 65,
        "required": ["тротуарная плитка", "бордюры", "поиск", "фильтр"],
        "evidence": [
            (8, "Основные категории:"),
            (8, "Тротуарная плитка."),
            (8, "Бордюры."),
            (8, "Поиск."),
            (8, "Фильтры."),
        ],
        "task": """
Разработай план тестирования структуры каталога.

Проверь две подтверждённые категории:
тротуарная плитка и бордюры.

Разработай проверки категорий, поиска, фильтров,
отображения карточек и перехода к подробной информации.

Для каждой проверки укажи действие пользователя
и ожидаемый результат.

Не придумывай дополнительные категории,
конкретные поля фильтрации, сортировку
или параметры поиска, которых нет в Master Spec.

Неопределённые правила обозначай как OPEN.
""",
    },
    {
        "id": "02",
        "title": "Карточки материалов и характеристики",
        "min_words": 70,
        "required": [
            "производитель", "артикул", "толщин",
            "водопоглощ", "характеристик"
        ],
        "evidence": [
            (8, "Производитель."),
            (8, "Длина."),
            (8, "Расход на м²."),
            (8, "Водопоглощение."),
            (8, "Нельзя придумывать отсутствующие характеристики."),
        ],
        "task": """
Разработай план проверки карточки материала.

Проверь идентификацию: производитель, коллекция,
модель, артикул, категория и тип материала.

Проверь геометрию: длина, ширина, толщина, форма,
вес, расход на м², количество в упаковке и вес палеты.

Проверь внешний вид: цвет, поверхность,
обработка краёв и фотографии.

Проверь технические свойства: морозостойкость,
устойчивость к солям, истираемость, прочность,
водопоглощение, противоскользящие свойства
и рекомендуемые области применения.

Обязательно отдельно проверь толщину и водопоглощение.
Эти две характеристики должны быть явно отражены в плане.
Проверь корректное отображение отсутствующих данных.
Нельзя придумывать характеристики.
Не объявляй все поля обязательными без подтверждения.
""",
    },
    {
        "id": "03",
        "title": "Документация, стандарты и фотографии",
        "min_words": 70,
        "required": ["техническ", "dop", "ce", "en 1338", "разреш"],
        "evidence": [
            (8, "Техническая документация производителя."),
            (8, "Declaration of Performance (DoP), если применимо."),
            (8, "CE-документация, если применимо."),
            (8, "EN 1338, EN 1339,"),
            (8, "Фотографии производителей используются только"),
        ],
        "task": """
Разработай план проверки документации и фотографий.

Проверь техническую документацию производителя,
Declaration of Performance (DoP) и CE-документацию,
если они применимы.

Учитывай стандарты EN 1338, EN 1339 и EN 1340
в зависимости от вида продукции.
Не назначай стандарт материалу без подтверждения.

Проверь добавление и открытие документов,
а также соответствие документа выбранной карточке.

Проверь, что фотографии производителей используются
только при наличии соответствующего разрешения.

Учти защиту загружаемых файлов.
Не придумывай обязательные форматы, размеры файлов
или дополнительные требования.
""",
    },
    {
        "id": "04",
        "title": "Сравнение и общий запрос расчёта",
        "min_words": 75,
        "required": ["четыр", "несколько материалов", "общий запрос", "количество", "цен"],
        "evidence": [
            (8, "Публичные цены материалов запрещены."),
            (8, "Материалы не продаются непосредственно через сайт."),
            (8, "Сравнение до четырёх материалов одновременно."),
            (8, "один общий"),
            (8, "Желаемое количество или площадь,"),
        ],
        "task": """
Разработай план тестирования выбора и сравнения материалов.

Проверь добавление материалов в выбранный список,
сравнение максимум четырёх позиций и невозможность
превысить установленный лимит.

Проверь возможность выбрать несколько материалов
и отправить один общий запрос на расчёт.

В запросе должны предусматриваться выбранный материал,
желаемое количество или площадь, если клиент
располагает такими данными, и дополнительный комментарий.

Обязательно проверь отсутствие публичных цен.

Материалы не продаются непосредственно через сайт.
Не добавляй оплату, прямую покупку или автоматический
калькулятор стоимости.
""",
    },
    {
        "id": "05",
        "title": "CMS и сохранность ранее созданных заявок",
        "min_words": 70,
        "required": ["cms", "добавлять", "редактировать", "архив", "заявк"],
        "evidence": [
            (8, "Через CMS уполномоченные сотрудники могут:"),
            (8, "Редактировать характеристики."),
            (8, "Добавлять технические документы."),
            (8, "Переводить карточки в архив."),
            (8, "Удаление материалов не должно приводить"),
        ],
        "task": """
Разработай план проверки управления каталогом через CMS.

Проверь добавление материалов, редактирование
характеристик, загрузку фотографий, добавление
технических документов, скрытие карточек и архивирование.

Проверь, что скрытые и архивированные позиции
не отображаются как обычные доступные материалы каталога.

Особое внимание удели сохранности ранее созданных заявок.
Удаление материалов не должно приводить к потере
информации в существующих заявках.

Не придумывай роли CMS, интерфейс редактора
и механизм хранения истории, если они не описаны.
Неопределённые правила обозначай как OPEN.
""",
    },
    {
        "id": "06",
        "title": "Права доступа, безопасность и GDPR",
        "min_words": 80,
        "required": ["gdpr", "ролев", "api", "персональ", "владелец"],
        "evidence": [
            (27, "Ролевую модель доступа."),
            (27, "Защиту API."),
            (27, "Защиту загружаемых файлов."),
            (27, "Разделение публичных и внутренних данных."),
            (27, "Соблюдать применимые требования GDPR"),
            (27, "Владелец должен иметь возможность"),
        ],
        "task": """
Разработай план проверки безопасности каталога и заявок.

Проверь ролевую модель, авторизацию, безопасное
хранение паролей, отзыв активных сессий,
журналирование действий, защиту API и файлов.

Проверь шифрование резервных копий, ограничения
доступа к персональным данным, разделение публичной
и внутренней информации, политику хранения и удаления.

Проверь, что точные адреса частных объектов,
персональные контакты и внутренние документы
не попадают в публичную часть сайта.

Учитывай GDPR и законодательство Эстонии.
Медицинские диагнозы сотрудников собирать нельзя.
Владелец должен управлять ролями и разрешениями.

Не придумывай названия ролей и сроки хранения данных.
Сформулируй критерии успешной будущей проверки,
риски и вопросы для владельца.
""",
    },
]


def build_prompt(part):
    sentinel = f"[[END_PART_72_{part['id']}]]"
    return f"""
ЧАСТЬ {part['id']} ИЗ 6.
План тестирования каталога материалов Aspectehitus OÜ.

НАЗВАНИЕ:
{part['title']}

ЗАДАНИЕ:
{part['task']}

ПРАВИЛА:
1. Используй Master Spec как источник требований.
2. Не выдумывай функции и характеристики.
3. Недостаточно определённые сведения обозначай OPEN.
4. Дополнительные идеи называй предложениями.
5. Пиши конкретно, без повторов.
6. Не утверждай, что тесты уже выполнены.
7. Указывай действие проверки и ожидаемый результат.
8. Не переходи к другим частям.
9. Ориентировочный объём 100–150 слов.

Последней строкой напиши:
{sentinel}
""".strip()


def build_system_prompt(coordinator, part):
    evidence = [
        {"feature": phrase, "section": section, "search_text": phrase}
        for section, phrase in part["evidence"]
    ]
    return base.build_system_prompt(
        coordinator,
        part["sections"] if "sections" in part else SECTIONS,
        evidence,
    )


def measure_part(coordinator, part):
    system = build_system_prompt(coordinator, part)
    user = build_prompt(part)

    prompt = (
        "<|im_start|>system\n" + system + "<|im_end|>\n"
        "<|im_start|>user\n" + user + "<|im_end|>\n"
        "<|im_start|>assistant\n"
    )
    return base.count_tokens(prompt)


def validate_part(part, answer):
    if not answer or not answer.strip():
        return False, "Пустой ответ."

    if "[Ответ может быть неполным:" in answer:
        return False, "Модель достигла лимита генерации."

    lines = [x.strip() for x in answer.splitlines() if x.strip()]
    sentinel = f"[[END_PART_72_{part['id']}]]"

    if not lines or lines[-1] != sentinel:
        return False, "Нет маркера завершения."

    visible = "\n".join(lines[:-1]).strip()
    words = re.findall(r"\b[\wА-Яа-яЁё-]+\b", visible)

    if len(words) < part["min_words"]:
        return False, f"Недостаточно слов: {len(words)}."

    lower = visible.casefold()
    missing = [x for x in part["required"] if x.casefold() not in lower]

    if missing:
        return False, f"Не отражены обязательные пункты: {missing}"

    return True, visible


def generate_part(coordinator, part):
    prompt = build_prompt(part)
    last_issue = ""

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(
            f"\nЧасть 7.2.{part['id']}: {part['title']} "
            f"— попытка {attempt}/{MAX_ATTEMPTS}",
            flush=True,
        )

        if attempt > 1:
            prompt = build_prompt(part) + (
                "\n\nПОВТОРНАЯ ПОПЫТКА. "
                "Предыдущая проверка выявила проблему: "
                + last_issue
                + ". Обязательно явно раскрой все пропущенные пункты. "
                "Маркер завершения поставь последней строкой."
            )

        answer = coordinator.ask_once(
            prompt,
            spec_sections=SECTIONS,
            max_tokens=OUTPUT_TOKENS,
            save_history=False,
            evidence_requirements=[
                {"feature": q, "section": s, "search_text": q}
                for s, q in part["evidence"]
            ],
        )

        valid, detail = validate_part(part, answer)
        if valid:
            print("  Проверка части: OK", flush=True)
            return detail

        last_issue = detail
        print("  Ответ не принят:", detail, flush=True)

    raise RuntimeError(
        f"Часть {part['id']} не прошла проверку. "
        "Результат не записан."
    )


def render_evidence(part):
    lines = ["### Проверенные основания Master Spec", ""]

    for section, phrase in part["evidence"]:
        item = base.find_evidence(section, phrase)
        lines.append(
            f'- **Раздел {section}** '
            f'«{item["section_title"]}»: «{item["quote"]}»'
        )

    return "\n".join(lines)


def build_document(results):
    body = []

    for index, (part, answer) in enumerate(zip(PARTS, results), 1):
        body.append(
            f"## {index}. {part['title']}\n\n"
            f"{answer}\n\n{render_evidence(part)}"
        )

    timestamp = datetime.now(timezone.utc).isoformat()

    return f"""# 7.2 — Проверка каталога материалов

**Проект:** Aspectehitus OÜ

**Этап:** 7 — Тестирование и подготовка запуска

**Дата создания:** {timestamp}

**Статус:** ПОЛНЫЙ ЧЕРНОВИК — требуется проверка владельца

**Разделы Master Spec:** 4, 8, 27

---

{chr(10).join(body)}

---

## Общий контроль требований

Публичные цены материалов запрещены.
Сравнение ограничено четырьмя материалами одновременно.
Несколько материалов должны поддерживаться в одном общем
запросе на расчёт.

Отсутствующие характеристики нельзя выдумывать.
Фотографии производителей разрешены только при наличии
соответствующего разрешения.

Удаление материалов не должно приводить к потере информации
в ранее созданных заявках.

Медицинские диагнозы сотрудников собирать нельзя.
Точные адреса частных объектов, персональные контакты
и внутренние документы не должны попадать в публичную часть.

## Статус документа

Это план будущего тестирования. Он не подтверждает
фактическое выполнение проверок, отсутствие дефектов
или готовность каталога к публикации.

Открытые вопросы должны быть рассмотрены владельцем.
Итоговый документ требует проверки и утверждения владельцем.
"""


def validate_document(document):
    for index, part in enumerate(PARTS, 1):
        heading = f"## {index}. {part['title']}"
        if heading not in document:
            raise RuntimeError(f"Отсутствует часть: {heading}")

    required = [
        "публичные цены материалов запрещены",
        "сравнение ограничено четырьмя материалами",
        "одном общем",
        "ранее созданных заявках",
        "медицинские диагнозы",
        "gdpr",
        "владельцем",
    ]

    lower = document.casefold()
    missing = [x for x in required if x.casefold() not in lower]

    if missing:
        raise RuntimeError(f"Общая проверка не пройдена: {missing}")

    if "[ответ может быть неполным:" in lower:
        raise RuntimeError("Обнаружен маркер неполного ответа.")


def save_atomically(document):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"Файл уже существует: {OUTPUT_FILE}. Перезапись запрещена."
        )

    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=RESULTS_DIR,
            prefix=".07-materials-catalog-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_name = file.name
            file.write(document)
            file.flush()
            os.fsync(file.fileno())

        os.link(temp_name, OUTPUT_FILE)
        os.unlink(temp_name)
        temp_name = None

    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def find_task_72(obj):
    if isinstance(obj, dict):
        if str(obj.get("id", "")) == "7.2":
            return obj
        for value in obj.values():
            found = find_task_72(value)
            if found:
                return found

    if isinstance(obj, list):
        for value in obj:
            found = find_task_72(value)
            if found:
                return found

    return None



def install_extended_request(coordinator):
    """Переопределяет HTTP-запрос только для генератора 7.2."""

    def request_with_timeout(messages):
        payload = {
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": coordinator.MAX_TOKENS,
            "stream": False,
        }

        request = urllib.request.Request(
            coordinator.API_URL,
            data=json.dumps(
                payload, ensure_ascii=False
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        for attempt in range(1, REQUEST_ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=REQUEST_TIMEOUT,
                ) as response:
                    return json.loads(
                        response.read().decode("utf-8")
                    )

            except urllib.error.HTTPError as error:
                details = error.read().decode(
                    "utf-8", errors="replace"
                )
                raise RuntimeError(
                    f"Ошибка API HTTP {error.code}: {details}"
                ) from error

            except urllib.error.URLError as error:
                reason = getattr(error, "reason", None)
                if isinstance(reason, TimeoutError):
                    timeout_error = reason
                else:
                    raise RuntimeError(
                        f"Нет соединения с AI Server: {error}"
                    ) from error

            except TimeoutError as error:
                timeout_error = error

            if attempt < REQUEST_ATTEMPTS:
                print(
                    f"Тайм-аут запроса. Повтор "
                    f"{attempt + 1}/{REQUEST_ATTEMPTS} через 10 секунд.",
                    flush=True,
                )
                time.sleep(10)
            else:
                raise TimeoutError(
                    f"Qwen не вернул ответ за {REQUEST_TIMEOUT} секунд "
                    f"после {REQUEST_ATTEMPTS} попыток."
                ) from timeout_error

    coordinator._request = request_with_timeout


def spec_fingerprint():
    spec_path = ROOT / "config" / "PROJECT_MASTER_SPEC.md"
    return hashlib.sha256(spec_path.read_bytes()).hexdigest()


def load_progress(fingerprint):
    if not CHECKPOINT_FILE.exists():
        return {}

    try:
        data = json.loads(
            CHECKPOINT_FILE.read_text(encoding="utf-8")
        )

        if data.get("version") != 1:
            print("Старая версия прогресса будет проигнорирована.", flush=True)
            return {}

        if data.get("master_spec_sha256") != fingerprint:
            print(
                "Master Spec изменился. Старый прогресс не используется.",
                flush=True,
            )
            return {}

        parts = data.get("parts", {})
        if not isinstance(parts, dict):
            return {}

        print(
            f"Найден сохранённый прогресс: {len(parts)} частей.",
            flush=True,
        )
        return parts

    except Exception as error:
        print(
            f"Файл прогресса не прочитан: {error}. Начинаем заново.",
            flush=True,
        )
        return {}


def save_progress(parts, fingerprint):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    data = {
        "version": 1,
        "master_spec_sha256": fingerprint,
        "parts": parts,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    temp_name = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=RESULTS_DIR,
            prefix=".07-materials-progress-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_name = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_name, CHECKPOINT_FILE)
        temp_name = None

    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def main():
    parser = argparse.ArgumentParser(
        description="Контролируемый запуск подзадачи 7.2"
    )
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.list:
        for part in PARTS:
            print(f"7.2.{part['id']} — {part['title']}")
        return 0

    if args.task_id != "7.2":
        parser.error("Укажи номер задания 7.2.")

    if not TASKS_FILE.exists():
        raise FileNotFoundError(TASKS_FILE)

    config = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task = find_task_72(config)

    if task is None or task.get("sections") != SECTIONS:
        raise RuntimeError("Конфигурация 7.2 не прошла проверку.")

    status = base.validate_master_spec()
    if not status.get("valid"):
        raise RuntimeError(f"Master Spec не прошёл проверку: {status}")

    if not base.TOKENIZER.exists() or not base.MODEL.exists():
        raise FileNotFoundError("Не найден токенизатор или модель Qwen.")

    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"{OUTPUT_FILE} уже существует. Замена запрещена."
        )

    print("Конфигурация 7.2: OK", flush=True)
    print(f"Master Spec: {status['count']} разделов, ошибок нет.", flush=True)

    coordinator = base.Coordinator()
    install_extended_request(coordinator)

    print("\nПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА КОНТЕКСТА", flush=True)

    for part in PARTS:
        print(
            f"Считаю токены части {part['id']}: {part['title']}...",
            flush=True,
        )
        tokens = measure_part(coordinator, part)
        remaining = CONTEXT_SIZE - tokens - OUTPUT_TOKENS - SAFETY_RESERVE

        print(
            f"  Вход: {tokens}; резерв: {remaining}",
            flush=True,
        )

        if tokens > MAX_INPUT_TOKENS or remaining < 0:
            raise RuntimeError(
                f"Часть {part['id']} превышает допустимый контекст."
            )

    if args.check:
        print("\nВсе шесть частей помещаются в контекст.")
        print("Генерация не запускалась. Файлы результатов не менялись.")
        return 0

    try:
        with urllib.request.urlopen(base.HEALTH_URL, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("AI Server недоступен.")
    except Exception as error:
        raise RuntimeError(f"Нет доступа к AI Server: {error}") from error

    fingerprint = spec_fingerprint()
    progress = load_progress(fingerprint)
    results = []

    print("\nНАЧАЛО ГЕНЕРАЦИИ 7.2", flush=True)
    print(
        f"Тайм-аут одного запроса: {REQUEST_TIMEOUT} секунд.",
        flush=True,
    )
    print(
        f"Максимальный ответ одной части: {OUTPUT_TOKENS} токенов.",
        flush=True,
    )

    for part in PARTS:
        part_id = part["id"]
        cached = progress.get(part_id)

        if isinstance(cached, str) and cached.strip():
            candidate = (
                cached + "\n"
                + f"[[END_PART_72_{part_id}]]"
            )
            valid, detail = validate_part(part, candidate)

            if valid:
                print(
                    f"Часть {part_id}: восстановлена из сохранённого прогресса.",
                    flush=True,
                )
                results.append(detail)
                continue

            print(
                f"Часть {part_id}: сохранённый ответ не прошёл проверку. "
                "Генерируем заново.",
                flush=True,
            )

        answer = generate_part(coordinator, part)
        results.append(answer)

        progress[part_id] = answer
        save_progress(progress, fingerprint)

        print(
            f"Прогресс сохранён: {len(progress)}/{len(PARTS)} частей.",
            flush=True,
        )

    document = build_document(results)
    validate_document(document)
    save_atomically(document)

    if CHECKPOINT_FILE.exists():
        CHECKPOINT_FILE.unlink()

    print("\nГОТОВО:", OUTPUT_FILE, flush=True)
    print("Генератор 7.1 и его результат не изменялись.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
