# Climash 🌨

> **Ambient terminal weather effects** – beautiful, non-intrusive animations that play in the background while you work.

[![PyPI](https://img.shields.io/pypi/v/climash)](https://pypi.org/project/climash/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## What is Climash?

Climash renders subtle weather particle effects (snow ❄, rain 🌧, sunlight ☀, spring leaves 🍂) at the **top of your terminal** using ANSI escape sequences, while leaving your shell prompt and all command output completely intact.

```
❄   ❄     ❄  ❄      ❄   ❄   ❄   ❄
  ❄    ❄         ❄      ❄       ❄
❄        ❄    ❄     ❄      ❄      ❄
user@machine:~$ ping google.com
PING google.com (142.250.80.46) 56(84) bytes of data.
64 bytes from lga34s32-in-f14.1e100.net: icmp_seq=1 ttl=115 time=12.4 ms
```

The animation runs in a **background thread** at ~12 FPS. It never clears the full screen and never overwrites your output.

---

## Installation

```bash
pip install climash
```

Or install from source:

```bash
git clone https://github.com/Vimal-Mudalagi/climash.git
cd climash
pip install -e .
```

**Requirements:** Python 3.10+ — no mandatory third-party dependencies.

---

## Quick Start

```bash
# Show banner and usage
climash

# Start with a random theme
climash start

# Start a specific theme
climash start snow
climash start rain
climash start sun
climash start spring

# Stop the animation (or just press Ctrl-C in the running terminal)
climash stop

# List all themes
climash themes
```

---

## CLI Reference

### `climash`
Display the welcome banner and usage instructions.

```
╔════════════════════════╗
║                        ║
║        CLIMASH         ║
║   terminal weather     ║
║        vibes           ║
║                        ║
╚════════════════════════╝
```

---

### `climash start [theme]`

Start the animation.  Optional `theme` argument overrides the configured default.

```bash
climash start          # uses configured default (or random)
climash start snow
climash start rain
climash start sun
climash start spring
```

Press **Ctrl-C** to stop.

---

### `climash stop`

Prints guidance on stopping the animation (Ctrl-C or `kill <PID>`).

---

### `climash themes`

List all available themes:

```
Available themes:

  ❄  snow          Gently falling snowflakes
  🌧 rain          Fast falling rain drops
  ☀  sun           Warm sunlight glow particles
  🍂 spring        Drifting spring leaves
```

---

### `climash set <theme>`

Persist a default theme to `~/.climash/config.json`.

```bash
climash set snow
climash set rain
climash set sun
climash set spring
climash set random
```

---

### `climash random`

Set the default theme to `random` (a different theme is chosen each session).

```bash
climash random
```

---

### `climash disable`

Disable the automatic theme (sets default to `"none"`).

```bash
climash disable
```

---

### `climash --help`

Print full argparse help text.

---

## Themes

| Command | Particles | Movement | Colours |
|---------|-----------|----------|---------|
| `snow` | ❄ ✦ · | Downward drift | White / light blue |
| `rain` | \| . | Fast vertical drop | Blue |
| `sun` | ☀ ✧ * | Gentle flicker / glow | Yellow / gold |
| `spring` | 🍂 🍃 ✿ ❀ | Diagonal drift | Orange / green |

---

## Configuration

Climash stores a small JSON config file at `~/.climash/config.json`:

```json
{
  "default": "snow"
}
```

Possible values for `"default"`: `"snow"`, `"rain"`, `"sun"`, `"spring"`, `"random"`, `"none"`.

---

## Auto-Start

To launch Climash automatically every time you open a terminal, add the
following to your shell startup file.

**Bash** (`~/.bashrc`):

```bash
climash start &
```

**Zsh** (`~/.zshrc`):

```zsh
climash start &
```

**Fish** (`~/.config/fish/config.fish`):

```fish
climash start &
```

> **Tip:** `climash set snow` (or any theme) before adding to your rc file so the same theme starts each session.

---

## How It Works

1. `climash start` launches an `AnimationEngine` in a **daemon thread**.
2. The engine detects the terminal width dynamically.
3. Each frame (~12 FPS):
   - Saves the current cursor position (`ESC 7`).
   - Moves to rows 1–3 (the reserved animation region).
   - Renders updated particle positions.
   - Restores the cursor (`ESC 8`).
4. When stopped, the reserved rows are cleared and the cursor is restored.

This means **no full-screen clear**, and your shell prompt stays exactly where it is.

---

## Contributing

Contributions are welcome!  See the project structure below and open a PR.

```
climash/
├── climash/
│   ├── __init__.py    – package version
│   ├── main.py        – CLI (argparse)
│   ├── engine.py      – background animation thread
│   ├── animations.py  – particle logic & rendering
│   ├── themes.py      – theme definitions
│   └── config.py      – ~/.climash/config.json management
├── pyproject.toml
├── README.md
├── LICENSE
└── .gitignore
```

---

## License

[MIT](LICENSE) © Climash Contributors