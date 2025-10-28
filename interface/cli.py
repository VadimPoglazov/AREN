# cli.py
from core.aren_core import ArenCore

def run_cli():
    aren = ArenCore("config/aren_config.yaml")
    aren.start_session()
    while True:
        try:
            msg = input(f"{aren.user_name}: ")
            if msg.lower() in ["exit", "quit"]: break
            aren.talk(msg)
        except KeyboardInterrupt:
            break
    print("🟡 Session ended.")

if __name__ == "__main__":
    run_cli()
