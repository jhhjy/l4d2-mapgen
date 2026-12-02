import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "      // —— 室内结构 ——";
if (!s.includes("第64批：每栋楼外立面补一部爬梯")) {
  const block = `      // 第64批：每栋楼外立面补一部爬梯（nodraw 主体 + 正面 ladder 材质 + 官方模型）
      {
        const [_lx0, _ly0, _lx1, _ly1] = bboxOfPoly(usePoly);
        const _lx = _lx0 - 20, _ly = (_ly0 + _ly1) / 2;
        const _lz0 = H(_lx, _ly), _lz1 = z1;
        doc.brushEntity("func_ladder", { targetname: \`bldg_ladder_\${stats.buildings}\` }, [_lx, _ly - 16, _lz0, _lx + 8, _ly + 16, _lz1], "TOOLS/TOOLSNODRAW");
        doc.brushEntity("func_ladder", { targetname: \`bldg_ladder_\${stats.buildings}\` }, [_lx - 1, _ly - 16, _lz0, _lx, _ly + 16, _lz1], "Tools/toolsinvisibleladder");
        for (let _z = _lz0 + 64; _z < _lz1; _z += 128) {
          doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: \`\${r2(_lx - 6)} \${r2(_ly)} \${r2(_z)}\`, angles: "0 90 0", skin: "0" });
        }
        stats.fireLadders = (stats.fireLadders || 0) + 1;
      }
`;
  s = s.replace(marker, block + marker);
  writeFileSync(p, s, "utf8");
  console.log("inserted");
} else console.log("already");
