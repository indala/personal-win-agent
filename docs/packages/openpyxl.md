# `openpyxl` (>=3.1.0)

> Excel `.xlsx` workbook reading, authoring, and formatting.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=3.1.0` |
| **Installed Version** | `3.1.5` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `actions/file_processor.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `openpyxl.load_workbook` | `symbol` · Used directly in `raphael`.<br>**Used in:** `actions/file_processor.py` |

## Public Functions, Classes & Variables

### `openpyxl`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `DEBUG` | `variable` · Type: `bool` · Value: `False` |
| `DEFUSEDXML` | `variable` · Type: `bool` · Value: `False` |
| `LXML` | `variable` · Type: `bool` · Value: `True` |
| `NUMPY` | `variable` · Type: `bool` · Value: `True` |
| **`class Workbook`** | `class` · Init: `(write_only=False, iso_dates=False)` · Attrs: `active`, `add_named_style`, `chartsheets`, `close`, `copy_worksheet`, `create_chartsheet`, `create_named_range`, `create_sheet`, `data_only`, `epoch` · Methods: `add_named_style(self, style)`, `close(self)`, `copy_worksheet(self, from_worksheet)`, `create_chartsheet(self, title=None, index=None)`, `create_named_range(self, name, worksheet=None, value=None, scope=None)`, `create_sheet(self, title=None, index=None)`<br>Workbook is the container for all other parts of the document. |
| `load_workbook()` | `function` · Signature: `(filename, read_only=False, keep_vba=False, data_only=False, keep_links=True, rich_text=False)`<br>Open the given filename and return the workbook |
| `open()` | `function` · Signature: `(filename, read_only=False, keep_vba=False, data_only=False, keep_links=True, rich_text=False)`<br>Open the given filename and return the workbook |
