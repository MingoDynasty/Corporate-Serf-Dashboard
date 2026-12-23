# 2026-12-22: Time In Runs And Session Length Each Have Their Own Total

Status: Accepted

The app has two lengths of play: how long the runs took, and how long a
session lasted with its breaks. Each can be added up, under its own name, and
time in runs is the one the app leads with. A total always says which of the
two it is, because on the same play they are about two to one apart. Only
time in runs is on screen so far.

**Ruling and delivery.** TD2 of the definition of time proposal,
[#491](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/491),
ratified by the maintainer on 2026-12-22 at `d67b363b`: "Ratify all five".
Before that, the maintainer: "I think both definitions are useful. We just
need to be careful where we use each definition." It replaces the proposal in
[#473](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473),
closed unmerged, which allowed only one kind of total.
Built in
[#492](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/492). The rules as the app applies them are in
[sessions.md](../../specs/sessions.md#time-in-runs).

**The rule.** Time in runs is the sum of run lengths. Time in sessions is the
sum of session lengths, breaks included. A figure about what was played uses
the first, and a figure about how long the player sat down to train uses the
second.

| Where | Which |
|---|---|
| A scenario's total, lifetime or in one session | time in runs |
| Most played scenarios | time in runs |
| One session | session length |
| A day, a week, a calendar | time in runs first, time in sessions as an optional second |
| A lifetime total | time in runs first, time in sessions as an optional second |

1. A total always says which it is, `in runs` or `in sessions`. It is never
   labelled just "time".
2. One list or chart uses one of them. Where both appear on a page, each has
   its own label.
3. The two are never divided into a share, such as "50% active". The rest of a
   session includes restarts and results screens, so a share would read normal
   practice as wasted time.

Nothing is built for time in sessions until a page shows it. Home's own
proposal decides whether Home does. Reserved for that page: the label `Time in
runs`, `{duration} in sessions` and the label `Time in sessions`.

**Why time in runs leads.**

- **It doesn't depend on a limit the app picked.** A break of more than 30
  minutes ends a session, and the total moves with that limit. Measured
  2026-12-22 on the maintainer's 10,860 runs:

  | Break limit | Sessions | Time in sessions | Time in runs, of runs with a length |
  |---|---|---|---|
  | 10 min | 507 | 305 h | 171 h |
  | 30 min, as shipped | 375 | 341 h | 171 h |
  | 60 min | 340 | 366 h | 171 h |

- **It splits by scenario.** Every run belongs to one scenario, so any set of
  runs divides between its scenarios with nothing left over. A break between
  two scenarios belongs to neither.

**What a session's length is.** A span between runs, not a record of sitting
there. It misses whatever came before the first run and after the last, and it
counts a break of up to 30 minutes even if the player walked away. When the
first run's start isn't known it begins at that run's end: 37 of the 375
sessions, none since 2021.

**Rejected.**

- **Time in runs as the only total,** as #473 had it. "How long have I
  trained?" can fairly mean either.
- **Runs plus gaps of up to 2 minutes.** It needs a second limit beside the 30
  minutes, and a hover to explain it.
- **The label "Time played".** Players would compare it with their Steam
  hours. From May to October the game was open for 75.6 hours, and 25.9
  of them were in runs (measured in #473).

**What this changes.** The session row's hover, set in
[2026-10-12](2026-10-12-the-run-list-is-a-second-column-beside-the-chart.md),
now says that a session's length includes pauses and breaks, since a second
length without them is on the page.
