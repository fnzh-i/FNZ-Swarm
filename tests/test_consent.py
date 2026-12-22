"""Consent tests use exclusively disposable paths and synthetic owner responses."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest

from core.consent import ConsentStore, POLICY_VERSION, envelope_covers, normalize_envelope


def envelope(total=32, parallel=16, mode='megazerg', **overrides):
    return dict(policy_version=POLICY_VERSION, mode_key=mode, total_agents=total,
                parallel_agents=parallel, worker_model_class='native_adaptive',
                effort_class='adaptive_nonrecursive', max_extra_api_budget_usd=0, **overrides)


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'private' / 'resource-consent.json'
        self.store = ConsentStore(self.path, scope='verified-installation-account-a')

    def approve(self, e, store=None):
        store = store or self.store
        return store.approve(e, expected_revision=store.preview(e)['revision'], confirmed=True)

    def test_first_use_read_only_and_no_inferred_approval(self):
        e = envelope()
        p = self.store.preview(e)
        self.assertFalse(p['approved'])
        self.assertTrue(p['warning_required'])
        self.assertEqual(p['revision'], 'missing')
        for confirmation in (False, 1, 'yes', None):
            with self.assertRaises(ValueError):
                self.store.approve(e, expected_revision=p['revision'], confirmed=confirmation)
        self.assertFalse(self.path.parent.exists())
        self.assertTrue(self.store.cancel()['cancelled'])
        self.assertFalse(self.path.parent.exists())

    def test_approved_envelope_and_bounded_reuse(self):
        e = envelope()
        p = self.approve(e)
        self.assertTrue(p['approved'])
        self.assertEqual(p['acknowledged_envelope'], e)
        self.assertTrue(self.store.preview(envelope(16, 16))['approved'])
        self.assertTrue(self.store.preview(envelope(32, 8))['approved'])
        self.assertTrue(self.store.preview(envelope(64, 16))['warning_required'])
        self.assertTrue(self.store.preview(envelope(32, 32))['warning_required'])
        self.assertTrue(self.store.preview(envelope(32, 16, 'zerg'))['warning_required'])
        changed = dict(e, mode_key='megacook+megazerg')
        self.assertFalse(self.store.preview(changed)['approved'])
        changed = dict(e, effort_class='highest_supported_nonrecursive')
        self.assertFalse(self.store.preview(changed)['approved'])
        changed = dict(e, worker_model_class='verified_native_highest_suitable')
        self.assertFalse(self.store.preview(changed)['approved'])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.path.with_name(self.path.name + '.lock').stat().st_mode & 0o777, 0o600)

    def test_incomparable_acknowledgments_not_combined(self):
        self.approve(envelope(64, 8))
        self.approve(envelope(32, 32))
        self.assertFalse(self.store.preview(envelope(64, 32))['approved'])
        self.assertTrue(self.store.preview(envelope(64, 8))['approved'])
        self.assertTrue(self.store.preview(envelope(32, 32))['approved'])

    def test_reduce_preview_cancel_and_acknowledge_exact_bound(self):
        reduced = envelope(16, 4)
        result = self.store.reduce(envelope(), reduced)
        self.assertFalse(result['approved'])
        self.assertTrue(result['warning_required'])
        self.assertFalse(self.path.parent.exists())
        self.store.approve(reduced, expected_revision=result['revision'], confirmed=True)
        self.assertFalse(self.store.preview(envelope())['approved'])
        self.assertTrue(self.store.preview(reduced)['approved'])
        for wrong in (envelope(64, 4), envelope(16, 4, 'zerg'), envelope()):
            with self.assertRaises(ValueError):
                self.store.reduce(envelope(), wrong)

    def test_scope_and_version_changes_need_confirmation(self):
        e = envelope()
        self.approve(e)
        other = ConsentStore(self.path, scope='verified-installation-account-b')
        self.assertFalse(other.preview(e)['approved'])
        version = ConsentStore(self.path, scope=self.store.scope, policy_version='4.5-resource-v2')
        e2 = dict(e, policy_version='4.5-resource-v2')
        self.assertFalse(version.preview(e2)['approved'])
        self.assertTrue(self.approve(e2, version)['approved'])
        self.assertFalse(self.store.preview(e)['approved'])
        self.assertFalse(other.preview(e)['approved'])

    def test_revoke_is_explicit_and_stale_confirmation_cannot_revive(self):
        p = self.approve(envelope())
        with self.assertRaises(ValueError):
            self.store.revoke('megazerg', expected_revision=p['revision'])
        self.assertTrue(self.store.revoke('megazerg', expected_revision=p['revision'],
                                          confirmed=True)['revoked'])
        self.assertFalse(self.store.preview(envelope())['approved'])
        with self.assertRaises(ValueError):
            self.store.approve(envelope(), expected_revision=p['revision'], confirmed=True)
        self.assertEqual(json.loads(self.path.read_text())['acknowledgments'], [])

    def test_concurrent_confirmation_only_one_snapshot_mutates(self):
        rev = self.store.preview(envelope())['revision']

        def attempt(e):
            try:
                self.store.approve(e, expected_revision=rev, confirmed=True)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(attempt, [envelope(32, 8)] * 4))
        self.assertEqual(outcomes.count(True), 1)
        self.assertTrue(self.store.preview(envelope(32, 8))['approved'])

    def test_corrupt_and_unsafe_record_preserved(self):
        self.approve(envelope())
        self.path.write_text('{"schema":1,"schema":1}')
        raw = self.path.read_bytes()
        p = self.store.preview(envelope())
        self.assertFalse(p['approved'])
        self.assertIsNone(p['revision'])
        with self.assertRaises(ValueError):
            self.store.approve(envelope(), expected_revision='missing', confirmed=True)
        self.assertEqual(self.path.read_bytes(), raw)
        # A symlink to another record must not be consumed or overwritten.
        alternate = self.path.with_name('alternate')
        self.path.rename(alternate)
        self.path.symlink_to(alternate)
        self.assertFalse(self.store.preview(envelope())['approved'])
        with self.assertRaises(ValueError):
            self.store.approve(envelope(), expected_revision='missing', confirmed=True)
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(alternate.read_bytes(), raw)

    def test_unknown_scope_class_and_invalid_values(self):
        e = envelope()
        store = ConsentStore(self.path, scope=None)
        self.assertFalse(store.preview(e)['approved'])
        self.assertIsNone(store.preview(e)['revision'])
        with self.assertRaises(ValueError):
            store.approve(e, expected_revision='missing', confirmed=True)
        unknown = dict(e, worker_model_class='unknown')
        self.assertFalse(envelope_covers(unknown, unknown))
        self.assertTrue(self.store.preview(unknown)['warning_required'])
        with self.assertRaises(ValueError):
            self.approve(unknown)
        self.assertFalse(self.path.parent.exists())
        for bad in (dict(e, total_agents=True), dict(e, total_agents=129),
                    dict(e, parallel_agents=33), dict(e, max_extra_api_budget_usd=1),
                    dict(e, mode_key='mega zerg'), dict(e, extra='untrusted'),
                    dict(e, total_agents=0), dict(e, total_agents=32.0),
                    dict(e, mode_key='zerg', total_agents=64),
                    dict(e, mode_key='megacook', total_agents=8, parallel_agents=4)):
            with self.assertRaises(ValueError):
                normalize_envelope(bad)
            self.assertFalse(envelope_covers(e, bad))


if __name__ == '__main__':
    unittest.main()
