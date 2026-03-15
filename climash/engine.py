"""Background animation engine for Climash.

The engine runs in a daemon thread and renders particles to a small reserved
region at the *top* of the terminal using ANSI escape sequences.  The user's
cursor position is saved and restored every frame so normal shell output is
never disturbed.
"""

from __future__ import annotations

import os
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
HIDE_CURSOR = f"{ESC}[?25l"
SHOW_CURSOR = f"{ESC}[?25h"


def _move_cursor(row: int, col: int) -> str:
    """Return ANSI sequence to move cursor to 1-based (row, col)."""
    return f"{ESC}[{row};{col}H"


def _erase_line() -> str:
    return f"{ESC}[2K"


# ─── Constants ────────────────────────────────────────────────────────────────

RESERVED_ROWS = 3       # number of terminal rows used for animation
TARGET_FPS = 12         # frames per second
FRAME_SLEEP = 1.0 / TARGET_FPS
PARTICLE_DENSITY = 0.12  # particles per column (approx)


# ─── Engine ───────────────────────────────────────────────────────────────────

class AnimationEngine:
    """Manages a single background animation loop."""

    def __init__(self, theme: Theme) -> None:
        self.theme = theme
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
        # Restore terminal to clean state
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # ------------------------------------------------------------------
    # Internal render loop
    # ------------------------------------------------------------------

    def _get_terminal_size(self):
        size = shutil.get_terminal_size(fallback=(80, 24))
        return size.columns, size.lines

    def _run(self) -> None:
        width, height = self._get_terminal_size()
        count = max(5, int(width * PARTICLE_DENSITY))
        particles = create_particles(self.theme, width, RESERVED_ROWS, count)

        # Hide cursor during animation to reduce flicker
        sys.stdout.write(HIDE_CURSOR)
        sys.stdout.flush()

        try:
            while not self._stop_event.is_set():
                new_width, _ = self._get_terminal_size()
                if new_width != width:
                    width = new_width
                    count = max(5, int(width * PARTICLE_DENSITY))
                    # Re-create particles for new width
                    particles = create_particles(self.theme, width, RESERVED_ROWS, count)

                particles = update_particles(particles, self.theme, width, RESERVED_ROWS, count)
                frame_lines = render_frame(particles, width, RESERVED_ROWS)

                buf = [SAVE_CURSOR]
                for i, line in enumerate(frame_lines):
                    buf.append(_move_cursor(i + 1, 1))
                    buf.append(_erase_line())
                    buf.append(line)
                buf.append(RESTORE_CURSOR)

                sys.stdout.write("".join(buf))
                sys.stdout.flush()

                time.sleep(FRAME_SLEEP)
        finally:
            # Clear the reserved rows on exit
            buf = [SAVE_CURSOR]
            for i in range(RESERVED_ROWS):
                buf.append(_move_cursor(i + 1, 1))
                buf.append(_erase_line())
            buf.append(RESTORE_CURSOR)
            buf.append(SHOW_CURSOR)
            sys.stdout.write("".join(buf))
            sys.stdout.flush()
