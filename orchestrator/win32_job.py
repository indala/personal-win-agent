"""Windows process Job Object helpers."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes


JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JobObjectExtendedLimitInformation = 9


class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", ctypes.c_ulonglong * 8),
        ("IoInfo", ctypes.c_ulonglong * 10),
        ("ProcessMemoryLimit", ctypes.c_ulonglong),
        ("JobMemoryLimit", ctypes.c_ulonglong),
        ("PeakProcessMemoryUsed", ctypes.c_ulonglong),
        ("PeakJobMemoryUsed", ctypes.c_ulonglong),
    ]


class Win32Job:
    def __init__(self) -> None:
        self._handle = None
        self.active = False

    def assign_pid(self, pid: int) -> bool:
        if sys.platform != "win32" or not pid:
            return False
        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
            kernel32.CreateJobObjectW.restype = wintypes.HANDLE
            self._handle = kernel32.CreateJobObjectW(None, None)
            if not self._handle:
                return False

            limits = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            limits.BasicLimitInformation[0] = 0
            limits.BasicLimitInformation[2] = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            kernel32.SetInformationJobObject.argtypes = [
                wintypes.HANDLE,
                wintypes.DWORD,
                ctypes.c_void_p,
                wintypes.DWORD,
            ]
            if not kernel32.SetInformationJobObject(
                self._handle,
                JobObjectExtendedLimitInformation,
                ctypes.byref(limits),
                ctypes.sizeof(limits),
            ):
                self.close()
                return False

            process = kernel32.OpenProcess(0x1F0FFF, False, pid)
            if not process:
                self.close()
                return False
            try:
                if not kernel32.AssignProcessToJobObject(self._handle, process):
                    return False
            finally:
                kernel32.CloseHandle(process)
            self.active = True
            return True
        except Exception:
            self.close()
            return False

    def close(self) -> None:
        if sys.platform == "win32" and self._handle:
            ctypes.windll.kernel32.CloseHandle(self._handle)
        self._handle = None
        self.active = False


def assign_process_to_job(pid: int) -> Win32Job:
    job = Win32Job()
    job.assign_pid(pid)
    return job
