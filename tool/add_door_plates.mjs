import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = 'stats.doorRecords.push({ kind: "entry", ox: lp0[0], oy: lp0[1], width: doorW, hinge: "lp0", spawnflags: 8192 });';
if (!s.includes("coord2map/door_plate")) {
  if (!s.includes(marker)) throw new Error("entry door marker missing");
  const add = marker + `
              doc.box(lp0[0] - 32, lp0[1] - 3, bBase + 176, lp0[0] + 32, lp0[1] + 3, bBase + 208, { top: "coord2map/door_plate", side: "coord2map/door_plate", bottom: "coord2map/door_plate" });`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("entry door plates added");
} else console.log("exists");
