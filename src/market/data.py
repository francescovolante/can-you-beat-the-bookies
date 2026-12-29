"""From the season workbooks of football-data.co.uk to a table of matches and a table of bets."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

BASE_COLUMNS = {
    "Date": "date", "HomeTeam": "home", "AwayTeam": "away", "FTHG": "home_goals", "FTAG": "away_goals", "FTR": "result",
    "HS": "home_shots", "AS": "away_shots", "HST": "home_on_target", "AST": "away_on_target",
}
ODDS = [f"{kind}_{side}" for kind in ("avg", "max") for side in "HDA"]


def odds_columns(columns) -> dict[str, str]:
    """Average and best odds. The source renamed them in 2019/20."""
    average, best = ("BbAv", "BbMx") if "BbAvH" in columns else ("Avg", "Max")
    return {f"{average}{s}": f"avg_{s}" for s in "HDA"} | {f"{best}{s}": f"max_{s}" for s in "HDA"}


def read_workbooks(folder: Path = config.RAW) -> pd.DataFrame:
    leagues = config.TOP_LEAGUES | config.OTHER_LEAGUES
    tables = []
    for path in sorted(folder.glob("all-euro-data-*.xls*")):
        start, end = re.search(r"(\d{4})-(\d{4})", path.name).groups()
        for code, sheet in pd.read_excel(path, sheet_name=list(leagues)).items():
            sheet = sheet.dropna(subset=["HomeTeam", "FTR"])
            names = {k: v for k, v in (BASE_COLUMNS | odds_columns(sheet.columns)).items() if k in sheet}
            table = sheet[list(names)].rename(columns=names)
            table["date"] = pd.to_datetime(table["date"], dayfirst=True)
            table.insert(0, "season", f"{start}/{end[2:]}")
            table.insert(1, "league", leagues[code])
            table.insert(2, "top_league", code in config.TOP_LEAGUES)
            tables.append(table)
    if not tables:
        raise FileNotFoundError(f"No workbooks in {folder}. See the README for the download.")
    matches = pd.concat(tables, ignore_index=True).sort_values(["date", "league", "home"], ignore_index=True)
    matches.insert(0, "match_id", range(len(matches)))
    return matches


def margin(matches: pd.DataFrame, kind: str) -> pd.Series:
    """Bookmaker margin implied by the average ("avg") or the best ("max") odds."""
    return sum(1 / matches[f"{kind}_{side}"] for side in "HDA") - 1


def clean(matches: pd.DataFrame) -> pd.DataFrame:
    """Drop matches without odds, or whose best odds would guarantee an implausible profit."""
    matches = matches.dropna(subset=ODDS)
    return matches[margin(matches, "max") >= config.MIN_BEST_MARGIN].copy()


def to_bets(matches: pd.DataFrame) -> pd.DataFrame:
    """One row per possible bet, with the profit of staking 1 at the average and at the best odds."""
    keys = ["match_id", "date", "season", "league"]
    bets = pd.concat([
        matches[keys].assign(side=side, odds_avg=matches[f"avg_{side}"], odds_max=matches[f"max_{side}"],
                             won=matches["result"] == side)
        for side in "HDA"
    ], ignore_index=True)
    for kind in ("avg", "max"):
        bets[f"profit_{kind}"] = np.where(bets["won"], bets[f"odds_{kind}"] - 1, -1.0)
    bets["odds_group"] = pd.cut(bets["odds_avg"], config.ODDS_GROUPS)
    return bets.sort_values(["match_id", "side"], ignore_index=True)
