# Program charter: humanoid teleoperation data collection (template)

> A filled-in example for a fictional program. The structure is the part to reuse.

## Goal

Deliver **N hours of accepted demonstration data per task family** to the
manipulation-policy team by the training freeze date, at or above the agreed
quality bar, within the collection budget.

## Why now

The policy team's next training run is scheduled for the freeze date. Data
that arrives late misses that run, and the next one may be weeks away.

## Scope

| In | Out |
|---|---|
| Teleoperated collection on the robot fleet at one site, 5 task families | Simulation and synthetic data |
| QA gate, ingestion, dataset versioning hand-off | Model training and evaluation |
| Operator hiring, training and scheduling | Robot hardware design changes (tracked as dependencies) |

## Success criteria

1. Plan attainment ≥ 100 % per task family at freeze (see `kpi-definitions.md`).
2. QA yield ≥ 75 % floor-wide, with no single station more than 5 points below the floor average.
3. Utilization ≥ 80 % of scheduled robot time.
4. Zero safety incidents. Any incident stops collection at that station until it has been reviewed.

## Milestones

| # | Milestone | Exit criteria |
|---|---|---|
| M0 | Station bring-up | All stations pass calibration and a 50-episode dry run with ≥ 90 % yield |
| M1 | Pilot (2 weeks, 60–75 % of target) | QA rules agreed with the policy team; first dataset version delivered |
| M2 | Ramp (weeks 3–5) | Weekly target at 100 %; operator training curriculum stable |
| M3 | Steady state | Tasks green for 2 consecutive weeks |
| M4 | Freeze | Final dataset version signed off by the policy team |

## Operating rhythm

- **Daily (15 min):** site lead + QA. Yesterday's yield by station; robots down; today's staffing.
- **Weekly (45 min):** program review using the dashboard. RAG per task, top 3 reject reasons, top downtime cause, decisions needed.
- **Bi-weekly:** dataset hand-off review with the policy team. Is the data still what the model needs?

## Key dependencies

- Robot platform team: fault rate and spares lead time
- Data engineering: ingestion throughput, QA tooling
- Policy / ML team: task definitions, acceptance criteria, task-mix changes
- Facilities and safety: station layout, safety sign-off
