"""Cooperative high-mode admission integration; no native tool is executed here.

A verified host caller must acquire fresh user-owned intent, resource observations,
consent and native evidence. Synthetic inputs only produce labeled simulations.
This is not a security boundary against arbitrary direct Python/tool calls.
"""
from .control import route
from .host_contract import discover_capabilities, normalize_capacity, select_model, dispatch_contract
from .scheduler import ready_queue, plan_admission
from .state import ElasticLedger


_ALLOWED_ROUTE = {'mode', 'profile', 'capability', 'risk', 'bounded_override',
                  'quality', 'breadth', 'agents', 'parallel_agents'}


def preview_wave(request, observation, ledger, *, consent=None, max_attempts,
                 max_work_packages, simulate=False, stop_reason=None):
    """Combine a current coherent ledger snapshot, route and evidence-based controls.

    No ledger or consent writes. A preview is not authorization to call a tool;
    reserve_one rechecks under the ledger's lock immediately before native use.
    """
    if type(request) is not dict or not set(request) <= _ALLOWED_ROUTE:
        raise ValueError('wave request contains unsupported or caller-forged route observations')
    if type(observation) is not dict or type(simulate) is not bool:
        raise ValueError('explicit host observation and simulation flag required')
    data = ledger.read()
    leases = ledger._live(data)
    distinct_used = len(ledger._distinct(data))
    capacity = normalize_capacity(observation)
    capabilities = discover_capabilities(observation)
    synthetic = capacity['source'] == 'synthetic' or capabilities['source'] == 'synthetic'
    usable = capacity['usable_run_capacity']
    controls = capabilities['controls']
    ready = ready_queue(data['tasks'], leases=leases, repo=ledger.repo)

    # Carry only observed resource data. A boolean quota flag without
    # quantitative safe capacity remains conservative in the route.
    known = observation.get('allowance_known', False)
    if type(known) is not bool:
        raise ValueError('allowance_known must be boolean')
    evidence = observation.get('resource_evidence')
    known = known and isinstance(evidence, str) and bool(evidence.strip()) and capacity['verified']
    safe = observation.get('resource_safe_ceiling') if known else None
    arguments = dict(request, independent_tasks=len(ready), host_capacity=usable,
                     allowance_known=known, resource_safe_ceiling=safe)
    proposed = route(**arguments)
    if not proposed['high_resource']:
        raise ValueError('elastic wave requires an intentional high-resource mode')

    model_decision = None
    if proposed['quality'] == 'megacook':
        model_decision = select_model(capabilities, strict=True)
        if not model_decision['strongest_verified']:
            # Preserve requested preference as distinct from evidence. Do not
            # turn a catalog label or saved consent into a native model claim.
            stop_reason = stop_reason or 'highest suitable nonrecursive worker model/effort unverified'
    if not capacity['verified'] or capacity['counted_live'] != len(leases):
        stop_reason = stop_reason or 'native capacity/occupancy unverified; reconcile live leases'
    if capacity['reasons']:
        stop_reason = stop_reason or '; '.join(capacity['reasons'])
    if not capabilities['verified'] or controls.get('dispatch') is not True or controls.get('status') is not True:
        stop_reason = stop_reason or 'native dispatch/status control unverified'
    if controls.get('no_nested_workers') is not True:
        stop_reason = stop_reason or 'native no-recursion enforcement unverified'
    if synthetic and not simulate:
        stop_reason = stop_reason or 'synthetic observation cannot admit native workers'
    if simulate and not synthetic:
        stop_reason = stop_reason or 'simulation must use labeled synthetic observation'
    if consent is not None and not proposed['read_only']:
        acknowledgment = consent.preview(proposed['warning_envelope'])
        proposed = route(**arguments, consent_match=acknowledgment)
        proposed['consent_revision'] = acknowledgment['revision']
        proposed['consent_reason'] = acknowledgment['reason']
    if proposed['warning_required']:
        stop_reason = stop_reason or 'first-use or expanded resource acknowledgment required'
    elif not proposed['dispatch_allowed']:
        stop_reason = stop_reason or 'route gates or ready work block new dispatch'

    total = min(proposed['effective_total_ceiling'], ledger.policy['max_distinct_workers'])
    live = min(proposed['effective_parallel_ceiling'], ledger.policy['max_parallel'], ledger.capacity, total)
    admission = plan_admission(data['tasks'], live_ceiling=live, counted_live=len(leases),
                               distinct_used=distinct_used, max_distinct=total,
                               leases=leases, max_attempts=max_attempts,
                               max_work_packages=max_work_packages, stop_reason=stop_reason,
                               repo=ledger.repo)
    return {'route': proposed, 'capacity_observation': capacity,
            'capability_controls': controls, 'model_selection': model_decision,
            'admission': admission, 'effective_live_ceiling': live,
            'effective_distinct_ceiling': total, 'simulation': simulate,
            'proposal_only': True,
            'native_admission_eligible': bool(admission['candidate_ids'] and not synthetic and not simulate),
            'native_execution_performed': False,
            'note': 'Fresh consent, scope, actual native controls and atomic reservation required before tool use.'}


def reserve_one(request, observation, ledger, *, consent, task_id, attempt_id, owner,
                max_attempts, max_work_packages, stop_reason=None):
    """Reserve one fresh eligible assignment; never execute a native dispatch.

    The caller must immediately reconcile the result using actual host evidence.
    Unknown launch/termination retains capacity. Calling this function is not
    permission to invent observations or override other confirmation gates.
    """
    decision = preview_wave(request, observation, ledger, consent=consent,
                            max_attempts=max_attempts, max_work_packages=max_work_packages,
                            stop_reason=stop_reason)
    if not decision['native_admission_eligible'] or task_id not in decision['admission']['candidate_ids']:
        raise ValueError('native reservation not eligible: ' +
                         str(decision['admission']['stop_reason'] or 'task not selected'))
    # Construct the guarded ledger at the freshly resolved cap, not the previous
    # broader configured run policy. Capacity and attempts checked under lock.
    bounded = ElasticLedger(ledger.path, decision['effective_live_ceiling'],
                            ledger.policy, ledger.repo)
    task = bounded.read()['tasks'][task_id]
    reservation = bounded.reserve(task_id, attempt_id, owner, task['role'],
                                  max_attempts=max_attempts,
                                  max_work_packages=max_work_packages,
                                  max_distinct_workers=decision['effective_distinct_ceiling'],
                                  expected_counted_live=decision['admission']['counted_live'])
    contract = dispatch_contract({'task_id': task_id, 'attempt_id': attempt_id,
                                  'role': task['role']},
                                 capabilities=discover_capabilities(observation),
                                 model_decision=decision['model_selection'])
    return {'reservation': reservation, 'contract': contract,
            'native_execution_performed': False, 'requires_native_reconciliation': True}


def record_native_event(ledger, event):
    """Apply a caller-verified result, never a synthetic fixture, to a real run.

    Actual native status/reviewer evidence must be acquired immediately by the
    sole Overseer. A data shape is not proof of host provenance. For timeout,
    record unknown rather than asserting the worker stopped.
    """
    if type(event) is not dict:
        raise ValueError('native event must be an object')
    kind = event.get('kind')
    evidence = event.get('evidence')
    if (type(evidence) is not dict or evidence.get('source') not in
            ('native', 'native_host', 'live_native', 'human_reviewer')
            or evidence.get('verified') is not True
            or not isinstance(evidence.get('evidence'), str) or not evidence['evidence'].strip()):
        raise ValueError('verified real host/reviewer evidence required; no synthetic event mutation')
    task, attempt = event['task_id'], event['attempt_id']
    if kind == 'spawn':
        if evidence['source'] == 'human_reviewer':
            raise ValueError('native host source required for lifecycle')
        ledger.reconcile_spawn(task, attempt, event['status'], event.get('worker_id'), evidence)
    elif kind == 'termination':
        if evidence['source'] == 'human_reviewer':
            raise ValueError('native host source required for lifecycle')
        ledger.reconcile_termination(task, attempt, event['worker_id'], event['status'], evidence)
    elif kind == 'produced':
        ledger.produce(task, attempt, event['worker_id'], evidence, event['revision'])
    elif kind == 'review':
        ledger.review(task, attempt, event['reviewer_id'], event['revision'], event['passed'], evidence)
    elif kind == 'fail':
        ledger.fail(task, attempt, event['worker_id'], evidence)
    elif kind == 'checkpoint':
        ledger.checkpoint_task(task, attempt, evidence)
    elif kind == 'retry':
        ledger.retry(task, attempt, evidence)
    elif kind == 'integrate':
        ledger.integrate(task, attempt, event['revision'], evidence)
    else:
        raise ValueError('unsupported native event kind')
    return {'kind': kind, 'task_id': task, 'attempt_id': attempt,
            'metrics': ledger.metrics(), 'native_execution_performed': False}
