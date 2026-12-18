# `raphael` Packages Index (Agent Reference)

Master index of all **50** third-party PyPI packages, development/build tools, and external CLIs/system dependencies used across `raphael`. Click any package name to open its symbol-level reference (`Function Name / Variable` | `Attributes & Description`).

> Also see [`docs/packages/README.md`](./README.md) for category summaries.

---

## 1. Master Index (All Packages & External Tools)

| Package | Category | Version / Prerequisite | Used By (`raphael`) |
| :--- | :--- | :--- | :--- |
| [`PySide6-Essentials`](./pyside6.md) | Runtime (PyPI) | `>=6.10.0` (`6.12.1`) | `controller`, `main.py`, `orchestrator`, `tests` |
| [`mistune`](./mistune.md) | Runtime (PyPI) | `>=3.3.0` (`3.4.0`) | `ui` |
| [`openai`](./openai.md) | Runtime (PyPI) | `>=3.0.0` (`3.60.0`) | `orchestrator` |
| [`httpx`](./httpx.md) | Runtime (PyPI) | `>=0.28.0` (`0.29.0`) | `actions`, `orchestrator` |
| [`h2`](./h2.md) | Runtime (PyPI) | `>=4.1.0` (`4.4.1`) | `pyproject.toml` / `requirements.txt` |
| [`requests`](./requests.md) | Runtime (PyPI) | `>=2.32.0` (`2.34.2`) | `actions`, `market_profile_analyzer.py`, `modules`, `test_stt.py` |
| [`mcp`](./mcp.md) | Runtime (PyPI) | `>=2.0.0` (`2.3.0`) | `orchestrator`, `raphael_mcp_server.py` |
| [`pywin32`](./pywin32.md) | Runtime (PyPI) | `>=306 (Windows only)` (`312`) | `controller`, `modules` |
| [`pycaw`](./pycaw.md) | Runtime (PyPI) | `>=20260921 (Windows only)` (`20260927`) | `controller`, `hybrid`, `orchestrator`, `ui` |
| [`comtypes`](./comtypes.md) | Runtime (PyPI) | `>=1.4.0 (Windows only)` (`1.5.0`) | `hybrid`, `ui` |
| [`psutil`](./psutil.md) | Runtime (PyPI) | `>=5.9.0` (`7.2.2`) | `modules`, `orchestrator`, `ui` |
| [`pygetwindow`](./pygetwindow.md) | Runtime (PyPI) | `>=0.0.9` (`0.0.9`) | `modules` |
| [`pyperclip`](./pyperclip.md) | Runtime (PyPI) | `>=1.8.2` (`1.11.0`) | `modules` |
| [`mss`](./mss.md) | Runtime (PyPI) | `>=9.0.1` (`10.2.0`) | `modules` |
| [`Pillow`](./pillow.md) | Runtime (PyPI) | `>=12.0.0` (`13.0.0`) | `actions`, `modules`, `tests` |
| [`matplotlib`](./matplotlib.md) | Runtime (PyPI) | `>=3.8.0` (`3.11.2`) | `market_profile_analyzer.py`, `modules` |
| [`plotly`](./plotly.md) | Runtime (PyPI) | `>=7.0.0` (`7.2.0`) | `modules` |
| [`numpy`](./numpy.md) | Runtime (PyPI) | `>=2.5.0` (`2.5.5`) | `audio`, `market_profile_analyzer.py`, `modules`, `test_stt.py` |
| [`edge-tts`](./edge-tts.md) | Runtime (PyPI) | `>=7.2.0` (`7.3.1`) | `modules` |
| [`sounddevice`](./sounddevice.md) | Runtime (PyPI) | `>=0.4.6` (`0.5.6`) | `audio`, `modules`, `test_stt.py` |
| [`miniaudio`](./miniaudio.md) | Runtime (PyPI) | `>=1.7.0` (`1.73`) | `audio`, `modules` |
| [`onnxruntime`](./onnxruntime.md) | Runtime (PyPI) | `>=1.30.0` (`1.32.0`) | `modules` |
| [`playwright`](./playwright.md) | Runtime (PyPI) | `>=1.60.0` (`1.65.2`) | `actions`, `main.py` |
| [`ddgs`](./ddgs.md) | Runtime (PyPI) | `>=9.16.0` (`9.16.1`) | `actions`, `orchestrator` |
| [`beautifulsoup4`](./beautifulsoup4.md) | Runtime (PyPI) | `>=4.12.0` (`4.15.0`) | `pyproject.toml` / `requirements.txt` |
| [`pdfplumber`](./pdfplumber.md) | Runtime (PyPI) | `>=0.11.0` (`0.11.11`) | `actions` |
| [`pypdf`](./pypdf.md) | Runtime (PyPI) | `>=7.0.0` (`7.2.0`) | `actions` |
| [`python-docx`](./python-docx.md) | Runtime (PyPI) | `>=1.1.0` (`1.2.0`) | `actions` |
| [`python-pptx`](./python-pptx.md) | Runtime (PyPI) | `>=0.6.23` (`1.0.2`) | `actions` |
| [`openpyxl`](./openpyxl.md) | Runtime (PyPI) | `>=3.1.0` (`3.1.5`) | `actions` |
| [`mutagen`](./mutagen.md) | Runtime (PyPI) | `>=1.47.0` (`1.48.1`) | `actions`, `audio` |
| [`yt-dlp`](./yt-dlp.md) | Runtime (PyPI) | `>=2026.8.0` (`2026.11.23`) | `pyproject.toml` / `requirements.txt` |
| [`ffmpeg-python`](./ffmpeg-python.md) | Runtime (PyPI) | `>=0.2.0` (`0.2.0`) | `pyproject.toml` / `requirements.txt` |
| [`croniter`](./croniter.md) | Runtime (PyPI) | `>=6.0.0` (`7.0.0`) | `cron` |
| [`yfinance`](./yfinance.md) | Runtime (PyPI) | `>=1.7.0` (`1.8.0`) | `stock_monitor.py` |
| [`plyer`](./plyer.md) | Runtime (PyPI) | `>=2.0.0` (`2.1.0`) | `stock_monitor.py` |
| [`pandas`](./pandas.md) | Runtime (PyPI) | `>=3.0.0` (`3.1.1`) | `market_profile_analyzer.py` |
| [`schedule`](./schedule.md) | Runtime (PyPI) | `>=1.2.0` (`1.2.2`) | `market_profile_analyzer.py` |
| [`seaborn`](./seaborn.md) | Runtime (PyPI) | `>=0.13.0` (`0.13.2`) | `market_profile_analyzer.py` |
| [`pytest`](./pytest.md) | Dev / Build (PyPI) | `>=9.0.0` (`9.2.0`) | `tests` |
| [`ruff`](./ruff.md) | Dev / Build (PyPI) | `>=0.16.0` (`0.17.6`) | `pyproject.toml` / `requirements.txt` |
| [`mypy`](./mypy.md) | Dev / Build (PyPI) | `>=1.8.0` | `pyproject.toml` / `requirements.txt` |
| [`pyinstaller`](./pyinstaller.md) | Dev / Build (PyPI) | `>=6.0.0` | `pyproject.toml` / `requirements.txt` |
| [`setuptools`](./setuptools.md) | Dev / Build (PyPI) | `>=68.0` | `pyproject.toml` / `requirements.txt` |
| [`git (Git CLI)`](./git.md) | External CLI | `winget install --id Git.Git -e` | `agents`, `orchestrator` |
| [`ffmpeg & ffprobe`](./ffmpeg.md) | External CLI | `winget install --id Gyan.FFmpeg -e` | `actions`, `audio` |
| [`ollama (Ollama CLI / Local LLM)`](./ollama.md) | External CLI | `winget install --id Ollama.Ollama -e` | `orchestrator`, `ui` |
| [`Rust & Cargo (`cargo`, `rustc`)`](./rust-cargo.md) | External CLI | `winget install --id Rustlang.Rustup -e` | `build_hybrid.py`, `crates`, `orchestrator` |
| [`Inno Setup (`iscc`)`](./inno-setup.md) | External CLI | `winget install --id JRSoftware.InnoSetup -e` | `build_app.py`, `raphael.iss` |
| [`Windows Shells (`powershell`, `cmd.exe`, `pip`)`](./windows-shells.md) | External CLI | `Built-in Windows / Python toolchain` | `config.py`, `modules`, `orchestrator` |
