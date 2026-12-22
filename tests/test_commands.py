import unittest

from core.commands import normalize_request, parse_ceiling, parse_intent


class CommandTests(unittest.TestCase):
    def test_explicit_examples_and_canonical_aliases(self):
        examples = (
            ('$fnz megacook do it', 'megacook', 6),
            ('$fnz zerg investigate', 'zerg', 32),
            ('$fnz megazerg investigate', 'megazerg', 128),
            ('$fnz megacook megazerg --agents 128 fix it', 'megacook+megazerg', 128),
            ('$fnz-swarm megacook zerg --agents 32 task', 'megacook+zerg', 32),
            ('mega cook bro, mega zerg it task', 'megacook+megazerg', 128),
            ('zerg it fix it', 'zerg', 32),
            ('mega zerg it task', 'megazerg', 128),
        )
        for command, key, ceiling in examples:
            with self.subTest(command=command):
                r = parse_intent(command, intentional=True)
                self.assertEqual(r['mode_key'], key)
                self.assertEqual(r['requested_agent_ceiling'], ceiling)
                self.assertTrue(r['task'])

    def test_no_untrusted_or_quoted_activation(self):
        for text in ('$fnz megazerg task', 'mega cook bro', 'zerg it'):
            self.assertIsNone(parse_intent(text))
        for text in ('"$fnz megazerg"', '"megazerg" is the topic',
                     "don't zerg this", 'task contains megazerg',
                     '$fnz -- megazerg is a word', '$fnz explain "megazerg"'):
            r = parse_intent(text, intentional=True)
            self.assertEqual(r['mode_key'], 'standard')

    def test_task_tail_is_opaque(self):
        r = parse_intent('$fnz plan summarize words megazerg --agents 128',
                         intentional=True)
        self.assertEqual(r['mode'], 'plan')
        self.assertEqual(r['mode_key'], 'standard')
        self.assertEqual(r['task'], 'summarize words megazerg --agents 128')

    def test_conflicting_and_duplicate_flags_fail(self):
        for text in ('$fnz zerg megazerg work', '$fnz megacook megacook work',
                     '$fnz swarm plan work', '$fnz --agents 16 --agents 32 work',
                     '$fnz zerg --breadth megazerg work',
                     '$fnz --mode swarm --mode solo work',
                     '$fnz --agents 0 work', '$fnz --agents 129 work',
                     '$fnz --agents', '$fnz --unsupported work'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_intent(text, intentional=True)

    def test_numeric_parser_separate_from_typed_route(self):
        self.assertEqual(parse_ceiling('16'), 16)
        self.assertEqual(parse_ceiling('auto'), 'auto')
        for value in ('1.0', 'True', '-1', '129', '0', True, 1.0):
            with self.assertRaises(ValueError):
                parse_ceiling(value)
        with self.assertRaises(ValueError):
            normalize_request(agents='16')
