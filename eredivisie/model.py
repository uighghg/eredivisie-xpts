"""The model: expected points, team ratings and the season simulation."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import config
from .data import Match


# --- Expected points -----------------------------------------------------------

def poisson_pmf(mean: float, max_goals: int = config.MAX_GOALS) -> np.ndarray:
    goals = np.arange(max_goals + 1)
    log_pmf = -mean + goals * math.log(mean) - np.array([math.lgamma(g + 1) for g in goals]) \
        if mean > 0 else np.where(goals == 0, 0.0, -np.inf)
    pmf = np.exp(log_pmf)
    return pmf / pmf.sum()  # fold the negligible tail back in so the three outcomes sum to 1


def outcome_probabilities(home_xg: float, away_xg: float) -> tuple[float, float, float]:
    """P(home win), P(draw), P(away win) for independent Poisson goal counts."""
    joint = np.outer(poisson_pmf(home_xg), poisson_pmf(away_xg))
    home = float(np.tril(joint, -1).sum())   # home goals > away goals
    draw = float(np.trace(joint))
    return home, draw, 1.0 - home - draw


def expected_points(matches: list[Match]) -> dict[str, float]:
    xpts = {key: 0.0 for key in config.TEAM_KEYS}
    for m in matches:
        home, draw, away = outcome_probabilities(m.home_xg, m.away_xg)
        xpts[m.home] += 3 * home + draw
        xpts[m.away] += 3 * away + draw
    return xpts


def standings(results: dict[tuple[str, str], tuple[int, int]]) -> dict[str, dict[str, int]]:
    table = {key: {"played": 0, "won": 0, "drawn": 0, "lost": 0, "points": 0, "gf": 0, "ga": 0}
             for key in config.TEAM_KEYS}
    for (home, away), (hg, ag) in results.items():
        for team, scored, conceded in ((home, hg, ag), (away, ag, hg)):
            row = table[team]
            row["played"] += 1
            row["gf"] += scored
            row["ga"] += conceded
            if scored > conceded:
                row["won"] += 1
                row["points"] += 3
            elif scored == conceded:
                row["drawn"] += 1
                row["points"] += 1
            else:
                row["lost"] += 1
    return table


def rank_current(table: dict[str, dict[str, int]]) -> list[str]:
    """Order for the table shown on the page: points, goal difference, goals for, name."""
    return sorted(table, key=lambda k: (-table[k]["points"], -(table[k]["gf"] - table[k]["ga"]),
                                        -table[k]["gf"], config.NAME[k].lower()))


# --- Team ratings ----------------------------------------------------------------

@dataclass
class Ratings:
    attack: dict[str, float]     # 1.0 = league average; higher creates more xG
    defence: dict[str, float]    # 1.0 = league average; LOWER concedes less xG
    home_rate: float             # xG of an average home team against an average away team
    away_rate: float
    prior_matches: float

    def expected_goals(self, home: str, away: str) -> tuple[float, float]:
        return (self.home_rate * self.attack[home] * self.defence[away],
                self.away_rate * self.attack[away] * self.defence[home])


def fit_ratings(matches: list[Match], prior: dict[str, tuple[float, float]],
                prior_matches: float = config.PRIOR_MATCHES) -> Ratings:
    """Attack and defence strength per team from xG for and against.

    Model: a team's xG in a match = venue rate x own attack x opponent's defence.
    That makes every xG figure count relative to who it was created against and
    where. Each team also gets `prior_matches` imaginary matches at its
    pre-season level against an average opponent, which pulls early-season
    ratings toward last season; real matches gradually outweigh them.
    Fitted by maximising the (Poisson) likelihood, one parameter at a time.
    """
    keys = config.TEAM_KEYS
    index = {k: i for i, k in enumerate(keys)}
    home = np.array([index[m.home] for m in matches])
    away = np.array([index[m.away] for m in matches])
    home_xg = np.array([m.home_xg for m in matches])
    away_xg = np.array([m.away_xg for m in matches])
    n = len(keys)

    base = float((home_xg.sum() + away_xg.sum()) / (2 * len(matches)))  # xG per team per match
    weight = prior_matches * base
    prior_attack = np.array([prior[k][0] for k in keys])
    prior_defence = np.array([prior[k][1] for k in keys])

    attack, defence = prior_attack.copy(), prior_defence.copy()
    rate_home = rate_away = base
    xg_for = np.bincount(home, home_xg, n) + np.bincount(away, away_xg, n)
    xg_against = np.bincount(home, away_xg, n) + np.bincount(away, home_xg, n)

    for _ in range(2000):
        previous = np.concatenate([attack, defence, [rate_home, rate_away]])
        rate_home = home_xg.sum() / (attack[home] * defence[away]).sum()
        rate_away = away_xg.sum() / (attack[away] * defence[home]).sum()
        exposure = np.bincount(home, rate_home * defence[away], n) + \
            np.bincount(away, rate_away * defence[home], n)
        attack = (xg_for + weight * prior_attack) / (exposure + weight)
        exposure = np.bincount(home, rate_away * attack[away], n) + \
            np.bincount(away, rate_home * attack[home], n)
        defence = (xg_against + weight * prior_defence) / (exposure + weight)
        current = np.concatenate([attack, defence, [rate_home, rate_away]])
        if np.max(np.abs(current - previous)) < 1e-12:
            break
    else:
        raise RuntimeError("Rating fit did not converge")

    # Express ratings relative to the league average (predictions are unchanged).
    a_mean, d_mean = attack.mean(), defence.mean()
    attack, defence = attack / a_mean, defence / d_mean
    rate_home, rate_away = rate_home * a_mean * d_mean, rate_away * a_mean * d_mean
    return Ratings({k: float(attack[index[k]]) for k in keys},
                   {k: float(defence[index[k]]) for k in keys},
                   float(rate_home), float(rate_away), prior_matches)


# --- Season simulation -----------------------------------------------------------

@dataclass
class Simulation:
    n_sims: int
    position_prob: dict[str, list[float]]   # key -> probability of finishing 1st..18th
    points_mean: dict[str, float]
    points_p10: dict[str, int]
    points_p90: dict[str, int]
    remaining: list[tuple[str, str]]
    tie_sims: int                            # simulations that needed head-to-head or a draw of lots
    positions: np.ndarray                    # [simulation, team] -> final position (1-18)
    results: np.ndarray                      # [simulation, remaining fixture] -> 0 home win, 1 draw, 2 away win


def remaining_fixtures(played: set[tuple[str, str]]) -> list[tuple[str, str]]:
    """Every home/away pairing that has not been played yet (so postponed games count)."""
    return [(h, a) for h in config.TEAM_KEYS for a in config.TEAM_KEYS
            if h != a and (h, a) not in played]


def simulate(matches: list[Match], ratings: Ratings, n_sims: int = config.N_SIMS,
             seed: int = config.SEED,
             extra_results: dict[tuple[str, str], tuple[int, int]] | None = None) -> Simulation:
    """Play out every remaining fixture `n_sims` times.

    `extra_results` are matches that are played but have no xG yet: they count
    as results (points, goals, head-to-head) but never enter the ratings.
    """
    keys = config.TEAM_KEYS
    index = {k: i for i, k in enumerate(keys)}
    n = len(keys)
    played = {(m.home, m.away): (m.home_goals, m.away_goals) for m in matches}
    played.update(extra_results or {})
    table = standings(played)
    base_points = np.array([table[k]["points"] for k in keys], dtype=np.int64)
    base_gf = np.array([table[k]["gf"] for k in keys], dtype=np.int64)
    base_ga = np.array([table[k]["ga"] for k in keys], dtype=np.int64)

    fixtures = remaining_fixtures(set(played))
    rng = np.random.default_rng(seed)
    tie_rng = np.random.default_rng(seed + 1)   # separate stream for drawing lots

    if fixtures:
        h_idx = np.array([index[h] for h, _ in fixtures])
        a_idx = np.array([index[a] for _, a in fixtures])
        rates = np.array([ratings.expected_goals(h, a) for h, a in fixtures])
        home_goals = rng.poisson(rates[:, 0], size=(n_sims, len(fixtures))).astype(np.int16)
        away_goals = rng.poisson(rates[:, 1], size=(n_sims, len(fixtures))).astype(np.int16)
        home_onehot = np.zeros((len(fixtures), n), dtype=np.int64)
        away_onehot = np.zeros((len(fixtures), n), dtype=np.int64)
        home_onehot[np.arange(len(fixtures)), h_idx] = 1
        away_onehot[np.arange(len(fixtures)), a_idx] = 1
        home_pts = np.where(home_goals > away_goals, 3, np.where(home_goals == away_goals, 1, 0))
        away_pts = np.where(away_goals > home_goals, 3, np.where(home_goals == away_goals, 1, 0))
        points = base_points + home_pts @ home_onehot + away_pts @ away_onehot
        gf = base_gf + home_goals.astype(np.int64) @ home_onehot + away_goals.astype(np.int64) @ away_onehot
        ga = base_ga + away_goals.astype(np.int64) @ home_onehot + home_goals.astype(np.int64) @ away_onehot
    else:
        home_goals = away_goals = np.zeros((n_sims, 0), dtype=np.int16)
        points = np.tile(base_points, (n_sims, 1))
        gf = np.tile(base_gf, (n_sims, 1))
        ga = np.tile(base_ga, (n_sims, 1))

    # Tiebreakers 1-3: points, goal difference, goals scored (KNVB end-of-season order).
    sort_key = points * 1_000_000 + (gf - ga + 500) * 1_000 + gf
    order = np.argsort(-sort_key, axis=1, kind="stable")
    sorted_key = np.take_along_axis(sort_key, order, axis=1)
    tied = sorted_key[:, 1:] == sorted_key[:, :-1]
    fixture_index = {pair: r for r, pair in enumerate(fixtures)}

    def head_to_head(sim: int, group: list[int]) -> list[int]:
        """Tiebreakers 4-6 among clubs still level, then lots (stands in for a decider)."""
        stats = {t: [0, 0, 0] for t in group}  # points, goal difference, away goals
        for h in group:
            for a in group:
                if h == a:
                    continue
                pair = (keys[h], keys[a])
                if pair in played:
                    hg, ag = played[pair]
                else:
                    r = fixture_index[pair]
                    hg, ag = int(home_goals[sim, r]), int(away_goals[sim, r])
                stats[h][0] += 3 if hg > ag else 1 if hg == ag else 0
                stats[a][0] += 3 if ag > hg else 1 if hg == ag else 0
                stats[h][1] += hg - ag
                stats[a][1] += ag - hg
                stats[a][2] += ag
        lots = tie_rng.random(len(group))
        ranked = sorted(range(len(group)),
                        key=lambda i: (-stats[group[i]][0], -stats[group[i]][1],
                                       -stats[group[i]][2], lots[i]))
        return [group[i] for i in ranked]

    tie_sims = np.flatnonzero(tied.any(axis=1))
    for sim in tie_sims:
        row = order[sim].tolist()
        flags = tied[sim]
        start = 0
        while start < n - 1:
            if flags[start]:
                end = start
                while end < n - 1 and flags[end]:
                    end += 1
                row[start:end + 1] = head_to_head(int(sim), row[start:end + 1])
                start = end + 1
            else:
                start += 1
        order[sim] = row

    position_counts = np.zeros((n, n), dtype=np.int64)   # [team, position]
    for pos in range(n):
        position_counts[:, pos] = np.bincount(order[:, pos], minlength=n)
    prob = position_counts / n_sims
    positions = np.empty((n_sims, n), dtype=np.int8)
    np.put_along_axis(positions, order, np.arange(1, n + 1, dtype=np.int8)[None, :], axis=1)
    results = np.where(home_goals > away_goals, 0, np.where(home_goals == away_goals, 1, 2)).astype(np.int8)

    return Simulation(
        n_sims=n_sims,
        position_prob={k: prob[index[k]].tolist() for k in keys},
        points_mean={k: float(points[:, index[k]].mean()) for k in keys},
        points_p10={k: int(np.percentile(points[:, index[k]], 10, method="lower")) for k in keys},
        points_p90={k: int(np.percentile(points[:, index[k]], 90, method="higher")) for k in keys},
        remaining=fixtures,
        tie_sims=int(len(tie_sims)),
        positions=positions,
        results=results,
    )


def outcome_probability(sim: Simulation, key: str, positions: list[int]) -> float:
    return float(sum(sim.position_prob[key][p - 1] for p in positions))


# --- Preview of single matches ----------------------------------------------------

def likely_scores(home_rate: float, away_rate: float, top: int = 3) -> list[tuple[int, int, float]]:
    """The most likely final scores for independent Poisson goals at these rates."""
    joint = np.outer(poisson_pmf(home_rate), poisson_pmf(away_rate))
    best = np.argsort(joint, axis=None)[::-1][:top]
    return [(int(i // joint.shape[1]), int(i % joint.shape[1]), float(joint.flat[i])) for i in best]


# What a single result can change, checked in this order; the one that moves most is shown.
STAKES = [
    ("title", [1]),
    ("top3", [1, 2, 3]),
    ("top7", [1, 2, 3, 4, 5, 6, 7]),
    ("bottom3", [16, 17, 18]),
]
MIN_SIMS_PER_RESULT = 200   # below this, a conditional percentage is too noisy to show


def match_stakes(sim: Simulation, home: str, away: str) -> dict[str, dict]:
    """How each club's season outlook differs between winning, drawing and losing this match.

    Uses the season simulation: among the simulations in which the match ended
    in a home win (or draw, or away win), how often did the club reach the goal?
    """
    fixture = sim.remaining.index((home, away))
    result = sim.results[:, fixture]
    out = {}
    for team, win_code in ((home, 0), (away, 2)):
        column = sim.positions[:, config.TEAM_KEYS.index(team)]
        best = None
        for name, places in STAKES:
            reached = np.isin(column, places)
            values = {}
            for label, code in (("win", win_code), ("draw", 1), ("loss", 2 - win_code)):
                mask = result == code
                values[label] = float(reached[mask].mean()) if mask.sum() >= MIN_SIMS_PER_RESULT else None
            if values["win"] is None or values["loss"] is None:
                continue
            swing = abs(values["win"] - values["loss"])
            if best is None or swing > best["swing"] + 1e-12:
                best = {"goal": name, "swing": swing, **values}
        out[team] = best
    return out
