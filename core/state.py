"""Atomic local task ledger. Cooperating callers only, not a sandbox."""
import contextlib
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import tempfile
import unicodedata

from .host_contract import lifecycle_observation, NATIVE_SOURCES


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextlib.contextmanager
def locked(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + '.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def overlap(a, b):
    a, b = Path(a), Path(b)
    return a == b or a in b.parents or b in a.parents


def validate_task(task):
    required = ('id', 'objective', 'role', 'files', 'dependencies', 'acceptance',
                'preserved', 'retry_limit', 'approved')
    if any(k not in task for k in required):
        raise ValueError('incomplete task contract')
    if not task['id'] or not task['objective'] or not task['acceptance']:
        raise ValueError('empty task contract')
    if task['approved'] is not True or type(task['retry_limit']) is not int or task['retry_limit'] < 0:
        raise ValueError('task is not preapproved or retry limit invalid')
    for file in task['files']:
        p = Path(file)
        if p.is_absolute() or '..' in p.parts or not p.parts or str(p) == '.':
            raise ValueError('files must be bounded relative paths')


class Ledger:
    def __init__(self, path, capacity=2):
        if type(capacity) is not int or not 0 <= capacity <= 6:
            raise ValueError('capacity must be 0..6')
        self.path, self.capacity = Path(path), capacity

    def read(self):
        data = json.loads(self.path.read_text()) if self.path.exists() else {'tasks': {}, 'workers': {}}
        if data.get('schema', 1) != 1:
            raise ValueError('elastic ledger requires explicit schema-2 policy')
        return data

    def add(self, task):
        validate_task(task)
        with locked(self.path):
            data = self.read()
            if task['id'] in data['tasks']:
                raise ValueError('duplicate task')
            if any(d not in data['tasks'] for d in task['dependencies']):
                raise ValueError('unknown dependency; add dependencies first')
            data['tasks'][task['id']] = dict(task, state='pending', owner=None)
            atomic_json(self.path, data)

    def claim(self, task_id, owner, role, adapter='native', parent='overseer'):
        if parent != 'overseer' or adapter != 'native':
            raise ValueError('recursive or unsupported provider dispatch blocked')
        if not owner or owner == 'overseer':
            raise ValueError('worker identity required')
        with locked(self.path):
            data = self.read()
            task = data['tasks'][task_id]
            if task['state'] != 'pending' or task['role'] != role:
                raise ValueError('task unavailable or role mismatch')
            if any(data['tasks'][d]['state'] != 'verified' for d in task['dependencies']):
                raise ValueError('dependency unverified')
            active = {k: v for k, v in data['workers'].items() if v != 'terminated'}
            if owner in active or len(active) >= self.capacity:
                raise ValueError('capacity exhausted or owner already active')
            for other in data['tasks'].values():
                owns_files = other['owner'] is not None and data['workers'].get(other['owner']) != 'terminated'
                if owns_files and any(overlap(a, b) for a in task['files'] for b in other['files']):
                    raise ValueError('overlapping ownership')
            data['workers'][owner] = 'active'
            task.update(state='claimed', owner=owner)
            atomic_json(self.path, data)

    def finish(self, task_id, owner, evidence, reviewer=None, substantial=True):
        with locked(self.path):
            data = self.read()
            task = data['tasks'][task_id]
            if task['state'] != 'claimed' or task['owner'] != owner:
                raise ValueError('not task owner')
            if not evidence or (substantial and (not reviewer or reviewer == owner)):
                raise ValueError('independent verification evidence required')
            task.update(state='verified', evidence=evidence, reviewer=reviewer)
            # Completion is not evidence of native termination; slot stays reserved.
            data['workers'][owner] = 'termination-unconfirmed'
            atomic_json(self.path, data)

    def terminated(self, owner, host_evidence):
        if not host_evidence:
            raise ValueError('host termination evidence required')
        with locked(self.path):
            data = self.read()
            if any(t['state'] == 'claimed' and t['owner'] == owner for t in data['tasks'].values()):
                raise ValueError('unfinished task; checkpoint before terminating')
            if owner not in data['workers']:
                raise ValueError('unknown worker')
            data['workers'][owner] = 'terminated'
            atomic_json(self.path, data)



ELASTIC_SCHEMA = 2
ELASTIC_POLICY = '4.5'
ELASTIC_HARD_CAP = 128
_COUNTED_STATES = frozenset({
    'reserved', 'starting', 'active', 'termination_pending', 'termination_unconfirmed'
})
_DONE_STATES = frozenset({'verified', 'integrated'})
_TASK_STATES = frozenset({'pending', 'ready', 'reserved', 'running', 'review_pending',
                         'verified', 'integrated', 'failed', 'retry_ready', 'checkpointed'})


def _identity(value, label):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(label + ' must be a nonempty, unambiguous string')
    return value


def _evidence(value):
    if not value:
        raise ValueError('observed evidence required')
    # Validate before mutating the working copy; evidence is persisted verbatim.
    try:
        json.dumps(value, allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise ValueError('evidence must be finite JSON data') from exc
    return value


def _successful_evidence(value):
    _evidence(value)
    if isinstance(value, dict):
        for key in ('exit_code', 'test_exit_code'):
            if key in value and (type(value[key]) is not int or value[key] != 0):
                raise ValueError('failed or invalid acceptance exit code')
    return value


def _host_evidence(value, status, worker_id=None, *, release=False):
    """Require typed, identity-bound host evidence before changing a live slot.

    Synthetic evidence is explicitly labeled for offline tests; authentication
    of actual native observations remains the Overseer's responsibility.
    """
    _evidence(value)
    observation = lifecycle_observation(value)
    if (observation['status'] != status or observation['verified'] is not True or
            observation['worker_id'] != worker_id or
            (release and observation['releasable'] is not True)):
        raise ValueError('verified host lifecycle evidence does not match transition')
    if status == 'active' and value.get('worker_started') is False:
        raise ValueError('contradictory native worker observation')
    return value


def _review_observation(value, reviewer, revision, passed):
    """Independent QA evidence must identify the actual reviewer and exact artifact."""
    _identity(reviewer, 'reviewer identity')
    _identity(revision, 'reviewed revision')
    _evidence(value)
    if (not isinstance(value, dict) or value.get('source') not in NATIVE_SOURCES + ('human_reviewer',) or
            value.get('verified') is not True or value.get('independent') is not True or
            value.get('reviewer_id') != reviewer or value.get('revision') != revision or
            not isinstance(value.get('evidence'), str) or not value['evidence'].strip()):
        raise ValueError('typed verified independent review evidence required')
    if passed:
        _successful_evidence(value)
        codes = [value[key] for key in ('exit_code', 'test_exit_code') if key in value]
        if not codes:
            raise ValueError('successful verification must record acceptance exit code')
    return value


def _scope_key(path):
    # Conservative on case-insensitive and Unicode-normalizing file systems.
    return unicodedata.normalize('NFC', path).casefold()


def scope_overlap(a, b):
    return overlap(_scope_key(a), _scope_key(b))


def normalize_paths(repo, paths):
    """Canonicalize relative leases under a real repository, including symlinks."""
    if not isinstance(paths, (list, tuple)):
        raise ValueError('scope must be a path array')
    repo = Path(repo).resolve(strict=True)
    if not repo.is_dir():
        raise ValueError('repository must be a directory')
    result = []
    for file in paths:
        if (not isinstance(file, str) or not file or '\x00' in file or '\\' in file or
                re.match(r'^[A-Za-z]:', file)):
            raise ValueError('scope must be unambiguous relative POSIX paths')
        path = Path(file)
        if path.is_absolute() or '..' in path.parts or not path.parts or str(path) == '.':
            raise ValueError('scope must be bounded relative paths')
        try:
            resolved = (repo / path).resolve()
        except (RuntimeError, OSError) as exc:
            raise ValueError('invalid scope resolution') from exc
        if repo not in resolved.parents:
            raise ValueError('scope escapes repository')
        relative = resolved.relative_to(repo).as_posix()
        if any(_scope_key(relative) == _scope_key(other) for other in result):
            raise ValueError('duplicate or ambiguous case/Unicode-equivalent scope')
        result.append(relative)
    return sorted(result)


def normalize_elastic_task(task, repo):
    """Validate a schema-2 bounded contract before it can acquire leases."""
    if not isinstance(task, dict):
        raise ValueError('task must be a contract object')
    required = ('id', 'objective', 'role', 'read_paths', 'write_paths', 'dependencies',
                'acceptance', 'preserved', 'retry_limit', 'approved', 'review_required', 'revision')
    if any(key not in task for key in required):
        raise ValueError('incomplete elastic task contract')
    for key in ('id', 'objective', 'role', 'revision'):
        _identity(task[key], key)
    if task['approved'] is not True or type(task['retry_limit']) is not int or task['retry_limit'] < 0:
        raise ValueError('task is not preapproved or retry limit invalid')
    if type(task['review_required']) is not bool:
        raise ValueError('review_required must be boolean')
    risk = task.get('risk', 'moderate')
    if risk not in ('low', 'moderate', 'high', 'critical'):
        raise ValueError('unknown task risk')
    if risk != 'low' and not task['review_required']:
        raise ValueError('independent review required for substantial risk')
    for key in ('dependencies', 'acceptance', 'preserved'):
        if not isinstance(task[key], (list, tuple)):
            raise ValueError(key + ' must be an array')
        for value in task[key]:
            _identity(value, key)
    if not task['acceptance'] or len(set(task['dependencies'])) != len(task['dependencies']):
        raise ValueError('acceptance required and dependencies must be unique')
    if task['id'] in task['dependencies']:
        raise ValueError('self dependency')
    if task.get('review_of') is not None or task.get('review_revision') is not None:
        _identity(task.get('review_of'), 'review target')
        _identity(task.get('review_revision'), 'review revision')
        if task['review_of'] == task['id']:
            raise ValueError('self review task')
    # Do not accept caller-supplied lifecycle or assignment state.
    forbidden = ('state', 'owner', 'worker_id', 'attempt_id', 'attempt_number',
                 'evidence', 'candidate_revision', 'reviewer', 'review_evidence',
                 'integration_evidence', 'failure_evidence', 'retry_evidence', 'slot_state', 'spawn_evidence',
                 'termination_evidence', 'checkpoint_evidence', 'review_passed', 'reviewed_revision')
    # Templates can carry blank initial IDs and zero; no imported state.
    for key in forbidden:
        if key not in task:
            continue
        value = task[key]
        if key == 'state' and value == 'pending':
            continue
        if key == 'attempt_number' and type(value) is int and value == 0:
            continue
        if value is not None:
            raise ValueError('caller cannot supply lifecycle: ' + key)
    if task.get('assignment_id') is not None:
        raise ValueError('caller cannot supply assignment id')
    result = {k: v for k, v in task.items() if k not in forbidden and k != 'assignment_id'}
    result.update(read_paths=normalize_paths(repo, task['read_paths']),
                  write_paths=normalize_paths(repo, task['write_paths']),
                  dependencies=list(task['dependencies']), acceptance=list(task['acceptance']),
                  preserved=list(task['preserved']), risk=risk)
    if task.get('review_of') is not None:
        if result['write_paths']:
            raise ValueError('review assignment must be read-only')
        if task['review_of'] in task['dependencies']:
            raise ValueError('review target cannot also be a verified dependency')
    return result


def _validate_policy(policy, capacity):
    required = ('schema', 'policy_version', 'approved', 'max_parallel', 'max_distinct_workers')
    if not isinstance(policy, dict) or set(policy) != set(required):
        raise ValueError('explicit versioned elastic policy is required')
    if (type(policy['schema']) is not int or policy['schema'] != ELASTIC_SCHEMA or
            policy['policy_version'] != ELASTIC_POLICY or policy['approved'] is not True):
        raise ValueError('elastic policy unapproved or unsupported')
    for key in ('max_parallel', 'max_distinct_workers'):
        if type(policy[key]) is not int or not 1 <= policy[key] <= ELASTIC_HARD_CAP:
            raise ValueError('invalid elastic policy cap: ' + key)
    if (type(capacity) is not int or not 0 <= capacity <= policy['max_parallel'] or
            capacity > policy['max_distinct_workers']):
        raise ValueError('capacity exceeds approved elastic limits')
    return dict(policy)


class ElasticLedger:
    """Schema-2 local ledger. Explicit policy/capacity; no native launch or consent authority.

    The Overseer supplies independently verified resource authorization and host
    observations. The ledger serializes reservations/ownership and never infers
    native termination from worker messages, elapsed time or a missing callback.
    Legacy files are deliberately not silently opened or upgraded.
    """
    def __init__(self, path, capacity, policy, repo):
        self.path = Path(path)
        self.capacity = capacity
        self.policy = _validate_policy(policy, capacity)
        self.repo = Path(repo).resolve(strict=True)
        if not self.repo.is_dir():
            raise ValueError('repository must be a directory')

    def _empty(self):
        return {'schema': ELASTIC_SCHEMA, 'repo': str(self.repo), 'policy': self.policy,
                'tasks': {}, 'attempts': {}, 'peak_live': 0}

    def read(self):
        data = json.loads(self.path.read_text()) if self.path.exists() else self._empty()
        if (not isinstance(data, dict) or data.get('schema') != ELASTIC_SCHEMA or
                data.get('repo') != str(self.repo) or data.get('policy') != self.policy):
            raise ValueError('ledger schema, repository or policy differs; explicit review required')
        _validate_policy(data.get('policy'), self.capacity)
        if not isinstance(data.get('tasks'), dict) or not isinstance(data.get('attempts'), dict):
            raise ValueError('invalid elastic ledger')
        if type(data.get('peak_live')) is not int or not 0 <= data['peak_live'] <= ELASTIC_HARD_CAP:
            raise ValueError('invalid elastic metrics')
        # Invalid on-disk states must fail closed rather than disappear from
        # counted-live/lease accounting. Validate all identities and reverse
        # pointers before the next atomic admission.
        for ident, task in data['tasks'].items():
            if (not isinstance(task, dict) or task.get('id') != ident or
                    task.get('state') not in _TASK_STATES or
                    type(task.get('attempt_number')) is not int or
                    type(task.get('retry_limit')) is not int or
                    not 0 <= task['attempt_number'] <= task['retry_limit'] + 1):
                raise ValueError('invalid persisted task state')
            attempt_id = task.get('attempt_id')
            if ((task['attempt_number'] == 0) != (attempt_id is None) or
                    (task['state'] in ('pending', 'ready')) != (attempt_id is None)):
                raise ValueError('invalid task attempt pointer')
            if attempt_id is not None:
                attempt = data['attempts'].get(attempt_id)
                if (not isinstance(attempt, dict) or attempt.get('task_id') != ident or
                        attempt.get('attempt_number') != task['attempt_number']):
                    raise ValueError('invalid task attempt pointer')
                if task['state'] == 'retry_ready' and attempt.get('slot_state') != 'terminated':
                    raise ValueError('retry cannot bypass unresolved termination')
                if task['state'] in _DONE_STATES | {'review_pending'}:
                    if (not task.get('candidate_revision') or task['candidate_revision'] !=
                            attempt.get('candidate_revision')):
                        raise ValueError('candidate revision missing or changed')
                    _successful_evidence(attempt.get('evidence'))
                    if task['state'] in _DONE_STATES and task.get('review_required') is True:
                        if attempt.get('review_passed') is not True:
                            raise ValueError('verified dependency missing passing review')
                        _review_observation(attempt.get('review_evidence'), attempt.get('reviewer'),
                                            task['candidate_revision'], True)
                    if task['state'] == 'integrated' and attempt.get('slot_state') != 'terminated':
                        raise ValueError('integrated task still owns live slot')
        for ident, attempt in data['attempts'].items():
            if (not isinstance(attempt, dict) or attempt.get('attempt_id') != ident or
                    attempt.get('slot_state') not in _COUNTED_STATES | {'terminated'} or
                    attempt.get('task_id') not in data['tasks'] or
                    not isinstance(attempt.get('read_paths'), list) or
                    not isinstance(attempt.get('write_paths'), list)):
                raise ValueError('invalid persisted attempt state')
            _identity(attempt.get('owner'), 'persisted reservation owner')
            if attempt.get('worker_id') is not None:
                _identity(attempt['worker_id'], 'persisted worker identity')
                _host_evidence(attempt.get('spawn_evidence'), 'active', attempt['worker_id'])
            if attempt['slot_state'] == 'terminated':
                status = 'denied' if attempt.get('worker_id') is None else 'terminated'
                _host_evidence(attempt.get('termination_evidence'), status,
                               attempt.get('worker_id'), release=True)
            if (attempt['slot_state'] in ('active', 'termination_pending') and
                    attempt.get('worker_id') is None):
                raise ValueError('live worker identity missing')
            if (attempt['slot_state'] in _COUNTED_STATES and
                    data['tasks'][attempt['task_id']].get('attempt_id') != ident):
                raise ValueError('unreconciled historical attempt')
        active = self._live(data)
        if (len(active) > data['peak_live'] or
                len({a['owner'] for a in active}) != len(active) or
                len({a['worker_id'] for a in active if a['worker_id'] is not None}) !=
                sum(a['worker_id'] is not None for a in active)):
            raise ValueError('invalid persisted live-worker accounting')
        return data

    @staticmethod
    def _live(data):
        return [attempt for attempt in data['attempts'].values()
                if attempt['slot_state'] in _COUNTED_STATES]

    @staticmethod
    def _distinct(data):
        # A reservation without returned identity may still be a real worker.
        return {a['worker_id'] for a in data['attempts'].values() if a['worker_id'] is not None}

    def leases(self):
        return self._live(self.read())

    def metrics(self):
        data = self.read()
        live = self._live(data)
        synthetic_workers = {a['worker_id'] for a in data['attempts'].values()
                             if a['worker_id'] is not None and
                             a['spawn_evidence']['source'] == 'synthetic'}
        native_workers = {a['worker_id'] for a in data['attempts'].values()
                          if a['worker_id'] is not None and
                          a['spawn_evidence']['source'] != 'synthetic'}
        return {'counted_live': len(live), 'distinct_used': len(self._distinct(data)),
                'synthetic_distinct_used': len(synthetic_workers),
                'native_distinct_used': len(native_workers),
                'unknown_reservations': sum(a['worker_id'] is None for a in live),
                'peak_live': data['peak_live'], 'attempts': len(data['attempts']),
                'verified': sum(t['state'] in _DONE_STATES for t in data['tasks'].values())}

    def _save(self, data):
        data['peak_live'] = max(data['peak_live'], len(self._live(data)))
        atomic_json(self.path, data)

    def migrate_pending_legacy(self, revision, evidence):
        """Explicit upgrade of untouched legacy work with byte-for-byte backup.

        Active or historically executed legacy files remain usable via Ledger.
        They require manual review rather than treating unversioned historical
        verification or worker identity as schema-2 evidence.
        """
        _identity(revision, 'revalidated repository revision')
        _evidence(evidence)
        with locked(self.path):
            if not self.path.exists():
                raise ValueError('no legacy file to migrate')
            raw = self.path.read_bytes()
            legacy = json.loads(raw)
            if (legacy.get('schema', 1) != 1 or not isinstance(legacy.get('tasks'), dict) or
                    not isinstance(legacy.get('workers'), dict) or legacy['workers'] or any(
                    task.get('state') != 'pending' or task.get('owner') is not None
                    for task in legacy['tasks'].values())):
                raise ValueError('legacy history or active work requires independent reconciliation')
            data = self._empty()
            for ident, old in legacy['tasks'].items():
                validate_task(old)
                if ident != old['id']:
                    raise ValueError('invalid legacy identity')
                contract = {k: old[k] for k in ('id', 'objective', 'role', 'dependencies', 'acceptance',
                                                'preserved', 'retry_limit', 'approved')}
                contract.update(read_paths=[], write_paths=old['files'], risk='moderate',
                                review_required=True, revision=revision)
                task = normalize_elastic_task(contract, self.repo)
                if any(dep not in legacy['tasks'] for dep in task['dependencies']):
                    raise ValueError('unknown legacy dependency')
                data['tasks'][ident] = dict(task, state='pending', owner=None, attempt_id=None,
                                           attempt_number=0, assignment_id=None)
            # Verify acyclicity even if the legacy file was hand-edited.
            remaining = set(data['tasks'])
            while remaining:
                ready = {ident for ident in remaining if not remaining.intersection(
                    data['tasks'][ident]['dependencies'])}
                if not ready:
                    raise ValueError('cyclic legacy dependency')
                remaining.difference_update(ready)
            backup = self.path.with_name(self.path.name + '.schema1.bak')
            if backup.exists() or backup.is_symlink():
                raise ValueError('legacy backup already exists')
            # Exact-byte backup, exclusive creation; the original is unchanged
            # if backup or later replacement fails.
            fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            data['migration'] = {'legacy_sha256': hashlib.sha256(raw).hexdigest(),
                                 'evidence': evidence, 'revision': revision}
            self._save(data)
            return backup

    def add(self, task):
        task = normalize_elastic_task(task, self.repo)
        with locked(self.path):
            data = self.read()
            if task['id'] in data['tasks']:
                raise ValueError('duplicate task')
            if any(dep not in data['tasks'] for dep in task['dependencies']):
                raise ValueError('unknown dependency; add dependencies first')
            if task.get('review_of') is not None and task['review_of'] not in data['tasks']:
                raise ValueError('unknown review target')
            data['tasks'][task['id']] = dict(task, state='pending', owner=None,
                                            attempt_id=None, attempt_number=0, assignment_id=None)
            self._save(data)

    def add_graph(self, tasks):
        """Initialize an untouched ledger atomically from a validated DAG.

        No imported run state, reservations, or evidence are accepted. All
        dependencies and review targets must exist, and review edges count
        when detecting cycles.
        """
        if isinstance(tasks, dict):
            records = []
            for key, record in tasks.items():
                if not isinstance(record, dict) or record.get('id') != key:
                    raise ValueError('graph key must match task id')
                records.append(record)
        elif isinstance(tasks, (list, tuple)):
            records = tasks
        else:
            raise ValueError('graph must be a contract array or id-keyed object')
        if not records:
            raise ValueError('empty graph')
        with locked(self.path):
            data = self.read()
            if data['tasks'] or data['attempts']:
                raise ValueError('graph initialization requires empty ledger')
            graph = {}
            for record in records:
                task = normalize_elastic_task(record, self.repo)
                ident = task['id']
                if ident in graph:
                    raise ValueError('duplicate graph task id')
                graph[ident] = dict(task, state='pending', owner=None, attempt_id=None,
                                    attempt_number=0, assignment_id=None)
            edges = {ident: set(task['dependencies'] + ([task['review_of']] if task.get('review_of') else []))
                     for ident, task in graph.items()}
            if any(not deps.issubset(graph) for deps in edges.values()):
                raise ValueError('unknown dependency or review target')
            unresolved = set(graph)
            while unresolved:
                ready = {ident for ident in unresolved if not unresolved.intersection(edges[ident])}
                if not ready:
                    raise ValueError('dependency or review cycle')
                unresolved.difference_update(ready)
            data['tasks'] = graph
            self._save(data)

    @staticmethod
    def _current(data, task_id, attempt_id):
        if task_id not in data['tasks'] or attempt_id not in data['attempts']:
            raise ValueError('unknown task or attempt')
        task, attempt = data['tasks'][task_id], data['attempts'][attempt_id]
        if task['attempt_id'] != attempt_id or attempt['task_id'] != task_id:
            raise ValueError('stale or foreign attempt')
        return task, attempt

    @staticmethod
    def _worker(attempt, worker_id):
        if attempt['worker_id'] != worker_id or worker_id is None:
            raise ValueError('wrong or unconfirmed worker identity')

    @staticmethod
    def _review_target(data, task):
        target_id = task.get('review_of')
        if target_id is None:
            return None
        target = data['tasks'].get(target_id)
        if (not target or target['state'] != 'review_pending' or
                target.get('candidate_revision') != task.get('review_revision')):
            raise ValueError('review target is not awaiting review of exact candidate')
        return data['attempts'][target['attempt_id']]

    def reserve(self, task_id, attempt_id, owner, role, adapter='native', parent='overseer',
                *, max_attempts=None, max_work_packages=None, expected_counted_live=None,
                max_distinct_workers=None):
        for key, value in (('max_attempts', max_attempts), ('max_work_packages', max_work_packages),
                           ('expected_counted_live', expected_counted_live),
                           ('max_distinct_workers', max_distinct_workers)):
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(key + ' must be a nonnegative integer or None')
        if parent != 'overseer' or adapter != 'native':
            raise ValueError('recursive or unsupported provider dispatch blocked')
        _identity(attempt_id, 'attempt_id')
        _identity(owner, 'owner')
        if owner == 'overseer':
            raise ValueError('worker identity required')
        with locked(self.path):
            data = self.read()
            if task_id not in data['tasks'] or attempt_id in data['attempts']:
                raise ValueError('unknown task or duplicate attempt')
            task = data['tasks'][task_id]
            if task['state'] not in ('pending', 'ready', 'retry_ready') or task['role'] != role:
                raise ValueError('task unavailable or role mismatch')
            if task['attempt_number'] >= task['retry_limit'] + 1:
                raise ValueError('retry limit exhausted')
            if any(data['tasks'][dep]['state'] not in _DONE_STATES for dep in task['dependencies']):
                raise ValueError('dependency unverified')
            target = self._review_target(data, task)
            if target and owner in (target['owner'], target['worker_id']):
                raise ValueError('implementer cannot reserve its own review')
            # Recheck path resolution because the repository can change between add and reserve.
            reads = normalize_paths(self.repo, task['read_paths'])
            writes = normalize_paths(self.repo, task['write_paths'])
            if reads != task['read_paths'] or writes != task['write_paths']:
                raise ValueError('scope resolution changed; revalidate contract')
            active = self._live(data)
            if max_attempts is not None and len(data['attempts']) >= max_attempts:
                raise ValueError('approved attempt budget exhausted')
            if max_work_packages is not None and len(data['tasks']) > max_work_packages:
                raise ValueError('approved work package budget exceeded')
            if expected_counted_live is not None and len(active) != expected_counted_live:
                raise ValueError('stale live-worker preflight; recompute admission')
            if any(a['owner'] == owner or a['worker_id'] == owner for a in active):
                raise ValueError('reservation or worker already active')
            if len(active) >= self.capacity:
                raise ValueError('capacity exhausted')
            potential_distinct = len(self._distinct(data)) + sum(a['worker_id'] is None for a in active)
            distinct_cap = self.policy['max_distinct_workers']
            if max_distinct_workers is not None:
                distinct_cap = min(distinct_cap, max_distinct_workers)
            if potential_distinct >= distinct_cap:
                raise ValueError('distinct-worker budget exhausted')
            for other in active:
                if (normalize_paths(self.repo, other['read_paths']) != other['read_paths'] or
                        normalize_paths(self.repo, other['write_paths']) != other['write_paths']):
                    raise ValueError('live scope resolution changed; reconcile before new admission')
                if (any(scope_overlap(a, b) for a in writes
                        for b in other['read_paths'] + other['write_paths']) or
                        any(scope_overlap(a, b) for a in reads for b in other['write_paths'])):
                    raise ValueError('overlapping lease')
            attempt = {'attempt_id': attempt_id, 'task_id': task_id, 'owner': owner,
                       'worker_id': None, 'slot_state': 'reserved', 'revision': task['revision'],
                       'read_paths': reads, 'write_paths': writes, 'attempt_number': task['attempt_number'] + 1}
            data['attempts'][attempt_id] = attempt
            for key in ('candidate_revision', 'evidence', 'reviewer', 'review_evidence',
                        'failure_evidence', 'integration_evidence'):
                task.pop(key, None)
            task.update(state='reserved', owner=owner, attempt_id=attempt_id, assignment_id=attempt_id,
                        attempt_number=attempt['attempt_number'])
            self._save(data)
            return dict(attempt)

    def reconcile_spawn(self, task_id, attempt_id, status, worker_id=None, evidence=None):
        if status not in ('attached', 'denied', 'unknown', 'starting'):
            raise ValueError('unknown spawn status')
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            if task['state'] not in ('reserved', 'checkpointed') or attempt['worker_id'] is not None or attempt['slot_state'] not in (
                    'reserved', 'starting', 'termination_unconfirmed'):
                raise ValueError('attempt no longer awaiting spawn')
            checkpointed = task['state'] == 'checkpointed'
            if status == 'attached':
                _identity(worker_id, 'native worker_id')
                _host_evidence(evidence, 'active', worker_id)
                if worker_id == 'overseer' or any(a['attempt_id'] != attempt_id and (
                        a['worker_id'] == worker_id or a['owner'] == worker_id)
                        for a in self._live(data)):
                    raise ValueError('native worker identity already live or forbidden')
                # Unknown reservations were already counted conservatively.
                # If host unexpectedly supplies the implementer for a review,
                # record the real worker and retain its lease until it stops.
                review_error = False
                if task.get('review_of') is not None and not checkpointed:
                    try:
                        target = self._review_target(data, task)
                        review_error = worker_id in (target['owner'], target['worker_id'])
                    except ValueError:
                        review_error = True
                attempt.update(worker_id=worker_id,
                               slot_state='termination_pending' if checkpointed or review_error else 'active',
                               spawn_evidence=evidence)
                if review_error:
                    task.update(state='checkpointed', checkpoint_evidence='host review identity or candidate became invalid')
                    self._save(data)
                    raise ValueError('independent review identity/candidate invalid; worker slot retained')
                if not checkpointed:
                    task.update(state='running')
            elif status == 'denied':
                if worker_id is not None or attempt['worker_id'] is not None:
                    raise ValueError('denial must establish no worker started')
                _host_evidence(evidence, 'denied', release=True)
                attempt.update(slot_state='terminated', termination_evidence=evidence)
                if not checkpointed:
                    task.update(state='failed', failure_evidence=evidence)
            else:
                if worker_id is not None:
                    raise ValueError('reconcile a returned worker identity explicitly')
                if evidence is not None:
                    _evidence(evidence)
                attempt.update(slot_state='starting' if status == 'starting' else 'termination_unconfirmed',
                               spawn_evidence=evidence)
            self._save(data)

    def produce(self, task_id, attempt_id, worker_id, evidence, revision):
        _identity(revision, 'candidate revision')
        _successful_evidence(evidence)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            self._worker(attempt, worker_id)
            if task['state'] != 'running' or attempt['slot_state'] != 'active':
                raise ValueError('attempt is not producing')
            attempt.update(candidate_revision=revision, evidence=evidence, slot_state='termination_pending')
            task.update(state='review_pending' if task['review_required'] else 'verified',
                        candidate_revision=revision, evidence=evidence)
            self._save(data)

    def review(self, task_id, attempt_id, reviewer_id, revision, passed, evidence):
        _identity(reviewer_id, 'reviewer_id')
        _identity(revision, 'reviewed revision')
        if type(passed) is not bool:
            raise ValueError('review result must be boolean')
        _review_observation(evidence, reviewer_id, revision, passed)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            if task['state'] != 'review_pending':
                raise ValueError('candidate not awaiting review')
            if reviewer_id in (attempt['owner'], attempt['worker_id']):
                raise ValueError('worker cannot self review')
            if revision != attempt.get('candidate_revision'):
                raise ValueError('review must target exact candidate revision')
            # Direct independent evidence may be supplied by the Overseer;
            # when an explicit ledger review package exists, bind the reviewer
            # to its actual returned native identity and completed evidence.
            review_jobs = [job for job in data['tasks'].values()
                           if job.get('review_of') == task_id and job.get('review_revision') == revision]
            if review_jobs:
                acceptable_states = _DONE_STATES if passed else _DONE_STATES | {'failed'}
                if not any(job['state'] in acceptable_states and
                           job.get('attempt_id') in data['attempts'] and
                           data['attempts'][job['attempt_id']]['worker_id'] == reviewer_id
                           for job in review_jobs):
                    raise ValueError('review must come from completed independently assigned review worker')
            attempt.update(reviewer=reviewer_id, review_evidence=evidence, review_passed=passed,
                           reviewed_revision=revision)
            task.update(state='verified' if passed else 'failed', reviewer=reviewer_id,
                        review_evidence=evidence)
            if not passed:
                task['failure_evidence'] = evidence
            self._save(data)

    def reconcile_termination(self, task_id, attempt_id, worker_id, status, evidence=None):
        if status not in ('terminated', 'unknown', 'active', 'pending'):
            raise ValueError('unknown termination status')
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            self._worker(attempt, worker_id)
            if attempt['slot_state'] not in _COUNTED_STATES:
                raise ValueError('attempt no longer owns a live slot')
            if evidence is not None:
                _evidence(evidence)
            if status == 'terminated':
                _host_evidence(evidence, 'terminated', worker_id, release=True)
                if task['state'] == 'running':
                    raise ValueError('unfinished task; fail or checkpoint first')
                attempt.update(slot_state='terminated', termination_evidence=evidence)
            else:
                if status == 'active':
                    _host_evidence(evidence, 'active', worker_id)
                attempt.update(slot_state={'unknown': 'termination_unconfirmed',
                                           'active': 'active', 'pending': 'termination_pending'}[status],
                               termination_evidence=evidence)
            self._save(data)

    def fail(self, task_id, attempt_id, worker_id, evidence):
        _evidence(evidence)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            self._worker(attempt, worker_id)
            if task['state'] != 'running' or attempt['slot_state'] not in _COUNTED_STATES:
                raise ValueError('task is not running')
            attempt.update(failure_evidence=evidence, slot_state='termination_pending')
            task.update(state='failed', failure_evidence=evidence)
            self._save(data)

    def checkpoint_task(self, task_id, attempt_id, evidence):
        """Stop admission for the affected attempt; retain its unresolved leases."""
        _evidence(evidence)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            if task['state'] not in ('running', 'reserved') or attempt['slot_state'] not in _COUNTED_STATES:
                raise ValueError('attempt is not active')
            task.update(state='checkpointed', checkpoint_evidence=evidence)
            attempt.update(slot_state='termination_unconfirmed', checkpoint_evidence=evidence)
            self._save(data)

    def retry(self, task_id, attempt_id, evidence):
        _evidence(evidence)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            if task['state'] != 'failed' or attempt['slot_state'] != 'terminated':
                raise ValueError('failed attempt must be confirmed terminated')
            if task['attempt_number'] >= task['retry_limit'] + 1:
                raise ValueError('retry limit exhausted')
            if (evidence == task.get('failure_evidence') or any(
                    a['task_id'] == task_id and evidence == a.get('retry_evidence')
                    for a in data['attempts'].values())):
                raise ValueError('retry requires new evidence')
            attempt['retry_evidence'] = evidence
            task.update(state='retry_ready', retry_evidence=evidence)
            self._save(data)

    def integrate(self, task_id, attempt_id, revision, evidence):
        _successful_evidence(evidence)
        with locked(self.path):
            data = self.read()
            task, attempt = self._current(data, task_id, attempt_id)
            if task['state'] != 'verified' or revision != attempt.get('candidate_revision'):
                raise ValueError('only exact verified candidate may integrate')
            if attempt['slot_state'] != 'terminated':
                raise ValueError('worker may still modify candidate paths')
            task.update(state='integrated', integration_evidence=evidence)
            self._save(data)


def checkpoint(repo, files, **context):
    repo = Path(repo).resolve()
    hashes = {}
    for file in files:
        p = (repo / file).resolve()
        if repo not in p.parents or not p.is_file():
            raise ValueError('checkpoint files must exist inside repository')
        hashes[str(p.relative_to(repo))] = digest(p)
    return dict(context, schema=1, repo=str(repo), hashes=hashes)


def resume_check(snapshot, repo):
    repo = Path(repo).resolve()
    if snapshot['schema'] != 1 or str(repo) != snapshot['repo']:
        return {'ready': False, 'reason': 'repository identity differs'}
    changed = []
    for file, expected in snapshot['hashes'].items():
        p = (repo / file).resolve()
        if repo not in p.parents or not p.is_file() or digest(p) != expected:
            changed.append(file)
    return {'ready': not changed, 'changed': changed,
            'requires_current_settings_and_approval_revalidation': True}
