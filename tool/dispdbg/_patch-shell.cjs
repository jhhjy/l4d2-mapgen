const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
const old = `      // 保险壳：区域墙是阶梯状的，接缝处万一有缝就会 leaked；外面再套一层天空盒墙彻底封死
      doc.box(gx0 - t, gy0 - t, baseZ, gx1 + t, gy0, skyTop, m);
      doc.box(gx0 - t, gy1, baseZ, gx1 + t, gy1 + t, skyTop, m);
      doc.box(gx0 - t, gy0, baseZ, gx0, gy1, skyTop, m);
      doc.box(gx1, gy0, baseZ, gx1 + t, gy1, skyTop, m);`;
if (!t.includes(old)) { console.log("shell anchor missing"); process.exit(1); }
const neu = `      // 保险壳：区域墙是阶梯状的，接缝处万一有缝就会 leaked；外面再套一层天空盒墙彻底封死。
      // 按 ≤2048 分块，避免整面巨型墙引发 FindPortalSide 警告。
      {
        const TILE = 2048;
        for (let sx = gx0 - t; sx < gx1 + t; sx += TILE) {
          const x2 = Math.min(sx + TILE, gx1 + t);
          doc.box(sx, gy0 - t, baseZ, x2, gy0, skyTop, m);
          doc.box(sx, gy1, baseZ, x2, gy1 + t, skyTop, m);
        }
        for (let sy = gy0; sy < gy1; sy += TILE) {
          const y2 = Math.min(sy + TILE, gy1);
          doc.box(gx0 - t, sy, baseZ, gx0, y2, skyTop, m);
          doc.box(gx1, sy, baseZ, gx1 + t, y2, skyTop, m);
        }
      }`;
t = t.replace(old, neu);
fs.writeFileSync(p, t);
console.log("shell tiled");
