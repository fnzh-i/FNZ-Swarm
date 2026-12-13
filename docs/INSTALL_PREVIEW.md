# Global installation preview

**Historical preview: approved and applied on December 14, 2026.** See [installation evidence](INSTALLATION.md). The implementation prompt requires
showing the exact planned changes and obtaining approval before global changes.

Current dry run: **44 managed file writes, 0 conflicts, zero config edits**.
Targets: the verified Codex user skills root and nine files in the user agent directory.
The installer creates private ownership and last-transaction recovery metadata under
the configured Codex home. Existing config.toml, AGENTS.md and unrelated skills are
not rewritten; the optional startup snippet is not activated.

Reviewed payload SHA-256: `00e3bb36635f37e3e466f9be95f5032c9293dda7ae2c75e16c139d2d85eeeb9d`.

Approval applies only to the reviewed preview. Re-run preview and integrity checks
immediately before applying, because source and user state can change.

| Operation | Path |
|---|---|
| write | `/Users/fnzh/.codex/agents/fnz-atlas.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-forge.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-ghost.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-pixel.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-probe.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-pulse.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-scout.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-scribe.toml` |
| write | `/Users/fnzh/.codex/agents/fnz-sentinel.toml` |
| write | `/Users/fnzh/.codex/skills/fnz-atlas/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-audit/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-brain/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-capability/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-debug/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-deep/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-delegate/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-economy/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-ext/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-forge/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-ghost/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-help/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-pixel/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-plan/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-probe/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-project/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-pulse/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-resume/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-scout/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-scribe/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-sentinel/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-skill/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-solo/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-status/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz-swarm/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz/SKILL.md` |
| write | `/Users/fnzh/.codex/skills/fnz/references/commands.md` |
| write | `/Users/fnzh/.codex/skills/fnz/references/core.md` |
| write | `/Users/fnzh/.codex/skills/fnz/references/memory.md` |
| write | `/Users/fnzh/.codex/skills/fnz/references/skills.md` |
| write | `/Users/fnzh/.codex/skills/fnz/scripts/core/__init__.py` |
| write | `/Users/fnzh/.codex/skills/fnz/scripts/core/control.py` |
| write | `/Users/fnzh/.codex/skills/fnz/scripts/core/install.py` |
| write | `/Users/fnzh/.codex/skills/fnz/scripts/core/state.py` |
| write | `/Users/fnzh/.codex/skills/fnz/scripts/fnz.py` |

Run from this source checkout after approval:

```sh
python3 scripts/fnz.py install --skills-dir "$HOME/.codex/skills" --apply
```

No third-party skills, paid APIs or persistent knowledge writes are included.
