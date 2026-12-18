# External & Third-Party Packages Reference (`raphael`)

Agent reference index for every PyPI package, dev/build tool, and external CLI/system dependency used in `raphael`. Each `.md` file provides two-column reference tables (**Function Name / Variable** | **Attributes & Description**).

## 1. Third-Party Runtime PyPI Packages

| Package | Version, Scope & Purpose |
| :--- | :--- |
| [`PySide6-Essentials`](./pyside6.md) | `>=6.10.0` *(installed: `6.12.1`)* · 328 documented items<br>Cross-platform Qt6 GUI framework powering Raphael's HUD overlay, main window, settings dialog, music panel, and system tray. |
| [`mistune`](./mistune.md) | `>=3.3.0` *(installed: `3.4.0`)* · 14 documented items<br>Fast Markdown parser and HTML renderer for formatting assistant responses in the HUD. |
| [`openai`](./openai.md) | `>=3.0.0` *(installed: `3.60.0`)* · 57 documented items<br>Official OpenAI Python SDK used for LLM chat completions, streaming, and OpenAI-compatible provider endpoints. |
| [`httpx`](./httpx.md) | `>=0.28.0` *(installed: `0.29.0`)* · 70 documented items<br>Async/sync HTTP client (with HTTP/2 support via `[http2]`) for LLM API calls, web fetching, and endpoint health checks. |
| [`h2`](./h2.md) | `>=4.1.0` *(installed: `4.4.1`)* · 68 documented items<br>Pure-Python HTTP/2 protocol state machine required by `httpx[http2]`. |
| [`requests`](./requests.md) | `>=2.32.0` *(installed: `2.34.2`)* · 23 documented items<br>Synchronous HTTP client for web requests, model/update checks, and external API integrations. |
| [`mcp`](./mcp.md) | `>=2.0.0` *(installed: `2.3.0`)* · 130 documented items<br>Model Context Protocol (MCP) Python SDK for `raphael_mcp_server.py` and stdio MCP client/server communication. |
| [`pywin32`](./pywin32.md) | `>=306 (Windows only)` *(installed: `312`)* · 424 documented items<br>Windows API bindings (`win32api`, `win32gui`, `win32con`, `win32clipboard`, `win32com.client`, `pythoncom`) for window management, clipboard, and COM automation. |
| [`pycaw`](./pycaw.md) | `>=20260921 (Windows only)` *(installed: `20260927`)* · 47 documented items<br>Python Core Audio Windows library for system volume, mute control, and audio session management. |
| [`comtypes`](./comtypes.md) | `>=1.4.0 (Windows only)` *(installed: `1.5.0`)* · 90 documented items<br>Pure-Python COM client/server package used alongside `pycaw` for Windows Core Audio interfaces. |
| [`psutil`](./psutil.md) | `>=5.9.0` *(installed: `7.2.2`)* · 88 documented items<br>Cross-platform process, CPU, memory, disk, network, and battery inspection. |
| [`pygetwindow`](./pygetwindow.md) | `>=0.0.9` *(installed: `0.0.9`)* · 14 documented items<br>Cross-platform window enumeration, focus, move, resize, and minimize/maximize helpers. |
| [`pyperclip`](./pyperclip.md) | `>=1.8.2` *(installed: `1.11.0`)* · 4 documented items<br>Cross-platform clipboard read/write utilities. |
| [`mss`](./mss.md) | `>=9.0.1` *(installed: `10.2.0`)* · 4 documented items<br>Fast multi-monitor screen capture for vision/screenshot tools. |
| [`Pillow`](./pillow.md) | `>=12.0.0` *(installed: `13.0.0`)* · 102 documented items<br>Python Imaging Library (`PIL`) for screenshot processing, icon/image manipulation, and format conversion. |
| [`matplotlib`](./matplotlib.md) | `>=3.8.0` *(installed: `3.11.2`)* · 90 documented items<br>2D plotting library for charts and market/analytics visualizations. |
| [`plotly`](./plotly.md) | `>=7.0.0` *(installed: `7.2.0`)* · 75 documented items<br>Interactive HTML/JS charting (`plotly.graph_objects`) for analytics and market profile visualizations. |
| [`numpy`](./numpy.md) | `>=2.5.0` *(installed: `2.5.5`)* · 90 documented items<br>Numerical array computing for audio buffers, VAD/STT signal processing, and analytics. |
| [`edge-tts`](./edge-tts.md) | `>=7.2.0` *(installed: `7.3.1`)* · 6 documented items<br>Microsoft Edge neural text-to-speech synthesis for Raphael's voice output. |
| [`sounddevice`](./sounddevice.md) | `>=0.4.6` *(installed: `0.5.6`)* · 28 documented items<br>PortAudio bindings for low-latency microphone capture and audio playback. |
| [`miniaudio`](./miniaudio.md) | `>=1.7.0` *(installed: `1.73`)* · 90 documented items<br>Audio decoding and playback (`miniaudio`) for TTS/music streams. |
| [`onnxruntime`](./onnxruntime.md) | `>=1.30.0` *(installed: `1.32.0`)* · 65 documented items<br>ONNX Runtime inference engine for local Silero VAD and speech-to-text models. |
| [`playwright`](./playwright.md) | `>=1.60.0` *(installed: `1.65.2`)* · 58 documented items<br>Browser automation (`playwright.sync_api`) for web navigation, form interaction, and scraping. |
| [`ddgs`](./ddgs.md) | `>=9.16.0` *(installed: `9.16.1`)* · 1 documented items<br>DuckDuckGo Search client (`DDGS`) for web, news, and image search. |
| [`beautifulsoup4`](./beautifulsoup4.md) | `>=4.12.0` *(installed: `4.15.0`)* · 22 documented items<br>HTML/XML parsing and DOM extraction (`BeautifulSoup`) for web content extraction. |
| [`pdfplumber`](./pdfplumber.md) | `>=0.11.0` *(installed: `0.11.11`)* · 3 documented items<br>PDF text, layout, and table extraction. |
| [`pypdf`](./pypdf.md) | `>=7.0.0` *(installed: `7.2.0`)* · 18 documented items<br>Pure-Python PDF reading, merging, splitting, and metadata inspection. |
| [`python-docx`](./python-docx.md) | `>=1.1.0` *(installed: `1.2.0`)* · 1 documented items<br>Word `.docx` document reading and creation. |
| [`python-pptx`](./python-pptx.md) | `>=0.6.23` *(installed: `1.0.2`)* · 1 documented items<br>PowerPoint `.pptx` presentation reading and creation. |
| [`openpyxl`](./openpyxl.md) | `>=3.1.0` *(installed: `3.1.5`)* · 7 documented items<br>Excel `.xlsx` workbook reading, authoring, and formatting. |
| [`mutagen`](./mutagen.md) | `>=1.47.0` *(installed: `1.48.1`)* · 9 documented items<br>Audio metadata/tag reading and editing for MP3, FLAC, OGG, and MP4/M4A files. |
| [`yt-dlp`](./yt-dlp.md) | `>=2026.8.0` *(installed: `2026.11.23`)* · 5 documented items<br>Media/YouTube metadata extraction and audio/video downloading. |
| [`ffmpeg-python`](./ffmpeg-python.md) | `>=0.2.0` *(installed: `0.2.0`)* · 27 documented items<br>Pythonic FFmpeg filter graph and media transcoding wrapper. |
| [`croniter`](./croniter.md) | `>=6.0.0` *(installed: `7.0.0`)* · 17 documented items<br>Cron expression parsing and next-run scheduling calculations. |
| [`yfinance`](./yfinance.md) | `>=1.7.0` *(installed: `1.8.0`)* · 22 documented items<br>Yahoo Finance market data, ticker quotes, and historical OHLCV retrieval. |
| [`plyer`](./plyer.md) | `>=2.0.0` *(installed: `2.1.0`)* · 35 documented items<br>Cross-platform desktop notifications (`notification.notify`). |
| [`pandas`](./pandas.md) | `>=3.0.0` *(installed: `3.1.1`)* · 90 documented items<br>Tabular DataFrame manipulation and time-series analysis for stock/market analytics. |
| [`schedule`](./schedule.md) | `>=1.2.0` *(installed: `1.2.2`)* · 24 documented items<br>Lightweight in-process periodic job scheduling. |
| [`seaborn`](./seaborn.md) | `>=0.13.0` *(installed: `0.13.2`)* · 66 documented items<br>Statistical data visualization built on Matplotlib. |

## 2. Development, Testing & Build Packages

| Package | Version, Scope & Purpose |
| :--- | :--- |
| [`pytest`](./pytest.md) | `>=9.0.0` *(installed: `9.2.0`)* · 90 documented items<br>Test runner, fixtures, parametrization, and exception assertions. |
| [`ruff`](./ruff.md) | `>=0.16.0` *(installed: `0.17.6`)* · 7 documented items<br>Fast Python linter and formatter configured in `[tool.ruff]` in `pyproject.toml`. |
| [`mypy`](./mypy.md) | `>=1.8.0` *(not installed)* · 4 documented items<br>Static type checker configured in `[tool.mypy]` in `pyproject.toml` (not currently installed in env; `2.4.1` available on PyPI). |
| [`pyinstaller`](./pyinstaller.md) | `>=6.0.0` *(not installed)* · 4 documented items<br>Freezes Raphael into a standalone Windows executable using `raphael.spec` and `build_app.py` (not currently installed in env; `6.22.3` available on PyPI). |
| [`setuptools`](./setuptools.md) | `>=68.0` *(not installed)* · 3 documented items<br>PEP 517 build backend declared in `[build-system]` of `pyproject.toml`. |

## 3. External CLIs, Desktop Apps & System Tools

| External Package / Tool | Prerequisite & Purpose |
| :--- | :--- |
| [`git (Git CLI)`](./git.md) | `winget install --id Git.Git -e` · 5 commands/vars<br>Local Git CLI used for repository inspection, diffs, status, commits, and self-update checks. |
| [`ffmpeg & ffprobe`](./ffmpeg.md) | `winget install --id Gyan.FFmpeg -e` · 2 commands/vars<br>Media transcoding, audio extraction, and stream duration/metadata probing used by music player and file processor. |
| [`ollama (Ollama CLI / Local LLM)`](./ollama.md) | `winget install --id Ollama.Ollama -e` · 3 commands/vars<br>Local LLM runtime for offline model inference, model discovery, and hardware detection. |
| [`Rust & Cargo (`cargo`, `rustc`)`](./rust-cargo.md) | `winget install --id Rustlang.Rustup -e` · 3 commands/vars<br>Rust toolchain used by `build_hybrid.py` and `crates/raphael_core` (PyO3 SIMD native extension). |
| [`Inno Setup (`iscc`)`](./inno-setup.md) | `winget install --id JRSoftware.InnoSetup -e` · 1 commands/vars<br>Windows installer compiler invoked by `build_app.py` with `raphael.iss` to produce the setup `.exe`. |
| [`Windows Shells (`powershell`, `cmd.exe`, `pip`)`](./windows-shells.md) | `Built-in Windows / Python toolchain` · 3 commands/vars<br>System shells and Python package runner invoked by native system, desktop, and dev tools. |
