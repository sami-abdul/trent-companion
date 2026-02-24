# OpenClaw Guardrails

Known pitfalls from production incidents. Check for these proactively.

## Model Failover Coupling (Critical)
The `model.fallbacks` and `models` sections in openclaw.json MUST be in sync. Every model in fallbacks MUST also appear in the models allowed list. Missing entries cause silent failover failure where the agent appears stuck after quota exhaustion. This caused a full outage on 2026-02-09.

## Config Immutability
openclaw.json is chmod 444 (locked). Never unlock it to edit directly. All config changes go through the template file in the local repo, then deploy.

## Skills Require Slash Commands
Plain text like "run a health check" does NOT invoke skills. Only `/health-check` (slash command) works. If Trent reports a skill not working, check invocation method first.

## No Network Services
Agents must NEVER spawn HTTP servers, bind to ports, or create persistent background processes. Any unexpected listening port is a CRITICAL incident. This happened once (agent spawned `python -m http.server`, exposing the workspace publicly).

## Memory Sync via GitHub API Only
Agents sync via scripts that use GitHub API with explicit file paths. Never use git push, git add, or git commit for agent memory. This prevents accidental secret commits.

## Gateway Restart After Config Changes
Changes to .env or skills require `systemctl restart openclaw-gateway` to take effect. Forgetting the restart is the #1 "why isn't it working" cause.

## ClawdHub + Node.js 22
After installing ClawdHub globally, manually install undici: `cd ~/.npm-global/lib/node_modules/clawdhub && npm install undici`. Without this, skill installation fails on Node.js 22+.
