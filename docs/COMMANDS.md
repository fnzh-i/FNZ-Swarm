# Command interface

Canonical operation reference: [shared commands](../skills/fnz/references/commands.md).
The 26 packages include main fnz, twelve mode shortcuts, nine roles and four
families. They share one core reference rather than duplicate long policies.

`$fnz profile economy|balanced|performance|auto` changes allocation policy only.
`$fnz deep --profile economy` is a skill text convention, not a native CLI flag.
Explicit SOLO never delegates; PLAN never writes. Profile shortcuts do not
start a worker merely because a role was mentioned.

Deterministic helper: `python3 scripts/fnz.py --help`. Ledger is a Python library
(`core.state.Ledger`), not a daemon or native tool interceptor. A task contract
example lives in [templates/task.json](../templates/task.json).
Checkpoint/resume helper hashes files; the Overseer must also revalidate native
settings, approvals, Git refs and skills before continuing. No automatic resume.
Meta-skill lifecycle/learning operations are documented procedures where no
implementation exists; they must not be reported as executed automatically.

Stronger source-only resume integrity: [RECOVERY.md](RECOVERY.md). This verifies
selected source, Git, settings, skills, approvals, decisions and session observations;
it never automatically dispatches workers or executes saved actions.
