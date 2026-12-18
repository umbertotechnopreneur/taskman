"""Check About using fixture data and no external applications."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from cputaskman import __version__
from cputaskman.app import AboutScreen, CpuTaskManager
from cputaskman.models import Sample


class AboutTests(IsolatedAsyncioTestCase):
    async def test_about_preserves_selection_and_visible_actions(self):
        collector = Mock()
        collector.sample.return_value = Sample(24.0, 8, 6.0, ())
        app = CpuTaskManager(collector, interval=60)
        async with app.run_test(size=(160, 48)) as pilot:
            await app.workers.wait_for_complete()
            await pilot.pause()
            await pilot.press('slash', 'b', 'enter', 'a')
            await pilot.pause()
            self.assertIsInstance(app.screen, AboutScreen)
            for size in ((160, 48), (120, 32), (80, 24), (60, 24)):
                await pilot.resize_terminal(*size)
                await pilot.pause()
                frame = '\n'.join(line.text for line in app.screen._compositor.render_strips())
                for item in (f'CPU TaskMan {__version__}', '[V]', 'Umberto Giacobbi',
                             '[M]', '[G]', '[U]', 'Scott Hanselman', '[Esc] Chiudi'):
                    self.assertIn(item, frame)
            with patch.object(app, 'copy_to_clipboard') as copy, patch('cputaskman.app.webbrowser.open') as link:
                await pilot.press('v', 'm', 'g', 'u')
                await pilot.pause()
                copy.assert_called_once_with(__version__)
                self.assertEqual([c.args[0] for c in link.call_args_list], list(AboutScreen.LINKS.values()))
            for key in ('enter', 'a', 'escape'):
                if not isinstance(app.screen, AboutScreen):
                    await pilot.press('a')
                await pilot.press(key)
                await pilot.pause()
                self.assertEqual(app.focused.id, 'procs')
                self.assertEqual(app.query_one('#search').value, 'b')
