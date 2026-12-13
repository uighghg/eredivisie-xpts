"""Pipeline: download -> checks -> model -> pages.

    uv run python -m eredivisie.build            # use cached downloads when fresh
    uv run python -m eredivisie.build --refresh  # always download again

The pages in docs/ are only replaced when every blocking check passes, so a
failed run leaves the previous pages untouched.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import checks, config, data, fetch, model, page

PREVIEW_WINDOW_DAYS = 7   # the preview page shows one week of matches from the first upcoming one


def upcoming_matches(fixture_dates: dict, remaining: list[tuple[str, str]], today) -> list[tuple]:
    """(date, home, away) for the next week of scheduled matches, in date order."""
    open_pairs = set(remaining)
    future = sorted((day, home, away) for (home, away), day in fixture_dates.items()
                    if day >= today and (home, away) in open_pairs)
    if not future:
        return []
    last = future[0][0] + timedelta(days=PREVIEW_WINDOW_DAYS - 1)
    return [f for f in future if f[0] <= last]


def run(refresh: bool, offline: bool, skip_official_check: bool, prior_matches: float) -> int:
    report = checks.Report()
    options = {"max_age_hours": 3, "refresh": refresh, "offline": offline}

    # 1. Results and per-match xG
    body, fd_meta = fetch.fetch(config.FD_URL, "football-data_N1_2627.csv", **options)
    matches = data.parse_football_data(body)
    checks.check_season_file(matches, report)
    if report.failed:
        print(report.text())
        return 1
    xg_results = {(m.home, m.away): (m.home_goals, m.away_goals) for m in matches}
    fetched = datetime.fromisoformat(fd_meta["fetched_at"]).astimezone(ZoneInfo("Europe/Amsterdam"))
    today = fetched.date()

    # 2. Cross-check with the official standings (via Wikipedia). Wikipedia also gives
    #    the scores of matches whose xG is not published yet, and the fixture dates.
    extra_results: dict[tuple[str, str], tuple[int, int]] = {}
    unlisted = 0
    fixture_dates: dict = {}
    results_date = max(m.day for m in matches)
    if skip_official_check:
        report.add("Standings vs official table", True, "SKIPPED on request", blocking=False)
    else:
        wiki_body, _ = fetch.fetch(config.WIKI_RAW_URL, "wikipedia_2026-27_Eredivisie.wikitext",
                                   **options)
        wiki = data.parse_wikipedia(wiki_body)
        extra_results, unlisted = checks.check_against_wikipedia(matches, wiki, report)
        fixture_dates = wiki.fixture_dates
        if extra_results:
            results_date = max(results_date, min(today, data.parse_wiki_date(wiki.results_updated)
                                                 or today))
    all_results = {**xg_results, **extra_results}
    table_xg = model.standings(xg_results)       # same matches as the xPts
    table_now = model.standings(all_results)     # every result we know

    # 3. Model
    xpts = model.expected_points(matches)
    last_season, promoted_prior = data.load_priors()
    prior = {k: last_season.get(k, promoted_prior) for k in config.TEAM_KEYS}
    promoted = [k for k in config.TEAM_KEYS if k not in last_season]
    ratings = model.fit_ratings(matches, prior, prior_matches)
    sim = model.simulate(matches, ratings, extra_results=extra_results)
    checks.check_fixture_structure(list(all_results), sim.remaining, report)
    checks.check_probabilities(sim, report)

    # 4. Second source: standings (blocking when Wikipedia supplied results) and xPts (informative)
    try:
        fc_body, _ = fetch.fetch(config.FC_TABLE_URL, "football-charts_xg-table_2026-2027.html",
                                 **options)
        published = data.parse_football_charts_table(fc_body)
        checks.check_standings_against_second_source(table_now, published,
                                                     blocking=bool(extra_results), report=report)
        checks.check_xpts_against_published(xpts, table_xg, published, report)
    except (fetch.FetchError, data.DataError, KeyError) as error:
        report.add("Second source (Football Charts)", False, f"could not compare: {error}",
                   blocking=False)

    print(report.text())
    if report.failed:
        print("\nBlocking check failed: the pages were NOT rebuilt.", file=sys.stderr)
        return 1

    # 5. Pages
    context = {
        "xg_date": max(m.day for m in matches), "results_date": results_date,
        "fetch_date": today, "matches": matches, "extra_results": extra_results,
        "unlisted": unlisted, "table_xg": table_xg, "table_now": table_now, "xpts": xpts,
        "ratings": ratings, "sim": sim, "promoted": promoted,
        "upcoming": upcoming_matches(fixture_dates, sim.remaining, today),
    }
    pages = {"index.html": page.render(context), "wedstrijden.html": page.render_matches(context)}
    summary = {
        "xg_date": str(context["xg_date"]), "results_date": str(results_date),
        "matches_with_xg": len(matches), "results_without_xg": len(extra_results),
        "ratings": {k: {"attack": round(ratings.attack[k], 3), "defence": round(ratings.defence[k], 3)}
                    for k in config.TEAM_KEYS},
        "home_rate": round(ratings.home_rate, 3), "away_rate": round(ratings.away_rate, 3),
        "teams": {k: {"points": table_now[k]["points"], "xpts": round(xpts[k], 2),
                      "sim_points": round(sim.points_mean[k], 2),
                      "p10": sim.points_p10[k], "p90": sim.points_p90[k],
                      **{o[0]: round(model.outcome_probability(sim, k, o[1]), 4)
                         for o in config.OUTCOMES}}
                  for k in config.TEAM_KEYS},
        "upcoming": [[str(day), home, away] for day, home, away in context["upcoming"]],
        "tie_sims": sim.tie_sims,
    }
    config.BUILD_DIR.mkdir(exist_ok=True)
    (config.BUILD_DIR / "checks.txt").write_text(report.text() + "\n", encoding="utf-8")
    (config.BUILD_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                   encoding="utf-8")
    config.DOCS_DIR.mkdir(exist_ok=True)
    for name, text in pages.items():            # write everything first, then swap in
        (config.DOCS_DIR / (name + ".tmp")).write_text(text, encoding="utf-8")
    for name in pages:
        os.replace(config.DOCS_DIR / (name + ".tmp"), config.DOCS_DIR / name)
    (config.DOCS_DIR / ".nojekyll").touch()
    print(f"\nPages written to docs/: results up to {results_date} "
          f"({len(all_results)} matches), xG up to {context['xg_date']} ({len(matches)} matches), "
          f"{len(context['upcoming'])} upcoming matches previewed")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--refresh", action="store_true", help="download every source again")
    parser.add_argument("--offline", action="store_true", help="use cached downloads only")
    parser.add_argument("--skip-official-check", action="store_true",
                        help="build without Wikipedia: no cross-check, no results without xG, "
                             "no fixture dates")
    parser.add_argument("--prior-matches", type=float, default=config.PRIOR_MATCHES,
                        help="weight of the pre-season expectation, in matches")
    args = parser.parse_args()
    try:
        code = run(args.refresh, args.offline, args.skip_official_check, args.prior_matches)
    except (fetch.FetchError, data.DataError) as error:
        print(f"STOPPED: {error}\nThe pages were NOT rebuilt.", file=sys.stderr)
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
