#!/usr/bin/env python3
"""Install and update ai-setup agents and configuration templates."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(help="Install and update ai-setup components.", no_args_is_help=True)
PACKAGE = "ai-setup-cli"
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
        if not isinstance(clients, dict) or set(clients) - {"claude", "codex"}:
            raise ValueError(f"Invalid clients in config: {CONFIG}")
        for name, locations in clients.items():
            items = as_list(locations)
            if not isinstance(items, list) or not items or any(not isinstance(item, str) or not item.strip() for item in items):
                raise ValueError(f"Invalid {name} location in config: {CONFIG}")
        settings = data.get("settings", False)
        if not isinstance(settings, bool):
            raise ValueError(f"Invalid settings option in config: {CONFIG}")
        defaults = {name: [str(Path.home() / f".{name}")] for name in ("claude", "codex")}
        defaults.update({name: as_list(locations) for name, locations in clients.items()})
        return {"clients": defaults, "settings": settings}
    home = Path.home()
    return {"clients": {name: [str(home / f".{name}")] for name in ("claude", "codex")}, "settings": False}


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


def install_file(source, destination, root):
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
        typer.echo(f"Already up to date: {destination}")
        return True
    destination.parent.mkdir(parents=True, exist_ok=True)
    validate_destination(root, destination)
    if destination.exists():
        suffix = 0
        while True:
            ending = ".bak" if suffix == 0 else f".bak.{suffix}"
            backup = destination.with_name(destination.name + ending)
            try:
                fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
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
            backup.unlink(missing_ok=True)
            raise
        typer.echo(f"Backup: {backup}")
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
    typer.echo(f"Installed: {destination}")
    return True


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
        start, end = "<!-- BEGIN ai-setup template -->", "<!-- END ai-setup template -->"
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
):
    config = load_config()
    clients = config.get("clients", {})
    override_clients(clients, claude_dir, codex_dir)
    clients = normalise_clients(clients)
    if client:
        selected = client
    else:
        selected = [name for name, locations in clients.items() if any(Path(location).is_dir() for location in locations)]
    if not selected:
        raise typer.BadParameter("No clients selected. Use --client claude/codex and optional --claude-dir/--codex-dir.")
    if invalid := set(selected) - {"claude", "codex"}:
        raise typer.BadParameter(f"Unknown client(s): {', '.join(sorted(invalid))}")
    components = set(component or ("agents", "templates"))
    if invalid := components - {"agents", "templates"}:
        raise typer.BadParameter(f"Unknown component(s): {', '.join(sorted(invalid))}")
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
        if "agents" in components:
            for agent in (DATA_ROOT / "agents").iterdir():
                source = agent / "agent.md" if selected_client == "claude" else agent / f"{agent.name}.toml"
                if source.is_file():
                    target = base / "agents" / (f"{agent.name}.md" if selected_client == "claude" else f"{agent.name}.toml")
                    if not install_file(source, target, base):
                        failures.append(str(target))
        if "templates" in components:
            files = ["AGENTS.md", "CLAUDE.md"] if selected_client == "claude" else ["AGENTS.md"]
            for name in files:
                source = DATA_ROOT / "templates" / selected_client / name
                if source.exists():
                    if not update_template(source, base / name, base):
                        failures.append(str(base / name))
            if selected_client == "claude" and (settings_template or config.get("settings")):
                if not update_template(DATA_ROOT / "templates/claude/settings.json", base / "settings.json", base):
                    failures.append(str(base / "settings.json"))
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
):
    """Install selected agents and templates."""
    install_or_update(client, component, claude_dir, codex_dir, settings_template)


@app.command()
def update(
    client: Annotated[list[str] | None, typer.Option(help="Target client; repeat as needed.")]=None,
    component: Annotated[list[str] | None, typer.Option(help="Component to update; repeat as needed.")]=None,
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings_template: Annotated[bool, typer.Option(help="Also merge Claude settings.json template.")]=False,
):
    """Update installed agents and templates."""
    install_or_update(client, component, claude_dir, codex_dir, settings_template)


@app.command()
def config(
    claude_dir: Annotated[list[Path] | None, typer.Option(help="Claude configuration directory; repeat for multiple.")]=None,
    codex_dir: Annotated[list[Path] | None, typer.Option(help="Codex configuration directory; repeat for multiple.")]=None,
    settings: Annotated[bool, typer.Option("--settings", help="Enable Claude settings template updates.")]=False,
    no_settings: Annotated[bool, typer.Option("--no-settings", help="Disable Claude settings template updates.")]=False,
):
    """Save and show install locations."""
    data = load_config()
    data.setdefault("clients", {})
    override_clients(data["clients"], claude_dir, codex_dir)
    data["clients"] = normalise_clients(data["clients"])
    if settings and no_settings:
        raise typer.BadParameter("--settings and --no-settings cannot be used together")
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
