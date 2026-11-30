# Risk register (example)

Scored 1–5 for likelihood (L) and impact (I). Reviewed weekly; anything scoring
≥ 15 goes into the status report with a named owner and a date.

| ID | Risk | L | I | Score | Early signal (dashboard) | Mitigation | Owner |
|---|---|---|---|---|---|---|---|
| R1 | Hard tasks (deformables, multi-part) never reach target rate | 4 | 4 | **16** | Task amber/red 2+ weeks; yield < 70 % | Dedicated stations and top operators on hard tasks; ask the policy team whether fewer, cleaner episodes are acceptable | Program |
| R2 | Robot fault rate eats scheduled time | 3 | 4 | 12 | Downtime Pareto led by `robot_fault`; utilization < 80 % | Hot spares on site; weekly fault review with the platform team; preventive-maintenance window | Robot platform |
| R3 | Silent sensor regression (clock sync, firmware) corrupts data for days before anyone notices | 3 | 5 | **15** | Clock-skew or missing-stream share > 1 % in a day | QA alert at 1 %; the station stops collecting until cleared; firmware changes go through a 50-episode canary | Data eng |
| R4 | Task definitions change mid-program | 3 | 3 | 9 | Policy team requests a task-mix change | Change control: impact on plan and budget estimated before acceptance | Program |
| R5 | Operator attrition or fatigue lowers quality | 3 | 3 | 9 | Yield by operator trending down; `task_failed` rising | Shift length cap, rotation across tasks, quality bonus tied to yield, not volume | Site lead |
| R6 | Ingestion and storage can't keep up with collection | 2 | 4 | 8 | Ingestion backlog > 24 h | Capacity plan at 1.5× the steady-state rate; backlog shown on the dashboard | Data eng |
| R7 | Safety incident at a station | 1 | 5 | 5 | Near-miss reports | Pre-shift checks, e-stop drills, incident review before restart | Safety |

## Example: how R3 played out in the sample data

Robot **R-106** began failing clock sync in week 41. The clock-skew share went
from ~0 % to 10 % of floor-wide episodes in week 42 before a fix landed at the end of that week.
With the 1 % alert in place, this would have been caught on day one rather
than costing about 780 episodes. That's the argument for the alert, in one chart.
