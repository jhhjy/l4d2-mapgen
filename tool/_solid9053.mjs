import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const idx = t.indexOf('"id" "9053"');
console.log("found at", idx);
if (idx >= 0) {
  const start = t.lastIndexOf("solid", idx);
  const brace = t.indexOf("{", start);
  let d = 0, e = brace;
  for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
  const s = t.slice(start, e + 1);
  console.log(s.slice(0, 1200));
  const pts = [...s.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  console.log("bbox", [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)]);
  console.log("mats", [...new Set([...s.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))]);
}

