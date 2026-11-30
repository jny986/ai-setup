---
name: security
description: "Router for security work. Use to review code for vulnerabilities, build a feature securely, harden Docker, CI/CD, cloud or dependencies, or gate a release, or vet a skill before installing. Sub-skills: review-code, build-securely, harden-deployment, release-gate, skills-check."
argument-hint: "[sub-skill] [task]"
license: MIT
metadata:
  version: "1.0.0"
  author: jny986
  author-url: https://jny986.com
---

A router over security sub-skills, organised by situation. Each lives at `sub-skills/<sub-skill>.md` in this skill's folder.

## Steps

1. **Pick the sub-skill.**
   - Argument names a sub-skill: use it.
   - Otherwise match the task to a situation below, taking the first row that fits. When two fit equally, ask once.
2. **Follow it.** Read `sub-skills/<sub-skill>.md` and follow it as if it were the skill.

## Sub-skills

Start here. Pick by situation.

| Situation | Sub-skill |
|---|---|
| Audit existing code or a diff for vulnerabilities | [`review-code`](sub-skills/review-code.md) |
| Design or write a feature that handles input, auth, data, external calls, LLMs or personal data | [`build-securely`](sub-skills/build-securely.md) |
| Secure Dockerfiles, CI/CD, cloud, secrets or dependencies | [`harden-deployment`](sub-skills/harden-deployment.md) |
| Final check before merging or deploying | [`release-gate`](sub-skills/release-gate.md) |
| Vet agent skills in the current directory or a named scope | [`skills-check`](sub-skills/skills-check.md) |

## How they nest

`security build-securely` and `security harden-deployment` end at `security release-gate`. `security review-code` hands infrastructure findings to `security harden-deployment`.


## Shared workflow

Apply relevant guidance when work crosses a trust boundary or changes security-sensitive behavior, whether invoked directly or by another skill. Scale checks to the affected surfaces and explain inapplicable checks. Integrated controls do not by themselves require a separate review.

A change that can affect a security property involving authentication, authorization, sensitive data, externally reachable attack surfaces, or privileged infrastructure requires a distinct `review-code` review. A harmless edit near such code does not. If permitted and available, assign that review to a sub-agent that did not implement the change; otherwise review directly and disclose the lack of independence. Delegate other focused checks only when useful and permitted. Give agents distinct bounded assignments, only necessary sensitive context, and request scope, evidence, findings, uncertainties and unperformed checks. The main agent verifies and reconciles results and owns the outcome.

Prefer non-destructive inspection and targeted tests. Get explicit authorization before intrusive exploitation of a live system. Ask for missing deployment facts when needed to decide; continue independent checks meanwhile. Use a suitable equivalent when a reference does not fit the context, explain material deviations, and do not claim more than the evidence supports.

Hand-offs include scope, checks performed, evidence, findings, unresolved risks, next actions and gate status when relevant. Review alone does not authorize fixes. Verify authorized fixes against the attack path with a targeted test or equivalent evidence and applicable gate checks; leave unverified fixes unresolved.

Run `release-gate` before merge or deployment of a security-sensitive change and after hardening. The gate applies to the assessed change and affected surfaces, not automatically the whole repository or history.
