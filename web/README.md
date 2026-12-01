# Inflow web app (first-draft prototype)

Inflow is the browser app for adding assignments, planning work sessions, and
reporting progress. It uses React, TypeScript, and Vite. The app stores state in the
current browser and follows the real time, with buttons that jump the clock ahead so you can try session feedback immediately.

Saving to a backend is proposed and optional, and off by default; see
[Save to the backend](#save-to-the-backend-optional-proposed).

## How the app is organized

| Location | What it does |
|---|---|
| [`src/App.tsx`](src/App.tsx) and [`src/views/`](src/views/) | App navigation and screens, including Tasks, Weekly Plan, and Settings. |
| [`src/flows/`](src/flows/) | Connects Add Task, schedule changes, and session feedback to the app's rules. |
| [`src/domain/`](src/domain/README.md) | Holds the duration estimator, scheduling engine, and shared data types. |
| [`src/state/`](src/state/) | Saves browser state, provides demo data, and (when switched on) saves to the backend. |
| [`src/components/`](src/components/) and [`src/ui/`](src/ui/) | Shared editors, controls, and dialogs. |

See [DESIGN.md](DESIGN.md) for the data model and UI rules.

## Run it

Use Node.js 24.22.3, the version used for verification. See `engines` in
[package.json](package.json) for the supported versions. From the repository root:

```bash
cd web
npm ci
npm run dev
```

Open the address printed by Vite, usually `http://localhost:5173`. State is saved
in this browser. **Reset** in the sidebar replaces it with the demo data.

## Save to the backend (optional, proposed)

Proposed on branch `feat/backend-fastapi`, with the backend in [backend/](../backend/README.md).
Off by default: without the setting below, the app behaves exactly as described above.

```bash
# terminal 1: the backend
cd backend && uv run fastapi dev app/main.py

# terminal 2: the web app, with saving switched on
cd web && cp .env.example .env.local     # once; then set VITE_SYNC=on in .env.local
npm run dev
```

With `VITE_SYNC=on`, tasks, the calendar, finished-assignment records, and preferences are
loaded from the server when the app starts and saved to it after every change. A line in the sidebar shows "Saving…",
"All changes saved", or "Not saved" with a **Try again** button. If the server cannot be
reached, changes stay in the browser and are sent when it is back.

What to know:

- The scheduling engine still runs in the browser. The server stores what it decided.
- Tasks, calendar blocks, finished-assignment records, and preferences go to the server.
  Feedback still waiting, temporary relaxations, notification settings, and the clock
  stay in the browser.
- The backend keeps data in memory, so it forgets everything when it restarts (which
  `fastapi dev` does on every code change). The app notices and sends everything again.
- There are no accounts: everyone using the same backend shares one plan.
- The code is in `src/state/api.ts` (the only file that calls the server) and
  `src/state/sync.ts` (what to send and when). `src/state/store.ts` is unchanged.

## Check it

From the repository root, `./scripts/check.sh` runs every check: lint, typecheck,
tests, and a production build. Inside `web/`:

```bash
npm test                                   # all tests (Vitest)
npx vitest run src/domain                  # estimator and scheduling engine tests
npx vitest run src/flows/validation        # every step of both flowcharts, through the UI
npm run lint
npm run typecheck
npm run build                              # production files in web/dist
```

The flowchart tests are mapped node by node to the charts in
[plan/uiux/flow-validation.md](../plan/uiux/flow-validation.md).

## Prototype behavior

The scheduling engine and feedback flows run in the browser. Personal estimates use
confirmed assignment totals stored in that browser. The instruction-based estimate
and assistant features use templates. The app keeps its clock in local storage; it follows the real time.
See [the prototype limits](DESIGN.md#10-placeholders-and-prototype-limits).

### Try personal duration estimates

1. In a course with no personal history, add a class assignment without milestones.
   Enter **1 hour and 20 minutes** as your estimate.
2. In **Tasks**, click **Log progress** for the assignment. Enter **120 minutes**, set
   progress to **100%**, then choose **Confirm and finish** with **120** as the total.
   Repeat with a second assignment in the same course.
3. Create a third assignment in that course and enter the same **80-minute** guess.
   The app suggests **95 minutes**. Enter a **75-minute** override before saving to
   use that duration as the scheduling target. Task Details shows both numbers.

Only completions with an original guess and confirmed total count toward
personalization. Demo data does not count. The history stays in the current
browser across reloads. [Estimator implementation and tests](../plan/specs/duration-estimation.md)

## Try the flows

The clock follows the real time; sample data is laid out around the moment it is first made
(or reset). Seed data: three classes (Class events), a
gym routine and a dentist appointment (anchored events), laundry (weekly on Sat or Sun,
10 AM to 8 PM), and five other floating tasks already scheduled.

**Flow 1: adding a task** (Add task, any page)

1. *Anchored task.* Click an empty slot on **Weekly Plan**, or Add task then **Anchor it: pick a time**.
   Overlap a blue block or the gym: you are asked to move it or keep both. Moving the gym
   opens its edit pop-up (this event or all of them). Overlapping a class asks nothing.
2. *Assignment.* Add task, **Let it float**, **Class assignment**. Paste
   instructions: Inflow shows a placeholder estimate. Milestones are optional:
   **Generate milestones** (numbered lines become milestones), open the assistant, and try
   "break it into smaller steps". Add it.
3. *Does not fit.* Add an assignment with 12 hours due tomorrow. The warning dialog
   offers later work hours and a smaller deadline buffer, for one task, a week, or for
   good, and previews whether it then fits. Or choose **Schedule what fits** (tasks that
   can be split) or **Leave unscheduled** to see the other end states.
4. *Not an assignment.* Choose **Not an assignment**, set the earliest and latest time and
   the minutes. It is not splittable by default. Try repeat: weekly on Mon, Wed, Fri
   between 5 and 9 PM; weekly on Sat or Sun ("any one of them"), every 2 weeks; or monthly
   on the last Friday.
5. *Move and anchor.* Drag a blue block. It is anchored at the new time. Click it and choose **Let it float** to undo.
   Drag the gym or a class too: a repeating event asks whether to move just this one or the whole series.
6. *Work late.* In Settings, set work hours to 10 AM until 3 AM (next day), or all 24
   hours. Sessions can then run past midnight.

**Flow 2: after a session** (Prototype controls in the sidebar)

1. **End next session** jumps the clock ahead to the next session that needs
   feedback and opens its dialog.
2. Assignment: enter the minutes spent; **0** greys the session out and reschedules it.
   Otherwise, check which milestones are done (or, without milestones, set the slider).
   Finish none to see the "smaller milestones" pop-up. Finish the last one to see "Is the
   whole assignment finished?".
3. A task that is not an assignment asks "Done?" only after its last session. Answer
   **Not yet**, enter the minutes left, and pick **Extend timeslot**, **Continue now**, or
   **Finish later**. Change its usual duration by hand on the Tasks page (this one or all
   upcoming). Anchored events and classes never prompt.
4. **+1 day** lets prompts stack up. The X or Esc leaves the stack; **Skip for now**
   skips one. Until answered, the schedule assumes the session happened.
5. **Tasks**, then **Log progress**, reports work done outside a planned session.
