"""Fetch one stats.nba.com endpoint and save the JSON. Usage: nbaget.py ENDPOINT OUTFILE key=value ..."""
import json, sys
from curl_cffi import requests

ep, out, *kv = sys.argv[1:]
params = {"LeagueID": "00", "Season": "2025-26", "SeasonType": "Regular Season"}
params.update(dict(x.split("=", 1) for x in kv))
r = requests.get(f"https://stats.nba.com/stats/{ep}", params=params, impersonate="chrome", timeout=60,
                 headers={"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com"})
print(r.status_code, len(r.content))
r.raise_for_status()
data = r.json()
json.dump(data, open(out, "w"))
sets = data.get("resultSets") or [data.get("resultSet", {})]
for rs in sets:
    if isinstance(rs, dict) and "rowSet" in rs:
        print(rs.get("name"), len(rs["rowSet"]), rs["headers"][:25])
