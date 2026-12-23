from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from ramtaskman import cli
from test_memory import fixture


class CLITests(unittest.TestCase):
    def test_interactive_command_opens_full_diagnostics_with_first_run_guide(self):
        marker = Path('test-welcome-seen')
        with patch.object(sys, 'argv', ['ramtaskman']), patch.object(cli, 'Collector'), \
             patch('ramtaskman.app.welcome_marker', return_value=marker), \
             patch('ramtaskman.app.RamTaskManager') as app:
            app.return_value.return_code = 0
            app.return_value._exception = None
            self.assertEqual(cli.main(), 0)
            self.assertFalse(app.call_args.kwargs['slim'])
            self.assertEqual(app.call_args.kwargs['welcome_path'], marker)
            app.return_value.run.assert_called_once_with()

    def test_interactive_failure_preserves_exit_code(self):
        with patch.object(sys, 'argv', ['ramtaskman']), patch.object(cli, 'Collector'), \
             patch('ramtaskman.app.welcome_marker'), \
             patch('ramtaskman.app.RamTaskManager') as app:
            app.return_value.return_code = 7
            app.return_value._exception = None
            self.assertEqual(cli.main(), 7)

    def test_one_shot_commands_skip_welcome(self):
        for option in ('--once', '--json'):
            with self.subTest(option=option), redirect_stdout(StringIO()), \
                 patch.object(sys, 'argv', ['ramtaskman', option]), patch.object(cli, 'Collector') as collector, \
                 patch('ramtaskman.app.welcome_marker') as welcome:
                collector.return_value.sample.return_value = fixture()
                self.assertEqual(cli.main(), 0)
                welcome.assert_not_called()

    def test_invalid_intervals_rejected_before_collecting(self):
        for value in ('0', '-1', 'nan', 'inf'):
            result = subprocess.run([sys.executable, '-m', 'ramtaskman', '--interval', value],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, value)

    def test_module_and_console_version_agree(self):
        from ramtaskman import __version__
        result = subprocess.run([sys.executable, '-m', 'ramtaskman', '--version'],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), __version__)
