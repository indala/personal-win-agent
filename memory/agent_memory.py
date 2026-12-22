"""
Agent Evolution Memory — lets agents learn, adapt, and improve over time.

Each agent has a persistent namespace storing:
- corrections: user corrections extracted into behavioral rules
- interactions: log of queries handled, tools used, outcomes
- rules: derived behavioral guidelines that evolve with use

All read/write operations are LLM-powered so the system evolves
its understanding without hardcoded schema changes.

Data flow:
  Before execution: get_context() → inject learned rules into agent prompt
  After execution:  record_interaction() → log what happened
  On correction:    process_correction() → extract rule from user feedback
  Background:       consolidate() → merge/clean/prune rules
"""

import json
import logging
import re
import threading
import time as _time
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

import config
from memory.profile_scope import resolve_profile_id

AGENT_MEMORY_PATH = config.ROAMING_DIR / "memory" / "agent_evolution.json"

_MAX_INTERACTIONS = 50  # ring buffer per agent
_CONSOLIDATION_THRESHOLD = 30  # auto-consolidate after this many NEW interactions per agent
_CONSOLIDATION_COOLDOWN_SECONDS = 600.0  # minimum 10 minutes between consolidation runs
_consolidation_lock = threading.Lock()
_last_consolidation_time: float = 0.0
_io_lock = threading.RLock()
_context_cache: dict[tuple[str, str, str, int], tuple[float, str]] = {}
_CONTEXT_CACHE_TTL_SECONDS = 30.0
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "did", "do",
    "does", "for", "from", "had", "has", "have", "in", "is", "it", "its", "me",
    "of", "on", "or", "our", "please", "that", "the", "their", "then", "there",
    "these", "this", "to", "was", "we", "were", "what", "when", "where", "which",
    "with", "you", "your",
}


def _memory_path(profile_id: str | None = None) -> Path:
    scope_id = resolve_profile_id(profile_id)
    if scope_id == "default":
        return AGENT_MEMORY_PATH
    import hashlib

    suffix = hashlib.sha256(scope_id.encode("utf-8")).hexdigest()[:24]
    return AGENT_MEMORY_PATH.parent / "agent_evolution" / f"{suffix}.json"


# ──────────────────────────────────────────────
#  Internal helpers
# ──────────────────────────────────────────────


def _load() -> dict:
    """Load agent memory from disk. Returns empty dict on error."""
    path = _memory_path()
    with _io_lock:
        if not path.exists():
            return {}
        try:
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                return {}
            return json.loads(text)  # type: ignore[no-any-return]
        except Exception as e:
            logger.warning("Could not parse agent memory JSON (%s) — initializing empty memory structure", e)
            return {}


def _save(data: dict):
    """Atomically save agent memory to disk."""
    path = _memory_path()
    with _io_lock:
        global _context_cache
        _context_cache = {}
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp_path.replace(path)


def _ensure_agent(memory: dict, agent_name: str) -> dict:
    """Ensure an agent namespace exists with default structure."""
    if agent_name not in memory:
        memory[agent_name] = {
            "interactions": [],
            "corrections": [],
            "rules": [],
            "last_consolidated_count": 0,
            "total_interactions": 0,
        }
    ns = memory[agent_name]
    ns.setdefault("interactions", [])
    ns.setdefault("corrections", [])
    ns.setdefault("rules", [])
    ns.setdefault("last_consolidated_count", 0)
    ns.setdefault(
        "total_interactions",
        len(ns.get("interactions", [])),
    )
    return ns  # type: ignore[no-any-return]


def _call_llm(system_prompt: str, reason: str = "agent_evolution") -> str:
    """Stateless LLM call — pure text, no tools, fresh client."""
    try:
        from orchestrator.core import LLMClient
        client = LLMClient()
        messages = [{"role": "system", "content": system_prompt}]
        resp = client.chat(messages, reason=reason)
        if resp and resp.content:  # type: ignore[attr-defined]
            return resp.content.strip()  # type: ignore[attr-defined,no-any-return]
    except Exception as e:
        logger.debug("Agent memory LLM call failed: %s", e)
    return ""


def _extract_json(text: str):
    """Strip markdown fences and extract JSON from LLM output."""
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


# ──────────────────────────────────────────────
#  Public API
# ──────────────────────────────────────────────


def get_context(agent_name: str, query: str) -> str:
    """Select relevant evolved context locally without an LLM call."""
    scope_id = resolve_profile_id()
    path = _memory_path(scope_id)
    now = _time.monotonic()
    mtime = (
        path.stat().st_mtime_ns
        if path.exists()
        else 0
    )
    normalized_query = " ".join(
        re.findall(r"[a-z0-9]+", str(query or "").lower())
    )
    cache_key = (scope_id, agent_name, normalized_query, mtime)
    cached = _context_cache.get(cache_key)
    if cached and cached[0] > now:
        return cached[1]

    memory = _load()
    agent_data = _ensure_agent(memory, agent_name)
    corrections = agent_data.get("corrections", []) or []
    rules = agent_data.get("rules", []) or []

    if not corrections and not rules:
        _context_cache[cache_key] = (now + _CONTEXT_CACHE_TTL_SECONDS, "")
        return ""

    def item_text(item: object) -> str:
        if isinstance(item, str):
            return item.strip()
        if isinstance(item, dict):
            for key in ("text", "rule", "correction", "content", "instruction"):
                value = item.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
            return json.dumps(item, ensure_ascii=False)
        return str(item).strip()

    def item_tokens(item: object) -> set[str]:
        text = item_text(item).lower()
        return {
            token
            for token in re.findall(r"[a-z0-9]+", text)
            if token not in _STOPWORDS
        }

    def is_active(item: object) -> bool:
        return not (
            isinstance(item, dict)
            and item.get("active", True) is False
        )

    active_rules = [item for item in rules if is_active(item)]
    active_corrections = [item for item in corrections if is_active(item)]
    if not active_rules and not active_corrections:
        _context_cache[cache_key] = (now + _CONTEXT_CACHE_TTL_SECONDS, "")
        return ""

    query_tokens = set(
        token
        for token in re.findall(r"[a-z0-9]+", normalized_query)
        if token not in _STOPWORDS
    )

    selected: list[str] = []
    if not query_tokens:
        selected = [item_text(item) for item in active_rules[-5:][::-1] if item_text(item)]
    else:
        scored_rules: list[tuple[int, str]] = []
        for item in active_rules:
            text = item_text(item)
            overlap = len(query_tokens & item_tokens(item))
            if overlap:
                scored_rules.append((overlap, text))
        scored_rules.sort(key=lambda pair: pair[0], reverse=True)

        scored_corrections: list[tuple[int, str]] = []
        for item in active_corrections:
            text = item_text(item)
            overlap = len(query_tokens & item_tokens(item))
            if overlap:
                scored_corrections.append((overlap, text))
        scored_corrections.sort(key=lambda pair: pair[0], reverse=True)

        # Always include only high-quality rule matches, then most recent corrections.
        for _score, text in scored_rules[:5]:
            if text not in selected:
                selected.append(text)
        for _score, text in scored_corrections[:5]:
            if text not in selected:
                selected.append(text)

        if not selected:
            selected = [
                item_text(item)
                for item in active_rules[-3:]
                if item_text(item)
            ]

    selected = [text for text in selected if text][:8]
    if not selected:
        _context_cache[cache_key] = (now + _CONTEXT_CACHE_TTL_SECONDS, "")
        return ""

    result = (
        f"[Agent Evolution Memory — learned behavior for '{agent_name}']\n"
        + "\n".join(f"- {text}" for text in selected)
        + "\n"
    )
    _context_cache[cache_key] = (now + _CONTEXT_CACHE_TTL_SECONDS, result)
    return result


def maybe_consolidate():
    """Check if any agent has exceeded the interaction threshold and trigger consolidation.

    Runs consolidation in a background thread to avoid blocking the caller.
    Uses a lock to prevent concurrent consolidation passes and enforces cooldown.
    """
    global _last_consolidation_time
    now = _time.monotonic()
    if _last_consolidation_time > 0 and (now - _last_consolidation_time) < _CONSOLIDATION_COOLDOWN_SECONDS:
        return

    if not _consolidation_lock.acquire(blocking=False):
        return  # already consolidating

    def _run():
        try:
            memory = _load()
            if not memory:
                return
            needs_consolidation = False
            for agent_name, agent_data in memory.items():
                interactions = agent_data.get("interactions", [])
                total = int(agent_data.get("total_interactions", len(interactions)))
                last_count = int(agent_data.get("last_consolidated_count", 0))
                if last_count > total:
                    agent_data["last_consolidated_count"] = total
                    last_count = total
                if total - last_count >= _CONSOLIDATION_THRESHOLD:
                    needs_consolidation = True
                    break
            if needs_consolidation:
                logger.info("Auto-consolidation triggered (threshold=%d new interactions)", _CONSOLIDATION_THRESHOLD)
                consolidate()
        except Exception as e:
            logger.debug("Auto-consolidation check failed: %s", e)
        finally:
            _consolidation_lock.release()

    thread = threading.Thread(target=_run, daemon=True, name="agent-memory-consolidate")
    thread.start()


def record_interaction(
    agent_name: str,
    query: str,
    tools_used: list[str],
    outcome: str = "completed",
):
    """Log an agent interaction for pattern learning."""
    with _io_lock:
        memory = _load()
        agent_data = _ensure_agent(memory, agent_name)
        interactions = agent_data["interactions"]

        interactions.append({
            "query": query[:200],
            "tools_used": tools_used,
            "outcome": outcome,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

        agent_data["total_interactions"] = int(
            agent_data.get("total_interactions", len(interactions) - 1)
        ) + 1

        # Ring buffer — keep most recent
        if len(interactions) > _MAX_INTERACTIONS:
            interactions[:] = interactions[-_MAX_INTERACTIONS:]

        _save(memory)
    logger.debug("Recorded interaction for '%s': %s", agent_name, outcome)

    # Auto-consolidate if interaction count is high enough
    maybe_consolidate()


def process_correction(agent_name: str, original_query: str, correction_text: str):
    """
    Process a user correction into a behavioral rule.

    Uses LLM to understand the correction and extract
    a specific rule the agent should follow in the future.
    """
    prompt = (
        f"You are the Evolution Engine for the '{agent_name}' agent.\n\n"
        f"The user's original query was: '{original_query}'\n"
        f"The user is now correcting or teaching: '{correction_text}'\n\n"
        "Extract a specific behavioral rule the agent should follow in the future.\n"
        "Output a JSON object with exactly these fields:\n"
        '{"rule": "<specific instruction for the agent>", '
        '"condition": "<when this applies — query pattern>", '
        '"source": "correction"}\n\n'
        'If the correction is NOT about agent behavior, output: null\n'
        "Output ONLY valid JSON, no explanation."
    )

    result = _call_llm(prompt, reason="process_correction")
    if not result:
        return

    try:
        text = _extract_json(result)
        rule_data = json.loads(text)
        if rule_data is None:
            return

        with _io_lock:
            memory = _load()
            agent_data = _ensure_agent(memory, agent_name)

            # Append the correction
            agent_data["corrections"].append({
                "query": original_query[:200],
                "correction": correction_text[:500],
                "rule": rule_data.get("rule", ""),
                "condition": rule_data.get("condition", ""),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })

            # Add the extracted rule
            agent_data["rules"].append({
                "rule": rule_data.get("rule", ""),
                "condition": rule_data.get("condition", ""),
                "source": "correction",
            })

            _save(memory)
        logger.info(
            "Agent '%s' learned rule from correction: %s",
            agent_name, rule_data.get("rule", ""),
        )
    except Exception as e:
        logger.error("Failed to process correction for '%s': %s", agent_name, e)


def get_confidence_adjustment(agent_name: str, query: str) -> float:
    """
    Returns a confidence adjustment (-0.3 to +0.3) based on past experience.

    Positive means the agent has succeeded on similar queries before.
    Negative means corrections or failures suggest lower confidence.
    """
    memory = _load()
    agent_data = _ensure_agent(memory, agent_name)
    rules = agent_data.get("rules", [])
    interactions = agent_data.get("interactions", [])

    if not rules and not interactions:
        return 0.0

    prompt = (
        f"You are the confidence adjuster for the '{agent_name}' agent.\n\n"
        f"Behavioral rules for this agent:\n{json.dumps(rules, indent=2)}\n\n"
        f"Recent interactions:\n{json.dumps(interactions[-10:], indent=2)}\n\n"
        f"Current query: '{query}'\n\n"
        "Should this agent's confidence be adjusted for this query?\n"
        "- Past success with similar queries: boost 0.1 to 0.3\n"
        "- Corrections suggest not handling this: reduce -0.3 to -0.1\n"
        "- No strong signal: 0.0\n"
        "Output ONLY a number between -0.3 and 0.3, e.g. '0.15' or '-0.2' or '0.0'"
    )

    result = _call_llm(prompt, reason="confidence_adjustment")
    if not result:
        return 0.0

    try:
        adj = float(result.strip())
        return max(-0.3, min(0.3, adj))
    except ValueError:
        return 0.0


def consolidate():
    """
    Background consolidation: review interactions, merge duplicate rules,
    prune outdated corrections, detect emerging patterns.
    """
    global _last_consolidation_time
    with _io_lock:
        _last_consolidation_time = _time.monotonic()

        memory = _load()
        if not memory:
            return

        for agent_name, agent_data in memory.items():
            rules = agent_data.get("rules", [])
            corrections = agent_data.get("corrections", [])
            interactions = agent_data.get("interactions", [])

            total_interactions = int(
                agent_data.get("total_interactions", len(interactions))
            )
            agent_data["total_interactions"] = total_interactions
            agent_data["last_consolidated_count"] = total_interactions
            agent_data["last_consolidated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

            if len(rules) < 3 and len(corrections) < 3:
                continue

            prompt = (
                f"You are the consolidation engine for the '{agent_name}' agent.\n\n"
                f"Current behavioral rules:\n{json.dumps(rules, indent=2)}\n\n"
                f"Correction history:\n{json.dumps(corrections, indent=2)}\n\n"
                f"Recent interactions:\n{json.dumps(interactions[-20:], indent=2)}\n\n"
                "Review and consolidate:\n"
                "1. Merge duplicate or overlapping rules\n"
                "2. Remove rules contradicted by newer corrections\n"
                "3. Identify any emerging patterns from interactions\n"
                "4. Keep rules concise and actionable\n\n"
                "Output a JSON array of consolidated rule objects. "
                'Each object must have: "rule", "condition", "source".\n'
                "Example: [{\"rule\": \"...\", \"condition\": \"...\", \"source\": \"correction\"}]\n"
                "If no rules remain, output: []\n"
                "Output ONLY the JSON array."
            )

            result = _call_llm(prompt, reason="consolidate")
            if not result:
                continue

            try:
                text = _extract_json(result)
                start = text.index("[")
                end = text.rindex("]") + 1
                consolidated = json.loads(text[start:end])
                if isinstance(consolidated, list):
                    agent_data["rules"] = consolidated
                    logger.info(
                        "Consolidated '%s' rules → %d rules",
                        agent_name, len(consolidated),
                    )
            except (ValueError, json.JSONDecodeError) as e:
                logger.debug("Consolidation parse failed for '%s': %s", agent_name, e)

        _save(memory)


def get_interaction_summary(agent_name: str) -> str:
    """Get a short summary of agent activity for monitoring/debugging."""
    memory = _load()
    agent_data = _ensure_agent(memory, agent_name)
    rules = agent_data.get("rules", [])
    interactions = agent_data.get("interactions", [])
    corrections = agent_data.get("corrections", [])

    return (
        f"Agent '{agent_name}': "
        f"{len(interactions)} interactions, "
        f"{len(corrections)} corrections, "
        f"{len(rules)} active rules"
    )


def delete_profile_evolution(profile_id: str) -> None:
    """Delete evolution state and cached context for an enrolled profile."""
    global _context_cache
    path = _memory_path(profile_id)
    with _io_lock:
        path.unlink(missing_ok=True)
        _context_cache = {
            key: value for key, value in _context_cache.items() if key[0] != profile_id
        }
