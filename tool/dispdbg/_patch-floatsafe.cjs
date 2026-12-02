const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;

// 1) 安全屋：取footprint内最低地形，保证不悬空（含门口台阶）
const shedOld = `    const shed = (sx, sy) => {
      const half = 200, th = SPEC.wallThickness, hgt = SPEC.safeRoom.h, doorW = SPEC.doorWidth;
      const z0 = H(sx, sy) - 8, z1 = z0 + hgt;`;
if (t.includes(shedOld)) {
  t = t.replace(shedOld, `    // 在 footprint 内采样，取最低地形高度 —— 安全屋绝不悬空/半截埋地
    const groundMin = (cx0, cy0, hx, hy) => {
      let m = H(cx0, cy0);
      for (const dx of [-hx, 0, hx]) for (const dy of [-hy, 0, hy]) m = Math.min(m, H(cx0 + dx, cy0 + dy));
      return m;
    };
    const shed = (sx, sy) => {
      const half = 200, th = SPEC.wallThickness, hgt = SPEC.safeRoom.h, doorW = SPEC.doorWidth;
      const baseH = groundMin(sx, sy, half, half);
      const z0 = Math.floor(baseH) - 16, z1 = z0 + hgt;`);
  n++;
}

// 2) 安全屋加地板（室内平整，且把地形起伏盖住）
const floorAnchor = `      doc.box(sx - half, sy - half, z0 - 16, sx + half, sy + half, z0 + 2, m);`;
if (t.includes(floorAnchor)) {
  t = t.replace(floorAnchor, `      doc.box(sx - half, sy - half, z0 - 24, sx + half, sy + half, z0 + 4, m);   // 地板：垫到室内平整`);
  n++;
}

// 3) 合成建筑：同样用最低地形，避免楼悬空
const houseOld = `      const x0 = r2(bx - w / 2), x1 = r2(bx + w / 2), y0 = r2(by - d / 2), y1 = r2(by + d / 2);
      const hgt = 208 + Math.round(rng() * 3) * 32;`;
if (t.includes(houseOld)) {
  t = t.replace(houseOld, `      const x0 = r2(bx - w / 2), x1 = r2(bx + w / 2), y0 = r2(by - d / 2), y1 = r2(by + d / 2);
      // 取四角+中心的最低地形，楼基不悬空
      let gMin = H(bx, by);
      for (const [qx, qy] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) gMin = Math.min(gMin, H(qx, qy));
      const zBase = Math.floor(gMin) - 12;
      const hgt = 208 + Math.round(rng() * 3) * 32;`);
  n++;
}

fs.writeFileSync(p, t);
console.log("patched:", n);
