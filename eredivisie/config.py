"""Season constants: teams, league rules, sources and model settings.

Everything that would change for another season lives in this file.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"          # cached downloads (not committed)
PRIORS_CSV = ROOT / "data" / "priors" / "season_xg.csv"
DOCS_DIR = ROOT / "docs"                 # the published page
BUILD_DIR = ROOT / "build"               # scratch output, never published

SEASON = "2026/27"
SITE_URL = "https://uighghg.github.io/eredivisie-xpts/"   # where the pages are published
SEASON_START = "2026-07-01"              # a match outside these dates means
SEASON_END = "2027-06-30"                # the download is not this season
PREVIOUS_SEASON = "2025-26"

# --- Sources -----------------------------------------------------------------
USER_AGENT = "eredivisie-xpts-hobby/1.0 (python-urllib; weekly personal refresh)"

FD_URL = "https://www.football-data.co.uk/mmz4281/2627/N1.csv"
FD_PAGE = "https://www.football-data.co.uk/netherlandsm.php"
WIKI_RAW_URL = (
    "https://en.wikipedia.org/w/index.php?title=2026%E2%80%9327_Eredivisie&action=raw"
)
WIKI_PAGE = "https://en.wikipedia.org/wiki/2026%E2%80%9327_Eredivisie"
FC_TABLE_URL = "https://www.football-charts.com/leagues/netherlands/eredivisie/xg-table"
FC_TABLE_PREV_URL = FC_TABLE_URL + "/2025-2026"
KNVB_RULES_URL = (
    "https://www.knvb.nl/downloads/bestand/30196/"
    "reglement-play-off-europees-ticket-seizoen-2026-27"
)

# --- Teams -------------------------------------------------------------------
# key: (full Dutch name, short name for narrow columns, football-data name,
#       Wikipedia table code, Football Charts name)
TEAMS = {
    "ado": ("ADO Den Haag", "ADO", "Den Haag", "ADO", "Den Haag"),
    "aja": ("Ajax", "Ajax", "Ajax", "AJA", "Ajax"),
    "az": ("AZ", "AZ", "AZ Alkmaar", "AZ", "AZ Alkmaar"),
    "cam": ("SC Cambuur", "Cambuur", "Cambuur", "CAM", "Cambuur"),
    "exc": ("Excelsior", "Excelsior", "Excelsior", "EXC", "Excelsior"),
    "fey": ("Feyenoord", "Feyenoord", "Feyenoord", "FEY", "Feyenoord"),
    "for": ("Fortuna Sittard", "Fortuna", "For Sittard", "FOR", "Sittard"),
    "gae": ("Go Ahead Eagles", "Go Ahead", "Go Ahead Eagles", "GAE", "G.A. Eagles"),
    "gro": ("FC Groningen", "Groningen", "Groningen", "GRO", "Groningen"),
    "hee": ("sc Heerenveen", "Heerenveen", "Heerenveen", "HEE", "Heerenveen"),
    "nec": ("NEC", "NEC", "Nijmegen", "NEC", "Nijmegen"),
    "pec": ("PEC Zwolle", "PEC", "Zwolle", "PEC", "Zwolle"),
    "psv": ("PSV", "PSV", "PSV Eindhoven", "PSV", "PSV"),
    "spa": ("Sparta Rotterdam", "Sparta", "Sparta Rotterdam", "SPA", "Sparta Rotterdam"),
    "tel": ("Telstar", "Telstar", "Telstar", "TEL", "Telstar"),
    "twe": ("FC Twente", "Twente", "Twente", "TWE", "Twente"),
    "utr": ("FC Utrecht", "Utrecht", "Utrecht", "UTR", "Utrecht"),
    "wil": ("Willem II", "Willem II", "Willem II", "WIL", "Willem II"),
}
TEAM_KEYS = sorted(TEAMS)
NAME = {k: v[0] for k, v in TEAMS.items()}
SHORT = {k: v[1] for k, v in TEAMS.items()}
FD_TO_KEY = {v[2]: k for k, v in TEAMS.items()}
WIKI_TO_KEY = {v[3]: k for k, v in TEAMS.items()}
FC_TO_KEY = {v[4]: k for k, v in TEAMS.items()}

N_TEAMS = 18
MATCHES_PER_TEAM = 34
TOTAL_MATCHES = N_TEAMS * (N_TEAMS - 1)  # 306: every pairing home and away

# --- League rules 2026/27 (KNVB, see README for the sources) -------------------
# Final positions (1-based) behind each outcome that is reported on the page.
OUTCOMES = [
    # key, positions, short label, long label
    ("title", [1], "1e", "Kampioen: competitiefase Champions League"),
    ("cl_q", [2], "2e", "2e plaats: derde voorronde Champions League"),
    ("el_q", [3], "3e", "3e plaats: tweede voorronde Europa League"),
    ("eu_po", [4, 5, 6, 7], "4–7", "Plaats 4–7: play-offs om Europees voetbal"),
    ("rel_po", [16], "16e", "16e plaats: play-offs om degradatie"),
    ("rel", [17, 18], "17–18", "Plaats 17–18: rechtstreekse degradatie"),
]

# --- Model settings -----------------------------------------------------------
SEED = 20262027            # fixed, so the same data always gives the same numbers
N_SIMS = 20_000
PRIOR_MATCHES = 10.0       # weight of the pre-season expectation, in matches
MAX_GOALS = 15             # Poisson tail cut-off for the xPts calculation
