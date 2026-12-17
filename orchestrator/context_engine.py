"""
ContextEngine ABC — pluggable context selection and compression.

Pattern from hermes-agent's ContextEngine abstract base class.

Decouples three orthogonal concerns:
  1. select_context()   — which history/memory to include BEFORE a request
  2. on_turn_complete() — post-turn observation (routing, indexing, learning)
  3. compress()         — when to summarize and how

Any class implementing ContextEngine can be registered via
RaphaelOrchestrator.set_context_engine() and will be called automatically
from the message processing loop.

Built-in implementation: DefaultContextEngine
  - Uses ContextCompressor for compression
  - Uses memory_agent.get_relevant_context() for pre-request selection
  - Applies token budget capping on included history

Custom implementations can add:
  - Vector search (FAISS/BM25) for retrieval-augmented context
  - Per-turn indexing for later retrieval
  - Dynamic compression thresholds per-model
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from orchestrator.core import LLMClient

logger = logging.getLogger(__name__)


class ContextEngine(ABC):
    """Abstract base for context selection, observation, and compression.

    Implementations are called by RaphaelOrchestrator at key points
    in the message processing loop.
    """

    @abstractmethod
    def select_context(
        self,
        user_query: str,
        history: list[dict],
        max_history: int,
    ) -> list[dict]:
        """Select which history turns to include in the next LLM request.

        Called BEFORE the LLM call. Implementations can:
        - Filter irrelevant turns
        - Re-rank by relevance to the current query
        - Cap total token budget
        - Inject retrieved memory chunks

        Args:
            user_query:  The current user message.
            history:     Full conversation history list.
            max_history: Configured MAX_HISTORY ceiling.

        Returns:
            A (possibly filtered/trimmed) history list to pass to the LLM.
        """
        ...

    @abstractmethod
    def on_turn_complete(
        self,
        user_query: str,
        assistant_response: str,
        history: list[dict],
    ) -> None:
        """Observe a completed turn for indexing, routing, or learning.

        Called AFTER the LLM produces its final text response.
        Runs in the main thread — keep it fast or spawn a background task.

        Args:
            user_query:          The user's message that triggered this turn.
            assistant_response:  The final assistant text (not tool calls).
            history:             Full conversation history after this turn.
        """
        ...

    @abstractmethod
    def compress(
        self,
        history: list[dict],
        llm: LLMClient,
        max_history: int,
    ) -> list[dict]:
        """Compress conversation history when it exceeds the context budget.

        Called when history length exceeds the threshold. Implementations
        should preserve semantic meaning while reducing token count.

        Args:
            history:     Current conversation history.
            llm:         LLMClient for summarization calls.
            max_history: Configured MAX_HISTORY ceiling.

        Returns:
            Compressed history list.
        """
        ...


class DefaultContextEngine(ContextEngine):
    """Production context engine — compression + keyword-based selection.

    Wraps ContextCompressor for compression logic and memory_agent for
    pre-request keyword retrieval. This is Raphael's default engine.
    """

    def __init__(
        self,
        threshold_percent: float = 0.8,
        protect_last_n: int = 6,
        protect_first_n: int = 3,
        min_history_for_compression: int = 12,
        max_history_tokens: int = 8000,
        artifact_store=None,
        execution_log=None,
    ):
        from orchestrator.context_compressor import ContextCompressor
        from orchestrator.context.store import ArtifactStore, ExecutionLog

        self._compressor = ContextCompressor(
            threshold_percent=threshold_percent,
            protect_last_n=protect_last_n,
            protect_first_n=protect_first_n,
            min_history_for_compression=min_history_for_compression,
        )
        self._max_history_tokens = max_history_tokens
        self._turn_count = 0
        self._artifact_store = artifact_store or ArtifactStore()
        self._execution_log = execution_log or ExecutionLog()
        self._checkpoint = None
        self._checkpoint_version = 0

    def select_context(
        self,
        user_query: str,
        history: list[dict],
        max_history: int,
    ) -> list[dict]:
        """Return a shallow provider-safe copy without mutating active history."""
        if not history:
            return []
        return [dict(turn) for turn in history]

    def on_turn_complete(
        self,
        user_query: str,
        assistant_response: str,
        history: list[dict],
    ) -> None:
        """Track turn count. Subclasses can override for indexing/learning."""
        self._turn_count += 1

    def compress(
        self,
        history: list[dict],
        llm: LLMClient,
        max_history: int,
    ) -> list[dict]:
        """Delegate to the one-boundary canonical compactor."""
        from orchestrator.context.canonical import CanonicalContext
        from orchestrator.context.compactor import OneBoundaryCompactor, estimate_tokens

        if estimate_tokens(history) < int(self._max_history_tokens * 0.70):
            return [dict(turn) for turn in history]

        context = CanonicalContext(
            system_prompt="",
            checkpoint=self._checkpoint,
            messages=[dict(turn) for turn in history],
            checkpoint_version=self._checkpoint_version,
        )
        compactor = OneBoundaryCompactor(threshold=0.70)
        rebuilt, _metrics = compactor.compact(
            context,
            max_input_tokens=self._max_history_tokens,
            target_floor_ratio=0.50,
            protect_last_n=min(self._compressor.protect_last_n, 6),
            llm=llm,
            artifact_store=self._artifact_store,
        )
        self._checkpoint = rebuilt.checkpoint
        self._checkpoint_version = rebuilt.checkpoint_version
        return [dict(turn) for turn in rebuilt.messages]


# ── Global default engine ─────────────────────────────────────

_default_engine: ContextEngine | None = None


def get_default_engine() -> ContextEngine:
    """Return (and lazily create) the global default context engine."""
    global _default_engine
    if _default_engine is None:
        _default_engine = DefaultContextEngine()
    return _default_engine


def set_default_engine(engine: ContextEngine) -> None:
    """Replace the global default engine with a custom implementation."""
    global _default_engine
    logger.info("ContextEngine replaced with %s", type(engine).__name__)
    _default_engine = engine
