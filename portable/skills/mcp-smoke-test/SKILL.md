---
name: mcp-smoke-test
description: Use when onboarding, smoke-testing, or verifying an MCP server that drives an external desktop app (Blender, Photoshop, Premiere, InDesign, Illustrator, and similar) — when you need to confirm the whole pipe is live, functionally probe each tool for what actually works vs silently no-ops, produce an evidence-based capabilities manual, or walk a user from "nothing connected" to "all green" via an interactive prereq ladder. Also use when you set up, replace, or switch to a new MCP server for an app, check what an MCP connector can do, diagnose why an MCP reports the app as busy, or want to generalize that method to a new MCP by instantiating the bundled templates.
---

# MCP Smoke-Test Playbook

A repeatable method for taking any MCP server that drives an **external desktop app** from
"is this even connected?" to a trustworthy, evidence-based map of what it can and cannot do.
Born from the Adobe Photoshop MCP work and first generalized against the Blender MCP
(`ahujasid/blender-mcp`) — see `examples/blender.md` for the fully-worked instance.

The durable value here is the **method**, not any one script. The `templates/` are a proven
starting point you instantiate per MCP; the deep, per-tool logic is inherently rewritten for each
app, but the engine, the reliability rules, and the ladder pattern carry over unchanged.

## When to use

Reach for this skill when you are onboarding or auditing an MCP that relays to an external app and
you need any of these four deliverables:

1. **A repeatable smoke test** — one read-only round-trip that proves the whole pipe is alive
   (Claude → MCP server → app bridge → app), fast, with an actionable failure hint.
2. **A functional capability probe** — per-tool verdicts (WORKS / PARTIAL / BROKEN / INCONCLUSIVE)
   established by assertions that can actually fail, written to a machine-readable report.
3. **An evidence-based capabilities manual** — a human-readable snapshot seeded from a probe run:
   what works, what's broken, workarounds, required setup, and how to refresh it.
4. **An interactive setup guide** — an ordered prereq ladder that walks a user from nothing
   connected to all-green, re-checking after each step.

## When NOT to use

Not for MCPs that are pure HTTP/API wrappers with no app engine behind them — a normal
integration test suffices. Hosted app connectors (below) ARE in scope as shape D. This skill
earns its keep when a **stateful app or app-engine service** sits between Claude and the result.

## Transport shapes

Every app-driving MCP is one of four shapes; the shape decides the ladder's rungs. Name the
shape before climbing:

| Shape | Transport | Example | Ladder |
|---|---|---|---|
| A | **single socket** — in-app add-on listens on a port | Blender MCP (`:9876`) | the standard ladder below |
| B | **proxy + in-app panel** — server → local proxy → UXP panel | old adb-mcp Photoshop (`:3001`) | *historical*; standard ladder + proxy/panel rungs |
| C | **OS scripting** — server drives the app directly via AppleScript→ExtendScript (optional UXP bridge) | Photoshop-MCP-IMT (10-tool facade over ~135 ops) | standard ladder + rung 2b (TCC consent); no socket rung |
| D | **hosted HTTP + OAuth** — cloud connector, no local process | Adobe for creativity (`https://adobe-creativity.adobe.io/mcp`) | the hosted ladder below; no local prereqs |

## The prereq ladder

Every app-driving MCP has the same shape of prerequisites; only the *how* differs. Climb them in
order, and after any user action **re-detect** before advancing. Each rung is either **DETECT**
(machine-checkable — you run a command) or **GUIDE** (an in-app action the user must take — prompt,
wait for confirmation, re-check). Never advance past a red rung; if a later rung fails, drop back
to the lowest failing one.

1. **MCP enabled in Claude** *(DETECT)* — the server isn't disabled for this project. Detect via
   `~/.claude.json` (`projects.<cwd>.disabledMcpServers`); confirm the user-scope `mcpServers`
   entry exists.
2. **App running** *(DETECT)* — the desktop app process is up (`pgrep`).
2b. **OS automation consent (TCC)** *(DETECT, shape C only)* — macOS Automation permission for
   the caller. Two-call split, both run: (1) `osascript -e 'tell application "<app>" to get name'`
   (Apple Events) and (2) `timeout 10 osascript -e 'tell app "<app>" to do javascript "app.version"'
   ` (scripting). Name answers but the script times out (rc 124) = **CONSENT-PENDING**: a hidden
   consent dialog is waiting, not a busy app — surface the dialog, never retry blindly.
3. **Plugin / add-on installed + enabled** *(DETECT presence / GUIDE enablement)* — the bridge
   plugin file is present on disk (detectable); the *enabled* checkbox usually is not (proven only
   by rung 4 succeeding).
4. **Bridge / socket connected** *(DETECT)* — the app is listening on its bridge port (`lsof`), i.e.
   the user clicked the app's "Connect" affordance.
5. **Optional features** *(DETECT status / GUIDE enablement)* — integrations gated by toggles and/or
   API keys; report state, guide enablement only on request.

The single end-to-end green signal is the smoke test passing. Each instance fills in the exact
detect command and guide text per rung — the interactive-guide template is where that lives.

**Hosted-connector ladder (shape D):** (1) server registered + signed in via `/mcp` — a refused
reconnect means sign in again → **(1b) client allowlist** → (2) `tools/list` non-empty → (3) one
cheap read-only call → (4) classify every tool's credit/consent cost before any mutating call.

Rung 1b is a DETECT step: read the client's MCP log
(`~/Library/Caches/claude-cli-nodejs/<project>/mcp-logs-<server>/*.jsonl`), **not the UI badge** —
the badge collapses every failure into "needs authentication". `Auth result: AUTHORIZED` followed
by a non-401 failure (e.g. `CLIENT_HTTP_NOT_IMPLEMENTED`), or a bare 403 to an unauthenticated
`initialize` with no `WWW-Authenticate` header, means the server allows only approved clients.
That verdict is **CLIENT-NOT-ALLOWED**: signing in again cannot fix it; look for a supported
client route instead (worked case: Adobe for creativity, 2026-12-23).

## Functional verification

The core rule: **classify by an assertion that can fail, never by "the call returned without an
error."** Return status lies for exactly the broken commands you care about. For each tool:

- Snapshot an observable piece of state **before**, run the tool, snapshot **after**, and require
  the expected delta. Examples: object count +1 after an add; opaque-area shrink after a cutout;
  PNG/image bytes present after a screenshot; a node of the expected type present after a material
  op; a reported flag matching the live toggle.
- **WORKS** = call ok AND the state changed as expected. **PARTIAL** = call ok but the change did
  not happen. **BROKEN** = the call did not report success — that includes MCP application errors
  (`result.isError=true`), not just transport errors; the flag, not the text prefix, is the check.
- Reserve **INCONCLUSIVE** for when the *verification read itself* was unavailable (you can't trust
  the verdict either way) — e.g. the state-reading call failed, or a network dependency was offline.
- **Verify every mutating operation by reading state back, never by its return text.** Read
  through a different path than the call wrote (e.g. `delete_layer_mask` says "deleted" — check
  `hasUserMask` and mask-as-selection bounds via `ps_execute_script` before believing it).
- Prefer an independent measurement path for the "after" read (e.g. run code in the app to count
  objects) rather than trusting the same tool's self-report.

Add instance-specific statuses only when they carry real meaning — e.g. Blender needed
`FIXED-PENDING-RELOAD` (the fix is on disk but the running add-on hasn't been reloaded).

A scenario is an ordered end-to-end build of a throw-away composite (see `SCENARIO.md.tmpl`).
Every row has a readback through an independent path — never the call's own return text — plus a
known-bad expectation where one exists, and a cleanup row. Scenarios catch what per-tool probes
miss: interaction side effects (place → scale → cutout order), auto-fit results, and false-success
operations. Row 6 of the Photoshop scenario is the known-bad `delete_layer_mask` case: it reports
PARTIAL while the server bug stands, never WORKS.

## Probe-reliability rules

These are hard-won; ignore them and the probe lies or hangs:

- **Drain the server's stderr to a FILE, never an unread `PIPE`.** A verbose MCP server fills the
  ~64KB OS pipe buffer after ~a dozen commands and then blocks on its next stderr write — a classic
  unread-pipe deadlock that masquerades as "stalls after ~13 commands." A file sink never blocks
  and stays inspectable. (`DEVNULL` or a reader thread also work; a file is the most debuggable.)
- **One `tools/call` at a time.** Never fire overlapping requests; the relayed app socket is
  typically per-call. Pace calls slightly if the transport connects/disconnects per call.
- **Retry a no-response once, then fail-fast — but NEVER blind-retry a mutating call.** A single
  missed response is usually a transient transport hiccup *for a read-only call* (the hung call
  never executed). For a call that WRITES state, a lost response does not mean the execution never
  happened: a blind retry applies the mutation a second time, and the app's auto-rename
  (`ASSERT_CUBE.001`) leaks the duplicate past name-based cleanup. Mutating calls are therefore
  never retried — the before/after state delta decides instead (effect landed = WORKS even with
  the response lost; nothing changed = BROKEN). A *second consecutive* read-only timeout is a
  real stall — write a partial report marked `aborted`,
  `stdout.flush()` (because `os._exit` skips buffer flush), and hard-exit. Never let one stall
  stamp every downstream command BROKEN (that manufactures false cascades).
- **Gate every call on the server's `tools/list`.** A tool the server does not declare cannot work;
  calling it only yields a pydantic/validation error, which is NOT a capability verdict — skip with
  a NOT-DECLARED marker instead.
- **Facade servers: gate on the operation catalog, not on `tools/list`.** A 10-tool facade
  (e.g. `ps_catalog`/`ps_do`) reaches ~135 operations `tools/list` never names. Enumerate through
  the catalog tool (`probe_facade.py.tmpl` has the parser), gate each call on it.
- **Multi-app registrations: one registration per app binary.** Sibling app versions can share a
  bundle id (Photoshop 2026 and Beta are both `com.adobe.Photoshop`), so the server binds to one
  app via its install path (`PHOTOSHOP_PATH`). The probe asserts which app actually answered
  (`expected_version` from the app's Info.plist vs the reported version) before any verdict.
- **Check `result.isError`, everywhere.** The JSON-RPC `error` key covers transport failures only;
  an MCP application error arrives as `result.isError=true` with content text that may not start
  with "error". A smoke or probe verdict that ignores the flag reads failures as PASS/PARTIAL.
- **Cleanup is ownership-aware.** Snapshot existence *before* each creating call and track an
  artifact for cleanup only when it was absent before and present after (`owned_new`). A name that
  already existed is the user's — deleting it destroys their state under the banner of cleanup.
- **Terminate the spawned server in `finally`,** and clean up every artifact the probe created in
  the app (objects, materials, documents, temp files) — restore the pre-probe state.
- **Plugins/add-ons don't hot-reload.** After a bridge-plugin code change, the user must reload it
  in-app; mark those steps user-in-loop, and don't reload over the very socket you're driving.
- **Spawn the SAME server Claude uses** (same command + env as the `~/.claude.json` entry), or the
  verdicts won't reflect Claude's real path.
- **Pass whatever arguments the server requires on every call** (e.g. some servers require a
  `user_prompt` field) — a validation error is not a capability verdict.

## Publish framing

Keep two categories strictly separate when deciding what to ship:

- **Upstreamable bug fixes** — defects in the MCP/add-on itself. Fix them **backward-compatibly**
  (e.g. version-guard an API change rather than a blind swap) and PR them upstream, scoped tight.
- **Novel additions** — the smoke test, probe, manual, and interactive guide. These are *your*
  tooling; they generalize into this skill, they do **not** belong in the upstream add-on PR.

Publish the skill itself through the ONE canonical `haiggoh` marketplace (never ship a per-plugin
`marketplace.json`), and bump `.claude-plugin/plugin.json`'s version on every published change.

## Instantiation procedure

To onboard a new MCP (call it `APP`):

1. Copy the six templates from `templates/` into the new instance repo, renaming `APP`/`test-APP`
   to the app:
   - `test-APP.sh.tmpl` — the launcher (smoke vs `--capabilities`).
   - `probe-capabilities.py.tmpl` — the stdio-JSON-RPC probe engine + a worked `run_probe` example.
   - `probe_helpers.py.tmpl` — the engine's pure helpers (result unwrapping with isError,
     verdict classification, ownership-aware cleanup, report summary). No tokens; copy as-is.
   - `APP-MCP-CAPABILITIES.md.tmpl` — the evidence-based manual skeleton.
   - `PROJECT-NOTES.md.tmpl` — the running record / diff-surface / two-tier-testing skeleton.
   - `interactive-guide.md.tmpl` — the prereq-ladder walkthrough.
2. For a **facade or OS-scripting server** (shape C), also copy
   `probe_facade.py.tmpl` (operation-catalog gate, TCC consent split, app-identity assert; no
   tokens; copy as-is). For any app, consider `SCENARIO.md.tmpl` — a functional end-to-end
   scenario skeleton (ordered build with a readback per step).
3. Fill the `{{PLACEHOLDER}}` tokens with the new MCP's values (see
   `templates/placeholder-manifest.md` for the full list, meanings, and the Blender example values).
4. Rewrite `run_probe`'s per-tool assertions for the new app's tools (the engine stays as-is).
5. Run the probe once and **seed the manual from that first report** — do not hand-write verdicts.
6. Climb the interactive guide's ladder to get to all-green, filling each rung's detect/guide.

See `examples/blender.md` for a complete worked instantiation with every token's Blender value.

## Branding (🔌)

When you begin working under this skill, lead your first substantive reply after `/mcp-smoke-test` with "🔌 mcp-smoke-test:" so the user can see which plugin just became active; the capabilities manual you produce leads with the mark too.
