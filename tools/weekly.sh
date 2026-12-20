#!/bin/zsh
# Weekly job (run by launchd every Monday): refresh everything, upload to GitHub, text the result.
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
cd "${0:A:h}/.."
mkdir -p logs
LOG="logs/weekly-$(date +%Y-%m-%d).log"
NOTIFY="$HOME/trackers/notify.sh"

if ./refresh.sh > "$LOG" 2>&1; then
  SUMMARY=$(python3 - <<'EOF'
import json
m = json.load(open("meta27.json")); P = json.load(open("pagedata27.json"))
top = [p["name"] for p in sorted((p for p in P if p.get("switch") is not None), key=lambda p: -p["switch"])[:3]]
mon, day = m["thru"].split("-")[1:]
mo = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(mon) - 1]
print(f"Switch Score updated through {mo} {int(day)}. Top 3: {', '.join(top)}. Defense-end stability {m['switch']['r_split']:.2f}. kodozki.github.io/switch-score")
EOF
)
  [ -x "$NOTIFY" ] && "$NOTIFY" "$SUMMARY"
else
  [ -x "$NOTIFY" ] && "$NOTIFY" "Switch Score weekly refresh failed. Log: ~/nba-stats/$LOG. Last line: $(tail -1 "$LOG" | cut -c1-120)"
fi
