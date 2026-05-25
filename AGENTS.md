# HazLoop_Nexus — Agent Instructions

## Tech Stack

- **Python 3.10** (must use `python3.10` or `.venv` — system default is 3.13)

## Virtual Environment

```bash
source .venv/bin/activate
```

Created via `python3.10 -m venv .venv`. Always activate before running Python commands.

## Current State

Fresh project — no application code yet. Install dependencies with `pip install` (inside venv) as they are introduced.

## Commands

| Action | Command |
|--------|---------|
| Activate venv | `source .venv/bin/activate` |
| Install pkg | `pip install <pkg>` |
| Freeze deps | `pip freeze > requirements.txt` |

## .gitignore

`.venv/` is gitignored. Never commit virtual environment or pycache.
