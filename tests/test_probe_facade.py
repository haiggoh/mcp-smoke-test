"""Tests for probe_facade.py.tmpl — facade gating, TCC automation split, app identity.

Loaded from the .tmpl via importlib (same pattern as test_probe_closure.py loads the
helpers template), so the tests exercise the real template code, not a duplicate.
"""
import ast
import importlib.util
import os
import sys

import pytest

from conftest import TEMPLATES

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
PROBE_TMPL = os.path.join(TEMPLATES, "probe_facade.py.tmpl")


def _load_probe_facade(tmp_path):
    """Render nothing (token-free template) and import it as a module."""
    src = open(PROBE_TMPL).read()
    ast.parse(src)  # must be valid Python as-is
    p = tmp_path / "probe_facade_under_test.py"
    p.write_text(src)
    spec = importlib.util.spec_from_file_location("probe_facade_under_test", str(p))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fixture(name):
    return os.path.join(FIXTURES, name)


# --- catalog_operations -------------------------------------------------------

def test_catalog_fixture_parses(tmp_path):
    mod = _load_probe_facade(tmp_path)
    text = open(_fixture("ps_catalog.txt")).read()
    ops = mod.catalog_operations(text)
    assert {"delete_layer_mask", "place_image"} <= ops
    assert len(ops) >= 100, f"expected ~135 ops, got {len(ops)}"


def test_catalog_empty_raises(tmp_path):
    mod = _load_probe_facade(tmp_path)
    with pytest.raises(ValueError):
        mod.catalog_operations("")


# --- facade_gate --------------------------------------------------------------

def test_facade_op_not_in_catalog_is_not_declared(tmp_path):
    mod = _load_probe_facade(tmp_path)
    ops = mod.catalog_operations(open(_fixture("ps_catalog.txt")).read())
    assert mod.facade_gate("no_such_op", ops) == "NOT-DECLARED"
    assert mod.facade_gate("place_image", ops) is None


# --- classify_automation ------------------------------------------------------

@pytest.mark.parametrize("name_rc,script_rc,expected", [
    (0, 0, "OK"),
    (0, 124, "CONSENT-PENDING"),
    (1, 124, "APP-UNREACHABLE"),
    (0, 1, "SCRIPT-ERROR"),
])
def test_classify_automation(tmp_path, name_rc, script_rc, expected):
    mod = _load_probe_facade(tmp_path)
    assert mod.classify_automation(name_rc, script_rc) == expected


# --- automation_commands ------------------------------------------------------

def test_automation_commands_shape(tmp_path):
    mod = _load_probe_facade(tmp_path)
    name_cmd, script_cmd = mod.automation_commands("Adobe Photoshop (Beta)", timeout_s=10)
    assert any("get name" in a for a in name_cmd), name_cmd
    assert script_cmd[0] == "timeout", script_cmd
    assert "10" in script_cmd, script_cmd
    assert any("do javascript" in a for a in script_cmd), script_cmd


# --- expected_version ---------------------------------------------------------

def test_expected_version_reads_plist(tmp_path):
    mod = _load_probe_facade(tmp_path)
    contents = tmp_path / "Contents"
    contents.mkdir()
    plist = contents / "Info.plist"
    plist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n'
        '<dict>\n'
        '  <key>CFBundleShortVersionString</key>\n'
        '  <string>28.2</string>\n'
        '</dict>\n'
        '</plist>\n'
    )
    assert mod.expected_version(str(tmp_path)) == "28.2"


# --- assert_app_identity ------------------------------------------------------

def test_app_identity_mismatch_fails(tmp_path):
    mod = _load_probe_facade(tmp_path)
    with pytest.raises(AssertionError, match="identity mismatch"):
        mod.assert_app_identity("27.1.0", "28.2")
        mod.assert_app_identity("28.1.0", "28.2")  # minor-only mismatch still fails
    mod.assert_app_identity("28.2.0 20261201", "28.2")  # major.minor match passes


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
