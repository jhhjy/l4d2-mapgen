const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let changed = 0;

// 1) 底板分块：避免一块覆盖整图的巨型笔刷（vbsp 会报 FindPortalSide）
const slabAnchor = `      doc.box(gx0, gy0, -320, gx1, gy1, -256, {
        top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW",
      });`;
if (t.includes(slabAnchor)) {
  t = t.replace(slabAnchor, `      // 底板分块（每块 ≤ 2048），避免整图一块巨型笔刷引发 FindPortalSide
      {
        const TILE = 2048;
        for (let sx = gx0; sx < gx1; sx += TILE) {
          for (let sy = gy0; sy < gy1; sy += TILE) {
            doc.box(sx, sy, -320, Math.min(sx + TILE, gx1), Math.min(sy + TILE, gy1), -256, {
              top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW",
            });
          }
        }
      }`);
  changed++;
}

// 2) 写出前做坐标范围检查：超出 ±16000 的笔刷/实体直接丢弃并告警
const writeAnchor = "  const vmfText = doc.toString();";
if (t.includes(writeAnchor) && !t.includes("validateExtents")) {
  t = t.replace(writeAnchor, `  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——
  const MAX_EXTENT = 16000;
  const validateExtents = (arr, label) => {
    let dropped = 0;
    for (let i = arr.length - 1; i >= 0; i--) {
      const nums = arr[i].match(/-?\\d+(?:\\.\\d+)?/g) || [];
      if (nums.some((n) => Math.abs(Number(n)) > MAX_EXTENT)) { arr.splice(i, 1); dropped++; }
    }
    if (dropped) log(\`⚠ \${label} 中有 \${dropped} 个超出 ±\${MAX_EXTENT} 世界范围，已丢弃（否则 vbsp 会失败）\`);
    return dropped;
  };
  const droppedSolids = validateExtents(doc.solids, "笔刷");
  const droppedEnts = validateExtents(doc.entities, "实体");
  if (droppedSolids || droppedEnts) stats.droppedOutOfRange = (droppedSolids || 0) + (droppedEnts || 0);

  const vmfText = doc.toString();`);
  changed++;
}

fs.writeFileSync(p, t);
console.log("patched:", changed);
