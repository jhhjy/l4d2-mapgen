const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

const old = `          const probe = [
            { inside: inRegion([xm, y - 1]), box: [x, y - t, x + CELL, y] },
            { inside: inRegion([xm, y + CELL + 1]), box: [x, y + CELL, x + CELL, y + CELL + t] },
            { inside: inRegion([x - 1, ym]), box: [x - t, y, x, y + CELL] },
            { inside: inRegion([x + CELL + 1, ym]), box: [x + CELL, y, x + CELL + t, y + CELL] },
          ];`;

const neu = `          // 每段向两侧多扩 1~16 units 与邻居重叠，避免出现"一根根柱子"的视觉缝隙
          const ov = 16;
          const probe = [
            { inside: inRegion([xm, y - 1]), box: [x - ov, y - t, x + CELL + ov, y + 1] },
            { inside: inRegion([xm, y + CELL + 1]), box: [x - ov, y + CELL - 1, x + CELL + ov, y + CELL + t] },
            { inside: inRegion([x - 1, ym]), box: [x - t, y - ov, x + 1, y + CELL + ov] },
            { inside: inRegion([x + CELL + 1, ym]), box: [x + CELL - 1, y - ov, x + CELL + t, y + CELL + ov] },
          ];`;

if (!t.includes(old)) { console.log("probe anchor missing"); process.exit(1); }
t = t.replace(old, neu);

// 墙厚 32 → 64（更实体，缝更少）
t = t.replace("    const t = 32, baseZ = terrainBottom;", "    const t = 64, baseZ = terrainBottom;");

fs.writeFileSync(p, t);
console.log("walls thickened & overlapped");
