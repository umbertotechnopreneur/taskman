"""Choose which process identities receive measurements in each sampling cycle."""
from __future__ import annotations

import threading
from bisect import bisect_right
from collections.abc import Iterable

from .messages import message

ProcessKey = tuple[int, float]


class MeasurementScheduler:
    def __init__(self) -> None:
        self._priority_lock = threading.Lock()
        self._priority_key: ProcessKey | None = None
        self._cycle = 0
        self._cursor: ProcessKey | None = None
        # Key -> (consecutive costly/denied attempts, next retry cycle, reason).
        self._backoff: dict[ProcessKey, tuple[int, int, str]] = {}

    def set_priority(self, key: ProcessKey | None) -> None:
        with self._priority_lock:
            self._priority_key = key

    def schedule(
        self, keys: Iterable[ProcessKey], budget: int, *, enumeration_complete: bool,
        selected_priority: bool, measurement_backoff: bool,
    ) -> tuple[set[ProcessKey], list[ProcessKey]]:
        """Return the chosen identities and the order in which they advance the rotation."""
        self._cycle += 1
        ordered = sorted(keys)
        if enumeration_complete:
            alive = set(ordered)
            self._backoff = {key: record for key, record in self._backoff.items() if key in alive}
        else:
            # Bound the retry history even when some identities keep going unobserved.
            self._backoff = {key: record for key, record in self._backoff.items()
                             if self._cycle - record[1] <= 128}

        eligible = [key for key in ordered if not measurement_backoff or self._retry_reason(key) is None]
        limit = min(len(eligible), budget)
        chosen: set[ProcessKey] = set()
        rotation: list[ProcessKey] = []
        count = len(ordered)
        offset = bisect_right(ordered, self._cursor) % count if count and self._cursor is not None else 0

        # Reserve at most one slot, every third cycle if the whole budget is one.
        with self._priority_lock:
            priority = self._priority_key
        if (selected_priority and priority is not None and priority in eligible and 0 < limit and len(eligible) > 1
                and (budget > 1 or self._cycle % 3 == 1)):
            chosen.add(priority)

        eligible_keys = set(eligible)
        for index in range(count):
            if len(chosen) >= limit:
                break
            key = ordered[(offset + index) % count]
            if key in eligible_keys and key not in chosen:
                rotation.append(key)
                chosen.add(key)
        return chosen, rotation

    def deferral_reason(self, key: ProcessKey, *, measurement_backoff: bool) -> str:
        reason = self._retry_reason(key) if measurement_backoff else None
        if reason is not None:
            return message('tech_deferred_backoff', reason=reason)
        return message('tech_deferred_budget')

    def _retry_reason(self, key: ProcessKey) -> str | None:
        record = self._backoff.get(key)
        if record is not None and record[1] > self._cycle:
            return record[2]
        return None

    def record_cost(self, key: ProcessKey, elapsed: float, denied: bool, *,
                    measurement_backoff: bool, slow_seconds: float) -> None:
        if not measurement_backoff:
            return
        if not denied and elapsed < slow_seconds:
            self._backoff.pop(key, None)
            return
        streak = self._backoff.get(key, (0, 0, ''))[0] + 1
        delay = 0 if streak < 2 else min(8, 2 ** min(streak - 2, 3))
        reason = message('tech_denied') if denied else message('tech_slow_read')
        self._backoff[key] = (streak, self._cycle + delay + 1, reason)

    def advance(self, rotation: list[ProcessKey], attempted: set[ProcessKey]) -> None:
        # Attempts can occur out of order. Only advance over the contiguous attempted prefix.
        for key in rotation:
            if key not in attempted:
                break
            self._cursor = key
