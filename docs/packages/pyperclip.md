# `pyperclip` (>=1.8.2)

> Cross-platform clipboard read/write utilities.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.8.2` |
| **Installed Version** | `1.11.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `modules/clipboard.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pyperclip.copy` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `pyperclip.paste` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |

## Public Functions, Classes & Variables

### `pyperclip`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `copy()` | `function` · Signature: `(text)`<br>A stub function for copy(), which will load the real copy() function when called so that the real copy() function is used for later calls. |
| `determine_clipboard()` | `function` · Signature: `()`<br>Determine the OS/platform and set the copy() and paste() functions accordingly. |
| `paste()` | `function` · Signature: `()`<br>A stub function for paste(), which will load the real paste() function when called so that the real paste() function is used for later calls. |
| `set_clipboard()` | `function` · Signature: `(clipboard)`<br>Explicitly sets the clipboard mechanism. The "clipboard mechanism" is how the copy() and paste() functions interact with the operating system to implement the copy/paste feature. The clipboard parameter must be one of: - pbcopy - pbobjc ... |
