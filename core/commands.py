"""Normalize an explicitly identified FNZ request; never discover consent in text."""
import re
import shlex

from .profiles import (BREADTH_MODES, MAX_AGENTS, MODES, MODE_ALIASES,
                       QUALITY_MODES, TOTAL_CAPS, mode_key)


def parse_ceiling(value):
    """Argparse-compatible converter; direct route inputs may also be integers."""
    if value == 'auto':
        return value
    if type(value) is str and re.fullmatch(r'[1-9][0-9]{0,2}', value):
        value = int(value)
    if type(value) is not int or not 1 <= value <= MAX_AGENTS:
        raise ValueError('agent ceiling must be auto or an integer 1..128')
    return value


def normalize_request(mode='auto', quality='adaptive', breadth='standard',
                      agents='auto', parallel_agents='auto'):
    if not all(type(x) is str for x in (mode, quality, breadth)):
        raise ValueError('mode modifiers must be strings')
    if quality not in QUALITY_MODES or breadth not in BREADTH_MODES:
        raise ValueError('unsupported quality or breadth')
    if mode in MODE_ALIASES:
        alias_quality, alias_breadth = MODE_ALIASES[mode]
        if alias_quality != 'adaptive' and quality != 'adaptive':
            raise ValueError('duplicate quality modifier')
        if alias_breadth != 'standard' and breadth != 'standard':
            raise ValueError('duplicate or conflicting breadth modifier')
        quality = alias_quality if alias_quality != 'adaptive' else quality
        breadth = alias_breadth if alias_breadth != 'standard' else breadth
        mode = 'swarm'
    if mode not in MODES:
        raise ValueError('unsupported mode')
    key = mode_key(quality, breadth)
    if mode == 'auto' and key != 'standard':
        mode = 'swarm'
    for value in (agents, parallel_agents):
        if type(value) is str and value != 'auto':
            raise ValueError('route ceilings must be integers or auto')
    agents, parallel_agents = parse_ceiling(agents), parse_ceiling(parallel_agents)
    if agents != 'auto' and parallel_agents != 'auto' and parallel_agents > agents:
        raise ValueError('parallel ceiling exceeds requested total')
    total = TOTAL_CAPS[breadth]
    requested_total = total if agents == 'auto' else agents
    requested_parallel = requested_total if parallel_agents == 'auto' else parallel_agents
    if requested_parallel > requested_total:
        raise ValueError('parallel ceiling exceeds requested total')
    return {'mode': mode, 'quality': quality, 'breadth': breadth,
            'mode_key': key, 'high_resource': key != 'standard',
            'requested_agent_ceiling': requested_total,
            'requested_parallel_ceiling': requested_parallel,
            'agents': agents, 'parallel_agents': parallel_agents}


def parse_intent(arguments, *, intentional=False):
    """Parse only command-prefix arguments from trusted user intent.

    The caller, not this parser, establishes the intentional user origin.
    Quotes remain intact and quoted/negated text never activates modifiers.
    Everything after the first task token is opaque task text.
    """
    if type(intentional) is not bool:
        raise ValueError('intentional must be boolean')
    if not intentional:
        return None
    if type(arguments) is str:
        try:
            tokens = shlex.split(arguments, posix=False)
        except ValueError as exc:
            raise ValueError('invalid command quoting') from exc
    elif isinstance(arguments, (tuple, list)) and all(type(x) is str for x in arguments):
        tokens = list(arguments)
    else:
        raise ValueError('command must be text or string tokens')
    values = {}
    default_mode = 'auto'
    if tokens and tokens[0].lower() in ('$fnz', 'fnz', '$fnz-swarm', 'fnz-swarm'):
        default_mode = 'swarm' if tokens.pop(0).lower().endswith('-swarm') else 'auto'

    def set_once(key, value):
        if key in values:
            raise ValueError('duplicate or conflicting ' + key)
        values[key] = value

    aliases = {'megacook': ('quality', 'megacook'),
               'zerg': ('breadth', 'zerg'), 'megazerg': ('breadth', 'megazerg')}
    flags = {'--agents': 'agents', '--parallel-agents': 'parallel_agents',
             '--quality': 'quality', '--breadth': 'breadth', '--mode': 'mode'}
    while tokens:
        token = tokens[0].lower().rstrip(',')
        if token == '--':
            tokens.pop(0)
            break
        if token in flags:
            tokens.pop(0)
            if not tokens:
                raise ValueError('missing flag value: ' + token)
            field = flags[token]
            value = tokens.pop(0)
            if field in ('agents', 'parallel_agents'):
                value = parse_ceiling(value)
            set_once(field, value)
            continue
        if token.startswith('--'):
            raise ValueError('unsupported FNZ flag: ' + token)
        if token == 'mega' and len(tokens) > 1 and tokens[1].lower().rstrip(',') in ('cook', 'zerg'):
            token += tokens[1].lower().rstrip(',')
            del tokens[:2]
        elif token in aliases or token in MODES:
            tokens.pop(0)
        else:
            break
        if token in aliases:
            field, value = aliases[token]
            set_once(field, value)
            if tokens and tokens[0].lower().rstrip(',') == ('bro' if field == 'quality' else 'it'):
                tokens.pop(0)
        else:
            set_once('mode', token)
    values.setdefault('mode', default_mode)
    return dict(normalize_request(**values), task=' '.join(tokens))
