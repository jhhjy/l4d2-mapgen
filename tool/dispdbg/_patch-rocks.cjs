const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("岩石")) { console.log("already"); process.exit(0); }

const anchor = "  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——";
const block = `  // —— 岩石：散布在绿地/空地，避开路面、建筑、安全屋、水面 ——
  if (!opt.noRocks) {
    const rockModels = [
      "models/props_foliage/swamp_rock01.mdl",
      "models/props_foliage/swamp_rock01_grass.mdl",
      "models/props_foliage/swamp_rock02.mdl",
      "models/props_foliage/swamp_rock02_grass.mdl",
    ];
    const target = opt.rocks > 0 ? opt.rocks : Math.round(areaUnits / (u(12) * u(12)));
    let placed = 0, tries = 0;
    while (placed < target && tries < target * 12) {
      tries++;
      const x = RECT[0] + rng() * (RECT[2] - RECT[0]);
      const y = RECT[1] + rng() * (RECT[3] - RECT[1]);
      if (!inRect([x, y])) continue;
      if (inBuilding(x, y, 40)) continue;
      if (onRoad(x, y, 60)) continue;
      if (shelterSpots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < 260)) continue;
      if (!occFree(x, y, Math.max(20, u(1.2)))) continue;
      const mdl = rockModels[Math.floor(rng() * rockModels.length) % rockModels.length];
      const s = Number((0.7 + rng() * 1.2).toFixed(2));
      doc.entity("prop_static", {
        model: mdl,
        origin: \`\${r2(x)} \${r2(y)} \${r2(H(x, y) + 2)}\`,
        angles: \`0 \${(rng() * 360).toFixed(1)} 0\`,
        uniformscale: String(s),
        skin: "0",
      });
      occAdd(x, y, Math.max(20, u(1.2)));
      placed++;
    }
    stats.rocks = placed;
  }

`;
t = t.replace(anchor, block + anchor);
fs.writeFileSync(p, t);
console.log("rocks added");
