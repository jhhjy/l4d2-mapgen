import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const i = t.indexOf('"classname" "func_simpleladder"');
const pts = [...t.slice(i, i + 4000).matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].slice(0, 20).map((m) => [+m[1], +m[2], +m[3]]);
const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
console.log("ladder bbox", [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v)));
