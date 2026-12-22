"""Host observations are synthetic fixtures, not live capacity tests."""
import unittest

from core.host_contract import (normalize_capacity, discover_capabilities, select_model,
                                dispatch_contract, lifecycle_observation)


def obs(**overrides):
    base = {'source': 'synthetic', 'evidence': 'synthetic test fixture', 'verified': True}
    base.update(overrides)
    return base


def model(name, rank, efforts=None, **kwargs):
    base = {'model': name, 'rank': rank, 'supported': True, 'eligible': True,
            'suitable': True, 'evidence': 'synthetic model observation',
            'efforts': efforts or [effort('high'), effort('max')]}
    base.update(kwargs)
    return base


def effort(name, **kwargs):
    base = {'name': name, 'supported': True, 'recursive': False,
            'evidence': 'synthetic effort observation'}
    base.update(kwargs)
    return base


class HostContractTests(unittest.TestCase):
    def test_same_capacity_three_bases_no_double_count(self):
        for basis, capacity, unrelated in (
            ('total_including_overseer', 10, 3), ('worker_total', 9, 3),
            ('available_new', 4, None),
        ):
            with self.subTest(basis=basis):
                result = normalize_capacity(obs(capacity_basis=basis, reported_capacity=capacity,
                                                unrelated_workers=unrelated, run_counted_live=2))
                self.assertTrue(result['verified'])
                self.assertEqual(result['usable_run_capacity'], 6)
                self.assertEqual(result['available_new_slots'], 4)
                self.assertEqual(result['counted_live'], 2)
        self.assertIsNone(result['native_capacity'])

    def test_missing_and_unverified_capacity_never_admits(self):
        base = obs(capacity_basis='worker_total', reported_capacity=128,
                   unrelated_workers=0, run_counted_live=0)
        for override in ({'source': 'bundled_catalog'}, {'verified': False}, {'evidence': ''},
                         {'reported_capacity': None}, {'unrelated_workers': None},
                         {'capacity_basis': None}):
            with self.subTest(override=override):
                result = normalize_capacity(dict(base, **override))
                self.assertEqual(result['available_new_slots'], 0)
                self.assertFalse(result['verified'])
        without_count = dict(base)
        del without_count['run_counted_live']
        self.assertFalse(normalize_capacity(without_count)['verified'])
        with self.assertRaises(ValueError):
            normalize_capacity(dict(base, reported_capacity=True))

    def test_capacity_reduction_does_not_force_worker_termination(self):
        result = normalize_capacity(obs(capacity_basis='worker_total', reported_capacity=2,
                                       unrelated_workers=1, run_counted_live=3))
        self.assertEqual(result['counted_live'], 3)
        self.assertEqual(result['available_new_slots'], 0)
        self.assertTrue(result['reasons'])

    def test_select_ranked_eligible_models_not_names_and_exclude_recursive_ultra(self):
        capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
            models=[model('aaa', 2), model('zzz', 1),
                    model('strong-but-locked', 99, eligible=False),
                    model('task-fit', 3, [effort('max'), effort('ultra', rank=7, recursive=True),
                                          effort('persistent', rank=9)])]))
        selected = select_model(capabilities, strict=True)
        self.assertEqual(selected['model'], 'task-fit')
        self.assertEqual(selected['reasoning_effort'], 'max')
        self.assertTrue(selected['strongest_verified'])
        self.assertFalse(selected['dispatch_permitted'])
        self.assertIsNone(selected['actual_worker_model'])
        self.assertEqual(selected['head'], 'session-inherited')

    def test_verified_host_enforces_no_nested_workers_and_can_allow_ultra(self):
        capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
            no_nested_workers=True, models=[model('fit', 1, [effort('max'),
                effort('ultra', recursive=True, rank=7)])]))
        self.assertEqual(select_model(capabilities)['reasoning_effort'], 'ultra')

    def test_unverified_rank_is_fallback_not_strongest(self):
        capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
                                                 models=[model('unknown-rank', None)]))
        result = select_model(capabilities)
        self.assertEqual(result['model'], 'unknown-rank')
        self.assertTrue(result['requires_approval'])
        self.assertFalse(result['strongest_verified'])
        self.assertIsNone(select_model(capabilities, strict=True)['model'])
        bundled = discover_capabilities(obs(source='bundled_catalog', model_override=True,
            effort_override=True, models=[model('model', 100)]))
        self.assertIsNone(select_model(bundled)['model'])

    def test_unknown_effort_on_stronger_model_prevents_verified_maximum(self):
        for unknown in (effort('max', supported=None), effort('max', recursive=None),
                        effort('max', evidence=None)):
            with self.subTest(unknown=unknown):
                capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
                    models=[model('known-low', 1), model('stronger', 10, [unknown])]))
                fallback = select_model(capabilities)
                self.assertEqual(fallback['model'], 'known-low')
                self.assertFalse(fallback['strongest_verified'])
                self.assertTrue(fallback['requires_approval'])
                self.assertIsNone(select_model(capabilities, strict=True)['model'])

    def test_unknown_higher_effort_on_same_model_prevents_verified_maximum(self):
        capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
            models=[model('fit', 1, [effort('high'), effort('max', supported=None)])]))
        fallback = select_model(capabilities)
        self.assertEqual(fallback['reasoning_effort'], 'high')
        self.assertFalse(fallback['strongest_verified'])
        self.assertIsNone(select_model(capabilities, strict=True)['model'])

    def test_known_unsupported_or_lower_ranked_effort_does_not_obscure_maximum(self):
        capabilities = discover_capabilities(obs(model_override=True, effort_override=True,
            models=[model('fit', 10, [effort('high'), effort('max', supported=False)]),
                    model('weaker', 1, [effort('max', supported=None)])]))
        selected = select_model(capabilities, strict=True)
        self.assertEqual(selected['model'], 'fit')
        self.assertEqual(selected['reasoning_effort'], 'high')
        self.assertTrue(selected['strongest_verified'])

    def test_dispatch_contract_never_authorizes_and_rejects_recursion(self):
        assignment = {'task_id': 't', 'attempt_id': 'a1', 'role': 'forge'}
        capable = discover_capabilities(obs(dispatch=True, status=True))
        envelope = dispatch_contract(assignment, capabilities=capable)
        self.assertTrue(envelope['supported'])
        self.assertFalse(envelope['dispatch_permitted'])
        self.assertTrue(envelope['requires_atomic_reservation'])
        with self.assertRaises(ValueError):
            dispatch_contract(assignment, capabilities=capable, parent='worker')
        self.assertFalse(dispatch_contract(assignment, capabilities=discover_capabilities(
            obs(dispatch=True)))['supported'])

    def test_unknown_lifecycle_keeps_capacity_until_verified_denial_or_termination(self):
        for status in ('reserved', 'starting', 'active', 'idle', 'produced', 'timeout',
                       'termination_pending', 'termination_unconfirmed', 'unknown'):
            self.assertTrue(lifecycle_observation(obs(status=status))['counts_toward_live'])
        self.assertTrue(lifecycle_observation(obs(status='denied'))['counts_toward_live'])
        self.assertFalse(lifecycle_observation(obs(status='denied', worker_started=False))['counts_toward_live'])
        self.assertTrue(lifecycle_observation(obs(status='denied', worker_started=False, worker_id='contradictory'))['counts_toward_live'])
        self.assertTrue(lifecycle_observation(obs(status='terminated'))['counts_toward_live'])
        self.assertTrue(lifecycle_observation(obs(status='terminated', worker_id='worker-1',
                                                   verified=False))['counts_toward_live'])
        result = lifecycle_observation(obs(status='terminated', worker_id='worker-1',
                                           actual_model='model-x', actual_reasoning_effort='max'))
        self.assertFalse(result['counts_toward_live'])
        self.assertEqual(result['actual_model'], 'model-x')


if __name__ == '__main__':
    unittest.main()
