import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const lines = t.split(/\r?\n/);
const out = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "entity") continue;
  let d = 0, k = i; const body = [];
  for (; k < lines.length; k++) {
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    body.push(lines[k]);
    if (k > i && d <= 0) break;
  }
  i = k;
  const txt = body.join("\n");
  if (!/classname"\s+"func_elevator/.test(txt)) continue;
  const pts = [...txt.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const origin = (txt.match(/"origin"\s+"([^"]+)"/) || [])[1];
  const top = (txt.match(/"top"\s+"([^"]+)"/) || [])[1];
  const bottom = (txt.match(/"bottom"\s+"([^"]+)"/) || [])[1];
  out.push({ origin, top, bottom, bbox: [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v)) });
}
console.log(JSON.stringify(out.slice(0, 5), null, 2));
console.log("count", out.length);
