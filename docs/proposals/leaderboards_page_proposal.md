# A Leaderboards Page For A Scenario's Top Players

Status: Proposed
Date: 2026-12-23

## TL;DR

The app can tell a player where they stand on a scenario, but not what good
play on it looks like. This proposal adds a page, Leaderboards, that takes any
scenario whose leaderboard the app knows and shows the accuracy and the
sensitivity its top 100 players set their scores with, as two charts and a
table. It works without a KovaaK's
username, so the promise that such an install stays offline becomes a narrower
one: the app contacts KovaaK's only when the player asks it to.

## Decisions needed

Six rulings: LB1 to LB6. The maintainer ratified them on 2026-12-23, at
`4c645451` with one change to [Copy](#copy): "Ratify all six with the new
sentence". That settles each row as its recommendation. The new sentence is
theirs, and is what the page says before the first pick (LB1).

Each row keeps what was said before that, for the record. It comes from the
design discussion of 2026-12-22 and 2026-12-23, which went through seven
versions of a mockup built from real leaderboards, and from the maintainer's
answers after the first reviews. The mockups are local only
(`ignore/mockups/top-runs/`). The newest, `v9.html`, draws the chart rules as
they stand after the second reviews. Everything else is author-owned, in
[Design](#design).

### LB1. Without a username, the app contacts KovaaK's only when asked

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer's direction before that, answering a recommendation to require a
username: "I think it would be simpler to change the promise. The Kovaaks API
does not require a username to query leaderboard data." Asked after the first
reviews whether picking a scenario is enough of an ask, they said "Yes".

The material consequence: "leave the username empty and the app runs fully
offline" stops being something the docs can say. A player who left it empty
for that reason still gets no request they didn't ask for, but the app is no
longer silent whatever they click.

**Recommendation: the page works with no username. The promise becomes: with
no KovaaK's username in effect, the app makes no network request on its own,
and contacts KovaaK's only when you ask it to. On this page, asking means
picking a scenario or clicking Refresh. Opening the page sends nothing.**

- **The old wording is already untrue.** Detect my accounts in Settings and
  importing a playlist both contact KovaaK's, with or without a username. The
  user guide's What it talks to section says it more carefully: the app "makes
  no network requests on its own". This row makes that sentence the promise
  everywhere.
- **The player is told before the first pick.** Until a scenario is picked,
  the page reads `Select a scenario to load its leaderboard from KovaaK's.`, so
  nobody asks without knowing it. The alternative is a load button, which adds a
  click to every comparison.
- **"In effect" means the username the app is running with.** One cleared in
  Settings stays in use until the app restarts, as the page's restart notice
  already says, and the docs say it beside the promise.
- **What stays off.** Position, percentile and total player lookups still need
  a username, and so does the background worker that fills percentiles.
- **What stays rejected.** The
  [2026-08-01 decision](../decision_log/2026/2026-08-01-no-username-stays-fully-offline--user-independent-totals-rejected.md)
  turned down fetching player totals by itself when a playlist opens. That
  request came from no click, and a board's size alone answered no question.
  Neither is true here.
- **If the answer is to require a username,** the page would show a prompt to
  set one in Settings, and the August decision would stand unchanged.

### LB2. The top 100, with the size of the leaderboard beside it

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer's lean before that, 2026-12-22: "Top 100 is fine for now; I'd
suggest we leave room to consider top 1% and top rank, in case we add them as
options in the future." They then asked whether a top 1,000 would change the
picture. It isn't in the first version.

The material consequence: 100 players is a different slice of each
leaderboard. On a small one it is most of the players, so the page describes
the field, not the best of it.

**Recommendation: always the first 100 entries, or all of them on a smaller
leaderboard. The line above the charts always says out of how many: `Top 100
of 40,381 players`. Both numbers are what KovaaK's sent, never assumed. No
choice of group in the first version.**

- **Why top players at all.** The first analysis compared with players at the
  next rank line. The maintainer turned it down: how to balance speed and
  accuracy "can only be gleaned from the top players". The data agrees. On
  CatClick Medium, median accuracy falls from 77% in the top 100 to about 58%
  in the middle of the leaderboard.
- **How selective 100 is:**

  | Scenarios | Top 100 as a share of the leaderboard, median | Where it is over 10% |
  |---|---|---|
  | Viscose S2 Medium | 0.2% | 0 of 39 |
  | Played by the maintainer in the last 90 days | 0.24% | 0 of 90 |
  | Ever played by the maintainer, size known | 1% | 54 of 787 |
  | Random bundled scenarios | 6.5% | 32 of 80 |

  It is selective on what an active player is playing, and often not on an
  old or obscure scenario. The smallest leaderboard of the 80 has 28 players,
  and on 13 of them the top 100 is over half the players.
- **What a top 1,000 changes.** Over the 39 scenarios, median accuracy drops
  about 4.4 points on tracking, 4.7 on multi-hit switching and 0.6 on one-hit
  clicking. Median sensitivity stays within 3 cm/360 on 35 of them. The drop
  comes from adding weaker players, not from a steadier sample. It takes 10
  requests where the top 100 takes one.
- **Room for the others.** Top 1%, top 1,000 and the players in a
  benchmark's top rank are all the first N entries of the same list, so any
  of them can become a choice beside the scenario later. On Viscose S2
  Medium a top 1% is 228 to 1,123 players, or 3 to 12 requests. A top 1% would
  also be the fix for small leaderboards, except where it is only a handful
  of players.

### LB3. Any scenario whose leaderboard the app knows

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer had asked what listing only the bundled scenarios means for a player
with no username. With that explained, they told the author to go on.

The material consequence: the list is long, 3,239 scenarios on a new install
and 3,668 on the maintainer's, so it is searched by typing, not browsed. Most
of them the player has never played.

**Recommendation: the scenario list holds every scenario the app has a
leaderboard ID for, played or not. That is the bundled benchmarks' scenarios,
and any the app has learned since from the player's account or a position
lookup.**

- **Why unplayed ones.** The page is for deciding how to approach a scenario,
  which is most useful before playing it. In the maintainer's words, it's "not
  guaranteed to be related to any of your runs".
- **On an install that has never had a username, the list is the bundled
  scenarios only.** That is 669 of the 886 scenarios the maintainer has ever
  played, and 80 of the 90 played in the last 90 days. With a username, an ID
  arrives by itself once the app looks up the player's position on a scenario.
- **Clearing the username takes nothing off the list.** The app keeps the IDs it
  has learned, 429 of them on the maintainer's install, because an ID says which
  leaderboard a scenario has and nothing about the player. Picking one of those
  sends no username either.
- **A scenario missing from the list** is one the app has no ID for, and the
  dropdown says so when a search finds nothing. The page does no name search
  of its own: KovaaK's search is slow and often times out.
- **The alternative** is the scenarios with local runs, as on Run History.
  The list would be shorter, and empty on a new install.

### LB4. Accuracy and sensitivity only, with nothing about speed

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer's lean before that, 2026-12-22: "I suggest we simplify it as much as
possible for v1, and then push anything that is likely to be debated to
potential follow up. For example: The concept of "Speed"." On sensitivity,
later that day: "I did like the sensitivity chart, so let's do
something with sensitivity as well."

The material consequence: on click scenarios the page can read as "be more
accurate" when the player's larger gap is speed. The maintainer's five best
runs are below the top 100's median accuracy on all 13 one-hit click scenarios
of Viscose S2 Medium. On 9 of the 13 those runs average no more misses than
the upper end of the top 100's middle half, so accuracy alone can't say which
gap is the larger.

**Recommendation: the first version shows the two figures KovaaK's stores with
each leaderboard entry, and works nothing out from them but medians and
ranges. It doesn't show the player's own runs or say what to train.**

- **Both come straight from KovaaK's.** Speed doesn't: shots per second needs
  a one-hit scenario and a known run length, and time to first shot also needs
  a guess at what a miss costs.
- **What the accuracy chart says depends on the scenario.** Inside the top
  100 of the 39 scenarios:
  - On tracking, accuracy is nearly the score itself. The two correlate at
    0.82 or more on 15 of the 18, so the chart shows how far the top is, and
    there is no speed to trade against it.
  - On one-hit clicking, accuracy hardly follows score (-0.07 to 0.27 on all
    13). The width of the bands is the useful part: on CatClick Medium the
    middle 80% runs from 70.9% to 82.0%, so a range of styles reaches the top.
  - Multi-hit switching sits between, at 0.33 to 0.88.

  The spec and the product text say this at ship. The page doesn't: a sentence
  about accuracy against speed would be wrong on a tracking scenario.
- **Misses per run is the first follow-up.** It is what separates "more
  accurate" from "faster" on one-hit click scenarios. It needs the kill count,
  and a rule for telling one-hit scenarios apart
  ([Out of scope](#out-of-scope)).
- **It answers a reference question, not a personal one.** The roadmap's
  Future list has it as the accuracy top players land at, "as a reference for
  what good play looks like rather than a target". The page keeps to that. The
  verdict the roadmap's principles ask for would need the player's own runs,
  which this row leaves out.

### LB5. Two histograms, with the numbers written on them

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer had asked whether a scatterplot was right for accuracy, and about a
box plot and percentiles, 2026-12-22. They then asked for the numbers inside
the charts, 2026-12-23: "That way users only need to
focus on the chart itself to get all the information they need."

The material consequence: the charts don't show how accuracy or sensitivity
relates to score. The table beside them has all three for every player.

**Recommendation: one histogram per figure, counting players. A line marks the
median, and two gray bands mark the middle 50% and the middle 80%. The median
is written above its line, and each band's two limits at its edges. No figures
sit outside the charts.**

- **The page's question is where top players land,** and a histogram shows
  that directly.
- **A scatterplot of score against accuracy misleads here.** The top 100 is
  cut off by score, which hides most of the link between the two. It shows
  little or none (a correlation under 0.3) on 13 of the 21 click and switching
  scenarios. On CatClick Medium, one of them, accuracy climbs steadily across
  the whole leaderboard.
- **A box plot** draws the same five numbers and hides the shape. On CatClick
  Medium it can't show that 41 of the top 100 play between 50 and 55 cm/360.
- **Five percentiles, not seven.** P20 and P80 were asked about too. They
  typically sit within about half a point of accuracy, or 1 cm/360, of P25 and
  P75. The five left are the ones the app's Middle 50% and Middle 80% already
  use.

### LB6. The page is called Leaderboards

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer's lean before that, 2026-12-22: "I'm leaning toward "Leaderboards",
but feel free to leave it up for debate during proposal." They chose it again on
2026-12-23, after a review argued for `Leaderboard Stats`: "I
can imagine in the future that we would add player names, and the user's own
data as well for easier comparison."

The material consequence: a player may expect names, a full ranking or their
own position on a page with that name, and the first version has none of them.

**Recommendation: `Leaderboards`, in the navbar after Playlists, at
`/leaderboards`.**

- **It fits what may be added.** Player names, the player's own place and
  larger groups all belong on a page of that name. `Top 100` would be wrong
  the day the page offers another group.
- **It uses the app's own word.** The app already says leaderboard for a
  scenario's global KovaaK's list, and says Position for a place on it. Rank
  keeps meaning the benchmark tier.
- **The strongest alternative is `Leaderboard Stats`.** It describes the
  first version more exactly: figures about a leaderboard, not a place to look
  up a name or one's own standing. `Leaderboards` is recommended over it for
  the room to grow and the shorter navbar entry, and because the table is the
  scenario's leaderboard, in order, with its scores. Only the label is at
  stake: the address and the code name are the same either way.
- **The other candidates.** `Top Players` suggests a page about people, and
  this one names none. `Top Scores` points at the score, when the page is
  about how it was made. `Top Runs`, the first working name, reads as the
  player's own runs.

## Problem

### What the app can't answer today

Product.md lists a decision the player faces during a session: keep pushing
this scenario, "and whether to push for speed or for accuracy". What the app
has on it comes from the player's own runs. The PB card and the playlist
tables show the player's own accuracy, and Run History's accuracy targets
estimate, from the player's own runs, the accuracy a rank needs. None of them
says what accuracy the best players reach, or at what sensitivity.

The maintainer has been answering that by hand, with scripts, while working
toward Viscose's Lavender rank. They leaned to building it into the app on
2026-12-22, because "repeatedly running a script would become an annoyance".
The roadmap's Future list already holds the idea as **Accuracy guideline**.

### What KovaaK's already sends

The app reads `/leaderboard/scores/global` today to find the player's position
and the number of players. The same response carries, for each entry, the
accuracy and sensitivity of the run behind it, and the app drops them.

### Verified facts

Checked on 2026-12-22 and 2026-12-23 against `main` at `097b148d`, the 39
scenarios of Viscose Benchmark S2 Medium, and 80 bundled scenarios picked at
random outside it.

- **One request is enough.** `get_leaderboard_scores` already asks for 100
  entries from the top when given only a leaderboard ID. Without
  `usernameSearch` it needs no username, and `total` is the leaderboard's
  player count.
- **Size and speed.** Over the 80, a response is about 78 KB and took a median
  of 0.2 seconds, 2.3 at worst. KovaaK's also has slow spells of 9 to 28
  seconds ([API notes](../kovaaks_api_notes.md#rate-limiting)).
- **Accuracy is on every entry.** `accuracyDamage` was present, above zero and
  no more than 100% on all 11,596 entries. It is hit accuracy, the figure the
  game shows for a leaderboard entry
  ([2026-10-18](../decision_log/2026/2026-10-18-pb-accuracy-shows-hit-accuracy-as-the-game-does.md)).
  KovaaK's doesn't document the field, but it matched the maintainer's own
  stats file on all 17 personal bests probed for that entry.
- **Sensitivity is sometimes missing.** `cm360` was absent or 0 on 2.4% of the
  Viscose entries and 8.5% of the random ones, most often on the
  Quake/Source scale. For the Viscose players who set their sensitivity in
  cm/360, it equals the value they set on all 3,051 entries.
- **Some sensitivities can't be real,** such as 0.4 cm/360 at position 6 on
  ww4t Voltaic. Of the 10,844 values above 0, 160 are under 5 cm/360, and only
  19 more are under 8. They are rare on the Viscose scenarios (8 values) and
  common on some others: counted in, they move one of the numbers on the chart
  by more than 5 cm on 17 of the 80 random leaderboards, and put the middle
  80%'s lower limit at about 1 cm/360 on 6.
- **With those left out as well,** sensitivity is unknown for 2.6% of the
  Viscose entries and 10.5% of the random ones. It is uneven: 27 of the top 100
  on B180T Voltaic Easy, and 56 of 100 on the worst of the 80.
- **Every response was whole:** 100 entries, or all of them on a smaller
  leaderboard, on all 119. The app's models don't check that, and accept a
  response with fewer.
- **A leaderboard can mix versions of its scenario.** On 5 of the 39, the top
  100 holds runs from two versions: 24, 21, 18, 15 and 1 of them from the
  older one. On the four with 15 or more, the two groups' median accuracy is
  less than 1 point apart. Leaving the older runs out moves none of the five
  accuracy numbers on a chart by as much as half a point. It moves no median
  sensitivity by 1 cm, and one other sensitivity number by more than 2: the
  90th percentile on eth Pasu Micro Medium, by 4 cm.
- **A response the models reject names players.** The text of the validation
  error can include part of an entry, such as a name or most of a Steam ID.
- **The models also accept what can't be true:** a player count of -5, no
  entries on a leaderboard with 28 players, and an infinite sensitivity.
- **The app's own models read every entry.** `RankingPlayer` accepted all
  11,596, and `Attributes` already has `accuracyDamage` and `cm360`.
- **The dropdown copes with every name at once.** With the maintainer's 3,668 in
  the component Run History uses, on a scratch page, it opened in about 0.07
  seconds and filtered in 0.05 or less.

### Not checked

- How the page looks below 1500 px wide, or with a screen reader.
- Whether an older version of a scenario is easier than the current one, how
  many leaderboards outside Viscose S2 Medium mix versions, and whether authors
  reset a leaderboard, or publish a new scenario, when a change matters.

## Design

### What the player sees

From the top:

1. **The scenario dropdown,** searchable, with the leaderboard line beside it:
   `Top 100 of 40,381 players · Last updated 3 days ago`, then **Refresh**.
2. **Two charts side by side,** Accuracy and Sensitivity.
3. **The table** to their right: Position, Score, Accuracy and cm/360 for each
   of the players, best first, sortable by any column. It names nobody.

On a window too narrow for three columns, the table goes under the charts, and
then the charts go one under the other.

**The page doesn't say when a leaderboard mixes versions of its scenario.** It
counts every entry the same, and the spec states that as a known limitation,
with the numbers under [Verified facts](#verified-facts). An earlier draft
added a count to the leaderboard line. The maintainer dropped it on 2026-12-23:
"I think the vast majority of players won't care that scores are set on another
version", and an author who changes the difficulty would probably reset the
leaderboard or publish a new scenario. A player could do nothing with the
count, and where versions are known to mix, the charts barely change without
the older runs. A tooltip was considered too, and is one more thing to build
for the same small gain.

### When it contacts KovaaK's

- **Picking a scenario** draws the stored copy if it is under a week old.
  Otherwise it fetches a new one. A week is how long the app keeps positions
  and player totals.
- **Refresh** always fetches.
- **Opening the page never does.** The browser remembers the last scenario, as
  Run History's dropdown does. The page draws its stored copy however old it
  is, and the line says how old. This keeps LB1's promise true of a page that
  is opened by a link, a reload or the Back button.
- **Telling an open from a pick.** Only the player's own choice in the dropdown
  is a pick. A scenario the page puts there when it opens is not, whatever the
  browser has stored. Dash can report the two alike, and a rule that compared
  two stored values fetched on a reload during a slow pick, and in a new tab. So
  the browser stores one value, the last scenario, and stores it when the pick
  is made, not when its answer arrives. On opening, the page puts that value in
  the dropdown itself and notes, in memory only, what it put there. A value that
  differs from the note is a pick, and the note is then updated. The note goes
  when the page does, so it can't disagree with anything stored earlier.
  - **This was tried in a browser,** on a scratch page with Run History's kind of
    dropdown. Nothing was fetched on a first open, a reload, a reload during a
    slow pick, a link away and back, the Back button, a new tab, a new browser
    session, or a reload after a pick in another tab. Each pick with no stored
    copy sent one request, and a slow answer never replaced a later action's.
  - **The build may find a better way.** The test on a real page load is what
    holds the rule ([Testing](#testing)).
- **Clearing the dropdown** clears the stored value too, sends nothing, and shows
  the page as if none was picked. Picking the same scenario again is a pick.
- **A remembered scenario the app no longer has an ID for** is cleared, and the
  page starts as if none was picked. One whose ID has changed has no stored copy
  under the new ID, so it shows the message for that.
- **Nothing is fetched ahead,** in the background or for a scenario that
  wasn't picked. A pick or a Refresh counts as player activity, so the
  percentile worker makes way for it as it does for a position lookup.

### While it loads

KovaaK's usually answers in well under a second, and in a slow spell takes up
to 28 seconds.

- **After a pick,** the previous scenario's charts, table and line go at once,
  and `Loading…` stands in their place.
- **After a Refresh,** what is on screen stays. The button shows that it is
  working and can't be clicked again until the answer is in, which is also how
  a second Refresh within a minute shows it has finished.
- **Refresh is off** while no scenario is picked. It is on for a remembered
  scenario with no stored copy, and for an empty leaderboard.
- **Only the answer to the player's latest action is drawn.** A pick, a Refresh
  and clearing the dropdown each count as one, and so does a pick drawn from its
  stored copy, which sends no request. An answer to an earlier action, a failure
  included, changes nothing on screen, even when the player has come back to
  the same scenario since. A good one is still stored, unless the stored copy
  came from a later request.
- **A reload while a pick is loading** is an open, so it doesn't ask again. The
  page shows the stored copy if the answer has arrived, or the message for none.

### What is stored

One file per leaderboard under `data/cache/leaderboard/`, beside the totals:
the time it was fetched, the player count, and each entry's position, score,
accuracy and cm/360 as KovaaK's sent them. Medians and ranges are worked out on
reading. A missing, malformed or half-written file counts as no copy, and so
does one whose counts can't be true, by the check a response has to pass
([below](#when-there-is-nothing-to-draw-or-a-fetch-fails)). Writes are atomic,
as for the other caches.

Player names, Steam IDs and countries are in the response and are not stored
or logged, because the page doesn't use them. That includes a response the app
can't read: its log line names the fields that were wrong and how, and carries
no value, no exception text and no traceback.

### The charts

- **Which values count.** An accuracy from 0% to 100% does. A finite cm/360 of 5
  or more does. Anything else is unknown: missing, 0, not a number, infinite, or
  a sensitivity under 5, where the values that can't be real are. High ones stay
  in, since a real 250 can't be told from a wrong one, and no median among the
  119 leaderboards moves by 2 cm without them.
- **Accuracy** has bars 1 point wide, or 2 or 5 when that would take more than
  35 bars. The axis covers every value and never goes past 0% or 100%.
- **Sensitivity** has bars 5 cm wide, or 10, 20, 50 and so on, until there are
  at most 35, end bars included. The axis runs from 10 cm under the 3rd
  percentile to 10 cm over the 97th, each rounded outward to a ten, or to a
  whole bar when bars are wider than that, and never under 0. Values beyond it
  are counted in one end bar on each side, marked such as `<20` and `110+`. So
  a few far values can't flatten the chart, and nobody is left out. With only a
  handful of known values, one far value can still widen every bar, which the
  first version accepts.
- **Every known value is in exactly one bar.** A bar holds its lower edge and
  not its upper one, but the last accuracy bar holds 100%, and a sensitivity
  equal to the axis's end is in the end bar. An axis is at least five bars
  long, end bars aside, so a leaderboard where everyone has the same value still
  draws a chart.
- **Why 35.** Every Viscose scenario keeps the narrowest bars, with at most 32.
  The widest of the 80 random ones would take 63 bars of 1 point, and 45 of 5
  cm.
- **The median and bands** come from all the known values, those in the end
  bars included. They use the quantile method, the grays and the names of Run
  History's typical score.
- **The numbers** sit in three rows over the bars: the median on top, the
  middle 50%'s limits under it, the middle 80%'s under that. Each limit is
  written outward from its edge, so no two can overlap however narrow the
  bands get. Both sides of the chart keep a margin wide enough for the longest
  of them, because an edge can be at the end of the axis: on VT 1w1ts
  Advanced the 90th percentile is 100%. Writing each range out in full over
  its band was tried first, and the text was often wider than the band.
- **Fewer than 10 known values** draw as bars alone, with no median, bands or
  legend.
- **Unknown values** are left out of the bars and the numbers, and the axis
  title says so: `cm/360 · known for 73 of 100 players`. In the table they read
  `N/A` and sort last.
- **These rules were drawn** on all 119 leaderboards and 9 made-up worst cases,
  such as ten players at 100% and nine at 50 cm/360 beside one at 5,000, at
  2560, 1600 and 1500 px wide. Every value was in one bar, and no label was cut
  off or overlapped.
- **For a screen reader,** each chart has a description: how many players the
  figure is known for, its median and its four limits. The last five are nowhere
  else as text.
- **Hovering a bar** gives its range and its number of players.

### When there is nothing to draw, or a fetch fails

- **No scenario picked, no stored copy, or an empty leaderboard:** one message
  where the charts would be ([Copy](#copy)).
- **A fetch fails with no stored copy:** a message in the same place.
- **A fetch fails with a stored copy:** the copy is drawn, and the line ends
  with ` · from cache`, the app's mark for this.
- **When the failed fetch was a click on Refresh,** a toast says so as well,
  under the app's rule that a failed click is answered. It is yellow with a
  stored copy and red without, as for a position refresh. The next Refresh that
  works, or a pick of another scenario, takes it down.
- **A Refresh that works** needs no toast: the line changes to `Last updated
  just now`.
- **A response whose counts can't be true** is a failed fetch: more than 100
  entries, more entries than the leaderboard has players, no entries on a
  leaderboard that has players, or a player count under 0.
- **A response with fewer entries than it should have** is drawn as what it is,
  and every count on the page is of the entries that came. `All 28 players` and
  `1 player` appear only when everyone's entry came. Short of that the line
  gives both numbers, whatever the leaderboard's size:
  `Top 97 of 1,000 players`, `Top 15 of 28 players`, `Top 1 of 1,000 players`.
- **None of the entries has a usable figure:** that chart's place says so, and
  the other chart and the table draw as usual.

### Copy

Every string this adds. **Bold** marks a control's name.

| Where | String |
|---|---|
| Navbar, page title | `Leaderboards` |
| Dropdown label | `Scenario` |
| Dropdown placeholder | `Scenario name` |
| Dropdown, nothing found | `No scenario found. The list holds the scenarios whose leaderboard the app knows.` |
| Leaderboard line, more players than entries | `Top 100 of 40,381 players · Last updated 3 days ago` |
| Leaderboard line, an entry for every player | `All 28 players · Last updated 3 days ago` |
| Leaderboard line, an entry for the only player | `1 player · Last updated 3 days ago` |
| Leaderboard line, none | `0 players · Last updated 3 days ago` |
| Added after a failed fetch | ` · from cache` |
| Button | `Refresh` |
| Button's tooltip | `Fetch this leaderboard live from KovaaK's.` |
| Chart titles | `Accuracy`, `Sensitivity` |
| Axis titles | `Accuracy (%)`, `cm/360`, `Players` |
| Axis titles, some unknown | `Accuracy (%) · known for 97 of 100 players`, `cm/360 · known for 73 of 100 players` |
| On the charts | `Median: 77.3%`, `Median: 52.0`, and limits such as `74.8%` and `47.0` |
| Legend | `Middle 50%`, `Middle 80%` |
| End bars | `<20`, `110+` |
| Bar tooltip, Accuracy | `77% to under 78%`, or `99% to 100%` for the last, over `Players: 5` |
| Bar tooltip, Sensitivity | `50 to under 55 cm/360`, `Under 20 cm/360` or `110 cm/360 or more`, over `Players: 41` |
| Accuracy chart's description, for a screen reader | `Accuracy of 100 players. Median 77.3%. Middle 50%: 74.8% to 79.5%. Middle 80%: 70.9% to 82.0%.` |
| Sensitivity chart's description | `Sensitivity of 100 players. Median 52.0 cm/360. Middle 50%: 47.0 to 54.2 cm/360. Middle 80%: 41.8 to 65.4 cm/360.` |
| Either description, some unknown | its first sentence becomes `Accuracy, known for 97 of 100 players.` or `Sensitivity, known for 73 of 100 players.` |
| Either description, under 10 known values | its first sentence alone |
| Table headers | `Position`, `Score`, `Accuracy`, `cm/360` |
| Table, unknown value | `N/A` |
| No scenario picked | `Select a scenario to load its leaderboard from KovaaK's.` |
| Loading after a pick | `Loading…` |
| Remembered scenario, no stored copy | `This leaderboard isn't loaded yet. Click` **Refresh** `to load it.` |
| Fetch failed, no stored copy | `Couldn't load this leaderboard. Click` **Refresh** `to try again.` |
| Empty leaderboard | `This leaderboard has no scores yet.` |
| No accuracy at all | `No usable accuracy is available for these players.` |
| No sensitivity at all | `No usable sensitivity is available for these players.` |
| Toast, failed Refresh with a stored copy | `Refresh failed · data from cache` over `Couldn't refresh. The leaderboard shown is from cache.` |
| Toast, failed Refresh with none | `Leaderboard refresh failed` over `Couldn't load this leaderboard.` |

No existing string on screen changes. The setup card and Settings say that a
username turns position lookups on, which stays true. Run History's dropdown
has the placeholder `Select a scenario`, which is older than the rule that
placeholders are bare noun phrases. This page follows the rule and leaves that
one alone.

### Terms

One new entry for [the glossary](../glossary.md), and four it makes untrue:

- **Leaderboards** (new). The page that shows the accuracy and sensitivity a
  scenario's top players set their scores with: the first 100 entries on its
  global KovaaK's leaderboard, or all of them when there are fewer. It isn't
  about the player's own runs, and the player needn't have played the scenario.
  - In code: `leaderboards`.
- **Position** (changed). It is defined today as the player's own placement on
  a scenario's leaderboard. It becomes a player's placement there: the
  player's own everywhere else in the app, and each listed player's in the
  table on Leaderboards, which doesn't show the player's own.
- **Last updated** (changed). It is defined today by the player's position. It
  becomes when the app last stored what it is beside: the position on Run
  History, or its copy of the leaderboard on Leaderboards. A failed attempt
  leaves it as it was in both.
- **Middle 50%** and **Middle 80%** (changed). Each is defined today by the
  runs behind a typical score. They become the range from P25 to P75, or from
  P10 to P90, of a set of known values, with its two uses: the runs behind a
  typical score on Run History, and one figure of the top players on
  Leaderboards.

### Decisions this changes

- **[2026-08-01, No Username Stays Fully Offline](../decision_log/2026/2026-08-01-no-username-stays-fully-offline--user-independent-totals-rejected.md)**
  is superseded in part: its rule that no leaderboard feature makes network
  calls without a username. Its rejection of totals fetched at playlist open
  stands. The
  [2026-08-09 entry](../decision_log/2026/2026-08-09-an-unset-username-is-stated-in-place-never-reported-as-a-failure.md)
  says in passing that such an app never contacts KovaaK's, and gets a pointer
  to the new one. Its decision is unaffected.
- **Docs that say "fully offline" or "no network calls":** the user guide in
  two places, the opening summary and one rule of the scenario rank spec, and
  one rule of the settings spec. Comments in `app.py` and
  `percentile_warmup_service.py` say it too.
- **Docs that say "leaderboard features" need a username:** the user guide in
  two more places, its Settings section and its entry on a missing position.
  Both mean position lookups, and say so once a page called Leaderboards works
  without one.
- **What it talks to** in the user guide gets a row for this page. Its sentence
  "With no KovaaK's username set, the running app makes no network requests on
  its own" is already the new promise and stays, with a note that a username
  cleared in Settings is in use until the app restarts. The README's summary
  names the page.
- **The [API notes](../kovaaks_api_notes.md)** list `accuracyDamage` as
  observed and not relied on. It moves to the fields the app relies on, with
  `cm360` and its quirks and `total` as the player count. What was seen of
  `scenarioVersion` is recorded there too, as observed and not relied on.
- **The roadmap's Accuracy guideline** ships with this and leaves the Future
  list.

### Alternatives rejected

- **A script.** It answers the question once for one benchmark, and has to be
  rerun by hand.
- **A chart mode on Run History,** plotting the player's hits against misses
  over the top 100's. The maintainer preferred a page of its own: "keep it
  simple and make it its own page for now".
- **The next rank line's players as the reference.** See LB2.
- **Figures above the charts.** The mockups had them until version 7. See LB5.

## Out of scope

Each is a possible follow-up. None is needed for the first version.

- **Misses per run, then speed,** on one-hit click scenarios. The leaderboard
  itself hints at which scenarios those are: kills divided by accuracy comes
  within 0.02 of a whole number of shots on every entry that has a kill count
  in the 13 of Viscose S2 Medium, and on at most 9% of them elsewhere. Some
  entries have none (5 of 100 on 1w6ts reload v2), and it is untested outside
  that benchmark.
- **Top 1%, top 1,000 and top rank** as a choice of group (LB2).
- **Player names,** so that a top player's videos can be looked up.
- **The player's own runs** on the charts, and any verdict drawn from them.
- **Links to this page** from Run History or a playlist's table. A link would
  open the page, which sends nothing, so LB1's rule has to say then whether
  following one counts as asking.
- **Leaving out runs from older versions** of a scenario, or saying how many
  there are, if a leaderboard turns up where they change the picture.
- **A whole playlist's scenarios side by side.** That is a request per
  scenario, and where a box plot would earn its place.

## Delivery plan

One pull request. The page is the only caller of the new fetch, so splitting
them would land code that nothing uses. Its commits, in order:

1. The fetch, the stored copy and the list of known scenarios, with their
   tests.
2. The page, its charts, table and navbar entry, with their tests.
3. The docs: a decision-log entry for the page and one for the new promise, a
   `leaderboards.md` spec, the changes under
   [Decisions this changes](#decisions-this-changes), and the rest of the
   shipping checklist.

It can start once this proposal merges, and depends on no other work in flight.

## Testing

- **The promise.** With no username, opening the page sends no request: with
  and without a remembered scenario, with a stored copy over a week old, with
  none, and with a remembered scenario the app no longer knows. Nor does opening
  it by a reload while a pick is loading, in a new tab, in a new browser session,
  by the Back button, or after a pick in another tab. This runs on a real page
  load, in a browser or by replaying a recorded one, because a test that calls
  the callback passes whatever the page load sends.
- **What does send one.** A pick with no fresh copy and a click on Refresh send
  one request each, before the app's usual retry, and so does the first pick
  after each of those opens, and the same scenario picked again after a clear. A
  pick with a fresh copy, typing in the dropdown and clearing it send none. No
  request carries a username.
- **A cleared username.** After the username is cleared and the app restarted, a
  scenario whose ID the app had learned is still in the list. Remembered, it
  opens with no request.
- **The order of answers.** A slow answer to A arrives after a pick of B, and
  after a pick of B and then A again. It also arrives after a pick of B that
  was drawn from its stored copy, and after a clear. A late failure changes
  nothing on screen and raises no toast. An older answer never replaces a newer
  stored copy.
- **The stored copy.** Fresh, over a week old, missing and malformed. A failed
  fetch leaves it untouched.
- **No player is named.** A good response and one the app can't read, both with
  a made-up name, Steam ID and country in them, leave none of the three in the
  cache, the logs or the page.
- **The counts.** Drawn: 0 of 0, 1 of 1, 28 of 28 and 100 of 40,381, and short
  ones, 15 of 28, 97 of 1,000 and 1 of 1,000. Refused: 0 of 28, 1 of 0, 6 of 5,
  101 entries and a negative player count. Each from a response and from a stored
  copy.
- **The charts.** Every bar's count against an independent count of the raw
  values, on generated data: exactly 0% and 100%, values on a bar's edge, a
  sensitivity equal to the axis's end, every value the same, one value, one far
  value among ten, end bars on neither, one and both sides, each wider bar, and
  34 bars of 5 cm with an end bar on both sides, which has to go to 10. An
  earlier mockup put everyone at 100 cm/360 or more in the bar below, so that
  edge gets a test by name.
- **Unknown values.** Missing, 0, 4.99 and 5 cm/360, negative, not a number,
  infinite, and an accuracy outside 0% to 100%. The axis title, the table and
  the bars agree on which are unknown.
- **The numbers.** The median and four limits against a second calculation. At
  9 and 10 known values, bands off and on. None is cut off with every value at
  one end of the axis.
- **Each empty, loading and failed state** shows its own string.
- **By hand, in the browser:** light and dark, at 2560, 1920 and 1200 px wide,
  on CatClick Medium, B180T Voltaic Easy (27 unknown sensitivities), VT 1w1ts
  Advanced (a number at the end of its axis) and a leaderboard under 100
  players. Then how the dropdown
  opens and filters with every known scenario in it. If it is slower in the app
  than on the scratch page, Mantine's `limit` caps how many options it draws.
- The standard gates, and the instance of the build that AGENTS.md asks for.
