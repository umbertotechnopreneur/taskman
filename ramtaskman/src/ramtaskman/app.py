"""Textual layout adapted from Scott Hanselman's gputaskman (MIT)."""
from __future__ import annotations

import asyncio
import os
import webbrowser
from collections import deque
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from rich.cells import cell_len
from rich.console import Group
from rich.table import Table
from rich.text import Text
from textual import events, on, work
from textual.app import App, ComposeResult
from textual.binding import ActiveBinding, Binding
from textual.containers import Center, Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, DataTable, Footer, Input, Markdown, Rule, Select, Static
from textual.worker import get_current_worker

from . import __version__, about
from .collector import Collector
from .cli_theme import BrandMark, FramedHeading, ThemeScreen, register_palettes
from .commands import Command, Commands, TerminalControls
from . import support_diagnostics
from .error_reporting import report_async
from .valuation import RamPrice, value_text
from .models import ApplicationMemory, ProcessMemory, Snapshot, SystemMemory
from .filters import RowFilter, owner_options
from .dashboard_table import MEMORY_SORTS, MemoryRow, TableColumn, rank_rows, row_metric, table_cells
from .detail import breakdown_summary, detail_content
from .report import size
from .ram_bar import SystemRamBar
from .application_bar import application_uss_bar
from .region_screen import RegionScreen
from .widgets import spark
from .i18n import LANGUAGES, load_help, translate
from .localized_screen import APPEARANCE_BINDINGS, LocalizedModalScreen, LocalizedScreen
from .messages import error_text, localize, message


def welcome_marker() -> Path | None:
    """Locate the per-user marker for acknowledgement of the first-run guide."""
    try:
        if os.name == 'nt':
            local = os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local'
            return Path(local) / 'VibeWare' / support_diagnostics.APP_ID / 'welcome-seen'
        state = Path(os.environ.get('XDG_STATE_HOME', ''))
        if not state.is_absolute():
            state = Path.home() / '.local' / 'state'
        return state / 'ramtaskman' / 'welcome-seen'
    except RuntimeError:
        # Python may be unable to resolve the current user's home directory.
        return None


class WelcomeScreen(LocalizedModalScreen):
    AUTO_FOCUS = '#welcome-close'
    BINDINGS = [Binding('enter,escape', 'close', 'Close', show=False), *APPEARANCE_BINDINGS]
    DEFAULT_CSS = """
    WelcomeScreen { align: center middle; }
    WelcomeScreen > Vertical {
        width: 74;
        max-width: 94%;
        height: auto;
        max-height: 92%;
        border: round $accent;
        background: $surface;
        padding: 1 2;
    }
    WelcomeScreen #welcome-title { color: $accent; text-style: bold; }
    WelcomeScreen VerticalScroll { height: auto; max-height: 14; margin: 1 0; }
    WelcomeScreen #welcome-close { width: auto; }
    """

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        shortcuts = Table.grid(expand=True, padding=(0, 1))
        shortcuts.add_column(style='bold', no_wrap=True)
        shortcuts.add_column(ratio=1)
        shortcuts.add_row(Text('[m]'), Text(tr('welcome_views')))
        shortcuts.add_row(Text(f'[{tr("welcome_enter")}]'), Text(tr('welcome_drilldown')))
        shortcuts.add_row(Text('[/]'), Text(tr('welcome_search')))
        shortcuts.add_row(Text('[b → c]'), Text(tr('welcome_compare')))
        with Vertical():
            yield Static(tr('welcome_title'), id='welcome-title', markup=False)
            with VerticalScroll():
                yield Static(shortcuts, id='welcome-shortcuts', markup=False)
            yield Button(tr('footer_close'), variant='primary', id='welcome-close')

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.action_close()

    def action_close(self) -> None:
        self.dismiss()


class HelpScreen(LocalizedModalScreen):
    BINDINGS = [Binding('escape,q,question_mark', 'app.pop_screen', 'Close'), *APPEARANCE_BINDINGS]
    DEFAULT_CSS = """
    HelpScreen { align: center middle; }
    HelpScreen > VerticalScroll { width: 96; max-width: 95%; height: 90%; border: round $accent; background: $surface; padding: 0 1; }
    """

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        shortcuts = Table.grid(expand=True, padding=(0, 1))
        shortcuts.add_column(style='bold', no_wrap=True)
        shortcuts.add_column(ratio=1)
        navigation = 'footer_view_regions' if self.app.process_view else 'footer_view_processes'
        for key, description in (
            (tr('welcome_enter'), navigation), ('Esc', 'footer_back'), ('/', 'footer_search'),
            ('p', 'footer_resume' if self.app.paused else 'footer_pause'),
            ('m', 'footer_diagnostics' if self.app.monitoring else 'footer_compact'),
            ('s', 'footer_sort'), ('f', 'footer_filter'), ('d', 'footer_detail'),
            ('g', 'footer_apps_pids'), ('U', 'footer_all_top'), ('c', 'footer_chart'),
            ('l', 'footer_memory_bars_' + self.app.next_memory_bars), ('A', 'about_title'),
            ('Ctrl+K', 'footer_palette'), ('F1', 'footer_help'),
            ('T / F2', 'theme_title'), ('q', 'footer_quit'),
        ):
            shortcuts.add_row(Text(f'[{key}]'), Text(tr(description)))
        with VerticalScroll():
            yield FramedHeading(tr('help_shortcuts'))
            yield Static(shortcuts, markup=False)
            yield Markdown(load_help(self.app.language))


class AboutScreen(LocalizedModalScreen):
    AUTO_FOCUS = '#about-body'
    BINDINGS = [
        Binding('escape,q,a', 'app.pop_screen', 'Close', priority=True),
        Binding('enter', 'app.pop_screen', 'Close', show=False),
        Binding('m', "open_link('manifesto')", show=False),
        Binding('g', "open_link('source')", show=False),
        Binding('u', "open_link('website')", show=False),
        Binding('v', 'copy_version', 'Copy version', show=False),
        Binding('l', "support('preview')", show=False),
        Binding('s', "support('save')", show=False),
        Binding('e', "support('draft')", show=False),
        Binding('t,f2', 'app.themes', 'Themes', show=False),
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
    AboutScreen Button { width: auto; margin: 0 1; }
    AboutScreen Center { height: auto; }
    AboutScreen .hidden { display: none; }
    AboutScreen #support-status { text-align: left; }
    """
    LINKS = about.LINKS

    def __init__(self) -> None:
        super().__init__()
        self._snapshot: support_diagnostics.Preview | None = None
        self._archive: Path | None = None

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with Vertical():
            yield FramedHeading(tr('about_title'))
            with VerticalScroll(id='about-body'):
                yield BrandMark('RAM TaskMan', product=True, centered=True)
                yield Static(Text(about.IDENTITY, style='bold'), id='version', classes='about-line')
                yield Static('[V] ' + tr('about_copy'), classes='about-keys', markup=False)
                yield Static(tr('about_purpose'), classes='about-line', markup=False)
                yield Static(about.AUTHOR, classes='about-line', markup=False)
                yield Static('[U] umbertogiacobbi.biz', classes='about-keys', markup=False)
                yield Static(tr('about_family') + '    [M] ' + tr('about_manifesto'),
                             classes='about-keys', markup=False)
                yield Static('[G] ' + tr('about_source'), classes='about-keys', markup=False)
                yield Static(about.TECHNOLOGY, classes='about-line about-muted')
                yield Static(tr('about_provenance'), classes='about-line about-muted', markup=False)
                if os.name == 'nt':
                    with Center():
                        yield Button('L · ' + tr('support_preview'), id='preview', compact=True)
                    yield Static('', id='support-status', classes='hidden', markup=False)
                    with Center():
                        yield Button('S · ' + tr('support_save'), id='save', classes='hidden', compact=True)
                        yield Button('E · ' + tr('support_email'), id='draft', classes='hidden', compact=True)
            yield Rule(id='about-rule')
            yield Static('[Esc] ' + tr('footer_close'), id='about-close', markup=False)

    def on_resize(self) -> None:
        if self.is_mounted:
            mark = self.query_one(BrandMark)
            mark.display = self.size.width >= 78 and self.size.height >= 22
            mark.render_brand(self.app.current_theme)

    def action_copy_version(self) -> None:
        # The terminal may silently ignore OSC 52. Always show the plain value too.
        try:
            self.app.copy_to_clipboard(__version__)
        except OSError:
            self.notify(self.app.tr('about_copy') + ' · ' + __version__, severity='warning')
        else:
            self.notify(about.IDENTITY)

    def action_open_link(self, name: str) -> None:
        try:
            if webbrowser.open(self.LINKS[name]):
                return
        except (OSError, webbrowser.Error):
            pass
        self.notify(self.LINKS[name], severity='warning')

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        await self.action_support(event.button.id)

    async def action_support(self, step: str) -> None:
        if os.name != 'nt' or not self.query_one('#' + step, Button).display:
            return
        tr = self.app.tr
        status = self.query_one('#support-status', Static)
        save = self.query_one('#save', Button)
        draft = self.query_one('#draft', Button)
        try:
            if step == 'preview':
                self._archive = None
                self._snapshot = None
                save.display = draft.display = False
                status.display = True
                self._snapshot = await asyncio.to_thread(support_diagnostics.preview)
                save.display = bool(self._snapshot.count)
                summary = tr('support_fields', count=self._snapshot.count)
                if self._snapshot.count:
                    summary += '\n\n' + tr('support_sample') + '\n' + self._snapshot.sample()
                status.update(summary)
            elif step == 'save' and self._snapshot is not None:
                status.update(tr('support_preparing'))
                self._archive = await asyncio.to_thread(support_diagnostics.create_archive, self._snapshot)
                self._snapshot = None
                save.display = False
                draft.display = True
                status.update(tr('support_saved', path=str(self._archive)) + '\n' + support_diagnostics.SUPPORT)
            elif step == 'draft' and self._archive is not None:
                result = await asyncio.to_thread(support_diagnostics.open_email_draft, self._archive)
                status.update(tr(result, path=str(self._archive)))
        except (OSError, KeyError):
            key = 'support_no_mail' if self._archive else 'support_failed'
            status.update(tr(key, path=str(self._archive or '')))
        body = self.query_one('#about-body', VerticalScroll)
        self.call_after_refresh(body.scroll_end, animate=False)


class MemoryDetailScreen(LocalizedModalScreen):
    BINDINGS = [Binding('escape,d,q', 'app.pop_screen', 'Close'), *APPEARANCE_BINDINGS]
    DEFAULT_CSS = """
    MemoryDetailScreen { align: center middle; }
    MemoryDetailScreen > VerticalScroll { width: 140; max-width: 95%; height: 85%; border: round $secondary; background: $surface; padding: 1 2; }
    """

    def __init__(self, row: ApplicationMemory | ProcessMemory, platform: str, language: str = 'it') -> None:
        super().__init__()
        self.content = detail_content(row, platform, language)

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Static(self.content)


class DashboardScreen(LocalizedScreen):
    BINDINGS = [Binding('l', 'app.cycle_memory_bars', 'Memory bars')]

    @property
    def active_bindings(self) -> dict[str, ActiveBinding]:
        app = self.app
        bindings = super().active_bindings
        focused = self.focused
        in_filters = focused is not None and any(widget.id == 'filters' for widget in focused.ancestors)
        if in_filters:
            priorities = ('submit', 'back', 'help', 'commands', 'themes')
        else:
            priorities = []
            if isinstance(focused, DataTable) and app.selected_key is not None:
                priorities.append('select_cursor')
            if app.process_view or app.filters_open:
                priorities.append('back')
            priorities.extend(('help', 'quit', 'commands', 'pause'))
            if not app.monitoring:
                priorities.append('cycle_memory_bars')
            priorities += ['about', 'themes', 'search', 'toggle_monitoring']
            if not app.monitoring:
                priorities.append('cycle_chart')
            priorities += ['cycle_sort', 'filters', 'detail', 'toggle_group', 'toggle_all']
        labels = {
            'select_cursor': 'footer_view_regions' if app.process_view else 'footer_view_processes',
            'submit': 'footer_view_results',
            'back': ('cancel' if in_filters and app._search_origin is not None else
                     'footer_clear_filters' if in_filters or not app.process_view else 'footer_apps'),
            'toggle_monitoring': 'footer_compact' if not app.monitoring else 'footer_diagnostics',
            'cycle_memory_bars': f'footer_memory_bars_{app.next_memory_bars}',
            'pause': 'footer_resume' if app.paused else 'footer_pause',
            'themes': 'theme_title',
        }
        by_action = {}
        for key, active in bindings.items():
            action = active.binding.action.rsplit('.', 1)[-1]
            description = app.tr(labels[action]) if action in labels else active.binding.description
            binding = replace(active.binding, show=False, description=description)
            bindings[key] = active._replace(binding=binding)
            by_action.setdefault(action, key)
        if in_filters:
            by_action.update((action, key) for action, key in (('help', 'f1'), ('themes', 'f2'))
                             if key in bindings)

        if 'q' in bindings:
            by_action['quit'] = 'q'
        visible = {}
        remaining = self.size.width
        for action in priorities:
            key = by_action.get(action)
            if key is None:
                continue
            active = bindings[key]
            binding = active.binding
            # A compact Textual Footer adds one space before the label and one after it.
            width = cell_len(app.get_key_display(binding)) + cell_len(binding.description) + 2
            if width <= remaining:
                visible[key] = active._replace(binding=replace(binding, show=True))
                remaining -= width
        return {**visible, **{key: active for key, active in bindings.items() if key not in visible}}


class RamTaskManager(TerminalControls, App):
    TITLE = 'ramtaskman'
    CSS_PATH = 'app.tcss'
    BINDINGS = [
        Binding('f1', 'help', 'Help', key_display='F1'), Binding('question_mark', 'help', 'Help', show=False),
        Binding('slash', 'search', 'Search'),
        Binding('ctrl+k', 'commands', 'Commands', key_display='Ctrl+K', priority=True),
        Binding('m', 'toggle_monitoring', 'Diagnostics'),
        Binding('escape', 'back', 'Back', show=False),
        Binding('p', 'pause', 'Pause', key_display='P'), Binding('q', 'quit', 'Quit', key_display='Q'),
        Binding('a', 'about', 'About', key_display='A'), Binding('t', 'themes', 'Themes', key_display='T'),
        Binding('f2', 'themes', 'Themes', key_display='F2', show=False),
        Binding('s', 'cycle_sort', 'Sort'),
        Binding('c', 'cycle_chart', 'Chart'), Binding('u', 'toggle_all', 'All/Top'),
        Binding('g', 'toggle_group', 'Apps/PIDs'), Binding('f', 'filters', 'Filter'),
        Binding('d', 'detail', 'Detail'), Binding('r', 'regions', 'Regions'),
    ]
    SORTS = (*MEMORY_SORTS, 'name')
    MEMORY_BAR_MODES = ('system', 'apps', 'hidden')
    CHART_COLORS = {
        'RAM': '#60a5fa', 'PSS visible': '#4ade80', 'USS visible': '#a78bfa',
        'Swap': '#fb923c', 'Cache': '#22d3ee', 'PSI some': '#ef4444',
    }
    CHARTS = tuple(CHART_COLORS)

    def __init__(self, collector: Collector | None = None, interval: float = 2.0,
                 processes: bool = False, live: bool = True, region_reader=None, *, slim: bool = True,
                 language: str = 'it', ram_price: RamPrice | None = None,
                 welcome_path: Path | None = None) -> None:
        super().__init__()
        self.ram_price = ram_price
        if language not in LANGUAGES:
            raise ValueError(translate('it', 'invalid_language', code=language))
        self.language = language
        self.collector = collector
        self.interval = interval
        self.live = live
        self.region_reader = region_reader
        self._welcome_path = welcome_path
        self.process_view = processes
        self.app_filter: str | None = None
        self.snap: Snapshot | None = None
        self._applications: list[ApplicationMemory] = []
        self._application_name = ''
        self.sort_idx = 0
        self._default_sort_set = False
        self.chart_idx = -1
        self.paused = False
        self.show_all = False
        self.monitoring = slim
        self.memory_bars = self.MEMORY_BAR_MODES[0]
        self.selected_key: str | None = None
        self._search_origin: tuple[str, str | None, bool, float] | None = None
        self.rows: dict[str, MemoryRow] = {}
        self.histories = {name: deque(maxlen=60) for name in self.CHARTS}
        self.row_filter = RowFilter()
        self.filters_open = False
        self._owner_options: list[tuple[str, str]] = []
        self._memory_options: tuple[str, ...] = ('all', 'swap', 'partial')
        self._updating_filters = False
        self._row_generation = 0
        self._columns: tuple[TableColumn, ...] = ()
        self._cells: dict[str, tuple[str | Text, ...]] = {}

    def action_about(self) -> None:
        self.push_screen(AboutScreen())

    def action_themes(self) -> None:
        self.push_screen(ThemeScreen(self.default_theme))

    def tr(self, key: str, **values: object) -> str:
        return translate(self.language, key, **values)

    def get_default_screen(self) -> DashboardScreen:
        return DashboardScreen(id='_default')

    def compose(self) -> ComposeResult:
        yield BrandMark('RAM TaskMan', id='brand', product=True, credit=self.tr('about_by'))
        yield Static('', id='coverage', markup=False)
        with VerticalScroll(id='dashboard'):
            yield Static(self.tr('sampling_ram'), id='device')
            yield Static(self.tr('sampling_system'), id='system')
            with Vertical(id='history'):
                with Horizontal(id='chart-controls'):
                    yield Static(self.tr('charts'), id='chart-label')
                    yield Select([(self.tr('all_charts'), -1), *((self.chart_label(n), i) for i, n in enumerate(self.CHARTS))],
                                 value=-1, allow_blank=False, compact=True, id='chart-mode')
                    yield Static(self.tr('chart_hint'), id='chart-hint')
                yield Static(id='charts')
                yield Static(id='chart-note')
        with Vertical(id='filters'):
            yield Input(placeholder=self.tr('search'), id='search')
            with Horizontal(id='filter-controls'):
                yield Select([(self.tr('all_users'), 'all')], value='all', allow_blank=False,
                             compact=True, id='user-filter')
                yield Select([(self.tr('all_memory'), 'all'), (self.tr('with_swap'), 'swap'),
                              (self.tr('partial_data'), 'partial')], value='all', allow_blank=False,
                             compact=True, id='memory-filter')
                yield Button(self.tr('reset'), id='reset-filters', compact=True)
            yield Static(id='filter-status')
        yield Static(self.tr('processes' if self.process_view else 'applications'), id='scope', markup=False)
        yield DataTable(id='procs', cursor_type='row', zebra_stripes=True)
        yield Static('', id='inspector')
        yield Footer(compact=True, show_command_palette=False)

    def on_mount(self) -> None:
        self.default_theme = register_palettes(self)
        self.init_preferences()
        table = self.query_one('#procs', DataTable)
        table.focus()
        self._refresh_layout()
        marker = self._welcome_path
        try:
            show_welcome = marker is not None and not marker.is_file()
        except OSError:
            show_welcome = False
        if show_welcome:
            self.push_screen(WelcomeScreen(), self._finish_welcome)
        if self.live:
            self.poll()

    def _finish_welcome(self, _result: None) -> None:
        marker = self._welcome_path
        if marker is not None:
            try:
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.open('xb').close()
            except OSError:
                # Concurrent acknowledgement or unavailable local state is harmless.
                pass

    @work(thread=True, exclusive=True)
    def poll(self) -> None:
        worker = get_current_worker()
        collector = self.collector or Collector()
        support_diagnostics.record('Memory monitor started.')
        last_error_type = None
        while not worker.is_cancelled:
            if not self.paused:
                try:
                    snap = (collector.sample(cancelled=lambda: worker.is_cancelled)
                            if isinstance(collector, Collector) else collector.sample())
                except Exception as error:
                    # A collector failure must clear stale values, not kill the
                    # worker: the next sampling cycle may recover on its own.
                    if not worker.is_cancelled:
                        error_type = type(error).__name__
                        if error_type != last_error_type:
                            support_diagnostics.record('Memory sampling failed.', error_type)
                            report_async(__version__, 'sampling.failed', error)
                            last_error_type = error_type
                        reason = message('error_with_type', type=type(error).__name__, reason=error_text(error))
                        self.call_from_thread(self.show_error, reason)
                else:
                    if not worker.is_cancelled:
                        if last_error_type is not None:
                            support_diagnostics.record('Memory sampling recovered.')
                            last_error_type = None
                        self.call_from_thread(self.apply, snap)
            worker.cancelled_event.wait(self.interval)

    def show_error(self, reason: str) -> None:
        self.snap = None
        self._applications = []
        self._refresh_region_memory_context()
        self.rows.clear()
        self._cells.clear()
        self.selected_key = None
        self.query_one('#procs', DataTable).clear()
        self._row_generation += 1
        if isinstance(self.collector, Collector) and self.collector.selected_priority:
            self.collector.set_priority(None)
        self.query_one('#scope', Static).update(self.tr('processes' if self.process_view else 'applications'))
        inspector = self.query_one('#inspector', Static)
        inspector.border_title = self.tr('inspector')
        for history in self.histories.values():
            history.append(None)
        error = self.tr('sample_error', reason=localize(reason, self.language)) + ' ' + self.tr('sample_retry')
        self.query_one('#coverage', Static).update(Text(error, style='yellow'))
        for widget in ('device', 'system', 'charts', 'inspector', 'filter-status'):
            self.query_one(f'#{widget}', Static).update(Text(error, style='yellow'))
        self.screen_stack[0].refresh_bindings()

    def apply(self, snap: Snapshot) -> None:
        if self.paused:
            return
        self.snap = snap
        self._applications = snap.applications
        self._refresh_region_memory_context()
        self.update_owner_options()
        self.update_memory_options()
        if not self._default_sort_set or self.SORTS[self.sort_idx] in snap.unsupported:
            self.sort_idx = self.SORTS.index(self.supported_sorts()[0])
            self._default_sort_set = True
        m = snap.system
        def pct(value: int | None, total: int | None) -> float | None:
            return 100 * value / total if value is not None and total else None
        values = (pct(m.used, m.total), pct(snap.visible_sum('pss'), m.total),
                  pct(snap.visible_sum('uss'), m.total), pct(m.swap_used, m.swap_total),
                  pct(m.cache, m.total), m.pressure_percent)
        for name, value in zip(self.CHARTS, values):
            self.histories[name].append(value)
        self.render_dashboard()
        self.render_table()

    def _refresh_region_memory_context(self) -> None:
        """Update open region screens immediately when the system sample changes."""
        for screen in self.screen_stack:
            if isinstance(screen, RegionScreen) and screen.is_mounted:
                screen.render_memory_context()

    def _platform_details(self, memory: SystemMemory) -> list[Text]:
        """Render overlapping OS counters separately from the RAM partition."""
        lines: list[Text] = []
        linux = memory.linux_details
        if linux is not None:
            lines.append(Text(self.tr('linux_cache_slab', cache=size(memory.cache), slab=size(memory.slab)), style='cyan'))
            lines.append(Text(self.tr('linux_commit', total=size(linux.commit_total), limit=size(linux.commit_limit)), style='magenta'))
            lines.append(Text(self.tr('linux_commit_note'), style='grey70'))

            # Missing optional counters are explicit; they never become zero.
            counters = (('Committed_AS', linux.commit_total), ('CommitLimit', linux.commit_limit),
                        ('cache', memory.cache), ('Slab', memory.slab))
            missing = [name for name, value in counters if value is None]
            if missing:
                lines.append(Text(self.tr('meminfo_missing', fields=', '.join(missing)), style='yellow'))

        windows = memory.windows_details
        if windows is not None:
            lines.append(Text(self.tr('windows_cache_pool', cache=size(windows.system_cache),
                                      paged=size(windows.kernel_paged), nonpaged=size(windows.kernel_nonpaged)), style='cyan'))
            lines.append(Text(self.tr('windows_commit', total=size(windows.commit_total),
                                      limit=size(windows.commit_limit), peak=size(windows.commit_peak)), style='magenta'))
            lines.append(Text(self.tr('windows_memory_note'), style='grey70'))
            if windows.reason:
                lines.append(Text(localize(windows.reason, self.language), style='yellow'))
        return lines

    def render_dashboard(self) -> None:
        if self.snap is None:
            return
        snapshot = self.snap
        memory = snapshot.system
        panel = self.query_one('#device', Static)
        system = self.query_one('#system', Static)
        when = datetime.fromtimestamp(snapshot.taken).strftime('%H:%M:%S')
        stamp = self.tr('dashboard_sample', time=when)
        if self.paused:
            stamp += ' · ' + self.tr('paused')

        metric = self.primary_metric()
        measured = snapshot.coverage(metric)
        coverage = self.tr('dashboard_coverage', metric=metric.upper(), measured=measured,
                           total=len(snapshot.processes)) + ' · ' + stamp
        if not snapshot.enumeration_complete:
            coverage += ' · ' + self.tr('identity_incomplete')
        partial = not snapshot.enumeration_complete or measured < len(snapshot.processes)
        coverage_text = Text(coverage, style='yellow' if partial else '')
        self.query_one('#coverage', Static).update(coverage_text)
        if self.monitoring:
            summary = self.tr('dashboard_ram', used=size(memory.used), total=size(memory.total),
                              available=size(memory.available))
            bar = SystemRamBar(memory, self.language, show_segments=False)
            panel.update(Group(Text(summary, style='bold'), bar))
            system.update(coverage_text)
            self.render_charts()
            return

        totals = (f'{self.tr("system_ram")} · {self.tr("total")} {size(memory.total)} · '
                  f'{self.tr("net_used")} {size(memory.used)} · {self.tr("available")} {size(memory.available)}')
        content = [Text(totals, style='bold')]
        if self.memory_bars == 'system':
            content.extend(self._render_system_bar(memory, snapshot.platform))
        elif self.memory_bars == 'apps':
            apps_bar = application_uss_bar(snapshot, self.language, applications=self._applications)
            content.extend((apps_bar.heading(), apps_bar, apps_bar.legend(),
                            Text(self.tr('uss_app_note'), style='grey70')))
        content.extend(self._platform_details(memory))
        content.append(Text(f'{self.tr("pss_visible")} {size(snapshot.visible_sum("pss"))}  '
                            f'{self.tr("uss_visible")} {size(snapshot.visible_sum("uss"))}  '
                            f'Swap {size(memory.swap_used)} / {size(memory.swap_total)}'))

        panel_title = self.tr('full')
        if self.paused:
            panel_title += ' · ' + self.tr('paused')
        panel.border_title = panel_title
        panel.update(Group(*content))

        system.border_title = self.tr('system')
        cpu = 'n/a' if memory.cpu_percent is None else f'{memory.cpu_percent:.0f}%'
        pressure = 'n/a' if memory.pressure_percent is None else f'{memory.pressure_percent:.2f}%'
        status = Text(f'CPU {cpu}   {self.tr("pressure")} {pressure} · {stamp}\n')
        status.append(f'{self.tr("readings")} PSS {snapshot.measured}/{len(snapshot.processes)} · '
                      f'USS {snapshot.coverage("uss")}/{len(snapshot.processes)} · '
                      f'{len(self._applications)} {self.tr("groups")} · '
                      f'{self.tr("skipped")} {snapshot.skipped} · {self.tr("scan")} {snapshot.sample_ms:.0f} ms\n')
        if not snapshot.enumeration_complete or any(snapshot.coverage(name) < len(snapshot.processes)
                for name in ('pss', 'uss') if name not in snapshot.unsupported):
            status.append(self.tr('partial'), style='yellow')
        if snapshot.measurement_attempted is not None:
            identity = self.tr('identity_complete' if snapshot.enumeration_complete else 'identity_incomplete')
            status.append('\n' + self.tr('budget_status', attempted=snapshot.measurement_attempted,
                                        deferred=snapshot.measurement_deferred, identity=identity), style='yellow')
        elif not snapshot.enumeration_complete:
            status.append('\n' + self.tr('identity_incomplete_note'), style='yellow')
        if snapshot.unsupported:
            status.append('\n' + self.tr('unsupported_process_counters'), style='yellow')
        for note in memory.notes:
            status.append('\n' + localize(note, self.language), style='grey62')
        system.update(status)
        self.render_charts()

    def _render_system_bar(self, memory: SystemMemory, platform: str) -> list[Text | SystemRamBar]:
        bar = SystemRamBar(memory, self.language)
        partition_label = self.tr('os_breakdown' if bar.detailed else 'availability')
        lines = [Text(f'{platform} · {partition_label}', style='bold'), bar]
        if bar.detailed:
            lines.extend((bar.legend(), Text(self.tr('net_explanation'), style='grey70')))
        elif platform != 'windows':
            reason = localize(memory.segments_reason, self.language) if memory.segments_reason else self.tr('os_counters_missing')
            lines.append(Text(self.tr('os_breakdown_missing', reason=reason), style='yellow'))
        return lines

    def chart_label(self, name: str) -> str:
        """Translate display labels while history keys and colors stay stable."""
        keys = {'PSS visible': 'pss_visible', 'USS visible': 'uss_visible', 'Cache': 'chart_cache'}
        return self.tr(keys[name]) if name in keys else name

    def render_charts(self) -> None:
        width = max(1, self.size.width - 6)
        if self.monitoring and self.chart_idx == -1:
            indices = [0]
        else:
            indices = list(range(len(self.CHARTS))) if self.chart_idx == -1 else [self.chart_idx]
        columns = min(len(indices), 3, max(1, (width + 2) // 46))
        cell_width = max(1, (width - 2 * (columns - 1)) // columns)
        grid = Table.grid(padding=(0, 2), pad_edge=False, expand=True)
        for _ in range(columns):
            grid.add_column(width=cell_width, no_wrap=True, overflow='crop')
        cells = []
        for index in indices:
            name = self.CHARTS[index]
            values = self.histories[name]
            current = values[-1] if values else None
            label = 'n/a' if current is None else f'{current:.1f}%'
            cell = Text(self.chart_label(name), style=self.CHART_COLORS[name])
            label_width = min(28, max(13, cell_width - 19))
            cell.truncate(label_width, overflow='ellipsis', pad=True)
            cell.append(f'{label:>8} ', style='bold')
            cell.append(spark(values, max(1, cell_width - label_width - 9), 100))
            cells.append(cell)
        for start in range(0, len(cells), columns):
            grid.add_row(*cells[start:start + columns])
        self.query_one('#charts', Static).update(grid)
        self.query_one('#chart-note', Static).update(
            self.tr('chart_note', interval=f'{self.interval:g}'))

    def supported_sorts(self) -> tuple[str, ...]:
        unsupported = self.snap.unsupported if self.snap else {}
        return tuple(name for name in self.SORTS if name not in unsupported)

    def primary_metric(self) -> str:
        metric = self.SORTS[self.sort_idx]
        return self.supported_sorts()[0] if metric == 'name' else metric

    def table_columns(self, primary: str, sort: str) -> tuple[TableColumn, ...]:
        name = self.tr('process' if self.process_view else 'application')
        name += ' ↑' if sort == 'name' else ''
        primary_label = self.tr('ram_' + primary) if primary in ('pss', 'uss') else primary.upper()
        primary_label += ' ↓' if sort == primary else ''
        count_label = 'PID' if self.process_view else self.tr('processes')
        count_width = max(8, cell_len(count_label))
        metric_width = max(12, cell_len(primary_label))
        price_label = self.tr('ram_monthly' if self.ram_price.months else 'ram_value') if self.ram_price else ''
        price_width = max(12, cell_len(price_label)) if price_label else 0
        room = self.size.width - metric_width - count_width - 9
        show_price = bool(price_width)
        name_width = max(8, min(30, room - (price_width + 2 if show_price else 0)))
        columns = [('app', name, name_width), (primary, primary_label, metric_width),
                   ('pid', count_label, count_width)]
        if show_price:
            columns.append(('ram_value', price_label, None))
        if not self.monitoring and self.size.width >= 96:
            columns.append(('user', self.tr('user'), None))
            columns.extend((key, key.upper(), None) for key in self.supported_sorts()[:-1] if key != primary)
            if 'pss' in self.supported_sorts():
                columns.append(('pss_pct', 'PSS%', None))
            columns.extend((('readings', self.tr('readings_col'), None), ('inside', self.tr('inside'), None)))
        return tuple(columns)

    def render_table(self) -> None:
        if not self.snap:
            return
        candidates: Sequence[MemoryRow] = self._applications
        if self.process_view:
            candidates = ([p for a in self._applications if a.key == self.app_filter for p in a.processes]
                          if self.app_filter else self.snap.processes)
        metric = self.SORTS[self.sort_idx]
        ranked = rank_rows(candidates, self.snap.unsupported, self.row_filter,
                           metric=metric, show_all=self.show_all)
        rows = ranked.rows
        total, matching, ranking_missing = ranked.total, ranked.matching, ranked.ranking_missing
        previous_keys = tuple(self.rows)
        self.rows = {r.key: r for r in rows}
        selected = self.selected_key
        table = self.query_one('#procs', DataTable)
        sort = 'name' if ranking_missing else metric
        columns = self.table_columns(self.primary_metric(), sort)
        metrics = self.supported_sorts()[:-1]
        cells = {
            key: table_cells(row, columns, self.snap, supported_metrics=metrics,
                             ram_price=self.ram_price, language=self.language)
            for key, row in self.rows.items()
        }
        if columns != self._columns or tuple(self.rows) != previous_keys:
            columns_changed = columns != self._columns
            table.clear(columns=columns_changed)
            if columns_changed:
                for key, label, width in columns:
                    table.add_column(Text(label), key=key, width=width)
                self._columns = columns
            self._row_generation += 1
            for key, values in cells.items():
                table.add_row(*values, key=f'{self._row_generation}|{key}')
        else:
            for key, values in cells.items():
                for (column, _, width), old, new in zip(columns, self._cells[key], values):
                    if old != new:
                        table.update_cell(f'{self._row_generation}|{key}', column, new, update_width=width is None)
        self._cells = cells
        keys = list(self.rows)
        index = keys.index(selected) if selected in self.rows else 0
        self.selected_key = keys[index] if keys else None
        if keys and table.cursor_row != index:
            table.move_cursor(row=index, animate=False)
        scope = self.tr('processes' if self.process_view else 'applications')
        if self.app_filter:
            scope = self.tr('applications') + ' › ' + self._application_name + ' › ' + scope
        counts = ' · ' + self.tr('dashboard_rows', shown=len(rows), matching=matching)
        if matching != total:
            counts += ' · ' + self.tr('dashboard_total_rows', total=total)
        if len(rows) < matching:
            counts += ' · [U] ' + self.tr('dashboard_show_all')
        scope_text = Text(scope, overflow='ellipsis', no_wrap=True)
        scope_text.truncate(max(8, self.size.width - cell_len(counts) - 2), overflow='ellipsis')
        scope = scope_text.plain + counts
        if ranking_missing:
            scope += '\n' + self.tr('dashboard_process_ranking_missing' if self.process_view else 'dashboard_app_ranking_missing')
        self.query_one('#scope', Static).update(scope)
        status = self.tr('filter_status', shown=len(rows), matching=matching, total=total)
        if self.row_filter.memory == 'swap' and 'swap' in self.snap.unsupported:
            status = self.tr('swap_filter_unsupported')
        self.query_one('#filter-status', Static).update(Text(status))
        self.render_inspector()
        if bool(previous_keys) != bool(keys):
            self.screen_stack[0].refresh_bindings()

    def render_inspector(self) -> None:
        row = self.rows.get(self.selected_key)
        if isinstance(self.collector, Collector) and self.collector.selected_priority:
            self.collector.set_priority((row.pid, row.started_at) if isinstance(row, ProcessMemory) else None)
        panel = self.query_one('#inspector', Static)
        if row is None:
            panel.border_title = self.tr('inspector')
            message = self.tr('no_matches') if self.row_filter.active else self.tr('no_rows')
            panel.update(Text(f'{message}  ·  F1 {self.tr("footer_help")}'))
            return
        grouped = isinstance(row, ApplicationMemory)
        panel.border_title = Text(row.name)
        processes = row.processes if grouped else [row]
        reasons = sorted({localize(p.reason, self.language) for p in processes if p.reason})
        if self.monitoring:
            if reasons:
                panel.update(Text(reasons[0], style='yellow', no_wrap=True, overflow='ellipsis'))
            else:
                available = self.primary_metric()
                panel.update(Text('[d] ' + self.tr('footer_detail') + ' · ' +
                                  self.tr('dashboard_coverage', metric=available.upper(),
                                          measured=sum(getattr(p, available) is not None for p in processes),
                                          total=len(processes)), style='grey70'))
            return
        counters = '  '.join(f'{m.upper()} {size(row_metric(row, m))}' for m in self.SORTS[:-1])
        if self.ram_price:
            basis = 'PSS' if self.snap.platform == 'linux' else 'USS'
            counters += '\n' + self.tr('ram_monthly' if self.ram_price.months else 'ram_value') + ': ' + value_text(row, self.snap, self.ram_price) + ' · ' + basis
            counters += '\n' + self.tr('ram_value_note')
        pids = ', '.join(str(p.pid) for p in processes[:20]) + (' …' if len(processes) > 20 else '')
        panel.update(Group(Text(counters, style='bold'),
                           breakdown_summary(row, self.language),
                           Text(f'PID: {pids} · ' + self.tr('enter_group' if grouped else 'enter_regions')),
                           Text((self.tr('group_' + row.grouping) + ': ' + (row.grouping_id or 'n/a')) if grouped else (self.tr('executable') + ': ' + (row.executable or 'n/a')), style='grey62'),
                           Text(' · '.join(reasons) if reasons else self.tr('source'),
                                style='yellow' if reasons else 'grey62')))

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        generation, _, key = str(event.row_key.value).partition('|')
        if generation != str(self._row_generation):
            return
        if key in self.rows:
            self.selected_key = key
            self.render_inspector()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        generation, _, key = str(event.row_key.value).partition('|')
        if generation != str(self._row_generation):
            return
        row = self.rows.get(key)
        if isinstance(row, ApplicationMemory):
            self.open_processes(row)
        elif isinstance(row, ProcessMemory):
            self.open_regions(row)

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id in ('user-filter', 'memory-filter'):
            self.update_filters_from_controls()
        elif event.select.id == 'chart-mode' and isinstance(event.value, int):
            self.chart_idx = event.value
            self._refresh_layout()
            if self.screen.has_class('tight-diagnostics') and self.chart_idx != -1:
                self.query_one('#dashboard', VerticalScroll).scroll_end(animate=False)

    def on_resize(self) -> None:
        if self.is_mounted:
            self.call_after_refresh(self._refresh_layout)

    def _refresh_layout(self) -> None:
        dashboard = self.screen_stack[0]
        dashboard.query_one('#brand', BrandMark).render_brand(self.current_theme)
        dashboard.set_class(self.monitoring, 'slim')
        constrained = self.size.width < 96 or self.size.height < 30
        dashboard.set_class(constrained and not self.monitoring, 'tight-diagnostics')
        self.query_one('#history').display = not constrained or (not self.monitoring and self.chart_idx != -1)
        self.render_dashboard()
        self.render_table()
        dashboard.refresh_bindings()

    def action_cycle_sort(self) -> None:
        sorts = self.supported_sorts()
        current = sorts.index(self.SORTS[self.sort_idx])
        self.sort_idx = self.SORTS.index(sorts[(current + 1) % len(sorts)])
        self.render_dashboard()
        self.render_table()

    def action_cycle_chart(self) -> None:
        self.query_one('#chart-mode', Select).value = (self.chart_idx + 2) % (len(self.CHARTS) + 1) - 1

    def action_toggle_all(self) -> None:
        self.show_all = not self.show_all
        self.render_table()

    def action_toggle_group(self) -> None:
        self.process_view = not self.process_view
        self.app_filter = None
        self._application_name = ''
        self.selected_key = None
        self.render_table()
        self.screen_stack[0].refresh_bindings()

    def action_back(self) -> None:
        field = self.query_one('#search', Input)
        if self.focused is field and self._search_origin is not None:
            previous, self.selected_key, self.filters_open, scroll = self._search_origin
            self._search_origin = None
            with field.prevent(Input.Changed):
                field.value = previous
            self.query_one('#filters').display = self.filters_open
            self.screen.set_class(self.filters_open, 'filtering')
            self.update_filters_from_controls()
            table = self.query_one('#procs', DataTable)
            table.focus()
            self.call_after_refresh(table.scroll_to, y=scroll, animate=False)
            self.screen_stack[0].refresh_bindings()
            return
        if self.focused is not None and self.query_one('#filters') in self.focused.ancestors:
            self.reset_filters()
            return
        if not self.process_view and self.filters_open:
            self.reset_filters()
            return
        self.process_view = False
        self.selected_key = self.app_filter
        self.app_filter = None
        self._application_name = ''
        self.render_table()
        self.screen_stack[0].refresh_bindings()

    def action_pause(self) -> None:
        self.paused = not self.paused
        self.render_dashboard()
        self.screen_stack[0].refresh_bindings()

    @property
    def next_memory_bars(self) -> str:
        modes = self.MEMORY_BAR_MODES
        return modes[(modes.index(self.memory_bars) + 1) % len(modes)]

    def action_cycle_memory_bars(self) -> None:
        if self.monitoring:
            return
        self.memory_bars = self.next_memory_bars
        self.render_dashboard()
        self.screen_stack[0].refresh_bindings()

    def action_toggle_monitoring(self) -> None:
        self.monitoring = not self.monitoring
        self._refresh_layout()

    def dashboard_commands(self) -> list[Command]:
        actions = [
            ('/', 'footer_search', self.action_search),
            ('F', 'footer_filter', self.action_filters),
            ('P', 'footer_resume' if self.paused else 'footer_pause', self.action_pause),
            ('S', 'footer_sort', self.action_cycle_sort),
            ('G', 'footer_apps_pids', self.action_toggle_group),
            ('U', 'footer_all_top', self.action_toggle_all),
            ('M', 'footer_diagnostics' if self.monitoring else 'footer_compact', self.action_toggle_monitoring),
            ('A', 'about_title', self.action_about),
            ('T', 'theme_title', self.action_themes),
            ('F1', 'footer_help', self.action_help),
        ]
        if self.selected_key is not None:
            destination = 'footer_view_regions' if self.process_view else 'footer_view_processes'
            actions.extend([('Enter', destination, self.action_regions), ('D', 'footer_detail', self.action_detail)])
        if not self.monitoring:
            actions.extend([('L', 'footer_memory_bars_' + self.next_memory_bars, self.action_cycle_memory_bars),
                            ('C', 'footer_chart', self.action_cycle_chart)])
        return [Command(key, self.tr(message), handler) for key, message, handler in actions]

    def action_help(self) -> None:
        if isinstance(self.focused, Input):
            self.push_screen(Commands([
                Command('Enter', self.tr('footer_view_results'), self.query_one('#procs', DataTable).focus),
                Command('Esc', self.tr('cancel'), self.action_back),
                Command('Ctrl+K', self.tr('footer_palette'), self.action_commands),
            ], help_only=True))
            return
        self.push_screen(HelpScreen())

    def action_detail(self) -> None:
        row = self.rows.get(self.selected_key)
        if self.snap is not None and row is not None:
            self.push_screen(MemoryDetailScreen(row, self.snap.platform, self.language))

    def open_regions(self, row: ProcessMemory) -> None:
        if self.snap is not None:
            self.push_screen(RegionScreen(row, self.snap.platform, self.region_reader))

    def open_processes(self, row: ApplicationMemory) -> None:
        self.app_filter = row.key
        self._application_name = row.name
        self.process_view = True
        self.selected_key = None
        self.render_table()
        self.screen_stack[0].refresh_bindings()

    def action_regions(self) -> None:
        row = self.rows.get(self.selected_key)
        if isinstance(row, ApplicationMemory):
            self.open_processes(row)
        elif isinstance(row, ProcessMemory):
            self.open_regions(row)

    def show_filters(self) -> None:
        self.filters_open = True
        self.query_one('#filters').display = True
        self.screen.add_class('filtering')

    @on(events.DescendantFocus, '#search')
    def remember_search(self) -> None:
        if self._search_origin is None:
            field = self.query_one('#search', Input)
            self._search_origin = (field.value, self.selected_key, self.filters_open,
                                   self.query_one('#procs', DataTable).scroll_y)

    @on(events.DescendantBlur, '#search')
    def end_search(self) -> None:
        self._search_origin = None

    def action_search(self) -> None:
        # Capture panel visibility before the shortcut makes the field focusable.
        self.remember_search()
        self.show_filters()
        self.query_one('#search', Input).focus()

    def action_filters(self) -> None:
        self.show_filters()
        self.query_one('#user-filter', Select).focus()

    def update_owner_options(self) -> None:
        if self.snap is None:
            return
        options = owner_options(self.snap.processes)
        options[0] = (self.tr('all_users'), 'all')
        # Keep a selected user in the selector even if their processes have all exited.
        if self.row_filter.owner != 'all' and self.row_filter.owner not in dict((v, k) for k, v in options):
            old_label = next((label for label, value in self._owner_options if value == self.row_filter.owner),
                             self.row_filter.owner)
            options.append((old_label, self.row_filter.owner))
        if options == self._owner_options:
            return
        self._owner_options = options
        self._updating_filters = True
        try:
            selector = self.query_one('#user-filter', Select)
            with selector.prevent(Select.Changed):
                selector.set_options(options)
                selector.value = self.row_filter.owner
        finally:
            self._updating_filters = False

    def update_memory_options(self) -> None:
        options = ('all', 'partial') if 'swap' in self.snap.unsupported else ('all', 'swap', 'partial')
        if options == self._memory_options:
            return
        self._memory_options = options
        if self.row_filter.memory not in options:
            self.row_filter = replace(self.row_filter, memory='all')
        labels = {'all': 'all_memory', 'swap': 'with_swap', 'partial': 'partial_data'}
        selector = self.query_one('#memory-filter', Select)
        with selector.prevent(Select.Changed):
            selector.set_options([(self.tr(labels[key]), key) for key in options])
            selector.value = self.row_filter.memory

    def update_filters_from_controls(self) -> None:
        if self._updating_filters or not self.is_mounted:
            return
        owner = self.query_one('#user-filter', Select).value
        memory = self.query_one('#memory-filter', Select).value
        if not isinstance(owner, str) or not isinstance(memory, str):
            return
        filters = RowFilter(self.query_one('#search', Input).value, owner, memory)
        if filters == self.row_filter:
            return
        self.row_filter = filters
        self.render_table()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == 'search':
            self.update_filters_from_controls()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == 'search':
            self._search_origin = None
            self.query_one('#procs', DataTable).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == 'reset-filters':
            self.reset_filters()

    def reset_filters(self) -> None:
        self._search_origin = None
        self._updating_filters = True
        try:
            self.row_filter = RowFilter()
            self.query_one('#search', Input).value = ''
            self.query_one('#user-filter', Select).value = 'all'
            self.query_one('#memory-filter', Select).value = 'all'
        finally:
            self._updating_filters = False
        self.filters_open = False
        self.query_one('#filters').display = False
        self.screen.remove_class('filtering')
        self.query_one('#procs', DataTable).focus()
        self.render_table()
        self.screen_stack[0].refresh_bindings()
