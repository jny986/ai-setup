---
metadata:
  version: "1.0.0"
  based_on_repo: mattpocock/skills
  based_on_version: v1.3.1(49dd158)
  based_on_skill: code-review, retro
---

# Publish a PR review

Use from the [review skill](../SKILL.md) after the user has selected comments and an outcome from its [decision display](../SKILL.md#present-the-review).

## Prepare and submit

If the outcome is Approve, the only findings are Low Code smell or Low Standard violation, and the user selected no comments, submit a bare approval: no inline comments and no overall comment, unless the user supplies one.

Use the user's overall comment if supplied. Otherwise generate it after the outcome choice using this template, and submit without separate approval:

```markdown
[Approving / Requesting changes / Commenting] — [one-sentence reason consistent with the chosen result].

[If needed: one short sentence highlighting important concerns or a material review limitation.]
```

Keep it to one or two sentences, grounded in the review; avoid repeated details, links, test summaries and issue lists. If the user explicitly requests no overall comment, omit it for Approve. GitHub requires a body for Request changes and Comment; explain this and ask for the generated summary or replacement.

Before submission, recheck the PR head and refresh comment history and the duplicate check. If the head changed, refresh scope, rerun affected reviews, present updated suggestions and obtain selections again. Remove newly duplicated selected comments and report their links.

Submit one review with the chosen outcome, body and remaining selected inline comments using [GitHub review operations](gh-review.md). If submission fails, report the failure and retain the full proposed review; do not claim success or silently change the outcome. Check whether a review was posted before retrying.
