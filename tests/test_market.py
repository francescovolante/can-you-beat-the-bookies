import numpy as np
import pandas as pd
import pytest

from market import config, data, evaluation, luck, strategies


def make_matches(**changes):
    row = {"match_id": 0, "date": pd.Timestamp("2020-01-01"), "season": "2019/20", "league": "Serie A", "result": "H",
           "avg_H": 2.0, "avg_D": 3.4, "avg_A": 3.8, "max_H": 2.1, "max_D": 3.6, "max_A": 4.1}
    return pd.DataFrame([row | changes])


def make_bets(rows):
    bets = pd.DataFrame(rows, columns=["match_id", "side", "odds_avg", "odds_max"])
    return bets.assign(date=pd.Timestamp("2020-01-01"))


def make_season(goals, league="La Liga", season="2014/15"):
    n = len(goals)
    # A training season with goals = 0.3 * shots on target
    train = pd.DataFrame({"goals": [0.3 * i for i in range(12)], "on": range(12), "off": [i % 5 for i in range(12)]})
    train = train.assign(season=config.XG_TRAINING_SEASON, league="La Liga", team="train")
    current = pd.DataFrame({"goals": goals, "on": [5] * n, "off": [5] * n, "season": season, "league": league, "team": "X"})
    return pd.concat([train, current], ignore_index=True).assign(goals_against=1.5, on_against=5, off_against=5)


def test_profit_at_both_prices():
    bets = data.to_bets(make_matches()).set_index("side")
    assert bets.loc["H", "profit_avg"] == pytest.approx(1.0)
    assert bets.loc["H", "profit_max"] == pytest.approx(1.1)
    assert (bets.loc[["D", "A"], ["profit_avg", "profit_max"]] == -1).all(axis=None)


def test_clean_drops_missing_and_impossible_odds():
    missing = make_matches(match_id=1, avg_D=np.nan)
    impossible = make_matches(match_id=2, max_H=5.0)
    assert data.clean(pd.concat([make_matches(), missing, impossible]))["match_id"].tolist() == [0]


def test_column_names_of_both_periods():
    assert data.odds_columns(["BbAvH"])["BbMxA"] == "max_A"
    assert data.odds_columns(["AvgH"])["MaxA"] == "max_A"


def test_consensus_formula_and_one_bet_per_match():
    bets = make_bets([(1, "H", 2.0, 2.3), (1, "A", 3.0, 4.0), (2, "H", 2.0, 2.05)])
    chosen = strategies.consensus(bets, alpha=0.05)
    assert chosen[["match_id", "side"]].values.tolist() == [[1, "A"]]
    assert chosen["expected"].iloc[0] == pytest.approx(4.0 * (1 / 3 - 0.05) - 1)


def test_lower_alpha_never_removes_matches():
    generator = np.random.default_rng(0)
    average = generator.uniform(1.3, 6, 300)
    bets = make_bets(list(zip(range(300), ["H"] * 300, average, average * generator.uniform(1, 1.3, 300))))
    strict, loose = (set(strategies.consensus(bets, a)["match_id"]) for a in (0.05, 0.03))
    assert strict and strict < loose


def test_favourites_include_the_limit():
    assert len(strategies.favourites(make_bets([(1, "H", 1.5, 1.6), (2, "H", 1.51, 1.6)]))) == 1


def test_past_luck_never_sees_the_match_itself():
    teams = luck.add_luck(make_season(goals=[1.5] * 10 + [9.0, 1.5]))
    past = teams[teams["team"] == "X"]["past_luck"].to_numpy()
    assert np.isnan(past[:10]).all()
    assert past[10] == pytest.approx(0, abs=1e-9)  # the 9 goals are in this match, not before it
    assert past[11] == pytest.approx(0.75)  # one of the previous ten matches had 7.5 goals of luck


def test_luck_restarts_every_season():
    both = pd.concat([make_season([1.5] * 10), make_season([1.5] * 3, season="2015/16").iloc[12:]], ignore_index=True)
    teams = luck.add_luck(both)
    assert teams[teams["season"] == "2015/16"]["past_luck"].isna().all()


def test_league_seasons_with_wrong_shots_are_excluded():
    shots = dict(home="A", away="B", home_goals=1, away_goals=0, home_shots=9, away_shots=8, home_on_target=3, away_on_target=2)
    bad, good = make_matches(**shots), make_matches(match_id=1, season="2021/22", **shots)
    assert set(luck.team_matches(pd.concat([bad, good]))["match_id"]) == {1}


def test_interval_contains_the_mean_and_is_reproducible():
    profit = np.random.default_rng(1).normal(0.05, 1, 500)
    low, high = evaluation.bootstrap_interval(profit, reps=500)
    assert low < profit.mean() < high
    assert (low, high) == evaluation.bootstrap_interval(profit, reps=500)


def test_resampling_groups_widens_the_interval_when_bets_move_together():
    days = np.repeat(np.arange(50), 10)
    profit = np.random.default_rng(2).normal(0, 1, 50)[days]
    single = np.ptp(evaluation.bootstrap_interval(profit, reps=500))
    grouped = np.ptp(evaluation.bootstrap_interval(profit, groups=days, reps=500))
    assert grouped > 2 * single


def test_break_even_slippage():
    chosen = pd.DataFrame({"won": [True, False], "odds_max": [2.5, 2.0]})
    slippage = evaluation.break_even_slippage(chosen)
    assert slippage == pytest.approx(0.2)
    assert evaluation.return_after_slippage(chosen, slippage) == pytest.approx(0)
