from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import tempfile
import unittest
from core.state import Ledger, checkpoint, resume_check


def task(ident, files=None, dependencies=None):
    return {'id':ident, 'objective':'bounded task', 'role':'forge', 'files':files or ['src/a.py'],
            'dependencies':dependencies or [], 'acceptance':['tests pass'], 'preserved':['frozen'],
            'retry_limit':2, 'approved':True}


def attempt(args):
    path, ident = args
    try:
        Ledger(path, 6).claim(ident, ident, 'forge')
        return True
    except ValueError:
        return False


class StateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = Ledger(self.root/'ledger.json', 1)

    def test_duplicate_and_incomplete_contract(self):
        self.ledger.add(task('a'))
        with self.assertRaises(ValueError): self.ledger.add(task('a'))
        with self.assertRaises(ValueError): self.ledger.add({'id':'b'})

    def test_atomic_claim_across_processes(self):
        for i in range(8): self.ledger.add(task(str(i)))
        with ProcessPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(attempt, [(str(self.ledger.path),str(i)) for i in range(8)]))
        self.assertEqual(sum(results),1)

    def test_directory_overlap(self):
        ledger = Ledger(self.ledger.path, 6)
        ledger.add(task('a',['src']))
        ledger.add(task('b',['src/nested/x.py']))
        ledger.claim('a','first','forge')
        with self.assertRaises(ValueError): ledger.claim('b','second','forge')

    def test_capacity_retained_until_termination_confirmed(self):
        self.ledger.add(task('a'))
        self.ledger.add(task('b',['b.py']))
        self.ledger.claim('a','first','forge')
        self.ledger.finish('a','first',['test output'],'independent-reviewer')
        with self.assertRaises(ValueError): self.ledger.claim('b','second','forge')
        with self.assertRaises(ValueError): self.ledger.terminated('first',None)
        self.ledger.terminated('first','host reports stopped')
        self.ledger.claim('b','second','forge')

    def test_qa_cannot_self_review(self):
        self.ledger.add(task('a'))
        self.ledger.claim('a','first','forge')
        for reviewer in (None,'first'):
            with self.assertRaises(ValueError): self.ledger.finish('a','first',['test output'],reviewer)
        self.assertEqual(self.ledger.read()['tasks']['a']['state'],'claimed')

    def test_file_ownership_retained_until_termination(self):
        ledger = Ledger(self.ledger.path,2)
        ledger.add(task('a'))
        ledger.add(task('b'))
        ledger.claim('a','first','forge')
        ledger.finish('a','first',['tests'],'reviewer')
        with self.assertRaises(ValueError): ledger.claim('b','second','forge')
        ledger.terminated('first','native stopped')
        ledger.claim('b','second','forge')

    def test_dependency_requires_verified_completion(self):
        ledger = Ledger(self.ledger.path, 2)
        ledger.add(task('a'))
        ledger.add(task('b',['b.py'],['a']))
        with self.assertRaises(ValueError): ledger.claim('b','second','forge')
        ledger.claim('a','first','forge')
        ledger.finish('a','first',['tests'],'reviewer')
        ledger.claim('b','second','forge')

    def test_paid_and_recursive_claims_blocked(self):
        self.ledger.add(task('a'))
        for kwargs in ({'parent':'worker'}, {'adapter':'paid'}):
            with self.assertRaises(ValueError): self.ledger.claim('a','first','forge',**kwargs)

    def test_cap_and_task_paths(self):
        with self.assertRaises(ValueError): Ledger(self.ledger.path,7)
        for path in ('../escape','/absolute','.'):
            with self.assertRaises(ValueError): self.ledger.add(task('a',[path]))

    def test_checkpoint_detects_drift_and_wrong_repo(self):
        (self.root/'x').write_text('before')
        snapshot = checkpoint(self.root,['x'], pending_approvals=[], tests=['pass'])
        self.assertTrue(resume_check(snapshot,self.root)['ready'])
        (self.root/'x').write_text('after')
        self.assertFalse(resume_check(snapshot,self.root)['ready'])
        self.assertFalse(resume_check(snapshot,self.root/'other')['ready'])

    def test_checkpoint_rejects_symlink_escape(self):
        (self.root/'escape').symlink_to('/etc/hosts')
        with self.assertRaises(ValueError): checkpoint(self.root,['escape'])
