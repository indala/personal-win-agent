# `Windows Shells (`powershell`, `cmd.exe`, `pip`)`

> System shells and Python package runner invoked by native system, desktop, and dev tools.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `Built-in Windows / Python toolchain` |
| **Used By (`raphael`)** | `config.py`, `modules/notifications.py`, `orchestrator/tools/native/desktop.py`, `orchestrator/tools/native/dev_tools.py`, `orchestrator/tools/native/system.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `powershell -NoProfile -Command ...` | `CLI command` · Execute Windows automation, notifications, and system queries. |
| `cmd.exe /c ...` | `CLI command` · Execute Windows shell commands. |
| `python -m pip ...` | `CLI command` · Package inspection and installation. |
