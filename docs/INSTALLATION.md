# Installed foundation — December 14, 2026

The user explicitly approved the 44-file global preview. Immediately before
installation, the reviewed payload SHA-256 matched:
`00e3bb36635f37e3e466f9be95f5032c9293dda7ae2c75e16c139d2d85eeeb9d`.
All 36 pre-install tests and distribution validation passed. The source checkpoint
had no drift. The installer reported 44 writes, no conflicts and no config edits.

Config recheck: SHA-256 remained
`230ba9a8283f97b0f10afe1b2eb74957f762981d852db2d9339f82ca1922e07c`,
matching the previous session's final observation. The older change from the
initial audit remains unexplained; it was not restored or overwritten. Global
AGENTS.md also remained unchanged. A private pre-install fingerprint covered 71
existing file/symlink records; every record remained unchanged after installation
and real native metadata verification.

Installed artifacts: 26 skill entrypoints, four shared policy references, five
Python helper files and nine native agent profiles. Ownership and rollback
metadata live in the existing Codex home under fnz-swarm/. No unrelated skill,
config or instruction file was replaced. No third-party skill, paid provider,
startup instruction merge or persistent knowledge write was activated.

Verification against the real user home:

- All 44 owned files match the installed ownership manifest.
- Doctor reports zero pending actions and zero conflicts; repeated install is a no-op.
- Installed SOLO helper proposes zero workers and no head override or API budget.
- Installed Codex lists all 26 skills with zero discovery errors.
- Its native spawn_agent agent_type descriptors expose all nine custom profiles.
- The profile detector excludes skill-name mentions; an independent skills-only
  negative control reports zero custom profiles.

Evidence: [installed native probe](installed-native-probe.json). Actual inference,
custom-role dispatch, worker skill inheritance and menu interaction are still
unverified. Metadata discovery must not be represented as those runtime behaviors.
The temporary verification server was terminated. No inference or paid API call
was made by these probes. Existing integration behavior was not reimplemented or
migrated; preservation is established for files, not a full behavioral acceptance run.

Recovery changes made after installation are source-only. They do not update the
approved global payload. The main installed skill remains the reviewed version.
Rollback/uninstall instructions remain in README.md; no destructive lifecycle
operation was run against the real user home.
