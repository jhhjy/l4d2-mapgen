import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
let sh = lines.findIndex(l => l.includes("const SH = 320"));
if (sh < 0) throw new Error("SH not found");
if (!lines.some(l => l.includes("SUB2"))) {
  lines.splice(sh + 1, 0, "    const SUB2 = SUBX + 1700, S2 = 240;");
  sh += 1;
  const r = lines.findIndex(l => l.includes("doc.box(SUBX + SH, gy0"));
  lines.splice(r, 1,
    "    doc.box(SUBX + SH, gy0, -opt.groundThickness, SUB2 - S2, gy1, 0, gm);",
    "    doc.box(SUB2 + S2, gy0, -opt.groundThickness, gx1, gy1, 0, gm);",
    "    doc.box(SUB2 - S2, gy0, -opt.groundThickness, SUB2 + S2, SUBY - S2, 0, gm);",
    "    doc.box(SUB2 - S2, SUBY + S2, -opt.groundThickness, SUB2 + S2, gy1, 0, gm);");
  const c = lines.findIndex(l => l.includes("doc.box(SUBX + SH, SUBY - 900, zCeil"));
  lines.splice(c, 1,
    "      doc.box(SUBX + SH, SUBY - 900, zCeil, SUB2 - S2, SUBY + 900, zCeil + 32, hall);",
    "      doc.box(SUB2 + S2, SUBY - 900, zCeil, SUBX + 1400, SUBY + 900, zCeil + 32, hall);",
    "      doc.box(SUB2 - S2, SUBY - 900, zCeil, SUB2 + S2, SUBY - S2, zCeil + 32, hall);",
    "      doc.box(SUB2 - S2, SUBY + S2, zCeil, SUB2 + S2, SUBY + 900, zCeil + 32, hall);");
  const s = lines.findIndex(l => l.includes("stats.subway ="));
  const add = `      for (let i = 0; i < 12; i++) {
        const zt = -i * 64;
        doc.box(SUB2 - 160, SUBY - S2 + i * 64, zt - 32, SUB2 + 160, SUBY - S2 + (i + 1) * 64, zt, hall);
      }
      obstacles.push([SUB2 - S2 * 3, SUBY - S2 * 3, SUB2 + S2 * 3, SUBY + S2 * 3]);
`;
  lines.splice(s, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("second entrance added");
} else console.log("exists");
