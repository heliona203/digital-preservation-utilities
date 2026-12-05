"""Local operator settings. Personal settings must never be committed."""
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.json"

def load_config(path=CONFIG_PATH):
    path = Path(path)
    if not path.exists():
        return {"investigator": "", "default_output_directory": ""}
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("config.json must contain a JSON object")
    result = {}
    for key in ("investigator", "default_output_directory"):
        value = config.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"config.json: {key} must be a string")
        result[key] = value.strip()
    return result
