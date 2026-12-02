const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("女儿墙")) { console.log("already"); process.exit(0); }

const anchor = `    // 屋顶 + 女儿墙
    doc.prism(usePoly, bodyTop, z1, { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" });`;

const block = `    // 屋顶 + 女儿墙（沿 polygon 每边砌 64 高的矮墙，顶部可站人）
    doc.prism(usePoly, bodyTop, z1, { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" });
    {
      const parapet = { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" };
      const nP = usePoly.length;
      for (let i = 0; i < nP; i++) {
        const A = usePoly[i], B = usePoly[(i + 1) % nP];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const L = Math.hypot(ex, ey);
        if (L < 32) continue;
        const ux = ex / L, uy = ey / L;
        const nx = -uy, ny = ux, th = 16;
        const q = [A, B, [B[0] + nx * th, B[1] + ny * th], [A[0] + nx * th, A[1] + ny * th]];
        doc.prism(q, bodyTop, bodyTop + 64, parapet);
      }
      // 天台出口盖：楼梯井正上方盖一块，防止从天上掉下去
      const cxT = usePoly.reduce((s2, q) => s2 + q[0], 0) / nP;
      const cyT = usePoly.reduce((s2, q) => s2 + q[1], 0) / nP;
      doc.box(cxT - 96, cyT - 96, bodyTop + 64, cxT + 96, cyT + 96, bodyTop + 96, parapet);
    }`;

if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }
t = t.replace(anchor, block);
fs.writeFileSync(p, t);
console.log("roof parapet + hatch added");
