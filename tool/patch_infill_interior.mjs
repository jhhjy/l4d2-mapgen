import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (s.includes("infill_interior_v1")) { console.log("exists"); process.exit(0); }
const marker = '          doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${_x0 + 52} ${_y0 + 80} ${_g + 60}`, angles: "0 90 0", skin: "0" });';
const body = readFileSync("tool/patch_infill_body.txt", "utf8");
if (!s.includes(marker)) throw new Error("marker not found");
s = s.replace(marker, marker + "\n" + body);
writeFileSync(p, s, "utf8");
console.log("infill interiors added");
