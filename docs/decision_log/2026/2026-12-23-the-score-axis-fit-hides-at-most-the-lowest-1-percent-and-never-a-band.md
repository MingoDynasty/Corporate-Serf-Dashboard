# 2026-12-23: The Score Axis Fit Hides At Most The Lowest 1% And Never A Band

Status: Accepted

One far lower run, usually an early attempt, can stretch the Run History chart
until all the others sit in a thin band. A player can now have the chart leave
up to the lowest 1% of its runs out of view, when that narrows the range of
scores shown by at least 15%. The personal best, the typical score's bands and
the newest 20 runs always stay in view, even where that leaves a chart
stretched. No run, score or saved file changes.

**Ruling and delivery.** SA4 of the score axis fit proposal,
[#490](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/490),
ratified by the maintainer on 2026-12-23 at `51259696`: "I ratify all three".
Their goal, 2026-12-22: "PBs are generally useful to show, and the bands of the
chart (e.g. Middle 80%) are useful to show. But the few runs that fall below 1%
are less useful to show, especially if there are only a few of them, and
especially if hiding them would make the rest of the chart easier to read."
Built in
[#495](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/495).
Current behavior is in
[run_history.md](../../specs/run_history.md#the-fitted-view). The switch is
[SA2's entry](2026-12-23-the-fit-to-most-runs-switch-starts-off-and-its-default-never-changes.md),
and the note and arrows are
[SA3's](2026-12-23-runs-below-a-fitted-view-get-a-note-and-arrows-that-hover.md).

**The rule,** `fit_score_axis` in `source/plot/score_axis_fit.py`, a pure
function of heights.

- The runs that may go are the lowest 1% of the plotted runs, rounded up, less
  any of the newest 20. So a chart of 20 runs or fewer is always whole.
- The low end of the view is the lowest of everything else drawn: the other
  runs, the typical score's line and both bands, faded stretches included, and
  the PB and threshold lines. What is switched off isn't drawn and holds
  nothing.
- There is a fit only if the height from there to the top of everything drawn
  is at most 85% of what it would be with every run. No height is no fit.
- The bottom edge is 5% of that height below the low end. **A run is hidden
  when its score is under the edge, and nothing else decides it.** The note and
  the arrows take this one set. An earlier version compared a second time and
  drew an arrow for a run still in view.
- The scores are read in the order played, never the order drawn. Score vs
  Time draws a new PB after the runs that tie it in the same second, so
  counting back along the trace could take the wrong runs for the newest 20.

**Why the bands hold the chart open.** The maintainer turned down two earlier
rules for this. Both got most of their height by cutting the start of a band,
and nothing on the chart said so. The price is a chart the fit can't help. On
B180T Voltaic Easy, one of the two that started this, the range gets only 18%
narrower: its Middle 80% starts at run 10 and counts the same two early runs
that stretch the chart, so the band reaches almost as low as they do. That is
the rule working. **Last 50 runs** is the better tool there.

**Why the newest 20 stay.** They are the runs the typical score counts, and a
run must not vanish as it lands. In the 90 days replayed for the proposal that
would have happened twice.

**Why rank lines don't hold it open.** The nearest rank under the runs is often
far below them, and a view held open for it would undo the fit whenever a
benchmark is selected. So a rank line under the edge goes out of view, as on a
zoom, and a far lower rank is never the reason for a fit either. **Show all
ranks** asks for every rank, so there they count. Rank lines always count at
the top.

**Why one accuracy target has to stay.** The player turned the targets on, and
the chart gives a reason whenever it has none to show. A fit that took the last
one out of view would leave neither.

**Why 1%, and 15%.** 1% is the maintainer's figure. It is one run on most
charts, since it rounds up: one for up to 100 plotted runs, two for up to 200.
15% is the author's judgment. On the maintainer's stats the rule acts on 12 of
71 scenarios, and at 10% it would act on 17, at 20% on 6, and at 25% on 3. The
numbers are constants with no control of their own, so a later release can
change them without touching a stored choice. The switch's help text states
them and changes with them.

**Score vs Sensitivity is never fitted.** That mode compares sensitivities, and
a low one is the comparison's result, not a stray run.

**Turned down before this rule.**

- **SA1: under Q1 - 1.5 IQR, at most 10% of the runs, for 25% narrower.** It
  brought near misses back into view and kept the rank just passed. The
  maintainer: "This seems quite complicated." It cut a band on 5 of the 6 charts
  it fitted.
- **The lowest 5%, never the newest 20.** It cut a band on 34 of the 49 charts
  it changed.
- **A statistical test for an outlier, with the bands whole.** It acts on 12
  charts too, 11 of them the same, for one more term to explain.
- **Hiding runs by date**
  ([#469](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/469))
  **or by hand**
  ([#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480)).
  Both closed unmerged. Age is the wrong test, and an excluded run is a second
  kind of run every figure has to account for. The maintainer, closing the
  second: "it is mostly simply a chart problem".
- **A broken axis, or low runs drawn at the bottom edge as ordinary points.**
  Both misstate a run's height.

**Evidence and its limits.** Measured on the maintainer's stats folder, 10,860
runs with the newest from 2026-12-12, at Last 100 runs over the 71 scenarios
played in 90 days with 10 runs or more. One run is hidden on each of the 12
charts, and 9 of the 12 are among the first five ever played of their
scenario. The range gets 45%, 38% and 34% narrower on three, and 16% to 21% on
the other nine. The build's rule and the prototype's gave the same view and the
same hidden runs on 1,115,321 random charts, with no promise broken. One
player's history says little about others'.
