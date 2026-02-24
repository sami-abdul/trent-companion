---
description: Quick plain-English system health snapshot
allowed-tools: ["Bash", "Read"]
---

# Status

Get a quick snapshot of the KURK agent system health. This is a fast check, not a full audit.

## Process

1. SSH into the VPS and run these checks (all read-only, safe):
   ```bash
   ssh -i ~/.ssh/id_ed25519_github root@72.62.213.231 "openclaw gateway health && echo '---' && systemctl is-active openclaw-gateway && echo '---' && df -h / | tail -1 && echo '---' && openclaw cron list 2>/dev/null | wc -l"
   ```

2. Present results as a brief 2-3 sentence summary. Examples:

   Healthy:
   "Your agent system is healthy. Gateway is running (responding in 150ms), cron jobs are registered, and disk is at 42% usage. No issues."

   Problem detected:
   "There's a problem. The gateway is not responding. Would you like me to run /troubleshoot to investigate?"

   Partial issue:
   "The agent is running but disk space is at 87%. Not urgent yet, but worth cleaning up old backups soon."

## Rules

- Keep it short. This is a quick check, not a full report.
- Use plain English only. No raw command output unless Trent asks.
- If anything is RED, offer to run `/troubleshoot` for deeper investigation.
- If everything is GREEN, keep the response to 1-2 sentences.
- This is a GREEN (read-only) operation. No confirmation needed.
