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

# Do Not Flag

## General Rules
- Logic issues in test files (unless explicitly reviewing test security) and in dead code, commented code or documentation strings
- Committed secrets and credentials are always in scope, including in test files, dead code, comments and documentation
- Patterns whose input and context are established as harmless after tracing

A code path that requires authentication stays in scope: note the authentication requirement in the finding rather than excluding it.

## Configuration and value control

The examples below are often operator-controlled, but verify who can write each value and whether protections hold in the actual deployment. A server-side channel alone does not establish trust.

| Source | Example | Typical origin to verify |
|--------|---------|---------------|
| Django settings | `settings.API_URL`, `settings.ALLOWED_HOSTS` | Set via config/env at deployment |
| Environment variables | `os.environ.get('DATABASE_URL')` | Deployment configuration |
| Config files | `config.yaml`, `app.config['KEY']` | Server-side files |
| Framework constants | `django.conf.settings.*` | Not user-modifiable |
| Hardcoded values | `BASE_URL = "https://api.internal"` | Compile-time constants |

**SSRF example — investigate control and URL construction:**
```python
# Check who controls this setting and any redirects
response = requests.get(settings.SEER_AUTOFIX_URL)
```

Appending input (`f"{settings.SEER_AUTOFIX_URL}{path}"`) is not covered: trace `path` through URL construction first (see [Python](languages/python.md)).

**SSRF example — investigate attacker control and protections:**
```python
# Request input can be attacker-controlled; trace protections and impact
response = requests.get(request.GET.get('url'))
```

## Framework-Mitigated Patterns
Check language guides before flagging. Common false positives:

| Pattern | Why It's Usually Safe |
|---------|----------------------|
| Django `{{ variable }}` | Auto-escaped by default |
| React `{variable}` | Auto-escaped by default |
| Vue `{{ variable }}` | Auto-escaped by default |
| `User.objects.filter(id=input)` | ORM parameterizes queries |
| `cursor.execute("...%s", (input,))` | Parameterized query |
| `innerHTML = "<b>Loading...</b>"` | Constant string, no user input |

**Only flag these when:**
- Django: `{{ var|safe }}`, `{% autoescape off %}`, `mark_safe(user_input)`
- React: `dangerouslySetInnerHTML={{__html: userInput}}`
- Vue: `v-html="userInput"`
- ORM: `.raw()`, `.extra()`, `RawSQL()` with string interpolation

## Common sources to investigate

These classifications are leads, not proof. Verify control, integrity, trust boundaries and downstream use.

| Attacker-Controlled (Investigate) | Server-Controlled (Usually Safe) |
|-----------------------------------|----------------------------------|
| `request.GET`, `request.POST`, `request.args` | `settings.X`, `app.config['X']` |
| `request.json`, `request.data`, `request.body` | `os.environ.get('X')` |
| `request.headers` (most headers) | Hardcoded constants |
| `request.cookies` (unsigned) | Internal service URLs from config |
| URL path segments: `/users/<id>/` | Database content from admin/system |
| File uploads (content and names) | Signed session data |
| Database content from other users | Framework settings |
| WebSocket messages | |
