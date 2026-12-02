import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = 'doc.box(lp0[0] - 32, lp0[1] - 3, bBase + 176, lp0[0] + 32, lp0[1] + 3, bBase + 208, { top: "coord2map/door_plate", side: "coord2map/door_plate", bottom: "coord2map/door_plate" });';
if (!old.includes("${")) {
  const neu = `const _dpi = String((stats.doorRecords.length) % 12 + 1).padStart(2, "0");
              const _dpm = \`coord2map/door_plate_\${_dpi}\`;
              doc.box(lp0[0] - 32, lp0[1] - 3, bBase + 176, lp0[0] + 32, lp0[1] + 3, bBase + 208, { top: _dpm, side: _dpm, bottom: _dpm });`;
  if (!s.includes(old)) throw new Error("fixed plate marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("dynamic plate materials");
} else console.log("exists");
