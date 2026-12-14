# `mutagen` (>=1.47.0)

> Audio metadata/tag reading and editing for MP3, FLAC, OGG, and MP4/M4A files.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.47.0` |
| **Installed Version** | `1.48.1` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (2)** | `actions/file_processor.py`; `audio/music_metadata.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `mutagen.File` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py`, `audio/music_metadata.py` |

## Public Functions, Classes & Variables

### `mutagen`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `File()` | `function` · Signature: `(filething, options=None, easy=False)`<br>File(filething, options=None, easy=False) |
| **`class FileType`** | `class` · Init: `(*args, **kwargs)` · Attrs: `add_tags`, `clear`, `delete`, `filename`, `get`, `info`, `items`, `keys`, `load`, `mime` · Methods: `add_tags(self) -> None`, `clear(self)`, `delete(self, filething=None)`, `get(self, key, default=None)`, `items(self)`, `keys(self) -> list`<br>FileType(filething, **kwargs) |
| **`class Metadata`** | `class` · Init: `(*args, **kwargs)` · Attrs: `delete`, `load`, `pprint`, `save` · Methods: `delete(self, filething=None)`, `load(self, filething, **kwargs)`, `pprint(self)`, `save(self, filething=None, **kwargs)`<br>Metadata(filething=None, **kwargs) |
| **`class MutagenError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base class for all custom exceptions in mutagen |
| **`class PaddingInfo`** | `class` · Init: `(padding: int, size: int)` · Attrs: `get_default_padding` · Methods: `get_default_padding(self) -> int`<br>PaddingInfo() |
| **`class StreamInfo`** | `class` · Init: `()` · Attrs: `pprint` · Methods: `pprint(self) -> str`<br>Abstract stream information object. |
| **`class Tags`** | `class` · Init: `()` · Attrs: `pprint` · Methods: `pprint(self)`<br>`Tags` is the base class for many of the tag objects in Mutagen. |
| `version` | `variable` · Type: `tuple` · Value: `(1, 48, 1)` |
| `version_string` | `variable` · Type: `str` · Value: `'1.48.1'` |
