# Code review

Review development changes, a branch against a fixed point, pending changes, or a repository or selected paths. Findings are reported without fixing code. To review a pull request, use [review](../review/README.md).

## Install

```sh
ai-setup install --component skills --skill code-review
```

`--skill` replaces your saved skill selection; repeat it to keep other skills installed.

Install the [security skill](../security/README.md) for the required security analysis.

## Usage

- `/code-review since main`: review changes since `main`.
- `/code-review src/payments`: review a repository path, including existing code.

It prefers the installed [review agent](https://ai.jny986.com/agents.html#set-up-review) for each applicable axis, with fallback to other reviewers or direct review. Requirements discovery uses the configured issue tracker.

## Resources

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | Development and repository review workflow. |
| [`references/`](references/) | Reviewer briefs and smell baseline. |
| [`agents/openai.yaml`](agents/openai.yaml) | Display metadata and invocation policy. |

The [review](../review/README.md) skill follows this workflow for each PR.
