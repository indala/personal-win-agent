# `mistune` (>=3.3.0)

> Fast Markdown parser and HTML renderer for formatting assistant responses in the HUD.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=3.3.0` |
| **Installed Version** | `3.4.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (2)** | `ui/log_widget.py`; `ui/window_manager.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `mistune.create_markdown` | `symbol` · Used directly in `raphael`.<br>**Used in:** `ui/log_widget.py` |
| `mistune.html` | `symbol` · Used directly in `raphael`.<br>**Used in:** `ui/window_manager.py` |

## Public Functions, Classes & Variables

### `mistune`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class BaseRenderer`** | `class` · Init: `() -> None` · Attrs: `NAME`, `iter_tokens`, `register`, `render_token`, `render_tokens` · Methods: `iter_tokens(self, tokens: Iterable[Dict[str, Any]], state: mistune.core.BlockState) -> Iterable[str]`, `register(self, name: str, method: Callable[..., str]) -> None`, `render_token(self, token: Dict[str, Any], state: mistune.core.BlockState) -> str`, `render_tokens(self, tokens: Iterable[Dict[str, Any]], state: mistune.core.BlockState) -> str`<br>Public class. |
| **`class BlockParser`** | `class` · Init: `(block_quote_rules: List[str] \| None = None, list_rules: List[str] \| None = None, max_nested_level: int = 20)` · Attrs: `BLANK_LINE`, `BLOCK_HTML`, `DEFAULT_RULES`, `RAW_HTML`, `SPECIFICATION`, `compile_sc`, `extract_block_quote`, `insert_rule`, `parse`, `parse_atx_heading` · Methods: `compile_sc(self, rules: List[str] \| None = None) -> Pattern[str]`, `extract_block_quote(self, m: Match[str], state: mistune.core.BlockState) -> Tuple[str, int \| None, Set[int]]`, `insert_rule(rules: List[str], name: str, before: str \| None = None) -> None`, `parse(self, state: mistune.core.BlockState, rules: List[str] \| None = None) -> None`, `parse_atx_heading(self, m: Match[str], state: mistune.core.BlockState) -> int`<br>Abstract base class for generic types. |
| **`class BlockState`** | `class` · Init: `(parent: Any \| None = None) -> None` · Attrs: `add_paragraph`, `append_paragraph`, `append_token`, `child_state`, `depth`, `find_line_end`, `find_line_end_at`, `get_line`, `get_text`, `last_token` · Methods: `add_paragraph(self, text: str) -> None`, `append_paragraph(self) -> int \| None`, `append_token(self, token: Dict[str, Any]) -> None`, `child_state(self, src: str, lazy_line_starts: Set[int] \| None = None) -> 'BlockState'`, `depth(self) -> int`, `find_line_end(self) -> int`<br>The state to save block parser's cursor and tokens. |
| **`class HTMLRenderer`** | `class` · Init: `(escape: bool = True, allow_harmful_protocols: bool \| Iterable[str] \| None = None) -> None` · Attrs: `GOOD_DATA_PROTOCOLS`, `NAME`, `SAFE_PROTOCOLS`, `blank_line`, `block_code`, `block_error`, `block_html`, `block_quote`, `block_text`, `codespan` · Methods: `blank_line(self) -> str`, `block_code(self, code: str, info: str \| None = None) -> str`, `block_error(self, text: str) -> str`, `block_html(self, html: str) -> str`, `block_quote(self, text: str) -> str`, `block_text(self, text: str) -> str`<br>A renderer for converting Markdown to HTML. |
| **`class InlineParser`** | `class` · Init: `(hard_wrap: 'bool' = False, max_emphasis_depth: 'Optional[int]' = None, max_image_depth: 'Optional[int]' = None, *, max_nested_level: 'int' = 20) -> 'None'` · Attrs: `DEFAULT_RULES`, `HARD_LINEBREAK`, `SPECIFICATION`, `STD_LINEBREAK`, `compile_sc`, `finalize_tokens`, `insert_rule`, `max_emphasis_depth`, `max_image_depth`, `max_nested_level` · Methods: `compile_sc(self, rules: List[str] \| None = None) -> Pattern[str]`, `finalize_tokens(self, tokens: 'List[Dict[str, Any]]', depth: 'int') -> 'List[Dict[str, Any]]'`, `insert_rule(rules: List[str], name: str, before: str \| None = None) -> None`<br>Abstract base class for generic types. |
| **`class InlineState`** | `class` · Init: `(env: MutableMapping[str, Any])` · Attrs: `append_token`, `copy`, `delimiters`, `prepend_token` · Methods: `append_token(self, token: Dict[str, Any]) -> None`, `copy(self) -> 'InlineState'`, `prepend_token(self, token: Dict[str, Any]) -> None`<br>The state to save inline parser's tokens. |
| **`class Markdown`** | `class` · Init: `(renderer: mistune.core.BaseRenderer \| None = None, block: mistune.block_parser.BlockParser \| None = None, inline: mistune.inline_parser.InlineParser \| None = None, plugins: Iterable[mistune.plugins.Plugin] \| None...` · Attrs: `parse`, `read`, `render_state`, `use` · Methods: `parse(self, s: str, state: mistune.core.BlockState \| None = None) -> Tuple[str \| List[Dict[str, Any]], mistune.core.BlockState]`, `read(self, filepath: str, encoding: str = 'utf-8', state: mistune.core.BlockState \| None = None) -> Tuple[str \| List[Dict[str, Any]], mistune.core.BlockState]`, `render_state(self, state: mistune.core.BlockState) -> str \| List[Dict[str, Any]]`, `use(self, plugin: mistune.plugins.Plugin) -> None`<br>Markdown instance to convert markdown text into HTML or other formats. Here is an example with the HTMLRenderer:: |
| `create_markdown()` | `function` · Signature: `(escape: bool \| None = None, hard_wrap: bool = False, renderer: Literal['html', 'ast'] \| mistune.core.BaseRenderer \| None = 'html', plugins: Iterable[str \| mistune.plugins.Plugin] \| None = None) -> mistune.markdo...`<br>Create a Markdown instance based on the given condition. |
| `escape()` | `function` · Signature: `(s: str, quote: bool = True) -> str`<br>Escape characters of ``&<>``. If quote=True, ``"`` will be converted to ``&quote;``. |
| `escape_url()` | `function` · Signature: `(link: str) -> str`<br>Escape URL for safety. |
| `html()` | `function` · Signature: `(s: str) -> str \| List[Dict[str, Any]]`<br>Markdown instance to convert markdown text into HTML or other formats. Here is an example with the HTMLRenderer:: |
| `markdown()` | `function` · Signature: `(text: str, escape: bool = True, renderer: Literal['html', 'ast'] \| mistune.core.BaseRenderer \| None = 'html', plugins: Iterable[Any] \| None = None) -> str \| List[Dict[str, Any]]`<br>Public function/callable. |
| `safe_entity()` | `function` · Signature: `(s: str) -> str`<br>Escape characters for safety. |
| `unikey()` | `function` · Signature: `(s: str) -> str`<br>Generate a unique key for links and footnotes. |
