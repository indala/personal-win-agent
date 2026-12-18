"""Dynamic profile-driven agent — instantiates runtime agents from JSON profiles."""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any

from agents.base_agent import BaseAgent, is_stateless_agent_mode, is_stateless_cancelled

if TYPE_CHECKING:
    from orchestrator.core import LLMClient, ToolExecutor

logger = logging.getLogger(__name__)


class DynamicProfileAgent(BaseAgent):
    """Runtime agent configured from a JSON profile (role, instruction, tips, allowed_tools)."""

    max_rounds: int = 8

    def __init__(self, profile: dict[str, Any], capabilities=None) -> None:
        self.profile = dict(profile)
        if capabilities is None:
            if profile.get("agent_type") == "mcp_stateless":
                from agents.factory import MCP_STATELESS_CAPABILITIES
                capabilities = MCP_STATELESS_CAPABILITIES
            else:
                from agents.factory import PERSISTENT_CAPABILITIES
                capabilities = PERSISTENT_CAPABILITIES
        self.capabilities = capabilities
        self.name = str(profile["name"])
        role = str(profile.get("role") or self.name)
        instr = str(profile.get("instruction") or "")
        self.description = f"{role}: {instr}" if instr else role
        allowed = profile.get("allowed_tools")
        self._explicit_tools: list[str] | None = list(allowed) if isinstance(allowed, list) else None
        self.allow_all_tools = False

    def select_schemas(self, query: str = "") -> list[dict]:
        """Select schemas honoring None (inherit), [] (none), or explicit list."""
        if not getattr(self.capabilities, "allow_mcp_tools", True):
            stateless = True
        else:
            stateless = is_stateless_agent_mode()
        if self._explicit_tools is not None:
            if len(self._explicit_tools) == 0:
                return []
            from orchestrator.tool_orchestrator import select_tool_schemas

            return select_tool_schemas(
                query=query,
                allowlist=self._explicit_tools,
                include_mcp=False if stateless else None,
            )
        if not getattr(self.capabilities, "allow_mcp_tools", True):
            from orchestrator.tool_orchestrator import select_tool_schemas
            return select_tool_schemas(query=query, include_mcp=False)
        return super().select_schemas(query)

    def run(self, query: str, llm: LLMClient, executor: ToolExecutor) -> str:
        schemas = self.select_schemas(query)
        tips = self.profile.get("tips") or []
        tips_block = "\n".join(f"- {t}" for t in tips) if tips else "(none)"
        system_msg = (
            f"You are {self.profile.get('role') or self.name}.\n"
            f"Instructions: {self.profile.get('instruction') or ''}\n"
            f"Tips:\n{tips_block}"
        )
        can_use_memory = (
            getattr(self.capabilities, "memory", True)
            and getattr(self.capabilities, "evolution", True)
            and not is_stateless_agent_mode()
        )
        if can_use_memory:
            agent_ctx = self._load_agent_memory(query)
            if agent_ctx:
                system_msg += f"\n\n{agent_ctx}"

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": query},
        ]
        tools_used: list[str] = []

        for _ in range(self.max_rounds):
            if is_stateless_cancelled():
                return "Agent execution cancelled by timeout."
            resp = llm.chat(messages, tools=schemas or None, reason=f"dynamic_agent_{self.name}")
            if resp is None:
                return "No response from LLM."
            content = getattr(resp, "content", None) or ""
            tool_calls = getattr(resp, "tool_calls", None) or []
            if not tool_calls:
                if (
                    getattr(self.capabilities, "evolution", True)
                    and not is_stateless_agent_mode()
                ):
                    self._record_outcome(query, tools_used, "completed")
                return content

            messages.append({"role": "assistant", "content": content, "tool_calls": tool_calls})
            for tc in tool_calls:
                if is_stateless_cancelled():
                    return "Agent execution cancelled by timeout."
                fn = tc.get("function", {}) if isinstance(tc, dict) else tc.function
                tname = fn.get("name", "") if isinstance(fn, dict) else fn.name
                raw_args = fn.get("arguments", "{}") if isinstance(fn, dict) else fn.arguments
                targs = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
                tc_id = tc.get("id", "") if isinstance(tc, dict) else tc.id
                result = executor.execute(tname, targs)
                tools_used.append(tname)
                messages.append({"role": "tool", "tool_call_id": tc_id, "content": str(result)})

        return "Reached maximum reasoning rounds without a final response."
