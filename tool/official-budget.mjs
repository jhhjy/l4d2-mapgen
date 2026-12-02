// tool/official-budget.mjs —— 逆向官图，统计"合理生图"的各项预算
//
// 输出每张官图的：尺寸、面数、位移面、实体总量与分类、物资/丧尸点密度。
// 目的：给生成器定"不超引擎上限、又不至于太空"的目标值。
import fs from "node:fs";
import { join } from "node:path";

const MAPDIR = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps";
const UPM = 39.3700787;
const maps = process.argv.slice(2).length
  ? process.argv.slice(2)
  : ["c1m1_hotel", "c1m2_streets", "c2m1_highway", "c2m2_fairgrounds", "c5m1_waterfront", "c5m2_park"];

const rows = [];
for (const name of maps) {
  const f = join(MAPDIR, name + ".bsp");
  if (!fs.existsSync(f)) { console.log("缺少", f); continue; }
  const b = fs.readFileSync(f);
  const base = b.readInt32LE(8) <= 1 ? 12 : 8;
  const lump = (i) => ({ off: b.readInt32LE(base + i * 16), len: b.readInt32LE(base + i * 16 + 4) });

  // 世界包围盒（models lump 第 0 个）
  const mo = lump(14).off;
  const mins = [b.readFloatLE(mo), b.readFloatLE(mo + 4), b.readFloatLE(mo + 8)];
  const maxs = [b.readFloatLE(mo + 12), b.readFloatLE(mo + 16), b.readFloatLE(mo + 20)];
  const spanM = [0, 1, 2].map((i) => (maxs[i] - mins[i]) / UPM);

  const faces = lump(7).len / 56;
  const disp = lump(26).len / 176;
  const brushes = lump(15).len / 12;

  const ent = b.toString("utf8", lump(0).off, lump(0).off + lump(0).len);
  const counts = new Map();
  for (const m of ent.matchAll(/"classname"\s+"([^"]+)"/g)) counts.set(m[1], (counts.get(m[1]) || 0) + 1);
  const total = [...counts.values()].reduce((a, c) => a + c, 0);
  const n = (k) => counts.get(k) || 0;

  const areaM2 = spanM[0] * spanM[1];
  rows.push({
    name, span: `${spanM[0].toFixed(0)}×${spanM[1].toFixed(0)}×${spanM[2].toFixed(0)}`,
    faces, disp, brushes, total,
    starts: n("info_player_start"),
    items: n("weapon_item_spawn"),
    zombies: n("info_zombie_spawn"),
    lights: n("light") + n("light_spot"),
    props: n("prop_static") + n("prop_dynamic") + n("prop_physics"),
    per100m2: (total / areaM2 * 100).toFixed(1),
    itemDensity: (n("weapon_item_spawn") / areaM2 * 10000).toFixed(1),
  });
}

console.log("图名".padEnd(18), "尺寸(m)".padEnd(14), "面数".padStart(7), "笔刷".padStart(6),
  "位移".padStart(5), "实体".padStart(6), "起点".padStart(4), "物资".padStart(4), "丧尸".padStart(4),
  "灯".padStart(4), "道具".padStart(5), "实体/100㎡".padStart(9), "物资/万㎡".padStart(9));
for (const r of rows) {
  console.log(
    r.name.padEnd(18), r.span.padEnd(14), String(r.faces).padStart(7), String(r.brushes).padStart(6),
    String(r.disp).padStart(5), String(r.total).padStart(6), String(r.starts).padStart(4),
    String(r.items).padStart(4), String(r.zombies).padStart(4), String(r.lights).padStart(4),
    String(r.props).padStart(5), String(r.per100m2).padStart(9), String(r.itemDensity).padStart(9));
}

if (rows.length) {
  const avg = (k) => rows.reduce((s, r) => s + r[k], 0) / rows.length;
  console.log("\n== 均值 ==");
  console.log("面数", Math.round(avg("faces")), "| 笔刷", Math.round(avg("brushes")),
    "| 位移面", Math.round(avg("disp")), "| 实体", Math.round(avg("total")),
    "| 起点/检查点", avg("starts").toFixed(1), "| 物资点", Math.round(avg("items")),
    "| 丧尸点", Math.round(avg("zombies")), "| 灯", Math.round(avg("lights")),
    "| 实体密度/100㎡", avg("per100m2").toFixed(1));
  console.log("换算到 300×300 m：实体约", Math.round(avg("per100m2") * 900 / 100),
    "| 物资点约", Math.round(avg("itemDensity") * 9));
}
