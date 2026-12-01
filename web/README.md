# Inflow web app (first-draft prototype)

Status: **Proposed.** A first draft of the web app, built on branch `hxu/ui-first-pass`
to make the flows in [plan/uiux/user-flows.md](../plan/uiux/user-flows.md) (the source of
truth for when work gets scheduled) work end to end. It is meant to be built on, not thrown
away. It uses React, TypeScript, and Vite; that choice is proposed in
[decision 0001](../docs/decisions/0001-frontend-react-typescript.md) and is settled when the
team accepts the pull request. The supporting UI rules, and how the app is built, are in
[DESIGN.md](DESIGN.md).

By default there is no backend: data lives in the browser, and a demo clock stands in for
real time. Saving to a backend is proposed and optional; see
[Save to the backend](#save-to-the-backend-optional-proposed).

## Run it

Needs Node 22.22 or newer (the test tools need it; see `engines` in `package.json`).

```bash
cd web
npm install        # once
npm run dev        # then open the address it prints (http://localhost:5173)
```

State is saved in the browser's localStorage; **Reset** in the sidebar restores the sample
data.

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
  Feedback still waiting, temporary relaxations, notification settings, and the demo clock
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
npx vitest run src/domain                  # the scheduling engine only
npx vitest run src/flows/validation        # every step of both flowcharts, through the UI
npm run lint
npm run typecheck
npm run build                              # production files in web/dist
```

The flowchart tests are mapped node by node to the charts in
[plan/uiux/flow-validation.md](../plan/uiux/flow-validation.md).

## What is real and what is a placeholder

The scheduling engine, both flows, and the feedback loop are real and tested. The LLM,
duration predictions, backend, accounts, and clock are not. The full list, with where each
lives in the code, is in [DESIGN.md section 10](DESIGN.md#10-placeholders-and-prototype-limits);
the rules they stand in for are marked in the rule reference of
[user-flows.md](../plan/uiux/user-flows.md#rule-reference).

## Try the flows

The demo clock starts at 8 AM on a weekday. Seed data: three classes (Class events), a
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

1. **End next session** ends the next session that gets a prompt and opens the pop-up
   (in real use it appears the next time the student opens the app, plus a browser
   notification if enabled in Settings).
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
