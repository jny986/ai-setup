"""Multiple configuration directories per client."""
import json

import pytest
from typer.testing import CliRunner

import ai_setup

runner = CliRunner()


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(ai_setup, "CONFIG", tmp_path / "config.json")
    return tmp_path


def test_install_to_multiple_dirs_and_persist(isolated):
    a, b, c = (isolated / name for name in "abc")
    result = runner.invoke(ai_setup.app, [
        "install", "--client", "claude", "--client", "codex",
        "--claude-dir", str(a), "--claude-dir", str(b), "--codex-dir", str(c),
        "--component", "templates",
    ])
    assert result.exit_code == 0, result.output
    assert (a / "AGENTS.md").is_file() and (b / "AGENTS.md").is_file() and (c / "AGENTS.md").is_file()
    saved = json.loads(ai_setup.CONFIG.read_text())["clients"]
    assert saved == {"claude": [str(a), str(b)], "codex": [str(c)]}


def test_legacy_string_config_still_loads(isolated):
    ai_setup.CONFIG.write_text(json.dumps({"clients": {"claude": str(isolated / "old")}}))
    assert ai_setup.load_config()["clients"]["claude"] == [str(isolated / "old")]
    result = runner.invoke(ai_setup.app, ["config", "--claude-dir", str(isolated / "x"), "--claude-dir", str(isolated / "y")])
    assert result.exit_code == 0, result.output
    assert json.loads(ai_setup.CONFIG.read_text())["clients"]["claude"] == [str(isolated / "x"), str(isolated / "y")]


def test_auto_select_skips_missing_dirs(isolated):
    present, missing = isolated / "present", isolated / "missing"
    present.mkdir()
    result = runner.invoke(ai_setup.app, [
        "install", "--claude-dir", str(present), "--claude-dir", str(missing), "--component", "templates",
    ])
    assert result.exit_code == 0, result.output
    assert (present / "AGENTS.md").is_file()
    assert not missing.exists()
