# 2026-12-23: Without A Username, The App Contacts KovaaK's Only When Asked

Status: Accepted

With no KovaaK's username in effect, the app makes no network request on its
own, and contacts KovaaK's only when the player asks it to. The docs used to say
that such an app runs fully offline. The new Leaderboards page needs no
username, so that stopped being true of everything a player can click. A player
who left the username empty still gets no request they didn't ask for.

**Ruling and delivery.** LB1 of the Leaderboards proposal,
[#496](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/496),
ratified by the maintainer on 2026-12-23. Their direction before that, answering
a recommendation to require a username: "I think it would be simpler to change
the promise. The Kovaaks API does not require a username to query leaderboard
data." Asked whether picking a scenario is enough of an ask, they said "Yes".
Built in
[#498](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/498).

**What counts as asking.** A click that says what it does: picking a scenario or
pressing Refresh on Leaderboards, Detect my accounts in Settings, and importing
a playlist. Opening a page never does. The player is told before the first pick:
until then the page reads `Select a scenario to load its leaderboard from
KovaaK's.` A load button was the alternative, and adds a click to every
comparison.

**"In effect" means the username the app is running with.** One cleared in
Settings stays in use until the app restarts, as the page's restart notice says
([2026-08-02](2026-08-02-restart-scoped-settings-are-pinned-at-boot-and-the-stats-folder-finds-itself.md)).

**The old wording was already untrue.** Detect my accounts and playlist import
contact KovaaK's with or without a username. The user guide's
[What it talks to](../../user_guide.md#what-it-talks-to) said it more carefully,
that the app makes no network requests on its own, and that sentence is now the
promise everywhere.

**What stays off without a username.** Position, percentile and total player
lookups, and the background worker that fills percentiles.

**What this replaces.** The rule in the
[2026-08-01 entry](2026-08-01-no-username-stays-fully-offline--user-independent-totals-rejected.md)
that no leaderboard feature makes network calls without a username. Its
rejection stands: player totals are not fetched by themselves when a playlist
opens. That request would come from no click, and a leaderboard's size alone
answers no question.

**What holds it.** `tests/test_leaderboards_browser.py` loads the real page in a
browser and counts the requests that leave the app. A test that calls the
callback can't hold the promise, because what a page load sends is decided by
Dash and the browser.
