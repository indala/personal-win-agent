from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agents.registry import AgentDefinition


@dataclass(frozen=True)
class AgentCapabilities:
    memory: bool
    evolution: bool
    persistent_context: bool
    allow_mcp_tools: bool


PERSISTENT_CAPABILITIES = AgentCapabilities(
    memory=True,
    evolution=True,
    persistent_context=True,
    allow_mcp_tools=True,
)
MCP_STATELESS_CAPABILITIES = AgentCapabilities(
    memory=False,
    evolution=False,
    persistent_context=False,
    allow_mcp_tools=False,
)


class AgentFactory:
    @staticmethod
    def create(definition: AgentDefinition) -> Any:
        if definition.agent_type == "persistent":
            capabilities = PERSISTENT_CAPABILITIES
        elif definition.agent_type == "mcp_stateless":
            capabilities = MCP_STATELESS_CAPABILITIES
        else:
            raise ValueError(f"unsupported agent type: {definition.agent_type}")

        from agents.dynamic_agent import DynamicProfileAgent

        profile = {
            "name": definition.name,
            "role": definition.role,
            "instruction": definition.instructions,
            "tips": definition.tips,
            "allowed_tools": definition.allowed_tools,
            "agent_type": definition.agent_type,
        }
        return DynamicProfileAgent(profile, capabilities=capabilities)
