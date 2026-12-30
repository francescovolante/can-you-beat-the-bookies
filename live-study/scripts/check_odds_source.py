"""Can OddsPapi tell us how long the best odds stay available? A small check before building anything.

Run:  python scripts/check_odds_source.py
The key is asked once, typed without being shown, and kept in the file .oddspapi_key (never share it).
It uses about 10 of the 250 free requests of the month. Nothing is bet and nothing is published.
"""
from __future__ import annotations

import getpass
import json
import os
import time
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
KEY_FILE = ROOT / ".oddspapi_key"
OUT = ROOT / "data" / "source_check.json"
BASE = os.environ.get("ODDSPAPI_BASE", "https://api.oddspapi.io/v4")
PAUSE = float(os.environ.get("ODDSPAPI_PAUSE", "6"))
BOOKS = "pinnacle,bet365,sisal.it"
# country in the API -> words that identify the league
LEAGUES = {"Italy": ["serie b"], "France": ["ligue 2"], "England": ["national league"], "Scotland": ["league two"]}
MARKET, OUTCOMES = "101", {"101": "home", "102": "draw", "103": "away"}


def read_key() -> str:
    if not KEY_FILE.exists():
        typed = getpass.getpass("Paste your OddsPapi key ONCE and press Enter (it stays invisible): ").strip()
        half = len(typed) // 2
        KEY_FILE.write_text(typed[:half] if half and typed[:half] == typed[half:] else typed)
    return KEY_FILE.read_text().strip()


SESSION = requests.Session()  # keeps the connection open between requests
last_call = float("-inf")


def wait_for_turn() -> None:
    """Requests start at least PAUSE seconds apart: the time spent waiting for an answer counts."""
    global last_call
    time.sleep(max(0.0, last_call + PAUSE - time.monotonic()))
    last_call = time.monotonic()


def call(endpoint: str, key: str, **params):
    """Return (status, data). Errors are reported without the address, which contains the key."""
    for _ in range(3):
        wait_for_turn()
        try:
            answer = SESSION.get(f"{BASE}/{endpoint}", params={"apiKey": key, **params}, timeout=(15, 120))
        except requests.RequestException as error:
            return type(error).__name__, None
        if answer.status_code != 429:
            break
        time.sleep(PAUSE)
    try:
        return answer.status_code, answer.json()
    except ValueError:
        return answer.status_code, None


def find_leagues(tournaments: list[dict]) -> dict[str, dict]:
    found = {}
    for country, words in LEAGUES.items():
        options = [t for t in tournaments if str(t.get("categoryName", "")).lower() == country.lower()
                   and any(str(t.get("tournamentName", "")).lower().startswith(w) for w in words)]
        if options:
            found[f"{country}, {options[0]['tournamentName']}"] = min(options, key=lambda t: len(t["tournamentName"]))
    return found


def describe(history: dict) -> dict[str, dict]:
    """For each bookmaker: how many prices of the match result were recorded, when, and whether limits exist."""
    summary = {}
    for book, content in (history.get("bookmakers") or {}).items():
        outcomes = (content.get("markets") or {}).get(MARKET, {}).get("outcomes", {})
        rows = [row for o in OUTCOMES if o in outcomes for row in outcomes[o]["players"]["0"]]
        times = sorted(row["createdAt"] for row in rows)
        summary[book] = {"rows": len(rows), "first": times[0][:16] if times else None, "last": times[-1][:16] if times else None,
                         "with_limit": sum(row.get("limit") is not None for row in rows)}
    return summary


def main() -> None:
    key = read_key()
    status, sports = call("sports", key)
    if status != 200:
        if status in (401, 403):
            KEY_FILE.unlink()
            print(f"The key was not accepted (answer: {status}). Run the script again and paste it once.")
        else:
            print(f"The service did not answer as expected ({status}). The key is kept: try again in a few minutes.")
        return
    soccer = next(s for s in sports if str(s.get("sportName", s.get("name", ""))).lower() in ("soccer", "football"))
    sport_id = soccer.get("sportId", soccer.get("id"))
    print(f"Key accepted. Soccer is sport number {sport_id}.")

    status, tournaments = call("tournaments", key, sportId=sport_id)
    leagues = find_leagues(tournaments or [])
    print(f"{len(tournaments or []):,} competitions available. Found {len(leagues)} of the {len(LEAGUES)} we look for: {'; '.join(leagues) or 'none'}")

    today = date.today()
    windows = {"last three weeks": (today - timedelta(days=21), today), "two months ago": (today - timedelta(days=68), today - timedelta(days=60)),
               "early February": (date(2026, 2, 1), date(2026, 2, 9))}
    results = []
    for position, (name, league) in enumerate(leagues.items()):
        # every league recently, the older windows only for the first one
        for window, (start, end) in windows.items():
            if position and window != "last three weeks":
                continue
            status, fixtures = call("fixtures", key, tournamentId=league["tournamentId"], statusId=2, **{"from": str(start), "to": str(end)})
            fixtures = fixtures if isinstance(fixtures, list) else []
            entry = {"league": name, "window": window, "matches": len(fixtures), "fixtures_answer": status}
            print(f"\n{name}, {window}: {len(fixtures)} finished matches (answer {status})")
            if fixtures:
                match = fixtures[-1]
                status, history = call("historical-odds", key, fixtureId=match["fixtureId"], bookmakers=BOOKS)
                entry |= {"history_answer": status, "match": f"{match.get('participant1Name')} - {match.get('participant2Name')}", "start": match.get("startTime")}
                print(f"  {entry['match']}, {str(entry['start'])[:16]}: price history answer {status}")
                if status == 200 and isinstance(history, dict):
                    entry["books"] = describe(history)
                    for book, info in entry["books"].items():
                        print(f"    {book:<10} {info['rows']:>5} prices, from {info['first']} to {info['last']}, stake limit in {info['with_limit']}")
            results.append(entry)

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2))
    print("\nDone.")


if __name__ == "__main__":
    main()
