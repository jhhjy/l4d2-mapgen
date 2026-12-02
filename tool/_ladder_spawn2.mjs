import { readFileSync, writeFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const i = t.indexOf('"classname" "func_ladder"');
const pts = [...t.slice(i, i + 6000).matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].slice(0, 30).map((m) => [+m[1], +m[2], +m[3]]);
const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
const x = (Math.min(...xs) + Math.max(...xs)) / 2, y = (Math.min(...ys) + Math.max(...ys)) / 2, z = Math.min(...zs) + 80;
console.log("ladder", Math.round(x), Math.round(y), Math.round(z));
let out = t;
const marker = '"classname" "info_player_start"';
let idx = 0;
while ((idx = out.indexOf(marker, idx)) >= 0) {
  const j = out.indexOf('"origin"', idx);
  const k = out.indexOf("\n", j);
  const line = out.slice(j, k).replace(/"origin"\s+"[^"]+"/, `"origin" "${Math.round(x)} ${Math.round(y)} ${Math.round(z)}"`);
  out = out.slice(0, j) + line + out.slice(k);
  idx = k;
}
writeFileSync("maps/ladder_test.vmf", out);
