import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const worldEnd = t.indexOf("// entity 0") >= 0 ? t.indexOf("// entity 0") : -1;
const blocks = [...t.matchAll(/entity\s*\r?\n\{([\s\S]*?)\r?\n\}/g)];
let inEntitySky = 0;
const kinds = {};
for (const b of blocks) {
  const c = (b[1].match(/toolsskybox/gi) || []).length;
  if (!c) continue;
  const cls = (b[1].match(/"classname"\s+"([^"]+)"/) || [])[1] || "?";
  kinds[cls] = (kinds[cls] || 0) + c;
  inEntitySky += c;
}
console.log("sky mats inside entity blocks:", inEntitySky, kinds);
console.log("total sky mats:", (t.match(/toolsskybox/gi) || []).length);
const worldSky = (t.match(/toolsskybox/gi) || []).length - inEntitySky;
console.log("world sky mats (approx):", worldSky);
