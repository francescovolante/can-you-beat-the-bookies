"""Returns, intervals and benchmarks."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def bootstrap_interval(profit, confidence: float = config.CONFIDENCE, groups=None, reps: int = 10_000,
                       seed: int = 0) -> tuple[float, float]:
    """Percentile interval of the mean profit per bet.

    With `groups` (for example the date) whole groups are resampled together, which allows
    bets placed on the same day to be related.
    """
    profit = pd.Series(np.asarray(profit, dtype=float))
    groups = np.arange(len(profit)) if groups is None else np.asarray(groups)
    totals = profit.groupby(groups).agg(["sum", "size"]).to_numpy(dtype=float)
    generator = np.random.default_rng(seed)
    means = np.empty(reps)
    for i in range(reps):
        drawn = totals[generator.integers(len(totals), size=len(totals))].sum(axis=0)
        means[i] = drawn[0] / drawn[1]
    tail = (1 - confidence) / 2
    low, high = np.quantile(means, [tail, 1 - tail])
    return float(low), float(high)


def blind_return(chosen: pd.DataFrame, pool: pd.DataFrame) -> float:
    """Return of betting, at the best odds, on every bet of the pool with similar average odds."""
    by_group = pool.groupby("odds_group", observed=False)["profit_max"].mean()
    return float(chosen["odds_group"].map(by_group).astype(float).mean())


def summarise(name: str, chosen: pd.DataFrame, pool: pd.DataFrame | None) -> dict:
    """One row of results. `pool` is None when the rule already bets on its whole odds group."""
    low, high = bootstrap_interval(chosen["profit_max"])
    return {
        "test": name, "bets": len(chosen), "return_best": chosen["profit_max"].mean(), "low": low, "high": high,
        "return_average": chosen["profit_avg"].mean(), "return_blind": np.nan if pool is None else blind_return(chosen, pool), "passes": low > 0,
    }


def return_after_slippage(chosen: pd.DataFrame, slippage: float) -> float:
    """Return when the odds obtained are lower than the best ones by a fraction `slippage`."""
    return float((chosen["won"] * chosen["odds_max"] * (1 - slippage) - 1).mean())


def break_even_slippage(chosen: pd.DataFrame) -> float:
    return float(1 - 1 / (chosen["won"] * chosen["odds_max"]).mean())
