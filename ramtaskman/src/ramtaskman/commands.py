"""Contextual dashboard commands and opt-in terminal preferences."""
from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.filter import Monochrome
from textual.widgets import Input, OptionList, Static

from .cli_theme import APP_THEME_FILE, PALETTES, FramedHeading, ThemeScreen, theme_directory, write_theme
from .localized_screen import LocalizedModalScreen


class Command(NamedTuple):
    key: str
    label: str
    run: Callable[[], object]


class Commands(LocalizedModalScreen):
    """A modal only returns a choice. The previous screen performs the action."""

    AUTO_FOCUS = '#command-search'
    BINDINGS = [
        Binding('escape', 'dismiss', show=False, priority=True),
        Binding('up', 'move(-1)', show=False, priority=True),
        Binding('down', 'move(1)', show=False, priority=True),
        Binding('enter', 'select', show=False, priority=True),
        Binding('f1', 'instructions', show=False),
    ]
    DEFAULT_CSS = """
    Commands { align: center middle; }
    Commands > Vertical {
        width: 74; max-width: 96%; height: 19; max-height: 94%;
        border: round $accent; background: $surface; padding: 0 1;
    }
    Commands #command-search, Commands #command-search:focus { height: 1; border: none; padding: 0 1; }
    Commands #command-list { height: 1fr; border: none; padding: 0; }
    Commands Static { height: auto; }
    Commands #command-keys { color: $text-muted; }
    """

    def __init__(self, entries: list[Command], *, help_only: bool = False, note: str = '') -> None:
        super().__init__()
        self.entries = entries
        self.matches = entries
        self.help_only = help_only
        self.note = note

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with Vertical():
            yield FramedHeading(tr('help_shortcuts' if self.help_only else 'footer_palette'))
            if self.note:
                yield Static(self.note, markup=False)
            yield Input(placeholder=tr('footer_search'), id='command-search')
            yield OptionList(id='command-list')
            yield Static('', id='command-keys', markup=False)

    def on_mount(self) -> None:
        self.filter_commands('')

    def filter_commands(self, query: str) -> None:
        tr = self.app.tr
        self.matches = [command for command in self.entries
                        if query.strip().casefold() in f'{command.key} {command.label}'.casefold()]
        choices = self.query_one(OptionList)
        choices.set_options(Text(f'{key:<12} {label}') for key, label, _ in self.matches)
        if self.matches:
            choices.highlighted = 0
        hint = f'Esc {tr("footer_close")}' if self.help_only else tr('commands_keys')
        if not self.matches:
            hint = f'{tr("commands_empty")} · Esc {tr("footer_close")}'
        self.query_one('#command-keys', Static).update(f'{len(self.matches)}/{len(self.entries)} · {hint}')

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.filter_commands(event.value)

    def action_move(self, delta: int) -> None:
        choices = self.query_one(OptionList)
        if self.matches:
            choices.highlighted = ((choices.highlighted or 0) + delta) % len(self.matches)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.action_select()

    def action_select(self) -> None:
        cursor = self.query_one(OptionList).highlighted
        if not self.help_only and cursor is not None and cursor < len(self.matches):
            self.dismiss(self.matches[cursor])

    def action_instructions(self) -> None:
        self.query_one('#command-keys', Static).update(self.app.tr('commands_keys'))


OPTIONS = ('emoji', 'motion', 'color', 'density')


def read_preferences(app) -> tuple[dict[str, bool], list[str]]:
    values = dict(emoji=True, motion=app.original_motion != 'none', color=not app.no_color,
                  density=getattr(app, 'monitoring', False))
    problems = []
    try:
        root = theme_directory()
    except (RuntimeError, OSError):
        return values, ['VibeWare/CLI']
    for item in (*OPTIONS, 'theme', APP_THEME_FILE.removesuffix('.txt')):
        file = root / f'{item}.txt'
        try:
            raw = file.read_text(encoding='utf-8-sig').strip()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError):
            problems.append(file.name)
            continue
        if item not in OPTIONS:
            if raw not in PALETTES:
                problems.append(file.name)
        elif item == 'density' and raw in ('normal', 'compact'):
            values[item] = raw == 'compact'
        elif item != 'density' and raw in ('on', 'off'):
            values[item] = raw == 'on'
        else:
            problems.append(file.name)
    if app.no_color:
        values['color'] = False
    return values, problems


class Preferences(LocalizedModalScreen):
    """Only explicit changes are written. Esc never writes a preference."""

    AUTO_FOCUS = '#preference-list'
    BINDINGS = [
        Binding('escape', 'dismiss', show=False),
        Binding('left,right,space', 'toggle_value', show=False, priority=True),
        Binding('enter', 'save', show=False, priority=True),
        Binding('f1', 'instructions', show=False),
    ]
    DEFAULT_CSS = """
    Preferences { align: center middle; }
    Preferences > Vertical {
        width: 70; max-width: 96%; height: 13; max-height: 94%;
        border: round $accent; background: $surface; padding: 0 1;
    }
    Preferences #preference-list { height: 1fr; border: none; padding: 0; }
    Preferences Static { height: auto; }
    Preferences #preference-issue { color: $warning; }
    """

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        self.initial, self.problems = read_preferences(self.app)
        self.draft = self.initial.copy()
        with Vertical():
            yield FramedHeading(tr('pref_title'))
            yield OptionList(id='preference-list')
            yield Static('', id='preference-issue', markup=False)
            yield Static(tr('pref_keys'), markup=False)

    def on_mount(self) -> None:
        self.redraw_options()
        if self.problems:
            self.issue(self.app.tr('pref_invalid', files=', '.join(self.problems)))

    def issue(self, text: str) -> None:
        self.query_one('#preference-issue', Static).update(text)

    def redraw_options(self) -> None:
        choices = self.query_one(OptionList)
        index = choices.highlighted or 0
        choices.set_options(Text(f'[{("x" if self.draft[name] else " ")}] {self.app.tr("pref_" + name)}')
                            for name in OPTIONS)
        choices.highlighted = index

    def action_toggle_value(self) -> None:
        name = OPTIONS[self.query_one(OptionList).highlighted or 0]
        if name == 'color' and self.app.no_color:
            self.issue('NO_COLOR · ' + self.app.tr('pref_color'))
            return
        self.draft[name] = not self.draft[name]
        self.redraw_options()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.action_toggle_value()

    def action_instructions(self) -> None:
        self.issue(self.app.tr('pref_keys'))

    def action_save(self) -> None:
        for name in OPTIONS:
            if self.draft[name] == self.initial[name] and f'{name}.txt' not in self.problems:
                continue
            if name == 'color' and self.app.no_color:
                continue
            choices = ('normal', 'compact') if name == 'density' else ('off', 'on')
            try:
                write_theme(theme_directory() / f'{name}.txt', choices[self.draft[name]])
            except (OSError, RuntimeError) as error:
                self.app.apply_preferences()
                self.issue(self.app.tr('pref_failed', file=f'{name}.txt', error=error))
                return
            self.initial[name] = self.draft[name]
        self.dismiss(True)


class TerminalControls:
    """Integrate with Textual without rebinding text-editing commands inside Input."""

    ENABLE_COMMAND_PALETTE = False

    def init_preferences(self) -> None:
        self.original_motion = self.animation_level
        self.mono_filter = Monochrome()
        self.apply_preferences()

    def apply_preferences(self) -> None:
        settings, problems = read_preferences(self)
        self.emoji = settings['emoji']
        self.animation_level = (self.original_motion if self.original_motion != 'none' else 'full') if settings['motion'] else 'none'
        self.monochrome = not settings['color']
        if hasattr(self, 'monitoring'):
            self.monitoring = settings['density']
        if problems:
            self.notify(self.tr('pref_invalid', files=', '.join(problems)), severity='warning')
        if self.is_mounted:
            if hasattr(self, '_refresh_layout'):
                self._refresh_layout()
            self.refresh(layout=True)

    def get_line_filters(self):
        filters = super().get_line_filters()
        if getattr(self, 'monochrome', False) and not self.no_color:
            return [*filters, self.mono_filter]
        return filters

    def action_preferences(self) -> None:
        self.push_screen(Preferences(), lambda saved: self.apply_preferences() if saved else None)

    def action_commands(self) -> None:
        origin = self.screen
        if isinstance(origin, (Commands, Preferences)):
            return
        if origin is self.screen_stack[0] and hasattr(self, 'dashboard_commands'):
            entries = self.dashboard_commands()
        else:
            entries = self.screen_commands()
        entries.append(Command('', self.tr('pref_title'), self.action_preferences))

        def choose(command: Command | None) -> None:
            if command is not None and self.screen is origin:
                self.call_later(command.run)

        self.push_screen(Commands(entries), choose)

    def screen_commands(self) -> list[Command]:
        entries = []
        seen = set()
        for active in self.screen.active_bindings.values():
            binding = active.binding
            if not binding.description or binding.action in seen:
                continue
            handler = self if binding.action.startswith('app.') else self.screen
            name = binding.action.rsplit('.', 1)[-1]
            method = getattr(handler, 'action_' + name, None)
            if method is None or name not in {
                'about', 'themes', 'sort', 'mode', 'zoom', 'baseline', 'compare', 'search',
                'filters', 'previous_page', 'next_page', 'save_capture', 'open_capture',
                'refresh_regions', 'back', 'close', 'cancel', 'pop_screen', 'copy_version',
            }:
                continue
            if getattr(self.screen, 'offline', False) and name == 'refresh_regions':
                continue
            seen.add(binding.action)
            entries.append(Command(self.get_key_display(binding), binding.description, method))
        return entries

    def action_context_help(self) -> None:
        from .capture_picker import CapturePathPicker

        entries = self.screen_commands()
        entries.append(Command('Ctrl+K', self.tr('footer_palette'), self.action_commands))
        note = ''
        if isinstance(self.screen, ThemeScreen):
            note = self.tr('theme_keys')
        elif isinstance(self.screen, CapturePathPicker):
            note = self.tr('picker_keys')
        elif hasattr(self.screen, 'LINKS'):
            note = f'M  {self.tr("about_manifesto")}\nG  {self.tr("about_source")}\nU  umbertogiacobbi.biz'
        self.push_screen(Commands(entries, help_only=True, note=note))
