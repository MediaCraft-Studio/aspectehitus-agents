from agents.coordinator_legacy import Coordinator as BaseCoordinator
from agents.master_spec import (
    load_master_spec,
    build_evidence_context,
)


class Coordinator(BaseCoordinator):
    """Координатор с выборочной загрузкой Master Spec."""

    MAX_CONTINUATIONS = 4

    def ask(
        self,
        user_message,
        spec_sections=None,
        evidence_requirements=None,
    ):
        # Сохраняем совместимость со старыми сценариями.
        system_prompt = self.SYSTEM_PROMPT + chr(10) * 2 + self.QUALITY_RULES

        # При необходимости добавляем выбранные разделы Master Spec.
        if spec_sections is not None:
            master_context = load_master_spec(spec_sections)
            system_prompt += "\n\n" + master_context

        if evidence_requirements is not None:
            evidence_context = build_evidence_context(
                evidence_requirements
            )
            system_prompt += "\n\n" + evidence_context

        parts = []
        last_content = ""
        model_name = "не указана"
        finish_reason = None
        continuation_error = None

        for attempt in range(self.MAX_CONTINUATIONS + 1):
            if attempt == 0:
                messages = [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ]

            else:
                headings = []

                for part in parts:
                    for line in part.splitlines():
                        line = line.strip()
                        if line.startswith("#"):
                            if line not in headings:
                                headings.append(line[:120])

                written_sections = "\n".join(headings[-20:])

                messages = [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_message
                    },
                    {
                        "role": "assistant",
                        "content": last_content
                    },
                    {
                        "role": "user",
                        "content": (
                            "Продолжи исходное задание с места "
                            "остановки. Не повторяй предыдущий текст.\n\n"
                            "Уже написанные разделы:\n"
                            + written_sections
                            + "\n\nЗаверши оставшиеся разделы. "
                            "Сохраняй исходную структуру и требования."
                        )
                    }
                ]

                print(
                    f"\n[Продолжение ответа "
                    f"{attempt}/{self.MAX_CONTINUATIONS}...]\n"
                )

            try:
                result = self._request(messages)

            except RuntimeError as error:
                if not parts:
                    raise

                continuation_error = str(error)
                finish_reason = "error"
                break

            try:
                choice = result["choices"][0]
                content = choice["message"]["content"] or ""
                finish_reason = choice.get("finish_reason")
                model_name = result.get("model", model_name)

            except (KeyError, IndexError, TypeError) as error:
                if not parts:
                    raise RuntimeError(
                        f"Некорректный ответ модели: {error}"
                    ) from error

                continuation_error = str(error)
                finish_reason = "error"
                break

            if content:
                parts.append(content)
                last_content = content

            if finish_reason != "length":
                break

        answer = "\n\n".join(parts).strip()

        if not answer:
            raise RuntimeError("Модель вернула пустой ответ.")

        completed = (
            finish_reason != "length"
            and finish_reason != "error"
        )

        if not completed:
            reason = (
                f" Ошибка продолжения: {continuation_error}"
                if continuation_error
                else ""
            )

            answer += (
                "\n\n[Ответ может быть неполным:"
                + reason
                + "]"
            )

        self._save_history(
            user_message,
            answer,
            model_name,
            completed
        )

        return answer


    COMPACT_SYSTEM_PROMPT = """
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

    QUALITY_RULES = """
ОБЯЗАТЕЛЬНЫЙ ПРОТОКОЛ КАЧЕСТВА:

1. Изучи задание и все переданные требования до начала ответа.
2. Master Spec — главный источник требований проекта.
3. Не пропускай обязательные пункты задания.
4. Не выдумывай функции, характеристики, цены, сроки,
   бюджеты и сведения о компании.
5. Разделяй утверждённые решения, предложения
   и открытые вопросы.
6. Не представляй предложения как утверждённые решения.
7. Соблюдай заданную структуру и порядок разделов.
8. Каждый обязательный раздел должен иметь законченный ответ.
9. Равномерно распределяй объём ответа между всеми пунктами.
10. Не выдавай план за выполненную работу.
11. Не заявляй о проведении тестов без фактических результатов.
12. Проверяй полноту и согласованность ответа перед завершением.
13. Если ответ не помещается в лимит, явно указывай,
    какие пункты остались незавершёнными.
14. Не скрывай пропуски и неопределённость.
15. Окончательное утверждение решений принадлежит владельцу.
16. Каждое существенное утверждение о требованиях проекта
    должно иметь номер раздела и точную цитату из Master Spec.
17. Не придумывай цитаты и не изменяй исходную формулировку.
18. Если точную цитату найти нельзя, укажи НЕ ОПРЕДЕЛЕНО.
19. Различай прямые требования Master Spec и собственные предложения.
20. Нельзя называть прямо указанное требование предложением.
21. Не объявляй собственную идею подтверждённым требованием.
22. Проверяй соответствие цитаты указанному номеру раздела.
23. Используй блок проверенных источников, подготовленный Python.
24. Не изменяй дословные цитаты, полученные от Python.
25. DIRECTLY_SPECIFIED означает наличие требования в спецификации,
    но не доказывает отдельное утверждение владельцем.
26. Не придумывай цитаты и ссылки на разделы.
27. Если источник отсутствует, указывай NOT_SPECIFIED.

""".strip()

    def ask_once(
        self,
        user_message,
        spec_sections=None,
        max_tokens=700,
        save_history=True,
        evidence_requirements=None,
        system_prompt_override=None,
    ):
        """Выполняет один запрос без автоматического продолжения."""

        if not isinstance(max_tokens, int) or max_tokens < 1:
            raise ValueError("max_tokens должен быть положительным целым числом.")

        if system_prompt_override is not None:
            if (
                not isinstance(system_prompt_override, str)
                or not system_prompt_override.strip()
            ):
                raise ValueError(
                    "system_prompt_override должен быть "
                    "непустой строкой."
                )
            system_prompt = system_prompt_override
        else:
            system_prompt = (
                self.COMPACT_SYSTEM_PROMPT
                + chr(10) * 2
                + self.QUALITY_RULES
            )

            if spec_sections is not None:
                master_context = load_master_spec(spec_sections)
                system_prompt += "\n\n" + master_context

            if evidence_requirements is not None:
                evidence_context = build_evidence_context(
                    evidence_requirements
                )
                system_prompt += "\n\n" + evidence_context

        messages = [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ]

        previous_max_tokens = self.MAX_TOKENS
        self.MAX_TOKENS = max_tokens

        try:
            result = self._request(messages)
        finally:
            self.MAX_TOKENS = previous_max_tokens

        try:
            choice = result["choices"][0]
            answer = choice["message"]["content"] or ""
            finish_reason = choice.get("finish_reason")
            model_name = result.get("model", "не указана")
        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError(
                f"Некорректный ответ модели: {error}"
            ) from error

        if not answer.strip():
            raise RuntimeError("Модель вернула пустой ответ.")

        completed = finish_reason != "length"

        if not completed:
            answer += (
                "\n\n[Ответ может быть неполным: "
                "достигнут лимит генерации одного запроса.]"
            )

        if save_history:
            self._save_history(
                user_message,
                answer,
                model_name,
                completed,
            )

        return answer
