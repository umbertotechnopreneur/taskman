"""Track requests and cached outcomes for an A/B comparison."""
from __future__ import annotations

from .capture_models import CaptureSnapshot
from .comparison import Comparison


class ComparisonSession:
    """Own the state updated by the caller before dispatch and after completion."""

    def __init__(self) -> None:
        self._generation = 0
        self._captures: tuple[CaptureSnapshot, CaptureSnapshot] | None = None
        self._outcome: Comparison | str | None = None

    @property
    def pending(self) -> tuple[CaptureSnapshot, CaptureSnapshot] | None:
        return self._captures if self._outcome is None else None

    @property
    def result(self) -> Comparison | None:
        return None if isinstance(self._outcome, str) else self._outcome

    @property
    def error(self) -> str | None:
        return self._outcome if isinstance(self._outcome, str) else None

    def _matches(self, before: CaptureSnapshot, after: CaptureSnapshot) -> bool:
        return self._captures is not None and self._captures[0] is before and self._captures[1] is after

    def request_for(self, before: CaptureSnapshot, after: CaptureSnapshot) -> int | None:
        """Return a new generation only when the capture pair needs dispatch."""
        if self._matches(before, after):
            return None
        self.invalidate()
        self._captures = before, after
        return self._generation

    def invalidate(self) -> None:
        self._generation += 1
        self._captures = None
        self._outcome = None

    def accept(
        self, request: int, before: CaptureSnapshot, after: CaptureSnapshot, outcome: Comparison | Exception,
    ) -> bool:
        if request != self._generation or self.pending is None or not self._matches(before, after):
            return False
        self._outcome = type(outcome).__name__ if isinstance(outcome, Exception) else outcome
        return True
