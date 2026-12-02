import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const dir = process.argv[2];
const name = process.argv[3];
const files = readdirSync(dir).filter((f) => f.endsWith(".vmf"));
const rows = [];
for (const f of files) {
  const t = readFileSync(join(dir, f), "utf8");
  const cls = {};
  for (const m of t.matchAll(/"classname"\s+"([^"]+)"/g)) cls[m[1]] = (cls[m[1]] || 0) + 1;
  const models = {};
  for (const m of t.matchAll(/"model"\s+"(models\/[^"]+)"/g)) models[m[1]] = (models[m[1]] || 0) + 1;
  const pts = [...t.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  const zs = pts.map((p) => p[2]);
  const topModels = Object.entries(models).sort((a, b) => b[1] - a[1]).slice(0, 12);
  rows.push({
    map: f,
    brushes: (t.match(/\nsolid\n/g) || []).length,
    lights: (cls.light || 0) + (cls.light_spot || 0),
    props: (cls.prop_static || 0) + (cls.prop_physics || 0) + (cls.prop_dynamic || 0),
    elevators: cls.func_elevator || 0,
    buttons: cls.func_button || 0,
    simpleLadders: cls.func_simpleladder || 0,
    ladders: cls.func_ladder || 0,
    doorsRot: cls.prop_door_rotating || 0,
    doorsSlide: cls.func_door || 0,
    zMin: zs.length ? Math.round(Math.min(...zs)) : null,
    zMax: zs.length ? Math.round(Math.max(...zs)) : null,
    topModels,
  });
}
const md = [`# ${name} 逆向摘要`, "", "| 地图 | brush | 灯 | props | 电梯 | 按钮 | simpleladder | func_ladder | 旋转门 | 滑门 | z范围 |", "|---|---|---|---|---|---|---|---|---|---|---|"];
for (const r of rows) md.push(`| ${r.map} | ${r.brushes} | ${r.lights} | ${r.props} | ${r.elevators} | ${r.buttons} | ${r.simpleLadders} | ${r.ladders} | ${r.doorsRot} | ${r.doorsSlide} | ${r.zMin}~${r.zMax} |`);
for (const r of rows) {
  md.push("", `## ${r.map} 高频模型`, "");
  for (const [m, c] of r.topModels) md.push(`- ${c} × \`${m}\``);
}
writeFileSync(`reports/${name}-reverse.md`, md.join("\n"), "utf8");
console.log(md.join("\n").slice(0, 3000));

