"""Program KPIs.

Definitions are written out in docs/kpi-definitions.md; this module is the
single implementation of them, so the dashboard, the weekly status and any
ad-hoc question all get the same number.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .models import Episode, PlanTarget, Session


def iso_week(ep: Episode) -> str:
    y, w, _ = ep.started_at.isocalendar()
    return f"{y}-W{w:02d}"


def _require_evaluated(episodes: list[Episode]) -> None:
    if any(e.accepted is None for e in episodes):
        raise ValueError("run qa.evaluate() on episodes before computing metrics")


@dataclass
class Headline:
    episodes_recorded: int
    episodes_accepted: int
    yield_rate: float
    accepted_hours: float
    accepted_per_active_hour: float
    utilization: float
    downtime_hours: float
    plan_attainment: float  # cumulative accepted / cumulative target


def headline(sessions: list[Session], episodes: list[Episode],
             plan: list[PlanTarget]) -> Headline:
    _require_evaluated(episodes)
    acc = [e for e in episodes if e.accepted]
    active = sum(s.active_hours for s in sessions)
    sched = sum(s.scheduled_hours for s in sessions)
    weeks = {iso_week(e) for e in episodes}
    target = sum(p.target_episodes for p in plan if p.week in weeks)
    return Headline(
        episodes_recorded=len(episodes),
        episodes_accepted=len(acc),
        yield_rate=len(acc) / len(episodes) if episodes else 0.0,
        accepted_hours=sum(e.duration_s for e in acc) / 3600,
        accepted_per_active_hour=len(acc) / active if active else 0.0,
        utilization=active / sched if sched else 0.0,
        downtime_hours=sum(s.downtime_hours for s in sessions),
        plan_attainment=len(acc) / target if target else 0.0,
    )


def burnup(episodes: list[Episode], plan: list[PlanTarget]) -> list[tuple[str, int, int]]:
    """(week, cumulative accepted, cumulative target) for every planned week."""
    _require_evaluated(episodes)
    acc_by_week = Counter(iso_week(e) for e in episodes if e.accepted)
    tgt_by_week: dict[str, int] = defaultdict(int)
    for p in plan:
        tgt_by_week[p.week] += p.target_episodes
    out, cum_a, cum_t = [], 0, 0
    for wk in sorted(tgt_by_week):
        cum_a += acc_by_week.get(wk, 0)
        cum_t += tgt_by_week[wk]
        out.append((wk, cum_a, cum_t))
    return out


@dataclass
class TaskStatus:
    task: str
    accepted: int
    target: int
    yield_rate: float
    last_week_accepted: int
    last_week_target: int

    @property
    def attainment(self) -> float:
        return self.accepted / self.target if self.target else 0.0

    @property
    def rag(self) -> str:
        """Red/amber/green on cumulative attainment *and* last-week pace."""
        pace = self.last_week_accepted / self.last_week_target if self.last_week_target else 1
        worst = min(self.attainment, pace)
        return "green" if worst >= 0.95 else "amber" if worst >= 0.85 else "red"


def task_status(episodes: list[Episode], plan: list[PlanTarget]) -> list[TaskStatus]:
    _require_evaluated(episodes)
    weeks = sorted({iso_week(e) for e in episodes})
    last = weeks[-1] if weeks else ""
    rec, acc, acc_last = Counter(), Counter(), Counter()
    for e in episodes:
        rec[e.task] += 1
        if e.accepted:
            acc[e.task] += 1
            if iso_week(e) == last:
                acc_last[e.task] += 1
    tgt, tgt_last = Counter(), Counter()
    for p in plan:
        if p.week in weeks:
            tgt[p.task] += p.target_episodes
        if p.week == last:
            tgt_last[p.task] += p.target_episodes
    tasks = sorted(set(rec) | set(tgt))
    return [TaskStatus(t, acc[t], tgt[t], acc[t] / rec[t] if rec[t] else 0.0,
                       acc_last[t], tgt_last[t]) for t in tasks]


def reject_pareto(episodes: list[Episode]) -> list[tuple[str, int, float]]:
    """(reason, count, cumulative share) sorted by count, rejected episodes only."""
    _require_evaluated(episodes)
    c = Counter(e.reject_reason for e in episodes if not e.accepted)
    total = sum(c.values())
    out, cum = [], 0
    for reason, n in c.most_common():
        cum += n
        out.append((reason, n, cum / total))
    return out


def downtime_pareto(sessions: list[Session]) -> list[tuple[str, float]]:
    hours: dict[str, float] = defaultdict(float)
    for s in sessions:
        if s.downtime_hours:
            hours[s.downtime_cause or "unknown"] += s.downtime_hours
    return sorted(hours.items(), key=lambda kv: -kv[1])


@dataclass
class GroupStats:
    key: str
    episodes: int
    accepted: int
    yield_rate: float
    top_reject: str  # reason most over-represented vs. the whole floor


def by_group(sessions: list[Session], episodes: list[Episode], attr: str) -> list[GroupStats]:
    """Yield by station / robot_id / operator_id (any Session attribute).

    ``top_reject`` is not simply the most common reason (that is almost
    always operator task failure everywhere) but the reason whose rate in
    this group exceeds the floor-wide rate the most — the thing to go and
    look at.
    """
    _require_evaluated(episodes)
    key_of = {s.session_id: getattr(s, attr) for s in sessions}
    rec, acc = Counter(), Counter()
    rej: dict[str, Counter] = defaultdict(Counter)
    floor = Counter()
    for e in episodes:
        k = key_of.get(e.session_id, "unknown")
        rec[k] += 1
        if e.accepted:
            acc[k] += 1
        else:
            rej[k][e.reject_reason] += 1
            floor[e.reject_reason] += 1
    n = len(episodes) or 1

    def distinctive(k: str) -> str:
        if not rej[k]:
            return ""
        return max(rej[k], key=lambda r: rej[k][r] / rec[k] - floor[r] / n)

    return sorted(
        (GroupStats(k, rec[k], acc[k], acc[k] / rec[k], distinctive(k)) for k in rec),
        key=lambda g: g.yield_rate,
    )


def weekly_reason_trend(episodes: list[Episode], reason: str) -> list[tuple[str, float]]:
    """Share of recorded episodes rejected for *reason*, per week."""
    _require_evaluated(episodes)
    rec, hit = Counter(), Counter()
    for e in episodes:
        wk = iso_week(e)
        rec[wk] += 1
        if e.reject_reason == reason:
            hit[wk] += 1
    return [(wk, hit[wk] / rec[wk]) for wk in sorted(rec)]


def outliers(groups: list[GroupStats], tolerance: float = 0.05) -> list[GroupStats]:
    """Groups whose yield is more than *tolerance* below the volume-weighted mean."""
    total = sum(g.episodes for g in groups)
    if not total:
        return []
    mean = sum(g.accepted for g in groups) / total
    return [g for g in groups if g.yield_rate < mean - tolerance]
