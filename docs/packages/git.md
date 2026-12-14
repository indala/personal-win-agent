# `git (Git CLI)`

> Local Git CLI used for repository inspection, diffs, status, commits, and self-update checks.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id Git.Git -e` |
| **Used By (`raphael`)** | `orchestrator/tools/native/dev_tools.py`, `orchestrator/updater.py`, `orchestrator/hardware_detector.py`, `agents/coding_agent.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `git status [--porcelain]` | `subcommand` · Inspect working tree status. |
| `git diff [<target>]` | `subcommand` · Inspect uncommitted or branch changes. |
| `git log [-n <count>]` | `subcommand` · Inspect commit history. |
| `git pull` / `git fetch` | `subcommand` · Check for or pull repository updates (`orchestrator/updater.py`). |
| `git rev-parse` | `subcommand` · Resolve current branch/commit SHA. |
