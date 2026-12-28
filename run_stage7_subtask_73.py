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
OUTPUT_FILE = RESULTS_DIR / "07-portfolio.md"
CHECKPOINT_FILE = RESULTS_DIR / ".07-portfolio-progress.json"
REQUEST_TIMEOUT = 900
REQUEST_ATTEMPTS = 2

SECTIONS = [4, 10, 27]
CONTEXT_SIZE = 4096
OUTPUT_TOKENS = 1000
SAFETY_RESERVE = 120
MAX_INPUT_TOKENS = 2900
MAX_ATTEMPTS = base.MAX_ATTEMPTS

PARTS = [
    {
        "id": "01",
        "title": "Страницы проектов и структура портфолио",
        "min_words": 65,
        "required": ["портфолио", "страниц", "проект", "одобренные материалы"],
        "evidence": [
            (4, "4. Портфолио."),
            (10, "Каждый опубликованный проект может содержать:"),
            (10, "Тип выполненной работы."),
            (10, "Описание."),
        ],
        "task": """
Разработай план проверки страниц проектов и структуры портфолио.

Проверь открытие опубликованных проектов, отображение
информации о выполненной работе и переходы между страницами.

Учитывай, что проект может содержать тип выполненной работы,
город, описание, использованные материалы, площадь,
если она известна, и фотографии до, во время и после работ.

Проверь корректное отображение имеющихся сведений
и отсутствие выдуманных фактов.

Не считай все поля обязательными: в Master Spec указано,
что проект может содержать перечисленные сведения.
Не требуй заполнения каждого поля.

Не смешивай отсутствие фактических данных с расширением
структуры CMS: правила добавления новых полей отдельно
не определены и должны обозначаться как OPEN.

Проверь, что публично отображаются только одобренные материалы.
Не утверждай, что тестирование уже выполнено.
Неопределённые правила обозначай как OPEN.
""",
    },
    {
        "id": "02",
        "title": "Категории, города и фильтрация",
        "min_words": 65,
        "required": ["городу", "виду услуг", "типу объекта", "фильтр"],
        "evidence": [
            (10, "Фильтрация:"),
            (10, "По виду услуг."),
            (10, "По городу."),
            (10, "По типу объекта."),
        ],
        "task": """
Разработай план проверки фильтрации портфолио.

Проверь фильтрацию опубликованных проектов:
по виду услуг, городу и типу объекта.

Для каждой проверки укажи действие пользователя
и ожидаемый результат.

Проверь сочетание фильтров, если такая возможность
предусмотрена реализацией, и корректное отображение
результатов при отсутствии совпадений.

Не придумывай дополнительные категории, названия городов,
значения фильтров, сортировку или правила поиска,
которых нет в Master Spec.

Неопределённое поведение обозначай как OPEN.
""",
    },
    {
        "id": "03",
        "title": "Фотографии до, во время и после работ",
        "min_words": 70,
        "required": ["до начала работ", "процесса", "после завершения", "объект"],
        "evidence": [
            (10, "Фотографии до начала работ."),
            (10, "Фотографии процесса."),
            (10, "Фотографии после завершения."),
            (10, "Фотографии сохраняются с привязкой"),
        ],
        "task": """
Разработай план проверки фотографий проектов.

Проверь наличие и корректное отображение фотографий
до начала работ, процесса и после завершения работ.

Проверь связь фотографий с соответствующим объектом
и автором загрузки, если такая информация доступна.

Проверь, что фотографии относятся к правильному проекту,
не перепутаны между объектами и отображаются в правильном
контексте портфолио.

Учитывай дополнительные материалы объектов и фотографии
техники, если они используются в архиве.

Не требуй обязательного наличия всех трёх групп фотографий
для каждого проекта без подтверждения в Master Spec.
Не придумывай форматы, размеры и количество фотографий.
""",
    },
    {
        "id": "04",
        "title": "Разрешения и утверждение публикации",
        "min_words": 75,
        "required": ["автоматически не публикуются", "права", "разрешение клиента", "одобрение"],
        "evidence": [
            (10, "Фотографии, загруженные сотрудниками,"),
            (10, "Проверить фотографию."),
            (10, "Проверить права на использование."),
            (10, "Получить разрешение клиента,"),
            (10, "Получить одобрение владельца"),
        ],
        "task": """
Разработай план проверки процесса допуска фотографий
и проектов к публичной публикации.

Проверь, что фотографии, загруженные сотрудниками,
автоматически не публикуются без необходимого одобрения.

Перед публикацией проверь:
- саму фотографию;
- права на использование фотографии;
- разрешение клиента, если оно требуется;
- одобрение владельца или уполномоченного менеджера.

Явно отрази в ответе формулировки:
«автоматически не публикуются»,
«права на использование»,
«разрешение клиента»,
«одобрение».

Проверь, что без необходимого одобрения материал
не появляется в публичном портфолио.

Проверь разделение внутренних материалов
и одобренных публичных материалов.

Не придумывай дополнительные этапы согласования,
конкретные формы документов или роли утверждения.
Неопределённые правила обозначай как OPEN.
""",
    },
    {
        "id": "05",
        "title": "Конфиденциальность и права доступа",
        "min_words": 80,
        "required": ['точные адреса', 'персональные контакты', 'ролев', 'владель', 'gdpr'],
        "evidence": [
            (10, "Точные адреса частных объектов без разрешения"),
            (10, "Владелец имеет полный доступ."),
            (10, "Менеджеры получают доступ в рамках своих прав."),
            (10, "Бригадир может видеть материалы своей бригады"),
            (10, "Сотрудник может видеть собственные загрузки"),
            (27, "Разделение публичных и внутренних данных."),
            (27, "Соблюдать применимые требования GDPR"),
            (27, "Владелец должен иметь возможность"),
        ],
        "task": 'Проверь конфиденциальность портфолио и доступ к фотографиям.\n\nУбедись, что точные адреса частных объектов без разрешения\nзаказчика, персональные контакты и внутренние документы\nне попадают в публичную часть сайта.\n\nПроверь разделение публичных и внутренних данных,\nролевую модель и авторизацию:\n- владелец имеет полный доступ;\n- менеджеры действуют в рамках своих прав;\n- бригадир видит материалы своей бригады\n  и назначенных объектов согласно разрешениям;\n- сотрудник видит собственные загрузки\n  и разрешённые материалы.\n\nУчитывай GDPR и законодательство Эстонии.\nМедицинские диагнозы сотрудников собирать нельзя.\n\nОбязательно используй формулировки:\n«точные адреса», «персональные контакты»,\n«ролевую модель», «владельца», «GDPR».\n\nНе добавляй дополнительные роли и сроки хранения.\nНеопределённые правила обозначай как OPEN.\n'
    },
    {
        "id": "06",
        "title": "Загрузка, обработка и защита фотографий",
        "min_words": 75,
        "required": ["загружаемых файлов", "оригиналы", "webp", "миниатюр", "сжатие"],
        "evidence": [
            (10, "Изменение размера."),
            (10, "Сжатие."),
            (10, "Создание WebP-копий."),
            (10, "Создание миниатюр."),
            (10, "Оригиналы должны сохраняться отдельно."),
            (10, "Обработка не должна изменять фактическое"),
            (27, "Защиту загружаемых файлов."),
            (27, "Защиту API."),
        ],
        "task": """
Разработай план проверки загрузки, хранения и обработки
фотографий портфолио.

Проверь загрузку файлов и защиту загружаемых файлов.
Проверь серверную оптимизацию: изменение размера,
сжатие, создание WebP-копий и миниатюр.
Не утверждай, что обработка обязательно запускается
автоматически при каждой загрузке: момент запуска
операций в Master Spec отдельно не определён (OPEN).

Оригиналы должны сохраняться отдельно.
Проверь, что оптимизированные копии доступны для
предусмотренного отображения, а оригиналы не подменяются.

Обработка не должна менять фактическое содержание
фотографии или искажать результат работ.
Проверку сохранения критических деталей обозначай
как TEST_PROPOSAL, а не как отдельное прямое требование.

Учитывай защиту API, файлов и разделение публичных
и внутренних материалов.

Не придумывай неподтверждённые форматы, ограничения
размера, правила хранения или дополнительные функции.
Открытые вопросы обозначай как OPEN.
""",
    },
]


def build_prompt(part):
    sentinel = f"[[END_PART_73_{part['id']}]]"
    return f"""
ЧАСТЬ {part['id']} ИЗ 6.
План тестирования портфолио и фотографий Aspectehitus OÜ.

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
    sentinel = f"[[END_PART_73_{part['id']}]]"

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
            f"\nЧасть 7.3.{part['id']}: {part['title']} "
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

    return f"""# 7.3 — Проверка портфолио и фотографий

**Проект:** Aspectehitus OÜ

**Этап:** 7 — Тестирование и подготовка запуска

**Дата создания:** {timestamp}

**Статус:** ПОЛНЫЙ ЧЕРНОВИК — требуется проверка владельца

**Разделы Master Spec:** 4, 10, 27

---

{chr(10).join(body)}

---

## Общий контроль требований

Фотографии, загруженные сотрудниками, автоматически не публикуются.

Перед публикацией проверяются фотография, права на использование,
согласие клиента, если оно требуется, и одобрение владельца
или уполномоченного менеджера.

Точные адреса частных объектов без разрешения заказчика
не публикуются. Персональные контакты и внутренние документы
не должны попадать в публичную часть сайта.

Владелец имеет полный доступ. Остальные пользователи работают
в рамках предусмотренных прав и разрешений.

Оригиналы фотографий сохраняются отдельно.
Оптимизация не должна искажать фактическое содержание фотографий.

Медицинские диагнозы сотрудников собирать нельзя.
Учитываются применимые требования GDPR и законодательства Эстонии.

## Статус документа

Это план будущего тестирования. Он не подтверждает фактическое
выполнение проверок, отсутствие дефектов или готовность
портфолио к публикации.

Неопределённые требования и открытые вопросы должны быть
рассмотрены владельцем. Итоговый документ требует проверки
и утверждения владельцем.
"""

def validate_document(document):
    for index, part in enumerate(PARTS, 1):
        heading = f"## {index}. {part['title']}"
        if heading not in document:
            raise RuntimeError(f"Отсутствует часть: {heading}")

    required = [
        "фотографии, загруженные сотрудниками, автоматически не публикуются",
        "права на использование",
        "одобрение владельца",
        "точные адреса частных объектов",
        "персональные контакты",
        "оригиналы фотографий сохраняются отдельно",
        "не требовать заполнения всех перечисленных полей",
        "фактическое содержание фотографии",
        "test_proposal",
        "медицинские диагнозы",
        "gdpr",
        "законодательства эстонии",
        "будущего тестирования",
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
            prefix=".07-portfolio-",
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


def find_task_73(obj):
    if isinstance(obj, dict):
        if str(obj.get("id", "")) == "7.3":
            return obj
        for value in obj.values():
            found = find_task_73(value)
            if found:
                return found

    if isinstance(obj, list):
        for value in obj:
            found = find_task_73(value)
            if found:
                return found

    return None



def install_extended_request(coordinator):
    """Переопределяет HTTP-запрос только для генератора 7.3."""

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
    """
    Отпечаток всех входных данных генератора 7.3.
    Любое изменение Master Spec, конфигурации или кода
    делает предыдущую контрольную точку недействительной.
    """
    digest = hashlib.sha256()

    inputs = [
        ("master_spec", ROOT / "config" / "PROJECT_MASTER_SPEC.md"),
        ("task_config", TASKS_FILE),
        ("generator_source", Path(__file__).resolve()),
    ]

    for label, input_path in inputs:
        digest.update(label.encode("utf-8"))
        digest.update(b"\\0")
        digest.update(input_path.read_bytes())
        digest.update(b"\\0")

    settings = {
        "revision": "7.3-fingerprint-v2",
        "sections": SECTIONS,
        "context_size": CONTEXT_SIZE,
        "output_tokens": OUTPUT_TOKENS,
        "safety_reserve": SAFETY_RESERVE,
        "max_input_tokens": MAX_INPUT_TOKENS,
        "max_attempts": MAX_ATTEMPTS,
        "parts": PARTS,
    }

    encoded = json.dumps(
        settings,
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")

    digest.update(b"generator_settings\\0")
    digest.update(encoded)

    return digest.hexdigest()


def load_progress(fingerprint):
    if not CHECKPOINT_FILE.exists():
        return {}

    try:
        data = json.loads(
            CHECKPOINT_FILE.read_text(encoding="utf-8")
        )

        if data.get("version") != 2:
            print(
                "Старая версия прогресса будет проигнорирована.",
                flush=True,
            )
            return {}

        if data.get("input_fingerprint_sha256") != fingerprint:
            print(
                "Входные данные или генератор изменились. "
                "Старый прогресс не используется.",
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
        "version": 2,
        "input_fingerprint_sha256": fingerprint,
        "parts": parts,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    temp_name = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=RESULTS_DIR,
            prefix=".07-portfolio-progress-",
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
        description="Контролируемый запуск подзадачи 7.3"
    )
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.list:
        for part in PARTS:
            print(f"7.3.{part['id']} — {part['title']}")
        return 0

    if args.task_id != "7.3":
        parser.error("Укажи номер задания 7.3.")

    if not TASKS_FILE.exists():
        raise FileNotFoundError(TASKS_FILE)

    config = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task = find_task_73(config)

    if (task is None or task.get("sections") != SECTIONS or task.get("title") != "Проверка портфолио и фотографий"):
        raise RuntimeError("Конфигурация 7.3 не прошла проверку.")

    status = base.validate_master_spec()
    if not status.get("valid"):
        raise RuntimeError(f"Master Spec не прошёл проверку: {status}")

    if not base.TOKENIZER.exists() or not base.MODEL.exists():
        raise FileNotFoundError("Не найден токенизатор или модель Qwen.")

    print("Конфигурация 7.3: OK", flush=True)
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

    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"{OUTPUT_FILE} уже существует. Замена запрещена."
        )

    try:
        with urllib.request.urlopen(base.HEALTH_URL, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("AI Server недоступен.")
    except Exception as error:
        raise RuntimeError(f"Нет доступа к AI Server: {error}") from error

    fingerprint = spec_fingerprint()
    progress = load_progress(fingerprint)
    results = []

    print("\nНАЧАЛО ГЕНЕРАЦИИ 7.3", flush=True)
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
                + f"[[END_PART_73_{part_id}]]"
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
