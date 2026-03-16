"""Configuration management for Climash."""

import json
import os
from pathlib import Path
from typing import Optional

CONFIG_DIR = Path.home() / ".climash"
CONFIG_FILE = CONFIG_DIR / "config.json"
PID_FILE = CONFIG_DIR / "daemon.pid"

VALID_THEMES = ("snow", "rain", "sun", "spring", "random")

DEFAULT_CONFIG: dict = {"default": "random"}


def _ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict:
    """Load configuration from disk, creating defaults if missing."""
    _ensure_config_dir()
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            # Basic validation
            if isinstance(data, dict) and "default" in data:
                return data
        except (json.JSONDecodeError, OSError):
            pass
    save_config(DEFAULT_CONFIG.copy())
    return DEFAULT_CONFIG.copy()


def save_config(data: dict) -> None:
    """Persist configuration to disk."""
    _ensure_config_dir()
    with CONFIG_FILE.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def get_default_theme() -> str:
    """Return the configured default theme name."""
    return load_config().get("default", "random")


def set_default_theme(theme: str) -> None:
    """Persist a new default theme."""
    cfg = load_config()
    cfg["default"] = theme
    save_config(cfg)


def disable_theme() -> None:
    """Disable automatic theme by setting default to 'none'."""
    cfg = load_config()
    cfg["default"] = "none"
    save_config(cfg)


# ─── Daemon PID management ────────────────────────────────────────────────────

def save_pid(pid: int) -> None:
    """Persist the daemon process PID to disk."""
    _ensure_config_dir()
    PID_FILE.write_text(str(pid))


def load_pid() -> Optional[int]:
    """Return the stored daemon PID, or None if no PID file exists."""
    if PID_FILE.exists():
        try:
            return int(PID_FILE.read_text().strip())
        except (ValueError, OSError):
            pass
    return None


def clear_pid() -> None:
    """Remove the daemon PID file."""
    try:
        PID_FILE.unlink(missing_ok=True)
    except OSError:
        pass
