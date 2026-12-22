// Runs the page's own lineup finder on the data and fails if any lineup breaks the rules.
const fs = require("fs"), assert = require("assert");
const html = fs.readFileSync(process.argv[2], "utf8");
const DATA = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const seg = html.slice(html.indexOf("const stats = (k)"), html.indexOf("const TEAMS ="));
assert(seg.length > 500, "lineup code not found in the page");
eval(seg + `
const check = (lu, w) => {
  const f = lu.five;
  assert.equal(new Set(f.map((d) => d.name)).size, 5, "five different players");
  assert(f.some(isH) && f.some(isR) && f.filter(isS).length >= 3, "every role covered");
  assert(Math.abs(lu.score - (f.reduce((a, d) => a + 2 * pval(d, w), 0) + rimBonus(f))) < 1e-9, "score adds up");
};
const TEAMS = [...new Set(DATA.map((d) => d.team))].sort();
assert.equal(TEAMS.length, 30, "all 30 teams present");
for (const w of [0, 0.5, 1]) {
  const res = TEAMS.map((t) => ({ t, lu: bestLineups(DATA.filter((d) => d.team === t).sort((a, b) => b.min - a.min).slice(0, 10), w, 1)[0] }));
  const ok = res.filter((r) => r.lu).sort((a, b) => b.lu.score - a.lu.score);
  assert(ok.length > 0, "at least one team has a lineup");
  ok.forEach((r) => check(r.lu, w));
  if (w === 0.5) ok.forEach((r, i) => console.log(String(i + 1).padStart(2), r.t, r.lu.score.toFixed(1), "|", r.lu.five.map((d) => d.name).join(", ")));
  if (w === 0.5) console.log("no lineup:", res.filter((r) => !r.lu).map((r) => r.t).join(", "));
}
const dr = bestLineups(DATA.filter((d) => d.min >= 300).sort((a, b) => pval(b, 0.5) - pval(a, 0.5)).slice(0, 30), 0.5, 1)[0];
check(dr, 0.5);
console.log("dream", dr.score.toFixed(1), dr.five.map((d) => d.name).join(", "));
console.log("lineup checks passed");`);
