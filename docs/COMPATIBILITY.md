# Phase 0 compatibility audit

Initial observation 2026-12-13; installation revalidated 2026-12-14 (Asia/Manila). Empty standalone directory; local Git initialized
on `feat/native-foundation`, no remote. No source commits or push. Darwin arm64;
Codex CLI 0.177.3; system Python 3.9.6; Python 3.11 available for independent TOML
parsing. The core uses only Python 3.9 standard library. No SDK or dependency added.

| Feature | Status | Evidence / fallback |
|---|---|---|
| Codex home | verified | CODEX_HOME unset; native initialize reports configured user home; runtime path configurable |
| Existing setup | verified | Config stable since previous checkpoint; no FNZ config writes; 71 existing records unchanged across approved install; prior drift cause unknown |
| Skill source format | verified | 26 packages have required metadata and resolving relative references; Agent Skills standard checked |
| Legacy user skill root | verified | Both isolated and actual installed user home expose 26 skills without errors |
| Modern user/repo skill roots | pending | Official docs describe ~/.agents/skills and .agents/skills; not assumed equivalent to installed legacy behavior |
| Native profiles | partial | Nine TOMLs parse and actual native spawn role descriptors expose all nine in isolated and installed homes; runtime dispatch pending |
| Main session model/effort | unknown | User config defaults are not active session metadata; no head setting changed |
| Model catalog | verified | `codex debug models --bundled` captured supported IDs/efforts as catalog only, not entitlement proof |
| Worker overrides | pending | Host tool schema exposes them; not exercised and not inferred from API docs |
| Worker spawn/communication | verified | One bounded independent native review in this chat, inherited settings, no recursive spawn |
| Worker close/cancel | unknown | This host exposes interrupt/status but no close tool; completion does not prove closed thread; do not release unconfirmed capacity |
| Host concurrency | verified | Current session declares four total slots; FNZ honors lower limits; six is a ceiling, not available capacity |
| Native hard cap/config merge | pending | Documented max-concurrent setting not applied; ledger only accounts for cooperating callers |
| Worker skill inheritance | pending | Documented, not exercised with newly installed packages |
| Skill invocation/menu/arguments | pending | Metadata discovery succeeded; no claim of runtime invocation or custom slash parser |
| Subscription allowance/tokens | unknown | No reliable remaining allowance interface observed; conservative allocation, no fabricated percentages |
| Optional providers | unsupported | No executable provider adapter yet; disabled and $0 default |
| Existing knowledge integration | partial | Read-only conventions/templates/scripts metadata audit; no migration or config edits; existing functionality retained |
| Scoped retrieval | verified | Synthetic project fixtures, byte/file limits, symlink exclusion and disabled mode |
| Learning/fallback/sync | pending | No real writes; conflict-safe writer must be implemented and approved first |
| Vercel CLI | pending | Command docs and actual find-skills source inspected as references only; no reviewed/pinned executable installed |
| Skills acquisition | blocked | Exact reviewed bytes, permissions, scope and owner approval not established; no npx executed |
| Installer | verified | Disposable lifecycle tests plus approved 44-file real install, clean doctor/readback and unchanged existing files |
| Always-on global routing | pending | 44 files installed with approval; startup snippet remains unmerged |
| Lightweight performance | partial | Local helper microbenchmark only; equivalent native model workloads pending |

Evidence files: [native-probe.json](native-probe.json), [model catalog](../registries/models.json),
[local microbenchmark](benchmark-local.json). Probe uses an isolated home without
credentials, does zero inference requests and terminates its temporary subprocess.
All generated API schemas are audit references under a temporary directory; API
availability does not prove native subscription entitlement.

Official references consulted: [Codex subagents](https://developers.openai.com/codex/subagents/),
[Codex skills](https://developers.openai.com/codex/skills/),
[Agent Skills specification](https://agentskills.io/specification),
[Vercel commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md),
[actual find-skills source](https://github.com/vercel-labs/skills/blob/main/skills/find-skills/SKILL.md).
Current docs redirect to ChatGPT Learn; local evidence takes precedence for the
installed binary. No model names or flags from research were installed as defaults.


## 2026-12-23 v4.5 isolated-source recheck

The isolated app-server metadata probe discovered 26 FNZ skill packages and nine
custom native role descriptors, with no discovery failures and no inference.
It saw native spawn model/effort arguments and status/interrupt descriptors,
but did not establish actual worker capacity, actual model entitlement or reliable
close/reuse behavior. Native high-scale dispatch is therefore not established.
All 128 reservations/waves in tests and benchmark are synthetic; real
subscription usage remains unknown. Newly added portable modules are present
in disposable managed payloads; the actual installed v4.4 bytes remain untouched.
