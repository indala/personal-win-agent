import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import config
from agents.base_agent import is_stateless_agent_mode
from agents.factory import (
    AgentFactory,
    MCP_STATELESS_CAPABILITIES,
    PERSISTENT_CAPABILITIES,
)
from agents.registry import AgentRegistry
from orchestrator.prompt_builder import SystemPromptBuilder


def test_desktop_identity_changes_prompt_name_only(tmp_path, monkeypatch):
    from agents.registry import set_desktop_identity

    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    identity = set_desktop_identity("Nova", wake_word="nova")
    monkeypatch.setattr(config, "AGENT_NAME", identity["agent_name"])

    prompt = SystemPromptBuilder.build(
        date_str="Thursday",
        time_str="12:00",
        mws_instructions="",
    )

    assert "You are Nova, an advanced AI desktop assistant on Windows." in prompt
    assert "You are Raphael, an advanced AI desktop assistant on Windows." not in prompt
    assert "nova" in [word.lower() for word in config.STT_WAKE_WORDS]


def test_agent_registry_channel_enforcement_and_namespace_separation(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    registry = AgentRegistry(data_dir=tmp_path)

    persistent = registry.create_definition(
        name="researcher",
        role="Research",
        instructions="Persistent instructions",
        channel="settings",
    )
    stateless = registry.create_definition(
        name="researcher",
        role="MCP Research",
        instructions="Stateless instructions",
        channel="mcp_client",
    )

    assert persistent.agent_type == "persistent"
    assert persistent.created_by_type == "user"
    assert stateless.agent_type == "mcp_stateless"
    assert stateless.created_by_type == "mcp_client"
    assert persistent.id != stateless.id

    with pytest.raises(ValueError, match="cannot create persistent"):
        registry.create_definition(
            name="attempted",
            agent_type="persistent",
            channel="mcp_client",
        )


def test_mcp_profile_json_migrates_to_sqlite_preserving_allowed_tools(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    profile_path = tmp_path / "mcp_agent_profiles.json"
    profile_path.write_text(
        json.dumps({
            "inherit_profile": {
                "name": "inherit_profile",
                "role": "Inherit",
                "instruction": "Use query selection",
                "tips": ["one"],
                "allowed_tools": None,
                "version": 2,
            },
            "no_tools": {
                "name": "no_tools",
                "role": "No tools",
                "instruction": "No tool access",
                "tips": [],
                "allowed_tools": [],
                "version": 1,
            },
            "explicit_tools": {
                "name": "explicit_tools",
                "role": "Explicit",
                "instruction": "Read only",
                "tips": ["tip"],
                "allowed_tools": ["read_file", "grep_search"],
                "version": 3,
            },
        }),
        encoding="utf-8",
    )

    registry = AgentRegistry(data_dir=tmp_path)
    profiles = registry.list_definitions(agent_type="mcp_stateless")
    by_name = {profile.name: profile for profile in profiles}

    assert by_name["inherit_profile"].allowed_tools is None
    assert by_name["inherit_profile"].tips == ["one"]
    assert by_name["no_tools"].allowed_tools == []
    assert by_name["explicit_tools"].allowed_tools == ["read_file", "grep_search"]
    assert by_name["explicit_tools"].instructions == "Read only"
    assert (tmp_path / "mcp_agent_profiles.json.bak").exists()


def test_agent_factory_capabilities_are_type_driven():
    persistent = AgentFactory.create(
        SimpleNamespace(
            name="persistent",
            agent_type="persistent",
            role="Persistent",
            instructions="Persistent",
            tips=[],
            allowed_tools=None,
        )
    )
    stateless = AgentFactory.create(
        SimpleNamespace(
            name="stateless",
            agent_type="mcp_stateless",
            role="Stateless",
            instructions="Stateless",
            tips=[],
            allowed_tools=[],
        )
    )

    assert persistent.capabilities == PERSISTENT_CAPABILITIES
    assert stateless.capabilities == MCP_STATELESS_CAPABILITIES


def test_mcp_stateless_agent_never_loads_or_writes_evolution(monkeypatch):
    from agents.dynamic_agent import DynamicProfileAgent
    import memory.agent_memory as agent_memory

    load_calls = []
    record_calls = []
    monkeypatch.setattr(
        agent_memory,
        "get_context",
        lambda *args, **kwargs: load_calls.append(args) or "must-not-load",
    )
    monkeypatch.setattr(
        agent_memory,
        "record_interaction",
        lambda *args, **kwargs: record_calls.append(args),
    )

    agent = DynamicProfileAgent(
        {
            "name": "stateless",
            "role": "Stateless",
            "instruction": "Do not use memory",
            "allowed_tools": [],
            "agent_type": "mcp_stateless",
        }
    )

    assert agent._load_agent_memory("test") == ""
    agent._record_outcome("test", [], "completed")
    assert load_calls == []
    assert record_calls == []
    assert agent.select_schemas("anything") == []
