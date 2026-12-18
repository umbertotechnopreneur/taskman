"""VibeWare CLI palettes and per-user theme selection."""
from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from rich.cells import cell_len
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.color import Color
from textual.containers import Vertical, VerticalScroll
from textual.theme import Theme
from textual.widgets import Button, Select, Static

from textual.screen import ModalScreen

APP_THEME_FILE = 'cputaskman.theme.txt'

MESSAGES = {
    "theme_title": "Temi",
    "theme_keys": "←/→ Tema · ↑/↓ Dove applicarlo · Invio Conferma · Esc Annulla. Con il selettore a fuoco, Spazio apre l’elenco.",
    "theme_preview": "Scegli un tema da provare",
    "theme_local": "Salva per questa app",
    "theme_common": "Imposta il tema comune",
    "theme_follow": "Usa il tema comune",
    "theme_error": "Salvataggio del tema non riuscito. {error}",
    "theme_partial": "Tema comune aggiornato. Impossibile rimuovere il tema di questa app. {error}",
    "help_shortcuts": "Scorciatoie",
    "cancel": "Annulla",
}


def translate(key: str, **values: object) -> str:
    return MESSAGES[key].format(**values)

# HelpMe v4: background, text, muted, accent, secondary, info, divider, success, warning, error.
PALETTES = {
    'cyan': ('#081820', '#F4FAFF', '#BDCED8', '#4EDAE9', '#F47CB7',
             '#43C9FF', '#94B9C8', '#7CE6A2', '#FFD479', '#FF9B9B'),
    'coffee': ('#211913', '#FFF8EF', '#D9CBBD', '#F4B66E', '#E7A7D6',
               '#76D2EA', '#BDA38E', '#B9DDA3', '#F4D88B', '#F5ABA3'),
    'violet': ('#1A102C', '#F9F2FF', '#D1BFE0', '#C08EFF', '#F4A3D0',
               '#64CEFF', '#AC94CA', '#A9E7BD', '#F7D98A', '#FFA5BC'),
}


def theme_directory() -> Path:
    if os.name == 'nt':
        directory = os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming'
    else:
        configured = Path(os.environ.get('XDG_CONFIG_HOME', ''))
        directory = configured if configured.is_absolute() else Path.home() / '.config'
    return Path(directory) / 'VibeWare' / 'CLI'


def read_theme(path: Path) -> str | None:
    try:
        theme = path.read_text(encoding='utf-8-sig').strip()
    except (OSError, UnicodeError):
        return None
    return theme if theme in PALETTES else None


def write_theme(path: Path, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                dir=path.parent, prefix=f'.{path.name}.', delete=False) as file:
            temporary = Path(file.name)
            file.write(name + '\n')
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def register_palettes(app) -> str:
    default = app.theme
    for name, palette in PALETTES.items():
        background, text, muted, accent, secondary, info, divider, success, warning, error = palette
        app.register_theme(Theme(
            name=name, primary=accent, secondary=secondary, accent=accent,
            foreground=text, background=background, surface=background, panel=background,
            success=success, warning=warning, error=error,
            variables={
                'text-muted': muted,
                'text-disabled': muted,
                'footer-key-foreground': accent,
                'footer-description-foreground': text,
                'block-cursor-background': accent,
                'block-cursor-foreground': background,
                'block-cursor-blurred-background': divider,
                'block-cursor-blurred-foreground': background,
                'link-color': info,
            },
        ))
    try:
        directory = theme_directory()
    except (OSError, RuntimeError):
        return default
    selected = read_theme(directory / APP_THEME_FILE) or read_theme(directory / 'theme.txt')
    if selected is not None:
        app.theme = selected
    return default


class BrandMark(Static):
    DEFAULT_CSS = "BrandMark { height: auto; }"
    LETTERS = {
        'A': ('01110', '11011', '11011', '11111', '11011', '11011', '11011'),
        'C': ('01111', '11000', '11000', '11000', '11000', '11000', '01111'),
        'K': ('11011', '11011', '11110', '11100', '11110', '11011', '11011'),
        'M': ('10001', '11011', '11111', '10101', '10001', '10001', '10001'),
        'N': ('10011', '11011', '11111', '11111', '11011', '11011', '11001'),
        'P': ('11110', '11011', '11011', '11110', '11000', '11000', '11000'),
        'R': ('11110', '11011', '11011', '11110', '11100', '11010', '11011'),
        'S': ('01111', '11000', '11000', '01110', '00011', '00011', '11110'),
        'T': ('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
        'U': ('11011', '11011', '11011', '11011', '11011', '11011', '01110'),
    }

    def __init__(self, title: str, *, id: str | None = None, product: bool = False,
                 centered: bool = False, credit: str = '') -> None:
        super().__init__(id=id, markup=False)
        self.title = title
        self.product = product
        self.centered = centered
        self.credit = credit

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, self.render_brand)
        self.render_brand(self.app.current_theme)

    def on_resize(self) -> None:
        if self.is_mounted:
            self.render_brand(self.app.current_theme)

    def on_unmount(self) -> None:
        self.app.theme_changed_signal.unsubscribe(self)

    def render_brand(self, theme: Theme) -> None:
        palette = PALETTES.get(theme.name, PALETTES['cyan'])
        first, last = map(Color.parse, palette[3:5])
        if not theme.dark:
            black = Color.parse('#000000')
            first = first.blend(black, 0.55)
            last = last.blend(black, 0.55)
        width = self.content_size.width
        mark = self.title.upper()
        mark_width = len(mark) * 6 - 1
        height = self.screen.size.height
        if self.product and width >= mark_width and height >= (22 if self.centered else 30):
            blank = ('00000',) * 7
            pixels = ['0'.join(self.LETTERS.get(letter, blank)[line] for letter in mark) for line in range(7)]
            pixels.append('0' * mark_width)
            art = Text(no_wrap=True)
            padding = max(0, (width - mark_width) // 2) if self.centered else 0
            for row in range(0, 8, 2):
                if row:
                    art.append('\n')
                art.append(' ' * padding)
                for column, (upper, lower) in enumerate(zip(pixels[row], pixels[row + 1])):
                    color = first.blend(last, column / max(1, mark_width - 1))
                    art.append(' ▄▀█'[int(upper) * 2 + int(lower)], style=color.hex6)
            if self.credit:
                art.append('\n' + self.credit, style='dim')
            self.update(art)
            return
        marker = '◉ ' if getattr(self.app, 'emoji', True) else ''
        title = self.title if self.centered or not self.product else marker + self.title
        wordmark = Text(no_wrap=True, overflow='ellipsis')
        if self.centered:
            wordmark.append(' ' * max(0, (width - cell_len(title)) // 2))
        for index, letter in enumerate(title):
            color = first.blend(last, index / max(1, len(title) - 1))
            wordmark.append(letter, style=f'bold {color.hex6}')
        if self.credit and cell_len(title + '    ' + self.credit) <= width:
            wordmark.append('    ' + self.credit, style='dim')
        self.update(wordmark)


class FramedHeading(Static):
    DEFAULT_CSS = "FramedHeading { height: 1; }"

    def __init__(self, title: str) -> None:
        super().__init__(markup=False)
        self.title = title

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, self.draw)
        self.draw(self.app.current_theme)

    def on_resize(self) -> None:
        if self.is_mounted:
            self.draw(self.app.current_theme)

    def on_unmount(self) -> None:
        self.app.theme_changed_signal.unsubscribe(self)

    def draw(self, theme: Theme) -> None:
        width = self.content_size.width
        title = Text(f'  {self.title}  ', style='bold', no_wrap=True)
        title.truncate(width, overflow='ellipsis')
        left, remainder = divmod(max(0, width - title.cell_len), 2)
        color = theme.accent or theme.primary
        self.update(Text.assemble(('─' * left, color), title, ('─' * (left + remainder), color)))


class ThemeScreen(ModalScreen[None]):
    BINDINGS = [
        Binding('f1', 'app.help', 'Aiuto', show=False),
        Binding('ctrl+k', 'app.commands', 'Comandi', show=False, priority=True),
        Binding('left', 'cycle_palette(-1)', show=False, priority=True),
        Binding('right', 'cycle_palette(1)', show=False, priority=True),
        Binding('up', 'move_scope(-1)', show=False, priority=True),
        Binding('down', 'move_scope(1)', show=False, priority=True),
        Binding('enter', 'confirm', show=False, priority=True),
        Binding('escape', 'cancel', 'Annulla'),
    ]
    SCOPES = ('theme-local', 'theme-common', 'theme-follow')
    AUTO_FOCUS = '#theme-local'
    DEFAULT_CSS = """
    ThemeScreen { align: center middle; }
    ThemeScreen > Vertical {
        width: 68; max-width: 94%; height: auto; max-height: 92%;
        border: round $accent; background: $surface; padding: 1 2;
    }
    ThemeScreen #theme-title { color: $accent; text-style: bold; height: 1; }
    ThemeScreen Select { width: 1fr; margin: 0 0 1 0; }
    ThemeScreen VerticalScroll { height: auto; max-height: 12; }
    ThemeScreen Button { width: 1fr; margin: 0 0 1 0; }
    ThemeScreen Button.theme-scope-active { border-left: heavy $accent; }
    ThemeScreen #theme-keys { color: $text-muted; height: auto; margin-bottom: 1; }
    ThemeScreen #theme-error { color: $error; height: auto; }
    """

    def __init__(self, default_theme: str) -> None:
        super().__init__()
        self.default_theme = default_theme
        self.previous_theme: str | None = None
        self.saved = False
        self.active_scope = self.SCOPES[0]

    def compose(self) -> ComposeResult:
        tr = translate
        self.previous_theme = self.app.theme
        current = self.previous_theme if self.previous_theme in PALETTES else next(iter(PALETTES))
        with Vertical():
            yield Static(tr('theme_title'), id='theme-title', markup=False)
            yield Select([(name.title(), name) for name in PALETTES],
                         prompt=tr('theme_preview'), value=current, allow_blank=False,
                         id='theme-palette', compact=True)
            yield Static(tr('theme_keys'), id='theme-keys', markup=False)
            with VerticalScroll():
                yield Button(tr('theme_local'), id='theme-local', classes='theme-scope-active', compact=True)
                yield Button(tr('theme_common'), id='theme-common', compact=True)
                yield Button(tr('theme_follow'), id='theme-follow', compact=True)
                yield Button(tr('cancel'), id='theme-cancel', compact=True)
                yield Static('', id='theme-error', markup=False)

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action in ('cycle_palette', 'move_scope', 'confirm', 'cancel'):
            # Leave the native Select overlay in control of arrows, Enter and Escape.
            return self.is_mounted and not self.query_one('#theme-palette', Select).expanded
        return super().check_action(action, parameters)

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        scope = event.widget.id
        if event.widget is self.focused and scope in self.SCOPES:
            self.mark_scope(scope)

    def mark_scope(self, scope: str) -> None:
        if scope == self.active_scope:
            return
        self.query_one(f'#{self.active_scope}', Button).remove_class('theme-scope-active')
        self.active_scope = scope
        self.query_one(f'#{scope}', Button).add_class('theme-scope-active')

    def action_move_scope(self, step: int) -> None:
        index = (self.SCOPES.index(self.active_scope) + step) % len(self.SCOPES)
        scope = self.SCOPES[index]
        self.mark_scope(scope)
        self.set_focus(self.query_one(f'#{scope}', Button))

    def action_cycle_palette(self, step: int) -> None:
        selector = self.query_one('#theme-palette', Select)
        names = tuple(PALETTES)
        selector.value = names[(names.index(selector.value) + step) % len(names)]

    def action_confirm(self) -> None:
        button = self.focused
        if not isinstance(button, Button):
            button = self.query_one(f'#{self.active_scope}', Button)
        button.press()

    def action_cancel(self) -> None:
        if self.previous_theme is not None:
            self.app.theme = self.previous_theme
        self.dismiss()

    def on_unmount(self) -> None:
        if not self.saved and self.previous_theme is not None:
            self.app.theme = self.previous_theme

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != 'theme-palette':
            return
        name = event.value
        if isinstance(name, str) and name in PALETTES:
            self.app.theme = name

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        action = event.button.id
        if action == 'theme-cancel':
            self.action_cancel()
            return
        tr = translate
        name = self.query_one('#theme-palette', Select).value
        if action in ('theme-local', 'theme-common') and (not isinstance(name, str) or name not in PALETTES):
            return
        common_written = False
        try:
            directory = theme_directory()
            common = directory / 'theme.txt'
            local = directory / APP_THEME_FILE
            if action == 'theme-local':
                write_theme(local, name)
            elif action == 'theme-common':
                write_theme(common, name)
                common_written = True
                local.unlink(missing_ok=True)
            elif action == 'theme-follow':
                local.unlink(missing_ok=True)
                name = read_theme(common) or self.default_theme
            else:
                return
        except (OSError, RuntimeError) as error:
            key = 'theme_partial' if common_written else 'theme_error'
            self.query_one('#theme-error', Static).update(tr(key, error=error))
            return
        self.app.theme = name
        self.saved = True
        self.dismiss()
