"""Check the monitor and process inspector with synthetic data."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from textual.widgets import DataTable, Static, TabbedContent, TabPane

from cputaskman.app import CpuTaskManager, ProcessDetail
from cputaskman.models import Handle, Inspection, OpenFile, Process, Sample, Window


class CpuTaskManagerTests(IsolatedAsyncioTestCase):
    async def test_process_opens_diagnostics_on_wide_and_compact_terminals(self):
        row = Process(40, 12.0, 'worker.exe', 12.5, 4.0, 30 * 1024 ** 2, 3, 'running')
        detail = Inspection(
            files=(OpenFile('sample.txt', '7', 'WRITE'),),
            handles=(Handle('7', 'File', 'sample.txt'),),
            handle_count=1,
            windows=(Window('Finestra di prova'),),
            architecture='x64',
        )

        for size in ((160, 48), (80, 24)):
            with self.subTest(size=size):
                collector = Mock()
                collector.sample.return_value = Sample(24.0, 8, 6.0, (row,))
                app = CpuTaskManager(collector, interval=60)
                with patch('cputaskman.app.inspect_process', return_value=detail) as inspect:
                    async with app.run_test(size=size) as pilot:
                        await app.workers.wait_for_complete()
                        await pilot.pause()
                        table = app.query_one(DataTable)
                        self.assertEqual(table.row_count, 1)
                        self.assertEqual(str(table.get_row_at(0)[1]), row.name)
                        inspect.assert_not_called()

                        await pilot.press('enter')
                        await app.workers.wait_for_complete()
                        await pilot.pause()
                        screen = app.screen
                        self.assertIsInstance(screen, ProcessDetail)
                        inspect.assert_called_once_with(row)
                        self.assertIn('x64', str(screen.query_one('#info', Static).content))
                        tabs = screen.query_one(TabbedContent)
                        for pane_id, widget_id, value in (
                            ('process-files', 'files', '[WRITE]'),
                            ('process-handles', 'handles', '7  File  sample.txt'),
                            ('process-windows', 'windows', 'Finestra di prova'),
                        ):
                            tabs.active = pane_id
                            await pilot.pause()
                            self.assertGreater(screen.query_one(f'#{pane_id}', TabPane).size.height, 0)
                            self.assertIn(value, str(screen.query_one(f'#{widget_id}', Static).content))

                        await pilot.press('escape')
                        await pilot.pause()
                        self.assertNotIsInstance(app.screen, ProcessDetail)
                        self.assertEqual(app.query_one(DataTable).row_count, 1)
