# `Rust & Cargo (`cargo`, `rustc`)`

> Rust toolchain used by `build_hybrid.py` and `crates/raphael_core` (PyO3 SIMD native extension).

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id Rustlang.Rustup -e` |
| **Used By (`raphael`)** | `build_hybrid.py`, `crates/raphael_core/Cargo.toml`, `orchestrator/tools/native/dev_tools.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `cargo build --release` | `subcommand` · Compile `raphael_core` native PyO3 extension. |
| `cargo check` / `cargo test` | `subcommand` · Validate Rust crate builds and tests. |
| `rustc --version` | `CLI command` · Check installed Rust compiler version. |
