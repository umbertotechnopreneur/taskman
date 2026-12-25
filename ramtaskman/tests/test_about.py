"""Check About using fixture data and no external applications."""
from datetime import UTC, datetime
from io import StringIO
import os
from pathlib import Path
from unittest import IsolatedAsyncioTestCase, TestCase, skipUnless
from unittest.mock import Mock, patch

from textual.widgets import Static

from ramtaskman import __version__, support_diagnostics
from ramtaskman.app import AboutScreen, RamTaskManager
from test_memory import fixture


class AboutTests(IsolatedAsyncioTestCase):
    async def test_about_preserves_selection_and_visible_actions(self):
        app = RamTaskManager(live=False)
        async with app.run_test(size=(160, 48)) as pilot:
            app.apply(fixture())
            await pilot.pause()
            await pilot.press('slash', 'b', 'enter', 'a')
            await pilot.pause()
            self.assertIsInstance(app.screen, AboutScreen)
            for size in ((160, 48), (120, 32), (80, 24), (60, 24)):
                await pilot.resize_terminal(*size)
                await pilot.pause()
                frame = '\n'.join(line.text for line in app.screen._compositor.render_strips())
                for item in (f'RAM TaskMan {__version__}', '[V]', 'Umberto Giacobbi',
                             '[M]', '[G]', '[U]', 'Scott Hanselman', '[Esc] Chiudi'):
                    self.assertIn(item, frame)
            with patch.object(app, 'copy_to_clipboard') as copy, patch('ramtaskman.app.webbrowser.open') as link:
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

    @skipUnless(os.name == 'nt', 'Support tools are available on Windows')
    async def test_preview_save_and_mail_are_distinct_explicit_steps(self):
        app = RamTaskManager(live=False, language='en')
        snapshot = support_diagnostics.Preview(datetime.now(UTC), (('logs/test.log', 'sample'),), 1)
        archive = Path('sample.zip')
        with (patch.object(support_diagnostics, 'preview', return_value=snapshot) as preview,
              patch.object(support_diagnostics, 'create_archive', return_value=archive) as save,
              patch.object(support_diagnostics, 'open_email_draft', return_value='support_saved') as draft):
            async with app.run_test(size=(60, 24)) as pilot:
                app.apply(fixture())
                await pilot.pause()
                await pilot.press('a', 's', 'e')
                await pilot.pause()
                preview.assert_not_called()
                save.assert_not_called()
                draft.assert_not_called()
                await pilot.press('l', 'e')
                await pilot.pause()
                preview.assert_called_once_with()
                self.assertIn('UTC', str(app.screen.query_one('#support-status', Static).content))
                await pilot.press('escape')
                await pilot.pause()
                save.assert_not_called()
                draft.assert_not_called()
                await pilot.press('a', 'tab', 'enter')
                await pilot.pause()
                self.assertEqual(preview.call_count, 2)
                await pilot.press('s')
                await pilot.pause()
                save.assert_called_once_with(snapshot)
                draft.assert_not_called()
                await pilot.press('e')
                await pilot.pause()
                draft.assert_called_once_with(archive)


class PreviewTests(TestCase):
    def test_preview_ignores_unexpected_content_and_limits_export_to_reviewed_data(self):
        now = datetime.now(UTC)
        stamp = now.isoformat(timespec='milliseconds')[:-6] + 'Z'
        event = f'{stamp} [INF] Memory monitor started.\n'
        file = Mock()
        file.name = f'VibeWare-{now:%Y%m%d}.log'
        file.stat.return_value.st_size = 256
        file.open.return_value = StringIO(event + f'{stamp} [INF] Unrelated private text.\n')
        with (patch.object(support_diagnostics, '_app_directory', return_value=Path('sample')),
              patch.object(support_diagnostics, '_log_files', return_value=[file])):
            snapshot = support_diagnostics.preview()
        self.assertEqual(snapshot.count, 1)
        self.assertEqual(snapshot.entries, ((f'logs/{file.name}', event),))
        with (patch.object(support_diagnostics, '_app_directory', return_value=Path('sample')),
              patch.object(Path, 'mkdir'), patch('zipfile.ZipFile') as archive):
            support_diagnostics.create_archive(snapshot)
            writer = archive.return_value.__enter__.return_value.writestr
            self.assertEqual(writer.call_count, 2)
            writer.assert_any_call(f'logs/{file.name}', event)
