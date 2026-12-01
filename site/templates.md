---
title: Start with your own conventions.
description: Complete starter files for project instructions and Claude settings, with placement and customization guidance.
section: templates
---

From a repository checkout, `./install.sh` can copy the instruction templates
to existing Claude and Codex home directories. For repeatable installs and
updates, install the global CLI (uv and Python 3.14 or later are required):

```sh
uv tool install --from git+https://github.com/jny986/ai-setup.git ai-setup-cli
ai-setup install --client claude --client codex --component templates
```

It saves client locations in `~/.config/ai-setup/config.json`. Use
`ai-setup update --component templates` to update the bundled templates later.
Run `ai-setup self-update` first to fetch newer templates from Git. It updates a
managed section in instruction files, preserves other content and saves
backups. Claude settings are a separate opt-in: object keys merge recursively,
template values win on conflicts and lists retain unrelated entries while
updating entries previously added by the installer. The installer stores a
local history for future list updates; on the first merge, existing entries
are retained because their origin is unknown. Claude's settings template
contains machine-specific paths and hooks; inspect it before enabling updates.
The global CLI applies its bundled settings template. To use customized values,
merge them into your settings file manually and leave persistent settings
updates disabled, since later template updates replace conflicts in managed
values.

## Place and customize

Copy `templates/codex/AGENTS.md` or `templates/claude/AGENTS.md` to the root of your project, then adapt the shell and planning conventions. `templates/claude/CLAUDE.md` contains `@AGENTS.md`: put both files beside each other at the project root so Claude reads the shared instructions. Keep project-specific guidance in the shared file when it applies to both clients.

The settings template records a personal Claude configuration. Merge only the settings you want into `.claude/settings.json` for a project or `~/.claude/settings.json` for your account. Replace or remove all `/Users/jny986/.claude-personal/` hook commands. Check plugin installation, permissions, model selection and the `pnpx ccstatusline` dependency. The full file is shown for reference; review each choice before applying it.
