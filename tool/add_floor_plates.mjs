import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "          stats.floors = (stats.floors || 0) + 1;";
if (!s.includes("楼层牌")) {
  const add = marker + `
          // 楼层牌：楼梯井边显示当前层
          {
            const _fi = Math.min(12, (f - 1) * 4 + 1);
            const _fm = \`coord2map/door_plate_\${String(_fi).padStart(2, "0")}\`;
            doc.box(holeX0 - 64, holeY0 - 8, z + 64, holeX0 - 32, holeY0 + 8, z + 128, { top: _fm, side: _fm, bottom: _fm });
          }`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("floor plates added");
} else console.log("exists");
