# `Rust & Cargo (`cargo`, `rustc`)`

> Rust toolchain used by `build_hybrid.py` and `crates/agent_core` (PyO3 SIMD native extension).

## Tool Metadata

| Property | Details |
| :--- | :--- |
| **Category** | External CLI & Binary |
| **Install / Prerequisite** | `winget install --id Rustlang.Rustup -e` |
| **Used By (`agent`)** | `build_hybrid.py`, `crates/agent_core/Cargo.toml`, `orchestrator/tools/native/dev_tools.py` |

## Subcommands, Flags & Environment Variables

| Function Name / Variable | Attributes & Description |
| :--- | :--- |
| `cargo build --release` | `subcommand` · Compile `agent_core` native PyO3 extension. |
| `cargo check` / `cargo test` | `subcommand` · Validate Rust crate builds and tests. |
| `rustc --version` | `CLI command` · Check installed Rust compiler version. |
