# KPI definitions

One definition per number, implemented once in `src/robot_data_ops/metrics.py`.
If a number in a status report doesn't match the dashboard, one of them is wrong,
and this page says which.

| KPI | Definition | Why it matters | Owner |
|---|---|---|---|
| **Accepted episodes** | Episodes that pass every QA rule (see below). | Only accepted data reaches training, so this is the program's output. | Program |
| **Plan attainment** | Cumulative accepted ÷ cumulative target, for the weeks with data. | Says whether the dataset will be ready when the model team needs it. | Program |
| **QA yield** | Accepted ÷ recorded. | Every rejected episode is robot time, operator time and storage we paid for and threw away. | Collection ops |
| **Accepted demonstration hours** | Sum of `duration_s` of accepted episodes ÷ 3600. | What the ML team actually asks for: hours of usable demonstration per task. | Program |
| **Throughput** | Accepted episodes ÷ active robot-hours. | Shows collection efficiency regardless of how many stations are open. | Collection ops |
| **Utilization** | Active hours ÷ scheduled hours. | Separates "the floor is slow" from "the floor is idle". | Site lead |
| **Downtime by cause** | Scheduled hours lost, grouped by logged cause. | Tells you which fix gives the most hours back (usually robot faults). | Robot platform |
| **Reject Pareto** | Rejected episodes by first failing rule. | Tells you which fix gives the most data back. | QA / data eng |

## QA rules (in order)

An episode is rejected for the **first** rule it fails, so the Pareto never
double-counts.

1. `task_failed` – the operator marked the demonstration unsuccessful.
2. `missing_stream` – any required stream absent (head camera, both wrist
   cameras, joint states, hand force).
3. `frame_drops` – more than 2 % of expected frames missing.
4. `clock_skew` – more than 20 ms between sensor clocks.
5. `duration_out_of_range` – outside the plausible window for the task
   (an aborted take or a recording someone forgot to stop).

Thresholds live in `QAConfig`. Changing one is a program decision: it goes
through the weekly review and gets a line in the change log, because it moves
every number above.

## Red / amber / green (per task)

A task is graded on whichever is worse: its **cumulative attainment** or its
**pace last week** (accepted ÷ target for that week).

- **Green** ≥ 95 %
- **Amber** 85–95 %
- **Red** < 85 %

Grading on pace as well as the cumulative total catches a task that is falling
behind while an early lead still hides it.
