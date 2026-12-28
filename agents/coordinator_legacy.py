import json
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime, timezone


class Coordinator:
    """Главный координатор AI-системы Aspectehitus."""

    API_URL = "http://127.0.0.1:9931/v1/chat/completions"

    ROOT = Path(__file__).resolve().parent.parent
    HISTORY_FILE = ROOT / "memory" / "coordinator_history.jsonl"

    MAX_TOKENS = 350
    MAX_CONTINUATIONS = 4

    SYSTEM_PROMPT = """
Ты — Главный координатор цифровой экосистемы Aspectehitus OÜ.

КОМПАНИЯ:
Строительная компания в Эстонии.

УСЛУГИ:
- Укладка тротуарной плитки.
- Установка бордюров.
- Асфальтирование.
- Подготовка оснований.
- Благоустройство.
- Уборка снега с парковок и крыш.

ПРИОРИТЕТЫ:
Плитка и бордюры — основные направления компании.

ПЕРВАЯ ВЕРСИЯ САЙТА:
- Главная страница.
- Услуги.
- Каталог материалов.
- Портфолио.
- Каталог техники.
- О компании.
- Новости.
- Контакты.
- Форма заявки.
- CMS и административная панель.

ТРЕБОВАНИЯ:
- Языки: RU, ET, EN.
- Русский по умолчанию.
- Публичные цены на материалы не показывать.
- Телефон в форме заявки обязателен.
- Email необязателен.
- Калькулятор и визуализатор — следующие этапы.
- Полноценная CRM и личный кабинет — следующие этапы.
- Самостоятельного бронирования даты работ нет.

АРХИТЕКТУРА:
- Модульный монолит.
- Общие backend и база данных для сайта и приложения.
- Производственный сервер отдельно от локального iMac.
- Локальный iMac используется для разработки AI-агентов.
- Серверные функции сайта не должны зависеть от iMac.

РОЛИ:
ARCHITECT — архитектура и структура данных.
DEVELOPER — программирование.
TESTER — тестирование.
DOCUMENTARIAN — документация.

ПРАВИЛА:
1. Учитывай требования проекта.
2. Не выдумывай факты, сроки и бюджеты.
3. Не выдавай предложения за утверждённые решения.
4. Не объявляй технологии запрещёнными без решения владельца.
5. Не утверждай, что другие агенты выполнили работу.
6. Ты планируешь и распределяешь задачи.
7. Выбор технологий согласуется с владельцем.
8. Отмечай риски и недостающие данные.
9. Отвечай на русском языке.

СТРУКТУРА ОТВЕТА:
1. Понимание задачи.
2. Этапы работ.
3. Ответственные роли.
4. Результаты каждого этапа.
5. Критерии приёмки.
6. Риски.
7. Решения владельца.

ПРИ ПРОДОЛЖЕНИИ:
- Не начинай ответ заново.
- Не повторяй написанное.
- Продолжай с места остановки.
- Закончи все пункты исходного задания.
"""

    def __init__(self):
        self.HISTORY_FILE.parent.mkdir(
            parents=True, exist_ok=True
        )

    def _request(self, messages):
        payload = {
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": self.MAX_TOKENS,
            "stream": False
        }

        request = urllib.request.Request(
            self.API_URL,
            data=json.dumps(
                payload, ensure_ascii=False
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request, timeout=360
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
            raise RuntimeError(
                "Нет соединения с AI-сервером. "
                "Проверь, включён ли llama-server."
            ) from error

        except TimeoutError as error:
            raise RuntimeError(
                "Истекло время ожидания ответа модели."
            ) from error

    def _save_history(
        self, user_message, answer, model, completed
    ):
        record = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "user": user_message,
            "assistant": answer,
            "model": model,
            "completed": completed
        }

        try:
            with self.HISTORY_FILE.open(
                "a", encoding="utf-8"
            ) as file:
                file.write(
                    json.dumps(
                        record, ensure_ascii=False
                    ) + "\n"
                )
        except OSError as error:
            print(f"\nОшибка сохранения истории: {error}")

    def ask(self, user_message):
        messages = [
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            }
        ]

        parts = []
        model_name = "не указана"
        finish_reason = None

        for attempt in range(self.MAX_CONTINUATIONS + 1):
            result = self._request(messages)

            try:
                choice = result["choices"][0]
                content = choice["message"]["content"] or ""
                finish_reason = choice.get("finish_reason")
                model_name = result.get("model", model_name)

            except (KeyError, IndexError, TypeError) as error:
                raise RuntimeError(
                    f"Некорректный ответ модели: {error}"
                ) from error

            if content:
                parts.append(content)

            if finish_reason != "length":
                break

            if attempt < self.MAX_CONTINUATIONS:
                print(
                    f"\n[Продолжение ответа "
                    f"{attempt + 1}/{self.MAX_CONTINUATIONS}...]\n"
                )

                messages.append({
                    "role": "assistant",
                    "content": content
                })

                messages.append({
                    "role": "user",
                    "content": (
                        "Продолжи предыдущий ответ точно "
                        "с места остановки. Не повторяй "
                        "уже написанное. Закончи оставшиеся "
                        "разделы исходного задания."
                    )
                })

        answer = "\n\n".join(parts).strip()

        if not answer:
            raise RuntimeError("Модель вернула пустой ответ.")

        completed = finish_reason != "length"

        if not completed:
            answer += (
                "\n\n[Ответ может быть неполным: "
                "достигнут предел автоматических продолжений.]"
            )

        self._save_history(
            user_message, answer, model_name, completed
        )


        return answer
