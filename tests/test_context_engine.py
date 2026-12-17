from types import SimpleNamespace

from orchestrator.context.canonical import (
    ArtifactRef,
    CanonicalContext,
    FailedAttempt,
    TaskCheckpoint,
)
from orchestrator.context.compactor import OneBoundaryCompactor, estimate_tokens
from orchestrator.context.store import ArtifactStore, ExecutionLog
from orchestrator.context_engine import DefaultContextEngine


def test_append_only_select_context_does_not_mutate_tool_results():
    engine = DefaultContextEngine()
    history = [
        {"role": "user", "content": "inspect"},
        {"role": "tool", "tool_call_id": "call-1", "content": "exact raw output" * 20},
        {"role": "assistant", "content": "done"},
    ]
    before = [dict(message) for message in history]
    prefix_before = CanonicalContext("", None, [dict(message) for message in history]).static_prefix_hash()

    selected = engine.select_context("inspect", history, 50)
    prefix_after = CanonicalContext("", None, [dict(message) for message in selected]).static_prefix_hash()

    assert history == before
    assert selected == history
    assert prefix_before == prefix_after
    assert history[1]["content"] == "exact raw output" * 20


def test_artifact_store_offloads_large_output_and_preserves_exact_original(tmp_path):
    store = ArtifactStore(tmp_path)
    original = "x" * 5000

    preview, ref = store.offload_if_large(original, tool_name="search", max_chars=4000)

    assert ref is not None
    assert ref.artifact_id in preview
    assert "bytes" in preview
    assert "Retrieve the full content" in preview
    assert store.get(ref.artifact_id) == original


def test_execution_log_remains_immutable_after_compaction(tmp_path):
    log = ExecutionLog(tmp_path / "events.jsonl")
    log.append("user", correlation_id="turn-1", content="hello")
    log.append("assistant", correlation_id="turn-1", content="working")
    log.append("tool_result", correlation_id="turn-1", tool_call_id="call-1", content="raw result")
    before = list(log.events)

    context = CanonicalContext(
        system_prompt="",
        checkpoint=None,
        messages=[
            {"role": "user", "content": "hello"},
            {"role": "tool", "tool_call_id": "call-1", "content": "raw result"},
            {"role": "assistant", "content": "working"},
            {"role": "assistant", "content": "tail 1"},
            {"role": "user", "content": "tail 2"},
            {"role": "assistant", "content": "tail 3"},
        ],
    )
    rebuilt, _ = OneBoundaryCompactor().compact(
        context,
        max_input_tokens=10,
        target_floor_ratio=0.5,
        protect_last_n=4,
        llm=None,
        artifact_store=ArtifactStore(tmp_path / "artifacts"),
    )

    assert rebuilt.messages
    assert log.events == before
    assert len(log.events) == 3


class _NoTier2LLM:
    def __init__(self):
        self.calls = 0

    def chat(self, *args, **kwargs):
        self.calls += 1
        return SimpleNamespace(content="{}")


def test_tier1_sufficient_skips_tier2(tmp_path):
    large = "z" * 5000
    messages = [
        {"role": "user", "content": "start"},
        {"role": "tool", "tool_call_id": "call-1", "content": large},
        {"role": "tool", "tool_call_id": "call-2", "content": large},
        {"role": "assistant", "content": "a"},
        {"role": "user", "content": "b"},
        {"role": "assistant", "content": "c"},
    ]
    context = CanonicalContext(system_prompt="", checkpoint=None, messages=messages)
    llm = _NoTier2LLM()

    rebuilt, metrics = OneBoundaryCompactor(threshold=0.70).compact(
        context,
        max_input_tokens=1000,
        target_floor_ratio=0.50,
        protect_last_n=2,
        llm=llm,
        artifact_store=ArtifactStore(tmp_path),
    )

    assert llm.calls == 0
    assert metrics["tier1_ran"] is True
    assert metrics["tier2_ran"] is False
    assert rebuilt.checkpoint_version == 1


class _Tier2LLM:
    def __init__(self):
        self.calls = 0

    def chat(self, *args, **kwargs):
        self.calls += 1
        return SimpleNamespace(content='{"decisions":["keep decision"],"failed_attempts":[{"action":"retry shell","error":"denied","reason_not_to_repeat":"unsafe"}],"pending_actions":["verify"]}')


def test_tier1_insufficient_runs_tier2_once_and_preserves_tail(tmp_path):
    checkpoint = TaskCheckpoint(
        task_id="task-1",
        original_objective="investigate",
        decisions=["existing decision"],
        failed_attempts=[
            FailedAttempt(action="existing failed action", error="existing error")
        ],
        artifact_refs=[
            ArtifactRef("art_existing", "search", "text/plain", 10, 3, "preview")
        ],
    )
    messages = [
        {"role": "user", "content": "investigate"},
        {"role": "tool", "tool_call_id": "call-1", "content": "x" * 5000},
        {"role": "assistant", "content": "using tools", "tool_calls": [
            {"id": "call-2", "type": "function", "function": {"name": "search", "arguments": "{}"}}
        ]},
        {"role": "tool", "tool_call_id": "call-2", "content": "tail result"},
        {"role": "user", "content": "continue"},
        {"role": "assistant", "content": "tail answer"},
    ]
    context = CanonicalContext(
        system_prompt="system",
        checkpoint=checkpoint,
        messages=messages,
        checkpoint_version=checkpoint.checkpoint_version,
    )
    llm = _Tier2LLM()

    rebuilt, metrics = OneBoundaryCompactor(threshold=0.70).compact(
        context,
        max_input_tokens=1000,
        target_floor_ratio=0.20,
        protect_last_n=4,
        llm=llm,
        artifact_store=ArtifactStore(tmp_path),
    )

    assert llm.calls == 1
    assert metrics["tier2_ran"] is True
    assert rebuilt.checkpoint is not None
    assert rebuilt.checkpoint_version == 1
    assert rebuilt.checkpoint.failed_attempts
    assert "keep decision" in rebuilt.checkpoint.decisions
    assert rebuilt.checkpoint.artifact_refs
    assert any(
        message.get("role") == "assistant" and message.get("tool_calls")
        for message in rebuilt.messages
    )
    assert any(
        message.get("role") == "tool" and message.get("tool_call_id") == "call-2"
        for message in rebuilt.messages
    )


class _ErrorLLM:
    def chat(self, *args, **kwargs):
        raise RuntimeError("provider unavailable")


def test_tier2_gracefully_falls_back_without_llm_or_on_llm_error(tmp_path):
    messages = [
        {"role": "user", "content": "objective"},
        {"role": "tool", "tool_call_id": "call-1", "content": "a" * 5000},
        {"role": "tool", "tool_call_id": "call-2", "content": "b" * 5000},
        {"role": "assistant", "content": "tail one"},
        {"role": "user", "content": "tail two"},
        {"role": "assistant", "content": "tail three"},
    ]

    for llm in (None, _ErrorLLM()):
        context = CanonicalContext(system_prompt="", checkpoint=None, messages=messages)
        rebuilt, metrics = OneBoundaryCompactor(threshold=0.70).compact(
            context,
            max_input_tokens=1000,
            target_floor_ratio=0.20,
            protect_last_n=4,
            llm=llm,
            artifact_store=ArtifactStore(tmp_path),
        )
        assert metrics["tier2_ran"] is True
        assert rebuilt.checkpoint is not None
        assert rebuilt.checkpoint.original_objective == "objective"
