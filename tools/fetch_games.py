"""Cache per-game matchup box scores from NBA.com so Switch Score can be split by date.
Usage: fetch_games.py RAW27_DIR [SEASON]. Only games not already saved are fetched, so refreshes are quick."""
import json, os, sys, time
from curl_cffi import requests

R = sys.argv[1]
season = sys.argv[2] if len(sys.argv) > 2 else "2026-27"
H = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com"}
os.makedirs(f"{R}/games", exist_ok=True)


def get(ep, **params):
    for tries in range(4):
        try:
            r = requests.get(f"https://stats.nba.com/stats/{ep}", params=params, impersonate="chrome", timeout=60, headers=H)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print("retry", ep, params.get("GameID", ""), e, flush=True); time.sleep(5 * (tries + 1))
    raise SystemExit(f"failed: {ep} {params}")


gl = get("leaguegamelog", LeagueID="00", Season=season, SeasonType="Regular Season", PlayerOrTeam="T", Direction="ASC", Sorter="DATE")
rs = gl["resultSets"][0]
h = rs["headers"]
teams = {}
for r in rs["rowSet"]:
    teams.setdefault((r[h.index("GAME_DATE")], r[h.index("GAME_ID")]), []).append(r[h.index("TEAM_ABBREVIATION")])
games = sorted(teams)
json.dump([{"date": d, "id": g, "teams": sorted(teams[(d, g)])} for d, g in games], open(f"{R}/games.json", "w"))


def complete(g):  # NBA.com sometimes serves an empty box score (game still being processed); those get fetched again next run
    f = f"{R}/games/{g}.json"
    if not os.path.exists(f):
        return False
    b = json.load(open(f)).get("boxScoreMatchups") or {}
    sides = [b.get(s) or {} for s in ("homeTeam", "awayTeam")]
    return all(x.get("teamTricode") for x in sides) and sum(len(x.get("players") or []) for x in sides) >= 16


todo = [g for d, g in games if not complete(g)]
print(f"{len(games)} games played, {len(todo)} to fetch", flush=True)
for i, g in enumerate(todo):
    json.dump(get("boxscorematchupsv3", GameID=g, LeagueID="00"), open(f"{R}/games/{g}.json", "w"))
    if i % 25 == 0:
        print(i, g, flush=True)
    time.sleep(1.2)
print("done", flush=True)
