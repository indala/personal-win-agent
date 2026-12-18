from __future__ import annotations

"""
Base Agent ABC — routes tasks to skills.

An agent has:
- can_handle(query) → confidence 0.0-1.0 for intent routing
- run(query, llm, executor) → response string
- available_tools: list of tool names this agent may use ([] = all tools)

Agents now have evolution hooks (agent memory):
- _load_agent_memory(query) → injects learned context before execution
- _record_outcome(query, tools, outcome) → logs what happened
- _get_dynamic_confidence(query, base) → adjusts confidence from experience
"""

import threading
from abc import ABC, abstractmethod
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from orchestrator.core import LLMClient, ToolExecutor

_stateless_agent_mode: ContextVar[bool] = ContextVar("_stateless_agent_mode", default=False)
_stateless_read_only: ContextVar[bool] = ContextVar("_stateless_read_only", default=False)
_cancel_event_var: ContextVar[threading.Event | None] = ContextVar("_cancel_event_var", default=None)

# Tools stripped from stateless MCP agent runs (no user memory, no knowledge store, no nested delegation)
_STATELESS_BLOCKED_PREFIXES = ("memory_", "knowledge_", "mcp_")
_STATELESS_BLOCKED_MODULES = (
    "orchestrator.tools.native.memory",
    "orchestrator.tools.native.knowledge",
    "orchestrator.tools.native.goals",
)
_STATELESS_BLOCKED_TOOLS = frozenset({
    "remember", "recall", "forget",
    "recall_memory", "save_memory", "list_memories", "delete_memory_entry",
    "flush_memory", "learn_from_feedback",
    "list_knowledge_files", "read_knowledge_file",
    "create_goal", "list_goals", "update_goal", "archive_goal",
    "list_agents", "delegate_to_agent", "delegate_background",
    "delegate_parallel", "check_task",
})


def is_stateless_tool_blocked(name: str, source: str = "") -> bool:
    """Return True if a tool must never be exposed in stateless MCP mode."""
    if not name:
        return True
    if name.startswith(_STATELESS_BLOCKED_PREFIXES) or name in _STATELESS_BLOCKED_TOOLS:
        return True
    return bool(source and source.startswith(_STATELESS_BLOCKED_MODULES))


def is_stateless_agent_mode() -> bool:
    """Return True when the current execution context is a stateless MCP agent call."""
    return _stateless_agent_mode.get()


def is_stateless_cancelled() -> bool:
    """Return True if the current execution context has been cancelled."""
    ev = _cancel_event_var.get()
    return ev is not None and ev.is_set()


@contextmanager
def stateless_agent_mode(
    *,
    read_only: bool = False,
    cancel_event: threading.Event | None = None,
):
    """Run an agent without loading/writing user/agent memory or calling MCP tools."""
    t_mode = _stateless_agent_mode.set(True)
    t_ro = _stateless_read_only.set(read_only)
    t_ev = _cancel_event_var.set(cancel_event)
    try:
        yield
    finally:
        _cancel_event_var.reset(t_ev)
        _stateless_read_only.reset(t_ro)
        _stateless_agent_mode.reset(t_mode)


class BaseAgent(ABC):
    """Abstract base for all agents."""

    name: str = ""
    description: str = ""
    available_tools: ClassVar[list[str]] = []
    allow_all_tools: ClassVar[bool] = False  # Explicit opt-in for broad tool access
    max_rounds: int = 8

    def __init__(self, capabilities=None) -> None:
        if capabilities is None:
            try:
                from agents.factory import PERSISTENT_CAPABILITIES
                capabilities = PERSISTENT_CAPABILITIES
            except Exception:
                from dataclasses import dataclass

                @dataclass(frozen=True)
                class _FallbackCapabilities:
                    memory: bool = True
                    evolution: bool = True
                    persistent_context: bool = True
                    allow_mcp_tools: bool = True

                capabilities = _FallbackCapabilities()
        self.capabilities = capabilities

    # Delegation tools made available to every agent automatically
    _DELEGATION_TOOLS: ClassVar[list[str]] = ["list_agents", "delegate_to_agent", "delegate_background", "delegate_parallel", "check_task"]

    def __init_subclass__(cls, **kwargs):
        """Automatically inject delegation tools into every agent's available_tools."""
        super().__init_subclass__(**kwargs)
        if cls.available_tools is not None and len(cls.available_tools) > 0:
            for dt in cls._DELEGATION_TOOLS:
                if dt not in cls.available_tools:
                    cls.available_tools = [*cls.available_tools, dt]

    def select_schemas(self, query: str = "") -> list[dict]:
        """Select tool schemas for this agent via the unified schema selector."""
        from orchestrator.tool_orchestrator import select_tool_schemas

        stateless = is_stateless_agent_mode()
        include_mcp = False if stateless else None

        if self.allow_all_tools:
            schemas = select_tool_schemas(query=query, allow_all=True, include_mcp=include_mcp)
        elif self.available_tools:
            schemas = select_tool_schemas(
                query=query, allowlist=self.available_tools, include_mcp=include_mcp
            )
        else:
            schemas = select_tool_schemas(query=query, include_mcp=include_mcp)

        if not stateless:
            return schemas
        from orchestrator.policy import RISK_READ, get_tool_risk_tier
        from orchestrator.tools import get_tool_registrations

        regs = get_tool_registrations()
        read_only = _stateless_read_only.get()
        out = []
        for s in schemas:
            name = (s.get("function") or {}).get("name", "")
            reg = regs.get(name)
            src = str(getattr(reg, "source", "") or "") if reg is not None else ""
            if is_stateless_tool_blocked(name, src):
                continue
            if read_only and get_tool_risk_tier(name, tool_kind=getattr(reg, "kind", None)) != RISK_READ:
                continue
            out.append(s)
        return out

    def can_handle(self, query: str) -> float:
        """
        LLM-based intent routing with description matching.

        When agent memory is empty (cold start), uses a lightweight LLM call
        to match the query against this agent's description. Returns confidence
        0.0-1.0 based on semantic similarity.

        Once memory accumulates, can_handle_evolved() adds memory-based adjustments.
        """
        # Check if agent has memory — if so, defer to evolved routing
        try:
            from memory.agent_memory import _load
            memory = _load()
            agent_data = memory.get(self.name, {})
            has_memory = bool(
                agent_data.get("interactions") or
                agent_data.get("corrections") or
                agent_data.get("rules")
            )
            if has_memory:
                # Memory exists — let can_handle_evolved() handle routing
                return 0.0
        except Exception:
            pass

        # Cold start — use LLM-based description matching
        if not self.description or not query:
            return 0.0

        try:
            from orchestrator.core import LLMClient
            client = LLMClient()

            prompt = (
                f"You are a routing classifier. Determine if this query matches the agent's capability.\n\n"
                f"Agent: {self.name}\n"
                f"Description: {self.description}\n\n"
                f"Query: {query}\n\n"
                "Output ONLY a confidence score 0.0-1.0 where:\n"
                "- 0.0-0.3: Not a match\n"
                "- 0.4-0.6: Possible match\n"
                "- 0.7-1.0: Strong match\n\n"
                "Output ONLY the number (e.g. '0.75'), no explanation."
            )

            messages = [{"role": "system", "content": prompt}]
            resp = client.chat(messages, tools=None, reason="agent_routing_seed")

            if resp and hasattr(resp, "content") and resp.content:
                score_text = resp.content.strip()
                score = float(score_text)
                return max(0.0, min(1.0, score))
        except Exception:
            pass

        return 0.0

    @abstractmethod
    def run(self, query: str, llm: LLMClient, executor: ToolExecutor) -> str:
        """Execute the task using available skills and tools. Returns response text."""
        ...

    # ──────────────────────────────────────────────
    #  Evolution Hooks
    # ──────────────────────────────────────────────

    def can_handle_evolved(self, query: str) -> float:
        """
        Dynamic can_handle — static baseline + memory-based adjustment.

        Returns confidence 0.0-1.0 incorporating what the agent
        has learned from past corrections and successful interactions.
        """
        base = self.can_handle(query)
        adjustment = self._get_confidence_adjustment(query)
        evolved = max(0.0, min(1.0, base + adjustment))
        if evolved != base:
            import logging
            logging.getLogger(__name__).debug(
                "'%s' confidence: %.2f base → %.2f evolved (adj=%.2f)",
                self.name, base, evolved, adjustment,
            )
        return evolved

    def _load_agent_memory(self, query: str) -> str:
        """
        Load relevant evolved context from agent memory.

        Injected into the agent's system prompt before execution
        so the agent benefits from past learnings.
        """
        caps = getattr(self, "capabilities", None)
        if is_stateless_agent_mode():
            return ""
        if caps is not None and not getattr(caps, "memory", True):
            return ""
        try:
            from memory.agent_memory import get_context
            return get_context(self.name, query)
        except Exception:
            return ""

    def _record_outcome(
        self, query: str, tools_used: list[str], outcome: str = "completed"
    ):
        """Log this interaction to agent memory for future learning."""
        caps = getattr(self, "capabilities", None)
        if is_stateless_agent_mode():
            return
        if caps is not None and not getattr(caps, "evolution", True):
            return
        try:
            from memory.agent_memory import record_interaction
            record_interaction(self.name, query, tools_used, outcome)
        except Exception:
            pass

    def _get_confidence_adjustment(self, query: str) -> float:
        """
        Get memory-based confidence adjustment (-0.3 to +0.3).

        Override in subclasses to add agent-specific logic.
        """
        try:
            from memory.agent_memory import get_confidence_adjustment
            return get_confidence_adjustment(self.name, query)
        except Exception:
            return 0.0

    def _apply_correction(self, original_query: str, correction_text: str):
        """
        Process a user correction into a learned rule for this agent.
        """
        try:
            from memory.agent_memory import process_correction
            process_correction(self.name, original_query, correction_text)
        except Exception:
            pass

    # ──────────────────────────────────────────────
    #  Capabilities
    # ──────────────────────────────────────────────

    def get_capabilities(self) -> dict:
        """Return a description of this agent's capabilities for other agents."""
        if self.allow_all_tools:
            tools_desc = ["*"]
        elif self.available_tools:
            tools_desc = list(self.available_tools)
        else:
            tools_desc = ["query_filtered"]
        return {
            "name": self.name,
            "description": self.description,
            "available_tools": tools_desc,
        }
