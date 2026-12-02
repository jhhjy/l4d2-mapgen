// 扫描 VMF 里 **brush 实体**（func_detail/func_brush 等）的包围盒，补 vmf_bbox 的盲区
// 用法：node tool\ent_bbox.mjs <vmf> --around x,y [--radius R] [--zmin Z] [--zmax Z]
import fs from "node:fs";

const args = process.argv.slice(2);
const file = args[0];
const get = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const around = get("--around", null);
const radius = Number(get("--radius", "200"));
const zmin = Number(get("--zmin", "-99999"));
const zmax = Number(get("--zmax", "99999"));
const [ax, ay] = around ? around.split(",").map(Number) : [0, 0];

const text = fs.readFileSync(file, "utf8").replace(/\r/g, "");
const lines = text.split("\n");

// 按行级花括号切实体块（VMF 的 solid 里有 side 子块，但层数固定，可安全计数）
const ents = [];
let depth = 0, cur = null;
for (const line of lines) {
  const t = line.trim();
  if (!cur && t === "{" && depth === 0) { cur = { lines: [], depth: 1 }; continue; }
  if (cur) {
    cur.lines.push(line);
    depth += (line.match(/{/g) || []).length;
    depth -= (line.match(/}/g) || []).length;
    if (depth === 0) { ents.push(cur); cur = null; }
  }
}

const P = /\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g;
function bboxOf(block) {
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
  let n = 0;
  for (const ln of block) {
    if (!ln.includes("plane")) continue;
    let m;
    P.lastIndex = 0;
    while ((m = P.exec(ln))) {
      const [x, y, z] = [+m[1], +m[2], +m[3]];
      x0 = Math.min(x0, x); x1 = Math.max(x1, x);
      y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      z0 = Math.min(z0, z); z1 = Math.max(z1, z);
      n++;
    }
  }
  return n ? [x0, y0, z0, x1, y1, z1, n] : null;
}

let hits = 0;
for (const e of ents) {
  const joined = e.lines.join("\n");
  const cls = (joined.match(/"classname"\s+"([^"]+)"/) || [])[1];
  if (!cls) continue; // solid / hidden / 子块，跳过
  if (cls === "worldspawn") continue;
  const tn = (e.lines.join("\n").match(/"targetname"\s+"([^"]+)"/) || [])[1] || "";
  const md = (e.lines.join("\n").match(/"model"\s+"([^"]+)"/) || [])[1] || "";
  const bb = bboxOf(e.lines);
  if (!bb) continue;
  const [x0, y0, z0, x1, y1, z1] = bb;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  if (around) {
    if (Math.hypot(cx - ax, cy - ay) > radius) continue;
  }
  if (z1 < zmin || z0 > zmax) continue;
  hits++;
  console.log(`${cls}${tn ? " [" + tn + "]" : ""}${md ? " model=" + md : ""}  bbox=(${x0.toFixed(0)},${y0.toFixed(0)},${z0.toFixed(0)})~(${x1.toFixed(0)},${y1.toFixed(0)},${z1.toFixed(0)})  size=${(x1 - x0).toFixed(0)}x${(y1 - y0).toFixed(0)}x${(z1 - z0).toFixed(0)}`);
}
console.log(`\n# brush 实体命中 ${hits} 个（实体总数 ${ents.length}）`);
