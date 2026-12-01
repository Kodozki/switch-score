const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const DATA = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const seg = html.slice(html.indexOf("const stats = (k)"), html.indexOf("const TEAMS ="));
eval(seg + `
const TEAMS=[...new Set(DATA.map(d=>d.team))].sort();
const res=TEAMS.map(t=>({t,lu:bestLineups(DATA.filter(d=>d.team===t).sort((a,b)=>b.min-a.min).slice(0,10),0.5,1)[0]}));
const ok=res.filter(r=>r.lu).sort((a,b)=>b.lu.score-a.lu.score);
ok.forEach((r,i)=>{const f=r.lu.five; console.log(String(i+1).padStart(2), r.t, r.lu.score.toFixed(1), "size", f.reduce((a,d)=>a+d.psize,0).toFixed(1), "dpm", (f.reduce((a,d)=>a+d.dpm,0)/5).toFixed(1), "|", f.slice().sort((a,b)=>a.height-b.height).map(d=>d.name).join(", "))});
console.log("no lineup:", res.filter(r=>!r.lu).map(r=>r.t).join(", "));
const sp=DATA.filter(d=>d.min>=300).sort((a,b)=>(b.zs+b.zb)-(a.zs+a.zb)).slice(0,30);
const dr=bestLineups(sp,0.5,1)[0]; console.log("dream", dr.score.toFixed(1), dr.five.map(d=>d.name).join(", "));
const pr=bestLineups(sp.slice(),1,1); const sp2=DATA.filter(d=>d.min>=300).sort((a,b)=>b.zs-a.zs).slice(0,30); const ds=bestLineups(sp2,1,1)[0]; console.log("dream size-only", ds.five.map(d=>d.name).join(", "));`);
