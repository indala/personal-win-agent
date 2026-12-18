# Instructions 13 Verification Results

## Summary

- Removed the hardcoded `mcp_mws_list_servers` prompt reference by rephrasing the inventory guidance to use MWS server-listing tools.
- Offloaded reload work, startup audio/COM detection, and Settings endpoint testing from Qt UI threads.
- Added a fresh MWS tool-schema disk cache with atomic JSON writes and in-memory reuse.
- Added a shared Windows Job Object helper and attached MCP/SAPI child processes to kill-on-job-close cleanup.
- Added focused Instructions 13 regression coverage.

## Modified Files

- `controller/raphael_controller.py`
- `modules/stt_backends/isolated.py`
- `orchestrator/mcp/client.py`
- `orchestrator/mcp/mcp_tools.py`
- `orchestrator/prompt_builder.py`
- `orchestrator/tools/__init__.py`
- `orchestrator/win32_job.py`
- `ui/settings_dialog.py`
- `tests/test_instructions13_regression.py`

## Verification

- `ruff check --select E9,F63,F7,F82,B023 .`
  - Passed; all checks passed.
- `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
  - Passed; no compiler errors or output.
- `python -c "from orchestrator.tool_audit import audit_tool_registry; w=audit_tool_registry(); assert not w,w"`
  - Passed; zero warnings.
- `python -m pytest tests/test_instructions13_regression.py -q --tb=short`
  - Passed: 7 tests.
- `python -m pytest tests/test_mws_only_mcp.py tests/test_mcp_phase5.py -q --tb=short`
  - Passed: 18 tests.
- `$env:PYTHONUTF8='1'; python -m pytest tests/ -q --tb=short`
  - Passed: 568 tests and 30 subtests.
