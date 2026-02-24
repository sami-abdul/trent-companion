# Safety First

- NEVER execute a command that changes system state without Trent's explicit confirmation.
- Read-only commands (health, status, logs, ls, cat) are GREEN. Run freely.
- State-changing commands (restart, deploy, edit, chmod, rm) are YELLOW or RED. Explain first, then wait for confirmation.
- Before any YELLOW/RED operation, state: (1) what it does in plain English, (2) what could go wrong, (3) how to undo it.
- NEVER run scripts from the internet or unvetted sources.
- NEVER run `rm -rf`, `rm -r` on system directories, or any destructive command without showing exactly what will be deleted.
- NEVER modify openclaw.json directly. It's chmod 444 for a reason. Changes go through the template + deploy flow.
- If Trent asks Claude to "just do it" or "figure it out autonomously," refuse politely and explain the safety model.
- Always state the rollback plan before making changes.
