"""Integrated wave preview; mock host observations only, no native execution."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.consent import ConsentStore
from core.orchestration import preview_wave, reserve_one, record_native_event
from core.state import ElasticLedger

POLICY = {'schema': 2, 'policy_version': '4.5', 'approved': True,
          'max_parallel': 128, 'max_distinct_workers': 128}


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.ledger = ElasticLedger(self.repo/'ledger.json', 128, POLICY, self.repo)
        for i in range(8):
            self.ledger.add({'id': str(i), 'objective': 'bounded fixture',
                             'role': 'forge', 'read_paths': [], 'write_paths': ['src/'+str(i)+'.py'],
                             'dependencies': [], 'acceptance': ['test'], 'preserved': ['baseline'],
                             'retry_limit': 1, 'approved': True, 'revision':'base',
                             'risk': 'moderate', 'review_required': True})
        self.consent = ConsentStore(self.repo/'private'/'consent.json', scope='fixture')
        self.req = {'mode': 'swarm', 'quality': 'megacook', 'breadth': 'megazerg', 'agents': 128}
        self.obs = {'source':'synthetic', 'verified':True, 'evidence':'test fixture',
                    'reported_capacity':6, 'capacity_basis':'worker_total',
                    'unrelated_workers':0, 'run_counted_live':0,
                    'allowance_known':True, 'resource_safe_ceiling':6,
                    'resource_evidence':'synthetic fixture',
                    'dispatch':True, 'status':True, 'no_nested_workers':True,
                    'model_override':True, 'effort_override':True,
                    'models':[{'model':'fixture-model','rank':1,'supported':True,
                               'eligible':True,'suitable':True,'evidence':'fixture',
                               'efforts':[{'name':'max','supported':True,'recursive':False,'evidence':'fixture'}]}]}

    def preview(self, obs=None, simulate=True):
        return preview_wave(self.req, obs if obs is not None else self.obs,
                            self.ledger, consent=self.consent, max_attempts=16,
                            max_work_packages=8, simulate=simulate)

    def approve_fixture(self):
        envelope = self.preview()['route']['warning_envelope']
        ack = self.consent.preview(envelope)
        self.consent.approve(envelope, expected_revision=ack['revision'], confirmed=True)

    def test_consented_simulation_can_plan_six_not_claim_native(self):
        self.assertEqual(self.preview()['admission']['admissible_new_workers'],0)
        self.approve_fixture()
        output = self.preview()
        self.assertEqual(output['admission']['admissible_new_workers'],6)
        self.assertFalse(output['native_admission_eligible'])
        self.assertFalse(output['native_execution_performed'])
        self.assertEqual(self.ledger.metrics()['counted_live'],0)

    def test_unverified_high_model_and_no_recursion_stop(self):
        self.approve_fixture()
        for obs in (dict(self.obs, models=[]), dict(self.obs, no_nested_workers=None)):
            result = self.preview(obs)
            self.assertEqual(result['admission']['admissible_new_workers'],0)
        self.assertEqual(self.preview(dict(self.obs, run_counted_live=1))['admission']['admissible_new_workers'],0)

    def test_ordinary_request_observation_spoof_and_synthetic_native_reservation_blocked(self):
        with self.assertRaises(ValueError):
            preview_wave({'mode':'swarm','host_capacity':128},self.obs,self.ledger,
                          max_attempts=16,max_work_packages=8,simulate=True)
        self.approve_fixture()
        with self.assertRaises(ValueError):
            reserve_one(self.req,self.obs,self.ledger,consent=self.consent,
                        task_id='0',attempt_id='fixture',owner='mock',max_attempts=16,
                        max_work_packages=8)
        self.assertEqual(self.ledger.metrics()['counted_live'],0)

    def test_synthetic_or_unverified_event_cannot_mutate_native_path(self):
        for source in ('synthetic', 'unknown'):
            with self.assertRaises(ValueError):
                record_native_event(self.ledger, {'kind':'spawn','task_id':'0',
                    'attempt_id':'fake','status':'denied',
                    'evidence':{'source':source,'verified':True,'evidence':'fixture'}})
        self.assertEqual(self.ledger.metrics()['counted_live'],0)

    def test_reservation_adapter_passes_all_atomic_budget_guards_mock_only(self):
        # Unit-test plumbing by stubbing the admission result and reserve call.
        # No claim of real host observation, real reservation or native launch.
        self.approve_fixture()
        result = self.preview()
        result['native_admission_eligible'] = True
        result['effective_distinct_ceiling'] = 32
        with patch('core.orchestration.preview_wave',return_value=result), \
                patch.object(ElasticLedger,'reserve',return_value={'fixture':'reservation'}) as reserve:
            output = reserve_one(self.req,self.obs,self.ledger,consent=self.consent,
                                 task_id=result['admission']['candidate_ids'][0],
                                 attempt_id='fake',owner='fixture-owner',
                                 max_attempts=16,max_work_packages=8)
            kwargs=reserve.call_args.kwargs
            self.assertEqual(kwargs['max_attempts'],16)
            self.assertEqual(kwargs['max_work_packages'],8)
            self.assertEqual(kwargs['max_distinct_workers'],32)
            self.assertEqual(kwargs['expected_counted_live'],0)
            self.assertFalse(output['native_execution_performed'])
        self.assertEqual(self.ledger.metrics()['counted_live'],0)
