# `schedule` (>=1.2.0)

> Lightweight in-process periodic job scheduling.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=1.2.0` |
| **Installed Version** | `1.2.2` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `market_profile_analyzer.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `schedule.every` | `symbol` · Used directly in `raphael`.<br>**Used in:** `market_profile_analyzer.py` |
| `schedule.run_pending` | `symbol` · Used directly in `raphael`.<br>**Used in:** `market_profile_analyzer.py` |

## Public Functions, Classes & Variables

### `schedule`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `Callable()` | `function` · Signature: `(*args, **kwargs)`<br>Deprecated alias to collections.abc.Callable. |
| **`class CancelJob`** | `class` · Init: `()`<br>Can be returned from a job to unschedule itself. |
| **`class Hashable`** | `class` · Init: `()`<br>Public class. |
| **`class IntervalError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>An improper interval was used |
| **`class Job`** | `class` · Init: `(interval: int, scheduler: schedule.Scheduler \| None = None)` · Attrs: `at`, `day`, `days`, `do`, `friday`, `hour`, `hours`, `minute`, `minutes`, `monday` · Methods: `at(self, time_str: str, tz: str \| None = None)`, `do(self, job_func: Callable, *args, **kwargs)`<br>A periodic job as used by :class:`Scheduler`. |
| `List()` | `function` · Signature: `(*args, **kwargs)`<br>Deprecated alias to list. |
| `Optional()` | `function` · Signature: `(*args, **kwds)`<br>Optional[X] is equivalent to X \| None. |
| **`class ScheduleError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base schedule exception |
| **`class ScheduleValueError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base schedule value error |
| **`class Scheduler`** | `class` · Init: `() -> None` · Attrs: `cancel_job`, `clear`, `every`, `get_jobs`, `get_next_run`, `idle_seconds`, `next_run`, `run_all`, `run_pending` · Methods: `cancel_job(self, job: 'Job') -> None`, `clear(self, tag: collections.abc.Hashable \| None = None) -> None`, `every(self, interval: int = 1) -> 'Job'`, `get_jobs(self, tag: collections.abc.Hashable \| None = None) -> List[ForwardRef('Job')]`, `get_next_run(self, tag: collections.abc.Hashable \| None = None) -> datetime.datetime \| None`, `run_all(self, delay_seconds: int = 0) -> None`<br>Objects instantiated by the :class:`Scheduler <Scheduler>` are factories to create jobs, keep record of scheduled jobs and handle their execution. |
| `Set()` | `function` · Signature: `(*args, **kwargs)`<br>Deprecated alias to set. |
| **`class Union`** | `class` · Init: `()`<br>Represent a union type |
| `cancel_job()` | `function` · Signature: `(job: schedule.Job) -> None`<br>Calls :meth:`cancel_job <Scheduler.cancel_job>` on the :data:`default scheduler instance <default_scheduler>`. |
| `clear()` | `function` · Signature: `(tag: collections.abc.Hashable \| None = None) -> None`<br>Calls :meth:`clear <Scheduler.clear>` on the :data:`default scheduler instance <default_scheduler>`. |
| `default_scheduler` | `variable` · Type: `Scheduler` · Value: `<schedule.Scheduler object at 0x0000020A51169160>` |
| `every()` | `function` · Signature: `(interval: int = 1) -> schedule.Job`<br>Calls :meth:`every <Scheduler.every>` on the :data:`default scheduler instance <default_scheduler>`. |
| `get_jobs()` | `function` · Signature: `(tag: collections.abc.Hashable \| None = None) -> List[schedule.Job]`<br>Calls :meth:`get_jobs <Scheduler.get_jobs>` on the :data:`default scheduler instance <default_scheduler>`. |
| `idle_seconds()` | `function` · Signature: `() -> float \| None`<br>Calls :meth:`idle_seconds <Scheduler.idle_seconds>` on the :data:`default scheduler instance <default_scheduler>`. |
| `jobs` | `variable` · Type: `list` · Value: `[]` |
| `logger` | `variable` · Type: `Logger` · Value: `<Logger schedule (WARNING)>` |
| `next_run()` | `function` · Signature: `(tag: collections.abc.Hashable \| None = None) -> datetime.datetime \| None`<br>Calls :meth:`next_run <Scheduler.next_run>` on the :data:`default scheduler instance <default_scheduler>`. |
| `repeat()` | `function` · Signature: `(job, *args, **kwargs)`<br>Decorator to schedule a new periodic job. |
| `run_all()` | `function` · Signature: `(delay_seconds: int = 0) -> None`<br>Calls :meth:`run_all <Scheduler.run_all>` on the :data:`default scheduler instance <default_scheduler>`. |
| `run_pending()` | `function` · Signature: `() -> None`<br>Calls :meth:`run_pending <Scheduler.run_pending>` on the :data:`default scheduler instance <default_scheduler>`. |
