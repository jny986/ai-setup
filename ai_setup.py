#!/usr/bin/env python3
"""Install and update ai-setup agents, skills and configuration templates."""

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Annotated

import typer

app = typer.Typer(help="Install and update ai-setup components.", no_args_is_help=True)
PACKAGE = "ai-setup-cli"
CLIENTS = ("claude", "codex", "agents")
REPO = Path(__file__).resolve().parent
DATA_ROOT = REPO if (REPO / "agents").is_dir() else Path(sys.prefix) / "share" / "ai-setup"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "ai-setup" / "config.json"


def resolve_client_dir(name, location):
    path = Path(location).expanduser()
    if not path.is_absolute():
        raise ValueError(f"Saved {name} location is relative; set it again with `ai-setup config --{name}-dir <absolute-path>`.")
    return str(path.absolute())


def as_list(locations):
    """Accept a legacy single-path string or a list of paths."""
    return [locations] if isinstance(locations, str) else locations


def normalise_clients(clients):
    """Return {client: [absolute dirs]}; accepts a single path or a list per client."""
    result = {}
    for name, locations in clients.items():
        result[name] = list(dict.fromkeys(resolve_client_dir(name, location) for location in as_list(locations)))
    return result


def override_clients(clients, claude_dir, codex_dir):
    """Replace a client's saved directories with those given on the command line."""
    for name, directories in (("claude", claude_dir), ("codex", codex_dir)):
        if directories:
            clients[name] = [str(directory.expanduser().absolute()) for directory in directories]


def validate_destination(root, destination):
    """Reject destinations outside the configured client root or through symlinked parents."""
    root = Path(root).expanduser().absolute()
    destination = Path(destination).expanduser().absolute()
    try:
        relative = destination.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Refusing to write outside configured client directory: {destination}") from error
    current = root.resolve()
    for part in relative.parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Refusing to write through symlinked directory: {current}")
        if current.exists() and not current.is_dir():
            raise ValueError(f"Refusing to write through non-directory path: {current}")
    if destination.is_symlink() or (destination.exists() and not destination.is_file()):
        raise ValueError(f"Refusing to replace non-regular file: {destination}")


def load_config():
    if CONFIG.exists():
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Invalid config: {CONFIG}")
        clients = data.get("clients", {})
        if not isinstance(clients, dict) or set(clients) - set(CLIENTS):
            raise ValueError(f"Invalid clients in config: {CONFIG}")
        for name, locations in clients.items():
            items = as_list(locations)
            if not isinstance(items, list) or not items or any(not isinstance(item, str) or not item.strip() for item in items):
                raise ValueError(f"Invalid {name} location in config: {CONFIG}")
        agents = data.get("agents")
        if agents is not None and (not isinstance(agents, list) or not all(isinstance(a, str) for a in agents)):
            raise ValueError(f"Invalid agents option in config: {CONFIG}")
        skills = data.get("skills")
        if skills is not None and (not isinstance(skills, list) or not all(isinstance(s, str) for s in skills)):
            raise ValueError(f"Invalid skills option in config: {CONFIG}")
        settings = data.get("settings", False)
        if not isinstance(settings, bool):
            raise ValueError(f"Invalid settings option in config: {CONFIG}")
        if "clients" not in data:
            clients = default_clients()
        return {"clients": {name: as_list(locations) for name, locations in clients.items()}, "settings": settings, "agents": agents, "skills": skills}
    return {"clients": default_clients(), "settings": False, "agents": None, "skills": None}


def default_clients():
    return {name: [str(Path.home() / f".{name}")] for name in ("claude", "codex")}


def save_config(config):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    write_private_file(CONFIG, json.dumps(config, indent=2) + "\n")
    typer.echo(f"Saved configuration: {CONFIG}")


def write_private_file(destination, content):
    """Write private config through an exclusive, mode-0600 temporary file."""
    destination = Path(destination)
    if destination.is_symlink() or (destination.exists() and not destination.is_file()):
        raise ValueError(f"Refusing to replace non-regular file: {destination}")
    fd, temp_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    temp = Path(temp_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if destination.is_symlink() or (destination.exists() and not destination.is_file()):
            raise ValueError(f"Refusing to replace non-regular file: {destination}")
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)


def default_file_mode():
    current = os.umask(0)
    os.umask(current)
    return 0o666 & ~current


def install_file(source, destination, root, backup=True, quiet=False):
    source, destination, root = Path(source), Path(destination), Path(root)
    try:
        validate_destination(root, destination)
    except ValueError as error:
        typer.echo(f"Skipping unsafe destination: {error}", err=True)
        return False
    if (
        destination.is_file()
        and source.read_bytes() == destination.read_bytes()
        and (destination.name != "settings.json" or stat.S_IMODE(destination.stat().st_mode) == 0o600)
    ):
        if not quiet:
            typer.echo(f"Already up to date: {destination}")
        return True
    destination.parent.mkdir(parents=True, exist_ok=True)
    validate_destination(root, destination)
    if destination.exists() and backup:
        suffix = 0
        while True:
            ending = ".bak" if suffix == 0 else f".bak.{suffix}"
            backup_path = destination.with_name(destination.name + ending)
            try:
                fd = os.open(backup_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                break
            except FileExistsError:
                suffix += 1
        try:
            with os.fdopen(fd, "wb") as stream, destination.open("rb") as old:
                shutil.copyfileobj(old, stream)
                stream.flush()
                os.fsync(stream.fileno())
                if destination.name != "settings.json":
                    os.fchmod(stream.fileno(), stat.S_IMODE(destination.stat().st_mode))
        except Exception:
            backup_path.unlink(missing_ok=True)
            raise
        typer.echo(f"Backup: {backup_path}")
    mode = 0o600 if destination.name == "settings.json" else (
        stat.S_IMODE(destination.stat().st_mode) if destination.exists() else default_file_mode()
    )
    fd, temporary_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    temporary = Path(temporary_name)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as stream, source.open("rb") as source_stream:
            shutil.copyfileobj(source_stream, stream)
            stream.flush()
            os.fsync(stream.fileno())
        validate_destination(root, destination)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    if not quiet:
        typer.echo(f"Installed: {destination}")
    return True


MANIFEST = ".ai-setup-manifest.json"


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_manifest(base):
    """Return {"agents": {path: sha256}, "skills": {path: sha256}, "templates": [path]} for a client dir."""
    path = base / MANIFEST
    if not path.exists():
        return {"agents": {}, "skills": {}, "templates": []}
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Cannot read install manifest: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    agents = data.get("agents") if isinstance(data, dict) else None
    skills = data.get("skills", {}) if isinstance(data, dict) else None
    templates = data.get("templates", []) if isinstance(data, dict) else None
    if (
        not isinstance(agents, dict)
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in agents.items())
        or not isinstance(skills, dict)
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in skills.items())
        or not isinstance(templates, list)
        or not all(isinstance(t, str) for t in templates)
    ):
        raise ValueError(f"Invalid install manifest: {path}")
    return {"agents": agents, "skills": skills, "templates": templates}


def save_manifest(base, manifest):
    path = base / MANIFEST
    validate_destination(base, path)
    base.mkdir(parents=True, exist_ok=True)
    data = {
        "agents": dict(sorted(manifest["agents"].items())),
        "skills": dict(sorted(manifest["skills"].items())),
        "templates": sorted(set(manifest["templates"])),
    }
    write_private_file(path, json.dumps(data, indent=2) + "\n")


TEMPLATE_START, TEMPLATE_END = "<!-- BEGIN ai-setup template -->", "<!-- END ai-setup template -->"


def remove_template(base, relative):
    """Remove the managed section of a dropped template; user content outside it stays."""
    if not is_managed_path(relative):
        typer.echo(f"Ignoring invalid manifest entry: {relative}", err=True)
        return True
    target = base / relative
    try:
        validate_destination(base, target)
    except ValueError as error:
        typer.echo(f"Skipping unsafe removal: {error}", err=True)
        return False
    if not target.exists():
        return True
    text = target.read_text(encoding="utf-8")
    if TEMPLATE_START not in text or TEMPLATE_END not in text or text.index(TEMPLATE_START) > text.index(TEMPLATE_END):
        typer.echo(f"No managed section to remove: {target}")
        return True
    before, remainder = text.split(TEMPLATE_START, 1)
    _, after = remainder.split(TEMPLATE_END, 1)
    result = before.rstrip("\n") + ("\n" if before.strip() and after.strip() else "") + after.lstrip("\n")
    if before.strip() and not after.strip():
        result = before.rstrip("\n") + "\n"
    if not result.strip():
        target.unlink()
        typer.echo(f"Removed: {target}")
        return True
    work = target.with_name(f".{target.name}.rm.tmp")
    try:
        work.write_text(result, encoding="utf-8")
        return install_file(work, target, base)
    finally:
        work.unlink(missing_ok=True)


def is_managed_path(relative, prefix=None):
    """True for a plain relative path (no absolute root or '..'), optionally under a directory prefix."""
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or len(path.parts) < 1:
        return False
    return prefix is None or (len(path.parts) > 1 and path.parts[0] == prefix)


def remove_empty_parents(stop, directory):
    """Remove empty directories from `directory` up to, but not including, `stop`."""
    while directory != stop and directory.is_dir() and not any(directory.iterdir()):
        directory.rmdir()
        directory = directory.parent


def prune_tracked(base, tracked, wanted, prefix):
    """Remove tracked files under `prefix` no longer wanted; keep ones edited since install."""
    for relative in sorted(set(tracked) - set(wanted)):
        if not is_managed_path(relative, prefix):
            typer.echo(f"Ignoring invalid manifest entry: {relative}", err=True)
            del tracked[relative]
            continue
        target = base / relative
        try:
            validate_destination(base, target)
        except ValueError as error:
            typer.echo(f"Skipping unsafe removal: {error}", err=True)
            continue
        if not target.exists():
            typer.echo(f"Already removed: {target}")
        elif file_hash(target) != tracked[relative]:
            typer.echo(f"Kept modified file no longer in repo: {target}", err=True)
            continue
        else:
            target.unlink()
            typer.echo(f"Removed: {target}")
            remove_empty_parents(base / prefix, target.parent)
        del tracked[relative]


def available_skills():
    """Skill directories bundled with the CLI (each holds a SKILL.md)."""
    root = DATA_ROOT / "skills"
    if not root.is_dir():
        return []
    return sorted(d.name for d in root.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())


def match_source_executable(source, target):
    """Give `target` execute bits where it is readable if `source` is executable; keep its other bits."""
    if source.stat().st_mode & 0o111:
        mode = stat.S_IMODE(target.stat().st_mode)
        target.chmod(mode | ((mode & 0o444) >> 2))


def install_skills(base, names, tracked, wanted):
    """Copy whole skill directories into base/skills; return paths that could not be installed safely.

    Files unchanged since the last install are replaced without a backup; anything else
    that differs (edited or pre-existing) is backed up first.
    """
    failures = []
    for name in names:
        source_root = DATA_ROOT / "skills" / name
        installed = unchanged = 0
        for source in sorted(source_root.rglob("*")):
            inner = source.relative_to(source_root)
            # Same filter as setup.py, so a checkout installs exactly what the wheel ships.
            if source.is_symlink() or not source.is_file() or any(p.startswith(".") or p == "__pycache__" for p in inner.parts):
                continue
            relative = (Path("skills") / name / inner).as_posix()
            wanted[relative] = source
            target = base / relative
            try:
                validate_destination(base, target)
            except ValueError as error:
                typer.echo(f"Skipping unsafe destination: {error}", err=True)
                failures.append(str(target))
                continue
            if target.is_file() and target.read_bytes() == source.read_bytes():
                tracked[relative] = file_hash(target)
                match_source_executable(source, target)
                unchanged += 1
                continue
            owned = relative in tracked and target.is_file() and file_hash(target) == tracked[relative]
            if install_file(source, target, base, backup=not owned, quiet=True):
                tracked[relative] = file_hash(target)
                installed += 1
                match_source_executable(source, target)
            else:
                failures.append(str(target))
        typer.echo(f"Skill {name}: {installed} installed, {unchanged} unchanged")
    return failures


def update_template(source, destination, root):
    try:
        validate_destination(root, destination)
    except ValueError as error:
        typer.echo(f"Skipping unsafe destination: {error}", err=True)
        return False
    template = source.read_text(encoding="utf-8")
    existing = destination.read_text(encoding="utf-8") if destination.exists() else ""
    if source.suffix == ".json":
        state = destination.parent / ".ai-setup-settings-template.json"
        validate_destination(root, state)
        if state.is_symlink() or (state.exists() and not state.is_file()):
            raise ValueError(f"Cannot update template history: {state}")
        old = json.loads(existing) if destination.exists() else {}
        new = json.loads(template)
        previous = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}

        def remove_owned(old_value, prior):
            if isinstance(old_value, dict) and isinstance(prior, dict):
                return {k: remove_owned(v, prior.get(k)) for k, v in old_value.items()}
            if isinstance(old_value, list) and isinstance(prior, list):
                return [v for v in old_value if v not in prior]
            return old_value

        def merge(old_value, new_value, prior):
            if isinstance(old_value, dict) and isinstance(new_value, dict):
                result, owned = dict(old_value), {}
                if isinstance(prior, dict):
                    for key in prior.keys() - new_value.keys():
                        if key in result:
                            result[key] = remove_owned(result[key], prior[key])
                for key, value in new_value.items():
                    result[key], owned[key] = merge(old_value.get(key), value, prior.get(key) if isinstance(prior, dict) else None)
                return result, owned
            if isinstance(old_value, list) and isinstance(new_value, list):
                prior = prior if isinstance(prior, list) else []
                kept = [v for v in old_value if v not in prior or v in new_value]
                added = [v for v in new_value if v not in kept]
                return kept + added, [v for v in prior if v in new_value and v in kept] + added
            if isinstance(new_value, dict):
                return merge({}, new_value, prior)
            if isinstance(new_value, list):
                return list(new_value), list(new_value)
            return new_value, None

        if not isinstance(old, dict) or not isinstance(new, dict):
            raise ValueError("Settings must be JSON objects")
        result, owned = merge(old, new, previous)
        state_data = json.dumps(owned, indent=2, ensure_ascii=False) + "\n"
        install_file_data = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    else:
        start, end = TEMPLATE_START, TEMPLATE_END
        section = start + "\n" + template.rstrip("\n") + "\n" + end
        if existing.count(start) != existing.count(end) or existing.count(start) > 1 or (start in existing and existing.index(start) > existing.index(end)):
            raise ValueError(f"Invalid template markers in {destination}")
        if start in existing:
            before, remainder = existing.split(start, 1)
            _, after = remainder.split(end, 1)
            result = before + section + after
        elif not existing or existing == template:
            result = section + "\n"
        elif template and existing.count(template) == 1:
            result = existing.replace(template, section + "\n", 1)
        else:
            result = existing + ("\n" if existing.endswith("\n") else "\n\n") + section + "\n"
        install_file_data = result
        state = None
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, work_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    work = Path(work_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(install_file_data)
        installed = install_file(work, destination, root)
    finally:
        work.unlink(missing_ok=True)
    if not installed:
        return False
    if source.suffix == ".json":
        write_private_file(state, state_data)
    return True


def install_or_update(
    client: Annotated[list[str] | None, typer.Option(help="Target client; repeat as needed.")]=None,
    component: Annotated[list[str] | None, typer.Option(help="Component to install; repeat as needed.")]=None,
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings_template: Annotated[bool, typer.Option(help="Also merge Claude settings.json template.")]=False,
    agent: Annotated[list[str] | None, typer.Option(help="Agent to install; repeat as needed. Saved for later updates. Default: all.")]=None,
    skill: Annotated[list[str] | None, typer.Option(help="Skill to install; repeat as needed. Saved for later updates. Default: all.")]=None,
):
    config = load_config()
    if not CONFIG.exists() and not (client or claude_dir or codex_dir) and is_interactive():
        typer.echo("No saved configuration; choosing defaults first.")
        configure_interactively(config)
    clients = config.get("clients", {})
    override_clients(clients, claude_dir, codex_dir)
    clients = normalise_clients(clients)
    if client:
        selected = client
    else:
        selected = [name for name, locations in clients.items() if any(Path(location).is_dir() for location in locations)]
    if invalid := set(selected) - set(CLIENTS):
        raise typer.BadParameter(f"Unknown client(s): {', '.join(sorted(invalid))}")
    for name in selected:
        clients.setdefault(name, [str(Path.home() / f".{name}")])
    if not selected:
        raise typer.BadParameter("No clients selected. Run `ai-setup config` or use --client claude/codex/agents.")
    components = set(component or ("agents", "skills", "templates"))
    if invalid := components - {"agents", "skills", "templates"}:
        raise typer.BadParameter(f"Unknown component(s): {', '.join(sorted(invalid))}")
    available = available_agents()
    if agent:
        if invalid := set(agent) - set(available):
            raise typer.BadParameter(f"Unknown agent(s): {', '.join(sorted(invalid))}. Available: {', '.join(available)}")
        config["agents"] = sorted(set(agent))
    chosen = set(config.get("agents") or available)
    skills_available = available_skills()
    if skill:
        if invalid := set(skill) - set(skills_available):
            raise typer.BadParameter(f"Unknown skill(s): {', '.join(sorted(invalid))}. Available: {', '.join(skills_available)}")
        config["skills"] = sorted(set(skill))
    chosen_skills = set(config.get("skills") or skills_available)
    config["clients"] = clients
    save_config(config)
    failures = []
    targets = [
        (name, Path(location))
        for name in selected
        for location in clients[name]
        if client or Path(location).is_dir()
    ]
    for selected_client, base in targets:
        manifest = load_manifest(base)
        if "agents" in components:
            tracked = manifest["agents"]
            wanted = {}
            for name in sorted(chosen & set(available)):
                agent_dir = DATA_ROOT / "agents" / name
                source = agent_dir / f"{name}.toml" if selected_client == "codex" else agent_dir / "agent.md"
                if source.is_file():
                    target = base / "agents" / (f"{name}.toml" if selected_client == "codex" else f"{name}.md")
                    relative = target.relative_to(base).as_posix()
                    wanted[relative] = source
                    if install_file(source, target, base):
                        tracked[relative] = file_hash(target)
                    else:
                        failures.append(str(target))
            prune_tracked(base, tracked, wanted, "agents")
        if "skills" in components and not skills_available and not (DATA_ROOT / "skills").is_dir():
            typer.echo(f"Bundled skills not found in {DATA_ROOT}; leaving installed skills unchanged.", err=True)
        elif "skills" in components and chosen_skills and not chosen_skills & set(skills_available):
            typer.echo(f"None of the saved skills exist ({', '.join(sorted(chosen_skills))}); leaving installed skills unchanged.", err=True)
        elif "skills" in components:
            wanted = {}
            failures += install_skills(base, sorted(chosen_skills & set(skills_available)), manifest["skills"], wanted)
            prune_tracked(base, manifest["skills"], wanted, "skills")
        if "templates" in components:
            files = ["AGENTS.md", "CLAUDE.md"] if selected_client == "claude" else ["AGENTS.md"]
            template_dir = DATA_ROOT / "templates" / ("claude" if selected_client == "claude" else "codex")
            for name in files:
                source = template_dir / name
                if source.exists():
                    if update_template(source, base / name, base):
                        if name not in manifest["templates"]:
                            manifest["templates"].append(name)
                    else:
                        failures.append(str(base / name))
            present = {n for n in files if (template_dir / n).exists()}
            for name in [t for t in manifest["templates"] if t not in present]:
                if remove_template(base, name):
                    manifest["templates"].remove(name)
                else:
                    failures.append(str(base / name))
            if selected_client == "claude" and (settings_template or config.get("settings")):
                if not update_template(DATA_ROOT / "templates/claude/settings.json", base / "settings.json", base):
                    failures.append(str(base / "settings.json"))
        if base.is_dir():
            save_manifest(base, manifest)
    if failures:
        raise typer.BadParameter(f"Could not safely install: {', '.join(failures)}")
    typer.echo("Done.")


@app.command()
def install(
    client: Annotated[list[str] | None, typer.Option(help="Target client; repeat as needed.")]=None,
    component: Annotated[list[str] | None, typer.Option(help="Component to install; repeat as needed.")]=None,
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings_template: Annotated[bool, typer.Option(help="Also merge Claude settings.json template.")]=False,
    agent: Annotated[list[str] | None, typer.Option(help="Agent to install; repeat as needed. Saved for later updates. Default: all.")]=None,
    skill: Annotated[list[str] | None, typer.Option(help="Skill to install; repeat as needed. Saved for later updates. Default: all.")]=None,
):
    """Install selected agents, skills and templates."""
    install_or_update(client, component, claude_dir, codex_dir, settings_template, agent, skill)


@app.command()
def update(
    client: Annotated[list[str] | None, typer.Option(help="Target client; repeat as needed.")]=None,
    component: Annotated[list[str] | None, typer.Option(help="Component to update; repeat as needed.")]=None,
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings_template: Annotated[bool, typer.Option(help="Also merge Claude settings.json template.")]=False,
    agent: Annotated[list[str] | None, typer.Option(help="Agent to install; repeat as needed. Saved for later updates. Default: all.")]=None,
    skill: Annotated[list[str] | None, typer.Option(help="Skill to install; repeat as needed. Saved for later updates. Default: all.")]=None,
):
    """Update installed agents, skills and templates."""
    install_or_update(client, component, claude_dir, codex_dir, settings_template, agent, skill)


def is_interactive():
    return sys.stdin.isatty()


def available_agents():
    return sorted(a.name for a in (DATA_ROOT / "agents").iterdir() if a.is_dir())


def configure_interactively(data):
    """Prompt for default clients, their directories, agents and the settings template."""
    saved = data.get("clients", {})
    labels = {"claude": "Claude (~/.claude)", "codex": "Codex (~/.codex)", "agents": "Generic agents dir (~/.agents)"}
    clients = {}
    for name in CLIENTS:
        default_dirs = as_list(saved.get(name)) if saved.get(name) else [str(Path.home() / f".{name}")]
        enabled = typer.confirm(f"Install to {labels[name]}?", default=name in saved)
        if enabled:
            answer = typer.prompt(f"  {name} directories (comma-separated)", default=",".join(default_dirs))
            locations = [part.strip() for part in answer.split(",") if part.strip()]
            if not locations:
                raise typer.BadParameter(f"At least one {name} directory is required")
            clients[name] = list(dict.fromkeys(resolve_client_dir(name, location) for location in locations))
    names = available_agents()
    current = data.get("agents")
    typer.echo(f"Agents: {', '.join(names)}")
    answer = typer.prompt("Agents to install (comma-separated, or 'all')", default=",".join(current) if current else "all")
    if answer.strip().lower() == "all":
        data["agents"] = None
    else:
        chosen = sorted({a.strip() for a in answer.split(",") if a.strip()})
        if invalid := set(chosen) - set(names):
            raise typer.BadParameter(f"Unknown agent(s): {', '.join(sorted(invalid))}")
        data["agents"] = chosen
    skill_names = available_skills()
    if skill_names:
        current = data.get("skills")
        typer.echo(f"Skills: {', '.join(skill_names)}")
        answer = typer.prompt("Skills to install (comma-separated, or 'all')", default=",".join(current) if current else "all")
        if answer.strip().lower() == "all":
            data["skills"] = None
        else:
            chosen = sorted({s.strip() for s in answer.split(",") if s.strip()})
            if not chosen:
                raise typer.BadParameter("Name at least one skill, or answer 'all'")
            if invalid := set(chosen) - set(skill_names):
                raise typer.BadParameter(f"Unknown skill(s): {', '.join(sorted(invalid))}")
            data["skills"] = chosen
    data["settings"] = typer.confirm("Merge Claude settings.json template on update?", default=data.get("settings", False)) if "claude" in clients else False
    data["clients"] = clients


@app.command()
def config(
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings: Annotated[bool, typer.Option("--settings", help="Enable Claude settings template updates.")]=False,
    no_settings: Annotated[bool, typer.Option("--no-settings", help="Disable Claude settings template updates.")]=False,
    agent: Annotated[list[str] | None, typer.Option(help="Save the agents to install; repeat as needed.")]=None,
    all_agents: Annotated[bool, typer.Option("--all-agents", help="Install every agent (clear saved selection).")]=False,
    skill: Annotated[list[str] | None, typer.Option(help="Save the skills to install; repeat as needed.")]=None,
    all_skills: Annotated[bool, typer.Option("--all-skills", help="Install every skill (clear saved selection).")]=False,
    interactive: Annotated[bool | None, typer.Option("--interactive/--no-interactive", help="Prompt for defaults. Default: when no options are given in a terminal.")]=None,
):
    """Interactively (or via options) save default clients, directories, agents and skills."""
    data = load_config()
    given = any((claude_dir, codex_dir, settings, no_settings, agent, all_agents, skill, all_skills))
    if interactive is None:
        interactive = not given and is_interactive()
    if interactive:
        if given:
            raise typer.BadParameter("--interactive cannot be combined with other options")
        configure_interactively(data)
        save_config(data)
        typer.echo(json.dumps(data, indent=2))
        return
    data.setdefault("clients", {})
    override_clients(data["clients"], claude_dir, codex_dir)
    data["clients"] = normalise_clients(data["clients"])
    if settings and no_settings:
        raise typer.BadParameter("--settings and --no-settings cannot be used together")
    if agent and all_agents:
        raise typer.BadParameter("--agent and --all-agents cannot be used together")
    if skill and all_skills:
        raise typer.BadParameter("--skill and --all-skills cannot be used together")
    if agent:
        data["agents"] = sorted(set(agent))
    if all_agents:
        data["agents"] = None
    if skill:
        if invalid := set(skill) - set(available_skills()):
            raise typer.BadParameter(f"Unknown skill(s): {', '.join(sorted(invalid))}. Available: {', '.join(available_skills())}")
        data["skills"] = sorted(set(skill))
    if all_skills:
        data["skills"] = None
    if settings:
        data["settings"] = True
    if no_settings:
        data["settings"] = False
    save_config(data)
    typer.echo(json.dumps(data, indent=2))


@app.command("self-update")
def self_update():
    """Upgrade this installation with uv."""
    uv = shutil.which("uv")
    if not uv:
        raise typer.BadParameter("uv is required to update this installation")
    raise typer.Exit(subprocess.call([uv, "tool", "upgrade", PACKAGE]))


def main():
    try:
        app()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        typer.echo(f"ai-setup: {error}", err=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
