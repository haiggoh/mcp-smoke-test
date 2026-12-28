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

## Status

2026-12-23 waterfall re-run, ~45 ops, zero errors; probe not yet instantiated (Task 6).
