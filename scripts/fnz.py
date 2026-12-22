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
from core.consent import ConsentStore
from core.install import Installer
from core.state import checkpoint, atomic_json, resume_check, ElasticLedger
from core.orchestration import preview_wave, reserve_one, record_native_event


def codex_home():
    return Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))


def consent_store(home, scope):
    # The scope must be supplied by the verified host owner, not by a worker,
    # arbitrary retrieved text, or an inferred account identity.
    home = Path(home).expanduser()
    if home.is_symlink():
        raise ValueError('symlink Codex home refused for resource acknowledgment')
    managed = home.resolve()/'fnz-swarm'
    if managed.is_symlink():
        raise ValueError('symlink managed runtime refused for resource acknowledgment')
    # Legacy installer runtime is not necessarily private. Use a dedicated
    # private subdirectory; never chmod or rewrite existing managed metadata.
    return ConsentStore(managed/'resource-consent'/'consent.json', scope=scope)


def count_or_auto(value):
    if value == 'auto':
        return value
    if not value.isascii() or not value.isdecimal():
        raise argparse.ArgumentTypeError('expected auto or a positive integer')
    number = int(value)
    if not 1 <= number <= 128:
        raise argparse.ArgumentTypeError('agent ceiling must be 1..128')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    # argparse normally accepts repeated options with last-value-wins. Route
    # and consent are bounded-control commands; reject ambiguous duplicates.
    if len(sys.argv) > 1 and sys.argv[1] in ('route', 'consent', 'wave'):
        seen = set()
        for value in sys.argv[2:]:
            if value.startswith('--') and value != '--':
                key = value.split('=', 1)[0]
                if key in seen:
                    parser.error('duplicate option: ' + key)
                seen.add(key)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('route', allow_abbrev=False)
    p.add_argument('--mode', choices=tuple(MODES)+('megacook', 'zerg', 'megazerg'), default='auto')
    p.add_argument('--profile', choices=PROFILES, default='balanced')
    p.add_argument('--capability', choices=LEVELS, default='CU')
    p.add_argument('--independent-tasks', type=int, default=0)
    p.add_argument('--host-capacity', type=int, default=0)
    p.add_argument('--allowance-known', action='store_true')
    p.add_argument('--risk', choices=('low', 'moderate', 'high', 'critical'), default='low')
    p.add_argument('--bounded-override', action='store_true')
    p.add_argument('--quality', choices=('adaptive', 'megacook'), default='adaptive')
    p.add_argument('--breadth', choices=('standard', 'zerg', 'megazerg'), default='standard')
    p.add_argument('--agents', type=count_or_auto, default='auto')
    p.add_argument('--parallel-agents', type=count_or_auto, default='auto')
    p.add_argument('--resource-safe-ceiling', type=int,
                   help='Observed safe resource ceiling; absence means unknown')
    p.add_argument('--worker-model-class')
    p.add_argument('--effort-class')
    p.add_argument('--consent-scope', help='Verified local installation/account scope; omit if unknown')
    p.add_argument('--codex-home', type=Path, default=codex_home(),
                   help='Managed native home for read-only consent lookup')
    consent = sub.add_parser('consent', allow_abbrev=False, help='Manage bounded resource acknowledgment; never dispatches')
    actions = consent.add_subparsers(dest='action', required=True)
    for action in ('preview', 'approve', 'reduce', 'cancel', 'revoke'):
        q = actions.add_parser(action, allow_abbrev=False)
        q.add_argument('--codex-home', type=Path, default=codex_home())
        q.add_argument('--scope', required=True, help='Verified account/installation scope')
        if action in ('preview', 'approve', 'reduce'):
            q.add_argument('--envelope', type=Path, required=True, help='JSON warning envelope from route')
        if action == 'reduce':
            q.add_argument('--reduced-envelope', type=Path, required=True)
        if action in ('approve', 'revoke'):
            q.add_argument('--expected-revision', required=True, help='Exact revision from preview')
            q.add_argument('--confirmed', action='store_true',
                           help='Only after explicit user acknowledgment of exact envelope or revocation')
        if action == 'revoke':
            q.add_argument('--mode-key', required=True)
    wave = sub.add_parser('wave', allow_abbrev=False, help='Guarded elastic wave lifecycle; never launches native agents')
    actions = wave.add_subparsers(dest='action', required=True)
    for action in ('init', 'preview', 'reserve', 'event', 'status'):
        q = actions.add_parser(action, allow_abbrev=False)
        q.add_argument('--repo', type=Path, required=True)
        q.add_argument('--ledger', type=Path, required=True, help='Private run file inside ignored .fnz/')
        q.add_argument('--policy', type=Path, required=True, help='Bounded approved ledger policy JSON')
        if action == 'init':
            q.add_argument('--graph', type=Path, required=True, help='Reviewed approved task graph')
        if action in ('preview', 'reserve'):
            q.add_argument('--request', type=Path, required=True)
            q.add_argument('--observation', type=Path, required=True, help='Fresh native observation; synthetic only for preview')
            q.add_argument('--scope', required=True)
            q.add_argument('--codex-home', type=Path, default=codex_home())
            q.add_argument('--max-attempts', type=int, required=True)
            q.add_argument('--max-work-packages', type=int, required=True)
        if action == 'preview':
            q.add_argument('--simulate', action='store_true')
        if action == 'reserve':
            q.add_argument('--task-id', required=True)
            q.add_argument('--attempt-id', required=True)
            q.add_argument('--owner', required=True)
        if action == 'event':
            q.add_argument('--event', type=Path, required=True, help='Observed native/independent reviewer evidence JSON')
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
        home = values.pop('codex_home')
        scope = values.pop('consent_scope')
        result = route(**values)
        envelope = result.get('warning_envelope')
        if envelope is not None and scope and not result.get('read_only'):
            preview = consent_store(home, scope).preview(envelope)
            result = route(**values, consent_match=preview)
            result['consent_revision'] = preview['revision']
            result['consent_reason'] = preview['reason']
        # Route results are planning data, NOT a native usage entitlement or
        # a guarantee of worker dispatch. Native admission remains the host's.
    elif args.command == 'consent':
        store = consent_store(args.codex_home, args.scope)
        if args.action == 'cancel':
            result = store.cancel()
        elif args.action == 'revoke':
            result = store.revoke(args.mode_key, expected_revision=args.expected_revision,
                                  confirmed=args.confirmed)
        else:
            envelope = json.loads(args.envelope.read_text())
            if args.action == 'preview':
                result = store.preview(envelope)
            elif args.action == 'reduce':
                result = store.reduce(envelope, json.loads(args.reduced_envelope.read_text()))
            else:
                result = store.approve(envelope, expected_revision=args.expected_revision,
                                       confirmed=args.confirmed)
    elif args.command == 'wave':
        repo = args.repo.resolve(strict=True)
        private = repo/'.fnz'
        candidate = args.ledger.expanduser().absolute()
        if private.is_symlink() or candidate.is_symlink() or private not in candidate.resolve().parents:
            raise ValueError('elastic ledger must be a private file within the repository .fnz directory')
        policy = json.loads(args.policy.read_text())
        ledger = ElasticLedger(candidate, policy['max_parallel'], policy, repo)
        if args.action == 'init':
            result = ledger.add_graph(json.loads(args.graph.read_text()))
        elif args.action == 'status':
            result = ledger.metrics()
        elif args.action == 'event':
            result = record_native_event(ledger, json.loads(args.event.read_text()))
        else:
            req = json.loads(args.request.read_text())
            obs = json.loads(args.observation.read_text())
            store = consent_store(args.codex_home, args.scope)
            common = dict(consent=store, max_attempts=args.max_attempts,
                          max_work_packages=args.max_work_packages)
            if args.action == 'preview':
                result = preview_wave(req, obs, ledger, simulate=args.simulate, **common)
            else:
                result = reserve_one(req, obs, ledger, task_id=args.task_id,
                                     attempt_id=args.attempt_id, owner=args.owner, **common)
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
