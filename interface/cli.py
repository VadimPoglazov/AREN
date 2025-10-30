import sys
from core.aren_core import ArenCore


def run_cli():
    """
    Simple CLI interface for Aren.
    - Type messages to talk to Aren.
    - Type '/online <message>' to send via online Gemini API.
    - Type 'exit' or 'quit' to close the session.
    """

    # Initialize core system
    try:
        aren = ArenCore("config/aren_config.yaml")
    except Exception as e:
        print(f"[CLI] Failed to initialize ArenCore: {e}")
        sys.exit(1)

    # Start session
    print("🟢 Aren ready. What’s your name?")
    user_name = input("You: ").strip()
    aren.user_name = user_name or "User"
    print(f"Aren: Hello {aren.user_name}!")

    # Main loop
    while True:
        try:
            user_message = input(f"{aren.user_name}: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n🟡 Session ended.")
            break

        if not user_message:
            continue

        if user_message.lower() in ("exit", "quit"):
            print("🟡 Session ended.")
            break

        # detect /online command
        use_online = False
        if user_message.startswith("/online "):
            use_online = True
            user_message = user_message[len("/online "):].strip()

        # generate response
        try:
            response = aren.talk(user_message, use_online=use_online)
            print(f"Aren: {response}")
        except Exception as e:
            print(f"[CLI] Error: {e}")


if __name__ == "__main__":
    run_cli()
