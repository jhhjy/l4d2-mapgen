// tool/inspect-official.mjs —— 拆官方地图，看它们到底多大、用了多少素材
//
// 回答的问题：
//   · 官图的可玩区域有多大（单位/米）？
//   · 有多少 prop_static / 多少种不同模型、多少灯、多少位移面、多少笔刷？
//   · 起点/检查点/终点是怎么摆的？
//
// 用法:
//   node tool/inspect-official.mjs                      # 默认看 3 张官图
//   node tool/inspect-official.mjs c1m1_hotel c2m1_highway
import { listVpk, extractFile } from "./lib/vpk.mjs";
import { writeFileSync, mkdirSync, existsSync } from "node:fs";
import { join } from "node:path";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const MAPDIR = join(GAME, "left4dead2", "maps");
const UPM = 39.3700787; // units per meter

const argv = process.argv.slice(2);
const targets = argv.length ? argv : ["c1m1_hotel", "c2m1_highway", "c5m1_waterfront"];


function readBsp(buf) {
  const base = buf.readInt32LE(8) <= 1 ? 12 : 8;
  const lump = (i) => ({ off: buf.readInt32LE(base + i * 16), len: buf.readInt32LE(base + i * 16 + 4) });
  return { base, lump };
}

function entityText(buf, lump) {
  const l = lump(0);
  return buf.toString("utf8", l.off, l.off + l.len);
}

function worldBounds(buf, lump) {
  const l = lump(14); // models
  if (!l.len) return null;
  const o = l.off;
  const mins = [buf.readFloatLE(o), buf.readFloatLE(o + 4), buf.readFloatLE(o + 8)];
  const maxs = [buf.readFloatLE(o + 12), buf.readFloatLE(o + 16), buf.readFloatLE(o + 20)];
  return { mins, maxs };
}

const { files } = { files: [] };
console.log("官方地图（left4dead2/maps/*.bsp）\n");

for (const name of targets) {
  const file = join(MAPDIR, `${name}.bsp`);
  if (!existsSync(file)) { console.log(`❌ 找不到 ${file}`); continue; }
  const buf = (await import("node:fs")).readFileSync(file);
  const { lump } = readBsp(buf);
  const ent = entityText(buf, lump);
  const bb = worldBounds(buf, lump);

  const counts = new Map();
  const models = new Map();
  for (const m of ent.matchAll(/"classname"\s+"([^"]+)"/g)) counts.set(m[1], (counts.get(m[1]) || 0) + 1);
  for (const m of ent.matchAll(/"model"\s+"([^"]+\.mdl)"/g)) models.set(m[1], (models.get(m[1]) || 0) + 1);

  const spanM = bb ? [0, 1, 2].map((i) => (bb.maxs[i] - bb.mins[i]) / UPM) : [0, 0, 0];
  const disp = lump(26), brushes = lump(15), faces = lump(7);
  const n = (c) => counts.get(c) || 0;

  console.log(`=== ${name} ===`);
  console.log(`  范围: ${spanM.map((v) => v.toFixed(0)).join(" × ")} 米（X×Y×Z）`);
  console.log(`  笔刷 ${brushes.len / 12}｜面 ${faces.len / 56}｜位移面 ${disp.len / 176}`);
  console.log(`  prop_static ${n("prop_static")}｜prop_dynamic ${n("prop_dynamic")}｜模型种类 ${models.size}`);
  console.log(`  light ${n("light")}｜light_spot ${n("light_spot")}｜light_environment ${n("light_environment")}`);
  console.log(`  起点 ${n("info_player_start")}｜检查点 ${n("info_player_checkpoint") ?? n("checkpoint")}｜导航 ${n("func_nav_blocker")}`);
  const top = [...models.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6);
  console.log(`  最高频模型: ${top.map(([m, c]) => `${m.split("/").pop()}(×${c})`).join(", ")}`);
  console.log();
}
