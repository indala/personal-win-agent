"""Recycle Bin module via Shell32 ctypes (SHQueryRecycleBinW / SHEmptyRecycleBinW)."""

import ctypes
import ctypes.wintypes as wintypes
import logging

logger = logging.getLogger(__name__)


class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("i64Size", ctypes.c_int64),
        ("i64NumItems", ctypes.c_int64),
    ]


def recycle_bin_get() -> str:
    """Query the recycle bin's item count and total size across all drives."""
    try:
        info = _SHQUERYRBINFO(cbSize=ctypes.sizeof(_SHQUERYRBINFO))
        hr = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        if hr != 0:
            return f"Failed to query recycle bin (Shell32 error 0x{hr & 0xFFFFFFFF:X})."
        return f"Recycle bin: {info.i64NumItems} item(s), {info.i64Size:,} bytes."
    except Exception as e:
        return f"Failed to query recycle bin: {e}"


def recycle_bin_empty(confirm: bool = False) -> str:
    """Empty the recycle bin. No-op unless confirm=True (destructive)."""
    if not confirm:
        return "Emptying the recycle bin is destructive. Call with confirm=true to proceed."
    try:
        # SHERB_NOCONFIRMATION (0x1) | SHERB_NOPROGRESSUI (0x2) | SHERB_NOSOUND (0x4)
        hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x07)
        if hr != 0 and (hr & 0xFFFFFFFF) != 0x8000FFFF:
            return f"Failed to empty recycle bin (Shell32 error 0x{hr & 0xFFFFFFFF:X})."
        return "Recycle bin emptied."
    except Exception as e:
        return f"Failed to empty recycle bin: {e}"
