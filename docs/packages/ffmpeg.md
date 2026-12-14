# `ffmpeg & ffprobe`

> Media transcoding, audio extraction, and stream duration/metadata probing used by music player and file processor.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id Gyan.FFmpeg -e` |
| **Used By (`raphael`)** | `actions/file_processor.py`, `audio/music_library.py`, `audio/music_player.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ffmpeg -i <input> ...` | `CLI command` · Convert/extract audio or video streams. |
| `ffprobe -v quiet -print_format json -show_format -show_streams <file>` | `CLI command` · Probe audio duration, codec, and stream metadata. |
