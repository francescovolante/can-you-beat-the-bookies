"""Download the price history of every finished match of the live study.

Run once a week:  python scripts/collect_live.py
Quick check of the service (one request, nothing saved):  python scripts/collect_live.py --test
Archive, only after the rules are public:  python scripts/collect_live.py --archive
It can be stopped with Ctrl + C and started again at any time: finished matches are kept.
"""
from __future__ import annotations

import csv
import ctypes
import gzip
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_odds_source as source  # noqa: E402
from access import PANEL  # noqa: E402
from collect_pilot import rows_before_kickoff  # noqa: E402

source.PAUSE = float(os.environ.get("ODDSPAPI_PAUSE", "5.5"))  # the service accepts one call every 5 seconds
RULES_ARE_PUBLIC = True  # published on 30 December 2026
SOCCER = 10
SAMPLES = {"new": ("2027-01-08", "2027-02-05"), "archive": ("2026-08-01", "2027-01-01")}  # the last day is excluded
LEAGUES = {18: "England 2", 24: "England 3", 25: "England 4", 173: "England 5", 36: "Scotland 1", 206: "Scotland 2", 207: "Scotland 3", 209: "Scotland 4",
           44: "Germany 2", 53: "Italy 2", 54: "Spain 2", 182: "France 2", 37: "Netherlands", 38: "Belgium", 238: "Portugal", 52: "Turkey", 185: "Greece"}
KEEP = ("fixtureId", "tournamentId", "startTime", "trueStartTime", "participant1Name", "participant2Name")


def stay_awake(on: bool) -> None:
    """Ask Windows not to sleep while the download runs."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if on else 0x80000000)


def ask(endpoint: str, key: str, **params):
    """Like source.call, but a short problem with the connection or the service does not stop the night."""
    for minutes in (0.25, 1, 2, 5, 10, 15, 0):
        status, answer = source.call(endpoint, key, **params)
        temporary = isinstance(status, str) or status == 429 or status >= 500
        if not temporary or not minutes:
            return status, answer
        print(f"  no answer ({status}), trying again in {minutes * 60:.0f} seconds")
        time.sleep(minutes * 60)


def list_matches(start: datetime, end: datetime, key: str) -> list[dict]:
    """Finished matches of our leagues. One request covers up to nine days of every league."""
    found = {}
    while start < end:
        stop = min(start + timedelta(days=9), end)
        window = {"from": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "to": stop.strftime("%Y-%m-%dT%H:%M:%SZ")}
        status, fixtures = ask("fixtures", key, sportId=SOCCER, statusId=2, **window)
        if status not in (200, 404):
            raise RuntimeError(f"the list of matches from {start:%d %B} was refused (answer {status})")
        for match in fixtures if status == 200 else []:
            if match.get("tournamentId") in LEAGUES and window["from"][:19] <= match["startTime"][:19] < window["to"][:19]:
                found[match["fixtureId"]] = {name: match.get(name) for name in KEEP} | {"league": LEAGUES[match["tournamentId"]]}
        start = stop
    return sorted(found.values(), key=lambda m: (m["startTime"], m["fixtureId"]))


def download(match: dict, key: str) -> list[list]:
    rows = []
    for i in range(0, len(PANEL), 3):
        status, history = ask("historical-odds", key, fixtureId=match["fixtureId"], bookmakers=",".join(PANEL[i:i + 3]))
        if status not in (200, 404):
            raise RuntimeError(f"the service refused a request (answer {status})")
        if status == 200 and isinstance(history, dict):
            rows += rows_before_kickoff(history, match["startTime"])
    return rows


def save(match: dict, rows: list[list], folder: Path) -> None:
    target = folder / f"{match['fixtureId']}.csv.gz"
    partial = target.with_suffix(".part")
    with gzip.open(partial, "wt", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["book", "outcome", "time", "price", "limit", "active"])
        writer.writerows(rows)
    os.replace(partial, target)


def collect(sample: str, now: datetime) -> None:
    first, last = (datetime.fromisoformat(day).replace(tzinfo=timezone.utc) for day in SAMPLES[sample])
    if sample == "archive" and not RULES_ARE_PUBLIC:
        print("The archive stays closed until the rules are published.")
        return
    if now <= first:
        print(f"Nothing to do yet: the first matches are on {first:%d %B %Y}.")
        return
    key = source.read_key()
    folder = source.ROOT / "data" / "live" / sample
    folder.mkdir(parents=True, exist_ok=True)
    plan_file = folder / "plan.json"
    old = json.loads(plan_file.read_text(encoding="utf-8")) if plan_file.exists() else []
    since = first
    if sample == "archive" and old:  # only the last days are listed again, to save requests
        since = max(first, datetime.fromisoformat(old[-1]["startTime"][:10]).replace(tzinfo=timezone.utc) - timedelta(days=3))
    plan = {m["fixtureId"]: m for m in old} | {m["fixtureId"]: m for m in list_matches(since, min(now, last), key)}
    if sample == "archive":  # the pilot matches never enter the results
        pilot = source.ROOT / "data" / "pilot" / "plan.json"
        for match in json.loads(pilot.read_text(encoding="utf-8")) if pilot.exists() else []:
            plan.pop(match["fixtureId"], None)
    plan = sorted(plan.values(), key=lambda m: (m["startTime"], m["fixtureId"]))
    plan_file.write_text(json.dumps(plan, indent=1), encoding="utf-8")
    missing = [m for m in plan if not (folder / f"{m['fixtureId']}.csv.gz").exists()]
    print(f"{len(plan):,} finished matches, {len(missing):,} still to download")
    begun = time.time()
    for number, match in enumerate(missing, 1):
        rows = download(match, key)
        save(match, rows, folder)
        left = (time.time() - begun) / number * (len(missing) - number) / 3600
        print(f"{number:>4}/{len(missing)} {match['league']}: {match['participant1Name']} - {match['participant2Name']}: {len(rows):,} prices, {len({r[0] for r in rows})} bookmakers. About {left:.1f} hours left")
    print("\nEverything available has been downloaded.")


def test_service(now: datetime) -> None:
    matches = list_matches(now - timedelta(days=9), now, source.read_key())
    print(f"{len(matches)} finished matches in the last nine days")
    for league in LEAGUES.values():
        print(f"  {league:<12} {sum(m['league'] == league for m in matches)}")


if __name__ == "__main__":
    stay_awake(True)
    try:
        if "--test" in sys.argv:
            test_service(datetime.now(timezone.utc))
            sys.exit()
        collect("archive" if "--archive" in sys.argv else "new", datetime.now(timezone.utc))
    except KeyboardInterrupt:
        print("\nStopped. Run the same command to continue from here.")
    except RuntimeError as error:
        print(f"\nStopped: {error}. Nothing is lost: run the same command later.")
    finally:
        stay_awake(False)
