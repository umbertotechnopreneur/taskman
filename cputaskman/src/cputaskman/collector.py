"""Sample cheap counters continuously and inspect OS objects only on request."""
from __future__ import annotations

import sys
from time import monotonic

import psutil

from .models import Inspection, Process, Sample
from .process_identity import process_name


def optional(read):
    try:
        return read()
    except (psutil.AccessDenied, PermissionError, NotImplementedError):
        return None


def system_times() -> tuple[float, float]:
    times = psutil.cpu_times()._asdict()
    # Linux counts guest time in user and nice already.
    total = sum(times.values()) - times.get('guest', 0) - times.get('guest_nice', 0)
    idle = times['idle'] + times.get('iowait', 0)
    return total, idle


class Collector:
    def __init__(self) -> None:
        self.previous: dict[tuple[int, float], tuple[float, float]] = {}
        self.previous_system: tuple[float, float] | None = None

    def reset(self) -> None:
        self.previous.clear()
        self.previous_system = None

    def sample(self) -> Sample:
        began = monotonic()
        logical = psutil.cpu_count()
        total, idle = system_times()
        system_cpu = None
        if self.previous_system is not None:
            last_total, last_idle = self.previous_system
            elapsed = total - last_total
            idle_elapsed = idle - last_idle
            if elapsed > 0 and 0 <= idle_elapsed <= elapsed:
                system_cpu = 100 * (elapsed - idle_elapsed) / elapsed
        current: dict[tuple[int, float], tuple[float, float]] = {}
        rows = []
        for pid in psutil.pids():
            try:
                process = psutil.Process(pid)
                started = process.create_time()
                name = process_name(process)
                with process.oneshot():
                    usage = optional(process.cpu_times)
                    now = monotonic()
                    memory = optional(process.memory_info)
                    threads = optional(process.num_threads)
                    status = optional(process.status)
                if not process.is_running():
                    continue
            except (psutil.NoSuchProcess, psutil.AccessDenied, ProcessLookupError):
                continue
            key = (pid, started)
            cpu_time = None if usage is None else usage.user + usage.system
            cpu = None
            if cpu_time is not None:
                previous = self.previous.get(key)
                current[key] = (now, cpu_time)
                if previous is not None and logical:
                    last_time, last_cpu = previous
                    if now > last_time and cpu_time >= last_cpu:
                        cpu = min(100.0, 100 * (cpu_time - last_cpu) / (now - last_time) / logical)
            rows.append(Process(pid, started, name, cpu, cpu_time,
                                None if memory is None else memory.rss, threads, status))
        self.previous = current
        self.previous_system = (total, idle)
        return Sample(system_cpu, logical, (monotonic() - began) * 1000, tuple(rows))


def inspect_process(row: Process) -> Inspection:
    try:
        process = psutil.Process(row.pid)
        if process.create_time() != row.started:
            return Inspection(notices=('Il processo selezionato è terminato.',))
        if sys.platform == 'win32':
            from .windows import inspect
        elif sys.platform.startswith('linux'):
            from .linux import inspect
        else:
            return Inspection(notices=('Dettaglio disponibile su Windows e Linux.',))
        result = inspect(process)
        if process.is_running() and psutil.Process(row.pid).create_time() == row.started:
            return result
    except (psutil.NoSuchProcess, ProcessLookupError):
        pass
    except (psutil.AccessDenied, PermissionError):
        return Inspection(notices=('Accesso negato al processo.',))
    return Inspection(notices=('Il processo selezionato è terminato.',))
