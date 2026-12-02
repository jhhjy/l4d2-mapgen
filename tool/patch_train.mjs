import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("doc.box(SUBX - 1200, SUBY - 760"));
if (i < 0) throw new Error("track marker not found");
if (!lines.some(l => l.includes("地铁列车"))) {
  const add = `      // 地铁列车：两节车厢停在站台侧
      for (let c = 0; c < 2; c++) {
        const cx0 = SUBX - 1050 + c * 1100;
        const train = { top: "metal/metalwall001a", side: "metal/metal_door_01", bottom: "metal/metalwall001a" };
        doc.box(cx0, SUBY - 840, zFloor - 64, cx0 + 1000, SUBY - 560, zFloor + 240, train);
        // 车门（面向站台）
        for (let d = 0; d < 3; d++) {
          const dx = cx0 + 160 + d * 280;
          doc.box(dx, SUBY - 560, zFloor - 48, dx + 120, SUBY - 552, zFloor + 160, { top: "metal/metal_door_01", side: "metal/metal_door_01", bottom: "metal/metal_door_01" });
        }
      }
`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("train added");
} else console.log("exists");
