---
name: finalise
description: Finalise a branch's dev work — run code and security reviews, fix findings, then create the PR.
disable-model-invocation: true
license: MIT
metadata:
  version: "1.0.0"
  author: jny986
  author-url: https://jny986.com
---

Run when the user explicitly invokes `/finalise` or `$finalise`, or as the required branch-finalisation step of `git pr-fixes`, `implement ticket`, or `implement spec`.

Take a branch from "dev work done" to "PR open" by running `code-review` (including security), fixing its findings, and handing off to `git create-pr`. Requires the `code-review`, `git` and `security` skills. Read the `code-review` skill and the `git` skill's `sub-skills/commit.md` and `sub-skills/create-pr.md` when following those workflows. Work the steps in order. Use `code-review` as internal branch validation even when a PR already exists.

## Steps

1. **Diff base.** Use a fixed point supplied by the invoking workflow. Otherwise determine what this branch's changes should be measured against:
   - If the current branch tracks an upstream, use `git merge-base @{u} HEAD`.
   - Else if the branch was forked from a traceable parent (`git merge-base --fork-point <default-branch> HEAD` succeeds), use that.
   - Else fall back to the repo's default branch (`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`) merge-base with `HEAD`.
   - If none of these resolve confidently, ask the user which fixed point to use.

2. **Code review.** Follow `code-review`, passing the fixed point from step 1. Restrict every review axis and check to files changed by this branch: use `git diff --name-only <fixed-point>` to identify tracked changed files, and include only untracked files intended for this change. Pass that explicit file list as the review scope; read other files only as context needed to assess the changed files. Do not run repository-wide checks. Preserve unrelated user work. If essential security coverage is incomplete for the changed files, carry the material gap into the scoped inconclusive security gate and numbered risk decisions in step 6; stop on other essential coverage gaps. If there are no findings or security items needing verification, skip to step 6.

3. **Fix code review findings.** Fix actionable Standards, Spec, UI/UX and confirmed Security findings. Investigate security items needing verification. When a decision is needed or a fix makes no progress, explain the evidence and options, ask the user and wait. Record explicit decisions to ignore items. Keep the list of fixes and decisions.

4. **Commit the fixes.** If step 3 changed files, make one new commit for everything fixed, e.g. `fix: address review findings`. Never amend or fold into existing commits.

5. **Re-review code.** Refresh the changed-file list and follow `code-review` again against the same fixed point after fixes, restricting every axis and check to the changed files. Repeat steps 3–5 for security findings and needs-verification items until each is resolved or explicitly ignored; report other remaining findings. Unaccepted material security coverage gaps block finalisation; carry them to the scoped gate and numbered risk decisions in step 6.

6. **Summarise.** For a security-sensitive change, follow `security release-gate` before declaring it ready to merge, and carry its scoped result, evidence, numbered risks and any explicit item-specific acceptance into the PR hand-off. A failed or inconclusive check is not a pass merely because its risk is accepted. Tell the user what was fixed (or "no issues found"), including the security review result and any findings or unverified items explicitly ignored by the user, with their decisions, then proceed to step 7 without waiting for a response.

7. **Create the PR.** Follow `git create-pr`. The `finalise` invocation or required hand-off from `git pr-fixes`, `implement ticket`, or `implement spec` is itself the user's go-ahead: commit, push, and PR creation (and anything `git create-pr` delegates to `git commit`) proceed without a separate confirmation step once the review and remediation are complete. When called by `implement ticket` or `implement spec`, keep the implementation branch through the commit and PR hand-offs; do not switch branches based on a ticket reference. When called by `git pr-fixes`, update its existing PR on the same head branch and base, then return to that workflow for approval before replying to or resolving review threads.
