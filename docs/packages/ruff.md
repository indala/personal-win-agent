# `ruff` (>=0.16.0)

> Fast Python linter and formatter configured in `[tool.ruff]` in `pyproject.toml`.

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Development & Build |
| **Version Constraint** | `>=0.16.0` |
| **Installed Version** | `0.17.6` |
| **Declared / Referenced In** | `pyproject.toml (dev, [tool.ruff])` |

## Key Functions, Commands & Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `ruff check [PATHS]` | `CLI command` · Run linter checks (`--fix`, `--select`, `--ignore`, `--output-format`). |
| `ruff format [PATHS]` | `CLI command` · Format Python source files (`line-length = 100`, `target-version = 'py314'`). |
| `ruff rule <RULE>` | `CLI command` · Explain a lint rule (e.g. `E501`, `F401`, `I001`). |
| `ruff clean` | `CLI command` · Clear `.ruff_cache`. |
| `ruff server` | `CLI command` · Run Ruff LSP server. |
| `[tool.ruff]` | `config` · `target-version = "py314"`, `line-length = 100` in `pyproject.toml`. |
| `[tool.ruff.lint]` | `config` · Selects `E, F, I, N, W, UP, B, SIM, ARG, RUF` in `pyproject.toml`. |
