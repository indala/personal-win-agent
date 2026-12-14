"""Audio playback module.

Plays local audio files via Windows MCI (winmm.dll) and stops playback.
"""

import ctypes
import logging

logger = logging.getLogger(__name__)

_ALIAS = "raphael_audio"


def _mci(cmd: str) -> int:
    return int(ctypes.windll.winmm.mciSendStringW(cmd, None, 0, 0))


def play_file(path: str) -> bool:
    """Play a local audio file via Windows MCI. Returns True if launched."""
    try:
        _mci(f"close {_ALIAS}")
        err = _mci(f'open "{path}" type mpegvideo alias {_ALIAS}')
        if err != 0:
            logger.error("MCI open failed (code %d) for %s", err, path)
            return False
        err = _mci(f"play {_ALIAS}")
        if err != 0:
            logger.error("MCI play failed (code %d) for %s", err, path)
            return False
        return True
    except Exception as e:
        logger.error("MCI play_file failed: %s", e)
        return False


def stop() -> bool:
    """Stop all MCI audio playback. Returns True if successful."""
    try:
        _mci(f"stop {_ALIAS}")
        _mci(f"close {_ALIAS}")
        return True
    except Exception as e:
        logger.error("MCI stop failed: %s", e)
        return False
