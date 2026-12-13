# Eredivisie 2026/27: expected points and season simulator

**Live page: https://uighghg.github.io/eredivisie-xpts/**

Two small static pages (in Dutch).

`docs/index.html` shows, for every Eredivisie club:

- **xPts**: the points its chances were worth, next to the points it actually has;
- **how the season is likely to end**: average final points with a 10th–90th percentile
  range, the probability of every final position, and the probability of the title, each
  European place, the European play-offs, the relegation play-off and direct relegation.

`docs/wedstrijden.html` previews the next week of matches: the chance of a home win,
draw and away win, expected goals, the most likely scores, and what each result would
change for both clubs' season.

Both are self-contained files with no trackers and no external requests.

## How to run it

You need [uv](https://docs.astral.sh/uv/) (it installs the right Python and numpy by itself).

```bash
./update.sh
```

That one command downloads the latest data, rebuilds the page, runs the checks and, if a
GitHub remote is configured, commits and pushes the new page. If the download or any
check fails it stops, and the published page stays as it was.

Other useful commands:

```bash
uv run python -m eredivisie.build            # rebuild, reusing downloads newer than 3 hours
uv run python -m eredivisie.build --offline  # rebuild from the cache only
uv run python -m scripts.sensitivity         # how the odds move with the prior weight
uv run python -m scripts.build_priors        # once per season: last season's xG per team
```

`build/checks.txt` holds the result of every check of the last run and
`build/summary.json` the numbers behind the pages.

### Weekly automatic update

`.github/workflows/update.yml` runs every Tuesday at 06:23 UTC on GitHub Actions. It
does the same as `./update.sh`: fetch, rebuild, check, commit, deploy. A failed run
commits nothing and deploys nothing. GitHub switches scheduled workflows off after 60
days without any activity in a public repository; if that happens (for example after the
summer break), re-enable it under *Actions → Update and publish → Enable workflow*.

## Data and sources

| What | Source | Notes |
|---|---|---|
| Results and xG per match | [football-data.co.uk](https://www.football-data.co.uk/netherlandsm.php), `mmz4281/2627/N1.csv` | Free, no login. No formal licence; the site states "My data is free". Its robots.txt blocks AI crawlers but allows ordinary scripts such as this one. |
| Last season's xG per team (starting level) | [Eredivisie xG table 2025/26, Football Charts](https://www.football-charts.com/leagues/netherlands/eredivisie/xg-table/2025-2026) | "Free to use" with a credit link. Stored in `data/priors/season_xg.csv`. |
| Cross-check of results and standings; fixture dates; scores of matches whose xG is not out yet | [Wikipedia, 2026–27 Eredivisie](https://en.wikipedia.org/wiki/2026%E2%80%9327_Eredivisie) | CC BY-SA 4.0. Its table cites eredivisie.com. |
| Comparison of xPts and of the standings | [Eredivisie xG table 2026/27, Football Charts](https://www.football-charts.com/leagues/netherlands/eredivisie/xg-table) | Only compared, never shown. |
| League rules | [KNVB, Reglement play-off Europees ticket 2026/'27](https://www.knvb.nl/downloads/bestand/30196/reglement-play-off-europees-ticket-seizoen-2026-27) and the KNVB competition regulations as summarised on Wikipedia | |

Raw downloads are cached in `data/raw/` together with `manifest.json`, which records
the source URL, fetch time, size and checksum of every file. That folder is **not** in
the repository, because the sources give no licence to redistribute their files; the
page shows only numbers derived from them.

**Two data dates.** football-data.co.uk adds a weekend's matches (with xG) early in the
following week. Until then, the scores of those matches are taken from Wikipedia. They
count as results: in the standings, the simulation and the match preview. They do not
count for xPts or for team strength, which need xG; goals are never used in its place.
So the xPts table can be a few days older than the rest, and both pages say which
matches each part covers. With `--skip-official-check` Wikipedia is not used at all.

## How the model works

1. **xPts per match.** Goals of both teams are treated as independent Poisson counts
   with the team's match xG as the mean. That gives P(win), P(draw), P(loss), and
   xPts = 3 × P(win) + 1 × P(draw). Summed per team.
2. **Team strength.** A team's xG in a match is modelled as
   *venue rate × own attack × opponent's defence*, fitted on all per-match xG figures.
   So xG created against a strong defence, or away from home, counts for more.
3. **Stabilising early-season ratings.** Each team gets 10 imaginary matches against an
   average opponent at its 2025/26 level (xG for and against per match, relative to the
   league average). After 15 real matches the prior carries 40% of the weight; by the end
   of the season under a quarter.
4. **Promoted clubs** (ADO Den Haag, Cambuur, Willem II) have no Eredivisie xG from last
   season. Their starting level is the average 2025/26 xG record of that season's
   promoted clubs (Excelsior, Telstar, Volendam): attack ×0.85, defence ×1.16 of the
   league average.
5. **Simulation.** Every home/away pairing not yet played (this includes postponed
   matches) is simulated 20,000 times with Poisson goals at the model's rates. The final
   table follows the KNVB order: points, goal difference, goals scored, head-to-head
   points, head-to-head goal difference, head-to-head away goals. Clubs still level are
   separated by lot. The random seed is fixed, so the same data gives the same numbers.

6. **Match preview.** For each match scheduled in the next week, the model's goal rates
   give P(home win), P(draw), P(away win) and the most likely scores. "Op het spel"
   compares, within the 20,000 simulated seasons, how often a club reaches a goal
   (title, top 3, top 7, or finishing 16th–18th) when it wins, draws or loses that
   match; the goal that moves most is shown. A result with fewer than 200 simulations
   behind it shows a dash.

### League rules applied (2026/27)

| Final position | Outcome |
|---|---|
| 1 | Champion, Champions League league phase |
| 2 | Champions League third qualifying round |
| 3 | Europa League second qualifying round |
| 4–7 | Play-offs for one Conference League second-qualifying-round ticket |
| 16 | Promotion/relegation play-offs |
| 17–18 | Direct relegation |

Only the regular season is simulated: the page shows the chance of *reaching* a
play-off, not of winning it.

### Sensitivity to the prior weight

Probabilities (%) on data up to 6 December 2026, for different weights of last season
(in matches). The page uses 10.

| | 0 | 5 | **10** | 15 | 20 |
|---|---|---|---|---|---|
| PSV champion | 46.9 | 55.1 | **60.5** | 62.5 | 65.8 |
| FC Twente champion | 35.8 | 28.7 | **24.2** | 22.5 | 20.3 |
| Ajax champion | 8.3 | 7.2 | **6.7** | 6.3 | 5.6 |
| Willem II relegated directly | 91.3 | 88.6 | **86.6** | 84.3 | 83.5 |
| ADO Den Haag relegated directly | 37.7 | 40.6 | **43.2** | 44.4 | 44.8 |
| Telstar relegated directly | 39.5 | 37.0 | **35.4** | 34.2 | 33.0 |

The weight of 10 is a judgement call. Free data has per-match xG for this season only,
so it could not be tuned on earlier seasons.

## Checks

Every build runs these; a failed blocking check stops the build before the page is
replaced.

| Check | Blocking |
|---|---|
| The download is the 2026/27 season: match dates and the 18 expected clubs | yes |
| Every played match has xG for both teams (goals are never used instead) | yes |
| 306 matches in total, 34 per club, each pairing once home and once away | yes |
| Every match has the same score on Wikipedia | yes |
| The table rebuilt from the results equals the official standings (played, points, goals for and against). Matches that are played but not yet in the xG source are added from Wikipedia for this comparison only. During a round, a match that Wikipedia's table already counts but its results grid does not yet show is accepted only if the gap is exactly one consistent match between two clubs | yes |
| Probabilities sum to 100% per club across positions and per position across clubs | yes |
| Current points and goals equal Football Charts' table, for clubs with the same number of matches there | yes when Wikipedia supplied results, otherwise no |
| xPts per club against Football Charts' published xPts; differences over 2 points are listed | no |

## Known limits

- **One xG provider, unnamed.** football-data.co.uk does not say whose xG model it
  uses. Other sites publish slightly different xG for the same match.
- **xG is not everything.** It ignores finishing skill and goalkeeping. Simulated goals
  follow xG rates, while real goals are running about 15% above this source's xG this
  season. This is not corrected; scaling the rates up by 15% moves the headline odds by
  less than 1 percentage point.
- **Independent Poisson goals** slightly understate draws and ignore game state.
- **No squad information.** Injuries, suspensions, transfers, manager changes, European
  fixture load and recent form are not modelled; strength is one number per team for the
  whole season.
- **Small samples.** The promoted-club starting level rests on three clubs in one
  season. As a sanity check, goals of the nine promoted clubs of the last three seasons
  give a similar level (attack ×0.74, defence ×1.11).
- **Cup winner.** The KNVB Cup winner gets its own Europa League ticket. If it finishes
  in the top three, the Europa League qualifying place and the play-off places move
  down one position (play-offs for 5–8); if it finishes 4–7, the number 8 takes its
  play-off place. The page reports the base case by position.
- **Deciders.** A title, European or relegation place still level after all tiebreakers
  is decided by a play-off match in reality; the simulation draws lots. This happens in
  well under 1% of simulations.
- **Points deductions** are not modelled; the build stops if Wikipedia's table lists one.
- **xG lag** of a few days after each round, as described above. In those days a club's
  strength does not yet reflect its latest match.
- **Wikipedia as a source.** Scores without xG and fixture dates come from a page anyone
  can edit. Scores are only used when Wikipedia's results and its table agree exactly
  and a second table (Football Charts) does not contradict them. A wrong fixture date
  would only put a match in the wrong week of the preview.
- **Preview.** No kick-off times. "Op het spel" percentages rest on a few thousand
  simulations per result, so differences of one or two points mean little.

## Privacy

The page and this repository contain no names or personal details, no analytics and no
cookies. The page asks search engines not to index it (`noindex`).
