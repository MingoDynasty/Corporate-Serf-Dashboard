# Product Overview

What the app does and *why* — the user problem behind each feature. This is
the durable companion to [`roadmap.md`](./roadmap.md) (which sequences what's
next and trims itself as work ships) and [`decision_log/`](./decision_log/README.md)
(which records *technical* decisions). When a feature ships, its user-facing
rationale lands here so it survives the deletion of the proposal that designed
it (see AGENTS.md "Shipping a proposal").

## The user and the questions

One user, one machine: a KovaaK's aim-training enthusiast who generates
dozens of runs per session and wants that data to direct their training
instead of piling up unread. Everything in the app serves three questions
about their training over time, and two more that come up during play (see
[When they ask them](#when-they-ask-them)):

> *Am I improving? Where am I weak? What should I work on next?*

The overriding principle: **answer the question, don't just show the data.**
Charts and numbers are means; the user wants conclusions. (Full principles
list in the roadmap.)

### When they ask them

The user comes to the app at one of two moments. The moment shapes how much
attention they usually have, and so the form the answer must take. It
doesn't decide the question: what to play next is asked before a session and
again between scenarios within one, at a different scale. So a feature is
designed for a moment as well as for a question.

- **In session.** The user is playing with KovaaK's fullscreen and looks at
  the app between runs: an alt-tab, a second monitor, or a phone. Most looks
  are a glance, so an answer here has to work at a glance. Two questions
  come up that the three above don't cover. The first is *how did that run
  go?*, which the latest-run card, the run list's check, the personal
  best celebration, and the chart answer today. The second is *how is this
  session going?*, and it serves a decision: keep pushing this scenario (and
  whether to push for speed or for accuracy), switch to another, or stop.
  What rank the scores are reaching, how long they've played, how many runs,
  and which scenarios are the evidence for that call. Run History's list
  answers it for the scenario on screen, and its All scenarios view for the
  session across scenarios, the live session and the finished ones alike.
- **Between sessions.** Before a session or after one. The user usually has
  more attention to give, though not always: just before a session they
  want to get playing. They look back (*am I improving?*, often starting
  with how the last session went) and look ahead (*where am I weak, and what
  should I work on next?*). Looking back often leads straight into looking
  ahead in one sitting.

The session, one stretch of play including the breaks between runs, is what
the two moments share: both read the same record. A session the user
watched live stays reviewable once it ends. Between sessions the user may
start from a recent session, a scenario's history over weeks, or their
playlists' weak spots, and the question decides the starting point and how
much history the answer needs. The live and the finished session are one
view: Run History's run list shows the live session as its first row, in
the same form as the finished ones under it.

## What the app does today

### The core loop: watch, plot, notify

- **Automatic run capture.** The app watches the KovaaK's stats directory and
  ingests every finished run as it lands; the plots follow what you're
  playing without manual imports. *Problem solved:* manual tracking
  (spreadsheets, screenshots) dies because logging a run after every play is
  friction — here the act of playing *is* the act of logging.
- **A chart of every run** (Run History page, PR #370; design in #356). The
  chart plots every run of a scenario in a range, three ways: in the order
  the runs were played, by when they were played, and by sensitivity. It
  opens on the last 100 runs in play order, where every run of a session
  sits apart. *Problem solved:* "am I trending up on this scenario?" and "how
  did the runs I just played go?" are answered visually instead of by gut
  feel. The chart used to keep only the top few scores of each day or each
  sensitivity, so a run you had just watched land could have no point at
  all, and a whole day's runs shared one position. Score vs Sensitivity lost
  its summaries in the same change: it shows every run at each sensitivity
  and nothing yet that sums a sensitivity up.
- **A chart that fits most runs** (Run History page, PR #495; design in
  #490). With Fit to most runs on, the chart leaves one far lower run, or a
  few, below the view, says how many, and marks each with an arrow that hovers
  and opens like a run point. The PB, the typical score's bands and the newest
  runs always stay in view, and a double-click shows every run. *Problem
  solved:* one early attempt could squash a whole history into a thin band, so
  the chart answered *how far have I come?* and hid *how am I doing now?* A
  zoom fixed it only until the next run. It starts off, because leaving a run
  out of view should be the player's choice.
- **Runs listed by session** (Run History page, PR #371; design in #356).
  Beside the chart, a list shows the scenario's runs under the session each
  was played in, newest first: each run's time, score, accuracy, shots
  fired, and sensitivity, how many of a session's runs were on this
  scenario, and where you left the scenario and came back to it. A check
  marks each run that met your score threshold and a star each new personal
  best, each judged as of when the run was played, so a later best takes no
  check away. *Problem solved:* between runs the question is what you scored
  on the runs just before this one and how many you have played this
  session, and the app couldn't answer it. A finished run was a toast that
  disappeared, and a point on the chart only if it placed among the day's
  best.
- **Each session whole** (Run History page, PR #378; design in #375). A
  switch above the run list turns it to All scenarios: every session, and
  under each the scenarios played in it in the order they were played, with
  each one's runs under it, marked as they are under This scenario. A
  session's run count, such as `7 of 47 runs`, jumps there, and a click on a
  scenario's name in the tree puts it on the chart. An open session has Show
  all runs, and the Columns menu's Median and best adds each row's median and
  best score to its line. *Problem solved:* what else was played in a
  session was a count and a divider that named nothing, so the order of a
  session, and how it went across scenarios, was nowhere on screen.
- **Reloads, FOV and Avg FPS in the run list** (Run History page, PR #406;
  design in #403). The run list's Columns menu can add each run's reloads,
  its FOV with the scale it was set on, such as `103 Overwatch`, and its
  average frame rate, each off to start, and the list widens to fit the
  columns it shows. *Problem solved:* a player who changes FOV between runs
  couldn't see which runs were played at which FOV, and a PB set at an
  unusual one looked like any other run. The list stays a short panel for
  picking out a run: these are for the player who asks.
- **One run, opened whole** (Run History page, PRs #453, #455 and #456;
  design in #450). A click on any run, in the run list or on the chart,
  opens it where the chart was: its score tiles against the runs behind its
  typical score when its session began, a By Bot table for a run that names
  two bots or more, its eleven settings with a changed one marked, and
  everything its stats file recorded. Close or Esc brings the chart back as
  it was left. *Problem solved:* a run was a row of a few figures and a
  point on the chart, so its settings, how it went against each bot, and
  most of what the game recorded were out of reach, and an old run's
  accuracy meant digging through the list. On a scenario with several bots,
  nothing showed which ones a run lost time or accuracy on against the
  player's usual play.
- **The latest run, on a card** (Run History page, PR #372; design in #356).
  A card at the top of the page reports the selected scenario's latest run:
  its score, whether it passed your threshold or set a new personal best, its
  percentage of the personal best it was chasing, and which run of the
  session it was. *Problem solved:* the verdict on the run you just finished
  was on screen for a few seconds, in a toast. The card keeps it until the
  next run.
- **A note on each scenario** (Run History page, PRs #394 and #396; design
  in #390). The top row shows the player's own plain-text note on the
  selected scenario, such as "try to use more wrist/fingers here; on sweeping
  motions use arm", with how long ago it was edited, and **Edit** rewrites it
  in place. Nothing the page does on its own throws unsaved text away: Follow
  waits for it, and a change of scenario or page asks first. *Problem
  solved:* a reminder about technique had nowhere to live in the app, so it
  was kept in the player's head or another window, and it is read just
  before the next run, beside the target and the result the row already
  shows. It is read at a glance during play and during a lookup before
  playing a scenario; the first run of a visit with Follow on shows it only
  once that run lands.
- **Sessions** (PR #359; design in #355). The app groups your runs into
  sessions: the runs separated by breaks of no more than 30 minutes. A
  session reads as in progress until 30 minutes after its last run.
  *Problem solved:* "how is this session going?" needs the app to know what
  a session is, and so does nearly everything planned after it: time spent,
  the trend verdict, and the typical run.
- **Time in runs** (Run History page, PR #492; design in #491). Scenario Stats
  says how long the scenario's runs took and how many there were, such as
  `Total: 3 hr 8 min in 188 runs`, and the latest-run card says the same for
  the run's session. The time leaves out pauses, restarts, freeplay and the
  breaks between runs, and an old run with no recorded length turns it into a
  minimum. *Problem solved:* "how much have I played this?" had only a run
  count for an answer, which can't say that a two-minute scenario took twice
  as long. The latest-run card's time counted the breaks, so a long one could
  make 31 minutes of runs read as over an hour.
- **Older runs land on the same sensitivity axis.** Runs recorded on a game's
  own sensitivity scale are shown in cm/360 like everything else, with a
  chart hover that names the setting and DPI each was recorded at, and the
  playlist tables' PB cm/360 column fills in for them. *Problem solved:* a run
  from the Valorant-scale era used to sort as `0.2` among centimeters and sit
  at the wrong end of the axis, so the history could not be compared across
  the switch. Runs too old to convert keep their original label.
- **Run notifications** (PR #376; design in #354). Every new run shows
  one plain toast, on whatever page is open: "New run detected", the
  scenario's name, and a link that opens that scenario on Run History. It
  says nothing about how the run went, because the page shows that beside
  the run for as long as the run exists. A run that beats your personal
  best gets the celebration below instead, and runs detected together
  share one toast, for the newest. The toast replaces itself rather than
  stacking, and a run the app imported more than a couple of minutes
  before a page could show it reaches the page silently. One switch on the
  Settings page, Run notifications, turns the toast off: the page still
  updates, a personal best still celebrates when celebrations are on, and
  a run file that failed to import still says so. *Problem solved:* the
  toast used to carry the verdict on a run, for eight seconds, and only
  while the chart page was open on that run's scenario. On a playlist's
  scenario table, picking what to play next, nothing said the app had
  seen the run at all. Now a toast confirms it on every page, one click
  from where the run is judged. It costs some quiet, and the toast no
  longer says how the run went from across the room: that takes a look at
  the latest-run card.
- **Time-scored scenarios are measured by pace** (PR #343; design in #329).
  Some scenarios score the time left on a countdown when you finish the task.
  On those, the app measures by pace, how fast a run finishes compared with
  your personal best: the Next Rank column reads "+2.8% faster to Lavender",
  the score threshold line and its verdict judge a percentage of your
  personal best's pace, and a new personal best says how much faster you
  finished. The app recognizes such a scenario on its own, from the
  performance files KovaaK's writes beside your runs, and a scenario it can't
  recognize reads as it always did. *Problem solved:* a few points on these
  scenarios are a few seconds, a large share of the run and a tiny share of
  the score, so every percentage of the score lied in the same direction. A
  95% threshold passed every run, and "closest to ranking up" put these
  scenarios first when they were several times further away than they
  looked.
- **Personal best celebration.** A run that beats a scenario's personal best
  gets a short burst of confetti and a toast of its own: "New personal best",
  naming the scenario, the score, and how far ahead of your old best it landed.
  It fires on whatever page you are looking at rather than only on Run
  History, and for every scenario rather than the one on screen, because a
  personal best is an achievement whatever you happen to be watching. The
  toast stays until you dismiss it, because the run that earned it was played
  in a fullscreen game and the news should still be there when you alt-tab
  back; a hidden tab (minimized, or behind another tab) holds the animation
  until you come back to it. It also triggers the background rank
  refresh, as it always did. A Settings control picks which animation plays,
  Confetti, Fireworks, Cannons, or Stars, or turns the whole thing off, with
  a Preview button beside it so the effect can be seen without setting a
  personal best, and it is independent of the Run notifications switch: one is
  about routine runs, the other about the moment worth interrupting for. If
  your system asks for reduced motion, the toast still shows and the animation
  does not. *Problem solved:* the one moment every run is chasing used to pass
  in silence, with the run toast reporting a threshold percentage or a
  placement instead of the achievement itself — and it passed in silence
  wherever you were not looking, which on a benchmark run is usually the
  playlist page.
- **Quiet by default.** Toasts are reserved for what you did, what you
  achieved, and failures you would act on. A condition that stays true — no
  username configured, a leaderboard lookup that failed, a scenario with no
  runs yet — explains itself where it happens instead of interrupting again on
  every scenario switch. *Problem solved:* with no username set (the default
  on a fresh install) the app used to report that supported state as a red
  error on every rank render, stacking into a wall of red during normal play;
  now nothing turns red unless something you asked for failed, or a run of
  yours failed to record.
- **No username means quiet, on the position surfaces too** (PR #227). With
  no KovaaK's username configured, opening a playlist skips the position
  update entirely and the table says "Positions unavailable. Set your
  KovaaK's username in Settings."; clicking Refresh on Run History
  answers with a blue notice naming the missing username. *Problem solved:*
  a fresh install could not open a playlist without watching a progress line
  count through an update that was fetching nothing, then land on a red
  "couldn't update 16 of 16 positions" — and Refresh answered the same
  configuration state with an anonymous "Position refresh failed". Both now
  name the actual condition and point at where to fix it. That red playlist
  toast is gone for every cause, not just a missing username (PR #253): a
  position update that comes back short now says so in the line above the
  table and nowhere else, because a toast repeating a count already on screen
  is an interruption that buys nothing. (A username that is set but wrong is
  still not named anywhere: the table reports the positions as unavailable
  without saying why, and Refresh still answers with a generic failure.)
- **Rank overlays.** Benchmark rank thresholds drawn onto the plots.
  *Problem solved:* a raw score is meaningless without context; the overlay
  shows which rank band a score sits in and how far the next band is. By
  default it draws only the bands around your scores, so the runs fill the
  chart; a **Show all ranks** chart option draws the whole ladder instead, for
  when you want to see how far the climb goes rather than what is next.
- **Accuracy targets** (Run History page, PR #452; design in #449). An
  **Accuracy targets** chart option, off to start, writes beside each rank
  line an estimate of the hit accuracy that rank needs, such as 39.2% beside
  Saffron (2350). On a tracking scenario a run's score is about its accuracy
  times a fixed amount, so the app works that amount out from your own runs
  since the scenario's last update, once at least 5 of them agree on it, and
  assumes the fire button is held for the whole run. A scenario whose runs
  disagree, as click scenarios' usually do, or one scored by completion time,
  gets none, and a quiet note under the chart says why. *Problem solved:* on
  tracking you aim for an accuracy, not a score, but the chart showed only
  each rank's score, so "how accurate do I need to be for Saffron?" meant
  working out a score at 100% that nothing on screen shows. The figures are
  estimates, rounded up to a tenth, because shots vary a little from run to
  run, and they sit outside the plot so the chart keeps its shape. Off, the
  chart is exactly as it was.
- **New PB stars on the chart** (Run History page, PR #346; design in #337;
  Score vs Run in PR #370). On Score vs Run and Score vs Time, a gold star
  marks each plotted run that
  beat the scenario's personal best when it was played. The rule is the
  celebration's: strictly above every earlier run of the scenario, at any
  sensitivity and however far back, so a tie and a scenario's first run get
  no star. There is no setting. The stars follow Point size, and clicking
  New PB in the legend hides them until the chart next redraws. *Problem
  solved:* a new personal best was celebrated at the moment of the run and
  then left no trace. Every run on the chart was the same dot, and a day's
  runs shared one position, so the runs that set each best could only be found
  by comparing every dot with all the ones before it, and within a day not at
  all. The chart now shows what you reached and when. The stars record
  achievements and judge nothing: a personal best only ever rises, so a row
  of stars can't say whether you're improving.
- **Point size and color** (Run History page, PR #241; design in
  #238). Chart options can make the raw run points smaller, larger, or a color
  you choose, from eight curated swatches or any hex value. *Problem solved:*
  the points are one fixed size and one fixed blue, which is too faint to pick
  out on some charts, too heavy on a dense history, and not everyone's easiest
  color to read. Leaving the size on Default and the color on Automatic keeps
  the chart exactly as it was, so the feature costs nothing to ignore. It
  deliberately stops there: nothing else about the chart is customizable,
  because a graph that answers "am I improving" should not turn into a style
  editor.
- **Chart options beside the chart** (Run History page, PRs #209,
  #215). The graph's display preferences — the overlays, and the score
  threshold and its percentage — open in a panel next to the chart, grouped by
  what they affect, and collapse back out of the way. On a narrow window the
  panel stacks above the chart. *Problem solved:* these settings used to live
  in a modal that dimmed and blocked the only surface that shows what they do,
  so picking a threshold percentage meant guessing, closing the modal to look,
  and opening it again. Now the chart answers immediately. The same change
  gave the page a name of its own, Scenario Performance then and Run History
  since, so "Settings" means the Settings page and nothing else — the modal,
  the button that opened it, and the navbar link had all been calling
  themselves Settings, two of them with the same icon.
- **One color language for notices** (PR #260; design in #256). Every notice
  the app prints into the page now uses the same severity colors the toasts
  use — blue for information, yellow for caution, red for a failure — and
  carries a matching icon. The first-run setup card is tinted and iconed like
  the rest, and turns yellow in the state where nothing can be plotted until
  it is answered. *Problem solved:* the surfaces that most needed attention
  were the faintest things on the screen. The setup card was a white card on a
  white page, the alerts were the palest wash in the palette with nothing to
  anchor them, and one purely informational banner was tinted red for no
  reason, so a color told you nothing about how much it mattered. Nothing the
  app says changed; only how loudly it says it.
- **Every action visibly answers** (PR #263; design in #257). Toasts about
  different things now stand side by side, and a toast about the same thing
  replaces its own previous copy by popping back onto the screen with a fresh
  eight seconds. A success also takes away the failure message it answers, so a
  red toast never lingers beside the green one that supersedes it.
  *Problem solved:* importing a second playlist while the first one's toast was
  still up showed nothing at all, which reads as a failed import. The same trap
  caught every retry in the app: the failed-import dialog keeps your pasted code
  so you can correct it, but a second failure inside eight seconds answered with
  silence, and spam-clicking Refresh either stacked identical toasts or gave
  nothing back. Now every click gets an answer you can see, and nothing is
  quietly swallowed.
- **The app reads as if one person wrote it** (PR #291; design in #247). Every
  message, label, tooltip, and notice follows one short set of copy rules:
  whole sentences, one name for each thing, everyday contractions, a control
  named in a sentence set in bold, and error messages that say what happened
  before what to do. *Problem solved:* the text was written one feature at a
  time, so the same missing setting read four different ways on four pages,
  some messages sounded like a log file, and the punctuation that makes app
  copy read as machine-written ran through all of it. With a launch post
  about to put the app in front of new users, the copy is now something a
  cold reader can trust, and a test keeps the em dash from creeping back.
- **The lines that ask something of you look like it** (PR #298; design in
  #281). The stats-folder line at the top of Home and Run History, the line
  that asks for a restart after a save, and the Settings page's restart
  notice are now yellow panels with a warning icon, like every other notice
  in the app. Nothing they say changed. *Problem solved:* the three messages
  that tell you the app needs something from you were the faintest text on
  the screen, and one of them was printed in a color the app otherwise uses
  for a save that only half worked.

### Standing: where do I rank

- **Typical score and its spread** (PRs #398, #400, #402 and #401; design in
  #382). Run History leads Scenario Stats with the median of the scenario's
  last 20 runs, known after enough runs and sessions, and charts its history
  inside bands for the middle half and middle 80% of those scores. Old
  support dims the card and fades the chart, with supporting counts and dates
  available on hover. *Problem solved:* a PB records one achievement but
  cannot show the level a player's runs usually reach or how consistent
  those runs are. The shared summary makes that level visible before later
  judgments depend on it, while the recent-run count discloses a return
  that still includes older play.
- **The target and result together on Run History** (PRs #380, #383 and #384;
  design in #379). The top row gives the selected
  scenario's personal best and its next rank's score a card beside the latest
  run. The benchmark category and the scenario's total stay together in
  Scenario Stats, and the leaderboard percentile moves beside the PB.
  *Problem solved:* the record to beat used to be only a chart line that
  could be hidden, the next rank was on another page, and the latest-run
  card spent most of its width on empty space. The two scores now compare
  at a glance, with the benchmark's category explaining what is being
  practiced. Relative ages also show the break since the last run without
  calculating it from a clock time.
- **The latest-run card follows the selection** (Run History page, PR #391;
  design in #388). The latest-run card reports the selected scenario's
  latest run, however old, and names its session on hover, such as
  `Oct 16, 2:00 PM session`. Last played left Scenario Stats, since
  the card now says the same, and the run list's heading line left the
  screen, since the card names the scenario right above it. *Problem
  solved:* looking a scenario up before playing it set the PB card beside the
  last run of another scenario, so the two big scores could not be compared.
  Now they always describe one scenario, and a lookup shows when it was last
  played and how that run went. With Follow off, a run on another scenario no
  longer reaches the card; its toast's link and the All scenarios view lead
  to it. The chart ring and the run-list highlight now identify that same
  selected-scenario run, so finding its point or row while browsing no longer
  depends on whether it was the last run played across all scenarios
  ([2026-10-23](decision_log/2026/2026-10-23-run-history-highlights-the-selected-scenarios-latest-run.md)).
- **The latest run against the typical run** (Run History page, PRs #431
  and #434; design in #430). The latest-run card says how far the run was
  from the scenario's typical score as it stood when the session began, such
  as `3.6% above typical at session start · 85.8% of PB`, with a clock when
  that value was old. Its first line drops the scenario's name, its session
  details share one line, it ends with the run's cm/360 and accuracy as the
  PB card ends with the PB's, and the three score cards line up from the
  top. *Problem solved:* measured only against the PB, almost every run read
  as a miss, so a good run looked like a failure and the card couldn't
  answer *how did that run go?* at a glance. The typical run is how this app
  judges skill, and the PB stays the record beside it.
- **Scenario rank and percentile** (PRs #8–#10). The Run History page
  shows your global leaderboard standing for the selected scenario, led by
  its percentile — `82.33% percentile`, with `Position 11,290 of 63,892` on
  hover. It's read from a local cache
  (one-week TTL) and refetched when a selection finds it stale, after a new
  personal best, or on manual Refresh — not fetched live on every view.
  Hovering the value also shows when it was last updated. *Problem solved:* raw scores aren't comparable
  across scenarios, but percentile is; it turns "804.2" into "top 18%," which
  is the number a player actually reasons with.
- **Score-aware rank refreshes** (PRs #38, #40). After a new personal best,
  the app polls the leaderboard in a bounded backoff (five attempts over
  about a minute) waiting for it to catch up, never regressing the display.
  If the leaderboard still lags when the attempts are exhausted, the cached
  value stays put and the manual Refresh button is the authoritative escape
  hatch. *Problem solved:* trust — a rank display that lags your own PB for
  a week undermines the whole feature.

- **Leaderboards page** (PR #498; design in #496). For any scenario whose
  leaderboard the app knows, the page shows the accuracy and the sensitivity its
  top 100 players set their scores with, as two charts with the median and the
  middle ranges written on them, and a table. It names no player and needs no
  KovaaK's username. What the accuracy says depends on the scenario: on tracking it
  is nearly the score itself, and on one-hit clicking the width of the range is the
  useful part, since quite different accuracies reach the top. *Problem solved:*
  the app could say where a player stands on a scenario, but not what good play on
  it looks like. Whether to push for accuracy, and what sensitivity the best
  players use, meant scripts against KovaaK's API or watching videos. It is a
  reference and not a target: it doesn't compare the player's own runs, and says
  nothing yet about speed.

### Planning: what should I train

- **Typical score on the scenario table** (PR #414; design in #408). Each
  scenario table shows the typical score beside the PB, and a benchmark's
  also shows the rank it reaches with how far toward the next, such as
  `Celadon · 7%`. Sorting that Typical Rank column lists the scenarios from
  weakest to strongest by usual play, on the benchmark's own ladder. An old
  value keeps its place, marked with a clock and explained in its hover.
  *Problem solved:* the table judged every scenario by its personal best, so
  one lucky run decided its rank, and scores can't be compared across
  scenarios, so nothing on the table showed where a player is weak. The PB
  columns beside it keep the record.
- **Playlist-level overview** (PRs #78, #83). A sortable table at `/playlists`,
  one row per imported playlist with coverage, runs, last-played, and
  aggregate-percentile stats; each row drills into that playlist's scenario
  table. *Problem solved:* the scenario table answers "where am I weak *within*
  a playlist," but not "*which* playlist deserves attention" — this surfaces
  stale and weak playlists at a glance and directs training focus across
  playlists, the way the scenario table already does within one.
- **Live percentile warmup** (PRs #129, #130, #132, #133). Played scenarios
  from visible playlists fill their percentile caches politely in the
  background; the overview shows honest coverage placeholders and live
  remaining/ETA or paused status until complete. *Problem solved:* a cold cache
  no longer produces misleading partial medians or makes the user open every
  playlist by hand before cross-playlist weakness comparisons become useful.
- **Playlist show/hide** (PR #87). Per-playlist Hide/Unhide on the
  overview, a "Show hidden" toggle for managing hidden ones, and hiding
  filters every playlist dropdown (Run History filter, Journey
  picker). Hidden playlists stay loaded — routes and rank overlays keep
  working. The Run History filter still lists a hidden playlist
  while it is the one selected, so arriving from a hidden playlist's scenario
  table shows its name; it leaves the list when another is picked. *Problem
  solved:* focus — dropdowns and the overview show only the playlists you
  care about, which is what makes shipping the full benchmark library
  tolerable.
- **Bundled benchmark library** (PR #90; expanded by the 2026-07-11 curation
  import). Every importer-generated benchmark (216 files) ships with the app
  and loads at startup; Voltaic and Viscose are visible by default and the
  rest wait behind "Show hidden" on the Playlists page. *Problem solved:* enabling a benchmark used to mean
  manually copying a JSON file and restarting — now it's one unhide click,
  and app updates refresh the whole library automatically.
- **Bundled scenarios ship their leaderboard IDs** (PR #169). Every scenario
  in the bundled benchmark library carries its KovaaK's leaderboard ID, folded
  into the local name→ID mapping cache at startup. *Problem solved:* opening a
  bundled playlist you have never played used to resolve each scenario's
  leaderboard ID one slow, timeout-prone name-search call at a time — now those
  IDs are already known, so first opens of unfamiliar playlists are faster and
  less flaky, even before a username is configured.
- **Playlist scenarios overview** (PRs #12, #15, #16, plus progressive fill in
  PR #127 and PB Date in PR #216). A sortable table of every scenario in a
  playlist — position, total players, percentile, last played, runs, PB Score,
  PB Date, PB cm/360, PB Accuracy. Long playlists scroll inside the table so
  the column labels remain visible while scanning deep rows. The local and
  cached parts paint immediately; unresolved leaderboard cells animate and
  stream into place with a counter instead of hiding the table behind a
  minutes-long spinner. *Problem solved:* the headline use case is *"show me
  the scenarios where I'm worst, sorted ascending — that's my training
  priority list."* It also surfaces scenarios gone stale, and remains usable
  while KovaaK's is slow or unreachable. Last played tells you recency of
  play while PB Date tells you recency of improvement, so sorting PB Date
  ascending surfaces plateaus — scenarios still being played whose best
  hasn't moved. A session-planning tool, checked at the start of a training
  session.
- **Rank and next-rank gap on benchmarks** (PR #321; design in #320). A
  benchmark's scenario table shows the rank each scenario's personal best has
  reached and how much that personal best has to grow to reach the next one,
  such as "+4.8% to Gold", with the threshold and the points still needed on
  hover. Sorting the gap ascending lists the closest ranks first. Both come
  from the bundled thresholds and the local personal best, so they appear
  with the table and work offline. *Problem solved:* "which scenario is
  closest to ranking up?" is the everyday benchmark question, the look ahead
  between sessions and the quick pick just before one, and answering it meant
  leaving the app for Evxl or KovaaK's in-game view. A percentage compares
  scenarios whose scores run from single digits to millions, which raw points
  can't.
- **Columns menu and KovaaK's ID columns** (PR #344; design in #334). The
  Playlists table and a playlist's scenario table each have a Columns menu
  that shows or hides any column and remembers the choice in the browser.
  Each table also has one column that starts hidden: a benchmark's KovaaK's
  ID on the Playlists table, and a scenario's leaderboard ID on the scenario
  table. *Problem solved:* a benchmark's scenario table had grown to twelve
  columns with no way to drop one a player never reads, and it keeps gaining
  them. The IDs were a second gap: the app already knew both numbers, but
  trying a KovaaK's API request by hand started with a text search of a
  file. An ID is noise to a player who isn't calling that API, so it stays
  off until asked for, and the menu gives any later optional column the same
  place to start hidden.
- **Categories and subcategories on benchmarks** (PR #352; design in #338).
  A benchmark's scenario table draws the groups its author sorted the
  scenarios into, as merged, colored cells ahead of the scenario names with
  each group's name written up the side, the way the benchmark's own sheet
  and Evxl draw them. Sorted or filtered, each row names its group under its
  scenario instead, and the filter box matches group names either way. The
  grouping ships with the app, so it appears with the table and works
  offline. *Problem solved:* a benchmark holds up to 60 scenarios, and the
  table listed them as one flat run, so finding the Arm scenarios, or a
  scenario remembered by its group, meant reading names down the table or
  leaving for Evxl. The look ahead between sessions is usually asked by
  group, "which tracking scenarios are weak", and the quick pick just before
  a session needs the structure at a glance.
- **Relative "last played" timestamps** (PRs #17, #19, #23). "5 minutes ago"
  / "3 months ago" everywhere a timestamp appears, exact time on hover.
  *Problem solved:* staleness is the actual question ("how long since I
  touched this?"); absolute dates make the user do the math.
- **Aim Training Journey page** (shelved, unlinked from the navbar).
  Visualizes training-hour checkpoints across playlists. The page was left as
  work in progress and shelved on 2026-09-28: its code stays, reachable only
  by URL, and no work on it is planned.

### Getting data in

- **Settings page, and a stats folder the app finds itself** (`/settings`, PRs
  #181–#184). The stats folder, KovaaK's username, and Steam ID are edited in
  the app and stored in a file the app owns; a start with nothing configured
  looks the stats folder up on this machine and stores what it finds. *Problem
  solved:* configuring the dashboard used to mean finding a TOML file and
  typing a Steam library path into it, and a moved Steam library turned that
  chore into a dashboard that refused to start. It now starts regardless —
  empty pages and a hint pointing at Settings when there is nothing to show —
  and usually needs no configuration at all. Changes that cannot safely take
  effect under a running app say "restart to apply" instead of pretending.
- **The Settings page suggests what the machine already knows** (`/settings`,
  PRs #189, #191, #193). The stats-folder box lists every Steam library that
  holds a KovaaK's stats folder, and a Detect button checks this machine's
  Steam accounts against KovaaK's and fills in the account it can prove is
  yours — offering the ones it found when it cannot prove exactly one. *Problem
  solved:* the page used to accept only what the user could type from memory.
  A username typo produced silently absent ranks, nobody knows their 17-digit
  Steam ID offhand, and repairing a wrong-library stats folder meant digging a
  deep path out of Explorer — all of it answerable from Steam's own files plus
  one public KovaaK's lookup. Identity now arrives verified rather than
  remembered, and a wrong pick is repaired by choosing a suggestion. Nothing is
  written until Save, so a suggestion is never a decision made for the user.
- **A fresh install explains itself, once** (Home page, PRs
  #235, #236). A setup card appears while something has never been asked
  about, or while saved settings cannot be read: it says so when no stats
  folder was found, when a settings file exists that this build cannot use,
  and otherwise offers the KovaaK's account that turns leaderboard positions
  and percentiles on. In every case it points at the Settings page and nothing
  else; the account offer can be skipped, which turns position lookups off and
  never asks again. The playlists overview says the same thing where its
  percentile columns read N/A. *Problem
  solved:* a first launch usually charts runs with no setup at all, which left
  the one optional feature invisible unless a user stumbled onto it, and when
  the folder lookup missed, exactly one page explained why everything was
  empty. The app now states what is missing without a wizard, and stops asking
  the moment the user answers — including when the answer is no.
- **A Home page** (PR #373; design in #356). The app opens on a small
  Home page that holds first-time setup and one line saying how many runs it
  found, across how many scenarios. *Problem solved:* setup belongs to the
  app and not to one scenario's history, and a new user's first question
  after setup is whether the app found their runs. Home stands in for an
  overview of all play, which is planned and not yet designed, so until then
  each start of the app is one click from Run History.
- **The navbar marks the open page** (PR #377). The link of the page that is
  open has a tinted background and a blue label, and a screen reader is told
  which link it is. *Problem solved:* the navbar looked the same on every
  page, so nothing but the page's own content said where the user was.
- **Playlist import via sharecode** (Playlists overview page, PR #92;
  previously the old chart page's Settings modal). *Problem solved:* onboarding a playlist
  takes one code paste, not hand-building a scenario list. Lives on the
  playlist management surface, where the imported playlist lands as a new
  visible row; a duplicate-code refusal whose playlist is hidden points the
  user at the Show hidden switch and the row's eye icon. Besides position
  lookups and Leaderboards, the only part of the app that requires an internet
  connection.
- **Playlist delete & superseded-copy cleanup** (Playlists overview page, PR
  #98). A per-row Delete on user playlists removes the `data/playlists/` file
  after confirmation (bundled benchmarks offer Hide instead — a share-code
  re-import would come back rank-less); a one-click cleanup clears user files
  left dead by the bundled library flip. *Problem solved:* the user prunes
  playlists and stale copies in the app — with a confirmation guard and no
  filesystem surgery — instead of hunting down JSON files by hand.
- **Code-based playlist identity** (PR #67). Playlist
  codes, not names, identify imported and bundled playlists; duplicate names
  stay visible with disambiguated labels, and imports are stored under
  `data/playlists/`. *Problem solved:* same-named playlists no longer
  silently overwrite each other in memory or on disk, and user imports no
  longer live in the committed bundled-playlist root.
- **Benchmark importer** (`scripts/benchmark_importer/`, PRs #45–#48). Merges
  Evxl playlist resolution with KovaaK's rank thresholds into reviewable
  benchmark files under `resources/benchmarks/`. *Problem solved:*
  rank overlays need threshold data that no single public API provides; the
  importer builds it reproducibly, with provenance, instead of by hand.

### Getting and updating the app

- **One-line install with a self-updating shortcut** (PRs #155, #159, #163).
  The whole install is one line pasted into PowerShell: it brings its own
  Python and uv, asks nothing at all, and leaves a desktop shortcut (finding
  the KovaaK's stats folder moved into the app itself, above). Each launch
  updates to the newest release before starting, and
  quietly runs the version already installed when there's no internet.
  *Problem solved:* the audience is Windows gamers, not Python developers —
  "clone the repo, install uv, run `uv sync`" excluded most of them. Everything
  it installs stays in one folder, so uninstalling is deleting that folder and
  the shortcut.
- **Every build says what it is, and installer-era releases can be rolled back**
  (PRs #154, #158, #159). Releases are dated, immutable, and kept forever; the
  running build records its commit in the log. *Problem solved:* a bug report
  couldn't be tied to a version, and a bad push had no "go back to yesterday" —
  installing an older tag now pins it there until the user opts back into
  updates. Rollback targets must ship the installer and launcher, so
  `v2026.07.19.4` is the earliest; older tags predate that contract and their
  installs abort.
- **The version is on the Settings page** (PRs #188, #190). The page names the
  release tag, with the commit it was built from underneath, and a freshly
  updated app knows its own tag from its first session. *Problem solved:* the
  two moments anyone wants a version are right after an update ("the console
  said it updated — did it?") and while writing a bug report, and until now the
  answer sat in a tooltip on the header's GitHub icon, where nobody looks. It
  used to read "unknown" for the whole session after an update — exactly when
  it was most likely to be checked, and exactly the look of a failed update.
- **Somewhere to send a bug report** (PRs #228, #229). GitHub Issues is the
  place, with a bug form and a feature form so a report arrives with what it
  needs instead of as a paragraph the maintainer has to interview. The bug
  form asks almost nothing — what happened, the app version, and one attached
  log file — and the Settings page fills in the version and shows where the
  log lives, so filing one is a click rather than a hunt through
  `%LOCALAPPDATA%`. Before the upload box, the form says in plain words that
  the issue and its attachments are public and what the log contains — the
  KovaaK's username and Steam ID already stamped on your leaderboard scores,
  your scores and play times, and paths that may name your Windows account —
  and invites you to open it in a text editor first. *Problem solved:* the app
  runs entirely on the user's machine and phones nothing home, so a failure
  nobody else can reproduce is only diagnosable if the user can hand over the
  evidence — and they will only do that if what they are handing over, and to
  whom, is stated honestly rather than buried.

**The browser tab is optional.** The desktop shortcut opens the dashboard in
a browser tab every time it starts, which is right the first time and wrong
for anyone who keeps that tab where they want it and restarts the app often.
One setting in `config.toml` turns the tab off; the console window still
prints the address. *Problem solved:* a beta tester who restarts the app
several times a session was collecting a new tab on each restart, and the
app cannot reuse a tab it did not open — nothing in Windows or the browsers
will focus a tab already showing a URL. So the honest fix is to stop making
new ones rather than to promise a reuse that does not exist.

**The dashboard can be opened from another device.** By default the app serves
only the machine it runs on. One setting in `config.toml` widens that to the
whole network, so the dashboard opens on a phone or a second PC at that
machine's address. The setting is off by default and says plainly what turning
it on costs: the app has no login, so anything that can reach the address can
read the run data and change the settings. *Problem solved:* the stats live on
the gaming PC, but that is often the worst place to read them — mid-session,
between runs, the useful screen is the one already in your hand. Without this
the only way to see a scenario's history was to stop playing and alt-tab.

## Where it's going

Sequencing and design state live in the [roadmap](./roadmap.md). The unsolved
user problems (each becomes a roadmap milestone when it's next up):

- *"Is my current training working?"* — a per-scenario improving /
  plateauing / declining verdict, not just a plot to squint at.
- *"How did the rest of this session go?"* — Run History lists one
  scenario's runs by session. The session across scenarios, each scenario in
  the order it was played, is the view still to come.

## Maintaining this doc

Update the feature inventory in the PR that ships a feature (step in the
AGENTS.md shipping checklist). One or two sentences per feature on the
*problem it solves*; design details belong in the decision log and
architecture doc, not here. If a feature is removed or its purpose changes,
edit the entry — this doc describes the present, git history keeps the past.
