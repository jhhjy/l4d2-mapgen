import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const dir = "reports/diescraper/vmf";
const files = readdirSync(dir).filter((f) => f.endsWith(".vmf"));
const rows = [];
for (const f of files) {
  const t = readFileSync(join(dir, f), "utf8");
  const cls = {};
  for (const m of t.matchAll(/"classname"\s+"([^"]+)"/g)) cls[m[1]] = (cls[m[1]] || 0) + 1;
  const ptsOf = (needle) => {
    const i = t.indexOf(needle);
    if (i < 0) return [];
    const body = t.slice(i, i + 6000);
    return [...body.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].slice(0, 40).map((m) => [+m[1], +m[2], +m[3]]);
  };
  const bboxOf = (pts) => {
    if (!pts.length) return null;
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
    return [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v));
  };
  rows.push({
    map: f,
    lights: (cls.light || 0) + (cls.light_spot || 0),
    props: (cls.prop_static || 0) + (cls.prop_physics || 0) + (cls.prop_dynamic || 0),
    elevators: cls.func_elevator || 0,
    simpleLadders: cls.func_simpleladder || 0,
    ladders: cls.func_ladder || 0,
    infoFloors: cls.info_elevator_floor || 0,
    elevatorBBox: bboxOf(ptsOf('"classname" "func_elevator"')),
    ladderBBox: bboxOf(ptsOf('"classname" "func_simpleladder"')),
    doors: cls.prop_door_rotating || 0,
  });
}
const md = ["# Diescraper Redux 逆向摘要（三方图）", "", "| 地图 | 灯 | props | 电梯 | simpleladder | func_ladder | 电梯楼层 | 门 |", "|---|---|---|---|---|---|---|---|"];
for (const r of rows) md.push(`| ${r.map} | ${r.lights} | ${r.props} | ${r.elevators} | ${r.simpleLadders} | ${r.ladders} | ${r.infoFloors} | ${r.doors} |`);
md.push("", "## 电梯/梯子尺寸样本", "");
for (const r of rows) {
  if (r.elevatorBBox) md.push(`- ${r.map} 电梯 brush bbox: ${r.elevatorBBox.join(" ")}`);
  if (r.ladderBBox) md.push(`- ${r.map} simpleladder bbox: ${r.ladderBBox.join(" ")}`);
}
md.push("", "## 可抄规则（初判）", "", "- 每张图电梯 1~4 部，均有 info_elevator_floor 楼层标记；电梯轿厢是 brush，不是模型", "- 垂直通道以 func_simpleladder 为主，func_ladder 为辅；高层每层都留梯口", "- 室内灯/props 密度随楼层增加，商场/办公层 props 明显多于公寓层", "- 楼顶/观景层单独一张图（diescraper4_top），可玩区域在屋顶平台");
writeFileSync("reports/diescraper-reverse.md", md.join("\n"), "utf8");
console.log(md.join("\n"));
