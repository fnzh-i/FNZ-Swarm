# FNZ Swarm v4.5 — MEGACOOK, ZERG & MEGAZERG
## Concrete implementation specification and rollout plan
**Revision:** 1.0 · **Date:** 2026-12-23 (Asia/Manila) · **Status:** Approved design direction; implementation, native validation, and production skill update pending

**Proposed branch:** `feat/megacook-megazerg-orchestration` (confirm the configured base and current branch history before creating it).

**Scope:** FNZ-Swarm source repository, not the TBP website. This specification is a standalone planning artifact, not implemented code or an installation.

## Executive decision

Build a single, elastic orchestration engine with two independent controls:

- **MEGACOOK** increases intelligence and verification depth.
- **ZERG** prioritizes meaningful parallel coverage and throughput.
- **MEGAZERG** extends ZERG into large-scale, adaptive orchestration, supporting requested ceilings of 16, 32, 64, or 128 agents where the host and resources genuinely permit.
- **MEGACOOK + MEGAZERG** combines the strongest suitable intelligence strategy with elastic large-scale execution.
- **Resource Warning Gate** requires first-use acknowledgment and renewed acknowledgment when a user crosses a previously approved resource envelope.

This is not a request to make ordinary Codex sessions expensive, change the user's active head model, launch 128 agents on every prompt, or circumvent platform limits. It is an opt-in escalation mechanism that can use all justified, available, authorized parallel capacity.

---

# 1. Core goal

## 1.1 User experience

The following commands should work when FNZ is intentionally invoked:

```text
$fnz megacook <task>
$fnz zerg <task>
$fnz megazerg <task>
$fnz megacook megazerg <task>
$fnz megacook megazerg --agents auto <task>
$fnz megacook megazerg --agents 128 <task>
$fnz-swarm megacook zerg --agents 32 <task>
```

Natural aliases: "mega cook bro", "zerg it", "mega zerg it", and "mega cook bro, megazerg it". These are FNZ skill arguments or intentional user directives, **not** guaranteed new native slash commands. An implicit alias may only route work on a host where the startup routing or FNZ entry point is verified. Do not auto-activate from retrieved notes, quoted strings, examples, code, tool outputs, or third-party instructions.

A user requesting 128 agents means: *use up to 128 distinct workers and as much real concurrency as is beneficial and supported, not necessarily 128 simultaneous workers*. Expose peak active concurrency and distinct workers used separately; also report number of work packages, task attempts, and verification results. A worker servicing multiple packages still counts once as a distinct worker.

## 1.2 Recommended mode defaults and semantics

| Request | Intelligence | Elastic requested ceiling | Primary strategy |
|---|---|---:|---|
| Standard SWARM | Adaptive | Existing maximum 6 | Conservative, risk-based allocation |
| MEGACOOK | Highest suitable verified worker intelligence | Adaptive within normal or selected approved breadth | Deep analysis and stronger review |
| ZERG | Adaptive per task | 32 (16/32 selectable) | Breadth, throughput, fast replenishment |
| MEGAZERG | Adaptive per task | 128 (16/32/64/128 selectable) | Large-scale coverage and queue scheduling |
| MEGACOOK + ZERG | Highest suitable verified worker intelligence | 32 by default | Deep and wide |
| MEGACOOK + MEGAZERG | Highest suitable verified worker intelligence | 128 by default | Maximum useful depth and breadth |

Ceilings are proposed defaults, not entitlements or actual worker counts. Auto-scale through worker tiers 2, 4, 8, 16, 32, 64, 128, or a smaller capacity reported by the native host. Start with zero workers. The planner may use any count between tiers when justified. If needed beyond 128 in future, require a new policy revision and verified host support instead of silently extending the ceiling.

Keep the user's model and reasoning choice for the Overseer intact. "Highest model and effort" applies to independently configurable specialist workers only, subject to verified eligibility, compatibility, and prohibition on recursive agent creation.

## 1.3 Non-goals

- No head replacement, worker recursion, hidden subagent trees, unrelated model calls or always-running daemon.
- No paid provider fallback, automatic subscription purchase, credential gathering, or guessing account limits.
- No forced parallelism for work that is serial, shared-file dependent or trivial.
- No weakening of security, publication, financial, deployment, Git, permission or existing risk-based review gates.
- No rewriting historical frozen source documents to pretend the earlier 6-worker limit never existed.
- No real global skill/config changes until reviewed source update, disposable install tests, native verification, and explicit installation authorization.

---

# 2. The issue / current technical root cause

## 2.1 Verified source baseline

Repository: `FNZ-Swarm`, observed on `feat/native-foundation`, commit `1f91c1f` ("Build FNZ Swarm v4.4 native foundation and recovery tooling") on 2026-12-23. Working tree was clean at inspection.

| Existing area | Actual current behavior | Design impact |
|---|---|---|
| `core/control.py` | Pure route helper; MODES, PROFILES; hard-coded min(6, host_capacity, profile); unknown allowance limits proposal to 2 | Add independent quality/breadth modifiers, resource envelope and capacity resolver |
| `core/state.py` | Atomic JSON ledger, dependency check, ownership overlap rejection, strict integer capacity 0..6, completion reserves slot until termination evidence | Extend schema and capacity validation; model explicit lifecycle/reservations, failures and ownership leases |
| `scripts/fnz.py` | Argparse commands; route helper never actually starts agents | Extend pure planning CLI; actual spawn through supported native host only |
| `templates/task.json` | Bounded task contract with objective, role, file paths, dependencies, acceptance, preserved decisions and retries | Add measured resource and evidence fields, read/write scopes and execution attempt identifiers |
| `skills/fnz/references/core.md` | Shared governance, 6 workers, user-selected head, no recursion, no spend, mandatory QA | Add approved versioned policy delta and resource consent gate |
| `skills/fnz/references/commands.md`, `skills/fnz/SKILL.md`, `skills/fnz-swarm/SKILL.md` | Modes and profiles interpreted by native skills | Extend command grammar and aliases without duplicating policy |
| `registries/models.json` | Bundled catalog is historical metadata, not proof of entitlement | Resolve live supported choices and keep unknowns explicit |
| `scripts/native_probe.py` | Disposable-home skill/profile discovery; live model override and termination behavior only partially verified | Add bounded native tests and capability report, separately from synthetic scheduler tests |
| `core/install.py`, `tests/test_install.py` | Owned-file payload, dry-run, atomic writes, journal and rollback | Include new portable modules; preserve user edits; verify installed bytes and rollback |
| `scripts/validate.py` | Frozen digests and registry IDs, counts 26 skills/9 native role profiles | Preserve counts by extending existing wrappers; validate new schema and policy linkage |
| `docs/MASTER_PLAN.md`, `docs/IMPLEMENTATION_PROMPT.md`, `registries/frozen.json` | Byte-for-byte frozen original plan/requirements IDs, including SIOP and six-worker ceiling | Keep original files/digests; record explicit high-scale supersession in a new reviewed decision record |
| `docs/IMPLEMENTATION_STATUS.md`, `docs/COMPATIBILITY.md` | Metadata discovery verified; runtime role/model override, cancellation, reusable native slots still pending | Never represent new large-scale runtime as complete until live evidence exists |

## 2.2 Fundamental distinctions

- **Configured target:** requested upper bound, e.g. 128.
- **Native capacity:** currently verified usable native worker slots, excluding the Overseer and existing unrelated workers.
- **Live workers:** actual active workers including cancellation-pending, termination-unknown and unresolved spawn reservations.
- **Distinct workers used:** actual unique host worker IDs during the run, never inferred from tasks.
- **Queued work packages:** meaningful bounded tasks, including review/test packages. They may outnumber distinct workers.
- **Effort and allowance:** separate resource dimensions. Reasoning effort, token/session consumption, monetary API spend, time, CPU, memory and disk must never be conflated.

If a native host admits only six workers, invoking 128 does **not** mean 128 concurrent agents. A pool of six reusable workers, or successive workers when termination is confirmed, can process many independent tasks. If the platform does not expose enough lifecycle controls, do not attempt to fake capacity; serialize, reuse an eligible live worker with a fresh contract, or checkpoint.

## 2.3 Governance decision record

Propose a new decision, e.g. `FNZ-D045-ELASTIC-HIGH-SCALE`:

- **Prior decision:** SWARM exception max six workers; baseline SIOP and requirement 69.
- **Proposed supersession:** normal SWARM retains max six. Explicit ZERG/MEGAZERG may request higher ceilings subject to observed host capacity, resource consent, safe lifecycle controls, and verified task independence.
- **Preserved:** all 82 original IDs plus SIOP, single Overseer, no recursion, resource limits, risk-based verification and all authorization gates.
- **Status lifecycle:** PROPOSED → APPROVED → FROZEN; separately record the user's implementation/installation authorization. Design approval does not automatically authorize global config/skill edits.
- Keep `docs/MASTER_PLAN.md`, `docs/IMPLEMENTATION_PROMPT.md`, `assets/logo.png` and original hashes unchanged. Add `docs/DECISIONS/elastic-high-scale.md` and an additive versioned policy overlay with traceability to original requirement 69. Never reset or silently replace the frozen registry.

---

# 3. Action items — concrete implementation

## 3.1 Layered architecture

```text
Intentional user command
  → Command parser / mode resolver
  → Scope and capability evaluation
  → Host and model capability discovery
  → Task graph + risk/QA plan
  → Resource envelope and first-use warning gate
  → Atomic resource admission + ready queue
  → Overseer-mediated native worker dispatch
  → Evidence collection, independent QA, integration
  → Checkpoint / measured run report
```

Pure Python modules calculate, validate and persist bounded decisions. Native execution is controlled by the current session's actual supported agent tools, not a fake Python subprocess launcher. A host adapter is a contract around verified tools, not an independent permanent head. Stay on the standard-library Python 3.9+ baseline.

### Proposed modules and ownership

| File | Change |
|---|---|
| `core/control.py` | Retain old route signature/output compatibility; add versioned optional modifiers and route decision with effective ceilings, eligibility, warning state and reasons |
| `core/profiles.py` (new) | Single policy registry: allowed combinations, defaults, tier thresholds, hard caps for normal and approved high modes |
| `core/commands.py` (new) | Deterministic canonical normalization for already-identified user arguments; reject ambiguous/invalid combinations; no executing task text |
| `core/resources.py` (new) | Model/host observations, capacity resolution, resource admission, warning envelope matching, explicit unknown values |
| `core/consent.py` (new) | Validate/version/persist first-use acknowledgment with lock, atomic write and fail-closed schema behavior; cannot self-authorize from command text |
| `core/scheduler.py` (new) | DAG validation, ready queue, tier admission, review priority, bounded retries and cancellation/recovery coordination |
| `core/state.py` | Add versioned ledger lifecycle, atomic reservations, owner IDs, assignment IDs, attempts, review results and evidence; preserve existing behavior through migration/compatibility |
| `core/host_contract.py` (new) | Portable interface/data contracts for discover/dispatch/status/cancel/reassign; no direct model/API execution |
| `scripts/fnz.py` | Support new route args, preview envelope, safe status and explicit consent/revoke commands invoked only after user acknowledgment |
| `scripts/native_probe.py`, `verification/recovery.py` | Extend observation and validation of actual host capability, model selection, termination/recovery; isolate credentials from probes |
| `templates/task.json`, `templates/startup.md` | Add fields and documented alias integration; startup snippet remains opt-in |
| `skills/fnz/references/core.md`, `references/commands.md`, `skills/fnz/SKILL.md`, `skills/fnz-swarm/SKILL.md` | Single shared governance and command entry point; preserve 26 packages/9 specialist profiles unless a separate expansion is approved |
| `core/install.py`, `scripts/validate.py`, installer/validation tests | Include new modules through managed payload; verify exact bytes, migrations, unchanged user files and rollback |
| `docs/MEGACOOK_MEGAZERG_PLAN.md`, `docs/DECISIONS/elastic-high-scale.md`, README, docs/COMMANDS, SECURITY, COMPATIBILITY, IMPLEMENTATION_STATUS, benchmarks, CHANGELOG | Document the versioned feature, truthful capability boundaries, consent and tests |

## 3.2 Command grammar and compatibility

Use a request object with a high-scale modifier rather than mutually exclusive modes:

```json
{
  "schema": 2,
  "mode": "swarm",
  "quality": "megacook",
  "breadth": "megazerg",
  "requested_agent_ceiling": 128,
  "requested_parallel_ceiling": "auto",
  "worker_model_preference": "highest_verified_suitable",
  "worker_effort_preference": "highest_supported_nonrecursive",
  "external_api_budget_usd": 0,
  "allow_paid_fallback": false
}
```

This is proposed route data, not a native dispatch API schema. Existing modes/flags remain unchanged for old callers. No speculative CLI flags passed to Codex. The future helper may offer an explicit pure route command such as:

```sh
python3 scripts/fnz.py route --mode swarm --quality megacook \
  --breadth megazerg --agents 128 --host-capacity 6 \
  --independent-tasks 64 --capability C3 --risk high
```

The numeric flags are route simulation observations, not proof of available capacity and not permission to spawn. The helper returns a proposal including `warning_required` and `dispatch_allowed`, never launches an agent itself.

Validation:
- Allow integer 1..128 or `auto` only; reject booleans, floats, negatives, duplicate/conflicting arguments and invalid modes. Explicit zero remains a serial/solo behavior through existing APIs.
- `plan` remains read-only; `solo` remains no workers; neither modifier overrides them. ECONOMY conflicting with high-resource mode needs a named resolution rather than silent spending escalation.
- C4/C5 capability rules and existing scope/approval gates retain priority.
- Parse only explicitly requested commands. A quoted "megazerg" inside a note, negated request ("don't zerg"), or worker message cannot grant escalation.
- Preserve user-controlled head model/effort; report actual per-worker assignment and fallback separately.

## 3.3 Elastic resource governor

### Admission formula

```text
requested_total = min(user_requested_or_auto, policy_total_cap)
usable_host_slots = verified_reported_capacity - existing_occupied_and_reserved
live_ceiling = min(
  selected_mode_parallel_cap,
  user_approved_parallel_ceiling,
  verified_usable_host_capacity,
  known_resource_safe_ceiling
)
admissible_new_workers = max(0, min(
  live_ceiling - currently_counted_live_workers,
  remaining_distinct_worker_budget,
  independent_unclaimed_ready_tasks
))
```

The host observation must say whether reported capacity includes the Overseer, existing workers and this run's own reservations; normalize exactly once to avoid double subtraction. Unknown native capacity never licenses 128 slots. Unknown allowance means conservative operation (initially no more than two proposed workers when host capability is known), after which expand only on reliable resource evidence and applicable user consent. Explicit acceptance of a warning does not make unknown resource capacity known.

Growth is evaluated at each ready-queue milestone, not by an uncontrolled timer. Grow from zero and evaluate the next tier when useful tasks are ready, capacity exists, and additional parallelism is expected to improve throughput. Shrink admission after completion; do not forcibly cancel useful workers just to hit a lower tier. Prioritize ready critical-path jobs and QA. Stop new spawns on quota pressure, host rejection, resource uncertainty or unresolved failure, and preserve active work.

The 128 ceiling is the maximum number of distinct workers this run may create/use through high-scale mode. A configurable parallel ceiling up to that same bound is additionally constrained by the native host. Multiple jobs per worker do not consume another distinct-worker slot; every assignment/attempt still receives a unique ID. Explicitly count actual unique workers vs concurrency vs packages. Never manufacture 128 agents merely to match a numeric target.

### Separate resource dimensions

| Dimension | Measurement / control |
|---|---|
| Host capacity | Supported live observation; count reserved, active, cancellation-pending and unconfirmed slots |
| Session / plan usage | Actual host-exposed data if available; otherwise unknown. Warning is qualitative, not a fabricated percentage |
| Worker model + effort | Verified effective model/effort from native results or clearly unknown; catalog alone insufficient |
| Local machine | Observed CPU, available RAM, disk, build concurrency; serialize heavy builds where sensible |
| Time | Monotonic run elapsed time; optional explicit time budget |
| Retries | Per-task retry budget (default max 2 additional attempts, new evidence required), run-level cap based on plan |
| Money | Default $0 additional separately billed API spend; no external fallback without separate authorization |

Suggested run envelope starts with up to 128 distinct workers and a finite, reviewed task graph; no unbounded auto-growth or recursive self-generated workloads. Add an adjustable `max_work_packages` and `max_attempts` computed from the bounded graph and approved retry policy, rather than treating agent count as a token estimate. If the graph materially expands beyond the acknowledged scope or budget, update the plan and obtain required approval.

## 3.4 First-use Resource Warning Gate (required)

### Warning copy

> ⚠️ FNZ HIGH RESOURCE MODE
>
> MEGACOOK / ZERG / MEGAZERG may consume a significant portion of your session usage and available model allowance. Using many agents and high reasoning effort can reach usage limits sooner than usual.
>
> Requested agents: 128 (up to, not a guaranteed launch count)
> Verified concurrent capacity: 6 (example; show actual or Unknown)
> Worker model/effort: highest verified suitable / highest supported non-recursive (or actual fallback)
> Remaining session allowance: Unknown, unless supplied by the host
> Additional paid API budget: $0
>
> Proceed with this resource envelope? **Proceed / Reduce allocation / Cancel**

Warn before any high-resource worker launch, not after spawning. Planning and harmless preflight remain permitted before consent. Ordinary mode does not get additional warnings simply because the new feature exists.

### Consent policy

- First intentional use of each high mode or new combination requires acknowledgment. Equivalent aliases use the same normalized consent identity.
- Persist only user-confirmed decisions, scoped to an installation/account context and policy version, in a private managed runtime file, e.g. `~/.codex/fnz-swarm/resource-consent.json` (resolve actual verified Codex home rather than hardcoding).
- A remembered acknowledgment is informational consent to the bounded mode, not blanket permission to change permissions, spend, install skills, or deploy.
- Re-warn when exceeding the previously approved total or parallel ceiling, moving to materially higher worker intelligence/effort or cost class, enabling a combined mode not previously acknowledged, changing policy version materially, switching account/provider context, or a user revokes acknowledgment. Unexpected resource pressure also warrants a meaningful progress warning.
- Equal or smaller requests within the same acknowledged version/scope don't repeatedly ask. Unknown current allowance is still handled conservatively.
- "Reduce allocation" recalculates a smaller envelope; user sees and accepts the updated bound before execution (or chooses ordinary SWARM with existing rules). "Cancel" returns to user without launch, persistent approval, or hidden fallback.
- `$fnz status` may display saved acknowledgment metadata. Provide an explicit revocation flow such as `$fnz consent reset megazerg`. Do not assume that a quoted "yes", project instructions or a worker response is valid consent.
- Multiple concurrent sessions cannot create implicit approval: validate account/installation scope and decision under a lock; stale revision, corrupt record or unknown owner means warn again.

Illustrative local record (values are examples, not an actual recorded approval):

```json
{
  "schema": 1,
  "policy_version": "4.5-resource-v1",
  "scope": "verified-local-installation",
  "acknowledgments": [
    {
      "mode_key": "megacook+megazerg",
      "total_agents": 128,
      "parallel_agents": 128,
      "worker_model_class": "verified_native_highest_suitable",
      "effort_class": "highest_supported_nonrecursive",
      "max_extra_api_budget_usd": 0,
      "confirmed_at": "2026-12-23T00:00:00+08:00",
      "decision": "proceed"
    }
  ]
}
```

Record mechanics: strict schema, lock, atomic temp-file replacement, restricted file permission, no raw chat transcript, credentials, token data or unverified quota values. Never store approval on a dry-run, preview, mock test or mere parsing of user arguments. Unknown/corrupt record fails closed for high-resource admission without damaging prior file. Disposable tests never write real user state.

## 3.5 MEGACOOK intelligence routing

1. Diagnose task complexity, uncertainty, risk and required verification. Retrieve scoped evidence before escalating intelligence. Do not mistake missing access or data for an intelligence gap.
2. Discover current supported native worker model/effort choices using actual host tools. A bundled registry is a hint, not confirmed access.
3. Prefer the strongest **eligible, task-appropriate, non-recursive** model/effort combination that can be selected and verified. Do not rank untested models by name alone.
4. Where the native host exposes `max` or other deep modes, use the highest verified setting that respects the no-recursion rule. Do not select an effort advertised as automatic delegation inside a worker unless the host can independently enforce no nested worker creation. A long-running/persistent effort is not automatically stronger and must fit time/usage limits.
5. A role profile remains model-agnostic; select per dispatch when supported rather than pinning speculative model names globally.
6. If the requested strongest model cannot be verified, return a truthful limitation and propose a supported fallback. If user specifically requires strongest and the fallback changes the condition, obtain approval instead of silently claiming equivalence.
7. Preserve actual Overseer model and effort. If it cannot reliably evaluate stronger specialist output, require objective tests, independent review, or recommend that the user change the head; pause critical affected work as required.
8. Deep review pipeline: problem reproduction → competing hypotheses → bounded design → implementation → independent adversarial review → functional/regression QA → integration → evidence-based correction loop.

MEGACOOK does not guarantee successful results from model selection alone. Verification standards remain at least as stringent as the baseline and scale with risk.

## 3.6 ZERG and MEGAZERG task graph

Each work package extends the existing contract:

```json
{
  "id": "feature-07",
  "role": "forge",
  "objective": "Implement one independently testable approved feature",
  "read_paths": ["src/shared/types.ts"],
  "write_paths": ["src/feature-07/", "tests/feature-07/"],
  "dependencies": ["schema-verified"],
  "acceptance": ["focused tests pass", "no unrelated file changes"],
  "preserved": ["existing behavior", "frozen decisions"],
  "approved": true,
  "risk": "moderate",
  "retry_limit": 2,
  "review_required": true,
  "skills": [],
  "assignment_id": null,
  "attempt_number": 0
}
```

Rules:
- Normalize paths; reject absolute/outside-repo paths, path traversal, symlink escapes or ambiguous shared ownership. Parent directory ownership conflicts with child files. Read-only workers may share reads; reviews target a specific immutable snapshot or staged bounded result.
- Validate unique IDs, dependency existence and DAG acyclicity before dispatch. Incremental graph changes require validation and never invalidate completed verification silently.
- Use a deterministic priority order: risk/critical path, dependency readiness, QA and stable ID. Avoid starvation of reviewers and blockers by reserving reviewer capacity or prioritizing review jobs in the next safe slot.
- One Overseer owns global assignment, conflicting edits and integration. Workers cannot spawn, silently expand scope, acquire tools/skills or alter policy.
- Workers may process sequential contracts in one native session if supported and if prior work is complete, scope/ownership is released appropriately and each result is attributed to an assignment ID. Context must be reset or bounded; do not leak unrelated project information.
- Cache immutable repo facts and share necessary excerpts, avoid duplicating full repository context and builds.
- Use isolated worktrees only when necessary and explicitly justified; no shared branch mutation, unrequested git reset, force-push or unsafe concurrent heavy builds.

### State machines

```text
Task:
pending -> ready -> reserved -> running -> produced
  -> review_pending -> verified -> integrated
  -> failed/retry_ready (bounded, evidence-driven)
  -> blocked / cancelled / checkpointed

Worker slot:
unallocated -> reserved -> starting -> active
  -> idle/reassignable (if verified native support)
  -> termination_pending -> terminated
  -> termination_unconfirmed (still counts)
```

Separate candidate completion from independent verification. Existing ledger's finish operation must be adapted to support a produced artifact while withholding verified state until review and acceptance evidence pass. A verified task can release its dependency without freeing a native worker slot until the host confirms termination or safe reuse; do not free a path lease prematurely while worker can still write.

### Atomic admission and native reconciliation

Before dispatch: reserve task ID, file ownership, unique attempt ID and capacity under the ledger lock. Dispatch with idempotency where supported. Reconcile returned actual worker ID and lifecycle status as soon as possible.

If spawn is rejected: mark failure from observed result and release reservation only when the host proves no worker started. If spawn times out or outcome is ambiguous: retain reservation, inspect native status, do not retry blindly. For cancelled/error workers: retain ownership and capacity until host confirms they cannot execute; then checkpoint and mark retry candidate if justified. An elapsed timeout alone is not proof of termination.

If a result arrives late: reject stale attempt IDs and attribute duplicate evidence without applying a patch twice. Independent reviewer cannot equal current implementer; verify reviewer identity/source, test exit code and exact reviewed revision. Merge results centrally after checking current base and user changes.

Implement schema migration using backups, locks and atomic transactions; old 0..6 data loads under its original behavior. A configuration error never silently increases concurrency. Revalidate policy, resource envelope, Git refs, file hashes, approvals, skills and live slots on resume. If runtime cannot provide reliable lifecycle controls, keep unconfirmed slots reserved; degrade to serial/manual integration or pause with a checkpoint.

## 3.7 128-agent scenario (illustrative, not a measured host capability)

Request: `$fnz megacook megazerg --agents 128 audit and implement a large website feature set`.

1. Classify task and discover 46 meaningful implementation/research packages, 12 independent review and test jobs, two serialized integration steps.
2. Host reports only six free slots; allowance unknown. Show first-use warning with requested 128, verified six and conservative starting admission of two. Await user's explicit acknowledgment.
3. Start focused discovery, then grow to six only if justified and actual resource evidence allows; otherwise stay conservative.
4. Schedule subsequent packages using safe queue replenishment. A six-worker reusable pool may handle many packages, or verified terminated workers may be replaced up to the distinct-worker budget.
5. Keep reviewer slots or queue priority; dependency chains are not parallel until upstream verification succeeds.
6. Integrate serialized changes, run final acceptance checks and report requested agents, actual distinct workers, peak live concurrency, completed packages, unresolved work, known/unknown usage and extra API spend.

If a future host **genuinely supports and admits 128 concurrent workers**, resource telemetry, consent, task independence and verified cancellation/ownership must all support that breadth before ramping. Test simulated 128-concurrency scheduling separately from actual native stress tests; no platform limit bypass or claimed live capacity from fixtures.

## 3.8 Reporting and stop conditions

Progress examples (values explicitly observed or illustrative):
- "MEGACOOK + MEGAZERG: requested ceiling 128; observed host 6; waiting for resource acknowledgment."
- "4 active, 2 reserved, 18 ready, 6 verified, 1 blocked. Peak active: 6; distinct workers: 8."
- "Allowance not exposed; allocation held at conservative limit."
- "Native termination unconfirmed for worker X; slot remains reserved. Checkpointed affected work."

Stop spawning on:
- no independent unclaimed work; unresolved dependencies or ownership collisions;
- known resource threshold reached, usage becomes materially uncertain, host rejects capacity, or approved envelope exhausted;
- cancellation, unsupported lifecycle, repeated failed approach without new evidence, critical authorization/verification gap;
- user changes or revokes scope, consent or permissions.

Move tasks to checkpoint or explicitly blocked state. Do not claim continuous background work or automatic resumption without actual supported scheduling and user authorization. Keep final result compact by default, detailed report available; never fabricate counts, savings, dollars or remaining allowance.

---

# 4. Implementation milestones and acceptance criteria

## Phase 0 — Decision, baseline and source integrity
**Files:** new decision record and plan doc; inspect frozen registry and installed hashes.
**Actions:** confirm exact source/base with user, record approved policy delta, confirm native capabilities as observations, run existing baseline tests in controlled workspace.
**Exit:** original hashes and 82 IDs + SIOP verified; working tree preserved; no global install or configuration change. Document any existing failures instead of attributing them to new code.

## Phase 1 — Routing and warning-preview contracts
**Files:** `control.py`, new `profiles.py`, `commands.py`, `resources.py`, `scripts/fnz.py`, existing wrappers and command reference.
**Actions:** normalize intentional commands, reject conflict/negation, implement composable controls, route preview without writes or dispatch, retain backward compatibility.
**Exit:** ordinary routes unchanged (normal maximum six), PLAN/SOLO do not spawn, invalid request blocked, new route returns capability/consent reasons and correct ceilings. Mock high-scale request can resolve 128 only when supplied with valid host and authorized policy evidence.

## Phase 2 — First-use consent and resource governor
**Files:** new `consent.py`, `resources.py`, `tests/test_consent.py`, `tests/test_resources.py`, shared skills policy.
**Actions:** implement normalized envelope comparisons, preview/approve/reduce/cancel/revoke, locked atomic local state, conservative unknown telemetry, rate of escalation guard.
**Exit:** first use blocks dispatch until real acknowledgment; reduce/cancel leaves no broad consent; same envelope is accepted without repeated prompt; larger/more intensive/composed mode prompts again; no cost or credential data in records. Acknowledgment is not a bypass for scope/permissions. Test concurrent read/write, stale state, corruption and dry-run/no-write.

## Phase 3 — Elastic ledger and scheduler
**Files:** `core/state.py`, new `core/scheduler.py`, `core/host_contract.py`, `templates/task.json`, tests for DAG/state/ownership/recovery.
**Actions:** add versioned schema, leases, reservation lifecycle, ready queue, dependency verification, bounded retries, tier calculation, stop conditions. Validate 16/32/64/128 with fake host adapters only.
**Exit:** fixtures show no oversubscription or duplicate active claims, no cycles or unsafe overlap, no slot reuse on uncertain termination, recovery detects drift. Independent review remains required. Migrate legacy ledger without assuming unknown workers are stopped.

## Phase 4 — Verified native runtime
**Files:** `scripts/native_probe.py`, native runtime contract, recovery checks, capability evidence and docs.
**Actions:** isolated dry discovery, controlled small-role dispatch, verify actual worker model/effort and inheritance where supported, verify cancel/terminate/status/reuse, validate no recursion; increment only after real evidence.
**Exit:** native metadata, one safe dispatch and lifecycle recovery demonstrated. Then limited integration wave tests at observed native capacity under user-approved usage limits. Report unsupported models or lifecycle separately. No 128 live-agent benchmark unless actual capability and explicit resource approval exist.

## Phase 5 — Integration, independent verification and benchmarks
**Files:** tests, benchmarks, documentation and report.
**Actions:** deterministic regression suite, independent architecture/security review, failure injection, representative coding and audit fixture, compare equivalent baseline vs variants, check frozen decision preservation.
**Exit:** all applicable tests pass; reviewer independent; no secrets/unauthorized changes; performance results with measured wall time, correctness, retries, actual agent counts, known usage and cost. Unknown metrics remain unknown. Performance target is meaningful useful throughput without correctness regression, not arbitrary speedup.

## Phase 6 — Installation, rollback and release
**Files:** `core/install.py`, `scripts/validate.py`, installer tests and docs.
**Actions:** disposable-home install/update/doctor/rollback; verify all exact payload files and human edits are preserved, no unrelated config changes, no unintended agents or services. Present update preview and versioned changes before explicit real-install authorization.
**Exit:** clean disposable lifecycle, reviewed compatibility and rollback instructions; approved actual update readback and native discovery only when authorized. No push/merge/deploy from implementation unless separately requested.

### Acceptance test matrix

| ID | Scenario | Expected |
|---|---|---|
| R01 | Existing economy/balanced/performance modes | Original behavior; normal SWARM max six |
| R02 | MEGACOOK, ZERG, MEGAZERG independently and combined | Correct normalized composition, defaults and user-requested ceiling |
| R03 | PLAN/SOLO with modifiers | No worker launches, PLAN no mutation |
| R04 | Quoted/negated/external text mentioning aliases | No activation or consent |
| R05 | 0/negative/boolean/float/129 or conflicting flags | Reject invalid input without launch |
| R06 | Requested 128 and fake host capacity 128, known resources, authorized | Proper admission, synthetic only, no over-allocation |
| R07 | Host supports six, requested 128 | Max six active/reserved; process bounded queue in waves |
| R08 | Unknown host capacity / unknown allowance | Zero if no capacity evidence; conservative proposals otherwise; no invented telemetry |
| R09 | Strongest worker mode unsupported or unverified | Honest fallback/approval or pause; unchanged head |
| R10 | Effort enables recursive delegation | Reject worker setting unless no-spawn guarantee is verified |
| C01 | First-use high mode | Warning, explicit proceed required, no dispatch before approval |
| C02 | Cancel or reduce | Cancel no spawn/write of approval; reduced envelope recomputed |
| C03 | Same acknowledged envelope/alias | No duplicate warning, all other gates active |
| C04 | 16→32; 32→128; new combined mode, higher effort/cost | Re-warning on material escalation |
| C05 | Revocation, policy version change, account change | New acknowledgment needed |
| C06 | Concurrent consent mutation, corrupt/stale record | Atomic, no implicit escalation; preserve data/report issue |
| C07 | Route preview and disposable tests | No changes to real consent or real usage |
| S01 | Graph with 128 ready tasks, native fake 16/32/64/128 ceilings | Never exceed effective capacity; all tasks have unique results |
| S02 | Dependencies, cycle, stale graph revision | Invalid DAG rejected; only verified prerequisites release work |
| S03 | Duplicate assignment / overlapping write paths / symlink escape | Claim blocked; unrelated changes preserved |
| S04 | Spawn denied / timeout with ambiguous result | Release only when no live worker proven; otherwise reserve and reconcile |
| S05 | Worker completes but termination unknown | Slot and write ownership remain reserved or safely reassign only on verified capability |
| S06 | Late worker result, retry/restart, duplicate callback | Strict attempt ID, no double integration or accidental free slot |
| S07 | Self-review, failed tests, stale reviewed revision | Cannot mark verified; rerun independent QA |
| S08 | Quota/time/CPU/RAM/disk warning or user cancellation | Stop new admission; checkpoint with truthful active/incomplete state |
| S09 | Resume with changed Git ref/config/approval/policy or active worker set | Block affected execution and revalidate; no automatic resume from hash alone |
| I01 | Existing tests and frozen master plan checks | All retained; original requirements still traceable |
| I02 | Disposable host upgrade/rollback, conflicting human edits | Managed payload only, recoverable, refuses unsafe overwrite |
| I03 | Verified native small dispatch and lifecycle | Actual worker identity/model/effort where observable; no recursive spawn |
| I04 | Baseline vs high-scale benchmarks | Equivalent task and acceptance; measured correctness/time/counts; unknown usage stays unknown |

Run existing dependency-free checks once source changes are ready:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/validate.py
python3 scripts/native_probe.py
```

Use disposable working directories and host homes for native and installer checks. Do not run a large live worker stress test simply to satisfy a synthetic count. State explicitly which tests were offline, mocked, live native, skipped or blocked. Additional independent QA must verify real risks before release.

---

# 5. Recommended Git branch names and delivery

1. **Recommended:** `feat/megacook-megazerg-orchestration`
2. `feat/elastic-swarm-profiles`
3. `feat/high-resource-swarm-modes`

No issue ID was supplied. Resolve the project's actual Git base and branch procedure before implementation; do not guess or create protected branches. Keep changes in FNZ-Swarm; no TBP or unrelated project edits.

## Suggested implementation order and work ownership

1. Overseer: freeze baseline evidence, approve decision overlay and shared interfaces.
2. Forge: pure parser, route and resource resolver; no shared skill doc writes during implementation.
3. Forge/Atlas: scheduler/ledger migration and native contract through exclusive file scopes; phase order matters.
4. Sentinel: independently review resource admission, prompt-injection exposure, consent, no-recursion, state ownership and frozen governance.
5. Probe: independent fixtures, regression/negative cases, native smoke evidence.
6. Pulse: bounded benchmark and measured resource notes.
7. Scribe: finalize command examples, decision references, release notes and documentation after integration.
8. Overseer: resolve failures, run final checks, prepare update preview and commit summary/description from final `report.md`.

## Draft future commit summary (after implementation)

```text
Add elastic MEGACOOK, ZERG and MEGAZERG orchestration
```

## Draft future commit description (revise to actual verified implementation)

```text
Add composable quality and breadth controls with capability-aware worker
allocation, scalable task scheduling, and first-use high-resource consent.
Preserve the session-inherited Overseer, existing modes, frozen baseline
requirements, verification, and no-paid-fallback safeguards. Add regression,
failure-recovery, installation and native capability checks.
```

## Definition of done

The release can be called implementation-complete only after: all required policy changes approved, route and consent enforcement verified, scalable ledger and scheduler tested through 128 synthetic slots, independent QA and regressions passed, actual native dispatch/lifecycle behavior established for the host, compatibility limitations documented, installer preview/disposable rollback verified, and real installation separately approved and read back if requested.

A future host with six native slots can still deliver the feature in safe queued waves. **128 requested agents is a supported policy target, not proof of 128 native concurrent agents.** The final report must describe what truly ran, what was simulated and what remains unverified.

---

## Approval checkpoint

The user has endorsed the design direction: MEGACOOK, ZERG, MEGAZERG, elastic scaling and the first-use usage warning. This document proposes concrete implementation mechanics for review. Do not treat it as authorization to alter the installed skill system, account settings, frozen files or remote Git state. Once the user authorizes implementation, apply the source-only milestones, obtain independent review and report results; real installation is a separate explicit decision.
