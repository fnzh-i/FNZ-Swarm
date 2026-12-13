# Commands

These are skill arguments, not additions to the native slash parser.

| Operation | Behavior |
|---|---|
| auto | Lightweight assessment, direct path first |
| solo | Zero workers; checkpoint if required independent QA unavailable |
| delegate | 1–2 useful bounded specialists, within observed host limits |
| deep | Depth and deterministic evidence; 0–2 useful workers |
| swarm | Justified independent work; notify before >2; never exceed min(host,6) |
| project | Milestones, dependencies, ownership and checkpoints |
| plan | Read-only; no implementation, installation or checkpoint writes |
| audit | Independent inspection with evidence; do not repair without scope |
| debug | Reproduce, diagnose, bound retries, verify fix and regressions |
| economy | Set ECONOMY allocation without changing selected head |
| profile | economy, balanced, performance, auto; auto starts conservative |
| status | Read known ledger/checkpoint; distinguish unknown usage/termination |
| resume | User-requested only; helper checks file hashes, then revalidate Git refs, settings, skills, permissions and approvals; never resume solely on hashes |
| help | Show relevant command conventions and current limitations |

Specialist entries: scout research; forge backend; pixel UI; ghost debugging;
sentinel security/architecture; probe QA; scribe documentation; atlas builds;
pulse profiling. A role request can be executed directly; it does not itself
justify spawning. Native profiles are `fnz-<role>`, selected through supported
host tools only. No pinned or speculative model override in the profiles.

capability: `check`, `recommend`, `explain`, `compare`, `history`, `strict`,
`advisory`. Compare verified metadata/evidence only; history is observed task
history, not invented ratings. Strict pauses unresolved consequential gaps;
advisory permits bounded noncritical work with stricter checks, never C5 bypass.

skill: `find`, `search`, `recommend`, `evaluate`, `inspect`, `audit`, `install`,
`create`, `compose`, `optimize`, `test`, `benchmark`, `learn`, `update`, `rollback`,
`list`, `history`, `disable`, `remove`. Read [skill lifecycle](skills.md).

brain: `recall`, `search`, `context`, `learn`, `sync`, `audit`, `status`, `enable`,
`disable`. Read [memory](memory.md). No enabled real write adapter yet; learning
and sync remain proposals/pending. Do not pretend a proposed action executed.

ext: `list`, `status`, `enable`, `disable`, `doctor`. Check
`registries/extensions.json` in the source distribution. Only read-only memory
retrieval is currently implemented. Enable/disable is explicit caller config;
unsupported install/update/rollback operations remain pending, not simulated.

Capability and meta-skill operations are Overseer procedures, not separate
agents. Where a deterministic operation is absent, follow the documented
procedure with native tools if authorized; otherwise explain the pending gate.
