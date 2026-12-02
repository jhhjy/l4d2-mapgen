import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const blocks = [...t.matchAll(/entity\s*\r?\n\{([\s\S]*?)\r?\n\}/g)];
let detailSky = 0, detailCount = 0;
for (const b of blocks) {
  if (!/"classname" "func_detail"/.test(b[1])) continue;
  detailCount++;
  detailSky += (b[1].match(/toolsskybox/gi) || []).length;
}
console.log("func_detail entities", detailCount, "sky mats inside", detailSky);
console.log("sky mats total", (t.match(/toolsskybox/gi) || []).length);
