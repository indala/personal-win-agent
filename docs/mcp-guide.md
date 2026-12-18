# Raphael MCP Guide

Raphael can act as both an **MCP Server** (exposing stateless tools and custom agent profiles to external clients like `mws`, Cursor, Claude, or Antigravity) and an **MCP Client** (connecting external MCP servers like `mws` into Raphael).

---

## 1. Using Raphael as an MCP Server

### Quick Setup
Run `raphael config` to print a ready-to-paste client configuration:

```json
{
  "pai": {
    "command": "C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe",
    "args": ["-m", "personal_win_agent.server"]
  }
}
```

Or launch directly from a terminal:
```bash
pai mcp                  # default: gateway profile
pai-mcp                  # alias for python -m personal_win_agent.server
pai mcp --profile core   # optional: expose core tool schemas directly
pai mcp --profile all    # optional: expose all non-memory tool schemas directly
```

---

## 2. Gateway Tools (`gateway` profile, default)

Instead of dumping 150+ schemas into the client's context window, `gateway` exposes 8 compact tools:

### Tool Discovery & Execution
- `search_raphael_tools(query="", limit=20)` — Search stateless native tools by keyword.
- `describe_raphael_tool(name)` — Get the full description and JSON `inputSchema` for a tool.
- `call_raphael_tool(name, arguments={})` — Execute a stateless native tool through `orchestrator/policy.py`.

### Stateless Agent Profiles
- `list_raphael_agents()` — List built-in stateless agents (`researcher`, `coding`, `browser`, `desktop`, `executor`) and client-created profiles.
- `create_raphael_agent(name, role, instruction, tips=[], base_agent="executor", allowed_tools=[])` — Create a custom agent profile stored in `DATA_DIR/mcp_agent_profiles.json`.
- `edit_raphael_agent(name, role?, instruction?, tips?, base_agent?, allowed_tools?)` — Update a profile (bumps `version` and invalidates cached outputs).
- `delete_raphael_agent(name)` — Delete a custom profile.
- `run_raphael_agent(agent, task, timeout_s=60, use_cache=false)` — Run a built-in or custom-profiled agent.

---

## 3. Security & Isolation Boundaries

| Boundary | Behavior |
| :--- | :--- |
| **User Memory Isolation** | All `memory`, `knowledge`, and `goals` tools (`recall_memory`, `save_memory`, `list_memories`, `read_knowledge_file`, `create_goal`, etc.) and `librarian` are **blocked** in the MCP gateway and `stateless_agent_mode()`. |
| **No Circular Recursion** | MCP-invoked agents cannot call `mcp_*` tools, preventing `mws` → `raphael` → `mws` → `raphael` loops. |
| **Opt-in Agent Caching** | `run_raphael_agent` defaults to `use_cache=false` so file/workspace tasks never return stale results. Pass `use_cache=true` only for pure/idempotent tasks. |

---

## 4. Connecting External MCP Servers into Raphael (e.g. `mws`)

1. Open **Raphael Settings → MCP Servers**.
2. Click **Configure `mws`** (or **+ New MCP**) to enter or load a `.json` config:
   ```json
   {
     "command": "C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe",
     "args": ["-m", "mcp_win_stdio.server"],
     "env": {},
     "enabled": true
   }
   ```
3. Click **Save** (persisted to `MCP_SERVERS` in `settings.toml`).
4. Raphael's `select_tool_schemas()` automatically filters out any `mcp_mws_*` tools that proxy back to Raphael or duplicate native Raphael tools.
