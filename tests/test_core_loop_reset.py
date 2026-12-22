"""Regression tests for request-scoped orchestration guards."""

from orchestrator.core import AgentOrchestrator


def test_failure_loop_detector_resets_between_requests():
    orchestrator = AgentOrchestrator.__new__(AgentOrchestrator)

    orchestrator._reset_tool_loop_cache()
    assert orchestrator._check_tool_loop(
        "read_file", {"file_path": "C:/work/example.py"}, "Error: file not found"
    ) is None

    # A new user request must not inherit the previous request's failure count.
    orchestrator._reset_tool_loop_cache()
    assert orchestrator._check_tool_loop(
        "read_file", {"file_path": "C:/work/example.py"}, "Error: file not found"
    ) is None
    assert orchestrator._tool_loop_cache["fail_count"] == 1
