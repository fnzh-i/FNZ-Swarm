import unittest

from core.profiles import MAX_AGENTS, TOTAL_CAPS, mode_key, TIERS


class PolicyTests(unittest.TestCase):
    def test_standard_cap_is_frozen_and_high_modes_are_bounded(self):
        self.assertEqual(TOTAL_CAPS, {'standard': 6, 'zerg': 32, 'megazerg': 128})
        self.assertEqual(MAX_AGENTS, 128)
        self.assertEqual(TIERS, (2, 4, 8, 16, 32, 64, 128))

    def test_canonical_mode_keys(self):
        self.assertEqual(mode_key('adaptive', 'standard'), 'standard')
        self.assertEqual(mode_key('megacook', 'standard'), 'megacook')
        self.assertEqual(mode_key('adaptive', 'zerg'), 'zerg')
        self.assertEqual(mode_key('megacook', 'megazerg'), 'megacook+megazerg')
        with self.assertRaises(ValueError):
            mode_key('foo', 'standard')
