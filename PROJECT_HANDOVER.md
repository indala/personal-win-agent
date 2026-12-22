# Agent Rebrand Implementation Handover

## Current checkout

- Implementation worktree: `Z:\projects\personal-win-agent\.worktrees\agent-rebrand`
- Branch: `agent-rebrand`
- The main checkout contains pre-existing changes and was intentionally left untouched.
- Do not assume the implementation is complete or runnable: work stopped before static review.
- Per task constraints, no tests, builds, or dependency installations have been run.

## Approved architecture and dependency order

1. **Phase 1 — Rebrand:** rename active Raphael files, identifiers, tools, crate metadata,
   imports, and documentation. Keep only the explicitly documented legacy environment
   aliases (`RAPHAEL_CONFIG_DIR`, `RAPHAEL_DATA_DIR`, `RAPHAEL_ROAMING_DIR`,
   `RAPHAEL_MCP_PERMISSION_MODE`, `RAPHAEL_MCP_EXPORT_PROFILE`,
   `RAPHAEL_MCP_EXPORT_TOOLS`, and `RAPHAEL_EAGER_TOOLS`).
2. **Phase 2 — Configurable name:** make `settings.toml` authoritative for `AGENT_NAME`,
   refresh the window/HUD, tray, splash, STT prompt, and wake-word detector at runtime.
3. **Phase 3 — Settings agents UI:** manage MCP-stateless profiles through their existing
   APIs; separately show read-only code-registered stateful agents. Do not add persistent
   CRUD for stateful agents.
4. **Phase 4 — Speaker identity and memory isolation:** store local speaker embeddings and
   index under `AGENT_DATA_DIR/speaker_profiles/`; migrate existing SQLite rows to
   `profile_id='default'` transactionally; start speaker matching and stateless intent
   preparation concurrently; gate all profile-dependent memory, summary, and evolution
   operations on immutable per-request resolution. Unknown/uncertain speakers must not
   inherit default memories. Identification is not authentication; guest scope is
   isolated and non-persistent.

Acceptance criteria are those in the approved request: live settings/name behavior,
separate populated Agents sections, enrollment/identification with quality and duplicate
checks, deletion, request-scoped memory and histories, and preserved legacy single-user
behavior.

## Work performed

- Renamed the requested controller, UI, MCP server, Rust crate, and MCP gateway test paths;
  updated branding across many tracked files.
- Added `AGENT_*` path and MCP environment handling while retaining the allowlisted legacy
  aliases.
- Added dynamic wake-word and STT-prompt derivation, Settings TOML wiring, dynamic HUD/tray
  updates, and splash branding.
- Added MCP-stateless CRUD UI, read-only stateful-agent listing, and speaker-enrollment UI.
- Added `modules/speaker_id.py` using optional CPU Resemblyzer embeddings, local JSON/binary
  storage, multiple-sample checks, confidence/margin outcomes, duplicate checks, and
  deletion.
- Added immutable `MemoryScope`, profile-aware SQLite operations and migration, scoped
  session summaries/evolution files, request-scope propagation into worker tasks, and
  per-profile conversation-history paths.
- Added the `speaker-id` optional dependency extra in `pyproject.toml`.

## Incomplete / verify before continuing

- Finish the Phase 1 audit: confirm all remaining Raphael strings are only the documented
  compatibility aliases; update stale historical documentation and any overlooked active
  entry points as appropriate.
- Audit the large settings/controller/core changes for syntax, API compatibility, and
  thread-safety. In particular, verify first-profile/default-history behavior and ensure
  every background profile-memory task inherits its request scope.
- Confirm Agents tab stateful listing excludes dynamic MCP profiles, and that profile
  rename/delete behavior is safe if one backing-store operation fails.
- Review speaker capture cancellation, audio duration/quality handling, confidence
  thresholds, and behavior when Resemblyzer is not installed. Document how to install the
  optional extra; the lockfile and `requirements.txt` have not been updated.
- Verify UI runtime name changes, active-speaker indicator refresh, enrollment flow, and
  deletion cleanup for memory, summaries, evolution data, embeddings, and profile history.
- Check that unknown/uncertain requests cannot reach any memory retrieval/write path before
  the scope is resolved, including startup, proactive, consolidation, MCP, and dynamic-agent
  paths. Speaker matching must never grant authorization or tool permissions.
- Run the requested project checks only if the user later lifts the no-tests/no-build
  constraint. Until then, perform read-only/static inspection only.

## Data migration and compatibility

The SQLite migration rebuilds the legacy `memories` table under a transaction, preserving
row IDs and assigning old rows to the `default` profile; FTS indexes/triggers are rebuilt.
The JSON source remains untouched. New profiles receive separate profile IDs. Guest scopes
are marked memory-disabled. Existing single-user use without enrolled profiles defaults to
the legacy `default` memory scope.
