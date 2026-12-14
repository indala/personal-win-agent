# `Inno Setup (`iscc`)`

> Windows installer compiler invoked by `build_app.py` with `raphael.iss` to produce the setup `.exe`.

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id JRSoftware.InnoSetup -e` |
| **Used By (`raphael`)** | `build_app.py`, `raphael.iss` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `iscc raphael.iss` | `CLI command` · Compile Inno Setup script into Windows installer. |
