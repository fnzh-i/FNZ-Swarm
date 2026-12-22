"""Synthetic scheduler and ledger invariants; no native worker launch."""
import copy
import tempfile
import unittest
from pathlib import Path

from core.scheduler import normalize_paths, validate_graph, ready_queue, plan_admission


def contract(name, **kwargs):
    base = {'id': name, 'role': 'forge', 'objective': 'bounded synthetic package ' + name,
            'read_paths': [], 'write_paths': ['src/' + name + '.py'], 'dependencies': [],
            'acceptance': ['tests pass'], 'preserved': ['FROZEN decisions'], 'approved': True,
            'risk': 'moderate', 'review_required': True, 'revision': 'base-1', 'retry_limit': 2}
    base.update(kwargs)
    return base


class SchedulerTests(unittest.TestCase):
    def test_128_ready_tasks_in_all_synthetic_capacity_tiers(self):
        tasks = [contract(f'work-{i:03d}') for i in range(128)]
        for capacity in (2, 4, 6, 8, 16, 32, 64, 128):
            with self.subTest(capacity=capacity):
                plan = plan_admission(tasks, live_ceiling=capacity, counted_live=0,
                                      distinct_used=0, max_distinct=128, max_attempts=128)
                self.assertEqual(plan['admissible_new_workers'], capacity)
                self.assertEqual(len(set(plan['candidate_ids'])), capacity)
                self.assertEqual(len(plan['ready_ids']), 128)
                self.assertTrue(plan['proposal_only'])

    def test_six_slot_waves_never_oversubscribe(self):
        graph = validate_graph([contract(f'wave-{i:03d}') for i in range(128)])
        distinct = 0
        peak = 0
        seen = set()
        while len(seen) < len(graph):
            plan = plan_admission(graph, live_ceiling=6, counted_live=0,
                                  distinct_used=distinct, max_distinct=128, max_attempts=128)
            ids = plan['candidate_ids']
            self.assertTrue(ids)
            self.assertLessEqual(len(ids), 6)
            peak = max(peak, len(ids))
            leases = []
            for task_id in ids:
                self.assertNotIn(task_id, seen)
                graph[task_id].update(state='running', attempt_number=1)
                leases.append(dict(graph[task_id], task_id=task_id, worker_id='fixture-' + task_id))
                seen.add(task_id)
                distinct += 1
            occupied = plan_admission(graph, live_ceiling=6, counted_live=len(leases),
                                      distinct_used=distinct, max_distinct=128,
                                      max_attempts=128, leases=leases)
            self.assertLessEqual(len(leases) + occupied['admissible_new_workers'], 6)
            for task_id in ids:
                graph[task_id]['state'] = 'verified'
            # Synthetic termination here, never inferred from produced state.
        self.assertEqual(distinct, 128)
        self.assertEqual(peak, 6)

    def test_dependencies_release_only_after_verified_and_critical_path_priority(self):
        graph = [
            contract('a', risk='high'),
            contract('b', dependencies=['a']),
            contract('c', dependencies=['b']),
            contract('d', risk='high'),
        ]
        self.assertEqual(ready_queue(graph), ['a', 'd'])
        graph[0]['state'] = 'produced'
        self.assertEqual(ready_queue(graph), ['d'])
        graph[0]['state'] = 'verified'
        self.assertEqual(ready_queue(graph), ['d', 'b'])
        graph[1]['state'] = 'integrated'
        self.assertIn('c', ready_queue(graph))
        for bad in ([contract('a', dependencies=['unknown'])],
                    [contract('a', dependencies=['b']), contract('b', dependencies=['a'])],
                    [contract('a'), contract('a')]):
            with self.assertRaises(ValueError):
                validate_graph(bad)

    def test_review_is_prioritized_only_for_exact_candidate_and_is_read_only(self):
        graph = [
            contract('implement', state='review_pending', candidate_revision='candidate-1'),
            contract('review', role='probe', read_paths=['src/implement.py'],
                     write_paths=[], review_of='implement', review_revision='candidate-1'),
            contract('other', risk='critical'),
        ]
        self.assertEqual(ready_queue(graph), ['review', 'other'])
        self.assertEqual(ready_queue(graph, leases=[dict(graph[0], task_id='implement')]), ['other'])
        graph[1]['review_revision'] = 'stale'
        self.assertEqual(ready_queue(graph), ['other'])
        graph[1]['review_revision'] = 'candidate-1'
        graph[1]['owner'] = graph[0]['owner'] = 'same-worker'
        self.assertEqual(ready_queue(graph), ['other'])
        graph[1]['write_paths'] = ['src/implement.py']
        with self.assertRaises(ValueError):
            ready_queue(graph)

    def test_conflicting_reads_writes_and_directory_leases(self):
        graph = [
            contract('a', write_paths=['src/sub']),
            contract('b', write_paths=['src/sub/b.py']),
            contract('c', read_paths=['src/sub/c.py'], write_paths=[]),
            contract('d', read_paths=['docs/README.md'], write_paths=[]),
            contract('e', read_paths=['docs/README.md'], write_paths=[]),
        ]
        self.assertEqual(ready_queue(graph), ['a', 'd', 'e'])
        active = {'task_id': 'active', 'read_paths': [], 'write_paths': ['SRC/SUB']}
        self.assertEqual(ready_queue(graph, leases=[active]), ['d', 'e'])

    def test_unsafe_paths_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'repo'
            root.mkdir()
            outside = Path(directory) / 'outside'
            outside.mkdir()
            (root / 'escape').symlink_to(outside, target_is_directory=True)
            (root / 'inside').mkdir()
            (root / 'alias').symlink_to(root / 'inside', target_is_directory=True)
            self.assertEqual(normalize_paths(['alias/new.py'], root), ['inside/new.py'])
            for unsafe in ('/absolute', '../escape', 'src/../escape', '.', 'escape/new.py', 'C:/outside'):
                with self.subTest(unsafe=unsafe), self.assertRaises(ValueError):
                    validate_graph([contract('a', write_paths=[unsafe])], root)
            with self.assertRaises(ValueError):
                normalize_paths(['inside/New.py', 'alias/new.py'], root)
            with self.assertRaises(ValueError):
                normalize_paths(['inside/café.py', 'inside/cafe\u0301.py'], root)

    def test_revision_drift_and_unapproved_contracts(self):
        old = [contract('a', state='verified')]
        current = copy.deepcopy(old)
        current[0]['revision'] = 'new'
        with self.assertRaises(ValueError):
            validate_graph(current, previous=old)
        current[0]['revision'] = 'base-1'
        current[0]['state'] = 'pending'
        with self.assertRaises(ValueError):
            validate_graph(current, previous=old)
        for task in [contract('a', approved=False), contract('a', review_required=False)]:
            with self.assertRaises(ValueError):
                validate_graph([task])

    def test_unconfirmed_reservations_and_attempt_budgets_hold(self):
        tasks = [contract('a', state='reserved', attempt_number=1), contract('b'), contract('c')]
        lease = dict(tasks[0], task_id='a', worker_id=None, slot_state='termination_unconfirmed')
        result = plan_admission(tasks, live_ceiling=6, counted_live=1, distinct_used=0,
                                max_distinct=2, max_attempts=2, leases=[lease])
        self.assertEqual(result['candidate_ids'], ['b'])
        self.assertEqual(result['unknown_reservations'], 1)
        self.assertEqual(result['remaining_distinct_workers'], 1)
        paused = plan_admission(tasks, live_ceiling=6, counted_live=1, distinct_used=0,
                                max_distinct=2, max_attempts=2, leases=[lease], stop_reason='quota')
        self.assertEqual(paused['admissible_new_workers'], 0)
        self.assertEqual(paused['stop_reason'], 'quota')
        missing = plan_admission(tasks, live_ceiling=6, counted_live=1, distinct_used=0,
                                  max_distinct=2, max_attempts=2)
        self.assertEqual(missing['admissible_new_workers'], 0)
        self.assertIn('scopes unknown', missing['stop_reason'])

    def test_retry_requires_new_evidence_within_finite_budget(self):
        task = contract('a', state='retry_ready', attempt_number=1)
        self.assertEqual(ready_queue([task]), [])
        task['retry_evidence'] = 'fresh synthetic evidence'
        self.assertEqual(ready_queue([task]), ['a'])
        task['attempt_number'] = 3
        self.assertEqual(ready_queue([task]), [])

    def test_host_limits_and_work_package_stop(self):
        tasks = [contract('a'), contract('b')]
        result = plan_admission(tasks, live_ceiling=0, counted_live=0, distinct_used=0,
                                max_distinct=128, max_attempts=2)
        self.assertEqual(result['admissible_new_workers'], 0)
        result = plan_admission(tasks, live_ceiling=6, counted_live=0, distinct_used=0,
                                max_distinct=128, max_attempts=2, max_work_packages=1)
        self.assertEqual(result['admissible_new_workers'], 0)
        self.assertIn('work package ceiling', result['stop_reason'])
        with self.assertRaises(ValueError):
            plan_admission(tasks, live_ceiling=True, counted_live=0, distinct_used=0,
                           max_distinct=128, max_attempts=2)


if __name__ == '__main__':
    unittest.main()
