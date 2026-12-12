# 🔌 mcp-smoke-test

A Claude Code skill for onboarding and verifying any **MCP server that drives an external desktop
app** (Blender, Photoshop, Premiere, InDesign, Illustrator, …). It packages a repeatable method plus
parametrized templates for four deliverables:

1. **Smoke test** — one read-only round-trip proving the whole pipe is live, with an actionable
   failure hint.
2. **Functional capability probe** — per-tool verdicts (WORKS / PARTIAL / BROKEN / INCONCLUSIVE)
   established by assertions that can actually fail, not by "the call didn't error."
3. **Evidence-based capabilities manual** — a human-readable snapshot seeded from a probe run.
4. **Interactive setup guide** — an ordered prereq ladder (detect → guide → re-check, loop until
   all-green).

The durable value is the **method** (`skills/mcp-smoke-test/SKILL.md`); the `templates/` are a proven
starting point you instantiate per MCP. The first fully-worked instance is the Blender MCP — see
`skills/mcp-smoke-test/examples/blender.md`.

## Install

This plugin is published through the canonical `haiggoh` marketplace (the
`get-haiggoh` repo). In Claude Code:

```
/plugin marketplace add haiggoh/get-haiggoh
/plugin install mcp-smoke-test@haiggoh
```

(Or with the CLI: `claude plugin marketplace update haiggoh` then
`claude plugin install mcp-smoke-test@haiggoh`.)

## Layout

```
.claude-plugin/plugin.json          # manifest
skills/mcp-smoke-test/
  SKILL.md                          # the playbook (method)
  templates/                        # instantiate these per MCP
    test-APP.sh.tmpl
    probe-capabilities.py.tmpl
    probe_helpers.py.tmpl
    APP-MCP-CAPABILITIES.md.tmpl
    PROJECT-NOTES.md.tmpl
    interactive-guide.md.tmpl
    placeholder-manifest.md
  examples/blender.md               # the worked Blender instance
tests/                              # round-trip + validity tests (pytest)
```

## Tests

```
pytest tests/ -q
```

The tests enforce that each template round-trips (instantiating it with the Blender parameter set
reproduces the proven Blender artifact byte-for-byte) and that the placeholder manifest documents
exactly the tokens the templates use. The round-trip checks use the local proven Blender instance
(`~/mcp-servers/blender-mcp`; override its location with `MCP_SMOKE_INSTANCE_DIR`) and skip with a
reason when it is absent, so a fresh clone still runs the whole behavioral suite — the probe engine
and launcher are additionally exercised offline against stub stdio MCP servers.

## Requirements and floor

Base floor = an untouched Mac: `/bin/sh`, `/bin/bash` 3.2, **no** Command Line Tools
(`/usr/bin/python3` is then only Apple's installer shim), no Homebrew. This plugin has
**no executable door** — no hooks, no `bin/`, no commands: its only surface is the
`mcp-smoke-test` skill, a method playbook. The probe templates (`templates/*.tmpl`) are
instantiated into the *target* repo, where that repo's own doors govern the Python they
need; at the base floor bare `python3` is Apple's installer shim, so an instantiated probe
must run through the target repo's door kit, not bare `python3`.

| surface | base-floor verdict | root-free route |
|---|---|---|
| `mcp-smoke-test` skill (playbook; no plugin code executes) | REASON — guidance-only | target repo's door kit / private uv-fetched Python |

No `python_floor`/`shell_floor` is declared: with no door there is no floor gate to run
(Task 7 no-door decision, floor-rollout plan 2026-12-12).

## License

MIT — see [LICENSE](LICENSE).
