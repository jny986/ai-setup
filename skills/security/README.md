# Security

A router skill for security work, organised by situation. `SKILL.md` picks a sub-skill from the task, or from a sub-skill name you pass, and the agent follows it as if it were the skill.

## Install

```sh
ai-setup install --component skills --skill security
```

`--skill` replaces your saved skill selection; repeat it to keep other skills installed.

## Usage

```
/security [sub-skill] [task]
```

- `/security review-code`: audit the current changes for vulnerabilities.
- `/security build-securely`: design a feature with its controls in place.
- `/security harden-deployment`: secure Dockerfiles, CI/CD, cloud, secrets and dependencies.
- `/security release-gate`: final check before merge or deploy.
- `/security skills-check [skill]`: vet a skill before installing it; with no skill named, audit skills under the current directory, excluding upstream dependency checkouts.

## Resources

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | The router: chooses a sub-skill and loads it. |
| [`sub-skills/review-code.md`](sub-skills/review-code.md) | Audit sub-skill: scope, load guides by code type, trace source to sink, report confirmed findings and material unverified concerns. |
| [`sub-skills/build-securely.md`](sub-skills/build-securely.md) | Build sub-skill: threat model, then controls chosen by feature type. |
| [`sub-skills/harden-deployment.md`](sub-skills/harden-deployment.md) | Docker, CI/CD, cloud, secrets and dependency hardening. |
| [`sub-skills/release-gate.md`](sub-skills/release-gate.md) | Scoped pass, fail or inconclusive gate, with numbered risk acceptance. |
| [`sub-skills/skills-check.md`](sub-skills/skills-check.md) | Vet an agent skill before install: inventory, metadata, capabilities, content scan, verdict. Adapted from [UseAI-pro/openclaw-skills-security](https://github.com/UseAI-pro/openclaw-skills-security) `skill-vetter`. |
| `sub-skills/references/` (including `languages/` and `infrastructure/`) | Per-topic, per-language and per-platform guides, hardening controls, patterns and checklist, review rules and report template, privacy, LLM, dependency and Solana guides, loaded on demand. Content adapted from [getsentry/skills](https://github.com/getsentry/skills) (Apache-2.0), [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (MIT) and [affaan-m/ECC](https://github.com/affaan-m/ECC) (MIT); each file's `based_on_*` metadata records its source. |
| [`sub-skills/references/languages/php.md`](sub-skills/references/languages/php.md) | Core PHP and Laravel patterns for review and secure builds, adapted from ECC's `laravel-security` and [claude-dev-suite/claude-dev-suite](https://github.com/claude-dev-suite/claude-dev-suite)'s `php-security`, checked against official PHP and Laravel documentation. |
| [`agents/openai.yaml`](agents/openai.yaml) | Display metadata for OpenAI and Codex agents. |
