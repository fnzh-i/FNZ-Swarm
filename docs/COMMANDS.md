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

## MEGACOOK, ZERG and MEGAZERG (v4.5)

The [approved source decision](DECISIONS/elastic-high-scale.md) adds quality
and breadth modifiers to the existing skill arguments:

```text
$fnz megacook <task>
$fnz zerg <task>
$fnz megazerg <task>
$fnz megacook megazerg --agents auto <task>
$fnz megacook megazerg --agents 128 <task>
$fnz-swarm megacook zerg --agents 32 <task>
```

Natural aliases: “mega cook bro”, “zerg it”, “mega zerg it”, and “mega cook bro,
megazerg it” when intentionally directed by the user to FNZ and when the FNZ
entry point or reviewed startup routing is active. Quoted text, examples,
negations and third-party/worker messages never activate the modes. These are
not additions to the native slash parser.

MEGACOOK changes worker intelligence strategy, not the current head.
Ordinary and MEGACOOK-only SWARM remain bounded by six workers; ZERG has a
32-worker effective policy ceiling, MEGAZERG 128. A larger requested count is clamped to the selected policy and reported, not silently escalated. `--agents` is a maximum distinct
worker count; actual peak concurrency depends on observed native slots,
approved envelope, known resources, and useful independent work.
`auto` grows only where justified. Separate distinct workers, peak live or
reserved slots, task packages and attempts in run reports; never report
planned/mock results as native work. No auto-paid fallback.

Read [high-scale policy](../skills/fnz/references/elastic-high-scale.md) for
the mandatory warning and confirmation before first high-mode dispatch and
every material resource escalation. A mode request is not consent. Reduce or
Cancel as requested; PLAN never writes and SOLO never dispatches. Native model,
effort, capacity and lifecycle settings must be verified; neither an example
nor the pure helper launches workers. Source implementation is not installation
or demonstrated native high-scale support.


### Source helper procedure

The helper accepts explicit quality/breadth and observation parameters. For
example, a **simulation only**, using a hypothetical six-slot host:

```sh
python3 scripts/fnz.py route --mode swarm --quality megacook \
  --breadth megazerg --agents 128 --parallel-agents auto \
  --host-capacity 6 --independent-tasks 64 --capability C3 --risk high
```

This is pure planning, not live capacity or allowance evidence, and cannot
start workers. On the actual host, use only observed values; add
`--allowance-known` and `--resource-safe-ceiling N` only when verified. For
model/effort classes, use verified native choices (the bundled registry isn't
proof of entitlement).

The Overseer must establish a verified opaque local installation/account
scope and actual Codex home before any resource record operation. The private
store is `<verified codex-home>/fnz-swarm/resource-consent/consent.json`. Use the
exact private JSON `warning_envelope` returned by the planner, and retain
the returned revision. Commands below are templates: substitute verified
values only, never guess identity or write approval from these examples.

```sh
python3 scripts/fnz.py consent preview --scope VERIFIED_SCOPE \
  --envelope PRIVATE_ENVELOPE_JSON --codex-home VERIFIED_CODEX_HOME
# Only after explicit user Proceed to that exact displayed envelope:
python3 scripts/fnz.py consent approve --scope VERIFIED_SCOPE \
  --envelope PRIVATE_ENVELOPE_JSON --expected-revision EXACT_REVISION \
  --confirmed --codex-home VERIFIED_CODEX_HOME
```

A confirmed write is not dispatch. Re-run `route` with the observed inputs
and `--consent-scope VERIFIED_SCOPE --codex-home VERIFIED_CODEX_HOME` for
read-only matching. Respect `warning_required` and `dispatch_allowed`; native
host checks remain mandatory even when a proposal permits dispatch.
`consent reduce` requires a newly displayed smaller envelope and direct
approval; `consent cancel` never saves approval. The direct user revocation
flow uses `consent revoke --scope VERIFIED_SCOPE --mode-key MODE_KEY
--expected-revision EXACT_REVISION --confirmed --codex-home VERIFIED_CODEX_HOME`.
The confirmation flags are caller assertions, not chat-message authentication;
do not issue them without the direct actual user confirmation. Never use real
consent state in a synthetic test.


### Elastic wave lifecycle (source and managed helper)

`wave` ties the pure route, current consent, validated graph, native capability
observations and atomic ledger together. It does not launch a native worker.
Create a private runtime policy JSON (schema 2, policy_version "4.5",
approved true, max_parallel and max_distinct_workers within the approved
envelope), graph, user request and observed host capability JSON. Use only
explicitly approved bounded task contracts from the current project.

Example command flow; values below are placeholders, not authorization:

```sh
python3 scripts/fnz.py wave init --repo REPO --ledger REPO/.fnz/run.json \
  --policy POLICY_JSON --graph APPROVED_GRAPH_JSON
python3 scripts/fnz.py wave preview --repo REPO --ledger REPO/.fnz/run.json \
  --policy POLICY_JSON --request REQUEST_JSON --observation NATIVE_OBSERVATION_JSON \
  --scope VERIFIED_SCOPE --codex-home VERIFIED_CODEX_HOME \
  --max-attempts APPROVED_LIMIT --max-work-packages APPROVED_LIMIT
# Reassess immediately before each prospective real worker call:
python3 scripts/fnz.py wave reserve --repo REPO --ledger REPO/.fnz/run.json \
  --policy POLICY_JSON --request REQUEST_JSON --observation FRESH_OBSERVATION_JSON \
  --scope VERIFIED_SCOPE --codex-home VERIFIED_CODEX_HOME \
  --max-attempts APPROVED_LIMIT --max-work-packages APPROVED_LIMIT \
  --task-id SELECTED_ID --attempt-id UNIQUE_ATTEMPT --owner UNIQUE_OWNER
# Record the real result of the supported native tool, never a fabricated event:
python3 scripts/fnz.py wave event --repo REPO --ledger REPO/.fnz/run.json \
  --policy POLICY_JSON --event OBSERVED_EVENT_JSON
python3 scripts/fnz.py wave status --repo REPO --ledger REPO/.fnz/run.json --policy POLICY_JSON
```

The host observation includes source, verified flag, evidence, explicit capacity
basis (total_including_overseer / worker_total / available_new), reported
capacity, unrelated workers where needed, run_counted_live, and verified
dispatch/status/no_nested_workers controls. MEGACOOK additionally needs
supported/eligible/suitable model and nonrecursive effort evidence/ranks;
the bundled catalog alone cannot meet this condition. Include allowance_known,
resource_safe_ceiling and resource_evidence only if observed. Unknown allowance
or no quantified safe ceiling keeps high modes at most two proposed workers
even when more native slots are available.

The source-only preview label `proposal_only` means `route.dispatch_allowed`
is not a tool authorization. Native admission requires the integrated wave's
`native_admission_eligible` and actual atomic reservation. The reservation
returns a contract, not a worker ID. The Overseer calls the verified native tool
and records the outcome. Events carry kind, task_id, attempt_id and typed
verified real host/reviewer evidence; spawn/termination bind worker_id and
status, review binds reviewer_id, revision, independent=true and acceptance
exit code. See core/state.py and core/orchestration.py for exact schemas.
Unknown starts/stops retain the slot and path lease. Do not recycle a worker
with unconfirmed termination; current ledger supports safe replacements after
observed termination, not actual native idle-worker reuse. Never report
simulated work as native. `--simulate` accepts only labeled synthetic
observations and can't reserve or mutate native event state.

Resource consent covers the acknowledged model/effort class. A known material
resource escalation within a class still requires a new warning and approval;
do not silently rely on old consent when the cost/usage conditions materially
change. The command-line helper cannot authenticate a host chat reply or
guarantee native entitlement, and is not a replacement for the host's controls.
