from datetime import date, datetime

import pytest

from robot_data_ops import metrics as m
from robot_data_ops.models import Episode, PlanTarget, Session
from robot_data_ops.qa import REQUIRED_STREAMS, evaluate


def session(sid, station="ST-01", robot="R-1", down=0.0, cause=""):
    return Session(sid, date(2026, 9, 7), "SITE", station, robot, "OP-1",
                   scheduled_hours=8, active_hours=6, downtime_hours=down,
                   downtime_cause=cause)


def episode(eid, sid, task="pick_place_bin", ok=True, day=7, skew=3.0):
    return Episode(eid, sid, task, datetime(2026, 9, day, 9), 20.0, 600, 600,
                   REQUIRED_STREAMS, skew, ok)


@pytest.fixture
def floor():
    sessions = [session("S1", "ST-01", "R-1"), session("S2", "ST-02", "R-2", 1.5, "robot_fault")]
    eps = [episode(f"A{i}", "S1") for i in range(9)] + [episode("A9", "S1", ok=False)]
    eps += [episode(f"B{i}", "S2") for i in range(5)] + \
           [episode(f"B{i}", "S2", skew=40) for i in range(5, 10)]
    plan = [PlanTarget("2026-W37", "pick_place_bin", 16)]
    return sessions, evaluate(eps), plan


def test_metrics_refuse_unevaluated_episodes():
    with pytest.raises(ValueError):
        m.reject_pareto([episode("X", "S1")])


def test_headline(floor):
    s, e, p = floor
    h = m.headline(s, e, p)
    assert h.episodes_recorded == 20
    assert h.episodes_accepted == 14
    assert h.yield_rate == pytest.approx(0.7)
    assert h.accepted_per_active_hour == pytest.approx(14 / 12)
    assert h.utilization == pytest.approx(12 / 16)
    assert h.plan_attainment == pytest.approx(14 / 16)


def test_pareto_sums_to_rejects_and_ends_at_100pct(floor):
    _, e, _ = floor
    p = m.reject_pareto(e)
    assert p[0] == ("clock_skew", 5, pytest.approx(5 / 6))
    assert sum(n for _, n, _ in p) == 6
    assert p[-1][2] == pytest.approx(1.0)


def test_burnup_is_cumulative():
    eps = evaluate([episode("1", "S", day=7), episode("2", "S", day=14), episode("3", "S", day=14)])
    plan = [PlanTarget("2026-W37", "pick_place_bin", 1), PlanTarget("2026-W38", "pick_place_bin", 3)]
    assert m.burnup(eps, plan) == [("2026-W37", 1, 1), ("2026-W38", 3, 4)]


def test_by_group_flags_the_distinctive_reason(floor):
    s, e, _ = floor
    groups = {g.key: g for g in m.by_group(s, e, "robot_id")}
    assert groups["R-2"].yield_rate == pytest.approx(0.5)
    assert groups["R-2"].top_reject == "clock_skew"
    assert [g.key for g in m.outliers(list(groups.values()))] == ["R-2"]


def test_task_rag():
    t = m.TaskStatus("x", accepted=90, target=100, yield_rate=0.8,
                     last_week_accepted=20, last_week_target=20)
    assert t.rag == "amber"       # 90 % cumulative
    t.accepted = 100
    t.last_week_accepted = 15     # 75 % pace last week
    assert t.rag == "red"


def test_downtime_pareto(floor):
    s, _, _ = floor
    assert m.downtime_pareto(s) == [("robot_fault", 1.5)]
