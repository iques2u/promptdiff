import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from promptdiff.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_json_report(self):
        old = self._write('v1.md', 'Must answer in JSON\n')
        new = self._write('v2.md', 'Answer in JSON\n')
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(old), str(new), '--json'])
        payload = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload['summary']['removed_constraints'], 1)

    def test_fail_flag_sets_exit_two(self):
        old = self._write('v1.md', 'Never guess\n')
        new = self._write('v2.md', 'Guess carefully\n')
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(old), str(new), '--fail-on-removed-constraint'])
        self.assertEqual(code, 2)

    def test_missing_file_returns_one(self):
        missing = self.root / 'missing.md'
        new = self._write('v2.md', 'hello\n')
        err = io.StringIO()
        with redirect_stderr(err):
            code = main([str(missing), str(new)])
        self.assertEqual(code, 1)
        self.assertIn('promptdiff:', err.getvalue())


if __name__ == '__main__':
    unittest.main()
