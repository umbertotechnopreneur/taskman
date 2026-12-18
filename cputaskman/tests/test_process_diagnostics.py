import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from cputaskman import collector, linux
from cputaskman.models import Inspection, OpenFile, Process


PID = 4217
STARTED = 1200.0
ROW = Process(PID, STARTED, 'worker', None, None, None, None, None)


def fake_process(started, cpu_time=7):
    return SimpleNamespace(
        pid=PID,
        _proc=SimpleNamespace(name=lambda: 'worker'),
        create_time=lambda: started,
        oneshot=nullcontext,
        cpu_times=lambda: SimpleNamespace(user=cpu_time, system=0),
        memory_info=lambda: SimpleNamespace(rss=4096),
        num_threads=lambda: 2,
        status=lambda: 'running',
        is_running=lambda: True,
    )


class CollectorTests(unittest.TestCase):
    def test_cpu_uses_elapsed_time_and_machine_capacity_for_the_same_identity(self):
        instances = [
            fake_process(STARTED, 7),
            fake_process(STARTED, 9),
            fake_process(STARTED + 1, 20),
        ]
        with (
            patch.object(collector.psutil, 'pids', return_value=[PID]),
            patch.object(collector.psutil, 'Process', side_effect=instances),
            patch.object(collector.psutil, 'cpu_count', return_value=4),
            patch.object(collector, 'system_times', side_effect=[(100, 60), (120, 65), (140, 67)]),
            patch.object(collector, 'monotonic',
                         side_effect=[10, 10.1, 10.2, 12, 12.1, 12.2, 14, 14.1, 14.2]),
        ):
            sampler = collector.Collector()
            first = sampler.sample()
            second = sampler.sample()
            reused = sampler.sample()

        self.assertIsNone(first.cpu)
        self.assertIsNone(first.processes[0].cpu)
        self.assertEqual(second.cpu, 75.0)
        self.assertAlmostEqual(second.processes[0].cpu, 25.0)
        self.assertEqual(second.processes[0].rss, 4096)
        self.assertEqual(reused.processes[0].key, (PID, STARTED + 1))
        self.assertIsNone(reused.processes[0].cpu)

    def test_inspection_skips_provider_if_the_pid_already_belongs_to_another_process(self):
        with (
            patch.object(collector, 'sys', SimpleNamespace(platform='linux')),
            patch.object(collector.psutil, 'Process', return_value=fake_process(STARTED + 1)),
            patch.object(linux, 'inspect') as inspect,
        ):
            result = collector.inspect_process(ROW)

        inspect.assert_not_called()
        self.assertIsNone(result.files)
        self.assertTrue(result.notices)

    def test_inspection_rejects_results_if_pid_changes_during_inspection(self):
        original = fake_process(STARTED)
        files = (OpenFile('/sample/report.txt', '3'),)
        with (
            patch.object(collector, 'sys', SimpleNamespace(platform='linux')),
            patch.object(collector.psutil, 'Process', side_effect=[original, fake_process(STARTED + 1)]),
            patch.object(linux, 'inspect', return_value=Inspection(files=files)) as inspect,
        ):
            result = collector.inspect_process(ROW)

        inspect.assert_called_once_with(original)
        self.assertIsNone(result.files)
        self.assertTrue(result.notices)


class LinuxDescriptorTests(unittest.TestCase):
    def test_observed_lock_must_match_the_open_file_inode(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            base = proc / str(PID)
            (base / 'fd').mkdir(parents=True)
            (base / 'fdinfo').mkdir()
            descriptor = base / 'fd' / '3'
            # The inode and fdinfo are real metadata. A fake readlink result keeps
            # the fixture portable across Windows symlink permission settings.
            descriptor.touch()
            inode = descriptor.stat().st_ino
            (base / 'fdinfo' / '3').write_text(
                f'lock: 1: FLOCK ADVISORY WRITE {PID} 00:13:{inode} 0 EOF\n'
                f'lock: 2: FLOCK ADVISORY READ {PID} 00:13:{inode + 1} 7 8\n',
                encoding='ascii',
            )
            with patch.object(linux.os, 'readlink', return_value='/sample/report.txt'):
                result = linux.inspect(SimpleNamespace(pid=PID), proc=proc)

        self.assertEqual(result.handle_count, 1)
        self.assertEqual(result.handles[0].kind, 'File')
        self.assertEqual(result.files[0].path, '/sample/report.txt')
        self.assertEqual(result.files[0].descriptor, '3')
        self.assertIn('FLOCK ADVISORY WRITE', result.files[0].lock)
        self.assertNotIn('READ', result.files[0].lock)
        self.assertIsNone(result.windows)

    def test_descriptor_count_is_independent_of_detail_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            directory = proc / str(PID) / 'fd'
            directory.mkdir(parents=True)
            for filename in ('3', '4', 'not-a-descriptor'):
                (directory / filename).touch()
            with (
                patch.object(linux, 'DETAIL_LIMIT', 1),
                patch.object(linux.os, 'readlink', return_value='socket:[123]'),
            ):
                result = linux.inspect(SimpleNamespace(pid=PID), proc=proc)

        self.assertEqual(result.handle_count, 2)
        self.assertEqual(len(result.handles), 1)
        self.assertEqual(result.handles[0].kind, 'Socket')
        self.assertEqual(result.files, ())
        self.assertTrue(result.notices)


if __name__ == '__main__':
    unittest.main()
