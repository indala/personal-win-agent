# `ollama (Ollama CLI / Local LLM)`

> Local LLM runtime for offline model inference, model discovery, and hardware detection.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id Ollama.Ollama -e` |
| **Used By (`raphael`)** | `orchestrator/core.py`, `orchestrator/hardware_detector.py`, `ui/settings_dialog.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ollama list` | `subcommand` · List locally pulled Ollama models. |
| `ollama ps` | `subcommand` · Inspect currently loaded models and VRAM usage. |
| `ollama serve` / HTTP API (`localhost:11434`) | `daemon / API` · Local OpenAI-compatible inference server. |
