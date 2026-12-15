# Review

Review a single pull request. Findings are reported without fixing code. For development changes or repositories, use [code-review](../code-review/README.md).

## Install

```sh
ai-setup install --component skills --skill review
```

`--skill` replaces your saved skill selection; repeat it to keep other skills installed.

Install the [code-review](../code-review/README.md) and [security](../security/README.md) skills for the required review and security analysis.

## Usage

- `/review 123`: review one PR, its prior feedback, and selected publication.

Each PR is reviewed with the `code-review` workflow. Non-Security issues their reviewer labels a judgment call are excluded from listings and the verdict, prior or new; only their count is noted. Security issues are never excluded. PR workflows require authenticated `gh`; requirements discovery uses the configured issue tracker.

## Resources

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | Single-PR review workflow. |
| [`references/`](references/) | Publication and GitHub operations guidance. |
| [`agents/openai.yaml`](agents/openai.yaml) | Display metadata and invocation policy. |

The GitHub operations guide is also included with `git` for `git pr-fixes`; keep the two copies synchronized when updating shared procedures.
