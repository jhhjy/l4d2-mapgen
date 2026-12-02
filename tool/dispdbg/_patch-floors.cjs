const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("多层：按 192 层高")) { console.log("already"); process.exit(0); }

const start = t.indexOf("        // 夹层高度：底下必须留 ≥120 units 净空");
const endMark = "        stats.mezzanines = (stats.mezzanines || 0) + 1;";
const end = t.indexOf(endMark);
if (start < 0 || end < 0) { console.log("anchor missing"); process.exit(1); }
const endLine = t.indexOf("\n", end) + 1;

const block = `        // —— 多层：按 192 层高向上叠楼板，层间用楼梯井连通（规格：层高192 / 梯宽128 / 每级16高32深）——
        const innerMats = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
        const stairMats = { top: "coord2map/sidewalk_tile", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
        const storyH = 192;
        const storyN = Math.max(1, Math.min(4, Math.floor((totalH - gh - 48) / storyH)));
        // 每层楼板（逐层内收一点，形成退台），并在第一角留 192×192 楼梯井
        for (let f = 1; f <= storyN; f++) {
          const z = bBase + gh + (f - 1) * storyH;
          if (z + 16 > bBase + totalH - 32) break;
          const slab = inner.map(([px, py]) => [cx2 + (px - cx2) * (1 - f * 0.04), cy2 + (py - cy2) * (1 - f * 0.04)]);
          // 楼板避开楼梯井：用两块矩形拼（横条 + 竖条）
          const xs = slab.map((q) => q[0]), ys = slab.map((q) => q[1]);
          const sx0 = Math.min(...xs), sx1 = Math.max(...xs), sy0 = Math.min(...ys), sy1 = Math.max(...ys);
          const holeX0 = sx0, holeX1 = Math.min(sx0 + 192, sx1 - 32);
          const holeY0 = sy0, holeY1 = Math.min(sy0 + 192, sy1 - 32);
          if (holeX1 > holeX0 + 32 && holeY1 > holeY0 + 32) {
            doc.box(sx0, holeY1, z, sx1, sy1, z + 16, innerMats);          // 后条
            doc.box(holeX1, sy0, z, sx1, holeY1, z + 16, innerMats);        // 侧条
            doc.box(sx0, sy0, z, holeX1, holeY1, z + 16, { top: "TOOLS/TOOLSNODRAW", side: innerMats.side, bottom: "TOOLS/TOOLSNODRAW" } && innerMats);
          } else if (sx1 > sx0 + 32 && sy1 > sy0 + 32) {
            doc.box(sx0, sy0, z, sx1, sy1, z + 16, innerMats);
          }
          stats.floors = (stats.floors || 0) + 1;
          // 层间楼梯：12 级 × 16 高，沿 y 方向，宽 128，贴着楼梯井边
          const steps = 12, rise = storyH / steps, run = 32;
          for (let s = 0; s < steps; s++) {
            const zz = z + s * rise;
            const y0 = holeY0 + (s * run) % Math.max(run, holeY1 - holeY0 - run);
            doc.box(holeX0, Math.min(y0, y0 + run), zz, holeX0 + 128, Math.min(y0, y0 + run) + run, zz + rise, stairMats);
          }
          stats.stairs = (stats.stairs || 0) + 1;
          // 每层 1 盏灯
          doc.entity("light", {
            origin: \`\${r2(cx2)} \${r2(cy2)} \${r2(z + storyH - 48)}\`,
            _light: "255 240 210 220", _distance: "420", _lightHDR: "-1 -1 -1 1",
          });
        }
`;
t = t.slice(0, start) + block + t.slice(endLine);
fs.writeFileSync(p, t);
console.log("multi-floor + stairs inserted");
