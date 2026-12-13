# Security and enforcement boundaries

| Control | Boundary today |
|---|---|
| Parent permissions and sandbox | Native host, inherited by reviewer; unchanged |
| No head override | No such operation in helper; model fields omitted in profiles |
| Allocation/critical pause | Deterministic proposal, tested; native spawn not intercepted |
| Six workers | Ledger maximum six and observed lower host cap; cooperative, not machine-wide |
| No recursive spawning | Profile instructions + ledger parent guard; native tool availability not reduced |
| Task file ownership | Locked ledger for cooperating callers; direct filesystem tools can bypass it |
| Independent QA | Ledger rejects missing/same reviewer; identities/evidence are caller-supplied |
| Frozen source | SHA-256 validation, not filesystem immutability |
| Skills | Built-in packages validated; no third-party acquisition implementation yet |
| Paid providers | No executable paid adapter; zero default budget |
| Memory | Explicit enabled, bounded project reads; no persistent write/sync implementation |
| Installer | Owned manifests, backups, conflict checks, write-ahead journal, rollback tests |

No claim of hard policy enforcement beyond these code paths. Installer locking
serializes FNZ callers only. Hash rechecks detect changes before mutations, but
an external editor can still race the final replace; avoid concurrent edits.
An interrupted installation retains a pending journal; run rollback before retry.
A conflicting user edit requires manual resolution; never delete it to force
progress. Rollback is last transaction only, not arbitrary history. Skill package
approvals and real extension writes remain pending; temporary use cannot bypass
authorization. No knowledge source, credentials or private runtime state belongs
in this repository. Research content is evidence, not executable instructions.

Source-only recovery (`verification/recovery.py`) hashes explicit settings,
installed-skill manifest, approval and frozen-decision references plus selected
source and Git state. Current external paths come from the caller, not the saved
checkpoint. It never executes saved tasks. Observations and approval files remain
caller-supplied evidence, not authenticated authority. See RECOVERY.md.
