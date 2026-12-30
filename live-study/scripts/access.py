"""Definitions of the live study: panel of bookmakers, signal, price lost with Italian sites only.

Everything here is described in docs/live_rules.md. Prices are step functions: a price stays valid until
the next record of the same bookmaker. Times are hours before kick-off, so they are negative.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

ITALIAN = ["sisal.it", "goldbet.it", "eurobet.it", "bet365.it", "888sport.it", "admiralbet.it", "leovegas.it", "netbet.it", "quigioco.it"]
FOREIGN = ["pinnacle", "bet365", "bwin", "unibet", "1xbet", "marathonbet", "betsson", "betway", "coolbet", "tipico", "betano", "coral",
           "paddypower", "singbet", "sbobet", "superbet.ro", "stake"]
PANEL = FOREIGN + ITALIAN
NOT_IN_CONSENSUS = ["bet365.it"]  # almost the same prices as bet365
ALPHA = 0.03
HOURS = 72
MIN_BOOKS = 10
MIN_ITALIAN = 3
WAIT = 1 / 60  # a signal counts when it has lasted one minute without a break
THRESHOLD = 0.04  # price loss that cancelled the historical return
DELAYS = [5, 30, 60]


def load(folder: Path) -> pd.DataFrame:
    """All prices of all matches in a folder written by the collector."""
    plan = pd.DataFrame(json.loads((folder / "plan.json").read_text(encoding="utf-8")))
    tables = []
    for match in plan.itertuples():
        file = folder / f"{match.fixtureId}.csv.gz"
        if file.exists():
            with gzip.open(file, "rt", encoding="utf-8") as handle:
                table = pd.read_csv(handle)
            tables.append(table.assign(match=match.fixtureId, league=match.league, kickoff=match.startTime))
    data = pd.concat(tables, ignore_index=True)
    data = data[data["book"].isin(PANEL)].copy()
    time = pd.to_datetime(data["time"], utc=True, format="ISO8601")
    data["kickoff"] = pd.to_datetime(data["kickoff"], utc=True)
    data["hours"] = (time - data["kickoff"]).dt.total_seconds() / 3600
    data["price"] = data["price"].where(data["active"].astype(bool))
    return data[data["hours"] < 0]


def price_table(records: pd.DataFrame) -> pd.DataFrame:
    """One column per bookmaker, one row per change. Missing means that no bet was offered."""
    filled = records.sort_values("hours", kind="stable").assign(price=lambda t: t["price"].fillna(0))
    table = filled.groupby(["hours", "book"])["price"].last().unstack().ffill()
    return table.where(table > 1).reindex(columns=PANEL)


def prices_at(table: pd.DataFrame, hours: float) -> pd.Series:
    row = table.index.searchsorted(hours + 1e-9, side="right") - 1
    return table.iloc[row] if row >= 0 else pd.Series(np.nan, index=table.columns)


def find_signal(table: pd.DataFrame, candidates: list[str], alpha: float = ALPHA) -> tuple[float, pd.Series] | None:
    """First signal that starts in the last 72 hours and lasts one minute. Returns its time and all prices then."""
    consensus = table.drop(columns=NOT_IN_CONSENSUS)
    best = table[candidates].max(axis=1)
    on = ((best * (1 / consensus.mean(axis=1) - alpha) - 1 > 0) & (consensus.notna().sum(axis=1) >= MIN_BOOKS)).to_numpy()
    start = table.index.to_numpy()
    begins = np.flatnonzero(on & ~np.append(False, on[:-1]))
    for i in begins:
        later = np.flatnonzero(~on[i:])
        end = start[i + later[0]] if len(later) else 0.0
        moment = start[i] + WAIT
        if start[i] > -HOURS and moment < 0 and end >= moment:
            return moment, prices_at(table, moment)
    return None


def measure(data: pd.DataFrame, candidates: list[str] | None = None, seed: int = 0) -> pd.DataFrame:
    """One row per signal, with the price lost under each condition."""
    candidates = [b for b in PANEL if b not in NOT_IN_CONSENSUS] if candidates is None else candidates
    generator = np.random.default_rng(seed)
    rows = []
    for (match, outcome), records in data.groupby(["match", "outcome"], sort=True):
        table = price_table(records)
        signal = find_signal(table, candidates)
        if signal is None:
            continue
        moment, prices = signal
        best, book = prices[candidates].max(), prices[candidates].idxmax()
        italian, foreign = prices[ITALIAN].dropna(), prices[FOREIGN].dropna()
        row = {"match": match, "outcome": outcome, "league": records["league"].iloc[0], "kickoff": records["kickoff"].iloc[0], "hours": moment,
               "book": book, "best": best, "average": prices.drop(NOT_IN_CONSENSUS).mean(), "italian_books": len(italian),
               "loss_italian": 1 - italian.max() / best if len(italian) >= MIN_ITALIAN else np.nan}
        # Control: as many foreign sites as Italian ones, chosen at random
        size = min(len(italian), len(foreign))
        row["loss_random"] = np.mean([1 - generator.choice(foreign.to_numpy(), size, replace=False).max() / best for _ in range(200)]) if size >= MIN_ITALIAN else np.nan
        for minutes in DELAYS:
            then = moment + minutes / 60
            later = prices_at(table, then) if then < 0 else pd.Series(np.nan, index=PANEL)
            row[f"same_{minutes}"] = np.nan if then >= 0 else float(later[book] >= best - 1e-9)
            row[f"loss_{minutes}"] = 1 - later[candidates].max() / best
        rows.append(row)
    return pd.DataFrame(rows)


def interval(table: pd.DataFrame, column: str, confidence: float = 0.95, by: str = "match", reps: int = 10_000, seed: int = 0) -> tuple[float, float]:
    """Bootstrap interval of a mean. Whole matches (or days) are resampled together."""
    groups = table.dropna(subset=[column]).groupby(by)[column].agg(["sum", "size"]).to_numpy(dtype=float)
    drawn = np.random.default_rng(seed).integers(len(groups), size=(reps, len(groups)))
    means = groups[drawn, 0].sum(axis=1) / groups[drawn, 1].sum(axis=1)
    low, high = np.quantile(means, [(1 - confidence) / 2, (1 + confidence) / 2])
    return float(low), float(high)


def verdict(low: float, high: float) -> str:
    if low > THRESHOLD:
        return "CONFIRMED: with Italian sites only, more than 4% of the price is lost"
    if high < THRESHOLD:
        return "REJECTED: less than 4% of the price is lost"
    return "NOT DECIDED: the interval contains 4%"
