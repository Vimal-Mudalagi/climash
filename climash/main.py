"""Climash CLI entry point."""

from __future__ import annotations

import argparse
import os
import random
import signal
import sys
import time
from types import FrameType
from typing import Optional

from climash import __version__
from climash.config import (
    VALID_THEMES,
    clear_pid,
    disable_theme,
    get_default_theme,
    load_pid,
    save_pid,
    set_default_theme,
)
from climash.engine import AnimationEngine, reset_terminal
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
    print("  ♥ by Vi")
    print()
    print("  Usage   : climash <command> [theme]")
    print()
    print("  Commands:")
    print("    start [theme]   Start animation in background (default: configured/random theme)")
    print("    stop            Stop running background animation")
    print("    reset           Restore cursor visibility and text attributes")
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
    if not sys.stdout.isatty():
        sys.exit("[climash] Animation requires a terminal.")
    name = _resolve_theme(theme_name)
    theme = THEMES[name]

    # Check if an animation is already running
    existing_pid = load_pid()
    if existing_pid is not None:
        try:
            os.kill(existing_pid, 0)  # Signal 0 = existence check
            print(
                f"[climash] Animation already running (PID {existing_pid})."
                " Run 'climash stop' first."
            )
            sys.exit(1)
        except (ProcessLookupError, OSError):
            clear_pid()  # Stale PID file – clean up and continue

    if hasattr(os, "fork"):
        # ── Unix path: fork a daemon process ────────────────────────────
        pid = os.fork()

        if pid > 0:
            # Parent: print status and exit, returning the shell prompt.
            save_pid(pid)
            print(f"[climash] '{name}' animation started in background (PID {pid}).")
            print("[climash] Run 'climash stop' to stop.")
            sys.exit(0)

        # ── Child daemon process ─────────────────────────────────────────
        # Ignore SIGINT so Ctrl+C in the terminal does not kill us.
        signal.signal(signal.SIGINT, signal.SIG_IGN)

        engine = AnimationEngine(theme, daemon=True)
        engine.start()

        def _stop_daemon(signum: Optional[int] = None, frame: Optional[FrameType] = None) -> None:
            engine.stop()
            clear_pid()
            os._exit(0)

        signal.signal(signal.SIGTERM, _stop_daemon)
        if hasattr(signal, "SIGHUP"):
            signal.signal(signal.SIGHUP, _stop_daemon)  # type: ignore[attr-defined]

        while engine.is_running():
            time.sleep(0.5)

        clear_pid()
        os._exit(0)

    else:
        # ── Non-Unix fallback: run in foreground ────────────────────────
        print(f"[climash] Starting '{name}' animation. Kill the process to stop.")

        engine = AnimationEngine(theme, daemon=False)
        engine.start()

        def _stop(signum: Optional[int] = None, frame: Optional[FrameType] = None) -> None:
            engine.stop()
            print("\n[climash] Animation stopped.")
            sys.exit(0)

        if hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, _stop)

        try:
            while engine.is_running():
                time.sleep(0.5)
        except KeyboardInterrupt:
            _stop()


def cmd_stop() -> None:
    pid = load_pid()
    if pid is None:
        print("[climash] No running animation found.")
        return

    try:
        os.kill(pid, signal.SIGTERM)
        clear_pid()
        print(f"[climash] Animation stopped (PID {pid}).")
    except ProcessLookupError:
        clear_pid()
        print("[climash] Animation process not found (already stopped?).")
    except PermissionError:
        print(f"[climash] Permission denied to stop process {pid}.")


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
    p_start = sub.add_parser("start", help="Start animation in background")
    p_start.add_argument(
        "theme",
        nargs="?",
        default=None,
        choices=list(THEMES.keys()),
        metavar="THEME",
        help="Theme to use: snow | rain | sun | spring",
    )

    # stop
    sub.add_parser("stop", help="Stop running background animation")
    sub.add_parser("reset", help="Restore cursor visibility and text attributes")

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
    elif args.command == "reset":
        reset_terminal()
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
