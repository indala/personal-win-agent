# `python-pptx` (>=0.6.23)

> PowerPoint `.pptx` presentation reading and creation.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=0.6.23` |
| **Installed Version** | `1.0.2` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `actions/file_processor.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pptx.Presentation` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py` |

## Public Functions, Classes & Variables

### `pptx`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `Presentation()` | `function` · Signature: `(pptx: 'str \| IO[bytes] \| None' = None) -> 'presentation.Presentation'`<br>Return a \|Presentation\| object loaded from *pptx*, where *pptx* can be either a path to a ``.pptx`` file (a string) or a file-like object. If *pptx* is missing or ``None``, the built-in default presentation "template" is loaded. |
