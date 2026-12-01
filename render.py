"""Fill template27.html with pagedata27.json and meta27.json, writing effective-height.html."""
import json, sys
D = sys.argv[1]
t = open(f"{D}/template27.html").read()
d = open(f"{D}/pagedata27.json").read(); m = json.load(open(f"{D}/meta27.json"))
i = round(m["max_len"]); capft = f"{i // 12}'{i % 12}\""
out = t.replace("__DATA__", d).replace("__META__", json.dumps({"r": m["r"], "max_len": m["max_len"], "switch": m["switch"]})).replace("__CAPFT__", capft)
mon, day = m["thru"].split("-")[1:]
out = out.replace("__THRU__", ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."][int(mon) - 1] + " " + str(int(day)))
assert "__" not in "".join(x for x in ("__DATA__", "__META__", "__CAPFT__") if x in out)
open(f"{D}/effective-height.html", "w").write(out)
# Standalone copy for GitHub Pages: the same page with its own document head.
import os
os.makedirs(f"{D}/docs", exist_ok=True)
head = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="description" content="Switch Score: an original NBA metric for how many positions a player can cover on both ends.">\n')
open(f"{D}/docs/index.html", "w").write(head + out + "\n</html>\n")
print("built; cap", capft)
