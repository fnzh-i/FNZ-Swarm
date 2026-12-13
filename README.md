# FNZ Swarm v4.4

![FNZ logo](assets/logo.png)

Powerful when needed. Lightweight by default. Economical by design.

A working incremental native Codex foundation: 26 command skills, nine specialist
profiles, standard-library control/ledger/checkpoint utilities and a reversible
installer. Your current session is the Overseer. No extra head, daemon, SDK,
database, paid provider or third-party skill is required.

The approved 44-file foundation is **installed on this Mac**; see
[installation evidence](docs/INSTALLATION.md). This is **not a completed v4.4
release**. Native skill/role metadata is verified; live command execution,
custom-role dispatch and always-on startup activation remain pending. Read [implementation status](docs/IMPLEMENTATION_STATUS.md),
[compatibility](docs/COMPATIBILITY.md) and the [83-row traceability matrix](docs/REQUIREMENTS_REGISTRY.md).
The [master plan](docs/MASTER_PLAN.md) is byte-for-byte frozen. License is undecided.

Try the deterministic core locally (Python 3.9+):

```sh
python3 scripts/fnz.py route
python3 scripts/fnz.py route --mode delegate --capability C3 --independent-tasks 1 --host-capacity 3
python3 -m unittest discover -s tests -v
python3 scripts/validate.py
python3 scripts/native_probe.py
```

The probe uses a disposable Codex home, performs metadata discovery without
inference, and terminates its temporary app server. It does not copy credentials.

Preview installation using the legacy user skill directory verified on this Mac:

```sh
python3 scripts/fnz.py install --skills-dir "$HOME/.codex/skills"
```

For a custom home add `--codex-home /absolute/path`; skill discovery roots are
host-specific and must be verified. Review the printed file plan and obtain user
approval before adding `--apply` for a real home. Dry-run does not create state.
Existing global config and instruction files are never rewritten. Installation
adds only managed FNZ skills/profiles and a private ownership/rollback manifest.
The optional [startup snippet](templates/startup.md) is review material; it is
not merged automatically, so universally automatic routing is not yet active.

After approved installation, invoke `$fnz solo <task>`, `$fnz debug <task>` or
`$fnz-forge <task>` through native skill mentions. Argument conventions are skill
instructions, not native slash commands. See [commands](docs/COMMANDS.md).
Runtime invocation is still pending validation; do not assume the menu from docs.

Lifecycle commands run from this source distribution:

```sh
python3 scripts/fnz.py doctor --skills-dir "$HOME/.codex/skills"
python3 scripts/fnz.py update --skills-dir "$HOME/.codex/skills"
python3 scripts/fnz.py uninstall --skills-dir "$HOME/.codex/skills"
python3 scripts/fnz.py rollback --skills-dir "$HOME/.codex/skills"
```

All default to preview; add `--apply` only after applicable authorization.
Installed helpers need `--source /absolute/path/to/FNZ-Swarm` for install/update/
doctor, preventing incomplete-source deletion. Keep the source checkout for
recovery. Uninstall removes owned, unchanged files only; human edits block the
batch. Rollback restores the last changed transaction, with original bytes in
its journal. It refuses conflicting edits. Empty owned directories and recovery
metadata may remain deliberately. No existing knowledge source is removed.

Do not run concurrent editors during installation: hashes detect demonstrated
concurrent changes, but filesystem writes are not an OS-level multi-file
transaction. See [security and boundaries](docs/SECURITY.md).

Source-only continued implementation: [stronger recovery checks](docs/RECOVERY.md)
validate Git, source, settings, installed skills, approval and frozen-decision
references before Overseer assessment. They never execute saved work automatically.
