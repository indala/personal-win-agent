# `sounddevice` (>=0.4.6)

> PortAudio bindings for low-latency microphone capture and audio playback.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=0.4.6` |
| **Installed Version** | `0.5.6` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |
| **Repo Imports (9)** | `audio/music_player.py`; `modules/stt.py`; `modules/stt_backends/cloud.py`; `modules/stt_backends/isolated.py`; `modules/stt_backends/moonshine.py` *(+4 more)* |

## Symbols Used Directly in `raphael`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `sounddevice.CallbackStop` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt_backends/cloud.py`, `modules/stt_backends/moonshine.py` |
| `sounddevice.InputStream` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt_backends/cloud.py`, `modules/stt_backends/moonshine.py`, `modules/voice_pipeline.py`, `test_stt.py` |
| `sounddevice.OutputStream` | `symbol` · Used directly in `raphael`.<br>**Used in:** `audio/music_player.py` |
| `sounddevice.PortAudioError` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt_backends/cloud.py` |
| `sounddevice.get_stream` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_engines.py` |
| `sounddevice.play` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts_engines.py` |
| `sounddevice.query_devices` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt.py`, `modules/stt_backends/cloud.py`, `modules/stt_backends/isolated.py`, `modules/voice_pipeline.py` |
| `sounddevice.rec` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt.py` |
| `sounddevice.stop` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/tts.py`, `modules/tts_engines.py` |
| `sounddevice.wait` | `symbol` · Used directly in `raphael`.<br>**Used in:** `modules/stt.py` |

## Public Functions, Classes & Variables

### `sounddevice`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class AsioSettings`** | `class` · Init: `(channel_selectors)`<br>Public class. |
| **`class CallbackAbort`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Exception to be raised by the user to abort callback processing. |
| **`class CallbackFlags`** | `class` · Init: `(flags=0)` · Attrs: `input_overflow`, `input_underflow`, `output_overflow`, `output_underflow`, `priming_output`<br>Flag bits for the *status* argument to a stream *callback*. |
| **`class CallbackStop`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Exception to be raised by the user to stop callback processing. |
| **`class CoreAudioSettings`** | `class` · Init: `(channel_map=None, change_device_parameters=False, fail_if_conversion_required=False, conversion_quality='max')`<br>Public class. |
| **`class DeviceList`** | `class` · Init: `(iterable=(), /)` · Attrs: `count`, `index` · Methods: `count(self, value, /)`, `index(self, value, start=0, stop=9223372036854775807, /)`<br>A list with information about all available audio devices. |
| **`class InputStream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Stream for input only. See __init__() and Stream. |
| **`class OutputStream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Stream for output only. See __init__() and Stream. |
| **`class PortAudioError`** | `class` · Init: `(...)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>This exception will be raised on PortAudio errors. |
| **`class RawInputStream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Raw stream for recording only. See __init__() and RawStream. |
| **`class RawOutputStream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Raw stream for playback only. See __init__() and RawStream. |
| **`class RawStream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Raw stream for playback and recording. See __init__(). |
| **`class Stream`** | `class` · Init: `(samplerate=None, blocksize=None, device=None, channels=None, dtype=None, latency=None, extra_settings=None, callback=None, finished_callback=None, clip_off=None, dither_off=None, never_drop_input=None, prime_output_b...` · Attrs: `abort`, `active`, `blocksize`, `channels`, `close`, `closed`, `cpu_load`, `device`, `dtype`, `latency` · Methods: `abort(self, ignore_errors=True)`, `close(self, ignore_errors=True)`<br>Stream for input and output. See __init__(). |
| **`class WasapiSettings`** | `class` · Init: `(exclusive=False, auto_convert=False, explicit_sample_format=False)`<br>Public class. |
| `check_input_settings()` | `function` · Signature: `(device=None, channels=None, dtype=None, extra_settings=None, samplerate=None)`<br>Check if given input device settings are supported. |
| `check_output_settings()` | `function` · Signature: `(device=None, channels=None, dtype=None, extra_settings=None, samplerate=None)`<br>Check if given output device settings are supported. |
| `default` | `variable` · Type: `default` · Value: `<sounddevice.default object at 0x0000020A4AB663C0>` |
| `get_portaudio_version()` | `function` · Signature: `()`<br>Get version information for the PortAudio library. |
| `get_status()` | `function` · Signature: `()`<br>Get info about over-/underflows in `play()`/`rec()`/`playrec()`. |
| `get_stream()` | `function` · Signature: `()`<br>Get a reference to the current stream. |
| `play()` | `function` · Signature: `(data, samplerate=None, mapping=None, blocking=False, loop=False, **kwargs)`<br>Play back a NumPy array containing audio data. |
| `playrec()` | `function` · Signature: `(data, samplerate=None, channels=None, dtype=None, out=None, input_mapping=None, output_mapping=None, blocking=False, **kwargs)`<br>Simultaneous playback and recording of NumPy arrays. |
| `query_devices()` | `function` · Signature: `(device=None, kind=None) -> Ellipsis`<br>Return information about available devices. |
| `query_hostapis()` | `function` · Signature: `(index=None) -> Ellipsis`<br>Return information about available host APIs. |
| `rec()` | `function` · Signature: `(frames=None, samplerate=None, channels=None, dtype=None, out=None, mapping=None, blocking=False, **kwargs)`<br>Record audio data into a NumPy array. |
| `sleep()` | `function` · Signature: `(msec)`<br>Put the caller to sleep for at least *msec* milliseconds. |
| `stop()` | `function` · Signature: `(ignore_errors=True)`<br>Stop playback/recording. |
| `wait()` | `function` · Signature: `(ignore_errors=True)`<br>Wait for `play()`/`rec()`/`playrec()` to be finished. |
