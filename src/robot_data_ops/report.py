"""Single-file HTML program dashboard (no JavaScript, no external assets).

The output is one .html file you can attach to an email, drop in a wiki or
open offline. Charts are hand-built inline SVG so the tool has no
dependencies beyond the Python standard library.
"""

from __future__ import annotations

from datetime import date
from html import escape

from . import metrics as m
from .models import Episode, PlanTarget, Session

INK, MUTED, GRID = "#1f2328", "#59636e", "#d8dee4"
BLUE, GREY, RED, AMBER, GREEN = "#2f6feb", "#8c959f", "#cf222e", "#bf8700", "#1a7f37"
RAG = {"green": GREEN, "amber": AMBER, "red": RED}
LABEL = {
    "task_failed": "Task failed (operator)",
    "missing_stream": "Missing sensor stream",
    "frame_drops": "Frame drops > 2 %",
    "clock_skew": "Clock skew > 20 ms",
    "duration_out_of_range": "Duration out of range",
    "robot_fault": "Robot fault",
    "calibration": "Calibration",
    "network": "Network",
    "operator_unavailable": "Operator unavailable",
    "hardware_swap": "Hardware swap",
}


def _pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f} %"


def _num(x: float) -> str:
    return f"{x:,.0f}"


# ------------------------------------------------------------------ charts

def _nice_ceiling(v: float) -> float:
    """Round up to 1/2/2.5/5 x 10^n so axis ticks land on readable numbers."""
    import math
    if v <= 0:
        return 1.0
    mag = 10 ** math.floor(math.log10(v))
    for step in (1, 2, 2.5, 4, 5, 10):
        if v <= step * mag:
            return step * mag
    return 10 * mag


def _line_chart(xs: list[str], series: list[tuple[str, list[float], str, bool]],
                w: int = 640, h: int = 240, y_fmt=_num, y_max: float | None = None,
                threshold: tuple[float, str] | None = None) -> str:
    pad_l, pad_r, pad_t, pad_b = 56, 90, 12, 28
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    top = y_max or _nice_ceiling(max(v for _, vals, _, _ in series for v in vals) * 1.05)
    n = len(xs)

    def X(i): return pad_l + (pw * i / (n - 1) if n > 1 else pw / 2)
    def Y(v): return pad_t + ph - ph * v / top

    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart">']
    for k in range(5):
        v = top * k / 4
        out.append(f'<line x1="{pad_l}" x2="{pad_l + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>'
                   f'<text x="{pad_l - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{y_fmt(v)}</text>')
    for i, x in enumerate(xs):
        out.append(f'<text x="{X(i):.1f}" y="{h - 8}" text-anchor="middle" class="ax">{escape(x[-3:])}</text>')
    if threshold:
        tv, tl = threshold
        out.append(f'<line x1="{pad_l}" x2="{pad_l + pw}" y1="{Y(tv):.1f}" y2="{Y(tv):.1f}" stroke="{RED}" stroke-dasharray="4 3"/>'
                   f'<text x="{pad_l + 4}" y="{Y(tv) - 5:.1f}" class="ax" fill="{RED}">{escape(tl)}</text>')
    # end-of-line labels, nudged apart so they never overlap
    label_y = sorted(((Y(vals[-1]), k) for k, (_, vals, _, _) in enumerate(series)))
    placed: dict[int, float] = {}
    last = -1e9
    for y, k in label_y:
        y = max(y, last + 15)
        placed[k] = y
        last = y
    for k, (name, vals, color, dashed) in enumerate(series):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"{dash}/>')
        out.append(f'<circle cx="{X(n - 1):.1f}" cy="{Y(vals[-1]):.1f}" r="3.5" fill="{color}"/>'
                   f'<text x="{X(n - 1) + 8:.1f}" y="{placed[k] + 4:.1f}" class="lbl" fill="{color}">{escape(name)}</text>')
    out.append("</svg>")
    return "".join(out)


def _hbar_chart(rows: list[tuple[str, float, str]], value_fmt=_num, w: int = 640,
                bar_h: int = 22, gap: int = 8, label_w: int = 190) -> str:
    h = len(rows) * (bar_h + gap) + gap
    top = max((v for _, v, _ in rows), default=1) or 1
    pw = w - label_w - 70
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart">']
    for i, (label, v, color) in enumerate(rows):
        y = gap + i * (bar_h + gap)
        bw = pw * v / top
        out.append(f'<text x="{label_w - 10}" y="{y + bar_h * 0.7:.1f}" text-anchor="end" class="lbl">{escape(label)}</text>'
                   f'<rect x="{label_w}" y="{y}" width="{bw:.1f}" height="{bar_h}" rx="3" fill="{color}"/>'
                   f'<text x="{label_w + bw + 6:.1f}" y="{y + bar_h * 0.7:.1f}" class="lbl">{value_fmt(v)}</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- findings

def findings(sessions: list[Session], episodes: list[Episode],
             plan: list[PlanTarget]) -> list[str]:
    """Plain-language list of what needs a decision this week."""
    notes = []
    for t in m.task_status(episodes, plan):
        if t.rag != "green":
            notes.append(
                f"<b>{escape(t.task)}</b> is <b>{t.rag}</b>: {_pct(t.attainment, 0)} of plan to date, "
                f"{_num(t.last_week_accepted)} of {_num(t.last_week_target)} last week "
                f"(yield {_pct(t.yield_rate, 0)}).")
    for attr, noun in (("station", "Station"), ("robot_id", "Robot")):
        for g in m.outliers(m.by_group(sessions, episodes, attr)):
            notes.append(
                f"{noun} <b>{escape(g.key)}</b> yield is {_pct(g.yield_rate, 0)}, "
                f"well below the floor average; over-represented reject reason: "
                f"{escape(LABEL.get(g.top_reject, g.top_reject)).lower()}.")
    trend = m.weekly_reason_trend(episodes, "clock_skew")
    if trend:
        worst_wk, worst = max(trend, key=lambda kv: kv[1])
        last_wk, last = trend[-1]
        if worst > 0.02:
            status = "back under control" if last < 0.01 else "still elevated"
            notes.append(
                f"Clock-skew rejects peaked at {_pct(worst)} of episodes in {worst_wk}; "
                f"{status} in {last_wk} ({_pct(last)}).")
    dt = m.downtime_pareto(sessions)
    if dt:
        total = sum(h for _, h in dt)
        cause, hours = dt[0]
        notes.append(f"{escape(LABEL.get(cause, cause))} is the largest source of downtime: "
                     f"{hours:,.0f} h of {total:,.0f} h lost ({_pct(hours / total, 0)}).")
    return notes


# ------------------------------------------------------------------- page

CSS = f"""
*{{box-sizing:border-box}}
body{{font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
color:{INK};margin:0;background:#f6f8fa}}
main{{max-width:1040px;margin:0 auto;padding:32px 24px 64px}}
h1{{font-size:26px;margin:0 0 4px}} h2{{font-size:17px;margin:0 0 12px}}
.sub{{color:{MUTED};margin:0 0 24px}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}}
.tile,.card{{background:#fff;border:1px solid {GRID};border-radius:8px;padding:16px}}
.tile .v{{font-size:26px;font-weight:600}} .tile .k{{color:{MUTED};font-size:13px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}}
.card.wide{{grid-column:1/-1}}
.chart{{width:100%;height:auto}} .ax{{font-size:11px;fill:{MUTED}}} .lbl{{font-size:12px;fill:{INK}}}
table{{width:100%;border-collapse:collapse;font-size:14px}}
th,td{{text-align:right;padding:6px 8px;border-bottom:1px solid {GRID}}}
th:first-child,td:first-child{{text-align:left}} th{{color:{MUTED};font-weight:500}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}}
ul.find{{margin:0;padding-left:20px}} ul.find li{{margin:4px 0}}
.note{{color:{MUTED};font-size:13px;margin-top:24px}}
@media(max-width:760px){{.tiles{{grid-template-columns:1fr 1fr}}.grid{{grid-template-columns:1fr}}}}
"""


def render(sessions: list[Session], episodes: list[Episode], plan: list[PlanTarget],
           title: str = "Robot data collection — program dashboard",
           synthetic: bool = False) -> str:
    hl = m.headline(sessions, episodes, plan)
    weeks = sorted({m.iso_week(e) for e in episodes})
    days = sorted({s.day for s in sessions})
    period = f"{days[0]:%b %d} – {days[-1]:%b %d, %Y}" if days else ""

    tiles = [
        (_num(hl.episodes_accepted), f"accepted episodes ({_pct(hl.plan_attainment, 0)} of plan)"),
        (_pct(hl.yield_rate), "QA yield (accepted / recorded)"),
        (f"{hl.accepted_hours:,.0f} h", "accepted demonstration time"),
        (f"{hl.accepted_per_active_hour:.1f}", "accepted episodes per active robot-hour"),
    ]
    tiles_html = "".join(f'<div class="tile"><div class="v">{v}</div><div class="k">{escape(k)}</div></div>'
                         for v, k in tiles)

    bu = m.burnup(episodes, plan)
    burn_svg = _line_chart([w for w, _, _ in bu],
                           [("Accepted", [a for _, a, _ in bu], BLUE, False),
                            ("Plan", [t for _, _, t in bu], GREY, True)])

    rows = "".join(
        f'<tr><td><span class="dot" style="background:{RAG[t.rag]}"></span>{escape(t.task)}</td>'
        f"<td>{_num(t.accepted)}</td><td>{_num(t.target)}</td><td>{_pct(t.attainment, 0)}</td>"
        f"<td>{_pct(t.yield_rate, 0)}</td><td>{_num(t.last_week_accepted)} / {_num(t.last_week_target)}</td></tr>"
        for t in m.task_status(episodes, plan))
    task_table = ("<table><tr><th>Task</th><th>Accepted</th><th>Plan</th><th>Attainment</th>"
                  f"<th>Yield</th><th>Last week</th></tr>{rows}</table>")

    pareto = m.reject_pareto(episodes)
    pareto_svg = _hbar_chart([(LABEL.get(r, r), n, RED if i == 0 else GREY)
                              for i, (r, n, _) in enumerate(pareto)], w=440, label_w=170)
    dt = m.downtime_pareto(sessions)
    dt_svg = _hbar_chart([(LABEL.get(c, c), h, AMBER if i == 0 else GREY) for i, (c, h) in enumerate(dt)],
                         value_fmt=lambda v: f"{v:,.0f} h", w=440, label_w=170)

    stations = sorted(m.by_group(sessions, episodes, "station"), key=lambda g: g.key)
    low = {g.key for g in m.outliers(stations)}
    st_svg = _hbar_chart([(g.key, g.yield_rate, RED if g.key in low else BLUE) for g in stations],
                         value_fmt=lambda v: _pct(v), w=440, label_w=80)
    skew = m.weekly_reason_trend(episodes, "clock_skew")
    skew_svg = _line_chart([w for w, _ in skew], [("Clock skew", [v for _, v in skew], AMBER, False)],
                           y_fmt=lambda v: _pct(v, 0), threshold=(0.01, "1 % alert"),
                           w=440, h=220)

    find_html = "".join(f"<li>{f}</li>" for f in findings(sessions, episodes, plan))
    banner = ('<p class="note"><b>Synthetic data.</b> Generated by <code>robot-data-ops synth</code> '
              "to demonstrate the pipeline; it does not describe any real program.</p>") if synthetic else ""

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><style>{CSS}</style></head>
<body><main>
<h1>{escape(title)}</h1>
<p class="sub">{period} · {len(weeks)} weeks · {len({s.station for s in sessions})} stations ·
{len({s.robot_id for s in sessions})} robots · {len({s.operator_id for s in sessions})} operators ·
generated {date.today():%b %d, %Y}</p>
<div class="tiles">{tiles_html}</div>
<div class="card"><h2>Needs attention</h2><ul class="find">{find_html}</ul></div>
<div class="grid">
<div class="card wide"><h2>Accepted episodes vs. plan (cumulative)</h2>{burn_svg}</div>
<div class="card wide"><h2>Status by task</h2>{task_table}</div>
<div class="card"><h2>Why episodes get rejected</h2>{pareto_svg}</div>
<div class="card"><h2>Where scheduled time goes (downtime)</h2>{dt_svg}</div>
<div class="card"><h2>QA yield by station</h2>{st_svg}</div>
<div class="card"><h2>Clock-skew rejects, share of episodes per week</h2>{skew_svg}</div>
</div>
<p class="note">Robot utilization {_pct(hl.utilization, 0)} of scheduled time ·
{hl.downtime_hours:,.0f} h downtime · {_num(hl.episodes_recorded)} episodes recorded.
KPI definitions: docs/kpi-definitions.md.</p>
{banner}
</main></body></html>"""
