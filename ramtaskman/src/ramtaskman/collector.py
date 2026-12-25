"""Platform-neutral sampling orchestration; UI sees only Snapshot."""
from __future__ import annotations

import math
import sys
import time
from collections.abc import Callable
from pathlib import Path

import psutil

from .measurement_scheduler import MeasurementScheduler, ProcessKey
from .messages import message
from .models import Snapshot, SystemMemory


def make_backend(platform: str | None = None, proc: Path = Path('/proc')):
    platform = platform or sys.platform
    if platform.startswith('linux'):
        from .backends.linux import LinuxBackend
        return LinuxBackend(proc)
    if platform in ('win32', 'darwin'):
        from .backends.psutil_backend import PsutilBackend
        return PsutilBackend('windows' if platform == 'win32' else 'macos')
    raise RuntimeError(message('tech_unsupported_system', platform=platform))


class Collector:
    def __init__(self, proc: Path = Path('/proc'), backend=None, *, max_measurements: int | None = None,
                 selected_priority: bool = False, measurement_backoff: bool = False,
                 slow_seconds: float = .25) -> None:
        if max_measurements is not None and (isinstance(max_measurements, bool) or
                                             not isinstance(max_measurements, int) or max_measurements < 1):
            raise ValueError(message('tech_budget_positive'))
        self.backend = backend if backend is not None else make_backend(proc=proc)
        if max_measurements is not None and not (callable(getattr(self.backend, 'read_identity', None)) and
                                                 callable(getattr(self.backend, 'read_metrics', None))):
            raise ValueError(message('tech_budget_unsupported'))
        self.max_measurements = max_measurements
        if (selected_priority or measurement_backoff) and max_measurements is None:
            raise ValueError(message('tech_budget_required'))
        if not math.isfinite(slow_seconds) or slow_seconds <= 0:
            raise ValueError(message('tech_slow_positive'))
        self.selected_priority = selected_priority
        self.measurement_backoff = measurement_backoff
        self.slow_seconds = slow_seconds
        self._scheduler = MeasurementScheduler()
        self._cpu_primed = False

    def set_priority(self, key: ProcessKey | None) -> None:
        """Safely set one selected PID+start; disabling priority keeps default behaviour."""
        self._scheduler.set_priority(key)

    def sample(self, cancelled: Callable[[], bool] | None = None) -> Snapshot:
        start = time.monotonic()
        system = self.backend.read_system()
        cpu = psutil.cpu_percent(interval=None)
        system.cpu_percent = cpu if self._cpu_primed else None
        self._cpu_primed = True
        budget = self.max_measurements
        if budget is not None:
            return self._sample_bounded(start, system, cancelled, budget)
        rows = []
        skipped = 0
        complete = True
        for process in psutil.process_iter():
            if cancelled is not None and cancelled():
                complete = False
                break
            try:
                row = self.backend.read_process(process)
                if row is not None:
                    rows.append(row)
                else:
                    skipped += 1
            except (psutil.NoSuchProcess, psutil.ZombieProcess, FileNotFoundError, ProcessLookupError,
                    psutil.AccessDenied, PermissionError):
                skipped += 1
        return Snapshot(time.time(), system, rows, (time.monotonic() - start) * 1000, skipped,
                        platform=self.backend.name, source=self.backend.source,
                        unsupported=dict(self.backend.unsupported), enumeration_complete=complete and skipped == 0)

    def _sample_bounded(self, start: float, system: SystemMemory,
                        cancelled: Callable[[], bool] | None, budget: int) -> Snapshot:
        """Enumerate all identities; rotate which processes receive fresh counters.

        No historical metrics are reused. If an identity cannot be read, group
        membership is globally incomplete, since the missing process may belong
        to any group. The optional budget limits expensive process measurements,
        not the OS enumeration or a syscall already in progress.
        """
        # First discover identities independently of the measurement budget.
        # Missing identities make every application membership uncertain.
        identities = []
        skipped = 0
        enumeration_complete = True
        for process in psutil.process_iter():
            if cancelled is not None and cancelled():
                enumeration_complete = False
                break
            try:
                row = self.backend.read_identity(process)
                if row is None:
                    skipped += 1
                else:
                    identities.append((process, row))
            except (psutil.NoSuchProcess, psutil.ZombieProcess, FileNotFoundError, ProcessLookupError,
                    psutil.AccessDenied, PermissionError):
                skipped += 1
        scheduler = self._scheduler
        chosen, rotation = scheduler.schedule(
            ((row.pid, row.started_at) for _, row in identities), budget,
            enumeration_complete=enumeration_complete and skipped == 0,
            selected_priority=self.selected_priority, measurement_backoff=self.measurement_backoff,
        )
        # Measure only the selected identities; unselected ones remain visible
        # with explicit missing metrics and a reason for the deferral.
        rows = []
        attempted = 0
        interrupted = not enumeration_complete
        attempted_keys = set()
        for process, row in identities:
            if cancelled is not None and cancelled():
                interrupted = True
            key = (row.pid, row.started_at)
            if key not in chosen or interrupted:
                row.reason = (message('tech_deferred_cancelled') if interrupted else scheduler.deferral_reason(
                    key, measurement_backoff=self.measurement_backoff))
                rows.append(row)
                continue
            measurement_start = time.monotonic()
            try:
                attempted += 1
                attempted_keys.add(key)
                measured = self.backend.read_metrics(process, row)
                if measured is None:
                    skipped += 1
                else:
                    elapsed = time.monotonic() - measurement_start
                    scheduler.record_cost(key, elapsed, measured.measurement_access_denied,
                                          measurement_backoff=self.measurement_backoff, slow_seconds=self.slow_seconds)
                    rows.append(measured)
            except (psutil.AccessDenied, PermissionError):
                scheduler.record_cost(key, time.monotonic() - measurement_start, True,
                                      measurement_backoff=self.measurement_backoff, slow_seconds=self.slow_seconds)
                row.rss = row.pss = row.uss = row.swap = row.swap_pss = None
                row.breakdown = {}
                row.measurement_access_denied = True
                row.reason = message('tech_measurement_denied')
                rows.append(row)
            except (psutil.NoSuchProcess, psutil.ZombieProcess, FileNotFoundError, ProcessLookupError):
                skipped += 1
        scheduler.advance(rotation, attempted_keys)
        return Snapshot(time.time(), system, rows, (time.monotonic() - start) * 1000, skipped,
                        platform=self.backend.name, source=self.backend.source,
                        unsupported=dict(self.backend.unsupported), enumeration_complete=enumeration_complete and skipped == 0,
                        measurement_attempted=attempted, measurement_deferred=len(identities) - attempted)
