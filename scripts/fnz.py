#!/usr/bin/env python3
"""FNZ local helper. Never starts an agent, model, paid API or service."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.control import route, MODES, PROFILES, LEVELS
from core.install import Installer
from core.state import checkpoint, atomic_json, resume_check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('route')
    p.add_argument('--mode', choices=MODES, default='auto')
    p.add_argument('--profile', choices=PROFILES, default='balanced')
    p.add_argument('--capability', choices=LEVELS, default='CU')
    p.add_argument('--independent-tasks', type=int, default=0)
    p.add_argument('--host-capacity', type=int, default=0)
    p.add_argument('--allowance-known', action='store_true')
    p.add_argument('--risk', choices=('low', 'moderate', 'high', 'critical'), default='low')
    p.add_argument('--bounded-override', action='store_true')
    for command in ('install', 'update', 'uninstall', 'rollback', 'doctor'):
        p = sub.add_parser(command)
        p.add_argument('--codex-home', type=Path, default=Path(os.environ.get('CODEX_HOME', Path.home()/'.codex')))
        p.add_argument('--skills-dir', type=Path, required=True, help='Use a locally verified native discovery directory')
        p.add_argument('--apply', action='store_true', help='Requires prior user approval for real global changes')
        p.add_argument('--source', type=Path, default=Path(__file__).resolve().parent.parent,
                       help='Complete reviewed FNZ-Swarm source distribution, required for install/update/doctor')
    p = sub.add_parser('checkpoint')
    p.add_argument('--repo', type=Path, default=Path.cwd())
    p.add_argument('--context', type=Path, required=True, help='JSON context: tasks, settings, refs, approvals, tests, blockers')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('files', nargs='+')
    p = sub.add_parser('resume')
    p.add_argument('snapshot', type=Path)
    p.add_argument('--repo', type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.command == 'route':
        values = vars(args).copy()
        values.pop('command')
        result = route(**values)
    elif args.command == 'checkpoint':
        value = checkpoint(args.repo, args.files, **json.loads(args.context.read_text()))
        atomic_json(args.output, value)
        result = json.loads(args.output.read_text())
    elif args.command == 'resume':
        result = resume_check(json.loads(args.snapshot.read_text()), args.repo)
    else:
        installer = Installer(args.source, args.codex_home, args.skills_dir)
        if args.command == 'rollback':
            if not args.apply:
                result = {'apply_required': True, 'journal_exists': installer.journal.exists()}
            else:
                result = installer.rollback()
        elif args.command == 'doctor':
            result = installer.plan()
        else:
            result = installer.apply(args.command) if args.apply else installer.plan(args.command)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print('FNZ blocked: ' + str(error), file=sys.stderr)
        sys.exit(2)
