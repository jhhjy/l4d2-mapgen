import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "              stats.beams = (stats.beams || 0) + 1;";
if (!s.includes("核心筒壁")) {
  if (!s.includes(marker)) throw new Error("beams marker missing");
  const add = marker + `
              // 办公/商业核心筒壁：围住楼梯井三面，南侧留出入口
              if (zone === "office" || zone === "commercial") {
                const _cw = 24;
                doc.box(holeX0 - _cw, holeY0 - _cw, z + 16, holeX1 + _cw, holeY0, z + storyH, { top: "concrete/cinderwall02", side: "concrete/cinderwall02", bottom: "concrete/cinderwall02" });
                doc.box(holeX0 - _cw, holeY0, z + 16, holeX0, holeY1, z + storyH, { top: "concrete/cinderwall02", side: "concrete/cinderwall02", bottom: "concrete/cinderwall02" });
                doc.box(holeX1, holeY0, z + 16, holeX1 + _cw, holeY1, z + storyH, { top: "concrete/cinderwall02", side: "concrete/cinderwall02", bottom: "concrete/cinderwall02" });
                stats.coreWalls = (stats.coreWalls || 0) + 1;
              }`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("core walls added");
} else console.log("exists");
