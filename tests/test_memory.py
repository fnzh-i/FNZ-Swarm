from pathlib import Path
import tempfile
import unittest
from extensions.notedbro import search


class MemoryTests(unittest.TestCase):
    def test_disabled_does_not_access_missing_source(self):
        self.assertEqual(search('/unavailable','query')['read_bytes'],0)

    def test_bounded_scoped_retrieval_and_preservation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root/'project'
            project.mkdir()
            (project/'one.md').write_text('# Calibration\nverified #accuracy [[Evidence]]\n'+'x'*20000)
            (root/'private.md').write_text('accuracy secret')
            (project/'escape.md').symlink_to(root/'private.md')
            result = search(project,'accuracy',enabled=True,max_bytes=100)
            self.assertLessEqual(result['read_bytes'],100)
            self.assertEqual(len(result['results']),1)
            self.assertEqual(result['results'][0]['path'],'one.md')
            self.assertEqual((root/'private.md').read_text(),'accuracy secret')
            self.assertEqual(result['authority'],'evidence-only')

    def test_missing_fallback_signal_and_bounds(self):
        self.assertFalse(search('/unavailable','query',enabled=True)['available'])
        with self.assertRaises(ValueError): search('/tmp','',enabled=True)

    def test_file_clipping_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'large.md'
            p.write_text('x'*20000+'\nlate query\n')
            result = search(directory,'query',enabled=True)
            self.assertEqual(result['results'],[])
            self.assertTrue(result['truncated'])
            self.assertEqual(result['clipped_files'],['large.md'])
