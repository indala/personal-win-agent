# `croniter` (>=6.0.0)

> Cron expression parsing and next-run scheduling calculations.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=6.0.0` |
| **Installed Version** | `7.0.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `cron/jobs.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `croniter.croniter` | `symbol` · Used directly in `raphael`.<br>**Used in:** `cron/jobs.py` |

## Public Functions, Classes & Variables

### `croniter`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class CroniterBadCronError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Syntax, unknown value, or range error within a cron expression |
| **`class CroniterBadDateError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Unable to find next/prev timestamp match |
| **`class CroniterBadTypeRangeError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>. |
| **`class CroniterError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>General top-level Croniter base exception |
| **`class CroniterNotAlphaError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Cron syntax contains an invalid day or month abbreviation |
| **`class CroniterUnsupportedSyntaxError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Valid cron syntax, but likely to produce inaccurate results |
| `DAY_FIELD` | `variable` · Type: `int` · Value: `2` |
| `HOUR_FIELD` | `variable` · Type: `int` · Value: `1` |
| `MINUTE_FIELD` | `variable` · Type: `int` · Value: `0` |
| `MONTH_FIELD` | `variable` · Type: `int` · Value: `3` |
| `OVERFLOW32B_MODE` | `variable` · Type: `bool` · Value: `False` |
| `SECOND_FIELD` | `variable` · Type: `int` · Value: `5` |
| `UTC_DT` | `variable` · Type: `timezone` · Value: `datetime.timezone.utc` |
| `YEAR_FIELD` | `variable` · Type: `int` · Value: `6` |
| **`class croniter`** | `class` · Init: `(expr_format: str, start_time: datetime.datetime \| float \| None = None, ret_type: type = <class 'float'>, day_or: bool = True, max_years_between_matches: int \| None = None, is_prev: bool = False, hash_id: str \| by...` · Attrs: `ALPHACONV`, `DAYS_IN_MONTH`, `LEN_MEANS_ALL`, `LOWMAP`, `MONTHS_IN_YEAR`, `RANGES`, `all_next`, `all_prev`, `datetime_to_timestamp`, `expand` · Methods: `all_next(self, ret_type=None, start_time=None, update_current=None)`, `all_prev(self, ret_type=None, start_time=None, update_current=None)`, `datetime_to_timestamp(d: datetime.datetime) -> float`, `expand(expr_format: str, hash_id: str \| bytes \| None = None, second_at_beginning: bool = False, from_timestamp: float \| None = None, from_timestamp_tz: datetime.tzinfo \| None = None, strict: bool = False, strict_year: i...`<br>Public class. |
| `croniter_range()` | `function` · Signature: `(start, stop, expr_format, ret_type=None, day_or=True, exclude_ends=False, _croniter=None, second_at_beginning=False, expand_from_start_time=False)`<br>Generator that provides all times from start to stop matching the given cron expression. If the cron expression matches either 'start' and/or 'stop', those times will be returned as well unless 'exclude_ends=True' is passed. |
| `datetime_to_timestamp()` | `function` · Signature: `(d)`<br>Public function/callable. |
