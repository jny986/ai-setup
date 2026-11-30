## Problem Statement

The security router and its sub-skills provide substantial guidance, but their triggers, review independence, evidence, gate outcomes, risk acceptance, and hand-offs do not consistently describe the workflow the user needs. Some existing rules mandate blanket approvals or make claims wider than the work assessed. Skill vetting defaults to locations outside the current working scope and treats some patterns too mechanically. This makes security work hard to scale and its conclusions hard to trust.

## Solution

Define a coherent security workflow usable directly and through hand-offs from other skills. Scale analysis and delegation to the task, require a separate review for changes that affect sensitive security properties, and make findings, evidence, gate results, and risk acceptance explicit. Update the router, its five sub-skills, relevant references and calling workflows, and public documentation together.

## User Stories

1. As a user, I want to invoke security work directly, so that I can request a targeted assessment.
2. As a user, I want other skills to invoke relevant security guidance automatically, so that sensitive work receives appropriate attention.
3. As a user, I want controls integrated into ordinary implementation, so that secure behavior is built into the feature.
4. As a user, I want checks proportionate to risk, so that the work remains useful for both small and large changes.
5. As a user, I want inapplicable checks excluded with reasons, so that the scope is clear.
6. As a user, I want a separate security review when a change affects sensitive security properties, so that important attack paths receive focused scrutiny.
7. As a user, I want changes to authentication, authorization, sensitive data, externally reachable attack surfaces and privileged infrastructure assessed for that trigger, so that material changes are not overlooked.
8. As a user, I want a harmless edit near sensitive code to avoid an unnecessary review, so that the trigger reflects the behavior changed.
9. As a user, I want an independent sub-agent to conduct a required review when available, so that implementation assumptions get a fresh examination.
10. As a user, I want non-independent reviews disclosed when delegation is unavailable, so that I understand the limitation.
11. As a user, I want focused sub-agent assignments when they add value, so that large or complex work can be examined efficiently.
12. As a user, I want sub-agents to receive only necessary context and sensitive data, so that delegation limits exposure.
13. As a user, I want the main agent to reconcile evidence and remain accountable, so that I receive one coherent outcome.
14. As a user, I want reviews to trace an attacker path and surrounding protections, so that findings are grounded in evidence.
15. As a user, I want severity based on impact and exploitability in context, so that I can prioritize findings.
16. As a user, I want uncertain concerns distinguished from confirmed vulnerabilities, so that uncertainty is not overstated.
17. As a user, I want significant pre-existing and adjacent issues identified separately, so that I can understand their relationship to the change.
18. As a user, I want a review to suggest practical remediation without silently expanding into fixes, so that the requested scope is respected.
19. As a user, I want an authorized security fix verified against the attack path, so that I can see whether it addresses the issue.
20. As a user, I want threat modeling scaled to the feature, so that controls address plausible abuse of real assets and trust boundaries.
21. As a user, I want deployment hardening scoped to affected infrastructure and supply-chain surfaces, so that relevant controls are examined.
22. As a user, I want a release gate before merge or deployment of security-sensitive changes and after hardening work, so that readiness is assessed explicitly.
23. As a user, I want each applicable gate check to have a pass, fail, or inconclusive result and reason, so that missing evidence is visible.
24. As a user, I want the overall gate to remain failed or inconclusive while material unaccepted issues remain, so that incomplete checks are not presented as a pass.
25. As a user, I want a numbered list of specific risks or evidence gaps with impact, scope, evidence, severity where assessable, and next action, so that I can accept individual items knowingly.
26. As a user, I want acceptance recorded for specific items and the assessed change, so that it is not mistaken for blanket approval.
27. As a user, I want accepted and unaccepted issues distinguished, so that partial acceptance is clear.
28. As a user, I want missing deployment facts and unperformed checks disclosed, so that conclusions reflect their limits.
29. As a user, I want non-destructive inspection and targeted tests by default, so that assessment avoids unnecessary disruption.
30. As a user, I want intrusive live exploitation to require explicit authorization, so that I control that risk.
31. As a user, I want a skill vetting request with no named skill to examine skills under the current directory and descendants, so that the audit stays within my working scope.
32. As a user, I want a named skill or explicitly broader scope honored, so that I can choose what to vet.
33. As a user, I want the audit to enumerate discovered skills and inaccessible or unreviewed paths, so that partial coverage is visible.
34. As a user, I want skill vetting to distinguish malicious behavior, excessive capability, and uncertainty, so that pattern matches are assessed in context.
35. As a user, I want a verdict for each skill and its supporting evidence, so that I can decide whether to proceed.
36. As a user, I want vetting tied to the exact content reviewed, so that an old verdict is not applied to changed code.
37. As a user, I want static inspection by default and isolated execution only with authorization, so that vetting does not inadvertently run untrusted code.
38. As a user, I want review and installation to remain distinct actions, so that vetting does not change my environment without authorization.
39. As an agent continuing the work, I want hand-offs to include scope, checks, evidence, findings, unresolved risks, and next actions, so that context is preserved.
40. As a user, I want documentation and skill behavior to agree, so that the published reference remains reliable.

## Implementation Decisions

- Keep the security router and its five existing sub-skills as the entry points. Update relevant calling skills, shared references, and public documentation wherever necessary to make triggers, controls, and hand-offs consistent.
- Automatically apply relevant security guidance when work crosses a trust boundary or changes security-sensitive behavior. Integrated controls do not automatically require a separate review for every task.
- Require a distinct review when a change can affect a security property involving authentication, authorization, sensitive data, externally reachable attack surfaces, or privileged infrastructure. Use an independent sub-agent that did not implement the change when available; otherwise disclose the lack of independence. Delegate other focused checks only when useful and permitted. The main agent assigns bounded, distinct work, limits sensitive context, verifies and reconciles results, and owns the final decision.
- Reviews start with the requested scope and trace into related code and configuration as needed. A confirmed finding includes attacker path, impact, contextual severity, evidence, conditions, and practical remediation. Separate significant adjacent and pre-existing issues and material unverified concerns. Review-only work reports rather than fixes unless a fix is otherwise authorized.
- Build securely using a proportionate threat model: relevant assets, trust boundaries, plausible abuse cases, controls, and verification. Replace blanket approval categories with approval requirements based on actual authorization, applicable instructions, environment, and action risk. Select context-appropriate equivalent controls where a reference does not fit, explaining material deviations.
- Harden the requested or affected deployment and supply-chain surfaces and expose inaccessible evidence and material adjacent risks. Verify fixes using a targeted test or equivalent evidence and applicable gate checks; retain unverified issues as unresolved.
- Run a scoped release gate before merge or deployment of security-sensitive changes and after hardening. Each applicable check has pass, fail, or inconclusive and a reason; state inapplicability and unperformed checks. Do not assert a repository-wide or history-wide guarantee without corresponding evidence. A material confirmed failure fails the gate; insufficient material evidence makes it inconclusive unless another unaccepted failure already makes it fail.
- Present unresolved material issues as a numbered list, each with impact, evidence or uncertainty, affected scope, severity where assessable, and recommended next action. Require explicit acceptance of individual identified items; a generic instruction to continue does not accept an unstated risk. Record acceptance and scope to the assessed change. Distinguish accepted from unaccepted items; an unaccepted material failure or evidence gap keeps the gate failed or inconclusive. Acceptance is a recorded exception, not evidence that the check passed.
- Use non-destructive inspection and targeted tests by default. Require explicit authorization for intrusive exploitation of a live system. Ask for deployment details when needed for a decision while continuing independent work.
- With no named skill, skills-check discovers agent skills under the current working directory and descendants, including skills being developed there, excluding upstream dependency checkouts and external directories. If invoked from a repository subdirectory, that subdirectory defines the default scope. Honor a named skill or explicitly broader scope. Enumerate discovered, inaccessible, assessed, and unreviewed items; never imply a partial audit is complete.
- Vet each skill as untrusted content. Examine behavior and capabilities in context and distinguish malicious behavior, excessive capabilities, and evidence gaps. Produce one of safe to proceed, review needed, do not install, or inconclusive with evidence and limitations. Tie the assessment to exact content using an immutable identifier or content hash when available; reassess changed content. Static inspection is the default; executing untrusted code requires authorization and suitable isolation. Vetting alone does not authorize installation, updating, removal, or execution.
- Security sub-skill hand-offs include scope, checks performed, evidence, findings, unresolved risks, next actions, and gate status when relevant. Sub-agents additionally identify their own limitations and do not make the final release decision.

## Testing Decisions

- Test observable workflow outcomes rather than the presence of specific wording. Use the existing synthetic code-review scenario approach as prior art, exercising the security router, sub-skills, hand-offs, and user decisions at the highest practical interface; avoid adding a lower-level testing seam unless necessary.
- Cover sensitive and incidental edits, direct requests and automatic hand-offs, delegated and unavailable independent review, conflicting evidence, confirmed and unverified findings, pre-existing findings, review-only scope, and verification of fixes.
- Exercise pass, fail and inconclusive gates; scope limits; numbered risk acceptance including partial acceptance; and refusal to claim a pass from an accepted exception or missing evidence.
- Exercise current-directory skill discovery, subdirectory scope, explicit named or broader scope, excluded upstream checkouts, incomplete inventories, contextual verdicts, changed content, and restrictions on executing untrusted skills.
- Run the repository's existing skill validation, complete check suite, and docs-site build and check. Verify generated security catalogue content and public usage guidance remain consistent.

## Out of Scope

- Implementing application security features or hardening a specific deployment as part of this spec.
- Installing, executing, updating, or removing third-party skills as part of vetting alone.
- Creating dependency-linked implementation tickets or implementing the changes in this phase.
- Guaranteeing the absence of vulnerabilities or treating risk acceptance as a passed security check.

## Further Notes

This spec captures the decisions from the security grilling session. Existing blanket approval rules, broad release-gate claims, and default skill-vetting scope must be reconciled with these decisions. No material design questions remain open; implementation should surface any newly discovered conflicts rather than silently inventing policy.
