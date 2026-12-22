"""Single versioned policy for prospective worker allocation (not entitlement)."""

POLICY_VERSION = '4.5-resource-v1'
MODES = ('auto', 'solo', 'delegate', 'deep', 'swarm', 'project', 'plan', 'audit', 'debug')
PROFILES = {'economy': 1, 'balanced': 2, 'performance': 6, 'auto': 2}
LEVELS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'CU')
QUALITY_MODES = ('adaptive', 'megacook')
BREADTH_MODES = ('standard', 'zerg', 'megazerg')
MODE_ALIASES = {
    'megacook': ('megacook', 'standard'),
    'zerg': ('adaptive', 'zerg'),
    'megazerg': ('adaptive', 'megazerg'),
}
TOTAL_CAPS = {'standard': 6, 'zerg': 32, 'megazerg': 128}
TIERS = (2, 4, 8, 16, 32, 64, 128)
WORKER_MODEL_CLASSES = ('native_adaptive', 'verified_native_highest_suitable', 'unknown')
EFFORT_CLASSES = ('adaptive_nonrecursive', 'highest_supported_nonrecursive', 'unknown')
SERIAL_MODES = ('solo', 'plan')
SMALL_MODES = ('auto', 'delegate', 'deep', 'debug', 'audit')
MAX_AGENTS = max(TOTAL_CAPS.values())


def mode_key(quality, breadth):
    if quality not in QUALITY_MODES or breadth not in BREADTH_MODES:
        raise ValueError('unsupported quality or breadth')
    parts = []
    if quality != 'adaptive':
        parts.append(quality)
    if breadth != 'standard':
        parts.append(breadth)
    return '+'.join(parts) or 'standard'
