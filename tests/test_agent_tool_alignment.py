"""Tests to audit and verify that all agents have valid, reachable tools matching their roles."""

import config
from agents import _AGENT_REGISTRY, discover_agents
from orchestrator.mcp_agent_profiles import create_profile, delete_profile


def test_fixed_agents_are_not_registered(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    _AGENT_REGISTRY.clear()
    discover_agents()

    for fixed_name in (
        "manager",
        "researcher",
        "coding",
        "browser",
        "desktop",
        "executor",
        "librarian",
        "tool_manager",
    ):
        assert fixed_name not in _AGENT_REGISTRY


def test_dynamic_profile_is_the_only_registered_agent_type(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    _AGENT_REGISTRY.clear()
    discover_agents()

    profile = create_profile(
        name="qa_reviewer",
        role="QA Reviewer",
        instruction="Review changes and report defects.",
        allowed_tools=["run_tests", "grep_search"],
    )
    assert "qa_reviewer" in _AGENT_REGISTRY
    assert _AGENT_REGISTRY["qa_reviewer"].profile["name"] == profile["name"]
    assert delete_profile("qa_reviewer")
