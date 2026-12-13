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
