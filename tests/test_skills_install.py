"""Skill selection, install tracking, pruning and packaging."""
import json
import os
import shutil
import stat

import pytest
from typer.testing import CliRunner

import ai_setup

runner = CliRunner()


def make_skill(root, name, files):
    for relative, content in files.items():
        path = root / "skills" / name / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    data = tmp_path / "data"
    shutil.copytree(ai_setup.DATA_ROOT / "agents", data / "agents")
    shutil.copytree(ai_setup.DATA_ROOT / "templates", data / "templates")
    make_skill(data, "alpha", {"SKILL.md": "alpha", "references/a.md": "ref", "scripts/run.sh": "#!/bin/sh\n"})
    make_skill(data, "beta", {"SKILL.md": "beta"})
    (data / "skills" / "alpha" / "scripts" / "run.sh").chmod(0o755)
    (data / "skills" / "not-a-skill").mkdir()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(ai_setup, "DATA_ROOT", data)
    monkeypatch.setattr(ai_setup, "CONFIG", tmp_path / "config.json")
    return data


def invoke(*args):
    result = runner.invoke(ai_setup.app, [str(a) for a in args])
    assert result.exit_code == 0, result.output
    return result


def args_for(base, *extra):
    return ("--client", "claude", "--claude-dir", base, "--component", "skills", *extra)


def test_installs_whole_skill_trees_and_tracks_files(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    assert (base / "skills/alpha/references/a.md").read_text() == "ref"
    assert (base / "skills/beta/SKILL.md").read_text() == "beta"
    assert not (base / "skills/not-a-skill").exists()
    assert os.access(base / "skills/alpha/scripts/run.sh", os.X_OK)
    assert not os.access(base / "skills/alpha/SKILL.md", os.X_OK)
    manifest = json.loads((base / ".ai-setup-manifest.json").read_text())
    assert sorted(manifest["skills"]) == [
        "skills/alpha/SKILL.md", "skills/alpha/references/a.md", "skills/alpha/scripts/run.sh", "skills/beta/SKILL.md",
    ]
    assert manifest["agents"] == {}


def test_skill_subset_saved_and_deselected_pruned(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    invoke("update", *args_for(base, "--skill", "beta"))
    assert not (base / "skills/alpha").exists()
    assert (base / "skills/beta/SKILL.md").is_file()
    assert json.loads(ai_setup.CONFIG.read_text())["skills"] == ["beta"]
    invoke("config", "--all-skills")
    assert json.loads(ai_setup.CONFIG.read_text())["skills"] is None


def test_unknown_skill_rejected(repo, tmp_path):
    result = runner.invoke(ai_setup.app, ["install", *map(str, args_for(tmp_path / "c", "--skill", "nope"))])
    assert result.exit_code != 0


def test_removed_file_pruned_but_modified_kept(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    (repo / "skills/alpha/references/a.md").unlink()
    (repo / "skills/alpha/SKILL.md").write_text("alpha v2")
    shutil.rmtree(repo / "skills/beta")
    (base / "skills/beta/SKILL.md").write_text("edited")
    invoke("update", *args_for(base))
    assert not (base / "skills/alpha/references").exists()
    assert (base / "skills/alpha/SKILL.md").read_text() == "alpha v2"
    assert not list((base / "skills/alpha").glob("*.bak"))
    assert (base / "skills/beta/SKILL.md").read_text() == "edited"


def test_edited_file_backed_up_before_overwrite(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    (base / "skills/alpha/SKILL.md").write_text("mine")
    invoke("update", *args_for(base))
    assert (base / "skills/alpha/SKILL.md").read_text() == "alpha"
    assert (base / "skills/alpha/SKILL.md.bak").read_text() == "mine"


def test_untracked_files_in_skills_dir_kept(repo, tmp_path):
    base = tmp_path / "claude"
    (base / "skills/mine").mkdir(parents=True)
    (base / "skills/mine/SKILL.md").write_text("mine")
    invoke("install", *args_for(base))
    invoke("update", *args_for(base, "--skill", "beta"))
    assert (base / "skills/mine/SKILL.md").read_text() == "mine"


def test_tampered_manifest_cannot_delete_outside_skills(repo, tmp_path):
    base = tmp_path / "claude"
    victim = tmp_path / "victim.txt"
    victim.write_text("keep")
    other = base / "agents" / "x.md"
    other.parent.mkdir(parents=True)
    other.write_text("keep")
    manifest = {"agents": {}, "skills": {"../victim.txt": ai_setup.file_hash(victim), "agents/x.md": ai_setup.file_hash(other)}}
    (base / ".ai-setup-manifest.json").write_text(json.dumps(manifest))
    invoke("update", *args_for(base))
    assert victim.read_text() == "keep" and other.read_text() == "keep"


def test_symlinked_skill_dir_refused(repo, tmp_path):
    base = tmp_path / "claude"
    outside = tmp_path / "outside"
    outside.mkdir()
    base.mkdir()
    (base / "skills").symlink_to(outside)
    result = runner.invoke(ai_setup.app, ["install", *map(str, args_for(base))])
    assert result.exit_code != 0
    assert not any(outside.iterdir())


def test_legacy_manifest_without_skills_loads(repo, tmp_path):
    base = tmp_path / "claude"
    base.mkdir()
    (base / ".ai-setup-manifest.json").write_text(json.dumps({"agents": {}, "templates": []}))
    assert ai_setup.load_manifest(base)["skills"] == {}


def test_default_components_include_skills(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", "--client", "claude", "--claude-dir", base)
    assert (base / "skills/alpha/SKILL.md").is_file() and (base / "agents/review.md").is_file()


def test_generic_agents_dir_gets_skills(repo, tmp_path):
    invoke("install", "--client", "agents", "--component", "skills")
    assert (tmp_path / "home/.agents/skills/beta/SKILL.md").is_file()


def test_interactive_config_saves_skills(repo, tmp_path):
    answers = "y\n" + str(tmp_path / "c1") + "\nn\nn\n\nbeta\nn\n"
    result = runner.invoke(ai_setup.app, ["config", "--interactive"], input=answers)
    assert result.exit_code == 0, result.output
    assert json.loads(ai_setup.CONFIG.read_text())["skills"] == ["beta"]


def test_hidden_and_cache_files_not_installed(repo, tmp_path):
    make_skill(repo, "alpha", {".env": "SECRET=1", "__pycache__/x.pyc": "x", "references/.hidden": "h"})
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    installed = sorted(p.relative_to(base / "skills/alpha").as_posix() for p in (base / "skills/alpha").rglob("*") if p.is_file())
    assert installed == ["SKILL.md", "references/a.md", "scripts/run.sh"]


def test_exec_bit_follows_source_mode_and_keeps_existing_mode(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    script = base / "skills/alpha/scripts/run.sh"
    script.chmod(0o700)
    (repo / "skills/alpha/scripts/run.sh").write_text("#!/bin/sh\necho v2\n")
    invoke("update", *args_for(base))
    assert script.read_text().endswith("v2\n")
    assert stat.S_IMODE(script.stat().st_mode) == 0o700


def test_up_to_date_script_gets_exec_bit(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    script = base / "skills/alpha/scripts/run.sh"
    script.chmod(0o644)
    invoke("update", *args_for(base))
    assert os.access(script, os.X_OK)


def test_stale_saved_skills_do_not_prune_everything(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    ai_setup.CONFIG.write_text(json.dumps({**json.loads(ai_setup.CONFIG.read_text()), "skills": ["renamed"]}))
    result = invoke("update", *args_for(base))
    assert "None of the saved skills exist" in result.output
    assert (base / "skills/alpha/SKILL.md").is_file() and (base / "skills/beta/SKILL.md").is_file()


def test_missing_bundled_skills_leaves_installed_skills(repo, tmp_path):
    base = tmp_path / "claude"
    invoke("install", *args_for(base))
    shutil.rmtree(repo / "skills")
    result = invoke("update", *args_for(base))
    assert "Bundled skills not found" in result.output
    assert (base / "skills/alpha/SKILL.md").is_file()


def test_config_skill_validates_names(repo):
    assert runner.invoke(ai_setup.app, ["config", "--skill", "nope"]).exit_code != 0
    invoke("config", "--skill", "alpha")
    assert json.loads(ai_setup.CONFIG.read_text())["skills"] == ["alpha"]


def test_empty_interactive_skill_answer_rejected(repo, tmp_path):
    answers = "y\n" + str(tmp_path / "c1") + "\nn\nn\n\n,\nn\n"
    result = runner.invoke(ai_setup.app, ["config", "--interactive"], input=answers)
    assert result.exit_code != 0


def test_setup_py_ships_every_visible_skill_file():
    source = (ai_setup.REPO / "setup.py").read_text()
    source = source.replace("from setuptools import setup", "").replace("setup(data_files=data_files())", "")
    namespace = {"__file__": str(ai_setup.REPO / "setup.py")}
    exec(compile(source, "setup.py", "exec"), namespace)
    shipped = {f for _, files in namespace["data_files"]() for f in files}
    expected = {
        p.relative_to(ai_setup.REPO).as_posix()
        for p in (ai_setup.REPO / "skills").rglob("*")
        if p.is_file() and not any(part.startswith(".") or part == "__pycache__" for part in p.relative_to(ai_setup.REPO).parts)
    }
    assert expected and expected <= shipped
    assert "agents/review/agent.md" in shipped and "templates/claude/settings.json" in shipped
    assert not any("/." in f for f in shipped)


def test_output_lists_provider_dir_and_change_counts(repo, tmp_path):
    base = tmp_path / "claude"
    first = invoke("install", *args_for(base)).output
    assert f"claude: {base}" in first
    assert "Skill alpha: 3 changed" in first
    assert "unchanged" not in first
    (repo / "skills/beta/SKILL.md").write_text("beta v2")
    second = invoke("update", *args_for(base)).output
    assert "Skill alpha: 0 changed" in second
    assert "Skill beta: 1 changed" in second
