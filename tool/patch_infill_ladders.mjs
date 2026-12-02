import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = "          obstacles.push([_x - _w / 2, _y - _d / 2, _x + _w / 2, _y + _d / 2]);";
if (!s.includes("填充楼内部消防梯")) {
  if (!s.includes(old)) throw new Error("density obstacle marker missing");
  const neu = `          // 填充楼内部消防梯：从底层直通屋顶
          doc.brushEntity("func_simpleladder", { normal: "1 0 0", team: "0" }, [_x0 + 48, _y0 + 48, _g, _x0 + 56, _y0 + 112, _g + _h - 16], "TOOLS/TOOLSNODRAW");
          doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: \`\${_x0 + 52} \${_y0 + 80} \${_g + 60}\`, angles: "0 90 0", skin: "0" });
          obstacles.push([_x - _w / 2, _y - _d / 2, _x + _w / 2, _y + _d / 2]);`;
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("infill ladders added");
} else console.log("exists");
