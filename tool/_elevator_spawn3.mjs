import { readFileSync, writeFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const i = t.indexOf('"classname" "func_elevator"');
const pts = [...t.slice(i, i + 9000).matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].slice(0, 40).map((m) => [+m[1], +m[2], +m[3]]);
const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
const x = Math.round((Math.min(...xs) + Math.max(...xs)) / 2), y = Math.round((Math.min(...ys) + Math.max(...ys)) / 2), z = Math.round(Math.min(...zs) + 50);
console.log("elev", x, y, z);
let out = t, idx = 0;
const marker = '"classname" "info_player_start"';
while ((idx = out.indexOf(marker, idx)) >= 0) {
  const j = out.indexOf('"origin"', idx);
  const k = out.indexOf("\n", j);
  const line = out.slice(j, k).replace(/"origin"\s+"[^"]+"/, `"origin" "${x} ${y} ${z}"`);
  out = out.slice(0, j) + line + out.slice(k);
  idx = k;
}
writeFileSync("maps/elevator_test.vmf", out);
