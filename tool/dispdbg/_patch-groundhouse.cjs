const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } };

// 合成楼：按地形最低点落基（原来用绝对 z=0，坡地上会悬空/埋半截）
rep(`      const hgt = 208 + Math.round(rng() * 3) * 32;
      const t = 16, doorW = 128, doorH = 152;`,
`      // 楼基取四角最低地形，绝不悬空
      let gMin = H(bx, by);
      for (const [qx, qy] of [[bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2]]) gMin = Math.min(gMin, H(qx, qy));
      const gz = Math.floor(gMin) - 12;
      const hgt = 208 + Math.round(rng() * 3) * 32;
      const t = 16, doorW = 128, doorH = 152;`);

rep(`      doc.box(x0, y0, -16, x1, y1, 0, floorMats);`, `      doc.box(x0, y0, gz - 8, x1, y1, gz + 4, floorMats);`);
rep(`      doc.box(x0, y0, hgt, x1, y1, hgt + 16, wallMats);`, `      doc.box(x0, y0, gz + hgt, x1, y1, gz + hgt + 16, wallMats);`);
rep(`      wall(x0, y1 - t, x1, y1, 0, hgt);`, `      wall(x0, y1 - t, x1, y1, gz, gz + hgt);`);
rep(`      wall(x0, y0, x1, y0 + t, 0, hgt);`, `      wall(x0, y0, x1, y0 + t, gz, gz + hgt);`);
rep(`      wall(x0, y0, x0 + t, y1, 0, hgt);`, `      wall(x0, y0, x0 + t, y1, gz, gz + hgt);`);
rep(`      wall(x1 - t, y0, x1, y1, 0, hgt);`, `      wall(x1 - t, y0, x1, y1, gz, gz + hgt);`);
rep(`        wall(wx, y0, wx + t, cy0 - doorW / 2, 0, hgt);`, `        wall(wx, y0, wx + t, cy0 - doorW / 2, gz, gz + hgt);`);
rep(`        wall(wx, cy0 + doorW / 2, wx + t, y1, 0, hgt);`, `        wall(wx, cy0 + doorW / 2, wx + t, y1, gz, gz + hgt);`);
rep(`        doc.box(wx, cy0 - doorW / 2, doorH, wx + t, cy0 + doorW / 2, hgt, wallMats);`, `        doc.box(wx, cy0 - doorW / 2, gz + doorH, wx + t, cy0 + doorW / 2, gz + hgt, wallMats);`);
rep(`        wall(x0, wy, cx0 - doorW / 2, wy + t, 0, hgt);`, `        wall(x0, wy, cx0 - doorW / 2, wy + t, gz, gz + hgt);`);
rep(`        wall(cx0 + doorW / 2, wy, x1, wy + t, 0, hgt);`, `        wall(cx0 + doorW / 2, wy, x1, wy + t, gz, gz + hgt);`);
rep(`        doc.box(cx0 - doorW / 2, wy, doorH, cx0 + doorW / 2, wy + t, hgt, wallMats);`, `        doc.box(cx0 - doorW / 2, wy, gz + doorH, cx0 + doorW / 2, wy + t, gz + hgt, wallMats);`);
rep(`      if (w > d) wall(cx0 - 8, y0 + t, cx0 + 8, cy0 - 64, 0, hgt - 12), wall(cx0 - 8, cy0 + 64, cx0 + 8, y1 - t, 0, hgt - 12);`, `      if (w > d) wall(cx0 - 8, y0 + t, cx0 + 8, cy0 - 64, gz, gz + hgt - 12), wall(cx0 - 8, cy0 + 64, cx0 + 8, y1 - t, gz, gz + hgt - 12);`);
rep(`      else wall(x0 + t, cy0 - 8, cx0 - 64, cy0 + 8, 0, hgt - 12), wall(cx0 + 64, cy0 - 8, x1 - t, cy0 + 8, 0, hgt - 12);`, `      else wall(x0 + t, cy0 - 8, cx0 - 64, cy0 + 8, gz, gz + hgt - 12), wall(cx0 + 64, cy0 - 8, x1 - t, cy0 + 8, gz, gz + hgt - 12);`);
rep(`        origin: \`\${r2(cx0)} \${r2(cy0)} \${r2(hgt - 32)}\`,`, `        origin: \`\${r2(cx0)} \${r2(cy0)} \${r2(gz + hgt - 32)}\`,`);

fs.writeFileSync(p, t);
console.log("synthHouse grounded, replacements:", n);
