from datetime import datetime

import pytest

from robot_data_ops.models import Episode
from robot_data_ops.qa import REQUIRED_STREAMS, QAConfig, check, evaluate


def ep(**kw) -> Episode:
    base = dict(
        episode_id="E1", session_id="S1", task="pick_place_bin",
        started_at=datetime(2026, 9, 7, 8), duration_s=20.0,
        frames_expected=600, frames_recorded=600, streams=REQUIRED_STREAMS,
        sync_skew_ms=3.0, operator_success=True,
    )
    base.update(kw)
    return Episode(**base)


def test_clean_episode_passes():
    assert check(ep()) == ""


@pytest.mark.parametrize("kw, reason", [
    (dict(operator_success=False), "task_failed"),
    (dict(streams=REQUIRED_STREAMS - {"cam_head"}), "missing_stream"),
    (dict(frames_recorded=580), "frame_drops"),          # 3.3 % dropped
    (dict(sync_skew_ms=-25.0), "clock_skew"),             # sign does not matter
    (dict(duration_s=300.0), "duration_out_of_range"),
    (dict(duration_s=2.0), "duration_out_of_range"),
])
def test_each_rule(kw, reason):
    assert check(ep(**kw)) == reason


def test_first_failing_rule_wins():
    # fails three rules; only the first in order is reported
    e = ep(operator_success=False, frames_recorded=0, sync_skew_ms=99)
    assert check(e) == "task_failed"


def test_thresholds_are_configurable():
    loose = QAConfig(max_frame_drop_rate=0.05)
    assert check(ep(frames_recorded=580), loose) == ""


def test_unknown_task_has_no_duration_bounds():
    assert check(ep(task="new_task", duration_s=9999)) == ""


def test_evaluate_sets_fields_in_place():
    good, bad = ep(), ep(episode_id="E2", operator_success=False)
    evaluate([good, bad])
    assert (good.accepted, good.reject_reason) == (True, "")
    assert (bad.accepted, bad.reject_reason) == (False, "task_failed")


def test_zero_expected_frames_counts_as_total_loss():
    assert ep(frames_expected=0).frame_drop_rate == 1.0
