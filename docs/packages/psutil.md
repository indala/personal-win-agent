# `psutil` (>=5.9.0)

> Cross-platform process, CPU, memory, disk, network, and battery inspection.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=5.9.0` |
| **Installed Version** | `7.2.2` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (6)** | `modules/process_control.py`; `modules/ui_control.py`; `orchestrator/hardware_detector.py`; `orchestrator/local_intents.py`; `orchestrator/tools/native/desktop.py` *(+1 more)* |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `psutil.AccessDenied` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/tools/native/desktop.py` |
| `psutil.NoSuchProcess` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/process_control.py`, `modules/ui_control.py`, `orchestrator/tools/native/desktop.py` |
| `psutil.Process` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/process_control.py`, `modules/ui_control.py` |
| `psutil._common` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/tools/native/desktop.py` |
| `psutil.boot_time` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/local_intents.py`, `orchestrator/tools/native/desktop.py` |
| `psutil.cpu_count` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/hardware_detector.py`, `orchestrator/tools/native/desktop.py` |
| `psutil.cpu_percent` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/local_intents.py`, `ui/system_metrics.py` |
| `psutil.disk_partitions` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/tools/native/desktop.py` |
| `psutil.disk_usage` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/local_intents.py`, `orchestrator/tools/native/desktop.py` |
| `psutil.net_if_addrs` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/tools/native/desktop.py` |
| `psutil.net_if_stats` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/local_intents.py`, `orchestrator/tools/native/desktop.py` |
| `psutil.net_io_counters` | `symbol` · Used directly in `raphael`.<br>**Used in:** `ui/system_metrics.py` |
| `psutil.process_iter` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/tools/native/desktop.py` |
| `psutil.sensors_battery` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/local_intents.py` |
| `psutil.virtual_memory` | `symbol` · Used directly in `raphael`.<br>**Used in:** `orchestrator/hardware_detector.py`, `orchestrator/local_intents.py`, `orchestrator/tools/native/desktop.py`, `ui/system_metrics.py` |

## Public Functions, Classes & Variables

### `psutil`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ABOVE_NORMAL_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `32768` |
| `AF_LINK` | `variable` · Type: `AddressFamily` · Value: `<AddressFamily.AF_LINK: -1>` |
| `AIX` | `variable` · Type: `bool` · Value: `False` |
| **`class AccessDenied`** | `class` · Init: `(pid=None, name=None, msg=None)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Exception raised when permission to perform an action is denied. |
| `BELOW_NORMAL_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `16384` |
| `BSD` | `variable` · Type: `bool` · Value: `False` |
| `CONN_CLOSE` | `variable` · Type: `str` · Value: `'CLOSE'` |
| `CONN_CLOSE_WAIT` | `variable` · Type: `str` · Value: `'CLOSE_WAIT'` |
| `CONN_CLOSING` | `variable` · Type: `str` · Value: `'CLOSING'` |
| `CONN_DELETE_TCB` | `variable` · Type: `str` · Value: `'DELETE_TCB'` |
| `CONN_ESTABLISHED` | `variable` · Type: `str` · Value: `'ESTABLISHED'` |
| `CONN_FIN_WAIT1` | `variable` · Type: `str` · Value: `'FIN_WAIT1'` |
| `CONN_FIN_WAIT2` | `variable` · Type: `str` · Value: `'FIN_WAIT2'` |
| `CONN_LAST_ACK` | `variable` · Type: `str` · Value: `'LAST_ACK'` |
| `CONN_LISTEN` | `variable` · Type: `str` · Value: `'LISTEN'` |
| `CONN_NONE` | `variable` · Type: `str` · Value: `'NONE'` |
| `CONN_SYN_RECV` | `variable` · Type: `str` · Value: `'SYN_RECV'` |
| `CONN_SYN_SENT` | `variable` · Type: `str` · Value: `'SYN_SENT'` |
| `CONN_TIME_WAIT` | `variable` · Type: `str` · Value: `'TIME_WAIT'` |
| **`class Error`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base exception class. All other psutil exceptions inherit from this one. |
| `FREEBSD` | `variable` · Type: `bool` · Value: `False` |
| `HIGH_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `128` |
| `IDLE_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `64` |
| `IOPRIO_HIGH` | `variable` · Type: `IOPriority` · Value: `<IOPriority.IOPRIO_HIGH: 3>` |
| `IOPRIO_LOW` | `variable` · Type: `IOPriority` · Value: `<IOPriority.IOPRIO_LOW: 1>` |
| `IOPRIO_NORMAL` | `variable` · Type: `IOPriority` · Value: `<IOPriority.IOPRIO_NORMAL: 2>` |
| `IOPRIO_VERYLOW` | `variable` · Type: `IOPriority` · Value: `<IOPriority.IOPRIO_VERYLOW: 0>` |
| `LINUX` | `variable` · Type: `bool` · Value: `False` |
| `MACOS` | `variable` · Type: `bool` · Value: `False` |
| `NETBSD` | `variable` · Type: `bool` · Value: `False` |
| `NIC_DUPLEX_FULL` | `variable` · Type: `NicDuplex` · Value: `<NicDuplex.NIC_DUPLEX_FULL: 2>` |
| `NIC_DUPLEX_HALF` | `variable` · Type: `NicDuplex` · Value: `<NicDuplex.NIC_DUPLEX_HALF: 1>` |
| `NIC_DUPLEX_UNKNOWN` | `variable` · Type: `NicDuplex` · Value: `<NicDuplex.NIC_DUPLEX_UNKNOWN: 0>` |
| `NORMAL_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `32` |
| **`class NoSuchProcess`** | `class` · Init: `(pid, name=None, msg=None)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Exception raised when a process with a certain PID doesn't or no longer exists. |
| `OPENBSD` | `variable` · Type: `bool` · Value: `False` |
| `OSX` | `variable` · Type: `bool` · Value: `False` |
| `POSIX` | `variable` · Type: `bool` · Value: `False` |
| `POWER_TIME_UNKNOWN` | `variable` · Type: `BatteryTime` · Value: `<BatteryTime.POWER_TIME_UNKNOWN: -1>` |
| `POWER_TIME_UNLIMITED` | `variable` · Type: `BatteryTime` · Value: `<BatteryTime.POWER_TIME_UNLIMITED: -2>` |
| **`class Popen`** | `class` · Init: `(*args, **kwargs)` · Attrs: `as_dict`, `children`, `cmdline`, `connections`, `cpu_affinity`, `cpu_percent`, `cpu_times`, `create_time`, `cwd`, `environ` · Methods: `as_dict(self, attrs=None, ad_value=None)`, `children(self, recursive=False)`, `cmdline(self)`, `connections(self, kind='inet')`, `cpu_affinity(self, cpus=None)`, `cpu_percent(self, interval=None)`<br>Same as subprocess.Popen, but in addition it provides all psutil.Process methods in a single class. For the following methods which are common to both classes, psutil implementation takes precedence: |
| **`class Process`** | `class` · Init: `(pid=None)` · Attrs: `as_dict`, `children`, `cmdline`, `connections`, `cpu_affinity`, `cpu_percent`, `cpu_times`, `create_time`, `cwd`, `environ` · Methods: `as_dict(self, attrs=None, ad_value=None)`, `children(self, recursive=False)`, `cmdline(self)`, `connections(self, kind='inet')`, `cpu_affinity(self, cpus=None)`, `cpu_percent(self, interval=None)`<br>Represents an OS process with the given PID. If PID is omitted current process PID (os.getpid()) is used. Raise NoSuchProcess if PID does not exist. |
| `REALTIME_PRIORITY_CLASS` | `variable` · Type: `int` · Value: `256` |
| `STATUS_DEAD` | `variable` · Type: `str` · Value: `'dead'` |
| `STATUS_DISK_SLEEP` | `variable` · Type: `str` · Value: `'disk-sleep'` |
| `STATUS_IDLE` | `variable` · Type: `str` · Value: `'idle'` |
| `STATUS_LOCKED` | `variable` · Type: `str` · Value: `'locked'` |
| `STATUS_PARKED` | `variable` · Type: `str` · Value: `'parked'` |
| `STATUS_RUNNING` | `variable` · Type: `str` · Value: `'running'` |
| `STATUS_SLEEPING` | `variable` · Type: `str` · Value: `'sleeping'` |
| `STATUS_STOPPED` | `variable` · Type: `str` · Value: `'stopped'` |
| `STATUS_TRACING_STOP` | `variable` · Type: `str` · Value: `'tracing-stop'` |
| `STATUS_WAITING` | `variable` · Type: `str` · Value: `'waiting'` |
| `STATUS_WAKING` | `variable` · Type: `str` · Value: `'waking'` |
| `STATUS_ZOMBIE` | `variable` · Type: `str` · Value: `'zombie'` |
| `SUNOS` | `variable` · Type: `bool` · Value: `False` |
| **`class TimeoutExpired`** | `class` · Init: `(seconds, pid=None, name=None)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Raised on Process.wait(timeout) if timeout expires and process is still alive. |
| `WINDOWS` | `variable` · Type: `bool` · Value: `True` |
| **`class ZombieProcess`** | `class` · Init: `(pid, name=None, ppid=None, msg=None)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Exception raised when querying a zombie process. This is raised on macOS, BSD and Solaris only, and not always: depending on the query the OS may be able to succeed anyway. On Linux all zombie processes are querable (hence this is never ... |
| `__version__` | `variable` · Type: `str` · Value: `'7.2.2'` |
| `boot_time()` | `function` · Signature: `()`<br>Return the system boot time expressed in seconds since the epoch (seconds since January 1, 1970, at midnight UTC). The returned value is based on the system clock, which means it may be affected by changes such as manual adjustments or t... |
| `cpu_count()` | `function` · Signature: `(logical=True)`<br>Return the number of logical CPUs in the system (same as os.cpu_count()). |
| `cpu_freq()` | `function` · Signature: `(percpu=False)`<br>Return CPU frequency as a namedtuple including current, min and max frequency expressed in Mhz. |
| `cpu_percent()` | `function` · Signature: `(interval=None, percpu=False)`<br>Return a float representing the current system-wide CPU utilization as a percentage. |
| `cpu_stats()` | `function` · Signature: `()`<br>Return CPU statistics. |
| `cpu_times()` | `function` · Signature: `(percpu=False)`<br>Return system-wide CPU times as a namedtuple. Every CPU time represents the seconds the CPU has spent in the given mode. The namedtuple's fields availability varies depending on the platform: |
| `cpu_times_percent()` | `function` · Signature: `(interval=None, percpu=False)`<br>Same as cpu_percent() but provides utilization percentages for each specific CPU time as is returned by cpu_times(). For instance, on Linux we'll get: |
| `disk_io_counters()` | `function` · Signature: `(perdisk=False, nowrap=True)`<br>Return system disk I/O statistics as a namedtuple including the following fields: |
| `disk_partitions()` | `function` · Signature: `(all=False)`<br>Return mounted partitions as a list of (device, mountpoint, fstype, opts) namedtuple. 'opts' field is a raw string separated by commas indicating mount options which may vary depending on the platform. |
| `disk_usage()` | `function` · Signature: `(path)`<br>Return disk usage statistics about the given *path* as a namedtuple including total, used and free space expressed in bytes plus the percentage usage. |
| `getloadavg()` | `function` · Signature: `()`<br>Return the number of processes in the system run queue averaged over the last 1, 5, and 15 minutes respectively as a tuple. |
| `heap_info()` | `function` · Signature: `()`<br>Return low-level heap statistics from the C heap allocator (glibc). |
| `heap_trim()` | `function` · Signature: `()`<br>Request that the underlying allocator free any unused memory it's holding in the heap (typically small `malloc()` allocations). |
| `net_connections()` | `function` · Signature: `(kind='inet')`<br>Return system-wide socket connections as a list of (fd, family, type, laddr, raddr, status, pid) namedtuples. In case of limited privileges 'fd' and 'pid' may be set to -1 and None respectively. The *kind* parameter filters for connectio... |
| `net_if_addrs()` | `function` · Signature: `()`<br>Return the addresses associated to each NIC (network interface card) installed on the system as a dictionary whose keys are the NIC names and value is a list of namedtuples for each address assigned to the NIC. Each namedtuple includes 5... |
| `net_if_stats()` | `function` · Signature: `()`<br>Return information about each NIC (network interface card) installed on the system as a dictionary whose keys are the NIC names and value is a namedtuple with the following fields: |
| `net_io_counters()` | `function` · Signature: `(pernic=False, nowrap=True)`<br>Return network I/O statistics as a namedtuple including the following fields: |
| `pid_exists()` | `function` · Signature: `(pid)`<br>Return True if given PID exists in the current process list. This is faster than doing "pid in psutil.pids()" and should be preferred. |
| `pids()` | `function` · Signature: `()`<br>Return a list of current running PIDs. |
| `process_iter()` | `function` · Signature: `(attrs=None, ad_value=None)`<br>Return a generator yielding a Process instance for all running processes. |
| `sensors_battery()` | `function` · Signature: `()`<br>Return battery information. If no battery is installed returns None. |
| `swap_memory()` | `function` · Signature: `()`<br>Return system swap memory statistics as a namedtuple including the following fields: |
| `users()` | `function` · Signature: `()`<br>Return users currently connected on the system as a list of namedtuples including the following fields. |
| `version_info` | `variable` · Type: `tuple` · Value: `(7, 2, 2)` |
| `virtual_memory()` | `function` · Signature: `()`<br>Return statistics about system memory usage as a namedtuple including the following fields, expressed in bytes: |
| `wait_procs()` | `function` · Signature: `(procs, timeout=None, callback=None)`<br>Convenience function which waits for a list of processes to terminate. |
| `win_service_get()` | `function` · Signature: `(name)`<br>Get a Windows service by *name*. Raise NoSuchProcess if no service with such name exists. |
| `win_service_iter()` | `function` · Signature: `()`<br>Return a generator yielding a WindowsService instance for all Windows services installed. |
