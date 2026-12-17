import json
from types import SimpleNamespace

import pytest


def test_legacy_memory_migration_preserves_old_keys():
    from memory.memory_manager import _migrate_legacy_memory_unlocked

    migrated = _migrate_legacy_memory_unlocked({
        "identity": "Ada",
        "preferences": {"theme": "dark"},
        "projects": {"raphael": "desktop assistant"},
        "relationships": {"team": "Engineering"},
        "wishes": "Improve reliability",
        "notes": "Keep the build clean",
    })

    assert migrated["user_memory"]["identity"]["value"] == "Ada"
    assert migrated["user_memory"]["preferences"] == {"theme": "dark"}
    assert migrated["feature_memory"]["raphael"]["value"] == "desktop assistant"
    assert migrated["user_memory"]["relationships"]["team"] == "Engineering"


def test_task_checkpoint_failure_logs_warning(monkeypatch, tmp_path):
    import orchestrator.task_manager as module
    from orchestrator.task_manager import TaskManager

    monkeypatch.setattr(TaskManager, "TASK_CHECKPOINT_FILE", tmp_path / "tasks.json")
    monkeypatch.setattr(TaskManager, "_checkpoint_path", lambda: (_ for _ in ()).throw(OSError("disk full")))

    warnings = []
    monkeypatch.setattr(module.logger, "warning", lambda message, *args: warnings.append(message % args))

    TaskManager._save_checkpoint()

    assert warnings
    assert "disk full" in warnings[0]


def test_parallel_task_steps_have_unique_deterministic_labels():
    from skills.task_executor import TaskExecutorSkill

    class Executor:
        def execute(self, tool_name, args):
            return tool_name

    plan = [
        {"action": "First", "tool": "tool_a", "depends_on": []},
        {"action": "Second", "tool": "tool_b", "depends_on": []},
    ]
    output = TaskExecutorSkill().execute(None, Executor(), plan)

    labels = [line.split(": ", 1)[0] for line in output.splitlines()]
    assert set(labels) == {"Step 1", "Step 2"}
    assert len(labels) == 2


@pytest.mark.parametrize("tool_name", [
    "power_shutdown",
    "process_kill",
    "delete_memory_entry",
])
def test_high_impact_native_tools_ignore_confirm_argument(tool_name):
    from orchestrator.policy import evaluate_tool_call

    decision = evaluate_tool_call(tool_name, {"confirm": True})

    assert decision.requires_confirmation
    assert not decision.allowed


def test_wrapped_mws_mutating_tool_ignore_confirm_argument():
    from orchestrator.policy import evaluate_wrapped_tool_call

    catalog = {
        ("explorer", "delete_file"): {
            "canonical_name": "delete_file",
            "operation": "delete",
            "risk_tier": "high_impact",
        }
    }
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {
            "server": "explorer",
            "name": "delete_file",
            "arguments": {"confirm": True, "path": "a.txt"},
        },
        trusted_catalog=catalog,
    )

    assert decision.requires_confirmation
    assert not decision.allowed


def test_memory_chat_retention_prepass(monkeypatch):
    import orchestrator.memory_agent as memory_agent

    old = {
        "chat_memory": {
            "2020-01-01": {"value": "Old chat", "updated": "2020-01-01"},
            "2026-12-17": {"value": "Recent chat", "updated": "2026-12-17"},
        }
    }
    monkeypatch.setattr(memory_agent.config, "MEMORY_CHAT_RETENTION_DAYS", 30)

    pruned = memory_agent._prune_stale_chat_memory(old)

    assert "2020-01-01" not in pruned["chat_memory"]
    assert "2026-12-17" in pruned["chat_memory"]


def test_memory_consolidation_aborts_large_core_drop(monkeypatch):
    import orchestrator.memory_agent as memory_agent
    import memory.memory_manager as memory_manager

    existing = {
        "user_memory": {
            "name": {"value": "Ada", "updated": "2026-12-01"},
            "role": {"value": "Engineer", "updated": "2026-12-01"},
            "city": {"value": "London", "updated": "2026-12-01"},
        },
        "daily_task_memory": {},
        "chat_memory": {},
        "feature_memory": {
            "editor": {"value": "VS Code", "updated": "2026-12-01"},
            "tts": {"value": "Edge", "updated": "2026-12-01"},
        },
    }
    monkeypatch.setattr(memory_agent, "load_memory", lambda: existing)

    class FakeLLMClient:
        def chat(self, *args, **kwargs):
            return SimpleNamespace(content=json.dumps({
                "user_memory": {},
                "daily_task_memory": {},
                "chat_memory": {},
                "feature_memory": {},
            }))

    import orchestrator.core as core
    monkeypatch.setattr(core, "LLMClient", FakeLLMClient)

    saved = []
    monkeypatch.setattr(memory_manager, "save_memory", lambda value: saved.append(value))

    memory_agent.consolidate_memory([])

    assert saved == []


def test_sign_binary_skips_without_password(monkeypatch, tmp_path, capsys):
    import build_app

    monkeypatch.delenv("RAPHAEL_CODESIGN_PASSWORD", raising=False)
    assert build_app.sign_binary(tmp_path / "Raphael.exe") is False
    assert "RAPHAEL_CODESIGN_PASSWORD" in capsys.readouterr().out
