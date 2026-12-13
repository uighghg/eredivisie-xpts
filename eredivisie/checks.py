"""Validation. A failed blocking check stops the build before anything is published."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from . import config
from .data import Match, WikiData
from .model import Simulation, standings


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    blocking: bool = True


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str, blocking: bool = True) -> None:
        self.checks.append(Check(name, ok, detail, blocking))

    @property
    def failed(self) -> list[Check]:
        return [c for c in self.checks if c.blocking and not c.ok]

    def text(self) -> str:
        lines = []
        for c in self.checks:
            mark = "OK  " if c.ok else ("FAIL" if c.blocking else "NOTE")
            lines.append(f"[{mark}] {c.name}: {c.detail}")
        return "\n".join(lines)


def check_season_file(matches: list[Match], report: Report) -> None:
    start, end = date.fromisoformat(config.SEASON_START), date.fromisoformat(config.SEASON_END)
    outside = [m for m in matches if not start <= m.day <= end]
    report.add("Season", bool(matches) and not outside,
               f"{len(matches)} played matches, {min(m.day for m in matches)} to "
               f"{max(m.day for m in matches)}" if matches else "no matches",
               )
    teams = {m.home for m in matches} | {m.away for m in matches}
    report.add("Team list", teams <= set(config.TEAM_KEYS) and
               (len(matches) < 30 or teams == set(config.TEAM_KEYS)),
               f"{len(teams)} clubs, all in the {config.SEASON} list")


def check_fixture_structure(played: list[tuple[str, str]], remaining: list[tuple[str, str]],
                            report: Report) -> None:
    duplicates = [pair for pair, count in Counter(played).items() if count > 1]
    everything = played + remaining
    per_team_home = Counter(h for h, _ in everything)
    per_team_away = Counter(a for _, a in everything)
    ok = (
        not duplicates
        and len(everything) == config.TOTAL_MATCHES
        and len(set(everything)) == config.TOTAL_MATCHES
        and all(h != a for h, a in everything)
        and all(per_team_home[k] == 17 and per_team_away[k] == 17 for k in config.TEAM_KEYS)
    )
    report.add("Fixture list", ok,
               f"{len(played)} played + {len(remaining)} remaining = {len(everything)} "
               f"(expected {config.TOTAL_MATCHES}); 34 per club (17 home, 17 away); "
               f"each pairing once home and once away; duplicates: {duplicates or 'none'}")


def check_against_wikipedia(matches: list[Match], wiki: WikiData,
                            report: Report) -> tuple[dict[tuple[str, str], tuple[int, int]], int]:
    """Results and standings against Wikipedia's table (which cites eredivisie.com).

    Our file can lag a few days behind. So: every match we have must show the
    same score on Wikipedia, and our results plus the matches only Wikipedia has
    must rebuild Wikipedia's standings exactly (played, points, goals for/against).
    Returns (results that are played but not yet in our xG source, number of matches
    that Wikipedia's table counts but whose result it does not list yet).
    """
    ours = {(m.home, m.away): (m.home_goals, m.away_goals) for m in matches}
    different = {pair: (score, wiki.results[pair]) for pair, score in ours.items()
                 if pair in wiki.results and wiki.results[pair] != score}
    not_on_wiki = [pair for pair in ours if pair not in wiki.results]
    wiki_only = sorted(pair for pair in wiki.results if pair not in ours)
    report.add("Results vs Wikipedia", not different,
               f"{len(ours) - len(not_on_wiki)} of {len(ours)} matches found on Wikipedia with the "
               f"same score; different: {different or 'none'}; "
               f"not yet on Wikipedia: {len(not_on_wiki)}")

    combined = dict(ours)
    combined.update({pair: wiki.results[pair] for pair in wiki_only})
    table = standings(combined)
    gaps = {}
    for key in config.TEAM_KEYS:
        mine = {f: table[key][f] for f in ("played", "points", "gf", "ga")}
        if mine != wiki.table[key]:
            gaps[key] = {f: wiki.table[key][f] - mine[f] for f in mine}

    # During a round, Wikipedia's table can already count a match that its results
    # grid does not show yet. Accept a gap only if it is exactly that: pairs of clubs
    # that are each one match ahead, with mirrored goals and matching points.
    in_flight = _explain_as_matches(gaps, set(combined))
    ok = not gaps or in_flight is not None
    extra_count = len(wiki_only) + len(in_flight or [])
    extra = f" (+ {extra_count} played matches not yet in the xG source)" if extra_count else ""
    if ok:
        detail = (f"rebuilt from {len(ours)} matches{extra}; played, points, goals for and against "
                  f"equal for all 18 clubs (Wikipedia table updated {wiki.table_updated})")
        if in_flight:
            detail += ("; in Wikipedia's table but not yet in its results grid: "
                       + ", ".join(in_flight))
    else:
        detail = "; ".join(f"{config.NAME[k]}: Wikipedia minus rebuilt = {g}" for k, g in gaps.items())
    report.add("Standings vs official table", ok, detail)
    return {pair: wiki.results[pair] for pair in wiki_only}, len(in_flight or [])


def _points(scored: int, conceded: int) -> int:
    return 3 if scored > conceded else 1 if scored == conceded else 0


def _explain_as_matches(gaps: dict[str, dict[str, int]],
                        known: set[tuple[str, str]]) -> list[str] | None:
    """Pair up clubs whose gaps look like one unlisted match between them, or None."""
    for gap in gaps.values():
        if gap["played"] != 1 or gap["gf"] < 0 or gap["ga"] < 0 \
                or gap["points"] != _points(gap["gf"], gap["ga"]):
            return None

    def pair_up(left: list[str]) -> list[str] | None:
        if not left:
            return []
        first, rest = left[0], left[1:]
        for other in rest:
            mirrored = (gaps[first]["gf"] == gaps[other]["ga"]
                        and gaps[first]["ga"] == gaps[other]["gf"])
            unplayed = (first, other) not in known or (other, first) not in known
            if mirrored and unplayed:
                tail = pair_up([k for k in rest if k != other])
                if tail is not None:
                    label = (f"{config.NAME[first]} v {config.NAME[other]} "
                             f"({gaps[first]['gf']}-{gaps[first]['ga']})")
                    return [label] + tail
        return None

    return pair_up(sorted(gaps))


def check_standings_against_second_source(table: dict[str, dict[str, int]],
                                          published: dict[str, dict[str, float]],
                                          blocking: bool, report: Report) -> None:
    """Our current table against Football Charts' table, for clubs with the same matches played.

    Blocking when results without xG were taken from Wikipedia: those have no
    other independent check.
    """
    comparable = [k for k in config.TEAM_KEYS if published[k]["played"] == table[k]["played"]]
    wrong = [f"{config.NAME[k]}: ours {table[k]['points']} pts {table[k]['gf']}-{table[k]['ga']}, "
             f"theirs {published[k]['points']} pts {published[k]['gf']}-{published[k]['ga']}"
             for k in comparable
             if (table[k]["points"], table[k]["gf"], table[k]["ga"]) !=
             (published[k]["points"], published[k]["gf"], published[k]["ga"])]
    report.add("Standings vs second source", not wrong,
               f"points and goals equal for the {len(comparable)} clubs with the same number of "
               f"matches in Football Charts' table" if not wrong else "; ".join(wrong),
               blocking=blocking)


def check_xpts_against_published(xpts: dict[str, float], table: dict[str, dict[str, int]],
                                 published: dict[str, dict[str, float]], report: Report) -> None:
    """Informative: another site's xPts uses another xG provider and its own cut-off."""
    comparable = [k for k in config.TEAM_KEYS
                  if published[k]["played"] == table[k]["played"]]
    if not comparable:
        report.add("xPts vs Football Charts", True, "no club with the same number of matches",
                   blocking=False)
        return
    diffs = {k: xpts[k] - published[k]["xpts"] for k in comparable}
    worst = max(diffs.values(), key=abs)
    big = {config.NAME[k]: round(d, 1) for k, d in diffs.items() if abs(d) > 2.0}
    skipped = len(config.TEAM_KEYS) - len(comparable)
    report.add("xPts vs Football Charts", not big,
               f"{len(comparable)} clubs compared (same matches played), largest difference "
               f"{worst:+.1f} points; over 2 points: {big or 'none'}"
               + (f"; {skipped} clubs skipped because that table already counts newer matches"
                  if skipped else ""),
               blocking=False)


def check_probabilities(sim: Simulation, report: Report) -> None:
    team_sums = [sum(sim.position_prob[k]) for k in config.TEAM_KEYS]
    position_sums = [sum(sim.position_prob[k][p] for k in config.TEAM_KEYS)
                     for p in range(config.N_TEAMS)]
    worst = max(max(abs(s - 1) for s in team_sums), max(abs(s - 1) for s in position_sums))
    report.add("Probabilities", worst < 1e-9,
               f"sum to 100% for every club across positions and for every position across "
               f"clubs (largest deviation {worst:.1e}); {sim.n_sims:,} simulations")
