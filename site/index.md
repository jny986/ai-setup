---
title: A reference for your agent setup.
description: Skills, agents and templates from my personal AI coding setup. Browse their instructions, choose what fits your project, and customize the rest.
eyebrow: jny986 / ai-setup
---

## Browse the package

- [Skills](./skills.md) — what each skill does, how to invoke it, and its complete primary instructions.
- [Agents](./agents.md) — Explore and Review definitions for Claude Code and Codex, with setup guidance.
- [Templates](./templates.md) — project instructions and settings to review and customize.
- [Sources](./sources.md) — the upstream repositories and recorded website sources behind the shipped skills.

## Install the skills

Skills install with the `ai-setup` CLI, which requires uv and Python 3.14 or later:

```sh
uv tool install --from git+https://github.com/jny986/ai-setup.git ai-setup-cli
```

### Install all skills

```sh
ai-setup install --component skills
```

### Install specific skills

Replace `tdd` and `git` with the names you want from the [Skills reference](./skills.md).

```sh
ai-setup install --component skills --skill tdd --skill git
```

The selection is saved and reused by later updates. Clear it with `ai-setup config --all-skills`.

### Update skills

```sh
ai-setup self-update
ai-setup update --component skills
```

`self-update` refreshes the CLI and its bundled skills from Git; `update` applies them.

## Install agents and templates

The `ai-setup` CLI installs the repository's skills, agent definitions and
configuration templates. It requires uv and Python 3.14 or later. Install the CLI globally:

```sh
uv tool install --from git+https://github.com/jny986/ai-setup.git ai-setup-cli
```

Install the skills, agents and templates for Claude Code and Codex:

```sh
ai-setup install --client claude --client codex
```

The CLI remembers client locations in `~/.config/ai-setup/config.json` (or
`$XDG_CONFIG_HOME/ai-setup/config.json`). Set custom locations with:

```sh
ai-setup config --claude-dir ~/.claude --codex-dir ~/.codex
```

Repeat `--claude-dir` or `--codex-dir` to install to several directories per
client. Passing a flag replaces that client's saved list.

Run `ai-setup config` in a terminal without options to choose defaults
interactively: which of Claude, Codex and the generic `~/.agents` directory to
install to, their directories, which agents and skills to install and whether to merge the
Claude settings template. The first `ai-setup install` or `ai-setup update`
with no saved configuration runs the same prompts. `--agent <name>` (repeatable)
installs only some agents and saves the choice; `--skill <name>` does the same
for skills. Each skill is copied to `skills/<name>/` in the client directory.

The CLI tracks installed agent and skill files and template sections in
`.ai-setup-manifest.json` inside each client directory. `ai-setup update`
removes tracked agents and skill files that were removed from the repository or
deselected, and removes the managed section of a template that was dropped.
Files the CLI never installed are left alone, and removal keeps files you
edited after installation. When an update replaces a file you edited, the CLI
backs it up first.

`ai-setup update` applies the components bundled with the installed CLI. To
refresh those components from Git, update the CLI first:

```sh
ai-setup self-update
ai-setup update
```

Use `--client claude` or `--client codex` to target one client, and
`--component agents`, `--component skills` or `--component templates` to select
what to install.
Claude's `settings.json` template contains machine-specific paths and hooks.
Review [the template](./templates.md#place-and-customize) before enabling it
with `ai-setup config --settings`, then apply it with
`ai-setup update --client claude`. It is also available for a single update via
`--settings-template`. Changed files are backed up; template updates preserve
content outside their managed sections. See the
[agent](./agents.md) and [template](./templates.md) references for details.

## Set up a project

If the setup skill isn't already installed globally, install it in the target project:

```sh
ai-setup install --component skills --skill setup
```

Then run the skill in your agent from the target project:

```text
/setup
```

Setup configures project instructions and engineering workflows, asks for unresolved project details, and shows proposed file changes for approval. You can also request a read-only readiness check. See the [Skills reference](./skills.md#skill-setup) for its full instructions.

Name a skill and describe your task in plain language. Clients with slash commands also accept `/skill-name <task>`. For a router workflow, use `/code-review <branch or commit>` or `/design audit <page or interface>`.

Agent definitions and templates use their own placement conventions; see their indexes before copying files. Browse or clone the [repository](https://github.com/jny986/ai-setup) for the original files. You do not need its upstream submodules to use the shipped skills.
