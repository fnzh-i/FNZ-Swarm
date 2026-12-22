"""Pure resource proposals from bounded observations; no worker dispatch."""
from .commands import normalize_request
from .profiles import (EFFORT_CLASSES, POLICY_VERSION, PROFILES, SERIAL_MODES,
                       SMALL_MODES, TIERS, TOTAL_CAPS, WORKER_MODEL_CLASSES)


def count(value, name, *, unknown_allowed=False):
    if value is None and unknown_allowed:
        return None
    if type(value) is not int or value < 0:
        raise ValueError(name + ' must be a nonnegative integer')
    return value


def flag(value, name):
    if type(value) is not bool:
        raise ValueError(name + ' must be boolean')
    return value


def _validated_request(request):
    if type(request) is not dict:
        raise ValueError('normalized request required')
    fields = ('mode', 'quality', 'breadth', 'agents', 'parallel_agents')
    if any(key not in request for key in fields):
        raise ValueError('normalized request is incomplete')
    expected = normalize_request(**{key: request[key] for key in fields})
    if any(type(request.get(key)) is not type(value) or request.get(key) != value
           for key, value in expected.items()):
        raise ValueError('normalized request is inconsistent')
    return expected


def resolve_capacity(request, profile, host_capacity, allowance_known,
                     independent_tasks, resource_safe_ceiling=None, paused=False):
    """host_capacity is normalized usable run slots, not raw host/occupied slots."""
    request = _validated_request(request)
    host_capacity = count(host_capacity, 'host_capacity', unknown_allowed=True)
    independent_tasks = count(independent_tasks, 'independent_tasks')
    safe = count(resource_safe_ceiling, 'resource_safe_ceiling', unknown_allowed=True)
    flag(allowance_known, 'allowance_known')
    flag(paused, 'paused')
    if profile not in PROFILES:
        raise ValueError('unsupported profile')
    breadth = request['breadth']
    policy_cap = TOTAL_CAPS[breadth]
    mode = request['mode']
    reasons = []
    total_cap = min(request['requested_agent_ceiling'], policy_cap)
    if breadth == 'standard':
        total_cap = min(total_cap, PROFILES[profile])
    if mode in SMALL_MODES:
        total_cap = min(total_cap, 2)
    if total_cap < request['requested_agent_ceiling']:
        reasons.append('policy-or-profile-ceiling')
    if profile == 'economy' and request['high_resource']:
        reasons.append('economy-conflict-resolve-profile-before-escalation')
        total_cap = 0
    if mode in SERIAL_MODES or paused:
        total_cap = 0
        reasons.append('serial-mode' if mode in SERIAL_MODES else 'capability-pause')
    cap = min(total_cap, request['requested_parallel_ceiling'])
    if host_capacity is None or host_capacity == 0:
        reasons.append('host-capacity-unknown-or-zero')
        cap = 0
    elif host_capacity < cap:
        reasons.append('host-capacity-ceiling')
        cap = host_capacity
    if not allowance_known:
        if cap > 2:
            reasons.append('allowance-unknown-conservative-ceiling')
        cap = min(cap, 2)
    if request['high_resource'] and safe is None:
        # A boolean allowance observation alone cannot quantify a high-scale
        # resource budget. Keep initial admission conservative until observed.
        if cap > 2:
            reasons.append('resource-safe-ceiling-unknown-conservative-ceiling')
        cap = min(cap, 2)
    if safe is not None and safe < cap:
        reasons.append('resource-safe-ceiling')
        cap = safe
    workers = min(cap, independent_tasks)
    if workers < cap:
        reasons.append('independent-work-ceiling')
    if independent_tasks == 0:
        reasons.append('no-independent-work')
    return {'policy_total_ceiling': policy_cap,
            'effective_total_ceiling': total_cap,
            'effective_parallel_ceiling': cap,
            'proposed_workers': workers,
            'eligible_tiers': [tier for tier in TIERS if tier <= cap],
            'reasons': reasons}


def warning_envelope(request, worker_model_class=None, effort_class=None):
    """Requested prospective envelope; does not attest to actual worker settings."""
    request = _validated_request(request)
    highest = request['quality'] == 'megacook'
    if worker_model_class is None:
        worker_model_class = ('verified_native_highest_suitable' if highest else
                              'native_adaptive')
    if effort_class is None:
        effort_class = ('highest_supported_nonrecursive' if highest else
                        'adaptive_nonrecursive')
    if worker_model_class not in WORKER_MODEL_CLASSES or effort_class not in EFFORT_CLASSES:
        raise ValueError('unsupported worker model or effort class')
    total = min(request['requested_agent_ceiling'], TOTAL_CAPS[request['breadth']])
    parallel = min(request['requested_parallel_ceiling'], total)
    return {'policy_version': POLICY_VERSION, 'mode_key': request['mode_key'],
            'total_agents': total, 'parallel_agents': parallel,
            'worker_model_class': worker_model_class, 'effort_class': effort_class,
            'max_extra_api_budget_usd': 0}


def model_request_supported(request, envelope):
    if 'unknown' in (envelope['worker_model_class'], envelope['effort_class']):
        return False
    if request['quality'] == 'megacook':
        return (envelope['worker_model_class'] == 'verified_native_highest_suitable'
                and envelope['effort_class'] == 'highest_supported_nonrecursive')
    return (envelope['worker_model_class'] == 'native_adaptive'
            and envelope['effort_class'] == 'adaptive_nonrecursive')
