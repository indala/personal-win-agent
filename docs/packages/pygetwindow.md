# `pygetwindow` (>=0.0.9)

> Cross-platform window enumeration, focus, move, resize, and minimize/maximize helpers.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=0.0.9` |
| **Installed Version** | `0.0.9` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `modules/ui_control.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `pygetwindow.getAllWindows` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/ui_control.py` |
| `pygetwindow.getWindowsWithTitle` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/ui_control.py` |

## Public Functions, Classes & Variables

### `pygetwindow`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class BaseWindow`** | `class` · Init: `()` · Attrs: `activate`, `area`, `bottom`, `bottomleft`, `bottomright`, `box`, `center`, `centerx`, `centery`, `close` · Methods: `activate(self)`, `close(self)`<br>Public class. |
| **`class Point`** | `class` · Init: `(x, y)` · Attrs: `count`, `index`, `x`, `y` · Methods: `count(self, value, /)`, `index(self, value, start=0, stop=9223372036854775807, /)`<br>Point(x, y) |
| **`class PyGetWindowException`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Base class for exceptions raised when PyGetWindow functions encounter a problem. If PyGetWindow raises an exception that isn't this class, that indicates a bug in the module. |
| **`class Rect`** | `class` · Init: `(left, top, right, bottom)` · Attrs: `bottom`, `count`, `index`, `left`, `right`, `top` · Methods: `count(self, value, /)`, `index(self, value, start=0, stop=9223372036854775807, /)`<br>Rect(left, top, right, bottom) |
| **`class Size`** | `class` · Init: `(width, height)` · Attrs: `count`, `height`, `index`, `width` · Methods: `count(self, value, /)`, `index(self, value, start=0, stop=9223372036854775807, /)`<br>Size(width, height) |
| **`class Win32Window`** | `class` · Init: `(hWnd)` · Attrs: `activate`, `area`, `bottom`, `bottomleft`, `bottomright`, `box`, `center`, `centerx`, `centery`, `close` · Methods: `activate(self)`, `close(self)`<br>Public class. |
| **`class Window`** | `class` · Init: `(hWnd)` · Attrs: `activate`, `area`, `bottom`, `bottomleft`, `bottomright`, `box`, `center`, `centerx`, `centery`, `close` · Methods: `activate(self)`, `close(self)`<br>Public class. |
| `getActiveWindow()` | `function` · Signature: `()`<br>Returns a Window object of the currently active (focused) Window. |
| `getActiveWindowTitle()` | `function` · Signature: `()`<br>Returns a string of the title text of the currently active (focused) Window. |
| `getAllTitles()` | `function` · Signature: `()`<br>Returns a list of strings of window titles for all visible windows. |
| `getAllWindows()` | `function` · Signature: `()`<br>Returns a list of Window objects for all visible windows. |
| `getWindowsAt()` | `function` · Signature: `(x, y)`<br>Returns a list of Window objects whose windows contain the point ``(x, y)``. |
| `getWindowsWithTitle()` | `function` · Signature: `(title)`<br>Returns a list of Window objects that substring match ``title`` in their title text. |
| `pointInRect()` | `function` · Signature: `(x, y, left, top, width, height)`<br>Returns ``True`` if the ``(x, y)`` point is within the box described by ``(left, top, width, height)``. |
