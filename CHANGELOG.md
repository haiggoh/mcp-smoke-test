# Changelog

## [0.3.2] — 2027-01-02 — Photoshop scenario re-run on Beta 28.2.0 (2027-01-01)

### Changed

- `examples/photoshop.md` records a run of all 8 scenario rows on Photoshop Beta 28.2.0 on
  2027-01-01, over raw stdio JSON-RPC (no `ps_*` client tools in that session). Rows 1–5, 7
  and 8 WORK. Row 6 (`delete_layer_mask`) is still PARTIAL, so that bug stands.
- Row 4 now names its test plate: `references/character/character_8.jpg` (a figure on a flat
  ground), which passed strict-inside on all four edges. It warns against `character_6`, which
  was INCONCLUSIVE on 2026-12-30. The new row-4 wording itself has not been re-run live.

## [0.3.1] — 2026-12-30

### Fixed

- Photoshop scenario rows now match live runs: the scratch document is created and named by script,
  the layer is centred before cutout, the mask check compares against mask-disabled bounds,
  `rulerUnits` is recorded and restored outside the server, and a session without `ps_*` tools stops.
- Run through the MCP client tools on Photoshop Beta 28.2.0 on 2026-12-30. Rows 2 and 4 were
  reworded after that run and have not been re-run live.

## [0.3.0] — 2026-12-24

### Added — new-generation app MCPs (facade + hosted servers)

- `templates/probe_facade.py.tmpl`: facade gating (`catalog_operations`/`facade_gate` on the
  operation catalog, not `tools/list`), the two-call macOS Automation (TCC) consent check with
  the `CONSENT-PENDING` verdict, and `expected_version`/`assert_app_identity` for app identity
  (Beta and 2026 Photoshop share bundle id `com.adobe.Photoshop`, bound by `PHOTOSHOP_PATH`).
- `templates/SCENARIO.md.tmpl`: token-free end-to-end scenario skeleton with per-row readback
  through an independent path and known-bad expectations (e.g. `delete_layer_mask` → PARTIAL).
- New worked example `examples/photoshop.md` (shape C, Photoshop-MCP-IMT, two local registrations
  bound by `PHOTOSHOP_PATH`); `examples/photoshop-adb-mcp-historical.md` keeps the old adb-mcp
  setup behind a HISTORICAL banner.
- New worked example `examples/adobe-for-creativity.md` (shape D, hosted HTTP+OAuth,
  CLIENT-NOT-ALLOWED, documented-only — the Adobe endpoint returns a bare 403 to non-desktop
  clients and there are no plans to support Claude Code CLI).
- `tests/test_probe_facade.py`, `tests/test_skill_meta.py`: 20 new tests (catalog gate, TCC
  split, app identity, transport shapes, readback rule, client-not-allowed, scenario template,
  hosted example); suite receipt 68 passed vs 48 baseline, EXIT:0.

### Changed

- `SKILL.md`: transport shapes (single socket / proxy+panel / OS scripting / HTTP+OAuth), TCC
  rung 2b, readback rule ("verify by reading state back, never by its return text"), facade +
  multi-app + hosted-server guidance; trigger description now covers onboarding phrasing.
- `SKILL.md` description now matches onboarding language ("replace", "connector").

## [0.2.4] — 2026-11-15

### Added — Phase 3 Wave A: committed portable package (COORDINATION C1/C2)

- New `scripts/build-portable.py` (from the reviewed pilot pattern) generates the committed
  `portable/` package: same-name manifest + the WHOLE skill tree (SKILL.md, `templates/`,
  `examples/`) — the templates are the instantiation payload and live under the skill dir,
  so `${CLAUDE_SKILL_DIR}`-relative references resolve inside the package on every surface.
  Emits `portable/PORTABLE-BUILD.json` (haiggoh-portable-build/1) and a deterministic
  `dist/mcp-smoke-test-portable.zip`.
- `tests/test_portable.py` pins freshness, same-name manifest, no `bin/`, the
  host→portable skill-tree set (byte-identical), closure completeness (skill-relative
  `../` links must RESOLVE inside portable/), the C2 schema, deterministic
  side-effect-free zip, and strict-YAML over `skills/` AND `portable/skills/`.

## [0.2.3] — 2026-11-13

### Fixed (desktop-migration FLEET Phase 1 P0)

- **The probe's helper closure now ships.** New `templates/probe_helpers.py.tmpl`
  (unwrap/classify/`owned_new`/summary): a fresh instantiation no longer dies on
  `ModuleNotFoundError: probe_helpers` — the helper existed only at the proven Blender instance.
- **The smoke launcher checks `result.isError`.** An MCP application error whose text does not
  start with "error" no longer reads SMOKE PASS (negative control: a stub server answering
  `isError=true` with "Blender plugin not connected: …" previously printed SMOKE PASS; it now
  fails with exit 1). A failing smoke still prints the stderr-log pointer — the `set -e` abort
  used to swallow exactly that hint.
- **Mutating tools are never blind-retried on a lost response** (`call(..., mutating=True)`): the
  first execution may have landed; a retry double-applies the mutation and the app's auto-rename
  (`ASSERT_CUBE.001`) leaks the duplicate past name-based cleanup. The state delta decides the
  verdict instead; read-only calls keep the retry-once/fail-fast rule.
- **Cleanup is ownership-aware** (`owned_new`): artifacts are tracked only when absent before and
  present after the call — a pre-existing user material (e.g. `dark_wood`) is never deleted by
  the probe's cleanup.
- **Every probe call is gated on the server's `tools/list`** (NOT-DECLARED): an undeclared tool is
  skipped with a reason instead of a validation error masquerading as a capability verdict.
- **Templates carry no personal paths**: `REPO`/`PROBE_REPO_DIR`, `SMOKE_ARGS` and
  `SMOKE_STDERR_LOG` are tokens now; the launcher spawns the server with the documented
  `MCP_SERVER_ENV` dict (it previously hardcoded a PATH-only env).
- **The suite is self-contained**: the round-trip checks skip with a reason when the proven
  Blender instance is absent (`MCP_SMOKE_INSTANCE_DIR` overrides; an explicit override that does
  not exist fails loudly at the lockstep tests, not at collection), and the probe engine and
  launcher are additionally exercised offline against stub stdio MCP servers (new tests watched
  red against the unfixed code first; every new guard mutation-checked red, then restored).
- **Cross-family review round (Mistral Large 4) fixes:** a NOT-DECLARED call now records the
  `NOT-DECLARED` status in capability-report.json instead of a BROKEN capability verdict
  (`verdict()` at every call site); existence reads are tri-state (`None` = read failed) and
  `owned_new` never claims on an unknown before-state (a transient read failure could otherwise
  delete a pre-existing user artifact); probe artifact names are unique per run (a pre-existing
  ASSERT_* name can no longer produce an auto-renamed `.001` twin that leaks past cleanup);
  image cleanup is an exact-name diff, not a prefix purge (which could delete a pre-existing
  orphaned user image); the tools/list gate retries its fetch once instead of permanently
  disabling itself after a single slow fetch; the smoke tests exercise the real documented
  `MCP_SERVER_ENV` literal (the launcher heredoc's `HOME` line is load-bearing and pinned).
- The proven Blender instance files were updated in lockstep (template↔instance round-trip
  holds): instance helper tests 16/16, repo suite 41/41.

## [0.2.2] — 2026-10-31

### Changed
- The plugin description (plugin.json, and the marketplace listing it feeds) is rewritten to describe
  the plugin's full current capabilities.

## [0.2.1] — 2026-10-30 — 🔌: the credit-moment mark on the plugin's surfaces

- The repo's GitHub About emoji (🔌) now leads what the user and model read at the plugin's
  credit moments (plan 2026-10-28, §Wave 2 Task 7): the SKILL.md gains a ≤3-line Branding
  section (lead the reply after `/mcp-smoke-test` with `🔌 mcp-smoke-test:`), the
  capabilities-manual template's h1 carries the mark — and its proven Blender instance follows
  via the template↔instance round-trip test (edited in lockstep, `~/mcp-servers/blender-mcp`),
  the plugin.json description, and the README h1.
- The probe's machine-readable report stays unbranded (JSON output, consumed by tooling).
- New tests/test_branding.py pins every surface with exact strings.
- First CHANGELOG file for this repo (created with this entry; the version gate reads it).
