Install the approved FNZ foundation and strengthen checkpoint recovery

On December 14, 2026, applied the explicitly approved 44-file global installation.
The payload exactly matched the reviewed SHA-256
`00e3bb36635f37e3e466f9be95f5032c9293dda7ae2c75e16c139d2d85eeeb9d`.
Before applying, all 36 foundation tests, frozen-source validation and checkpoint
readback passed. Existing user config SHA-256 matched the previous session's
final state; the earlier drift remains unexplained and was not overwritten.

Actual global changes: 26 command entrypoints, four shared references, five Python
helpers and nine native profiles, plus private ownership/rollback metadata.
Post-install readback confirms 44 owned files match, no pending actions/conflicts,
and all 71 pre-existing file/symlink fingerprints are unchanged. Global config and
instruction files were not edited. Existing skills and integration references
remain intact. No persistent knowledge adapter write/sync was performed; no
third-party skill, provider or startup instruction merge was activated.

Installed verification: the installed helper runs SOLO with zero workers; doctor
is clean. Real installed Codex metadata lists all 26 skills and actual native spawn
role descriptors expose all nine profiles. The temporary metadata server was
terminated. No inference or paid API call was made. Profile dispatch, skill menu
interaction and worker inheritance remain unverified; metadata is not execution.

Continued source implementation: `verification/recovery.py` and `scripts/session.py`
add selected source hashes, Git branch/HEAD/status/remote-config digests, explicit
settings/skill-manifest/approval/frozen-decision references, observed session data,
user-request gating and no automatic execution. Current reference paths come from
the caller rather than the checkpoint. No config or credential bytes are stored.
These source additions do not change the approved installed payload.

Changed source files: recovery utility/CLI, new recovery and probe tests,
`scripts/native_probe.py`, README/changelog/report, compatibility/installation/
recovery/status/security/command/traceability docs and requirements registry.
Existing core modules, command skills, native profiles, master plan, implementation
prompt and logo are unchanged from the approved payload/frozen source.

Tests: 50 behavioral/regression tests pass on Python 3.9.6. Coverage now includes
source/Git/settings/skills/approval/decision/session drift, wrong repo and reference
relocation, caller-selected read paths, missing/symlink references, CLI capture/
verify and changed-approval failure. A CLI argument-order defect found during the
new full-flow test was fixed. Distribution validation reports zero errors across
26 skills, nine profiles and all 82 requirements plus SIOP.

Independent QA reviewed recovery and installed-probe changes. It found that name
matching could misreport profile discovery from skill descriptions alone. The
probe now inspects native spawn_agent role descriptors, with three regression
tests. Independent negative control (skills-only, no agent files) correctly reports
zero roles. Independent recheck passed 49 tests with no remaining findings; the
final added CLI test also passes after the argument parsing fix. Original foundation
review findings remain resolved. Limits are documented, not represented as hard
sandbox enforcement.

Resource use: no added paid API spend, no routing-only inference calls or mandatory
services. One existing native reviewer thread was reused; no extra head or recursive
spawn. Exact subscription usage/allowance remains unknown. No live model workload
benchmark was run. Existing benchmark data is only the prior deterministic helper
measurement, not savings evidence.

Remaining: live mode/role dispatch and worker skill inheritance; native cancellation,
termination and failed-task integration; automatic startup activation; governed
third-party acquisition; real knowledge mapping, approved learning/fallback/sync;
optional provider adapters; equivalent native quality/resource baselines. Current
work is an installed incremental foundation, not completed v4.4. License/remote
remain undecided; no commit, push, PR or release occurred. Source-only recovery
can run from this checkout; no further global update was applied.

Evidence: docs/INSTALLATION.md, docs/installed-native-probe.json, docs/RECOVERY.md,
docs/IMPLEMENTATION_STATUS.md and registries/requirements.json. Private installation
fingerprints, approval record and resumable checkpoints live only in ignored .fnz/.
