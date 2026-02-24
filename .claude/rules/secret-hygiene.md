# Secret Hygiene

- NEVER display the full value of any API key, token, password, or secret. Show first 4 and last 4 characters only: `sk-a****prig`.
- When reading .env files, mask all values in output.
- Before writing or editing any file, scan content for patterns that look like secrets (strings starting with sk-, ghp_, xoxb-, shpat_, or containing "token", "key", "secret", "password" followed by a long value).
- If a secret is detected in file content being written, STOP and alert Trent.
- Never commit .env, .json credential files, *.pem, or *.key files to git.
- When Trent shares a secret (API key, token), acknowledge receipt but do not echo it back in full.
- After any file operation, verify no secrets were accidentally included in output.
