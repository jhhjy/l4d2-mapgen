// tool/official-stats.mjs —— 全量扫描官图，推导"生成逻辑"用的密度指标
// 用法: node tool/official-stats.mjs [--csv]
import fs from "node:fs";
import { join } from "node:path";

const MAPDIR = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps";
const UPM = 39.3700787;
const files = fs.readdirSync(MAPDIR).filter((f) => f.endsWith(".bsp")).sort();

const rows = [];
for (const f of files) {
  const b = fs.readFileSync(join(MAPDIR, f));
  const base = b.readInt32LE(8) <= 1 ? 12 : 8;
  const lump = (i) => ({ off: b.readInt32LE(base + i * 16), len: b.readInt32LE(base + i * 16 + 4) });
  const mo = lump(14).off;
  const span = [0, 1].map((i) => (b.readFloatLE(mo + 12 + i * 4) - b.readFloatLE(mo + i * 4)) / UPM);
  const area = span[0] * span[1];
  const ent = b.toString("utf8", lump(0).off, lump(0).off + lump(0).len);
  const n = (k) => (ent.match(new RegExp(`"classname"\\s+"${k}"`, "g")) || []).length;
  const items = n("weapon_item_spawn") + n("weapon_rifle_spawn") + n("weapon_shotgun_spawn") +
    n("weapon_smg_spawn") + n("weapon_pistol_spawn") + n("weapon_hunting_rifle_spawn") +
    n("weapon_ammo_spawn") + n("weapon_first_aid_kit_spawn") + n("weapon_pain_pills_spawn") +
    n("weapon_molotov_spawn") + n("weapon_pipe_bomb_spawn");
  const starts = n("info_player_start");
  const zombies = n("info_zombie_spawn");
  const lights = n("light") + n("light_spot");
  const props = n("prop_dynamic") + n("prop_physics") + n("prop_static");
  const doors = n("prop_door_rotating");
  const faces = lump(7).len / 56;
  const disp = lump(26).len / 176;
  const total = (ent.match(/"classname"/g) || []).length;
  rows.push({
    name: f.replace(/\.bsp$/i, ""), w: span[0], h: span[1], area,
    items, starts, zombies, lights, props, doors, faces, disp, total,
    itemsDensity: items / (area / 10000),
    lightDensity: lights / (area / 10000),
    propDensity: props / (area / 10000),
    zombieDensity: zombies / (area / 10000),
    facesDensity: faces / (area / 10000),
  });
}

const fmt = (v, d = 1) => Number(v).toFixed(d);
console.log("地图".padEnd(18), "尺寸m".padEnd(12), "面积万㎡".padStart(7), "面数".padStart(6),
  "位移".padStart(5), "实体".padStart(5), "道具".padStart(5), "灯".padStart(4), "物资".padStart(4), "丧尸".padStart(4), "起点".padStart(4));
for (const r of rows) {
  console.log(r.name.padEnd(18), `${fmt(r.w, 0)}×${fmt(r.h, 0)}`.padEnd(12),
    fmt(r.area / 10000).padStart(7), String(r.faces).padStart(6), String(r.disp).padStart(5),
    String(r.total).padStart(5), String(r.props).padStart(5), String(r.lights).padStart(4),
    String(r.items).padStart(4), String(r.zombies).padStart(4), String(r.starts).padStart(4));
}

const avg = (k) => rows.reduce((s, r) => s + r[k], 0) / rows.length;
const med = (k) => { const a = rows.map((r) => r[k]).sort((x, y) => x - y); return a[Math.floor(a.length / 2)]; };
console.log("\n== 汇总 ==");
console.log(`图数 ${rows.length}｜平均面积 ${fmt(avg("area") / 10000)} 万㎡｜中位面积 ${fmt(med("area") / 10000)} 万㎡`);
console.log(`面数 中位 ${Math.round(med("faces"))}｜均值 ${Math.round(avg("faces"))}｜密度 ${fmt(avg("facesDensity"), 0)} 面/万㎡`);
console.log(`位移面 中位 ${Math.round(med("disp"))}`);
console.log(`道具密度 ${fmt(avg("propDensity"))} /万㎡（中位 ${fmt(med("propDensity"))}）`);
console.log(`灯密度   ${fmt(avg("lightDensity"))} /万㎡（中位 ${fmt(med("lightDensity"))}）`);
console.log(`物资密度 ${fmt(avg("itemsDensity"), 2)} /万㎡（中位 ${fmt(med("itemsDensity"), 2)}）`);
console.log(`丧尸密度 ${fmt(avg("zombieDensity"), 2)} /万㎡（中位 ${fmt(med("zombieDensity"), 2)}）`);
console.log(`起点/检查点 中位 ${med("starts")}`);
console.log(`\n换算示例（按均值密度）：`);
for (const side of [300, 400, 500]) {
  const a = side * side / 10000;
  console.log(`  ${side}×${side} m（${fmt(a)} 万㎡）：道具 ${Math.round(a * avg("propDensity"))}、灯 ${Math.round(a * avg("lightDensity"))}、物资 ${Math.round(a * avg("itemsDensity"))}、丧尸 ${Math.round(a * avg("zombieDensity"))}、面数上限 ${Math.round(a * avg("facesDensity"))}`);
}
