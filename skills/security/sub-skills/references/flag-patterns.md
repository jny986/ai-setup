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

# Flag Patterns

These patterns are investigation leads, not automatic findings or severity ratings. Trace control, protections, exploitability and impact in context.

## Potentially severe execution and deserialization
```
eval(user_input)           # Any language
exec(user_input)           # Any language
pickle.loads(user_data)    # Python
yaml.load(user_data)       # Python (not safe_load)
unserialize($user_data)    # PHP
deserialize(user_data)     # Java ObjectInputStream
shell=True + user_input    # Python subprocess
child_process.exec(user)   # Node.js
```

## Potential injection and XSS
```
innerHTML = userInput              # DOM XSS
dangerouslySetInnerHTML={user}     # React XSS
v-html="userInput"                 # Vue XSS
f"SELECT * FROM x WHERE {user}"    # SQL injection
`SELECT * FROM x WHERE ${user}`    # SQL injection
os.system(f"cmd {user_input}")     # Command injection
```

## Potential secrets
```
password = "hardcoded"
api_key = "sk-..."
AWS_SECRET_ACCESS_KEY = "..."
private_key = "-----BEGIN"
```

## Check Context First (MUST Investigate Before Flagging)
```
# SSRF - establish who controls the URL and follow redirects and protections
requests.get(request.GET['url'])     # CHECK: trace request control and protections
requests.get(settings.API_URL)       # CHECK: establish who controls the config
requests.get(f"{settings.BASE}/{x}") # CHECK: Is 'x' user input?

# Path traversal - establish control and path protections
open(request.GET['file'])            # CHECK: trace request control and protections
open(settings.LOG_PATH)              # CHECK: establish who controls the config
open(f"{BASE_DIR}/{filename}")       # CHECK: Is 'filename' user input?

# Open redirect - establish control and redirect protections
redirect(request.GET['next'])        # CHECK: trace request control and protections
redirect(settings.LOGIN_URL)         # CHECK: establish who controls the config

# Weak crypto - ONLY if used for security purposes
hashlib.md5(file_content)            # SAFE: File checksums, caching
hashlib.md5(password)                # FLAG: Password hashing
random.random()                      # SAFE: Non-security uses (UI, sampling)
random.random() for token            # FLAG: Security tokens need secrets module
```
