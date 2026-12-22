import unittest

from core.commands import normalize_request
from core.resources import resolve_capacity, warning_envelope


class ResourceTests(unittest.TestCase):
    def test_host_budget_and_tasks_are_independent_caps(self):
        request = normalize_request(breadth='megazerg', agents=128)
        out = resolve_capacity(request, 'balanced', 64, True, 5, 16)
        self.assertEqual(out['effective_total_ceiling'], 128)
        self.assertEqual(out['effective_parallel_ceiling'], 16)
        self.assertEqual(out['proposed_workers'], 5)
        self.assertEqual(out['eligible_tiers'], [2, 4, 8, 16])

    def test_policy_caps_and_serial(self):
        req = normalize_request(breadth='zerg', agents=128)
        out = resolve_capacity(req, 'balanced', 1024, True, 1024, 128)
        self.assertEqual(out['effective_total_ceiling'], 32)
        self.assertEqual(out['proposed_workers'], 32)
        self.assertEqual(warning_envelope(req)['total_agents'], 32)
        self.assertEqual(warning_envelope(req)['parallel_agents'], 32)
        solo = normalize_request(mode='solo', breadth='megazerg')
        self.assertEqual(resolve_capacity(solo, 'performance', 128, True, 128)
                         ['proposed_workers'], 0)

    def test_verified_host_observation_unknown_allowance(self):
        req = normalize_request(breadth='megazerg')
        self.assertEqual(resolve_capacity(req, 'performance', None, True, 128)
                         ['effective_parallel_ceiling'], 0)
        self.assertEqual(resolve_capacity(req, 'performance', 128, False, 128)
                         ['effective_parallel_ceiling'], 2)
        self.assertEqual(resolve_capacity(req, 'performance', 128, True, 128)
                         ['effective_parallel_ceiling'], 2)

    def test_reduced_safe_capacity_never_inflates(self):
        req = normalize_request(breadth='megazerg')
        for cap in (0, 1, 5, 128):
            observed = resolve_capacity(req, 'performance', 6, False, 128, cap)
            self.assertLessEqual(observed['effective_parallel_ceiling'], min(2, cap))

    def test_inconsistent_request_cannot_bypass_policy(self):
        req = normalize_request()
        with self.assertRaises(ValueError):
            resolve_capacity(dict(req, high_resource=True), 'balanced', 128, True, 128)
        with self.assertRaises(ValueError):
            warning_envelope(dict(req, requested_agent_ceiling=True))
