from .models import Process


def literal(value: str) -> str:
    """Display process-supplied text without terminal control characters."""
    return ''.join(character if character.isprintable() else ' ' for character in value)


def percent(value: float | None) -> str:
    return 'n/a' if value is None else f'{value:5.1f}%'


def memory(value: int | None) -> str:
    if value is None:
        return 'n/a'
    if value >= 1024 ** 3:
        return f'{value / 1024 ** 3:.2f} GiB'
    return f'{value / 1024 ** 2:.1f} MiB'


def ranked(rows: tuple[Process, ...], order: str, query: str = '') -> list[Process]:
    query = query.strip().casefold()
    selected = [row for row in rows if query in row.name.casefold() or query in str(row.pid)]
    if order == 'name':
        return sorted(selected, key=lambda row: (row.name.casefold(), row.pid))

    def sort_key(row: Process) -> tuple[bool, float, int]:
        value = row.cpu if order == 'cpu' else row.rss
        return value is None, -value if value is not None else 0, row.pid

    return sorted(selected, key=sort_key)
