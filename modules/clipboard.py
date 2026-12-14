"""
Clipboard module.
Read/write clipboard for text, images, and files using pyperclip and win32clipboard.
"""

import logging

import pyperclip

logger = logging.getLogger(__name__)


def copy_text(text: str) -> bool:
    """Copy text to clipboard."""
    try:
        pyperclip.copy(text)
        return True
    except Exception as e:
        logger.error("Copy failed: %s", e)
        return False


def paste_text() -> str:
    """Read text from clipboard."""
    try:
        return pyperclip.paste()  # type: ignore[no-any-return]
    except Exception as e:
        logger.error("Paste failed: %s", e)
        return ""


def copy_image(image_path: str) -> bool:
    """Copy an image file to the Windows clipboard via win32clipboard (CF_DIB)."""
    import io

    import win32clipboard
    from PIL import Image

    try:
        image = Image.open(image_path)
        output = io.BytesIO()
        # BMP without the 14-byte file header = DIB format
        image.convert("RGB").save(output, "BMP")
        dib_data = output.getvalue()[14:]
        output.close()

        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)
        finally:
            win32clipboard.CloseClipboard()
        return True
    except Exception as e:
        logger.error("Copy image failed: %s", e)
        return False


def get_file_list() -> list[str] | None:
    """Get list of file paths from clipboard (CF_HDROP)."""
    import win32clipboard

    try:
        if not win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_HDROP):
            return None
        win32clipboard.OpenClipboard()
        try:
            files = win32clipboard.GetClipboardData(win32clipboard.CF_HDROP)
            return list(files) if files else None
        finally:
            win32clipboard.CloseClipboard()
    except Exception:
        return None


def has_files() -> bool:
    """Check if clipboard contains file drop list."""
    import win32clipboard

    try:
        return bool(win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_HDROP))
    except Exception:
        return False
