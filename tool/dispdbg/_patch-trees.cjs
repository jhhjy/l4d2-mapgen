const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 60)); };

// 1) 树不再立即发射，先收集（等建筑/安全屋都放完再统一过滤）
rep(`      const scale = (0.85 + rng() * 0.35).toFixed(2);
      const s = Number(scale);
      // prop_static 的模型缩放只能用统一 scale 键（以整体缩放近似）
      doc.entity("prop_static", {
        model: mdl,
        origin: \`\${r2(x)} \${r2(y)} \${r2(H(x, y) + 4)}\`,
        angles: \`0 \${rot} 0\`,
        skin: "0",
      });
      stats.trees++;`,
`      // 城市尺度：树不要巨大化（官图行道树多在 0.4~0.7 倍）
      const s = Number((0.45 + rng() * 0.3).toFixed(2));
      treeSpecs.push({ mdl, x, y, z: H(x, y) + 4, rot, s });`);

// 2) 声明容器
rep("const collectedTrees = [];", "const collectedTrees = [];\nconst treeSpecs = [];      // 延迟发射：等建筑/安全屋都放完再统一剔穿模\nconst shelterSpots = [];   // 安全屋中心，树要避开");

// 3) 安全屋记录位置
rep("      stats.shelters = (stats.shelters || 0) + 1;", "      shelterSpots.push([sx, sy]);\n      stats.shelters = (stats.shelters || 0) + 1;");

// 4) 写文件前统一发射树（剔除压楼/压安全屋/出界的）
rep("  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——",
`  // —— 统一发射树木：此时建筑与安全屋都已就位，压到它们身上的一律不生成 ——
  {
    let skipped = 0;
    for (const tr of treeSpecs) {
      if (!inRect([tr.x, tr.y])) { skipped++; continue; }
      if (inBuilding(tr.x, tr.y, 48)) { skipped++; continue; }
      if (shelterSpots.some(([sx, sy]) => Math.hypot(tr.x - sx, tr.y - sy) < 260)) { skipped++; continue; }
      doc.entity("prop_static", {
        model: tr.mdl,
        origin: \`\${r2(tr.x)} \${r2(tr.y)} \${r2(tr.z)}\`,
        angles: \`0 \${tr.rot} 0\`,
        uniformscale: String(tr.s),
        skin: "0",
      });
      stats.trees++;
    }
    stats.treesSkippedClip = skipped;
  }

  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——`);

fs.writeFileSync(p, t);
console.log("patched:", n);
