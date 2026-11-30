---
name: release-gate
description: Final security check before merging or deploying a change.
license: MIT
metadata:
  version: "1.0.0"
  author: jny986
  author-url: https://jny986.com
  based_on_repo: getsentry/skills, addyosmani/agent-skills, affaan-m/ECC
  based_on_version: main(d18b7aa), 0.6.13(aeac41d), v2.2.3-889-gb92f181b(b92f181b)
  based_on_skill: security-review, security-and-hardening, security-review
---

Assess the change and affected surfaces before merge or deployment of a security-sensitive change, and after hardening. Follow the router’s shared workflow. Do not claim repository-wide or history-wide coverage without evidence.

## Steps

1. **Assess applicable checks.** Use the table as a guide, adapting controls to the stack and risk. For each applicable check report **pass**, **fail**, or **inconclusive**, with evidence and a reason; mark inapplicable checks and explain why. State the scope and unperformed checks. A test alone does not prove absence of vulnerabilities.

   | Check | Pass when |
   |---|---|
   | Secrets | No secrets found in the assessed change and affected surfaces; inspect history only when in scope |
   | Dependencies | Native audit has no reachable critical or high findings; CI blocks unreviewed install scripts |
   | Input | Relevant external input is validated at its boundary using suitable controls |
   | Injection and XSS | Queries are parameterized; output is encoded |
   | Auth | Authentication and per-resource authorization on every protected endpoint |
   | Sessions | Cookies are `httpOnly`, `secure`, `sameSite`; CSRF protection on state-changing routes |
   | Headers and CORS | HTTPS enforced; security headers present; CORS uses an explicit origin list |
   | Errors and logs | Responses hide internals; logs hold no secrets, tokens or PII |
   | Rate limits | Auth endpoints limited, on a shared store when more than one instance serves traffic |
   | Server fetches | User-influenced URLs pass an allowlist (SSRF) |
   | Destructive paths | Resolved target is under an allowlisted root, below it, with ownership evidence |
   | LLM features | Model output validated and encoded before use; context disclosure is authorized and appropriately scoped |
   | Personal data | Classified, minimized, has retention and a deletion path |
   | Cloud and CI/CD | Passes [the cloud pre-deployment list](references/infrastructure/cloud.md#pre-deployment-cloud-security-checklist) when infra changed |


2. **Determine outcome.** An unaccepted material confirmed failure makes the overall gate **fail**; otherwise an unaccepted material evidence gap makes it **inconclusive**; otherwise it is **pass** only when all applicable checks pass. A failed or inconclusive check remains so even if its risk is accepted; report readiness with an explicit accepted exception rather than a pass. An accepted exception does not turn the underlying check into a pass. Do not declare readiness while material unaccepted items remain.

3. **Present decisions.** List each unresolved material risk or evidence gap as a numbered item with impact, affected scope, evidence or uncertainty, severity if assessable, and a recommended next action. Ask the user to explicitly accept individual identified items if they choose; a generic instruction to continue is not acceptance. Record the accepted items, decision and assessed change, separately from unaccepted items. Acceptance applies only to that change. Partial acceptance leaves other material issues unresolved. Point to the applicable `security build-securely` or `security harden-deployment` control. Include scope, results, limitations, evidence, exceptions and next actions in the hand-off. See the [security checklist](references/security-checklist.md) for additional checks.
