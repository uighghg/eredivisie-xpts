"""How much do the headline odds move with the weight of the pre-season expectation?

    uv run python -m scripts.sensitivity

Uses the cached download; it never touches the published page.
"""
from __future__ import annotations

from eredivisie import config, data, fetch, model


def main() -> None:
    body, _ = fetch.fetch(config.FD_URL, "football-data_N1_2627.csv", max_age_hours=None)
    matches = data.parse_football_data(body)
    last_season, promoted_prior = data.load_priors()
    prior = {k: last_season.get(k, promoted_prior) for k in config.TEAM_KEYS}
    results = {}
    for weight in (0.0, 5.0, 10.0, 15.0, 20.0):
        ratings = model.fit_ratings(matches, prior, weight)
        results[weight] = model.simulate(matches, ratings)
    base = results[config.PRIOR_MATCHES]
    order = sorted(config.TEAM_KEYS, key=lambda k: -base.points_mean[k])
    for label, positions in (("Title", [1]), ("Top 3", [1, 2, 3]), ("Direct relegation", [17, 18])):
        print(f"\n{label} (% by prior weight in matches)")
        print(f"{'':18s}" + "".join(f"{w:>7.0f}" for w in results))
        for k in order:
            row = [model.outcome_probability(results[w], k, positions) * 100 for w in results]
            if max(row) >= 2:
                print(f"{config.NAME[k]:18s}" + "".join(f"{v:7.1f}" for v in row))


if __name__ == "__main__":
    main()
