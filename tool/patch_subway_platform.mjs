import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("地铁：站厅"));
if (i < 0) throw new Error("subway log line not found");
if (!lines[i + 1]?.includes("obstacles.push(SUBX")) {
  const add = `      obstacles.push([SUBX - SH * 3, SUBY - SH * 3, SUBX + SH * 3, SUBY + SH * 3]);
      // 站台层：轨道坑、站台边缘、屏蔽门、轨道
      doc.box(SUBX - 1200, SUBY - 900, zFloor - 160, SUBX + 1200, SUBY - 520, zFloor - 96, hall);
      doc.box(SUBX - 1200, SUBY - 520, zFloor - 96, SUBX + 1200, SUBY - 480, zFloor, hall);
      for (let i = -4; i <= 4; i++) {
        const dx = SUBX + i * 280;
        doc.box(dx - 12, SUBY - 500, zFloor, dx + 12, SUBY - 470, zCeil - 32, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
      }
      doc.box(SUBX - 1200, SUBY - 760, zFloor - 128, SUBX + 1200, SUBY - 720, zFloor - 96, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
      doc.box(SUBX - 1200, SUBY - 860, zFloor - 128, SUBX + 1200, SUBY - 820, zFloor - 96, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("added platform/track and entrance exclusion");
} else console.log("exists");
