import unittest
from core.control import route


class RoutingTests(unittest.TestCase):
    def test_simple_uses_zero_workers_and_inherits_head(self):
        result = route(capability='C1')
        self.assertEqual(result['proposed_workers'], 0)
        self.assertIsNone(result['model'])
        self.assertIsNone(result['reasoning_effort'])
        self.assertEqual(result['extra_api_budget_usd'], 0)

    def test_solo_and_plan_never_delegate(self):
        for mode in ('solo', 'plan'):
            result = route(mode=mode, profile='performance', independent_tasks=10, host_capacity=6, allowance_known=True)
            self.assertEqual(result['proposed_workers'], 0)
            self.assertEqual(result['read_only'], mode == 'plan')

    def test_selective_delegation(self):
        self.assertEqual(route(mode='delegate', independent_tasks=1, host_capacity=3)['proposed_workers'], 1)
        self.assertEqual(route(mode='delegate', independent_tasks=9, host_capacity=6)['proposed_workers'], 2)

    def test_host_unknown_and_allowance_unknown_are_conservative(self):
        self.assertEqual(route(independent_tasks=5)['proposed_workers'], 0)
        self.assertEqual(route(mode='swarm', profile='performance', independent_tasks=6, host_capacity=6)['proposed_workers'], 2)

    def test_cap_and_notification(self):
        r = route(mode='swarm', profile='performance', independent_tasks=20, host_capacity=20, allowance_known=True)
        self.assertEqual(r['proposed_workers'], 6)
        self.assertTrue(r['notify_before_spawn'])

    def test_economy(self):
        self.assertEqual(route(profile='economy', independent_tasks=5, host_capacity=6)['proposed_workers'], 1)

    def test_critical_cannot_be_overridden(self):
        for capability in ('C4', 'C5'):
            r = route(capability=capability, risk='critical', bounded_override=True, independent_tasks=2, host_capacity=6)
            self.assertTrue(r['pause_affected_work'])
            self.assertEqual(r['proposed_workers'], 0)

    def test_bounded_noncritical_override(self):
        self.assertTrue(route(capability='C4')['pause_affected_work'])
        self.assertFalse(route(capability='C4', bounded_override=True)['pause_affected_work'])

    def test_invalid_input(self):
        for kwargs in ({'mode':'fake'}, {'independent_tasks':-1}, {'host_capacity':1.5}, {'risk':'fake'}):
            with self.assertRaises(ValueError):
                route(**kwargs)
