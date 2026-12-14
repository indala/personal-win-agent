# `pywin32` (>=306 (Windows only))

> Windows API bindings (`win32api`, `win32gui`, `win32con`, `win32clipboard`, `win32com.client`, `pythoncom`) for window management, clipboard, and COM automation.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=306 (Windows only)` |
| **Installed Version** | `312` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (4)** | `controller/raphael_controller.py`; `modules/clipboard.py`; `modules/hotkeys.py`; `modules/tts_backends/sapi5_backend.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pythoncom.CoInitialize` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_backends/sapi5_backend.py` |
| `pythoncom.CoUninitialize` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_backends/sapi5_backend.py` |
| `win32api.GetModuleHandle` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32clipboard.CF_DIB` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `win32clipboard.CloseClipboard` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `win32clipboard.EmptyClipboard` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `win32clipboard.OpenClipboard` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `win32clipboard.SetClipboardData` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/clipboard.py` |
| `win32com.client.client` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_backends/sapi5_backend.py` |
| `win32con.MOD_ALT` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py` |
| `win32con.MOD_CONTROL` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py`, `modules/hotkeys.py` |
| `win32con.MOD_SHIFT` | `symbol` · Used directly in `raphael`.<br>**Used in:** `controller/raphael_controller.py`, `modules/hotkeys.py` |
| `win32con.MOD_WIN` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32con.WM_CLOSE` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32con.WM_DESTROY` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32con.WM_HOTKEY` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.CreateWindow` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.DefWindowProc` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.PostMessage` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.PostQuitMessage` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.PumpMessages` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.RegisterClass` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.RegisterHotKey` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.UnregisterHotKey` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |
| `win32gui.WNDCLASS` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/hotkeys.py` |

## Public Functions, Classes & Variables

### `win32api`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `AbortSystemShutdown()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Apply()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Beep()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `BeginUpdateResource()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ChangeDisplaySettings()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ChangeDisplaySettingsEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ClipCursor()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CloseHandle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CommandLineToArgv()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CopyFile()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DebugBreak()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DeleteFile()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DragFinish()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DragQueryFile()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DuplicateHandle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EndUpdateResource()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumDisplayDevices()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumDisplayMonitors()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumDisplaySettings()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumDisplaySettingsEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumResourceLanguages()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumResourceNames()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumResourceTypes()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ExitWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ExitWindowsEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ExpandEnvironmentStrings()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FindCloseChangeNotification()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FindExecutable()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FindFiles()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FindFirstChangeNotification()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FindNextChangeNotification()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FormatMessage()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FormatMessageW()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `FreeLibrary()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GenerateConsoleCtrlEvent()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetAsyncKeyState()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCommandLine()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetComputerName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetComputerNameEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetComputerObjectName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetConsoleTitle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCurrentProcess()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCurrentProcessId()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCurrentThread()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCurrentThreadId()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetCursorPos()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetDateFormat()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetDiskFreeSpace()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetDiskFreeSpaceEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetDllDirectory()` | `function` · Signature: `()`<br>Public function/callable. |
| `GetDomainName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetEnvironmentVariable()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetEnvironmentVariableW()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetFileAttributes()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetFileVersionInfo()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetFocus()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetFullPathName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetHandleInformation()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetKeyState()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetKeyboardLayout()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetKeyboardLayoutList()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetKeyboardLayoutName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetKeyboardState()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLastError()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLastInputInfo()` | `function` · Signature: `()`<br>Public function/callable. |
| `GetLocalTime()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLogicalDriveStrings()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLogicalDrives()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLongPathName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetLongPathNameW()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetModuleFileName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetModuleFileNameW()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetModuleHandle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetMonitorInfo()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetNativeSystemInfo()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetProcAddress()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetProfileSection()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetProfileVal()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetPwrCapabilities()` | `function` · Signature: `()`<br>Public function/callable. |
| `GetShortPathName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetStdHandle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSysColor()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemCpuSetInformation()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemDefaultLCID()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemDefaultLangID()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemDirectory()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemFileCacheSize()` | `function` · Signature: `()`<br>Public function/callable. |
| `GetSystemInfo()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemMetrics()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetSystemPowerStatus()` | `function` · Signature: `()`<br>Public function/callable. |

### `win32gui`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `AbortPath()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `AlphaBlend()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `AngleArc()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `AnimateWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `AppendMenu()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Arc()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ArcTo()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `BeginPaint()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `BeginPath()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `BitBlt()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `BringWindowToTop()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CLR_NONE` | `variable` · Type: `int` · Value: `-1` |
| `CallWindowProc()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CascadeWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CheckMenuItem()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CheckMenuRadioItem()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ChildWindowFromPoint()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ChildWindowFromPointEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Chord()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ClientToScreen()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CloseFigure()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CloseWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CombineRgn()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CombineTransform()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CommDlgExtendedError()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CopyIcon()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateAcceleratorTable()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateBitmap()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateBrushIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateCaret()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateCompatibleBitmap()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateCompatibleDC()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateDC()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateDialogIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateDialogIndirectParam()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateEllipticRgnIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateFontIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateHatchBrush()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateIconFromResource()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateIconIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateMenu()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreatePatternBrush()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreatePen()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreatePolygonRgn()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreatePopupMenu()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateRectRgnIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateRoundRectRgn()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateSolidBrush()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateWindowEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DefWindowProc()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DeleteDC()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DeleteMenu()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DeleteObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DestroyAcceleratorTable()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DestroyCaret()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DestroyIcon()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DestroyMenu()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DestroyWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DialogBox()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DialogBoxIndirect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DialogBoxIndirectParam()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DialogBoxParam()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DispatchMessage()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DragAcceptFiles()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DragDetect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawAnimatedRects()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawEdge()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawFocusRect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawIcon()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawIconEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawMenuBar()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawText()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DrawTextW()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Edit_GetLine()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Ellipse()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnableMenuItem()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnableWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EndDialog()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EndPaint()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EndPath()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumChildWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumDesktopWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumFontFamilies()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumPropsEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumThreadWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumWindows()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EqualRgn()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ExtCreatePen()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `ExtFloodFill()` | `function` · Signature: `(...)`<br>Public function/callable. |

### `win32con`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ABORTDOC` | `variable` · Type: `int` · Value: `2` |
| `ABSOLUTE` | `variable` · Type: `int` · Value: `1` |
| `ACCESS_ALLOWED_ACE_TYPE` | `variable` · Type: `int` · Value: `0` |
| `ACCESS_DENIED_ACE_TYPE` | `variable` · Type: `int` · Value: `1` |
| `ACCESS_FILTERKEYS` | `variable` · Type: `int` · Value: `2` |
| `ACCESS_MOUSEKEYS` | `variable` · Type: `int` · Value: `3` |
| `ACCESS_STICKYKEYS` | `variable` · Type: `int` · Value: `1` |
| `ACCESS_SYSTEM_SECURITY` | `variable` · Type: `int` · Value: `16777216` |
| `ACL_REVISION` | `variable` · Type: `int` · Value: `2` |
| `ACL_REVISION1` | `variable` · Type: `int` · Value: `1` |
| `ACL_REVISION2` | `variable` · Type: `int` · Value: `2` |
| `AC_LINE_BACKUP_POWER` | `variable` · Type: `int` · Value: `2` |
| `AC_LINE_OFFLINE` | `variable` · Type: `int` · Value: `0` |
| `AC_LINE_ONLINE` | `variable` · Type: `int` · Value: `1` |
| `AC_LINE_UNKNOWN` | `variable` · Type: `int` · Value: `255` |
| `AC_SRC_ALPHA` | `variable` · Type: `int` · Value: `1` |
| `AC_SRC_OVER` | `variable` · Type: `int` · Value: `0` |
| `AD_CLOCKWISE` | `variable` · Type: `int` · Value: `2` |
| `AD_COUNTERCLOCKWISE` | `variable` · Type: `int` · Value: `1` |
| `ALERT_SYSTEM_CRITICAL` | `variable` · Type: `int` · Value: `5` |
| `ALERT_SYSTEM_ERROR` | `variable` · Type: `int` · Value: `3` |
| `ALERT_SYSTEM_INFORMATIONAL` | `variable` · Type: `int` · Value: `1` |
| `ALERT_SYSTEM_QUERY` | `variable` · Type: `int` · Value: `4` |
| `ALERT_SYSTEM_WARNING` | `variable` · Type: `int` · Value: `2` |
| `ALTERNATE` | `variable` · Type: `int` · Value: `1` |
| `ANSI_CHARSET` | `variable` · Type: `int` · Value: `0` |
| `ANSI_FIXED_FONT` | `variable` · Type: `int` · Value: `11` |
| `ANSI_VAR_FONT` | `variable` · Type: `int` · Value: `12` |
| `ANTIALIASED_QUALITY` | `variable` · Type: `int` · Value: `4` |
| `APPLICATION_ERROR_MASK` | `variable` · Type: `int` · Value: `536870912` |
| `ARABIC_CHARSET` | `variable` · Type: `int` · Value: `178` |
| `ARW_BOTTOMLEFT` | `variable` · Type: `int` · Value: `0` |
| `ARW_BOTTOMRIGHT` | `variable` · Type: `int` · Value: `1` |
| `ARW_DOWN` | `variable` · Type: `int` · Value: `4` |
| `ARW_HIDE` | `variable` · Type: `int` · Value: `8` |
| `ARW_LEFT` | `variable` · Type: `int` · Value: `0` |
| `ARW_RIGHT` | `variable` · Type: `int` · Value: `0` |
| `ARW_STARTMASK` | `variable` · Type: `int` · Value: `3` |
| `ARW_STARTRIGHT` | `variable` · Type: `int` · Value: `1` |
| `ARW_STARTTOP` | `variable` · Type: `int` · Value: `2` |
| `ARW_TOPLEFT` | `variable` · Type: `int` · Value: `2` |
| `ARW_TOPRIGHT` | `variable` · Type: `int` · Value: `3` |
| `ARW_UP` | `variable` · Type: `int` · Value: `4` |
| `ASPECTX` | `variable` · Type: `int` · Value: `40` |
| `ASPECTXY` | `variable` · Type: `int` · Value: `44` |
| `ASPECTY` | `variable` · Type: `int` · Value: `42` |
| `ASPECT_FILTERING` | `variable` · Type: `int` · Value: `1` |
| `ATF_ONOFFFEEDBACK` | `variable` · Type: `int` · Value: `2` |
| `ATF_TIMEOUTON` | `variable` · Type: `int` · Value: `1` |
| `AW_ACTIVATE` | `variable` · Type: `int` · Value: `131072` |
| `AW_BLEND` | `variable` · Type: `int` · Value: `524288` |
| `AW_CENTER` | `variable` · Type: `int` · Value: `16` |
| `AW_HIDE` | `variable` · Type: `int` · Value: `65536` |
| `AW_HOR_NEGATIVE` | `variable` · Type: `int` · Value: `2` |
| `AW_HOR_POSITIVE` | `variable` · Type: `int` · Value: `1` |
| `AW_SLIDE` | `variable` · Type: `int` · Value: `262144` |
| `AW_VER_NEGATIVE` | `variable` · Type: `int` · Value: `8` |
| `AW_VER_POSITIVE` | `variable` · Type: `int` · Value: `4` |
| `BACKUP_ALTERNATE_DATA` | `variable` · Type: `int` · Value: `4` |
| `BACKUP_DATA` | `variable` · Type: `int` · Value: `1` |
| `BACKUP_EA_DATA` | `variable` · Type: `int` · Value: `2` |
| `BACKUP_INVALID` | `variable` · Type: `int` · Value: `0` |
| `BACKUP_LINK` | `variable` · Type: `int` · Value: `5` |
| `BACKUP_OBJECT_ID` | `variable` · Type: `int` · Value: `7` |
| `BACKUP_PROPERTY_DATA` | `variable` · Type: `int` · Value: `6` |
| `BACKUP_REPARSE_DATA` | `variable` · Type: `int` · Value: `8` |
| `BACKUP_SECURITY_DATA` | `variable` · Type: `int` · Value: `3` |
| `BACKUP_SPARSE_BLOCK` | `variable` · Type: `int` · Value: `9` |
| `BALTIC_CHARSET` | `variable` · Type: `int` · Value: `186` |
| `BANDINFO` | `variable` · Type: `int` · Value: `24` |
| `BATTERY_FLAG_CHARGING` | `variable` · Type: `int` · Value: `8` |
| `BATTERY_FLAG_CRITICAL` | `variable` · Type: `int` · Value: `4` |
| `BATTERY_FLAG_HIGH` | `variable` · Type: `int` · Value: `1` |
| `BATTERY_FLAG_LOW` | `variable` · Type: `int` · Value: `2` |
| `BATTERY_FLAG_NO_BATTERY` | `variable` · Type: `int` · Value: `128` |
| `BATTERY_FLAG_UNKNOWN` | `variable` · Type: `int` · Value: `255` |
| `BATTERY_LIFE_UNKNOWN` | `variable` · Type: `int` · Value: `-1` |
| `BATTERY_PERCENTAGE_UNKNOWN` | `variable` · Type: `int` · Value: `255` |
| `BDR_INNER` | `variable` · Type: `int` · Value: `12` |
| `BDR_OUTER` | `variable` · Type: `int` · Value: `3` |
| `BDR_RAISEDINNER` | `variable` · Type: `int` · Value: `4` |
| `BDR_RAISEDOUTER` | `variable` · Type: `int` · Value: `1` |
| `BDR_SUNKENINNER` | `variable` · Type: `int` · Value: `8` |
| `BDR_SUNKENOUTER` | `variable` · Type: `int` · Value: `2` |
| `BEGIN_PATH` | `variable` · Type: `int` · Value: `4096` |
| `BF_ADJUST` | `variable` · Type: `int` · Value: `8192` |
| `BF_BOTTOM` | `variable` · Type: `int` · Value: `8` |
| `BF_BOTTOMLEFT` | `variable` · Type: `int` · Value: `9` |
| `BF_BOTTOMRIGHT` | `variable` · Type: `int` · Value: `12` |
| `BF_DIAGONAL` | `variable` · Type: `int` · Value: `16` |

### `win32clipboard`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `CF_BITMAP` | `variable` · Type: `int` · Value: `2` |
| `CF_DIB` | `variable` · Type: `int` · Value: `8` |
| `CF_DIBV5` | `variable` · Type: `int` · Value: `17` |
| `CF_DIF` | `variable` · Type: `int` · Value: `5` |
| `CF_DSPBITMAP` | `variable` · Type: `int` · Value: `130` |
| `CF_DSPENHMETAFILE` | `variable` · Type: `int` · Value: `142` |
| `CF_DSPMETAFILEPICT` | `variable` · Type: `int` · Value: `131` |
| `CF_DSPTEXT` | `variable` · Type: `int` · Value: `129` |
| `CF_ENHMETAFILE` | `variable` · Type: `int` · Value: `14` |
| `CF_HDROP` | `variable` · Type: `int` · Value: `15` |
| `CF_LOCALE` | `variable` · Type: `int` · Value: `16` |
| `CF_MAX` | `variable` · Type: `int` · Value: `18` |
| `CF_METAFILEPICT` | `variable` · Type: `int` · Value: `3` |
| `CF_OEMTEXT` | `variable` · Type: `int` · Value: `7` |
| `CF_OWNERDISPLAY` | `variable` · Type: `int` · Value: `128` |
| `CF_PALETTE` | `variable` · Type: `int` · Value: `9` |
| `CF_PENDATA` | `variable` · Type: `int` · Value: `10` |
| `CF_RIFF` | `variable` · Type: `int` · Value: `11` |
| `CF_SYLK` | `variable` · Type: `int` · Value: `4` |
| `CF_TEXT` | `variable` · Type: `int` · Value: `1` |
| `CF_TIFF` | `variable` · Type: `int` · Value: `6` |
| `CF_UNICODETEXT` | `variable` · Type: `int` · Value: `13` |
| `CF_WAVE` | `variable` · Type: `int` · Value: `12` |
| `ChangeClipboardChain()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CloseClipboard()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CountClipboardFormats()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EmptyClipboard()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EnumClipboardFormats()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardData()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardDataHandle()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardFormatName()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardOwner()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardSequenceNumber()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetClipboardViewer()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetGlobalMemory()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetOpenClipboardWindow()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `GetPriorityClipboardFormat()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `IsClipboardFormatAvailable()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `OpenClipboard()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `RegisterClipboardFormat()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `SetClipboardData()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `SetClipboardText()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `SetClipboardViewer()` | `function` · Signature: `(...)`<br>Public function/callable. |
| **`class error`** | `class` · Init: `(*args, **kw)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Common base class for all non-exit exceptions. |

### `win32com.client`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class CDispatch`** | `class` · Init: `(IDispatch, olerepr, userName=None, lazydata=None)`<br>The dynamic class used as a last resort. The purpose of this overriding of dynamic.CDispatch is to perpetuate the policy of using the makepy generated wrapper Python class instead of dynamic.CDispatch if/when possible. |
| `CastTo()` | `function` · Signature: `(ob, target, typelib=None)`<br>'Cast' a COM object to another interface |
| **`class CoClassBaseClass`** | `class` · Init: `(oobj=None)`<br>Public class. |
| **`class Constants`** | `class` · Init: `()`<br>A container for generated COM constants. |
| `Dispatch()` | `function` · Signature: `(dispatch, userName=None, resultCLSID=None, typeinfo=None, clsctx=21)`<br>Creates a Dispatch based COM object. |
| **`class DispatchBaseClass`** | `class` · Init: `(oobj=None)`<br>Public class. |
| `DispatchEx()` | `function` · Signature: `(clsid, machine=None, userName=None, resultCLSID=None, typeinfo=None, clsctx=None)`<br>Creates a Dispatch based COM object on a specific machine. |
| `DispatchWithEvents()` | `function` · Signature: `(clsid, user_event_class) -> 'EventsProxy'`<br>Create a COM object that can fire events to a user defined class. clsid -- The ProgID or CLSID of the object to create. user_event_class -- A Python class object that responds to the events. |
| **`class EventsProxy`** | `class` · Init: `(ob)`<br>Public class. |
| `GetActiveObject()` | `function` · Signature: `(Class, clsctx=23)`<br>Python friendly version of GetObject's ProgID/CLSID functionality. |
| `GetObject()` | `function` · Signature: `(Pathname=None, Class=None, clsctx=None)`<br>Mimic VB's GetObject() function. |
| `Moniker()` | `function` · Signature: `(Pathname, clsctx=23)`<br>Python friendly version of GetObject's moniker functionality. |
| `Record()` | `function` · Signature: `(name, object)`<br>Creates a new record object, given the name of the record, and an object from the same type library. |
| **`class VARIANT`** | `class` · Init: `(vt, value)` · Attrs: `value`<br>Public class. |
| `WithEvents()` | `function` · Signature: `(disp, user_event_class)`<br>Similar to DispatchWithEvents - except that the returned object is *not* also usable as the original Dispatch object - that is the returned object is not dispatchable. |
| `annotations` | `variable` · Type: `_Feature` · Value: `_Feature((3, 7, 0, 'beta', 1), None, 16777216)` |
| **`class chain`** | `class` · Init: `(*iterables)` · Attrs: `from_iterable` · Methods: `from_iterable(iterable, /)`<br>Return a chain object whose .__next__() method returns elements from the first iterable until it is exhausted, then elements from the next iterable, until all of the iterables are exhausted. |
| `constants` | `variable` · Type: `Constants` · Value: `<win32com.client.Constants object at 0x0000020A2860DD30>` |
| `getevents()` | `function` · Signature: `(clsid)`<br>Determine the default outgoing interface for a class, given either a clsid or progid. It returns a class - you can conveniently derive your own handler from this class and implement the appropriate methods. |
| `register_record_class()` | `function` · Signature: `(cls)`<br>Register a subclass of com_record to enable creation of the represented record objects. |

### `pythoncom`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ACTIVEOBJECT_STRONG` | `variable` · Type: `int` · Value: `0` |
| `ACTIVEOBJECT_WEAK` | `variable` · Type: `int` · Value: `1` |
| **`class Any`** | `class` · Init: `(*args, **kwargs)`<br>Special type indicating an unconstrained type. |
| `ArgNotFound` | `variable` · Type: `ArgNotFound` · Value: `<ArgNotFound object at 0x0000020A25E4A010>` |
| `CLSCTX_ALL` | `variable` · Type: `int` · Value: `23` |
| `CLSCTX_INPROC` | `variable` · Type: `int` · Value: `3` |
| `CLSCTX_INPROC_HANDLER` | `variable` · Type: `int` · Value: `2` |
| `CLSCTX_INPROC_SERVER` | `variable` · Type: `int` · Value: `1` |
| `CLSCTX_LOCAL_SERVER` | `variable` · Type: `int` · Value: `4` |
| `CLSCTX_REMOTE_SERVER` | `variable` · Type: `int` · Value: `16` |
| `CLSCTX_SERVER` | `variable` · Type: `int` · Value: `21` |
| `CLSID_DCOMAccessControl` | `variable` · Type: `PyIID` · Value: `IID('{0000031D-0000-0000-C000-000000000046}')` |
| `CLSID_StdComponentCategoriesMgr` | `variable` · Type: `PyIID` · Value: `IID('{0002E005-0000-0000-C000-000000000046}')` |
| `CLSID_StdGlobalInterfaceTable` | `variable` · Type: `PyIID` · Value: `IID('{00000323-0000-0000-C000-000000000046}')` |
| `COINIT_APARTMENTTHREADED` | `variable` · Type: `int` · Value: `2` |
| `COINIT_DISABLE_OLE1DDE` | `variable` · Type: `int` · Value: `4` |
| `COINIT_MULTITHREADED` | `variable` · Type: `int` · Value: `0` |
| `COINIT_SPEED_OVER_MEMORY` | `variable` · Type: `int` · Value: `8` |
| `COWAIT_ALERTABLE` | `variable` · Type: `int` · Value: `2` |
| `COWAIT_WAITALL` | `variable` · Type: `int` · Value: `1` |
| `CoCreateFreeThreadedMarshaler()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoCreateInstance()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoCreateInstanceEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoDisableCallCancellation()` | `function` · Signature: `()`<br>Public function/callable. |
| `CoEnableCallCancellation()` | `function` · Signature: `()`<br>Public function/callable. |
| `CoFreeUnusedLibraries()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoGetCallContext()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoGetCancelObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoGetInterfaceAndReleaseStream()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoGetObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoGetObjectContext()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoInitialize()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoInitializeEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoInitializeSecurity()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoMarshalInterThreadInterfaceInStream()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoMarshalInterface()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoRegisterClassObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoReleaseMarshalData()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoResumeClassObjects()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoRevokeClassObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoSetCancelObject()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoTreatAsClass()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoUninitialize()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoUnmarshalInterface()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CoWaitForMultipleHandles()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `Connect()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateBindCtx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateFileMoniker()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateGuid()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateILockBytesOnHGlobal()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateItemMoniker()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreatePointerMoniker()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateStreamOnHGlobal()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateTypeLib()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateTypeLib2()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `CreateURLMonikerEx()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `DATADIR_GET` | `variable` · Type: `int` · Value: `1` |
| `DATADIR_SET` | `variable` · Type: `int` · Value: `2` |
| `DESCKIND_FUNCDESC` | `variable` · Type: `int` · Value: `1` |
| `DESCKIND_VARDESC` | `variable` · Type: `int` · Value: `2` |
| `DISPATCH_METHOD` | `variable` · Type: `int` · Value: `1` |
| `DISPATCH_PROPERTYGET` | `variable` · Type: `int` · Value: `2` |
| `DISPATCH_PROPERTYPUT` | `variable` · Type: `int` · Value: `4` |
| `DISPATCH_PROPERTYPUTREF` | `variable` · Type: `int` · Value: `8` |
| `DISPID_COLLECT` | `variable` · Type: `int` · Value: `-8` |
| `DISPID_CONSTRUCTOR` | `variable` · Type: `int` · Value: `-6` |
| `DISPID_DESTRUCTOR` | `variable` · Type: `int` · Value: `-7` |
| `DISPID_EVALUATE` | `variable` · Type: `int` · Value: `-5` |
| `DISPID_NEWENUM` | `variable` · Type: `int` · Value: `-4` |
| `DISPID_PROPERTYPUT` | `variable` · Type: `int` · Value: `-3` |
| `DISPID_STARTENUM` | `variable` · Type: `int` · Value: `-1` |
| `DISPID_THIS` | `variable` · Type: `int` · Value: `-613` |
| `DISPID_UNKNOWN` | `variable` · Type: `int` · Value: `-1` |
| `DISPID_VALUE` | `variable` · Type: `int` · Value: `0` |
| `DVASPECT_CONTENT` | `variable` · Type: `int` · Value: `1` |
| `DVASPECT_DOCPRINT` | `variable` · Type: `int` · Value: `8` |
| `DVASPECT_ICON` | `variable` · Type: `int` · Value: `4` |
| `DVASPECT_THUMBNAIL` | `variable` · Type: `int` · Value: `2` |
| `DoDragDrop()` | `function` · Signature: `(...)`<br>Public function/callable. |
| `EOAC_ACCESS_CONTROL` | `variable` · Type: `int` · Value: `4` |
| `EOAC_ANY_AUTHORITY` | `variable` · Type: `int` · Value: `128` |
| `EOAC_APPID` | `variable` · Type: `int` · Value: `8` |
| `EOAC_AUTO_IMPERSONATE` | `variable` · Type: `int` · Value: `1024` |
| `EOAC_DEFAULT` | `variable` · Type: `int` · Value: `2048` |
| `EOAC_DISABLE_AAA` | `variable` · Type: `int` · Value: `4096` |
| `EOAC_DYNAMIC` | `variable` · Type: `int` · Value: `16` |
| `EOAC_DYNAMIC_CLOAKING` | `variable` · Type: `int` · Value: `64` |
| `EOAC_MAKE_FULLSIC` | `variable` · Type: `int` · Value: `256` |
| `EOAC_MUTUAL_AUTH` | `variable` · Type: `int` · Value: `1` |
| `EOAC_NONE` | `variable` · Type: `int` · Value: `0` |
