"""On-demand descriptor and observed lock metadata from Linux procfs."""

import os
import stat
from pathlib import Path

import psutil

from .models import Handle, Inspection, OpenFile


DETAIL_LIMIT = 256
FDINFO_LIMIT = 8192

_KERNEL_TARGETS = {
    'socket:': 'Socket',
    'pipe:': 'Pipe',
    'anon_inode:': 'Anonymous inode',
}
_MODE_TYPES = {
    stat.S_IFREG: 'File',
    stat.S_IFDIR: 'Directory',
    stat.S_IFIFO: 'Pipe',
    stat.S_IFSOCK: 'Socket',
    stat.S_IFCHR: 'Character device',
    stat.S_IFBLK: 'Block device',
}


def _observed_locks(path: Path, inode: int) -> tuple[str | None, bool]:
    with path.open('rb') as stream:
        contents = stream.read(FDINFO_LIMIT + 1)
    complete = len(contents) <= FDINFO_LIMIT
    if not complete:
        contents = contents[:FDINFO_LIMIT].rsplit(b'\n', 1)[0]

    locks: list[str] = []
    for line in contents.decode('ascii', errors='replace').splitlines():
        fields = line.split()
        if len(fields) != 9 or fields[0] != 'lock:':
            continue
        _, _, kind, scope, mode, _, device_inode, start, end = fields
        # fdinfo and the descriptor link may be read on opposite sides of FD reuse.
        if device_inode.rsplit(':', 1)[-1] == str(inode):
            locks.append(f'{kind} {scope} {mode} {start}–{end}')
    return ', '.join(locks) or None, complete


def inspect(process: psutil.Process, *, proc: Path = Path('/proc')) -> Inspection:
    base = proc / str(process.pid)
    directory = base / 'fd'
    count = 0
    descriptors: list[int] = []
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                if entry.name.isascii() and entry.name.isdecimal():
                    count += 1
                    if len(descriptors) < DETAIL_LIMIT:
                        descriptors.append(int(entry.name))
    except PermissionError:
        return Inspection(notices=('Accesso negato ai descrittori del processo.',))
    except OSError:
        return Inspection(notices=('Descrittori del processo non disponibili in /proc.',))

    files: list[OpenFile] = []
    handles: list[Handle] = []
    notices: list[str] = []
    read_targets = 0
    unavailable_targets = 0
    incomplete_locks = 0
    for descriptor in sorted(descriptors):
        identifier = str(descriptor)
        path = directory / identifier
        try:
            target = os.readlink(path)
        except OSError:
            unavailable_targets += 1
            handles.append(Handle(identifier, 'n/a'))
            continue

        kind = next((value for prefix, value in _KERNEL_TARGETS.items()
                     if target.startswith(prefix)), 'n/a')
        if target.startswith('/'):
            try:
                info = path.stat()
                kind = _MODE_TYPES.get(stat.S_IFMT(info.st_mode), 'Other')
            except OSError:
                unavailable_targets += 1
            else:
                if kind == 'File':
                    lock = None
                    try:
                        lock, complete = _observed_locks(base / 'fdinfo' / identifier, info.st_ino)
                        if not complete:
                            incomplete_locks += 1
                    except OSError:
                        incomplete_locks += 1
                    try:
                        unchanged = os.readlink(path) == target
                    except OSError:
                        unchanged = False
                    if not unchanged:
                        unavailable_targets += 1
                        continue
                    files.append(OpenFile(target, identifier, lock))
                read_targets += 1
        else:
            read_targets += 1
        handles.append(Handle(identifier, kind, target))

    if count > DETAIL_LIMIT:
        notices.append(f'Dettaglio limitato a {DETAIL_LIMIT} di {count} descrittori.')
    if unavailable_targets:
        notices.append(f'{unavailable_targets} descrittori non leggibili o cambiati durante la lettura.')
    if incomplete_locks:
        notices.append(f'Lettura dei lock incompleta per {incomplete_locks} file.')

    return Inspection(
        files=tuple(files) if read_targets or not count else None,
        handles=tuple(handles),
        handle_count=count,
        notices=tuple(notices),
    )
