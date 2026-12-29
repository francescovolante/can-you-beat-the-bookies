"""Run every test and write the tables and figures of the report."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from market import config, data, figures  # noqa: E402
from market.evaluation import bootstrap_interval, break_even_slippage, return_after_slippage, summarise  # noqa: E402
from market.luck import add_luck_gap  # noqa: E402
from market.strategies import RULES, consensus  # noqa: E402


def evaluate_rules(bets: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, rule in RULES.items():
        # Rule 1 is its own benchmark; rule 4 is compared with home and away wins only
        pool = {"1": None, "4": bets.dropna(subset=["luck_gap"])}.get(name[0], bets)
        rows.append(summarise(name, rule(bets), pool))
    return pd.DataFrame(rows)


def main() -> None:
    matches = data.clean(pd.read_csv(config.MATCHES, parse_dates=["date"]))
    top, other = matches[matches["top_league"]], matches[~matches["top_league"]]

    # Four rules, five main leagues
    bets = add_luck_gap(data.to_bets(top), top)
    development = evaluate_rules(bets[bets["season"] <= config.LAST_DEVELOPMENT_SEASON])
    test = evaluate_rules(bets[bets["season"] >= config.FIRST_TEST_SEASON])

    # Follow-up: rule 3, unchanged, on the other leagues
    pool = data.to_bets(other)
    chosen = consensus(pool, config.ALPHA_LOOSE)
    later = pool["season"] >= config.FIRST_SEASON_AFTER_PAPER
    main_test = chosen[chosen["season"] >= config.FIRST_SEASON_AFTER_PAPER]
    follow_up = summarise("Rule 3, 17 other leagues, 2015/16 to 2025/26", main_test, pool[later])
    first_half = main_test["season"] <= "2019/20"
    checks = pd.DataFrame([
        summarise("Years of the paper, 2012/13 to 2014/15", chosen[chosen["season"] < config.FIRST_SEASON_AFTER_PAPER], pool[~later]),
        summarise("First half, 2015/16 to 2019/20", main_test[first_half], pool[later & (pool["season"] <= "2019/20")]),
        summarise("Second half, 2020/21 to 2025/26", main_test[~first_half], pool[pool["season"] >= "2020/21"]),
        summarise("Without best odds over 20% above average", main_test[main_test["odds_max"] <= 1.2 * main_test["odds_avg"]], pool[later]),
    ])

    # Decided after the test was opened
    profits = main_test["profit_max"].sort_values(ascending=False)
    exploratory = {
        "interval_resampling_days": bootstrap_interval(main_test["profit_max"], groups=main_test["date"]),
        "break_even_slippage": break_even_slippage(main_test),
        "return_after_slippage": {f"{s:.0%}": return_after_slippage(main_test, s) for s in (0.01, 0.02, 0.03, 0.04, 0.05)},
        "return_without_20_largest_wins": float(profits.iloc[20:].sum() / len(profits)),
        "positive_seasons": int((main_test.groupby("season")["profit_max"].mean() > 0).sum()),
        "seasons": int(main_test["season"].nunique()),
        "bets_per_season": len(main_test) / main_test["season"].nunique(),
    }

    config.REPORTS.mkdir(exist_ok=True)
    tables = {"development": development, "test": test, "follow_up": pd.DataFrame([follow_up]), "follow_up_checks": checks}
    for name, table in tables.items():
        table.round(4).to_csv(config.REPORTS / f"{name}.csv", index=False)
    (config.REPORTS / "exploratory.json").write_text(json.dumps(exploratory, indent=2))
    figures.forest(development, test, follow_up)
    figures.two_prices(main_test)
    figures.slippage(main_test)

    with pd.option_context("display.width", 200, "display.max_columns", None, "display.float_format", "{:.3f}".format):
        for name, table in tables.items():
            print(f"\n{name}\n{table.to_string(index=False)}")
    print("\nexploratory\n" + json.dumps(exploratory, indent=2))


if __name__ == "__main__":
    main()
