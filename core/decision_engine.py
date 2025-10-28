# decision_engine.py
# Simple routing heuristics

def select_model(user_message: str, config: dict) -> str:
    """
    Decide whether to use local or remote model.
    """
    words = user_message.split()
    keywords = config["routing"]["complexity_keywords"]
    if any(k in user_message.lower() for k in keywords):
        return "remote"
    if len(words) < config["routing"]["short_len"]:
        return "local"
    if len(words) > config["routing"]["long_len"]:
        return "remote"
    return "local"
