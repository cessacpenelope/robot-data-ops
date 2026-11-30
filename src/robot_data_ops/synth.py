"""Synthetic collection-floor data.

Real collection logs are proprietary, so the repo ships a generator that
produces realistic-looking data with the problems a real program hits:

* a ramp-up curve as operators get better at each task,
* one station with a flaky wrist camera (missing streams),
* a clock-sync regression on one robot partway through the program,
* scheduled time lost to robot faults, calibration and network issues.

Everything is seeded, so the example report is reproducible.
"""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

from .models import Episode, PlanTarget, Session
from .qa import DEFAULT_DURATION_BOUNDS, REQUIRED_STREAMS

TASKS = list(DEFAULT_DURATION_BOUNDS)
TASK_MEAN_S = {"pick_place_bin": 22, "fold_towel": 75, "open_drawer": 14,
               "sort_parts": 60, "handover_tool": 18}
# deformable objects and multi-part sorting are harder to demonstrate cleanly
TASK_DIFFICULTY = {"pick_place_bin": 1.0, "fold_towel": 0.82, "open_drawer": 1.0,
                   "sort_parts": 0.9, "handover_tool": 0.98}
STATIONS = [f"ST-{i:02d}" for i in range(1, 6)]
ROBOTS = [f"R-{i:03d}" for i in range(101, 109)]
OPERATORS = [f"OP-{i:03d}" for i in range(1, 19)]
DOWNTIME_CAUSES = ["robot_fault", "calibration", "network", "operator_unavailable",
                   "hardware_swap"]
WEEKLY_TARGET = {"pick_place_bin": 820, "fold_towel": 830, "open_drawer": 790,
                 "sort_parts": 760, "handover_tool": 800}


def _iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def generate(start: date = date(2026, 9, 7), weeks: int = 8, seed: int = 7):
    rng = random.Random(seed)
    sessions: list[Session] = []
    episodes: list[Episode] = []
    plan: list[PlanTarget] = []

    flaky_station = "ST-04"
    skew_robot, skew_from = "R-106", start + timedelta(weeks=4, days=2)
    skew_fixed = start + timedelta(weeks=5, days=4)

    for wk in range(weeks):
        week_start = start + timedelta(weeks=wk)
        # program ramps from 60 % to ~100 % of the steady-state target
        ramp = min(1.0, 0.6 + 0.08 * wk)
        for task in TASKS:
            plan.append(PlanTarget(_iso_week(week_start), task,
                                   round(WEEKLY_TARGET[task] * ramp)))

        for day_off in range(5):  # Mon-Fri
            day = week_start + timedelta(days=day_off)
            for shift_start in (time(7),):
                for st_idx, station in enumerate(STATIONS):
                    robot = ROBOTS[(st_idx + wk) % len(ROBOTS)]
                    op = rng.choice(OPERATORS)
                    sid = f"S-{day:%Y%m%d}-{shift_start.hour:02d}-{station}"
                    scheduled = 7.5
                    down = 0.0
                    cause = ""
                    if rng.random() < 0.28:
                        cause = rng.choices(DOWNTIME_CAUSES, weights=[5, 3, 2, 1.5, 1])[0]
                        down = round(rng.uniform(0.25, 2.5 if cause == "robot_fault" else 1.2), 2)
                    active = round(scheduled - down - rng.uniform(0.6, 1.1), 2)  # breaks, setup
                    sessions.append(Session(sid, day, "PAL-1", station, robot, op,
                                            scheduled, active, down, cause))

                    # tasks rotate per station so coverage is uneven, like real life
                    task_mix = TASKS[st_idx % len(TASKS):] + TASKS[: st_idx % len(TASKS)]
                    weights = [5, 3, 2, 1, 1]
                    clock = datetime.combine(day, shift_start) + timedelta(minutes=20)
                    end = clock + timedelta(hours=active)
                    n = 0
                    while clock < end:
                        task = rng.choices(task_mix, weights=weights)[0]
                        skill = min(1.0, 0.75 + 0.04 * wk)  # learning curve
                        dur = max(3.0, rng.gauss(TASK_MEAN_S[task] / skill, TASK_MEAN_S[task] * 0.25))
                        if rng.random() < 0.015:  # forgot to stop recording / aborted
                            dur = dur * rng.choice([0.2, 4.0])
                        fps = 30
                        expected = int(dur * fps)
                        drop = rng.betavariate(1.2, 260)
                        if rng.random() < 0.02:
                            drop = rng.uniform(0.03, 0.2)
                        streams = set(REQUIRED_STREAMS)
                        if station == flaky_station and rng.random() < 0.12:
                            streams.discard("cam_wrist_left")
                        elif rng.random() < 0.006:
                            streams.discard(rng.choice(sorted(REQUIRED_STREAMS)))
                        skew = rng.gauss(4, 3)
                        if robot == skew_robot and skew_from <= day < skew_fixed:
                            skew = rng.gauss(26, 8)
                        success = rng.random() < (0.80 + 0.12 * skill) * TASK_DIFFICULTY[task]
                        n += 1
                        episodes.append(Episode(
                            episode_id=f"{sid}-{n:04d}", session_id=sid, task=task,
                            started_at=clock, duration_s=round(dur, 2),
                            frames_expected=expected,
                            frames_recorded=int(expected * (1 - drop)),
                            streams=frozenset(streams), sync_skew_ms=round(skew, 1),
                            operator_success=success,
                        ))
                        clock += timedelta(seconds=dur + rng.uniform(45, 120))  # reset scene, review take
    return sessions, episodes, plan
