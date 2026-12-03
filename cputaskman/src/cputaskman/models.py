"""Samples and on-demand metadata for a single process identity."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Process:
    pid: int
    started: float
    name: str
    cpu: float | None
    cpu_time: float | None
    rss: int | None
    threads: int | None
    status: str | None

    @property
    def key(self) -> tuple[int, float]:
        return self.pid, self.started


@dataclass(frozen=True)
class Sample:
    cpu: float | None
    logical_cpus: int | None
    sample_ms: float
    processes: tuple[Process, ...]


@dataclass(frozen=True)
class OpenFile:
    path: str
    descriptor: str | None = None
    lock: str | None = None


@dataclass(frozen=True)
class Handle:
    identifier: str
    kind: str
    name: str | None = None


@dataclass(frozen=True)
class Window:
    title: str


@dataclass(frozen=True)
class Inspection:
    files: tuple[OpenFile, ...] | None = None
    handles: tuple[Handle, ...] | None = None
    handle_count: int | None = None
    windows: tuple[Window, ...] | None = None
    architecture: str | None = None
    runtime: str | None = None
    notices: tuple[str, ...] = ()
