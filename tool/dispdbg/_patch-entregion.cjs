const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("实体落在区域外")) { console.log("already"); process.exit(0); }

const anchor = "  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——";
const block = `  // —— 点实体必须落在可玩区域内，否则会漏出去（"Entity light ... leaked"）——
  {
    let dropped = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const m = doc.entities[i].match(/"origin"\\s+"(-?[\\d.]+) (-?[\\d.]+) (-?[\\d.]+)"/);
      if (!m) continue;
      const ex = Number(m[1]), ey = Number(m[2]);
      if (!inRegion([ex, ey])) { doc.entities.splice(i, 1); dropped++; }
    }
    if (dropped) log(\`⚠ 有 \${dropped} 个点实体落在区域外，已移除（否则会泄漏）\`);
  }

`;
t = t.replace(anchor, block + anchor);
fs.writeFileSync(p, t);
console.log("entity-in-region check added");
