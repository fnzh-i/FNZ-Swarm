"""Pure routing decisions; inputs are observations, never inferred telemetry."""
import re

from .commands import normalize_request
from .profiles import (BREADTH_MODES, LEVELS, MODE_ALIASES, MODES, PROFILES,
                       QUALITY_MODES, SERIAL_MODES)
from .resources import (flag, model_request_supported, resolve_capacity,
                        warning_envelope)


def _matching_preview(consent_match, envelope):
    # Only a caller's current scoped ConsentStore preview is eligible. A pure
    # proposal cannot authenticate input; the native layer must obtain a fresh
    # durable-store preview itself, never from command/task text or CLI flags.
    if not isinstance(consent_match, dict):
        return False
    revision = consent_match.get('revision')
    if type(revision) is not str or re.fullmatch(r'[0-9a-f]{64}', revision) is None:
        return False
    if (consent_match.get('approved') is not True
            or consent_match.get('warning_required') is not False
            or consent_match.get('envelope') != envelope):
        return False
    from .consent import envelope_covers
    return envelope_covers(consent_match.get('acknowledged_envelope'), envelope)


def route(mode='auto', profile='balanced', capability='CU', independent_tasks=0,
          host_capacity=0, allowance_known=False, risk='low', bounded_override=False,
          *, quality='adaptive', breadth='standard', agents='auto',
          parallel_agents='auto', resource_safe_ceiling=None, consent_match=None,
          worker_model_class=None, effort_class=None):
    request = normalize_request(mode, quality, breadth, agents, parallel_agents)
    mode = request['mode']
    if type(profile) is not str or type(capability) is not str or profile not in PROFILES or capability not in LEVELS:
        raise ValueError('unsupported profile or capability')
    if risk not in ('low', 'moderate', 'high', 'critical'):
        raise ValueError('unsupported risk')
    flag(bounded_override, 'bounded_override')
    paused = capability == 'C5' or (capability == 'C4' and
              (risk == 'critical' or not bounded_override))
    capacity = resolve_capacity(request, profile, host_capacity, allowance_known,
                                independent_tasks, resource_safe_ceiling, paused)
    high = request['high_resource']
    envelope = warning_envelope(request, worker_model_class, effort_class)
    supported = model_request_supported(request, envelope)
    economy_conflict = profile == 'economy' and high
    serial = mode in SERIAL_MODES
    matched = high and _matching_preview(consent_match, envelope)
    warn = high and not paused and not serial and not economy_conflict and not matched
    if warn:
        capacity['reasons'].append('resource-consent-required')
    if not supported:
        capacity['reasons'].append('worker-model-or-effort-unverified-or-unsuitable')
    workers = capacity['proposed_workers']
    dispatch_allowed = bool(workers and not paused and not serial and not economy_conflict
                            and supported and (not high or matched))
    next_step = ('checkpoint' if paused else 'resolve-economy-conflict' if economy_conflict
                 and not serial else 'resource-warning' if warn else
                 'verify-worker-settings-or-pause' if not supported and not serial else
                 'retrieve-relevant-context' if capability == 'C2' else
                 'assess-bounded-uncertainty' if capability == 'CU' else 'execute-and-verify')
    return dict(request, **capacity, profile=profile, capability=capability,
                initial_workers=0, notify_before_spawn=workers > 2,
                pause_affected_work=paused, read_only=mode == 'plan',
                head='session-inherited', model=None, reasoning_effort=None,
                extra_api_budget_usd=0, allowance='observed' if allowance_known else 'unknown',
                next_step=next_step, warning_envelope=envelope if high else None,
                warning_required=warn, dispatch_allowed=dispatch_allowed,
                worker_model_preference=envelope['worker_model_class'],
                worker_effort_preference=envelope['effort_class'],
                actual_worker_model=None, actual_worker_effort=None,
                proposal_only=True, conflict_resolution_required=economy_conflict)
