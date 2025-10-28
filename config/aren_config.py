import yaml
from pathlib import Path

CONFIG_PATH = Path("config/aren_config.yaml")

def load_config():
    """Load YAML configuration for AREN."""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

CONFIG = load_config()

# Convenient accessors
SYSTEM = CONFIG.get("system", {})
MODEL = CONFIG.get("model", {})
MEMORY = CONFIG.get("memory", {})
PROMPT = CONFIG.get("prompt", "")

# Expose important values directly
AREN_NAME = SYSTEM.get("name", "AREN")
MODEL_PATH = MODEL.get("path")
TEMPERATURE = SYSTEM.get("temperature", 0.7)
MAX_TOKENS = SYSTEM.get("max_tokens", 512)
