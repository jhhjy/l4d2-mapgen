import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes('prog(90, "放置出生点与光照")'));
if (i < 0) throw new Error("prog marker missing");
if (!lines.some(l => l.includes("FIX319"))) {
  const add = `  // FIX319：单独补 -319,502 这栋无通道楼
  {
    const _fx = -319, _fy = 502, _fg = H(_fx, _fy);
    doc.brushEntity("func_simpleladder", { normal: "1 0 0", team: "0" }, [_fx - 32, _fy - 16, _fg - 4, _fx - 24, _fy + 48, _fg + 900], "TOOLS/TOOLSNODRAW");
    doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: \`\${_fx - 28} \${_fy + 16} \${_fg + 60}\`, angles: "0 90 0", skin: "0" });
  }

`;
  lines.splice(i, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("added FIX319 ladder");
} else console.log("exists");
