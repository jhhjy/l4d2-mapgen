import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
function entityBlocks(t) {
  const out = [];
  for (let i = 0; i < t.length; i++) {
    if (t.startsWith("entity", i) && /\s/.test(t[i + 6] || " ")) {
      const b = t.indexOf("{", i);
      if (b < 0) continue;
      let d = 0, e = b;
      for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
      out.push(t.slice(i, e + 1));
      i = e;
    }
  }
  return out;
}
function solidsOf(ent) {
  const out = [];
  let idx = 0;
  while ((idx = ent.indexOf("solid", idx)) >= 0) {
    const b = ent.indexOf("{", idx);
    if (b < 0) continue;
    let d = 0, e = b;
    for (; e < ent.length; e++) { if (ent[e] === "{") d++; else if (ent[e] === "}") { d--; if (d === 0) break; } }
    const s = ent.slice(b, e + 1);
    const pts = [...s.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
    if (pts.length) {
      const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
      out.push({ size: [Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), Math.max(...zs) - Math.min(...zs)].map((v) => Math.round(v)), mats: [...new Set([...s.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))] });
    }
    idx = e + 1;
  }
  return out;
}
const files = [];
for (const dir of ["reports/decompiled", "reports/diescraper/vmf"]) {
  for (const f of readdirSync(dir).filter((x) => x.endsWith(".vmf"))) files.push(join(dir, f));
}
const out = [];
for (const f of files) {
  const t = readFileSync(f, "utf8");
  for (const e of entityBlocks(t)) {
    if (!/"classname"\s+"func_elevator"/.test(e)) continue;
    const origin = (e.match(/"origin"\s+"([^"]+)"/) || [])[1] || "";
    const target = (e.match(/"targetname"\s+"([^"]+)"/) || [])[1] || "";
    out.push({ file: f, origin, target, solids: solidsOf(e) });
  }
}
// 材质里带 stair 的
const stairMats = new Set();
for (const f of files) {
  const t = readFileSync(f, "utf8");
  for (const m of t.matchAll(/"material"\s+"([^"]*stair[^"]*)"/gi)) stairMats.add(m[1]);
}
writeFileSync("reports/elevator-solids.json", JSON.stringify({ elevators: out, stairMats: [...stairMats] }, null, 2));
console.log(JSON.stringify({ elevatorCount: out.length, sample: out.slice(0, 5), stairMats: [...stairMats].slice(0, 20) }, null, 2));
