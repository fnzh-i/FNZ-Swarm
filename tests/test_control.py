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


class HighResourceRoutingTests(unittest.TestCase):
    def route_high(self, **changes):
        args = dict(quality='megacook', breadth='megazerg', agents=128,
                    parallel_agents=32, independent_tasks=128, host_capacity=64,
                    allowance_known=True, capability='C3', resource_safe_ceiling=128)
        args.update(changes)
        return route(**args)

    def approved(self, candidate):
        # Synthetic fixture emulates verified scoped-store output; it grants
        # no real native admission (the production caller must reread store).
        envelope = candidate['warning_envelope']
        return {'approved': True, 'warning_required': False,
                'revision': 'a' * 64, 'envelope': envelope.copy(),
                'acknowledged_envelope': envelope.copy()}

    def test_standard_swarm_does_not_scale_past_six(self):
        r = route(mode='swarm', profile='performance', independent_tasks=128,
                  host_capacity=128, allowance_known=True, agents=128)
        self.assertEqual(r['proposed_workers'], 6)
        self.assertFalse(r['warning_required'])
        self.assertIsNone(r['warning_envelope'])

    def test_high_modes_are_pure_proposals(self):
        for quality, breadth, count in (
            ('megacook', 'standard', 2), ('adaptive', 'zerg', 32),
            ('adaptive', 'megazerg', 128), ('megacook', 'zerg', 32),
            ('megacook', 'megazerg', 128)
        ):
            r = route(quality=quality, breadth=breadth, independent_tasks=200,
                      host_capacity=200, allowance_known=True, resource_safe_ceiling=128)
            self.assertEqual(r['proposed_workers'], count)
            self.assertTrue(r['warning_required'])
            self.assertFalse(r['dispatch_allowed'])
            self.assertEqual(r['extra_api_budget_usd'], 0)
            self.assertIsNone(r['model'])
            self.assertIsNone(r['reasoning_effort'])
            self.assertEqual(r['initial_workers'], 0)
            self.assertTrue(r['proposal_only'])

    def test_modes_and_composition_have_canonical_identity(self):
        r = route(mode='megazerg', quality='megacook')
        self.assertEqual(r['mode_key'], 'megacook+megazerg')
        self.assertEqual(r['mode'], 'swarm')
        self.assertEqual(r['requested_agent_ceiling'], 128)
        self.assertEqual(r['warning_envelope']['parallel_agents'], 128)

    def test_warning_is_prospective_not_host_claim(self):
        r = self.route_high(host_capacity=6, allowance_known=False)
        self.assertEqual(r['effective_parallel_ceiling'], 2)
        self.assertEqual(r['warning_envelope']['total_agents'], 128)
        self.assertEqual(r['warning_envelope']['parallel_agents'], 32)
        self.assertEqual(r['proposed_workers'], 2)
        self.assertEqual(r['effective_total_ceiling'], 128)

    def test_matching_consent_and_capacity(self):
        for cap in (16, 32, 64, 128):
            r = self.route_high(host_capacity=cap, parallel_agents=128)
            c = self.approved(r)
            admitted = self.route_high(host_capacity=cap, parallel_agents=128, consent_match=c)
            self.assertFalse(admitted['warning_required'])
            self.assertTrue(admitted['dispatch_allowed'])
            self.assertEqual(admitted['proposed_workers'], cap)

    def test_consent_cannot_inflate_observed_capacity(self):
        c = self.approved(self.route_high())
        for capacity, available, expected in ((None, True, 0), (0, True, 0),
                                               (6, True, 6), (6, False, 2)):
            r = self.route_high(host_capacity=capacity, allowance_known=available,
                                consent_match=c)
            self.assertEqual(r['proposed_workers'], expected)
            self.assertEqual(r['dispatch_allowed'], bool(expected))

    def test_reject_malformed_stale_or_partial_approval(self):
        c = self.approved(self.route_high())
        for invalid in (True, False, c['acknowledged_envelope'], {},
                        dict(c, approved='true'), dict(c, warning_required=True),
                        dict(c, revision='missing'), dict(c, revision='bad'),
                        dict(c, envelope=dict(c['envelope'], parallel_agents=16)),
                        dict(c, acknowledged_envelope=dict(c['envelope'], parallel_agents=16))):
            r = self.route_high(consent_match=invalid)
            self.assertFalse(r['dispatch_allowed'])
            self.assertTrue(r['warning_required'])

    def test_serial_capability_and_economy_cannot_be_overridden(self):
        c = self.approved(self.route_high())
        for args in (dict(mode='solo'), dict(mode='plan'), dict(capability='C5'),
                     dict(capability='C4', risk='critical', bounded_override=True),
                     dict(profile='economy')):
            r = self.route_high(consent_match=c, **args)
            self.assertEqual(r['proposed_workers'], 0)
            self.assertFalse(r['dispatch_allowed'])
            if args.get('profile') == 'economy':
                self.assertTrue(r['conflict_resolution_required'])

    def test_resource_limits_and_model_fallback(self):
        c = self.approved(self.route_high())
        r = self.route_high(resource_safe_ceiling=None, consent_match=c)
        self.assertEqual(r['effective_parallel_ceiling'], 2)
        self.assertIn('resource-safe-ceiling-unknown-conservative-ceiling', r['reasons'])
        r = self.route_high(resource_safe_ceiling=3, consent_match=c)
        self.assertEqual(r['effective_parallel_ceiling'], 3)
        r = self.route_high(worker_model_class='unknown', consent_match=c)
        self.assertFalse(r['dispatch_allowed'])
        r = self.route_high(worker_model_class='native_adaptive')
        self.assertFalse(self.route_high(worker_model_class='native_adaptive',
                                         consent_match=self.approved(r))['dispatch_allowed'])
        r = route(independent_tasks=1, host_capacity=1,
                  worker_model_class='verified_native_highest_suitable')
        self.assertFalse(r['dispatch_allowed'])

    def test_strict_inputs(self):
        for changes in (dict(agents=0), dict(agents=129), dict(agents=True),
                        dict(agents='128'), dict(agents=1.0), dict(parallel_agents=-1),
                        dict(agents=8, parallel_agents=16), dict(host_capacity=True),
                        dict(independent_tasks=True), dict(allowance_known=1),
                        dict(bounded_override=1), dict(resource_safe_ceiling=-1),
                        dict(quality='bogus'), dict(breadth='bogus'),
                        dict(mode='megazerg', breadth='zerg')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.route_high(**changes)

    def test_disposable_store_preview_reuses_bounded_acknowledgment(self):
        import tempfile
        from pathlib import Path
        from core.consent import ConsentStore

        with tempfile.TemporaryDirectory() as temporary:
            store = ConsentStore(Path(temporary) / 'consent.json', scope='disposable-test')
            base = self.route_high(parallel_agents=64)
            envelope = base['warning_envelope']
            initial = store.preview(envelope)
            self.assertFalse(self.route_high(parallel_agents=64,
                                             consent_match=initial)['dispatch_allowed'])
            store.approve(envelope, expected_revision=initial['revision'], confirmed=True)
            smaller = self.route_high(agents=32, parallel_agents=16)
            preview = store.preview(smaller['warning_envelope'])
            approved = self.route_high(agents=32, parallel_agents=16, consent_match=preview)
            self.assertFalse(approved['warning_required'])
            self.assertTrue(approved['dispatch_allowed'])
            larger = self.route_high(parallel_agents=128)
            preview = store.preview(larger['warning_envelope'])
            self.assertFalse(self.route_high(parallel_agents=128,
                                             consent_match=preview)['dispatch_allowed'])
