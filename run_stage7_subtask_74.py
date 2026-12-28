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
OUTPUT_FILE = RESULTS_DIR / "07-inquiries-notifications.md"
CHECKPOINT_FILE = RESULTS_DIR / ".07-inquiries-progress.json"
REQUEST_TIMEOUT = 900
REQUEST_ATTEMPTS = 2

SECTIONS = [4, 9, 12, 23, 27]
CONTEXT_SIZE = 4096
OUTPUT_TOKENS = 1000
SAFETY_RESERVE = 120
MAX_INPUT_TOKENS = 2900
MAX_ATTEMPTS = base.MAX_ATTEMPTS

PARTS = [
    {
        "id": "01",
        "title": "Обязательные и необязательные поля формы",
        "sections": [9],
        "min_words": 75,
        "required": ["имя клиента", "номер телефона", "услуга", "город", "email необязателен"],
        "evidence": [
            (9, "Имя клиента."),
            (9, "Номер телефона."),
            (9, "Email необязателен."),
            (9, "Заявка не должна отклоняться только"),
            (9, "Регистрация клиента на сайте в первой версии"),
        ],
        "task": """
Разработай план тестирования состава формы заявки.

Проверь обязательные поля:
- имя клиента;
- номер телефона;
- услуга;
- город или адрес объекта;
- предпочтительный способ связи.

Проверь необязательные поля:
- email;
- площадь;
- описание;
- фотографии;
- предпочтительное время обратного звонка.

Проверь отправку формы с заполненными обязательными
полями и без необязательных данных.

Отдельно проверь, что отсутствие email не приводит
к отклонению заявки и не блокирует её обработку.

Учитывай, что регистрация клиента для отправки заявки
в первой версии не требуется.

Не превращай необязательные поля в обязательные.
Не придумывай дополнительные поля и правила.
Неопределённые требования обозначай как OPEN.
""",
    },
    {
        "id": "02",
        "title": "Способы связи и согласие на обработку данных",
        "sections": [9],
        "min_words": 70,
        "required": ["телефон", "почт", "форм", "обратного звонка", "согласие"],
        "evidence": [
            (9, "Телефон."),
            (9, "- Электронную почту."),
            (9, "Форму на сайте."),
            (9, "Запрос обратного звонка."),
            (9, "Предусмотреть согласие с политикой конфиденциальности."),
            (9, "Telegram используется для перехода"),
        ],
        "task": """
Разработай план проверки способов связи и согласия
с политикой конфиденциальности.

Проверь предусмотренные способы связи:
- телефон;
- электронную почту;
- форму на сайте;
- запрос обратного звонка;
- переход в Telegram для прямого общения.

Проверь наличие согласия с политикой конфиденциальности
при отправке заявки.

Отдельно опиши проверку поведения формы, если согласие
не предоставлено. Не придумывай точный текст согласия,
технический способ фиксации или юридическую формулировку,
если они не определены Master Spec.

Не смешивай переход в Telegram с полноценным Telegram-ботом:
бот относится к следующему этапу.

Открытые вопросы обозначай как OPEN.
""",
    },
    {
        "id": "03",
        "title": "Серверная проверка и защита от спама",
        "sections": [9],
        "min_words": 80,
        "required": ["серверную проверку", "формата номера телефона", "проверку email", "спам-заявок", "ограничение количества"],
        "evidence": [
            (9, "Серверную проверку обязательных полей."),
            (9, "Проверку формата номера телефона."),
            (9, "Проверку email, если он заполнен."),
            (9, "Защиту от спам-заявок."),
            (9, "Ограничение количества отправок."),
            (9, "Безопасную обработку пользовательского текста."),
        ],
        "task": """
Разработай план проверки серверной валидации формы
и защиты от спам-заявок.

Проверь:
- серверную проверку обязательных полей;
- проверку формата номера телефона;
- проверку email, если он заполнен;
- защиту от спам-заявок;
- ограничение количества отправок;
- безопасную обработку пользовательского текста.

Проверь, что некорректные данные не обходят серверную
валидацию даже при отправке запроса в обход интерфейса.

Опиши ожидаемое поведение при ошибках проверки,
не придумывая конкретные HTTP-коды, тексты сообщений,
пороговые значения или алгоритмы защиты.

Не считай отсутствие необязательного email ошибкой.

Неопределённые технические параметры обозначай как OPEN.
""",
    },
    {
        "id": "04",
        "title": "Фотографии и защита загружаемых файлов",
        "sections": [9, 27],
        "min_words": 80,
        "required": ["тип", "размер", "вредоносных вложений", "загружаемых файлов"],
        "evidence": [
            (9, "Проверку типов загружаемых файлов."),
            (9, "Ограничение размера файлов."),
            (9, "Защиту от вредоносных вложений."),
            (27, "Защиту загружаемых файлов."),
            (27, "Защиту API."),
        ],
        "task": """
Разработай план проверки прикрепления фотографий
к заявке и защиты загружаемых файлов.

Проверь:
- возможность прикрепить фотографии к заявке;
- серверную проверку типов загружаемых файлов;
- ограничение размера файлов;
- защиту от вредоносных вложений;
- безопасную обработку загруженных материалов;
- связь вложений с соответствующей заявкой.

Опиши проверки допустимых и недопустимых файлов
без выдумывания конкретного перечня расширений,
максимального размера или количества фотографий.

Учитывай защиту API и загружаемых файлов.

Не утверждай, что конкретный антивирус, формат,
механизм хранения или алгоритм уже реализован,
если Master Spec этого не устанавливает.

Неопределённые параметры обозначай как OPEN.
""",
    },
    {
        "id": "05",
        "title": "Сохранение заявок и уведомления",
        "sections": [9, 23],
        "min_words": 85,
        "required": ["базе данных", "административной панели", "корпоративную электронную почту", "уникальный идентификатор", "дату и время"],
        "evidence": [
            (9, "Сохраняться в базе данных."),
            (9, "Отображаться в административной панели."),
            (9, "Направляться на корпоративную электронную почту."),
            (9, "Получать уникальный идентификатор."),
            (9, "Иметь дату и время поступления."),
            (9, "Если email отсутствует, заявка всё равно"),
            (23, "Внутренние уведомления."),
            (23, "Пользователь выбирает разрешённые каналы"),
        ],
        "task": """
Разработай план проверки сохранения, регистрации
и обработки поступивших заявок.

Проверь, что после успешной отправки заявка:
- сохраняется в базе данных;
- отображается в административной панели;
- направляется на корпоративную электронную почту;
- получает уникальный идентификатор;
- имеет дату и время поступления.

Проверь обработку заявки, если клиент не указал email:
заявка всё равно должна сохраняться и обрабатываться,
а отсутствие email клиента не должно блокировать
уведомление на корпоративную почту.

Проверь согласованность данных между сохранённой заявкой,
административной панелью и уведомлением.

Прямую ссылку Telegram на чат компании обозначь
как функцию первой версии согласно разделу 9.3.
Полноценный Telegram-бот и внутренние уведомления обозначь
как PLANNED согласно разделу 23.
Не смешивай эти функции.

Не придумывай гарантии доставки, повторные попытки,
точные сроки, шаблоны писем или дополнительные статусы,
если они не определены Master Spec.

Открытые вопросы обозначай как OPEN.
""",
    },
    {
        "id": "06",
        "title": "Роли, конфиденциальность и разграничение доступа",
        "sections": [12, 27],
        "min_words": 85,
        "required": ["владель", "менедж", "редактор", "AI-агент", "журнал", "персональн"],
        "evidence": [
            (12, "Владелец имеет полный доступ:"),
            (12, "Менеджер получает разрешения"),
            (12, "Редактор может:"),
            (12, "AI-агенты имеют отдельные учётные записи"),
            (12, "Все значимые действия должны журналироваться."),
            (27, "Ролевую модель доступа."),
            (27, "Ограничение доступа к персональным данным."),
            (27, "Разделение публичных и внутренних данных."),
            (27, "Соблюдать применимые требования GDPR"),
        ],
        "task": """
Разработай план проверки разграничения доступа
к заявкам, персональным данным и вложениям.

Проверь предусмотренные роли:
- владелец имеет полный доступ;
- менеджер получает разрешения в рамках назначенной роли;
- редактор работает только с разрешённым содержимым;
- AI-агенты имеют отдельные учётные записи
  и ограниченные разрешения.

Проверь, что редактор и AI-агенты не получают
непредусмотренный доступ к заявкам и персональным данным.

Проверь защиту авторизации, API, ограничение доступа
к персональным данным и разделение публичных
и внутренних данных.

Проверь журналирование значимых действий,
а также предусмотренную возможность отзыва
активных сессий.

Учитывай применимые требования GDPR и законодательства
Эстонии. Не добавляй сбор медицинских диагнозов сотрудников.

Не придумывай дополнительные роли, права, сроки хранения
или процедуры удаления данных, которых нет в Master Spec.

Неопределённые детали обозначай как OPEN.
""",
    },
]
def build_prompt(part):
    sentinel = f"[[END_PART_74_{part['id']}]]"
    return f"""
ЧАСТЬ {part['id']} ИЗ 6.
План тестирования формы заявки и обработки обращений Aspectehitus OÜ.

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
    sentinel = f"[[END_PART_74_{part['id']}]]"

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
            f"\nЧасть 7.4.{part['id']}: {part['title']} "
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
            spec_sections=part.get('sections', SECTIONS),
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

    return f"""# 7.4 — Проверка формы заявки и уведомлений

**Проект:** Aspectehitus OÜ

**Этап:** 7 — Тестирование и подготовка запуска

**Дата создания:** {timestamp}

**Статус:** ПОЛНЫЙ ЧЕРНОВИК — требуется проверка владельца

**Разделы Master Spec:** 4, 9, 12, 23, 27

---

{chr(10).join(body)}

---

## Общий контроль требований

Форма заявки не должна требовать регистрации клиента.

Обязательные поля проверяются отдельно от необязательных.
Отсутствие email клиента не должно приводить к отклонению заявки.

Предусмотрено согласие с политикой конфиденциальности.
Сервер проверяет обязательные поля, формат телефона,
email при его наличии, загружаемые файлы и ограничения
отправки заявок.

Заявки сохраняются в базе данных, отображаются
в административной панели и направляются на корпоративную
электронную почту. Каждая заявка получает уникальный
идентификатор, дату и время поступления.

Прямая ссылка Telegram на чат компании предусмотрена
для первой версии согласно разделу 9.3. Полноценный
Telegram-бот и внутренние уведомления относятся к PLANNED
согласно разделу 23 и не являются обязательными готовыми
функциями первой версии.

Доступ к заявкам и персональным данным разграничивается
по ролям. Значимые действия журналируются.
Учитываются защита API, авторизация, активные сессии,
разделение публичных и внутренних данных и требования GDPR.

## Статус документа

Это план будущего тестирования. Он не подтверждает
фактическое выполнение проверок, отсутствие дефектов
или готовность формы заявки и обработки обращений.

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
        "обязательные поля",
        "необязательные поля",
        "отсутствие email клиента",
        "согласие с политикой конфиденциальности",
        "сервер проверяет обязательные поля",
        "защиту от спам-заявок",
        "защиту от вредоносных вложений",
        "сохраняются в базе данных",
        "административной панели",
        "корпоративную электронную почту",
        "уникальный идентификатор",
        "дату и время поступления",
        "прямая ссылка telegram на чат компании предусмотрена",
        "полноценный",
        "telegram-бот",
        "внутренние уведомления относятся к planned",
        "ролевой модели",
        "журналируются",
        "защиту api",
        "требования gdpr",
        "будущего тестирования",
    ]

    lower = document.casefold()
    missing = [x for x in required if x.casefold() not in lower]

    if missing:
        raise RuntimeError(f"Общая проверка не пройдена: {missing}")

    if "[ответ может быть неполным:" in lower:
        raise RuntimeError("Обнаружен маркер неполного ответа.")

    if "**разделы master spec:** 4, 9, 12, 23, 27" not in lower:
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
            prefix=".07-inquiries-",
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


def find_task_74(obj):
    if isinstance(obj, dict):
        if str(obj.get("id", "")) == "7.4":
            return obj
        for value in obj.values():
            found = find_task_74(value)
            if found:
                return found

    if isinstance(obj, list):
        for value in obj:
            found = find_task_74(value)
            if found:
                return found

    return None



def install_extended_request(coordinator):
    """Переопределяет HTTP-запрос только для генератора 7.4."""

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
    Отпечаток всех входных данных генератора 7.4.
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
        "revision": "7.4-fingerprint-v1",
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
            prefix=".07-inquiries-progress-",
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
        description="Контролируемый запуск подзадачи 7.4"
    )
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.list:
        for part in PARTS:
            print(f"7.4.{part['id']} — {part['title']}")
        return 0

    if args.task_id != "7.4":
        parser.error("Укажи номер задания 7.4.")

    if not TASKS_FILE.exists():
        raise FileNotFoundError(TASKS_FILE)

    config = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task = find_task_74(config)

    if (task is None or task.get("sections") != SECTIONS or task.get("title") != "Проверка формы заявки и уведомлений"):
        raise RuntimeError("Конфигурация 7.4 не прошла проверку.")

    status = base.validate_master_spec()
    if not status.get("valid"):
        raise RuntimeError(f"Master Spec не прошёл проверку: {status}")

    if not base.TOKENIZER.exists() or not base.MODEL.exists():
        raise FileNotFoundError("Не найден токенизатор или модель Qwen.")

    print("Конфигурация 7.4: OK", flush=True)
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

    print("\nНАЧАЛО ГЕНЕРАЦИИ 7.4", flush=True)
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
                + f"[[END_PART_74_{part_id}]]"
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
    print("Генераторы 7.1–7.3 и их результаты не изменялись.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
