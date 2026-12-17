# Iteration 4 Instructions — Phase 4: Policy-Safe MWS Meta-Tool Dispatch, Artifact Retrieval & Static Schema Mode

**Reference architecture:** `docs/context-engine-provider-aware-conversion.md` (Sections 5, 10, 11).  
**Scope:** Implement underlying-tool policy resolution for MWS `call_tool` wrappers in `orchestrator/policy.py` (and `ToolExecutor` if needed), safe bounded artifact reading on `ArtifactStore`, and an opt-in static meta-tool mode in `orchestrator/tool_orchestrator.py` (keeping existing query-specific selection as default). Do **not** implement vector/FTS5 retrieval yet.

---

## 1. Required Design & Implementation

### A. Underlying-Tool Policy Resolution (`orchestrator/policy.py`)
Inspect `evaluate_tool_call()`, `get_tool_risk_tier()`, and `ToolExecutor.execute()` (`orchestrator/core.py` or wherever `ToolExecutor` lives) first.
1. Add `evaluate_wrapped_tool_call(wrapper_name: str, args: dict[str, Any], *, trusted_catalog: dict[str, dict[str, Any]] | None = None, ...) -> PolicyDecision` (and integrate into `evaluate_tool_call()` when `wrapper_name` is a generic MWS `call_tool` / `mws__call_tool` wrapper, if `trusted_catalog` or underlying target metadata is provided):
   - Extract `server` (optional or required per catalog), `name` (or `tool_name`), and `arguments` (dict) from `args`.
   - **Never** trust any model-supplied risk/safety hint in `args` (e.g., `risk="low"`, `read_only=True`).
   - Validate the target `(server, name)` against `trusted_catalog` (a mapping of canonical tool identities / `(server, name)` → schema/metadata from the live MWS discovery):
     - Unknown server or unknown tool → **fail closed** (deny or require explicit confirmation per `PolicyDecision`, never auto-allow).
     - Ambiguous tool name collision across servers when `server` is omitted → **fail closed**.
     - Malformed/non-dict `arguments` → **fail closed**.
   - Resolve the actual underlying tool identity and run `get_tool_risk_tier()` + `evaluate_tool_call()` against the **underlying** tool name and unwrapped `arguments` so:
     - Safe read operations remain allowed without blanket confirmation prompts.
     - File writes, deletes/destructive operations, shell/terminal execution, and database mutations enforce the exact underlying tool's policy & confirmation rules.

### B. Safe Bounded Artifact Retrieval (`orchestrator/context/store.py`)
1. Add `ArtifactStore.read_range(self, artifact_id: str, *, offset: int = 0, limit: int = 4000) -> dict[str, Any]` (or `str` + metadata):
   - Validate `artifact_id` strictly (alphanumeric/`_`/`-` only; reject `..`, `/`, `\`, null bytes) so path traversal is impossible.
   - Clamp `offset >= 0` and `1 <= limit <= 16000`.
   - Return slice + `total_chars`, `has_more`, `next_offset`, or a clean not-found result if missing.

### C. Opt-In Static Meta-Tool Schema Mode (`orchestrator/tool_orchestrator.py`)
1. Keep the existing query-dependent `select_tool_schemas()` behavior as the **default** so no existing tests or callers regress.
2. Add an opt-in `static_meta_tools: bool = False` flag (on `select_tool_schemas()` and/or `ToolOrchestrator`) that, when enabled:
   - Selects a **stable** set of schemas across turns: core local Windows schemas + MWS meta-tool schemas (`search_tools`, `describe_tool`, `call_tool`, `read_artifact` / `mws__*` equivalents present in the registered schemas), excluding hundreds of individual MWS child schemas so the provider `tools` prefix stays constant for prompt caching.

---

## 2. Tests to Add (`tests/test_mws_policy_dispatch.py`)

Cover at minimum:
1. Safe read operation via `call_tool` → allowed.
2. File write via `call_tool` → requires confirmation / policy check.
3. Delete / destructive operation via `call_tool` → policy enforced (confirm/deny).
4. Shell / terminal execution via `call_tool` → policy enforced on underlying command.
5. Database mutation via `call_tool` → policy enforced.
6. Unknown server/tool → fails closed.
7. Tool name collision across servers without disambiguation → fails closed.
8. Hostile/spoofed `risk: "low"` / `read_only: True` in model arguments → ignored.
9. `ArtifactStore.read_range()` bounded slicing + path-traversal rejection (`../secret`).
10. `select_tool_schemas(..., static_meta_tools=True)` returns the same stable schema set across different queries.

---

## 3. Verification

Run focused pytest suites after your edits and report exact pass/fail counts:
- `python -m pytest tests/test_mws_policy_dispatch.py -v`
- `python -m pytest tests/test_tool_orchestrator.py -v`
- `python -m pytest tests/test_mcp_phase5.py -v`
- `python -m pytest tests/test_context_engine.py -v`
- `python -m pytest tests/test_orchestrator.py -v`

Write your complete response (summary of changes, exact files/symbols created or modified, test commands and exact output, and any remaining risks) in `e:\mohan\raphael\copilot\results\results4.md`.
