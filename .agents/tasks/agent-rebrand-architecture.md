# Agent Rebrand — Final Implementation Plan

> Status: architecture finalized for implementation.
> Constraints: implement in four ordered phases; do not run tests or builds during this task.

## 1. Dependency order

```text
Phase 1: generic identifiers, files, crate/module, and environment aliases
  -> Phase 2: configurable name and live UI/voice/MCP updates
    -> Phase 3: Agents settings tab (stateless profiles + stateful registry)
      -> Phase 4: local speaker profiles, scoped memory, voice pipeline, Section C
```

Phase 4 internal order:

1. Add lazy speaker-ID dependency and local profile/index/embedding storage.
2. Implement enrollment, sample-quality checks, identification outcomes, duplicate checks,
   and deletion.
3. Migrate SQLite memory atomically; scope memory-manager, session-summary, and agent-evolution
   operations by profile.
4. Add immutable request profile context and enforce the profile-resolution gate.
5. Start transcription and stateless intent preparation immediately and speaker identification
   concurrently from the combined wake-probe/command audio. Do not start profile-memory operations
   until that request resolves to a known profile or the user explicitly chooses an isolated guest
   session.
6. Add the Speaker Profiles subsection to the Agents tab.

## 2. Phase 1 — rename and compatibility

- Rename files and crate directory to `controller/agent_controller.py`, `ui/agent_ui.py`,
  `agent_mcp_server.py`, and `crates/agent_core/`.
- Rename requested classes plus related active brand-specific symbols, imports, thread names,
  logger names, strings, MCP tool names, Rust module function, and crate/package references.
- Update `main.py`, `personal_win_agent/server.py`, all source and test imports, docs,
  `pyproject.toml`, `Cargo.toml`, `Cargo.lock`, and `modules/native_core.py`.
- Use `agent_single_instance` and `agent.log`; set the MCP display name from `AGENT_NAME`.

### Narrow compatibility allowlist

Only these old environment-variable names may remain in active files, and only as explicit
fallback aliases (new `AGENT_*` values take precedence; existing `PAI_*` behavior is preserved):

- `RAPHAEL_CONFIG_DIR`, `RAPHAEL_DATA_DIR`, `RAPHAEL_ROAMING_DIR`
- `RAPHAEL_MCP_PERMISSION_MODE`, `RAPHAEL_MCP_EXPORT_PROFILE`, `RAPHAEL_MCP_EXPORT_TOOLS`
- `RAPHAEL_EAGER_TOOLS`

Dedicated compatibility tests may name the aliases they exercise. Use `AGENT_*` names in general
test setup. Do not allow comments, documentation, generated material, or this plan to exempt any
active branded identifier or filename. Check exact matches and filenames separately.

Environment precedence: preserve existing `PAI_*` behavior; then prefer `AGENT_*`; use the
specific legacy alias above only when the corresponding new variable is unset.

## 3. Phase 2 — configurable agent name

- Reuse the existing General-tab name field, label it “Agent Name,” and persist through
  `settings.toml`. Make that file the source of truth; stop writing agent-name configuration to
  the SQLite desktop-identity record.
- Centralize wake-word generation from the configured name and user aliases. Generate the bare
  name and “hey <name>”; remove hardcoded name-specific variants. Keep explicit aliases such as
  “Maxwell” user-configurable rather than guessing arbitrary name expansions.
- Set `STT_PROMPT` from `AGENT_NAME`. Refresh config values and the running VAD detector’s
  captured wake list immediately after saving.
- Wire the configured name into the main window title, tray tooltip, splash title, HUD header,
  and MCP server display name.

## 4. Phase 3 — Agents settings tab

Match `_DARK_STYLE` and retain two distinct data sources:

- **Stateless — no memory, used over MCP:** list/edit/create/delete through
  `orchestrator.mcp_agent_profiles.list_profiles`, `create_profile`, `edit_profile`, and
  `delete_profile`. Edit name, role, instruction, multiline tips, and comma-separated tools.
- **Stateful — has memory and evolves over time:** read-only list from
  `agents._AGENT_REGISTRY` / `list_agent_capabilities()`, with details and available memory
  statistics. Do not expose persistent CRUD: generic persistent definitions are not currently
  connected to runtime execution.

## 5. Phase 4 — speaker identity and memory isolation

### Library and profile data

Use **Resemblyzer** as the local CPU-capable embedding library; load it lazily so single-user
installs do not require speaker recognition. Keep embeddings and a JSON profile index under
`AGENT_DATA_DIR/speaker_profiles/`. Store profile ID, display name, enrollment timestamp, and
embedding-file reference in the index. Keep biometric data local.

Require five usable enrollment samples. Reject clips that are too short, silent, clipped, or
otherwise fail quality checks; guide the user to retry. Build a normalized centroid from multiple
sample embeddings. Detect duplicate profiles against existing centroids. Use explicit known and
unknown thresholds plus a score-margin rule; scores in the gap or tied candidates are uncertain,
not known. Thresholds are conservative personalization heuristics, never authentication.

### Outcomes and security

- **Known:** resolve to that profile ID for personalization and memory scope.
- **Unknown:** never use the default profile. Offer enrollment or an isolated guest session.
- **Uncertain:** do not select any profile or access profile memory; ask the user to retry or
  explicitly continue in an isolated guest session.
- Speaker identification is not authentication and must not affect tool authorization,
  confirmation requirements, or access controls.
- Guest scopes have unique session IDs, no reads from existing profile memories, and no persistent
  memory writes, session summaries, or agent-evolution writes.
- Profile deletion removes its index entry and embedding files. Confirm and report any retained
  profile-scoped memories; do not silently reassign them to another profile.

### Parallel voice path and immutable request scope

- Snapshot the wake-probe and post-wake command audio into immutable audio data. Start STT and
  pure/stateless intent preparation immediately, while speaker embedding and profile lookup run
  concurrently.
- Profile-specific work is gated: no profile-memory retrieval, memory write, session summary,
  or agent-evolution operation may start while identification is pending or uncertain.
- Once resolved, each request captures an immutable `profile_id` (or an explicit guest scope) in
  its request context. Pass that context through the orchestrator and background work. Never use a
  mutable global “active profile” to select memory. RuntimeState may expose only the last recognized
  display name for the UI.
- Text-only and legacy single-user operation continue to use the stable `default` profile.

### Data migration and API scope

- Upgrade the existing SQLite `memories` table transactionally. Create a replacement table with
  `profile_id` and `UNIQUE(profile_id, category, key)`, copy every old row with
  `profile_id='default'`, then swap tables and rebuild indexes, FTS content, and triggers. Record a
  schema version so the migration is idempotent. Roll back on any failure; do not drop the old
  table until the copied row count is verified within the transaction.
- Update every SQLite read/write/search/delete API to require or receive a profile scope and
  filter by it, including FTS joins and bulk category replacement.
- Preserve the old JSON memory fallback for `default`; isolate any non-default fallback storage by
  profile. Migrate existing session summaries and agent-evolution data to `default` before
  introducing per-profile namespaces.
- Carry profile scope into memory-manager operations, memory tools, session summaries,
  consolidation, corrections, and agent evolution. Proactive/system work must not implicitly
  inherit whichever speaker was most recently recognized.

## 6. Acceptance criteria

### Phase 1

- All requested paths, symbols, Rust bindings, imports, tool names, and user-facing strings use
  generic agent terminology.
- No active legacy-branded identifier, string, or filename remains. The only permitted matches are
  the exact compatibility environment aliases in §2 and dedicated alias-compatibility cases.
- New and legacy environment names resolve as specified; log, single-instance, and MCP names are
  generic.

### Phase 2

- Saving Agent Name persists to `settings.toml` and immediately refreshes config, prompt, wake
  aliases, current VAD matching, window/tray/splash/HUD labels, and MCP display metadata.
- No hardcoded name-specific wake variants remain; existing single-user use remains on `default`.

### Phase 3

- The themed Agents tab displays live stateless MCP profiles with CRUD and code-registered
  stateful agents read-only, with their descriptions/capabilities.
- Stateful persistent-definition CRUD is not exposed until execution uses those definitions.

### Phase 4

- Enrollment records five quality-checked samples; embeddings/index remain under `AGENT_DATA_DIR`.
- Duplicate detection, conservative thresholds, score-margin uncertainty, and profile deletion are
  implemented.
- Known, unknown, and uncertain outcomes are distinct. Unknown and uncertain never fall through
  to default-profile memory; guest scope is isolated and non-persistent.
- STT and stateless intent preparation start concurrently with speaker ID; profile-specific
  operations wait for the request’s resolution.
- Each request and its spawned work use the captured immutable profile scope; no mutable global
  profile selects memory.
- Existing SQLite rows are preserved under `default`; FTS and uniqueness are profile-scoped;
  JSON fallback, session summaries, and agent evolution remain isolated.
- Single-user/text-only operation remains backward compatible. Identification has no authorization
  role.

## 7. Execution note

Do not run tests, builds, or package installation in this implementation pass. Record those checks
as deferred rather than claiming they passed.
