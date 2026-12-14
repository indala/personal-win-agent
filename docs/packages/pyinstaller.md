# `pyinstaller` (>=6.0.0)

> Freezes Raphael into a standalone Windows executable using `raphael.spec` and `build_app.py` (not currently installed in env; `6.22.3` available on PyPI).

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Development & Build |
| **Version Constraint** | `>=6.0.0` |
| **Installed Version** | *Not installed in current environment* |
| **Declared / Referenced In** | `pyproject.toml (dev)`, `raphael.spec`, `build_app.py` |

## Key Functions, Commands & Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pyinstaller raphael.spec` | `CLI command` · Build standalone Windows distribution from `raphael.spec`. |
| `PyInstaller.__main__.run()` | `function` · Programmatic build entry point. |
| `Analysis` / `PYZ` / `EXE` / `COLLECT` | `spec classes` · Core `raphael.spec` bundle stages. |
| `build_app.py` | `repo script` · Orchestrates PyInstaller build + Inno Setup packaging. |
