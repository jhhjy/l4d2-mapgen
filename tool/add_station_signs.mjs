import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("coord2map/station_sign"));
if (i < 0) throw new Error("station sign marker not found");
if (!lines.some(l => l.includes("coord2map/line_map"))) {
  const add = `      doc.box(SUBX + 400, SUBY + 840, -650, SUBX + 912, SUBY + 852, -400, { top: "coord2map/line_map", side: "coord2map/line_map", bottom: "coord2map/line_map" });
      for (const _ex of [SUBX - 200, SUB2 - 200]) {
        doc.box(_ex, SUBY - 220, -420, _ex + 256, SUBY - 208, -292, { top: "coord2map/exit_sign", side: "coord2map/exit_sign", bottom: "coord2map/exit_sign" });
      }`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("line map/exit signs added");
} else console.log("exists");
