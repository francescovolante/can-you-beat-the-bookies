"""Pilot: download the full price history of 24 finished matches from 30 independent bookmakers.

Run:  python scripts/collect_pilot.py
It takes about 35 minutes. It can be stopped with Ctrl + C and started again: finished matches are kept.
Pilot matches are only used to learn how the data behave. They will never enter the final results.
"""
from __future__ import annotations

import csv
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_odds_source import MARKET, OUTCOMES, ROOT, call, read_key  # noqa: E402

OUT = ROOT / "data" / "pilot"
SPORT = 10
WINDOW = {"from": "2026-11-20", "to": "2026-12-20"}
MATCHES_PER_LEAGUE = 4
SEED = 2026

# Sites that copy the prices of another one are left out (for example Snai copies Sisal)
ITALIAN = ["sisal.it", "goldbet.it", "eurobet.it", "bet365.it", "888sport.it", "admiralbet.it", "leovegas.it", "netbet.it", "quigioco.it", "betfair.it"]
OTHERS = ["pinnacle", "bet365", "bwin", "williamhill", "unibet", "1xbet", "marathonbet", "betsson", "betway", "coolbet", "tipico", "betano",
          "ladbrokes", "coral", "paddypower", "singbet", "sbobet", "stoiximan", "superbet.ro", "stake"]
BOOKS = OTHERS + ITALIAN
LEAGUES = {"Italy": "serie b", "France": "ligue 2", "England": "national league", "Germany": "2. bundesliga", "Greece": "super league", "Portugal": "liga portugal"}


def choose_leagues(tournaments: list[dict]) -> dict[str, dict]:
    chosen = {}
    for country, start in LEAGUES.items():
        options = [t for t in tournaments if str(t.get("categoryName", "")).lower() == country.lower() and str(t["tournamentName"]).lower().startswith(start)]
        if options:
            chosen[country] = min(options, key=lambda t: len(t["tournamentName"]))
    return chosen


def rows_before_kickoff(history: dict, start: str) -> list[list]:
    rows = []
    for book, content in (history.get("bookmakers") or {}).items():
        outcomes = (content.get("markets") or {}).get(MARKET, {}).get("outcomes", {})
        for code, name in OUTCOMES.items():
            for row in ((outcomes.get(code) or {}).get("players") or {}).get("0") or []:
                if row["createdAt"][:19] < start[:19]:
                    rows.append([book, name, row["createdAt"], row["price"], row.get("limit"), row.get("active")])
    return rows


def download(match: dict, key: str) -> tuple[list[list], dict]:
    rows, answers = [], {}
    for i in range(0, len(BOOKS), 3):
        group = ",".join(BOOKS[i:i + 3])
        status, history = call("historical-odds", key, fixtureId=match["fixtureId"], bookmakers=group)
        answers[group] = status
        if status == 200 and isinstance(history, dict):
            rows += rows_before_kickoff(history, match["startTime"])
    return rows, answers


def main() -> None:
    key = read_key()
    OUT.mkdir(parents=True, exist_ok=True)
    plan_file = OUT / "plan.json"
    if plan_file.exists():
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
    else:
        status, books = call("bookmakers", key)
        (OUT / "bookmakers.json").write_text(json.dumps(books), encoding="utf-8")
        status, tournaments = call("tournaments", key, sportId=SPORT)
        if status != 200:
            print(f"The list of leagues could not be read (answer {status}). Try again in a few minutes.")
            return
        (OUT / "tournaments.json").write_text(json.dumps(tournaments), encoding="utf-8")
        leagues = choose_leagues(tournaments)
        print("Leagues:", "; ".join(f"{c}, {t['tournamentName']}" for c, t in leagues.items()))
        print("Not found:", ", ".join(set(LEAGUES) - set(leagues)) or "none")
        plan = []
        for country, league in leagues.items():
            status, fixtures = call("fixtures", key, tournamentId=league["tournamentId"], statusId=2, **WINDOW)
            fixtures = sorted(fixtures, key=lambda m: m["fixtureId"]) if status == 200 and isinstance(fixtures, list) else []
            picked = random.Random(SEED).sample(fixtures, min(MATCHES_PER_LEAGUE, len(fixtures)))
            print(f"  {country}: {len(fixtures)} finished matches (answer {status}), {len(picked)} chosen at random")
            plan += [{"league": f"{country}, {league['tournamentName']}", **{k: m.get(k) for k in ("fixtureId", "startTime", "trueStartTime", "participant1Name", "participant2Name")}} for m in picked]
        if not plan:
            print("No matches found.")
            return
        plan_file.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    for number, match in enumerate(plan, 1):
        target = OUT / f"{match['fixtureId']}.csv.gz"
        label = f"{number:>2}/{len(plan)} {match['league']}: {match['participant1Name']} - {match['participant2Name']}"
        if target.exists():
            print(f"{label}: already done")
            continue
        rows, answers = download(match, key)
        bad = [status for status in answers.values() if status not in (200, 404)]
        if bad:
            print(f"{label}: stopped by the service (answers {sorted(set(map(str, bad)))}). Run the script again later: nothing is lost.")
            return
        with gzip.open(target, "wt", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["book", "outcome", "time", "price", "limit", "active"])
            writer.writerows(rows)
        books = {row[0] for row in rows}
        print(f"{label}: {len(rows):,} prices from {len(books)} bookmakers, {len(books & set(ITALIAN))} Italian")
    print("\nPilot complete.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped. Run the script again to continue from here.")
