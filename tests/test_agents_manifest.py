"""Agent selection, install tracking, pruning, template tracking and interactive config."""
import json
import shutil

import pytest
from typer.testing import CliRunner

import ai_setup

runner = CliRunner()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    data = tmp_path / "data"
    shutil.copytree(ai_setup.DATA_ROOT / "agents", data / "agents")
    shutil.copytree(ai_setup.DATA_ROOT / "templates", data / "templates")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(ai_setup, "DATA_ROOT", data)
    monkeypatch.setattr(ai_setup, "CONFIG", tmp_path / "config.json")
    return data


def invoke(*args):
    result = runner.invoke(ai_setup.app, [str(a) for a in args])
    assert result.exit_code == 0, result.output
    return result


def test_agent_subset_is_saved_and_tracked(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", "--client", "claude", "--claude-dir", base, "--component", "agents", "--agent", "explore")
    assert [p.name for p in (base / "agents").iterdir()] == ["explore.md"]
    manifest = json.loads((base / ".ai-setup-manifest.json").read_text())
    assert list(manifest["agents"]) == ["agents/explore.md"]
    assert json.loads(ai_setup.CONFIG.read_text())["agents"] == ["explore"]


def test_unknown_agent_rejected(repo, tmp_path):
    result = runner.invoke(ai_setup.app, ["install", "--client", "claude", "--claude-dir", str(tmp_path / "c"), "--agent", "nope"])
    assert result.exit_code != 0


def test_removed_agent_pruned_but_modified_kept(repo, tmp_path):
    base = tmp_path / "claude"
    args = ("--client", "claude", "--claude-dir", base, "--component", "agents")
    invoke("install", *args)
    shutil.rmtree(repo / "agents" / "review")
    shutil.rmtree(repo / "agents" / "explore")
    (base / "agents" / "explore.md").write_text("edited")
    invoke("update", *args)
    assert not (base / "agents" / "review.md").exists()
    assert (base / "agents" / "explore.md").read_text() == "edited"


def test_tampered_manifest_cannot_delete_outside_managed_paths(repo, tmp_path):
    base = tmp_path / "claude"
    victim = tmp_path / "victim.txt"
    victim.write_text("keep")
    base.mkdir()
    entry = {"agents": {"../victim.txt": ai_setup.file_hash(victim)}, "templates": ["../victim.txt"]}
    (base / ".ai-setup-manifest.json").write_text(json.dumps(entry))
    invoke("update", "--client", "claude", "--claude-dir", base)
    assert victim.read_text() == "keep"


def test_untracked_files_never_removed(repo, tmp_path):
    base = tmp_path / "claude"
    (base / "agents").mkdir(parents=True)
    (base / "agents" / "mine.md").write_text("mine")
    invoke("install", "--client", "claude", "--claude-dir", base, "--component", "agents")
    invoke("update", "--client", "claude", "--claude-dir", base, "--component", "agents")
    assert (base / "agents" / "mine.md").read_text() == "mine"


def test_multiple_dirs_tracked_separately(repo, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    invoke("install", "--client", "claude", "--claude-dir", a, "--claude-dir", b, "--component", "agents", "--agent", "review")
    assert (a / "agents" / "review.md").is_file() and (b / "agents" / "review.md").is_file()
    assert (a / ".ai-setup-manifest.json").is_file() and (b / ".ai-setup-manifest.json").is_file()


def test_default_install_reports_configured_directories_that_are_skipped(repo, tmp_path):
    existing = tmp_path / "existing"
    existing.mkdir()
    missing = tmp_path / "not-created"
    ai_setup.CONFIG.write_text(json.dumps({"clients": {"claude": [str(existing), str(missing)]}}))

    result = invoke("install", "--component", "agents")

    assert (existing / "agents" / "explore.md").is_file()
    assert not missing.exists()
    assert f"claude: {missing}" in result.output
    assert "ai-setup install --client <name>" in result.output


def test_template_added_tracked_and_removed(repo, tmp_path):
    base = tmp_path / "claude"
    base.mkdir()
    (base / "CLAUDE.md").write_text("# mine\n")
    args = ("--client", "claude", "--claude-dir", base, "--component", "templates")
    invoke("install", *args)
    text = (base / "CLAUDE.md").read_text()
    assert text.startswith("# mine\n") and ai_setup.TEMPLATE_START in text
    assert json.loads((base / ".ai-setup-manifest.json").read_text())["templates"] == ["CLAUDE.md"]
    (repo / "templates" / "instructions" / "claude.md").unlink()
    (repo / "templates" / "instructions" / "general.md").unlink()
    invoke("update", *args)
    assert (base / "CLAUDE.md").read_text() == "# mine\n"
    assert not (base / "AGENTS.md").exists()


def test_agents_client_gets_md_agents_and_template(repo, tmp_path):
    base = tmp_path / "generic"
    base.mkdir()
    invoke("install", "--client", "agents", "--component", "agents", "--component", "templates")
    # falls back to ~/.agents
    home = tmp_path / "home" / ".agents"
    assert (home / "agents" / "review.md").is_file() and (home / "AGENTS.md").is_file()


def test_first_install_prompts_for_config(repo, tmp_path, monkeypatch):
    monkeypatch.setattr(ai_setup, "is_interactive", lambda: True)
    base = tmp_path / "c1"
    base.mkdir()
    answers = "y\n" + str(base) + "\nn\nn\nexplore\nn\n"
    result = runner.invoke(ai_setup.app, ["install", "--component", "agents"], input=answers)
    assert result.exit_code == 0, result.output
    assert (base / "agents" / "explore.md").is_file()
    assert not (base / "agents" / "review.md").exists()
    assert json.loads(ai_setup.CONFIG.read_text())["clients"] == {"claude": [str(base)]}


def test_no_prompt_with_saved_config_or_flags(repo, tmp_path, monkeypatch):
    monkeypatch.setattr(ai_setup, "is_interactive", lambda: True)
    base = tmp_path / "c1"
    result = runner.invoke(ai_setup.app, ["install", "--client", "claude", "--claude-dir", str(base), "--component", "agents"])
    assert result.exit_code == 0, result.output
    assert "choosing defaults" not in result.output
    again = runner.invoke(ai_setup.app, ["update", "--component", "agents"])
    assert again.exit_code == 0 and "choosing defaults" not in again.output


def test_interactive_config(repo, tmp_path):
    answers = "y\n" + str(tmp_path / "c1") + "," + str(tmp_path / "c2") + "\nn\ny\n\nexplore\nn\n"
    result = runner.invoke(ai_setup.app, ["config", "--interactive"], input=answers)
    assert result.exit_code == 0, result.output
    saved = json.loads(ai_setup.CONFIG.read_text())
    assert saved["clients"]["claude"] == [str(tmp_path / "c1"), str(tmp_path / "c2")]
    assert "codex" not in saved["clients"] and "agents" in saved["clients"]
    assert saved["agents"] == ["explore"] and saved["settings"] is False
