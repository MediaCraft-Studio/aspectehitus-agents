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
OUTPUT_FILE = RESULTS_DIR / "07-cms-access.md"
CHECKPOINT_FILE = RESULTS_DIR / ".07-cms-access-progress.json"
REQUEST_TIMEOUT = 900
REQUEST_ATTEMPTS = 2

SECTIONS = [4, 11, 12, 26, 27]
CONTEXT_SIZE = 4096
OUTPUT_TOKENS = 1000
SAFETY_RESERVE = 120
MAX_INPUT_TOKENS = 2900
MAX_ATTEMPTS = base.MAX_ATTEMPTS

PROMPT_REVISION = "7.5-prompt-v6"
VALIDATION_REVISION = "7.5-validation-v3"
CHECKPOINT_VERSION = 2

PARTS = [
    {
        "id": "01",
        "title": "CMS и административная панель",
        "sections": [4, 11],
        "min_words": 75,
        "required": [
            "визуальный редактор",
            "без необходимости программирования",
            "компонентами страниц",
        ],
        "evidence": [
            (4, "CMS с визуальным редактором."),
            (11, "CMS предназначена для самостоятельного"),
            (11, "Это не просто редактор текстовых полей,"),
        ],
        "task": """
Разработай план тестирования CMS и административной панели
первой версии сайта Aspectehitus OÜ.

Проверь наличие визуального редактора, позволяющего
управлять содержимым сайта без необходимости
программирования.

Проверь компонентный принцип управления страницами:
редактор должен работать не только с отдельными
текстовыми полями, но и с компонентами страниц.

Опиши проверки доступа к функциям CMS и корректности
изменения содержимого через административную панель.

Не добавляй функции, отсутствующие в Master Spec.
Не считай CMS полноценной CRM или клиентским кабинетом.

Неопределённые технические детали обозначай как OPEN.
""",
    },
    {
        "id": "02",
        "title": "Компоненты страниц и адаптивность",
        "sections": [11],
        "min_words": 75,
        "required": [
            "добавлять готовые компоненты",
            "менять порядок компонентов",
            "адаптивные настройки",
        ],
        "evidence": [
            (11, "Добавлять готовые компоненты."),
            (11, "Удалять компоненты."),
            (11, "Менять порядок компонентов."),
            (11, "Перемещать блоки."),
            (11, "Все компоненты должны иметь"),
        ],
        "task": """
Разработай план проверки управления компонентами
и блоками страниц в CMS.

Проверь возможность:
- добавлять готовые компоненты;
- удалять компоненты;
- менять порядок компонентов;
- перемещать блоки;
- редактировать тексты, изображения и заголовки;
- редактировать CTA-кнопки;
- изменять разрешённые настройки цветов;
- управлять видимостью элементов.

Проверь адаптивные настройки и отображение компонентов
на поддерживаемых размерах экранов.

Не придумывай дополнительные типы компонентов,
ограничения количества блоков или правила дизайна,
если они не установлены Master Spec.

Открытые вопросы обозначай как OPEN.
""",
    },
    {
        "id": "03",
        "title": "Предварительный просмотр и публикация",
        "sections": [11, 12],
        "min_words": 75,
        "required": [
            "desktop",
            "tablet",
            "mobile",
            "изменения не публикуются автоматически",
        ],
        "evidence": [
            (11, "DESKTOP"),
            (11, "TABLET"),
            (11, "MOBILE"),
            (11, "Изменения не должны автоматически публиковаться"),
            (12, "Право публикации предоставляется"),
            (12, "Редактор не может самостоятельно"),
        ],
        "task": """
Разработай план проверки предварительного просмотра
и защиты от несанкционированной публикации изменений.

Проверь режимы предварительного просмотра:
DESKTOP, TABLET и MOBILE.

Проверь, что изменения содержимого не публикуются
автоматически без надлежащего разрешения.

Учитывай разграничение прав:
менеджер может публиковать только при наличии
соответствующего разрешения владельца;
редактор контента не может самостоятельно публиковать
материалы без разрешения.

Проверь, что предварительный просмотр позволяет оценить
изменения до публикации.

Не придумывай обязательную последовательность согласования,
дополнительные роли или неуказанные механизмы публикации.

Открытые вопросы обозначай как OPEN.
""",
    },
    {
        "id": "04",
        "title": "Черновики, версии и история изменений",
        "sections": [11],
        "min_words": 80,
        "required": [
            "черновиков",
            "историю изменений",
            "восстановление предыдущей версии",
            "pending review",
            "archived",
        ],
        "evidence": [
            (11, "Сохранение черновиков."),
            (11, "Историю изменений."),
            (11, "Просмотр предыдущих версий."),
            (11, "Восстановление предыдущей версии."),
            (11, "Предварительный просмотр до публикации."),
            (11, "Draft"),
            (11, "Pending Review"),
            (11, "Approved"),
            (11, "Published"),
            (11, "Archived"),
        ],
        "task": """
Разработай план проверки управления черновиками,
версиями и историей изменений в CMS.

Проверь:
- создание и сохранение черновиков;
- наличие истории изменений;
- просмотр предыдущих версий;
- восстановление предыдущей версии;
- предварительный просмотр перед публикацией;
- наличие отдельного статуса публикации.

Проверь предусмотренные статусы:
Draft, Pending Review, Approved, Published, Archived.

Не устанавливай обязательную последовательность
переходов между статусами: Master Spec перечисляет
статусы, но не определяет строгую схему переходов.

Не придумывай сроки хранения истории, число версий
или дополнительные статусы.

Неопределённые детали обозначай как OPEN.
""",
    },
    {
        "id": "05",
        "title": "Переводы и проверка перед публикацией",
        "sections": [11, 26],
        "min_words": 85,
        "required": [
            "русский",
            "эстонский",
            "английский",
            "серверный api",
            "черновик",
            "не публикуется автоматически",
            "planned",
        ],
        "evidence": [
            (11, "Русский."),
            (11, "Эстонский."),
            (11, "Английский."),
            (11, "Перевод через серверный API создаёт черновик."),
            (11, "Непроверенный перевод не публикуется автоматически."),
            (11, "Владелец или уполномоченный сотрудник"),
            (26, "PLANNED"),
        ],
        "task": """
Разработай план проверки языковых версий CMS
и процесса подготовки переводов.

Проверь отображение статусов перевода для русского,
эстонского и английского языков: RU, ET, EN.

Проверь предусмотренный процесс:
серверный API создаёт черновик перевода;
владелец или уполномоченный сотрудник проверяет
перевод перед публикацией;
непроверенный перевод не публикуется автоматически.

Отдельно обозначь статус функций раздела 26:
производственные AI-функции относятся к PLANNED.
Не представляй планируемую автоматизацию перевода,
чат-бота или другие AI-функции как уже реализованные.

Не придумывай конкретного поставщика API,
модель перевода, тарифы, сроки или критерии качества,
если они не определены Master Spec.

Открытые вопросы обозначай как OPEN.
""",
    },
    {
        "id": "06",
        "title": "Роли, права доступа, AI-агенты и журналирование",
        "sections": [12, 27],
        "min_words": 90,
        "required": [
            "владелец",
            "менеджер",
            "редактор",
            "AI-агент",
            "журнал",
            "ролев",
            "владелец имеет полный доступ",
            "безопасное хранение паролей",
            "критические настройки",
            "настройкам CMS и системы",
            "точные адреса частных объектов",
            "персональные контакты",
            "внутренние документы",
            "хранения и удаления информации",
        ],
        "evidence": [
            (12, "Владелец имеет полный доступ:"),
            (12, "Менеджер получает разрешения"),
            (12, "Редактор может:"),
            (12, "AI-агенты имеют отдельные учётные записи"),
            (12, "AI-агенты не могут самостоятельно:"),
            (12, "Публиковать страницы."),
            (12, "Удалять утверждённые материалы."),
            (12, "Изменять права пользователей."),
            (12, "Публиковать фотографии."),
            (12, "Менять критические настройки системы."),
            (12, "Все значимые действия должны журналироваться."),
            (27, "Ролевую модель доступа."),
            (27, "Защиту авторизации."),
            (27, "Отзыв активных сессий."),
            (27, "Защиту API."),
            (27, "Безопасное хранение паролей."),
            (27, "Защиту загружаемых файлов."),
            (27, "Политику хранения и удаления информации."),
            (27, "Точные адреса частных объектов"),
            (27, "Ограничение доступа к персональным данным."),
            (27, "Разделение публичных и внутренних данных."),
        ],
        "task": """
Составь план проверки ролевой модели и безопасности CMS
по разделам 12 и 27 Master Spec.

Проверь:
- владельцу доступны страницы, материалы, фотографии,
  настройки CMS и системы, пользователи, роли, переводы,
  публикация и история изменений;
- права менеджера определяются назначенной ролью,
  публикация требует разрешения владельца;
- редактор редактирует разрешённое содержимое, загружает
  фотографии, создаёт черновики и отправляет их на проверку;
  не добавляй ему неуказанные запреты;
- AI-агенты имеют отдельные учётные записи и ограниченные права.

Для AI-агентов отдельно проверь все пять запретов:
самостоятельная публикация страниц, удаление утверждённых
материалов, изменение прав пользователей, публикация фото,
изменение критических настроек системы.
Ожидаемый результат: AI-агент самостоятельно не выполняет
ни одно из этих пяти действий. Не расширяй запреты.

Проверь журналирование значимых действий, защиту авторизации,
безопасное хранение паролей, отзыв активных сессий, защиту API
и загружаемых файлов.

Отдельно проверь конфиденциальность: точные адреса частных
объектов, персональные контакты и внутренние документы
не должны попадать в публичную часть сайта. Проверь
ограничение доступа к персональным данным и разделение
публичных и внутренних данных.

Отдельным сценарием проверь наличие политики хранения
и удаления информации. Не придумывай сроки хранения,
процедуры и механизмы удаления: если они не определены
Master Spec, обозначай их OPEN.

Учитывай GDPR, законодательство Эстонии и запрет сбора
медицинских диагнозов сотрудников.

Для каждого сценария обязательно укажи три независимых
статуса: статус требования, статус тестирования
и статус реализации.

Не придумывай роли, права и механизмы реализации.
Неопределённые детали обозначай OPEN.
""",
    },
]

def build_prompt(part):
    sentinel = f"[[END_PART_75_{part['id']}]]"
    return f"""
ЧАСТЬ {part['id']} ИЗ 6.
План тестирования CMS и административной панели Aspectehitus OÜ.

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
10. Разделяй статус требования, статус тестирования и статус реализации.
11. Для каждого тестового сценария указывай «Статус требования», «Статус тестирования» и «Статус реализации».
12. Используй DIRECTLY_SPECIFIED, INFERRED, PROPOSED, OPEN или PLANNED для статуса требования; TEST_DEFINED, TEST_PROPOSAL или TEST_EXECUTED для статуса тестирования; NOT_STARTED, IN_PROGRESS, IMPLEMENTED, VERIFIED или OPEN для статуса реализации.
13. Не присваивай TEST_EXECUTED или VERIFIED без подтверждения фактического выполнения.

Последней строкой напиши:
{sentinel}
""".strip()


def build_system_prompt(coordinator, part):
    sections = part.get("sections", SECTIONS)

    system = (
        coordinator.COMPACT_SYSTEM_PROMPT
        + "\n\n"
        + coordinator.QUALITY_RULES
    )

    if str(part.get("id")) == "06":
        master_context = base.load_master_spec(
            sections,
            include_document_header=False,
        )

        evidence_lines = [
            "# ИСТОЧНИКИ MASTER SPEC",
            "Цитаты дословные. Номер указывает раздел источника.",
        ]

        for section, phrase in part["evidence"]:
            item = base.find_evidence(section, phrase)
            evidence_lines.append(
                f"[{section}] {item['quote']}"
            )

        return (
            system
            + "\n\n"
            + master_context
            + "\n\n"
            + "\n".join(evidence_lines)
        )

    master_context = base.load_master_spec(sections)

    evidence_requirements = [
        {
            "feature": phrase,
            "section": section,
            "search_text": phrase,
        }
        for section, phrase in part["evidence"]
    ]

    evidence_context = base.build_evidence_context(
        evidence_requirements
    )

    return (
        system
        + "\n\n"
        + master_context
        + "\n\n"
        + evidence_context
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


def validate_part_content(part, visible):
    if not isinstance(visible, str) or not visible.strip():
        return False, "Пустой ответ."

    words = re.findall(r"\b[\wА-Яа-яЁё-]+\b", visible)

    if len(words) < part["min_words"]:
        return False, f"Недостаточно слов: {len(words)}."

    lower = visible.casefold()
    status_labels = [
        "Статус требования:",
        "Статус тестирования:",
        "Статус реализации:",
    ]
    missing_status = [
        label for label in status_labels
        if label.casefold() not in lower
    ]
    if missing_status:
        return False, f"Не указаны независимые статусы: {missing_status}"

    if str(part.get("id")) == "06":
        scenarios = re.split(
            r"(?m)(?=^## \d+\. Проверка\b)",
            visible
        )
        scenario_blocks = [
            block for block in scenarios
            if re.match(r"(?m)^## \d+\. Проверка\b", block)
        ]

        if len(scenario_blocks) != 7:
            return False, (
                f"Ожидалось 7 тестовых сценариев части 06, "
                f"найдено: {len(scenario_blocks)}."
            )

        for number, block in enumerate(scenario_blocks, 1):
            block_lower = block.casefold()
            absent = [
                label for label in status_labels
                if label.casefold() not in block_lower
            ]
            if absent:
                return False, (
                    f"Сценарий {number} части 06 "
                    f"не содержит все три статуса: {absent}"
                )

    normalized_lower = re.sub(r"\s+", " ", lower)
    missing = [
        item for item in part["required"]
        if re.sub(r"\s+", " ", item.casefold())
        not in normalized_lower
    ]

    if missing:
        return False, f"Не отражены обязательные пункты: {missing}"

    return True, visible.strip()


def validate_generated_part(part, answer):
    if not isinstance(answer, str) or not answer.strip():
        return False, "Пустой ответ."

    if "[Ответ может быть неполным:" in answer:
        return False, "Модель достигла лимита генерации."

    lines = [line.strip() for line in answer.splitlines() if line.strip()]
    sentinel = f"[[END_PART_75_{part['id']}]]"

    if not lines or lines[-1] != sentinel:
        return False, "Нет маркера завершения."

    visible = "\n".join(lines[:-1]).strip()
    return validate_part_content(part, visible)


def validate_saved_part(part, answer):
    if not isinstance(answer, str) or not answer.strip():
        return False, "Пустой сохранённый ответ."

    if "[Ответ может быть неполным:" in answer:
        return False, "Сохранён ответ с признаком неполной генерации."

    return validate_part_content(part, answer)



def generate_part(coordinator, part):
    prompt = build_prompt(part)
    system_prompt = build_system_prompt(coordinator, part)
    last_issue = ""

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(
            f"\nЧасть 7.5.{part['id']}: {part['title']} "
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
            max_tokens=OUTPUT_TOKENS,
            save_history=False,
            system_prompt_override=system_prompt,
        )

        valid, detail = validate_generated_part(part, answer)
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

    return f"""# 7.5 — Проверка CMS и прав доступа

**Проект:** Aspectehitus OÜ

**Этап:** 7 — Тестирование и подготовка запуска

**Дата создания:** {timestamp}

**Статус:** ПОЛНЫЙ ЧЕРНОВИК — требуется проверка владельца

**Разделы Master Spec:** 4, 11, 12, 26, 27

---

{chr(10).join(body)}

---

## Условные обозначения статусов

**Статус требования** отражает происхождение и определённость
требования: DIRECTLY_SPECIFIED, INFERRED, PROPOSED, OPEN или PLANNED.

**Статус тестирования** отражает состояние проверки:
TEST_DEFINED — проверка описана; TEST_PROPOSAL — предложен
способ проверки; TEST_EXECUTED — проверка фактически выполнена
и её результат зафиксирован.

**Статус реализации** отражает отдельно установленное состояние:
NOT_STARTED, IN_PROGRESS, IMPLEMENTED, VERIFIED или OPEN.
Этот документ сам по себе не подтверждает реализацию функций.

---

## Общий контроль требований

CMS первой версии предусматривает визуальный редактор
и компонентное управление содержимым страниц сайта.

Проверяются добавление, удаление, перемещение и изменение
порядка компонентов, редактирование предусмотренных
элементов и адаптивность компонентов.

Предварительный просмотр предусматривает режимы
DESKTOP, TABLET и MOBILE. Изменения не должны
публиковаться автоматически без соответствующего
разрешения.

CMS предусматривает черновики, историю изменений,
просмотр и восстановление предыдущих версий,
предварительный просмотр и отдельные статусы:
Draft, Pending Review, Approved, Published, Archived.
Строгая последовательность переходов между статусами
не устанавливается настоящим планом.

Для RU, ET и EN предусмотрены статусы переводов.
Серверный API создаёт черновик перевода.
Владелец или уполномоченный сотрудник проверяет
перевод перед публикацией. Непроверенный перевод
не публикуется автоматически.

Производственные AI-функции раздела 26 имеют статус
PLANNED. Фактическое состояние реализации каждой функции
устанавливается отдельной проверкой системы.

Права владельца, менеджера, редактора контента
и AI-агентов проверяются отдельно. AI-агенты не должны
получать запрещённые полномочия. Значимые действия
журналируются.

Учитываются защита авторизации и API, файловая защита,
ограничение доступа к персональным данным,
разделение публичных и внутренних данных,
а также требования GDPR.

## Статус документа

Это план будущего тестирования. Он не подтверждает
фактическое выполнение проверок, отсутствие дефектов
или готовность CMS и административной панели.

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
        "cms первой версии",
        "визуальный редактор",
        "компонентное управление",
        "desktop",
        "tablet",
        "mobile",
        "изменения не должны",
        "draft",
        "pending review",
        "approved",
        "published",
        "archived",
        "серверный api",
        "не публикуется автоматически",
        "planned",
        "ai-агентов",
        "журналируются",
        "защита авторизации и api",
        "требования gdpr",
        "будущего тестирования",
        "статус требования",
        "статус тестирования",
        "статус реализации",
        "test_defined",
        "test_proposal",
        "настройкам CMS и системы",
        "ai-агент самостоятельно не выполняет ни одно из пяти",
        "безопасное хранение паролей, отзыв активных сессий",
    ]

    lower = document.casefold()
    missing = [x for x in required if x.casefold() not in lower]

    if missing:
        raise RuntimeError(f"Общая проверка не пройдена: {missing}")

    if "**статус:** directly_specified" in lower:
        raise RuntimeError(
            "Найден устаревший объединённый статус DIRECTLY_SPECIFIED."
        )

    if "[ответ может быть неполным:" in lower:
        raise RuntimeError("Обнаружен маркер неполного ответа.")

    if "**разделы master spec:** 4, 11, 12, 26, 27" not in lower:
        raise RuntimeError("Неверный список разделов Master Spec.")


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
            prefix=".07-cms-access-",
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


def find_task_75(obj):
    if isinstance(obj, dict):
        if str(obj.get("id", "")) == "7.5":
            return obj
        for value in obj.values():
            found = find_task_75(value)
            if found:
                return found

    if isinstance(obj, list):
        for value in obj:
            found = find_task_75(value)
            if found:
                return found

    return None



def install_extended_request(coordinator):
    """Переопределяет HTTP-запрос только для генератора 7.5."""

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
    Fingerprint Master Spec, конфигурации и версий правил.
    Изменения постороннего Python-кода не сбрасывают прогресс.
    """
    digest = hashlib.sha256()

    inputs = [
        ("master_spec", ROOT / "config" / "PROJECT_MASTER_SPEC.md"),
        ("task_config", TASKS_FILE),
    ]

    for label, input_path in inputs:
        digest.update(label.encode("utf-8"))
        digest.update(b"\0")
        digest.update(input_path.read_bytes())
        digest.update(b"\0")

    settings = {
        "checkpoint_version": CHECKPOINT_VERSION,
        "prompt_revision": PROMPT_REVISION,
        "validation_revision": VALIDATION_REVISION,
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

    digest.update(b"generator_settings\0")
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
            prefix=".07-cms-access-progress-",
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
        description="Контролируемый запуск подзадачи 7.5"
    )
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.list:
        for part in PARTS:
            print(f"7.5.{part['id']} — {part['title']}")
        return 0

    if args.task_id != "7.5":
        parser.error("Укажи номер задания 7.5.")

    if not TASKS_FILE.exists():
        raise FileNotFoundError(TASKS_FILE)

    config = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task = find_task_75(config)

    if (task is None or task.get("sections") != SECTIONS or task.get("title") != "Проверка CMS и прав доступа"):
        raise RuntimeError("Конфигурация 7.5 не прошла проверку.")

    status = base.validate_master_spec()
    if not status.get("valid"):
        raise RuntimeError(f"Master Spec не прошёл проверку: {status}")

    if not base.TOKENIZER.exists() or not base.MODEL.exists():
        raise FileNotFoundError("Не найден токенизатор или модель Qwen.")

    print("Конфигурация 7.5: OK", flush=True)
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

    print("\nНАЧАЛО ГЕНЕРАЦИИ 7.5", flush=True)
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
            valid, detail = validate_saved_part(part, cached)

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
    print("Генераторы 7.1–7.3 и их результаты не изменялись.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
