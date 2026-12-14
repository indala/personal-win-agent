# `edge-tts` (>=7.2.0)

> Microsoft Edge neural text-to-speech synthesis for Raphael's voice output.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=7.2.0` |
| **Installed Version** | `7.3.1` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (1)** | `modules/tts_backends/edgetts_backend.py` |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `edge_tts.Communicate` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_backends/edgetts_backend.py` |
| `edge_tts.list_voices` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_backends/edgetts_backend.py` |

## Public Functions, Classes & Variables

### `edge_tts`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class Communicate`** | `class` · Init: `(text: str, voice: str = 'en-US-EmmaMultilingualNeural', *, rate: str = '+0%', volume: str = '+0%', pitch: str = '+0Hz', boundary: Literal['WordBoundary', 'SentenceBoundary'] = 'SentenceBoundary', connector: aiohttp.c...` · Attrs: `save`, `save_sync`, `stream`, `stream_sync` · Methods: `save(self, audio_fname: str \| bytes, metadata_fname: str \| bytes \| None = None) -> None`, `save_sync(self, audio_fname: str \| bytes, metadata_fname: str \| bytes \| None = None) -> None`, `stream(self) -> AsyncGenerator[edge_tts.typing.TTSChunk, NoneType]`, `stream_sync(self) -> Generator[edge_tts.typing.TTSChunk, NoneType, NoneType]`<br>Communicate with the service. |
| **`class SubMaker`** | `class` · Init: `() -> None` · Attrs: `feed`, `get_srt` · Methods: `feed(self, msg: edge_tts.typing.TTSChunk) -> None`, `get_srt(self) -> str`<br>SubMaker is used to generate subtitles from WordBoundary and SentenceBoundary messages. |
| **`class VoicesManager`** | `class` · Init: `() -> None` · Attrs: `create`, `find` · Methods: `create(custom_voices: List[edge_tts.typing.Voice] \| None = None) -> 'VoicesManager'`, `find(self, **kwargs: Unpack[edge_tts.typing.VoicesManagerFind]) -> List[edge_tts.typing.VoicesManagerVoice]`<br>A class to find the correct voice based on their attributes. |
| `__version__` | `variable` · Type: `str` · Value: `'7.3.1'` |
| `__version_info__` | `variable` · Type: `tuple` · Value: `(7, 3, 1)` |
| `list_voices()` | `function` · Signature: `(*, connector: aiohttp.connector.BaseConnector \| None = None, proxy: str \| None = None) -> List[edge_tts.typing.Voice]`<br>List all available voices and their attributes. |
