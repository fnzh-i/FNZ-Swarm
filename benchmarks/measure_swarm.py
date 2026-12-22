#!/usr/bin/env python3
"""Synthetic scheduler overhead, not native AI throughput or session allowance."""
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.scheduler import plan_admission


def tasks(count):
    return [{'id': str(i), 'objective': 'bounded fixture', 'role': 'forge',
             'read_paths': [], 'write_paths': ['src/'+str(i)], 'dependencies': [],
             'acceptance': ['fixture'], 'preserved': ['baseline'], 'approved': True,
             'retry_limit': 0, 'risk': 'low', 'review_required': False,
             'revision': 'fixture', 'state': 'pending', 'attempt_number': 0}
            for i in range(count)]


def scenario(capacity, packages=128):
    graph = {task['id']: task for task in tasks(packages)}
    waves = distinct = peak = 0
    while distinct < packages:
        decision = plan_admission(graph, live_ceiling=capacity, counted_live=0,
                                  distinct_used=distinct, max_distinct=packages,
                                  leases=[], max_attempts=packages, max_work_packages=packages)
        selected = decision['candidate_ids']
        if not selected:
            raise AssertionError('fixture deadlocked')
        peak = max(peak, len(selected))
        # Idealized completion/termination fixture, not actual worker execution.
        for ident in selected:
            graph[ident].update(state='verified', attempt_number=1)
        waves += 1
        distinct += len(selected)
    return {'synthetic_capacity':capacity, 'simulated_packages':distinct,
            'simulated_waves':waves, 'peak_proposed_in_wave':peak}


def measure(repeats=5):
    rows = []
    for capacity in (6, 16, 32, 64, 128):
        samples = []
        for _ in range(repeats):
            start = time.perf_counter()
            result = scenario(capacity)
            samples.append((time.perf_counter()-start)*1000)
        rows.append(dict(result, scheduler_median_ms=round(statistics.median(samples),3)))
    return {'fixture_only':True,'inference_calls':0,'native_agents_launched':0,
            'session_usage':None,'extra_api_cost_usd':0,'repeats':repeats,
            'scenarios':rows,'note':'Only deterministic scheduler overhead and idealized waves; no AI speed or quota claims.'}


if __name__ == '__main__':
    print(json.dumps(measure(),indent=2))
