#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Изолированные mock-тесты генератора 7.6. Без AI Server."""

import hashlib
import re
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import run_stage7_subtask_76 as gen
from agents.coordinator_v2 import Coordinator


class FakeCoordinator:
    MAX_TOKENS = 350

    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def _request(self, messages):
        self.calls += 1
        if self.fail:
            raise RuntimeError("Искусственная ошибка mock-запроса")
        return {
            "model": "mock",
            "choices": [{
                "message": {"content": "mock answer"},
                "finish_reason": "stop",
            }],
        }


def make_scenario(
    number=1,
    requirement="DIRECTLY_SPECIFIED",
    testing="TEST_DEFINED",
    implementation="NOT_STARTED",
    action="Проверить выполнение предусмотренного требования.",
    expected="Получить ожидаемый результат проверки.",
    evidence="Сохранить журнал проверки и подтверждающие документы.",
):
    return (
        f"### Сценарий {number}. Проверка\n\n"
        f"Статус требования: {requirement}\n"
        f"Статус тестирования: {testing}\n"
        f"Статус реализации: {implementation}\n\n"
        f"Действие проверки:\n{action}\n\n"
        f"Ожидаемый результат:\n{expected}\n\n"
        f"Необходимые доказательства:\n{evidence}\n"
    )


class TestStage76Validation(unittest.TestCase):

    def setUp(self):
        self.part = {
            "id": "TEST",
            "title": "Тестовая часть",
            "min_words": 0,
            "required": [],
        }

    def valid_visible(self):
        return make_scenario()

    def test_empty_answer_rejected(self):
        ok, _ = gen.validate_part_content(self.part, "")
        self.assertFalse(ok)

    def test_missing_status_label_rejected(self):
        text = self.valid_visible().replace(
            "Статус тестирования: TEST_DEFINED\n", ""
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_valid_completion_marker_accepted(self):
        answer = self.valid_visible() + "\n[[END_PART_76_TEST]]"
        ok, _ = gen.validate_generated_part(self.part, answer)
        self.assertTrue(ok)

    def test_missing_completion_marker_rejected(self):
        ok, _ = gen.validate_generated_part(
            self.part, self.valid_visible()
        )
        self.assertFalse(ok)

    def test_missing_marker_accepted_only_after_valid_content_and_stop(self):
        ok, detail = gen.finalize_generated_part(
            self.part,
            self.valid_visible(),
            "stop",
        )
        self.assertTrue(ok, detail)
        self.assertEqual(" ".join(detail.split()), " ".join(self.valid_visible().split()))

    def test_missing_marker_rejected_when_finish_reason_is_length(self):
        ok, _ = gen.finalize_generated_part(
            self.part,
            self.valid_visible(),
            "length",
        )
        self.assertFalse(ok)

    def test_missing_marker_does_not_hide_content_errors(self):
        invalid = self.valid_visible().replace(
            "Статус тестирования:",
            "Стatus тестирования:",
        )
        ok, _ = gen.finalize_generated_part(
            self.part,
            invalid,
            "stop",
        )
        self.assertFalse(ok)

    def test_latin_characters_in_status_label_rejected(self):
        invalid = self.valid_visible().replace(
            "Статус тестирования:",
            "Стatus тестирования:",
        )
        ok, _ = gen.validate_part_content(self.part, invalid)
        self.assertFalse(ok)

    def test_trailing_text_after_marker_rejected(self):
        answer = (
            self.valid_visible()
            + "\n[[END_PART_76_TEST]]\nЛишний текст."
        )
        ok, _ = gen.validate_generated_part(self.part, answer)
        self.assertFalse(ok)

    def test_incomplete_response_marker_rejected(self):
        answer = (
            self.valid_visible()
            + "\n[Ответ может быть неполным: достигнут лимит]"
            + "\n[[END_PART_76_TEST]]"
        )
        ok, _ = gen.validate_generated_part(self.part, answer)
        self.assertFalse(ok)

    def test_forbidden_statuses_rejected(self):
        for token in (
            "TEST_EXECUTED",
            "IN_PROGRESS",
            "IMPLEMENTED",
            "VERIFIED",
        ):
            with self.subTest(token=token):
                text = self.valid_visible().replace(
                    "NOT_STARTED", token
                )
                ok, _ = gen.validate_part_content(self.part, text)
                self.assertFalse(ok)

    def test_invalid_requirement_status_rejected(self):
        text = self.valid_visible().replace(
            "DIRECTLY_SPECIFIED", "UNKNOWN_STATUS"
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_invalid_testing_status_rejected(self):
        text = self.valid_visible().replace(
            "TEST_DEFINED", "UNKNOWN_STATUS"
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_invalid_implementation_status_rejected(self):
        text = self.valid_visible().replace(
            "NOT_STARTED", "UNKNOWN_STATUS"
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_empty_required_fields_rejected(self):
        replacements = [
            (
                "Действие проверки:\nПроверить выполнение предусмотренного требования.",
                "Действие проверки:\n",
            ),
            (
                "Ожидаемый результат:\nПолучить ожидаемый результат проверки.",
                "Ожидаемый результат:\n",
            ),
            (
                "Необходимые доказательства:\nСохранить журнал проверки и подтверждающие документы.",
                "Необходимые доказательства:\n",
            ),
        ]

        for old, new in replacements:
            with self.subTest(field=old.splitlines()[0]):
                text = self.valid_visible().replace(old, new)
                ok, _ = gen.validate_part_content(self.part, text)
                self.assertFalse(ok)

    def test_wrong_scenario_number_rejected(self):
        text = self.valid_visible().replace(
            "Сценарий 1.", "Сценарий 2."
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_non_sequential_scenarios_rejected(self):
        text = (
            make_scenario(1)
            + "\n"
            + make_scenario(3)
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)

    def test_sequential_multiple_scenarios_accepted(self):
        text = make_scenario(1) + "\n" + make_scenario(2)
        ok, detail = gen.validate_part_content(self.part, text)
        self.assertTrue(ok, detail)

    def test_duplicate_status_line_rejected(self):
        text = self.valid_visible().replace(
            "Статус требования: DIRECTLY_SPECIFIED",
            "Статус требования: DIRECTLY_SPECIFIED\n"
            "Статус требования: OPEN",
        )
        ok, _ = gen.validate_part_content(self.part, text)
        self.assertFalse(ok)


class TestDocumentValidation(unittest.TestCase):

    def valid_results(self):
        results = []

        for part in gen.PARTS:
            action = (
                "Проверить выполнение требований проекта. "
                + " ".join(part["required"])
            )

            if part.get("id") == "01":
                actions = [
                    "Проверить безопасное хранение паролей, "
                    "доступ к ним и отсутствие раскрытия в журналах.",
                    "Проверить отзыв активных сессий и невозможность "
                    "продолжения доступа после отзыва.",
                    "Проверить требование «защита API», авторизацию "
                    "запросов и соблюдение ролевых ограничений.",
                    "Проверить требование «защита загружаемых файлов» "
                    "и ограничения доступа посторонних пользователей.",
                    "Проверить ограничение доступа к персональным данным "
                    "и разделение публичной и внутренней информации.",
                    "Проверить политики хранения и удаления информации, "
                    "категории, правила и ответственность без выдуманных сроков.",
                    "Проверить журналирование действий пользователей и AI-агентов, "
                    "полноту записей и защиту от несанкционированного изменения.",
                    "Проверить управление ролями и разрешениями, ограничения "
                    "AI-агентов и журналирование изменений прав.",
                ]
                answer = "\n\n".join(
                    make_scenario(number=index, action=scenario_action)
                    for index, scenario_action in enumerate(actions, 1)
                )
            else:
                answer = make_scenario(action=action)

            padding = "Дополнительное описание проверки. " * (
                part["min_words"] + 20
            )
            candidate = answer.rstrip() + "\n\n" + padding.strip()

            while len(re.findall(
                r"\b[\wА-Яа-яЁё-]+\b",
                candidate,
            )) < part["min_words"] + 10:
                candidate += " Дополнительное описание."

            results.append(candidate)

        return results

    def test_seven_parts_rejected(self):
        with self.assertRaises(RuntimeError):
            gen.build_document(["x"] * 7)

    def test_nine_parts_rejected(self):
        with self.assertRaises(RuntimeError):
            gen.build_document(["x"] * 9)

    def test_wrong_results_type_rejected(self):
        with self.assertRaises(RuntimeError):
            gen.build_document("not a list")

    def test_empty_part_rejected(self):
        results = self.valid_results()
        results[0] = ""
        with patch.object(gen, "render_evidence", return_value="evidence"):
            with self.assertRaises(RuntimeError):
                gen.build_document(results)

    def test_invalid_part_rejected(self):
        results = self.valid_results()
        results[0] = "Некорректный ответ."
        with patch.object(gen, "render_evidence", return_value="evidence"):
            with self.assertRaises(RuntimeError):
                gen.build_document(results)

    def test_eight_valid_parts_build_document(self):
        results = self.valid_results()

        with patch.object(
            gen, "render_evidence", return_value="### Проверенные основания"
        ):
            document = gen.build_document(results)

        gen.validate_document(document)
        self.assertIn(
            "### A. Требования, непосредственно предусмотренные Master Spec",
            document,
        )
        self.assertIn(
            "### B. Дополнительные предлагаемые условия безопасного запуска",
            document,
        )
        self.assertIn("Решение:** OPEN — ожидается решение владельца", document)
        self.assertIn("не является отчётом о выполненных тестах", document)
        self.assertNotIn("тестирование завершено", document.casefold())

        for index, part in enumerate(gen.PARTS, 1):
            self.assertEqual(
                document.count(f"## {index}. {part['title']}"),
                1,
            )

    def test_safe_atomic_replacement_keeps_old_document_on_invalid_input(self):
        results = self.valid_results()
        with patch.object(
            gen, "render_evidence", return_value="### Проверенные основания"
        ):
            document = gen.build_document(results)

        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            output = directory / "07-security-launch.md"
            output.write_bytes(b"old valid document")
            with (
                patch.object(gen, "RESULTS_DIR", directory),
                patch.object(gen, "OUTPUT_FILE", output),
            ):
                with self.assertRaises(RuntimeError):
                    gen.save_atomically("invalid", replace_existing=True)
                self.assertEqual(output.read_bytes(), b"old valid document")

                gen.save_atomically(document, replace_existing=True)
                written = output.read_text(encoding="utf-8")
                gen.validate_document(written)
                self.assertEqual(written, document)

    def test_document_wrong_order_rejected(self):
        results = self.valid_results()

        with patch.object(
            gen, "render_evidence", return_value="### Проверенные основания"
        ):
            document = gen.build_document(results)

        first = f"## 1. {gen.PARTS[0]['title']}"
        second = f"## 2. {gen.PARTS[1]['title']}"

        document = document.replace(first, "## TEMP. " + gen.PARTS[0]["title"])
        document = document.replace(second, first)
        document = document.replace(
            "## TEMP. " + gen.PARTS[0]["title"], second
        )

        with self.assertRaises(RuntimeError):
            gen.validate_document(document)


class TestCheckpointIsolation(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def test_checkpoint_round_trip(self):
        checkpoint = self.directory / "progress.json"
        parts = {"01": "mock result"}

        with (
            patch.object(gen, "RESULTS_DIR", self.directory),
            patch.object(gen, "CHECKPOINT_FILE", checkpoint),
        ):
            gen.save_progress(parts, "a" * 64)
            restored = gen.load_progress("a" * 64)

        self.assertEqual(restored, parts)

    def test_fingerprint_mismatch_rejected(self):
        checkpoint = self.directory / "progress.json"

        with (
            patch.object(gen, "RESULTS_DIR", self.directory),
            patch.object(gen, "CHECKPOINT_FILE", checkpoint),
        ):
            gen.save_progress({"01": "mock"}, "a" * 64)

            with self.assertRaises(RuntimeError):
                gen.load_progress("b" * 64)

        self.assertTrue(checkpoint.exists())

    def test_corrupt_checkpoint_preserved(self):
        checkpoint = self.directory / "progress.json"
        checkpoint.write_text("{broken", encoding="utf-8")

        with (
            patch.object(gen, "CHECKPOINT_FILE", checkpoint),
            self.assertRaises(RuntimeError),
        ):
            gen.load_progress("a" * 64)

        self.assertEqual(
            checkpoint.read_text(encoding="utf-8"),
            "{broken",
        )

    def test_checkpoint_old_file_survives_replace_failure(self):
        checkpoint = self.directory / "progress.json"
        old_data = '{"old": true}'

        checkpoint.write_text(old_data, encoding="utf-8")

        with (
            patch.object(gen, "RESULTS_DIR", self.directory),
            patch.object(gen, "CHECKPOINT_FILE", checkpoint),
            patch.object(gen.os, "replace", side_effect=OSError("mock failure")),
            self.assertRaises(OSError),
        ):
            gen.save_progress({"01": "new"}, "a" * 64)

        self.assertEqual(checkpoint.read_text(encoding="utf-8"), old_data)

        leftovers = list(
            self.directory.glob(".07-security-launch-progress-*.tmp")
        )
        self.assertEqual(leftovers, [])

    def test_atomic_output_does_not_overwrite(self):
        output = self.directory / "result.md"
        output.write_text("original", encoding="utf-8")

        with (
            patch.object(gen, "RESULTS_DIR", self.directory),
            patch.object(gen, "OUTPUT_FILE", output),
            self.assertRaises(FileExistsError),
        ):
            gen.save_atomically("replacement")

        self.assertEqual(output.read_text(encoding="utf-8"), "original")


class TestFingerprint(unittest.TestCase):

    def test_fingerprint_changes_when_dependency_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "agents").mkdir()
            (root / "config").mkdir()

            files = [
                root / "run_stage7_subtask_76.py",
                root / "run_stage7_subtask.py",
                root / "agents" / "coordinator.py",
                root / "agents" / "coordinator_v2.py",
                root / "agents" / "master_spec.py",
                root / "config" / "stage7_subtasks.json",
                root / "config" / "PROJECT_MASTER_SPEC.md",
            ]

            for path in files:
                path.write_text("fixture", encoding="utf-8")

            task_config = root / "config" / "stage7_subtasks.json"

            with (
                patch.object(gen, "ROOT", root),
                patch.object(gen, "TASKS_FILE", task_config),
            ):
                before = gen.spec_fingerprint()

                dependency = root / "agents" / "coordinator_v2.py"
                dependency.write_text("changed fixture", encoding="utf-8")

                after = gen.spec_fingerprint()

            self.assertNotEqual(before, after)
            self.assertEqual(len(before), 64)
            self.assertEqual(len(after), 64)


class TestCoordinatorMock(unittest.TestCase):

    def test_max_tokens_restored_after_success(self):
        fake = FakeCoordinator()

        result = Coordinator.ask_once(
            fake,
            "test",
            max_tokens=100,
            save_history=False,
            system_prompt_override="mock system",
        )

        self.assertEqual(result, "mock answer")
        self.assertEqual(fake.MAX_TOKENS, 350)
        self.assertEqual(fake.calls, 1)

    def test_max_tokens_restored_after_error(self):
        fake = FakeCoordinator(fail=True)

        with self.assertRaises(RuntimeError):
            Coordinator.ask_once(
                fake,
                "test",
                max_tokens=100,
                save_history=False,
                system_prompt_override="mock system",
            )

        self.assertEqual(fake.MAX_TOKENS, 350)
        self.assertEqual(fake.calls, 1)


class TestNoNetwork(unittest.TestCase):

    def test_validation_does_not_call_network(self):
        with patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("Network call prohibited in mock test"),
        ):
            ok, _ = gen.validate_part_content(
                {
                    "id": "TEST",
                    "title": "Test",
                    "min_words": 0,
                    "required": [],
                },
                make_scenario(),
            )
            self.assertTrue(ok)


class TestPart01Specialization(unittest.TestCase):

    def setUp(self):
        self.part = gen.PARTS[0]

    def scenarios(self):
        data = [
            (
                "безопасное хранение паролей",
                "Проверить безопасное хранение паролей, "
                "доступ к ним и отсутствие раскрытия в журналах.",
            ),
            (
                "отзыв активных сессий",
                "Проверить отзыв активных сессий и невозможность "
                "продолжения доступа после отзыва.",
            ),
            (
                "защита API",
                "Проверить требование «защита API», авторизацию "
                "запросов и соблюдение ролевых ограничений.",
            ),
            (
                "защита загружаемых файлов",
                "Проверить требование «защита загружаемых файлов» "
                "и ограничения доступа посторонних пользователей.",
            ),
            (
                "персональным данным",
                "Проверить ограничение доступа к персональным данным, "
                "разделение публичной и внутренней информации.",
            ),
            (
                "политики хранения и удаления информации",
                "Проверить наличие политики хранения и удаления информации, "
                "её охват, правила и ответственное исполнение; сроки и "
                "ответственного отметить OPEN, если они не определены.",
            ),
            (
                "журналирование действий пользователей и AI-агентов",
                "Проверить журналирование действий пользователей и AI-агентов, "
                "полноту и пригодность записей для контроля, а также защиту "
                "от несанкционированного изменения.",
            ),
            (
                "управление ролями и разрешениями",
                "Проверить управление ролями и разрешениями владельцем, "
                "ограничения ролей и AI-агентов, а также журналирование "
                "изменений прав.",
            ),
        ]

        result = []
        for number, (phrase, action) in enumerate(data, 1):
            result.append(
                make_scenario(
                    number=number,
                    action=action,
                    expected=(
                        "Проверка должна подтвердить соблюдение "
                        "установленных ограничений доступа. "
                        "При отсутствии подтверждения результат "
                        "остаётся открытым."
                    ),
                    evidence=(
                        "Предстоит получить результаты проверки, "
                        "соответствующие записи и подтверждающие "
                        "документы. Не считать их существующими заранее."
                    ),
                )
            )
        return result

    def valid_visible(self):
        return "\n".join(self.scenarios())

    def test_valid_eight_scenarios_accepted(self):
        ok, detail = gen.validate_part_content(
            self.part, self.valid_visible()
        )
        self.assertTrue(ok, detail)

    def test_prompt_contains_eight_ordered_scenarios(self):
        prompt = gen.build_prompt(self.part)
        self.assertEqual(prompt.count("### Сценарий "), 8)

        phrases = [
            "безопасное хранение паролей",
            "отзыв активных сессий",
            "защита API",
            "защита загружаемых файлов",
            "персональным данным",
            "политики хранения и удаления информации",
            "журналирование действий пользователей и AI-агентов",
            "управление ролями и разрешениями",
        ]
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.casefold(), prompt.casefold())

    def test_prompt_has_eight_complete_status_sets(self):
        prompt = gen.build_prompt(self.part)

        for label in gen.STATUS_LABELS:
            with self.subTest(label=label):
                self.assertEqual(prompt.count(label), 8)

        self.assertEqual(prompt.count("Действие проверки:"), 8)
        self.assertEqual(prompt.count("Ожидаемый результат:"), 8)
        self.assertEqual(prompt.count("Необходимые доказательства:"), 8)

    def test_prompt_has_exact_phrase_in_each_scenario(self):
        import re

        prompt = gen.build_prompt(self.part)
        phrases = [
            "безопасное хранение паролей",
            "отзыв активных сессий",
            "защита API",
            "защита загружаемых файлов",
            "персональным данным",
            "политики хранения и удаления информации",
            "журналирование действий пользователей и AI-агентов",
            "управление ролями и разрешениями",
        ]

        headings = list(re.finditer(
            r"(?m)^### Сценарий [1-8]\.",
            prompt,
        ))

        self.assertEqual(len(headings), 8)

        for index, phrase in enumerate(phrases):
            end = (
                headings[index + 1].start()
                if index + 1 < len(headings)
                else len(prompt)
            )
            block = prompt[headings[index].start():end]

            with self.subTest(scenario=index + 1):
                self.assertIn(phrase.casefold(), block.casefold())

    def test_retry_rebuilds_entire_part01(self):
        prompt = gen.build_prompt(self.part)
        retry = gen.build_retry_prompt(
            self.part,
            prompt,
            "Сценарий 2: повторяется статус тестирования",
        )

        self.assertIn("ПОВТОРНАЯ ПОПЫТКА", retry)
        self.assertIn("ПОЛНАЯ ПЕРЕГЕНЕРАЦИЯ", retry)
        self.assertIn("с первой строки", retry)
        self.assertIn("повторяется статус тестирования", retry)
        self.assertEqual(retry.count("### Сценарий "), 8)

    def test_retry_preserves_other_part_prompt_behavior(self):
        part = {
            "id": "02",
            "title": "Резервное копирование",
        }
        prompt = "Исходное задание."
        retry = gen.build_retry_prompt(
            part,
            prompt,
            "Не хватает обязательного пункта",
        )

        self.assertIn(prompt, retry)
        self.assertIn("сформируй ответ заново", retry)
        self.assertIn("Не хватает обязательного пункта", retry)

    def test_seven_scenarios_rejected(self):
        scenarios = self.scenarios()[:7]
        ok, detail = gen.validate_part_content(
            self.part, "\n".join(scenarios)
        )
        self.assertFalse(ok)
        self.assertIn("ровно 8", detail)

    def test_nine_scenarios_rejected(self):
        scenarios = self.scenarios()
        scenarios.append(
            make_scenario(
                number=9,
                action="Дополнительная проверка без нового требования.",
            )
        )
        ok, detail = gen.validate_part_content(
            self.part, "\n".join(scenarios)
        )
        self.assertFalse(ok)
        self.assertIn("ровно 8", detail)

    def test_required_phrase_must_be_in_its_own_scenario(self):
        scenarios = self.scenarios()
        scenarios[0] = scenarios[0].replace(
            "безопасное хранение паролей",
            "проверку механизма хранения учетных данных",
        )
        scenarios[1] = scenarios[1].replace(
            "отзыв активных сессий",
            "отзыв активных сессий и безопасное хранение паролей",
        )

        ok, detail = gen.validate_part_content(
            self.part, "\n".join(scenarios)
        )
        self.assertFalse(ok)
        self.assertIn("поле «Действие проверки» своего сценария", detail)

    def test_phrase_only_in_expected_result_is_rejected(self):
        scenarios = self.scenarios()
        phrase = self.part["required"][0]
        scenarios[0] = scenarios[0].replace(
            "Проверить безопасное хранение паролей, ",
            "Проверить предусмотренные ограничения доступа, ",
        ).replace(
            "Ожидаемый результат:\n",
            f"Ожидаемый результат:\nПодтвердить {phrase}. ",
        )

        ok, detail = gen.validate_part_content(
            self.part, "\n".join(scenarios)
        )
        self.assertFalse(ok)
        self.assertIn("Действие проверки", detail)

    def test_phrase_in_another_scenario_action_is_rejected(self):
        scenarios = self.scenarios()
        phrase = self.part["required"][0]
        scenarios[0] = scenarios[0].replace(
            "Проверить безопасное хранение паролей, ",
            "Проверить предусмотренные ограничения доступа, ",
        )
        scenarios[1] = scenarios[1].replace(
            "Проверить отзыв активных сессий",
            f"Проверить {phrase} и отзыв активных сессий",
        )

        ok, detail = gen.validate_part_content(
            self.part, "\n".join(scenarios)
        )
        self.assertFalse(ok)
        self.assertIn("своего сценария", detail)


class TestRequiredPhrasesInActions(unittest.TestCase):

    @staticmethod
    def make_part_answer(part, put_required_in_action=True):
        phrases = " ".join(part["required"])
        filler = " Проверить предусмотренные параметры и доступ. " * 24
        action = (
            "Проверь " + phrases + "." if put_required_in_action
            else "Проверь предусмотренные параметры и доступ."
        ) + filler
        expected = (
            "Ожидается соблюдение проверяемых требований. "
            + ("" if put_required_in_action else phrases)
            + " Проверка не считается выполненной заранее."
        )
        return make_scenario(
            action=action,
            expected=expected,
            evidence="Предстоит получить будущие результаты проверки.",
        )

    def test_parts_02_to_07_reject_phrases_only_in_expected_result(self):
        for part in gen.PARTS[1:7]:
            with self.subTest(part=part["id"]):
                answer = self.make_part_answer(
                    part, put_required_in_action=False
                )
                ok, detail = gen.validate_part_content(part, answer)
                self.assertFalse(ok)
                self.assertIn("Действие проверки", detail)

    def test_parts_02_to_07_accept_phrases_in_actions(self):
        for part in gen.PARTS[1:7]:
            with self.subTest(part=part["id"]):
                answer = self.make_part_answer(part)
                ok, detail = gen.validate_part_content(part, answer)
                self.assertTrue(ok, detail)

    def test_action_phrase_comparison_ignores_case_and_repeated_spaces(self):
        part = gen.PARTS[1]
        phrases = part["required"]
        first = phrases[0].upper().replace(" ", "  ")
        action = "Проверь " + first + ". " + " ".join(phrases[1:])
        action += " Проверить предусмотренные параметры доступа. " * 24
        answer = make_scenario(
            action=action,
            expected="Ожидаемый результат проверки требований.",
            evidence="Предстоит получить результаты проверки.",
        )

        ok, detail = gen.validate_part_content(part, answer)
        self.assertTrue(ok, detail)

    def test_common_prompt_lists_each_required_phrase_for_parts_02_to_07(self):
        for part in gen.PARTS[1:7]:
            with self.subTest(part=part["id"]):
                prompt = gen.build_prompt(part)
                for phrase in part["required"]:
                    self.assertIn(phrase, prompt)
                self.assertIn("ОБЯЗАТЕЛЬНЫЕ ФОРМУЛИРОВКИ", prompt)
                self.assertIn("поле «Действие проверки»", prompt)

    def test_part08_keeps_its_special_action_validation(self):
        part = gen.PARTS[7]
        phrases = " ".join(part["required"])
        answer = make_scenario(
            action="Проверить предусмотренные сценарии и поля. " * 24,
            expected=(
                "Ожидаемый результат: " + phrases + ". "
                + "Проверка остаётся планируемой. " * 20
            ),
            evidence="Предстоит получить результаты проверки.",
        )

        ok, detail = gen.validate_part_content(part, answer)
        self.assertTrue(ok, detail)
        self.assertNotIn(
            "ОБЯЗАТЕЛЬНЫЕ ФОРМУЛИРОВКИ ДЛЯ ДЕЙСТВИЯ",
            gen.build_prompt(part),
        )

    def test_part06_prompt_covers_master_spec_form_requirements(self):
        prompt = gen.build_prompt(gen.PARTS[5]).casefold()
        prompt = " ".join(prompt.split())
        for phrase in (
            "серверную валидацию обязательных полей",
            "формат телефона",
            "необязательного email",
            "защиту от спам-заявок",
            "ограничение частоты отправки форм",
            "допустимые типы файлов",
            "размеры вложений",
            "защиту от вредоносных вложений",
            "безопасную обработку пользовательского текста",
            "согласие клиента с политикой конфиденциальности",
            "неутверждённым внешним сервисам",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_part08_owner_launch_decision_must_be_proposed(self):
        part = gen.PARTS[7]
        phrases = " ".join(part["required"])
        answer = make_scenario(
            requirement="DIRECTLY_SPECIFIED",
            testing="TEST_DEFINED",
            action=("Проверь отдельное разрешение владельца. " * 20),
            expected=(phrases + " " + "Проверка остаётся планируемой. " * 20),
            evidence="Предстоит получить фактические доказательства.",
        ).replace(
            "### Сценарий 1. Проверка",
            "### Сценарий 1. Получение отдельного разрешения владельца на запуск",
        )
        ok, detail = gen.validate_part_content(part, answer)
        self.assertFalse(ok)
        self.assertIn("должно быть PROPOSED / TEST_PROPOSAL", detail)

        answer = answer.replace(
            "Статус требования: DIRECTLY_SPECIFIED",
            "Статус требования: PROPOSED",
        ).replace(
            "Статус тестирования: TEST_DEFINED",
            "Статус тестирования: TEST_PROPOSAL",
        )
        ok, detail = gen.validate_part_content(part, answer)
        self.assertTrue(ok, detail)

    def test_part08_critical_issue_gate_must_be_proposed(self):
        part = gen.PARTS[7]
        phrases = " ".join(part["required"])
        answer = make_scenario(
            requirement="DIRECTLY_SPECIFIED",
            testing="TEST_DEFINED",
            action=("Оцени критические проблемы безопасности. " * 20),
            expected=(phrases + " " + "Проверка остаётся планируемой. " * 20),
            evidence="Предстоит получить фактические доказательства.",
        ).replace(
            "### Сценарий 1. Проверка",
            "### Сценарий 1. Предлагаемая оценка критических проблем безопасности",
        )
        ok, detail = gen.validate_part_content(part, answer)
        self.assertFalse(ok)
        self.assertIn("должно быть PROPOSED / TEST_PROPOSAL", detail)

        answer = answer.replace(
            "Статус требования: DIRECTLY_SPECIFIED",
            "Статус требования: PROPOSED",
        ).replace(
            "Статус тестирования: TEST_DEFINED",
            "Статус тестирования: TEST_PROPOSAL",
        )
        ok, detail = gen.validate_part_content(part, answer)
        self.assertTrue(ok, detail)

    def test_retry_prompts_contain_real_line_breaks(self):
        part01_retry = gen.build_retry_prompt(
            gen.PARTS[0], "Исходный промпт", "ошибка"
        )
        part02_retry = gen.build_retry_prompt(
            gen.PARTS[1], "Исходный промпт", "ошибка"
        )

        self.assertIn("Исходный промпт\n\nПОВТОРНАЯ ПОПЫТКА", part01_retry)
        self.assertIn("Исходный промпт\n\nПОВТОРНАЯ ПОПЫТКА", part02_retry)
        self.assertNotIn("\\n", part01_retry)
        self.assertNotIn("\\n", part02_retry)


if __name__ == "__main__":
    unittest.main(verbosity=2)

