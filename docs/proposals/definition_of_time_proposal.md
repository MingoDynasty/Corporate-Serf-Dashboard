# Definition Of Time: Time In Runs And Session Length

Status: Proposed
Date: 2026-12-22

## TL;DR

The app has no rule for adding up how long someone played, and Home will need
one. This proposal defines two lengths: how long a run took to play, and how
long a session lasted with its breaks. Both can be totalled, each under its
own name, and time in runs is the one the app leads with. On Run History,
Scenario Stats and the latest-run card each show a scenario's time in runs
beside its run count.

## Decisions needed

Five rulings: TD1 to TD5. The maintainer ratified them on 2026-12-22 at
`d67b363b`: "Ratify all five". That settles each row as its recommendation,
TD3, TD4 and TD5 as amended in review. Each row keeps what was said before
that, for the record. Everything else is author-owned, in [Design](#design).
The maintainer took one position there: "Keep the half-second fix".

This replaces the proposal in
[PR #473](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/473),
which allowed only one kind of total.

### TD1. A run's time is its play time

Status: Ratified (user), 2026-12-22: accept the recommendation below. The
maintainer had asked whether a run's time can be determined objectively. It
can ([What was measured](#what-was-measured)).

The material consequence: nothing before a run's timer starts or after it
ends counts. The countdown, the results screen, restarted attempts and
freeplay are in no total of runs.

**Recommendation: a run's time is the real seconds from its timer's start to
its end, with paused time left out.** The app already works a run's length
out this way. It reads up to a second low, and further off when a file holds a
wrong start or pause. One correction makes the lengths accurate enough to add
up ([The half-second correction](#the-half-second-correction)).

- **Real seconds, not the scenario's own.** A scenario can run faster or
  slower than real time. 824 of the 3,733 runs with a performance file do, and
  some of those have a time limit of 30 or 120 seconds and last 60.
- **Pauses stay out.** It hardly matters: 13 runs since 2024 were paused, for
  321 seconds in all.
- **Rejected: a run plus the gap before it,** as what the run cost overall.
  The median gap between two runs of one scenario was 26 seconds in 2026.
  Nothing records whether it was a restart, the results screen or a break.

### TD2. Two lengths, each with its own total

Status: Ratified (user), 2026-12-22: accept the recommendation below. The
maintainer before that: "I think both definitions are useful. We just need to
be careful where we use each definition."

The material consequence: the app can show two totals of the same play, about
two to one apart. The maintainer's are 171 hours in runs and 341 hours in
sessions. The 171 hours are the corrected sum of the runs that have a length.
On screen that total would read `at least 169 hr 39 min`, because 509 old runs
have none ([The display rule](#the-display-rule)).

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

  | Break limit | Sessions | Time in sessions | Time in runs, of runs with a length |
  |---|---|---|---|
  | 10 min | 507 | 305 h | 171 h |
  | 30 min, as shipped | 375 | 341 h | 171 h |
  | 60 min | 340 | 366 h | 171 h |

- **It also splits by scenario.** Every run belongs to one scenario, so any set
  of runs divides between its scenarios with nothing left over. A break between
  two scenarios belongs to neither, so a session's length can't be split that
  way.
- **Session length is a span between runs, not a record of sitting there.** It
  misses whatever came before the first run and after the last, and it counts a
  break of up to 30 minutes even if the player walked away. When the first
  run's start isn't known, it begins at that run's end. That is 37 of the 375
  sessions, none since 2021.
- **Rejected: time in runs as the only total,** as PR #473 had it. "How long
  have I trained?" can fairly mean either.
- **Rejected: runs plus gaps of up to 2 minutes.** It needs a second limit
  beside the 30 minutes, and a hover to explain it.

### TD3. Scenario Stats shows the scenario's time in runs with its run count

Status: Ratified (user), 2026-12-22: accept the recommendation below, as
amended in review. The maintainer first leaned to the time alone, with the
count in a hover. After the first reviews they chose to keep the count visible
on both cards.

The material consequence: the time comes first on the line, and `Total runs`
is no longer its label.

**Recommendation: `Total runs: 188` becomes `Total: 3 hr 8 min in 188 runs`,
over every run of the scenario.**

- **The time matches what comes next.** Home is expected to list the most
  played scenarios by time. Opening one should show the figure that ranked it.
- **The time says what a count can't on longer scenarios.** Air CELESTIAL No
  UFO Medium is 8th by time and tied for 28th by runs: 69 runs, 2 hr 12 min.
- **The count stays because nothing else on the page shows it** without a
  hover. The playlist tables have a Runs column that sorts, so a player who
  opens a scenario from a row that reads 188 finds 188.
- **The count is always exact, and the time isn't.** 85 of the maintainer's 886
  scenarios would read `at least` or `unknown`.
- **The cost:** on most scenarios the two numbers are close. The median run
  lasts 50 to 62 seconds on 86% of the 850 scenarios with a measured length.
- **It fits.** The line is 175 px wide in the card's 244 px, at 14 px in Edge.
  An `at least` line of 1,000 runs or more takes a second line, such as 249 px
  for `at least 20 hr 34 min in 1,234 runs`. The maintainer's most played
  scenario has 474.
- **Rejected: `Total: 188 runs · 3 hr 8 min`.** It doesn't say what the time
  covers. The maintainer read the same form on the latest-run card as time that
  could include breaks.
- **Rejected: the time alone, or the count alone,** each with the other in a
  hover.

### TD4. The latest-run card shows the scenario's time in runs in the session

Status: Ratified (user), 2026-12-22: accept the recommendation below, as
amended in review. The maintainer first asked for the scenario's time in the
session in place of the run's number, with the rest in a hover. After the first
reviews they chose to keep the count visible beside it.

The material consequence: the card no longer counts the breaks between runs. It
no longer says whether the session is still going.

**Recommendation: `Run 6 this session · 19 min on this scenario` becomes
`Session: 11 min in 6 runs`. Both numbers cover the scenario's runs in the
latest run's session, over every return to it. The hover names the session and
says what isn't counted.**

- **The time is shown nowhere else.** Scenario Stats is lifetime, and a session
  row counts every scenario and the breaks. The example above is real: 6 runs
  of Air CELESTIAL No UFO Medium on 2026-12-10.
- **It leaves out breaks,** as every scenario figure does under TD2. Today's
  time would have read 5 minutes or more over the runs in 14% of 2026's 5,195
  readings. The worst was `1 hr 12 min` for 31 one-minute runs.
- **The count says whose time it is.** `Session: 11 min in runs` reads as the
  whole session's, and that session held 30 minutes in runs over 25 runs of
  five scenarios. 150 of 2026's 171 sessions hold more than one scenario.
- **The count isn't always in the list under the card.** Under This scenario a
  session row always shows it. Under All scenarios it shows only for the
  scenario just played: 800 of the 886 have no run in the newest 30 sessions.
- **One form for every session.** Today the line changes from "this session" to
  "last session" 30 minutes after a run, and has a third form for older
  sessions. The card's first line already gives the run's age.
- **The cost:** in 93% of those readings the minutes equal the count, so the
  line reads like `6 min in 6 runs`.
- **Rejected: `Session: 6 runs · 11 min`,** for the reason in TD3.
- **Alternative: `Session: 6 runs · 11 min in runs`.** It says the same with
  "runs" twice.
- **Alternative: `Session: 11 min in runs on this scenario`.** The clearest form
  without a count.
- **Alternative: no line at all.** Simplest, and the scenario's time in a
  session is then shown nowhere.

### TD5. On Run History's cards, the words and a hover are enough

Status: Ratified (user), 2026-12-22: accept the recommendation below, as
amended in review. The maintainer's lean before that: they chose "Time in runs"
over "Time played", and asked whether the words "in runs" and a hover are
enough on these two cards, answered "Yes, that's enough". The lines read `in
runs` then, and read `in 6 runs` now.

The material consequence: this narrows a ruling. D2 of
[2026-10-04](../decision_log/2026/2026-10-04-skill-is-judged-by-the-typical-run-with-honest-uncertainty-in-verdicts-not-advice.md)
says a figure that can only be a minimum "is labelled one wherever it's
shown, such as time spent in runs". D2 is now superseded in part: on these two
cards the words and the hover are that label. D2 stands everywhere else.

**Recommendation: on Scenario Stats and the latest-run card, `in {n} runs` says
what is counted and the hover says what isn't. Neither card adds a visible
sentence. `at least` appears only when a counted run has no recorded length.**

- **Home keeps D2.** A lifetime total is where a player is most likely to miss
  hours they remember, and that page has room for a sentence. Home labels its
  totals as minimums unless its own proposal amends D2 for them.
- **Why not "Time played".** Players would compare it with their Steam hours.
  From May to October the game was open for 75.6 hours, and 25.9 of them were
  in runs (measured in PR #473).
- **Alternative: a visible sentence beside every total,** `Recorded time in
  runs is a minimum of time played.` It keeps D2 as written and costs a line
  on a small card.
- **Rejected: `at least` on every figure.** A minimum can't round up or take the
  half-second correction, so it would read under the run count in 95% of 2026's
  card readings. It would also stop marking the totals that hold a run with no
  length.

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
- Of the 45 one-minute scenarios with 50 or more runs, all with a length, 36
  would show minutes that don't match the run count beside them.

**509 runs have no length,** all from 2019 to 2021. 29 scenarios would read
`at least` and 56 `unknown` under [the display rule](#the-display-rule).

## Design

### The half-second correction

A total whose runs all have a length gains half a second for each run, the
average the file name drops. With it, the runs that have a length come to 171.1
hours, and the 36 mismatches become none.

- **It belongs to the total, not to the run.** A run's stored length, start and
  end stay as they are, and so do the 1 to 1,800 seconds a length must fall in
  and every session length. Whatever shows a time in runs gets it from one
  function, even for a single run.
- **A total that holds a run with no length doesn't get it.** That total is
  shown as a minimum. The file name only ever drops time, so the plain sum is
  never too high for that reason, and a corrected one could be. The cost is half
  a second a run: a scenario of 100 runs reads about a minute less once a run
  with no length joins it.
- **A total is always worked out from its own runs, never by adding up other
  totals.** Whether it gets the correction depends on every run it holds, so
  shown totals don't have to add up. The maintainer's 886 scenario totals come
  to 171.1 hours, and their lifetime total to 169.7, which is 84 minutes less.
  Adding up the scenario totals would bring the correction into a minimum.
- **What error is left.** Where a file's start and pause are right, the dropped
  fraction leaves each run at most half a second off either way. Over 474 runs
  that typically leaves about 6 seconds, as long as the fractions are spread
  evenly, which they are on this folder. The correction addresses no other
  error. A file with a wrong start or pause stays wrong, such as the 127.7
  seconds read from one 60-second run whose `Challenge Start:` repeats the
  previous run's.
- **Rejected: adding it to each run's length in the parser.** A total held as a
  minimum would have to take it out again.
- **Rejected: the file's modified time.** It is exact on this machine, and a
  copy that resets file times would make it wrong without a sign.
- **Rejected: `Avg TTK:` × `Kills:`.** Runs with no kills have none, and game
  version 3.7.0 wrote it wrong in 11 files.
- **Rejected: the performance file.** Only runs since April 2026 have one.

### Which runs count

- **Every run the app imports,** as Total runs counts them today. With the
  game's Statistics Export on Always that includes restarted attempts and
  freeplay. They add to the count and not to the time, apart from the one kind
  of file named below.
- **A freeplay file gets no start and no length.** Its name lacks the
  ` - Challenge - ` that a challenge's has directly before the timestamp. Its
  `Challenge Start:` is left over from the last challenge, so the app can read
  a wrong length from it. Two test files read 24.6 and 35.6 seconds. The run
  still loads and counts, and joins a session by its end. The maintainer's
  folder holds no such file.
- **The rule looks only directly before the timestamp,** so a scenario with
  ` - Challenge - ` inside its own name is read correctly. Freeplay on a
  scenario whose own name ends in ` - Challenge` can't be told apart, so its
  file can still get a wrong length. No scenario in the bundled benchmark
  library or the maintainer's folder has such a name.
- **A run with no length adds no time,** and its total says so. None is
  estimated: a scenario's fixed length could fill in about 385 of the 509, and
  the lifetime total would still read `at least`.
- **Times come from the stats files alone,** as today.

### The display rule

Every time in runs has one of four forms, and the run count follows it:

| The runs | Reads | Example |
|---|---|---|
| none | nothing, the line is absent | `No runs yet` stands alone |
| all with a length | the corrected total to the nearest minute, `<1 min` under 30 seconds | `3 hr 8 min in 188 runs` |
| some without a length, a minute or more recorded | `at least` and the whole minutes of the plain sum | 1w6ts reload v2, 17 of them without: `at least 56 min in 74 runs` |
| some without a length, under a minute recorded | `unknown time` | Thin Aiming Long slow, none with a length: `unknown time in 22 runs` |

A minimum never rounds up: 90 recorded seconds beside a run with no length
reads `at least 1 min in 2 runs`. The count always includes the runs with no
length.

### In code

- `extract_data_from_file` in `source/kovaaks/data_service.py` passes
  `_run_start_and_length` no start for a file whose name lacks the Challenge
  token. Nothing else in the parser changes.
- `time_in_runs(runs)` in `source/kovaaks/play_sessions.py` returns the
  unrounded seconds and the number of runs with no length. It adds the half
  seconds only when that number is zero. A wider total calls it on all of its
  runs, and never adds up its results.
- `format_time_in_runs` in `source/utilities/utilities.py` applies the display
  rule and words the readout, count included. Every surface that shows a time
  in runs calls both.
- Scenario Stats takes the time and the count from one snapshot of the
  scenario's runs. Its line gains a hover that opens on hover and on keyboard
  focus, as the typical score's does.
- The latest-run card's session line calls the same two functions over the
  scenario's runs in the session. The sum over visits, its unknown form and
  `_which_session` in `source/components/latest_run_card.py` go. The line gains
  the same kind of hover. The 30-second refresh stays for the run's age.
- Nothing is built for time in sessions until a page shows it. Nothing is
  stored, so nothing migrates.

### Copy

Every string this adds or edits.

| Where | String |
|---|---|
| Scenario Stats, line | `Total: ` in bold, then the readout |
| Latest-run card, session line | `Session: `, then the readout |
| The readout | `{duration} in {n} runs`, `at least {duration} in {n} runs` or `unknown time in {n} runs`; `1 run` for one |
| Latest-run card, session line's hover, first line | `{n} runs on this scenario · {session} session`; `1 run` for one |
| Both hovers | `Time in runs leaves out pauses, restarts, freeplay and breaks between runs.` |
| Both hovers, added with `at least` | `{k} runs have no recorded length, so this is a minimum.`; `1 run has` for one |
| Both hovers, added with `unknown time` | `{k} runs have no recorded length, so the total isn't known.`; `1 run has` for one |
| Session row, the first row's length hover | `The length runs from the first run to the last run, including pauses and breaks between runs. It doesn't count the time since your last run.` |

Retired: `Total runs: `, the card's `Run {n} this session`, `Run {n} last
session` and `Run {n} ({session} session)`, ` · {duration} on this scenario`,
` · Time on this scenario unknown`, and the session row hover's first sentence
as it reads today.

- `{session}` is the session's name as the run list writes it, such as `Dec 10,
  4:59 PM`, with the year when it isn't this one.
- `Session:` already labels a line of the chart's point tooltip, where its value
  is the session's name. Here its value is a time and a count.
- The session row's hover doesn't mention a first run with no known start. It
  shows on the newest session only, and such a length leaves out only that
  run's own time. The glossary and the spec say so instead.
- Both hovers name restarts and freeplay plainly. The one file that can slip
  through is in the spec and the glossary, because no known scenario has such a
  name.
- Reserved for a later page: the label `Time in runs`, `{duration} in sessions`
  and the label `Time in sessions`.

### Terms

For [the glossary](../glossary.md).

**Run** gains: "With the game's Statistics Export on Always, a restarted
attempt or freeplay writes a stats file too. The app counts each as a run with
no length. It can't recognize freeplay on a scenario whose name ends in
` - Challenge`, and may give that one a length."

**Run length** gains: "It is real time, from the moment the run's timer starts
to its end. It leaves out the countdown before it. It is an estimate: it reads
up to a second low, because the end is recorded in whole seconds, and further
off when the file holds a wrong start or pause."

**Time in runs** (new, after Session length). The run lengths of a set of runs
added up: a scenario's, a session's, or all of them. It leaves out pauses,
restarts, freeplay and the breaks between runs. A run with no length adds no
time, so a total that holds one reads `at least`, or `unknown time` when under
a minute is recorded. A total whose runs all have a length adds half a second
for each, the average their file names drop. Each total is worked out from its
own runs, so totals don't have to add up to a wider one.
- On screen: `Total: 3 hr 8 min in 188 runs` in Scenario Stats, and `Session: 11
  min in 6 runs` in the latest-run card. Both hovers name it.
- In code: `time_in_runs`.
- Not time played, which the app can't see. Not a session length, which counts
  the breaks.

**Session length** gains: "It includes pauses. When the first run has no known
start, it begins at that run's end. Added up over several sessions it is time
in sessions, which no page shows yet. Not time in runs, which leaves the breaks
out."

**Break** (new, after Session). The time between one run's end and the next
one's start. A break of more than 30 minutes ends a session.
- On screen: the hovers on the session row's length and on a time in runs.
- Not a pause, which is the game's own pause inside a run.

**Scenario Stats** changes "total run count" to "time in runs and run count".

### Decisions this changes

Each is superseded in part and gains a dated note:

- [2026-10-04](../decision_log/2026/2026-10-04-skill-is-judged-by-the-typical-run-with-honest-uncertainty-in-verdicts-not-advice.md),
  D2: how time in runs is labelled a minimum on Run History's two cards (TD5).
  The roadmap's guiding principle on uncertainty uses the same example, and
  gains the same exception.
- [2026-10-11](../decision_log/2026/2026-10-11-a-session-ends-after-a-break-of-more-than-30-minutes.md):
  a freeplay file has neither a start nor a length. The range a length must
  fall in, and the rule on its upper bound, stand.
- [2026-10-12](../decision_log/2026/2026-10-12-a-past-runs-check-is-judged-against-the-pb-it-was-chasing-under-its-own-version.md),
  [2026-10-18](../decision_log/2026/2026-10-18-the-latest-run-card-reports-the-selected-scenarios-latest-run.md)
  and [2026-10-25](../decision_log/2026/2026-10-25-the-latest-run-card-ends-with-the-runs-cm360-and-accuracy.md):
  the card's session line loses its session's words, its number becomes a count
  of runs, and its time becomes the scenario's time in runs in that session.
- [2026-10-25](../decision_log/2026/2026-10-25-run-historys-three-score-cards-line-up-from-the-top.md):
  the narrow window's floor for the latest-run card, which counted two lines for
  the session line.
- [2026-10-12](../decision_log/2026/2026-10-12-the-run-list-is-a-second-column-beside-the-chart.md):
  the session row's length hover is reworded.
- [2026-10-13](../decision_log/2026/2026-10-13-a-measured-time-rounds-to-the-nearest-minute.md):
  a time in runs is a third measured time. With a run of no length it counts
  whole minutes, and it shows what is recorded where the card used to show no
  number.
- [2026-10-20](../decision_log/2026/2026-10-20-scenario-stats-leads-with-the-typical-score.md):
  Total runs becomes the time in runs with the count. With no runs, `No runs
  yet` stands alone instead of over `Total runs: 0`.

The 30-minute limit, the In progress state and what each session row shows all
stand. So does the
[2026-10-30](../decision_log/2026/2026-10-30-the-run-viewers-tiles-are-score-accuracy-shots-fired-reloads-and-time.md)
entry's reason for not reading a run's time from its stats file, because a
single run's length keeps its error.

## Out of scope

- **Home's figures,** including whether it shows time in sessions: Home's own
  proposal, which follows TD2 and keeps D2 unless it amends it.
- **Which day a run or session past midnight counts toward:** the first page
  that shows a day's total. Counting each on the day it started has a cost: on
  10 of the maintainer's 201 days the time in runs, in shown minutes, would
  exceed the time in sessions, and 8 of those days have no session at all.
- **A break divider in the run list:** its own proposal.
- **Counting restarts or freeplay.** Current game versions keep no record of
  restarts by default.
- **Skipping the reset files** Statistics Export writes on Always. They stay
  runs with no length.

## Delivery plan

Stated intent, not a contract. The PR can start once this proposal merges.

1. **One PR.** The freeplay rule in the parser, `time_in_runs` with its
   correction and display rule, Scenario Stats, the latest-run card, the
   session row's hover, and their tests. The docs steps in AGENTS.md's
   "Shipping a proposal", which reach these:
   - `sessions.md`, and `run_history.md`'s session line, Scenario Stats, list
     heading for screen readers (it names Total runs) and the latest-run card's
     177 px floor in a narrow window, which allows two lines for the session
     line and needs one;
   - the user guide's and the architecture doc's mentions of Total runs;
   - the glossary, as the Terms block says;
   - the roadmap's guiding principle, and its "KovaaK's own log" entry, which
     still names a log the game stopped writing.

[PR #479](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/479)
is a draft build of PR #473's rules. Most of its Scenario Stats, freeplay and
display-rule code fits this proposal. Its lines are worded differently, its
card line has no hover, it has no half-second correction, and it conflicts with
`main`.

## Testing

- **Parser:** a freeplay-named file loads with no start and no length, and joins
  its session by its end. So does one of a scenario whose own name contains
  ` - Challenge - `, and a real challenge of that scenario keeps its length.
  The existing tests of exact lengths and of the range's two ends don't change.
- **`time_in_runs` and the display rule:** no runs; every length known; 474
  runs of 59.5 measured seconds read 7 hr 54 min; no length at all. Beside a
  run with no length: 59.7 seconds read `unknown time`, 60.3 and 90 seconds
  read `at least 1 min`, and 200 runs of 59.9 seconds read `at least 3 hr 19
  min`.
- **Totals over different runs:** 200 runs of 59.9 seconds on one scenario read
  `3 hr 21 min in 200 runs`, one run with no length on another reads `unknown
  time in 1 run`, and the two together read `at least 3 hr 19 min in 201 runs`.
- **Scenario Stats:** no scenario, no runs, and each form of the line and its
  hover, singulars included. A run landing updates the line.
- **Latest-run card:** each form of the line and its hover, singulars and an
  older session's name included. A scenario played, left and played again in one
  session counts all of its runs and none of the time between. The line doesn't
  change when the session ends. It reads the same under both list views,
  including when the list has the run in a closed row or not at all.
- **Session row:** the newest session's length when its first run has no start.
- **Browser,** both themes, wide and at 900 px or less: both lines fit on one
  line at the widths under TD3, and an `at least` line of 1,000 runs wraps
  without clipping or raising the top row. Both hovers open on keyboard focus.
- **Gates:** as AGENTS.md lists.

**Not checked:** another player's folder. All of these figures come from one
player, whose runs are mostly one minute long.
