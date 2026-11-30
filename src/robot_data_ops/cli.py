"""Command-line entry point: ``robot-data-ops {synth,qa,report}``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import metrics, qa, report, synth
from .models import Episode, PlanTarget, Session, read_csv, write_csv


def _load(data_dir: Path):
    sessions = read_csv(data_dir / "sessions.csv", Session)
    episodes = read_csv(data_dir / "episodes.csv", Episode)
    plan = read_csv(data_dir / "plan.csv", PlanTarget)
    return sessions, qa.evaluate(episodes), plan


def cmd_synth(args) -> int:
    sessions, episodes, plan = synth.generate(weeks=args.weeks, seed=args.seed)
    out = Path(args.out)
    write_csv(out / "sessions.csv", sessions)
    write_csv(out / "episodes.csv", episodes)
    write_csv(out / "plan.csv", plan)
    print(f"wrote {len(sessions)} sessions, {len(episodes)} episodes, "
          f"{len(plan)} plan rows to {out}/")
    return 0


def cmd_qa(args) -> int:
    _, episodes, _ = _load(Path(args.data))
    total = len(episodes)
    acc = sum(e.accepted for e in episodes)
    print(f"{acc:,} / {total:,} episodes accepted ({acc / total:.1%})\n")
    print(f"{'reject reason':<24}{'count':>8}{'cum %':>8}")
    for reason, n, cum in metrics.reject_pareto(episodes):
        print(f"{reason:<24}{n:>8,}{cum:>8.0%}")
    return 0


def cmd_report(args) -> int:
    sessions, episodes, plan = _load(Path(args.data))
    html = report.render(sessions, episodes, plan, synthetic=args.synthetic)
    Path(args.out).write_text(html, encoding="utf-8")
    print(f"dashboard written to {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="robot-data-ops", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("synth", help="generate a synthetic dataset")
    s.add_argument("--out", default="data")
    s.add_argument("--weeks", type=int, default=8)
    s.add_argument("--seed", type=int, default=7)
    s.set_defaults(func=cmd_synth)

    q = sub.add_parser("qa", help="run the QA gate and print the reject Pareto")
    q.add_argument("--data", default="data")
    q.set_defaults(func=cmd_qa)

    r = sub.add_parser("report", help="build the HTML program dashboard")
    r.add_argument("--data", default="data")
    r.add_argument("--out", default="report.html")
    r.add_argument("--synthetic", action="store_true", help="add a synthetic-data banner")
    r.set_defaults(func=cmd_report)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
