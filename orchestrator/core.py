from __future__ import annotations

"""
Core orchestrator — the brain of Agent.
Manages the LLM conversation loop, tool execution, and module coordination.
"""

import json
import logging
import sys
import threading
import time
from collections import defaultdict
from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import httpx
from openai import OpenAI

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contextlib

import config
from orchestrator.runtime_state import state
from orchestrator.model_state_manager import get_model_state_manager

MODEL_STATE_TRACKING_ENABLED = config.MODEL_STATE_TRACKING_ENABLED
from orchestrator.background import BackgroundTask, init_runner
from orchestrator.background_reviewer import spawn_background_review
from orchestrator.context_scrubber import scrub_text
from orchestrator.message_sanitizer import sanitize_history
from orchestrator.event_adapter import stream_with_events
from orchestrator.event_bus import (
    TASK_COMPLETED,
    TASK_FINISHED,
    TOOL_EXECUTED,
    TOOL_FAILED,
    EventBus,
)
from orchestrator.event_payloads import TaskFinishedPayload
from orchestrator.events import (
    InterruptedEvent,
    ProgressEvent,
    StreamEvent,
    TaskCompleteEvent,
    TaskErrorEvent,
    ThinkingEvent,
    TokenEvent,
    ToolErrorEvent,
    ToolResultEvent,
    ToolStartEvent,
)
from orchestrator.baseline import baseline_timed
from orchestrator.log_utils import (
    clear_request_id,
    finalize_timeline,
    log_event,
    set_request_id,
    start_timeline,
)
from orchestrator.plugin import get_hooks
from orchestrator.policy import ConfirmationRequest, evaluate_tool_call, permission_message
from orchestrator.tool_usage import (
    OUTCOME_CACHE_HIT,
    OUTCOME_DENIED,
    OUTCOME_FAILED,
    OUTCOME_UNKNOWN,
    UNKNOWN_TOOL_MARKER,
    classify_result_outcome,
    record_tool_usage,
    resolve_provider_kind,
)
from orchestrator.tools import (
    are_mcp_tools_initialized,
    get_mcp_generation,
    get_tool_schemas,
)
from orchestrator.loop_guard import LoopGuard

logger = logging.getLogger(__name__)


def _parse_tool_args(arguments: str | None) -> dict:
    """Parse a tool call's JSON arguments, never raising on malformed input."""
    try:
        parsed = json.loads(arguments) if arguments else {}
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


class _LLMResponse:
    """Simple wrapper to make error responses work like OpenAI response objects."""
    def __init__(self, content: str):
        self.content = content
        self.tool_calls = None


@dataclass
class RequestBudget:
    """Cap on tokens and total execution time for an orchestrator turn."""
    max_tokens: int = field(
        default_factory=lambda: getattr(config, "REQUEST_MAX_TOKENS", 16384)
    )
    time_budget_seconds: float = field(
        default_factory=lambda: getattr(
            config,
            "REQUEST_TIME_BUDGET_SECONDS",
            90.0,
        )
    )
    start_time: float = field(default_factory=time.time)

    def is_exceeded(self, current_tokens: int = 0) -> bool:
        if current_tokens > self.max_tokens:
            return True
        if (time.time() - self.start_time) > self.time_budget_seconds:
            return True
        return False

    def format_exceeded_message(self, current_tokens: int = 0) -> str:
        """Describe the configured request limits and which ones were exceeded."""
        exceeded = []
        if current_tokens > self.max_tokens:
            exceeded.append(f"token limit ({self.max_tokens:,} tokens)")
        if (time.time() - self.start_time) > self.time_budget_seconds:
            exceeded.append(f"time limit ({self.time_budget_seconds:g}s)")
        limits = "; ".join(exceeded) if exceeded else "configured limit"
        return (
            f"Request budget exceeded ({limits}; configured maximum "
            f"{self.max_tokens:,} tokens and {self.time_budget_seconds:g}s). "
            "Stopped execution safely."
        )


def _is_llm_error(content: str | None) -> bool:
    """Return True if a response content string signals a classified LLM error.

    Matches both the legacy ``[Error calling LLM...]`` format and the new
    classified error format produced by error_classifier (starts with an icon
    followed by a provider message, or the legacy bracket format).
    """
    if not content:
        return False
    return (
        content.startswith("[Error calling LLM")
        or content.startswith("💳 ")
        or content.startswith("⏱ ")
        or content.startswith("🔑 ")
        or content.startswith("📄 ")
        or content.startswith("🔍 ")
        or content.startswith("⚠️ ")
        or content.startswith("🌐 ")
        or content.startswith("❌ ")
    )


class LLMClient:
    """Abstracted LLM client supporting multiple backends with fallback."""

    def __init__(self, backend: str | None = None, model: str | None = None, fallback_model: str | None = None,
                 endpoint: str | None = None):
        # ── Resolve endpoint from registry ──────────────────────────
        self.backend = backend or config.LLM_BACKEND
        self._original_backend = self.backend
        self._endpoint_name = endpoint or self.backend

        # Load from dynamic endpoint registry
        self._ep = self._resolve_endpoint(self._endpoint_name)
        self._build_state(model, fallback_model)

        self._auth_failed_backends: set[str] = set()
        from orchestrator.context.store import ArtifactStore, ExecutionLog
        from orchestrator.context.metrics import MetricsLogger

        self._artifact_store = ArtifactStore()
        self._execution_log = ExecutionLog()
        self._metrics_logger = MetricsLogger()
        self._request_seq = 0
        self._failover_from = ""
        self._failover_reason = ""
        self._offloaded_artifacts_count = 0

    @baseline_timed("routing")
    def _resolve_endpoint(self, name: str):
        """Resolve an endpoint by name, falling back to the highest-priority configured endpoint."""
        from orchestrator.endpoint_registry import all as _all_eps
        from orchestrator.endpoint_registry import get as _get_ep
        from orchestrator.endpoint_registry import load as _load_eps
        ep = _get_ep(name)
        if ep:
            return ep

        # Registry may not be loaded yet — force load and retry
        with contextlib.suppress(Exception):
            _load_eps()
        ep = _get_ep(name)
        if ep:
            return ep

        # No matching endpoint — auto-pick the highest-priority one
        all_eps = _all_eps()
        if all_eps:
            picked = all_eps[0]
            logger.warning(
                "No endpoint named '%s' in settings.toml; auto-selected '%s' (priority %d). "
                "Set [[endpoints]] name='%s' or change LLM_BACKEND in settings.toml.",
                name, picked.name, picked.priority, name,
            )
            return picked

        raise ValueError(
            f"No endpoint found for '{name}' and no endpoints configured in settings.toml. "
            "Add [[endpoints]] entries to ~/.agent/settings.toml."
        )

    def _build_state(self, model: str | None, fallback_model: str | None):
        """Set up all state from the resolved endpoint."""
        self.backend = self._ep.name
        self._original_backend = self.backend
        self.fallback_backends = self._build_fallback_list()
        self.client = OpenAI(
            base_url=self._ep.base_url,
            api_key=self._ep.api_key or "dummy-key",
            http_client=self._build_http_client(),
            max_retries=0,
        )
        self.model = model or self._ep.text_model
        self.vision_model = self._ep.vision_model or self.model

        # Dedicated vision client (lazily built, bound to vision_priority)
        self._vision_client = None
        self._vision_client_lock = threading.Lock()

        self._fallback_models = self._resolve_fallback_models(self._ep, fallback_model)
        self._fallback_model = self._fallback_models[0] if self._fallback_models else None

    @staticmethod
    def _resolve_fallback_models(ep: Any, override: str | None = None) -> list[str]:
        """Resolve fallback model list for an endpoint, with optional explicit override."""
        if override:
            return [override]
        if getattr(ep, "fallback_models", None):
            return list(ep.fallback_models)
        if getattr(ep, "fallback_model", None):
            return [ep.fallback_model]
        return []

    def _build_http_client(self) -> httpx.Client:
        """Shared persistent HTTP client with HTTP/2 multiplexing & connection pooling."""
        if not hasattr(self, "_shared_http_client") or getattr(self._shared_http_client, "is_closed", True):  # type: ignore[has-type]
            timeout = httpx.Timeout(
                connect=config.LLM_CONNECT_TIMEOUT,
                read=config.LLM_READ_TIMEOUT,
                write=10.0,
                pool=5.0,
            )
            limits = httpx.Limits(max_keepalive_connections=20, max_connections=50)
            try:
                self._shared_http_client = httpx.Client(  # type: ignore[has-type]
                    http2=True,
                    timeout=timeout,
                    limits=limits,
                )
            except Exception:
                self._shared_http_client = httpx.Client(  # type: ignore[has-type]
                    http2=False,
                    timeout=timeout,
                    limits=limits,
                )
        return self._shared_http_client

    def _build_client_from_ep(self) -> OpenAI:
        """Build client from the endpoint registry entry."""
        return OpenAI(
            base_url=self._ep.base_url,
            api_key=self._ep.api_key or "dummy-key",
            http_client=self._build_http_client(),
            max_retries=0,
        )

    def _build_fallback_list(self) -> list[str]:
        """Build fallback list from endpoint registry using text_priority order."""
        from orchestrator.endpoint_registry import all as _all_eps
        from orchestrator.endpoint_registry import get_text_priority
        text_priority = get_text_priority()
        all_names = {ep.name for ep in _all_eps()}
        if text_priority:
            return [n for n in text_priority if n in all_names and n != self.backend]
        # Fallback: all endpoints in registry order
        return [ep.name for ep in _all_eps() if ep.name != self.backend]

    @staticmethod
    def _is_rate_limit_error(error: Exception) -> tuple[bool, int | None]:
        """Detect whether *error* is a rate-limit (429) and extract Retry-After seconds if present."""
        status_code = getattr(error, "status_code", None)
        resp = getattr(error, "response", None)
        if status_code is None and resp is not None:
            status_code = getattr(resp, "status_code", None)

        error_str = str(error).lower()
        is_rl = status_code == 429 or any(
            phrase in error_str
            for phrase in ("429", "rate limit", "rate_limit", "too many requests", "quota exceeded")
        )
        retry_after: int | None = None
        if is_rl and resp is not None and hasattr(resp, "headers"):
            raw_ra = resp.headers.get("retry-after")
            if raw_ra:
                with contextlib.suppress(ValueError, TypeError):
                    retry_after = max(1, int(float(raw_ra)))
        return is_rl, retry_after

    def _ordered_endpoints(
        self, use_vision_model: bool = False, exclude: set[str] | None = None
    ) -> list[str]:
        """Return configured endpoints in priority order, excluding failed/skipped ones."""
        from orchestrator.endpoint_registry import (
            all as _all_eps,
            get_text_priority,
            get_vision_priority,
        )

        excluded = set(self._auth_failed_backends)
        if exclude:
            excluded.update(exclude)

        priority = get_vision_priority() if use_vision_model else get_text_priority()
        if not priority:
            priority = config.VISION_PRIORITY if use_vision_model else config.TEXT_PRIORITY

        all_names = [ep.name for ep in _all_eps()]
        ordered: list[str] = []
        seen: set[str] = set()
        for name in [*priority, *self.fallback_backends, *all_names]:
            if name and name not in seen and name not in excluded:
                seen.add(name)
                ordered.append(name)
        return ordered

    def _pick_next_available_endpoint(
        self, use_vision_model: bool = False, exclude: set[str] | None = None
    ) -> str | None:
        """Pick the highest-priority endpoint that is not auth-failed or rate-limited."""
        mgr = get_model_state_manager() if MODEL_STATE_TRACKING_ENABLED else None
        for name in self._ordered_endpoints(use_vision_model=use_vision_model, exclude=exclude):
            if mgr is None or mgr.is_available(name):
                return name
        return None


    def _switch_backend(self, backend: str) -> bool:
        """Switch to a different LLM backend. Returns True on success."""
        if backend == self.backend:
            return True
        old_backend = self.backend
        self.backend = backend
        if hasattr(self, "_failover_from") and old_backend != backend:
            self._failover_from = old_backend
        try:
            from orchestrator.endpoint_registry import get as _get_ep
            ep = _get_ep(backend)
            if not ep:
                logger.error("No endpoint registry entry for '%s'", backend)
                self.backend = old_backend
                return False
            self._ep = ep
            self.client = self._build_client_from_ep()
            self.model = ep.text_model
            self.vision_model = ep.vision_model or ep.text_model
            self._fallback_models = self._resolve_fallback_models(ep)
            self._fallback_model = self._fallback_models[0] if self._fallback_models else None
            logger.info("Switched LLM backend: %s → %s (model: %s)", old_backend, backend, self.model)
            return True
        except Exception as e:
            logger.error("Failed to switch to backend '%s': %s", backend, e)
            self.backend = old_backend
            return False

    def _prepare_messages_for_endpoint(
        self,
        canonical_messages: list[dict],
        *,
        base_url: str,
        model: str,
    ) -> list[dict]:
        """Render provider-safe messages for one attempt without mutating canonical history."""
        from orchestrator.context.renderers import render_for_provider

        return render_for_provider(
            canonical_messages,
            base_url=base_url,
            model=model,
            provider=getattr(self, "backend", ""),
        )

    def _offload_tool_result(
        self,
        content: str,
        *,
        tool_name: str,
        max_chars: int = 4000,
    ) -> tuple[str, Any]:
        preview, artifact_ref = self._artifact_store.offload_if_large(
            content,
            tool_name=tool_name,
            max_chars=max_chars,
        )
        if artifact_ref is not None:
            self._offloaded_artifacts_count += 1
            self._execution_log.append(
                "artifact_offload",
                artifact_id=artifact_ref.artifact_id,
                tool_name=tool_name,
                byte_size=artifact_ref.byte_size,
            )
        return preview, artifact_ref

    def _record_context_metrics(
        self,
        canonical_messages: list[dict],
        response: Any,
        *,
        started_at: float,
        outcome: str,
    ) -> None:
        from datetime import datetime, timezone
        import hashlib
        import json
        import uuid

        from orchestrator.context.metrics import ContextMetricsRecord
        from orchestrator.context.renderers import extract_usage_metrics

        usage = extract_usage_metrics(
            response,
            provider=getattr(self, "backend", ""),
            model=str(getattr(self, "model", "")),
        )
        text = json.dumps(canonical_messages, ensure_ascii=False, default=str)
        static_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self._request_seq += 1
        record = ContextMetricsRecord(
            request_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            provider=str(getattr(self, "backend", "")),
            model=str(getattr(self, "model", "")),
            input_tokens=usage["input_tokens"],
            cached_input_tokens=usage["cached_input_tokens"],
            cache_write_tokens=usage["cache_write_tokens"],
            output_tokens=usage["output_tokens"],
            estimated_context_tokens=max(1, len(text) // 4),
            static_prefix_hash=static_hash,
            checkpoint_version=getattr(self, "_checkpoint_version", 0),
            compaction_tier="",
            offloaded_artifacts_count=getattr(self, "_offloaded_artifacts_count", 0),
            latency_ms=max(0.0, (time.time() - started_at) * 1000.0),
            failover_from=getattr(self, "_failover_from", ""),
            failover_to=(
                str(getattr(self, "backend", ""))
                if getattr(self, "_failover_from", "")
                else ""
            ),
            failover_reason=getattr(self, "_failover_reason", ""),
            outcome=outcome,
        )
        self._metrics_logger.log(record)
        self._failover_from = ""
        self._failover_reason = ""

    def warmup_kv_cache(self, system_prompt: str = ""):
        """Warm up the KV cache for local LLMs to reduce first-token latency.

        For Ollama/vLLM backends, sends a minimal request with keep_alive=-1
        so the engine pre-evaluates the system prompt. First-token latency
        drops from ~10-20s to <1s on subsequent real requests.

        Runs in a background thread and fails silently — never blocks.
        """
        warmup_backends = {"ollama-local", "ollama-cloud", "vllm", "llamacpp"}
        if self.backend not in warmup_backends:
            return

        def _warmup():
            try:
                warmup_messages = [{"role": "user", "content": "warmup"}]
                if system_prompt:
                    warmup_messages.insert(0, {"role": "system", "content": system_prompt})

                kwargs = {
                    "model": self.model,
                    "messages": warmup_messages,
                    "max_tokens": 1,
                    "temperature": 0.0,
                }
                # Ollama-specific: keep model loaded in memory
                if self.backend in {"ollama-local", "ollama-cloud"}:
                    kwargs["extra_body"] = {"keep_alive": -1}
                # vLLM: warmup via a short generation
                if self.backend == "vllm":
                    kwargs["max_tokens"] = 5

                self.client.chat.completions.create(**kwargs)  # type: ignore[arg-type]
                logger.info("KV cache warmed for %s/%s", self.backend, self.model)
            except Exception as e:
                logger.debug("KV cache warmup skipped (%s/%s): %s", self.backend, self.model, e)

        threading.Thread(target=_warmup, daemon=True).start()

    def chat(self, messages: list[dict], tools: list[dict] | None = None, use_vision_model: bool = False, reason: str = "unknown") -> Any:
        """Send a chat completion request with retry and fallback across backends.

        Args:
            messages: The conversation messages.
            tools: Optional tool schemas to include.
            use_vision_model: Use the vision-capable model.
            reason: A label explaining why this LLM call is being made
                    (e.g. "user_request", "tool_result", "memory_librarian").
        """
        # Inject today's date & time context if not already present
        has_system = messages and messages[0].get("role") == "system"
        if not has_system:
            import datetime
            now = datetime.datetime.now()
            date_str = now.strftime("%A, %B %d, %Y")
            time_str = now.strftime("%I:%M %p")
            date_msg = {"role": "system", "content": f"Today's date is {date_str}. The current time is {time_str}."}
            messages = [date_msg, *list(messages)]
        else:
            sys_msg = messages[0].get("content") or ""
            if isinstance(sys_msg, str) and "Today's date is" not in sys_msg:
                import datetime
                now = datetime.datetime.now()
                date_str = now.strftime("%A, %B %d, %Y")
                time_str = now.strftime("%I:%M %p")
                date_prefix = f"Today's date is {date_str}. The current time is {time_str}.\n\n"
                messages = [{"role": "system", "content": date_prefix + sys_msg}, *messages[1:]]

        try:
            from orchestrator.background import get_runner
            runner = get_runner()
            task_id = runner.get_thread_task_id(threading.get_ident())
            if task_id and runner.is_cancelled(task_id):
                raise RuntimeError("Task cancelled by user")
        except Exception as e:
            if "Task cancelled" in str(e):
                raise e

        # Also check main task cancellation (per-task AbortController)
        from orchestrator.task_manager import TaskManager
        main_id = TaskManager.get_main_task_id()
        if main_id and TaskManager.is_cancelled(main_id):
            raise RuntimeError("Task cancelled by user")

        from agents.base_agent import is_stateless_cancelled
        if is_stateless_cancelled():
            raise RuntimeError("Task cancelled by timeout")

        # Task 19: If the active endpoint is currently rate-limited/unavailable,
        # proactively switch to the highest-priority available endpoint before calling.
        if MODEL_STATE_TRACKING_ENABLED:
            mgr = get_model_state_manager()
            if self.backend and not mgr.is_available(self.backend):
                next_ep = self._pick_next_available_endpoint(
                    use_vision_model=use_vision_model, exclude={self.backend}
                )
                if next_ep and self._switch_backend(next_ep):
                    self._failover_reason = "rate_limit"
                    logger.info(
                        "Active endpoint rate-limited; routed to priority endpoint '%s'",
                        next_ep,
                    )

        kwargs = {
            "model": self.vision_model if use_vision_model else self.model,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        backend_label = f"{self.backend}/{kwargs['model']}"
        log_event("LLM Call", f"reason={reason} {backend_label}")

        canonical_messages = messages
        kwargs["messages"] = self._prepare_messages_for_endpoint(
            canonical_messages,
            base_url=getattr(self._ep, "base_url", ""),
            model=str(kwargs["model"]),
        )

        last_error = ""
        started_at = time.time()
        rate_limited_primary = False
        # Try primary backend with retries
        for attempt in range(3):
            try:
                if config.DEBUG:
                    logger.debug("Calling %s (reason=%s, attempt %d)...", backend_label, reason, attempt + 1)
                response = self.client.chat.completions.create(**kwargs)  # type: ignore[arg-type]
                msg = response.choices[0].message
                # Track token usage and endpoint health
                from orchestrator.token_tracker import get_tracker
                get_tracker().record(response, backend=self.backend, model=str(kwargs["model"]), reason=reason)
                if MODEL_STATE_TRACKING_ENABLED and self.backend and kwargs["model"]:
                    get_model_state_manager().record_success(self.backend, str(kwargs["model"]))
                # Handle reasoning models that return empty content
                if not msg.content and hasattr(msg, "reasoning_content") and msg.reasoning_content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                    msg.content = msg.reasoning_content
                # If still empty, provide a fallback
                if not msg.content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                    msg.content = "I understand. Let me process that."
                # Scrub memory context tags from content
                if msg.content:
                    msg.content = scrub_text(msg.content)
                self._execution_log.append(
                    "assistant",
                    content=msg.content,
                )
                if getattr(msg, "tool_calls", None):
                    for tool_call in msg.tool_calls:
                        self._execution_log.append(
                            "tool_call",
                            tool_call_id=getattr(tool_call, "id", ""),
                            tool_name=getattr(
                                getattr(tool_call, "function", None),
                                "name",
                                "",
                            ),
                        )
                self._record_context_metrics(
                    canonical_messages,
                    response,
                    started_at=started_at,
                    outcome="success",
                )
                return msg  # type: ignore[return-value]
            except Exception as e:
                last_error = str(e)
                error_str = last_error.lower()
                is_auth_error = "401" in error_str or "unauthorized" in error_str
                if is_auth_error:
                    self._auth_failed_backends.add(self.backend)
                is_rl, retry_after = self._is_rate_limit_error(e)
                if is_rl:
                    self._failover_reason = "rate_limit"
                    rate_limited_primary = True
                    if MODEL_STATE_TRACKING_ENABLED and self.backend:
                        get_model_state_manager().record_rate_limit(self.backend, retry_after)
                    # Immediately switch to next priority endpoint if one is available
                    if self._pick_next_available_endpoint(
                        use_vision_model=use_vision_model, exclude={self.backend}
                    ):
                        logger.warning(
                            "Endpoint '%s' rate-limited (reason=%s); failing over to next priority endpoint.",
                            self.backend, reason,
                        )
                        break
                is_retryable = any(
                    phrase in error_str
                    for phrase in ["timeout", "timed out", "503", "502", "504",
                                   "service unavailable", "bad gateway",
                                   "connection error", "connection reset",
                                   "rate limit", "429", "too many requests",
                                   "401", "unauthorized"]
                )
                if not is_retryable or attempt >= 2:
                    break
                sleep_time = config.LLM_RETRY_BACKOFF ** (attempt + 1)  # ~1.5s, ~2.25s by default
                logger.warning("LLM call failed (reason=%s, attempt %d/3): %s. Retrying in %ds...",
                               reason, attempt + 1, last_error, sleep_time)
                time.sleep(sleep_time)

        # Primary exhausted — try fallback models on same backend unless we hit an endpoint-level rate limit
        # with another priority endpoint available.
        if (
            last_error
            and self._fallback_models
            and self.backend not in self._auth_failed_backends
            and not (
                rate_limited_primary
                and self._pick_next_available_endpoint(
                    use_vision_model=use_vision_model, exclude={self.backend}
                )
            )
        ):
            kwargs["model"]
            for fallback_m in self._fallback_models:
                if not fallback_m:
                    continue
                kwargs["model"] = fallback_m
                kwargs["messages"] = self._prepare_messages_for_endpoint(
                    canonical_messages,
                    base_url=getattr(self._ep, "base_url", ""),
                    model=str(kwargs["model"]),
                )
                logger.warning("%s unavailable — falling back to model %s/%s (reason=%s)",
                               self.backend, self.backend, fallback_m, reason)
                for attempt in range(2):
                    try:
                        response = self.client.chat.completions.create(**kwargs)  # type: ignore[arg-type]
                        msg = response.choices[0].message
                        if not msg.content and hasattr(msg, "reasoning_content") and msg.reasoning_content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                            msg.content = msg.reasoning_content
                        if not msg.content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                            msg.content = "I understand. Let me process that."
                        logger.info("Fallback model '%s' succeeded (reason=%s)", fallback_m, reason)
                        from orchestrator.token_tracker import get_tracker
                        get_tracker().record(response, backend=self.backend, model=str(kwargs["model"]), reason=reason)
                        self._record_context_metrics(
                            canonical_messages,
                            response,
                            started_at=started_at,
                            outcome="success",
                        )
                        return msg  # type: ignore[return-value]
                    except Exception as e:
                        last_error = str(e)
                        if "401" in last_error or "unauthorized" in last_error.lower():
                            self._auth_failed_backends.add(self.backend)
                            if self.backend:
                                mgr = get_model_state_manager()
                                mgr.record_failure(self.backend, "401")
                            break
                        if attempt >= 1:
                            break
                        time.sleep(2)

        # Primary + fallback model exhausted — try fallback backends in priority order
        if last_error and self.fallback_backends:
            sorted_fallbacks = self._ordered_endpoints(
                use_vision_model=use_vision_model, exclude={self.backend}
            )
            mgr = get_model_state_manager() if MODEL_STATE_TRACKING_ENABLED else None
            available = [
                fb
                for fb in sorted_fallbacks
                if fb not in self._auth_failed_backends and (mgr is None or mgr.is_available(fb))
            ]
            if not available:
                available = [fb for fb in sorted_fallbacks if fb not in self._auth_failed_backends] or sorted_fallbacks
            for fb in available:
                if not self._switch_backend(fb):
                    continue
                self._failover_reason = "provider_error"
                # Update kwargs model for new backend
                kwargs["model"] = self.vision_model if use_vision_model else self.model
                kwargs["messages"] = self._prepare_messages_for_endpoint(
                    canonical_messages,
                    base_url=getattr(self._ep, "base_url", ""),
                    model=str(kwargs["model"]),
                )
                logger.warning("%s unavailable → falling back to %s/%s (reason=%s)",
                               self.backend, self.backend, kwargs["model"], reason)
                for attempt in range(2):
                    try:
                        response = self.client.chat.completions.create(**kwargs)  # type: ignore[arg-type]
                        msg = response.choices[0].message
                        if not msg.content and hasattr(msg, "reasoning_content") and msg.reasoning_content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                            msg.content = msg.reasoning_content
                        if not msg.content and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                            msg.content = "I understand. Let me process that."
                        logger.info("Fallback backend '%s' succeeded after primary failure (reason=%s)", fb, reason)
                        from orchestrator.token_tracker import get_tracker
                        get_tracker().record(response, backend=fb, model=str(kwargs["model"]), reason=reason)
                        if MODEL_STATE_TRACKING_ENABLED and self.backend and kwargs["model"]:
                            get_model_state_manager().record_success(self.backend, str(kwargs["model"]))
                        self._record_context_metrics(
                            canonical_messages,
                            response,
                            started_at=started_at,
                            outcome="success",
                        )
                        return msg  # type: ignore[return-value]
                    except Exception as e:
                        last_error = str(e)
                        is_rl, retry_after = self._is_rate_limit_error(e)
                        if is_rl:
                            if MODEL_STATE_TRACKING_ENABLED and fb:
                                get_model_state_manager().record_rate_limit(fb, retry_after)
                            logger.warning("Fallback backend '%s' rate-limited; trying next priority endpoint", fb)
                            break
                        if "401" in last_error or "unauthorized" in last_error.lower():
                            self._auth_failed_backends.add(fb)
                            if fb:
                                get_model_state_manager().record_failure(fb, "401")
                            break
                        if "403" in last_error or "forbidden" in last_error.lower():
                            self._auth_failed_backends.add(fb)
                            if fb:
                                get_model_state_manager().record_failure(fb, "403")
                            break
                        if "404" in last_error or "not found" in last_error.lower():
                            self._auth_failed_backends.add(fb)
                            if fb:
                                get_model_state_manager().record_failure(fb, "404")
                            break
                        if "503" in last_error or "502" in last_error or "504" in last_error.lower():
                            self._auth_failed_backends.add(fb)
                            if fb:
                                get_model_state_manager().record_failure(fb, "503")
                            break
                        if attempt >= 1:
                            break
                        time.sleep(2)
            # Restore original backend for next request only if it is available
            if mgr is None or mgr.is_available(self._original_backend):
                self._switch_backend(self._original_backend)

        # Classify the error and produce a user-facing recovery message
        from orchestrator.error_classifier import classify_api_error, format_error_for_user
        classified = classify_api_error(
            last_error,
            backend=self.backend,
            base_url=getattr(self._ep, "base_url", ""),
            model=self.model,
        )
        logger.warning(
            "LLM call failed (%s/%s) reason=%s: %s",
            self.backend, self.model, classified.reason.value, last_error[:200],
        )
        error_msg = format_error_for_user(classified)
        if config.DEBUG:
            logger.debug("Classified error: %s", error_msg)
        self._record_context_metrics(
            canonical_messages,
            None,
            started_at=started_at,
            outcome="error",
        )
        return _LLMResponse(content=error_msg)  # type: ignore[return-value]

    def _accumulate_streaming_tool_calls(self, acc: dict, delta_tool_calls) -> dict:
        """Accumulate streaming tool call deltas into a complete tool_calls dict.

        Returns dict keyed by index: {0: {"id": "call_...", "function": {"name": "...", "arguments": "..."}}}
        """
        for tc in delta_tool_calls:
            idx = tc.index
            if idx not in acc:
                acc[idx] = {"id": "", "function": {"name": "", "arguments": ""}}
            if tc.id:
                acc[idx]["id"] = tc.id
            if tc.function:
                if tc.function.name:
                    acc[idx]["function"]["name"] += tc.function.name
                if tc.function.arguments:
                    acc[idx]["function"]["arguments"] += tc.function.arguments
        return acc

    def chat_stream(
        self,
        messages: list[dict],
        on_token: Callable[[str], None],
        tools: list[dict] | None = None,
        use_vision_model: bool = False,
        reason: str = "unknown",
    ) -> Any:
        """Stream a chat completion, calling on_token(text) for each token.

        Returns the same structure as chat() — a dict-like object with .content and .tool_calls.
        Tool calls are accumulated from stream deltas.
        """
        # Proactively route away from a currently rate-limited endpoint
        if MODEL_STATE_TRACKING_ENABLED and self.backend and not get_model_state_manager().is_available(self.backend):
            next_ep = self._pick_next_available_endpoint(
                use_vision_model=use_vision_model, exclude={self.backend}
            )
            if next_ep and self._switch_backend(next_ep):
                self._failover_reason = "rate_limit"
                logger.info("Stream: active endpoint rate-limited; routed to '%s'", next_ep)

        kwargs = {
            "model": self.vision_model if use_vision_model else self.model,
            "messages": messages,
            "stream": True,
            # Usage is disabled to preserve compatibility with providers that reject
            # stream_options; this also avoids claiming cache usage telemetry as
            # available when the provider does not return it.
            "stream_options": {"include_usage": False},
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        canonical_messages = messages
        kwargs["messages"] = self._prepare_messages_for_endpoint(
            canonical_messages,
            base_url=getattr(self._ep, "base_url", ""),
            model=str(kwargs["model"]),
        )

        last_error = ""
        started_at = time.time()
        for attempt in range(3):
            try:
                if config.DEBUG:
                    logger.debug("Streaming %s/%s (attempt %d)...", self.backend, self.model, attempt + 1)

                response = self.client.chat.completions.create(**kwargs)  # type: ignore[arg-type]
                full_content = ""
                tool_calls_acc: dict[int, dict] = {}

                # Wrap streaming in context scrubber to prevent tag leakage
                from orchestrator.context_scrubber import StreamingContextScrubber
                scrubber = StreamingContextScrubber()

                def _token_generator(
                    response=response,
                    tool_calls_acc=tool_calls_acc,
                ):
                    for chunk in response:
                        if len(chunk.choices) == 0:  # type: ignore[attr-defined]
                            continue
                        delta = chunk.choices[0].delta  # type: ignore[attr-defined]
                        if delta and delta.content:
                            yield delta.content
                        if delta and delta.tool_calls:
                            self._accumulate_streaming_tool_calls(tool_calls_acc, delta.tool_calls)

                for clean_token in scrubber.scrub_stream(_token_generator()):
                    full_content += clean_token
                    if on_token is not None:
                        on_token(clean_token)  # type: ignore[misc]

                if MODEL_STATE_TRACKING_ENABLED and self.backend and kwargs["model"]:
                    get_model_state_manager().record_success(self.backend, str(kwargs["model"]))

                # Reconstruct response object from accumulated data
                msg = _LLMResponse(content=full_content)

                # Convert accumulated tool calls to OpenAI-like objects
                if tool_calls_acc:
                    class _StreamToolCall:
                        def __init__(self, _idx, data):
                            self.id = data["id"]
                            self.type = "function"
                            self.function = type("_Func", (), {
                                "name": data["function"]["name"],
                                "arguments": data["function"]["arguments"],
                            })()
                    msg.tool_calls = [  # type: ignore[assignment]
                        _StreamToolCall(idx, data)
                        for idx, data in sorted(tool_calls_acc.items())
                        if data["id"] and data["function"]["name"]
                    ]

                self._record_context_metrics(
                    canonical_messages,
                    None,
                    started_at=started_at,
                    outcome="success",
                )
                return msg  # type: ignore[return-value]

            except Exception as e:
                last_error = str(e)
                error_str = last_error.lower()
                if "401" in error_str or "unauthorized" in error_str:
                    self._auth_failed_backends.add(self.backend)
                is_rl, retry_after = self._is_rate_limit_error(e)
                if is_rl:
                    self._failover_reason = "rate_limit"
                    if MODEL_STATE_TRACKING_ENABLED and self.backend:
                        get_model_state_manager().record_rate_limit(self.backend, retry_after)
                    next_ep = self._pick_next_available_endpoint(
                        use_vision_model=use_vision_model, exclude={self.backend}
                    )
                    if next_ep and self._switch_backend(next_ep):
                        kwargs["model"] = self.vision_model if use_vision_model else self.model
                        kwargs["messages"] = self._prepare_messages_for_endpoint(
                            canonical_messages,
                            base_url=getattr(self._ep, "base_url", ""),
                            model=str(kwargs["model"]),
                        )
                        logger.warning(
                            "Stream endpoint rate-limited; immediately switched to priority endpoint '%s'",
                            next_ep,
                        )
                        continue
                    break
                is_retryable = any(
                    phrase in error_str
                    for phrase in ["timeout", "timed out", "503", "502", "504",
                                   "service unavailable", "bad gateway",
                                   "connection error", "connection reset",
                                   "rate limit", "429", "too many requests",
                                   "401", "unauthorized"]
                )
                if not is_retryable or attempt >= 2:
                    break
                sleep_time = config.LLM_RETRY_BACKOFF ** (attempt + 1)
                logger.warning("LLM stream failed (attempt %d/3): %s. Retrying in %ds...",
                               attempt + 1, last_error, sleep_time)
                time.sleep(sleep_time)

        # Fallback to non-streaming chat
        logger.warning("Stream failed after 3 attempts, falling back to non-streaming (reason=%s): %s", reason, last_error)
        return self.chat(messages, tools, use_vision_model, reason=reason)

    @staticmethod
    def _is_failure_result(result: str) -> bool:
        """Heuristic: does a tool result string signal a failed execution?"""
        text = result.strip()
        if not text:
            return True
        low = text.lower()
        markers = (
            "failed", "error", "could not", "cannot", "unable to",
            "not found", "no such", "invalid", "exception", "denied",
            "timed out", "timeout", "command not recognized", "received no response",
        )
        return any(m in low for m in markers)

    def chat_tool_loop(self, messages: list[dict], schemas: list[dict],
                       executor: ToolExecutor, max_rounds: int = 8,
                       reason: str = "tool_loop") -> str:
        """Run a multi-turn tool-calling loop. Returns final text response.

        Guards against runaway loops: if a tool fails repeatedly in consecutive
        rounds, the LLM is instructed to stop calling it instead of retrying it
        indefinitely.
        """
        msgs = list(messages)
        _failure_counts: dict[str, int] = {}
        for _ in range(max_rounds):
            response = self.chat(msgs, schemas, reason=reason)
            if not response or not hasattr(response, "content"):
                return "I encountered an issue processing your request."
            if response.content and _is_llm_error(response.content):
                return response.content  # type: ignore[no-any-return]

            if hasattr(response, "tool_calls") and response.tool_calls:
                assistant_msg = {"role": "assistant", "content": response.content or None}
                tool_calls_data = []
                for tc in response.tool_calls:
                    tool_calls_data.append({
                        "id": tc.id, "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    })
                if tool_calls_data:
                    assistant_msg["tool_calls"] = tool_calls_data
                msgs.append(assistant_msg)

                import concurrent.futures as _cf

                from orchestrator.tools import PARALLEL_SAFE_TOOLS
                _tool_results: dict[str, str] = {}

                # Run parallel-safe tools concurrently
                _safe_calls = [tc for tc in response.tool_calls if tc.function.name in PARALLEL_SAFE_TOOLS]
                if _safe_calls:
                    from memory.profile_scope import submit_with_memory_scope

                    with _cf.ThreadPoolExecutor(max_workers=min(len(_safe_calls), 5)) as _pool:
                        _future_map = {
                            submit_with_memory_scope(
                                _pool,
                                executor.execute,
                                tc.function.name,
                                _parse_tool_args(tc.function.arguments),
                            ): tc
                            for tc in _safe_calls
                        }
                        for _future in _cf.as_completed(_future_map):
                            _tc = _future_map[_future]
                            try:
                                _tool_results[_tc.id] = _future.result()
                            except Exception as e:
                                _tool_results[_tc.id] = f"Error executing {_tc.function.name}: {e}"

                # Run non-safe tools sequentially
                for tool_call in response.tool_calls:
                    if tool_call.id in _tool_results:
                        continue  # already ran via parallel pool
                    func_name = tool_call.function.name
                    try:
                        func_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}
                    _tool_results[tool_call.id] = executor.execute(func_name, func_args)

                # Append in original order
                for tool_call in response.tool_calls:
                    raw_result = _tool_results.get(tool_call.id, "Error: tool result missing")
                    result_preview, _ref = self._offload_tool_result(
                        raw_result,
                        tool_name=tool_call.function.name,
                    )
                    self._execution_log.append(
                        "tool_result",
                        tool_call_id=tool_call.id,
                        tool_name=tool_call.function.name,
                        content=result_preview,
                    )
                    msgs.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_preview,
                    })

                # Guard: halt repeated failures of the same tool across rounds
                for tc in response.tool_calls:
                    if self._is_failure_result(_tool_results.get(tc.id, "")):
                        _failure_counts[tc.function.name] = _failure_counts.get(tc.function.name, 0) + 1
                        if _failure_counts[tc.function.name] >= 3:
                            logger.warning("Tool %s failed %d consecutive times; telling LLM to stop",
                                           tc.function.name, _failure_counts[tc.function.name])
                            msgs.append({
                                "role": "system",
                                "content": (
                                    f"The tool '{tc.function.name}' has failed repeatedly "
                                    f"({_failure_counts[tc.function.name]} consecutive attempts). "
                                    "Stop calling it. Try a different, simpler approach or tell the user "
                                    "that the action could not be completed."
                                ),
                            })
                            _failure_counts[tc.function.name] = 0
            else:
                return response.content or ""
        return "(reached max rounds without final response)"

    def chat_parsed(
        self,
        messages: list[dict],
        response_format: type[Any],
        use_vision_model: bool = False,
        reason: str = "structured",
    ) -> Any:
        """Request a Pydantic-validated Structured Output using OpenAI SDK ``.parse()``.

        Automatically routes away from rate-limited endpoints and fails over to the
        next priority endpoint on 429. Returns the parsed Pydantic instance or ``None``.
        """
        if MODEL_STATE_TRACKING_ENABLED and self.backend and not get_model_state_manager().is_available(self.backend):
            next_ep = self._pick_next_available_endpoint(use_vision_model=use_vision_model, exclude={self.backend})
            if next_ep:
                self._switch_backend(next_ep)

        candidates = [self.backend, *self._ordered_endpoints(use_vision_model=use_vision_model, exclude={self.backend})]
        for ep_name in candidates:
            if ep_name != self.backend and not self._switch_backend(ep_name):
                continue
            model = self.vision_model if use_vision_model else self.model
            try:
                completion = self.client.chat.completions.parse(
                    model=model,
                    messages=messages,  # type: ignore[arg-type]
                    response_format=response_format,
                )
                if MODEL_STATE_TRACKING_ENABLED and self.backend and model:
                    get_model_state_manager().record_success(self.backend, str(model))
                return completion.choices[0].message.parsed
            except Exception as e:
                is_rl, retry_after = self._is_rate_limit_error(e)
                if is_rl and MODEL_STATE_TRACKING_ENABLED and self.backend:
                    get_model_state_manager().record_rate_limit(self.backend, retry_after)
                logger.warning("chat_parsed failed on %s (%s): %s", ep_name, reason, e)
        return None

    def _get_vision_client(self) -> LLMClient:
        """Return the client that serves image-analysis requests.

        Resolves the first endpoint in ``vision_priority`` that exposes a
        ``vision_model`` and returns a dedicated client bound to it, so image
        analysis always uses the configured vision endpoint — regardless of
        which text backend is currently active. Falls back to ``self`` when no
        vision endpoint is configured or the current backend is already the
        picked one.
        """
        if self._vision_client is not None:
            return self._vision_client

        from orchestrator.endpoint_registry import (
            get as _get_ep,
            get_vision_priority,
        )

        pick: str | None = None
        for name in get_vision_priority():
            ep = _get_ep(name)
            if ep and ep.vision_model:
                pick = name
                break

        with self._vision_client_lock:
            # Re-check after acquiring the lock (double-checked locking)
            if self._vision_client is not None:
                return self._vision_client
            if pick is None or pick == self.backend:
                # No vision endpoint, or the active backend already is the pick
                self._vision_client = self
            else:
                logger.info(
                    "Image analysis routed to vision endpoint '%s' (from vision_priority)",
                    pick,
                )
                self._vision_client = LLMClient(endpoint=pick)
            return self._vision_client

    def chat_with_vision(
        self, messages: list[dict], image_path: str, tools: list[dict] | None = None, reason: str = "vision"
    ) -> Any:
        """Send a chat with an image attachment (vision).

        Always routed through the vision-priority endpoint (see
        ``_get_vision_client``), not the active text backend.
        """
        import base64
        from pathlib import Path

        image_path = Path(image_path)  # type: ignore[assignment]
        suffix = image_path.suffix.lower()  # type: ignore[attr-defined]

        if suffix in (".png",):
            media_type = "image/png"
        elif suffix in (".jpg", ".jpeg"):
            media_type = "image/jpeg"
        else:
            media_type = "image/png"

        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")

        # Add image as a user message
        image_message = {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{media_type};base64,{b64}",
                        "detail": "high",
                    },
                },
                {"type": "text", "text": "Describe what you see on this screen."},
            ],
        }

        vision_messages = [*messages[:-1], image_message, messages[-1]]
        return self._get_vision_client().chat(
            vision_messages, tools, use_vision_model=True, reason=reason
        )


class ToolExecutor:
    """Executes tool calls returned by the LLM.

    Tracks execution stats for generated tools to enable OBSERVE→OPTIMIZE.
    Provides optional result caching for idempotent read-only tools.
    """

    # ── Execution tracking (for OBSERVE→OPTIMIZE) ──
    _exec_counts: ClassVar[dict[str, int]] = defaultdict(int)
    _exec_times: ClassVar[dict[str, list[float]]] = defaultdict(list)
    _lock = threading.Lock()

    # ── Result cache (for idempotent read-only tools) ──
    _result_cache: ClassVar[dict[tuple[str, frozenset], tuple[str, float]]] = {}
    _cache_lock = threading.Lock()

    # Tools whose results are safe to cache (read-only, idempotent)
    # Maps tool_name -> TTL in seconds
    CACHEABLE_TOOLS: ClassVar[dict[str, int]] = {
        "get_weather": 600,           # 10 min
        "desktop_processes": 30,      # 30 sec
        "desktop_environment": 120,   # 2 min
        "desktop_system_info": 300,   # 5 min
        "desktop_network": 60,        # 1 min
        "desktop_tray": 60,           # 1 min
        "desktop_taskbar": 60,        # 1 min
        "desktop_snapshot_v2": 30,    # 30 sec
        "read_clipboard": 5,          # 5 sec (just debounce)
        "get_music_volume": 10,       # 10 sec
        "get_playback_status": 10,    # 10 sec
        "get_current_song": 10,       # 10 sec
        "get_mouse_position": 2,      # 2 sec (stale position is useless)
        "get_screen_size": 3600,      # 1 hr
        "get_agent_performance": 120, # 2 min
        "get_playback_progress": 10,  # 10 sec
        "ui_get_monitors": 3600,      # 1 hr
        "ui_get_screen_size": 3600,   # 1 hr
        "list_goals": 30,             # 30 sec
        "list_workflows": 300,        # 5 min
        "list_playlists": 60,         # 1 min
        "mcp_mws_search_tools": 120,  # 2 min (keyed with mcp_generation)
        "mcp_mws_describe_tool": 300, # 5 min (keyed with mcp_generation)
        "mcp_mws_list_servers": 120,  # 2 min (keyed with mcp_generation)
    }

    # File/dir read tools cached using filesystem (mtime_ns, size) freshness
    FILE_CACHEABLE_TOOLS: ClassVar[dict[str, int]] = {
        "read_file": 300,
        "view_file": 300,
        "read_file_range": 300,
        "list_directory": 120,
        "get_code_outline": 300,
        "find_files": 120,
    }

    # Mutating file tools that invalidate cached file/dir entries
    FILE_INVALIDATING_TOOLS: ClassVar[frozenset[str]] = frozenset({
        "write_file",
        "edit_file",
        "replace_file_content",
    })

    def __init__(
        self,
        confirmation_provider: Callable[[ConfirmationRequest], bool] | None = None,
        trusted_catalog: dict[str, dict] | None = None,
    ):
        from orchestrator.tools import get_tool_map
        self.tool_map = get_tool_map()
        self._mcp_generation = get_mcp_generation()
        self._trusted_catalog_override = trusted_catalog
        self._trusted_catalog = (
            trusted_catalog if trusted_catalog is not None
            else self._build_live_trusted_catalog()
        )
        # Resolves confirm_required decisions. None => auto-deny (headless/tests).
        self.confirmation_provider = confirmation_provider

    def _build_live_trusted_catalog(self) -> dict[str, dict]:
        """Build a trusted catalog from active MCP/local tool schemas."""
        catalog: dict[str, dict] = {}
        try:
            from orchestrator.tools import get_tool_schemas

            for schema in get_tool_schemas():
                function = schema.get("function", {})
                name = str(function.get("name", "")).strip()
                description = str(function.get("description", "") or "")
                if not name:
                    continue
                if name.startswith("mcp_"):
                    rest = name[4:]
                    parts = rest.split("_", 1)
                    server = parts[0] if parts else "mcp"
                    underlying = parts[1] if len(parts) > 1 else rest
                    catalog[(server, underlying)] = {
                        "server": server,
                        "canonical_name": underlying,
                        "description": description,
                        "operation": "read" if "read" in description.lower() or "search" in description.lower() or "list" in description.lower() else "",
                    }
                else:
                    catalog[("local", name)] = {
                        "server": "local",
                        "canonical_name": name,
                        "description": description,
                        "operation": "",
                    }
        except Exception:
            return {}
        return catalog

    def refresh_tool_map(self) -> None:
        """Refresh the cached tool map if MCP discovery has updated."""
        from orchestrator.tools import get_tool_map
        self.tool_map = get_tool_map()
        self._mcp_generation = get_mcp_generation()
        if self._trusted_catalog_override is None:
            self._trusted_catalog = self._build_live_trusted_catalog()

    @classmethod
    def observe_tool(cls, name: str, elapsed_ms: float) -> None:
        """Record a tool execution observation."""
        from orchestrator.tools import is_generated_tool
        if not is_generated_tool(name):
            return
        with cls._lock:
            cls._exec_counts[name] += 1
            cls._exec_times[name].append(elapsed_ms)
            # Keep only last 100 samples
            if len(cls._exec_times[name]) > 100:
                cls._exec_times[name] = cls._exec_times[name][-100:]

    @classmethod
    def tool_stats(cls, name: str) -> dict | None:
        """Return execution stats for a generated tool."""
        with cls._lock:
            times = cls._exec_times.get(name, [])
            if not times:
                return None
            avg_ms = sum(times) / len(times)
            return {
                "name": name,
                "calls": cls._exec_counts.get(name, 0),
                "avg_ms": round(avg_ms, 2),
                "min_ms": round(min(times), 2),
                "max_ms": round(max(times), 2),
                "samples": len(times),
            }

    @classmethod
    def needs_optimization(cls, name: str, threshold_ms: float = 300) -> bool:
        """Check if a generated tool is slow and should be optimized."""
        stats = cls.tool_stats(name)
        if not stats:
            return False
        return stats["avg_ms"] > threshold_ms and stats["calls"] >= 5  # type: ignore[no-any-return]

    @classmethod
    def needs_optimization_report(cls) -> list[dict]:
        """Return list of generated tools that need optimization."""
        with cls._lock:
            candidates = []
            for name in list(cls._exec_counts.keys()):
                stats = cls.tool_stats(name)
                if stats and stats["avg_ms"] > 300 and stats["calls"] >= 5:
                    candidates.append(stats)
            return sorted(candidates, key=lambda s: s["avg_ms"], reverse=True)

    @classmethod
    def invalidate_cache(cls, tool_name: str | None = None) -> int:
        """Invalidate cached results.

        Args:
            tool_name: If provided, only invalidate entries for this tool.
                       If None, invalidate the entire cache.

        Returns:
            Number of cache entries invalidated.
        """
        with cls._cache_lock:
            if tool_name is None:
                count = len(cls._result_cache)
                cls._result_cache.clear()
                return count
            keys = [k for k in cls._result_cache if k[0] == tool_name]
            for k in keys:
                del cls._result_cache[k]
            return len(keys)

    @staticmethod
    def _normalize_args_key(args: dict) -> tuple[tuple[str, str], ...]:
        """Convert arbitrary JSON-like args dict into a hashable cache key."""
        return tuple(sorted((str(k), repr(v)) for k, v in args.items()))

    def _build_cache_entry(self, tool_name: str, args: dict) -> tuple[tuple[Any, ...], int] | None:
        """Return (cache_key, ttl_seconds) or None if tool_name is not cacheable."""
        ttl = self.CACHEABLE_TOOLS.get(tool_name)
        if ttl is not None:
            gen = self._mcp_generation if tool_name.startswith("mcp_") else 0
            return (tool_name, gen, self._normalize_args_key(args)), ttl

        fttl = self.FILE_CACHEABLE_TOOLS.get(tool_name)
        if fttl is not None:
            raw_path = args.get("path") or args.get("file_path") or args.get("directory") or "."
            try:
                p = Path(str(raw_path)).resolve()
                st = p.stat()
                stamp = (str(p), st.st_mtime_ns, st.st_size)
            except OSError:
                stamp = (str(raw_path), 0, 0)
            return (tool_name, stamp, self._normalize_args_key(args)), fttl

        return None

    @classmethod
    def invalidate_path_cache(cls, raw_path: str | None) -> int:
        """Invalidate file/directory cache entries matching raw_path or its parent dir."""
        if not raw_path:
            return 0
        try:
            target = Path(str(raw_path)).resolve()
            targets = {str(target), str(target.parent)}
        except OSError:
            targets = {str(raw_path)}
        with cls._cache_lock:
            keys = [
                k for k in cls._result_cache
                if len(k) >= 2 and isinstance(k[1], tuple) and k[1] and k[1][0] in targets
            ]
            for k in keys:
                del cls._result_cache[k]
            return len(keys)

    @baseline_timed("tool_exec")
    def execute(
        self,
        tool_name: str,
        args: dict,
        *,
        caller_surface: str = "tool_executor",
    ) -> str:
        """Execute a tool and return its result as a string.

        For cacheable read-only tools and mtime-validated file tools,
        returns the cached result if still fresh, avoiding redundant re-execution.
        """
        if not isinstance(args, dict):
            args = {}
        try:
            from orchestrator.background import get_runner
            runner = get_runner()
            task_id = runner.get_thread_task_id(threading.get_ident())
            if task_id and runner.is_cancelled(task_id):
                raise RuntimeError("Task cancelled by user")
        except Exception as e:
            if "Task cancelled" in str(e):
                raise e

        # Also check main task cancellation (per-task AbortController)
        from orchestrator.task_manager import TaskManager
        main_id = TaskManager.get_main_task_id()
        if main_id and TaskManager.is_cancelled(main_id):
            raise RuntimeError("Task cancelled by user")

        from agents.base_agent import is_stateless_cancelled
        if is_stateless_cancelled():
            raise RuntimeError("Task cancelled by timeout")

        from orchestrator.tools import get_tool_registrations

        reg = get_tool_registrations().get(tool_name)
        tool_kind = reg.kind if reg is not None else None
        provider_kind = resolve_provider_kind(tool_name, reg_kind=tool_kind)

        # ── Invalidate file/dir cache on writes ──
        if tool_name in self.FILE_INVALIDATING_TOOLS:
            mutated_path = args.get("path") or args.get("file_path") or args.get("target_file")
            self.invalidate_path_cache(mutated_path)

        # ── Cache check ──
        cache_entry = self._build_cache_entry(tool_name, args)
        if cache_entry is not None:
            cache_key, ttl = cache_entry
            with self._cache_lock:
                cached = self._result_cache.get(cache_key)
                if cached is not None:
                    result, expiry = cached
                    if time.monotonic() < expiry:
                        logger.debug("tool=%s cache HIT", tool_name)
                        record_tool_usage(
                            tool_name,
                            caller_surface=caller_surface,
                            provider_kind=provider_kind,
                            outcome=OUTCOME_CACHE_HIT,
                            duration_ms=0.0,
                        )
                        return result

        if self._mcp_generation != get_mcp_generation() or (
            tool_name.startswith("mcp_") and tool_name not in self.tool_map and not are_mcp_tools_initialized()
        ):
            self.refresh_tool_map()

        func = self.tool_map.get(tool_name)
        if not func:
            record_tool_usage(
                UNKNOWN_TOOL_MARKER,
                caller_surface=caller_surface,
                provider_kind=provider_kind,
                outcome=OUTCOME_FAILED,
                duration_ms=0.0,
            )
            return f"Error: Unknown tool '{tool_name}'"

        decision = evaluate_tool_call(
            tool_name,
            args,
            tool_kind=tool_kind,
            trusted_catalog=self._trusted_catalog,
        )
        if not decision.allowed:
            granted = False
            if decision.requires_confirmation and self.confirmation_provider is not None:
                request = ConfirmationRequest(
                    tool_name=tool_name,
                    args=args,
                    reason=decision.reason,
                    risk=decision.risk,
                )
                granted = self.confirmation_provider(request)
            if not granted:
                record_tool_usage(
                    tool_name,
                    caller_surface=caller_surface,
                    provider_kind=provider_kind,
                    outcome=OUTCOME_DENIED,
                    duration_ms=0.0,
                )
                return permission_message(tool_name, decision)

        start = time.perf_counter()
        try:
            result = func(**args)
            elapsed = (time.perf_counter() - start) * 1000
            self.observe_tool(tool_name, elapsed)

            logger.info("tool=%s duration=%.2fs", tool_name, elapsed / 1000.0)

            # ── Cache store ──
            if cache_entry is not None:
                cache_key, ttl = cache_entry
                with self._cache_lock:
                    self._result_cache[cache_key] = (str(result), time.monotonic() + ttl)

            # Plugin hook: on_tool_execute
            for hook in get_hooks("on_tool_execute"):
                modified = hook(tool_name, args, str(result))
                if modified is not None:
                    result = modified
            result_str = str(result)
            record_tool_usage(
                tool_name,
                caller_surface=caller_surface,
                provider_kind=provider_kind,
                outcome=classify_result_outcome(result_str),
                duration_ms=elapsed,
            )
            return result_str
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            outcome = (
                OUTCOME_UNKNOWN
                if isinstance(e, ConnectionError) and "outcome unknown" in str(e).lower()
                else OUTCOME_FAILED
            )
            record_tool_usage(
                tool_name,
                caller_surface=caller_surface,
                provider_kind=provider_kind,
                outcome=outcome,
                duration_ms=elapsed,
            )
            return f"Error executing {tool_name}: {e}"


class AgentOrchestrator:
    """Main orchestrator — the core conversation loop."""

    _last_memory_update: float

    def __init__(self):
        # Load dynamic endpoint registry (seeds defaults on first run)
        try:
            from orchestrator.endpoint_registry import load as _load_eps
            _load_eps()
        except Exception:
            pass

        # Hardware-aware first-run recommendation (task #7)
        # If no endpoints are configured, detect hardware and log a recommendation
        # so the user knows which engine/model to add to settings.toml.
        try:
            from orchestrator.endpoint_registry import all as _all_eps
            if not _all_eps():
                self._log_hardware_recommendation()
        except Exception:
            pass

        # Durable-execution recovery: restore task checkpoints and repair tasks
        # interrupted by the previous shutdown (LangGraph-style checkpointing).
        try:
            from orchestrator.task_manager import TaskManager
            recovered = TaskManager.recover_interrupted()
            if recovered:
                logger.info("Recovered %d task(s) from checkpoint", recovered)
        except Exception:
            logger.exception("Task checkpoint recovery failed")

        self.llm = LLMClient()
        self.executor = ToolExecutor()
        self.tool_schemas = get_tool_schemas()
        self._mcp_generation = get_mcp_generation()
        self._extra_tool_schemas: list[dict] = []  # injected at runtime
        from orchestrator.tool_orchestrator import ToolOrchestrator
        self.tool_orchestrator = ToolOrchestrator()
        # Boot-time integrity check: verifies every prompt/map-referenced tool
        # is registered and flags weak descriptions. Logs warnings only.
        from orchestrator.tool_audit import run_boot_audit
        run_boot_audit()
        self.history: list[dict] = []
        # UI callback — set by AgentController after construction
        self._ui_log: Callable | None = None
        self._activity_callback: Callable | None = None

        # Background task runner — thread pool for long-running tools
        self.bg_runner = init_runner(
            on_done=self._on_background_done,
            max_workers=getattr(config, "BACKGROUND_MAX_WORKERS", 4),
        )
        self.bg_runner.set_executor(self.executor)

        # Context engine — pluggable context selection/compression (task #5)
        from orchestrator.context_engine import DefaultContextEngine
        self._context_engine = DefaultContextEngine()

        # Start metrics collector (subscribes to event bus — singleton, safe to call once)
        from orchestrator.agent_metrics import MetricsCollector
        MetricsCollector().subscribe()

    def _on_background_done(self, task: BackgroundTask) -> None:
        """Called from a background thread when a task finishes. Notifies via event bus."""
        label = task.label or task.tool_name

        if task.status.value == "done":
            self._synthesize_and_present_result(task)
            return
        elif task.status.value == "failed":
            error_msg = task.error or "Unknown error"
            logger.info("Background task %s failed: %s", task.task_id, error_msg)
            EventBus().publish_typed(
                TASK_FINISHED,
                TaskFinishedPayload(
                    task_id=task.task_id,
                    label=label,
                    status="failed",
                    summary="",
                    error=error_msg,
                ),
            )

    def _synthesize_and_present_result(self, task: BackgroundTask) -> None:
        """Trigger an LLM pass to summarize the background task result conversationally."""
        label = task.label or task.tool_name
        logger.info("Synthesizing background task %s result...", task.task_id)

        try:
            system_prompt = (
                "You are Agent, an advanced AI personal assistant on Windows.\n"
                "A background task that the user initiated has just finished execution.\n"
                "Your job is to review the completed task details and raw result, "
                "then present a friendly, concise, and conversational summary to the user.\n\n"
                f"Task Name: {label}\n"
                f"Raw Result:\n{task.result}\n\n"
                "Instructions:\n"
                "- Speak directly to the user.\n"
                "- State clearly that the background task is complete.\n"
                "- Keep the response concise and focused on the key takeaways.\n"
                "- Avoid sounding robotic. Be conversational."
            )
            messages = [{"role": "system", "content": system_prompt}]
            response = self.llm.chat(messages, None, reason="synthesize_background")
            if response and hasattr(response, "content") and response.content:
                summary = response.content.strip()
            else:
                summary = f"Background task '{label}' completed, but I was unable to summarize the results."
        except Exception as e:
            logger.error("Failed to run synthesis LLM call: %s", e)
            summary = f"Background task '{label}' completed: {(task.result or '')[:300]}"

        logger.info("Background task %s completed successfully", task.task_id)
        EventBus().publish_typed(
            TASK_FINISHED,
            TaskFinishedPayload(
                task_id=task.task_id,
                label=label,
                status="done",
                summary=summary,
                error="",
            ),
        )

    def set_ui_log(self, fn: Callable) -> None:
        """Attach the HUD log callback so background notifications appear in the UI."""
        self._ui_log = fn

    def set_activity_callback(self, fn: Callable) -> None:
        """Attach activity callback to notify controller that progress is being made."""
        self._activity_callback = fn

    def get_hardware_recommendation(self) -> dict:
        """Detect hardware and return engine/model recommendation.

        Returns dict with engine, model, base_url, tier, summary, message.
        Useful for the Settings UI first-run wizard.
        """
        from orchestrator.hardware_detector import recommend_first_run
        return recommend_first_run()

    def _log_hardware_recommendation(self) -> None:
        """Log hardware recommendation at startup when no endpoints are configured."""
        try:
            from orchestrator.hardware_detector import recommend_first_run
            rec = recommend_first_run()
            logger.warning(
                "No endpoints configured. Hardware recommendation:\n%s",
                rec["message"],
            )
        except Exception as e:
            logger.debug("Hardware detection failed: %s", e)

    def set_context_engine(self, engine) -> None:
        """Replace the context engine with a custom implementation.

        The engine must implement ContextEngine ABC:
          - select_context(query, history, max_history) → list[dict]
          - on_turn_complete(query, response, history) → None
          - compress(history, llm, max_history) → list[dict]

        Example — plug in a vector-search engine::

            from orchestrator.context_engine import ContextEngine
            class MyVectorEngine(ContextEngine):
                def select_context(self, query, history, max_history):
                    # retrieve relevant chunks via FAISS
                    ...
            orchestrator.set_context_engine(MyVectorEngine())
        """
        from orchestrator.context_engine import ContextEngine
        if not isinstance(engine, ContextEngine):
            raise TypeError(
                f"engine must implement ContextEngine ABC, got {type(engine).__name__}"
            )
        self._context_engine = engine
        logger.info("Context engine set to %s", type(engine).__name__)

    def _offload_context_tool_result(
        self,
        content: str,
        *,
        tool_name: str,
    ) -> tuple[str, Any]:
        """Offload through the active context engine with a safe compatibility fallback."""
        store = getattr(self._context_engine, "_artifact_store", None)
        if store is None:
            from orchestrator.context.store import ArtifactStore
            store = ArtifactStore()
        preview, artifact_ref = store.offload_if_large(
            content,
            tool_name=tool_name,
            max_chars=4000,
        )
        log = getattr(self._context_engine, "_execution_log", None)
        if artifact_ref is not None and log is not None:
            log.append(
                "tool_result",
                tool_name=tool_name,
                artifact_id=artifact_ref.artifact_id,
                byte_size=artifact_ref.byte_size,
            )
        if artifact_ref is not None:
            try:
                if hasattr(self.llm, "_offloaded_artifacts_count"):
                    self.llm._offloaded_artifacts_count += 1
            except Exception:
                pass
        return preview, artifact_ref

    @baseline_timed("prompt_build")
    def _get_system_prompt(self, user_query: str = "", task_context: str = "", input_mode: str = "text") -> dict:
        """Dynamically generate the system prompt using SystemPromptBuilder.
        
        Task 10: Split static (tool guide, policies) and dynamic (memory, time, task) parts.
        Static parts are cached; only dynamic parts recompute per request.
        """
        from orchestrator.cache_manager import get_cache_manager
        from orchestrator.prompt_builder import SystemPromptBuilder
        import datetime

        cache = get_cache_manager()

        # Static prompt (cached, invalidated only on tool registry change or config reload)
        from orchestrator.tools import (
            get_mcp_generation,
            get_tool_map,
            get_tool_registry_version,
        )

        mws_active = any(
            name.startswith("mcp_mws_")
            for name in get_tool_map()
        )
        mws_instructions = ""
        if mws_active:
            try:
                from orchestrator.mcp.mcp_tools import get_mcp_server_instructions
                mws_instructions = get_mcp_server_instructions()
            except Exception:
                mws_instructions = ""

        cache.set_version(
            "system_prompt",
            f"{get_tool_registry_version()}:mcp:{get_mcp_generation()}:"
            f"instructions:{len(mws_instructions)}",
        )
        static_prompt = cache.get("system_prompt", "static")
        if static_prompt is None:
            # Build static sections (tool guide, policies, security, failure handling, etc.)
            static_prompt = (
                SystemPromptBuilder._build_identity_section("", "")  # Will be filled in dynamic
                + SystemPromptBuilder._build_reasoning_section()
                + SystemPromptBuilder._build_tool_policies_section(
                    mws_instructions=mws_instructions
                )
                + SystemPromptBuilder._build_tool_guide()
                + SystemPromptBuilder._build_security_section()
                + SystemPromptBuilder._build_failure_section()
                + (
                    SystemPromptBuilder._build_mws_section(mws_instructions)
                    if mws_instructions
                    else ""
                )
            )
            cache.set("system_prompt", "static", static_prompt)

        # Dynamic prompt (computed fresh each request: timestamp, memory, task context)
        # Task 12: Parallelize memory reads using concurrent.futures
        import concurrent.futures

        def _fetch_user_memory():
            """Fetch user-relevant memory context."""
            try:
                from orchestrator.memory_agent import get_relevant_context
                return get_relevant_context(user_query)
            except Exception as e:
                logger.error("Failed to load memory context: %s", e)
                return ""

        def _fetch_agent_memory():
            """Fetch Agent's own evolution memory (learned rules from corrections)."""
            try:
                from memory.agent_memory import get_context
                return get_context("agent", user_query)
            except Exception as e:
                logger.debug("Failed to load Agent evolution context: %s", e)
                return ""

        # Fetch both in parallel with bounded thread pool (max 2 workers)
        memory_context = ""
        agent_context = ""
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        try:
            from memory.profile_scope import submit_with_memory_scope

            user_mem_future = submit_with_memory_scope(executor, _fetch_user_memory)
            agent_mem_future = submit_with_memory_scope(executor, _fetch_agent_memory)
            deadline = time.monotonic() + 5.0
            remaining = max(0.0, deadline - time.monotonic())
            memory_context = user_mem_future.result(timeout=remaining)
            remaining = max(0.0, deadline - time.monotonic())
            agent_context = agent_mem_future.result(timeout=remaining)
        except concurrent.futures.TimeoutError:
            logger.warning("Memory context fetch timeout (5s)")
            memory_context = memory_context or ""
            agent_context = agent_context or ""
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        now = datetime.datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        time_str = now.strftime("%I:%M %p")

        # Hardware & Audio State
        spk_ok = state.audio_output_available
        tts_ok = state.tts_enabled
        mic_ok = state.audio_input_available

        # Inject written-files registry so the LLM knows exact paths of files
        # it created this session — prevents needless shell searches
        from orchestrator.tools.native.files import get_written_files_context
        written_files_ctx = get_written_files_context()

        # Build dynamic sections
        dynamic_prompt = (
            SystemPromptBuilder._build_identity_section(date_str, time_str)
            + "\n\n"
            + SystemPromptBuilder._build_context_section(
                spk_ok=spk_ok,
                tts_ok=tts_ok,
                mic_ok=mic_ok,
                memory_context=memory_context,
                agent_context=agent_context,
            )
            + "\n\n"
            + SystemPromptBuilder._build_output_and_knowledge_section(
                getattr(config, 'SCREENSHOT_DIR', 'outputs')
            )
        )

        # Combine static + dynamic
        content = dynamic_prompt + static_prompt
        if written_files_ctx:
            content += f"\n\n=== FILES CREATED THIS SESSION ===\n{written_files_ctx}\nWhen the user asks to fix or edit one of these files, use the exact path above — do NOT run shell commands to search for it.\n"
        if task_context:
            content += f"\n=== TASK CONTEXT ===\n{task_context}\n"

        return {"role": "system", "content": content}

    def _refresh_mcp_schemas_if_needed(self) -> None:
        """Refresh cached orchestrator/executor tool registries after late MCP discovery."""
        if are_mcp_tools_initialized() and self._mcp_generation == get_mcp_generation():
            return
        latest_schemas = get_tool_schemas()
        current_gen = get_mcp_generation()
        if current_gen != self._mcp_generation:
            self.tool_schemas = latest_schemas
            self._mcp_generation = current_gen
            self.executor.refresh_tool_map()

    @property
    def _all_tool_schemas(self) -> list[dict]:
        """Merged tool schemas: native + MCP + dynamically injected.

        ``update_tools()`` appends to ``_extra_tool_schemas``, which is
        then included in every LLM tool-use request.
        """
        self._refresh_mcp_schemas_if_needed()
        base = list(self.tool_schemas)
        base.extend(self._extra_tool_schemas)
        return base

    def _get_domain_schemas(self, user_input: str) -> list[dict]:
        """Return tool schemas dynamically filtered by ToolOrchestrator."""
        self._refresh_mcp_schemas_if_needed()
        return self.tool_orchestrator.get_filtered_schemas(
            user_input, extra_schemas=self._extra_tool_schemas
        )

    def update_tools(self, new_schemas: list[dict], validate: bool = True) -> list[str]:
        """Inject or replace tool schemas at runtime.

        Two-phase transactional validation:
          1. Validate ALL new schemas have the required structure.
          2. If ALL valid, commit them to ``_extra_tool_schemas``.

        Args:
            new_schemas: List of OpenAI/Anthropic-style tool definition dicts.
            validate: When True (default), validates every schema before committing.

        Returns:
            List of error messages (empty = all passed).

        Raises:
            ValueError: If validation fails and at least one schema is malformed.
        """
        if validate:
            errors: list[str] = []
            for i, schema in enumerate(new_schemas):
                func = schema.get("function", {}) if "function" in schema else schema
                if "name" not in func:
                    errors.append(f"Schema #{i} is missing 'function.name'")
                if "parameters" not in func:
                    errors.append(f"Schema #{i} is missing 'function.parameters'")
            if errors:
                raise ValueError(
                    f"Tool schema validation failed ({len(errors)} errors):\n"
                    + "\n".join(errors[:10])
                )

        # Phase 2: commit
        self._extra_tool_schemas.extend(new_schemas)
        return []

    def inject_agents(self, agent_map: dict[str, Callable]) -> None:
        """Register new agent callable types at runtime.

        Args:
            agent_map: Mapping of agent type name → callable(goal, context) -> str.
        """
        from orchestrator.tools.native.agent import (
            register_agent_type,  # type: ignore[attr-defined]
        )
        for name, handler in agent_map.items():
            register_agent_type(name, handler)

    def request_interrupt(self):
        """Signal the orchestrator to stop processing at the next opportunity.

        Cancels the current main task (and all its sub-tasks) via
        per-task abort signal. Each cancellation is independent —
        sub-agents spawned by this task will also be cancelled.
        """
        from orchestrator.task_manager import TaskManager
        TaskManager.cancel_task(TaskManager.get_main_task_id())  # type: ignore[arg-type]

    def clear_interrupt(self):
        """Reset interrupt state for a new request.

        No-op with per-task cancellation — each new request creates
        a fresh task with a clean abort signal.
        """
        pass

    def _run_proactive_check(self, instruction: str) -> str:
        """
        Run a read-only proactive check: no tools, no agent routing.

        Appends the [PROACTIVE_CHECK] instruction to the system prompt and
        makes a single LLM call. The LLM should respond with 1-2 sentences
        or ``__noop__`` to stay silent.
        """
        try:
            # Build system prompt with the proactive instruction appended
            base_system = self._get_system_prompt("")
            proactive_content = base_system["content"] + instruction

            messages = [
                {"role": "system", "content": proactive_content},
            ]

            # Include recent conversation so the check knows what was just
            # discussed and doesn't repeat it.
            recent_context: list[dict[str, str]] = []
            budget = 1500
            for m in self.history[-6:]:
                content = m.get("content")
                if not isinstance(content, str) or m["role"] not in ("user", "assistant"):
                    continue
                if len(content) > 300:
                    content = content[:300] + "..."
                remaining = budget - sum(len(x["content"]) for x in recent_context)
                if remaining <= 0:
                    break
                recent_context.append({"role": m["role"], "content": content})
            if recent_context:
                messages.extend(recent_context)

            messages.append(
                {
                    "role": "user",
                    "content": (
                        "The user has been idle. Based on the recent conversation above, "
                        "only speak up if you have something genuinely new, useful, and "
                        "not already said or offered. Do NOT repeat offers or information "
                        "the assistant already provided. Otherwise respond with exactly "
                        "'__noop__' to stay silent."
                    ),
                },
            )

            # Single LLM call with NO tools
            response = self.llm.chat(messages, [], reason="proactive_check")
            if response and hasattr(response, "content") and response.content:
                result = response.content.strip()
                if result.lower() == "__noop__":
                    return "__noop__"
                return result  # type: ignore[no-any-return]
            return "__noop__"
        except Exception as e:
            logger.debug("Proactive check LLM call failed: %s", e)
            return "__noop__"

    @staticmethod
    def _build_task_context(goal: str, completed_steps: list[str]) -> str:
        """Build a TASK PROGRESS section for the system prompt.

        Delegates to TaskManager.build_progress_prompt when a task_id is available.
        This stub is kept for backward compatibility during migration.
        """
        if not completed_steps:
            return ""
        steps_text = "\n".join(f"  \u2713 {s}" for s in completed_steps[-10:])
        return (
            "=== TASK PROGRESS ===\n"
            f"Goal: {goal[:150]}\n"
            "Completed steps:\n"
            f"{steps_text}\n\n"
            "IMPORTANT RULES:\n"
            "\u2022 Do NOT repeat any completed step \u2014 they are already done.\n"
            "\u2022 If all planned steps are done, respond with your final answer text "
            "\u2014 do NOT call more tools.\n"
            "\u2022 Only call a tool if you need to do something new that is NOT already completed."
        )

    def _init_task(self, user_input: str) -> str:
        """Create a new task via TaskManager. Returns the task ID."""
        from orchestrator.task_manager import TaskManager
        task_id = TaskManager.create_task(user_input, "main")
        TaskManager.start_task(task_id)
        return task_id

    def _record_tool_step(self, task_id: str, tool_name: str, arguments: dict) -> None:
        """Record a tool call step via TaskManager."""
        from orchestrator.task_manager import TaskManager
        TaskManager.add_step_from_tool_call(task_id, tool_name, arguments)

    def _finalize_task(self, task_id: str, result: str = "", error: str = "") -> None:
        """Mark the task as completed or failed and write persistent output."""
        from orchestrator.task_manager import TaskManager
        if error:
            TaskManager.fail_task(task_id, error)
            TaskManager.write_output(task_id, (
                f"=== TASK {task_id} ===\n"
                f"Status: FAILED\n"
                f"Error: {error}\n"
                f"Completed: {time.strftime('%H:%M:%S')}\n"
                "==================\n"
            ))
        else:
            TaskManager.complete_task(task_id, result)
            TaskManager.write_output(task_id, (
                f"=== TASK {task_id} ===\n"
                f"Status: COMPLETED\n"
                f"Result: {result[:500]}\n"
                f"Completed: {time.strftime('%H:%M:%S')}\n"
                "==================\n"
            ))

    def _get_task_progress(self, task_id: str) -> str:
        """Get the current task progress prompt for system prompt injection."""
        from orchestrator.task_manager import TaskManager
        return TaskManager.build_progress_prompt(task_id)

    def _check_sub_agent_results(self, messages: list, task_id: str) -> None:
        """Check for completed sub-agents and inject their results as user messages.

        Called each tool round so the LLM sees sub-agent results naturally
        in the conversation flow.
        """
        from orchestrator.task_manager import TaskManager, TaskState
        task = TaskManager.get_task(task_id)
        if not task:
            return

        notified: set[str] = getattr(self, "_notified_sub_tasks", set())
        for sub_id in list(task.sub_task_ids):
            sub = TaskManager.get_task(sub_id)
            if not sub or sub.status not in (TaskState.COMPLETED, TaskState.FAILED):
                continue
            if sub_id in notified:
                continue

            notified.add(sub_id)
            if sub.status == TaskState.COMPLETED:
                preview = (sub.result or "")[:500]
                msg = (
                    f"**\u2139 Sub-agent [{sub.id}] completed**\n"
                    f"Goal: {sub.goal[:150]}\n"
                    f"Steps: {len(sub.steps)}\n\n"
                    f"Result:\n{preview}"
                )
            else:
                msg = (
                    f"**\u26a0 Sub-agent [{sub.id}] failed**\n"
                    f"Goal: {sub.goal[:150]}\n"
                    f"Error: {sub.error}"
                )
            messages.append({"role": "user", "content": msg})
            logger.info("Injected sub-agent result: %s", sub_id)

        self._notified_sub_tasks = notified

    def _reset_tool_loop_cache(self) -> None:
        """Reset the legacy failure-loop detector at the start of each request."""
        self._tool_loop_cache = {"last_name": "", "sig": "", "fail_count": 0}

    def _check_tool_loop(
        self, tool_name: str, tool_args: dict, result: str,
    ) -> str | None:
        """Tool Failure Loop Guard — detect and break repetitive tool call loops.

        OpenClaude pattern (toolFailureLoopGuard.ts): if the LLM calls the same
        tool with the same type of arguments and fails repeatedly, inject a
        warning message suggesting a different approach.

        Returns a warning message to inject, or None if no loop detected.
        """
        cache = getattr(self, "_tool_loop_cache", None)
        if cache is None:
            self._tool_loop_cache = {
                "last_name": "",
                "sig": "",
                "fail_count": 0,
            }
            cache = self._tool_loop_cache

        if tool_args is None:  # type: ignore[unreachable]
            tool_args = {}  # type: ignore[unreachable]

        # Build a signature from key args only (ignore file content / command length)
        sig_parts = []
        for key in ("file_path", "url", "app_name"):
            if key in tool_args:
                val = str(tool_args[key])
                sig_parts.append(f"{key}={val.split('/')[-1].split('\\')[-1][:30]}")
        if not sig_parts:
            sig_parts.append(tool_name)
        sig = "; ".join(sig_parts)

        is_failure = result.startswith("Error:")

        if tool_name == cache["last_name"] and sig == cache["sig"] and is_failure:
            cache["fail_count"] += 1  # type: ignore[operator]
            if cache["fail_count"] >= 3:  # type: ignore[operator]
                count = cache["fail_count"]
                cache["fail_count"] = 0  # reset to avoid repeated warnings
                return (
                    f"\u26a0 You've tried `{tool_name}` {count} times "
                    f"consecutively and it keeps failing. Try a completely different "
                    f"approach instead of repeating the same tool with similar arguments."
                )
        else:
            # Reset — different tool/args or success
            cache["last_name"] = tool_name
            cache["sig"] = sig
            cache["fail_count"] = 1 if is_failure else 0

        return None

    @baseline_timed("total_turn")
    def process_message(self, user_input: str, file_path: str | None = None, input_mode: str = "text") -> str:
        """
        Process a user message through the LLM loop.
        Returns the assistant's text response.
        """
        # ── Request tracking ───────────────────────────────────────
        set_request_id()
        start_timeline()
        self._reset_tool_loop_cache()

        # Reset read-before-edit registry for this request
        from orchestrator.tools.native.files import clear_read_file_registry
        clear_read_file_registry()

        # ── Proactive check mode ──────────────────────────────────────────────
        # When [PROACTIVE_CHECK] is in the input, run a read-only, no-tools
        # LLM call for idle check-ins. Response is 1-2 sentences or "__noop__".
        is_proactive = "[PROACTIVE_CHECK]" in user_input

        if is_proactive:
            # Skip file handling, agent routing — just append to system prompt
            log_event("Proactive Check")
            result = self._run_proactive_check(user_input)
            clear_request_id()
            return result

        # Handle file drops
        image_path = None
        if file_path:
            from pathlib import Path
            path = Path(file_path)
            if path.is_file():
                ext = path.suffix.lower().lstrip(".")
                image_exts = {"jpg", "jpeg", "png", "gif", "webp", "bmp", "tiff", "svg", "ico"}
                text_exts = {"py", "js", "ts", "jsx", "tsx", "html", "css", "java", "c", "cpp",
                             "cs", "go", "rs", "rb", "php", "swift", "kt", "sh", "sql", "lua",
                             "txt", "md", "rst", "log", "json", "csv", "tsv", "xml"}

                if ext in image_exts:
                    image_path = str(path)
                    log_event("File Drop", f"image={path.name}")
                elif ext in text_exts:
                    try:
                        with open(path, encoding="utf-8", errors="ignore") as f:
                            file_content = f.read()
                        user_input += f"\n\n[Attached File: {path.name}]\n```\n{file_content}\n```"
                        log_event("File Drop", f"text={path.name} ({len(file_content)} chars)")
                    except Exception as e:
                        user_input += f"\n\n[Error reading attached file {path.name}: {e}]"
                else:
                    user_input += f"\n\n[Attached File Path: {path.resolve()}]\nNote: This is a binary/non-text file. Use process_file or other system tools to read/analyze it if necessary."
                    log_event("File Drop", f"binary={path.name}")

        self.history.append({"role": "user", "content": user_input})

        # ── Transcript Durability: Write user message BEFORE LLM call ──
        # If the process crashes during LLM execution, the user message is
        # preserved in history and can be resumed. Pattern from openclaude.
        self._persist_history()

        # Compact history (intelligent summarization instead of truncation)
        self._compact_history()

        log_event("System Prompt Build")
        messages = [self._get_system_prompt(user_input, input_mode=input_mode), *self._context_engine.select_context(
            user_input, self.history, config.MAX_HISTORY
        )]

        # Pre-flight sanitization: close interrupted tool sequences, strip
        # orphaned tool results, repair null assistant turns.
        messages = sanitize_history(messages)

        # Reset interrupt flag for this new request
        self.clear_interrupt()
        max_tool_rounds = 25
        completed_rounds = 0
        _task_id = self._init_task(user_input)
        loop_guard = LoopGuard() if config.LOOP_GUARD_ENABLED else None
        request_budget = RequestBudget()
        cumulative_tokens = 0

        for round_idx in range(max_tool_rounds):
            completed_rounds += 1
            if self._activity_callback:
                with contextlib.suppress(Exception):
                    self._activity_callback()  # type: ignore[misc]

            if request_budget.is_exceeded(cumulative_tokens):
                budget_err = request_budget.format_exceeded_message(cumulative_tokens)
                self.history.append({"role": "assistant", "content": budget_err})
                log_event("Budget Exceeded")
                finalize_timeline()
                clear_request_id()
                return budget_err

            # Check for interrupt between rounds
            from orchestrator.task_manager import TaskManager
            if TaskManager.is_cancelled(_task_id):
                self.history.append({
                    "role": "assistant",
                    "content": "(interrupted)"
                })
                TaskManager.fail_task(_task_id, "interrupted")
                TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: INTERRUPTED\n==================\n")
                log_event("Interrupted")
                clear_request_id()
                return "(interrupted)"

            if image_path and round_idx == 0:
                log_event("Vision Call")
                # Don't pass tools on vision round — many vision models don't support function calling
                response = self.llm.chat_with_vision(messages, image_path, reason="vision")
            else:
                reason = "user_request" if round_idx == 0 else "tool_result"
                response = self.llm.chat(messages, self._get_domain_schemas(user_input), reason=reason)
            if not response or not hasattr(response, "content"):
                error_msg = "I encountered an issue processing your request."
                self.history.append({
                    "role": "assistant",
                    "content": error_msg
                })
                finalize_timeline()
                clear_request_id()
                return error_msg

            # Check if LLM returned an error
            if response.content and _is_llm_error(response.content):
                self.history.append({
                    "role": "assistant",
                    "content": response.content,
                })
                log_event("LLM Error", response.content[:80])
                finalize_timeline()
                clear_request_id()
                return response.content  # type: ignore[no-any-return]

            # Check for tool calls
            cumulative_tokens += len(
                str(response.content or "") + str(getattr(response, "reasoning_content", "") or "")
            ) // 4
            if hasattr(response, "tool_calls") and response.tool_calls:
                # Convert OpenAI Message object to plain dict for compatibility
                assistant_msg = {
                    "role": "assistant",
                    "content": response.content or None
                }
                if hasattr(response, "reasoning_content") and response.reasoning_content:
                    assistant_msg["reasoning_content"] = response.reasoning_content
                # Include tool_calls if present
                tool_calls_data = []
                for tc in response.tool_calls:
                    tool_calls_data.append({
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    })
                if tool_calls_data:
                    assistant_msg["tool_calls"] = tool_calls_data
                messages.append(assistant_msg)

                log_event("Tool Round", f"{len(response.tool_calls)} tool(s)")
                results: dict[str, str] = {}
                import concurrent.futures as _cf

                from orchestrator.tools import PARALLEL_SAFE_TOOLS

                # Run parallel-safe tools concurrently
                safe_calls = [
                    tc for tc in response.tool_calls
                    if tc.function.name in PARALLEL_SAFE_TOOLS
                ]
                if safe_calls:
                    from memory.profile_scope import submit_with_memory_scope

                    with _cf.ThreadPoolExecutor(max_workers=min(len(safe_calls), 5)) as pool:
                        _future_map = {
                            submit_with_memory_scope(
                                pool,
                                self.executor.execute,
                                tc.function.name,
                                _parse_tool_args(tc.function.arguments),
                            ): tc
                            for tc in safe_calls
                        }
                        for future in _cf.as_completed(_future_map):
                            tc = _future_map[future]
                            try:
                                result = future.result()
                            except Exception as e:
                                result = f"Error executing {tc.function.name}: {e}"
                            results[tc.id] = result

                # Run non-safe tools sequentially
                unsafe_calls = [
                    tc for tc in response.tool_calls
                    if tc.function.name not in PARALLEL_SAFE_TOOLS
                ]
                for tool_call in unsafe_calls:
                    func_name = tool_call.function.name
                    func_args = _parse_tool_args(tool_call.function.arguments)

                    logger.info("%s(%s)", func_name, func_args)
                    result = self.executor.execute(func_name, func_args)
                    results[tool_call.id] = result

                    # Check for interrupt between sequential tools
                    from orchestrator.task_manager import TaskManager
                    if TaskManager.is_cancelled(_task_id):
                        self.history.append({
                            "role": "assistant",
                            "content": "(interrupted)"
                        })
                        TaskManager.fail_task(_task_id, "interrupted")
                        TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: INTERRUPTED\n==================\n")
                        log_event("Interrupted")
                        clear_request_id()
                        return "(interrupted)"

                # Append results in original order (preserving LLM's intent)
                for tool_call in response.tool_calls:
                    result = results.get(tool_call.id, "Error: tool result missing")
                    result, _artifact_ref = self._offload_context_tool_result(
                        result,
                        tool_name=tool_call.function.name,
                    )
                    if self._activity_callback:
                        with contextlib.suppress(Exception):
                            self._activity_callback()  # type: ignore[misc]

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })

                    # Publish tool execution event
                    EventBus().publish(
                        TOOL_FAILED if result.startswith("Error:")
                            else TOOL_EXECUTED,
                        agent="agent",
                        tool=tool_call.function.name,
                        args=_parse_tool_args(tool_call.function.arguments),
                        result=result[:200],
                        round=round_idx,
                    )

                    # ── Tool Failure Loop Guard ──
                    _loop_warning = self._check_tool_loop(
                        tool_call.function.name,
                        _parse_tool_args(tool_call.function.arguments),
                        result,
                    )
                    if _loop_warning:
                        messages.append({"role": "user", "content": _loop_warning})

                    # ── LoopGuard — degenerate tool-call loops (successful too) ──
                    if loop_guard is not None:
                        _guard_warning = loop_guard.check(
                            tool_call.function.name,
                            _parse_tool_args(tool_call.function.arguments),
                            result,
                        )
                        if _guard_warning:
                            messages.append({"role": "user", "content": _guard_warning})

                # ── Update task progress for next LLM round ──
                for tc in response.tool_calls:
                    args = _parse_tool_args(tc.function.arguments)
                    self._record_tool_step(_task_id, tc.function.name, args)
                task_context_str = self._get_task_progress(_task_id)
                if task_context_str:
                    content = str(messages[0].get("content") or "")
                    marker = "\n=== TASK CONTEXT ===\n"
                    if marker in content:
                        content = content.split(marker, 1)[0]
                    messages[0] = {
                        **messages[0],
                        "content": content + marker + task_context_str + "\n",
                    }

                # ── Check for completed sub-agents ──
                self._check_sub_agent_results(messages, _task_id)

                continue  # Let LLM respond to tool results

            # Text response — final answer
            if response.content:
                assistant_msg = {
                    "role": "assistant",
                    "content": response.content,
                }
                if hasattr(response, "reasoning_content") and response.reasoning_content:
                    assistant_msg["reasoning_content"] = response.reasoning_content
                EventBus().publish(TASK_COMPLETED, user_input=user_input, response=response.content[:200])
                self.history.append(assistant_msg)
                log_event("Text Response", f"{len(response.content)} chars")
                self._finalize_task(_task_id, result=response.content)
                self._trigger_background_memory_update(user_input, response.content)
                spawn_background_review(user_input, response.content, lambda msg: logger.info("background_reviewer: %s", msg))
                self._context_engine.on_turn_complete(user_input, response.content, self.history)
                finalize_timeline()
                clear_request_id()
                return response.content  # type: ignore[no-any-return]

            break

        if completed_rounds >= max_tool_rounds:
            error_msg = "I have reached the limit of tool executions (25 rounds) for this request. Please let me know what you want to focus on next."
        else:
            error_msg = "I encountered an issue processing your request."
        self._finalize_task(_task_id, error=error_msg)

        EventBus().publish(TASK_COMPLETED, user_input=user_input, response=error_msg[:200])
        self.history.append({
            "role": "assistant",
            "content": error_msg
        })
        finalize_timeline()
        clear_request_id()
        return error_msg

    def process_message_events(
        self,
        user_input: str,
        file_path: str | None = None,
        input_mode: str = "text",
    ) -> Generator[StreamEvent]:
        """
        Process a user message through the LLM loop, yielding typed events.

        Wraps :meth:`_process_message_events_raw` so the stream is the single
        emitter: each yielded event is also published as a typed ``EventBus``
        payload by :func:`orchestrator.event_adapter.stream_with_events`.

        Yields StreamEvent sub-types so that callers (UI, controller, API)
        can stream every stage of processing in real time:
        token chunks, tool starts/results, progress updates, and the final outcome.

        Yields:
            StreamEvent — sub-types include TokenEvent, ThinkingEvent,
            ToolStartEvent, ToolResultEvent, ToolErrorEvent, ProgressEvent,
            TaskCompleteEvent, TaskErrorEvent, InterruptedEvent.
        """
        return stream_with_events(self._process_message_events_raw(user_input, file_path=file_path, input_mode=input_mode))

    def _process_message_events_raw(
        self,
        user_input: str,
        file_path: str | None = None,
        input_mode: str = "text",
    ) -> Generator[StreamEvent]:
        """
        Process a user message through the LLM loop, yielding typed events.

        Raw event generator. Public callers should use
        :meth:`process_message_events`, which wraps this stream with the
        single-emitter adapter.
        """
        # ── Request tracking ───────────────────────────────────────
        set_request_id()
        start_timeline()
        self._reset_tool_loop_cache()

        # ── Proactive check mode ──
        is_proactive = "[PROACTIVE_CHECK]" in user_input
        if is_proactive:
            log_event("Proactive Check")
            result = self._run_proactive_check(user_input)
            clear_request_id()
            yield TaskCompleteEvent(result=result, proactive=True)
            return

        # Handle file drops
        image_path = None
        if file_path:
            from pathlib import Path
            path = Path(file_path)
            if path.is_file():
                ext = path.suffix.lower().lstrip(".")
                image_exts = {"jpg", "jpeg", "png", "gif", "webp", "bmp", "tiff", "svg", "ico"}
                text_exts = {"py", "js", "ts", "jsx", "tsx", "html", "css", "java", "c", "cpp",
                             "cs", "go", "rs", "rb", "php", "swift", "kt", "sh", "sql", "lua",
                             "txt", "md", "rst", "log", "json", "csv", "tsv", "xml"}

                if ext in image_exts:
                    image_path = str(path)
                    log_event("File Drop", f"image={path.name}")
                elif ext in text_exts:
                    try:
                        with open(path, encoding="utf-8", errors="ignore") as f:
                            file_content = f.read()
                        user_input += f"\n\n[Attached File: {path.name}]\n```\n{file_content}\n```"
                        log_event("File Drop", f"text={path.name} ({len(file_content)} chars)")
                    except Exception as e:
                        user_input += f"\n\n[Error reading attached file {path.name}: {e}]"
                else:
                    user_input += f"\n\n[Attached File Path: {path.resolve()}]\nNote: This is a binary/non-text file. Use process_file or other system tools to read/analyze it if necessary."
                    log_event("File Drop", f"binary={path.name}")

        self.history.append({"role": "user", "content": user_input})

        # ── Transcript Durability: Write user message BEFORE LLM call ──
        # If the process crashes during LLM execution, the user message is
        # preserved in history and can be resumed. Pattern from openclaude.
        self._persist_history()

        # Compact history (intelligent summarization instead of truncation)
        self._compact_history()

        log_event("System Prompt Build")
        messages = [self._get_system_prompt(user_input, input_mode=input_mode), *self._context_engine.select_context(
            user_input, self.history, config.MAX_HISTORY
        )]

        # Pre-flight sanitization: close interrupted tool sequences, strip
        # orphaned tool results, repair null assistant turns.
        messages = sanitize_history(messages)

        max_tool_rounds = 25
        completed_rounds = 0
        _task_id = self._init_task(user_input)
        from orchestrator.task_manager import TaskManager

        loop_guard = LoopGuard() if config.LOOP_GUARD_ENABLED else None
        request_budget = RequestBudget()
        cumulative_tokens = 0
        for round_idx in range(max_tool_rounds):
            completed_rounds += 1
            if self._activity_callback:
                with contextlib.suppress(Exception):
                    self._activity_callback()  # type: ignore[misc]

            if request_budget.is_exceeded(cumulative_tokens):
                budget_err = request_budget.format_exceeded_message(cumulative_tokens)
                self.history.append({"role": "assistant", "content": budget_err})
                TaskManager.fail_task(_task_id, budget_err)
                TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: BUDGET_EXCEEDED\n{budget_err}\n==================\n")
                log_event("Budget Exceeded")
                finalize_timeline()
                clear_request_id()
                yield TaskErrorEvent(task_id=_task_id, error=budget_err)
                return

            yield ProgressEvent(round=round_idx, total_rounds=max_tool_rounds)

            if TaskManager.is_cancelled(_task_id):
                self.history.append({"role": "assistant", "content": "(interrupted)"})
                TaskManager.fail_task(_task_id, "interrupted")
                TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: INTERRUPTED\n==================\n")
                log_event("Interrupted")
                clear_request_id()
                yield InterruptedEvent(task_id=_task_id)
                return

            if image_path and round_idx == 0:
                log_event("Vision Call")
                response = self.llm.chat_with_vision(messages, image_path, reason="vision")
            else:
                yield ThinkingEvent(round=round_idx)
                reason = "user_request" if round_idx == 0 else "tool_result"
                if round_idx == 0:
                    # Collect streaming tokens and yield them as TokenEvents
                    _event_tokens: list[str] = []
                    def _on_token(t: str, _event_tokens=_event_tokens) -> None:
                        _event_tokens.append(t)
                    response = self.llm.chat_stream(messages, _on_token, self._get_domain_schemas(user_input), reason=reason)
                    # Yield collected tokens
                    for t in _event_tokens:
                        yield TokenEvent(token=t)
                else:
                    response = self.llm.chat(messages, self._get_domain_schemas(user_input), reason=reason)
            if not response or not hasattr(response, "content"):
                error_msg = "I encountered an issue processing your request."
                self.history.append({"role": "assistant", "content": error_msg})
                finalize_timeline()
                clear_request_id()
                yield TaskErrorEvent(task_id=_task_id, error=error_msg)
                return

            if response.content and _is_llm_error(response.content):
                self.history.append({"role": "assistant", "content": response.content})
                log_event("LLM Error", response.content[:80])
                finalize_timeline()
                clear_request_id()
                yield TaskErrorEvent(task_id=_task_id, error=response.content)
                return

            # ── Budget tracking ───────────────────────────────────
            _est_tokens = len(str(response.content or "") + str(
                getattr(response, "reasoning_content", "") or ""
            )) // 4  # rough estimate: ~4 chars per token
            cumulative_tokens += _est_tokens
            TaskManager.record_usage(_task_id, tokens=_est_tokens)
            budget_msg = TaskManager.budget_exceeded(_task_id)
            if budget_msg:
                logger.warning("Budget exceeded for task %s: %s", _task_id, budget_msg)
                self.history.append({"role": "assistant", "content": budget_msg})
                TaskManager.fail_task(_task_id, budget_msg)
                TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: BUDGET_EXCEEDED\n{budget_msg}\n==================\n")
                finalize_timeline()
                clear_request_id()
                yield TaskErrorEvent(task_id=_task_id, error=budget_msg)
                return

            if hasattr(response, "tool_calls") and response.tool_calls:
                assistant_msg = {
                    "role": "assistant",
                    "content": response.content or None,
                }
                if hasattr(response, "reasoning_content") and response.reasoning_content:
                    assistant_msg["reasoning_content"] = response.reasoning_content
                tool_calls_data = []
                for tc in response.tool_calls:
                    tool_calls_data.append({
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    })
                if tool_calls_data:
                    assistant_msg["tool_calls"] = tool_calls_data
                messages.append(assistant_msg)

                log_event("Tool Round", f"{len(response.tool_calls)} tool(s)")
                import concurrent.futures as _cf

                from orchestrator.tools import PARALLEL_SAFE_TOOLS

                _tool_results: dict[str, str] = {}

                # Emit tool start events
                for tc in response.tool_calls:
                    try:
                        func_args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except json.JSONDecodeError:
                        func_args = {}
                    yield ToolStartEvent(tool=tc.function.name, args=func_args, round=round_idx)

                # Run parallel-safe tools concurrently
                _safe_calls = [
                    tc for tc in response.tool_calls
                    if tc.function.name in PARALLEL_SAFE_TOOLS
                ]
                if _safe_calls:
                    from memory.profile_scope import submit_with_memory_scope

                    with _cf.ThreadPoolExecutor(max_workers=min(len(_safe_calls), 5)) as _pool:
                        _future_map = {
                            submit_with_memory_scope(
                                _pool,
                                self.executor.execute,
                                tc.function.name,
                                _parse_tool_args(tc.function.arguments),
                            ): tc
                            for tc in _safe_calls
                        }
                        for _future in _cf.as_completed(_future_map):
                            _tc = _future_map[_future]
                            try:
                                _result = _future.result()
                            except Exception as e:
                                _result = f"Error executing {_tc.function.name}: {e}"
                            _tool_results[_tc.id] = _result

                # Run non-safe tools sequentially (state-changing ops)
                _unsafe_calls = [
                    tc for tc in response.tool_calls
                    if tc.function.name not in PARALLEL_SAFE_TOOLS
                ]
                for tool_call in _unsafe_calls:
                    func_name = tool_call.function.name
                    try:
                        func_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}
                    logger.info("%s(%s)", func_name, func_args)
                    _tool_results[tool_call.id] = self.executor.execute(func_name, func_args)

                    from orchestrator.task_manager import TaskManager
                    if TaskManager.is_cancelled(_task_id):
                        self.history.append({"role": "assistant", "content": "(interrupted)"})
                        TaskManager.fail_task(_task_id, "interrupted")
                        TaskManager.write_output(_task_id, f"=== TASK {_task_id} ===\nStatus: INTERRUPTED\n==================\n")
                        log_event("Interrupted")
                        clear_request_id()
                        yield InterruptedEvent(task_id=_task_id)
                        return

                # Append results in original order and emit result events
                for tool_call in response.tool_calls:
                    result = _tool_results.get(tool_call.id, "Error: tool result missing")
                    result, _artifact_ref = self._offload_context_tool_result(
                        result,
                        tool_name=tool_call.function.name,
                    )
                    truncated = _artifact_ref is not None

                    if self._activity_callback:
                        with contextlib.suppress(Exception):
                            self._activity_callback()  # type: ignore[misc]

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })

                    # ── LoopGuard — degenerate tool-call loops (successful too) ──
                    if loop_guard is not None:
                        _guard_warning = loop_guard.check(
                            tool_call.function.name,
                            _parse_tool_args(tool_call.function.arguments),
                            result,
                        )
                        if _guard_warning:
                            messages.append({"role": "user", "content": _guard_warning})

                    if result.startswith("Error:"):
                        yield ToolErrorEvent(
                            tool=tool_call.function.name, error=result, round=round_idx,
                            agent="agent",
                            args=_parse_tool_args(tool_call.function.arguments),
                        )
                    else:
                        yield ToolResultEvent(
                            tool=tool_call.function.name, result=result[:500], round=round_idx,
                            truncated=truncated, agent="agent",
                            args=_parse_tool_args(tool_call.function.arguments),
                        )

                # ── Update task progress for next LLM round ──
                for tc in response.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except json.JSONDecodeError:
                        args = {}
                    self._record_tool_step(_task_id, tc.function.name, args)
                task_context_str = self._get_task_progress(_task_id)
                if task_context_str:
                    content = str(messages[0].get("content") or "")
                    marker = "\n=== TASK CONTEXT ===\n"
                    if marker in content:
                        content = content.split(marker, 1)[0]
                    messages[0] = {
                        **messages[0],
                        "content": content + marker + task_context_str + "\n",
                    }

                continue

            # Text response — final answer
            if response.content:
                assistant_msg = {
                    "role": "assistant",
                    "content": response.content,
                }
                if hasattr(response, "reasoning_content") and response.reasoning_content:
                    assistant_msg["reasoning_content"] = response.reasoning_content
                self.history.append(assistant_msg)
                log_event("Text Response", f"{len(response.content)} chars")
                self._finalize_task(_task_id, result=response.content)
                self._trigger_background_memory_update(user_input, response.content)
                spawn_background_review(user_input, response.content, lambda msg: logger.info("background_reviewer: %s", msg))
                self._context_engine.on_turn_complete(user_input, response.content, self.history)
                finalize_timeline()
                clear_request_id()
                yield TaskCompleteEvent(task_id=_task_id, result=response.content)
                return

            break

        if completed_rounds >= max_tool_rounds:
            error_msg = "I have reached the limit of tool executions (25 rounds) for this request. Please let me know what you want to focus on next."
        else:
            error_msg = "I encountered an issue processing your request."
        self._finalize_task(_task_id, error=error_msg)

        self.history.append({"role": "assistant", "content": error_msg})
        finalize_timeline()
        clear_request_id()
        yield TaskErrorEvent(task_id=_task_id, error=error_msg)

    def _persist_history(self) -> None:
        """Write conversation history to disk for crash recovery.
        
        Saves the full history to a JSON file so that if Agent crashes
        mid-turn, the conversation can be resumed without losing the user's
        last message. Pattern from openclaude's transcript durability.
        """
        try:
            history_file = self._history_file_path()
            if history_file is None:
                return
            history_file.parent.mkdir(parents=True, exist_ok=True)

            import json
            history_file.write_text(
                json.dumps(self.history, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
        except Exception as e:
            logger.debug("Failed to persist history: %s", e)

    def load_history(self) -> bool:
        """Load persisted history from disk (for crash recovery).
        
        Returns True if history was loaded, False otherwise.
        """
        try:
            history_file = self._history_file_path()
            if history_file is None or not history_file.exists():
                return False

            import json
            data = json.loads(history_file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                self.history = data
                logger.info("Loaded %d history entries from persistent session", len(self.history))
                return True
        except Exception as e:
            logger.debug("Failed to load history: %s", e)
        return False

    @staticmethod
    def _history_file_path():
        from memory.profile_scope import current_memory_scope

        scope = current_memory_scope()
        if not scope.memory_enabled or not scope.profile_id:
            return None
        if scope.profile_id == "default":
            return config.ROAMING_DIR / "sessions" / "current_history.json"
        import hashlib

        suffix = hashlib.sha256(scope.profile_id.encode("utf-8")).hexdigest()[:24]
        return config.ROAMING_DIR / "sessions" / "profiles" / f"{suffix}.json"

    def _compact_history(self) -> None:
        """Compress old history only at one context-engine boundary."""
        from orchestrator.context_engine import DefaultContextEngine
        if not isinstance(self._context_engine, DefaultContextEngine):
            self.history = self._context_engine.compress(
                self.history, self.llm, config.MAX_HISTORY
            )
            return

        if len(self.history) < 12:
            return

        self.history = self._context_engine.compress(
            self.history, self.llm, config.MAX_HISTORY
        )

    def _trigger_background_memory_update(self, user_text: str, assistant_text: str):
        """Spawns a background thread to organize and persist memory updates."""

        # ── Smarter skip: tool commands and non-conversational requests ──
        _skip_memory = {"hi", "hello", "hey", "thanks", "thank you", "ok", "okay",
                         "done", "yes", "no", "sure", "bye", "goodbye", "stop",
                         "cancel", "never mind", "abort"}
        text_lower = user_text.lower().strip()
        if not user_text or not assistant_text or len(user_text) < 10 or \
           text_lower in _skip_memory or text_lower.rstrip(".!?").strip() in _skip_memory:
            return

        # ── Debounce: skip if a memory update ran in the last 30s ──
        now = time.monotonic()
        if hasattr(self, "_last_memory_update") and self._last_memory_update and (now - self._last_memory_update) < 30.0:
            logger.debug("Skipping memory organizer — debounced (last run %.1fs ago)", now - self._last_memory_update)
            return
        if not hasattr(self, "_last_memory_update"):
            self._last_memory_update = 0.0

        # ── Check for user corrections to automatically learn behavioral rules ──
        if len(self.history) >= 3 and self.history[-3]["role"] == "assistant":
            prev_assistant_text = self.history[-3]["content"]

            # Heuristics: user criticizes/asks why or the assistant apologizes/corrects
            user_lower = user_text.lower()
            assistant_lower = assistant_text.lower()

            apology_keywords = ["apologize", "apologies", "sorry", "my mistake", "my bad", "slip on my part", "you're absolutely right"]
            user_keywords = ["wrong", "incorrect", "error", "mistake", "why did you", "why you said", "not ", "don't", "should be", "actually", "why did", "why you"]

            has_apology = any(kw in assistant_lower for kw in apology_keywords)
            has_user_correction = any(kw in user_lower for kw in user_keywords) or (user_lower.endswith("?") and any(kw in user_lower for kw in ["morning", "afternoon", "evening", "said", "did"]))

            if has_apology or has_user_correction:
                def _run_correction():
                    try:
                        from memory.agent_memory import process_correction
                        logger.info("Automatic correction detected. Processing evolution rules for 'agent'...")
                        process_correction("agent", prev_assistant_text, user_text)
                    except Exception as e:
                        logger.debug("Automatic correction extraction failed: %s", e)
                import threading
                import contextvars

                threading.Thread(
                    target=contextvars.copy_context().run,
                    args=(_run_correction,),
                    daemon=True,
                    name="auto_correction",
                ).start()

        try:
            import threading
            import contextvars

            from orchestrator.memory_agent import run_memory_agent
            self._memory_thread = threading.Thread(
                target=contextvars.copy_context().run,
                args=(run_memory_agent, user_text, assistant_text),
                daemon=True
            )
            self._memory_thread.start()
            self._last_memory_update = now

            # Record Agent's interaction for evolution memory
            threading.Thread(
                target=contextvars.copy_context().run,
                args=(self._record_agent_interaction, user_text),
                daemon=True,
            ).start()

            # Also trigger agent memory consolidation — moved from "every response"
            # to a lazy check inside the spawned thread to avoid spawning extra threads
            threading.Thread(
                target=contextvars.copy_context().run,
                args=(self._trigger_agent_consolidation,),
                daemon=True,
            ).start()
        except Exception as e:
            logger.error("Failed to spawn background memory thread: %s", e)

    def _record_agent_interaction(self, user_text: str):
        """Record Agent's interaction in evolution memory for learning patterns."""
        try:
            from memory.agent_memory import record_interaction
            record_interaction("agent", user_text, [], "completed")
        except Exception:
            pass

    def _trigger_agent_consolidation(self):
        """Periodic agent memory consolidation — runs in background thread."""
        try:
            from memory.agent_memory import _load, consolidate
            memory = _load()
            if not memory:
                return
            total_interactions = sum(
                len(a.get("interactions", []))
                for a in memory.values()
            )
            # Consolidate every 50 total interactions across all agents
            if total_interactions > 0 and total_interactions % 50 == 0:
                logger.info("Triggering agent memory consolidation (%d interactions)", total_interactions)
                consolidate()
        except Exception as e:
            logger.debug("Agent consolidation skipped: %s", e)

    def wait_for_memory(self):
        """Wait for the active background memory thread to complete."""
        thread = getattr(self, "_memory_thread", None)
        if thread and thread.is_alive():
            logger.info("Waiting for background memory organizer thread to complete...")
            thread.join()

    def reset_conversation(self):
        """Clear conversation history and log session cost summary."""
        from orchestrator.token_tracker import get_tracker
        tracker = get_tracker()
        summary = tracker.format_summary()
        if "No LLM calls" not in summary:
            logger.info("Session ended. %s", summary)
        tracker.reset_session()
        self.history = []
        logger.info("Conversation reset.")


# Backward-compatible re-exports. New code may import these symbols directly
# from the focused llm_client and tool_executor modules.
from orchestrator.llm_client import (  # noqa: E402
    LLMClient,
    RequestBudget,
    _LLMResponse,
    _is_llm_error,
    _parse_tool_args,
)
from orchestrator.tool_executor import ToolExecutor  # noqa: E402



