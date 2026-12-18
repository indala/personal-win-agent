# Instructions 14: Remove Awkward STT/TTS/Hardware Prompt Banners

## Background
STT and TTS are desktop system I/O layers handled around the orchestrator, not LLM responsibilities. Currently, `orchestrator/prompt_builder.py` and `orchestrator/core.py` inject:
- `=== USER INPUT MODALITY: VOICE (STT) ===` / `=== USER INPUT MODALITY: TEXT (CHAT) ===` (including internal TTS formatting notes), and
- `=== SYSTEM HARDWARE STATE ===` (Speaker / TTS Engine / Microphone availability and text/TTS notes).

These banners add prompt bloat, duplicate/contradict each other when audio is disabled, and can bust prefix caching in `SystemPromptBuilder.build()` when `input_mode` changes.

---

## Tasks

### 1. Remove Input Modality Prompt Section (`orchestrator/prompt_builder.py`, `orchestrator/core.py`)
- Remove `_build_input_modality_section()` from `SystemPromptBuilder` (`orchestrator/prompt_builder.py`) and remove all calls to it in `SystemPromptBuilder.build()` and `RaphaelOrchestrator._get_system_prompt()` (`orchestrator/core.py`).
- Keep `input_mode: str = "text"` as an optional parameter on `SystemPromptBuilder.build()`, `RaphaelOrchestrator._get_system_prompt()`, `process_message()`, and `process_message_events()` so existing callers do not break.

### 2. Remove `=== SYSTEM HARDWARE STATE ===` from `_build_context_section()` (`orchestrator/prompt_builder.py`)
- In `SystemPromptBuilder._build_context_section(...)`, remove the `=== SYSTEM HARDWARE STATE ===` block (Speaker / TTS Engine / Microphone lines and `"Provide all responses directly in text"` / `"Spoken output is handled automatically..."` notes).
- Emit only `=== USER & EVOLUTION CONTEXT ===` when `memory_context` or `raphael_context` is non-empty, and return `""` when both are empty.
- Keep `spk_ok`, `tts_ok`, `mic_ok` optional (defaulting to `False`/`True` as appropriate) on `build()` / `_build_context_section()` for backward compatibility.

### 3. Update Tests & Verify
- Update `tests/test_input_mode.py` so it verifies:
  - `SystemPromptBuilder.build()` and `RaphaelOrchestrator._get_system_prompt()` accept `input_mode="voice"` and `input_mode="text"` cleanly without error, and
  - Neither `USER INPUT MODALITY` nor `SYSTEM HARDWARE STATE` is injected into the generated system prompt.
- Run:
  - `ruff check --select E9,F63,F7,F82,B023 .`
  - `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
  - `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
  - `$env:PYTHONUTF8='1'; python -m pytest tests/test_input_mode.py tests/test_orchestrator.py tests/test_instructions13_regression.py -q --tb=short`

---

## Output Requirement
Write your complete summary of changes, modified files, and exact verification results to:
`e:\mohan\raphael\copilot\results\results14.md`
