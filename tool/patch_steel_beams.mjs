import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "              stats.beams = (stats.beams || 0) + 1;";
if (!s.includes("工业钢梁")) {
  if (!s.includes(marker)) throw new Error("beam marker missing");
  const add = marker + `
              // 工业钢梁
              if (zone === "industrial") {
                for (let _ix = _x0; _ix <= _x1; _ix += 256) {
                  for (let _iy = _y0; _iy <= _y1; _iy += 256) {
                    doc.box(_ix - 6, _iy - 6, z + storyH - 20, Math.min(_ix + 256, _x1), _iy + 6, z + storyH, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
                    doc.box(_ix - 6, _iy - 6, z + storyH - 20, _ix + 6, Math.min(_iy + 256, _y1), z + storyH, { top: "metal/metalwall001a", side: "metal/metalwall001a", bottom: "metal/metalwall001a" });
                  }
                }
              }`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("industrial beams added");
} else console.log("exists");
