# Raphael

**Raphael** is a Windows voice-first AI desktop assistant built with Python 3.11+/3.14, a PySide6 HUD, multi-LLM backend routing, user-created agents, pure-Python Win32 native controls, and bidirectional MCP support.

## Quick Start

```bash
# Launch the PySide6 HUD
python main.py
python main.py --dev        # run startup dependency checks
python main.py --mcp        # run as an MCP gateway server (stdio)

# Run tests & lint
python -m pytest tests/ -v --tb=short
ruff check .
```

## Architecture

- **Entry & Config**: `main.py` initializes `config.py` (layered with `_user_settings/settings.toml` and environment variables) and launches either the PySide6 HUD or `--mcp` gateway mode.
- **Orchestrator & LLM Routing**: `orchestrator/core.py` handles LLM failover (`endpoint_registry.py`, `error_classifier.py`), `ToolExecutor` (with mtime-invalidated file caching and TTL caching for read-only tools), and `orchestrator/tool_orchestrator.py` handles domain-based schema selection.
- **Pure-Python Windows Native Layer**: `modules/win32_native.py` provides `ctypes` (`SendInput`, `PowrProf`, `User32`), `pywin32`, `comtypes` (UI Automation, Explorer), `psutil`, `pycaw`, and `plyer` desktop/window/input control with no external `.NET` bridge.
- **Agents**: `agents/` provides dynamic, user-created profiles managed through `orchestrator/mcp_agent_profiles.py` and routed via `orchestrator/agent_orchestrator.py`.

## MCP Ecosystem & Boundaries

Raphael supports two distinct execution modes:

| Mode | User Memory (`memory/` / `knowledge/` / `goals/`) | External MCP (`mws`, etc.) | Notes |
| :--- | :--- | :--- | :--- |
| **Normal Desktop Agents** | Enabled | Enabled (filtered by domain; `mws`→Raphael loops & native duplicates stripped) | Interactive confirmation policy |
| **Raphael MCP Gateway** (`raphael_mcp_server.py`, `gateway` profile) | **Blocked** | **Blocked** (prevents `mws`↔Raphael recursion) | Exposes `search_raphael_tools`, `describe_raphael_tool`, `call_raphael_tool`, and CRUD/run for stateless agent profiles (`list_raphael_agents`, `create_raphael_agent`, `edit_raphael_agent`, `delete_raphael_agent`, `run_raphael_agent`) |

External MCP servers (such as `mws` / `mcp-win-stdio`) are configured via **Settings → MCP Servers** and persisted in `settings.toml`.

See [docs/mcp-guide.md](docs/mcp-guide.md) for the full MCP gateway, CLI, and agent profile guide.
