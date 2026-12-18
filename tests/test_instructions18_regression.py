import json
import threading
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import config
import memory.agent_memory as agent_memory
import orchestrator.memory_agent as memory_agent
from memory.memory_manager import save_memory, search_memory
from memory.sqlite_store import MemoryStore


def test_sqlite_replace_categories_deletes_removed_keys_and_preserves_untouched(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.replace_categories({
        "chat_memory": {
            "old_chat": {"value": "old secret", "updated": "2026-01-01"},
            "kept_chat": {"value": "new topic", "updated": "2026-01-02"},
        },
        "capability_memory": {
            "browser": {"value": "web control", "updated": "2026-01-01"},
        },
        "planning_memory": {
            "deploy": {"value": "successful plan", "updated": "2026-01-01"},
        },
    })

    store.replace_categories({
        "chat_memory": {
            "kept_chat": {"value": "new topic", "updated": "2026-01-03"},
        },
    })

    loaded = store.load_all()
    assert "old_chat" not in loaded["chat_memory"]
    assert "kept_chat" in loaded["chat_memory"]
    assert "browser" in loaded["capability_memory"]
    assert "deploy" in loaded["planning_memory"]
    assert all(
        result["key"] != "old_chat"
        for result in store.search("old secret")
    )


def test_sqlite_replace_categories_rolls_back_on_mid_transaction_error(tmp_path, monkeypatch):
    import memory.sqlite_store as sqlite_store

    store = MemoryStore(tmp_path / "memory.db")
    store.replace_categories({
        "user_memory": {"name": {"value": "Alice"}},
    })
    original = store.load_all()

    real_normalize = sqlite_store._normalise_category
    calls = {"count": 0}

    def fail_second(category):
        calls["count"] += 1
        if calls["count"] == 2:
            raise RuntimeError("forced replacement failure")
        return real_normalize(category)

    monkeypatch.setattr(sqlite_store, "_normalise_category", fail_second)
    try:
        store.replace_categories({
            "user_memory": {"name": {"value": "Bob"}},
            "chat_memory": {"chat": {"value": "changed"}},
        })
    except RuntimeError:
        pass
    else:
        raise AssertionError("replace_categories should raise")

    assert store.load_all()["user_memory"]["name"]["value"] == "Alice"


def test_save_memory_invalidates_context_cache(tmp_path, monkeypatch):
    import memory.memory_manager as memory_manager
    import memory.sqlite_store as sqlite_store

    store = MemoryStore(tmp_path / "memory.db")
    monkeypatch.setattr(memory_manager, "_USE_SQLITE", True)
    monkeypatch.setattr(memory_manager, "_store", store)
    invalidated = MagicMock()
    monkeypatch.setattr(
        "orchestrator.memory_agent._invalidate_context_cache",
        invalidated,
    )

    save_memory({
        "chat_memory": {
            "topic": {"value": "portfolio", "updated": "2026-12-18"},
        },
    })

    invalidated.assert_called_once()
    assert store.load_all()["chat_memory"]["topic"]["value"] == "portfolio"


def test_normalize_memory_categories_preserves_all_categories_and_duplicate_values():
    memory = {
        "user_memory": {"name": {"value": "Ada"}},
        "daily_task_memory": {"task": {"value": "ship"}},
        "chat_memory": {"today": {"value": "discussion"}},
        "feature_memory": {
            "default_editor": {"value": "VS Code"},
            "preferred_ide": {"value": "VS Code"},
        },
        "capability_memory": {"browser": {"value": "web"}},
        "planning_memory": {"deploy": {"value": "plan"}},
    }

    normalized = memory_agent._normalize_memory_categories(memory)

    assert set(normalized) == {
        "user_memory",
        "daily_task_memory",
        "chat_memory",
        "feature_memory",
        "capability_memory",
        "planning_memory",
    }
    assert "default_editor" in normalized["feature_memory"]
    assert "preferred_ide" in normalized["feature_memory"]


def test_agent_memory_concurrent_record_and_correction_updates_do_not_lose(tmp_path, monkeypatch):
    monkeypatch.setattr(agent_memory, "AGENT_MEMORY_PATH", tmp_path / "agent_evolution.json")
    agent_memory._context_cache.clear()
    monkeypatch.setattr(
        agent_memory,
        "_call_llm",
        lambda prompt, reason=None: json.dumps({
            "rule": "Always use the concise response format",
            "condition": "when asked",
        }),
    )

    threads = []
    for index in range(20):
        threads.append(threading.Thread(
            target=agent_memory.record_interaction,
            args=("raphael", f"interaction {index}", [], "completed"),
        ))
    for index in range(10):
        threads.append(threading.Thread(
            target=agent_memory.process_correction,
            args=("raphael", f"query {index}", "be concise"),
        ))

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)

    memory = agent_memory._load()
    namespace = memory["raphael"]
    assert len(namespace["interactions"]) == 20
    assert namespace["total_interactions"] == 20
    assert len(namespace["corrections"]) == 10


def test_agent_memory_monotonic_counter_triggers_after_ring_buffer(monkeypatch):
    monkeypatch.setattr(
        agent_memory,
        "_load",
        lambda: {
            "raphael": {
                "interactions": [{"query": "old"}] * 50,
                "corrections": [],
                "rules": [],
                "last_consolidated_count": 50,
                "total_interactions": 80,
            }
        },
    )
    monkeypatch.setattr(agent_memory, "_last_consolidation_time", 0)
    event = threading.Event()
    monkeypatch.setattr(agent_memory, "consolidate", lambda: event.set())

    agent_memory.maybe_consolidate()
    assert event.wait(timeout=2)


def test_run_memory_agent_skips_trivial_and_processes_explicit_remember(monkeypatch):
    client = MagicMock()
    client.chat.return_value = SimpleNamespace(
        content=json.dumps({"user_memory": {"favorite_color": "blue"}})
    )
    monkeypatch.setattr(
        "orchestrator.core.LLMClient",
        lambda *args, **kwargs: client,
    )
    monkeypatch.setattr(
        memory_agent,
        "update_memory",
        lambda updates: updates,
    )

    memory_agent.run_memory_agent("ok", "done")
    memory_agent.run_memory_agent("thanks", "you're welcome")
    client.chat.assert_not_called()

    memory_agent.run_memory_agent("Remember that I prefer VS Code", "I'll remember")
    client.chat.assert_called_once()


def test_consolidate_memory_bounds_payload_and_returns_true(monkeypatch):
    huge_chat = {
        f"chat_{index}": {"value": "x" * 1000}
        for index in range(100)
    }
    memory = {
        "user_memory": {"name": {"value": "Ada"}},
        "daily_task_memory": {"task": {"value": "ship"}},
        "chat_memory": huge_chat,
        "feature_memory": {"editor": {"value": "VS Code"}},
        "capability_memory": {"browser": {"value": "web"}},
        "planning_memory": {"deploy": {"value": "plan"}},
    }
    monkeypatch.setattr(memory_agent, "load_memory", lambda: memory)
    captured = {}

    class FakeClient:
        def chat(self, messages, tools, reason):
            captured["prompt"] = messages[0]["content"]
            return SimpleNamespace(content=json.dumps({
                "user_memory": {"name": {"value": "Ada"}},
                "daily_task_memory": {},
                "chat_memory": {"recent": {"value": "bounded"}},
                "feature_memory": {"editor": {"value": "VS Code"}},
            }))

    monkeypatch.setattr(
        "orchestrator.core.LLMClient",
        lambda *args, **kwargs: FakeClient(),
    )
    saved = MagicMock()
    monkeypatch.setattr(
        "memory.memory_manager.save_memory",
        saved,
    )

    history = [
        {"role": "user", "content": f"turn {index} " + "history " * 50}
        for index in range(100)
    ]
    success = memory_agent.consolidate_memory(history)

    assert success is True
    assert len(history) == 100
    assert len(captured["prompt"]) < 40000
    assert "chat_99" in captured["prompt"]
    assert "chat_69" not in captured["prompt"]
    saved.assert_called_once()
    consolidated = saved.call_args.args[0]
    assert consolidated["capability_memory"] == memory["capability_memory"]
    assert consolidated["planning_memory"] == memory["planning_memory"]


def test_failed_consolidation_returns_false_and_does_not_save(monkeypatch):
    memory = {
        "user_memory": {"name": {"value": "Ada"}},
        "daily_task_memory": {},
        "chat_memory": {"old": {"value": "preserve"}},
        "feature_memory": {},
        "capability_memory": {},
        "planning_memory": {},
    }
    monkeypatch.setattr(memory_agent, "load_memory", lambda: memory)
    saved = MagicMock()
    monkeypatch.setattr(
        "memory.memory_manager.save_memory",
        saved,
    )

    class FakeClient:
        def chat(self, messages, tools, reason):
            return SimpleNamespace(content="[Error calling LLM] unavailable")

    monkeypatch.setattr(
        "orchestrator.core.LLMClient",
        lambda *args, **kwargs: FakeClient(),
    )

    success = memory_agent.consolidate_memory([{"role": "user", "content": "hello"}])

    assert success is False
    saved.assert_not_called()
    assert memory["chat_memory"]["old"]["value"] == "preserve"


def test_idle_consolidation_retry_state_clears_or_backoffs(monkeypatch):
    from controller.raphael_controller import RaphaelController
    from orchestrator.runtime_state import state

    controller = SimpleNamespace(
        _consolidation_retry_count=0,
        _next_consolidation_retry_at=0.0,
        _consolidation_triggered=True,
    )

    state.memory_needs_consolidation = True
    RaphaelController._handle_consolidation_result(controller, False)
    assert state.memory_needs_consolidation is True
    assert controller._consolidation_retry_count == 1
    assert controller._next_consolidation_retry_at > 0

    RaphaelController._handle_consolidation_result(controller, False)
    assert controller._consolidation_retry_count == 2
    RaphaelController._handle_consolidation_result(controller, False)
    assert controller._consolidation_retry_count == 3
    assert state.memory_needs_consolidation is False

    state.memory_needs_consolidation = True
    RaphaelController._handle_consolidation_result(controller, True)
    assert state.memory_needs_consolidation is False
    assert controller._consolidation_retry_count == 0
