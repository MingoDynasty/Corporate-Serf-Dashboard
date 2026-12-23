# 2026-12-22: A Total Of Runs Gains Half A Second A Run When Every Run Has A Length

Status: Accepted

Each run's length reads about half a second short, so a total of many runs
would come out minutes low. A total now makes that up, half a second for each
run, as long as every run in it has a length. A total that holds a run with no
length is shown as a minimum and keeps the plain sum, so that it never claims
too much. Each total is therefore worked out from its own runs, and totals
don't have to add up to a wider one.

**Ruling and delivery.** Author-owned in the definition of time proposal,
[#491](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/491),
ratified by the maintainer on 2026-12-22 at `d67b363b`: "Ratify all five".
The maintainer had asked whether the correction was necessary, or whether every
figure could read `at least`, and then took a position: "Keep the half-second
fix".
Built in
[#492](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/492). The rules as the app applies them are in
[sessions.md](../../specs/sessions.md#time-in-runs).

**The error.** A run's end comes from its stats file's name, which drops the
fraction of a second, so each run loses between 0 and 1 second, 0.5 on
average. Measured 2026-12-22 on the maintainer's 10,860 runs:

- The runs with a length come to 169.7 hours instead of 171.1, 86 minutes low.
- VT DotTS Intermediate S5 would read 7 hr 50 min for 474 one-minute runs, not
  7 hr 54 min.
- Of the 45 one-minute scenarios with 50 or more runs, all with a length, 36
  would show minutes that don't match the run count beside them. With the
  correction none do.

**Why on the total and not on the run.** A minimum has to be a true minimum.
The file name only ever drops time, so a plain sum is never too high for that
reason, and a corrected one could be. A total held as a minimum would have to
take the correction out again if the runs carried it. So `time_in_runs` in
`source/kovaaks/play_sessions.py` adds it, and a run's stored start, end and
length stay as the parser reads them, as do the range a length must fall in
and every session length. The cost is that a complete total of 100 runs reads
about a minute less once a run with no length joins it.

**Why totals don't add up.** Whether a total gets the correction depends on
every run it holds. The maintainer's 886 scenario totals come to 171.1 hours,
and their lifetime total to 169.7, 84 minutes less, because the lifetime total
holds the 509 runs with no length. Adding up the scenario totals would carry
the correction into a minimum. So a wider total calls `time_in_runs` on all of
its runs, and never adds up results.

**The display rule.** `format_time_in_runs` in `source/utilities/utilities.py`
words every time in runs, run count included, so no two surfaces can drift.

| The runs | Reads |
|---|---|
| none | nothing |
| all with a length | the corrected total to the nearest minute, `<1 min` under 30 seconds |
| some without a length, a minute or more recorded | `at least` and the whole minutes of the plain sum |
| some without a length, under a minute recorded | `unknown time` |

A minimum never rounds up: 90 recorded seconds beside a run with no length
reads `at least 1 min in 2 runs`. The count always includes the runs with no
length. On the maintainer's folder 801 scenarios read a plain total, 29
`at least` and 56 `unknown time`.

**What error is left.** Where a file's start and pause are right, each run is
off by at most half a second either way, which over 474 runs typically leaves
about 6 seconds. A file with a wrong start or pause stays wrong, such as the
127.7 seconds read from one 60-second run whose `Challenge Start:` repeats the
previous run's.

**Rejected.**

- **`at least` on every figure.** A minimum can't round up or take the
  correction, so it would read under the run count in 95% of 2026's latest-run
  card readings, and stop marking the totals that hold a run with no length.
- **Estimating a run with no length** from its scenario's fixed length. That
  could fill in about 385 of the 509, and the lifetime total would still read
  `at least`.
- **The file's modified time as the end.** It is exact on the maintainer's
  machine, and a copy that resets file times would make it wrong without a
  sign.
- **`Avg TTK:` × `Kills:`.** Runs with no kills have none, and game version
  3.7.0 wrote it wrong in 11 files.
- **The performance file.** Only runs since April 2026 have one.

**What this changes.**
[2026-10-13](2026-10-13-a-measured-time-rounds-to-the-nearest-minute.md): a
time in runs is a third measured time, and one that is a minimum counts whole
minutes gone by. A single run's length keeps its error, so
[the run viewer's Time tile](2026-10-30-the-run-viewers-tiles-are-score-accuracy-shots-fired-reloads-and-time.md)
still has its reason not to read the stats file.
