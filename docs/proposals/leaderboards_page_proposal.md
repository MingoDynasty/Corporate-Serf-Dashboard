# A Leaderboards Page For A Scenario's Top Players

Status: Proposed
Date: 2026-12-23

## TL;DR

The app can tell a player where they stand on a scenario, but not what good
play on it looks like. This proposal adds a page, Leaderboards, that takes any
scenario and shows the accuracy and the sensitivity its top 100 players set
their scores with, as two charts and a table. It works without a KovaaK's
username, so the promise that such an install stays offline becomes a narrower
one: the app contacts KovaaK's only when the player asks it to.

## Decisions needed

Six rulings: LB1 to LB6. Nothing is ratified. Each row says where the
maintainer leans, from the design discussion of 2026-12-22 and 2026-12-23,
which went through seven versions of a mockup built from real leaderboards.
The mockups are local only (`ignore/mockups/top-runs/`, newest `v7.html`).
Everything else is author-owned, in [Design](#design), and open to challenge
too.

### LB1. Without a username, the app contacts KovaaK's only when asked

Status: Open. The maintainer's direction, 2026-12-23, answering a
recommendation to require a username: "I think it would be simpler to change
the promise. The Kovaaks API does not require a username to query leaderboard
data."

The material consequence: "leave the username empty and the app runs fully
offline" stops being something the docs can say. A player who left it empty
for that reason still gets no request they didn't ask for, but the app is no
longer silent whatever they click.

**Recommendation: the page works with no username. The promise becomes: with
no KovaaK's username set, the app contacts KovaaK's only when you ask it to.
On this page, asking means picking a scenario or clicking Refresh. Opening the
page sends nothing.**

- **The old wording is already untrue.** Detect my accounts in Settings and
  importing a playlist both contact KovaaK's, with or without a username. The
  user guide's What it talks to section says it more carefully: the app "makes
  no network requests on its own". This row makes that the promise everywhere.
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

Status: Open. The maintainer leans to it, 2026-12-22: "Top 100 is fine for
now; I'd suggest we leave room to consider top 1% and top rank, in case we add
them as options in the future." They then asked whether a top 1,000 would
change the picture, and have not said whether it should be in the first
version.

The material consequence: 100 players is a different slice of each
leaderboard. On a small one it is most of the players, so the page describes
the field, not the best of it.

**Recommendation: always the first 100 entries, or all of them on a smaller
leaderboard. The line above the charts always says out of how many: `Top 100
of 40,381 players`. No choice of group in the first version.**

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

Status: Open. No lean on record. The maintainer saw this recommendation on
2026-12-23 and raised nothing against it.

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
- **A scenario missing from the list** is one the app has no ID for. The page
  does no name search of its own: KovaaK's search is slow and often times
  out, and an ID arrives by itself once the app looks up the player's
  position on that scenario.
- **The alternative** is the scenarios with local runs, as on Run History.
  The list would be shorter, and empty on a new install.

### LB4. Accuracy and sensitivity only, with nothing about speed

Status: Open. The maintainer leans to it, 2026-12-22: "I suggest we simplify
it as much as possible for v1, and then push anything that is likely to be
debated to potential follow up. For example: The concept of "Speed"." On
sensitivity, later that day: "I did like the sensitivity chart, so let's do
something with sensitivity as well."

The material consequence: on click scenarios the page can read as "be more
accurate" when the player's larger gap is speed. The maintainer's best runs
are below the top 100's median accuracy on all 13 one-hit click scenarios of
Viscose S2 Medium. On 6 of the 13 they miss no more often per run than the
middle half of the top 100 does, which points to speed.

**Recommendation: the first version shows the two figures KovaaK's stores with
each leaderboard entry, and works nothing out from them but medians and
ranges. It doesn't show the player's own runs or say what to train.**

- **Both come straight from KovaaK's.** Speed doesn't: shots per second needs
  a one-hit scenario and a known run length, and time to first shot also needs
  a guess at what a miss costs.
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

Status: Open. The maintainer asked whether a scatterplot was right for
accuracy, and about a box plot and percentiles, 2026-12-22. They then asked
for the numbers inside the charts, 2026-12-23: "That way users only need to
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

Status: Open. The maintainer leans to it, 2026-12-22: "I'm leaning toward
"Leaderboards", but feel free to leave it up for debate during proposal."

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
  Quake/Source scale. It is uneven: 24 of the top 100 on B180T Voltaic Easy,
  and 50 of 100 on the worst scenario of the 80. For the Viscose players who
  set their sensitivity in cm/360, it equals the value they set on all 3,051
  entries.
- **A few sensitivities can't be real,** such as 0.4 cm/360 at position 6 on
  ww4t Voltaic.
- **The app's own models read every entry.** `RankingPlayer` accepted all
  11,596, and `Attributes` already has `accuracyDamage` and `cm360`.

### Not checked

- How the scenario dropdown feels with 3,668 names. Run History's holds 886 on
  the maintainer's install.
- How the charts look below 1600 px wide, or with a screen reader.
- Whether a leaderboard holds scores from older versions of its scenario. If
  it does, an old, easier version would count beside the current one.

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

### When it contacts KovaaK's

- **Picking a scenario** draws the stored copy if it is under a week old.
  Otherwise it fetches a new one. A week is how long the app keeps positions
  and player totals.
- **Refresh** always fetches.
- **Opening the page never does.** The browser remembers the last scenario, as
  Run History's dropdown does. The page draws its stored copy however old it
  is, and the line says how old. This keeps LB1's promise true of a page that
  is opened by a link, a reload or the Back button.
- **Nothing is fetched ahead,** in the background or for a scenario that
  wasn't picked. A pick or a Refresh counts as player activity, so the
  percentile worker makes way for it as it does for a position lookup.
- **Only the selected scenario is drawn.** An answer that arrives after the
  player has picked another scenario is stored and not shown.

### What is stored

One file per leaderboard under `data/cache/leaderboard/`, beside the totals:
the time it was fetched, the player count, and each entry's position, score,
accuracy and cm/360 as KovaaK's sent them. Medians and ranges are worked out
on reading. Player names, Steam IDs and countries are in the response and are
not stored or logged, because the page doesn't use them. A missing, malformed
or half-written file counts as no copy, and writes are atomic, as for the
other caches.

### The charts

- **Accuracy** has bars 1 point wide. When that would take more than 35 bars,
  they are 2 points wide, or 5. No bar goes past 100%.
- **Sensitivity** has bars 5 cm wide, or 10 when 5 would take more than 35. The
  axis runs from 10 cm under the 3rd percentile to 10 cm over the 97th, each
  rounded outward to a ten and never under 0. Values beyond it are counted in
  one end bar on each side, marked such as `<20` and `110+`, so an impossible
  value can't flatten the chart and nobody is left out.
- **Why 35.** Every Viscose scenario keeps the mockup's bar width, with at
  most 31. The widest of the 80 random ones would take 63 bars of 1 point, and
  43 of 5 cm.
- **The median and bands** come from all the known values, those in the end
  bars included. They use the quantile method, the grays and the names of Run
  History's typical score.
- **The numbers** sit in three rows over the bars: the median on top, the
  middle 50%'s limits under it, the middle 80%'s under that. Each limit is
  written outward from its edge, so no two can overlap however narrow the
  bands get. In the mockup none did, on all 39 scenarios at 2560 and 1600 px
  wide. Writing each range out in full over its band was tried first, and the
  text was often wider than the band.
- **Fewer than 10 known values** draw as bars alone, with no median or bands.
- **Unknown values** are left out of the bars and the numbers, and the axis
  title says so: `cm/360 · known for 76 of 100 players`. A `cm360` of 0 is
  unknown. In the table they read `N/A` and sort last.
- **Hovering a bar** gives its range and its number of players.

### When there is nothing to draw, or a fetch fails

- **No scenario picked, no stored copy, or an empty leaderboard:** one message
  where the charts would be ([Copy](#copy)).
- **A fetch fails with no stored copy:** a message in the same place.
- **A fetch fails with a stored copy:** the copy is drawn, and the line ends
  with ` · from cache`, the app's mark for this.
- **When the failed fetch was a click on Refresh,** a toast says so as well,
  under the app's rule that a failed click is answered. It is yellow with a
  stored copy and red without, as for a position refresh.
- **A Refresh that works** needs no toast: the line changes to `Last updated
  just now`.
- **None of the entries has a figure:** that chart's place says so, and the
  other chart and the table draw as usual.

### Copy

Every string this adds. **Bold** marks a control's name.

| Where | String |
|---|---|
| Navbar, page title | `Leaderboards` |
| Dropdown label | `Scenario` |
| Dropdown placeholder | `Select a scenario` |
| Leaderboard line | `Top 100 of 40,381 players · Last updated 3 days ago` |
| Leaderboard line, 100 players or fewer | `All 28 players · Last updated 3 days ago` |
| Leaderboard line, one player | `1 player · Last updated 3 days ago` |
| Added after a failed fetch | ` · from cache` |
| Button | `Refresh` |
| Button's tooltip | `Fetch this leaderboard live from KovaaK's.` |
| Chart titles | `Accuracy`, `Sensitivity` |
| Axis titles | `Accuracy (%)`, `cm/360`, `Players` |
| Axis titles, some unknown | `Accuracy (%) · known for 97 of 100 players`, `cm/360 · known for 76 of 100 players` |
| On the charts | `Median: 77.3%`, `Median: 52.0`, and limits such as `74.8%` and `47.0` |
| Legend | `Middle 50%`, `Middle 80%` |
| End bars | `<20`, `110+` |
| Bar tooltip, Accuracy | `77% to under 78%`, or `99% to 100%` for the last, over `Players: 5` |
| Bar tooltip, Sensitivity | `50 to under 55 cm/360`, `Under 20 cm/360` or `110 cm/360 or more`, over `Players: 41` |
| Table headers | `Position`, `Score`, `Accuracy`, `cm/360` |
| Table, unknown value | `N/A` |
| No scenario picked | `Select a scenario to see its top 100 players.` |
| Remembered scenario, no stored copy | `This leaderboard isn't loaded yet. Click` **Refresh** `to load it.` |
| Fetch failed, no stored copy | `Couldn't load this leaderboard. Click` **Refresh** `to try again.` |
| Empty leaderboard | `This leaderboard has no scores yet.` |
| No accuracy at all | `KovaaK's sent no accuracy for these players.` |
| No sensitivity at all | `KovaaK's sent no sensitivity for these players.` |
| Toast, failed Refresh with a stored copy | `Refresh failed · data from cache` over `Couldn't refresh. The leaderboard shown is from cache.` |
| Toast, failed Refresh with none | `Leaderboard refresh failed` over `Couldn't load this leaderboard.` |

No existing string on screen changes. The setup card and Settings say that a
username turns position lookups on, which stays true.

### Terms

One new entry for [the glossary](../glossary.md), and two it makes untrue:

- **Leaderboards** (new). The page that shows how a scenario's top players
  set their scores: the accuracy and sensitivity of the first 100 entries on
  its global KovaaK's leaderboard, or of all of them when there are fewer. It
  isn't about the player's own runs, and the player needn't have played the
  scenario.
  - Not Position, the player's own place on a leaderboard, which this page
    doesn't show.
  - In code: `leaderboards`.
- **Middle 50%** and **Middle 80%** (changed). Each is defined today by the
  runs behind a typical score. They become the range the middle half, or the
  middle 80%, of a set of values falls in, with its two uses: the runs behind a
  typical score on Run History, and the top players on Leaderboards.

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
- **What it talks to** in the user guide gets a row for this page, and its
  sentence about no username becomes the new promise. The README's summary
  names the page.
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
  itself shows which scenarios those are: kills divided by accuracy is a whole
  number of shots on every entry of the 13 in Viscose S2 Medium, and on at
  most 8% of entries elsewhere.
- **Top 1%, top 1,000 and top rank** as a choice of group (LB2).
- **Player names,** so that a top player's videos can be looked up.
- **The player's own runs** on the charts, and any verdict drawn from them.
- **Links to this page** from Run History or a playlist's table.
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

It depends on LB1 to LB6 being ruled, and on no other work in flight.

## Testing

- **The promise.** With no username, opening the page sends no request, with
  and without a remembered scenario, and with a stored copy over a week old.
  Picking a scenario and clicking Refresh send one each. The requests carry no
  username.
- **The stored copy.** Fresh, over a week old, missing and malformed. A failed
  fetch leaves it untouched. No name, Steam ID or country is written.
- **The charts.** Every bar's count against an independent count of the raw
  values, on generated data: exactly 100% accuracy, values on a bar's edge, a
  sensitivity of exactly 100, zeros, missing values, end bars on neither, one
  and both sides, and the switch to wider bars. An earlier mockup put
  everyone at 100 cm/360 or more in the bar below, so that edge gets a test
  by name.
- **The numbers.** The median and four limits against a second calculation. At
  9 and 10 known values, bands off and on.
- **Each empty and failed state** shows its own string, and an answer for a
  scenario no longer selected is not drawn.
- **By hand, in the browser:** light and dark, at 2560, 1920 and 1200 px wide,
  on CatClick Medium, B180T Voltaic Easy (24 unknown sensitivities), ww4t
  Voltaic (an impossible one) and a leaderboard under 100 players. Then how the
  dropdown opens and filters with every known scenario in it. If it is slow,
  Mantine's `limit` caps how many options it draws at once.
- The standard gates, and the instance of the build that AGENTS.md asks for.
