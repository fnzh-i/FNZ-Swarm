"""Pure bounded DAG planning. The Overseer must reserve in the ledger before dispatch.

This module neither executes tasks nor assigns native worker capacity. State is
an input snapshot (normally from ElasticLedger); stale proposals must be
revalidated under the ledger lock. Only verified/integrated states release
ordinary dependencies.
"""
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
import re
import unicodedata

RISKS = {'low': 0, 'moderate': 1, 'high': 2, 'critical': 3}
READY_STATES = {'pending', 'ready', 'retry_ready'}
VERIFIED_STATES = {'verified', 'integrated'}
IMMUTABLE_STATES = VERIFIED_STATES | {'reserved', 'running', 'produced', 'review_pending', 'claimed'}
VALID_STATES = READY_STATES | IMMUTABLE_STATES | {'failed', 'blocked', 'cancelled', 'checkpointed'}
IDENTITY_FIELDS = ('id', 'objective', 'role', 'read_paths', 'write_paths',
                   'dependencies', 'acceptance', 'preserved', 'approved', 'risk',
                   'review_required', 'retry_limit', 'revision', 'review_of',
                   'review_revision', 'skills')


def _count(value, name, maximum=None):
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        raise ValueError(f'{name} must be a bounded nonnegative integer')
    return value


def _strings(value, label, *, empty=True):
    if not isinstance(value, (list, tuple)) or any(
            not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f'{label} must be a list of nonempty strings')
    if not empty and not value:
        raise ValueError(f'{label} must not be empty')
    return list(value)


def _path_key(path):
    return unicodedata.normalize('NFC', path).casefold()


def normalize_paths(paths, repo=None):
    """Canonical relative POSIX scopes. Resolve existing symlinks when repo is supplied."""
    root = Path(repo).resolve(strict=True) if repo is not None else None
    result = []
    for raw in _strings(paths, 'paths'):
        p = PurePosixPath(raw)
        if (p.is_absolute() or not p.parts or '..' in p.parts or
                str(p) == '.' or '\\' in raw or '\0' in raw or re.match(r'^[A-Za-z]:', raw)):
            raise ValueError('scope must be a bounded relative path')
        if root is not None:
            try:
                resolved = (root / str(p)).resolve()
                rel = resolved.relative_to(root)
            except (OSError, RuntimeError, ValueError) as exc:
                raise ValueError('symlink or path escapes repository') from exc
            if not rel.parts:
                raise ValueError('scope cannot own repository root')
            p = PurePosixPath(rel.as_posix())
        normalized = str(p)
        # Case-insensitive filesystems make case-only paths unsafe as separate leases.
        if _path_key(normalized) in [_path_key(x) for x in result]:
            raise ValueError('duplicate or ambiguous path scope')
        result.append(normalized)
    return result


def overlaps(left, right):
    a, b = PurePosixPath(_path_key(left)), PurePosixPath(_path_key(right))
    return a == b or a in b.parents or b in a.parents


def _scope(task, repo):
    if not isinstance(task, Mapping):
        raise ValueError('task or lease must be a mapping')
    write_values = task.get('write_paths', task.get('write_scope', task.get('files', [])))
    read_values = task.get('read_paths', task.get('read_scope', []))
    if 'files' in task and 'write_paths' in task:
        if normalize_paths(task['files'], repo) != normalize_paths(write_values, repo):
            raise ValueError('conflicting legacy and new write scopes')
    return {'read_paths': normalize_paths(read_values, repo),
            'write_paths': normalize_paths(write_values, repo)}


def conflicts(left, right):
    """Shared read/read is safe; read/write and descendant writers conflict."""
    return (
        any(overlaps(a, b) for a in left['write_paths']
            for b in right['write_paths'] + right['read_paths']) or
        any(overlaps(a, b) for a in left['read_paths'] for b in right['write_paths'])
    )


def _task_records(tasks):
    if isinstance(tasks, Mapping):
        entries = []
        for key, task in tasks.items():
            if not isinstance(task, Mapping) or task.get('id') != key:
                raise ValueError('task map key must match task id')
            entries.append(task)
        return entries
    if not isinstance(tasks, (list, tuple)):
        raise ValueError('tasks must be a list or id-keyed mapping')
    return list(tasks)


def _normalize_task(task, repo):
    if not isinstance(task, Mapping):
        raise ValueError('invalid task contract')
    required = ('id', 'objective', 'role', 'dependencies', 'acceptance',
                'preserved', 'retry_limit', 'approved')
    if any(k not in task for k in required):
        raise ValueError('incomplete task contract')
    for field in ('id', 'objective', 'role'):
        if not isinstance(task[field], str) or not task[field].strip():
            raise ValueError(f'empty {field}')
    if task['approved'] is not True:
        raise ValueError('task not preapproved')
    if not any(k in task for k in ('write_paths', 'write_scope', 'files')):
        raise ValueError('explicit write scope required (empty for read-only)')
    scope = _scope(task, repo)
    risk = task.get('risk', 'moderate')
    if risk not in RISKS:
        raise ValueError('invalid task risk')
    review_required = task.get('review_required', risk != 'low')
    if type(review_required) is not bool or (risk != 'low' and not review_required):
        raise ValueError('moderate/greater risk requires independent review')
    state = task.get('state', 'pending')
    if state not in VALID_STATES:
        raise ValueError(f'unsupported task state: {state}')
    retries = _count(task['retry_limit'], 'retry_limit')
    attempts = _count(task.get('attempt_number', 0), 'attempt_number')
    deps = _strings(task['dependencies'], 'dependencies')
    if len(set(deps)) != len(deps):
        raise ValueError('duplicate dependency ids')
    review_of = task.get('review_of')
    if review_of is not None and (not isinstance(review_of, str) or not review_of.strip()):
        raise ValueError('review_of must be a task id')
    if review_of is not None and scope['write_paths']:
        raise ValueError('review assignment must be read-only')
    review_revision = task.get('review_revision')
    if review_of is not None and (not isinstance(review_revision, str) or not review_revision.strip()):
        raise ValueError('review assignment must target an exact revision')
    if review_of in deps:
        raise ValueError('review target must not also be a verified dependency')
    revision = task.get('revision')
    if revision is not None and (not isinstance(revision, str) or not revision.strip()):
        raise ValueError('revision must be a nonempty string when supplied')
    return dict(task, **scope, dependencies=deps,
                acceptance=_strings(task['acceptance'], 'acceptance', empty=False),
                preserved=_strings(task['preserved'], 'preserved'),
                skills=_strings(task.get('skills', []), 'skills'), risk=risk,
                review_required=review_required, state=state, retry_limit=retries,
                attempt_number=attempts, revision=revision, review_of=review_of,
                review_revision=review_revision)


def _edges(graph):
    return {key: task['dependencies'] + ([task['review_of']] if task['review_of'] else [])
            for key, task in graph.items()}


def _topological(graph):
    edges = _edges(graph)
    indegree = {key: len(deps) for key, deps in edges.items()}
    successors = {key: [] for key in graph}
    for key, deps in edges.items():
        for dependency in deps:
            if dependency not in graph:
                raise ValueError(f'unknown dependency: {dependency}')
            successors[dependency].append(key)
    ready = sorted(k for k, degree in indegree.items() if degree == 0)
    ordered = []
    while ready:
        key = ready.pop(0)
        ordered.append(key)
        for successor in successors[key]:
            indegree[successor] -= 1
            if not indegree[successor]:
                ready.append(successor)
        ready.sort()
    if len(ordered) != len(graph):
        raise ValueError('dependency cycle')
    return ordered, successors


def validate_graph(tasks, repo=None, previous=None):
    """Normalize and check IDs, DAG, scopes and immutable completed/running contracts."""
    graph = {}
    for raw in _task_records(tasks):
        task = _normalize_task(raw, repo)
        if task['id'] in graph:
            raise ValueError('duplicate task id')
        graph[task['id']] = task
    _topological(graph)
    if previous is not None:
        old = validate_graph(previous, repo)
        for key, task in old.items():
            if task['state'] not in IMMUTABLE_STATES:
                continue
            if key not in graph or any(graph[key].get(f) != task.get(f) for f in IDENTITY_FIELDS):
                raise ValueError(f'cannot silently alter in-flight/verified contract: {key}')
            if task['state'] in VERIFIED_STATES and graph[key]['state'] not in VERIFIED_STATES:
                raise ValueError(f'cannot silently invalidate verification: {key}')
    return graph


def _ready(task, graph):
    if task['state'] not in READY_STATES:
        return False
    attempts = task['attempt_number']
    if attempts >= task['retry_limit'] + 1:
        return False
    if attempts and (task['state'] != 'retry_ready' or not any(
            task.get(field) for field in ('retry_evidence', 'retry_reason', 'new_evidence'))):
        return False
    if any(graph[dep]['state'] not in VERIFIED_STATES for dep in task['dependencies']):
        return False
    if task['review_of']:
        target = graph[task['review_of']]
        if target['state'] not in ('produced', 'review_pending'):
            return False
        if target.get('candidate_revision', target.get('produced_revision', target['revision'])) != task['review_revision']:
            return False
        # A coordinator still must check live reviewer identity and evidence.
        candidate = task.get('owner') or task.get('worker_id')
        implementer = target.get('worker_id') or target.get('owner')
        if candidate is not None and candidate == implementer:
            return False
    return True


def _ordered_ready(graph):
    ordered, successors = _topological(graph)
    distance = {}
    for key in reversed(ordered):
        distance[key] = 1 + max((distance[s] for s in successors[key]), default=0)
    return sorted((task for task in graph.values() if _ready(task, graph)),
                  key=lambda t: (not bool(t['review_of'] or t['role'] in ('sentinel', 'probe')),
                                 -RISKS[t['risk']], -distance[t['id']], t['id']))


def ready_queue(tasks, *, leases=(), repo=None):
    """Deterministic independent ready IDs; active/uncertain leases remain conflicts."""
    graph = validate_graph(tasks, repo)
    if not isinstance(leases, (list, tuple)):
        raise ValueError('leases must be an explicit list')
    occupied = [_scope(lease, repo) for lease in leases]
    claimed_ids = {lease.get('task_id') for lease in leases}
    selected = []
    for task in _ordered_ready(graph):
        if task['id'] in claimed_ids or any(conflicts(task, other) for other in occupied):
            continue
        selected.append(task['id'])
        occupied.append(task)
    return selected


def plan_admission(tasks, *, live_ceiling, counted_live, distinct_used, max_distinct,
                   leases=(), max_attempts, stop_reason=None, repo=None,
                   max_work_packages=None):
    """Return proposals, never reservations or permission to launch.

    The caller supplies an already-normalized run capacity and conservative
    occupied/reserved count. Account for attempts independently of worker IDs.
    """
    live_ceiling = _count(live_ceiling, 'live_ceiling', 128)
    counted_live = _count(counted_live, 'counted_live')
    distinct_used = _count(distinct_used, 'distinct_used')
    max_distinct = _count(max_distinct, 'max_distinct', 128)
    max_attempts = _count(max_attempts, 'max_attempts')
    graph = validate_graph(tasks, repo)
    if not isinstance(leases, (list, tuple)):
        raise ValueError('leases must be an explicit list')
    if len(leases) > counted_live:
        raise ValueError('live count understates active leases')
    if stop_reason is not None and (not isinstance(stop_reason, str) or not stop_reason.strip()):
        raise ValueError('stop_reason must be an explicit nonempty string')
    if max_work_packages is not None and len(graph) > _count(max_work_packages, 'max_work_packages'):
        stop_reason = stop_reason or 'approved work package ceiling exceeded'
    queue = ready_queue(graph, leases=leases, repo=repo)
    attempts_used = sum(task['attempt_number'] for task in graph.values())
    free = max(0, live_ceiling - counted_live)
    # Actual distinct IDs are separate from unresolved reservations. Charge
    # every unknown reservation conservatively without reporting it as a worker.
    reserved_unknown = sum(not lease.get('worker_id') for lease in leases)
    unrepresented = counted_live - len(leases)
    if unrepresented:
        stop_reason = stop_reason or 'live worker scopes unknown; reconcile leases'
    remaining_distinct = max(0, max_distinct - distinct_used - reserved_unknown - unrepresented)
    remaining_attempts = max(0, max_attempts - attempts_used)
    admission = min(free, remaining_distinct, remaining_attempts, len(queue))
    if stop_reason:
        admission = 0
    reason = stop_reason
    if not reason and not admission:
        if remaining_attempts == 0:
            reason = 'attempt budget exhausted'
        elif remaining_distinct == 0:
            reason = 'distinct worker budget exhausted'
        elif free == 0:
            reason = 'no free verified native capacity'
        elif not queue:
            reason = 'no independent ready work; wait, revalidate or checkpoint'
    return {'candidate_ids': queue[:admission], 'ready_ids': queue,
            'admissible_new_workers': admission, 'counted_live': counted_live,
            'free_slots': free, 'distinct_used': distinct_used,
            'remaining_distinct_workers': remaining_distinct,
            'unknown_reservations': reserved_unknown + unrepresented,
            'attempts_used': attempts_used, 'remaining_attempts': remaining_attempts,
            'stop_reason': reason, 'proposal_only': True}
