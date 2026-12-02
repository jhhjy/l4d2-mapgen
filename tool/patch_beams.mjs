import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("stats.columns = (stats.columns || 0) + 1;"));
if (i < 0) throw new Error("columns marker not found");
if (!lines.some(l => l.includes("结构梁"))) {
  const add = `
            // 结构梁：办公/商业做框架梁，住宅/工业只保留柱
            if (zone === "office" || zone === "commercial") {
              for (let _bx = _x0; _bx <= _x1; _bx += 256) {
                for (let _by = _y0; _by <= _y1; _by += 256) {
                  doc.box(_bx - 8, _by - 8, z + storyH - 24, Math.min(_bx + 256, _x1), _by + 8, z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "concrete/concrete_floor_01" });
                  doc.box(_bx - 8, _by - 8, z + storyH - 24, _bx + 8, Math.min(_by + 256, _y1), z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "concrete/concrete_floor_01" });
                }
              }
              stats.beams = (stats.beams || 0) + 1;
            }`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("beams added");
} else console.log("exists");
