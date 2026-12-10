import unittest

from promptdiff.core import compare_texts, is_constraint, normalize_line, render_text


class NormalizeLineTest(unittest.TestCase):
    def test_strips_bullets_and_case(self):
        self.assertEqual(normalize_line('- Must Answer'), 'must answer')

    def test_collapses_spaces(self):
        self.assertEqual(normalize_line('  keep   this  '), 'keep this')

    def test_numbered_bullet(self):
        self.assertEqual(normalize_line('2. only json'), 'only json')


class ConstraintTest(unittest.TestCase):
    def test_common_constraints(self):
        for line in ('must be short', 'Never mention names', 'only return JSON'):
            self.assertTrue(is_constraint(line))

    def test_extended_vocabulary(self):
        for line in ('at least two examples', 'no more than 50 words'):
            self.assertTrue(is_constraint(line))

    def test_plain_instruction(self):
        self.assertFalse(is_constraint('Use a friendly tone'))


class CompareTextsTest(unittest.TestCase):
    def test_no_changes(self):
        report = compare_texts('- keep it short\n', '* Keep   it short\n')
        self.assertEqual(report.entries, [])
        self.assertEqual(report.removed_constraints, [])

    def test_added_line(self):
        report = compare_texts('keep it short\n', 'keep it short\nadd sources\n')
        self.assertEqual(report.added_count, 1)
        self.assertEqual(report.entries[0].new_line, 'add sources')

    def test_removed_constraint_is_flagged(self):
        old = '- Must answer in JSON\n- Use short examples\n'
        new = '- Use short examples\n'
        report = compare_texts(old, new)
        self.assertEqual(report.removed_count, 1)
        self.assertEqual(len(report.removed_constraints), 1)
        self.assertEqual(report.removed_constraints[0].old_line, '- Must answer in JSON')

    def test_changed_constraint_is_flagged_when_marker_disappears(self):
        old = 'Must cite sources\n'
        new = 'Cite sources when useful\n'
        report = compare_texts(old, new)
        self.assertEqual(report.changed_count, 1)
        self.assertEqual(len(report.removed_constraints), 1)

    def test_render_text_lists_constraints(self):
        report = compare_texts('Never guess\n', 'Guess when needed\n')
        rendered = render_text(report)
        self.assertIn('removed constraints:', rendered)
        self.assertIn('! Never guess', rendered)


if __name__ == '__main__':
    unittest.main()
