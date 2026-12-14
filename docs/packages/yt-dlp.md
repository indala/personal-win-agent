# `yt-dlp` (>=2026.8.0)

> Media/YouTube metadata extraction and audio/video downloading.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Third-Party Runtime |
| **Version Constraint** | `>=2026.8.0` |
| **Installed Version** | `2026.11.23` |
| **Declared / Referenced In** | `requirements.txt`, `pyproject.toml` |

## Public Functions, Classes & Variables

### `yt_dlp`

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| **`class YoutubeDL`** | `class` · Init: `(params=None, auto_init=True)` · Attrs: `Styles`, `add_close_hook`, `add_default_extra_info`, `add_default_info_extractors`, `add_extra_info`, `add_info_extractor`, `add_post_hook`, `add_post_processor`, `add_postprocessor_hook`, `add_progress_hook` · Methods: `add_close_hook(self, ch)`, `add_default_extra_info(self, ie_result, ie, url)`, `add_default_info_extractors(self)`, `add_extra_info(info_dict, extra_info)`, `add_info_extractor(self, ie)`, `add_post_hook(self, ph)`<br>YoutubeDL class. |
| `gen_extractors()` | `function` · Signature: `()`<br>Return a list of an instance of every supported extractor. The order does matter; the first extractor matched is the one handling the URL. |
| `list_extractors()` | `function` · Signature: `(age_limit=None)`<br>Return a list of extractor instances that are suitable for the given age, sorted by extractor name |
| `main()` | `function` · Signature: `(argv=None)`<br>Public function/callable. |
| `parse_options()` | `function` · Signature: `(argv=None)`<br>@returns ParsedOptions(parser, opts, urls, ydl_opts) |
