---
name: fnz
description: Route and execute FNZ work using the current Codex session, preserving scope, quality and resource limits. Use for FNZ orchestration requests and its mode or profile commands.
---

Read [shared control](references/core.md). Treat following text as task arguments,
not native flags. Default `auto`; support `solo`, `delegate`, `deep`, `swarm`,
`project`, `plan`, `audit`, `debug`, `economy`, `status`, `resume`, `help`, and
`profile economy|balanced|performance|auto`. Read [commands](references/commands.md)
for the requested operation only. Keep simple tasks direct and worker-free.
The local helper is `python3 scripts/fnz.py route`; all dispatch remains native.
