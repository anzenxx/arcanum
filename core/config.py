"""
Global config stored in config.json next to the executable.
Handles API key, typography defaults, and UI preferences.
"""

import json
import os
import sys


def _base_dir() -> str:
    """Return the base directory for config.json.

    - When running as a PyInstaller .exe: directory of the .exe file.
    - When running from source: project root (parent of core/).
    """
    if getattr(sys, "frozen", False):
        # PyInstaller sets sys.frozen = True; sys.executable = path to .exe
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


CONFIG_PATH = os.path.join(_base_dir(), "config.json")

DEFAULTS = {
    "api_key": "",
    "model": "claude-sonnet-4-5",
    "poll_interval": 15,
    "output_dir": "",
    "prompt_caching": True,
    # Typography (global)
    "quotes": "guillemets",   # guillemets | double | german
    "thoughts": "italic",     # italic | single | plain
    "dash": "em",             # em | en
}


def load() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Merge with defaults to handle new keys
            cfg = {**DEFAULTS, **data}
            return cfg
        except Exception:
            pass
    return dict(DEFAULTS)


def save(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def get(key: str):
    return load().get(key, DEFAULTS.get(key))


def set(key: str, value):
    cfg = load()
    cfg[key] = value
    save(cfg)
