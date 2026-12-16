"""TTS voice configuration tools."""

from modules.tts import list_voices as _list_voices


def get_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": "tts_list_voices",
                "description": "List all voices available from the installed text-to-speech backends. Use the returned voice names with tts_set_voice to change how Raphael sounds.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "tts_set_voice",
                "description": "Persistently select which text-to-speech voice Raphael uses for all future speech output until changed again. The voice name must come from tts_list_voices.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "voice": {
                            "type": "string",
                            "description": "The voice name to use for all future speech output",
                        }
                    },
                    "required": ["voice"],
                },
            },
        },
    ]


def tts_list_voices() -> str:
    """Return the list of available TTS voices as a formatted string."""
    voices = _list_voices()
    if not voices:
        return "No text-to-speech voices are currently available."
    preview = ", ".join(voices)
    return f"Available TTS voices ({len(voices)}): {preview}"


def tts_set_voice(voice: str) -> str:
    """Persist the chosen voice for all future speech output."""
    from orchestrator.runtime_state import state
    candidates = _list_voices()
    if voice not in candidates:
        sample = ", ".join(candidates[:8]) if candidates else "(none available)"
        return f"Error: voice '{voice}' not found. Available voices: {sample}"
    state.tts_voice = voice
    return f"TTS voice set to: {voice}"
