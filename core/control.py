"""Pure routing decisions; inputs are observations, never inferred telemetry."""
MODES = ('auto', 'solo', 'delegate', 'deep', 'swarm', 'project', 'plan', 'audit', 'debug')
PROFILES = {'economy': 1, 'balanced': 2, 'performance': 6, 'auto': 2}
LEVELS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'CU')


def route(mode='auto', profile='balanced', capability='CU', independent_tasks=0,
          host_capacity=0, allowance_known=False, risk='low', bounded_override=False):
    if mode not in MODES or profile not in PROFILES or capability not in LEVELS:
        raise ValueError('unsupported mode, profile or capability')
    if risk not in ('low', 'moderate', 'high', 'critical'):
        raise ValueError('unsupported risk')
    if type(independent_tasks) is not int or type(host_capacity) is not int:
        raise ValueError('counts must be integers')
    if independent_tasks < 0 or host_capacity < 0:
        raise ValueError('negative capacity')
    paused = capability == 'C5' or (capability == 'C4' and
              (risk == 'critical' or not bounded_override))
    cap = min(6, host_capacity, PROFILES[profile])
    if mode in ('auto', 'delegate', 'deep', 'debug', 'audit'):
        cap = min(cap, 2)
    if not allowance_known:
        cap = min(cap, 2)
    # This is a proposal, not a spawn; observed independent work is required.
    workers = min(cap, independent_tasks)
    if mode in ('solo', 'plan') or paused:
        workers = 0
    return {'mode': mode, 'profile': profile, 'capability': capability,
            'initial_workers': 0, 'proposed_workers': workers,
            'notify_before_spawn': workers > 2, 'pause_affected_work': paused,
            'read_only': mode == 'plan', 'head': 'session-inherited',
            'model': None, 'reasoning_effort': None, 'extra_api_budget_usd': 0,
            'allowance': 'observed' if allowance_known else 'unknown',
            'next_step': ('checkpoint' if paused else 'retrieve-relevant-context'
                          if capability == 'C2' else 'assess-bounded-uncertainty'
                          if capability == 'CU' else 'execute-and-verify')}
