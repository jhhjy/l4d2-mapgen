const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("窗洞贴片")) { console.log("already"); process.exit(0); }

const anchor = `          stats.floors = (stats.floors || 0) + 1;`;
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }

const block = anchor + `
          // 窗洞贴片：每层在两条对边上各开一扇 64×96 的窗（窗台高 96），用玻璃材质表现
          {
            const winMats = { top: opt.materialWindow, side: opt.materialWindow, bottom: "TOOLS/TOOLSNODRAW" };
            const midY = (holeY1 + sy1) / 2;
            const winZ0 = z + 96, winZ1 = winZ0 + 96;
            doc.box(sx0, midY - 32, winZ0, sx0 + 8, midY + 32, winZ1, winMats);
            doc.box(sx1 - 8, midY - 32, winZ0, sx1, midY + 32, winZ1, winMats);
            stats.windows = (stats.windows || 0) + 2;
          }`;

t = t.replace(anchor, block);
fs.writeFileSync(p, t);
console.log("floor windows added");
