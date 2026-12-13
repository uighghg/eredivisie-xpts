"""Pipeline: download -> model -> checks -> page.

    uv run python -m eredivisie.build            # use cached downloads when fresh
    uv run python -m eredivisie.build --refresh  # always download again

The page in docs/ is only replaced when every blocking check passes, so a
failed run leaves the previous page untouched.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from . import checks, config, data, fetch, model, page


def run(refresh: bool, offline: bool, skip_official_check: bool, prior_matches: float,
        write: bool = True) -> int:
    report = checks.Report()

    # 1. Results and per-match xG
    body, fd_meta = fetch.fetch(config.FD_URL, "football-data_N1_2627.csv",
                                max_age_hours=3, refresh=refresh, offline=offline)
    matches = data.parse_football_data(body)
    checks.check_season_file(matches, report)
    if report.failed:
        print(report.text())
        return 1

    # 2. Model
    table = model.standings({(m.home, m.away): (m.home_goals, m.away_goals) for m in matches})
    xpts = model.expected_points(matches)
    last_season, promoted_prior = data.load_priors()
    prior = {k: last_season.get(k, promoted_prior) for k in config.TEAM_KEYS}
    promoted = [k for k in config.TEAM_KEYS if k not in last_season]
    ratings = model.fit_ratings(matches, prior, prior_matches)
    sim = model.simulate(matches, ratings)
    checks.check_fixture_structure(matches, sim.remaining, report)
    checks.check_probabilities(sim, report)

    # 3. Cross-check with the official standings (via Wikipedia)
    pending: list[tuple[str, str]] = []
    if skip_official_check:
        report.add("Standings vs official table", True, "SKIPPED on request", blocking=False)
    else:
        wiki_body, _ = fetch.fetch(config.WIKI_RAW_URL, "wikipedia_2026-27_Eredivisie.wikitext",
                                   max_age_hours=3, refresh=refresh, offline=offline)
        wiki = data.parse_wikipedia(wiki_body)
        pending = checks.check_against_wikipedia(matches, wiki, report)

    # 4. Compare xPts with a published table (informative only)
    try:
        fc_body, _ = fetch.fetch(config.FC_TABLE_URL, "football-charts_xg-table_2026-2027.html",
                                 max_age_hours=3, refresh=refresh, offline=offline)
        published = data.parse_football_charts_table(fc_body)
        checks.check_xpts_against_published(xpts, table, published, report)
    except (fetch.FetchError, data.DataError, KeyError) as error:
        report.add("xPts vs Football Charts", False, f"could not compare: {error}", blocking=False)

    print(report.text())
    if report.failed:
        print("\nBlocking check failed: the page was NOT rebuilt.", file=sys.stderr)
        return 1

    # 5. Page
    fetched = datetime.fromisoformat(fd_meta["fetched_at"]).astimezone(ZoneInfo("Europe/Amsterdam"))
    context = {
        "data_date": max(m.day for m in matches),
        "fetch_date": fetched.date(),
        "matches": matches, "table": table, "xpts": xpts, "ratings": ratings, "sim": sim,
        "promoted": promoted, "pending": pending,
    }
    html_text = page.render(context)
    summary = {
        "data_date": str(context["data_date"]), "matches_played": len(matches),
        "ratings": {k: {"attack": round(ratings.attack[k], 3), "defence": round(ratings.defence[k], 3)}
                    for k in config.TEAM_KEYS},
        "home_rate": round(ratings.home_rate, 3), "away_rate": round(ratings.away_rate, 3),
        "teams": {k: {"points": table[k]["points"], "xpts": round(xpts[k], 2),
                      "sim_points": round(sim.points_mean[k], 2),
                      "p10": sim.points_p10[k], "p90": sim.points_p90[k],
                      **{o[0]: round(model.outcome_probability(sim, k, o[1]), 4)
                         for o in config.OUTCOMES}}
                  for k in config.TEAM_KEYS},
        "tie_sims": sim.tie_sims,
    }
    if write:
        config.BUILD_DIR.mkdir(exist_ok=True)
        (config.BUILD_DIR / "checks.txt").write_text(report.text() + "\n", encoding="utf-8")
        (config.BUILD_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                       encoding="utf-8")
        config.DOCS_DIR.mkdir(exist_ok=True)
        temporary = config.DOCS_DIR / "index.html.tmp"
        temporary.write_text(html_text, encoding="utf-8")
        os.replace(temporary, config.DOCS_DIR / "index.html")   # atomic: old page or new page
        (config.DOCS_DIR / ".nojekyll").touch()
        print(f"\nPage written: docs/index.html (data up to {context['data_date']}, "
              f"{len(matches)} matches)")
    return 0 if not write else 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--refresh", action="store_true", help="download every source again")
    parser.add_argument("--offline", action="store_true", help="use cached downloads only")
    parser.add_argument("--skip-official-check", action="store_true",
                        help="build even though the standings were not cross-checked")
    parser.add_argument("--prior-matches", type=float, default=config.PRIOR_MATCHES,
                        help="weight of the pre-season expectation, in matches")
    args = parser.parse_args()
    try:
        code = run(args.refresh, args.offline, args.skip_official_check, args.prior_matches)
    except (fetch.FetchError, data.DataError) as error:
        print(f"STOPPED: {error}\nThe page was NOT rebuilt.", file=sys.stderr)
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
