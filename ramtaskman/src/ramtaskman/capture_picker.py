"""Centered keyboard browser for local capture paths."""
from __future__ import annotations

import os
from pathlib import Path

from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, OptionList, Rule, Static
from textual.worker import get_current_worker

from .cli_theme import FramedHeading
from .i18n import translate
from .localized_screen import APPEARANCE_BINDINGS, LocalizedModalScreen


class CapturePathPicker(LocalizedModalScreen):
    BINDINGS = [
        Binding('escape', 'cancel', 'Cancel', show=False),
        Binding('space', 'choose', show=False),
        Binding('left,backspace', 'parent_folder', show=False),
        Binding('right', 'open_folder', show=False),
        Binding('g', 'enter_path', show=False),
        Binding('s', 'use_folder', show=False),
        *APPEARANCE_BINDINGS,
    ]
    AUTO_FOCUS = '#picker-files'
    DEFAULT_CSS = """
    CapturePathPicker { align: center middle; }
    CapturePathPicker > Vertical {
        width: 112; max-width: 97%; height: 26; max-height: 96%;
        border: round $accent; background: $surface; padding: 0 2;
    }
    CapturePathPicker #picker-path { height: 1; color: $accent; }
    CapturePathPicker #picker-panes { height: 1fr; }
    CapturePathPicker #picker-locations { width: 1fr; max-width: 32; }
    CapturePathPicker #picker-files { width: 2fr; }
    CapturePathPicker.narrow #picker-locations { display: none; }
    CapturePathPicker.narrow #picker-files { width: 1fr; }
    CapturePathPicker OptionList { height: 1fr; border: none; }
    CapturePathPicker #picker-entry { display: none; width: 1fr; }
    CapturePathPicker #picker-status { height: auto; color: $warning; }
    CapturePathPicker .picker-help { height: auto; color: $text-muted; }
    CapturePathPicker #picker-actions { height: auto; }
    CapturePathPicker Button { width: 1fr; }
    """

    def __init__(self, initial: Path, *, allow_folder: bool) -> None:
        super().__init__()
        self.initial = initial
        self.allow_folder = allow_folder
        self.directory: Path | None = None
        self.contents: list[tuple[Path, bool]] = []
        self.locations: list[Path] = []
        self.loading = False
        self.request_id = 0

    def tr(self, key: str) -> str:
        return translate(getattr(self.app, 'language', 'it'), key)

    def compose(self) -> ComposeResult:
        with Vertical():
            yield FramedHeading(self.tr('picker_either' if self.allow_folder else 'picker_file'))
            yield Static('', id='picker-path', markup=False)
            yield Input(placeholder=self.tr('capture_path'), id='picker-entry')
            with Horizontal(id='picker-panes'):
                yield OptionList(id='picker-locations', compact=True)
                yield OptionList(id='picker-files', compact=True)
            yield Rule()
            yield Static('', id='picker-status', markup=False)
            help_text = self.tr('picker_keys')
            if self.allow_folder:
                help_text += ' · ' + self.tr('picker_folder_key')
            yield Static(help_text, classes='picker-help', markup=False)
            with Horizontal(id='picker-actions'):
                yield Button(self.tr('picker_path_key'), id='picker-enter-button', compact=True)
                if self.allow_folder:
                    yield Button(self.tr('picker_use_folder'), id='picker-use-folder', compact=True)
                yield Button(self.tr('cancel'), id='picker-cancel', compact=True)

    def on_mount(self) -> None:
        self.on_resize()
        self.navigate(self.initial, fall_back=True)

    def on_resize(self) -> None:
        self.set_class(self.size.width < 76, 'narrow')

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action in ('choose', 'open_folder', 'parent_folder', 'enter_path', 'use_folder'):
            return not isinstance(self.focused, Input)
        return super().check_action(action, parameters)

    def status(self, text: str) -> None:
        self.query_one('#picker-status', Static).update(text)

    def navigate(self, directory: Path, *, fall_back: bool = False) -> None:
        self.request_id += 1
        self.loading = True
        self.status(self.tr('picker_loading'))
        self.read_folder(self.request_id, directory, fall_back)

    @work(thread=True, exclusive=True, group='capture-picker')
    def read_folder(self, request_id: int, directory: Path, fall_back: bool) -> None:
        worker = get_current_worker()
        rows = []
        error = None
        try:
            if fall_back and not directory.is_dir():
                directory = Path.cwd()
            with os.scandir(directory) as paths:
                for entry in paths:
                    if worker.is_cancelled:
                        return
                    try:
                        is_folder = entry.is_dir()
                        if is_folder or entry.is_file():
                            rows.append((Path(entry.path), is_folder))
                    except OSError:
                        continue
            rows.sort(key=lambda item: (not item[1], item[0].name.casefold(), item[0].name))
        except (OSError, ValueError) as exc:
            error = str(exc)
        if not worker.is_cancelled:
            try:
                self.app.call_from_thread(self.folder_loaded, request_id, directory, rows, error)
            except RuntimeError:
                pass

    def folder_loaded(self, request_id: int, directory: Path, rows: list[tuple[Path, bool]],
                      error: str | None) -> None:
        if not self.is_mounted or request_id != self.request_id:
            return
        self.loading = False
        if error is not None:
            self.status(error)
            return
        previous = self.directory
        self.directory = directory
        parent = directory != directory.parent
        self.contents = ([(directory.parent, True)] if parent else []) + rows
        self.locations = list(reversed(directory.parents)) + [directory]
        self.query_one('#picker-path', Static).update(
            Text('▱ ' + str(directory), no_wrap=True, overflow='ellipsis'))
        tree = self.query_one('#picker-locations', OptionList)
        tree.clear_options().add_options(
            Text(f"{'  ' * min(index, 6)}▱ {path.name or path.anchor}", no_wrap=True, overflow='ellipsis')
            for index, path in enumerate(self.locations)
        )
        tree.highlighted = len(self.locations) - 1
        files = self.query_one('#picker-files', OptionList)
        files.clear_options().add_options(
            Text('↑ ..' if parent and index == 0 else ('▱ ' if folder else '· ') + path.name,
                 no_wrap=True, overflow='ellipsis')
            for index, (path, folder) in enumerate(self.contents)
        )
        default = int(parent and bool(rows))
        selected = next((index for index, (path, _) in enumerate(self.contents) if path == previous), default)
        files.highlighted = selected if self.contents else None
        self.status('' if rows else self.tr('picker_empty'))

    def selected(self) -> tuple[Path, bool] | None:
        if self.loading:
            return None
        if self.focused is self.query_one('#picker-locations', OptionList):
            index = self.focused.highlighted
            return (self.locations[index], True) if index is not None else None
        index = self.query_one('#picker-files', OptionList).highlighted
        return self.contents[index] if index is not None else None

    def action_open_folder(self) -> None:
        selected = self.selected()
        if selected is not None and selected[1]:
            self.navigate(selected[0])

    def action_parent_folder(self) -> None:
        if not self.loading and self.directory is not None and self.directory != self.directory.parent:
            self.navigate(self.directory.parent)

    def action_choose(self) -> None:
        selected = self.selected()
        if selected is not None:
            path, folder = selected
            if folder and self.directory is not None and path == self.directory.parent and self.directory != path:
                self.navigate(path)
            else:
                self.choose(path, folder)

    def choose(self, path: Path, folder: bool) -> None:
        if folder and not self.allow_folder:
            self.status(self.tr('picker_file'))
        else:
            self.dismiss((path, folder))

    def action_use_folder(self) -> None:
        if self.allow_folder and not self.loading and self.directory is not None:
            self.choose(self.directory, True)

    def action_enter_path(self) -> None:
        field = self.query_one('#picker-entry', Input)
        field.value = str(self.directory or self.initial)
        field.display = True
        field.focus()

    def action_cancel(self) -> None:
        field = self.query_one('#picker-entry', Input)
        if field.display:
            field.display = False
            self.query_one('#picker-files', OptionList).focus()
        else:
            self.dismiss(None)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if self.loading:
            return
        if event.option_list.id == 'picker-locations':
            self.navigate(self.locations[event.option_index])
            return
        path, folder = self.contents[event.option_index]
        if folder:
            self.navigate(path)
        else:
            self.choose(path, False)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        raw = event.value.strip().strip('"')
        if not raw:
            self.status(self.tr('enter_path'))
            return
        try:
            path = Path(os.path.expandvars(raw)).expanduser()
            if not path.is_absolute():
                path = (self.directory or self.initial) / path
            path = Path(os.path.abspath(path))
            if path.is_file():
                self.choose(path, False)
                return
        except (OSError, RuntimeError, ValueError) as exc:
            self.status(str(exc))
            return
        event.input.display = False
        self.query_one('#picker-files', OptionList).focus()
        self.navigate(path)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == 'picker-enter-button':
            self.action_enter_path()
        elif event.button.id == 'picker-use-folder':
            self.action_use_folder()
        elif event.button.id == 'picker-cancel':
            self.action_cancel()
