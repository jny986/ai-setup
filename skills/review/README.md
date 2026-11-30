# Review

Review development changes or repositories, a single pull request, or a queue of PRs. Findings are reported without fixing code.

## Install

```sh
npx skills add jny986/ai-setup --skill review
```

Install the [security skill](../security/README.md) for the required security analysis.

## Usage

- `/review since main`: review changes since `main`, or ask to review a repository or selected paths.
- `/review pr 123`: review one PR, its prior feedback, and selected publication.
- `/review prs`: work through the PRs awaiting your review.

The skill selects the PR or queue workflow from the request when appropriate. It prefers the installed [review agent](https://ai.jny986.com/agents.html#set-up-review) for each applicable axis, with fallback to other reviewers or direct review. PR workflows require authenticated `gh`; requirements discovery uses the configured issue tracker.

## Resources

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | Routing and development or repository review workflow. |
| [`sub-skills/pr.md`](sub-skills/pr.md) | Single-PR review and publication. |
| [`sub-skills/prs.md`](sub-skills/prs.md) | Review queue workflow. |
| [`sub-skills/references/`](sub-skills/references/) | Reviewer briefs, publication and GitHub operations guidance. |
| [`agents/openai.yaml`](agents/openai.yaml) | Display metadata and invocation policy. |

The GitHub operations guide is also included with `git` for `git pr-fixes`; keep the two copies synchronized when updating shared procedures.
