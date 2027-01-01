# Worked example — Photoshop-MCP-IMT (direct OS-scripting shape C)

Instance repo: `~/mcp-servers/photoshop-mcp-imt/` (npx `@immersive-media-technologies/photoshop-mcp-imt@1.1.4`). This is the canonical Photoshop instance; the old adb-mcp setup is kept as [`photoshop-adb-mcp-historical.md`](photoshop-adb-mcp-historical.md).

## Placeholder values

| Token | Photoshop value |
|---|---|
| `MCP_SERVER_ARGV` | `["npx","-y","@immersive-media-technologies/photoshop-mcp-imt@1.1.4"]` |
| `MCP_SERVER_ENV` | `PATH`, `PS_MCP_FACADE=1`, `PHOTOSHOP_PATH` (plus the usual `PATH` passthrough) |
| `SMOKE_CALL` | `ps_get_state` |
| `APP_CONFIG_DIR` | *(diverges per app binary)* versions read from `/Applications/Adobe Photoshop *.app/Contents/Info.plist` `CFBundleShortVersionString` |

Two registrations at local scope in `~/3d-studio` (`~/.claude.json` → `projects.<~/3d-studio>.mcpServers`), both running `npx -y @immersive-media-technologies/photoshop-mcp-imt@1.1.4` with env `PS_MCP_FACADE=1`:

- `photoshop` → `PHOTOSHOP_PATH=/Applications/Adobe Photoshop (Beta)/Adobe Photoshop (Beta).app` (Beta 28.2 — the exercised app)
- `photoshop-2026` → `PHOTOSHOP_PATH=/Applications/Adobe Photoshop 2026/Adobe Photoshop 2026.app`

Both share bundle id `com.adobe.Photoshop`, so a server is bound to one app by `PHOTOSHOP_PATH` — one registration per app, and the probe asserts which app answered before any verdict.

## Prereq ladder (shape C)

1. MCP enabled in the project's MCP settings (`PS_MCP_FACADE=1`).
2. App running.
3. **Rung 2b — OS automation consent (TCC), shape C only, DETECT:** the two-call split:
   - name check: `osascript -e 'tell application "<app_name>" to get name'`
   - script check: `do javascript "app.version"` wrapped in `timeout <timeout_s>`
   Name answers + script times out (rc 124) = `CONSENT-PENDING` — a hidden macOS Automation consent dialog, not a busy app. Look for the dialog; never trust a "busy/modal" error. Name fails = `APP-UNREACHABLE`.
4. (optional) UXP bridge.
5. Smoke call `ps_get_state` + app identity: `expected_version` from the app's Info.plist vs the reported version, asserted via `assert_app_identity` before any verdict (Beta and 2026 share bundle id).

## Facade notes

The server exposes ~10 tool names via `tools/list` but ~135 operations through `ps_do {operation}` — gate on the operation catalog (`ps_catalog` + `catalog_operations` / `facade_gate`), not on `tools/list`. Call operations via `ps_do`, preferring the `ps_skill` router.

## Gotchas table (from the 2026-12-23 runbook)

| Gotcha | Behaviour |
|---|---|
| `place_image` auto-fits to canvas | The placed layer's height is 1080 (canvas-fitted), not its native size — scale before `remove_background`, not after. |
| `delete_layer_mask` false success | Returns "Layer mask deleted" but `hasUserMask` stays true; report PARTIAL, never WORKS (verified via `ps_execute_script` readback). |
| `recipe_gradient_fade` | Refuses a smart object that already has a mask. |
| Grouping | Works only via `ps_execute_script` (`layerSets.add` + `move`). |
| `apply_color_grade teal_orange` | Weak result. |

## Scenario: Ascending Falls mini

Filled from `SCENARIO.md.tmpl` (8 rows, cleanup last). Source plate is the cliffs image from
`~/ClaudeWorkspace/surreal-waterfall/` — read-only, never opened for editing. The scenario
document is `mst-scenario-<pid>`, closed without saving; the temp PNG is removed; `openDocumentCount`
is confirmed back to its pre-run value.

Row 6 is the known-bad delete_layer_mask case: expect PARTIAL (`hasUserMask` still true) while the
server bug stands; if it reads WORKS, the upstream bug was fixed and this gotcha is updated.

Before the run:

- If the session has no `ps_*` tools (for example it was started with `--strict-mcp-config`), stop and relaunch with the server passed by `--mcp-config`. A raw stdio JSON-RPC run proves the server, not the client path; label it so.
- With no document open, `ps_get_state` carries no version. Read identity with `ps_execute_script "return app.version"`.
- Record `app.preferences.rulerUnits` with `osascript … do javascript`, never through the server (it forces pixel units around every script). Restore it the same way in the cleanup row.

| # | Step | Call | Readback (independent path) | Expected | Known-bad |
|---|------|------|-----------------------------|----------|-----------|
| 1 | Create a scratch document | `ps_execute_script` `app.documents.add(1920, 1080, 72, 'mst-scenario-<pid>')` (`create_document` has no name argument) | doc size via `ps_get_state` | 1920×1080 | — |
| 2 | Place a plate | `place_image` from the read-only source plate | layer bounds via `ps_execute_script` | canvas-fitted only when larger than the canvas; otherwise native size | fit-to-canvas auto-scales a large plate |
| 3 | Scale before cutout | scale the character layer to target size, then centre on the canvas | layer bounds match target and lie on the canvas | bounds match target | — |
| 4 | Cutout | `ps_recipe remove_background` on a character plate with a separable background (`references/character/character_8.jpg`, figure on a flat ground, passed 2027-01-01; not `character_6`, a framed painting) | `hasUserMask` via `ps_execute_script`; mask-selection bounds strictly inside the layer bounds read with the mask disabled (`layer.bounds` is mask-aware) | `hasUserMask` true; mask inside layer. Equal bounds (framed or full-bleed plate) = INCONCLUSIVE | — |
| 5 | Group layers | `ps_execute_script` (`layerSets.add` + `move`) | `layerSets.length` +1 via `ps_execute_script`; children inside the set | group count +1 | — |
| 6 | Known-bad row: delete layer mask | `ps_do delete_layer_mask` | `hasUserMask` still true via `ps_execute_script` | PARTIAL — server reports success but state unchanged | false success "Layer mask deleted" while `hasUserMask` stays true |
| 7 | Export frame | `ps_export_frame` PNG to `/tmp/mst-scenario-<pid>.png` | file exists at 1920×1080 via filesystem stat | file exists, 1920×1080 | — |
| 8 | Cleanup | close scenario document without saving; remove temp PNG; restore `rulerUnits` via `osascript` | `openDocumentCount` back to pre-run value via `ps_get_state` | count restored; PNG removed | — |

## Status

2026-12-23 waterfall re-run, ~45 ops, zero errors; probe not yet instantiated (Task 6).

2026-12-28 live scenario run on **Photoshop Beta 28.2.0** (`photoshop` registration only; 2026 not
exercised). Driven over stdio JSON-RPC against the registered server; every readback via
`osascript … do javascript` (or `sips` for files), never the server's return text.

- TCC split: name rc 0, script rc 0 → no consent pending.
- Identity: `ps_get_state` with no document open returns only `{hasDocument, openDocumentCount}` —
  **no version**. Get it through the server with `ps_execute_script "return app.version"` →
  `28.2.0` from `/Applications/Adobe Photoshop (Beta)`; plist `28.2.0`; `assert_app_identity` OK,
  planted `27.3.0` raises.

| # | Step | Verdict | Readback |
|---|---|---|---|
| 1 | new doc `mst-scenario-<pid>` | WORKS | 1920×1080, documents 1. `create_document` has no name arg, so the doc is made via `ps_execute_script` `documents.add(…, name)` |
| 2 | `place_image` cliffs (native 1920×2273) | WORKS (gotcha holds) | smart object 912×1080 — canvas-fitted |
| 3 | place character + `scale_layer` 935.06 % | WORKS | placed 115×77 (low-dpi gotcha), scaled 1075×720 |
| 4 | `ps_recipe remove_background` | WORKS | `hasUserMask` true; masked extent 543×399 vs unmasked 1075×720. `layer.bounds` is mask-aware — compare against bounds read with the mask disabled. Center-scaling from a (0,0) place left the layer 480/321 px off-canvas, so strict-inside held on the right edge only: move the layer onto the canvas before the cutout |
| 5 | group via `ps_execute_script` | WORKS | layerSets 0→1, children `cliffs, character` |
| 6 | `ps_do delete_layer_mask` (known-bad) | **PARTIAL** — bug stands | server "Layer mask deleted"; `hasUserMask` true before and after |
| 7 | `ps_export_frame` PNG | WORKS | file absent→present, png 1920×1080; doc still unsaved |
| 8 | `close_document save:false`, rm PNG | WORKS | documents 1→0, PNG gone |

Receipts: `openDocumentCount` 0 before == 0 after; `ascending-falls*.psd` `stat -f %m`
1798019616 / 1798018514 unchanged; no file in `surreal-waterfall/` newer than the run start.

2026-12-30 live scenario run on **Photoshop Beta 28.2.0**, **run through MCP client tools**
(`mcp__photoshop__ps_*` in an interactive Claude Code session, `photoshop` registration only; 2026
not exercised). TCC split: name rc 0, script rc 0. Identity: `ps_execute_script "return app.version"`
→ `28.2.0 | /Applications/Adobe Photoshop (Beta)`; plist `28.2.0`. Plates: `references/cliffs/cliffs_0.jpg`
(500×592), `references/character/character_6.jpg` (500×720).

| # | Step | Verdict | Readback |
|---|---|---|---|
| 1 | new doc `mst-scenario-97747` via `ps_execute_script` | WORKS | `ps_get_state`: 1920×1080, id 83, documents 1 |
| 2 | `place_image` cliffs_0 | WORKS; **row wording wrong** | 500×592 native — fit-to-canvas only shrinks a plate larger than the canvas (the 12-28 plate was 1920×2273) |
| 3 | place character, `scale_layer` 125 %, `move_layer` (710, 180) | WORKS | bounds 648,90,1273,990 (625×900), centred, on canvas |
| 4 | `ps_recipe remove_background` | `hasUserMask` WORKS; strict-inside **INCONCLUSIVE** | masked = unmasked bounds 648,90,1273,990; mask-as-selection 647,89,1274,991. character_6 is a framed painting, so the whole frame is the subject: **row does not pin a plate with a separable background** |
| 5 | group via `ps_execute_script` | WORKS | separate readback: layerSets 0→1, children `character_6, cliffs_0` |
| 6 | `ps_do delete_layer_mask` (known-bad) | **PARTIAL** — bug stands | server "Layer mask deleted"; `hasUserMask` true before and after; no history state added |
| 7 | `ps_export_frame` PNG | WORKS | absent→present; `sips` png 1920×1080 |
| 8 | `close_document save:false`, rm PNG, restore `rulerUnits` | WORKS | `ps_get_state` documents 1→0; PNG gone |

Receipts: `openDocumentCount` 0 before == 0 after; `rulerUnits` via `osascript … do javascript`
`Units.PIXELS` before == `Units.PIXELS` after; `ascending-falls*.psd` `stat -f %m`
1798019616 / 1798018514 before == after; no file in `surreal-waterfall/` newer than the run start.
Rows whose wording was still wrong: **2** (canvas-fit holds only for a plate larger than the
canvas) and **4** (needs a named character plate with a separable background).

2027-01-01 live scenario run on **Photoshop Beta 28.2.0**, **raw stdio JSON-RPC** against the
registered `photoshop` server (this session exposed no `ps_*` client tools, so it proves the
server, not the client path; 2026 not exercised). Every readback via `osascript … do javascript`
or `sips`. TCC split: name rc 0, script rc 0. Identity: `ps_execute_script "return app.version"`
→ `28.2.0 | /Applications/Adobe Photoshop (Beta)`; plist `28.2.0`; `assert_app_identity` OK,
planted `27.3.0` raises. Plates: `references/cliffs/cliffs_0.jpg` (500×592),
`references/character/character_8.jpg` (500×665, figure on a flat blue ground).

| # | Step | Verdict | Readback |
|---|---|---|---|
| 1 | new doc `mst-scenario-75378` via `ps_execute_script` | WORKS | 1920×1080, documents 1 |
| 2 | `place_image` cliffs_0 at (0,0) | WORKS | smart object 0,0,500,592 — native size (smaller than canvas) |
| 3 | place character_8 at (710,208), `scale_layer` 135 % centre | WORKS | 710,208,1210,873 → 623,92,1298,990 (675×898), centred, on canvas |
| 4 | `ps_recipe remove_background` | **WORKS** — strict-inside on all four edges | `hasUserMask` true; mask-selection 648,118,1283,967 inside mask-disabled bounds 623,92,1298,990. **character_8 is the plate that pins this row** |
| 5 | group via `ps_execute_script` | WORKS | layerSets 0→1, `mst-group` children `character_8, cliffs_0` |
| 6 | `ps_do delete_layer_mask` (known-bad) | **PARTIAL** — bug stands | server "Layer mask deleted"; `hasUserMask` true before and after; historyStates 16→16 |
| 7 | `ps_export_frame` PNG | WORKS | absent→present; `sips` png 1920×1080; doc still unsaved |
| 8 | `close_document save:false`, rm PNG, restore `rulerUnits` | WORKS | documents 1→0; PNG gone |

Receipts: `openDocumentCount` 0 before == 0 after; `rulerUnits` `Units.PIXELS` before == after;
`ascending-falls*.psd` `stat -f %m` 1798019616 / 1798018514 before == after; 0 files in
`surreal-waterfall/` newer than the run start.
