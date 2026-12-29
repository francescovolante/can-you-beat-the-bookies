"""The four betting rules. Each one takes a table of possible bets and returns the bets to place."""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from . import config


def favourites(bets: pd.DataFrame, max_odds: float = config.FAVOURITE_MAX_ODDS) -> pd.DataFrame:
    """Back every outcome that the market considers very likely."""
    return bets[bets["odds_avg"] <= max_odds]


def consensus(bets: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Kaunitz, Zhong and Kreiner (2017): the average odds are the forecast, the best odds the price.

    Bet when the best price has a positive expected profit after a safety cushion `alpha`,
    at most once per match.
    """
    expected = bets["odds_max"] * (1 / bets["odds_avg"] - alpha) - 1
    chosen = bets.assign(expected=expected)[expected > 0]
    order = chosen.sort_values(["expected", "match_id", "side"], ascending=[False, True, True])
    return order.drop_duplicates("match_id").sort_values(["date", "match_id"])


def unlucky(bets: pd.DataFrame, gap: float = config.LUCK_GAP) -> pd.DataFrame:
    """After Flepp, Merz and Franck: back a team whose opponent has been luckier."""
    return bets[bets["luck_gap"] >= gap]


RULES: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "1. Favourites, odds up to 1.50": favourites,
    "2. Consensus, alpha 0.05 (published)": lambda bets: consensus(bets, config.ALPHA_PUBLISHED),
    "3. Consensus, alpha 0.03": lambda bets: consensus(bets, config.ALPHA_LOOSE),
    "4. Unlucky teams, gap 0.50": unlucky,
}
