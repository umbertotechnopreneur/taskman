"""Prepare dashboard table data independently of Textual."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rich.text import Text

from .filters import RowFilter
from .i18n import translate
from .messages import localize
from .models import ApplicationMemory, ProcessMemory, Snapshot
from .report import size
from .valuation import RamPrice, value_text

MemoryRow = ApplicationMemory | ProcessMemory
TableColumn = tuple[str, str, int | None]
MEMORY_SORTS = ('pss', 'uss', 'rss', 'swap', 'swap_pss')


@dataclass(frozen=True)
class RankedRows:
    rows: tuple[MemoryRow, ...]
    total: int
    matching: int
    ranking_missing: bool


def row_metric(row: MemoryRow, metric: str) -> int | None:
    return row.total(metric) if isinstance(row, ApplicationMemory) else getattr(row, metric)


def rank_rows(candidates: Sequence[MemoryRow], unsupported: dict[str, str], row_filter: RowFilter,
              *, metric: str, show_all: bool) -> RankedRows:
    rows = [row for row in candidates if row_filter.matches(row, unsupported)]
    matching = len(rows)
    sizes = {row.key: row_metric(row, metric) for row in rows} if metric != 'name' else {}
    ranking_missing = bool(sizes) and all(amount is None for amount in sizes.values())
    if metric == 'name' or ranking_missing:
        rows.sort(key=lambda row: (row.name.lower(), row.key))
    else:
        def by_memory(row: MemoryRow) -> tuple[bool, int, str]:
            measured_bytes = sizes[row.key]
            if measured_bytes is None:
                return True, 0, row.key
            return False, -measured_bytes, row.key

        rows.sort(key=by_memory)
    if not show_all and not ranking_missing:
        rows = rows[:30]
    return RankedRows(tuple(rows), len(candidates), matching, ranking_missing)


def table_cells(row: MemoryRow, columns: Sequence[TableColumn], snapshot: Snapshot, *,
                supported_metrics: tuple[str, ...], ram_price: RamPrice | None,
                language: str) -> tuple[str | Text, ...]:
    grouped = isinstance(row, ApplicationMemory)
    processes = row.processes if grouped else [row]
    values = []
    for key, _, width in columns:
        if key == 'app':
            label = Text(row.name)
            label.truncate(width, overflow='ellipsis')
            value = label
        elif key == 'pid':
            value = str(len(processes) if grouped else row.pid).rjust(width)
        elif key in MEMORY_SORTS:
            value = size(row_metric(row, key))
            if width is not None:
                value = value.rjust(width)
        elif key == 'ram_value':
            assert ram_price is not None  # The column is only present when a price is configured.
            value = value_text(row, snapshot, ram_price)
        elif key == 'user':
            value = Text(str(row.uid) if row.uid is not None else (row.user or 'n/a'))
        elif key == 'pss_pct':
            pss = row_metric(row, 'pss')
            total = snapshot.system.total
            value = f'{100 * pss / total:.1f}' if pss is not None and total else 'n/a'
        elif key == 'readings':
            value = ' '.join(
                f'{name.upper()} {sum(getattr(p, name) is not None for p in processes)}/{len(processes)}'
                for name in ('pss', 'uss') if name in supported_metrics
            )
        else:
            if grouped:
                info = translate(language, 'group_' + row.grouping)
                if not row.membership_complete:
                    info += ' · ' + translate(language, 'group_incomplete')
            else:
                source = 'smaps_rollup' if snapshot.platform == 'linux' else 'psutil: RSS / USS'
                info = localize(row.reason, language) if row.reason else source
            value = Text(info)
        values.append(value)
    return tuple(values)
