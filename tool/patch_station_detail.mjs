import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("stats.subway ="));
if (i < 0) throw new Error("subway stats not found");
if (!lines.some(l => l.includes("自动扶梯"))) {
  const add = `      // 自动扶梯（第一入口旁）+ 站台座椅 + 导向牌
      for (let e = 0; e < 12; e++) {
        const zt = -e * 62;
        const ey0 = SUBY - SH + e * 60;
        doc.box(SUBX + 200, ey0, zt - 24, SUBX + 440, ey0 + 60, zt, { top: "metal/metal_door_01", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
        doc.box(SUBX + 200, ey0, zt, SUBX + 216, ey0 + 60, zt + 48, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
        doc.box(SUBX + 424, ey0, zt, SUBX + 440, ey0 + 60, zt + 48, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
      }
      // 站台座椅
      for (let b = -2; b <= 2; b++) {
        doc.box(SUBX + b * 420 - 70, SUBY + 700, zFloor, SUBX + b * 420 + 70, SUBY + 760, zFloor + 48, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
      }
      // 导向牌（发光面板）
      for (const sx of [SUBX - 1000, SUBX + 1000]) {
        doc.box(sx - 16, SUBY + 600, zFloor + 180, sx + 16, SUBY + 620, zFloor + 360, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
        doc.entity("light", { origin: \`\${sx} \${SUBY + 590} \${zFloor + 300}\`, _light: "180 230 255 200", _distance: "420", _lightHDR: "-1 -1 -1 1" });
      }
`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("escalator/benches/signs added");
} else console.log("exists");
