"""Every choice that was fixed before the tests were opened. See docs/pre_specification.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MATCHES = ROOT / "data" / "matches.csv.gz"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

TOP_LEAGUES = {"E0": "Premier League", "D1": "Bundesliga", "I1": "Serie A", "SP1": "La Liga", "F1": "Ligue 1"}
OTHER_LEAGUES = {
    "E1": "England 2", "E2": "England 3", "E3": "England 4", "EC": "England 5",
    "SC0": "Scotland 1", "SC1": "Scotland 2", "SC2": "Scotland 3", "SC3": "Scotland 4",
    "D2": "Germany 2", "I2": "Italy 2", "SP2": "Spain 2", "F2": "France 2",
    "N1": "Netherlands", "B1": "Belgium", "P1": "Portugal", "T1": "Turkey", "G1": "Greece",
}

# Samples
LAST_DEVELOPMENT_SEASON = "2018/19"
FIRST_TEST_SEASON = "2019/20"
FIRST_SEASON_AFTER_PAPER = "2015/16"  # the data of Kaunitz et al. end in June 2015

# Data quality
MIN_BEST_MARGIN = -0.05  # a larger guaranteed profit is treated as a recording error

# Strategies
FAVOURITE_MAX_ODDS = 1.50
ALPHA_PUBLISHED = 0.05
ALPHA_LOOSE = 0.03
LUCK_WINDOW = 10
LUCK_GAP = 0.50
XG_TRAINING_SEASON = "2013/14"
# Shots on target were counted differently in these league seasons
BAD_SHOTS = {("Serie A", "2018/19"), ("Serie A", "2019/20"), ("Serie A", "2020/21")}

# Inference: 5% shared among four rules (Bonferroni)
N_RULES = 4
CONFIDENCE = 1 - 0.05 / N_RULES
ODDS_GROUPS = [1, 1.5, 2, 3, 4, 6, 10, 1000]
