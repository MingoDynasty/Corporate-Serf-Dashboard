# 2026-12-22: A Run's Time Is Its Play Time

Status: Accepted

A run's time is the real seconds from the start of its timer to its end, with
paused time left out. Restarts, results screens and the countdown before a
run belong to no run, so no total of runs holds them. A freeplay file gets no
length either, because the start written in it belongs to an earlier run.

**Ruling and delivery.** TD1 of the definition of time proposal,
[#491](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/491),
ratified by the maintainer on 2026-12-22 at `d67b363b`: "Ratify all five".
The maintainer had asked whether a run's time can be determined objectively.
Built in
[#492](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/492). The rules as the app applies them are in
[sessions.md](../../specs/sessions.md#run-start-and-run-length).

**It can be measured.** On 2026-12-22, over the maintainer's 10,860 stats
files, the span from `Challenge Start:` to the moment the file was saved was
compared with three other clocks. Paused runs and runs before 2024 are left
out, and performance files begin in April 2026.

| Source | Agrees within | Runs |
|---|---|---|
| `Avg TTK:` × `Kills:`, in the stats file | 25 ms | 6,862 of 6,877 |
| The last event in the performance file | 25 ms | 3,701 of 3,729 |
| The scenario's time limit ÷ its timescale, in the performance file | 50 ms | 3,504 of 3,518 |

So `Challenge Start:` is the moment the timer starts, after the countdown, and
the game saves the file within about 10 ms of the end. The app takes the end
from the file's name, in whole seconds, so its own figure reads up to a second
low. [The half second](2026-12-22-a-total-of-runs-gains-half-a-second-a-run-when-every-run-has-a-length.md)
is where that is made up.

**What the definition settles.**

- **Real seconds, not the scenario's own.** A scenario can run faster or
  slower than real time. 824 of the 3,733 runs with a performance file do, and
  some of those have a time limit of 30 or 120 seconds and last 60.
- **Pauses stay out.** It hardly matters: 13 runs since 2024 were paused, for
  321 seconds in all.
- **Rejected: a run plus the gap before it,** as what the run cost overall.
  The median gap between two runs of one scenario was 26 seconds in 2026, and
  nothing records whether it was a restart, the results screen or a break.

**Freeplay's file.** With the game's Statistics Export on Always, freeplay
writes a stats file too. Its `Challenge Start:` is left over from the last
challenge, so the app could read a wrong length from it: two test files read
24.6 and 35.6 seconds. Its name lacks the ` - Challenge - ` a challenge's has
directly before the timestamp, so `extract_data_from_file` passes
`_run_start_and_length` no start for such a name. The run still loads and
counts, and joins a session by its end. Two consequences are accepted:

- Only the words directly before the timestamp count, so a scenario with
  ` - Challenge - ` inside its own name is read correctly.
- Freeplay on a scenario whose own name ends in ` - Challenge` can't be told
  apart, and its file can still get a wrong length. No scenario in the bundled
  benchmark library or the maintainer's folder has such a name.

**What this changes.**
[2026-10-11](2026-10-11-a-session-ends-after-a-break-of-more-than-30-minutes.md)
gains freeplay's file among the runs with neither a start nor a length. The
length's arithmetic, its range of 1 to 1,800 seconds and the rule on its upper
bound stand.
