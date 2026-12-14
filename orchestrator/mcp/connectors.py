"""
Pre-configured MCP Client Connectors — Built-in MCP server definitions.

Provides the built-in ``mws`` (mcp-win-stdio) connector suggestion; additional
external MCP servers are configured by the user in Settings -> MCP Servers.
"""

import json
import logging
from dataclasses import dataclass, field

import config

logger = logging.getLogger(__name__)


@dataclass
class MCPServerConfig:
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    enabled: bool = True


# Built-in server presets (empty — users configure external MCP servers via Settings -> MCP Servers)
STANDARD_MCP_SERVERS: dict[str, MCPServerConfig] = {}


class MCPConnectorRegistry:
    """Single config owner for managing and discovering external MCP connectors."""

    def __init__(self):
        self._servers: dict[str, MCPServerConfig] = dict(STANDARD_MCP_SERVERS)
        self._load_custom_configs()

    def _apply_raw_entries(self, raw: object, *, source_name: str) -> int:
        """Normalize list-of-dicts or dict-of-dicts server configs into ``self._servers``."""
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw:
                return 0
            raw = json.loads(raw)

        count = 0
        if isinstance(raw, list):
            for idx, cfg in enumerate(raw):
                if not isinstance(cfg, dict):
                    logger.warning("Skipping non-mapping %s[%d]", source_name, idx)
                    continue
                name = str(cfg.get("name", "")).strip() or f"server_{idx}"
                self._servers[name] = MCPServerConfig(
                    name=name,
                    command=str(cfg.get("command", "npx")),
                    args=list(cfg.get("args", [])),
                    env=dict(cfg.get("env", {})),
                    cwd=cfg.get("cwd"),
                    enabled=bool(cfg.get("enabled", True)),
                )
                count += 1
        elif isinstance(raw, dict):
            for name, cfg in raw.items():
                if not isinstance(cfg, dict):
                    logger.warning("Skipping non-mapping %s['%s']", source_name, name)
                    continue
                self._servers[str(name)] = MCPServerConfig(
                    name=str(name),
                    command=str(cfg.get("command", "npx")),
                    args=list(cfg.get("args", [])),
                    env=dict(cfg.get("env", {})),
                    cwd=cfg.get("cwd"),
                    enabled=bool(cfg.get("enabled", True)),
                )
                count += 1
        elif raw:
            logger.warning("Unsupported %s type: %s", source_name, type(raw).__name__)
        return count

    def _load_custom_configs(self):
        """Load user-defined MCP server configs from consolidated ``config.MCP_SERVERS``.

        Falls back to deprecated ``config.MCP_SERVERS_JSON`` when present.
        """
        legacy_json = getattr(config, "MCP_SERVERS_JSON", "")
        if legacy_json:
            logger.warning(
                "config.MCP_SERVERS_JSON is deprecated; migrate entries to config.MCP_SERVERS"
            )
            try:
                loaded = self._apply_raw_entries(legacy_json, source_name="MCP_SERVERS_JSON")
                if loaded:
                    logger.info("Loaded %d legacy MCP_SERVERS_JSON configs", loaded)
            except Exception as e:
                logger.warning("Failed to parse MCP_SERVERS_JSON: %s", e)

        primary = getattr(config, "MCP_SERVERS", None)
        if primary:
            try:
                loaded = self._apply_raw_entries(primary, source_name="MCP_SERVERS")
                if loaded:
                    logger.info("Loaded %d custom MCP_SERVERS configs", loaded)
            except Exception as e:
                logger.warning("Failed to parse MCP_SERVERS: %s", e)

    def get_active_servers(self) -> list[MCPServerConfig]:
        """Return list of enabled MCP server configurations."""
        return [cfg for cfg in self._servers.values() if cfg.enabled]

    def register_server(self, config: MCPServerConfig):
        """Register a new MCP server connector at runtime."""
        self._servers[config.name] = config

    def list_all_servers(self) -> list[dict]:
        """List summary of registered MCP server configurations."""
        return [
            {
                "name": cfg.name,
                "command": cfg.command,
                "args": cfg.args,
                "enabled": cfg.enabled,
            }
            for cfg in self._servers.values()
        ]
