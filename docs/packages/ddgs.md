# `ddgs` (>=9.16.0)

> DuckDuckGo Search client (`DDGS`) for web, news, and image search.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=9.16.0` |
| **Installed Version** | `9.16.1` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (2)** | `actions/web_search.py`; `orchestrator/proactive_engine.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ddgs.DDGS` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/web_search.py`, `orchestrator/proactive_engine.py` |

## Public Functions, Classes & Variables

### `ddgs`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class DDGS`** | `class` · Init: `(*args: Any, **kwargs: Any) -> 'DDGS'` · Attrs: `books`, `extract`, `images`, `news`, `text`, `threads`, `videos` · Methods: `books(self, query: str, **kwargs: Any) -> list[dict[str, typing.Any]]`, `extract(self, url: str, fmt: str = 'text_markdown') -> dict[str, str \| bytes]`, `images(self, query: str, **kwargs: Any) -> list[dict[str, typing.Any]]`, `news(self, query: str, **kwargs: Any) -> list[dict[str, typing.Any]]`, `text(self, query: str, **kwargs: Any) -> list[dict[str, typing.Any]]`, `videos(self, query: str, **kwargs: Any) -> list[dict[str, typing.Any]]`<br>Proxy class for lazy-loading the real DDGS implementation. |
