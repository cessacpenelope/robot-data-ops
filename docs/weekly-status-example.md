# Weekly status: week 44 (example, written from the sample dashboard)

**Overall: 🟡 Amber.** Floor-wide we're at **103 % of plan** (27.9k accepted
episodes, 315 h). But **fold_towel is red**, and it's the task the policy team
called out as their biggest gap.

## Decisions needed

1. **Move 2 more stations onto fold_towel for weeks 45–46** (from open_drawer,
   which is at 111 % of plan). Expected effect: back to ~100 % pace within two
   weeks. *Ask: policy team to confirm the task-mix change is acceptable.*
2. **Approve hot-spare budget for robot faults.** Faults are 65 % of all
   downtime (46 of 70 h).

## Status by task

| Task | Plan to date | Last week | Yield | |
|---|---|---|---|---|
| fold_towel | 86 % | 695 / 830 | 68 % | 🔴 hardest task; operator failures dominate |
| sort_parts | 101 % | 676 / 760 | 73 % | 🟡 on plan overall, slipping on pace |
| pick_place_bin | 107 % | 805 / 820 | 81 % | 🟢 |
| open_drawer | 111 % | 818 / 790 | 83 % | 🟢 capacity available to shift |
| handover_tool | 110 % | 838 / 800 | 81 % | 🟢 |

## What happened

- **Clock-sync regression on R-106 (resolved).** Peaked at 10 % of episodes in W42;
  0 % since the fix at the end of W42. Follow-up: 1 % daily alert on clock skew (risk R3).
- **ST-04 wrist camera.** The station's yield is 72 % against a floor average of
  77 %, driven by missing left-wrist streams. Cable replacement scheduled
  Tuesday; the station runs open_drawer (least sensitive) until then.

## Next week

- Task-mix change for fold_towel (pending decision 1)
- ST-04 camera fix and 50-episode verification run
- Draft QA threshold review with data eng (frame-drop rule)
