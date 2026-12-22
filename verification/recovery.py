"""Checkpoint integrity across source, Git, settings, skills and approvals.

References are supplied again by the caller during validation. A checkpoint
cannot make the verifier read arbitrary external paths. Only hashes, explicit
paths and caller-selected context are persisted; never config/credential bytes.
"""
import hashlib
import json
from pathlib import Path
import subprocess
from core.state import checkpoint, resume_check

REQUIRED_BINDINGS = {'settings', 'skills', 'approvals', 'decisions'}


def hash_bytes(content):
    return hashlib.sha256(content).hexdigest()


def git_observation(repo):
    def run(*args, optional=False):
        result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True,
                                timeout=10, env=None)
        if result.returncode and not optional:
            raise ValueError('Git observation failed: ' + args[0])
        return result.stdout if not result.returncode else None
    top = run('rev-parse', '--show-toplevel').decode().strip()
    if Path(top).resolve() != Path(repo).resolve():
        raise ValueError('checkpoint root must be the repository root')
    branch = run('symbolic-ref', '--quiet', '--short', 'HEAD', optional=True)
    head = run('rev-parse', '--verify', 'HEAD', optional=True)
    status = run('status', '--porcelain=v1', '-z', '--untracked-files=all')
    # Remote URLs might contain credentials. Persist only a digest.
    remotes = run('config', '--get-regexp', r'^remote\..*\.(url|pushurl)$', optional=True)
    return {'branch': branch.decode().strip() if branch else None,
            'head': head.decode().strip() if head else None,
            'status_sha256': hash_bytes(status),
            'remotes_sha256': hash_bytes(remotes or b'')}


def references(bindings):
    if set(bindings) != REQUIRED_BINDINGS:
        raise ValueError('settings, skills, approvals and decisions reference files required')
    observed = {}
    for label, name in bindings.items():
        path = Path(name).absolute()
        if path.is_symlink():
            raise ValueError('reference file symlinks are not accepted')
        if not path.is_file():
            raise ValueError('reference file missing: ' + label)
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(65536), b''):
                digest.update(chunk)
        observed[label] = {'path': str(path), 'resolved': str(path.resolve()),
                           'sha256': digest.hexdigest()}
    return observed


def validate_session(session):
    required = {'model', 'effort', 'execution_available', 'host_worker_capacity'}
    if set(session) != required:
        raise ValueError('session observation must include model, effort, execution_available and host_worker_capacity')
    if type(session['execution_available']) is not bool:
        raise ValueError('execution_available must be observed as a boolean')
    cap = session['host_worker_capacity']
    if cap is not None and (type(cap) is not int or cap < 0):
        raise ValueError('host capacity must be nonnegative or unknown')
    for key in ('model', 'effort'):
        if session[key] is not None and (not isinstance(session[key], str) or not session[key].strip()):
            raise ValueError('model/effort must be known text or null')


def elastic_observation(value):
    """Current caller-selected consent and live-slot evidence, never implicit."""
    if not isinstance(value, dict) or set(value) != {
            'scope', 'consent_revision', 'policy_version', 'active_worker_ids',
            'unconfirmed_reservation_ids', 'host_evidence'}:
        raise ValueError('elastic recovery requires explicit scope, consent, policy and live-slot observations')
    for key in ('scope', 'consent_revision', 'policy_version', 'host_evidence'):
        if not isinstance(value[key], str) or not value[key].strip():
            raise ValueError('elastic recovery field unknown: ' + key)
    for key in ('active_worker_ids', 'unconfirmed_reservation_ids'):
        items = value[key]
        if not isinstance(items, list) or any(not isinstance(i,str) or not i.strip() for i in items) or len(set(items)) != len(items):
            raise ValueError('invalid elastic live identity observation: ' + key)
    # Hash any description and scope instead of persisting account identifiers.
    return {
        'scope_sha256': hash_bytes(value['scope'].encode()),
        'consent_revision': value['consent_revision'],
        'policy_version': value['policy_version'],
        'active_worker_ids': sorted(value['active_worker_ids']),
        'unconfirmed_reservation_ids': sorted(value['unconfirmed_reservation_ids']),
        'host_evidence_sha256': hash_bytes(value['host_evidence'].encode())
    }


def capture(repo, files, bindings, session, context=None, *, elastic=None):
    validate_session(session)
    base = checkpoint(repo, files)
    result = {'schema': 2, 'source': base, 'git': git_observation(repo),
              'references': references(bindings), 'session': dict(session),
              'context': context or {}}
    if elastic is not None:
        result['elastic'] = elastic_observation(elastic)
    return result


def verify(saved, repo, bindings, session, user_requested=False, *, elastic=None):
    validate_session(session)
    if saved.get('schema') != 2:
        raise ValueError('unsupported recovery schema')
    source = resume_check(saved['source'], repo)
    changed = ['source:' + name for name in source.get('changed', [])]
    if not source['ready'] and not changed:
        changed.append('repository-identity')
    # Git observation is read from the caller-selected current repository.
    current_git = git_observation(repo)
    for key, value in current_git.items():
        if saved['git'].get(key) != value:
            changed.append('git:' + key)
    for label, observation in references(bindings).items():
        if saved['references'].get(label) != observation:
            changed.append('reference:' + label)
    for key, value in session.items():
        if saved['session'].get(key) != value:
            changed.append('session:' + key)
    if 'elastic' in saved:
        if elastic is None:
            changed.append('elastic:current-observation-missing')
        else:
            current = elastic_observation(elastic)
            # A fresh observation can have different descriptive evidence;
            # verified identity, scope, policy and consent must match.
            for key in ('scope_sha256','consent_revision','policy_version',
                        'active_worker_ids','unconfirmed_reservation_ids'):
                if saved['elastic'].get(key) != current[key]:
                    changed.append('elastic:'+key)
    elif elastic is not None:
        changed.append('elastic:checkpoint-lacks-run-binding')
    unknown = [key for key, value in session.items() if value is None]
    return {'state_unchanged': not changed, 'changes': changed,
            'user_requested': user_requested is True,
            'execution_available': session['execution_available'],
            'ready_for_overseer_assessment': (not changed and user_requested is True and session['execution_available']),
            'unknown_session_metadata': unknown,
            'automatic_resume': False,
            'note': 'Integrity is not authorization. Reassess unknown metadata only when material; never automatically execute from a checkpoint.'}
