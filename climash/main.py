"""Climash CLI entry point."""

from __future__ import annotations

import argparse
import random
import signal
import sys
import time
from types import FrameType
from typing import Optional

from climash import __version__
from climash.config import (
    VALID_THEMES,
    disable_theme,
    get_default_theme,
    set_default_theme,
)
from climash.engine import AnimationEngine
from climash.themes import THEMES, list_themes

# ─── Banner ──────────────────────────────────────────────────────────────────

BANNER = r"""
╔════════════════════════╗
║                        ║
║        CLIMASH         ║
║   terminal weather     ║
║        vibes           ║
║                        ║
╚════════════════════════╝
"""


def _print_banner() -> None:
    print(BANNER)
    print("  Version :", __version__)
    print()
    print("  Usage   : climash <command> [theme]")
    print()
    print("  Commands:")
    print("    start [theme]   Start animation (default: configured/random theme)")
    print("    stop            Stop running animation")
    print("    themes          List available themes")
    print("    set <theme>     Set default theme")
    print("    random          Set default theme to random")
    print("    disable         Disable automatic theme")
    print()
    print("  Run  climash --help  for full usage.")
    print()


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _resolve_theme(name: str | None) -> str:
    """Resolve a theme name, expanding 'random' to a concrete theme."""
    if name is None:
        name = get_default_theme()
    if name in ("random", "none", None):
        name = random.choice(list(THEMES.keys()))
    if name not in THEMES:
        print(f"[climash] Unknown theme '{name}'. Available: {', '.join(THEMES)}")
        sys.exit(1)
    return name


def _print_themes() -> None:
    print("\nAvailable themes:\n")
    for theme in list_themes():
        print(f"  {theme.label:<18}  {theme.description}")
    print()


# ─── Command handlers ────────────────────────────────────────────────────────

def cmd_start(theme_name: str | None) -> None:
    name = _resolve_theme(theme_name)
    theme = THEMES[name]

    print(f"[climash] Starting '{name}' animation  (Ctrl-C to stop)")

    engine = AnimationEngine(theme)
    engine.start()

    def _stop(signum: Optional[int] = None, frame: Optional[FrameType] = None) -> None:
        engine.stop()
        print("\n[climash] Animation stopped.")
        sys.exit(0)

    signal.signal(signal.SIGINT, _stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _stop)

    # Keep the main thread alive while the background thread runs
    try:
        while engine.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        _stop()


def cmd_stop() -> None:
    # The stop command is a convenience stub.  Because Climash runs in-process
    # (started by `climash start`), the canonical way to stop it is Ctrl-C.
    # When running detached the user can also kill the process by PID.
    print("[climash] To stop a running Climash animation press Ctrl-C in the")
    print("         terminal where it is running, or use 'kill <PID>'.")


def cmd_themes() -> None:
    _print_themes()


def cmd_set(theme_name: str) -> None:
    if theme_name not in VALID_THEMES:
        print(f"[climash] Unknown theme '{theme_name}'. Valid: {', '.join(VALID_THEMES)}")
        sys.exit(1)
    set_default_theme(theme_name)
    print(f"[climash] Default theme set to '{theme_name}'.")


def cmd_random() -> None:
    set_default_theme("random")
    print("[climash] Default theme set to 'random'.")


def cmd_disable() -> None:
    disable_theme()
    print("[climash] Automatic theme disabled.")


# ─── Argument parser ─────────────────────────────────────────────────────────

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="climash",
        description="Climash – ambient terminal weather effects",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  climash start\n"
            "  climash start snow\n"
            "  climash start rain\n"
            "  climash set spring\n"
            "  climash themes\n"
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"climash {__version__}"
    )

    sub = parser.add_subparsers(dest="command")

    # start
    p_start = sub.add_parser("start", help="Start animation")
    p_start.add_argument(
        "theme",
        nargs="?",
        default=None,
        choices=list(THEMES.keys()),
        metavar="THEME",
        help="Theme to use: snow | rain | sun | spring",
    )

    # stop
    sub.add_parser("stop", help="Stop running animation")

    # themes
    sub.add_parser("themes", help="List available themes")

    # set
    p_set = sub.add_parser("set", help="Set default theme")
    p_set.add_argument(
        "theme",
        choices=list(THEMES.keys()) + ["random"],
        metavar="THEME",
        help="Theme name or 'random'",
    )

    # random
    sub.add_parser("random", help="Set default theme to random")

    # disable
    sub.add_parser("disable", help="Disable automatic theme")

    return parser


# ─── Main entry point ────────────────────────────────────────────────────────

def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.command is None:
        _print_banner()
        return

    if args.command == "start":
        cmd_start(getattr(args, "theme", None))
    elif args.command == "stop":
        cmd_stop()
    elif args.command == "themes":
        cmd_themes()
    elif args.command == "set":
        cmd_set(args.theme)
    elif args.command == "random":
        cmd_random()
    elif args.command == "disable":
        cmd_disable()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
