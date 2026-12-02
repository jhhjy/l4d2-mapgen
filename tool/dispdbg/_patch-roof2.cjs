const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("天台出口盖")) { console.log("already"); process.exit(0); }

const anchor = '    doc.prism(usePoly, bodyTop, z1, { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" });';
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }

const block = anchor + `
    {
      // 女儿墙：沿每条边向内砌 16 厚、64 高的矮墙，天台可站人且不会掉下去
      const parapet = { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" };
      const nP = usePoly.length;
      for (let i = 0; i < nP; i++) {
        const A = usePoly[i], B = usePoly[(i + 1) % nP];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const L = Math.hypot(ex, ey);
        if (L < 32) continue;
        const ux = ex / L, uy = ey / L;
        const nx = -uy, ny = ux, th = 16;
        doc.prism([A, B, [B[0] + nx * th, B[1] + ny * th], [A[0] + nx * th, A[1] + ny * th]], bodyTop, bodyTop + 64, parapet);
      }
      // 天台出口盖：楼梯井上方盖一块，避免从天上掉进楼里
      const cxT = usePoly.reduce((s2, q) => s2 + q[0], 0) / nP;
      const cyT = usePoly.reduce((s2, q) => s2 + q[1], 0) / nP;
      doc.box(cxT - 96, cyT - 96, bodyTop + 64, cxT + 96, cyT + 96, bodyTop + 96, parapet);
    }`;

t = t.replace(anchor, block);
fs.writeFileSync(p, t);
console.log("roof parapet + hatch added");
