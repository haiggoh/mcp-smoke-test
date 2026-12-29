# mcp-smoke-test for the new generation of app MCPs — Implementation Plan

**Status:** completed (2026-12-29 — all tasks done; v0.3.0 merged, tagged, released, plugin refreshed. `lasting-plans complete` does not cover repo-local plans — `sync` scans `~/.claude/plans` only — so the Status line is set directly per this note.)

> **Lasting Plans:** when every task below is done, set the Status line to `completed` by running `lasting-plans complete "docs/superpowers/plans/2026-12-23-new-generation-app-mcps.plan.md"` as the closing step.

> **For agentic workers:** REQUIRED SUB-SKILL: execute NATIVE with `superpowers:executing-plans` (standing user decision), plus one final whole-branch review. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Make the `mcp-smoke-test` skill describe and test the MCP servers in use today: a direct-scripting Photoshop server behind a 10-tool facade, hosted HTTP+OAuth connectors, and multi-app registrations. Keep the Blender instance byte-exact. Turn the waterfall dogfood into a reusable scenario test.

**Architecture:** Method changes go in `SKILL.md`. New executable logic goes in ONE new token-free template (`templates/probe_facade.py.tmpl`) with its own offline tests, because the existing probe, launcher and doc templates are byte-pinned to the Blender instance by round-trip tests. Instance knowledge goes in `examples/`. The old Photoshop example is kept as history.

**Tech Stack:** Python 3 stdlib, pytest (+xdist), zsh/osascript on macOS, `scripts/build-portable.py`, `rtc-ship.sh` (release only, gated).

**Spec:** the task brief from session `local_c89b478f-ae32-4e55-96d9-b684c8cad60e` (2026-12-23), as summarized in "Context" below. There is no separate spec file.

**Playbooks applied:** `~/.claude/plans/_PLAYBOOKS/Playbook-milestone-qc-offload-test-proof.md` (mandatory, Milestones M1 and M2) and `Workflow — Feature Branches, Git Checkpoints, and Safe Work Preservation.md` (Task 0 worktree). `Playbook-portable-repos.md` was skipped: its scope is hardcoded paths in installable code. The new template takes paths as arguments, and the examples' `~/mcp-servers/...` paths are documentation. Found with `ls ~/.claude/plans/_PLAYBOOKS/` + `grep -il -E 'mcp|smoke|probe|portable|skill|milestone'` (8 hits; headers read 2026-12-23).

**Offload distribution:** Tasks 3 and 5 are `free:session`. They draft docs from this plan's decisions and the runbook, and their output is checked against both by tests plus review. M1 and M2 are `free:dispatch` QC cross-checks. The rest is `cloud:` with a checkable reason: an MCP registered only in one project, a human gate, or a release boundary.

---

## Opening rules (read before anything)

1. **Highest granted boundary: edits + local commits on a feature branch in a worktree, and only once this plan's Status is `approved`.** Push, merge, tag, release and plugin refresh each need separate user permission (Task 7). Approval of one does not imply the next.
2. **Never touch `~/ClaudeWorkspace/surreal-waterfall/ascending-falls*.psd`** or any document open in Photoshop. The art polish is another session's live work.
3. **Live Photoshop calls (Task 6) need separate user permission.** Before asking, check that no other session is driving Photoshop.
4. **Adobe connector:** read-only calls only. Any call that may spend credits (generative or render tools) needs the user's explicit OK per call. Never call `asset_share_link` or `asset_invite_collaborators`.
5. Never edit `portable/` by hand; regenerate it with `scripts/build-portable.py`. Never edit the installed plugin cache.
6. Keep `probe-capabilities.py.tmpl`, `probe_helpers.py.tmpl`, `test-APP.sh.tmpl`, `interactive-guide.md.tmpl`, `APP-MCP-CAPABILITIES.md.tmpl` and `PROJECT-NOTES.md.tmpl` **byte-unchanged**. The Blender round-trip tests pin them.

## Context (labelled facts)

- *Confirmed live 2026-12-23:* `photoshop` and `photoshop-2026` are registered at local scope in `~/3d-studio` (`~/.claude.json` → `projects.<~/3d-studio>.mcpServers`). Both run `npx -y @immersive-media-technologies/photoshop-mcp-imt@1.1.4` with env `PS_MCP_FACADE=1`. `PHOTOSHOP_PATH` is `/Applications/Adobe Photoshop (Beta)/Adobe Photoshop (Beta).app` for one and `/Applications/Adobe Photoshop 2026/Adobe Photoshop 2026.app` for the other. Only `photoshop` (Beta 28.2) has been exercised.
- *Confirmed live:* the facade exposes `ps_catalog, ps_do, ps_batch, ps_get_state, ps_get_layers, ps_save_document, ps_export_frame, ps_recipe, ps_skill, ps_execute_script`. About 135 operations are reached via `ps_do {operation}`, so a `tools/list` gate sees 10 names and misses the operations.
- *Confirmed live:* the transport is AppleScript→ExtendScript (`do javascript`), with no proxy or panel. The UXP bridge is optional.
- *Dated observation 2026-12-23 (obs 0356):* the first scripting call returned `photoshop_busy`. The real cause was a hidden macOS Automation (TCC) consent dialog. `osascript -e 'tell application "<app>" to get name'` answered at once, while `do javascript` timed out (rc 124).
- *Dated observation 2026-12-23 (runbook):* `ps_do delete_layer_mask` returns "Layer mask deleted" without deleting, and a following `create_layer_mask` is a no-op. `place_image` auto-fits to the canvas (Resize Image During Place). Scale before `remove_background`. `recipe_gradient_fade` refuses a smart object that already has a mask. Grouping works only via `ps_execute_script` (`layerSets.add` + `move`).
- *Decision:* Photoshop 2026 and Beta share bundle id `com.adobe.Photoshop`, so a server is bound to one app by `PHOTOSHOP_PATH`. That means one registration per app, and the probe must print which app answered (its version).
- *Confirmed live 2026-12-23:* the repo baseline is 48 passed, EXIT 0 (`pytest -q -n auto`). `python3 -m pytest -n auto` exits 4 here because xdist is missing from that interpreter. Use the PATH `pytest`. The Blender instance is at `~/mcp-servers/blender-mcp`. The old Photoshop instance is at `~/mcp-servers/adobe-mcp`.
- *Confirmed live 2026-12-23:* the waypoint question ("does the skill auto-trigger on a real onboarding?") came up for real. The Photoshop-MCP-IMT onboarding session (`~/.claude/projects/-Users-bra0002h-3d-studio/739ec615-….jsonl`) **never invoked** `mcp-smoke-test` as a skill, even though the user's prompt mentioned "a repo for mcp smoke testing". It read the repo's files by hand instead. Answer: **no auto-trigger.**
- *Unknown to inspect (Task 0):* the exact JSON shape of the `ps_catalog` response, and the version string shape from `ps_get_state` (where `app.version` lives).
- *Confirmed live 2026-12-23 ~12:05 CET:* the Adobe for creativity connector is **blocked by Adobe, not by sign-in**. The sign-in completes (`Auth result: AUTHORIZED`, a 1 h token is saved), and then every `POST /mcp` fails with `CLIENT_HTTP_NOT_IMPLEMENTED`, which the client misreports as `needs-auth`. See "Official connector" below.

## Official connector — Adobe for creativity (capability table)

`plugin:adobe-for-creativity:Adobe`, HTTP `https://adobe-creativity.adobe.io/mcp`, plugin 3.2.0. **Live status: unusable on this route, by Adobe's design.**

The sign-in works but the server refuses every call. Evidence, all from 2026-12-23:

- *Client log*, `~/Library/Caches/claude-cli-nodejs/-Users-bra0002h-3d-studio/mcp-logs-plugin-adobe-for-creativity-Adobe/2026-12-23T11-04-35-120Z.jsonl`:
  1. Dynamic client registration with `claude://…/mcp-auth-callback/sdk` is rejected with HTTP 400 `invalid_redirect_uri`.
  2. The client falls back to a `localhost:63453` redirect. The user signs in, and the log shows `Auth result: AUTHORIZED` and `Token expires in: 3599`.
  3. The next `POST /mcp` fails with `CLIENT_HTTP_NOT_IMPLEMENTED`. The client reports `Authentication required` and `needs-auth`.
- *Independent probe (curl, no token):* `POST /mcp` with an `initialize` body returns a bare **403** (`server: adobe`, empty body, **no `WWW-Authenticate`**). It is identical for three User-Agents (`claude-desktop-3p`, `claude-desktop`, `cli`). `/.well-known/oauth-protected-resource` returns 200 and names IMS.
- *Upstream:* the [adobe/skills README](https://github.com/adobe/skills/blob/main/README.md#mcp-servers-and-the-clients-they-work-with) says the client must "Be the Claude desktop app or Claude Cowork; every other client … gets a bare `403`". [adobe/skills#184](https://github.com/adobe/skills/issues/184) was closed for inactivity on 2026-12-09 and re-reported on 12-20. It shows that the **plugin `.mcp.json` route fails even in the official desktop app**, with this exact log. Only the **claude.ai connector** (Customize → Connectors → Discover) works, because it is brokered through Anthropic on a claude.ai account. [#391](https://github.com/adobe/skills/issues/391) covers non-Claude clients.
- *Assumed:* this 3p desktop app (third-party inference, no claude.ai login) has no claude.ai connector route at all. That would leave **no working route on this machine today**.

Every row below is therefore still **documented**: read from the plugin's own `skills/*/SKILL.md` (v3.2.0), never called. The "spends credits?" column is *assumed*, because the docs never use the word "credit".

| Group | Tools (as named in the skill docs) | Touches local Photoshop app? | Where it runs | Spends credits? (assumed) |
|---|---|---|---|---|
| Session | `adobe_mandatory_init` (called before any workflow) | no | cloud | no |
| Asset I/O | `asset_add_file` (picker widget), `asset_initialize_file_upload` → PUT → `asset_finalize_file_upload`, `asset_preview_file`, `asset_inline_preview`, `asset_search`, `import_adobe_storage`, `import_generic_assets`, `read_widget_context` | no. Local files must be **uploaded** to Creative Cloud first, and raw local paths are refused by design | cloud storage | no |
| Sharing (outward-facing) | `asset_share_link`, `asset_invite_collaborators` | no | cloud | no, but they publish. **Prohibited in tests** |
| Image edits (Photoshop/Lightroom engines) | `image_apply_auto_tone`, `image_adjust_color_temperature`, `image_adjust_highlights`, `image_adjust_dark_portions`, `image_adjust_vibrance_and_saturation`, `image_apply_adjustments`, `image_apply_effects`, `image_apply_gaussian_blur`, `image_apply_lens_blur`, `image_apply_preset`, `image_list_presets`, `image_auto_straighten`, `image_crop_and_resize`, `image_select_subject` | no | cloud, on uploaded copies | probably no (non-generative) |
| Generative image | `image_generative_expand`, `image_fill_area` (docs: only "where the surface permits generative AI", "none on Claude" for some skills) | no | cloud (Firefly) | **likely yes**: ask before every call |
| Video | `video_resize`, `video_create_quick_cut`, `video_render`, `media_enhance_speech` | no | cloud (Premiere engines) | unknown: ask first |
| Express design | `search_design`, `fill_text`, `replace_image`, `change_background_color`, `animate_design`, `download_design`; `create_firefly_board` | no | cloud | unknown |
| PDF (Acrobat) | `pdf_create`, `pdf_export`, `pdf_compress`, `pdf_ocr`, `pdf_page_organize`, `pdf_properties`, `pdf_to_image`, `pdf_to_markdown`, `pdf_highlight`, `pdf_viewer`, `pdf_edit_ui`, `pdf_operation_status`, `markdown_to_pdf` | no | cloud | probably no |
| InDesign data merge | `convert_pdf_to_indd`, `prepare_indd_merge_template`, `generate_indd_mapping_prompt`, `document_merge_data_layout`, `export_idml`, `document_render_vector` | no | cloud | unknown |
| Fonts | `font_search`, `font_details`, `font_preview`, `font_recommend` | no | cloud | no |

**Conclusion (documented, to verify live):** nothing in this connector drives the local Photoshop app. It is a cloud-only service that works on uploaded copies, so it **complements** Photoshop-MCP-IMT and does not replace it. It cannot open, edit or save `ascending-falls.psd` in place. **The cheap non-destructive live check, once signed in:** `adobe_mandatory_init`, then `font_search` with a short query (read-only catalog). Fallback: `image_list_presets`. Task 4 records the real `tools/list` against this table.

---

## Global Constraints

- Strict-YAML `SKILL.md` frontmatter. A `description:` containing ": " must be quoted (pinned by `test_skill_meta.py` + `test_portable.py::test_all_skill_md_strict_parse_host_and_portable`).
- `templates/placeholder-manifest.md` must list exactly the tokens the templates use (`test_manifest_complete.py`). The new templates use **no** `{{TOKENS}}`.
- Every host skill file must exist byte-identical under `portable/` (`test_portable.py::test_host_to_portable_file_set_is_pinned`). New files must also be added to `COPY_FILES` in `scripts/build-portable.py`.
- Version: `.claude-plugin/plugin.json` 0.2.4 → **0.3.0** (new examples + new templates), plus a matching `CHANGELOG.md` entry. `portable/` follows the bump via rebuild.
- The verdict vocabulary stays WORKS / PARTIAL / BROKEN / INCONCLUSIVE / NOT-DECLARED. A new status is allowed only with real meaning. This plan adds **CONSENT-PENDING** for the TCC case and **CLIENT-NOT-ALLOWED** for a hosted server that refuses the client even with a valid token.

## Review Focus

1. **Facade server, operation not in the catalog** → the probe records NOT-DECLARED and never calls `ps_do`. Pinned by `test_facade_op_not_in_catalog_is_not_declared` (Task 1).
2. **Name call succeeds, script call times out** → CONSENT-PENDING, never "app busy" or BROKEN. Pinned by `test_automation_split_name_ok_script_timeout` (Task 1).
3. **Registration points at Beta but 2026 answered (or the reverse)** → identity mismatch, a hard failure before any verdict. Pinned by `test_app_identity_mismatch_fails` (Task 1).
4. **A mutating op returns success text but state is unchanged** → PARTIAL, never WORKS. Pinned by the `delete_layer_mask` known-bad row in the scenario (Task 5), and in method form in SKILL.md (Task 2).
5. **Hosted connector, signed in but refused** (`AUTHORIZED` then a non-401 failure) → CLIENT-NOT-ALLOWED, never "sign in again" and never "no capabilities". Pinned by `test_skill_md_tcc_rung`'s sibling `test_skill_md_client_not_allowed` (Task 2: the body contains `CLIENT-NOT-ALLOWED` and `mcp-logs-`) and by the example's blocked-state wording (Task 4).

---

### Task 0: Phase 0 preflight (read-only) — `cloud:the photoshop MCP is registered only at local scope in ~/3d-studio, so a session started elsewhere cannot reach it`

**Files:** none modified.

- [ ] **Step 1:** Write three sentences connecting Task 1 to the Goal (rule: plan-airtight item 3).
- [ ] **Step 2:** `git -C ~/ClaudeWorkspace/mcp-smoke-test status --porcelain` → expect only `?? dist/` and this plan file. Anything else is someone's work: stop and ask.
- [ ] **Step 3:** Create the worktree with an absolute path: `git -C ~/ClaudeWorkspace/mcp-smoke-test worktree add -b feat/new-generation-app-mcps ~/ClaudeWorkspace/.wt/mcp-smoke-test-newgen`. Copy this plan file in, because it is untracked and does not travel with the branch.
- [ ] **Step 4:** Baseline in the worktree: `pytest -q -n auto > /tmp/mst-p0.txt 2>&1; echo EXIT:$?` → expect `48 passed`, `EXIT:0`.
- [ ] **Step 5:** Capture fixtures with **read-only** calls through the `photoshop` MCP (no document needed): `ps_catalog` (no args) and `ps_get_state`. Save the raw text to `tests/fixtures/ps_catalog.txt` and `tests/fixtures/ps_get_state.txt`. Strip any document paths from `ps_get_state` before saving. Receipt: both files are non-empty, and the catalog contains `delete_layer_mask` and `place_image`. If Photoshop is not running, `ps_catalog` may still answer server-side. If it does not, ask the user to open Photoshop Beta. Do NOT open a document.
- [ ] **Step 6:** Record the Adobe connector state: ToolSearch `adobe-for-creativity`. Note "connected" or "refused" for Task 4.

### Task 1: `probe_facade.py.tmpl` — facade gating, automation split, app identity — `cloud:parser must be fitted to the Task 0 fixtures in the same session that captured them`

**Files:**
- Create: `skills/mcp-smoke-test/templates/probe_facade.py.tmpl` (token-free, stdlib only, copied as-is like `probe_helpers.py.tmpl`)
- Create: `tests/test_probe_facade.py`, `tests/fixtures/ps_catalog.txt`, `tests/fixtures/ps_get_state.txt`
- Modify: `scripts/build-portable.py` (`COPY_FILES` += the new template and nothing else; the fixtures are tests, not payload)

**Interfaces — Produces:**
- `catalog_operations(catalog_text: str) -> set[str]`: operation names parsed from a `ps_catalog` response. Raises `ValueError` on an empty result, because an empty extraction is a failure and never a pass.
- `facade_gate(operation: str, ops: set[str]) -> str | None`: returns `None` when the operation may be called, or `"NOT-DECLARED"`.
- `classify_automation(name_rc: int, script_rc: int) -> str`: returns `"OK"` (0,0), `"APP-UNREACHABLE"` (name failed), `"CONSENT-PENDING"` (name 0, script 124 timeout), or `"SCRIPT-ERROR"` (name 0, script any other non-zero).
- `automation_commands(app_name: str, timeout_s: int = 10) -> tuple[list[str], list[str]]`: the two argv lists. The name check is `osascript -e 'tell application "<app_name>" to get name'`. The script check is a `do javascript "app.version"` call wrapped in `timeout <timeout_s>`.
- `expected_version(app_path: str) -> str`: reads `CFBundleShortVersionString` from `<app_path>/Contents/Info.plist` via `plistlib`.
- `assert_app_identity(reported_version: str, expected: str) -> None`: raises `AssertionError("identity mismatch: expected <e>, answered <r>")` unless the major.minor values match.

- [ ] **Step 1: Write the failing tests** in `tests/test_probe_facade.py`. Load the template with `importlib` from the `.tmpl` path, the same way `test_probe_closure.py` loads helpers.
  - `test_catalog_fixture_parses`: `{"delete_layer_mask", "place_image"} <= catalog_operations(fixture)` and `len(...) >= 100`.
  - `test_catalog_empty_raises`: `catalog_operations("")` raises `ValueError`.
  - `test_facade_op_not_in_catalog_is_not_declared`: `facade_gate("no_such_op", ops) == "NOT-DECLARED"`; `facade_gate("place_image", ops) is None`.
  - `test_automation_split_name_ok_script_timeout`: `classify_automation(0, 124) == "CONSENT-PENDING"`; also `(0,0)→"OK"`, `(1,124)→"APP-UNREACHABLE"`, `(0,1)→"SCRIPT-ERROR"`.
  - `test_automation_commands_shape`: the name argv contains `get name`, the script argv contains `do javascript`, and the script argv starts with `timeout`.
  - `test_expected_version_reads_plist`: write a temp `Info.plist` with `CFBundleShortVersionString = "28.2"` → `"28.2"`.
  - `test_app_identity_mismatch_fails`: `assert_app_identity("27.1.0", "28.2")` raises; `assert_app_identity("28.2.0 20261201", "28.2")` passes. Use the real shape from `ps_get_state.txt`.
- [ ] **Step 2:** `pytest -q tests/test_probe_facade.py` → FAIL (template missing).
- [ ] **Step 3:** Implement the six functions. Parse the catalog with `json.loads` if the fixture is JSON, otherwise with a regex fitted to the captured shape. Comment the choice in one line.
- [ ] **Step 4:** Known-bad discriminant: temporarily make `classify_automation` return `"OK"` for `(0,124)` → `test_automation_split…` must go RED. Restore. Then make `catalog_operations` return `set()` silently → `test_catalog_empty_raises` must go RED. Restore. Record both RED runs as receipts.
- [ ] **Step 5:** Add the template to `COPY_FILES`, then run `scripts/build-portable.py` and `scripts/build-portable.py --check; echo EXIT:$?` → `EXIT:0`. Full suite: `pytest -q -n auto; echo EXIT:$?` → `55 passed`, `EXIT:0`.
- [ ] **Step 6:** Commit by path (`git add skills/mcp-smoke-test/templates/probe_facade.py.tmpl tests/test_probe_facade.py tests/fixtures/ scripts/build-portable.py portable/ && git diff --cached --stat`), message `feat: probe_facade template — catalog gate, TCC split, app identity`.

### Task 2: SKILL.md — transport shapes, TCC rung, readback rule, facades, multi-app, hosted, trigger — `cloud:the skill's trigger description is user-facing method text reviewed in-session; expires once M1 passes`

**Files:** Modify `skills/mcp-smoke-test/SKILL.md`, `tests/test_skill_meta.py`.

Content decisions (the executor writes the prose):
- **New section `## Transport shapes`** with four rows: (A) single socket via in-app add-on (Blender, `:9876`); (B) proxy + in-app panel (the old adb-mcp Photoshop, `:3001` + UXP, *historical*); (C) direct OS scripting (AppleScript→ExtendScript; Photoshop-MCP-IMT; optional UXP bridge); (D) hosted HTTP + OAuth (Adobe for creativity), with no local process, port or plugin. Each row names its ladder rungs.
- **Ladder:** insert rung **2b "OS automation consent (TCC)" (shape C only, DETECT)** between "App running" and "Plugin installed". It uses the two-call split from `automation_commands()`. "Name OK + script timeout" = CONSENT-PENDING: screenshot or look for the dialog, never trust a "busy/modal" error. Shape D gets its own short ladder: (1) server registered + signed in (`/mcp`; a refused reconnect means sign in) → **(1b) client allowlist** → (2) `tools/list` non-empty → (3) one cheap read-only call → (4) credit/consent classification of every tool before any mutating call. Rung 1b is a DETECT step: read the client's MCP log (`~/Library/Caches/claude-cli-nodejs/<project>/mcp-logs-<server>/*.jsonl`), not the UI badge. `Auth result: AUTHORIZED` followed by a non-401 failure (e.g. `CLIENT_HTTP_NOT_IMPLEMENTED`), or a bare 403 to an unauthenticated `initialize` with no `WWW-Authenticate` header, means the server allows only approved clients. That verdict is **CLIENT-NOT-ALLOWED**, never "needs auth": signing in again cannot fix it (worked case: Adobe for creativity, 2026-12-23).
- **Functional verification:** promote "prefer an independent measurement path" to a **rule**: *every mutating operation is verified by reading state back through a different path, never by its return text.* Worked example: `delete_layer_mask` → read `hasUserMask` and mask-as-selection bounds via `ps_execute_script`.
- **Probe-reliability:** add a bullet *"Facade servers: gate on the operation catalog, not on `tools/list`"* (`catalog_operations` + `facade_gate`), and a bullet *"Multi-app registrations: one registration per app binary; the probe asserts which app answered (`expected_version` vs reported) before any verdict."*
- **When NOT to use:** replace the "pure HTTP/API wrappers" exclusion. Hosted connectors are now in scope as shape D. Plain API wrappers with no app engine behind them stay out.
- **Instantiation procedure:** step 1 names the two new templates, `probe_facade.py.tmpl` (facade/scripting servers only, copied as-is) and `SCENARIO.md.tmpl` (Task 5).
- **Trigger fix (waypoint finding):** the description must also match onboarding language as people actually say it: "set up / replace / switch to a new MCP server for an app", "check what an MCP connector can do", "why does the MCP say the app is busy". Keep it quoted strict YAML.

- [ ] **Step 1: Write failing tests** in `tests/test_skill_meta.py`:
  - `test_skill_md_has_transport_shapes`: the body contains `## Transport shapes` and each of `single socket`, `proxy`, `OS scripting`, `HTTP + OAuth`.
  - `test_skill_md_tcc_rung`: the body contains `CONSENT-PENDING` and `do javascript`.
  - `test_skill_md_readback_rule`: the body contains `never by its return text`.
  - `test_skill_md_names_probe_facade`: `probe_facade.py.tmpl` is in the body.
  - `test_description_covers_onboarding_phrasing`: the frontmatter description contains `replace` and `connector`.
  - `test_skill_md_client_not_allowed`: the body contains `CLIENT-NOT-ALLOWED` and `mcp-logs-`.
- [ ] **Step 2:** Run → 6 FAIL.
- [ ] **Step 3:** Edit SKILL.md with the content above. Anchor each Edit on a fresh Read.
- [ ] **Step 4:** Run the full suite (after a `build-portable.py` rebuild) → 61 passed, EXIT 0. Known-bad: delete the `## Transport shapes` heading → its test RED, then restore.
- [ ] **Step 5:** Commit by path: `docs(skill): transport shapes, TCC rung, readback rule, facade + multi-app + hosted`.

**Milestone M1 — QC offload** (`free:dispatch`, per the milestone-qc playbook): dispatch `probe_facade.py.tmpl`, `tests/test_probe_facade.py` and the SKILL.md diff to an out-of-family free lane. Ask: "for each Review Focus line, does a test exist that would go RED if the behaviour broke? Propose one mutation per line." Run every proposed mutation and record RED/GREEN. A GREEN mutation is a test gap: fix it before Task 3. Report `model_used`/`family` from the envelope.

### Task 3: Photoshop examples — new instance, old kept as history — `free:session`

Brief for the free session: this task's bullets, the "Context" section, `~/ClaudeWorkspace/surreal-waterfall/BUILD-RUNBOOK.md` (lines 50–74, read-only) and opening rules 5–6. The session works in the worktree only. Check its output: the Step 1 test passes, and every gotcha it states traces to a runbook line.

**Files:**
- `git mv skills/mcp-smoke-test/examples/photoshop.md skills/mcp-smoke-test/examples/photoshop-adb-mcp-historical.md`, then prepend `> **HISTORICAL (2026-12-23):** the adb-mcp 3-tier server was replaced by Photoshop-MCP-IMT; canonical is [photoshop.md](photoshop.md).`
- Create a new `skills/mcp-smoke-test/examples/photoshop.md` (shape C).
- Modify `scripts/build-portable.py` `COPY_FILES` (+ the historical file).

New `photoshop.md` content:
- Server, version pin, `PS_MCP_FACADE=1`, and the two registrations (Beta/2026) with why. Placeholder values: `MCP_SERVER_ARGV` = `["npx","-y","@immersive-media-technologies/photoshop-mcp-imt@1.1.4"]`; `MCP_SERVER_ENV` includes `PATH`, `PS_MCP_FACADE`, `PHOTOSHOP_PATH`; `SMOKE_CALL` = `ps_get_state`; `APP_CONFIG_DIR` *(diverges, versions from `/Applications/Adobe Photoshop*/…app` Info.plist)*.
- Ladder for shape C: MCP enabled → app running → **TCC two-call split** → (optional UXP bridge) → smoke `ps_get_state` + app identity.
- Facade notes: enumerate via `ps_catalog`, call via `ps_do`, `ps_skill` router first.
- Gotchas table (from the runbook): place auto-fit; scale before `remove_background`; `delete_layer_mask` false success; `recipe_gradient_fade` refuses a masked smart object; grouping only via `ps_execute_script`; `apply_color_grade teal_orange` is weak.
- Status line: "2026-12-23 waterfall re-run, ~45 ops, zero errors; probe not yet instantiated (Task 6)."

- [ ] **Step 1: Failing test** in `tests/test_skill_meta.py`, `test_photoshop_examples`: `photoshop.md` contains `ps_catalog`, `PHOTOSHOP_PATH`, `delete_layer_mask`, `CONSENT-PENDING`, and does **not** contain `:3001`. `photoshop-adb-mcp-historical.md` starts with `> **HISTORICAL`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Write the files. **Step 4:** Rebuild portable and run the full suite → 62 passed, EXIT 0. Check that `test_portable_closure_complete_and_no_escapes` still resolves every `../` link.
- [ ] **Step 5:** Commit by path (the session's own model attribution trailer): `docs(examples): Photoshop-MCP-IMT instance; adb-mcp example kept as historical`.

### Task 4: Hosted-connector example — `cloud:needs the user's Adobe sign-in, which only an attended session can request`

**Files:** Create `skills/mcp-smoke-test/examples/adobe-for-creativity.md`. Modify `COPY_FILES`.

- [ ] **Step 1:** Re-test the blocker first, because the 2026-12-23 verdict may decay. Run the no-token `curl` probe from the "Official connector" section, read the README table, and check adobe/skills#184. If the endpoint still answers a bare 403 and the plugin route is still unsupported, write the example as **documented-only + CLIENT-NOT-ALLOWED** (skip Step 2). If it now answers 401 with `WWW-Authenticate`, ask the user ONE question: "The Adobe endpoint now issues a proper sign-in challenge — sign in via /mcp now, or ship documented-only?" Then STOP until they answer.
- [ ] **Step 2 (only if reachable and signed in):** Read the live tool list (ToolSearch `adobe-for-creativity`). Diff it against the capability table in this plan: new, missing and renamed tools. Run `adobe_mandatory_init`, then ONE `font_search` (fallback `image_list_presets`). Receipt: non-error results. **No other calls.** If a tool's schema or description mentions credits, mark it so.
- [ ] **Step 3:** Write the example as shape D. Include the ladder, the corrected capability table (each row marked *verified* or *documented*), the "complements, does not replace" verdict, and the never-call list (`asset_share_link`, `asset_invite_collaborators`, any generative or render call without consent).
- [ ] **Step 4: Test** `test_hosted_example`: the file contains `HTTP + OAuth`, `/mcp`, `credits`, `asset_share_link`. Run the full suite after a rebuild → 63 passed, EXIT 0.
- [ ] **Step 5:** Commit by path.

### Task 5: Scenario test — the waterfall dogfood, made reusable — `free:session`

Brief for the free session: this task's text, the "Context" section, the runbook lines 50–74 (read-only) and opening rules 2, 5 and 6. Check its output: the Step 1 test passes, every scenario row has a readback through an independent path, and row 6 expects PARTIAL.

**Decision:** yes, the method grows a functional end-to-end **scenario** layer, but **not** inside `probe-capabilities.py.tmpl` (byte-pinned to Blender). A scenario is an ordered build of a small throw-away composite. Every step has a readback assertion. It catches what per-tool probes miss: interactions (place → scale → cutout order), auto-fit side effects, and false-success ops.

**Files:**
- Create: `skills/mcp-smoke-test/templates/SCENARIO.md.tmpl`: a token-free skeleton. Each row has a step, the call, the readback (via an independent path), the expected value, a known-bad expectation where one exists, and cleanup.
- Modify: `skills/mcp-smoke-test/examples/photoshop.md`: add a `## Scenario: Ascending Falls mini` section filled from the template (below).
- Modify: `SKILL.md`: one paragraph under Functional verification. Modify `COPY_FILES`.

Photoshop scenario rows (values from the 2026-12-23 runbook):
1. `create_document` 1920×1080 named `mst-scenario-<pid>` → readback doc size 1920×1080.
2. `place_image` the cliffs plate (from `~/ClaudeWorkspace/surreal-waterfall/`, **read-only source**) → layer exists, and its bounds are canvas-fitted (height 1080), *not* native size (the fit-to-canvas gotcha is the expectation).
3. Scale the character layer to target size **before** cutout → bounds match.
4. `ps_recipe remove_background` → `hasUserMask` true, and the mask-selection bounds are strictly inside the layer bounds.
5. Group two layers via `ps_execute_script` (`layerSets.add` + `move`) → `layerSets.length` +1, and the children are inside it.
6. **Known-bad row:** `ps_do delete_layer_mask` → expect PARTIAL (`hasUserMask` still true) while the server bug stands. If it reads WORKS, the upstream bug was fixed: update the gotcha.
7. `ps_export_frame` PNG to `/tmp/mst-scenario-<pid>.png` → the file exists and is 1920×1080.
8. Cleanup: close the scenario document **without saving**, remove the temp PNG, and confirm `openDocumentCount` is back to the pre-run value.

- [ ] **Step 1: Failing test** `test_scenario_template_and_instance`: the template has the column headers `Readback` and `Known-bad`. `photoshop.md` has `## Scenario: Ascending Falls mini`, `delete_layer_mask`, and `without saving`. The template contains no `{{`.
- [ ] **Step 2–4:** fail → write → rebuild + full suite → 64 passed, EXIT 0.
- [ ] **Step 5:** Commit by path.

### Task 6: Live dogfood of the scenario (attended) — `cloud:human gate, and the photoshop MCP is local-scope in ~/3d-studio`

- [ ] **Step 1:** Ask ONE question: "Run the Photoshop scenario live on Photoshop Beta now? It opens a scratch document, never touches ascending-falls*.psd, and closes without saving." Options: *Run on Beta* / *Run on Beta + 2026* / *Not now*. STOP until answered. Confirm no other session is mid-edit in Photoshop.
- [ ] **Step 2:** Run the automation split for the chosen app(s), then `ps_get_state` + `assert_app_identity`. For 2026, use the `photoshop-2026` server; this is its first exercise.
- [ ] **Step 3:** Run the scenario rows in order, one call at a time. Record each verdict and its readback values in `examples/photoshop.md` → "Status".
- [ ] **Step 4:** Receipt: `openDocumentCount` before == after, the temp PNG is removed, and `ascending-falls*.psd` mtimes are unchanged (`stat -f %m` before/after).
- [ ] **Step 5:** Commit the status update by path.

### Task 7: Release (gated) — `cloud:crosses the push/merge/tag permission boundary`

- [ ] **Step 1:** Bump `.claude-plugin/plugin.json` to `0.3.0` and add a `CHANGELOG.md` `## [0.3.0] — <date>` entry (Added: probe_facade, SCENARIO template, hosted + new Photoshop examples; Changed: SKILL.md shapes/ladder/rules, description). Rebuild portable, run `--check` and the full suite → EXIT 0. Commit by path.
- [ ] **Milestone M2 — QC offload** (`free:dispatch`): the whole-branch diff plus the CHANGELOG, sent to an out-of-family lane. Ask: "does each CHANGELOG claim have a delivery-level test or receipt?" Fix any gaps.
- [ ] **Step 2:** One final whole-branch review (a fresh reviewer on the most capable model; stated reason: final check).
- [ ] **Step 3:** Ask ONE question: "Branch `feat/new-generation-app-mcps` is green (receipts above). Ship 0.3.0 via `/ship-it` (merge, tag v0.3.0, release, plugin refresh), push the branch only, or stop here?" STOP until answered. Pushing does not authorize the merge.
- [ ] **Step 4 (only on "ship"):** `/ship-it`. Then verify tag visibility (`get-haiggoh plan` or `check-tag-visibility.py`, re-checked once after a short delay), refresh the installed plugin, and dogfood: invoke `/mcp-smoke-test` from a fresh session and confirm that `## Transport shapes` is in the loaded skill.
- [ ] **Step 5:** Close the 🧭 waypoint `mcp-smoke-test-prove-the` with evidence (see Do-not list). Then run `lasting-plans complete "docs/superpowers/plans/2026-12-23-new-generation-app-mcps.plan.md"`.

---

## Authority matrix

| Operation | Status | Gate question (verbatim) |
|---|---|---|
| Read files, run tests, read-only `ps_catalog`/`ps_get_state` | allowed now | — |
| Edits + local commits on `feat/new-generation-app-mcps` in the worktree | allowed after Status = `approved` | — |
| Adobe connector `adobe_mandatory_init` + one read-only call | allowed after sign-in | Task 4 Step 1 |
| Connector calls that may spend credits | separate user permission, per call | "This call may spend Adobe credits: <tool>. Run it?" |
| `asset_share_link`, `asset_invite_collaborators` | **prohibited** | — |
| Live Photoshop scenario (scratch document) | separate user permission | Task 6 Step 1 |
| Any write to `ascending-falls*.psd` or a user-open document | **prohibited** | — |
| Push, merge, tag, release, plugin refresh | separate user permission | Task 7 Step 3 |
| Editing `portable/` by hand, the plugin cache, or the six byte-pinned templates | **prohibited** | — |

## Delegated steps (Tasks 3, 5, M1, M2)

Tasks 3 and 5 go to a free headless session. It is resolved when the step starts: `remote-session.sh <alias>`, alias from the free-agents roster, never from this document. Isolation: it works in the plan's worktree only, and only on that task's files. Tasks 3 and 5 both touch `examples/photoshop.md`, so they run **one after the other**, never in parallel. Rejoin: the executor reviews the diff, runs the full suite, and commits nothing it has not read. M1 and M2 are stateless dispatches (`free-agent-tool.py`, with the files passed in). Their verdicts are claims: every proposed mutation is run locally before it counts. If no free lane is live, the executor does the task itself and says so in the final delivery answers.

## Adversarial review

- Putting the TCC rung into `interactive-guide.md.tmpl` → `test_doc_roundtrips` fails → someone "fixes" the Blender instance to match → the proven instance is rewritten. Rule: new content goes in new files (opening rule 6). Detect: the round-trip tests stay green with the Blender instance unchanged (`git -C ~/mcp-servers/blender-mcp status --porcelain` is empty).
- Hand-writing the `ps_catalog` parser from the tool description → a green test on an invented shape. Rule: the fixture comes from a real call (Task 0 Step 5). Detect: `test_catalog_fixture_parses` requires ≥100 ops including two known names.
- Trusting "Layer mask deleted" → the scenario reports WORKS. Detect: row 6 expects PARTIAL via the `hasUserMask` readback.
- The probe hits the wrong app via a shared bundle id → verdicts attributed to the wrong version. Detect: `assert_app_identity` runs before any verdict.
- A pipeline hides pytest's exit → a red suite reads green. Rule: redirect to a file and read `EXIT:$?` on its own line.
- A capability table written from docs is presented as live. Rule: every row is marked *verified* or *documented*. Detect: `test_hosted_example` + review.
- A free session writes gotchas that are not in the runbook. Detect: the rejoin review traces each gotcha to a runbook line.

## 🚫 Do-not list

- **DON'T** edit any of the six byte-pinned templates (`probe-capabilities.py.tmpl`, `probe_helpers.py.tmpl`, `test-APP.sh.tmpl`, `interactive-guide.md.tmpl`, `APP-MCP-CAPABILITIES.md.tmpl`, `PROJECT-NOTES.md.tmpl`) → **INSTEAD** add `probe_facade.py.tmpl` / `SCENARIO.md.tmpl` and put method text in SKILL.md → **DETECT** `git diff --stat main -- skills/mcp-smoke-test/templates/` lists only the two new files, and the round-trip tests pass → **AT** Tasks 1, 2, 5.
- **DON'T** open, save or export `ascending-falls*.psd` or any document you did not create → **INSTEAD** use a scratch document named `mst-scenario-<pid>`, closed without saving → **DETECT** `stat -f %m` on the PSDs is unchanged before vs after, and `openDocumentCount` before == after → **AT** Tasks 0, 6.
- **DON'T** call a credit-spending or sharing connector tool → **INSTEAD** use `adobe_mandatory_init` + one `font_search` → **DETECT** the Task 4 receipt lists exactly those calls → **AT** Task 4.
- **DON'T** hand-edit `portable/` or forget `COPY_FILES` → **INSTEAD** add the file to `COPY_FILES` and run `build-portable.py` → **DETECT** `build-portable.py --check; echo EXIT:$?` = 0 and `test_host_to_portable_file_set_is_pinned` passes → **AT** Tasks 1–5, 7.
- **DON'T** mark a capability *verified* that was only read in docs → **INSTEAD** label each row → **DETECT** the M2 QC question "each claim has a receipt?" → **AT** Task 4, M2.
- **DON'T** read push approval as merge/release approval → **INSTEAD** ask the Task 7 Step 3 question and stop → **DETECT** no `v0.3.0` tag exists without the user's recorded answer → **AT** Task 7.

**Plan-level false success:** all tests green and 0.3.0 shipped, but the skill still never fires on a real onboarding, or still describes the dead proxy setup. **Ruled out by:** the Task 7 Step 4 dogfood (the loaded skill has `## Transport shapes`, and `examples/photoshop.md` has no `:3001`). The auto-trigger half is checked at the next real onboarding, tracked on the 🧭 waypoint.

## Final delivery questions (answer at the end)

What is implemented versus planned? Which receipts ran (paste the `EXIT:` lines)? Is the Blender instance unchanged? Did the run stop at the Task 7 gate? Did each Do-not DETECT run? Which lane did Tasks 3/5 and M1/M2 (`model_used`/`family`), and how was its output checked?

Closing step: `lasting-plans complete "docs/superpowers/plans/2026-12-23-new-generation-app-mcps.plan.md"`
