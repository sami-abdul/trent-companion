# Trent Companion

A Claude Code companion project for safely managing the KURK multi-agent AI infrastructure.

## What Is This?

This project teaches Claude how to help Trent (KURK's CEO) manage the KURK AI agent deployment on Hostinger VPS. It doesn't contain agent code — it contains safety rules, guided workflows, and plain-English explanations.

The actual agent infrastructure lives in the `kurk-org` repository.

## How to Use

1. Open this folder in Claude Code
2. Ask questions naturally or use slash commands:

### Quick Commands

| Command | What It Does |
|---------|-------------|
| `/status` | Quick health check (1-2 sentences) |
| `/what-happened` | Summary of recent activity |

### Guided Workflows

| Skill | When to Use |
|-------|------------|
| `/safe-deploy` | Deploying updated agent files to the VPS |
| `/health-check` | Full system health report |
| `/troubleshoot` | When something is broken |
| `/secret-audit` | Check if credentials are secure |
| `/rotate-secrets` | Change an API key safely |
| `/backup-restore` | Create or restore from backups |
| `/explain-command` | Understand any command or concept |

## Safety Model

Claude will NEVER execute dangerous commands without your explicit confirmation. Every risky operation is:

1. **Explained** in plain English
2. **Rated** as GREEN (safe), YELLOW (low risk), or RED (needs careful confirmation)
3. **Confirmed** before execution

The safety hook (`trent_safety_hook.py`) enforces this at the tool level — dangerous commands are blocked before they can run.

## What's Protected

- Secrets are never displayed in full (masked to first 4 + last 4 characters)
- Destructive commands (rm -rf, chmod on security files) are blocked and require confirmation
- Network services cannot be spawned (prevents the autonomous script incident)
- Config file edits go through the proper template + deploy flow, never direct editing
