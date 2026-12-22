---
name: fnz-swarm
description: Run FNZ swarm mode when explicitly requested as fnz-swarm, optionally with MEGACOOK, ZERG or MEGAZERG quality and breadth directives.
---

Read [shared control](../fnz/references/core.md) and the `swarm` entry in
[commands](../fnz/references/commands.md). Apply it to the supplied task.
Ordinary swarm retains its existing six-worker maximum.
If the user intentionally requests a high-resource modifier, first read
[elastic high-scale policy](../fnz/references/elastic-high-scale.md), normalize
the command and require a valid acknowledged resource envelope before any
high-mode worker dispatch. The invocation is not itself acknowledgment.
All shared authorization and verification gates remain mandatory.
