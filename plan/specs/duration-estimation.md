# Personalized duration estimation implementation plan

**Status** — Implemented on `feat/duration-estimation`

**Goal** — Give students a useful assignment duration from day one and adapt future estimates as they confirm how long their work took.

**Architecture** — Run a pure TypeScript estimator in the existing React app. Add Task passes the chosen duration to the existing scheduler. Completion records supply personal history through the existing browser store. The estimator can later move behind an API with the same inputs and output.

**Spec** — The product behavior below is the proposal for this feature. The [modeling question](../questions.md) and [prototype walkthrough](../../web/README.md) provide project context.

## Product behavior

- For an assignment without milestones, show a field for the student's original estimate in active minutes before showing a personalized suggestion. Keep the existing hours and minutes fields. The guess remains optional when the form already has an instruction-based fallback.
- With little comparable history, use the original guess. With enough history, show a suggested duration and allow the student to keep or override it. Explain an adjustment with a short line such as “Based on your completed assignments in this course.”
- Keep the existing milestone estimate path, including partially finished milestones. Keep the existing instruction-based placeholder for assignments without a guess. Events and other tasks continue through their existing paths.
- Use the existing progress dialog for scheduled sessions and off-calendar work. On finishing a learnable assignment, prefill a confirmation with total logged minutes and let the student correct it for unlogged work, or finish without contributing a duration record. A duration labeled as confirmed represents all active work on the assignment.
- Apply a new correction to assignments at creation. Preserve existing schedule-fit rules and in-progress re-estimation, including the ability to adjust an active task manually.
- This version uses per-browser history. Deployment, shared accounts and history, advanced ML, and changes to scheduling policy are outside this feature.

## Proposed estimator defaults

1. Match completed assignments by course using trimmed, case-insensitive names. Only use records with an explicit original student estimate, a positive confirmed total, and a completion time at or before the prediction snapshot. Ignore demo records and count at most one record per assignment ID.
2. With fewer than two qualifying records, return the original estimate using the app's usual five-minute rounding. Otherwise take the median of actual / original estimate. Use the mean of the two middle ratios for an even number of records.
3. Clamp the median ratio to 0.5–2.0. Blend it toward 1 with weight n / (n + 3), where n is the number of qualifying records. Round only the final scheduling duration with the existing engine rule. For example, three earlier guesses of 80 minutes with actuals of 80, 120 and 240 minutes have a median ratio of 1.5. The blend yields 1.25, so a new 80-minute guess suggests 100 minutes.
4. The minimum history, bounds, and blend are proposed product defaults. Name and test them in the estimator so the team can adjust them as normal product feedback comes in.

## Review focus

- Old browser state lacks a trustworthy original guess or confirmed total. Load it normally and leave it out of the correction.
- Milestone durations can describe remaining work. Keep them on the current path so a partial estimate is never compared with a full actual.
- An override changes the scheduled time. Keep it out of the ratio denominator.
- Confirmed totals can include unlogged work. Preserve session totals and report the confirmed assignment total when available.
- A stale feedback dialog can reference an assignment that is already complete. Recheck task and session state at commit time before incrementing minutes or recording completion.

## Implementation sequence

### 1. Preserve the training inputs and add the estimator

**Files** — `web/src/domain/types.ts`, new `web/src/domain/durationEstimate.ts`, new `web/src/domain/durationEstimate.test.ts`.

- [x] Add optional `originalEstimateMin` on `Task` and `CompletedRecord`, and optional `confirmedActualMin` on `CompletedRecord`. Keep existing estimates and logged totals for their current uses. Use optional fields so current localStorage data loads without a version bump. Leave missing historical values absent.
- [x] Implement `estimateAssignmentDuration(originalEstimateMin: number, course: string, history: readonly CompletedRecord[], asOf: number): { minutes: number; historyCount: number }`. Accept finite positive whole-minute guesses from the form. Keep the calculation independent of React and the store. Use the result to distinguish a student estimate from a personalized suggestion.
- [x] Test zero and one qualifying record, the 80 → 100 example, an even-sized median, both clamps, invalid numeric values in history, and exclusions for demo data, legacy data, other courses, later completions, and duplicate assignment IDs. Test that an unchanged input array is safe to reuse.
- [x] Run `./scripts/test.sh web/src/domain/durationEstimate.test.ts`.

### 2. Wire the prediction into Add Task

**Files** — `web/src/flows/addTaskForm.ts`, `web/src/flows/addTask.tsx`, `web/src/flows/validation/flow1.test.tsx`.

- [x] Give the form one shared calculation for the preview and submit path. Accept an explicit positive, finite whole-minute guess via the existing hours and minutes inputs. For assignments without milestones, use the guess when present and the current instruction placeholder when absent. When a personalization suggestion is shown, offer the existing override input so the student can enter their own planned duration.
- [x] Save the student's raw guess separately from the initial prediction and chosen scheduled duration. Keep `predictedMin` and `prediction.minutes` equal to the initial suggestion for this path. Set `needMin` and `totalMin` to the minutes the student chooses to schedule. Use the existing prediction metadata to record the source, raw guess, and history count. For repeated assignments, initialize occurrences created in the same save with the same snapshot.
- [x] Test that a cold-start estimate schedules the student's duration, a qualifying history produces the same suggestion in the form and stored prediction, and an override changes the calendar allocation while keeping the original guess and suggestion. Run the existing milestone, recurrence, and fallback tests.
- [x] Run `./scripts/test.sh web/src/flows/validation/flow1.test.tsx`.

### 3. Confirm work at completion and close the loop

**Files** — `web/src/flows/feedback.tsx`, `web/src/domain/engine.ts`, `web/src/domain/engine.test.ts`, `web/src/flows/validation/flow2.test.tsx`.

- [x] On the eligible assignment finish path, ask for total active minutes before committing completion. Prefill previously logged minutes plus the current session. Allow confirmation or editing, finishing without confirmation, and canceling back to the active assignment. Submitting the confirmation creates a confirmed total. Accept positive finite whole minutes. Keep progress-only, skipped, and dismissed sessions outside completion history.
- [x] Pass the optional confirmed total through `completeTask`, copy the original guess into the completion record, and guard against recording the same task twice. Before applying feedback, recheck that the assignment is active and that any referenced session is still planned. Commit the final session and completion together. Preserve the usual logged total in `actualMin`, store any confirmed total alongside it, and prefer the confirmed total in the completion message when available.
- [x] Extend the existing completion tests to cover partial progress, off-calendar work, corrected totals, skipped confirmation, cancellation, and duplicate completion. Add an end-to-end flow that completes two eligible same-course assignments, reloads the saved state, and demonstrates that the next assignment uses their history. Use the demo clock already available in the test helpers.
- [x] Run `./scripts/test.sh web/src/domain/engine.test.ts web/src/flows/validation/flow2.test.tsx`.

## Branch and verification

- [x] At implementation start, create `feat/duration-estimation` from the current clean `main`.
- [x] Use the Node version documented in [web/README.md](../../web/README.md). If the web dependencies are missing, run `npm ci` in `web/`. Run `./scripts/check.sh` from the repo root for lint, typecheck, tests, and production build.
- [x] In the browser, create a no-history assignment, log work from both a session and the task list, finish it, and repeat with a second same-course assignment. Add a third, check the suggested duration, override it, and verify the planned time. Reload the page and confirm the history is retained.
- [x] Review the diff for scope and confirm older browser records are still usable. Update [web/README.md](../../web/README.md) and the active handoff after behavior is verified.

Verification passed in Node 24.22.3. The full check ran 86 tests, and a Chromium run verified the reload and schedule override.
