from agents.coordinator import Coordinator


def main():
    coordinator = Coordinator()

    print("\n===================================")
    print(" ASPECTEHITUS AI COORDINATOR")
    print(" Локальный главный координатор")
    print("===================================")
    print("Для выхода введи: exit\n")

    while True:
        task = input("Твоя задача: ").strip()

        if task.lower() in ("exit", "quit", "выход"):
            print("Работа координатора завершена.")
            break

        if not task:
            continue

        print("\nКоординатор анализирует задачу...\n")

        try:
            answer = coordinator.ask(task)
            print("=== РЕШЕНИЕ КООРДИНАТОРА ===")
            print(answer)
        except RuntimeError as error:
            print(f"Ошибка: {error}")

        print()


if __name__ == "__main__":
    main()
