"""Data model for a teleoperated robot data-collection program.

Two record types come off the collection floor:

* ``Session`` – one operator on one robot at one station for a shift block.
  Carries the time accounting (scheduled / active / down) that drives
  utilization and downtime analysis.
* ``Episode`` – one recorded demonstration of a task inside a session.
  Carries the raw signals QA needs to decide whether the episode is usable
  training data.

Both load from / save to plain CSV so they can come from any logging stack.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, TypeVar


@dataclass
class Session:
    session_id: str
    day: date
    site: str
    station: str
    robot_id: str
    operator_id: str
    scheduled_hours: float
    active_hours: float
    downtime_hours: float
    downtime_cause: str = ""  # "" when downtime_hours == 0

    @property
    def utilization(self) -> float:
        return self.active_hours / self.scheduled_hours if self.scheduled_hours else 0.0


@dataclass
class Episode:
    episode_id: str
    session_id: str
    task: str
    started_at: datetime
    duration_s: float
    frames_expected: int
    frames_recorded: int
    streams: frozenset[str]
    sync_skew_ms: float
    operator_success: bool
    # Filled in by robot_data_ops.qa.evaluate(); empty on raw data.
    accepted: bool | None = None
    reject_reason: str = ""

    @property
    def frame_drop_rate(self) -> float:
        if self.frames_expected <= 0:
            return 1.0
        return max(0.0, 1 - self.frames_recorded / self.frames_expected)


@dataclass
class PlanTarget:
    """Accepted-episode target for one task in one ISO week."""

    week: str  # e.g. "2026-W45"
    task: str
    target_episodes: int


# ---------------------------------------------------------------- CSV I/O

T = TypeVar("T", Session, Episode, PlanTarget)

_SEP = "|"  # separator for the stream set inside a CSV cell


def _encode(value: object) -> str:
    if isinstance(value, (set, frozenset)):
        return _SEP.join(sorted(value))
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)


def _decode(cls: type, name: str, raw: str):
    ftype = {f.name: f.type for f in fields(cls)}[name]
    if ftype in ("float",):
        return float(raw)
    if ftype in ("int",):
        return int(raw)
    if ftype == "date":
        return date.fromisoformat(raw)
    if ftype == "datetime":
        return datetime.fromisoformat(raw)
    if ftype == "bool":
        return raw.strip().lower() == "true"
    if ftype == "bool | None":
        return None if raw == "" else raw.strip().lower() == "true"
    if ftype == "frozenset[str]":
        return frozenset(s for s in raw.split(_SEP) if s)
    return raw


def write_csv(path: str | Path, rows: Iterable[T]) -> None:
    rows = list(rows)
    if not rows:
        raise ValueError(f"nothing to write to {path}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    names = [f.name for f in fields(rows[0])]
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=names)
        w.writeheader()
        for r in rows:
            w.writerow({k: _encode(v) for k, v in asdict(r).items()})


def read_csv(path: str | Path, cls: type[T]) -> list[T]:
    with Path(path).open(newline="") as fh:
        return [
            cls(**{k: _decode(cls, k, v) for k, v in row.items()})
            for row in csv.DictReader(fh)
        ]
