const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 70)); };

// 合成楼：地基抬到 footprint 内最高地形之上，室内地板绝对平整，地形不会戳穿地板
rep('      let gMin = H(bx, by);\n      for (const [qx, qy] of [[bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2]]) gMin = Math.min(gMin, H(qx, qy));\n      const gz = Math.floor(gMin) - 12;',
`      // 取 footprint 内最高/最低地形：地板必须高过最高点（否则地形戳穿地板=穿模），
      // 再用一块"地基"从最低点补到地板高度（否则楼会悬空）
      let gMin = H(bx, by), gMax = H(bx, by);
      for (const [qx, qy] of [[bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2], [bx, by]]) {
        const hh = H(qx, qy);
        gMin = Math.min(gMin, hh);
        gMax = Math.max(gMax, hh);
      }
      const floorTop = Math.ceil(gMax) + 4;
      const gz = floorTop;`);

// 地板与地基：用地基把 gMin-16 ~ floorTop 填实
rep('      doc.box(x0, y0, gz - 8, x1, y1, gz + 4, floorMats);',
`      doc.box(x0, y0, Math.floor(gMin) - 16, x1, y1, gz, floorMats);   // 地基+地板一体，顶面平整`);

fs.writeFileSync(p, t);
console.log("patched:", n);
