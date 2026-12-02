import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
let out = [];
for (let i = 0; i < lines.length; i++) {
  const l = lines[i];
  if (l.includes("const _gp = ROOM_SETS")) {
    out.push("          stats.groundFurniture = (stats.groundFurniture || 0) + furnishTheme(doc, innerFurn, bBase + 2, roomThemeFor(b.tags, levelsAt), rng);");
    while (i < lines.length && !lines[i].includes("stats.groundFurniture")) i++;
    continue;
  }
  if (l.includes("const _fp = ROOM_SETS")) {
    out.push("            stats.floorFurniture = (stats.floorFurniture || 0) + furnishTheme(doc, innerFurn, z + 16, roomThemeFor(b.tags, levelsAt + 1), rng);");
    while (i < lines.length && !lines[i].includes("stats.floorFurniture")) i++;
    continue;
  }
  out.push(l);
}
writeFileSync(p, out.join("\n"), "utf8");
console.log("replaced furniture blocks");
