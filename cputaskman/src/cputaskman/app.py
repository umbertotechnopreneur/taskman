"""Textual process monitor, following the RAM TaskMan dashboard and detail flow."""
from __future__ import annotations

from collections import deque

import psutil
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Input, Sparkline, Static, TabbedContent, TabPane

from .collector import Collector, inspect_process
from .models import Inspection, Process, Sample
from .presentation import literal, memory, percent, ranked


def sequence_text(values) -> Text:
    if values is None:
        return Text('n/a')
    text = '\n'.join(literal(value) for value in values)
    return Text(text or 'Nessuna voce rilevata.')


class ProcessDetail(ModalScreen[None]):
    BINDINGS = [Binding('escape', 'dismiss', 'Chiudi'), Binding('r', 'reload', 'Aggiorna')]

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
        yield Footer()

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
            detail = Inspection(notices=('Lettura dei dettagli non riuscita.',))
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


class CpuTaskManager(App[None]):
    TITLE = 'CPU taskman'
    CSS_PATH = 'app.tcss'
    BINDINGS = [
        Binding('s', 'sort', 'Ordina'), Binding('slash', 'search', 'Cerca'),
        Binding('space', 'pause', 'Pausa'), Binding('q', 'quit', 'Esci'),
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

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static('Primo campione…', id='system', markup=False)
        yield Sparkline([], id='history')
        yield Input(placeholder='Cerca un processo o PID', id='search')
        yield DataTable(id='procs', cursor_type='row', zebra_stripes=True)
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns('PID', 'Processo', 'CPU %', 'RAM', 'Thread', 'Tempo CPU')
        table.focus()
        self.set_interval(self.interval, self.poll)
        self.poll()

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
        order = {'cpu': 'CPU', 'ram': 'RAM', 'name': 'nome'}[self.order]
        self.query_one('#system', Static).update(
            f'CPU {percent(sample.cpu)} · {cores} CPU logiche · {len(sample.processes)} processi'
            f' · campione {sample.sample_ms:.0f} ms · ordine {order}{paused}')

    def render_rows(self) -> None:
        table = self.query_one(DataTable)
        selected = None
        if table.row_count and table.is_valid_coordinate(table.cursor_coordinate):
            selected = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        self.rows.clear()
        table.clear()
        if self.last is None:
            return
        query = self.query_one('#search', Input).value
        for index, row in enumerate(ranked(self.last.processes, self.order, query)):
            key = f'{row.pid}:{row.started}'
            self.rows[key] = row
            threads = 'n/a' if row.threads is None else str(row.threads)
            cpu_time = 'n/a' if row.cpu_time is None else f'{row.cpu_time:.1f} s'
            name_width = max(16, min(38, self.size.width - 57))
            table.add_row(str(row.pid), Text(literal(row.name)[:name_width]), percent(row.cpu),
                          memory(row.rss), threads, cpu_time, key=key)
            if key == selected:
                table.move_cursor(row=index, animate=False)

    @on(Input.Changed, '#search')
    def filter_rows(self) -> None:
        self.render_rows()

    @on(Input.Submitted, '#search')
    def focus_rows(self) -> None:
        self.query_one(DataTable).focus()

    @on(DataTable.RowSelected)
    def open_process(self, event: DataTable.RowSelected) -> None:
        row = self.rows.get(event.row_key.value)
        if row is not None:
            self.push_screen(ProcessDetail(row))

    def action_sort(self) -> None:
        self.order = {'cpu': 'ram', 'ram': 'name', 'name': 'cpu'}[self.order]
        self.render_summary()
        self.render_rows()

    def action_search(self) -> None:
        self.query_one('#search', Input).focus()

    def action_pause(self) -> None:
        self.paused = not self.paused
        self.generation += 1
        if not self.paused:
            if not self.sampling:
                self.collector.reset()
            self.poll()
        self.render_summary()
