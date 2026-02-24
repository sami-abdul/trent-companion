---
description: Explain recent system activity and logs in plain English
argument-hint: "[time range, e.g. 'last night', 'today', 'last 2 hours']"
allowed-tools: ["Bash", "Read"]
---

# What Happened

Review recent system activity and translate logs into plain English for Trent.

## Process

1. Determine the time range:
   - If Trent specified a range: use it (e.g., "last night" = since 8 PM yesterday London time)
   - Default: last 12 hours

2. SSH into the VPS and gather recent logs:
   ```bash
   ssh -i ~/.ssh/id_ed25519_github root@72.62.213.231 \
     "journalctl -u openclaw-gateway --since '[TIME]' --no-pager | tail -150"
   ```

3. Analyze the logs and produce a plain-English narrative:
   - Which cron jobs ran and what they accomplished
   - Any errors or warnings (explained simply)
   - Any restarts (and why, if visible in logs)
   - Which AI model providers were used
   - Any rate limiting or quota events

4. Present as a story, not a log dump. Example:

   "Here's what happened since last night:

   - At 6:30 AM, the daily competitor sweep ran. It checked competitor websites and saved results to memory.
   - At 7:00 AM, the morning audit ran successfully.
   - At 7:30 AM, the daily briefing generated and posted to Telegram.
   - At 9:00 PM, the evening build session started and ran for about 45 minutes.
   - There was one slow response from Anthropic's API at 3:42 AM (took 30 seconds instead of the usual 5). This resolved on its own. Normal occasional behavior, nothing to worry about.

   Everything looks healthy. No action needed."

## Rules

- Translate ALL log entries into plain English.
- Group related events together (don't list every log line).
- Distinguish between "unusual but fine" and "unusual and concerning."
- If there are too many log lines (200+), summarize patterns instead of listing each one.
- If errors are found, offer to run `/troubleshoot`.
- This is a GREEN (read-only) operation. No confirmation needed.
