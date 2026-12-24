# KovaaK's API Notes

Living notes for the KovaaK's webapp backend endpoints this project relies on.

These endpoints are treated as external contracts that may change. When we discover a new quirk, update this file and add regression coverage when practical.

Base URL:

```text
https://kovaaks.com/webapp-backend
```

## Rate Limiting

KovaaK's may return HTTP `429 Too Many Requests` during bursty access patterns, especially cold-cache playlist table loads that fetch many scenario ranks and totals.

KovaaK's also has slow spells where `/leaderboard/scores/global` takes 9–28
seconds to respond but still returns valid data (measured 2026-07-13). The
request timeout must clear that band: it defaults to 30 seconds, configurable
via `kovaaks_api_timeout_seconds` in `config.toml`.

Project retry policy:

- Retry GET requests once on HTTP `429`.
- Retry GET requests once on connection-level failures (`requests.ConnectionError`, which includes `ConnectTimeout`): the request never reached the server, so a retry is safe.
- Never retry read timeouts (`requests.ReadTimeout`): the server received the request and is still working on it — abandoning the read does not cancel the server-side query — so an immediate duplicate doubles KovaaK's load with almost no chance of finishing sooner (2 of 63 retries succeeded during the 2026-07-13 slow spell).
- Honor `Retry-After` when present.
- Fall back to a short default delay when `Retry-After` is absent or invalid.
- Cap the retry delay so the UI does not stall for a long server-requested wait.
- Do not retry non-429 HTTP failures or unexpected exceptions.
- Do not show a UI notification for a recovered retry. If the retry also fails, normal service-layer failure handling applies.

Connection reuse:

- KovaaK's GET requests use one `requests.Session` per worker thread.
- Thread-local sessions allow keep-alive connection pooling during cold-cache playlist table loads without sharing one mutable `Session` across concurrent workers.

Client identification:

- Every request carries a product-token `User-Agent` set once per session at construction, shaped `Corporate-Serf-Dashboard/<release label> (+<repo URL>)` — for example `Corporate-Serf-Dashboard/v2026.08.09.9 (+https://github.com/MingoDynasty/Corporate-Serf-Dashboard)` (release tags are CalVer).
- The release label is the build's tag for installs and `dev` for checkouts, so server-side logs (and our own `data/logs/debug.log`) separate release traffic from development traffic.
- Client-side courtesy only: KovaaK's has never asked for it, and nothing in the app's behavior depends on it.

## Endpoint Summary

| Endpoint | Project Use | Authoritative For Current Rank? | Notes |
| --- | --- | --- | --- |
| `/leaderboard/scores/global` | Current rank lookup and leaderboard total lookup | Yes | Use with `leaderboardId`. Add `usernameSearch` only for user rank lookup. |
| `/user/scenario/total-play` | Metadata hydration/upsert for `scenarioName -> leaderboardId` | No | Can lag behind current score/rank. Returns `null` for unknown usernames. |
| `/user/scenario/last-scores/by-name` | Not used | No | A user's last 10 runs of one scenario, with each run's attributes. |
| `/user/profile/by-username` | Identity detection: verify a local Steam persona against a KovaaK's profile | No | Unauthenticated. HTTP `409` is the confirmed "no such player" answer. Request parameters are never logged. |
| `/scenario/popular` | Exact-name fallback for leaderboard ID resolution | No | Search can return many variants; require exact `scenarioName` match. |
| `/benchmarks/player-progress-rank-benchmark` | Existing benchmark progress flow | For benchmark playlists only | Requires a benchmark ID, sent as `benchmarkId`, so it does not cover all playlists. |
| `/playlist/playlists` | Playlist discovery/metadata inspection | No | Does not include leaderboard IDs in observed responses. |
| `/game-settings` | Provenance for the in-repo sensitivity-scale capture; not called at runtime | No | Per-scale conversion formulas. Captured to `resources/sensitivity converter/response.json`. |

## `/leaderboard/scores/global`

Example current-rank lookup:

```text
GET /leaderboard/scores/global?leaderboardId=98330&page=0&max=100&usernameSearch=MingoDynasty
```

Example total-ranked-players lookup:

```text
GET /leaderboard/scores/global?leaderboardId=98330&page=0&max=1
```

Where to find a `leaderboardId`: a playlist's scenario table shows it in the
Leaderboard ID column, which starts hidden and is shown from the table's
**Columns** menu. The number there is the one the app itself sends to this
endpoint, from its permanent name-to-ID mapping. A scenario the app hasn't
resolved reads `N/A`.

Fields we rely on:

- top-level `total`: row count for the query
- `data[].rank`
- `data[].score`
- `data[].steamId`
- `data[].webappUsername`
- `data[].steamAccountName`

Important behavior:

- With `usernameSearch`, `total` is the number of search matches, not the leaderboard population.
- Without `usernameSearch`, `total` is the total number of ranked players for that leaderboard.
- `usernameSearch` is partial/fuzzy enough that a search like `Mingo` can return multiple players.
- Prefer exact `steamId` match when configured.
- If `steamId` does not match but exact `webappUsername` does, keep the username match and surface a warning.
- Current score/rank should come from this endpoint, not `total-play`.

Fields the Leaderboards page relies on, read from the first 100 entries with
no `usernameSearch`:

- top-level `total`, as the leaderboard's player count.
- `data[].attributes.accuracyDamage` is the run's hit accuracy, hits over
  shots, as a percentage times 1,000, truncated: 107 hits of 130 shots
  (82.3077%) is stored as `82307`, which the game shows as `82.31` in the
  "Accuracy/Damage Efficiency" row of a leaderboard entry. Despite its name
  it is not damage done over damage possible, which the stats file's
  per-kill columns call Efficiency. Probed on 17 of the maintainer's PBs on
  2026-10-18, click and tracking scenarios alike, each matching the local
  stats file's first weapon row, including two whose hits do less than their
  full possible damage. None was chosen for a known headshot multiplier,
  falloff or splash damage
  ([decision log](decision_log/2026/2026-10-18-pb-accuracy-shows-hit-accuracy-as-the-game-does.md)).
  It was present, above zero and no more than 100% on all 11,596 entries of 119
  leaderboards on 2026-12-23. KovaaK's doesn't document it.
- `data[].attributes.cm360` is the run's sensitivity in cm/360. For players who
  set theirs in cm/360 it equals the value they set, on all 3,051 such entries of
  39 leaderboards. It is absent or 0 on 2.4% of those leaderboards' entries and
  8.5% of 80 others', most often on the Quake/Source scale. Some values can't be
  real, such as 0.4 at position 6 on one leaderboard: of 10,844 values above 0,
  160 were under 5.

What the response looked like on those 119 leaderboards, 2026-12-22 and
2026-12-23:

- 100 entries, or all of them on a smaller leaderboard, every time.
- About 78 KB, in a median of 0.2 seconds and 2.3 at worst.

Observed, not relied on:

- `data[].attributes.scenarioVersion` is the version of the scenario the run was
  played on. One leaderboard can mix them: on 5 of the 39, the first 100 entries
  held runs from two versions, with 24, 21, 18, 15 and 1 from the older one.

Failure handling:

- Rank lookup failures should produce `ScenarioRankInfo(status=UNKNOWN, error_message=...)`.
- Leaderboard total lookup is enrichment only. If total lookup fails, preserve the valid ranked/unranked result.
- Expected HTTP/network request failures should be logged as concise operation failures without tracebacks. Keep tracebacks for local cache, schema, or other unexpected processing failures.

## `/user/scenario/total-play`

Example:

```text
GET /user/scenario/total-play?username=MingoDynasty&page=0&max=100&sort_param[]=count
```

Fields we rely on:

- `data[].scenarioName`
- `data[].leaderboardId`
- pagination fields: `page`, `max`, `total`

Important behavior:

- Useful for initializing and upserting the permanent local `scenarioName -> leaderboardId` cache.
- Not reliable for current score or current rank; observed values can lag behind the leaderboard endpoint.
- Unknown usernames can return raw JSON `null`, not an object response.
- Some rows may have `rank: null`; generated models should allow that where the field is retained.
- Cache each page separately and use all fetched pages for metadata hydration.

Failure handling:

- `null` response means the configured KovaaK's username is unknown and should become an explicit unknown/error state, not `UNRANKED`.
- Cache failures should not block active fallback lookup. If metadata is missing, resolve the selected scenario lazily through KovaaK's APIs.

## `/user/scenario/last-scores/by-name`

Not used by the app. The [RefleK's survey](research/refleks_learnings.md)
first noted it, and the
[KovaaK's Companion survey](research/kovaaks_companion_learnings_opus.md#4-server-scores-fill-in-runs-the-stats-folder-never-saw)
probed its shape live on 2026-10-28, using the top ten players of one
leaderboard.

Example:

```text
GET /user/scenario/last-scores/by-name?username=MingoDynasty&scenarioName=VT%20Pasu%20Intermediate%20S5
```

Observed:

- A JSON array of the user's most recent runs of one scenario, at most 10.
  One of the ten players got an empty list although they were ranked on
  that scenario's leaderboard.
- Each entry has `score` and an `attributes` object with the same keys a
  `/leaderboard/scores/global` entry's `attributes` carries: `epoch` (Unix
  milliseconds, as a string), `score`, `kills`, `avgTtk`, `cm360`, `fov`,
  `fovScale`, `horizSens`, `vertSens`, `sensScale`, `resolution`,
  `pauseCount`, `pauseDuration`, `challengeStart`, `hash`,
  `scenarioVersion`, `clientBuildVersion`, `avgFps`, `accuracyDamage`,
  `modelOverrides`, and `sensRandomizer`.
- `accuracyDamage` ran from 80,473 to 96,026 over 82 runs of a tracking
  scenario, which fits the hit-accuracy reading recorded for leaderboard
  entries, but no run was matched one to one.
- The server keeps only the latest runs, so a history built from this
  endpoint has to be stored as it arrives. KovaaK's Companion does that, and
  treats a server run whose `epoch` is within 10 seconds of a local run's
  end as that run.

## `/user/profile/by-username`

Example:

```text
GET /user/profile/by-username?username=MingoDynasty
```

Unauthenticated. Used only by identity detection
(`config/identity_detection.py`), which probes each local Steam persona and
keeps a profile only when its `steamId` equals that account's SteamID64.

Fields we rely on (verified live 2026-07-20, re-verified 2026-08-02):

- `steamId` — a 17-digit string, e.g. `"76561197986713986"`. The whole point
  of the call: Steam persona and KovaaK's username are distinct namespaces
  that merely often coincide, so this equality is what turns a guess into a
  fact. Detection requires exactly that shape, and treats anything else —
  including the same digits sent as a JSON number, which cannot survive a
  float round-trip intact — as unchecked drift rather than risking a
  confident mismatch on a mangled value.
- `webapp.username` — the canonical webapp spelling, which can differ in case
  from the persona that found it. Only this spelling is stored or sent to the
  rest of the API.
- `lastAccess` — ISO-8601 UTC, e.g. `"2026-08-02T14:56:42.919Z"`. Ranks
  candidates newest-first.

The response carries much more (`badges`, `country`, `kovaaksPlus`,
`scenariosPlayed`, `steamAccountName`, `playerId`, and a large `webapp`
object); none of it is read or stored.

Important behavior:

- An unknown username returns HTTP `409` with `{"error":"Player does not
  exist"}`. That is an *answer*, not a failure: `get_user_profile_by_username`
  turns it into `None`, and detection records the account as confirmed absent.
  Every other status and every transport failure propagates, and detection
  counts that account unchecked.
- A 2xx payload missing any of the three fields above, or carrying one in an
  unusable shape, is treated the same as an outage — unchecked — never as "no
  match".
- **The direct reverse-lookup routes are unavailable** (probed 2026-07-20;
  do not re-probe):
  `/user/profile/by-steam-id` returns 404 and `/user/profile?steamId=`
  returns 401. Current detection guesses with personas and verifies.
- **A conditional route through benchmark progress works** (verified live
  2026-10-28; not used by current detection). Given a SteamID64 and a played
  benchmark, `/benchmarks/player-progress-rank-benchmark` can supply a
  scenario's `leaderboard_id` and `leaderboard_rank`. Requesting
  `/leaderboard/scores/global?leaderboardId=<id>&page=<rank-1>&max=1`
  can then supply `webappUsername`. Accept it only when that row's `steamId`
  exactly equals the original SteamID64; a position may move between calls.
  A second live check, in the Astra survey, succeeded with benchmark 458,
  leaderboard 98330, position 14738. These coordinates record that
  observation, not a fixture to assume remains current.
  Independently, the Opus survey verified six lookups for three public
  players, at positions 2 to 3,226; all returned the player's own entry.
  The route needs a ranked score on a scenario of a benchmark that is
  tried and costs at least two requests per attempt.
  An unplayed benchmark, unavailable position or identity mismatch does not
  prove the account absent. Any future fallback needs bounded attempts and
  the same privacy-sensitive request handling as persona probes. See the
  [Astra Companion survey](research/kovaaks_companion_learnings_astra.md#a-conditional-steamid-to-username-lookup-works)
  and [Opus Companion survey](research/kovaaks_companion_learnings_opus.md#1-a-steamid64-leads-to-a-kovaaks-username-after-all)
  for the independent observations and pinned resolver source.

Logging:

- This call is the one `_get_with_retry` caller that passes `sensitive=True`:
  the queried name is a Steam persona probed on the user's behalf, including
  accounts they never save, and `data/logs/debug.log` is rotated, kept, and
  collected with bug reports. Attempt lines log `<redacted>` in place of the
  parameters, and failure summaries are scrubbed of the query string that
  requests embeds in its exception text. Identity detection's own lines name
  accounts by position ("2 of 3").
- The username rides in `params`, never concatenated into the URL, so the
  `url` in every other log line stays free of it.

## `/scenario/popular`

Example:

```text
GET /scenario/popular?page=0&max=100&scenarioNameSearch=VT%20Pasu%20Intermediate%20S5
```

Fields we rely on:

- `data[].scenarioName`
- `data[].leaderboardId`
- `data[].counts.entries`

Important behavior:

- Search can return many variants for a scenario name.
- Require exact `scenarioName` match before saving a leaderboard ID.
- First page with `max=100` is expected to be enough for now; revisit only if real data disproves this.
- An empty `scenarioNameSearch` returns HTTP 400 (observed 2026-10-09 and
  2026-10-30, from a run file whose `Scenario:` line had no name). The run
  parser now rejects such a file, and the rank refresh stops on any 4xx
  status other than 429 instead of retrying it.

## `/playlist/playlists`

Example:

```text
GET /playlist/playlists?page=0&max=20&search=KovaaKsGearingMehLowground
```

Observed behavior:

- Returns playlist-level metadata and `scenarioList`.
- `scenarioList` includes scenario names/authors/aim types.
- Observed responses do not include `leaderboardId`, so this endpoint is not enough for rank lookup.
- Returns HTTP 400 on some invalid/gibberish `search` input (e.g. a pasted
  code with stray punctuation). The playlist import flow
  (`load_playlist_from_code`) catches this — along with timeouts, connection
  failures, and schema-invalid responses — and degrades it to a refusal
  message naming the pasted code rather than a raw callback error.

Null-hydration quirk (diagnosed 2026-07-17): for some real, public playlists
the search counts the match but returns a `null` record instead of the
payload. Observed for `KovaaKsCarryingGodlikeTile` ("VDIM Adept S5 -
Clicking I", 30 scenarios) — a code search returns `{"total": 1, "data":
[null]}` (a 43-byte body, confirmed live and in the app's debug.log); a search
on its display name returns 2 matches, both null. It is not a privacy setting:
Evxl reports `is_private: false`. The app's `ignore_null_playlist_items`
validator (`api_models.PlaylistAPIResponse`) drops the null so the response
looks like zero results. Import handles this by falling back to Evxl's exact
`playlist-by-code` lookup (below) whenever the search does not yield exactly
one usable record; only if that fallback also fails does the user see the
refusal.

## `/benchmarks/player-progress-rank-benchmark`

Existing app behavior uses this endpoint for benchmark progress.

Example request, as `get_benchmark_json` sends it:

```text
GET /benchmarks/player-progress-rank-benchmark?benchmarkId=2336&steamId=00000000000000000
```

Important limitation:

- Requires a benchmark ID, sent as the `benchmarkId` query parameter.
- Works for benchmark playlists, but not every playlist is a benchmark.
- Scenario rank display should not depend on this endpoint.

Where to find a `benchmarkId`: the Playlists table shows a bundled
benchmark's in the Benchmark ID column, which starts hidden and is shown from
the table's **Columns** menu. The app reads it from the bundled file's
`generated_from` stamp. A playlist imported by code has none and reads `N/A`.

Leaderboard-ID facts (verified 2026-07-19; used by leaderboard-ID seeding —
see the 2026-07-20 decision log entry):

- The endpoint accepts the placeholder Steam ID `00000000000000000` — no real
  user identity is needed. `get_benchmark_json` already sends exactly that
  placeholder, so resolving a benchmark's scenario IDs works on a username-less
  install.
- Every scenario in the response carries its own `leaderboard_id` (a stable,
  user-independent value), for the whole benchmark in one call. The benchmark
  importer embeds these into the generated playlist JSONs, and the app folds
  them into the permanent name->ID mapping cache at startup — so unplayed
  bundled-playlist scenarios resolve their leaderboard ID without the slow,
  timeout-prone exact-name search endpoint.
- With a real `steamId`, a scenario also carries the player's
  `leaderboard_rank` where they have one, which is what makes the indirect
  username lookup under `/user/profile/by-username` possible (verified
  2026-10-28).

Benchmark rank-data quirks (surfaced by `scripts/benchmark_importer`, which
merges Evxl rank names/colors with this endpoint's per-scenario `rank_maxes`
one-to-one):

- The response's top-level `ranks[]` can omit display fields (observed:
  `color`) on some tiers. Observed on benchmark IDs 2108, 2450, 2477, 2487
  (2026-07-11), which initially blocked importing those benchmarks. The
  importer never reads these display fields (served rank colors come from
  Evxl), so `api_models.Rank.color` is now optional and a missing value no
  longer fails response validation.
- The top-level `benchmark_progress` can be fractional (observed: `74452.55`
  on benchmark 2813, and similar on 2761, 2843, 2844, 2845, 2934, 2026-09-14),
  while every per-category `benchmark_progress` in those same responses is
  still an integer. An `int` field rejected the whole response and blocked
  importing those six benchmarks. Nothing reads the value, so
  `BenchmarksAPIResponse.benchmark_progress` is now a `float`; the
  per-category field stays `int` until a fractional one is observed.
- A benchmark's rank count can disagree with the Evxl rank ladder it is paired
  with, which aborts the 1:1 merge. Observed 2026-07-11 on benchmark 2412
  ("Black Dawn / Celestial Forge"), which then exposed 3 tiers
  (Emperor/Angelic/Morningstar) against Evxl's 9. That benchmark has since
  changed shape — see the next bullet — but the failure class stands.
- A benchmark can return **no scenarios at all** while still declaring a full
  rank ladder. Observed 2026-08-08 on that same benchmark 2412: 9 placeholder
  tiers (`Rank 1`…`Rank 9`, all white or near-white — eight `#ffffff` and
  `Rank 9` `#fcf1f1` — every description `-`) and an empty `categories`
  mapping, while Evxl's playlist for it still lists 36 scenarios. This is
  the dangerous shape, because the per-scenario rank-count check above never
  executes when there are no scenarios to check — the counts trivially agree.
  `build_scenarios` therefore refuses an empty result explicitly, raising the
  same typed deterministic failure, so the run records it in the ledger rather
  than writing a playlist with `"scenarios": []` and reporting a clean import.
- Upstream-adjacent gap: a mis-cased `sharecode` in Evxl's benchmark snapshot
  makes Evxl's own `playlist-by-code` endpoint return HTTP 400, blocking the
  import before this endpoint is reached. Observed 2026-07-11 as
  `KovaaksBottingRockyBm` (should be `KovaaKsBottingRockyBm`), which kept
  "Lemon Static Benchmark / Intermediate" out of the corpus; reported to Evxl
  and corrected upstream 2026-08-08, and that difficulty shipped in PR #207.
  Recorded because the class recurs rather than because this instance is open:
  `Revosect Season 4 Easy (rA)` hit the same casing drift during the PR #169
  regeneration, in that case resolving rather than 400ing.

These are upstream data issues, not app bugs; the affected benchmarks import
normally once the source data is corrected.

## Evxl `playlist-by-code` (external fallback)

Not a KovaaK's endpoint — a third-party Evxl service the app uses as the
playlist-import fallback for the null-hydration quirk above.

```text
GET https://api.evxl.app/kovaaks/playlist-by-code?shareCode=KovaaKsCarryingGodlikeTile
```

Observed behavior:

- Exact-sharecode lookup. Resolves arbitrary community playlists (verified
  against "GON MACHINE for VALO v2" and "MICRO GOLD MINE"), not just Evxl
  benchmarks.
- Response is snake_case: top-level `playlist_b64` (the raw KovaaK's offline
  playlist JSON — the app ignores it), `updated` (epoch; Evxl's copy is cached
  and can be days stale — acceptable for import), and `playlist` with
  `playlist_name`, `playlist_code`, `scenario_list[].scenario_name`, plus
  extras (`is_private`, `author_name`, `description`, `playlist_id`,
  `author_steam_id`) the app does not need.
- Unknown, **mis-cased**, or empty codes return HTTP 400. `_get_with_retry`
  `raise_for_status()`es this immediately (no retry), so the import fallback
  sees one `requests.HTTPError` and refuses.
- There is no first-party KovaaK's by-code endpoint (path and query variants
  404 or ignore the parameter).

The app consumes only `playlist_name`, `playlist_code`, and
`scenario_list[].scenario_name` (see `api_service.get_evxl_playlist` and the
`Evxl*` models in `api_models.py`). The stored code is Evxl's canonical
`playlist_code`, never the pasted input.

## Evxl benchmark pages (linked, never fetched)

Not an endpoint. These are two page addresses on Evxl's site that a
benchmark's scenario page links to. The app builds the address and the user's
browser opens it; the app requests nothing from Evxl for it.

```text
https://evxl.app/u/{steamId64}/{benchmarkName}/{difficultyName}
https://evxl.app/benchmarks/{benchmarkName}
```

Observed behavior, measured 2026-10-04 by opening the addresses in a browser:

- The first is one player's sheet for one difficulty. The second asks for a
  Steam profile and a difficulty, with the benchmark's first difficulty
  preselected. It takes no difficulty segment:
  `/benchmarks/{benchmarkName}/{difficultyName}` is Evxl's 404 page.
- Both names are Evxl's own, the `benchmarkName` and `difficultyName` of the
  benchmark snapshot, matched exactly and case-sensitively. They are not the
  KovaaK's playlist name: the playlist "Viscose Benchmark S2 - Medium" is
  "Viscose Benchmarks S2" and "Medium" on Evxl. A lowercased or unknown name
  is the 404 page.
- Evxl appends `?tab=` itself, from the tab the visitor last used, so an
  address the app builds carries no query.
- The sheet address resolved for every name tried, each segment
  percent-encoded on its own: spaces, `( )`, `[ ]`, `'`, `!`, `#`, `&`, `:`,
  `+`, a `/` sent as `%2F`, and non-ASCII such as `β` and `✯`. Evxl's own
  links to these sheets encode the same way.
- The profile-less address answered 404 for every benchmark name holding `+`,
  `/`, `&`, or `:`, percent-encoded or not ("Aimerz+ S1", "NRS 360 / Macro
  Benchmarks", "m0narcS & hizku Tracking", "SCP: Roleplay Benchmark"), and
  resolved for names holding spaces, `( )`, `[ ]`, and non-ASCII. The four
  that fail are among the characters JavaScript's `decodeURI` leaves encoded
  (`; / ? : @ & = + $ , #`), which fits a route that decodes with it. That
  cause is inferred, not confirmed. `evxl_links.py` offers no profile-less
  address for a name holding any character of that set, which covered 14
  benchmark names and 25 bundled files on that date.
- A snapshot `sharecode` can differ in letter case from the code its bundled
  file carries, the casing drift noted under the benchmark endpoint: "Revosect
  S4 / Easy" is `KovaaKsExitFraggingWideCamp` in the snapshot and
  `KovaaKsExitfraggingWideCamp` in the file. Matched case-folded, all 261
  bundled files found their names, and no two snapshot codes differed only by
  case.

The app consumes `benchmarkName`, `difficulties[].difficultyName`,
`difficulties[].sharecode`, and each difficulty's `categories` from the
snapshot: per category its `categoryName` and `color`, and per subcategory
its `subcategoryName`, `color`, and `scenarioCount` (see `evxl_snapshot.py`).
The first three build the Evxl link, and the layout gives a benchmark's
scenario table its categories and subcategories
([playlists.md](specs/playlists.md#categories-and-subcategories-on-a-benchmarks-table)).

## `/game-settings`

Not called at runtime. The app carries a capture of it instead:

```text
GET https://kovaaks.com/webapp-backend/game-settings
```

- `resources/sensitivity converter/response.json` is that capture (its
  `readme.md` records the source URL). Nothing in `source/` reads it; it is
  provenance for the sensitivity conversion, and the parser tests assert
  against it.
- Shape: one top-level key, `SensitivityAndFov`, holding a list of about 35
  scale entries. Each has `ScaleName` (e.g. `Valorant`, `cm/360`, `in/360`,
  `UE4`), a `Sens` object with `IncrementFormula` and `InchesFormula` (the
  formula strings KovaaK's own UI evaluates, plus `TypicalMinCM` /
  `TypicalMaxCM`), and an `FOV` object with `FILMS` and the `SliderMin` /
  `SliderMax` bounds.
- The stats file's `Sens Increment` equals the scale's `IncrementFormula`
  value divided by 0.07, the yaw of KovaaK's UE4 base scale. That relation is
  what the parser converts with; the field semantics are specified in the
  [decision log](decision_log/2026/2026-09-11-sensitivities-normalize-to-cm360-at-parse-time-from-the-files-own-increment-and-dpi.md).

## Derived Data

Percentile is derived from current rank and unfiltered leaderboard total:

```python
percentile = ((total_players - rank + 0.5) / total_players) * 100
```

Display with exactly two decimal places. Do not persist percentile in rank cache.
