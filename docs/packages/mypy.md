# `mypy` (>=1.8.0)

> Static type checker configured in `[tool.mypy]` in `pyproject.toml` (not currently installed in env; `2.4.1` available on PyPI).

## Package Metadata

| Property | Details |
| :--- | :--- |
| **Category** | Development & Build |
| **Version Constraint** | `>=1.8.0` |
| **Installed Version** | *Not installed in current environment* |
| **Declared / Referenced In** | `pyproject.toml (dev, [tool.mypy])` |

## Key Functions, Commands & Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `mypy [PATHS]` | `CLI command` · Run static type checker across Python modules. |
| `[tool.mypy]` | `config` · `python_version = "3.14"`, `warn_return_any = true`, `ignore_missing_imports = true`. |
| `[[tool.mypy.overrides]]` | `config` · `module = "orchestrator.*"` with `check_untyped_defs = true`. |
| `stubtest` | `CLI command` · Verify `.pyi` type stubs against runtime implementations. |
