"""Episode-level quality gate.

Every recorded episode goes through the same ordered checks. The first
failing check becomes the episode's ``reject_reason`` so that the rejection
Pareto always sums to the number of rejected episodes (no double counting).

Thresholds live in ``QAConfig`` so the program can tighten or relax them
deliberately, with the change visible in review, instead of in someone's
notebook.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .models import Episode

REQUIRED_STREAMS = frozenset(
    {"cam_head", "cam_wrist_left", "cam_wrist_right", "joint_states", "hand_force"}
)

# Plausible duration window per task, seconds. Outside it, the episode is
# almost always an aborted take or an operator who forgot to stop recording.
DEFAULT_DURATION_BOUNDS: dict[str, tuple[float, float]] = {
    "pick_place_bin": (8, 60),
    "fold_towel": (25, 180),
    "open_drawer": (5, 40),
    "sort_parts": (20, 150),
    "handover_tool": (6, 45),
}


@dataclass(frozen=True)
class QAConfig:
    required_streams: frozenset[str] = REQUIRED_STREAMS
    max_frame_drop_rate: float = 0.02  # 2 %
    max_sync_skew_ms: float = 20.0
    duration_bounds: dict[str, tuple[float, float]] = field(
        default_factory=lambda: dict(DEFAULT_DURATION_BOUNDS)
    )


# Ordered: cheapest / most fundamental checks first.
REJECT_REASONS = (
    "task_failed",
    "missing_stream",
    "frame_drops",
    "clock_skew",
    "duration_out_of_range",
)


def check(ep: Episode, cfg: QAConfig = QAConfig()) -> str:
    """Return the first failing reason for *ep*, or "" if it passes."""
    if not ep.operator_success:
        return "task_failed"
    if not cfg.required_streams <= ep.streams:
        return "missing_stream"
    if ep.frame_drop_rate > cfg.max_frame_drop_rate:
        return "frame_drops"
    if abs(ep.sync_skew_ms) > cfg.max_sync_skew_ms:
        return "clock_skew"
    lo, hi = cfg.duration_bounds.get(ep.task, (0, float("inf")))
    if not lo <= ep.duration_s <= hi:
        return "duration_out_of_range"
    return ""


def evaluate(episodes: Iterable[Episode], cfg: QAConfig = QAConfig()) -> list[Episode]:
    """Set ``accepted`` / ``reject_reason`` on each episode (in place) and return them."""
    out = []
    for ep in episodes:
        reason = check(ep, cfg)
        ep.accepted = reason == ""
        ep.reject_reason = reason
        out.append(ep)
    return out
