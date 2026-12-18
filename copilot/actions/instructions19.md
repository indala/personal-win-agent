# Instructions 19: Dynamic Desktop Identity + SQLite Agent Registry & Capability-Based Factory

Implement **Phase 1 (Dynamic `DesktopIdentity`)** and **Phase 2 (SQLite `agent_definitions` Registry, `AgentCapabilities`, `AgentFactory`, and `mcp_agent_profiles.json` migration)** as documented in `docs/architecture.md` ("Target Identity & Capability-Based Agent Model").

Keep existing package/module names (`raphael`, `raphael_mcp_server.py`, etc.) unchanged in this iteration—the PyPI package rename will be done separately.

---

## Phase 1 — Dynamic `DesktopIdentity` (Decouple Hardcoded `"Raphael"` Prompt Identity)

1. **`config.py`:**
   - Add `AGENT_NAME = "Raphael"` as the default desktop assistant name.
   - Ensure `STT_WAKE_WORDS` / wake-word resolution can include `AGENT_NAME.lower()` dynamically when `AGENT_NAME` is customized (while preserving existing default wake words when `AGENT_NAME == "Raphael"`).
2. **`orchestrator/prompt_builder.py`:**
   - Replace the hardcoded `"You are Raphael, an advanced AI desktop assistant on Windows. "` (line ~188) with `agent_name = str(getattr(config, "AGENT_NAME", "Raphael") or "Raphael").strip()` -> `f"You are {agent_name}, an advanced AI desktop assistant on Windows. "`.
   - Keep the rest of the system instructions identical.
3. **Desktop Identity persistence (`agents/registry.py` or `desktop_identity` table in SQLite):**
   - Provide a small `get_desktop_identity()` / `set_desktop_identity(agent_name, wake_word=None)` API backed by SQLite (`desktop_identity` table) so user-chosen names survive restarts, with `config.AGENT_NAME` synced on startup/update.

---

## Phase 2 — SQLite `agent_definitions` Registry, `AgentCapabilities`, and `AgentFactory`

### 2.1 SQLite Registry (`agents/registry.py`)
Create `agents/registry.py` backed by SQLite (`DATA_DIR / "agent_registry.db"`, WAL mode, `PRAGMA foreign_keys = ON`, `PRAGMA user_version` schema migrations):

1. **`desktop_identity` table:**
   - `id` (`TEXT PRIMARY KEY`, `'default'`)
   - `agent_name` (`TEXT NOT NULL`)
   - `wake_word` (`TEXT`)
   - `updated_at` (`TEXT NOT NULL`)
2. **`agent_definitions` table:**
   - `id` (`TEXT PRIMARY KEY`, UUID4)
   - `name` (`TEXT NOT NULL`)
   - `agent_type` (`TEXT NOT NULL CHECK(agent_type IN ('persistent', 'mcp_stateless'))`)
   - `role` (`TEXT NOT NULL DEFAULT ''`)
   - `instructions` (`TEXT NOT NULL DEFAULT ''`)
   - `tips_json` (`TEXT NOT NULL DEFAULT '[]'`)
   - `allowed_tools_json` (`TEXT`) — `NULL` means inherit/query-select, `'[]'` means no tools, JSON list means explicit allowlist
   - `model_config_json` (`TEXT NOT NULL DEFAULT '{}'`)
   - `created_by_type` (`TEXT NOT NULL CHECK(created_by_type IN ('user', 'desktop_agent', 'mcp_client'))`)
   - `created_by_id` (`TEXT NOT NULL DEFAULT 'default'`)
   - `owner_user_id` (`TEXT NOT NULL DEFAULT 'default'`)
   - `status` (`TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'disabled', 'archived'))`)
   - `created_at` (`TEXT NOT NULL`)
   - `updated_at` (`TEXT NOT NULL`)
   - Unique index on `(owner_user_id, agent_type, name)` so external MCP clients cannot collide with or overwrite persistent user agents.
3. **Server-side channel enforcement (`AgentRegistry.create_definition(...)`):**
   - `channel in ("settings", "desktop_agent")` -> **always** sets `agent_type = "persistent"` (`created_by_type = "user"` or `"desktop_agent"`).
   - `channel == "mcp_client"` -> **always** sets `agent_type = "mcp_stateless"` (`created_by_type = "mcp_client"`), ignoring/rejecting any attempt to request `"persistent"`.
4. **Idempotent migration from `DATA_DIR / "mcp_agent_profiles.json"`:**
   - On registry initialization (if `mcp_agent_profiles.json` exists and migration hasn't run yet), validate and import each entry into `agent_definitions` with `agent_type="mcp_stateless"`, `created_by_type="mcp_client"`, preserving `name`, `role`, `instruction` -> `instructions`, `tips`, and `allowed_tools`.
   - Keep `mcp_agent_profiles.json` backed up (e.g. `mcp_agent_profiles.json.bak` or preserved read-only with a `schema_migrations` record) so no data is lost, and do not silently discard invalid entries (log them clearly).

### 2.2 Capability Policy & `AgentFactory` (`agents/factory.py`)
1. Define an explicit `AgentCapabilities` dataclass:
   ```python
   @dataclass(frozen=True)
   class AgentCapabilities:
       memory: bool
       evolution: bool
       persistent_context: bool
       allow_mcp_tools: bool
   ```
   - `PERSISTENT_CAPABILITIES = AgentCapabilities(memory=True, evolution=True, persistent_context=True, allow_mcp_tools=True)`
   - `MCP_STATELESS_CAPABILITIES = AgentCapabilities(memory=False, evolution=False, persistent_context=False, allow_mcp_tools=False)`
2. Create `AgentFactory.create(definition) -> DynamicProfileAgent`:
   - Resolves `AgentCapabilities` from `definition.agent_type` (raises `ValueError` on unsupported type).
   - Passes `capabilities` into `DynamicProfileAgent` / `BaseAgent` at construction time.
3. **`agents/base_agent.py` & `agents/dynamic_agent.py`:**
   - Add `capabilities: AgentCapabilities` support on `BaseAgent` / `DynamicProfileAgent` (defaulting cleanly so existing subclasses and `stateless_agent_mode()` continue to work).
   - `DynamicProfileAgent` checks `self.capabilities.memory` / `self.capabilities.evolution` / `self.capabilities.allow_mcp_tools` (and `not is_stateless_agent_mode()` for backward compatibility) instead of relying solely on global contextvars.
   - Ensure `mcp_stateless` agents never load or write `agent_evolution.json` or `memory.db`, and never receive `include_mcp=True`.

### 2.3 Backward Compatibility for `orchestrator/mcp_agent_profiles.py`
- Update `orchestrator/mcp_agent_profiles.py` (`list_profiles`, `get_profile`, `create_profile`, `edit_profile`, `delete_profile`) to read/write through `AgentRegistry` scoped to `agent_type="mcp_stateless"` (`channel="mcp_client"`), preserving existing function signatures, return dicts (`name`, `role`, `instruction`, `tips`, `allowed_tools`, timestamps), and error handling so `raphael_mcp_server.py` and all existing MCP gateway tests continue passing.

---

## Regression Tests & Verification

1. Add `tests/test_instructions19_regression.py` covering:
   - `DesktopIdentity`: changing `config.AGENT_NAME` / `set_desktop_identity("Nova")` updates the system prompt identity dynamically without changing the rest of the instructions.
   - `AgentRegistry`: server-side channel enforcement (`mcp_client` cannot create `"persistent"`, `settings`/`desktop_agent` creates `"persistent"`), namespace separation (`mcp_client` `"researcher"` does not collide with `persistent` `"researcher"`).
   - Migration: importing existing `mcp_agent_profiles.json` into SQLite `agent_definitions` as `mcp_stateless` preserves `allowed_tools` (`None`, `[]`, `[...]`), `tips`, and `instructions`.
   - `AgentFactory` & `AgentCapabilities`: `persistent` gets `memory=True, evolution=True, allow_mcp_tools=True`; `mcp_stateless` gets `memory=False, evolution=False, allow_mcp_tools=False` and does not read/write `agent_evolution.json`.
2. Run the full verification suite:
   - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
   - `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
   - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

When finished, write a concise summary of all changes, files modified, and exact verification outputs to `e:\mohan\raphael\copilot\results\results19.md`.
