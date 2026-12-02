import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = 'const facadeAlt = (Math.floor((bcx + bcy) / 500) % 2 === 0) ? opt.materialBuildingAlt : opt.materialBuilding;';
const neu = 'const facadeAlt = zone === "commercial" ? "coord2map/window_glass" : zone === "office" ? "coord2map/shopfront" : zone === "industrial" ? "metal/metalwall001a" : (Math.floor((bcx + bcy) / 500) % 2 === 0) ? opt.materialBuildingAlt : opt.materialBuilding;';
if (!s.includes('zone === "commercial" ? "coord2map/window_glass"')) {
  if (!s.includes(old)) throw new Error("facade marker missing");
  s = s.replace(old, neu);
}
writeFileSync(p, s, "utf8");
console.log("patched zone facade");
