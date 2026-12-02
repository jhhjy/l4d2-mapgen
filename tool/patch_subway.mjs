import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = `    doc.box(gx0, gy0, -opt.groundThickness, gx1, gy1, 0, {
      top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW",
    });`;
if (!s.includes("地铁站厅")) {
  const neu = `    // 地面留出地铁入口洞口，其余铺满
    const SUBX = Math.round((gx0 + gx1) / 2 + 900), SUBY = Math.round((gy0 + gy1) / 2);
    const SH = 320;                 // 入口洞口半宽
    const gm = { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };
    doc.box(gx0, gy0, -opt.groundThickness, SUBX - SH, gy1, 0, gm);
    doc.box(SUBX + SH, gy0, -opt.groundThickness, gx1, gy1, 0, gm);
    doc.box(SUBX - SH, gy0, -opt.groundThickness, SUBX + SH, SUBY - SH, 0, gm);
    doc.box(SUBX - SH, SUBY + SH, -opt.groundThickness, SUBX + SH, gy1, 0, gm);

    // 地下地铁：站厅 + 站台 + 下行楼梯（入口洞口直通）
    {
      const zFloor = -768, zCeil = -192;
      const hall = { top: "concrete/concrete_floor_01", side: "concrete/cinderwall02", bottom: "concrete/concrete_floor_01" };
      // 站厅地板
      doc.box(SUBX - 1400, SUBY - 900, zFloor - 32, SUBX + 1400, SUBY + 900, zFloor, hall);
      // 四周墙
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX - 1368, SUBY + 900, zCeil, hall);
      doc.box(SUBX + 1368, SUBY - 900, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX + 1400, SUBY - 868, zCeil, hall);
      doc.box(SUBX - 1400, SUBY + 868, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      // 天花板，只在入口洞位置留空
      doc.box(SUBX - 1400, SUBY - 900, zCeil, SUBX - SH, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX + SH, SUBY - 900, zCeil, SUBX + 1400, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY - 900, zCeil, SUBX + SH, SUBY - SH, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY + SH, zCeil, SUBX + SH, SUBY + 900, zCeil + 32, hall);
      // 楼梯：从洞口 0 下到站厅 -768，每级 64 深
      for (let i = 0; i < 12; i++) {
        const zt = -i * 64;
        doc.box(SUBX - 160, SUBY - SH + i * 64, zt - 32, SUBX + 160, SUBY - SH + (i + 1) * 64, zt, hall);
      }
      // 站台边缘与轨道坑
      doc.box(SUBX - 1200, SUBY - 600, zFloor - 96, SUBX + 1200, SUBY - 480, zFloor - 64, hall);
      doc.box(SUBX - 1400, SUBY + 500, zFloor - 96, SUBX + 1400, SUBY + 900, zFloor - 64, hall);
      // 站厅灯
      for (let i = -1; i <= 1; i++) doc.entity("light", { origin: \`\${SUBX + i * 800} \${SUBY} \${zCeil - 64}\`, _light: "220 235 255 260", _distance: "1000", _lightHDR: "-1 -1 -1 1" });
      stats.subway = { x: SUBX, y: SUBY, floor: zFloor, entranceHalf: SH };
      log(\`地铁：站厅 \${SUBX},\${SUBY}，入口洞口 \${SH * 2}u\`);
    }`;
  if (!s.includes(old)) throw new Error("ground box marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("added subway");
} else console.log("subway exists");
