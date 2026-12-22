"""Bounded, account-scoped resource acknowledgments, not dispatch authorization.

Callers must supply a verified opaque installation/account scope and confirmation
from the owner's actual response. This cooperative local store cannot authenticate
a chat message or withstand a malicious process running as the same OS user.
"""
import contextlib
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import uuid

POLICY_VERSION = '4.5-resource-v1'
SCHEMA = 1
MODE_LIMITS = {
    'megacook': 6, 'zerg': 32, 'megazerg': 128,
    'megacook+zerg': 32, 'megacook+megazerg': 128,
}
MODEL_CLASSES = {'native_adaptive', 'verified_native_highest_suitable', 'unknown'}
EFFORT_CLASSES = {'adaptive_nonrecursive', 'highest_supported_nonrecursive', 'unknown'}
ENVELOPE_FIELDS = {
    'policy_version', 'mode_key', 'total_agents', 'parallel_agents',
    'worker_model_class', 'effort_class', 'max_extra_api_budget_usd',
}
MAX_RECORD_BYTES = 1024 * 1024
MISSING_REVISION = 'missing'


def _identifier(value):
    return (type(value) is str and value.lower() not in {'unknown', 'unverified', 'none'}
            and bool(re.fullmatch(r'[A-Za-z0-9][-A-Za-z0-9._:+]{0,127}', value)))


def normalize_envelope(envelope):
    """Validate canonical, already-normalized fields. Never parse task prose."""
    if type(envelope) is not dict or set(envelope) != ENVELOPE_FIELDS:
        raise ValueError('invalid resource envelope fields')
    result = dict(envelope)
    mode = result['mode_key']
    total, parallel = result['total_agents'], result['parallel_agents']
    if not _identifier(result['policy_version']):
        raise ValueError('invalid resource policy version')
    if type(mode) is not str or mode not in MODE_LIMITS:
        raise ValueError('invalid canonical high-resource mode')
    if (type(total) is not int or type(parallel) is not int
            or not 1 <= parallel <= total <= MODE_LIMITS[mode]):
        raise ValueError('invalid resource ceilings for mode')
    model, effort = result['worker_model_class'], result['effort_class']
    if type(model) is not str or model not in MODEL_CLASSES:
        raise ValueError('invalid worker model class')
    if type(effort) is not str or effort not in EFFORT_CLASSES:
        raise ValueError('invalid worker effort class')
    if type(result['max_extra_api_budget_usd']) is not int or result['max_extra_api_budget_usd'] != 0:
        raise ValueError('extra monetary API budget is fixed at zero')
    return result


def envelope_covers(approved, requested):
    """Both envelopes must be valid; class/combination changes always re-warn."""
    try:
        a, r = normalize_envelope(approved), normalize_envelope(requested)
    except (TypeError, ValueError):
        return False
    if any(a[key] != r[key] for key in ENVELOPE_FIELDS - {'total_agents', 'parallel_agents'}):
        return False
    if 'unknown' in (a['worker_model_class'], a['effort_class']):
        return False
    return a['total_agents'] >= r['total_agents'] and a['parallel_agents'] >= r['parallel_agents']


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate record key')
        obj[key] = value
    return obj


def _validate_record(data):
    if (type(data) is not dict
            or set(data) != {'schema', 'revision', 'policy_version', 'scope', 'acknowledgments'}
            or type(data['schema']) is not int or data['schema'] != SCHEMA
            or not _identifier(data['revision'])
            or not _identifier(data['policy_version']) or not _identifier(data['scope'])
            or type(data['acknowledgments']) is not list):
        raise ValueError('unsupported or malformed acknowledgment record')
    if not re.fullmatch(r'[0-9a-f]{32}', data['revision']):
        raise ValueError('malformed record revision')
    for ack in data['acknowledgments']:
        if (type(ack) is not dict or set(ack) != ENVELOPE_FIELDS | {'confirmed_at', 'decision'}
                or ack['decision'] != 'proceed' or type(ack['confirmed_at']) is not str):
            raise ValueError('malformed acknowledgment')
        timestamp = datetime.fromisoformat(ack['confirmed_at'])
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError('confirmation timestamp lacks timezone')
        envelope = normalize_envelope({key: ack[key] for key in ENVELOPE_FIELDS})
        if envelope['policy_version'] != data['policy_version']:
            raise ValueError('acknowledgment policy mismatch')
        if not envelope_covers(envelope, envelope):
            raise ValueError('invalid acknowledgment classes')
    return data


def _private_directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077):
        raise PermissionError('consent directory must be private and owner-controlled')


def _private_file(fd):
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077 or info.st_nlink != 1):
        raise PermissionError('consent file must be private, regular and owner-controlled')


class ConsentStore:
    """Explicit mutation API. Preview is read-only, including when no file exists.

    The store path must be inside an already verified local Codex home, in its
    dedicated 0700 runtime directory. A supplied scope is an opaque host identity,
    not email, transcript, bearer token or credential.
    """

    def __init__(self, path, *, scope, policy_version=POLICY_VERSION):
        self.path = Path(path).absolute()
        self.scope = scope
        if not _identifier(policy_version):
            raise ValueError('invalid resource policy version')
        self.policy_version = policy_version

    def _requested(self, envelope):
        result = normalize_envelope(envelope)
        if result['policy_version'] != self.policy_version:
            raise ValueError('requested resource policy version is stale')
        return result

    def _snapshot(self):
        """Atomic replacement means read-only readers see either complete edition."""
        if not _identifier(self.scope):
            return None, None, 'installation/account scope unverified'
        try:
            _private_directory(self.path.parent)
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as stream:
                _private_file(stream.fileno())
                raw = stream.read(MAX_RECORD_BYTES + 1)
            if len(raw) > MAX_RECORD_BYTES:
                raise ValueError('oversized acknowledgment record')
            data = _validate_record(json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_object))
        except FileNotFoundError:
            return None, MISSING_REVISION, 'first-use acknowledgment required'
        except (OSError, ValueError, TypeError, RecursionError):
            # Never replace a corrupt, inaccessible or suspicious prior record.
            return None, None, 'acknowledgment record unreadable, corrupt or unsafe'
        rev = hashlib.sha256(raw).hexdigest()
        if data['scope'] != self.scope:
            return data, rev, 'installation/account scope changed'
        if data['policy_version'] != self.policy_version:
            return data, rev, 'resource policy version changed'
        return data, rev, None

    def _preview(self, envelope, snapshot):
        data, revision, reason = snapshot
        matched = None
        if reason is None:
            for ack in data['acknowledgments']:
                candidate = {key: ack[key] for key in ENVELOPE_FIELDS}
                if envelope_covers(candidate, envelope):
                    matched = candidate
                    break
            reason = ('bounded acknowledgment found' if matched is not None else
                      'new mode or resource envelope requires acknowledgment')
        return {
            'approved': matched is not None,
            'warning_required': matched is None,
            'reason': reason,
            'revision': revision,
            'envelope': envelope,
            'acknowledged_envelope': matched,
        }

    def preview(self, envelope):
        return self._preview(self._requested(envelope), self._snapshot())

    def reduce(self, original, reduced):
        """Recompute a strictly smaller ceiling; no approval or write is inferred."""
        original, reduced = self._requested(original), self._requested(reduced)
        if (not envelope_covers(original, reduced) or original == reduced):
            raise ValueError('reduction must decrease ceilings in the same known envelope')
        result = self.preview(reduced)
        # Explicit reduction itself is not agreement to the revised run.
        result.update(approved=False, warning_required=True, acknowledged_envelope=None,
                      reason='reduced envelope requires explicit acceptance')
        return result

    def cancel(self):
        return {'approved': False, 'cancelled': True, 'warning_required': False,
                'acknowledged_envelope': None}

    @contextlib.contextmanager
    def _locked(self):
        try:
            self.path.parent.mkdir(mode=0o700)
        except FileExistsError:
            pass
        _private_directory(self.path.parent)
        lock_path = self.path.with_name(self.path.name + '.lock')
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            _private_file(fd)
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def _check_mutation(self, expected_revision, confirmed):
        if confirmed is not True:
            raise ValueError('explicit owner confirmation required')
        if not _identifier(self.scope):
            raise ValueError('verified installation/account scope required')
        if type(expected_revision) is not str:
            raise ValueError('valid current preview revision required')
        if expected_revision != MISSING_REVISION and not re.fullmatch(r'[0-9a-f]{64}', expected_revision):
            raise ValueError('invalid preview revision')

    def _current_for_mutation(self, expected_revision):
        data, revision, reason = self._snapshot()
        if revision is None or revision != expected_revision:
            raise ValueError('stale or unsafe acknowledgment record; re-preview')
        return data, revision, reason

    def _atomic_write(self, data):
        data['revision'] = uuid.uuid4().hex
        _validate_record(data)
        raw = (json.dumps(data, sort_keys=True, indent=2) + '\n').encode('utf-8')
        if len(raw) > MAX_RECORD_BYTES:
            raise ValueError('acknowledgment record limit exceeded')
        fd, name = tempfile.mkstemp(prefix='.' + self.path.name + '.', dir=str(self.path.parent))
        try:
            with os.fdopen(fd, 'wb') as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, self.path)
            directory_fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def approve(self, envelope, *, expected_revision, confirmed=False):
        envelope = self._requested(envelope)
        self._check_mutation(expected_revision, confirmed)
        if not envelope_covers(envelope, envelope):
            raise ValueError('unknown worker class cannot receive reusable acknowledgment')
        # Fail before any write (including lock creation) on already stale/unsafe state.
        self._current_for_mutation(expected_revision)
        with self._locked():
            data, revision, reason = self._current_for_mutation(expected_revision)
            if reason is not None:
                # An explicitly confirmed decision in a new policy/account context
                # supersedes that context's old acknowledgment; never reuses it.
                data = {'schema': SCHEMA, 'revision': uuid.uuid4().hex,
                        'policy_version': self.policy_version, 'scope': self.scope,
                        'acknowledgments': []}
            acknowledged = self._preview(envelope, (data, revision, None))
            if acknowledged['approved']:
                return acknowledged
            # Keep incomparable acknowledgments; never combine their individual ceilings.
            data['acknowledgments'] = [
                ack for ack in data['acknowledgments']
                if not envelope_covers(envelope, {key: ack[key] for key in ENVELOPE_FIELDS})
            ]
            data['acknowledgments'].append(dict(envelope, confirmed_at=datetime.now(timezone.utc).isoformat(),
                                                decision='proceed'))
            self._atomic_write(data)
            return self.preview(envelope)

    def revoke(self, mode_key, *, expected_revision, confirmed=False):
        if type(mode_key) is not str or mode_key not in MODE_LIMITS:
            raise ValueError('invalid canonical high-resource mode')
        self._check_mutation(expected_revision, confirmed)
        data, _, reason = self._current_for_mutation(expected_revision)
        if data is None:
            return {'revoked': False, 'reason': reason}
        if reason is not None:
            raise ValueError('cannot revoke a different scope or policy record')
        with self._locked():
            data, revision, reason = self._current_for_mutation(expected_revision)
            if reason is not None:
                raise ValueError('cannot revoke a different scope or policy record')
            remaining = [ack for ack in data['acknowledgments'] if ack['mode_key'] != mode_key]
            if len(remaining) == len(data['acknowledgments']):
                return {'revoked': False, 'revision': revision}
            data['acknowledgments'] = remaining
            self._atomic_write(data)
            return {'revoked': True, 'revision': self._snapshot()[1]}
