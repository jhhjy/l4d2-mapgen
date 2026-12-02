import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "          stats.floors = (stats.floors || 0) + 1;";
if (!s.includes("结构柱网")) {
  const add = marker + `
          // 结构柱网：按 256u 网格在楼内布置 32×32 混凝土柱
          {
            const _xs = inner.map(q => q[0]), _ys = inner.map(q => q[1]);
            const _x0 = Math.min(..._xs) + 96, _x1 = Math.max(..._xs) - 96;
            const _y0 = Math.min(..._ys) + 96, _y1 = Math.max(..._ys) - 96;
            for (let _cx = _x0; _cx <= _x1; _cx += 256) {
              for (let _cy = _y0; _cy <= _y1; _cy += 256) {
                if (!_inPoly([_cx, _cy], inner)) continue;
                if (_cx > holeX0 - 32 && _cx < holeX1 + 32 && _cy > holeY0 - 32 && _cy < holeY1 + 32) continue;
                doc.box(_cx - 16, _cy - 16, z + 16, _cx + 16, _cy + 16, z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/cinderwall02", bottom: "concrete/concrete_floor_01" });
                stats.columns = (stats.columns || 0) + 1;
              }
            }
          }`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("added structural columns");
} else console.log("columns exist");
