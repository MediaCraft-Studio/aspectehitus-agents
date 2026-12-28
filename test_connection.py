import json
import urllib.request
import urllib.error
import time

URL = "http://127.0.0.1:9931/v1/chat/completions"

payload = {
    "messages": [
        {
            "role": "system",
            "content": "Ты — локальный ИИ-помощник компании Aspectehitus OÜ. Отвечай по-русски кратко и понятно."
        },
        {
            "role": "user",
            "content": "Представься и подтверди, что связь с локальным ИИ работает."
        }
    ],
    "temperature": 0.2,
    "max_tokens": 120,
    "stream": False
}

request = urllib.request.Request(
    URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

print("Подключаемся к Qwen3.5-4B...")

try:
    start = time.perf_counter()

    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    elapsed = time.perf_counter() - start

    print("\n=== ОТВЕТ МОДЕЛИ ===")
    print(result["choices"][0]["message"]["content"])

    print("\n=== СТАТИСТИКА ===")
    print(f"Модель: {result.get('model', 'не указана')}")
    print(f"HTTP: 200 OK")
    print(f"Время запроса: {elapsed:.2f} сек.")

    print("\nУСПЕХ: Python подключён к локальному ИИ!")

except urllib.error.URLError as error:
    print(f"\nОшибка подключения: {error}")

except (KeyError, ValueError, json.JSONDecodeError) as error:
    print(f"\nОшибка обработки ответа: {error}")

