import json, os, re
from conftest import REPO, SKILL_DIR

def test_plugin_json_valid_and_semver():
    p = os.path.join(REPO, ".claude-plugin", "plugin.json")
    d = json.load(open(p))
    for k in ("name", "version", "description", "author", "license", "keywords"):
        assert k in d, f"plugin.json missing {k}"
    assert d["name"] == "mcp-smoke-test"
    assert re.fullmatch(r"\d+\.\d+\.\d+", d["version"]), d["version"]
    assert isinstance(d["keywords"], list) and d["keywords"]
    assert d["author"].get("name")

def test_no_per_plugin_marketplace():
    # the one-canonical-marketplace rule: this repo must NOT ship its own marketplace.json
    assert not os.path.exists(os.path.join(REPO, ".claude-plugin", "marketplace.json"))

def test_skill_md_frontmatter():
    p = os.path.join(SKILL_DIR, "SKILL.md")
    text = open(p).read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with a YAML frontmatter fence"
    fm = m.group(1)
    assert re.search(r"^name:\s*mcp-smoke-test\s*$", fm, re.M), "name must equal dir name"
    assert re.search(r"^description:\s*\S", fm, re.M), "description required"

def test_skill_md_has_required_sections():
    from conftest import SKILL_DIR
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    for heading in (
        "## When to use",
        "## The prereq ladder",
        "## Functional verification",
        "## Probe-reliability rules",
        "## Publish framing",
        "## Instantiation procedure",
    ):
        assert heading in body, f"SKILL.md missing section: {heading}"

def test_skill_md_names_the_five_templates():
    from conftest import SKILL_DIR
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    for t in ("test-APP.sh.tmpl", "probe-capabilities.py.tmpl",
              "APP-MCP-CAPABILITIES.md.tmpl", "PROJECT-NOTES.md.tmpl",
              "interactive-guide.md.tmpl"):
        assert t in body, f"SKILL.md must reference template {t}"


# --- 2026-12-23: new-generation app MCPs (facade servers, TCC, hosted connectors) ---

def test_skill_md_has_transport_shapes():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "## Transport shapes" in body, "SKILL.md missing Transport shapes section"
    for needle in ("single socket", "proxy", "OS scripting", "HTTP + OAuth"):
        assert needle in body, f"Transport shapes must name: {needle}"


def test_skill_md_tcc_rung():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "CONSENT-PENDING" in body, "TCC consent rung must exist with its verdict"
    assert "do javascript" in body, "TCC rung must name the scripting call"


def test_skill_md_readback_rule():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "never by its return text" in body, (
        "the readback rule must be stated as a hard rule")
    assert "delete_layer_mask" in body and "hasUserMask" in body, (
        "the false-success worked example must stay pinned next to the readback rule")


def test_skill_md_signing_in_again_cannot_fix_it():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "signing in again cannot fix it" in body, (
        "CLIENT-NOT-ALLOWED must note that re-signing cannot fix it")


def test_skill_md_names_probe_facade():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "probe_facade.py.tmpl" in body, (
        "the facade-server probe template must be named in the instantiation procedure")


def test_description_covers_onboarding_phrasing():
    text = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with a YAML frontmatter fence"
    description = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
    assert description, "description required"
    for word in ("replace", "connector"):
        assert word in description.group(1), (
            f"description must cover onboarding language: '{word}'")


def test_skill_md_client_not_allowed():
    body = open(os.path.join(SKILL_DIR, "SKILL.md")).read()
    assert "CLIENT-NOT-ALLOWED" in body, (
        "hosted-connector client-allowlist verdict must exist")
    assert "mcp-logs-" in body, (
        "the rung must point at the client's MCP log, not the UI badge")


def test_photoshop_examples():
    from conftest import EXAMPLES_DIR
    photo = open(os.path.join(EXAMPLES_DIR, "photoshop.md")).read()
    for needle in ("ps_catalog", "PHOTOSHOP_PATH", "delete_layer_mask", "CONSENT-PENDING"):
        assert needle in photo, f"photoshop.md missing: {needle}"
    assert ":3001" not in photo, "photoshop.md must not describe the dead proxy setup"
    hist = open(os.path.join(EXAMPLES_DIR, "photoshop-adb-mcp-historical.md")).read()
    assert hist.startswith("> **HISTORICAL"), "historical example must lead with the HISTORICAL banner"


def test_hosted_example():
    from conftest import EXAMPLES_DIR
    adobe = open(os.path.join(EXAMPLES_DIR, "adobe-for-creativity.md")).read()
    for needle in ("HTTP + OAuth", "/mcp", "credits", "asset_share_link"):
        assert needle in adobe, f"adobe example missing: {needle}"


def test_scenario_template_and_instance():
    from conftest import TEMPLATES, EXAMPLES_DIR
    tmpl = open(os.path.join(TEMPLATES, "SCENARIO.md.tmpl")).read()
    assert "{{" not in tmpl, "scenario template must be token-free"
    for header in ("Readback", "Known-bad"):
        assert header in tmpl, f"scenario template missing column header: {header}"
    photo = open(os.path.join(EXAMPLES_DIR, "photoshop.md")).read()
    assert "## Scenario: Ascending Falls mini" in photo, "photoshop.md missing scenario section"
    assert "delete_layer_mask" in photo, "scenario references the known-bad delete_layer_mask row"
    assert "without saving" in photo, "scenario cleanup closes the doc without saving"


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
        assert "'mst-scenario-<pid>')" in row1, f"row 1 does not name the document in {path}"
        assert "stop and relaunch" in text, f"missing-tools case must say stop in {path}"
        row2 = next(l for l in text.splitlines() if l.startswith("| 2 | Place"))
        assert "only when larger than the canvas" in row2, f"row 2 fit rule in {path}"
        row4 = next(l for l in text.splitlines() if l.startswith("| 4 | Cutout"))
        assert "separable background" in row4 and "INCONCLUSIVE" in row4, f"row 4 plate rule in {path}"
        row8 = next(l for l in text.splitlines() if l.startswith("| 8 | Cleanup"))
        assert "`rulerUnits` via `osascript`" in row8, f"row 8 restore route in {path}"
