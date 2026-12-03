"""Exercise the Linux provider against an open file and a real advisory lock."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import psutil

from cputaskman.collector import inspect_process
from cputaskman.models import Process


@unittest.skipUnless(sys.platform.startswith('linux'), 'requires native Linux procfs')
class NativeLinuxDiagnosticsTests(unittest.TestCase):
    def test_open_file_and_flock_are_visible_for_current_process(self):
        import fcntl

        process = psutil.Process()
        row = Process(os.getpid(), process.create_time(), 'fixture', None, None, None, None, None)
        with TemporaryDirectory() as folder:
            path = Path(folder, 'taskman-open-file')
            with path.open('xb') as stream:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                detail = inspect_process(row)
                self.assertIsNotNone(detail.handle_count, detail.notices)
                self.assertIsNotNone(detail.files, detail.notices)
                matching = [item for item in detail.files if item.path == str(path)]
                self.assertEqual(len(matching), 1, detail.notices)
                self.assertIn('FLOCK ADVISORY WRITE', matching[0].lock or '')
