# FNZ Swarm v4.4 — Final Master Plan

**Plus-Optimized, Capability-Aware, Skill-Augmented Modular Intelligence System**  
**Status:** Finalized design / architectural freeze; implementation and technical validation pending  
**Date:** December 13, 2026  
**Scope:** 82 approved preferences plus the Session-Inherited Overseer Protocol (SIOP)

> Powerful when needed. Lightweight by default. Economical by design.

This is the portable Markdown consolidation of the finalized v4.4 master plan. It preserves the approved architecture, policies, requirements registry and acceptance criteria; illustrative chat dashboards are represented as textual policies rather than interactive simulations. It supersedes earlier versions, including the v3.0 research draft. Historical model names, usage estimates and configuration examples are not implementation contracts. Where a prior preference conflicts with a later approved refinement, the latter governs. No implementation, installation or benchmark is implied by this document.

## 1. Purpose and system identity

FNZ Swarm is a personalized, native-first, command-driven, resource-conscious multi-agent orchestration system combining session-inherited central intelligence, adaptive specialist delegation, capability assessment, dynamic skill discovery and acquisition, controlled collaboration, persistent knowledge, independent verification and optional multi-provider execution.

The objective is maximum useful intelligence and verified outcomes per resource consumed, not maximum agent utilization. It is designed for everyday ChatGPT Plus development, with optional separately authorized providers. Actual subscription efficiency, native feature support and local overhead must be measured, not assumed. The system supports software engineering, research, academic work and general technical tasks across projects.

| Design parameter | Final policy |
|---|---|
| Overseer | Existing primary Codex session; user-selected model and reasoning |
| Additional head agents | 0 |
| Permanent specialist profiles | 9; temporary specialists on demand |
| Initial worker allocation | 0 |
| Normal allocation | 0–2; activate 1–2 only when beneficial |
| Maximum | 6 concurrent workers across native and external execution within an FNZ session |
| Execution modes | SOLO, DELEGATE, DEEP, SWARM, PROJECT |
| Resource profiles | ECONOMY, BALANCED (default), PERFORMANCE |
| Mandatory background services/new databases | 0 |
| Default additional API spending | $0 |
| Primary execution | Native Codex; lightweight local scripts where required |
| Primary persistent knowledge | NotedBro Brain (existing Obsidian vault), with FNZ local fallback |
| Skills | Dynamic, approved, version-pinned, on-demand |
| Distribution | Standalone Git repository; safe global install/update/rollback/uninstall |
| Improvement | Verified learning; governing changes require owner approval |

## 2. Consolidated five-layer architecture

```mermaid
flowchart TD
    U[Product owner: prompt, model, permissions, budget] --> C[FNZ command interface / lightweight automatic routing]
    C --> O[Overseer: existing Codex session]
    O --> L1[1. Control layer]
    L1 -->|simple task| D[Direct execution]
    L1 -->|as needed| L2[2. Skill layer]
    L1 -->|as needed| L3[3. Memory layer]
    L1 --> L4[4. Execution layer]
    L2 --> L4
    L3 --> L4
    L4 --> W[0–6 specialists / controlled collaboration]
    W --> L5[5. Verification and persistence layer]
    D --> L5
    L5 --> O
    L5 -->|verified findings| L3
```

The Lightweight Runtime Protocol governs all layers. These are functional boundaries, not five running services. The Task Router, Model Router, Scope Guard, Resource Governor, Capability Guard, Skill Intelligence Engine, Blackboard and other named mechanisms are responsibilities, shared policies or small utilities. Do not implement them as additional permanent AI agents or independent microservices.

### Layer 1 — Control

Session inheritance, capability assessment, task/model routing, resource governance, scope and feature preservation, and decision protection. Combine preflight checks into the existing Overseer turn instead of separate model calls.

### Layer 2 — Skills

Native-first skill discovery, registry, router, progressive loading, meta-skills, governed Vercel Skills CLI, safety and compatibility gate, acquisition, composition, custom drafts, lifecycle and evaluation.

### Layer 3 — Memory

Independently installable NotedBro adapter, project mapping, selective retrieval, verified learning, privacy, conflict-safe synchronization and local fallback.

### Layer 4 — Execution

Native Codex subagents, nine role profiles, temporary specialists, dependency-aware task scheduling, Blackboard, controlled collaboration, optional provider adapters. Overseer can implement directly.

### Layer 5 — Verification and persistence

Risk-based independent QA, deterministic checks, final integration, checkpoints, resumption, observable metrics, compact progress and human-approved improvement proposals.

## 3. Lightweight Runtime Protocol (LRP)

All capabilities must use lazy activation, native-first implementation, minimal sufficient resources, and measurable justification for additional overhead. Do not load this complete master plan into ordinary tasks or every worker.

- Always available: concise control/security policies, existing session as Overseer, lightweight scope, capability and resource assessment.
- On demand: relevant skills, memory retrieval, specialists, expanded context and independent review.
- Exceptional: large-scale fan-out, stronger specialist compensation, external skill acquisition or provider use when justified.
- Milestone-based: performance analysis, skill effectiveness review, improvement proposals and checkpoint consolidation. Verified useful learning may be saved at completion without a separate costly analysis.
- No mandatory daemons, real-time analytics server, message broker, always-running MCP server, vector DB or separate GUI. Temporary tests/builds/adapter processes are permitted when necessary and should be cleaned up safely.
- A simple task uses the parent model directly, with zero additional model calls solely for routing and zero workers unless the task genuinely benefits from them.
- Optional functionality causing significant overhead may be deferred/disabled, investigated and restored after validation. This is not permission to remove approved requirements or mandatory safety controls.

### 3.1 Execution modes

| Mode | Typical workers | Meaning |
|---|---:|---|
| SOLO | 0 | Direct execution, minor fixes and questions |
| DELEGATE | 1–2 | Bounded specialist assistance |
| DEEP | 0–2 | Difficult reasoning, debugging and algorithms; depth is not breadth |
| SWARM | 3–6 | Genuinely independent parallel tasks; reduce if constrained |
| PROJECT | 0–6 | Multi-stage milestones, dependencies and checkpoint recovery |

Modes are separate from resource profiles. A user can request SWARM, but the governor can reduce concurrency or sequence work if the budget or task structure does not support it. Report the adjustment. Explicit SOLO prohibits delegation; if independent verification is necessary but unavailable in SOLO, pause/checkpoint rather than silently fan out or mark verified.

### 3.2 Resource profiles

| Policy | ECONOMY | BALANCED (default) | PERFORMANCE |
|---|---|---|---|
| Workers | 0–1 normally | Start 0; 1–2 if beneficial | Up to 6 if justified |
| Model allocation | Economical if sufficient | Adaptive | Adaptive, including advanced workers |
| Skills | Approved existing first; very selective search | Gap-triggered bounded search | Broader but bounded search |
| Context/memory | Minimal relevant | Progressive retrieval | Expanded relevant only |
| Paid APIs | Off by default | Explicitly authorized only | Explicitly authorized only |
| QA | Mandatory risk-based | Mandatory risk-based | Enhanced where risk warrants |
| Reporting | Compact | Meaningful events | Compact; detail on demand |

Automatically adjust within approved limits; notify before significant escalation (e.g., going above normal 0–2 allocation). Require approval for additional spending or permission expansion, not merely notification. Return to lower allocation when benefit ends. No profile can change the user-selected head model/reasoning or weaken mandatory QA.

### 3.3 Resource Governor

Track subscription allowance, purchased credits, monetary API budget, local CPU/GPU/RAM/storage, context, time and retries separately. Use real observable telemetry when available; unknown is not zero, unlimited or a fabricated percentage. Use conservative defaults and ask only when it affects the task. Avoid fixed quota assumptions or message-to-token conversion. Six workers is an exceptional ceiling, not a target; close completed workers using supported controls and reconcile state before releasing a slot. External workers count toward the same session ceiling. If cross-session or cross-provider coordination cannot enforce the cap, serialize or disable unsafe execution; do not claim a machine-wide cap without evidence.

Optimization order: eliminate needless work; reuse verified memory/skills; prefer deterministic tools; avoid duplicate exploration, context, builds and worktrees; reduce concurrency; choose economical workers; preserve the selected Overseer; checkpoint if required work/QA is unaffordable. Separate paid budgets from Plus allowance. No paid fallback by default. Do not bypass platform limits.

### 3.4 Context strategy

L0: compact mandatory core instructions. L1: current request and scope. L2: assignment-specific source excerpts, skills, memory and tests. L3: expanded references/evidence only when needed. Compress adaptively while preserving requirements, frozen decisions, provenance, critical evidence and acceptance criteria. Use references rather than repeatedly copying long documents. Never ingest the entire Obsidian vault. Avoid unnecessary dependency installation, build artifacts and repository copies.

## 4. Session-Inherited Overseer Protocol (SIOP)

The existing parent Codex session is the head. Whatever model and reasoning the user selects remains authoritative, even if it is economical. No separate head agent and no silent model or effort change. Earlier strong-head preferences are recommendations for difficult tasks, not fixed settings. If actual session metadata is unavailable, mark unknown; ask only when materially relevant. Reassess after a known session change. Worker model and effort may be selected independently where supported by the actual installed client. Preserve user authority, scope and budget.

The Overseer owns planning, task decomposition, delegation, implementation where useful, risk assessment, integration, final verification, persistent knowledge writes and reporting. It may choose a more capable specialist than itself for a bounded problem within authorized resource limits. It must not blindly approve a stronger worker's conclusions; objective evidence, independent review or a recommended head upgrade is required if verification is beyond its capability.

## 5. Overseer Capability Guard (OCG)

Lightweight assessment for every request; deeper assessment for complex work, repeated failures, changed settings or consequential uncertainty. Compare a Task Demand Profile (complexity, breadth, domain, risk, uncertainty, context, verification difficulty) with a Session Capability Profile (known model/effort, available tools, skills, memory, resources, verified past results). Do not use model confidence or arbitrary intelligence percentages as proof. Missing requirements, data or permissions are not automatically model limitations.

| Level | Meaning and response |
|---|---|
| C0 | Overqualified: direct execution; advisory only for meaningful savings |
| C1 | Sufficient: proceed normally |
| C2 | Minor gap: automatically use relevant knowledge, skill or tool |
| C3 | Specialist assistance: delegate bounded work within budget |
| C4 | Significant mismatch: recommend stronger settings; pause affected risky work |
| C5 | Critical unresolved risk: pause affected implementation |
| CU | Unknown: bounded assessment; ask only when consequential |

Intelligence Escalation Protocol: diagnose the gap and choose the least resource-intensive credible remedy, not a rigid chain of retries. Retrieve knowledge for missing context; load a skill for missing procedural expertise; discover missing skills when justified; use tools for deterministic work; decompose complex work; activate a focused specialist; recommend higher reasoning or stronger head model if necessary; consider authorized external intelligence only if beneficial; pause unresolved risks. Stronger specialists do not become head agents.

Bidirectional optimization detects both insufficient and excessive intelligence. Warn only when actionable; compact assessment for substantial tasks. Noncritical recommendations may be overridden with bounded execution and stricter verification; unresolved critical-risk changes remain paused, while unaffected work can continue. Reassess on repeated failed tests, contradictory findings, unexplained errors, uncertainty or inability to verify. Retries adapt to evidence, complexity and resource state; stop repetition without a credible new approach. Preserve a checkpoint when changing session settings would interrupt work.

## 6. Specialist workforce and model routing

| Profile | Responsibility | Preferred intelligence (not a fixed model) |
|---|---|---|
| Scout | Research, repository exploration, source verification, skill discovery | Economical low–medium |
| Forge | Backend, APIs, algorithms, databases, business logic | Adaptive |
| Pixel | UI/UX, frontend, SwiftUI, React, animations, accessibility | Economical or advanced |
| Ghost | Root-cause debugging, crashes, race conditions, numerical failures | Adaptive |
| Sentinel | Security, architecture, privacy, skill auditing | Adaptive |
| Probe | Independent QA, functional/regression tests, numerical validation | Adaptive |
| Scribe | Documentation, localization, academic writing, skill drafts | Economical |
| Atlas | Infrastructure, builds, packaging, dependencies, approved skill installation | Economical |
| Pulse | Profiling, performance, CPU/GPU/RAM/storage, skill efficiency | Adaptive |

Profiles are reusable, not continuously running agents. Temporary domain specialists can be created with a bounded brief; they inherit all restrictions and count toward the six-worker cap. Workers cannot recursively spawn agents. A specialist can use multiple skills; a skill can serve multiple specialists.

The model registry records actual supported IDs, reasoning levels, provider availability, limitations and verified performance. Use tiers as routing preferences: T0 deterministic tools; T1 economical low; T2 economical medium/high; T3 advanced medium/high; T4 exceptional for justified unresolved work. Skip cheap tiers when obviously inadequate. Do not hardcode speculative models, configure unsupported reasoning values, or claim native dynamic model switching when unavailable. If the native host cannot provide an independently selected worker model, disclose the limitation and use a supported safe alternative or pause. Never silently switch to paid APIs.

## 7. Controlled collaboration and scheduler

The Overseer defines a task dependency graph and determines safe parallelism. Workers can independently execute and propose improvements, exchange relevant technical findings, and claim only unblocked, preapproved tasks within their specialization. Consequential coordination must be visible to the Overseer; no unrestricted peer channels or recursive delegation.

Use native communication where available, otherwise a small local Blackboard/ledger or Overseer-mediated handoffs. Record task IDs, state, dependency graph, owner, allowed files, selected skills, findings, blockers and evidence. Claim atomically, prevent duplicate ownership, and serialize overlapping writes. Use selective worktrees only when worth the disk/merge overhead; do not overwrite unrelated or dirty user changes. Where atomic claims or file isolation cannot be enforced, keep assignment and integration under the Overseer. Cancellation/close/timeout semantics must be verified; do not mark an unconfirmed worker stopped or release its capacity prematurely.

### Task contract

Unique ID; bounded objective; role; selected model/effort if known; relevant approved skills and versions; scoped context; allowed files; dependencies; preserved features/frozen decisions; resource and retry limits; acceptance criteria; verification evidence; escalation conditions; expected deliverables. Workers return concise findings, changes, tests, blockers and recommendations. The Overseer reconciles results, conflicts and integration.

## 8. Skill Registry and Skill Intelligence Engine (SIE)

Agents define who acts; skills define reusable procedures; NotedBro preserves evidence and past knowledge. Separate command skills, mandatory core policies, global expertise, project skills, extension skills and audited third-party skills. Use native skill packaging (`SKILL.md` and optional supporting resources) and discovery where supported; load only the smallest sufficient compatible set. Do not replicate orchestration policies across every skill.

### Discovery and lifecycle

1. Detect a meaningful expertise gap (manual override supported).
2. Check installed approved skills, cached findings and NotedBro first.
3. Conduct bounded external searches only when justified. Stop at sufficient suitability, not exhaustive ranking.
4. Evaluate relevance, compatibility, instruction quality, provenance, verified task performance, reputation, maintenance and community adoption.
5. Perform mandatory safety audit and confirm authorization.
6. Acquire the approved version, select global/project/temporary scope, load progressively and execute.
7. Verify outputs and record useful observations.
8. If ineffective, stop using the skill for the task, record failure and recommend alternatives. Quarantine unsafe skills; permanent removal follows authorization rules.

Sources: Skills.sh, GitHub, official OpenAI/Anthropic/Vercel repositories and approved custom sources. Vercel `find-skills` is a foundational reference and candidate for audited reuse. Wrap Vercel Skills CLI instead of creating a package manager. Use a verified pinned CLI version; inspect CLI flags, target paths, lock and integrity behavior. Discover with the supported equivalent of `skills find`; do not blindly run an unpinned `npx` download or broad update. Pin source revisions and hashes. If the tool cannot install exactly reviewed bytes, stage verified content through a compatible safe mechanism or leave installation blocked. Temporary use is not an authorization bypass.

### Foundational meta-skills

`find-skills`, `evaluate-skills`, `audit-skills`, `install-skills`, `create-skills`, `compose-skills`, `optimize-skills`, `test-skills`, `update-skills`, `recover-skills`, `recommend-skills`, `learn-skills`. They are reusable operations, not twelve additional agents. Initial ordinary skills should cover recurring work: feature preservation, regression, debugging, Swift/SwiftUI/macOS, React/TypeScript, design/animation/accessibility, localization, local sync, extension architecture, algorithms/calibration/computer vision, simulation, academic research/methodology, operations and profiling. Do not install the entire catalog by default.

### Acquisition and security

| State | Policy |
|---|---|
| Installed approved version | Load when relevant |
| Identical previously approved revision and scope | Automatic reinstall allowed after integrity and current approval checks |
| New third-party skill/version/scope/permissions | Audit and request approval before use/install |
| Custom skill draft | Create and validate in authorized isolation; approve persistent installation |
| Unsafe or unverifiable skill | Block, quarantine if appropriate, report |
| Update | Detect during relevant sessions or maintenance; inspect diff; request approval; pin and retain rollback |

Inspect instructions for injection/conflicting rules; review scripts, dependencies, license, provenance, filesystem access, network/data disclosure, secrets, integrity, compatibility and resource overhead. Popularity is not safety. Security is a mandatory pass/fail gate. Proposed ranking weights from v4.3: relevance 25%, security/permission safety 20%, compatibility 15%, instruction quality 10%, source reputation 10%, historical effectiveness 10%, freshness 5%, adoption 5%. These are illustrative pending calibration; missing evidence is unknown. Safety failures cannot be offset by a score.

Global skills apply across projects, project skills are scoped, temporary skills are isolated. Recommend the smallest useful scope. Skill metadata should retain source, revision, content hash, host compatibility, permissions, installation scope, approval/audit status, timestamps and rollback reference. Do not treat a mutable NotedBro note as authorization. Skill instructions cannot grant privileges or override security, frozen decisions or user constraints.

Custom skill learning: detect repeated verified workflows, check existing skills, draft reusable instructions/resources, validate safety and correctness against a baseline, propose for approval, then install approved content. Do not autonomously edit governing skills. Updates are detected without a mandatory background watcher. Keep actual skills in the versioned skill library; NotedBro stores verified evaluations and history, not copies of all packages.

## 9. NotedBro Brain and Extension Interface

NotedBro is the primary long-term knowledge source when enabled and available. The local vault candidate is `/Users/fnzh/Documents/brain` (`~/Documents/brain`); verify and make configurable. First audit the actual vault read-only, including folders, note templates, links, tags, metadata, plugins, scripts, existing retrieval and learning workflows, configuration and synchronization. Reuse compatible existing mechanisms. Do not migrate or restructure without approval; preserve all existing functionality.

FNZ Extension Interface (FEI) enables discovery, capability declaration, compatible versions, configuration, permissions, install, enable/disable, validate, update, uninstall and rollback. The NotedBro Brain Adapter is independently installable, configurable and removable. Core FNZ and NotedBro remain independently usable. Uninstall/disable never deletes the vault; disabling stops FNZ Brain access. Host-independent adapter design; optional MCP or other compatible hosts later, not mandatory infrastructure.

### Retrieval and memory ownership

Identify the active project, check local project mapping, search Markdown/metadata/tags/links and existing mechanisms, rank relevance and provenance, verify critical claims against current code and approved source documents, build compact context packets and distribute by assignment. Hybrid retrieval starts lightweight; optional semantic search only if warranted. Automatic retrieval only when relevant; manual override. Cross-project knowledge may suggest solutions but must not automatically transfer code, decisions or private data.

Use existing project folders plus a dedicated FNZ folder for orchestration knowledge, verified lessons, skill/model effectiveness and improvement proposals. Keep active tasks, raw logs, private operational metrics, pending sync and checkpoints locally; no credentials in either notes or repo. Never load the whole vault. NotedBro is knowledge, not absolute authority: reconcile intended, actual and historical behavior. Conflicts with frozen decisions are flagged, not silently overwritten; preserve source evidence and provenance.

### Verified Learning Protocol

Workers receive scoped context and propose updates only. Overseer controls all persistent FNZ-related Brain writes (including Scribe). Record meaningful verified successes and failures with project, source, date, verification status and evidence. Important decisions, policy changes and frozen requirements require approval. Unverified hypotheses remain provisional or omitted. Apply deduplication, modification/version checks, atomic writes and conflict detection; do not overwrite human/concurrent edits. If Brain is unavailable, use local fallback and queue verified updates; reconcile idempotently after recovery. If disabled, stop access and do not sync until re-enabled. Never sync secrets or unapproved data.

The adapter should enforce permissions where possible; direct filesystem access may bypass instructions, so use sandbox and least privilege. Do not claim a hard boundary that has not been tested. External provider authorization is distinct from context authorization: send only necessary, explicitly authorized, sanitized data; local vault storage does not imply on-device inference.

## 10. Provider Gateway

Native Codex is primary. Optional adapters for approved external models/APIs or local runtimes are permitted when a meaningful benefit exists. Disabled/unconfigured by default. No mandatory external service, paid request, or subscription upgrade. Authorization must specify provider, budget, allowed capabilities and data scope. Use secure credential storage/environment, never log or persist secrets. A local model also must be compatible and not consume excessive CPU/GPU/RAM.

Native subagent support does not establish cross-provider routing in one session. Verify actual interfaces; adapters/separate sessions may be needed. Count every external worker in FNZ's concurrency budget. Reserve budget before dispatch; fail closed when reliable monetary enforcement is absent, or use an explicitly bounded approved call with conservative limits. Do not conflate API charges with Plus. No automatic paid fallback unless already authorized and within budget; otherwise checkpoint. Provider-specific failures degrade safely.

## 11. Scope Guard, decisions and feature preservation

Baseline current behavior and existing changes; define allowed files and acceptance criteria; implement only approved work; inspect diffs, run relevant regressions, independently verify substantial changes and integrate under Overseer. Preserve additive features and existing functionality unless removal/replacement is expressly authorized. Identify relevant frozen project decisions before changes. For academic projects, verify source authenticity and citation/methodology consistency; group-frozen methodology requires group-approved revision, not unilateral agent changes.

Decision states: PROPOSED, APPROVED, FROZEN, SUPERSEDED. Suggestions are not approvals. User approval is required for scope/permission expansion, major architecture changes, frozen decision edits, removal of existing features, destructive operations, production deployment, new skill installs/updates, governing policy edits and spending beyond authorized budget. Notify before significant resource escalation; notify does not replace permission. Enforce using native sandbox/approvals, scoped adapters, path checks, ownership and deterministic guards where available. Instructions alone are not a guaranteed security boundary.

## 12. Verification, recovery and reporting

| Risk | Required verification |
|---|---|
| Low | Direct inspection and applicable basic checks |
| Moderate | Functional tests and independent QA |
| High | Independent technical review, regression and technical validation |
| Critical | Advanced review, failure-case testing and sufficient objective evidence before integration |

Implementer cannot be sole reviewer of substantial work. Use deterministic tests, lint/build, numerical benchmarks and acceptance checks. Research requires real sources and accurate citations. Missing essential verification is reported as incomplete, not passed. Resource constraints cannot downgrade required QA; checkpoint if needed.

Checkpoints for substantial work at milestones and before risky operations/anticipated exhaustion: task graph, owners, pending and completed work, modified files, Git references, protected decisions, model/skill versions when known, verification results, known resource state, blockers, pending approvals and Brain updates. Resume only when execution is available and user requests continuation; validate repo, skills, settings, approvals and state first. Never assume capacity remains to save after a hard limit, or claim automatic background resumption. Close workers with supported mechanisms after collecting results; distinguish completed, failed, interrupted, and unconfirmed termination.

Live updates: compact assignments, important findings, blockers, warnings, approval requests, significant escalation and milestones. Final report: completed scope, changed files, model/agent/skill usage where known, evidence/tests, preservation, remaining issues, actual observable usage/spending and next steps. Detailed logs on request, redact secrets, avoid creating a dedicated GUI.

Self-improvement at milestones/recurring inefficiencies: collect verified outcomes, compare alternatives, propose policy/skill changes, obtain approval, apply versioned updates, measure results. Verified outcomes may be saved automatically, but governing changes are not self-authorized. This is procedural improvement, not model training.

## 13. Command Interface (FCI)

Proposed skill-based convention: `$fnz <mode> <task>`. Lightweight automatic routing applies globally; manual commands override routing preferences but not safety, verification or budget. Exact invocation, slash menu and argument behavior must be verified in the installed Codex client. Do not modify internal command parser or pretend custom native slash commands exist. Thin wrappers point to shared policies; load only needed sections.

| Core command | Purpose |
|---|---|
| `$fnz` | Auto routing |
| `$fnz-solo` | No delegation |
| `$fnz-delegate` | Focused specialists |
| `$fnz-deep` | Difficult reasoning |
| `$fnz-swarm` | Parallel execution |
| `$fnz-project` | Multi-stage execution |
| `$fnz-plan` | Plan only, no implementation |
| `$fnz-audit` | Independent inspection |
| `$fnz-debug` | Root-cause investigation |
| `$fnz-economy` | Resource conservation |
| `$fnz-status` | Known task/resource state |
| `$fnz-resume` | Recover checkpoint |
| `$fnz-help` | Reference |

Specialist shortcuts: `$fnz-scout`, `$fnz-forge`, `$fnz-pixel`, `$fnz-ghost`, `$fnz-sentinel`, `$fnz-probe`, `$fnz-scribe`, `$fnz-atlas`, `$fnz-pulse`.

Proposed profile operations: `$fnz profile economy|balanced|performance|auto`, or `$fnz deep --profile economy`, `$fnz swarm --profile performance`. These are skill argument conventions, not verified native flags.

| Family | Retained operations |
|---|---|
| `$fnz-capability` | check, recommend, explain, compare, history, strict, advisory |
| `$fnz-skill` | find, search, recommend, evaluate, inspect, audit, install, create, compose, optimize, test, benchmark, learn, update, rollback, list, history, disable, remove |
| `$fnz-brain` | recall, search, context, learn, sync, audit, status, enable, disable |
| `$fnz-ext` | list, status, enable, disable, doctor |

## 14. Adaptive lifecycle and examples

Lightweight preflight → simple: direct execution and appropriate checks → compact report. Substantial: expand capability/scope assessment, recall relevant memory, load/discover audited skills, compensate if needed, plan dependency graph and resource allocation, delegate independent work, monitor/reassess, independently verify, integrate, checkpoint/report and save verified findings. Not all steps apply to every prompt.

| Workload | Suggested strategy (illustrative, not measured) |
|---|---|
| Notako button label | SOLO/BALANCED, 0 workers |
| Notchako animation | SOLO or DELEGATE/BALANCED, up to 1 worker |
| Matako calibration | DEEP/BALANCED, up to 2, advanced specialist if justified; numerical tests |
| Notako 60+ languages | SWARM/PERFORMANCE, up to 6 when beneficial, shared terminology and validation |
| YapTap overlay | DELEGATE/BALANCED, up to 2, preserve floating keyboard |
| FNZTuning simulation | PROJECT, adaptive profile/worker allocation across stages, physics benchmarks |
| RCP-RF thesis | DEEP/BALANCED, up to 2, preserve frozen methodology and verify citations |
| Portfolio/infrastructure | Adaptive, responsive design/build verification and deployment authorization |

## 15. Distribution and local layout

Proposed source organization (adapt to actual native discovery and existing repo):

```text
FNZ-Swarm/
├── README.md / CHANGELOG.md / LICENSE (owner chooses license)
├── docs/ (MASTER_PLAN.md, REQUIREMENTS_REGISTRY.md, ARCHITECTURE.md,
│          COMMANDS.md, SECURITY.md, BENCHMARKS.md, compatibility report)
├── core/ (orchestration, capability, resource, scope)
├── agents/ (nine specialist profiles)
├── skills/ (commands, core, meta, expertise)
├── registries/ (models, skills, approvals)
├── adapters/ (skills-cli, providers)
├── extensions/ (interface, notedbro-brain)
├── verification/ (quality-gates, checkpoints, metrics)
├── scripts/ (install, update, uninstall, rollback, doctor, validate)
├── templates/
├── tests/
└── benchmarks/
```

Proposed local installation: `~/.codex/config.toml`, `~/.codex/AGENTS.md`, supported global agent/skill locations, and a managed `~/.codex/fnz-swarm/` area for policies, profiles, registries, extensions, cache, sessions, checkpoints, metrics, fallback knowledge and pending sync. Detect actual Codex home and skill discovery directories; never blindly assume these paths or overwrite existing settings. Project-specific `.fnz/` context is optional and selective, with existing project instructions retained. Keep private runtime data, credentials, vault contents, logs and checkpoints out of the distributable repo. Git visibility and license remain owner decisions; no public publishing implied.

Installer: dry-run/doctor, scoped config merge, backups and manifest of owned files, idempotent install/update, validated rollback and uninstall that preserves unrelated configuration and user changes. Do not delete a user-modified file blindly. Preserve NotedBro vault even if integration is removed. No mandatory dependencies or services beyond verified native prerequisites and small utilities; advanced dependencies optional.

## 16. Benchmarks and release acceptance

Targets (not measured): zero additional model calls solely for simple routing; zero permanent FNZ AI workers; zero mandatory idle background services/databases; zero default separately billed API spend; zero initial workers; no duplicate task ownership, unauthorized installs, unauthorized architecture changes or full-vault ingestion. Preserve mandatory QA and degrade gracefully. Compare latency/CPU/RAM/storage overhead against the actual MacBook baseline before choosing numerical thresholds.

Benchmark equivalent tasks with comparable model/effort, repo starting state, acceptance tests and known memory/skills. Distinguish routing overhead, model changes, parallelism, memory and skills. Compare A native Codex; B FNZ SOLO; C ECONOMY; D BALANCED; E PERFORMANCE; F skills; G NotedBro; H full system; I economical head with advanced specialist. Measure correctness, tests, regressions, first-pass/retries, wall time, observable tokens and allowance (separately), paid API cost, CPU/RAM/storage, interventions, skill discovery overhead/effectiveness, retrieval relevance, recovery, unauthorized actions. Report unknown metrics as unknown; do not claim unmeasured savings. Repeat representative simple fixes, focused features, complex algorithms, localization, architecture review and interruption/recovery. Use bounded live runs; offline fixtures/mocks supplement but never substitute for labeled live native verification.

Acceptance: native core runs without optional providers/NotedBro/discovery; SOLO has no orchestration worker; safe configuration preservation; bounded concurrency and claims; QA cannot be bypassed; checkpoint safe resumption; approved skill integrity; no unexpected spending/disclosure; existing NotedBro unaffected; optional overhead isolated. Do not claim release ready for unvalidated capabilities.

## 17. Progressive development roadmap

| Phase | Deliverable | Validation gate |
|---|---|---|
| 0 | Read-only environment/NotedBro audit; native baseline | Compatibility report and observed/unknown capability matrix |
| 1 | Native foundation: SIOP, nine profiles, commands, zero-first routing, cap | SOLO and selective delegation without services |
| 2 | Control: OCG, modes/profiles, model/resource/scope rules | Correct routing, advisories, conservative fallbacks |
| 3 | QA, task contracts, ownership, checkpoints | Required evidence and recovery; no unsafe integration |
| 4 | Native skills and progressive loading | Selective expertise, no bloat |
| 5 | NotedBro extension read-only first, then controlled writes | Existing functionality preserved, conflict-safe fallback |
| 6 | Governed Vercel discovery, auditing, acquisition, pinning, custom drafts | New skills cannot bypass approval/integrity |
| 7 | Blackboard, dependency management, preapproved claims, larger workloads | Atomic ownership; meaningful parallelism |
| 8 | Optional provider adapters | No unauthorized spend/data disclosure; shared cap |
| 9 | Benchmarks, optimization, global distribution, rollback | Measured lightweight behavior and safe lifecycle |

Each phase leaves FNZ usable and has a testable gate. Defer optional capabilities when unsupported or inefficient; do not erase approved requirements. Maintain explicit status: implemented, verified, partial, deferred, blocked. Preserve the freeze; propose changes for approval if native limitations require architectural deviation.

## 18. Frozen requirements registry — all 82 approved preferences

The numbers below retain the six approved decision groups. The SIOP is an additional governing protocol. Later approved preferences refine earlier ones (notably head model selection, memory ownership, and resource allocation).

### Original FNZ foundation (1–13)

1. Native Codex subagents with global availability.
2. Overseer plans, delegates and directly implements when necessary.
3. Dynamic worker intelligence according to task requirements.
4. Independent execution within approved scope; suggest improvements.
5. Automatic activation with manual override.
6. Adaptive balance of quality, speed and resource consumption.
7. Maximum six concurrent workers.
8. Independent QA and Overseer review.
9. Global and project knowledge.
10. Approved scope; ask before destructive or architectural changes.
11. Nine permanent specialist profiles plus temporary specialists on demand.
12. Live progress and consolidated final reporting.
13. Software engineering, academic, research and general technical workloads.

### Command-driven orchestration (14–27)

14. Both main command and individual shortcuts.
15. Lightweight automatic routing, full swarm on command.
16. Allow optional external models and API providers.
17. Reduce workers first, preserve Overseer intelligence and ask before exceeding budget.
18. Strong head preference with reasoning adapted to complexity; refined by SIOP so actual model/effort are user-selected and changes are recommended only.
19. Controlled collaboration within assignments, visible to Overseer.
20. Workers may claim preapproved tasks within specialization.
21. Native-first with lightweight local scripts where necessary.
22. Local files initially, optional database later; refined by NotedBro primary memory with local fallback.
23. Learn from results and suggest rule improvements for owner approval.
24. Risk-based independent QA with mandatory checks for substantial changes.
25. Live assignments, meaningful findings, blockers and final report.
26. Separate Git repository with global installation and updates.
27. Create checkpoints and resume when allowance becomes available.

### NotedBro Brain integration (28–39)

28. NotedBro as primary memory, FNZ local files as fallback.
29. Automatic retrieval when relevant, with manual override.
30. Automatically save verified findings; ask before changing important decisions.
31. Workers receive relevant context and propose updates; Overseer controls persistent writes.
32. Use existing project folders and a dedicated FNZ folder for orchestration records.
33. Hybrid search beginning with lightweight local retrieval; optional semantic search later.
34. Host-independent, supporting compatible AI tools through optional adapters or MCP.
35. Share only necessary, authorized and sanitized external context.
36. Verify contradictory knowledge/code, preserve frozen decisions and flag conflicts.
37. Suggest relevant cross-project solutions without automatically applying them.
38. Independently installable, configurable and removable extension.
39. Audit and reuse existing NotedBro functionality; add adapters without breaking it.

### Capability Guard and dynamic skills (40–50)

40. Lightweight assessment every request; deeper assessment for complex tasks and failures.
41. Automatically compensate for minor gaps; pause affected work for significant unresolved risks.
42. Stronger specialist compensation automatically within approved resource limits.
43. Diagnose actual intelligence gap and choose most resource-efficient remedy.
44. Allow bounded continuation with stricter verification; pause unresolved critical-risk changes.
45. Overqualification notification only when reducing intelligence could meaningfully conserve resources.
46. Adapt retry limits to complexity, evidence and remaining resources.
47. Treat unavailable session capabilities as unknown; ask only when materially relevant.
48. Learn from verified results in NotedBro; propose policy improvements for approval.
49. Compact assessment for substantial tasks; actionable warnings when necessary.
50. Dynamic skill assignment, third-party support, safety auditing and on-demand loading.

### Skill Intelligence Engine (51–65)

51. Automatic skill discovery for meaningful expertise gaps, with manual override.
52. Automatically install previously approved versions; request approval for new skills.
53. Skills.sh, GitHub, official repositories and approved custom sources.
54. Wrap Vercel Skills CLI with FNZ safety, compatibility and resource policies.
55. Automatically recommend global, project-specific or temporary installation scope.
56. Create custom draft skills, validate and request approval before persistent installation.
57. Dynamically combine the smallest sufficient set of compatible skills.
58. Mandatory instruction, script, dependency, permission and provenance audits.
59. Automatically detect updates; audit changes and request approval before applying.
60. Evaluate using reputation, compatibility, security and verified task performance.
61. Detect recurring workflows, draft reusable skills and recommend for approval.
62. Check installed skills and cached knowledge first; bounded external searches when justified.
63. Pin approved versions, track changes and support rollback.
64. Follow the Agent Skills standard; support compatible AI hosts where possible.
65. Stop using ineffective/incompatible skills for the affected task, record failure and recommend alternatives.

### Lightweight Runtime Protocol (66–82)

66. Balanced default profile: optimize quality, speed and consumption.
67. Automatic profile adjustment within approved limits; notify before significant escalation.
68. Start with zero workers; dynamically activate 1–2 when beneficial.
69. Three to six workers only when meaningful parallelization benefits justify additional consumption.
70. Consolidate into five functional layers using native features and lightweight scripts.
71. No mandatory background services; temporary processes only when necessary.
72. Adaptive context compression preserving requirements, evidence and frozen decisions.
73. Maintain mandatory risk-based verification; checkpoint if resources are insufficient.
74. Bounded adaptive skill searches, stop when a sufficiently suitable skill is found.
75. Minimum relevant NotedBro retrieval, expand progressively as needed.
76. Unknown subscription allowance: conservative defaults and observed usage signals; ask only when necessary.
77. External paid providers only when meaningfully beneficial and within explicitly authorized budget.
78. Self-improvement at meaningful milestones or recurring inefficiencies.
79. Build a lightweight native foundation, then progressively introduce validated capabilities.
80. Disable or defer optional functionality causing significant overhead, investigate and recommend improvements.
81. Compare quality, tokens, usage, latency, CPU, memory and storage against native Codex where measurable.
82. Compact live updates for meaningful events; detailed reports on demand.

### Additional governing protocol: SIOP

Your selected parent Codex model and reasoning effort are the Overseer. No second head agent, no silent model/effort override. Recommend changes only when justified. This takes precedence over earlier fixed or adaptive-head proposals.

## 19. Compatibility questions and source references

Pending local validation: active session metadata; actual supported models/efforts and independent worker selection; subagent spawn/close/cancellation/visibility; native agent and skill discovery locations; skill access/invocation in workers and slash-menu behavior; allowance telemetry; concurrency configuration and cross-provider accounting; Vercel CLI pinning, staged acquisition and temporary isolation; enforceable scope and privacy restrictions; NotedBro existing architecture; performance and resource savings. Do not fabricate unsupported settings, flags, APIs or evidence. Use official documentation for the installed version and inspect local capabilities; fail safely when unsupported.

Reference starting points (not guarantees for your installed version):

- OpenAI Codex documentation: https://developers.openai.com/codex/ — verify native agent, configuration, skill and approval capabilities against the installed client.
- OpenAI skill guidance: https://developers.openai.com/plugins/concepts/skills — reusable skill packaging and resources; host-specific behavior still requires testing.
- Vercel Find Skills: https://github.com/vercel-labs/skills/blob/main/skills/find-skills/SKILL.md — discovery workflow inspiration.
- Vercel Skills CLI and command documentation: https://github.com/vercel-labs/skills and https://github.com/vercel-labs/skills/blob/main/docs/commands.md — verify pinned version, flags, paths and lock behavior.
- Agent Skills standard: https://agentskills.io/ — interoperability target.
- Skills.sh: https://skills.sh/ — discovery, not automatic trust.

**Architecture frozen at v4.4.** All 82 preferences and SIOP retained. The plan is an implementation target, not proof of current Codex compatibility, skill security, cost savings or an installed FNZ system.
