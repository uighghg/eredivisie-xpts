"""One-off: build data/priors/season_xg.csv (last season's xG per team).

Run once per season:  uv run python -m scripts.build_priors

Source: Football Charts' free Eredivisie xG table for 2025/26 ("Free to use",
with a credit link). The promoted clubs of 2025/26 are found by comparing the
team lists of football-data.co.uk's 2024/25 and 2025/26 files. The script also
prints a goals-based comparison over three seasons as a sanity check on the
"typical promoted club" numbers; that comparison is not used by the model.
"""
from __future__ import annotations

import csv
import html
import io
import re
import sys

from eredivisie import config
from eredivisie.fetch import fetch

FD_SEASON_URL = "https://www.football-data.co.uk/mmz4281/{code}/N1.csv"
# Football Charts name -> football-data name, for 2025/26 clubs whose names differ
FC_TO_FD = {"Sittard": "For Sittard", "G.A. Eagles": "Go Ahead Eagles",
            "FC Volendam": "Volendam", "PSV": "PSV Eindhoven"}


def parse_fc_table(body: bytes) -> tuple[list[dict], str]:
    text = body.decode("utf-8", "replace")
    table = re.search(r"(?is)<table.*?</table>", text)
    if not table:
        raise SystemExit("Football Charts page has no table")
    rows = []
    for tr in re.findall(r"(?is)<tr.*?</tr>", table.group(0)):
        cells = [html.unescape(re.sub(r"(?s)<[^>]+>", "", c)).strip()
                 for c in re.findall(r"(?is)<t[hd][^>]*>(.*?)</t[hd]>", tr)]
        rows.append(cells)
    header, body_rows = rows[0], rows[1:]
    col = {name: header.index(name) for name in ("Team", "MP", "xG", "xGA")}
    out = [{"team": r[col["Team"]], "mp": int(r[col["MP"]]),
            "xg": float(r[col["xG"]]), "xga": float(r[col["xGA"]])} for r in body_rows]
    note = re.search(r"All \d+ league matches counted[^<]*", re.sub(r"<!--.*?-->", "", text))
    return out, (note.group(0) if note else "")


def fd_rows(code: str) -> list[dict]:
    body, _ = fetch(FD_SEASON_URL.format(code=code), f"football-data_N1_{code}.csv",
                    max_age_hours=None)
    text = body.decode("utf-8-sig", "replace")
    return [r for r in csv.DictReader(io.StringIO(text)) if r.get("HomeTeam")]


def teams_of(rows: list[dict]) -> set[str]:
    return {r["HomeTeam"] for r in rows} | {r["AwayTeam"] for r in rows}


def main() -> None:
    body, meta = fetch(config.FC_TABLE_PREV_URL, "football-charts_xg-table_2025-2026.html",
                       max_age_hours=None)
    table, note = parse_fc_table(body)
    if len(table) != 18 or any(t["mp"] != 34 for t in table) or "306" not in note:
        raise SystemExit(f"Unexpected 2025/26 table: {len(table)} teams, note={note!r}")
    if abs(sum(t["xg"] for t in table) - sum(t["xga"] for t in table)) > 1.0:
        raise SystemExit("xG for and against do not add up to the same total")

    seasons = {code: fd_rows(code) for code in ("2223", "2324", "2425", "2526")}
    for code, rows in seasons.items():
        if len(rows) != 306 or len(teams_of(rows)) != 18:
            raise SystemExit(f"football-data {code}: {len(rows)} matches")
    promoted_fd = teams_of(seasons["2526"]) - teams_of(seasons["2425"])
    fc_as_fd = {FC_TO_FD.get(t["team"], t["team"]) for t in table}
    if fc_as_fd != teams_of(seasons["2526"]):
        raise SystemExit(f"Team lists differ: {fc_as_fd ^ teams_of(seasons['2526'])}")

    config.PRIORS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with config.PRIORS_CSV.open("w", encoding="utf-8", newline="") as handle:
        handle.write("# Eredivisie 2025/26: expected goals for and against per team, full season.\n")
        handle.write(f"# Source: Eredivisie xG table 2025/26, Football Charts, {config.FC_TABLE_PREV_URL}\n")
        handle.write(f"# Fetched: {meta['fetched_at']} ({note})\n")
        handle.write("# promoted = 1: club was promoted into the Eredivisie for 2025/26 "
                     "(team lists of football-data.co.uk 2024/25 vs 2025/26).\n")
        writer = csv.writer(handle)
        writer.writerow(["season", "team", "key", "matches", "xg", "xga", "promoted"])
        for t in sorted(table, key=lambda t: t["team"]):
            fd_name = FC_TO_FD.get(t["team"], t["team"])
            writer.writerow(["2025-26", t["team"], config.FC_TO_KEY.get(t["team"], ""),
                             t["mp"], t["xg"], t["xga"], int(fd_name in promoted_fd)])
    print(f"Wrote {config.PRIORS_CSV}")

    # --- sanity check, not used by the model ---------------------------------
    mean = sum(t["xg"] for t in table) / 18
    prom = [t for t in table if FC_TO_FD.get(t["team"], t["team"]) in promoted_fd]
    print("Promoted 2025/26 (xG):", [t["team"] for t in prom],
          f"attack x{sum(t['xg'] for t in prom) / 3 / mean:.2f}",
          f"defence x{sum(t['xga'] for t in prom) / 3 / mean:.2f}")
    codes = ["2223", "2324", "2425", "2526"]
    att, dfc = [], []
    for prev, cur in zip(codes, codes[1:]):
        rows = seasons[cur]
        league = sum(int(r["FTHG"]) + int(r["FTAG"]) for r in rows) / 18
        for club in sorted(teams_of(rows) - teams_of(seasons[prev])):
            gf = sum(int(r["FTHG"]) for r in rows if r["HomeTeam"] == club) + \
                 sum(int(r["FTAG"]) for r in rows if r["AwayTeam"] == club)
            ga = sum(int(r["FTAG"]) for r in rows if r["HomeTeam"] == club) + \
                 sum(int(r["FTHG"]) for r in rows if r["AwayTeam"] == club)
            att.append(gf / league)
            dfc.append(ga / league)
            print(f"  goals {cur} {club:16s} attack x{gf / league:.2f} defence x{ga / league:.2f}")
    print(f"Promoted clubs, goals, 3 seasons ({len(att)} clubs): "
          f"attack x{sum(att) / len(att):.2f} defence x{sum(dfc) / len(dfc):.2f}")


if __name__ == "__main__":
    sys.exit(main())
