# Planner domain logic

This folder holds the rules behind the planner. It estimates how much time an
assignment may take, finds calendar space for the work, and updates the plan
after a student reports progress.

## How the code is organized

| File | Responsibility |
|---|---|
| [`durationEstimate.ts`](durationEstimate.ts) | Calculates a suggested duration from the student's original guess and confirmed completions in the same course. It takes its inputs as arguments. |
| [`engine.ts`](engine.ts) | Fits work into available calendar slots, adjusts the plan after feedback, and records completed assignments. |
| [`types.ts`](types.ts) | Defines the shared task, calendar block, completion record, and app state types. |
| [`repeat.ts`](repeat.ts) and [`util.ts`](util.ts) | Convert repeat form values and provide shared time, date, and formatting helpers. |
| [`assistant.ts`](assistant.ts) | Provides template-based milestone suggestions and instruction-based estimates in the prototype. |

## How duration moves through the app

[Add Task](../flows/addTask.tsx) passes the student's guess and prior completions
to the estimator. The scheduler uses the suggested minutes or the student's
override as the planning target. [Feedback](../flows/feedback.tsx) records work
time, and [the browser store](../state/store.ts) persists the completed records.

- `Task.originalEstimateMin` is the student's original guess. Later overrides
  preserve this value.
- `Task.predictedMin` is the initial suggestion. `Task.totalMin` is the planning
  target, and `Task.needMin` is the work left to plan.
- `CompletedRecord.actualMin` is the sum of logged minutes.
  `CompletedRecord.confirmedActualMin` is the total the student explicitly
  confirms. The estimator uses the confirmed total.

See the [duration estimation implementation plan](../../../plan/specs/duration-estimation.md)
for the formula and eligibility rules. From the repository root, run the domain
tests with:

```bash
./scripts/test.sh web/src/domain
```
