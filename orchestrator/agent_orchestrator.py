"""
Agent Orchestrator — routes incoming requests to the best agent.

Uses intent detection (can_handle) to find the highest-confidence
agent for a given query. Now uses evolved confidence (memory-adjusted)
so agents improve routing decisions over time.

Task 13: Parallel agent evaluation with concurrency limiter
Task 14: Routing cache with SHA-256 keying for result memoization

Falls back to the default LLM loop if no agent exceeds the threshold.
"""

import concurrent.futures
import hashlib
import logging
import os
import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from orchestrator.core import LLMClient, ToolExecutor

logger = logging.getLogger(__name__)

_CONFIDENCE_THRESHOLD = 0.35
_agents_discovered = False

# Task 13: Concurrency limiter for parallel agent evaluation
# Bounded by min(len(agents), ROUTING_MAX_CONCURRENT, cpu_count, 8)
_ROUTING_MAX_CONCURRENT = min(3, os.cpu_count() or 1, 8)

# Task 14: Routing cache (namespace: "routing", key: sha256(query + version))
_routing_cache_enabled = True


def ensure_discovered():
    global _agents_discovered
    if not _agents_discovered:
        from agents import discover_agents
        discover_agents()
        _agents_discovered = True


def _get_routing_cache_key(query: str) -> str:
    """Generate SHA-256 cache key for routing result (Task 14).

    Key includes query normalization, agent registry metadata, and profile versions.
    """
    from agents import _AGENT_REGISTRY

    # Normalize query: strip whitespace, lowercase
    normalized = query.strip().lower()

    registry_state = [
        (name, getattr(_AGENT_REGISTRY[name], "description", ""))
        for name in sorted(_AGENT_REGISTRY.keys())
    ]
    profile_versions: list[tuple[str, int]] = []
    try:
        from orchestrator.mcp_agent_profiles import list_profiles

        profile_versions = [
            (str(p.get("name", "")), int(p.get("version", 0)))
            for p in list_profiles()
        ]
    except Exception:
        pass

    # Include registry & profile versions so cache auto-invalidates on agent/profile changes
    registry_hash = hashlib.sha256(
        f"{registry_state}|{sorted(profile_versions)}".encode()
    ).hexdigest()[:12]

    # SHA-256 of normalized query + registry hash
    cache_input = f"{normalized}|{registry_hash}"
    return hashlib.sha256(cache_input.encode()).hexdigest()


def select_agent(query: str) -> tuple[str, float] | None:
    """Find the best agent for a query using evolved (memory-adjusted) confidence.

    Task 13: Parallel evaluation of all agents with concurrency limit.
    Task 14: Result cached with SHA-256 key, invalidated on registry changes.
    """
    ensure_discovered()
    from agents import _AGENT_REGISTRY
    from orchestrator.cache_manager import get_cache_manager

    # Task 14: Check routing cache
    if _routing_cache_enabled:
        cache = get_cache_manager()
        cache_key = _get_routing_cache_key(query)
        cached_result = cache.get("routing", cache_key)
        if cached_result is not None:
            logger.debug("Routing cache hit for query (key=%s)", cache_key[:8])
            return cached_result

    best_name = None
    best_score = 0.0

    # Task 13: Parallel agent evaluation with concurrency limiter
    def _evaluate_agent(agent_item):
        """Evaluate a single agent's confidence."""
        name, agent = agent_item
        try:
            # Use evolved confidence that includes memory-based adjustments
            score = agent.can_handle_evolved(query)
            return name, score
        except Exception as e:
            logger.debug("Agent %s.can_handle_evolved failed: %s", name, e)
            return name, 0.0

    # Parallel evaluation bounded by concurrency limiter
    max_workers = min(len(_AGENT_REGISTRY), _ROUTING_MAX_CONCURRENT)
    if max_workers > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(_evaluate_agent, _AGENT_REGISTRY.items()))
            for name, score in results:
                if score > best_score:
                    best_score = score
                    best_name = name
    else:
        # Single agent or single-threaded fallback
        for name, agent in _AGENT_REGISTRY.items():
            _, score = _evaluate_agent((name, agent))
            if score > best_score:
                best_score = score
                best_name = name

    result = None
    if best_name and best_score >= _CONFIDENCE_THRESHOLD:
        result = (best_name, best_score)
        logger.info(
            "Agent routing: '%s' → %s (evolved confidence=%.2f, parallel eval)",
            query, best_name, best_score,
        )
    else:
        logger.info(
            "No agent matched query (best=%.2f, threshold=%.2f, parallel eval)",
            best_score, _CONFIDENCE_THRESHOLD,
        )

    # Task 14: Cache the result
    if _routing_cache_enabled and result is not None:
        cache = get_cache_manager()
        cache_key = _get_routing_cache_key(query)
        cache.set("routing", cache_key, result, ttl_seconds=3600)  # 1-hour TTL

    return result


def route_to_agent(
    query: str, _llm: LLMClient, executor: ToolExecutor
) -> tuple[str | None, str | None]:
    """
    Route query to the best agent.

    Creates a per-agent LLM client (with the agent's assigned model)
    rather than reusing the caller's LLM client.

    Returns (agent_name, response).
    - agent_name: the agent that handled it (None if no agent matched)
    - response: the agent's response (None if no agent matched)
    """
    from orchestrator.agent_models import create_agent_llm

    selected = select_agent(query)
    if selected is None:
        return None, None

    agent_name, _ = selected
    from agents import _AGENT_REGISTRY

    agent = _AGENT_REGISTRY[agent_name]
    logger.info("Routing '%s' → agent '%s'", query, agent_name)

    try:
        # Create an LLM client tailored to this agent and query
        agent_llm = create_agent_llm(agent_name, query=query)
        response = agent.run(query=query, llm=agent_llm, executor=executor)
        return agent_name, response
    except Exception as e:
        logger.error("Agent '%s' execution failed: %s", agent_name, e)
        return agent_name, None


# Agents safe for stateless MCP exposure (excludes librarian, manager, tool_manager)
STATELESS_MCP_AGENTS: frozenset[str] = frozenset({
    "researcher",
    "coding",
    "browser",
    "desktop",
    "executor",
})


def list_stateless_agents() -> list[dict]:
    """Return metadata for built-in stateless agents and client-created MCP agent profiles."""
    ensure_discovered()
    from agents import _AGENT_REGISTRY
    from orchestrator.mcp_agent_profiles import list_profiles

    items: list[dict] = []
    for name in sorted(STATELESS_MCP_AGENTS):
        agent = _AGENT_REGISTRY.get(name)
        if agent is None:
            continue
        items.append({
            "name": name,
            "kind": "builtin",
            "description": str(getattr(agent, "description", "") or f"Raphael {name} agent"),
        })

    for prof in list_profiles():
        items.append({
            "name": prof["name"],
            "kind": "profile",
            "base_agent": prof.get("base_agent", "executor"),
            "role": prof.get("role", ""),
            "description": prof.get("instruction", ""),
            "tips": prof.get("tips", []),
            "version": prof.get("version", 1),
        })
    return items


def run_agent_stateless(
    agent_name: str,
    query: str,
    *,
    use_cache: bool = False,
    read_only: bool = False,
    cancel_event: threading.Event | None = None,
) -> str:
    """Run a built-in or client-profiled Raphael agent in stateless, memory-free mode."""
    ensure_discovered()
    name = (agent_name or "").strip().lower()

    from orchestrator.mcp_agent_profiles import get_profile

    profile = get_profile(name)
    if profile is not None:
        base_name = str(profile.get("base_agent") or "executor").strip().lower()
        if base_name not in STATELESS_MCP_AGENTS:
            raise ValueError(
                f"Profile '{name}' references disallowed base_agent '{base_name}'."
            )
        profile_version = int(profile.get("version", 1))
        tips_block = (
            "\n".join(f"- {t}" for t in profile.get("tips", []))
            if profile.get("tips")
            else "(none)"
        )
        effective_query = (
            f"[Agent Profile: {name}]\n"
            f"Role: {profile.get('role', '')}\n"
            f"Instructions: {profile.get('instruction', '')}\n"
            f"Tips:\n{tips_block}\n\n"
            f"Task:\n{query}"
        )
        # Distinguish None (inherit) vs [] (no tools) vs [...] (explicit allowlist)
        raw_allowed = profile.get("allowed_tools")
        allowed_override: set[str] | None = (
            set(raw_allowed) if isinstance(raw_allowed, list) else None
        )
    elif name in STATELESS_MCP_AGENTS:
        base_name = name
        profile_version = 0
        effective_query = query
        allowed_override = None
    else:
        raise ValueError(
            f"Agent '{agent_name}' is not available in stateless MCP mode. "
            f"Available built-ins: {sorted(STATELESS_MCP_AGENTS)}"
        )

    from orchestrator.cache_manager import get_cache_manager

    cache = get_cache_manager()
    cache_key = hashlib.sha256(
        f"{name}:{profile_version}:{int(read_only)}:{query}".encode()
    ).hexdigest()[:24]
    if use_cache:
        cached = cache.get("mcp_agent", cache_key)
        if cached is not None:
            logger.debug("MCP agent cache HIT: %s (v%d)", name, profile_version)
            return str(cached)

    from agents import _AGENT_REGISTRY
    from agents.base_agent import (
        is_stateless_tool_blocked,
        stateless_agent_mode,
    )
    from orchestrator.agent_models import create_agent_llm
    from orchestrator.core import ToolExecutor
    from orchestrator.policy import RISK_READ, get_tool_risk_tier
    from orchestrator.tools import get_tool_registrations

    agent = _AGENT_REGISTRY.get(base_name)
    if agent is None:
        raise ValueError(f"Agent '{base_name}' is not registered.")

    regs = get_tool_registrations()
    executor = ToolExecutor(confirmation_provider=None)
    filtered_map: dict = {}
    for tname, fn in executor.tool_map.items():
        reg = regs.get(tname)
        src = str(getattr(reg, "source", "") or "") if reg is not None else ""
        if is_stateless_tool_blocked(tname, src):
            continue
        if allowed_override is not None and tname not in allowed_override:
            continue
        if read_only and get_tool_risk_tier(tname, tool_kind=getattr(reg, "kind", None)) != RISK_READ:
            continue
        filtered_map[tname] = fn
    executor.tool_map = filtered_map
    agent_llm = create_agent_llm(base_name, query=effective_query)

    with stateless_agent_mode(read_only=read_only, cancel_event=cancel_event):
        result = agent.run(query=effective_query, llm=agent_llm, executor=executor)
    out = str(result) if result is not None else ""
    if use_cache and out and not (cancel_event and cancel_event.is_set()):
        cache.set("mcp_agent", cache_key, out, ttl_seconds=300)
    return out


def process_correction_for_agent(
    agent_name: str, original_query: str, correction_text: str
):
    """
    Process user correction for the last-used agent.
    Must be called when a follow-up user message is a correction.
    """
    logger.info("Processing correction for agent '%s'", agent_name)
    from agents import _AGENT_REGISTRY
    agent = _AGENT_REGISTRY.get(agent_name)
    if agent is None:
        return
    agent._apply_correction(original_query, correction_text)
