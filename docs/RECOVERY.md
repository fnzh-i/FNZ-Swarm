# Source recovery verifier

`verification/recovery.py` and `scripts/session.py` add a source-only checkpoint
integrity gate beyond the installed foundation's selected-file hash helper.
They use standard-library Python 3.9; no model, daemon or database is involved.

Capture an explicit set of source files plus Git branch/HEAD/status and a digest
of remote configuration. HEAD may be null for an unborn branch. Hash four
caller-selected reference files: settings, installed skills manifest, approval
record and frozen decisions. Save observed session model, effort, execution
availability and host worker capacity. Unknown model/effort remain null; never
infer them from config defaults. Private task graph/tests/blockers/pending sync
can be supplied as context. Configuration and credential bytes are not copied.

The verifier requires the caller to supply the current reference paths again;
it never follows an external reference path selected by a checkpoint. Missing
or symlink reference files fail closed. Relocation, changes to source/Git/refs,
session observations or unavailable execution prevent a clean continuation gate.
An explicit user request is also required before `ready_for_overseer_assessment`.
There is no automatic execution or background resumption. Caller attestations,
observations and evidence are not cryptographically authenticated authorization.
Unknown metadata must be assessed only when relevant; integrity alone grants no
new scope, installation, disclosure or spending permission.

Use private JSON files outside tracked source (e.g. ignored .fnz/):

```json
{
  "settings": "/absolute/path/to/config.toml",
  "skills": "/absolute/path/to/installation.json",
  "approvals": "/absolute/path/to/approval-record.json",
  "decisions": "/absolute/path/to/frozen-decisions.json"
}
```

Session observation:

```json
{
  "model": null,
  "effort": null,
  "execution_available": true,
  "host_worker_capacity": 3
}
```

The capacity above is an example observation, not a universal default. Record
actual available host limits. The approval record must reflect real user scope;
a file containing the word approved does not establish consent.

```sh
python3 scripts/session.py capture --repo "$PWD"   --checkpoint .fnz/recovery.json --bindings .fnz/bindings.json   --session .fnz/session.json --context .fnz/context.json   core/control.py registries/frozen.json
python3 scripts/session.py verify --repo "$PWD"   --checkpoint .fnz/recovery.json --bindings .fnz/bindings.json   --session .fnz/session.json --user-requested
```

The selected files are the hashed source scope. Unselected dirty-file content is
not checked merely because Git status matches. Capture all relevant files; new
untracked paths and branch/HEAD/remote changes are detected separately. Save the
checkpoint under an ignored private path so creating it does not itself change
Git status. Capture immediately reads the saved checkpoint back. Drift returns
exit code 2; it does not repair or overwrite changed files. The CLI accepts scoped
file arguments after options, with a regression test for the full command flow.

This source tool is not added to the global installation automatically. Live
worker cancellation/termination reconciliation remains an explicit pending gate.


For v4.5 elastic recovery, pass `--elastic PRIVATE_OBSERVATION_JSON` at capture
and verify. The observation must explicitly include verified scope, consent
revision, policy version, active native worker IDs, unresolved reservation IDs
and current host evidence. The verifier hashes scope/evidence and compares the
identity, consent and policy bindings. Missing/changed observation blocks clean
resumption; even an unchanged result is only readiness for Overseer assessment,
not permission or automatic dispatch. Reconcile outstanding reservations,
confirm actual capacity, and rerun guarded wave preview before new admission.
The source-only recovery script does not become part of the portable helper by
implication.
