# `Inno Setup (`iscc`)`

> Windows installer compiler invoked by `build_app.py` with `agent.iss` to produce the setup `.exe`.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id JRSoftware.InnoSetup -e` |
| **Used By (`agent`)** | `build_app.py`, `agent.iss` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `iscc agent.iss` | `CLI command` · Compile Inno Setup script into Windows installer. |
