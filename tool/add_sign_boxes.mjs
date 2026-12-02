import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "      stats.subway =";
if (!s.includes("coord2map/station_sign")) {
  const add = `      // 站名/线路图标识（贴站厅北墙）
      doc.box(SUBX - 256, SUBY + 840, -520, SUBX + 256, SUBY + 852, -320, { top: "coord2map/station_sign", side: "coord2map/station_sign", bottom: "coord2map/station_sign" });
`;
  s = s.replace(marker, add + marker);
  writeFileSync(p, s, "utf8");
  console.log("sign boxes added");
} else console.log("exists");
