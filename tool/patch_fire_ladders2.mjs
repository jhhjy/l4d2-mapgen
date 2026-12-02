import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes('prog(90, "放置出生点与光照")'));
if (i < 0) throw new Error("prog marker missing");
if (!lines.some(l => l.includes("stats.fireLadders = _n"))) {
  const add = `  // 统一外挂消防梯：每栋多层楼都有垂直通道
  {
    let _n = 0;
    for (const c of collected) {
      const _xs = c.poly.map(q => q[0]), _ys = c.poly.map(q => q[1]);
      const _x0 = Math.min(..._xs), _y0 = Math.min(..._ys), _y1 = Math.max(..._ys);
      const _g = H(_x0 + 24, (_y0 + _y1) / 2);
      if (c.height - _g < 300) continue;
      doc.brushEntity("func_simpleladder", { normal: "1 0 0", team: "0" }, [_x0 + 8, _y0 + 48, _g - 4, _x0 + 16, _y0 + 112, c.height - 32], "TOOLS/TOOLSNODRAW");
      doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: \`\${_x0 + 12} \${_y0 + 80} \${_g + 60}\`, angles: "0 90 0", skin: "0" });
      _n++;
    }
    stats.fireLadders = _n;
    log(\`外挂消防梯：\${_n} 部\`);
  }

`;
  lines.splice(i, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("inserted fire ladders");
} else console.log("exists");
