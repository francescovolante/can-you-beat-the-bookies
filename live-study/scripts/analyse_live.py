"""The analysis fixed in docs/live_rules.md.

python scripts/analyse_live.py pilot     on the pilot, to try the code
python scripts/analyse_live.py new       the main test, only after the collection has ended
python scripts/analyse_live.py archive   secondary, on the matches already played
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from access import DELAYS, FOREIGN, ITALIAN, NOT_IN_CONSENSUS, PANEL, interval, load, measure, verdict  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OPENS = datetime(2027, 2, 5, tzinfo=timezone.utc)


def line(name: str, table, column: str) -> None:
    low, high = interval(table, column)
    print(f"  {name:<52} {table[column].mean():>6.1%}   [{low:.1%}, {high:.1%}]   {table[column].notna().sum():,} signals")


def main(sample: str) -> None:
    if sample != "pilot" and datetime.now(timezone.utc) < OPENS:
        print(f"Closed until {OPENS:%d %B %Y}: looking at partial results would spoil the test.")
        return
    folder = ROOT / "data" / ("pilot" if sample == "pilot" else f"live/{sample}")
    data = load(folder)
    signals = measure(data)
    signals["extra"] = signals["loss_italian"] - signals["loss_random"]
    signals["day"] = signals["kickoff"].dt.date
    print(f"{data['match'].nunique():,} matches, {len(signals):,} signals in {signals['match'].nunique():,} matches\n\nMAIN QUESTION" + (" (pilot: not a result)" if sample == "pilot" else ""))
    line("Price lost with Italian sites only", signals, "loss_italian")
    low, high = interval(signals, "loss_italian")
    print("  " + verdict(low, high))
    print("\nSECONDARY")
    day_low, day_high = interval(signals, "loss_italian", by="day")
    print(f"  {'The same, resampling whole days':<52}          [{day_low:.1%}, {day_high:.1%}]")
    line("Price lost with as many foreign sites, at random", signals, "loss_random")
    line("Difference: the part due to Italy", signals, "extra")
    for minutes in DELAYS:
        line(f"Same price still there after {minutes} minutes", signals, f"same_{minutes}")
        line(f"Price lost betting {minutes} minutes later", signals, f"loss_{minutes}")
    everyone = [b for b in PANEL if b not in NOT_IN_CONSENSUS]
    line("Main question without Pinnacle signals", measure(data, [b for b in everyone if b != "pinnacle"]), "loss_italian")
    print(f"  Signals found using Italian prices only: {len(measure(data, ITALIAN)):,}, against {len(signals):,}")
    signals.to_csv(folder / "signals.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ("pilot", "new", "archive") else "pilot")
