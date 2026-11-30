# robot-data-ops

[![tests](https://github.com/cessacpenelope/robot-data-ops/actions/workflows/tests.yml/badge.svg)](https://github.com/cessacpenelope/robot-data-ops/actions/workflows/tests.yml) ![python](https://img.shields.io/badge/python-3.10%2B-01707e) ![dependencies](https://img.shields.io/badge/dependencies-none-01707e)

**Program-management tooling for humanoid-robot teleoperation data collection.**

Teams teaching humanoid robots by demonstration run a collection floor:
operators teleoperate robots through tasks, and every recorded episode either
becomes training data or gets thrown away. The program question is always the
same: *will we have enough good data, for the right tasks, in time for the next
training run? And if not, what should we fix first?*

This repo answers that question from raw floor logs. It applies a QA gate to
every episode, computes the program KPIs and builds a one-page dashboard that
ends with a plain-language **"Needs attention"** list.

![Program dashboard built from the synthetic sample data](docs/img/dashboard.png)

*Built from synthetic data (see [below](#about-the-data)).
[Open the HTML version](examples/dashboard.html).*

## What it does

| Step | Module | Output |
|---|---|---|
| Load session and episode logs (plain CSV) | `models.py` | typed records |
| QA gate: task success, sensor streams, frame drops, clock skew, duration | `qa.py` | accepted / first reject reason per episode |
| KPIs: plan attainment, yield, throughput, utilization, Paretos, outliers | `metrics.py` | one definition per number |
| Dashboard + automatic findings | `report.py` | a single self-contained HTML file |

The library has no runtime dependencies beyond the Python standard library.
You can run it anywhere, and the report opens offline or as an email attachment.

## Quick start

```bash
pip install -e ".[dev]"
robot-data-ops synth --out data            # 8 weeks of synthetic floor data
robot-data-ops qa --data data              # yield + reject Pareto in the terminal
robot-data-ops report --data data --out report.html --synthetic
pytest                                     # 23 tests
```

## The program side

The code is half of the job. The other half is how the program runs on these numbers:

- [**KPI definitions**](docs/kpi-definitions.md): one definition per number, with owners and RAG rules
- [**Program charter**](docs/program-charter.md): goal, scope, success criteria, milestones, operating rhythm
- [**Risk register**](docs/risk-register.md): each risk tied to the dashboard signal that warns about it early
- [**RACI**](docs/raci.md): who decides QA thresholds, task mix, dataset sign-off
- [**Weekly status example**](docs/weekly-status-example.md): the dashboard turned into decisions for leadership

## Design choices

- **First failing rule wins.** Each rejected episode counts for exactly one
  reason, so the Pareto adds up and "fix the top bar" is a real instruction.
- **Outliers name the reason that stands out, not the most common one.**
  Operator task failure tops every station's list. The useful signal is the
  reason a station or robot has *more of* than the rest of the floor (for
  example, ST-04's missing wrist-camera stream).
- **RAG uses the worse of cumulative attainment and last week's pace.** An
  early lead can hide a task that is falling behind now.
- **Thresholds are configuration, not code.** Changing the frame-drop limit
  changes every number on the dashboard, so it should be a reviewed decision.

## About the data

Real collection logs are proprietary, so `robot-data-ops synth` generates a
seeded, realistic floor: 5 stations, 8 robots, 18 operators, 5 tasks and
~36k episodes over 8 weeks. It includes the kinds of problems real programs hit:

- an operator learning curve
- a hard deformable-object task (`fold_towel`) that falls behind plan
- a flaky wrist camera on one station
- a clock-sync regression on one robot that lasts about a week and a half
- downtime dominated by robot faults

The dashboard is expected to find all of these on its own, and it does.

## Roadmap

- Daily alerting (clock skew / missing streams > 1 %) instead of weekly review
- Per-operator learning curves, to support training and staffing decisions
- Forecast to the freeze date from the current pace, by task
- Read directly from a data lake (Parquet) instead of CSV

## License

MIT. Built by [Penelope Cessac](https://penelopecessac.fr).
