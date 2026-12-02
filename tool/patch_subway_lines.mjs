import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
let idx = lines.findIndex(l => l.includes("doc.box(gx0, gy0, -opt.groundThickness"));
if (idx < 0) throw new Error("ground box not found");
// 原块 3 行：doc.box(...) / top/side / });
const block = `    // 地面按地铁入口洞口切成四块
    const SUBX = Math.round((gx0 + gx1) / 2 + 900), SUBY = Math.round((gy0 + gy1) / 2);
    const SH = 320;
    const gm = { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };
    doc.box(gx0, gy0, -opt.groundThickness, SUBX - SH, gy1, 0, gm);
    doc.box(SUBX + SH, gy0, -opt.groundThickness, gx1, gy1, 0, gm);
    doc.box(SUBX - SH, gy0, -opt.groundThickness, SUBX + SH, SUBY - SH, 0, gm);
    doc.box(SUBX - SH, SUBY + SH, -opt.groundThickness, SUBX + SH, gy1, 0, gm);
    // 地下地铁站厅 + 楼梯
    {
      const zFloor = -768, zCeil = -192;
      const hall = { top: "concrete/concrete_floor_01", side: "concrete/cinderwall02", bottom: "concrete/concrete_floor_01" };
      doc.box(SUBX - 1400, SUBY - 900, zFloor - 32, SUBX + 1400, SUBY + 900, zFloor, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX - 1368, SUBY + 900, zCeil, hall);
      doc.box(SUBX + 1368, SUBY - 900, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX + 1400, SUBY - 868, zCeil, hall);
      doc.box(SUBX - 1400, SUBY + 868, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      doc.box(SUBX - 1400, SUBY - 900, zCeil, SUBX - SH, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX + SH, SUBY - 900, zCeil, SUBX + 1400, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY - 900, zCeil, SUBX + SH, SUBY - SH, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY + SH, zCeil, SUBX + SH, SUBY + 900, zCeil + 32, hall);
      for (let i = 0; i < 12; i++) {
        const zt = -i * 64;
        doc.box(SUBX - 160, SUBY - SH + i * 64, zt - 32, SUBX + 160, SUBY - SH + (i + 1) * 64, zt, hall);
      }
      for (let i = -1; i <= 1; i++) doc.entity("light", { origin: \`\${SUBX + i * 800} \${SUBY} \${zCeil - 64}\`, _light: "220 235 255 260", _distance: "1000", _lightHDR: "-1 -1 -1 1" });
      stats.subway = { x: SUBX, y: SUBY, floor: zFloor, entranceHalf: SH };
      log(\`地铁：站厅 \${SUBX},\${SUBY}，入口洞口 \${SH * 2}u\`);
    }`;
// 跳过原 3 行
let end = idx;
while (end < lines.length && !lines[end].includes("});")) end++;
lines.splice(idx, end - idx + 1, ...block.split("\n"));
writeFileSync(p, lines.join("\n"), "utf8");
console.log("subway inserted at", idx + 1);
