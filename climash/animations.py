"""Particle animation logic for Climash.

Each animation theme is implemented as a generator/class of Particle objects.
The engine calls ``create_particles`` to get an initial set and ``update_particles``
each frame to advance positions and spawn replacements.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List

from climash.themes import Theme, RESET


@dataclass
class Particle:
    x: float          # fractional column position
    y: float          # fractional row position (within reserved rows)
    dx: float         # horizontal velocity (columns / frame)
    dy: float         # vertical velocity (rows / frame)
    char: str         # visible character
    color: str        # ANSI color prefix


def _new_particle(theme: Theme, width: int, rows: int) -> Particle:
    """Spawn a single particle for *theme* within *width* columns and *rows* rows."""
    char = random.choice(theme.particles)
    color = random.choice(theme.colors)
    dx = random.uniform(*theme.dx_range)
    dy = random.uniform(*theme.dy_range)

    # Sun particles start near a random position within the region
    if theme.name == "sun":
        x = random.uniform(0, width - 1)
        y = random.uniform(0, rows - 1)
    else:
        # Start above the visible region so they fall in naturally
        x = random.uniform(0, width - 1)
        y = -1.0

    return Particle(x=x, y=y, dx=dx, dy=dy, char=char, color=color)


def create_particles(theme: Theme, width: int, rows: int, count: int) -> List[Particle]:
    """Create an initial set of *count* particles spread across the region."""
    particles: List[Particle] = []
    for _ in range(count):
        p = _new_particle(theme, width, rows)
        # Stagger starting y so they don't all appear at once
        if theme.name != "sun":
            p.y = random.uniform(0, rows - 1)
        particles.append(p)
    return particles


def update_particles(
    particles: List[Particle],
    theme: Theme,
    width: int,
    rows: int,
    max_count: int,
) -> List[Particle]:
    """Advance particle positions and replace those that have left the region."""
    alive: List[Particle] = []
    for p in particles:
        p.x += p.dx
        p.y += p.dy

        # Wrap horizontally for sun / keep in bounds otherwise
        if theme.name == "sun":
            p.x = p.x % width
            p.y = p.y % rows
            alive.append(p)
        else:
            # Remove if it has scrolled past the bottom of the region
            if p.y < rows:
                alive.append(p)

    # Maintain particle count by spawning replacements
    while len(alive) < max_count:
        alive.append(_new_particle(theme, width, rows))

    return alive


def render_frame(particles: List[Particle], width: int, rows: int) -> List[str]:
    """Convert current particle list into a list of ANSI-decorated strings.

    Returns a list of *rows* strings (one per reserved row), each of length
    *width* characters (space-padded).
    """
    # Build a 2-D character grid
    grid: List[List[str]] = [[" "] * width for _ in range(rows)]

    for p in particles:
        col = int(p.x)
        row = int(p.y)
        if 0 <= row < rows and 0 <= col < width:
            # Multi-byte chars like 🍂 occupy 2 columns – only place if room
            char_display_width = 2 if ord(p.char) > 0x2E7F else 1
            if col + char_display_width <= width:
                grid[row][col] = p.color + p.char + RESET
                # Mark next cell as used (for wide chars)
                if char_display_width == 2 and col + 1 < width:
                    grid[row][col + 1] = "\x00"  # sentinel – will be dropped

    lines: List[str] = []
    for row in grid:
        line = "".join(ch for ch in row if ch != "\x00")
        lines.append(line)
    return lines
