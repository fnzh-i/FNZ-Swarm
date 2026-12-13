"""Atomic local task ledger. Cooperating callers only, not a sandbox."""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile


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
        return json.loads(self.path.read_text()) if self.path.exists() else {'tasks': {}, 'workers': {}}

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
