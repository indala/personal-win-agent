# `ffmpeg-python` (>=0.2.0)

> Pythonic FFmpeg filter graph and media transcoding wrapper.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=0.2.0` |
| **Installed Version** | `0.2.0` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |

## Public Functions, Classes & Variables

### `ffmpeg`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class Error`** | `class` · Init: `(cmd, stdout, stderr)` · Attrs: `add_note`, `args`, `with_traceback` · Methods: `add_note(self, note, /)`, `with_traceback(self, tb, /)`<br>Common base class for all non-exit exceptions. |
| **`class Stream`** | `class` · Init: `(upstream_node, upstream_label, node_types, upstream_selector=None)` · Attrs: `audio`, `video`, `view` · Methods: `view(stream_spec, detail=False, filename=None, pipe=False, **kwargs)`<br>Represents the outgoing edge of an upstream node; may be used to create more downstream nodes. |
| `colorchannelmixer()` | `function` · Signature: `(stream, *args, **kwargs)`<br>Adjust video input frames by re-mixing color channels. |
| `compile()` | `function` · Signature: `(stream_spec, cmd='ffmpeg', overwrite_output=False)`<br>Build command-line for invoking ffmpeg. |
| `concat()` | `function` · Signature: `(*streams, **kwargs)`<br>Concatenate audio and video streams, joining them together one after the other. |
| `crop()` | `function` · Signature: `(stream, x, y, width, height, **kwargs)`<br>Crop the input video. |
| `drawbox()` | `function` · Signature: `(stream, x, y, width, height, color, thickness=None, **kwargs)`<br>Draw a colored box on the input image. |
| `drawtext()` | `function` · Signature: `(stream, text=None, x=0, y=0, escape_text=True, **kwargs)`<br>Draw a text string or text from a specified file on top of a video, using the libfreetype library. |
| `filter()` | `function` · Signature: `(stream_spec, filter_name, *args, **kwargs)`<br>Apply custom filter. |
| `filter_()` | `function` · Signature: `(stream_spec, filter_name, *args, **kwargs)`<br>Alternate name for ``filter``, so as to not collide with the built-in python ``filter`` operator. |
| `filter_multi_output()` | `function` · Signature: `(stream_spec, filter_name, *args, **kwargs)`<br>Apply custom filter with one or more outputs. |
| `get_args()` | `function` · Signature: `(stream_spec, overwrite_output=False)`<br>Build command-line arguments to be passed to ffmpeg. |
| `hflip()` | `function` · Signature: `(stream)`<br>Flip the input video horizontally. |
| `hue()` | `function` · Signature: `(stream, **kwargs)`<br>Modify the hue and/or the saturation of the input. |
| `input()` | `function` · Signature: `(filename, **kwargs)`<br>Input file URL (ffmpeg ``-i`` option) |
| `merge_outputs()` | `function` · Signature: `(*streams)`<br>Include all given outputs in one ffmpeg command line |
| `output()` | `function` · Signature: `(*streams_and_filename, **kwargs)`<br>Output file URL |
| `overlay()` | `function` · Signature: `(main_parent_node, overlay_parent_node, eof_action='repeat', **kwargs)`<br>Overlay one video on top of another. |
| `overwrite_output()` | `function` · Signature: `(stream)`<br>Overwrite output files without asking (ffmpeg ``-y`` option) |
| `probe()` | `function` · Signature: `(filename, cmd='ffprobe', **kwargs)`<br>Run ffprobe on the specified file and return a JSON representation of the output. |
| `run()` | `function` · Signature: `(stream_spec, cmd='ffmpeg', capture_stdout=False, capture_stderr=False, input=None, quiet=False, overwrite_output=False)`<br>Invoke ffmpeg for the supplied node graph. |
| `run_async()` | `function` · Signature: `(stream_spec, cmd='ffmpeg', pipe_stdin=False, pipe_stdout=False, pipe_stderr=False, quiet=False, overwrite_output=False)`<br>Asynchronously invoke ffmpeg for the supplied node graph. |
| `setpts()` | `function` · Signature: `(stream, expr)`<br>Change the PTS (presentation timestamp) of the input frames. |
| `trim()` | `function` · Signature: `(stream, **kwargs)`<br>Trim the input so that the output contains one continuous subpart of the input. |
| `vflip()` | `function` · Signature: `(stream)`<br>Flip the input video vertically. |
| `view()` | `function` · Signature: `(stream_spec, detail=False, filename=None, pipe=False, **kwargs)`<br>Public function/callable. |
| `zoompan()` | `function` · Signature: `(stream, **kwargs)`<br>Apply Zoom & Pan effect. |
