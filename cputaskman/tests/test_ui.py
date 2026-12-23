"""Check the monitor and process inspector with synthetic data."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from textual.widgets import DataTable, Input, Static, TabbedContent, TabPane

from cputaskman.app import CpuTaskManager, ProcessDetail
from cputaskman.models import Handle, Inspection, OpenFile, Process, Sample, Window


class CpuTaskManagerTests(IsolatedAsyncioTestCase):
    async def test_cancel_search_restores_query_and_row_for_keyboard_and_mouse(self):
        rows = tuple(Process(i, 12.0, f'worker{i}', 12.5, 4.0, 256, 3, 'running') for i in range(1, 31))
        collector = Mock()
        collector.sample.return_value = Sample(24.0, 8, 6.0, rows)
        app = CpuTaskManager(collector, interval=60)
        async with app.run_test(size=(80, 24)) as pilot:
            await app.workers.wait_for_complete()
            await pilot.pause()
            field = app.query_one('#search', Input)
            table = app.query_one(DataTable)
            await pilot.press('slash', 'w', 'enter')
            table.move_cursor(row=24, animate=False)
            await pilot.pause()
            selected, scroll = app.selected_identity(), table.scroll_y
            for key in ('tab', 'click', 'slash'):
                with self.subTest(key=key):
                    if key == 'click':
                        await pilot.click('#search')
                    else:
                        await pilot.press(key)
                    await pilot.pause()
                    self.assertIs(app.focused, field)
                    field.value = 'absent'
                    await pilot.pause()
                    self.assertEqual(table.row_count, 0)
                    await pilot.press('escape')
                    await pilot.pause()
                    self.assertIs(app.focused, table)
                    self.assertEqual(field.value, 'w')
                    self.assertEqual(app.selected_identity(), selected)
                    self.assertEqual(table.scroll_y, scroll)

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
                        headers = [str(column.label) for column in table.columns.values()]
                        self.assertEqual(headers[:4], ['Processo', 'CPU % ↓', 'RAM RSS', 'PID'])
                        cells = table.get_row_at(0)
                        self.assertEqual(str(cells[0]), row.name)
                        self.assertEqual(str(cells[1]).strip(), '12.5%')
                        self.assertEqual(str(cells[3]).strip(), str(row.pid))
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
