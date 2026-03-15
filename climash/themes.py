"""Theme definitions for Climash animations."""

from dataclasses import dataclass, field
from typing import Tuple

# ANSI colour helpers (no external deps needed for basic colours)
RESET = "\033[0m"


def _fg(r: int, g: int, b: int) -> str:
    return f"\033[38;2;{r};{g};{b}m"


@dataclass
class Theme:
    name: str
    label: str          # display name with emoji
    particles: Tuple[str, ...]
    colors: Tuple[str, ...]
    # velocity: (dx_range, dy_range) – both are (min, max) inclusive tuples
    dx_range: Tuple[float, float] = field(default=(0.0, 0.0))
    dy_range: Tuple[float, float] = field(default=(0.3, 0.8))
    description: str = ""


THEMES: dict[str, Theme] = {
    "snow": Theme(
        name="snow",
        label="❄  snow",
        particles=("❄", "❄", "·", "✦"),
        colors=(
            _fg(200, 230, 255),
            _fg(170, 210, 255),
            _fg(240, 248, 255),
        ),
        dx_range=(-0.3, 0.3),
        dy_range=(0.2, 0.5),
        description="Gently falling snowflakes",
    ),
    "rain": Theme(
        name="rain",
        label="🌧 rain",
        particles=("|", "|", ".", "|"),
        colors=(
            _fg(80, 140, 220),
            _fg(60, 120, 200),
            _fg(100, 160, 240),
        ),
        dx_range=(0.0, 0.0),
        dy_range=(0.8, 1.5),
        description="Fast falling rain drops",
    ),
    "sun": Theme(
        name="sun",
        label="☀  sun",
        particles=("☀", "✦", "·", "✧", "*"),
        colors=(
            _fg(255, 220, 50),
            _fg(255, 200, 30),
            _fg(255, 240, 100),
        ),
        dx_range=(-0.1, 0.1),
        dy_range=(-0.1, 0.1),
        description="Warm sunlight glow particles",
    ),
    "spring": Theme(
        name="spring",
        label="🍂 spring",
        particles=("🍂", "🍃", "✿", "❀"),
        colors=(
            _fg(200, 100, 40),
            _fg(80, 180, 60),
            _fg(220, 130, 50),
        ),
        dx_range=(-0.5, 0.5),
        dy_range=(0.2, 0.6),
        description="Drifting spring leaves",
    ),
}


def get_theme(name: str) -> Theme:
    """Return a Theme by name, raising KeyError for unknown names."""
    if name not in THEMES:
        raise KeyError(f"Unknown theme: '{name}'. Available: {list(THEMES.keys())}")
    return THEMES[name]


def list_themes() -> list[Theme]:
    return list(THEMES.values())
