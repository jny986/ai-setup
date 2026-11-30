---
name: build-securely
description: Design or write a feature that accepts untrusted input, authenticates users, stores data, calls external services or an LLM, or handles personal data.
license: MIT
metadata:
  version: "1.0.0"
  author: jny986
  author-url: https://jny986.com
  based_on_repo: getsentry/skills, addyosmani/agent-skills, affaan-m/ECC
  based_on_version: main(d18b7aa), 0.6.13(aeac41d), v2.2.3-889-gb92f181b(b92f181b)
  based_on_skill: security-review, security-and-hardening, security-review
---

Build the feature with its controls in place from the start. Scale the threat model and controls to the feature and its risks. Follow the router’s shared workflow.

## Steps

1. **Map the threat.** Identify relevant assets, trust boundaries and plausible abuse cases. A small change may need only a short analysis.
   - Boundaries: wherever untrusted data enters: HTTP, forms, uploads, webhooks, third-party APIs, queues, **LLM output**, and local values another process wrote.
   - Assets: credentials, PII, payments, admin actions.
   - Trust follows who *wrote* a value, not which channel delivered it: another process's command line is as hostile as a form field.
   - Use STRIDE where useful; verify relevant abuse cases with targeted tests or equivalent evidence.

     | Threat | Ask | Typical mitigation |
     |---|---|---|
     | **S**poofing | Can someone impersonate a user or service? | Authentication, signature verification |
     | **T**ampering | Can data be altered in transit or at rest? | Integrity checks, parameterized queries, HTTPS |
     | **R**epudiation | Can an action be denied later? | Audit logging of security events |
     | **I**nformation disclosure | Can data leak? | Encryption, field allowlists, generic errors |
     | **D**enial of service | Can it be overwhelmed? | Rate limiting, input size caps, timeouts |
     | **E**levation of privilege | Can a user gain rights they shouldn't? | Authorization checks, least privilege |

2. **Pick the controls.** Consider every matching row and select controls appropriate to the feature and its risks. Explain material deviations and equivalent controls. [Controls](references/controls.md) holds the rule behind each; the linked sections hold the code.

   | The feature | Controls |
   |---|---|
   | Takes input | [Schema validation](references/hardening-patterns.md#schema-validation-at-boundaries) at the boundary; [injection](references/hardening-patterns.md#injection) and [XSS](references/hardening-patterns.md#cross-site-scripting-xss) prevention |
   | Has users or sessions | [Authentication](references/hardening-patterns.md#broken-authentication); [access control](references/hardening-patterns.md#broken-access-control) on every resource, not only login |
   | Accepts uploads | [File upload safety](references/hardening-patterns.md#file-upload-safety) |
   | Fetches a user-influenced URL | [SSRF](references/hardening-patterns.md#server-side-request-forgery-ssrf) |
   | Deletes or moves derived paths | [Destructive paths](references/hardening-patterns.md#destructive-operations-on-derived-paths) |
   | Exposes an endpoint | [Rate limiting](references/hardening-patterns.md#rate-limiting); headers and CORS from [misconfiguration](references/hardening-patterns.md#security-misconfiguration); [no sensitive fields in responses](references/hardening-patterns.md#sensitive-data-exposure) |
   | Uses secrets | [Secrets management](references/hardening-patterns.md#secrets-management) |
   | Stores personal data | [Privacy](references/privacy.md): stated purpose, retention limit, working deletion path; [data classification](references/hardening-patterns.md#data-classification) |
   | Calls an LLM | [LLM features](references/llm-features.md): output is untrusted input; permissions are enforced in code; [prompt injection](references/modern-threats.md); [output handling code](references/hardening-patterns.md#llm-output-handling) |
   | Touches a Solana wallet or transaction | [Solana patterns](references/payments-solana.md) |

   For stack-specific code, read every matching reference: [python](references/languages/python.md), [javascript](references/languages/javascript.md), or [php for PHP and Laravel](references/languages/php.md). For worked examples of each control, see [code examples](references/code-examples.md).

3. **Authorization.** Follow the user’s instructions, applicable environment permissions and action risk. Requested work authorizes its necessary design and implementation; obtain approval where the action is otherwise unauthorized or approval is required.

4. **Prove it.** Verify the relevant abuse cases with a targeted test or equivalent evidence ([security tests](references/security-testing.md)); report gaps. Follow the router’s distinct review trigger and run `security release-gate` before merge or deployment when applicable. Check [red flags](references/red-flags.md); never claim that testing proves absence of vulnerabilities.

## Always

Validate at the boundary. Parameterize queries. Use the framework's output encoding. Hash passwords with bcrypt, scrypt or argon2. Use `httpOnly`, `secure`, `sameSite` cookies. Keep secrets in the environment. Return generic errors and log details server-side.

## Never

Commit secrets. Log passwords, tokens or full card numbers. Treat client-side validation as a security boundary. Disable security headers for convenience. Pass user data to `eval()` or `innerHTML`. Keep auth tokens in `localStorage`. Expose stack traces or internals to users.
