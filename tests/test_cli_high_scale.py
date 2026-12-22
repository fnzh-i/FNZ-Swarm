"""CLI behavior using disposable consent state; never calls a native agent."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT/'scripts/fnz.py'


class HighScaleCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        (self.home/'fnz-swarm').mkdir()
        self.scope = 'test-installation'
        self.route_args = ['route', '--mode', 'swarm', '--quality', 'megacook',
                           '--breadth', 'megazerg', '--agents', '128',
                           '--host-capacity', '6', '--independent-tasks', '64',
                           '--allowance-known', '--resource-safe-ceiling', '6',
                           '--consent-scope', self.scope, '--codex-home', str(self.home)]
        self.consent_args = ['--scope', self.scope, '--codex-home', str(self.home)]

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, '-B', str(CLI), *args], capture_output=True, text=True)
        if not ok:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            return result
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_preview_approval_reuse_scope_and_revoke(self):
        first = self.run_cli(*self.route_args)
        self.assertTrue(first['warning_required'])
        self.assertFalse(first['dispatch_allowed'])
        self.assertEqual(first['effective_parallel_ceiling'], 6)
        private = self.home/'fnz-swarm'/'resource-consent'
        self.assertFalse(private.exists())
        envelope = self.home/'envelope.json'
        envelope.write_text(json.dumps(first['warning_envelope']))
        preview = self.run_cli('consent','preview', *self.consent_args, '--envelope', str(envelope))
        self.assertTrue(preview['warning_required'])
        self.assertFalse(private.exists())
        approval = ['consent','approve', *self.consent_args, '--envelope', str(envelope), '--expected-revision', preview['revision']]
        self.run_cli(*approval, ok=False)
        self.assertFalse(private.exists())
        confirmed = self.run_cli(*approval, '--confirmed')
        self.assertTrue(confirmed['approved'])
        approved = self.run_cli(*self.route_args)
        self.assertFalse(approved['warning_required'])
        self.assertTrue(approved['dispatch_allowed'])
        other = [*self.route_args]
        other[other.index(self.scope)] = 'other-installation'
        self.assertTrue(self.run_cli(*other)['warning_required'])
        revoked = self.run_cli('consent','revoke', *self.consent_args,
                               '--mode-key','megacook+megazerg',
                               '--expected-revision', confirmed['revision'], '--confirmed')
        self.assertTrue(revoked['revoked'])
        self.assertFalse(self.run_cli(*self.route_args)['dispatch_allowed'])

    def test_duplicate_invalid_and_no_unknown_usage(self):
        self.run_cli(*self.route_args, '--agents', '32', ok=False)
        self.run_cli(*self.route_args, '--agen', '128', ok=False)
        self.run_cli('route','--mode','megazerg','--agents','129',ok=False)
        result = self.run_cli('route','--mode','megazerg','--agents','128',
                              '--host-capacity','128','--independent-tasks','128')
        self.assertEqual(result['effective_parallel_ceiling'],2)
        self.assertFalse(result['dispatch_allowed'])
        self.assertEqual(result['allowance'],'unknown')

    def test_default_route_remains_compatible(self):
        result = self.run_cli('route')
        self.assertEqual(result['initial_workers'],0)
        self.assertEqual(result['proposed_workers'],0)
        self.assertEqual(result['extra_api_budget_usd'],0)
        self.assertIsNone(result['model'])

    def test_wave_cli_initializes_graph_and_labels_synthetic(self):
        repo = self.home/'repo'; repo.mkdir()
        policy = self.home/'policy.json'
        policy.write_text(json.dumps({'schema':2,'policy_version':'4.5','approved':True,
                                     'max_parallel':128,'max_distinct_workers':128}))
        graph = self.home/'graph.json'
        graph.write_text(json.dumps([
            {'id':str(i),'objective':'bounded fixture','role':'forge',
             'read_paths':[],'write_paths':['src/'+str(i)],
             'dependencies':[],'acceptance':['pass'],'preserved':['baseline'],
             'retry_limit':1,'approved':True,'review_required':True,
             'risk':'moderate','revision':'base'}
            for i in range(8)]))
        ledger = repo/'.fnz'/'run.json'
        base = ['--repo',str(repo),'--ledger',str(ledger),'--policy',str(policy)]
        self.run_cli('wave','init',*base,'--graph',str(graph))
        self.assertTrue(ledger.exists())
        req = self.home/'req.json'
        req.write_text(json.dumps({'mode':'megazerg','agents':128}))
        obs = self.home/'obs.json'
        obs.write_text(json.dumps({'source':'synthetic','verified':True,'evidence':'fixture',
                                   'reported_capacity':6,'capacity_basis':'worker_total',
                                   'unrelated_workers':0,'run_counted_live':0,
                                   'allowance_known':True,'resource_safe_ceiling':6,
                                   'resource_evidence':'fixture','dispatch':True,'status':True,
                                   'no_nested_workers':True}))
        inputs = [*base,'--request',str(req),'--observation',str(obs),
                  *self.consent_args,'--max-attempts','16','--max-work-packages','8']
        result = self.run_cli('wave','preview',*inputs,'--simulate')
        self.assertTrue(result['simulation'])
        self.assertFalse(result['native_admission_eligible'])
        self.assertTrue(result['route']['warning_required'])
        self.assertEqual(result['admission']['admissible_new_workers'],0)
        self.run_cli('wave','reserve',*inputs,'--task-id','0','--attempt-id','fake',
                     '--owner','fake-owner',ok=False)
        self.assertEqual(self.run_cli('wave','status',*base)['counted_live'],0)
