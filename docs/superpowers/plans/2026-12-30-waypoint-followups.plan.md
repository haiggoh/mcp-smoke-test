# mcp-smoke-test waypoint follow-ups Implementation Plan

**Status:** approved (user's words "approved. /plan-airtight", session 396d946f, 2026-12-30 03:22 CET)

> **Lasting Plans:** when every task below is done, set the Status line to `completed` by running `lasting-plans complete "docs/superpowers/plans/2026-12-30-waypoint-followups.plan.md"` as the closing step. If it rejects a repo-local plan, edit the Status line directly and say so.

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (native), plus one final whole-branch review. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Close the gaps behind waypoints `mcp-smoke-test-tighten` and `claude-desktop-photoshop-mcp`.

**Architecture:** Text fixes to the scenario template and its Photoshop instance, pinned by tests, released as 0.3.1. The desktop reconnect is a diagnosis task that ends in a written finding, not a speculative fix.

**Tech Stack:** Markdown, pytest, `scripts/build-portable.py`, `rtc-ship.json`.

**Spec:** the two waypoints (`waypoints.py show <id>`) and the Status section of `skills/mcp-smoke-test/examples/photoshop.md` (run of 2026-12-28).

**Playbooks applied:** `~/.claude/plans/_PLAYBOOKS/Playbook-milestone-qc-offload-test-proof.md` (Task 1b) and `Workflow — Feature Branches, Git Checkpoints, and Safe Work Preservation.md` (Task 1 worktree).

## Opening rules

1. Highest granted boundary: edits and local commits on `fix/scenario-rows` in its worktree. Push, merge, tag, release and plugin refresh each need a separate answer (Task 4).
2. Live Photoshop and the desktop click each need the user's answer first (Tasks 2, 3).
3. Never touch `ascending-falls*.psd` or a document you did not create.
4. Do not start or stop a remote session, and never kill anything on ports 4141-4190 or 8000-8010.

## Authority matrix

| Operation | Status | Gate question |
|---|---|---|
| Read, test, edit and commit in the worktree | allowed now | — |
| Free stateless dispatch of the Task 1 diff (no secrets in it) | allowed now | — |
| Live scenario on Photoshop Beta | user permission | Task 2 Step 1 |
| Desktop reconnect click | user action | Task 3 Step 1 |
| Push, merge, tag, release, plugin refresh | user permission | Task 4 Step 3 |
| `photoshop-2026`, killing processes, editing `~/.claude.json` or the launcher | prohibited | — |

At a gate: ask that one question, with the receipts that show its prerequisites, then stop. No recurring reminders.

## Phase 0 (before any edit)

Write three sentences linking Task 1 to the Goal. Then, read-only: `git -C ~/ClaudeWorkspace/mcp-smoke-test status --porcelain` (expect only this plan and possibly `dist/`; anything else: stop and ask), `git log --oneline -1` (expect `3326e3e` or a descendant), and `pytest -q; echo EXIT:$?` (expect 68 passed, 0).

## Side effects

| Step | Effect | Guard |
|---|---|---|
| Task 1b | sends repo text to a free provider | public skill text only |
| Task 2 | spends paid tokens; creates a scratch document; may change `rulerUnits` | user gate; restore; receipts |
| Task 2 temp config | `/tmp/mst-mcp-photoshop.json` holds the server env | check it for secrets before writing; delete after |
| Task 4 | publishes | user gate |

## Global Constraints

- The six Blender-pinned templates stay byte-unchanged. `SCENARIO.md.tmpl` is not one of them and stays token-free.
- Never edit `portable/` by hand. Rebuild it.
- Tests run with plain `pytest -q` (no xdist here). Baseline: 68 passed.

## Facts found 2026-12-30

- **Confirmed:** `~/.local/bin/claude-cloud-lean` passes `--strict-mcp-config`. The launched Task 6 sessions (`9dc9539a`, `81ac5880`) have no MCP log at all. So the "photoshop tools not exposed" finding is the launcher, not the server.
- **Confirmed:** the server connects in a desktop-launched session (`d640897f`, 8 s, stdio).
- **Confirmed:** in `~/Library/Logs/Claude-3p/main*.log`, desktop `mcpReconnect` calls on 2026-12-23 log failures for the Adobe connector only. The call at 12:04:41 has no result line.
- **Unknown:** which server the user clicked, and what the desktop UI showed.
- **Unknown to inspect (Task 2):** whether `--mcp-config` passed after `claude-cloud-lean` is honoured. The wrapper adds `--strict-mcp-config`, which should still load an explicit config.
- **Dated (server instructions, v1.1.4):** the server forces pixel units around every script, so a `rulerUnits` read through the server is not the user's setting.

## Review Focus

1. Layer placed off-canvas before cutout: row 4 must centre it first (Task 1 test).
2. Scratch document without a name: cleanup could close the wrong document; row 1 must name it (Task 1 test).
3. No document open: identity has no version in `ps_get_state`; the template must say where to read it (Task 1 test).
4. A session started with `--strict-mcp-config`: the scenario must say to stop, not to fall back to raw JSON-RPC silently (Task 1 test).
5. The run changes a Photoshop preference and leaves it: record and restore `rulerUnits` outside the server (Task 1 test).

---

### Task 1: Scenario template and Photoshop instance — `cloud:the takeover standing rules this session adopted forbid starting another remote session, so free:session is unavailable here`

**Files:**
- Modify: `skills/mcp-smoke-test/templates/SCENARIO.md.tmpl`, `skills/mcp-smoke-test/examples/photoshop.md` (scenario section)
- Test: `tests/test_skill_meta.py`

- [ ] **Step 1: Worktree** `git -C ~/ClaudeWorkspace/mcp-smoke-test worktree add -b fix/scenario-rows ~/ClaudeWorkspace/.wt/mcp-smoke-test-rows main`, then copy this untracked plan into it.
- [ ] **Step 2: Failing test**

```python
def test_scenario_rows_match_the_live_run():
    from conftest import TEMPLATES, EXAMPLES_DIR
    for path in (os.path.join(TEMPLATES, "SCENARIO.md.tmpl"),
                 os.path.join(EXAMPLES_DIR, "photoshop.md")):
        text = open(path).read()
        for needle in ("app.documents.add", "centre on the canvas", "mask disabled",
                       "app.version", "--strict-mcp-config", "rulerUnits", "osascript"):
            assert needle in text, f"{os.path.basename(path)} missing {needle!r}"
        row1 = next(l for l in text.splitlines() if l.startswith("| 1 |"))
        assert "app.documents.add" in row1, f"row 1 still uses the old call in {path}"
```

- [ ] **Step 3:** `pytest -q tests/test_skill_meta.py` → FAIL.
- [ ] **Step 4: Edit both files** (in `photoshop.md` this is the scenario table; add one there if it has none with a `| 1 |` row)
  - Row 1 call: `ps_execute_script` with `app.documents.add(1920, 1080, 72, 'mst-scenario-<pid>')` (`create_document` has no name argument).
  - Row 3: after scaling, centre on the canvas.
  - Row 4 readback: mask-selection bounds strictly inside the layer bounds read with the mask disabled (`layer.bounds` is mask-aware).
  - Preamble: with no document open, read identity with `ps_execute_script "return app.version"`.
  - Preamble: if the session has no `ps_*` tools (e.g. started with `--strict-mcp-config`), stop and relaunch with the server passed by `--mcp-config`. A raw stdio JSON-RPC run proves the server, not the client path; label it so.
  - Preamble and row 8: record `app.preferences.rulerUnits` with `osascript … do javascript` (never through the server) before the run, and restore it the same way after.
- [ ] **Step 5:** `python3 scripts/build-portable.py && python3 scripts/build-portable.py --check; echo EXIT:$?` → 0. `pytest -q; echo EXIT:$?` → 69 passed, 0.
- [ ] **Step 6 (known-bad):** restore the old row 1 call in the template → the new test goes RED; put it back. Show both runs.
- [ ] **Step 7:** Commit by path: `fix(scenario): rows and preamble match the 2026-12-28 live run`, with the running model's trailer.
- [ ] **Receipt:** `git diff --stat main..HEAD` lists only the two scenario files, the test and `portable/`.

### Task 1b: Milestone M1 QC — `free:dispatch`

- [ ] Send the diff and the new test with `free-agent-tool.py` to an out-of-family lane. The brief is self-contained and carries the agent-briefing index: ask for one mutation per Review Focus line.
- [ ] Treat the reply as claims. Check each file name exists, run each mutation in the worktree, restore, and record RED or GREEN. A GREEN one is a test gap: fix it.
- [ ] Receipt: `model_used` and `family` from the envelope, and a clean `git status --porcelain`.

### Task 2: Live client-path run — `cloud:needs the local Photoshop app and the user's consent click`

- [ ] **Step 1:** Ask the user: "Re-run the scenario on Photoshop Beta through real MCP tools?" Stop until answered. Confirm no other session is using Photoshop.
- [ ] **Step 2:** Write `/tmp/mst-mcp-photoshop.json` from the `photoshop` entry in `~/.claude.json` → `projects["<~/3d-studio>"].mcpServers`. Launch with `launch-claude-session --cwd ~/3d-studio --prompt-file <brief> -- --model <id from the gateway catalog> --mcp-config /tmp/mst-mcp-photoshop.json`.
- [ ] **Step 3:** Prove the start from the new session's transcript, not the launcher verdict. Before any second launch, look for a new transcript. Receipt: a `mcp__photoshop__ps_*` tool call in it.
- [ ] **Step 4:** Receipts: `rulerUnits` (via `osascript`) equal before and after, `openDocumentCount` equal, PSD mtimes unchanged, temp config deleted. Record in `examples/photoshop.md` Status and commit by path.

### Task 3: Desktop reconnect diagnosis — `cloud:needs a click in the desktop app`

**Files:** none until a cause is shown.

- [ ] **Step 1:** In a desktop session in `~/3d-studio`, ask the user to click reconnect on `photoshop` once and report what the UI shows.
- [ ] **Step 2:** `grep -E 'mcpReconnect' ~/Library/Logs/Claude-3p/main.log | tail -5` and read the newest file in `~/Library/Caches/claude-cli-nodejs/-Users-bra0002h-3d-studio/mcp-logs-photoshop/`.
- [ ] **Step 3: Decide**
  - `-> connected` but the UI says otherwise: desktop UI bug. Draft a report.
  - `failed: <status>`: follow that status.
  - No result line within 60 s: the call hangs. Check `pgrep -f photoshop-mcp-imt | wc -l` for a leftover server and record it (never print argv).
  - Reconnect works: it does not reproduce. Close with that evidence.
- [ ] **Step 4:** Put the finding on waypoint `claude-desktop-photoshop-mcp` with the log lines' timestamps.

### Task 4: Ship 0.3.1 — `cloud:crosses the push/release boundary`

- [ ] **Step 1:** Bump `.claude-plugin/plugin.json` to `0.3.1`, add the CHANGELOG entry (say whether the new rows were run live), rebuild portable, run the suite → EXIT 0, commit by path.
- [ ] **Step 2:** One fresh whole-branch review.
- [ ] **Step 3:** Ask: "Ship 0.3.1 via /ship-it, push the branch only, or stop?" Stop until answered.
- [ ] **Step 4:** After shipping, confirm the installed copy has the new rows, close `mcp-smoke-test-tighten` with the commit and test count, and run the closing step below.

## Not planned

`mcp-smoke-test-prove-the` stays open. A staged onboarding would contaminate the check, so it waits for the next real MCP setup.

## Adversarial review

| Shortcut | False success | Harm | Rule | Detect |
|---|---|---|---|---|
| Add the needle words in a footnote | test green | rows still wrong | edit the rows | row 1 assertion; read the diff |
| Read `rulerUnits` via the server | before == after | user's units stay changed | `osascript` only | test needle; Task 2 receipt |
| Trust the launcher verdict | NOT_STARTED, then relaunch | two sessions driving Photoshop | read the transcript | one new transcript with the brief |
| Raw JSON-RPC when tools are missing | rows pass | client path still untested | stop and relaunch | `mcp__photoshop__` calls in the transcript |
| Pipe pytest through `tail` | green | failing suite ships | read `EXIT:$?` | receipt shows EXIT |
| Edit the main checkout | tests pass there | the branch ships without it | work in the worktree | main `git status` unchanged |

## 🚫 Do not

- **DON'T** read or restore `rulerUnits` with `ps_execute_script` → **INSTEAD** `osascript … do javascript` → **DETECT** the Status entry names the command and both values → **AT** Tasks 1, 2.
- **DON'T** report a raw JSON-RPC run as a client-path pass → **INSTEAD** stop and relaunch with `--mcp-config` → **DETECT** the transcript has `mcp__photoshop__` calls → **AT** Task 2.
- **DON'T** relaunch on a `NOT_STARTED` verdict → **INSTEAD** look for a new transcript first → **DETECT** `ls -t` of the project transcripts before any second launch → **AT** Task 2.
- **DON'T** fix a desktop cause you have not seen → **INSTEAD** reproduce and record → **DETECT** the waypoint carries log timestamps → **AT** Task 3.
- **DON'T** read this approval as ship approval → **INSTEAD** ask at Task 4 Step 3 → **DETECT** no `v0.3.1` tag or remote branch before the answer → **AT** Task 4.

**Plan-level false success:** 0.3.1 ships with green tests, but the next live run still fails on the same rows. Only Task 2 rules this out. If it is skipped, the release notes say the new rows were not run live.

## Final delivery questions

What is implemented and what is only planned? Which receipts ran (paste the `EXIT:` lines)? Is user work preserved? Did the run stop at its boundary? Did each DETECT run? Which lane did Task 1b, and how was its reply checked?

**Closing step:** `lasting-plans complete "docs/superpowers/plans/2026-12-30-waypoint-followups.plan.md"`
