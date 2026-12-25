from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from textual.widgets import DataTable, Input, Select, Static

from ramtaskman.app import HelpScreen, RamTaskManager, WelcomeScreen
from test_memory import fixture


class UITests(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_search_restores_query_and_row_for_keyboard_and_mouse(self):
        app = RamTaskManager(live=False)
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            field = app.query_one('#search', Input)
            await pilot.press('slash', 'b', 'enter')
            await pilot.pause()
            selected = app.selected_key
            for key in ('tab', 'click', 'slash'):
                with self.subTest(key=key):
                    if key == 'click':
                        await pilot.click('#search')
                    elif key == 'tab':
                        for _ in range(len(app.screen.focus_chain)):
                            await pilot.press('tab')
                            if app.focused is field:
                                break
                    else:
                        await pilot.press(key)
                    await pilot.pause()
                    self.assertIs(app.focused, field)
                    field.value = 'absent'
                    await pilot.pause()
                    self.assertIsNone(app.selected_key)
                    await pilot.press('escape')
                    await pilot.pause()
                    self.assertEqual(app.focused.id, 'procs')
                    self.assertTrue(app.filters_open)
                    self.assertEqual(app.row_filter.query, 'b')
                    self.assertEqual(app.selected_key, selected)

    async def test_welcome_fits_both_sizes_and_only_appears_until_dismissed(self):
        for size, language, close_key in (((80, 24), 'it', 'escape'), ((160, 48), 'en', 'enter')):
            with self.subTest(size=size), TemporaryDirectory() as directory:
                marker = Path(directory) / 'state' / 'welcome-seen'
                app = RamTaskManager(live=False, slim=False, language=language, welcome_path=marker)
                async with app.run_test(size=size) as pilot:
                    app.apply(fixture())
                    await pilot.pause()
                    self.assertIsInstance(app.screen, WelcomeScreen)
                    self.assertFalse(app.monitoring)
                    self.assertFalse(marker.exists())
                    screen = '\n'.join(line.text for line in app.screen._compositor.render_strips())
                    for key in ('welcome_title', 'welcome_views', 'welcome_drilldown',
                                'welcome_search', 'welcome_compare', 'footer_close'):
                        self.assertIn(app.tr(key).split(',')[0], screen)
                    await pilot.press('m')
                    await pilot.pause()
                    self.assertFalse(app.monitoring)
                    await pilot.press(close_key)
                    await pilot.pause()
                    self.assertNotIsInstance(app.screen, WelcomeScreen)
                    self.assertTrue(marker.is_file())
                    self.assertEqual(app.focused.id, 'procs')
                    await pilot.press('m')
                    await pilot.pause()
                    self.assertTrue(app.monitoring)
                    await pilot.press('m')
                    await pilot.pause()
                    self.assertFalse(app.monitoring)

                reopened = RamTaskManager(live=False, slim=False, welcome_path=marker)
                async with reopened.run_test(size=size) as pilot:
                    await pilot.pause()
                    self.assertNotIsInstance(reopened.screen, WelcomeScreen)
                    self.assertFalse(reopened.monitoring)

    async def test_views_drilldown_sort_and_selection_survive_refresh(self):
        app = RamTaskManager(live=False)
        async with app.run_test(size=(160, 48)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            table = app.query_one('#procs', DataTable)
            self.assertEqual(table.row_count, 3)
            original = app.selected_key
            app.apply(fixture())
            await pilot.pause()
            self.assertEqual(app.selected_key, original)
            await pilot.press('enter')
            await pilot.pause()
            self.assertTrue(app.process_view)
            self.assertEqual(table.row_count, 2)
            await pilot.press('escape')
            await pilot.pause()
            self.assertFalse(app.process_view)
            self.assertEqual(table.row_count, 3)
            await pilot.press('g', 's')
            await pilot.pause()
            self.assertTrue(app.process_view)
            self.assertEqual(table.row_count, 4)
            self.assertEqual(app.sort_idx, 1)

    async def test_sort_keeps_zero_before_missing_and_breaks_ties_by_key(self):
        snap = fixture()
        snap.processes[2].name = 'ARCHIVE'
        snap.processes.reverse()
        app = RamTaskManager(live=False)
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(snap)
            await pilot.press('s', 's', 's')
            await pilot.pause()
            self.assertEqual(app.SORTS[app.sort_idx], 'swap')
            self.assertEqual([row.name for row in app.rows.values()], ['browser', 'editor', 'protected'])

            await pilot.press('g')
            await pilot.pause()
            self.assertEqual([row.pid for row in app.rows.values()], [100, 101, 200, 300])

            await pilot.press('s', 's')
            await pilot.pause()
            self.assertEqual(app.SORTS[app.sort_idx], 'name')
            self.assertEqual([row.pid for row in app.rows.values()], [200, 100, 101, 300])

    async def test_pause_charts_help_and_slim(self):
        app = RamTaskManager(live=False)
        self.assertTrue(app.monitoring)
        async with app.run_test(size=(160, 48)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            await pilot.press('p')
            count = len(app.histories['RAM'])
            app.apply(fixture())
            self.assertEqual(len(app.histories['RAM']), count)
            await pilot.press('p', 'c', 'm')
            await pilot.pause()
            self.assertFalse(app.paused)
            self.assertFalse(app.monitoring)
            self.assertEqual(app.query_one('#chart-mode', Select).value, 0)
            await pilot.press('question_mark')
            await pilot.pause()
            self.assertIsInstance(app.screen, HelpScreen)
            await pilot.press('escape')
            await pilot.pause()
            self.assertNotIsInstance(app.screen, HelpScreen)

    async def test_narrow_terminal_keeps_processes_and_footer(self):
        app = RamTaskManager(live=False, language='en')
        async with app.run_test(size=(80, 24)) as pilot:
            snapshot = fixture()
            for process in snapshot.processes[:2]:
                process.executable = '/demo/' + 'long-application-name-' * 7
            app.apply(snapshot)
            await pilot.pause()
            # Binding changes schedule the footer recomposition after the screen refresh.
            await pilot.pause()
            table = app.query_one('#procs', DataTable)
            self.assertGreaterEqual(table.size.height, 12)
            self.assertEqual(table.row_count, 3)
            self.assertIn('Attributed RAM (PSS)', table.render_line(0).text)
            self.assertIn('800.00 MiB', table.render_line(1).text)
            self.assertIn('View processes', app.screen._compositor.render_strips()[-1].text)
            self.assertIn('Help', app.screen._compositor.render_strips()[-1].text)
            selected = app.selected_key
            await pilot.press('enter')
            await pilot.pause()
            await pilot.pause()
            self.assertIn('View regions', app.screen._compositor.render_strips()[-1].text)
            await pilot.press('escape')
            await pilot.pause()
            self.assertEqual(app.selected_key, selected)

    async def test_failure_clears_stale_values_then_recovers(self):
        for size in ((160, 48), (80, 24)):
            with self.subTest(size=size):
                app = RamTaskManager(live=False, language='en')
                async with app.run_test(size=size) as pilot:
                    app.apply(fixture())
                    await pilot.press('f')
                    await pilot.pause()
                    table = app.query_one('#procs', DataTable)
                    inspector = app.query_one('#inspector', Static)
                    scope = app.query_one('#scope', Static)
                    filter_status = app.query_one('#filter-status', Static)
                    selected_title = str(inspector.border_title)
                    selection_counts = scope.content
                    filter_counts = filter_status.content.plain
                    self.assertEqual(selected_title, 'browser')
                    self.assertIn('3 of 3', selection_counts)
                    self.assertIn('3 shown', filter_counts)

                    app.show_error('procfs unavailable')
                    await pilot.pause()
                    self.assertIsNone(app.snap)
                    self.assertIsNone(app.selected_key)
                    self.assertEqual(table.row_count, 0)
                    self.assertIsNone(app.histories['RAM'][-1])
                    self.assertEqual(str(inspector.border_title), app.tr('inspector'))
                    self.assertEqual(scope.content, app.tr('applications'))
                    error = app.tr('sample_error', reason='procfs unavailable') + ' ' + app.tr('sample_retry')
                    self.assertEqual(inspector.content.plain, error)
                    self.assertEqual(filter_status.content.plain, error)

                    app.apply(fixture())
                    await pilot.pause()
                    self.assertEqual(table.row_count, 3)
                    self.assertEqual(str(inspector.border_title), selected_title)
                    self.assertEqual(scope.content, selection_counts)
                    self.assertEqual(filter_status.content.plain, filter_counts)

    async def test_windows_snapshot_defaults_to_uss_without_pss_or_swap(self):
        from ramtaskman.backends.psutil_backend import PsutilBackend
        snap = fixture()
        snap.platform = 'windows'
        snap.system.segments = {}
        snap.source = 'Windows psutil (synthetic)'
        snap.unsupported = PsutilBackend('windows').unsupported
        snap.system.cache = snap.system.slab = snap.system.pressure_percent = None
        snap.system.swap_used = snap.system.swap_total = None
        for row in snap.processes:
            row.pss = row.swap = row.swap_pss = None
        app = RamTaskManager(live=False)
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(snap)
            await pilot.pause()
            self.assertEqual(app.SORTS[app.sort_idx], 'uss')
            table = app.query_one('#procs', DataTable)
            self.assertEqual(table.row_count, 3)
            self.assertIn(app.tr('ram_uss'), table.render_line(0).text)
            self.assertIsNone(app.histories['Swap'][-1])
            self.assertIsNone(app.histories['PSS visible'][-1])
            self.assertIsNotNone(app.histories['USS visible'][-1])
            sorts = []
            for _ in range(3):
                await pilot.press('s')
                sorts.append(app.SORTS[app.sort_idx])
            self.assertEqual(sorts, ['rss', 'name', 'uss'])

    async def test_unavailable_app_ranking_lists_every_app_without_inventing_a_total(self):
        from ramtaskman.models import ProcessMemory
        snap = fixture()
        snap.enumeration_complete = False
        snap.processes.extend(ProcessMemory(1000+i, i, f'app-{i:02}', 1000, f'/demo/app-{i:02}', pss=1)
                              for i in range(31))
        app = RamTaskManager(live=False, language='en')
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(snap)
            await pilot.pause()
            table = app.query_one('#procs', DataTable)
            self.assertEqual(table.row_count, 34)
            self.assertIn('App ranking unavailable', app.query_one('#scope', Static).content)
            self.assertIn('n/a', table.render_line(1).text)
            await pilot.press('g')
            await pilot.pause()
            self.assertIn('600.00 MiB', table.render_line(1).text)

    async def test_stable_table_updates_cells_then_restores_selection_after_reordering(self):
        app = RamTaskManager(live=False, language='en')
        async with app.run_test(size=(80, 24)) as pilot:
            snap = fixture()
            app.apply(snap)
            await pilot.pause()
            table = app.query_one('#procs', DataTable)
            selected = app.selected_key
            generation = app._row_generation
            snap.processes[0].pss += 1 << 20
            app.apply(snap)
            await pilot.pause()
            self.assertEqual(app._row_generation, generation)
            self.assertIn('801.00 MiB', table.render_line(1).text)
            snap.processes[2].pss = 900 << 20
            app.apply(snap)
            await pilot.pause()
            self.assertNotEqual(app._row_generation, generation)
            self.assertEqual(app.selected_key, selected)
            self.assertEqual(table.cursor_row, 1)

    async def test_search_by_helper_and_pid_preserves_entire_group(self):
        from textual.widgets import Input
        app = RamTaskManager(live=False)
        async with app.run_test(size=(160, 48)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            await pilot.press('slash')
            await pilot.press(*'browser-worker')
            await pilot.pause()
            self.assertIsInstance(app.focused, Input)
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            self.assertEqual(next(iter(app.rows.values())).total('pss'), 800 << 20)
            await pilot.press('enter', 'enter')
            await pilot.pause()
            # The group remains whole, but the process view shows only the matching helper.
            self.assertTrue(app.process_view)
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            self.assertEqual(next(iter(app.rows.values())).pid, 101)
            await pilot.press('escape')
            await pilot.pause()
            self.assertFalse(app.process_view)
            self.assertEqual(app.row_filter.query, 'browser-worker')
            await pilot.press('slash')
            app.query_one('#search', Input).value = '100'
            await pilot.pause()
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            self.assertEqual(len(next(iter(app.rows.values())).processes), 2)
            await pilot.press('escape')
            await pilot.pause()
            self.assertEqual(app.row_filter.query, 'browser-worker')
            self.assertEqual(app.query_one('#search', Input).value, 'browser-worker')
            self.assertTrue(app.query_one('#filters').display)
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            await pilot.press('escape')
            await pilot.pause()
            self.assertFalse(app.row_filter.active)
            self.assertFalse(app.query_one('#filters').display)
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 3)

    async def test_filters_empty_result_reset_and_user_survives_refresh(self):
        from textual.widgets import Input
        app = RamTaskManager(live=False)
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            await pilot.press('f')
            app.query_one('#user-filter', Select).value = 'uid:1000'
            app.query_one('#memory-filter', Select).value = 'swap'
            await pilot.pause()
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            self.assertGreaterEqual(app.query_one('#procs', DataTable).size.height, 4)
            snap = fixture()
            snap.processes = [snap.processes[-1]]
            app.apply(snap)
            await pilot.pause()
            self.assertEqual(app.row_filter.owner, 'uid:1000')
            self.assertEqual(app.query_one('#user-filter', Select).value, 'uid:1000')
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 0)
            self.assertIsNone(app.selected_key)
            await pilot.press('slash')
            app.query_one('#search', Input).value = 'qsacgfpm?'
            await pilot.pause()
            self.assertTrue(app.is_running)
            self.assertFalse(app.paused)
            self.assertFalse(app.process_view)
            await pilot.press('escape')
            await pilot.pause()
            self.assertEqual(app.row_filter.query, '')
            self.assertEqual(app.row_filter.owner, 'uid:1000')
            self.assertEqual(app.row_filter.memory, 'swap')
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 0)
            await pilot.press('escape')
            await pilot.pause()
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            self.assertFalse(app.row_filter.active)

    async def test_filter_before_top_limit_and_selection_stable_on_refresh(self):
        from ramtaskman.models import ProcessMemory
        from textual.widgets import Input
        snap = fixture()
        snap.processes += [ProcessMemory(1000+i, 100+i, f'worker-{i}', 1000, f'/demo/worker-{i}',
                                        rss=1, pss=1, uss=1, swap=0, swap_pss=0) for i in range(40)]
        app = RamTaskManager(live=False)
        async with app.run_test(size=(160, 48)) as pilot:
            app.apply(snap)
            await pilot.pause()
            await pilot.press('slash')
            app.query_one('#search', Input).value = 'worker-39'
            await pilot.pause()
            self.assertEqual(app.query_one('#procs', DataTable).row_count, 1)
            selected = app.selected_key
            app.apply(snap)
            await pilot.pause()
            self.assertEqual(app.selected_key, selected)
            self.assertEqual(next(iter(app.rows.values())).name, 'worker-39')

    async def test_detail_modal_has_group_totals_and_survives_background_refresh(self):
        from ramtaskman.app import MemoryDetailScreen
        snap = fixture()
        snap.processes[0].breakdown = {'pss_anon': 100, 'pss_file': 0}
        snap.processes[1].breakdown = {'pss_anon': 200}
        app = RamTaskManager(live=False)
        async with app.run_test(size=(80, 24)) as pilot:
            app.apply(snap)
            await pilot.pause()
            await pilot.press('d')
            await pilot.pause()
            self.assertIsInstance(app.screen, MemoryDetailScreen)
            self.assertGreater(app.screen.query_one(Static).size.height, 0)
            app.apply(fixture())
            await pilot.pause()
            self.assertIsInstance(app.screen, MemoryDetailScreen)
            await pilot.press('escape')
            await pilot.pause()
            self.assertNotIsInstance(app.screen, MemoryDetailScreen)
            await pilot.press('enter', 'd')
            await pilot.pause()
            self.assertIsInstance(app.screen, MemoryDetailScreen)
            await pilot.press('d')
            await pilot.pause()
            self.assertNotIsInstance(app.screen, MemoryDetailScreen)

    async def test_diagnostics_cycles_memory_bars_and_keeps_numeric_summary(self):
        from ramtaskman.memory_bars import MemoryBreakdownBar
        from ramtaskman.ram_bar import SystemRamBar

        for size in ((160, 48), (80, 24)):
            with self.subTest(size=size):
                snap = fixture()
                snap.platform = 'windows'
                snap.system.segments = {}
                app = RamTaskManager(live=False, slim=False, language='en')
                async with app.run_test(size=size) as pilot:
                    app.apply(snap)
                    await pilot.pause()
                    panel = app.query_one('#device', Static)
                    table = app.query_one('#procs', DataTable)
                    selected_key = app.selected_key
                    first_height = panel.size.height

                    for expected, next_mode in (
                        (SystemRamBar, 'apps'), (MemoryBreakdownBar, 'hidden'),
                        (None, 'system'), (SystemRamBar, 'apps')
                    ):
                        bars = [row for row in panel.content.renderables
                                if isinstance(row, (SystemRamBar, MemoryBreakdownBar))]
                        self.assertEqual([type(bar) for bar in bars], [expected] if expected else [])
                        self.assertIn(app.tr('available'), panel.content.renderables[0].plain)
                        binding = app.screen.active_bindings['l'].binding
                        if size == (160, 48):
                            self.assertTrue(binding.show)
                        self.assertEqual(binding.description, app.tr(f'footer_memory_bars_{next_mode}'))
                        self.assertEqual(app.selected_key, selected_key)
                        self.assertGreaterEqual(table.size.height, 4)
                        if expected is None:
                            self.assertLess(panel.size.height, first_height)
                        await pilot.press('l')
                        await pilot.pause()

                    self.assertEqual(app.memory_bars, 'apps')
                    await pilot.press('m', 'l', 'm')
                    await pilot.pause()
                    self.assertEqual(app.memory_bars, 'apps')
                    await pilot.press('slash', 'l')
                    await pilot.pause()
                    self.assertEqual(app.query_one('#search').value, 'l')
                    self.assertEqual(app.memory_bars, 'apps')

    async def test_full_width_ram_bar_resizes_and_unknown_partition_has_reason(self):
        from ramtaskman.ram_bar import SystemRamBar
        app = RamTaskManager(live=False, slim=False)
        async with app.run_test(size=(160, 48)) as pilot:
            snap = fixture()
            app.apply(snap)
            await pilot.pause()
            content = app.query_one('#device', Static).content
            self.assertTrue(any(isinstance(row, SystemRamBar) and row.detailed for row in content.renderables))
            await pilot.resize_terminal(80, 24)
            await pilot.pause()
            self.assertGreaterEqual(app.query_one('#procs', DataTable).size.height, 4)
            snap.system.segments = {}
            snap.system.segments_reason = 'campione non coerente'
            app.apply(snap)
            await pilot.pause()
            content = app.query_one('#device', Static).content
            texts = [row.plain for row in content.renderables if hasattr(row, 'plain')]
            self.assertTrue(any('campione non coerente' in text for text in texts))
