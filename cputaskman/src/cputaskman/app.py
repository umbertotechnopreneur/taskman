"""Textual process monitor, following the RAM TaskMan dashboard and detail flow."""
from __future__ import annotations

import webbrowser
from collections import deque
from dataclasses import replace

import psutil
from rich.cells import cell_len
from rich.text import Text
from textual import events, on, work
from textual.app import App, ComposeResult
from textual.binding import ActiveBinding, Binding
from textual.containers import Vertical, VerticalScroll
from textual.filter import Monochrome
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, DataTable, Footer, Input, Rule, Sparkline, Static, TabbedContent, TabPane

from . import __version__, about
from .cli_theme import BrandMark, FramedHeading, ThemeScreen, register_palettes
from .collector import Collector, inspect_process
from .commands import Command, Commands, Preferences, invalid_preferences, preferences
from .models import Inspection, Process, Sample
from .presentation import literal, memory, percent, ranked


def sequence_text(values) -> Text:
    if values is None:
        return Text('n/a')
    text = '\n'.join(literal(value) for value in values)
    return Text(text or 'Nessuna voce rilevata.')


class ProcessDetail(ModalScreen[None]):
    BINDINGS = [
        Binding('escape', 'dismiss', 'Chiudi'), Binding('r', 'reload', 'Aggiorna'),
        Binding('f1', 'app.help', 'Aiuto'), Binding('ctrl+k', 'app.commands', 'Comandi', priority=True),
        Binding('a', 'app.about', 'Informazioni'), Binding('t,f2', 'app.themes', 'Temi'),
    ]

    def __init__(self, row: Process) -> None:
        super().__init__()
        self.row = row
        self.request = 0

    def compose(self) -> ComposeResult:
        row = self.row
        yield Static(Text(f'{literal(row.name)} · PID {row.pid}'), id='detail-title')
        with TabbedContent():
            with TabPane('Processo', id='process-info'), VerticalScroll():
                yield Static('Lettura…', id='info', markup=False)
            with TabPane('File', id='process-files'), VerticalScroll():
                yield Static('Lettura…', id='files', markup=False)
            with TabPane('Handle', id='process-handles'), VerticalScroll():
                yield Static('Lettura…', id='handles', markup=False)
            with TabPane('Finestre', id='process-windows'), VerticalScroll():
                yield Static('Lettura…', id='windows', markup=False)
        yield Footer(compact=True, show_command_palette=False)

    def on_mount(self) -> None:
        self.action_reload()

    def on_unmount(self) -> None:
        self.request += 1
        self.workers.cancel_node(self)

    def action_reload(self) -> None:
        self.request += 1
        for widget in self.query(Static):
            if widget.id in ('info', 'files', 'handles', 'windows'):
                widget.update('Lettura…')
        self.read_detail(self.request)

    @work(thread=True, exclusive=True, exit_on_error=False)
    def read_detail(self, request: int) -> None:
        try:
            detail = inspect_process(self.row)
        except (OSError, psutil.Error, NotImplementedError):
            detail = Inspection(notices=('Lettura dei dettagli non riuscita. Premi R per riprovare.',))
        self.app.call_from_thread(self.show_detail, request, detail)

    def show_detail(self, request: int, detail: Inspection) -> None:
        if request != self.request or not self.is_mounted:
            return
        row = self.row
        cpu_time = 'n/a' if row.cpu_time is None else f'{row.cpu_time:.2f} s'
        windows = None if detail.windows is None else len(detail.windows)
        fields = [
            ('CPU al momento della selezione', percent(row.cpu)), ('Tempo CPU totale', cpu_time),
            ('RAM residente', memory(row.rss)), ('Thread', row.threads), ('Stato', row.status),
            ('Architettura', detail.architecture), ('Runtime', detail.runtime),
            ('Handle / descrittori', detail.handle_count), ('Finestre visibili', windows),
        ]
        text = Text('\n'.join(f'{key}  {literal(str(value)) if value is not None else "n/a"}'
                              for key, value in fields))
        if detail.notices:
            text.append('\n\n' + '\n'.join(literal(note) for note in detail.notices), style='dim')
        self.query_one('#info', Static).update(text)
        files = detail.files
        self.query_one('#files', Static).update(sequence_text(
            None if files is None else (
                f'{item.descriptor or ""}  {item.path}' + (f'  [{item.lock}]' if item.lock else '')
                for item in files)))
        handles = detail.handles
        self.query_one('#handles', Static).update(sequence_text(
            None if handles is None else (f'{item.identifier}  {item.kind}  {item.name or ""}'
                                          for item in handles)))
        self.query_one('#windows', Static).update(sequence_text(
            None if detail.windows is None else (window.title or '(senza titolo)'
                                                 for window in detail.windows)))


class HelpScreen(ModalScreen[None]):
    BINDINGS = [
        Binding('escape,q,f1,question_mark', 'dismiss', 'Chiudi'),
        Binding('a', 'app.about', 'Informazioni'), Binding('t,f2', 'app.themes', 'Temi'),
        Binding('ctrl+k', 'app.commands', 'Comandi', priority=True),
    ]
    AUTO_FOCUS = '#close-help'
    DEFAULT_CSS = """
    HelpScreen { align: center middle; }
    HelpScreen > Vertical {
        width: 68; max-width: 94%; height: auto; max-height: 92%;
        border: round $accent; background: $surface; padding: 1 2;
    }
    HelpScreen VerticalScroll { height: auto; max-height: 12; }
    HelpScreen Button { margin-top: 1; width: auto; }
    """

    def __init__(self, context: str) -> None:
        super().__init__()
        self.context = context

    def compose(self) -> ComposeResult:
        with Vertical():
            yield FramedHeading('Scorciatoie')
            with VerticalScroll():
                yield Static(
                    self.context + '\n\nCtrl+K   Comandi e preferenze\n'
                    'F1       Aiuto\n'
                    'A        Informazioni\n'
                    'T / F2   Temi\n'
                    'Esc      Chiudi la finestra',
                    markup=False,
                )
            yield Button('Chiudi', id='close-help', compact=True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()


class AboutScreen(ModalScreen[None]):
    AUTO_FOCUS = '#about-body'
    BINDINGS = [
        Binding('escape,enter,q,a', 'dismiss', 'Chiudi', priority=True),
        Binding('f1', 'app.help', 'Aiuto'), Binding('ctrl+k', 'app.commands', 'Comandi', priority=True),
        Binding('m', "open_link('manifesto')", show=False),
        Binding('g', "open_link('source')", show=False),
        Binding('u', "open_link('website')", show=False),
        Binding('v', 'copy_version', 'Copia versione', show=False),
        Binding('t,f2', 'app.themes', 'Temi', show=False),
    ]
    DEFAULT_CSS = """
    AboutScreen { align: center middle; }
    AboutScreen > Vertical {
        width: 94; max-width: 94%; height: 23; max-height: 96%;
        border: round $accent; background: $surface; padding: 0 2;
    }
    AboutScreen VerticalScroll { height: 1fr; }
    AboutScreen Static { height: auto; }
    AboutScreen FramedHeading { height: 1; }
    AboutScreen .about-line { text-align: center; }
    AboutScreen .about-muted { color: $text-muted; }
    AboutScreen .about-keys { color: $accent; text-align: center; }
    AboutScreen #about-rule { height: 1; margin: 0; color: $accent; }
    AboutScreen #about-close { text-align: center; height: auto; }
    """
    LINKS = about.LINKS

    def compose(self) -> ComposeResult:
        with Vertical():
            yield FramedHeading('Informazioni')
            with VerticalScroll(id='about-body'):
                yield BrandMark('CPU TaskMan', product=True, centered=True)
                yield Static(Text(about.IDENTITY, style='bold'), id='version', classes='about-line')
                yield Static('[V] Copia versione', classes='about-keys', markup=False)
                yield Static(about.PURPOSE, classes='about-line')
                yield Static(about.AUTHOR, classes='about-line', markup=False)
                yield Static('[U] umbertogiacobbi.biz', classes='about-keys', markup=False)
                yield Static('VibeWare    [M] Leggi il manifesto', classes='about-keys', markup=False)
                yield Static('[G] Repository GitHub', classes='about-keys', markup=False)
                yield Static(about.TECHNOLOGY, classes='about-line about-muted')
                yield Static(about.CREDIT, classes='about-line about-muted')
            yield Rule(id='about-rule')
            yield Static('[Esc] Chiudi', id='about-close', markup=False)

    def on_resize(self) -> None:
        if self.is_mounted:
            mark = self.query_one(BrandMark)
            mark.display = self.size.width >= 78 and self.size.height >= 22
            mark.render_brand(self.app.current_theme)

    def action_copy_version(self) -> None:
        # OSC 52 has no portable acknowledgment. Keep the version visible as a fallback.
        try:
            self.app.copy_to_clipboard(__version__)
        except OSError:
            self.notify(f'Copia manualmente la versione {__version__}', severity='warning')
        else:
            self.notify(about.IDENTITY)

    def action_open_link(self, name: str) -> None:
        try:
            if webbrowser.open(self.LINKS[name]):
                return
        except (OSError, webbrowser.Error):
            pass
        self.notify(self.LINKS[name], severity='warning')


class DashboardScreen(Screen[None]):
    @property
    def active_bindings(self) -> dict[str, ActiveBinding]:
        bindings = super().active_bindings
        focused = self.focused
        if isinstance(focused, Input):
            priorities = ('submit', 'back', 'help', 'commands', 'themes')
        else:
            priorities = ('select_cursor', 'help', 'quit', 'commands', 'pause', 'about', 'themes', 'search', 'sort')
        labels = {
            'submit': 'Mostra risultati',
            'select_cursor': 'Apri dettagli',
            'pause': 'Riprendi' if self.app.paused else 'Pausa',
        }
        by_action = {}
        for key, active in bindings.items():
            action = active.binding.action.rsplit('.', 1)[-1]
            binding = replace(active.binding, show=False, description=labels.get(action, active.binding.description))
            bindings[key] = active._replace(binding=binding)
            by_action.setdefault(action, key)
        if isinstance(focused, Input):
            by_action.update((action, key) for action, key in (('help', 'f1'), ('themes', 'f2'))
                             if key in bindings)
        if 'q' in bindings:
            by_action['quit'] = 'q'
        if not self.app.rows:
            by_action.pop('select_cursor', None)

        visible = {}
        remaining = self.size.width
        for action in priorities:
            key = by_action.get(action)
            if key is None:
                continue
            active = bindings[key]
            binding = active.binding
            # A compact Textual Footer adds one space before the label and one after it.
            width = cell_len(self.app.get_key_display(binding)) + cell_len(binding.description) + 2
            if width <= remaining:
                visible[key] = active._replace(binding=replace(binding, show=True))
                remaining -= width
        return {**visible, **{key: active for key, active in bindings.items() if key not in visible}}


class CpuTaskManager(App[None]):
    ENABLE_COMMAND_PALETTE = False
    TITLE = 'CPU taskman'
    CSS_PATH = 'app.tcss'
    BINDINGS = [
        Binding('s', 'sort', 'Ordina'), Binding('slash', 'search', 'Cerca'),
        Binding('p', 'pause', 'Pausa', key_display='P'), Binding('space', 'pause', 'Pausa', show=False),
        Binding('q', 'quit', 'Esci', key_display='Q'),
        Binding('escape', 'back', 'Annulla', show=False),
        Binding('f1', 'help', 'Aiuto', key_display='F1'), Binding('question_mark', 'help', 'Aiuto', show=False),
        Binding('a', 'about', 'Informazioni', key_display='A'),
        Binding('ctrl+k', 'commands', 'Comandi', key_display='Ctrl+K', priority=True),
        Binding('t', 'themes', 'Temi', key_display='T'), Binding('f2', 'themes', 'Temi', key_display='F2', show=False),
    ]

    def __init__(self, collector: Collector | None = None, interval: float = 1.0) -> None:
        super().__init__()
        self.collector = collector if collector is not None else Collector()
        self.interval = interval
        self.last: Sample | None = None
        self.history: deque[float] = deque(maxlen=60)
        self.rows: dict[str, Process] = {}
        self.order = 'cpu'
        self.paused = False
        self.generation = 0
        self.sampling = False
        self.table_headers: tuple[str, ...] = ()
        self.search_origin: tuple[str, str | None, float] | None = None
        self.compact_mode = False
        self.mono_filter = Monochrome()
        self.original_motion = self.animation_level

    def get_default_screen(self) -> DashboardScreen:
        return DashboardScreen(id='_default')

    def compose(self) -> ComposeResult:
        yield BrandMark('CPU TaskMan', id='brand', product=True, credit='di Umberto Giacobbi')
        yield Static('Primo campione…', id='system', markup=False)
        yield Sparkline([], id='history')
        yield Input(placeholder='Cerca un processo o PID', id='search')
        yield Static('', id='matches', markup=False)
        yield DataTable(id='procs', cursor_type='row', zebra_stripes=True)
        yield Footer(compact=True, show_command_palette=False)

    def on_mount(self) -> None:
        self.default_theme = register_palettes(self)
        self.query_one(DataTable).focus()
        self.apply_preferences()
        self.set_interval(self.interval, self.poll)
        self.poll()

    def on_resize(self) -> None:
        if self.is_mounted:
            self.call_after_refresh(self.refresh_layout)

    def refresh_layout(self) -> None:
        constrained = self.size.width < 96 or self.size.height < 30 or self.compact_mode
        dashboard = self.screen_stack[0]
        dashboard.query_one('#brand', BrandMark).render_brand(self.current_theme)
        dashboard.set_class(constrained, 'constrained')
        self.render_rows()
        self.screen_stack[0].refresh_bindings()

    def apply_preferences(self) -> None:
        settings, invalid = preferences()
        self.emoji = settings['emoji'] == 'on'
        self.compact_mode = settings['density'] == 'compact'
        self.monochrome = settings['color'] == 'off'
        self.animation_level = 'none' if settings['motion'] == 'off' else self.original_motion
        if invalid:
            self.notify(invalid_preferences(invalid), severity='warning')
        self.refresh_layout()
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
        entries = []
        if isinstance(origin, DashboardScreen):
            entries.extend([
                Command('/', 'Cerca processo o PID', self.action_search),
                Command('S', 'Ordina processi', self.action_sort),
                Command('P', 'Riprendi' if self.paused else 'Pausa', self.action_pause),
            ])
            if self.rows:
                entries.append(Command('Invio', 'Apri dettagli', self.action_details))
        elif isinstance(origin, ProcessDetail):
            entries.append(Command('R', 'Aggiorna dettagli', origin.action_reload))
        if not isinstance(origin, HelpScreen):
            entries.append(Command('F1', 'Aiuto', self.action_help))
        if not isinstance(origin, AboutScreen):
            entries.append(Command('A', 'Informazioni', self.action_about))
        if not isinstance(origin, ThemeScreen):
            entries.append(Command('T', 'Temi', self.action_themes))
        entries.append(Command('', 'Preferenze comuni delle CLI', self.action_preferences))

        def chosen(command: Command | None) -> None:
            if command is not None and self.screen is origin:
                command.run()

        self.push_screen(Commands(entries), chosen)

    def action_help(self) -> None:
        if isinstance(self.screen, ProcessDetail):
            context = 'Tab   Cambia scheda o area\nR     Aggiorna i dettagli del processo'
        elif isinstance(self.screen, AboutScreen):
            context = ('V   Copia versione\nM   Manifesto\nG   Repository GitHub\n'
                       'U   Sito di Umberto Giacobbi\nEsc / A / Invio   Chiudi')
        elif isinstance(self.screen, ThemeScreen):
            context = '← →   Anteprima\n↑ ↓   Ambito del tema\nInvio Conferma\nEsc   Ripristina il tema'
        elif isinstance(self.focused, Input):
            context = 'Cerca per nome o PID.\nInvio   Mostra i risultati\nEsc     Ripristina la ricerca'
        else:
            context = ('Invio   Dettagli del processo\n/       Cerca per nome o PID\n'
                       'S       Ordina per CPU, RAM o nome\nP       Pausa o riprendi (anche Spazio)\n'
                       'Q       Esci dal monitor')
        self.push_screen(HelpScreen(context))

    def action_about(self) -> None:
        self.push_screen(AboutScreen())

    def action_themes(self) -> None:
        self.push_screen(ThemeScreen(self.default_theme))

    def action_back(self) -> None:
        if isinstance(self.focused, Input):
            if self.search_origin is not None:
                previous, selected, offset = self.search_origin
                with self.focused.prevent(Input.Changed):
                    self.focused.value = previous
                self.render_rows(restore=selected)
                self.call_after_refresh(self.query_one(DataTable).scroll_to, y=offset, animate=False)
            self.focus_rows()
        elif self.query_one('#search', Input).value:
            self.query_one('#search', Input).value = ''

    def poll(self) -> None:
        if self.sampling or self.paused:
            return
        self.sampling = True
        self.read_sample(self.generation)

    @work(thread=True, exclusive=True, exit_on_error=False)
    def read_sample(self, generation: int) -> None:
        try:
            sample = self.collector.sample()
        except (OSError, psutil.Error, NotImplementedError):
            self.collector.reset()
            sample = None
        self.call_from_thread(self.finish_sample, generation, sample)

    def finish_sample(self, generation: int, sample: Sample | None) -> None:
        self.sampling = False
        if generation != self.generation or self.paused:
            self.collector.reset()
            return
        self.last = sample
        if sample is None:
            self.history.clear()
            self.query_one(Sparkline).data = []
            self.query_one('#system', Static).update('Campione non disponibile. Nuovo tentativo al prossimo intervallo.')
        else:
            if sample.cpu is not None:
                self.history.append(sample.cpu)
            self.query_one(Sparkline).data = list(self.history)
            self.render_summary()
        self.render_rows()

    def render_summary(self) -> None:
        if self.last is None:
            return
        sample = self.last
        cores = str(sample.logical_cpus) if sample.logical_cpus is not None else 'n/a'
        paused = ' · In pausa' if self.paused else ''
        readings = sum(row.cpu is not None for row in sample.processes)
        self.query_one('#system', Static).update(
            f'CPU {percent(sample.cpu)} · {cores} CPU logiche · '
            f'Misure CPU {readings}/{len(sample.processes)} · {sample.sample_ms:.0f} ms{paused}')

    def selected_identity(self) -> str | None:
        table = self.query_one(DataTable)
        if table.row_count and table.is_valid_coordinate(table.cursor_coordinate):
            return table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        return None

    def render_rows(self, *, restore: str | None = None) -> None:
        table = self.query_one(DataTable)
        selected = restore or self.selected_identity()
        had_rows = bool(self.rows)
        self.rows.clear()
        columns = ('name', 'ram', 'cpu', 'pid') if self.order == 'ram' else ('name', 'cpu', 'ram', 'pid')
        compact = self.size.width < 96 or self.compact_mode
        if not compact:
            columns += ('threads', 'time')
        labels = {'name': 'Processo', 'pid': 'PID', 'cpu': 'CPU %', 'ram': 'RAM RSS',
                  'threads': 'Thread', 'time': 'Tempo CPU (s)'}
        headers = tuple(labels[key] + (' ↑' if key == 'name' else ' ↓') if key == self.order
                        else labels[key] for key in columns)
        changed = headers != self.table_headers
        table.clear(columns=changed)
        if changed:
            table.add_columns(*headers)
            self.table_headers = headers
        if self.last is not None:
            query = self.query_one('#search', Input).value
            name_width = max(10, min(38, self.size.width - (36 if compact else 57)))
            for index, row in enumerate(ranked(self.last.processes, self.order, query)):
                key = f'{row.pid}:{row.started}'
                self.rows[key] = row
                name = Text(literal(row.name))
                name.truncate(name_width, overflow='ellipsis')
                fields = {
                    'name': name, 'pid': str(row.pid).rjust(7), 'cpu': percent(row.cpu).rjust(8),
                    'ram': memory(row.rss).rjust(12), 'threads': 'n/a' if row.threads is None else str(row.threads),
                    'time': 'n/a' if row.cpu_time is None else f'{row.cpu_time:.1f} s',
                }
                table.add_row(*(fields[column] for column in columns), key=key)
                if key == selected:
                    table.move_cursor(row=index, animate=False)
        status = self.query_one('#matches', Static)
        status.display = self.last is not None and (not self.rows or bool(self.query_one('#search', Input).value))
        if status.display:
            if self.rows:
                hint = 'Invio Mostra · Esc Annulla' if isinstance(self.focused, Input) else '/ Modifica · Esc Cancella'
                status.update(f'{len(self.rows)}/{len(self.last.processes)} processi · {hint}')
            elif self.last.processes:
                status.update('Nessun risultato. Modifica la ricerca o premi Esc.')
            else:
                status.update('Nessun processo visibile. Controlla i permessi.')
        if bool(self.rows) != had_rows:
            self.screen_stack[0].refresh_bindings()

    @on(Input.Changed, '#search')
    def filter_rows(self) -> None:
        self.render_rows()

    @on(Input.Submitted, '#search')
    def focus_rows(self) -> None:
        self.search_origin = None
        self.query_one(DataTable).focus()
        self.render_rows()

    @on(DataTable.RowSelected)
    def open_process(self, event: DataTable.RowSelected) -> None:
        row = self.rows.get(event.row_key.value)
        if row is not None:
            self.push_screen(ProcessDetail(row))

    def action_sort(self) -> None:
        self.order = {'cpu': 'ram', 'ram': 'name', 'name': 'cpu'}[self.order]
        self.render_summary()
        self.render_rows()

    @on(events.DescendantFocus, '#search')
    def remember_search(self) -> None:
        field = self.query_one('#search', Input)
        self.search_origin = (field.value, self.selected_identity(), self.query_one(DataTable).scroll_y)

    @on(events.DescendantBlur, '#search')
    def end_search(self) -> None:
        self.search_origin = None

    def action_search(self) -> None:
        self.query_one('#search', Input).focus()

    def action_details(self) -> None:
        selected = self.selected_identity()
        if selected is not None and selected in self.rows:
            self.push_screen(ProcessDetail(self.rows[selected]))

    def action_pause(self) -> None:
        self.paused = not self.paused
        self.generation += 1
        if not self.paused:
            if not self.sampling:
                self.collector.reset()
            self.poll()
        self.render_summary()
        self.screen_stack[0].refresh_bindings()
