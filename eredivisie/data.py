"""Parsing of the downloaded files into plain Python structures."""
from __future__ import annotations

import csv
import html
import io
import re
from dataclasses import dataclass
from datetime import date, datetime

from . import config


class DataError(RuntimeError):
    """The download is not what the pipeline expects; nothing may be published."""


@dataclass(frozen=True)
class Match:
    day: date
    home: str          # team key
    away: str
    home_goals: int
    away_goals: int
    home_xg: float
    away_xg: float


def _parse_date(text: str) -> date:
    for pattern in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text.strip(), pattern).date()
        except ValueError:
            continue
    raise DataError(f"Unreadable match date: {text!r}")


def parse_football_data(body: bytes) -> list[Match]:
    """Played matches with xG from football-data.co.uk's season file.

    Raises DataError on anything unexpected (another season, unknown clubs,
    missing xG). Goals are never used in place of a missing xG value.
    """
    text = body.decode("utf-8-sig", "replace")
    reader = csv.DictReader(io.StringIO(text))
    needed = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "HxG", "AxG"}
    if not reader.fieldnames or not needed <= set(reader.fieldnames):
        missing = sorted(needed - set(reader.fieldnames or []))
        raise DataError(f"football-data file misses columns: {missing}")

    matches: list[Match] = []
    for row in reader:
        if not (row.get("HomeTeam") or "").strip():
            continue  # trailing empty line
        home_name, away_name = row["HomeTeam"].strip(), row["AwayTeam"].strip()
        if home_name not in config.FD_TO_KEY or away_name not in config.FD_TO_KEY:
            raise DataError(f"Club not in the {config.SEASON} team list: "
                            f"{home_name!r} v {away_name!r} (wrong season?)")
        if row["FTHG"].strip() == "" or row["FTAG"].strip() == "":
            continue  # listed but not played yet
        label = f"{home_name} v {away_name} on {row['Date']}"
        if row["HxG"].strip() == "" or row["AxG"].strip() == "":
            raise DataError(f"xG is missing for {label}; refusing to fall back on goals")
        match = Match(
            day=_parse_date(row["Date"]),
            home=config.FD_TO_KEY[home_name], away=config.FD_TO_KEY[away_name],
            home_goals=int(row["FTHG"]), away_goals=int(row["FTAG"]),
            home_xg=float(row["HxG"]), away_xg=float(row["AxG"]),
        )
        if not (0 <= match.home_xg <= 10 and 0 <= match.away_xg <= 10):
            raise DataError(f"Implausible xG for {label}")
        matches.append(match)
    return matches


# --- Wikipedia (used only to cross-check results and the standings) -----------

@dataclass(frozen=True)
class WikiData:
    table: dict[str, dict[str, int]]              # key -> played, points, gf, ga
    results: dict[tuple[str, str], tuple[int, int]]  # (home, away) -> score
    table_updated: str
    results_updated: str
    fixture_dates: dict[tuple[str, str], date]      # scheduled, not yet played


def _module_block(text: str, module: str) -> str:
    match = re.search(r"\{\{#invoke:" + module + r"[\s\S]*?\n\}\}", text, flags=re.I)
    if not match:
        raise DataError(f"Wikipedia page has no '{module}' block")
    return match.group(0)


def parse_wikipedia(body: bytes) -> WikiData:
    text = body.decode("utf-8", "replace")
    if "2026–27" not in text[:3000] and "2026-27" not in text[:3000]:
        raise DataError("Wikipedia page does not look like the 2026-27 season")

    block = _module_block(text, "Sports table")
    table: dict[str, dict[str, int]] = {}
    for code, key in config.WIKI_TO_KEY.items():
        values = {}
        for field in ("win", "draw", "loss", "gf", "ga"):
            found = re.search(rf"\|\s*{field}_{code}\s*=\s*(\d+)", block)
            if not found:
                raise DataError(f"Wikipedia table misses {field}_{code}")
            values[field] = int(found.group(1))
        table[key] = {
            "played": values["win"] + values["draw"] + values["loss"],
            "points": 3 * values["win"] + values["draw"],
            "gf": values["gf"], "ga": values["ga"],
        }
    if re.search(r"\|\s*adjust_points_\w+\s*=\s*-?[1-9]", block):
        raise DataError("Wikipedia table lists a points deduction; the model does not handle one")
    table_updated = re.search(r"\|\s*update\s*=\s*([^\n|]+)", block)

    block = _module_block(text, "Sports results")
    results: dict[tuple[str, str], tuple[int, int]] = {}
    fixture_dates: dict[tuple[str, str], date] = {}
    for found in re.finditer(r"\|\s*match_(\w+?)_(\w+?)\s*=([^\n]*)", block):
        home_code, away_code, cell = found.groups()
        if home_code not in config.WIKI_TO_KEY or away_code not in config.WIKI_TO_KEY:
            continue  # e.g. match_ADO_EXC_note
        if "<s>" in cell:
            continue  # struck through: postponed or annulled
        pair = (config.WIKI_TO_KEY[home_code], config.WIKI_TO_KEY[away_code])
        scheduled = re.search(r"\{\{small\|\s*(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s*\}\}", cell)
        cell = html.unescape(re.sub(r"\{\{small\|[^}]*\}\}", "", cell))
        score = re.search(r"(\d+)\s*[–-]\s*(\d+)", cell)
        if score:
            results[pair] = (int(score.group(1)), int(score.group(2)))
        elif scheduled and scheduled.group(2).title() in _MONTHS:
            month = _MONTHS.index(scheduled.group(2).title()) + 1
            year = int(config.SEASON_START[:4]) + (0 if month >= 7 else 1)
            try:
                fixture_dates[pair] = date(year, month, int(scheduled.group(1)))
            except ValueError:
                pass  # an impossible date on the page: ignore that cell
    results_updated = re.search(r"\|\s*update\s*=\s*([^\n|]+)", block)
    return WikiData(table, results,
                    table_updated.group(1).strip() if table_updated else "?",
                    results_updated.group(1).strip() if results_updated else "?",
                    fixture_dates)


_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def parse_wiki_date(text: str) -> date | None:
    """'13 December 2026' -> date; None when Wikipedia writes it another way."""
    try:
        return datetime.strptime(text.strip(), "%d %B %Y").date()
    except ValueError:
        return None


# --- Football Charts (used only to compare our xPts with a published table) ---

def parse_football_charts_table(body: bytes) -> dict[str, dict[str, float]]:
    text = body.decode("utf-8", "replace")
    found = re.search(r"(?is)<table.*?</table>", text)
    if not found:
        raise DataError("Football Charts page has no table")
    rows = []
    for tr in re.findall(r"(?is)<tr.*?</tr>", found.group(0)):
        rows.append([html.unescape(re.sub(r"(?s)<[^>]+>", "", c)).strip()
                     for c in re.findall(r"(?is)<t[hd][^>]*>(.*?)</t[hd]>", tr)])
    header = rows[0]
    try:
        col = {name: header.index(name)
               for name in ("Team", "MP", "xG", "xGA", "G", "GA", "xPts", "Pts")}
    except ValueError as error:
        raise DataError(f"Football Charts table changed layout: {header}") from error
    out = {}
    for row in rows[1:]:
        key = config.FC_TO_KEY.get(row[col["Team"]])
        if key is None:
            raise DataError(f"Unknown club in Football Charts table: {row[col['Team']]!r}")
        out[key] = {"played": int(row[col["MP"]]), "xg": float(row[col["xG"]]),
                    "xga": float(row[col["xGA"]]), "xpts": float(row[col["xPts"]]),
                    "points": int(row[col["Pts"]]),
                    "gf": int(row[col["G"]]), "ga": int(row[col["GA"]])}
    return out


def load_priors() -> tuple[dict[str, tuple[float, float]], tuple[float, float]]:
    """Last season's attack/defence multipliers per club, and the promoted-club average.

    A multiplier is the club's xG (or xG against) per match divided by the
    league average, so 1.0 is an average team and attack 1.2 creates 20% more.
    """
    lines = [line for line in config.PRIORS_CSV.read_text(encoding="utf-8").splitlines()
             if not line.startswith("#")]
    rows = list(csv.DictReader(lines))
    if len(rows) != 18:
        raise DataError("Prior file should hold the 18 clubs of last season")
    league = sum(float(r["xg"]) for r in rows) / len(rows)
    league_against = sum(float(r["xga"]) for r in rows) / len(rows)
    by_key = {r["key"]: (float(r["xg"]) / league, float(r["xga"]) / league_against)
              for r in rows if r["key"]}
    promoted = [r for r in rows if r["promoted"] == "1"]
    if not promoted:
        raise DataError("Prior file marks no promoted clubs")
    promoted_avg = (
        sum(float(r["xg"]) for r in promoted) / len(promoted) / league,
        sum(float(r["xga"]) for r in promoted) / len(promoted) / league_against,
    )
    return by_key, promoted_avg
