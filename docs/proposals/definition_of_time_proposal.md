# Definition Of Time: Time In Runs And Session Length

Status: Proposed
Date: 2026-12-22

## TL;DR

The app has no rule for adding up how long someone played, and Home will need
one. This proposal defines two lengths: how long a run took to play, and how
long a session lasted with its breaks. Both can be totalled, each under its
own name, and time in runs is the one the app leads with. On Run History,
Scenario Stats shows a scenario's time in runs in place of its run count, and
the latest-run card shows its time in runs for the session.

## Decisions needed

Five rows, TD1 to TD5. **Nothing is ratified.** The maintainer discussed all
of this on 2026-12-22, and their words are quoted where they took a position.
A position is a lean until they ratify it. Reviewers may challenge any row,
and anything in [Design](#design), which is author-owned.

This replaces the proposal in
[PR #473](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473),
which allowed only one kind of total. Where its reviewers disagreed, the row
says so and links the review.

### TD1. A run's time is its play time

Status: open. The maintainer asked whether a run's time can be determined
objectively. It can ([What was measured](#what-was-measured)).

The material consequence: nothing before a run's timer starts or after it
ends counts. The countdown, the results screen, restarted attempts and
freeplay are in no total of runs.

**Recommendation: a run's time is the real seconds from its timer's start to
its end, with paused time left out.** The app already works a run's length
out this way. One correction makes it accurate enough to add up
([The half-second correction](#the-half-second-correction)).

- **Real seconds, not the scenario's own.** A scenario can run faster or
  slower than real time. 824 of the 3,733 runs with a performance file do, and
  some of those have a time limit of 30 or 120 seconds and last 60.
- **Pauses stay out.** It hardly matters: 13 runs since 2024 were paused, for
  321 seconds in all.
- **Rejected: a run plus the gap before it,** as what the run cost overall.
  The median gap between two runs of one scenario was 26 seconds in 2026.
  Nothing records whether it was a restart, the results screen or a break.

### TD2. Two lengths, each with its own total

Status: open. The maintainer: "I think both definitions are useful. We just
need to be careful where we use each definition."

The material consequence: the app can show two totals of the same play, about
two to one apart. The maintainer's are 171 hours in runs and 341 hours in
sessions.

**Recommendation: time in runs is the sum of run lengths. Time in sessions is
the sum of session lengths, breaks included. A figure about what was played
uses the first, and a figure about how long the player sat down to train uses
the second.**

| Where | Which |
|---|---|
| A scenario's total, lifetime or in one session | time in runs |
| Most played scenarios | time in runs |
| One session | session length |
| A day, a week, a calendar | time in runs first, time in sessions as an optional second |
| A lifetime total | time in runs first, time in sessions as an optional second |

Three rules go with the table:

1. A total always says which it is, `in runs` or `in sessions`. It is never
   labelled just "time".
2. One list or chart uses one of them. Where both appear on a page, each has
   its own label.
3. The two are never divided into a share, such as "50% active". The rest of
   a session includes restarts and results screens, so a share would read
   normal practice as wasted time.

Only Run History changes now. Home's own proposal decides whether Home shows
the second total.

- **Why time in runs leads.** It doesn't depend on a limit the app picked. A
  break of more than 30 minutes ends a session, and the total moves with that
  limit:

  | Break limit | Sessions | Time in sessions | Time in runs |
  |---|---|---|---|
  | 10 min | 507 | 305 h | 171 h |
  | 30 min, as shipped | 375 | 341 h | 171 h |
  | 60 min | 340 | 366 h | 171 h |

- **It also splits by scenario.** A day's time in runs is the sum of its
  scenarios'. A break between two scenarios belongs to neither, so a
  session's length can't be split that way.
- **Session length is a minimum too.** It misses whatever came before the
  first finished run and after the last.
- **Rejected: time in runs as the only total,** as PR #473 had it. "How long
  have I trained?" can fairly mean either.
- **Rejected: runs plus gaps of up to 2 minutes.** It needs a second limit
  beside the 30 minutes, and a hover to explain it.

### TD3. Scenario Stats shows Time in runs, with the run count in its hover

Status: open. The maintainer's lean: show the time, and move the count "to a
hover over, if the user really wants to see it".

The material consequence: the count of all a scenario's runs is no longer
visible without a hover.

**Recommendation: `Total runs: 188` becomes `Time in runs: 3 hr 8 min`, over
every run of the scenario. The hover opens with `188 runs`.**

- **It matches what comes next.** Home is expected to list the most played
  scenarios by time. Opening one should show the figure that ranked it.
- **It says what a count can't on longer scenarios.** Air CELESTIAL No UFO
  Medium is 30th by runs and 8th by time: 69 runs, 2 hr 12 min.
- **On most scenarios it is close to the count.** The median run lasts 50 to
  62 seconds on 86% of scenarios. That is also why the count loses little by
  moving to the hover.
- **Rejected: the count on screen and the time in the hover.** It suits this
  card alone, but Home and this card would then lead with different figures.
- **Rejected: both on the line.** The card is 270 px wide.

### TD4. The latest-run card shows the scenario's time in runs in the session

Status: open. The maintainer's lean: drop the run's number, keep the "session
time for this scenario", and word it as below with the rest in a hover.

The material consequence: the run's number in its session leaves the card. The
run list's `#` column and the chart's point tooltip still show it.

**Recommendation: `Run 6 this session · 19 min on this scenario` becomes
`Session: 11 min in runs`. The time covers the scenario's runs in the latest
run's session, over every return to it. The hover gives the number of runs,
names the session, and says what isn't counted.**

- **The number repeats the list.** The card sits directly above the run list.
  On arrival the list's first session is open and the latest run is
  highlighted, with its number beside it.
- **The time is shown nowhere else.** Scenario Stats is lifetime, and a session
  row counts every scenario and the breaks. The example above is real: 6 runs
  of Air CELESTIAL No UFO Medium on 2026-12-10.
- **It leaves out breaks,** as every scenario figure does under TD2. Today's
  time would have read 5 minutes or more over the runs in 14% of 2026's 5,195
  readings. The worst was `1 hr 12 min` for 31 one-minute runs.
- **One form for every session.** Today the line changes from "this session" to
  "last session" 30 minutes after a run, and has a third form for older
  sessions. The card's first line already gives the run's age. The word
  "Session" stays, because Scenario Stats shows a lifetime time in runs on the
  same row.
- **The cost:** in 93% of those readings the minutes equal the run's number, so
  the line says what the list says.
- **Alternative: the number and the time,** `Run 6 this session · 11 min in
  runs`. In PR #473
  [Sol](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473#pullrequestreview-5807871454)
  and [Astra](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473#pullrequestreview-5806675577)
  asked for this. Their reason was that the time says something the number
  doesn't, and this row keeps the time.
- **Alternative: the number and no time,** which
  [Fable](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473#pullrequestreview-5810320393)
  endorsed there. It keeps the half the list already shows.
- **Alternative: no line at all.** Simplest, and the scenario's time in a
  session is then shown nowhere.

### TD5. On Run History's cards, the name and a hover are enough

Status: open. The maintainer's lean: for. They chose "Time in runs" over "Time
played", and asked whether the name and a hover are enough on these two cards,
answered "Yes, that's enough".

The material consequence: this narrows a ruling. D2 of
[2026-10-04](../decision_log/2026/2026-10-04-skill-is-judged-by-the-typical-run-with-honest-uncertainty-in-verdicts-not-advice.md)
says a figure that can only be a minimum "is labelled one wherever it's
shown, such as time spent in runs". Ruled as recommended, D2 is superseded in
part: on these two cards the name and its hover are that label. D2 stands for
every other figure.

**Recommendation: on Scenario Stats and the latest-run card, the name says what
is counted and the hover says what isn't. Neither card adds a visible
sentence. `at least` appears only when a counted run has no recorded length.**

- **Home decides for itself.** A lifetime total is where a player is most likely
  to miss hours they remember, and that page has room for a sentence. Its own
  proposal says whether it needs one.
- **Why not "Time played".** Players would compare it with their Steam hours.
  From May to October the game was open for 75.6 hours, and 25.9 of them were
  in runs (measured in PR #473).
- **Alternative: a visible sentence beside every total,** `Recorded time in
  runs is a minimum of time played.` It keeps D2 as written and costs a line
  on a small card. Sol and Astra asked for it in the reviews linked under TD4,
  and Fable endorsed the name alone.
- **Rejected: `at least` on every figure.** A minimum can't round up, so the
  figure would read a minute under the run count about half the time (52% of
  2026's card readings, with the correction). It would also stop marking the
  totals that hold a run with no length.

## Problem

### What the app shows today

| Where | Reads | Measures |
|---|---|---|
| All scenarios, session row | `1 hr 6 min · 47 runs · 7 scenarios` | the session's length, breaks included |
| Latest-run card | `Run 7 this session · 9 min on this scenario` | each visit from its first run to its last, breaks included |
| Scenario Stats | `Total runs: 147` | a count |

Nothing adds up run lengths, and no rule says how to. The maintainer expects
Home to show lifetime figures, such as total time spent training and the most
played scenarios. Those need the rule first.

### What was measured

On 2026-12-22, over the maintainer's 10,860 stats files, 886 scenarios and
375 sessions, the newest from 2026-12-12. The totals use the app's own parser
and session code.

**A run's length can be checked against three other clocks.** Each row
compares the span from `Challenge Start:` to the moment the stats file was
saved with one other source. Paused runs and runs before 2024 are left out,
and performance files begin in April 2026.

| Source | Agrees within | Runs |
|---|---|---|
| `Avg TTK:` × `Kills:`, in the stats file | 25 ms | 6,862 of 6,877 |
| The last event in the performance file | 25 ms | 3,701 of 3,729 |
| The scenario's time limit ÷ its timescale, in the performance file | 50 ms | 3,504 of 3,518 |

So `Challenge Start:` is the moment the timer starts, after the countdown, and
the game saves the file within about 10 ms of the end.

**The app's own figure reads half a second low.** The end comes from the file's
name, which drops the fraction of a second. Each run loses between 0 and 1
second, 0.5 on average. No figure on screen suffers today, because none adds
runs up. A total would:

- All runs come to 169.7 hours instead of 171.1, which is 86 minutes low.
- VT DotTS Intermediate S5 reads 7 hr 50 min for 474 one-minute runs, not
  7 hr 54 min.
- Of the 45 one-minute scenarios with 50 or more runs, 36 would show minutes
  that don't match the run count in the hover.

**509 runs have no length,** all from 2019 to 2021. 38 scenarios would read
`at least` and 47 `unknown` under [the display rule](#the-display-rule).

## Design

### The half-second correction

A run's length gains half a second, the average the file name drops. With it,
all runs come to 171.1 hours, and the 36 mismatches become none.

- **What error is left.** Each run is off by at most half a second either way,
  so the errors mostly cancel. Over 474 runs about 6 seconds are typically
  left.
- **The trust range is checked before the correction.** A length outside 1 to
  1,800 seconds costs the run its start and its length. A reset file's start is
  within a second of its end, and half a second more could carry it into
  range.
- **The run's start, its end and every session length stay as they are.** A
  session loses at most one second however many runs it holds.
- **Rejected: the file's modified time.** It is exact on this machine, and a
  copy that resets file times would make it wrong without a sign.
- **Rejected: `Avg TTK:` × `Kills:`.** Runs with no kills have none, and game
  version 3.7.0 wrote it wrong in 11 files.
- **Rejected: the performance file.** Only runs since April 2026 have one.

### Which runs count

- **Every run the app imports,** as Total runs counts them.
- **A freeplay file gets no start and no length.** With the game's Statistics
  Export on Always, freeplay writes a stats file whose name lacks
  ` - Challenge - `. Its `Challenge Start:` is left over from the last
  challenge, so the app can read a wrong length from it. Two test files read
  24.6 and 35.6 seconds. The run still loads and counts, and its wrong start
  can no longer move a session's boundary. The maintainer's folder holds no
  such file.
- **A run with no length adds no time,** and its total says so. None is
  estimated: a scenario's fixed length could fill in about 385 of the 509, and
  the lifetime total would still read `at least`.
- **A run or a session counts toward the day it started,** all of it. A run
  with no start uses its end. 14 runs and 28 sessions cross midnight. No page
  shows a day's total yet, and the first one to do so follows this.
- **Times come from the stats files alone,** as today.

### The display rule

Every time in runs has one of four forms:

| The runs | Reads | Example |
|---|---|---|
| none | nothing, the line is absent | `No runs yet` stands alone |
| all with a length | the nearest minute, `<1 min` under 30 seconds | `3 hr 8 min` |
| some without a length, a minute or more recorded | `at least` and the whole minutes | 1w6ts reload v2, 17 of 74 runs without: `at least 56 min` |
| some without a length, under a minute recorded | `unknown` | Thin Aiming Long slow, 22 runs and none with a length |

A minimum never rounds up: 90 recorded seconds beside a run with no length
reads `at least 1 min`. The half-second correction can put a recorded sum a
few seconds over, which is less than the run with no length adds.

### In code

- `_run_start_and_length` in `source/kovaaks/data_service.py` adds the half
  second, after its range check. `extract_data_from_file` passes it no start
  for a file whose name lacks the Challenge token.
- `time_in_runs(runs)` in `source/kovaaks/play_sessions.py` returns the
  unrounded seconds and the number of runs with no length.
- `format_time_in_runs` in `source/utilities/utilities.py` applies the display
  rule. Every surface that shows a time in runs calls both.
- Scenario Stats takes the time and the count from one snapshot of the
  scenario's runs. Its hover opens on hover and on keyboard focus, as the
  typical score's does.
- The latest-run card's session line calls the same two functions over the
  scenario's runs in the session. The sum over visits, its unknown form and
  `_which_session` in `source/components/latest_run_card.py` go. The line gains
  a hover that opens on hover and on keyboard focus. The 30-second refresh
  stays for the run's age.
- Nothing is built for time in sessions until a page shows it. Nothing is
  stored, so nothing migrates.

### Copy

Every string this adds or edits.

| Where | String |
|---|---|
| Scenario Stats, line | `Time in runs: ` in bold, then `{duration}`, `at least {duration}` or `unknown` |
| Scenario Stats, hover, first line | `{n} runs`, `{n} runs · {k} with no recorded length` or `{n} runs · none with a recorded length`; `1 run` for one |
| Scenario Stats, hover, second line | `This counts only the runs themselves. Pauses, restarts, freeplay and breaks between runs aren't included.` |
| Scenario Stats, hover, added with `at least` | `Runs with no recorded length add no time, so this is a minimum.` |
| Scenario Stats, hover, added with `unknown` when some runs have a length | `The runs with a recorded length come to under a minute.` |
| Latest-run card, session line | `Session: {duration} in runs`, `Session: at least {duration} in runs` or `Session: unknown time in runs` |
| Latest-run card, session line's hover, first line | `{n} runs on this scenario · {session} session`; `1 run` for one |
| Latest-run card, session line's hover, second line | `Pauses, restarts, freeplay and breaks between runs aren't included.` |
| Latest-run card, session line's hover, added with `at least` | `Runs with no recorded length add no time, so this is a minimum.` |
| Latest-run card, session line's hover, added with `unknown` | `The runs with a recorded length come to under a minute.`, or `None of these runs has a recorded length.` when none has |
| Session row, the first row's length hover | `The length runs from the first run to the last run, including pauses and breaks between runs. It doesn't count the time since your last run.` |

Retired: `Total runs: `, the card's `Run {n} this session`, `Run {n} last
session` and `Run {n} ({session} session)`, ` · {duration} on this scenario`,
` · Time on this scenario unknown`, and the session row hover's first sentence
as it reads today.

- `{session}` is the session's name as the run list writes it, such as `Dec 10,
  4:59 PM`, with the year when it isn't this one.
- `Session:` already labels a line of the chart's point tooltip, where its value
  is the session's name. Here its value is a time.
- Reserved for a later page: `{duration} in sessions` and the label `Time in
  sessions`.

### Terms

For [the glossary](../glossary.md).

**Run length** gains: "It is real time, from the moment the run's timer starts
to its end. It leaves out the countdown before it."

**Time in runs** (new, after Session length). The run lengths of a set of runs
added up: a scenario's, a day's, or all of them. It leaves out pauses,
restarts, freeplay and the breaks between runs. A run with no length adds no
time, so a total that holds one reads `at least`, or `unknown` when under a
minute is recorded.
- On screen: `Time in runs: 3 hr 8 min` in Scenario Stats, and `Session: 11 min
  in runs` in the latest-run card.
- In code: `time_in_runs`.
- Not time played, which the app can't see. Not a session length, which counts
  the breaks.

**Session length** gains: "It includes pauses. Added up over several sessions
it is time in sessions, which no page shows yet. Not time in runs, which leaves
the breaks out."

**Break** (new, after Session). The time between one run's end and the next
one's start. A break of more than 30 minutes ends a session.
- On screen: the hovers on the session row's length and on a time in runs.
- Not a pause, which is the game's own pause inside a run.

### Decisions this changes

Each is superseded in part and gains a dated note:

- [2026-10-04](../decision_log/2026/2026-10-04-skill-is-judged-by-the-typical-run-with-honest-uncertainty-in-verdicts-not-advice.md),
  D2: how time in runs is labelled a minimum on Run History's cards (TD5).
- [2026-10-11](../decision_log/2026/2026-10-11-a-session-ends-after-a-break-of-more-than-30-minutes.md):
  a run's length gains the half second, and a freeplay file has neither a
  start nor a length.
- [2026-10-12](../decision_log/2026/2026-10-12-a-past-runs-check-is-judged-against-the-pb-it-was-chasing-under-its-own-version.md),
  [2026-10-18](../decision_log/2026/2026-10-18-the-latest-run-card-reports-the-selected-scenarios-latest-run.md)
  and [2026-10-25](../decision_log/2026/2026-10-25-the-latest-run-card-ends-with-the-runs-cm360-and-accuracy.md):
  the card's session line loses the run's number and its session's words, and
  its time becomes the scenario's time in runs in that session.
- [2026-10-12](../decision_log/2026/2026-10-12-the-run-list-is-a-second-column-beside-the-chart.md):
  the session row's length hover is reworded.
- [2026-10-13](../decision_log/2026/2026-10-13-a-measured-time-rounds-to-the-nearest-minute.md):
  a total with a run of no length counts whole minutes and never rounds up.
- [2026-10-20](../decision_log/2026/2026-10-20-scenario-stats-leads-with-the-typical-score.md):
  Total runs becomes Time in runs.

The 30-minute limit, the In progress state and what each session row shows all
stand.

## Out of scope

- **Home's figures,** including whether it shows time in sessions and whether a
  total there carries a visible note: Home's own proposal, which follows TD2.
- **A break divider in the run list:** its own proposal.
- **Counting restarts or freeplay.** Current game versions keep no record of
  restarts by default.
- **Skipping the reset files** Statistics Export writes on Always. They stay
  runs with no length.

## Delivery plan

Stated intent, not a contract.

1. **One PR.** The correction and the freeplay rule in the parser,
   `time_in_runs` and its display rule, Scenario Stats, the latest-run card,
   the session row's hover, and their tests. The docs steps in AGENTS.md's
   "Shipping a proposal", including the roadmap's "KovaaK's own log" entry,
   which still names a log the game stopped writing.

[PR #479](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/479)
is a draft build of PR #473's rules. Most of its Scenario Stats, freeplay and
display-rule code fits this proposal. Its card line keeps the run's number and
has no hover, it has no half-second correction, and it conflicts with `main`.

## Testing

- **Parser:** a run's length includes the half second. A start within a second
  of the end still gives no length. A freeplay-named file loads with no start
  and no length, and joins its session by its end. The existing tests of exact
  lengths change with the correction.
- **`time_in_runs` and the display rule:** no runs; every length known; 90
  seconds beside a run with no length; under a minute beside one; no length at
  all; 474 runs of 60 seconds read 7 hr 54 min.
- **Scenario Stats:** no scenario, no runs, and each form of the line and its
  hover, singulars included. A run landing updates the line.
- **Latest-run card:** each form of the line and its hover, singulars and an
  older session's name included. A scenario played, left and played again in one
  session counts all of its runs and none of the time between. The line doesn't
  change when the session ends.
- **Browser,** both themes: the longest line, `Time in runs: at least 123 hr 45
  min`, fits the 270 px card. PR #479's build measured it at 223 of 244 px. The
  hover opens on keyboard focus.
- **Gates:** as AGENTS.md lists.

**Not checked:** another player's folder. All of these figures come from one
player, whose runs are mostly one minute long.
