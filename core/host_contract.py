"""Pure host-observation contracts, not a worker launcher or entitlement probe.

Only the Overseer uses supported native tools, supplies scoped evidence and
reconciles actual lifecycle events. Catalogs and configured limits are hints;
unknowns are retained rather than promoted to capabilities.
"""
from collections.abc import Mapping

CAPACITY_BASES = ('total_including_overseer', 'worker_total', 'available_new')
NATIVE_SOURCES = ('native', 'native_host', 'live_native', 'synthetic')
CAPABILITY_KEYS = ('dispatch', 'status', 'cancel', 'reassign', 'no_nested_workers',
                   'model_override', 'effort_override', 'bounded_persistent')
EFFORT_STRENGTH = {'low': 1, 'medium': 2, 'high': 3, 'xhigh': 4, 'max': 5}


def _mapping(value, name):
    if not isinstance(value, Mapping):
        raise ValueError(f'{name} must be an object')
    return value


def _count(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')
    return value


def _evidence(value):
    return isinstance(value, str) and bool(value.strip())


def _observed(value):
    return (value.get('verified') is True and value.get('source') in NATIVE_SOURCES
            and _evidence(value.get('evidence')))


def normalize_capacity(observation):
    """Normalize one explicit host capacity basis and subtract each occupancy once.

    total_including_overseer: total slots minus one head and unrelated occupancies.
    worker_total: already excludes head; subtract unrelated workers.
    available_new: already excludes head, unrelated workers and run's live/reserved
    slots; add run's occupancy once to form usable run total. No second deduction.
    """
    obs = _mapping(observation, 'observation')
    counted = _count(obs.get('run_counted_live', 0), 'run_counted_live')
    reported = obs.get('reported_capacity')
    unrelated = obs.get('unrelated_workers')
    if reported is not None:
        _count(reported, 'reported_capacity')
    if unrelated is not None:
        _count(unrelated, 'unrelated_workers')
    basis = obs.get('capacity_basis')
    if basis is not None and basis not in CAPACITY_BASES:
        raise ValueError('unknown capacity basis')
    unknown = {'native_capacity': None, 'usable_run_capacity': 0,
               'available_new_slots': 0, 'counted_live': counted, 'verified': False,
               'source': obs.get('source'), 'reasons': []}
    if not _observed(obs):
        unknown['reasons'].append('verified native capacity evidence unavailable')
    if reported is None or basis is None:
        unknown['reasons'].append('reported capacity or basis unknown')
    if 'run_counted_live' not in obs:
        unknown['reasons'].append('run occupancy unknown')
    if basis != 'available_new' and unrelated is None:
        unknown['reasons'].append('unrelated worker occupancy unknown')
    if unknown['reasons']:
        return unknown
    if basis == 'available_new':
        native_capacity = None  # Host total is not inferable from free slots.
        usable = reported + counted
    else:
        native_capacity = max(0, reported - int(basis == 'total_including_overseer'))
        usable = max(0, native_capacity - unrelated)
    free = max(0, usable - counted)
    reasons = []
    if counted > usable or (native_capacity is not None and unrelated > native_capacity):
        reasons.append('host reports more occupancy than capacity; stop new admission')
    return {'native_capacity': native_capacity, 'usable_run_capacity': usable,
            'available_new_slots': free, 'counted_live': counted, 'verified': True,
            'source': obs.get('source'), 'reasons': reasons}


def discover_capabilities(observation):
    """Keep unsupported/unknown model controls separate from capacity."""
    obs = _mapping(observation, 'observation')
    verified = _observed(obs)
    controls = {}
    for key in CAPABILITY_KEYS:
        value = obs.get(key)
        if value is not None and type(value) is not bool:
            raise ValueError(f'{key} must be boolean or unknown')
        controls[key] = value if verified else None
    models = obs.get('models', [])
    if not isinstance(models, (list, tuple)):
        raise ValueError('models must be a list')
    return {'verified': verified, 'source': obs.get('source'),
            'evidence': obs.get('evidence') if verified else None,
            'controls': controls, 'models': list(models) if verified else [],
            'native_execution_performed': False}


def _rank(value):
    if value is None:
        return None
    return _count(value, 'rank')


def _safe_efforts(model, controls):
    """Return safe efforts and ranks of unresolved potentially eligible efforts."""
    efforts = model.get('efforts', [])
    if not isinstance(efforts, (list, tuple)):
        raise ValueError('efforts must be a list')
    safe, unresolved = [], []
    seen = set()
    # An absent or empty observation is not proof that no effort is supported.
    if not efforts:
        unresolved.append(None)
    for entry in efforts:
        effort = _mapping(entry, 'effort')
        name = effort.get('name')
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError('invalid/duplicate effort name')
        seen.add(name)
        if effort.get('supported') is False:
            continue
        # Explicitly recursive/auto-delegating modes are policy-ineligible
        # unless the native host has verified no-nesting enforcement. Persistent
        # execution also requires its separate bounded resource capability.
        guaranteed_nonrecursive = controls.get('no_nested_workers') is True
        recursive = effort.get('recursive')
        explicitly_recursive = (name == 'ultra' or recursive is True
                                or effort.get('automatic_delegation') is True)
        if explicitly_recursive and not guaranteed_nonrecursive:
            continue
        if name == 'persistent' and controls.get('bounded_persistent') is not True:
            continue
        rank = _rank(effort.get('rank'))
        if rank is None:
            rank = EFFORT_STRENGTH.get(name)
        # Missing support, evidence or delegation behavior may conceal a
        # stronger eligible setting. Never silently classify it as unsupported.
        if (effort.get('supported') is not True
                or not _evidence(effort.get('evidence'))
                or (recursive is not False and not guaranteed_nonrecursive)):
            unresolved.append(rank)
            continue
        safe.append((name, rank))
    return safe, unresolved


def select_model(capabilities, strict=False):
    """Select only evidenced eligible/suitable models, not a highest-name guess.

    Rank is comparative suitability/intelligence from the verified native host or
    documented task evidence (larger is stronger), never the model slug itself.
    No rank => conservative fallback candidate with explicit user approval
    required for a strongest-model request. The actual worker settings remain
    unknown until observation after dispatch.
    """
    caps = _mapping(capabilities, 'capabilities')
    if type(strict) is not bool:
        raise ValueError('strict must be boolean')
    controls = _mapping(caps.get('controls', {}), 'controls')
    result = {'model': None, 'reasoning_effort': None, 'head': 'session-inherited',
              'strongest_verified': False, 'requires_approval': True,
              'source': caps.get('source'), 'synthetic': caps.get('source') == 'synthetic',
              'actual_worker_model': None, 'actual_worker_effort': None,
              'dispatch_permitted': False, 'reason': None}
    if not caps.get('verified') or controls.get('model_override') is not True or controls.get('effort_override') is not True:
        result['reason'] = 'native model/effort override unavailable or unknown'
        return result
    models = caps.get('models', [])
    if not isinstance(models, (list, tuple)):
        raise ValueError('models must be a list')
    candidates = []
    seen = set()
    ranking_unknown = False
    unresolved_candidates = []
    for entry in models:
        model = _mapping(entry, 'model')
        name = model.get('model')
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError('invalid/duplicate model name')
        seen.add(name)
        eligible = all(model.get(k) is True for k in ('supported', 'eligible', 'suitable'))
        if not eligible or not _evidence(model.get('evidence')):
            if model.get('supported') is not False and model.get('eligible') is not False and model.get('suitable') is not False:
                ranking_unknown = True
            continue
        rank = _rank(model.get('rank'))
        efforts, unresolved = _safe_efforts(model, controls)
        unresolved_candidates.extend((rank, effort_rank) for effort_rank in unresolved)
        if not efforts:
            continue
        effort_name, effort_rank = sorted(efforts, key=lambda p: (-(p[1] if p[1] is not None else -1), p[0]))[0]
        if rank is None or effort_rank is None or any(e[1] is None for e in efforts):
            ranking_unknown = True
        candidates.append((name, rank, effort_name, effort_rank))
    if not candidates:
        result['reason'] = 'no verified eligible suitable nonrecursive worker setting'
        return result
    best = sorted(candidates, key=lambda p: (-(p[1] if p[1] is not None else -1),
                                              -(p[3] if p[3] is not None else -1), p[0]))[0]
    # A potentially eligible unknown effort on a stronger model, or a
    # potentially stronger effort on the selected model (or a rank tie),
    # prevents a verified-maximal claim. A demonstrably lower-ranked
    # model/effort cannot change the selected maximum.
    for model_rank, effort_rank in unresolved_candidates:
        if (best[1] is None or model_rank is None or model_rank > best[1]
                or (model_rank == best[1] and
                    (best[3] is None or effort_rank is None or effort_rank > best[3]))):
            ranking_unknown = True
            break
    if ranking_unknown and strict:
        result['reason'] = 'highest eligible setting cannot be verified; strict selection paused'
        return result
    result.update(model=best[0], reasoning_effort=best[2],
                  strongest_verified=not ranking_unknown,
                  requires_approval=ranking_unknown,
                  reason=('eligible nonrecursive fallback; strongest unverified'
                          if ranking_unknown else 'highest evidenced eligible suitable combination'))
    return result


def dispatch_contract(assignment, *, capabilities, model_decision=None, parent='overseer'):
    """Describe desired native dispatch; a pure contract cannot authorize it."""
    task = _mapping(assignment, 'assignment')
    caps = _mapping(capabilities, 'capabilities')
    if parent != 'overseer':
        raise ValueError('recursive dispatch blocked')
    keys = ('task_id', 'attempt_id', 'role')
    if any(not isinstance(task.get(key), str) or not task[key].strip() for key in keys):
        raise ValueError('dispatch needs task/attempt identity and role')
    controls = _mapping(caps.get('controls', {}), 'controls')
    supported = caps.get('verified') is True and controls.get('dispatch') is True
    # Without a verified status surface, ambiguous starts cannot be resolved.
    supported = supported and controls.get('status') is True
    decision = _mapping(model_decision, 'model decision') if model_decision is not None else {}
    return {**{key: task[key] for key in keys}, 'parent': parent, 'provider': 'native',
            'requested_model': decision.get('model'),
            'requested_effort': decision.get('reasoning_effort'),
            'extra_api_budget_usd': 0, 'allow_recursion': False, 'supported': supported,
            'requires_approval': decision.get('requires_approval', False),
            'source': caps.get('source'), 'synthetic': caps.get('source') == 'synthetic',
            'requires_atomic_reservation': True, 'dispatch_permitted': False}


def lifecycle_observation(observation):
    """Normalize host evidence; timeouts, callbacks and unknown stop stay counted."""
    obs = _mapping(observation, 'lifecycle observation')
    status = obs.get('status', 'unknown')
    allowed = ('reserved', 'starting', 'active', 'idle', 'produced', 'termination_pending',
               'termination_unconfirmed', 'terminated', 'denied', 'timeout', 'unknown')
    if status not in allowed:
        raise ValueError('unknown lifecycle status')
    verified = _observed(obs)
    worker = obs.get('worker_id')
    valid_worker = isinstance(worker, str) and bool(worker.strip())
    free = verified and ((status == 'terminated' and valid_worker)
                         or (status == 'denied' and worker is None and obs.get('worker_started') is False))
    return {'status': status, 'worker_id': worker if valid_worker else None,
            'verified': verified, 'counts_toward_live': not free,
            'source': obs.get('source'), 'synthetic': obs.get('source') == 'synthetic',
            'releasable': bool(free), 'requires_reconciliation': not free,
            'actual_model': obs.get('actual_model') if verified and valid_worker else None,
            'actual_reasoning_effort': obs.get('actual_reasoning_effort') if verified and valid_worker else None,
            'native_execution_performed': False}
