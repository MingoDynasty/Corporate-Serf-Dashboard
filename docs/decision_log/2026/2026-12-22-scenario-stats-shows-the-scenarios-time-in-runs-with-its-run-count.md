# 2026-12-22: Scenario Stats Shows The Scenario's Time In Runs With Its Run Count

Status: Accepted

Scenario Stats now says how long the scenario's runs took and how many there
were, where it gave the count alone. The time comes first, because a list of
the most played scenarios is expected to rank by it. The count stays in view,
because nothing else on the page shows it. A scenario with no runs has no such
line.

**Superseded in part (2026-12-23).** [A screen reader hears the hover from words in the value](2026-12-23-a-screen-reader-hears-a-values-hover-from-hidden-words-in-the-value.md):
NVDA never read the hover from the box dmc wraps the text in, so the tab stop is
on the text again and the text ends on the hover's words, hidden. The line, its
copy and its hover stand.

**Ruling and delivery.** TD3 of the definition of time proposal,
[#491](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/491),
ratified by the maintainer on 2026-12-22 at `d67b363b`: "Ratify all five".
The row was amended in review. The maintainer first leaned to the time alone,
with the count in a hover, and after the first reviews chose to keep the count
visible on both cards.
Built in
[#492](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/492). Current behavior is in
[run_history.md](../../specs/run_history.md#scenario-stats).

**The line.** `Total: ` in bold, then the readout over every run of the
scenario: `3 hr 8 min in 188 runs`, `at least 56 min in 74 runs` or `unknown
time in 22 runs`, and `1 run` for one. Its hover opens on hover and on keyboard
focus, and reads `Time in runs leaves out pauses, restarts, freeplay and breaks
between runs.` With a run of no length it adds `17 runs have no recorded
length, so this is a minimum.`, or `so the total isn't known.`

**Why.**

- **The time matches what comes next.** Home is expected to list the most
  played scenarios by time, and opening one should show the figure that ranked
  it.
- **It says what a count can't on longer scenarios.** Air CELESTIAL No UFO
  Medium is 8th by time and tied for 28th by runs: 69 runs, 2 hr 12 min.
- **The count is the exact one of the two.** 85 of the maintainer's 886
  scenarios read `at least` or `unknown time`. The playlist tables' Runs column
  sorts, so a player who opens a scenario from a row that reads 188 finds 188.
- **The cost:** on most scenarios the two numbers are close. The median run
  lasts 50 to 62 seconds on 86% of the 850 scenarios with a measured length.

**Measured at the build,** headless Edge, light and dark, at 3,840, 2,560,
1,920, 1,536, 900 and 460 px: `Total: 3 hr 8 min in 188 runs` is 175 px of the
card's 244 px, and `Total: at least 56 min in 74 runs` is 195 px. In the four
scenarios measured, with and without a category, the new line changes the top
row's height at no width. The row is as tall as on `main` from 1,536 px up, and
18 px shorter at 900 and 460 px, where the latest-run card has a line of its
own and [its floor is 18 px lower](2026-12-22-the-latest-run-card-shows-the-scenarios-time-in-runs-in-its-session.md).
A line such as `at least 20 hr 24 min in 1,234 runs` takes a second line
without clipping, and raises the row only at 460 px, where every card takes a
line of its own: by 20 px.

**In the code.** `get_scenario_time_in_runs` takes the time and the count from
one copy of the scenario's runs. `time_in_runs_readout`, in
`source/components/latest_run_card.py`, draws the readout and its hover for
this card and the latest-run card. The tab stop is on the box dmc wraps the
text in, through `boxWrapperProps`, because that box is what dmc's tooltip
describes: with focus on the text inside it, the hover opens and a screen
reader hears nothing of it.

**Rejected.**

- **`Total: 188 runs · 3 hr 8 min`.** It doesn't say what the time covers. The
  maintainer read the same form on the latest-run card as time that could
  include breaks.
- **The time alone, or the count alone,** each with the other in a hover.

**What this changes.**
[2026-10-20](2026-10-20-scenario-stats-leads-with-the-typical-score.md): Total
runs becomes the time in runs with the count, and `No runs yet` stands alone
where it sat over `Total runs: 0`.
