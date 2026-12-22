"""Offline synthetic state-machine and concurrency checks; no native dispatch."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import tempfile
import unittest

from core.state import ElasticLedger, Ledger, normalize_paths

def host(status, worker_id=None, *, worker_started=None, **kwargs):
    observed = {'status': status, 'worker_id': worker_id, 'verified': True,
                'source': 'synthetic', 'evidence': 'offline fixture only'}
    if worker_started is not None:
        observed['worker_started'] = worker_started
    observed.update(kwargs)
    return observed


def review_evidence(reviewer_id, revision, **kwargs):
    observed = {'reviewer_id': reviewer_id, 'revision': revision, 'verified': True,
                'independent': True, 'source': 'synthetic',
                'evidence': 'independent synthetic review', 'exit_code': 0}
    observed.update(kwargs)
    return observed


POLICY = {
    'schema': 2, 'policy_version': '4.5', 'approved': True,
    'max_parallel': 128, 'max_distinct_workers': 128,
}


def contract(ident, reads=(), writes=(), dependencies=(), **kwargs):
    task = {
        'id': ident, 'objective': 'bounded synthetic task', 'role': 'forge',
        'read_paths': list(reads), 'write_paths': list(writes),
        'dependencies': list(dependencies), 'acceptance': ['checks pass'],
        'preserved': ['frozen'], 'retry_limit': 1, 'approved': True,
        'review_required': True, 'revision': 'base-revision', 'risk': 'moderate',
    }
    task.update(kwargs)
    return task


def admit(args):
    path, repo, ident, cap = args
    ledger = ElasticLedger(path, cap, POLICY, repo)
    try:
        ledger.reserve(ident, 'attempt-' + ident, 'reservation-' + ident, 'forge')
        return ident
    except ValueError:
        return None


class ElasticStateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.path = self.repo / 'ledger.json'
        self.ledger = ElasticLedger(self.path, 2, POLICY, self.repo)

    def add(self, ident, **kwargs):
        self.ledger.add(contract(ident, **kwargs))

    def launch(self, ident, attempt=None, worker=None):
        attempt = attempt or 'attempt-' + ident
        worker = worker or 'worker-' + ident
        self.ledger.reserve(ident, attempt, 'reservation-' + attempt, 'forge')
        self.ledger.reconcile_spawn(ident, attempt, 'attached', worker, host('active', worker))
        return attempt, worker

    def test_explicit_policy_never_upgrades_legacy(self):
        for invalid in (
            None, {}, dict(POLICY, approved=False), dict(POLICY, max_parallel=129),
            dict(POLICY, max_parallel=True), dict(POLICY, max_distinct_workers=0),
            dict(POLICY, policy_version='unknown'),
        ):
            with self.subTest(policy=invalid), self.assertRaises(ValueError):
                ElasticLedger(self.path, 1, invalid, self.repo)
        for cap in (True, 129, -1, 1.0):
            with self.assertRaises(ValueError):
                ElasticLedger(self.path, cap, POLICY, self.repo)
        with self.assertRaises(ValueError):
            Ledger(self.path, 128)
        self.add('a')
        with self.assertRaises(ValueError):
            Ledger(self.path).read()
        with self.assertRaises(ValueError):
            ElasticLedger(self.path, 1, dict(POLICY, max_parallel=16), self.repo).read()

    def test_synthetic_128_atomic_admissions_and_no_overflow(self):
        ledger = ElasticLedger(self.path, 128, POLICY, self.repo)
        # 140 independent work packages, not 140 real agent spawns.
        for index in range(140):
            ident = str(index)
            ledger.add(contract(ident, writes=['src/' + ident + '.py']))
        with ProcessPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(admit, [(str(self.path), str(self.repo), str(i), 128)
                                            for i in range(140)]))
        admitted = [ident for ident in results if ident is not None]
        self.assertEqual(len(admitted), 128)
        self.assertEqual(len(set(admitted)), 128)
        self.assertEqual(ledger.metrics()['counted_live'], 128)
        self.assertEqual(ledger.metrics()['unknown_reservations'], 128)
        self.assertEqual(ledger.metrics()['distinct_used'], 0)
        self.assertEqual(ledger.metrics()['peak_live'], 128)
        for ident in admitted:
            ledger.reconcile_spawn(ident, 'attempt-' + ident, 'attached',
                                   'synthetic-worker-' + ident, host('active', 'synthetic-worker-' + ident))
        self.assertEqual(ledger.metrics()['distinct_used'], 128)
        self.assertEqual(ledger.metrics()['unknown_reservations'], 0)
        self.assertEqual(ledger.metrics()['synthetic_distinct_used'], 128)
        self.assertEqual(ledger.metrics()['native_distinct_used'], 0)

    def test_capacity_six_limits_128_requested_policy(self):
        ledger = ElasticLedger(self.path, 6, POLICY, self.repo)
        for index in range(12):
            ident = str(index)
            ledger.add(contract(ident, writes=['src/'+ident+'.py']))
        with ProcessPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(admit, [(str(self.path), str(self.repo), str(i), 6)
                                            for i in range(12)]))
        self.assertEqual(sum(ident is not None for ident in results), 6)
        self.assertEqual(ledger.metrics()['peak_live'], 6)

    def test_shared_read_paths_and_conflicting_write_leases(self):
        self.add('a', reads=['src'], writes=[])
        self.add('b', reads=['src/shared.py'], writes=[])
        self.add('c', writes=['src/shared.py'])
        self.launch('a')
        self.launch('b')
        bigger = ElasticLedger(self.path, 4, POLICY, self.repo)
        with self.assertRaisesRegex(ValueError, 'overlapping lease'):
            bigger.reserve('c', 'attempt-c', 'owner-c', 'forge')

    def test_path_normalization_and_symlink_escape(self):
        (self.repo/'inside').mkdir()
        (self.repo/'alias').symlink_to(self.repo/'inside')
        self.assertEqual(normalize_paths(self.repo, ['alias/a.py']), ['inside/a.py'])
        with self.assertRaises(ValueError):
            normalize_paths(self.repo, ['alias/a.py', 'inside/a.py'])
        with tempfile.TemporaryDirectory() as outside:
            (self.repo/'escape').symlink_to(Path(outside))
            for unsafe in ('escape/file.py', '../outside', '/etc/passwd', '.', 'src/../file.py',
                           'src\\file.py', 'a\x00b', 'C:drive/path'):
                with self.subTest(path=unsafe), self.assertRaises(ValueError):
                    self.add('bad', writes=[unsafe])
        self.add('a', writes=['inside/A.py'])
        self.add('b', reads=['alias/a.py'])
        self.launch('a')
        with self.assertRaisesRegex(ValueError, 'overlapping lease'):
            self.launch('b')

    def test_scope_change_after_add_rejected(self):
        self.add('a', writes=['future/file.py'])
        (self.repo/'renamed').mkdir()
        (self.repo/'future').symlink_to(self.repo/'renamed')
        with self.assertRaisesRegex(ValueError, 'scope resolution changed'):
            self.launch('a')

    def test_candidate_review_dependency_and_termination_are_separate(self):
        self.add('a', writes=['a.py'])
        self.add('b', writes=['b.py'], dependencies=['a'])
        self.add('c', writes=['a.py'])
        attempt, worker = self.launch('a')
        self.ledger.produce('a', attempt, worker, {'test_exit_code': 0}, 'artifact-a')
        self.assertEqual(self.ledger.read()['tasks']['a']['state'], 'review_pending')
        with self.assertRaisesRegex(ValueError, 'dependency'):
            self.launch('b')
        for reviewer, revision, evidence in ((worker, 'artifact-a', review_evidence(worker, 'artifact-a')),
                                                ('reviewer', 'stale', review_evidence('reviewer', 'stale')),
                                                ('reviewer', 'artifact-a', review_evidence('reviewer', 'artifact-a', exit_code=1)),
                                                ('reviewer', 'artifact-a', 'unverified string')):
            with self.assertRaises(ValueError):
                self.ledger.review('a', attempt, reviewer, revision, True, evidence)
        self.ledger.review('a', attempt, 'reviewer', 'artifact-a', True, review_evidence('reviewer', 'artifact-a'))
        self.assertEqual(self.ledger.metrics()['verified'], 1)
        self.assertEqual(self.ledger.metrics()['counted_live'], 1)
        with self.assertRaisesRegex(ValueError, 'overlapping lease'):
            self.launch('c')
        self.launch('b')
        with self.assertRaisesRegex(ValueError, 'still modify'):
            self.ledger.integrate('a', attempt, 'artifact-a', 'merge check')
        self.ledger.reconcile_termination('a', attempt, worker, 'unknown', 'timeout')
        self.assertEqual(self.ledger.metrics()['counted_live'], 2)
        with self.assertRaises(ValueError):
            self.ledger.reconcile_termination('a', attempt, worker, 'terminated')
        self.ledger.reconcile_termination('a', attempt, worker, 'terminated', host('terminated', worker))
        self.ledger.integrate('a', attempt, 'artifact-a', 'merge check')
        self.launch('c')
        self.assertEqual(self.ledger.read()['tasks']['a']['state'], 'integrated')

    def test_review_job_must_target_exact_candidate_and_independent_native_worker(self):
        self.add('a', writes=['a.py'])
        self.add('review', reads=['a.py'], review_of='a', review_revision='artifact-a',
                 risk='low', review_required=False)
        attempt, worker = self.launch('a')
        with self.assertRaises(ValueError):
            self.launch('review')
        self.ledger.produce('a', attempt, worker, {'exit_code': 0}, 'artifact-a')
        self.ledger.reconcile_termination('a', attempt, worker, 'terminated', host('terminated', worker))
        with self.assertRaisesRegex(ValueError, 'own review'):
            self.ledger.reserve('review', 'self-review', worker, 'forge')
        review_attempt, review_worker = self.launch('review')
        with self.assertRaises(ValueError):
            self.ledger.review('a', attempt, review_worker, 'artifact-a', True, review_evidence(review_worker, 'artifact-a'))
        self.ledger.produce('review', review_attempt, review_worker, {'exit_code': 0}, 'review-evidence')
        with self.assertRaisesRegex(ValueError, 'independently assigned'):
            self.ledger.review('a', attempt, 'false-reviewer', 'artifact-a', True, review_evidence('false-reviewer', 'artifact-a'))
        self.ledger.review('a', attempt, review_worker, 'artifact-a', True, review_evidence(review_worker, 'artifact-a'))
        self.assertEqual(self.ledger.read()['tasks']['a']['state'], 'verified')

    def test_bad_native_review_identity_retains_slot_for_termination(self):
        self.add('a')
        self.add('review', review_of='a', review_revision='artifact-a',
                 risk='low', review_required=False)
        attempt, worker = self.launch('a')
        self.ledger.produce('a', attempt, worker, {'exit_code': 0}, 'artifact-a')
        self.ledger.reconcile_termination('a', attempt, worker, 'terminated', host('terminated', worker))
        self.ledger.reserve('review', 'review-x', 'another-owner', 'forge')
        with self.assertRaisesRegex(ValueError, 'slot retained'):
            self.ledger.reconcile_spawn('review', 'review-x', 'attached', worker, host('active', worker))
        self.assertEqual(self.ledger.metrics()['counted_live'], 1)
        self.assertEqual(self.ledger.read()['tasks']['review']['state'], 'checkpointed')
        self.ledger.reconcile_termination('review', 'review-x', worker, 'terminated', host('terminated', worker))
        self.assertEqual(self.ledger.metrics()['counted_live'], 0)

    def test_unknown_spawn_keeps_slot_and_lease_until_proven_no_start(self):
        self.add('a', writes=['a.py'])
        self.add('b', writes=['a.py'])
        self.ledger.reserve('a', 'x', 'owner', 'forge')
        self.ledger.reconcile_spawn('a', 'x', 'unknown', evidence='ambiguous timeout')
        self.assertEqual(self.ledger.metrics()['unknown_reservations'], 1)
        with self.assertRaises(ValueError):
            self.ledger.reconcile_spawn('a', 'x', 'denied')
        with self.assertRaises(ValueError):
            self.launch('b')
        with self.assertRaises(ValueError):
            self.ledger.retry('a', 'x', 'try again')
        self.ledger.reconcile_spawn('a', 'x', 'denied', evidence=host('denied', worker_started=False))
        self.assertEqual(self.ledger.metrics()['counted_live'], 0)
        self.assertEqual(self.ledger.metrics()['distinct_used'], 0)
        self.launch('b')

    def test_checkpointed_spawn_can_be_reconciled_without_freeing_lease(self):
        self.add('a', writes=['a.py'])
        self.add('b', writes=['a.py'])
        self.ledger.reserve('a', 'x', 'owner', 'forge')
        self.ledger.checkpoint_task('a', 'x', 'user requested stop')
        self.ledger.reconcile_spawn('a', 'x', 'attached', 'late-worker', host('active', 'late-worker'))
        with self.assertRaises(ValueError):
            self.launch('b')
        self.ledger.reconcile_termination('a', 'x', 'late-worker', 'terminated', host('terminated', 'late-worker'))
        self.launch('b')
        self.assertEqual(self.ledger.read()['tasks']['a']['state'], 'checkpointed')

    def test_retry_limits_reject_stale_and_duplicate_callbacks(self):
        self.add('a')
        attempt, worker = self.launch('a')
        self.ledger.fail('a', attempt, worker, 'first test failed')
        with self.assertRaises(ValueError):
            self.ledger.retry('a', attempt, 'new evidence')
        with self.assertRaises(ValueError):
            self.ledger.reconcile_termination('a', attempt, 'wrong-worker', 'terminated', 'stop')
        self.ledger.reconcile_termination('a', attempt, worker, 'terminated', host('terminated', worker))
        with self.assertRaisesRegex(ValueError, 'new evidence'):
            self.ledger.retry('a', attempt, 'first test failed')
        self.ledger.retry('a', attempt, 'new failing fixture now available')
        self.assertEqual(self.ledger.read()['tasks']['a']['retry_evidence'], 'new failing fixture now available')
        with self.assertRaises(ValueError):
            self.launch('a', attempt)
        new_attempt, new_worker = self.launch('a', 'attempt-a-next', 'worker-a-next')
        for method, args in (
            ('produce', ('a', attempt, worker, 'late result', 'old')),
            ('reconcile_termination', ('a', attempt, worker, 'terminated', 'late callback')),
            ('review', ('a', attempt, 'reviewer', 'old', True, 'late review')),
        ):
            with self.assertRaises(ValueError):
                getattr(self.ledger, method)(*args)
        self.ledger.fail('a', new_attempt, new_worker, 'second test failed')
        self.ledger.reconcile_termination('a', new_attempt, new_worker, 'terminated', host('terminated', new_worker))
        with self.assertRaisesRegex(ValueError, 'retry limit'):
            self.ledger.retry('a', new_attempt, 'new evidence again')
        self.assertEqual(self.ledger.metrics()['distinct_used'], 2)

    def test_pending_legacy_migration_is_explicit_and_backs_up_bytes(self):
        old = Ledger(self.path)
        old.add({'id': 'a', 'objective': 'pending', 'role': 'forge', 'files': ['a.py'],
                 'dependencies': [], 'acceptance': ['pass'], 'preserved': ['frozen'],
                 'retry_limit': 2, 'approved': True})
        raw = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.ledger.read()
        backup = self.ledger.migrate_pending_legacy('revalidated', 'explicit synthetic migration')
        self.assertEqual(backup.read_bytes(), raw)
        self.assertEqual(self.ledger.read()['tasks']['a']['write_paths'], ['a.py'])
        self.assertEqual(self.ledger.read()['tasks']['a']['state'], 'pending')
        with self.assertRaises(ValueError):
            old.read()

    def test_active_legacy_cannot_migrate(self):
        old = Ledger(self.path)
        old.add({'id': 'a', 'objective': 'work', 'role': 'forge', 'files': ['a.py'],
                 'dependencies': [], 'acceptance': ['pass'], 'preserved': ['frozen'],
                 'retry_limit': 2, 'approved': True})
        old.claim('a', 'active-worker', 'forge')
        raw = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.ledger.migrate_pending_legacy('revision', 'not enough proof')
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual(old.read()['workers']['active-worker'], 'active')

    def test_invalid_review_and_recursive_or_paid_reservations_fail_closed(self):
        for risk_policy in ({'review_required': False}, {'approved': False}, {'retry_limit': True},
                            {'risk': 'unknown'}, {'attempt_id': 'forged'}):
            with self.assertRaises(ValueError):
                self.add('bad', **risk_policy)
        self.add('a')
        for kwargs in ({'parent': 'worker'}, {'adapter': 'paid'}):
            with self.assertRaises(ValueError):
                self.ledger.reserve('a', 'x', 'owner', 'forge', **kwargs)
        self.assertEqual(self.ledger.metrics()['counted_live'], 0)

    def test_atomic_wave_preflight_and_effective_budgets(self):
        self.ledger.add_graph([contract('b', dependencies=['a']), contract('a'), contract('c')])
        for kwargs in (
                {'max_attempts': True}, {'max_work_packages': -1}, {'expected_counted_live': 1.5},
                {'max_distinct_workers': False}, {'max_attempts': 0}, {'max_work_packages': 2},
                {'expected_counted_live': 1}, {'max_distinct_workers': 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.ledger.reserve('a', 'attempt-a', 'owner-a', 'forge', **kwargs)
        self.assertEqual(self.ledger.metrics()['attempts'], 0)
        self.ledger.reserve('a', 'attempt-a', 'owner-a', 'forge',
                            max_attempts=1, max_work_packages=3, expected_counted_live=0,
                            max_distinct_workers=1)
        with self.assertRaisesRegex(ValueError, 'stale live-worker'):
            self.ledger.reserve('c', 'attempt-c', 'owner-c', 'forge', expected_counted_live=0)
        with self.assertRaisesRegex(ValueError, 'distinct-worker'):
            self.ledger.reserve('c', 'attempt-c', 'owner-c', 'forge', max_distinct_workers=1)
        self.ledger.reconcile_spawn('a', 'attempt-a', 'denied', evidence=host('denied', worker_started=False))
        with self.assertRaisesRegex(ValueError, 'attempt budget'):
            self.ledger.reserve('c', 'attempt-c', 'owner-c', 'forge', max_attempts=1)
        self.ledger.reserve('c', 'attempt-c', 'owner-c', 'forge',
                            max_attempts=2, expected_counted_live=0, max_distinct_workers=1)

    def test_graph_initialization_is_atomic_and_rejects_lifecycle_import(self):
        for graph in ([contract('a'), contract('a')],
                      [contract('a', dependencies=['missing'])],
                      [contract('a', dependencies=['b']), contract('b', dependencies=['a'])],
                      [contract('a', dependencies=['b']),
                       contract('b', review_of='a', review_revision='revision')],
                      [contract('a', state='verified')],
                      [contract('a', attempt_number=False)],
                      [contract('a'), contract('b', review_of='a', review_revision='rev', writes=['x.py'])]):
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                self.ledger.add_graph(graph)
            self.assertFalse(self.path.exists())
        self.ledger.add_graph({'b': contract('b', dependencies=['a']),
                               'a': contract('a', state='pending', attempt_number=0)})
        saved = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.ledger.add_graph([contract('c')])
        self.assertEqual(self.path.read_bytes(), saved)

    def test_only_verified_host_evidence_can_release_capacity(self):
        self.add('a', writes=['a.py'])
        self.ledger.reserve('a', 'x', 'owner', 'forge')
        for invalid in ('timeout', host('timeout'), host('denied'),
                        host('denied', worker_started=False, verified=False),
                        host('denied', worker_id='contradiction', worker_started=False)):
            with self.assertRaises(ValueError):
                self.ledger.reconcile_spawn('a', 'x', 'denied', evidence=invalid)
        self.assertEqual(self.ledger.metrics()['counted_live'], 1)
        self.ledger.reconcile_spawn('a', 'x', 'attached', 'worker', host('active', 'worker'))
        self.ledger.fail('a', 'x', 'worker', 'test failed')
        for invalid in ('timeout', host('timeout', 'worker'),
                        host('terminated', 'wrong'), host('terminated', 'worker', verified=False)):
            with self.assertRaises(ValueError):
                self.ledger.reconcile_termination('a', 'x', 'worker', 'terminated', invalid)
        self.assertEqual(self.ledger.metrics()['counted_live'], 1)
        self.ledger.reconcile_termination('a', 'x', 'worker', 'terminated', host('terminated', 'worker'))
        self.assertEqual(self.ledger.metrics()['counted_live'], 0)

    def test_hand_corrupted_terminal_or_verified_state_cannot_release_leases(self):
        self.add('a')
        self.add('b', dependencies=['a'])
        attempt, worker = self.launch('a')
        self.ledger.produce('a', attempt, worker, {'exit_code': 0}, 'artifact-a')
        original = self.path.read_bytes()
        saved = json.loads(original)
        saved['attempts'][attempt]['slot_state'] = 'terminated'
        self.path.write_text(json.dumps(saved))
        with self.assertRaises(ValueError):
            self.ledger.read()
        self.path.write_bytes(original)
        saved = json.loads(original)
        saved['tasks']['a']['state'] = 'verified'
        self.path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, 'passing review'):
            self.launch('b')

    def test_unknown_persisted_slot_state_cannot_release_capacity(self):
        self.add('a', writes=['a.py'])
        self.add('b', writes=['b.py'])
        self.launch('a')
        saved = json.loads(self.path.read_text())
        saved['attempts']['attempt-a']['slot_state'] = 'unexpected-corrupt-state'
        self.path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, 'invalid persisted attempt state'):
            self.launch('b')

    def test_corrupt_policy_fails_closed(self):
        self.add('a')
        saved = json.loads(self.path.read_text())
        saved['policy']['approved'] = False
        self.path.write_text(json.dumps(saved))
        with self.assertRaises(ValueError):
            self.ledger.reserve('a', 'x', 'owner', 'forge')


if __name__ == '__main__':
    unittest.main()
