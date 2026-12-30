"""Background animation engine for Climash.

The engine runs in a daemon thread and renders particles across the full
terminal area using ANSI escape sequences.  The user's cursor position is saved
and restored every frame so normal shell output is never disturbed.

Neither mode changes cursor visibility, even if killed without cleanup.
"""

from __future__ import annotations

import shutil
import sys
import threading
import time
from typing import Optional

from climash.animations import create_particles, update_particles, render_frame
from climash.themes import Theme

# ─── ANSI escape helpers ──────────────────────────────────────────────────────

ESC = "\033"
SAVE_CURSOR = f"{ESC}7"
RESTORE_CURSOR = f"{ESC}8"
SHOW_CURSOR = f"{ESC}[?25h"


def reset_terminal() -> None:
    """Recover normal text attributes and cursor visibility on request."""
    try:
        if sys.stdout.isatty():
            sys.stdout.write(f"{ESC}[0m{SHOW_CURSOR}")
            sys.stdout.flush()
    except (OSError, ValueError):
        pass  # The terminal may already be closed.


def _move_cursor(row: int, col: int) -> str:
    """Return ANSI sequence to move cursor to 1-based (row, col)."""
    return f"{ESC}[{row};{col}H"


def _erase_line() -> str:
    return f"{ESC}[2K"


# ─── Constants ────────────────────────────────────────────────────────────────

# Rows to leave at the bottom for the user's shell prompt / command line.
BOTTOM_MARGIN = 2
TARGET_FPS = 12         # frames per second
FRAME_SLEEP = 1.0 / TARGET_FPS
# Particle density per terminal cell (column × row).  Keeping it low keeps the
# animation subtle and performance lightweight.
PARTICLE_DENSITY = 0.04


# ─── Engine ───────────────────────────────────────────────────────────────────

class AnimationEngine:
    """Manages a single background animation loop.

    Parameters
    ----------
    theme:
        The :class:`~climash.themes.Theme` to animate.
    daemon:
        When *True* the engine is running as a background daemon process.
        Both modes leave the cursor visible and tolerate a closed terminal.
    """

    def __init__(self, theme: Theme, daemon: bool = False) -> None:
        self.theme = theme
        self.daemon = daemon
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the animation background thread."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="climash-engine"
        )
        self._thread.start()

    def stop(self) -> None:
        """Signal the animation thread to stop and wait for it to finish."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # ------------------------------------------------------------------
    # Internal render loop
    # ------------------------------------------------------------------

    def _get_terminal_size(self):
        size = shutil.get_terminal_size(fallback=(80, 24))
        return size.columns, size.lines

    def _run(self) -> None:
        try:
            if not sys.stdout.isatty():
                return
        except (OSError, ValueError):
            return

        width = anim_rows = 0
        try:
            while not self._stop_event.is_set():
                new_width, new_height = self._get_terminal_size()
                new_anim_rows = new_height - BOTTOM_MARGIN
                if new_width <= 0 or new_anim_rows <= 0:
                    self._stop_event.wait(FRAME_SLEEP)
                    continue
                if new_width != width or new_anim_rows != anim_rows:
                    width = new_width
                    anim_rows = new_anim_rows
                    count = max(10, int(width * anim_rows * PARTICLE_DENSITY))
                    particles = create_particles(self.theme, width, anim_rows, count)

                particles = update_particles(particles, self.theme, width, anim_rows, count)
                frame_lines = render_frame(particles, width, anim_rows)

                buf = [SAVE_CURSOR]
                for i, line in enumerate(frame_lines):
                    buf.append(_move_cursor(i + 1, 1))
                    buf.append(_erase_line())
                    buf.append(line)
                buf.append(RESTORE_CURSOR)

                try:
                    sys.stdout.write("".join(buf))
                    sys.stdout.flush()
                except (OSError, ValueError):
                    # Terminal was closed – exit gracefully
                    break

                time.sleep(FRAME_SLEEP)
        finally:
            # A resize during the last frame may have moved the prompt up.
            _, height = self._get_terminal_size()
            rows = min(anim_rows, height - BOTTOM_MARGIN)
            if rows > 0:
                buf = [SAVE_CURSOR]
                for i in range(rows):
                    buf.append(_move_cursor(i + 1, 1))
                    buf.append(_erase_line())
                buf.append(RESTORE_CURSOR)
                try:
                    sys.stdout.write("".join(buf))
                    sys.stdout.flush()
                except (OSError, ValueError):
                    pass
