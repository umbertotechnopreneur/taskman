"""Keyboard commands and common CLI display settings for CPU TaskMan."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static

from .cli_theme import APP_THEME_FILE, PALETTES, FramedHeading, theme_directory, write_theme


@dataclass(frozen=True)
class Command:
    key: str
    name: str
    run: Callable[[], object]


class Commands(ModalScreen[Command | None]):
    AUTO_FOCUS = '#query'
    BINDINGS = [
        Binding('escape', 'dismiss', 'Chiudi', priority=True),
        Binding('up', 'move(-1)', show=False, priority=True),
        Binding('down', 'move(1)', show=False, priority=True),
        Binding('enter', 'open_command', show=False, priority=True),
        Binding('f1', 'instructions', show=False),
    ]

    def __init__(self, actions: list[Command]) -> None:
        super().__init__()
        self.actions = actions
        self.results = actions

    def compose(self) -> ComposeResult:
        with Vertical():
            yield FramedHeading('Comandi')
            yield Input(placeholder='Cerca un comando', id='query')
            yield OptionList()
            yield Static('', id='command-hint', markup=False)

    def on_mount(self) -> None:
        self.show_matches('')

    def show_matches(self, needle: str) -> None:
        self.results = [action for action in self.actions
                        if needle.casefold().strip() in f'{action.key} {action.name}'.casefold()]
        choices = self.query_one(OptionList)
        choices.set_options(Text(f'{action.key:<11} {action.name}') for action in self.results)
        if self.results:
            choices.highlighted = 0
        self.action_instructions()

    def action_instructions(self) -> None:
        hint = '↑↓ Sposta · Invio Apri' if self.results else 'Prova un altro comando'
        self.query_one('#command-hint', Static).update(
            f'{len(self.results)}/{len(self.actions)}  ·  {hint} · Esc Chiudi')

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.show_matches(event.value)

    def action_move(self, amount: int) -> None:
        choices = self.query_one(OptionList)
        if self.results:
            choices.highlighted = ((choices.highlighted or 0) + amount) % len(self.results)

    def action_open_command(self) -> None:
        index = self.query_one(OptionList).highlighted
        if index is not None and index < len(self.results):
            self.dismiss(self.results[index])

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.action_open_command()


# The first value is used if another CLI hasn't set a preference yet.
DISPLAY_OPTIONS = {
    'emoji': ('Emoji', 'on', 'off'),
    'motion': ('Animazioni', 'on', 'off'),
    'color': ('Colore', 'on', 'off'),
    'density': ('Densità', 'normal', 'compact'),
}


def preferences() -> tuple[dict[str, str], list[str]]:
    values = {item: choices[1] for item, choices in DISPLAY_OPTIONS.items()}
    problems = []
    try:
        root = theme_directory()
    except (OSError, RuntimeError):
        return values, ['VibeWare/CLI']
    for name in [*(f'{item}.txt' for item in values), 'theme.txt', APP_THEME_FILE]:
        try:
            raw = (root / name).read_text(encoding='utf-8-sig').strip()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError):
            problems.append(name)
            continue
        item = name.removesuffix('.txt')
        if item in values and raw in DISPLAY_OPTIONS[item][1:]:
            values[item] = raw
        elif item in values or raw not in PALETTES:
            problems.append(name)
    return values, problems


def invalid_preferences(files: list[str]) -> str:
    return 'Controlla ' + ', '.join(files) + '. Scegli una preferenza con Ctrl+K o un tema con T.'


class Preferences(ModalScreen[bool]):
    AUTO_FOCUS = 'OptionList'
    BINDINGS = [
        Binding('escape', 'dismiss', 'Annulla'),
        Binding('space,left,right', 'change', show=False, priority=True),
        Binding('enter', 'apply', show=False, priority=True),
        Binding('f1', 'instructions', show=False),
    ]

    def compose(self) -> ComposeResult:
        self.initial, self.problems = preferences()
        self.values = self.initial.copy()
        with Vertical():
            yield FramedHeading('Preferenze comuni delle CLI')
            yield OptionList()
            yield Static('', id='pref-message', markup=False)
            yield Static('↑↓ Sposta · Spazio Cambia · Invio Salva · Esc Annulla', markup=False)

    def on_mount(self) -> None:
        self.refresh_options()
        if self.problems:
            self.query_one('#pref-message', Static).update(invalid_preferences(self.problems))

    def action_instructions(self) -> None:
        self.query_one('#pref-message', Static).update('Le modifiche valgono per le CLI di VibeWare.')

    def refresh_options(self) -> None:
        choices = self.query_one(OptionList)
        index = choices.highlighted or 0
        labels = {'on': 'Attivo', 'off': 'Disattivo', 'normal': 'Normale', 'compact': 'Compatta'}
        rows = []
        for key, value in self.values.items():
            active = 'NO_COLOR' if key == 'color' and self.app.no_color else labels[value]
            rows.append(Text(f'{DISPLAY_OPTIONS[key][0]:<18} {active}'))
        choices.set_options(rows)
        choices.highlighted = index

    def action_change(self) -> None:
        key = list(self.values)[self.query_one(OptionList).highlighted or 0]
        if key == 'color' and self.app.no_color:
            self.query_one('#pref-message', Static).update('NO_COLOR disattiva il colore in questa sessione.')
            return
        _, default, alternate = DISPLAY_OPTIONS[key]
        self.values[key] = alternate if self.values[key] == default else default
        self.refresh_options()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.action_change()

    def action_apply(self) -> None:
        for item, value in self.values.items():
            filename = f'{item}.txt'
            if self.initial[item] == value and filename not in self.problems:
                continue
            if item == 'color' and self.app.no_color:
                continue
            try:
                write_theme(theme_directory() / filename, value)
            except (OSError, RuntimeError) as error:
                self.app.apply_preferences()
                self.query_one('#pref-message', Static).update(
                    f'Impossibile scrivere {filename}. Controlla i permessi. {error}')
                return
            self.initial[item] = value
        self.dismiss(True)
