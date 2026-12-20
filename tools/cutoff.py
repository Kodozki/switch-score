"""Print the last game date that the databallr season totals cover.

databallr's totals usually run a day behind NBA.com. For each team, databallr's games played (the most
by any of its players) points to a date in NBA.com's game log: the night of that team's Nth game. The
cutoff is the latest such date shared by at least two teams, since every game has two. That ignores a
team whose count is off (nobody on it played every game, or a traded player brings games from his old
team). Usage: cutoff.py (from the project folder)."""
import collections, json

db = json.load(open("raw/databallr/season2027.json"))
gp = collections.defaultdict(int)
for r in db:
    gp[r["TeamAbbreviation"]] = max(gp[r["TeamAbbreviation"]], r.get("GamesPlayed") or 0)

dates = collections.defaultdict(list)
for g in sorted(json.load(open("raw27/games.json")), key=lambda g: g["date"]):
    for t in g["teams"]:
        dates[t].append(g["date"])

last = collections.Counter(dates[t][n - 1] for t, n in gp.items() if 0 < n <= len(dates[t]))
print(max(d for d, k in last.items() if k >= 2))
