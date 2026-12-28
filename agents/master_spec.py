"""Загрузка выбранных разделов главной спецификации Aspectehitus."""

import re
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parent.parent
MASTER_SPEC_FILE = ROOT / "config" / "PROJECT_MASTER_SPEC.md"

SECTION_PATTERN = re.compile(
    r"(?m)^# (?P<number>\d+)\.\s+(?P<title>.+?)\s*$"
)


def _read_spec():
    if not MASTER_SPEC_FILE.exists():
        raise FileNotFoundError(
            f"Не найдена главная спецификация: {MASTER_SPEC_FILE}"
        )

    text = MASTER_SPEC_FILE.read_text(encoding="utf-8")
    matches = list(SECTION_PATTERN.finditer(text))

    if not matches:
        raise ValueError(
            "В Master Spec не найдены нумерованные разделы."
        )

    sections = {}

    for index, match in enumerate(matches):
        number = int(match.group("number"))

        if number in sections:
            raise ValueError(
                f"Повторяется номер раздела: {number}"
            )

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        sections[number] = {
            "title": match.group("title").strip(),
            "content": text[match.start():end].strip(),
        }

    return text, matches, sections


def available_sections():
    """Возвращает номера и названия всех разделов."""
    _, _, sections = _read_spec()

    return [
        (number, data["title"])
        for number, data in sorted(sections.items())
    ]


def load_master_spec(
    section_ids: Iterable[int],
    include_document_header: bool = True,
):
    """Загружает только запрошенные разделы Master Spec."""
    requested = list(dict.fromkeys(section_ids))

    if not requested:
        raise ValueError(
            "Не указаны разделы Master Spec для загрузки."
        )

    text, matches, sections = _read_spec()

    missing = [
        number
        for number in requested
        if number not in sections
    ]

    if missing:
        raise ValueError(
            f"В Master Spec отсутствуют разделы: {missing}"
        )

    output = [
        "# КОНТЕКСТ ИЗ MASTER PROJECT SPECIFICATION",
        "Используй эти разделы как источник требований проекта.",
        "Не изменяй утверждённые требования по собственному усмотрению.",
    ]

    if include_document_header:
        header = text[:matches[0].start()].strip()
        if header:
            output.extend([
                "",
                "## Паспорт документа",
                header,
            ])

    output.extend([
        "",
        "## Выбранные разделы",
    ])

    for number in requested:
        output.extend([
            "",
            sections[number]["content"],
        ])

    return "\n".join(output)


def validate_master_spec():
    """Проверяет наличие всех 32 ожидаемых разделов."""
    _, _, sections = _read_spec()

    expected = set(range(1, 33))
    actual = set(sections)

    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)

    return {
        "count": len(sections),
        "missing": missing,
        "unexpected": unexpected,
        "valid": not missing and not unexpected,
    }


def find_evidence(section_id: int, search_text: str):
    """
    Находит точную строку-источник в указанном разделе Master Spec.

    Возвращает исходную формулировку без перефразирования.
    """
    if not isinstance(section_id, int):
        raise TypeError("Номер раздела должен быть целым числом.")

    if not search_text or not search_text.strip():
        raise ValueError("Поисковая фраза не может быть пустой.")

    _, _, sections = _read_spec()

    if section_id not in sections:
        raise ValueError(
            f"Раздел {section_id} отсутствует в Master Spec."
        )

    section = sections[section_id]

    matches = [
        line.strip()
        for line in section["content"].splitlines()
        if search_text.casefold() in line.casefold()
    ]

    if len(matches) == 0:
        raise ValueError(
            f"Источник не найден в разделе {section_id}: {search_text}"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Найдено несколько совпадений в разделе {section_id}: "
            f"{search_text}. Уточни поисковую фразу."
        )

    return {
        "status": "DIRECTLY_SPECIFIED",
        "section": section_id,
        "section_title": section["title"],
        "quote": matches[0],
    }


def build_evidence_context(requirements: Iterable[dict]):
    """
    Формирует проверяемый контекст источников для AI-агентов.

    Каждый элемент должен содержать:
    feature, section, search_text.
    """
    requirements = list(requirements)

    if not requirements:
        raise ValueError("Не переданы требования для поиска источников.")

    output = [
        "# ПРОВЕРЕННЫЕ ИСТОЧНИКИ MASTER SPEC",
        "",
        "Ниже приведены оригинальные формулировки документа.",
        "Не изменяй цитаты и не приписывай им другой смысл.",
        "DIRECTLY_SPECIFIED означает наличие текста в спецификации,",
        "но не заменяет отдельное утверждение владельцем.",
    ]

    for item in requirements:
        feature = item["feature"]
        evidence = find_evidence(
            item["section"],
            item["search_text"],
        )

        output.extend([
            "",
            f"## {feature}",
            f"Статус источника: {evidence['status']}",
            f"Раздел: {evidence['section']}",
            f"Название раздела: {evidence['section_title']}",
            f"Дословная цитата: {evidence['quote']}",
        ])

    return "\n".join(output)
