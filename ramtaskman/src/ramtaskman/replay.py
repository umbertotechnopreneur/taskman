"""Standalone offline region viewer: never constructs a collector or provider."""
from textual.app import App

from .cli_theme import ThemeScreen, register_palettes
from .commands import TerminalControls
from .models import ProcessMemory
from .region_screen import RegionScreen
from .i18n import translate
from .localized_screen import LocalizedScreen


class ReplayApp(TerminalControls, App):
    TITLE = 'ramtaskman · acquisizione salvata'

    def __init__(self, current, baseline=None, *, language: str = 'it') -> None:
        super().__init__()
        self.current, self.baseline = current, baseline
        self.language = language
        self.title = translate(language, 'replay_title')

    def get_default_screen(self) -> LocalizedScreen:
        return LocalizedScreen(id='_default')

    def tr(self, key: str, **values: object) -> str:
        return translate(self.language, key, **values)

    def action_about(self) -> None:
        from .app import AboutScreen

        self.push_screen(AboutScreen())

    def action_themes(self) -> None:
        self.push_screen(ThemeScreen(self.default_theme))

    def on_mount(self) -> None:
        self.default_theme = register_palettes(self)
        self.init_preferences()
        c = self.current
        process = ProcessMemory(c.pid, c.started_at, c.name, None, c.executable_identity)
        self.push_screen(RegionScreen(process, c.platform, offline_capture=c,
                                      offline_baseline=self.baseline), callback=lambda _: self.exit())
