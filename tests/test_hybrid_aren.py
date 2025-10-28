from core.aren_core import ArenCore

CONFIG_PATH = "config/aren_config.yaml"  # путь к вашему конфигу

def test_aren_hybrid():
    aren = ArenCore(CONFIG_PATH)

    # Симулируем запуск сессии
    print("=== Start Session ===")
    # Вводим имя, которое HybridLLM должен распознать
    user_input_name = "Котик-Муркотик"
    detected_name = aren.handle_user_name(user_input_name)
    print(f"[DEBUG] Detected name: {detected_name}")

    # Устанавливаем имя в сессию
    aren.user_name = detected_name or "User"
    aren.user_info = aren.memory.get_user(aren.user_name) or {"language": "ru"}

    print(f"Aren: Hello {aren.user_name}, how are you today?")

    # Симуляция разговора
    user_messages = [
        "Так себе настроение",
        "А у тебя как дела?",
        "Что ты думаешь о погоде?"
    ]

    for msg in user_messages:
        print(f"{aren.user_name}: {msg}")
        response = aren.talk(msg)
        print(f"Aren: {response}\n")

if __name__ == "__main__":
    test_aren_hybrid()
