"""How lucky was a team before a match? Goals compared with expected goals estimated from shots."""
from __future__ import annotations

import pandas as pd
from sklearn.linear_model import LinearRegression

from . import config


def team_matches(matches: pd.DataFrame) -> pd.DataFrame:
    """Two rows per match, one for each team."""
    def one_side(team: str, opponent: str, side: str) -> pd.DataFrame:
        return pd.DataFrame({
            "match_id": matches["match_id"], "date": matches["date"], "season": matches["season"],
            "league": matches["league"], "team": matches[team], "side": side,
            "goals": matches[f"{team}_goals"], "goals_against": matches[f"{opponent}_goals"],
            "on": matches[f"{team}_on_target"], "off": matches[f"{team}_shots"] - matches[f"{team}_on_target"],
            "on_against": matches[f"{opponent}_on_target"],
            "off_against": matches[f"{opponent}_shots"] - matches[f"{opponent}_on_target"],
        }).dropna()

    teams = pd.concat([one_side("home", "away", "H"), one_side("away", "home", "A")])
    bad = pd.Series(list(zip(teams["league"], teams["season"])), index=teams.index).isin(config.BAD_SHOTS)
    keep = (teams["season"] >= config.XG_TRAINING_SEASON) & ~bad
    return teams[keep].sort_values(["date", "match_id", "side"], ignore_index=True)


def add_luck(teams: pd.DataFrame) -> pd.DataFrame:
    """Luck of each match, and its average over the previous matches of the season.

    The weights of shots are learned on one season and never updated. `shift(1)` keeps the match
    itself out of its own average, so nothing from the future is used.
    """
    train = teams[teams["season"] == config.XG_TRAINING_SEASON]
    model = LinearRegression().fit(train[["on", "off"]], train["goals"])
    xg = model.predict(teams[["on", "off"]])
    xg_against = model.predict(teams[["on_against", "off_against"]].set_axis(["on", "off"], axis=1))
    teams = teams.assign(luck=(teams["goals"] - xg) - (teams["goals_against"] - xg_against))
    teams["past_luck"] = teams.groupby(["team", "season"])["luck"].transform(
        lambda values: values.shift(1).rolling(config.LUCK_WINDOW).mean())
    return teams


def add_luck_gap(bets: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """For home and away wins: how much luckier the opponent has been, in goals per match."""
    teams = add_luck(team_matches(matches))
    teams = teams[teams["season"] > config.XG_TRAINING_SEASON]
    luck = teams.pivot(index="match_id", columns="side", values="past_luck")
    home_gap = bets["match_id"].map(luck["A"] - luck["H"])
    sign = bets["side"].map({"H": 1.0, "A": -1.0})  # a draw has no sign, so its gap is missing
    return bets.assign(luck_gap=home_gap * sign)
