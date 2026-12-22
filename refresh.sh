#!/bin/zsh
# One-command refresh: fetch everything, rebuild the stats, fill the page, run the checks.
# Usage: ./refresh.sh [LAST_GAME_DATE]   e.g. ./refresh.sh 2026-12-15  (default: picked by tools/cutoff.py)
set -e -o pipefail  # stop before uploading if any step or check fails
cd "${0:A:h}"
tools/fetch_all.sh
THRU=${1:-$(python3 tools/cutoff.py)}  # default: the last night databallr's totals cover
echo "== Building through $THRU"
python3 build27.py . $THRU
python3 render.py .
node tests/lutest27.js effective-height.html pagedata27.json | tail -3
node -e 'const h=require("fs").readFileSync("effective-height.html","utf8");[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach(x=>new Function(x[1]));console.log("page script parses ok")'
# Upload the new version to GitHub; the github.io page updates about a minute later.
git add -A
git commit -q -m "Refresh data through $(python3 -c 'import json;print(json.load(open("meta27.json"))["thru"])')" && git push -q && echo "Uploaded to GitHub." || echo "Nothing new to upload."
