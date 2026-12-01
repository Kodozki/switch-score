"""2026-27 rebuild: Effective Height, Positional Size (with wingspan), Stopper Score. Writes pagedata27.json."""
import glob, json, re, statistics as st, sys, unicodedata
from html.parser import HTMLParser

D = sys.argv[1]  # .../nba
R = f"{D}/raw27"
MIN_MIN = 150
POSS_PER_MIN = 100 / 48  # rough: about 100 possessions per 48 minutes


def norm(name):
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"[.'\-]", "", n)
    n = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", n)
    return " ".join(n.split())


def ft(i):
    i = round(i)
    return f"{i // 12}'{i % 12}\""


def table(path):
    rs = json.load(open(path))["resultSets"][0]
    return [dict(zip(rs["headers"], r)) for r in rs["rowSet"]]


class Dunks(HTMLParser):
    def __init__(self):
        super().__init__(); self.cell = None; self.row = {}; self.out = {}; self.txt = ""
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag in ("td", "th"):
            self.cell = a.get("data-stat"); self.txt = ""
    def handle_data(self, d):
        if self.cell: self.txt += d
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell:
            self.row[self.cell] = self.txt.strip(); self.cell = None
        elif tag == "tr":
            n, t = self.row.get("name_display"), self.row.get("team_name_abbr", "")
            if n and re.fullmatch(r"\d+", self.row.get("fg_dunk") or ""):
                k = norm(n)
                if k not in self.out or re.match(r"\dTM", t):
                    self.out[k] = float(self.row["fg_dunk"])
            self.row = {}


dp = Dunks(); dp.feed(open(f"{R}/shooting.html", encoding="utf-8").read().replace("<!--", "").replace("-->", ""))
dunks = dp.out

bio = {r["PLAYER_ID"]: r for r in table(f"{R}/nba_bio.json")}
rows = json.load(open(f"{D}/raw/databallr/season2027.json"))
P = []
for r in rows:
    if r["Minutes"] < MIN_MIN:
        continue
    b = bio.get(r["nba_id"], {})
    m, poss = r["Minutes"], r["Minutes"] * POSS_PER_MIN
    listed = b.get("PLAYER_HEIGHT_INCHES") or (r["height_wo_shoes_in"] + 1.25 if r["height_wo_shoes_in"] else None)
    hws, wing = r["height_wo_shoes_in"], r["wingspan_in"]
    rim_att = (r["d_AtRimFGA_Per100"] or 0) * poss / 100
    rim_def = (r["rimdfga/100"] or 0) * poss / 100
    p = {
        "id": r["nba_id"], "name": r["player_name"], "team": r["TeamAbbreviation"], "pos": r["Pos2"] or "",
        "min": m, "gp": r["GamesPlayed"], "height": listed, "wing": wing,
        "weight": float(b["PLAYER_WEIGHT"]) if b.get("PLAYER_WEIGHT") else None,
        "ape": (wing - hws) if wing and hws else None,
        "blk": r["d_Blocks_Per100"], "orb": r["d_OffRebounds_Per100"], "drb": r["d_DefRebounds_Per100"],
        "rimfga": r["d_AtRimFGA_Per100"], "rimfg": r["RimFGPerc"] if rim_att >= 25 else None,
        "dunk36": dunks.get(norm(r["player_name"]), None),
        "rimd": -r["rim_dif%"] if r["rim_dif%"] is not None and rim_def >= 30 else None,
        "rim_att": rim_att, "rim_def": rim_def, "rimfg_all": r["RimFGPerc"], "rimd_all": -r["rim_dif%"] if r["rim_dif%"] is not None else None,
        "ast": r["d_Assists_Per100"], "fg3a": r["d_FG3A_Per100"], "fg3p": r["3P_PERC"],
        "stl": r["d_Steals_Per100"], "defl": r["d_DEFLECTIONS_Per100"], "stops": r["STOPS_100"],
        "dpm": r["dpm"], "odpm": r["o_dpm"], "ddpm": r["d_dpm"],
        "fgd": -r["dif%"] if r["dif%"] is not None else None,
    }
    if p["dunk36"] is not None:
        p["dunk36"] = p["dunk36"] / m * 36
    if listed is None:
        print("no height:", p["name"]); continue
    P.append(p)
print(len(P), "players with", MIN_MIN, "+ minutes;", sum(p["dunk36"] is None for p in P), "missing dunks;",
      sum(p["ape"] is None for p in P), "missing wingspan")


def zfill(keys, prefix="z_"):
    for k in keys:
        v = [p[k] for p in P if p[k] is not None]
        mu, sd = st.mean(v), st.pstdev(v)
        for p in P:
            p[prefix + k] = (p[k] - mu) / sd if p[k] is not None else None


# ---- Length: listed height plus half of extra wingspan (tall stats rise about 0.5 in per inch of ape index)
APE_W, BMI_W = 0.5, 0.5
SHRINK_MIN = 250  # minutes at which a player keeps half of his raw Effective Height and Positional Size
ape_med = st.median(p["ape"] for p in P if p["ape"] is not None)
for p in P:
    p["length"] = p["height"] + (APE_W * (p["ape"] - ape_med) if p["ape"] is not None else 0)
    p["bmi"] = 703 * p["weight"] / p["height"] ** 2 if p["weight"] else None
bmi_med = st.median(p["bmi"] for p in P if p["bmi"] is not None)

# ---- Rim stats with low volume count against a player: each starts from a below-average baseline
# (25th percentile of qualified players) worth K shots, and the player's own number takes over as volume grows.
def pct25(v):
    v = sorted(v); return v[len(v) // 4]
for raw, qual, n, K, out in (("rimfg_all", "rimfg", "rim_att", 25, "rimfg_adj"), ("rimd_all", "rimd", "rim_def", 30, "rimd_adj")):
    base = pct25([p[qual] for p in P if p[qual] is not None])
    for p in P:
        x, m = p[raw], p[n] if p[raw] is not None else 0
        p[out] = ((x or 0) * m + base * K) / (m + K)
    print(f"{out}: baseline {base:.3f} worth {K} shots")
# Same idea for 3P%: few attempts means starting near a below-average shooter, worth 50 threes
for p in P:
    p["fg3_att"] = (p["fg3a"] or 0) * p["min"] * POSS_PER_MIN / 100
base3 = pct25([p["fg3p"] for p in P if p["fg3p"] is not None and p["fg3_att"] >= 50])
for p in P:
    p["fg3p_adj"] = ((p["fg3p"] or 0) * p["fg3_att"] + base3 * 50) / (p["fg3_att"] + 50)
print(f"fg3p_adj: baseline {base3:.3f} worth 50 threes")

# ---- Effective Height
TALL = ["blk", "orb", "drb", "rimfga", "rimfg_adj", "rimd_adj"]
zfill(TALL)
for p in P:
    zs = [p["z_" + k] for k in TALL if p["z_" + k] is not None]
    p["tall"] = st.mean(zs)
slope, icpt = st.linear_regression([p["length"] for p in P], [p["tall"] for p in P])
r_tall = st.correlation([p["length"] for p in P], [p["tall"] for p in P])
for p in P:
    # small samples are pulled toward zero: a player keeps min / (min + SHRINK_MIN) of his raw rating
    p["rel"] = p["min"] / (p["min"] + SHRINK_MIN)
    p["diff_raw"] = (p["tall"] - icpt) / slope - p["length"]
    p["diff"] = p["diff_raw"] * p["rel"]
    p["eff"] = p["length"] + p["diff"]
print(f"Effective Height: tall score vs height r = {r_tall:.2f}")

# ---- Positional Size: size = listed height adjusted for wingspan; role size predicted from what the player does
# heavier players at the same height guard taller opponents (about 0.5 in per BMI point in the matchup data)
for p in P:
    p["size"] = p["length"] + (BMI_W * (p["bmi"] - bmi_med) if p["bmi"] is not None else 0)


def solve(A, b):
    n = len(A); M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]; M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


FEATS = ["ast", "fg3a", "stl", "blk", "orb", "drb", "rimfga"]
X = [[1.0] + [p[f] or 0 for f in FEATS] for p in P]
y = [p["size"] for p in P]
k = len(X[0])
beta = solve([[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)], [sum(r[i] * t for r, t in zip(X, y)) for i in range(k)])
pred = [sum(b * x for b, x in zip(beta, r)) for r in X]
r2 = 1 - sum((a - b) ** 2 for a, b in zip(y, pred)) / sum((a - st.mean(y)) ** 2 for a in y)
for p, ph in zip(P, pred):
    p["role_h"] = ph
    p["psize"] = (p["size"] - ph) * p["rel"]
print(f"Role model explains {r2:.0%}; median ape index {ape_med:+.2f} in; median BMI {bmi_med:.1f}")

# ---- Stopper Score
usg = {pid: b["USG_PCT"] for pid, b in bio.items()}
us, up = {}, {}
for f in glob.glob(f"{R}/matchups/*.json"):
    for m in table(f):
        u = usg.get(m["OFF_PLAYER_ID"])
        if u is None:
            continue
        us[m["DEF_PLAYER_ID"]] = us.get(m["DEF_PLAYER_ID"], 0) + u * m["PARTIAL_POSS"]
        up[m["DEF_PLAYER_ID"]] = up.get(m["DEF_PLAYER_ID"], 0) + m["PARTIAL_POSS"]
for p in P:
    p["opp_usg"] = us[p["id"]] / up[p["id"]] * 100 if up.get(p["id"], 0) >= 200 else None
STOP = ["stl", "defl", "stops", "ddpm", "fgd", "opp_usg"]
zfill(STOP, "s_")
for p in P:
    zs = [p["s_" + k] for k in STOP if p["s_" + k] is not None]
    p["stop_raw"] = st.mean(zs) if len(zs) >= 5 else None
ranked = sorted([p for p in P if p["stop_raw"] is not None], key=lambda p: -p["stop_raw"])
for i, p in enumerate(ranked):
    p["stop"] = round(100 * (len(ranked) - 1 - i) / (len(ranked) - 1))
for p in P:
    p.setdefault("stop", None)

# ---- Versatility: the weaker of a guard-skills score and a big-skills score, so only players good at both rank high
GUARD, BIG = ["ast", "fg3a", "stl"], ["blk", "orb", "drb", "rimfga"]
zfill(GUARD + BIG, "v_")
for p in P:
    p["vers_raw"] = min(st.mean(p["v_" + k] for k in GUARD), st.mean(p["v_" + k] for k in BIG))
vr = sorted(P, key=lambda p: -p["vers_raw"])
for i, p in enumerate(vr):
    p["vers"] = round(100 * (len(vr) - 1 - i) / (len(vr) - 1))
print("\nVERSATILITY top:", [(p["name"], p["vers"]) for p in vr[:10]])

# ---- Switch Score: can a player play one position up and one position down, on both ends?
# Positions 1-5 (PG, SG, SF, PF, C). Each player is judged at his own spot and the spots next to it.
PNUM = {"PG": 1, "SG": 2, "SF": 3, "PF": 4, "C": 5, "PF-C": 5}
PNAME = {1: "PG", 2: "SG", 3: "SF", 4: "PF", 5: "C"}
lnum = {r["nba_id"]: PNUM.get(r["Pos2"]) for r in rows}  # listed position
# Every player is checked at three spots. Wings get their own spot and one each side; a PG is checked at PG, SG and SF,
# a center at SF, PF and C, so the edge spots have to reach two away (a center who can guard wings passes, one who can't is marked down).
first3 = lambda n: min(max(n - 1, 1), 3)
near = lambda n: [first3(n), first3(n) + 1, first3(n) + 2]
ALL_GAMES = json.load(open(f"{R}/games.json"))
THRU = sys.argv[2] if len(sys.argv) > 2 else max(g["date"] for g in ALL_GAMES)  # last game date used; pass it to match the season-total sources
games = sorted((g["date"], g["id"]) for g in ALL_GAMES if g["date"] <= THRU)


def game_rows(gid):
    """One row per offensive player and defender in a game: (off_id, def_id, possessions, points, fga, fgm)."""
    b = json.load(open(f"{R}/games/{gid}.json"))["boxScoreMatchups"]
    out = []
    for side in ("homeTeam", "awayTeam"):
        for o in b[side]["players"]:  # the team listed is on offense; its matchups are the defenders
            for m in o.get("matchups", []):
                s = m["statistics"]
                out.append((o["personId"], m["personId"], s["partialPossessions"], s["playerPoints"],
                            s["matchupFieldGoalsAttempted"], s["matchupFieldGoalsMade"]))
    return out


grow = {gid: game_rows(gid) for _, gid in games}
mrows = [r for _, gid in games for r in grow[gid]]
o_pts, o_poss = {}, {}
for o, d, poss, pts, *_ in mrows:
    o_pts[o] = o_pts.get(o, 0) + pts; o_poss[o] = o_poss.get(o, 0) + poss
srate = {k: o_pts[k] / o_poss[k] for k in o_pts if o_poss[k] > 0}  # each scorer's usual points per matchup possession
SW_MIN = 200  # matchup possessions needed for a score
SW_BASE_Q = 0.25  # untested positions start at this percentile of points saved, so "never guarded a 4" counts against you


# Played position: two votes on the 1-5 scale, the listed label and who he guards. His stats are left out so they only count once,
# in the offense end. The guarding vote is ranked and handed out in the same proportions as the listed labels.
def to_spots(vals):
    order = sorted(vals, key=vals.get)
    labs = sorted(lnum[p["id"]] for p in P if lnum.get(p["id"]))
    return {k: labs[int(i * len(labs) / len(order))] for i, k in enumerate(order)}


gsum = {}
for o, d, poss, *_ in mrows:
    if lnum.get(o):
        x = gsum.setdefault(d, [0.0, 0.0]); x[0] += lnum[o] * poss; x[1] += poss
guard_vote = to_spots({p["id"]: gsum[p["id"]][0] / gsum[p["id"]][1] for p in P if gsum.get(p["id"], [0, 0])[1] >= SW_MIN})
pnum = dict(lnum)
for p in P:
    l, g = lnum.get(p["id"]), guard_vote.get(p["id"])
    if l and g:  # halfway between the label and who he guards; a tie goes to who he guards
        pnum[p["id"]] = (l + g) // 2 if g < l else (l + g + 1) // 2
    p["played"] = PNAME.get(pnum.get(p["id"]))
moved = [p for p in P if lnum.get(p["id"]) and pnum[p["id"]] != lnum[p["id"]]]
print(f"\nPLAYED POSITION: {len(moved)} of {len(P)} differ from their label;",
      [(p["name"], p["pos"], p["played"]) for p in P if p["name"] in ("Zion Williamson", "Taylor Hendricks", "AJ Dybantsa", "Josh Giddey", "Ben Simmons", "Draymond Green", "LeBron James")])
SW_K = 300  # possessions it takes for a player's own results to outweigh that starting point (repeatability barely changes from 100 to 900)


def agg_def(rs):
    agg = {}
    for o, d, poss, pts, *_ in rs:
        t = pnum.get(o)
        if t:
            a = agg.setdefault(d, {}).setdefault(t, [0.0, 0.0, 0.0])
            a[0] += poss; a[1] += pts; a[2] += srate[o] * poss
    return agg


def base_of(agg):  # 25th percentile of points saved per 100, over defender-position pairs with real samples
    v = sorted((a[2] - a[1]) / a[0] * 100 for x in agg.values() for a in x.values() if a[0] >= 50)
    return v[int(len(v) * SW_BASE_Q)]


def def_parts(rs, k=SW_K, min_poss=SW_MIN):
    agg = agg_def(rs); base = base_of(agg)
    out = {}
    for pid, a in agg.items():
        own, tot = pnum.get(pid), sum(v[0] for v in a.values())
        if not own or tot < min_poss:
            continue
        saved = {}
        for t in near(own):
            poss, act, exp = a.get(t, [0.0, 0.0, 0.0])
            saved[t] = (exp - act + k * base / 100) / (poss + k) * 100  # points saved per 100, pulled toward the baseline
        wt = min(saved, key=saved.get)
        out[pid] = {"def": saved[wt], "wt": wt, "saved": saved, "share": {t: a.get(t, [0])[0] / tot for t in range(1, 6)}}
    return out


# Offense: Versatility's guard-skill and big-skill idea, applied one spot each way.
# Playing down a spot needs the smaller spot's skills (assists, threes taken and made); playing up needs the bigger spot's (offensive boards, rim attempts, rim finishing).
O_GUARD, O_BIG = ["ast", "fg3a", "fg3p_adj"], ["orb", "rimfga", "rimfg_adj"]
zfill(O_GUARD + O_BIG, "o_")
for p in P:
    p["o_g"] = st.mean(p["o_" + k] for k in O_GUARD); p["o_b"] = st.mean(p["o_" + k] for k in O_BIG)
    p["pnum"] = pnum.get(p["id"])
gmean = {n: st.mean(p["o_g"] for p in P if p["pnum"] == n) for n in range(1, 6)}
bmean = {n: st.mean(p["o_b"] for p in P if p["pnum"] == n) for n in range(1, 6)}
for p in P:
    n = p["pnum"]; sides = {}
    if n:  # the smallest of his three spots needs guard skills, the biggest needs big skills, so a PG and an SG take the same test
        lo, hi = near(n)[0], near(n)[-1]
        sides[PNAME[lo]] = p["o_g"] - gmean[lo]  # guard skills compared with a typical player at the smallest spot
        sides[PNAME[hi]] = p["o_b"] - bmean[hi]  # big skills compared with a typical player at the biggest spot
    p["sw_off"] = min(sides.values()) if sides else None
    p["sw_oside"] = min(sides, key=sides.get) if sides else None
    p["sw_sides"] = {s: round(v, 2) for s, v in sides.items()}


def zs(vals):
    mu, sd = st.mean(vals.values()), st.pstdev(vals.values())
    return {k: (v - mu) / sd for k, v in vals.items()}


offv = {p["id"]: p["sw_off"] for p in P if p["sw_off"] is not None}


def zs_by_pos(vals):  # z-score among players who face the same three spots: PG with SG, SF alone, PF with C
    out = {}
    for f in (1, 2, 3):
        grp = {k: v for k, v in vals.items() if pnum.get(k) and first3(pnum[k]) == f}
        if len(grp) > 2:
            out.update(zs(grp))
    return out


def switch_raw(dp):  # plain average of the two ends, each scored against players at the same position
    zd, zo = zs_by_pos({k: v["def"] for k, v in dp.items()}), zs_by_pos({k: offv[k] for k in dp if k in offv})
    return {k: (zd[k] + zo[k]) / 2 for k in dp if k in zo and k in zd}


def corr(a, b):
    ks = [k for k in a if k in b]
    return st.correlation([a[k] for k in ks], [b[k] for k in ks]), len(ks)


# Stability check: score the first half of the games and the second half separately and see if players keep their scores.
# Only the defensive end changes between halves here; the offensive end uses season per-100 stats.
half = len(games) // 2
early = [r for _, gid in games[:half] for r in grow[gid]]
late = [r for _, gid in games[half:] for r in grow[gid]]
SPLIT_DATE = games[half][0]


def split_check(k):
    e, l = def_parts(early, k, SW_MIN / 2), def_parts(late, k, SW_MIN / 2)
    r_def, n = corr({p: v["def"] for p, v in e.items()}, {p: v["def"] for p, v in l.items()})
    return r_def, n


def fg_allowed(rs):  # benchmark: plain matchup FG% allowed, a defensive stat people already use
    a = {}
    for o, d, poss, pts, fga, fgm in rs:
        x = a.setdefault(d, [0, 0, 0.0]); x[0] += fga; x[1] += fgm; x[2] += poss
    return {d: x[1] / x[0] for d, x in a.items() if x[2] >= SW_MIN / 2 and x[0] >= 20}


print(f"\nSWITCH ±1: {len(games)} games, halves split at {SPLIT_DATE}, baseline {base_of(agg_def(mrows)):+.1f} pts/100")
checks = {}
for k in (100, 200, 300, 400, 600, 900):
    r, n = split_check(k)
    full = def_parts(mrows, k)
    edge = {e: st.mean(v["def"] for p, v in full.items() if (pnum[p] in (1, 5)) == e) for e in (True, False)}
    print(f"  K={k}: defense split-half r {r:.2f} (n {n}); mean defense PG and C {edge[True]:+.1f}, others {edge[False]:+.1f}")
    checks[k] = r
r_def, n_split = split_check(SW_K)
r_fg, n_fg = corr(fg_allowed(early), fg_allowed(late))
print(f"  chosen K={SW_K}: defense r={r_def:.2f} over {n_split}; matchup FG% allowed r={r_fg:.2f} over {n_fg}")

dparts = def_parts(mrows, SW_K)
raw = switch_raw(dparts)
for p in P:
    v = dparts.get(p["id"])
    if v is None or p["id"] not in raw:
        p["sw_def"] = p["sw_wt"] = p["switch"] = None; continue
    p["sw_def"], p["sw_wt"] = v["def"], PNAME[v["wt"]]
    p["sw_saved"] = {PNAME[t]: round(x, 1) for t, x in v["saved"].items()}
    p["sw_share"] = {PNAME[t]: round(v["share"][t] * 100) for t in range(1, 6)}
swr = sorted([p for p in P if p["id"] in raw], key=lambda p: -raw[p["id"]])
for i, p in enumerate(swr):
    p["switch"] = round(100 * (len(swr) - 1 - i) / (len(swr) - 1))
print("SWITCH top:", [(p["name"], p["pos"], p["switch"]) for p in swr[:12]])
print("SWITCH mean by position:", {n: round(st.mean(p["switch"] for p in swr if p["pnum"] == PNUM[n])) for n in ("PG", "SG", "SF", "PF", "C")})
zd_all = zs_by_pos({k: v["def"] for k, v in dparts.items()}); zo_all = zs_by_pos({k: offv[k] for k in dparts if k in offv})
for p in P:
    p["sw_zd"] = zd_all.get(p["id"]) if p["switch"] is not None else None
    p["sw_zo"] = zo_all.get(p["id"]) if p["switch"] is not None else None
print("defense vs offense end r:", round(corr(zd_all, zo_all)[0], 2), "; Switch vs DPM r:", round(st.correlation([raw[p["id"]] for p in swr], [p["dpm"] for p in swr]), 2))
SWITCH_META = {"k": SW_K, "split_date": SPLIT_DATE, "r_split": r_def, "n_split": n_split, "r_fg": r_fg, "games": len(games)}


# ---- printouts
row = lambda p: f"  {p['name']:24} {p['team']:4} {ft(p['height']):6}"
print("\nEFFECTIVE HEIGHT top/bottom")
for p in sorted(P, key=lambda p: -p["diff"])[:8]: print(row(p), f"plays like {ft(p['eff'])} {p['diff']:+.1f}")
for p in sorted(P, key=lambda p: p["diff"])[:5]: print(row(p), f"plays like {ft(p['eff'])} {p['diff']:+.1f}")
print("\nPOSITIONAL SIZE top")
for p in sorted(P, key=lambda p: -p["psize"])[:12]:
    print(row(p), f"wing {p['wing'] and ft(p['wing'])} ape {p['ape'] if p['ape'] is None else round(p['ape'],1)} size {p['size']:.1f} role {ft(p['role_h'])} psize {p['psize']:+.1f}")
print("\nSTOPPER top")
for p in ranked[:12]: print(row(p), f"stop {p['stop']}  stl {p['stl']:.1f} defl {p['defl']:.1f} ddpm {p['ddpm']:+.1f} oppUSG {p['opp_usg'] and round(p['opp_usg'],1)}")
print("\nrim D sanity (bigs should be positive):", [(p["name"], round(p["rimd"], 1)) for p in P if p["name"] in ("Victor Wembanyama", "Rudy Gobert", "Evan Mobley", "Trae Young", "Chet Holmgren")])
print("DPM top:", [(p["name"], p["dpm"]) for p in sorted(P, key=lambda p: -p["dpm"])[:6]])

KEEP = ["name", "team", "pos", "min", "gp", "height", "wing", "ape", "length", "weight", "bmi", "eff", "diff", "size", "role_h", "psize", "stop", "vers", "switch", "played", "sw_def", "sw_wt", "sw_off", "sw_zd", "sw_zo", "sw_oside", "sw_sides", "sw_share", "sw_saved",
        "blk", "orb", "drb", "rimfga", "rimfg", "rimd", "rim_att", "rim_def", "ast", "fg3a", "fg3p", "stl", "defl", "stops", "dpm", "ddpm", "opp_usg", "tall"]
def rnd(v): return round(v, 3) if isinstance(v, float) else v
out = sorted(P, key=lambda p: -p["diff"])
json.dump([{k: rnd(p.get(k)) for k in KEEP} for p in out], open(f"{D}/pagedata27.json", "w"), ensure_ascii=False)
json.dump({"r": r_tall, "r2": r2, "n": len(P), "ape_med": ape_med, "bmi_med": bmi_med, "max_len": max(p["length"] for p in P), "shrink": SHRINK_MIN, "switch": SWITCH_META, "thru": THRU}, open(f"{D}/meta27.json", "w"))
