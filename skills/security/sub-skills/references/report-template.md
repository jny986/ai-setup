---
metadata:
  version: "1.0.0"
  based_on_repo: getsentry/skills
  based_on_version: main(d18b7aa)
  based_on_skill: security-review
---

<!--
Reference material based on OWASP Cheat Sheet Series (CC BY-SA 4.0)
https://cheatsheetseries.owasp.org/
-->

# Report Template

````markdown
## Security Review: [File/Component Name]

### Summary
- **Findings**: X (Y Critical, Z High, ...)
- **Risk Level**: Critical/High/Medium/Low
- **Confidence**: High/Mixed

### Findings

#### [VULN-001] [Vulnerability Type] (Severity)
- **Location**: `file.py:123`
- **Confidence**: High
- **Attacker path and conditions**: [source, protections, sink, access required]
- **Issue**: [What the vulnerability is]
- **Impact**: [What an attacker could do]
- **Evidence**:
  ```python
  [Vulnerable code snippet]
  ```
- **Fix**: [How to remediate]

### Scope, coverage and limitations

[Checks performed and unperformed; distinguish significant adjacent and pre-existing issues.]

### Needs Verification

#### [VERIFY-001] [Potential Issue]
- **Location**: `file.py:456`
- **Question**: [What needs to be verified]
````

If no vulnerabilities found, state: "No high-confidence vulnerabilities identified."
