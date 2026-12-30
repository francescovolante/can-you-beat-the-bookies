import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import access  # noqa: E402
import collect_live  # noqa: E402

BASE = [b for b in access.PANEL if b != "unibet"]


def records(extra, base_price=2.0):
    """Every bookmaker offers the same price; `extra` adds (book, minutes before kick-off, price)."""
    rows = [(b, -100.0, base_price) for b in BASE] + [(b, -m / 60, p) for b, m, p in extra]
    data = pd.DataFrame(rows, columns=["book", "hours", "price"])
    return data.assign(match="m", outcome="home", league="x", kickoff=pd.Timestamp("2027-01-10", tz="UTC"))


def test_signal_needs_one_minute():
    short = records([("unibet", 100, 2.4), ("unibet", 99.5, 2.0)])
    long = records([("unibet", 100, 2.4), ("unibet", 98, 2.0)])
    assert len(access.measure(short)) == 0
    found = access.measure(long)
    assert len(found) == 1 and found["hours"].iloc[0] == pytest.approx(-99 / 60)


def test_price_lost_with_italian_sites():
    found = access.measure(records([("unibet", 100, 2.5), ("sisal.it", 200, 2.1)])).iloc[0]
    assert found["book"] == "unibet"
    assert found["loss_italian"] == pytest.approx(1 - 2.1 / 2.5)
    assert 0 < found["loss_random"] < 0.2


def test_delay_and_disappearance():
    found = access.measure(records([("unibet", 100, 2.4), ("unibet", 80, np.nan)])).iloc[0]
    assert found["same_5"] == 1 and found["same_30"] == 0
    assert found["loss_30"] == pytest.approx(1 - 2.0 / 2.4)
    assert np.isnan(access.measure(records([("unibet", 40, 2.4)])).iloc[0]["same_60"])


def test_a_signal_already_there_before_the_window_is_ignored():
    assert len(access.measure(records([("unibet", 80 * 60, 2.4)]))) == 0


def test_too_few_bookmakers_give_no_signal():
    data = records([("unibet", 100, 2.4)])
    assert len(access.measure(data[data["book"].isin(["unibet"] + BASE[:8])])) == 0


def test_groups_and_verdicts():
    table = pd.DataFrame({"match": np.repeat(np.arange(40), 2), "x": np.repeat(np.linspace(0.05, 0.07, 40), 2)})
    low, high = access.interval(table, "x", reps=500)
    assert low < 0.06 < high
    assert access.verdict(0.05, 0.07).startswith("CONFIRMED")
    assert access.verdict(0.03, 0.05).startswith("NOT DECIDED")
    assert access.verdict(0.01, 0.03).startswith("REJECTED")


def test_panel_has_no_duplicates_and_17_leagues():
    assert len(set(access.PANEL)) == 26 and len(collect_live.LEAGUES) == 17


def test_matches_are_filtered_by_league_and_date(monkeypatch):
    calls = []

    def fake(endpoint, key, **params):
        calls.append(params)
        day = params["from"][:10]
        return 200, [{"fixtureId": day + t, "tournamentId": i, "startTime": day + "T15:00:00.000Z"} for t, i in (("a", 53), ("b", 23))]

    monkeypatch.setattr(collect_live.source, "call", fake)
    found = collect_live.list_matches(datetime(2027, 1, 8, tzinfo=timezone.utc), datetime(2027, 2, 5, tzinfo=timezone.utc), "k")
    assert len(calls) == 4 and all(m["league"] == "Italy 2" for m in found) and len(found) == 4


def test_archive_and_early_runs_stay_closed(capsys, monkeypatch):
    monkeypatch.setattr(collect_live, "RULES_ARE_PUBLIC", False)
    collect_live.collect("archive", datetime(2027, 1, 20, tzinfo=timezone.utc))
    collect_live.collect("new", datetime(2027, 1, 1, tzinfo=timezone.utc))
    text = capsys.readouterr().out
    assert "stays closed" in text and "Nothing to do yet" in text
