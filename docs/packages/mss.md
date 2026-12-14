# `mss` (>=9.0.1)

> Fast multi-monitor screen capture for vision/screenshot tools.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=9.0.1` |
| **Installed Version** | `10.2.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `modules/screen.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `mss.MSS` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |
| `mss.mss` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/screen.py` |

## Public Functions, Classes & Variables

### `mss`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class MSS`** | `class` · Init: `(*, backend: 'str' = 'default', compression_level: 'int' = 6, with_cursor: 'bool \| _PlatformSpecific' = False, display: 'bytes \| str \| None \| _PlatformSpecific' = None, max_displays: 'int \| _PlatformSpecific' = 3...` · Attrs: `close`, `grab`, `max_displays`, `monitors`, `performance_status`, `primary_monitor`, `save`, `shot`, `with_cursor` · Methods: `close(self) -> 'None'`, `grab(self, monitor: 'Monitor \| tuple[int, int, int, int]', /) -> 'ScreenShot'`, `save(self, /, *, mon: 'int' = 0, output: 'str' = 'monitor-{mon}.png', callback: 'Callable[[str], None] \| None' = None) -> 'Iterator[str]'`, `shot(self, /, **kwargs: 'Any') -> 'str'`<br>Multiple ScreenShots class |
| **`class ScreenShot`** | `class` · Init: `(data: 'bytearray', monitor: 'Monitor', /, *, size: 'Size \| None' = None) -> 'None'` · Attrs: `bgra`, `from_size`, `height`, `left`, `pixel`, `pixels`, `pos`, `raw`, `rgb`, `size` · Methods: `from_size(data: 'bytearray', width: 'int', height: 'int', /) -> 'ScreenShot'`, `pixel(self, coord_x: 'int', coord_y: 'int') -> 'Pixel'`<br>Screenshot object. |
| **`class ScreenShotError`** | `class` · Init: `(message: 'str', /, *, details: 'dict[str, Any] \| None' = None) -> 'None'` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Error handling class. |
| `mss()` | `function` · Signature: `(**kwargs: Any) -> mss.base.MSS`<br>Create an :class:`mss.MSS` instance for the current platform. |
