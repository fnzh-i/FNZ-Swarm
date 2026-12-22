# Architecture

Five functional layers; zero services:

1. Control: `core/control.py`, shared skill reference and native parent session.
2. Skills: native `SKILL.md` packages, progressive shared references; optional
   acquisition remains gated, with no package-manager substitute.
3. Memory: optional scoped read-only `extensions/notedbro.py`; disabled by default.
4. Execution: nine native TOML profiles plus cooperative `core/state.py` ledger.
5. Verification/persistence: deterministic tests, independent review, hashes,
   checkpoints and owned-file installer journals.

Source is portable; private runtime state belongs under the configured Codex
home or project `.fnz/` (ignored). Nothing starts automatically. The helper
proposes allocation and records cooperating callers; it never executes workers.
Native tools remain responsible for spawning, communication and stopping.
Global activation is a separate approved installation step. Instruction policies
cannot provide isolation against arbitrary direct tools.


## v4.5 elastic orchestration source flow

Intentional FNZ command → pure route → verified host/model observations →
first-use/expanded resource acknowledgment → validated dependency ready queue →
atomic pre-dispatch reservation → Overseer-mediated native call → typed host
lifecycle reconciliation → independent QA → integrated candidate or checkpoint.

`core/commands.py`, `profiles.py` and `resources.py` resolve policy, request
and observations; `consent.py` manages versioned scoped consent; `scheduler.py`
validates DAG and proposes work; `host_contract.py` validates observations;
`orchestration.py` checks fresh consent and native controls across the wave
and uses `ElasticLedger` atomically. All are pure/cooperative except controlled
local ledger/consent writes. Built-in helper never directly launches a native
agent; single Overseer dispatches via supported host tools. Unknown status
remains occupied. Actual native reuse is deliberately pending. Synthetic
capacity tests are labeled and cannot mutate the native event path.
