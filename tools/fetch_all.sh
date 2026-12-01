#!/bin/zsh
# Refetch every data source for the page. Run from anywhere: tools/fetch_all.sh
# Sources: NBA.com (bio, season matchups per team, per-game matchup box scores),
# databallr (per-100 stats, wingspan, rim defense, DPM), Basketball Reference (dunks).
set -e
cd "${0:A:h}/.."
PY=./venv/bin/python
SEASON=2026-27

echo "== NBA.com player bio"
$PY -I tools/nbaget.py leaguedashplayerbiostats raw27/nba_bio.json Season=$SEASON PerMode=Totals | head -1

echo "== NBA.com season matchups, one file per defending team"
for i in $(seq 37 66); do
  $PY -I tools/nbaget.py leagueseasonmatchups raw27/matchups/16106127$i.json Season=$SEASON PerMode=Totals DefTeamID=16106127$i | head -1
  sleep 1.5
done | sort | uniq -c

echo "== Basketball Reference shooting (dunks)"
curl -s -m 30 -A "Mozilla/5.0" -o raw27/shooting.html "https://www.basketball-reference.com/leagues/NBA_2027_shooting.html"
ls -la raw27/shooting.html | awk '{print $5, "bytes"}'

echo "== databallr season stats"
F="3P_PERC,MPG,Minutes,Pos2,RimFGPerc,STOPS_100,TSA100,TeamAbbreviation,d_Assists_Per100,d_AtRimFGA_Per100,d_Blocks_Per100,d_DEFLECTIONS_Per100,d_DefRebounds_Per100,d_FG3A_Per100,d_OffRebounds_Per100,d_Steals_Per100,d_dpm,dpm,height_wo_shoes_in,nba_id,o_dpm,player_name,rim_dif%,rim_points_saved_100,rimdfga/100,dif%,td_drapm,wingspan_in"
EF=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=','))" "$F")
for off in 0 250 500; do
  curl -s -m 60 -A "Mozilla/5.0" -H "Origin: https://databallr.com" -H "Referer: https://databallr.com/" \
    "https://api.databallr.com/v1/nba/stats/query?year=2027&playoffs=0&min_minutes=1&fields=$EF&limit=250&offset=$off" -o raw/databallr/page_$off.json
  sleep 1
done
python3 -I - <<'EOF'
import json
rows = []
for o in (0, 250, 500):
    d = json.load(open(f"raw/databallr/page_{o}.json"))
    if "rows" not in d: raise SystemExit(f"databallr error: {d}")
    rows += d["rows"]
json.dump(rows, open("raw/databallr/season2027.json", "w"))
print(len(rows), "players; total reported", d.get("total"), "; max games played", max(r.get("GamesPlayed") or 0 for r in rows))
EOF

echo "== NBA.com per-game matchup box scores (only new games are fetched)"
$PY -I tools/fetch_games.py raw27 $SEASON | tail -2
