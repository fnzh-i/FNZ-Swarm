"""Conservative owned-file installer. Configuration is never rewritten.

Batch operations use a journal written before mutations. A partial failure can
be recovered with rollback. Existing unmanaged files are always conflicts.
"""
import base64
import json
import os
from pathlib import Path
import tempfile
from .state import atomic_json, digest, locked


def payload_hash(files):
    import hashlib
    pairs = [(p, hashlib.sha256(content).hexdigest()) for p, content in sorted(files.items())]
    return hashlib.sha256(json.dumps(pairs).encode()).hexdigest()


def safe_path(root, relative):
    root = Path(root)
    if not root.is_absolute():
        raise ValueError('installation roots must be absolute')
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('unsafe relative path')
    p = root / rel
    if any(x.is_symlink() for x in [p] + list(p.parents)):
        raise ValueError('symlink installation path blocked')
    return p


def write_bytes(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.fnz-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def payload(repo, codex_home, skills_dir):
    repo = Path(repo)
    required = ('skills/fnz/SKILL.md', 'scripts/fnz.py', 'core/control.py',
                'core/install.py', 'agents/fnz-probe.toml')
    if any(not (repo / name).is_file() for name in required):
        raise ValueError('complete source distribution required; pass --source /path/to/FNZ-Swarm')
    out = {}
    for source in sorted((repo / 'skills').rglob('*')):
        if source.is_symlink():
            raise ValueError('source symlinks blocked')
        if source.is_file():
            out[str(safe_path(skills_dir, str(source.relative_to(repo / 'skills'))))] = source.read_bytes()
    for source in sorted((repo / 'agents').glob('*.toml')):
        if source.is_symlink():
            raise ValueError('source symlinks blocked')
        out[str(safe_path(codex_home, 'agents/' + source.name))] = source.read_bytes()
    # The portable helper travels with the main skill, shared by all shortcuts.
    for source in sorted((repo / 'core').glob('*.py')):
        out[str(safe_path(skills_dir, 'fnz/scripts/core/' + source.name))] = source.read_bytes()
    out[str(safe_path(skills_dir, 'fnz/scripts/fnz.py'))] = (repo / 'scripts/fnz.py').read_bytes()
    return out


class Installer:
    def __init__(self, repo, codex_home, skills_dir):
        self.repo = Path(repo)
        # macOS /var and /tmp are system aliases. Canonicalize ancestors while
        # still rejecting a symlink at the requested managed root itself.
        self.home = Path(codex_home).parent.resolve() / Path(codex_home).name
        self.skills = Path(skills_dir).parent.resolve() / Path(skills_dir).name
        self.state = safe_path(self.home, 'fnz-swarm/installation.json')
        self.journal = safe_path(self.home, 'fnz-swarm/rollback.json')

    def read(self):
        return json.loads(self.state.read_text()) if self.state.exists() else {'files': {}}

    def check_path(self, path):
        for root in (self.home, self.skills):
            if Path(path).is_relative_to(root):
                return safe_path(root, str(Path(path).relative_to(root)))
        raise ValueError('manifest path outside installation roots')

    def plan(self, operation='install'):
        if operation not in ('install', 'update', 'uninstall'):
            raise ValueError('unsupported install operation')
        old = self.read()['files']
        desired = {} if operation == 'uninstall' else payload(self.repo, self.home, self.skills)
        actions, conflicts = [], []
        import hashlib
        for name in sorted(set(old) | set(desired)):
            p = self.check_path(name)
            current = digest(p) if p.is_file() else None
            expected = old.get(name)
            if (p.exists() and not p.is_file()) or (expected is None and p.exists()) or (expected is not None and current != expected):
                conflicts.append(name)
                continue
            wanted = hashlib.sha256(desired[name]).hexdigest() if name in desired else None
            if wanted != current:
                actions.append({'path': name, 'action': 'write' if wanted else 'remove',
                                'sha256': wanted, 'before_sha256': current})
        return {'operation': operation, 'actions': actions, 'conflicts': conflicts,
                'source_sha256': payload_hash(desired),
                'config_changes': [], 'activation': 'skills and profiles only; startup snippet not applied'}

    def apply(self, operation='install'):
        with locked(self.state):
            plan = self.plan(operation)
            if plan['conflicts']:
                raise ValueError('installation conflicts: ' + ', '.join(plan['conflicts']))
            if not plan['actions']:
                return plan
            if self.journal.exists() and json.loads(self.journal.read_text()).get('pending'):
                raise ValueError('interrupted transaction; rollback first')
            desired = {} if operation == 'uninstall' else payload(self.repo, self.home, self.skills)
            if payload_hash(desired) != plan['source_sha256']:
                raise ValueError('source changed after preview; review a new plan')
            old = self.read()
            records = []
            for item in plan['actions']:
                p = Path(item['path'])
                self.assert_unchanged(item)
                records.append(dict(item, before=base64.b64encode(p.read_bytes()).decode() if p.exists() else None))
            journal = {'pending': True, 'before_manifest': old, 'records': records}
            atomic_json(self.journal, journal)
            for item in records:
                p = self.check_path(item['path'])
                self.assert_unchanged(item)
                if item['action'] == 'write':
                    content = desired[str(p)]
                    import hashlib
                    if hashlib.sha256(content).hexdigest() != item['sha256']:
                        raise ValueError('source changed during installation')
                    write_bytes(p, content)
                else:
                    p.unlink()
            import hashlib
            new = {'files': {p: hashlib.sha256(b).hexdigest() for p, b in desired.items()}}
            atomic_json(self.state, new)
            journal['pending'] = False
            atomic_json(self.journal, journal)
            readback = self.plan(operation)
            if readback['actions'] or readback['conflicts']:
                raise ValueError('installation readback failed')
            return plan

    def assert_unchanged(self, item):
        p = self.check_path(item['path'])
        if p.exists() and not p.is_file():
            raise ValueError('target changed during installation: ' + str(p))
        current = digest(p) if p.is_file() else None
        if current != item['before_sha256']:
            raise ValueError('target changed during installation: ' + str(p))

    def rollback(self):
        with locked(self.state):
            journal = json.loads(self.journal.read_text())
            for item in journal['records']:
                p = self.check_path(item['path'])
                current = digest(p) if p.is_file() else None
                before = base64.b64decode(item['before']) if item['before'] is not None else None
                import hashlib
                before_hash = hashlib.sha256(before).hexdigest() if before is not None else None
                if current not in (item['sha256'], before_hash):
                    raise ValueError('user edits block rollback: ' + str(p))
            for item in reversed(journal['records']):
                p = self.check_path(item['path'])
                if item['before'] is None:
                    if p.exists():
                        p.unlink()
                else:
                    write_bytes(p, base64.b64decode(item['before']))
            atomic_json(self.state, journal['before_manifest'])
            self.journal.unlink()
            return {'rolled_back': True}
