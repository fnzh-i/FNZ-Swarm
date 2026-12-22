#!/usr/bin/env python3
"""Create/revalidate private recovery checkpoints. Never executes saved tasks."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.state import atomic_json
from verification.recovery import capture, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('capture', 'verify'))
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--bindings', type=Path, required=True, help='Private JSON with settings/skills/approvals/decisions reference paths')
    parser.add_argument('--session', type=Path, required=True, help='Private observed model/effort/execution/capacity JSON; unknown values are null')
    parser.add_argument('--elastic', type=Path, help='Caller-observed scope, consent revision, policy and current native worker/reservation identities')
    parser.add_argument('--context', type=Path, help='Private task graph, tests, blockers, ownership and pending sync JSON')
    parser.add_argument('--user-requested', action='store_true', help='Caller attests the user requested continuation; this flag grants no new scope')
    parser.add_argument('files', nargs='*')
    args = parser.parse_intermixed_args()
    bindings = json.loads(args.bindings.read_text())
    session = json.loads(args.session.read_text())
    elastic = json.loads(args.elastic.read_text()) if args.elastic else None
    if args.operation == 'capture':
        if not args.files:
            raise ValueError('explicit scoped source files required')
        context = json.loads(args.context.read_text()) if args.context else {}
        saved = capture(args.repo, args.files, bindings, session, context, elastic=elastic)
        atomic_json(args.checkpoint, saved)
        # Read back the new checkpoint through the same integrity gate.
        result = verify(json.loads(args.checkpoint.read_text()), args.repo, bindings, session, elastic=elastic)
    else:
        result = verify(json.loads(args.checkpoint.read_text()), args.repo, bindings, session, args.user_requested, elastic=elastic)
    print(json.dumps(result, indent=2))
    return 0 if result['state_unchanged'] else 2


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError) as error:
        print('FNZ recovery blocked: ' + str(error), file=sys.stderr)
        raise SystemExit(2)
