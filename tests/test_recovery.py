import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from verification.recovery import capture, verify


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root/'repo'
        self.repo.mkdir()
        subprocess.run(['git','init','-q',str(self.repo)],check=True)
        (self.repo/'.gitignore').write_text('.fnz/\n')
        (self.repo/'source.py').write_text('verified source\n')
        self.bindings = {}
        for label in ('settings','skills','approvals','decisions'):
            path = self.root/(label+'.json')
            path.write_text(json.dumps({label:'baseline'}))
            self.bindings[label] = str(path)
        self.session = {'model':None,'effort':None,'execution_available':True,'host_worker_capacity':3}
        self.saved = capture(self.repo,['source.py'],self.bindings,self.session,{'tests':['pass']})

    def check(self, saved=None, **kwargs):
        return verify(saved or self.saved,self.repo,self.bindings,self.session,**kwargs)

    def test_unchanged_requires_user_request_and_never_autoexecutes(self):
        result = self.check()
        self.assertTrue(result['state_unchanged'])
        self.assertFalse(result['ready_for_overseer_assessment'])
        result = self.check(user_requested=True)
        self.assertTrue(result['ready_for_overseer_assessment'])
        self.assertFalse(result['automatic_resume'])
        self.assertEqual(result['unknown_session_metadata'],['model','effort'])

    def test_source_drift(self):
        (self.repo/'source.py').write_text('changed')
        self.assertIn('source:source.py',self.check()['changes'])

    def test_each_binding_drift_is_detected_without_persisting_content(self):
        for label,path in self.bindings.items():
            before=Path(path).read_text()
            Path(path).write_text('sensitive changed bytes')
            self.assertIn('reference:'+label,self.check()['changes'])
            Path(path).write_text(before)
        self.assertNotIn('sensitive changed bytes',json.dumps(self.saved))
        self.assertNotIn('baseline',json.dumps(self.saved))

    def test_native_session_setting_changes(self):
        self.session['effort']='changed-observation'
        self.assertIn('session:effort',self.check()['changes'])
        self.session['execution_available']=False
        self.assertFalse(self.check(user_requested=True)['ready_for_overseer_assessment'])

    def test_git_branch_status_and_remote_drift(self):
        subprocess.run(['git','-C',str(self.repo),'symbolic-ref','HEAD','refs/heads/changed'],check=True)
        self.assertIn('git:branch',self.check()['changes'])
        (self.repo/'new.py').write_text('new source')
        self.assertIn('git:status_sha256',self.check()['changes'])
        subprocess.run(['git','-C',str(self.repo),'remote','add','origin','https://example.invalid/owner/repo'],check=True)
        result=self.check()
        self.assertIn('git:remotes_sha256',result['changes'])
        self.assertNotIn('example.invalid',json.dumps(result))

    def test_reference_relocation_requires_reassessment(self):
        p=self.root/'same-bytes.json'
        p.write_bytes(Path(self.bindings['skills']).read_bytes())
        self.bindings['skills']=str(p)
        self.assertIn('reference:skills',self.check()['changes'])

    def test_checkpoint_does_not_control_external_read_paths(self):
        saved=copy.deepcopy(self.saved)
        saved['references']['settings']['path']='/unreadable/secret'
        self.assertIn('reference:settings',self.check(saved)['changes'])

    def test_missing_or_symlink_reference_fails_closed(self):
        p=Path(self.bindings['skills']);p.unlink()
        with self.assertRaises(ValueError): self.check()
        p.symlink_to(self.bindings['settings'])
        with self.assertRaises(ValueError): self.check()

    def test_capture_requires_exact_reference_roles(self):
        self.bindings.pop('approvals')
        with self.assertRaises(ValueError): capture(self.repo,['source.py'],self.bindings,self.session)

    def test_wrong_repository_is_rejected(self):
        other=self.root/'other';other.mkdir()
        subprocess.run(['git','init','-q',str(other)],check=True)
        result=verify(self.saved,other,self.bindings,self.session,True)
        self.assertFalse(result['ready_for_overseer_assessment'])
        self.assertIn('repository-identity',result['changes'])

    def test_cli_capture_and_verify_in_disposable_repository(self):
        script=Path(__file__).resolve().parent.parent/'scripts/session.py'
        private=self.repo/'.fnz';private.mkdir()
        bindings=private/'bindings.json';bindings.write_text(json.dumps(self.bindings))
        session=private/'session.json';session.write_text(json.dumps(self.session))
        saved=private/'checkpoint.json'
        base=['python3',str(script),'capture','--repo',str(self.repo),
              '--checkpoint',str(saved),'--bindings',str(bindings),'--session',str(session),'source.py']
        result=subprocess.run(base,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['state_unchanged'])
        base[2]='verify';base.pop();base.append('--user-requested')
        result=subprocess.run(base,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['ready_for_overseer_assessment'])
        Path(self.bindings['approvals']).write_text('changed approval scope')
        result=subprocess.run(base,capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertFalse(json.loads(result.stdout)['ready_for_overseer_assessment'])

    def test_elastic_recovery_requires_current_consent_and_slot_binding(self):
        observation = {'scope':'fixture','consent_revision':'old','policy_version':'4.5-resource-v1',
                       'active_worker_ids':['w1'],'unconfirmed_reservation_ids':['r1'],
                       'host_evidence':'observed fixture'}
        saved = capture(self.repo,['source.py'],self.bindings,self.session,elastic=observation)
        self.assertFalse(self.check(saved,user_requested=True)['ready_for_overseer_assessment'])
        self.assertTrue(self.check(saved,user_requested=True,elastic=observation)['ready_for_overseer_assessment'])
        for key,value in (('consent_revision','new'),('active_worker_ids',[]),
                          ('unconfirmed_reservation_ids',[]),('scope','other'),
                          ('policy_version','5.0')):
            changed = dict(observation, **{key:value})
            self.assertFalse(self.check(saved,user_requested=True,elastic=changed)['ready_for_overseer_assessment'])
        self.assertFalse(self.check(user_requested=True,elastic=observation)['ready_for_overseer_assessment'])
        self.assertNotIn('"scope": "fixture"',json.dumps(saved))
