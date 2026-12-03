// tool/gen_sky_materials.mjs —— 只生成天空盒材质（不碰 VMF / 不编译）
// 用途：BSP 已经带 NAV 的情况下，单独补天空盒材质，避免重跑生成器改到几何。
// 用法：
//   node tool/gen_sky_materials.mjs --palette ocean --name sky_ocean_day001 --outdir D:\L4D2_Work\ALL15_gen\cruise all15_cruise_r354full_c1 all15_cruise_r354full_c2 ...
//   --loose  同时写进游戏目录 loose materials/skybox（这样不进包也能立刻进图看）
import { join } from "node:path";
import { ensureSkyMaterials } from "./lib/skybox.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";

const argv = process.argv.slice(2);
const flag = (k, d) => {
  const i = argv.indexOf(k);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : d;
};
const palette = flag("--palette", "garden");
const name = flag("--name", "");
const outdir = flag("--outdir", "");
const loose = argv.includes("--loose");
const names = [];
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === "--loose") continue; // 布尔开关，不吃后面的参数（第一版就是在这里把第一个地图名吃掉了）
  if (argv[i].startsWith("--")) { i++; continue; } // 跳过 --key value 对
  names.push(argv[i]);
}
if (!name || !outdir || names.length === 0) {
  console.error("用法：node tool/gen_sky_materials.mjs --palette <garden|ocean> --name <sky name> --outdir <dir> [--loose] <地图名...>");
  process.exit(2);
}

for (const n of names) {
  const dir = join(outdir, n + ".assets", "materials", "skybox");
  const written = ensureSkyMaterials(dir, name, palette);
  console.log(`[sky-mat] ${n} -> ${dir}（${written.length} 个文件）`);
}
if (loose) {
  const dir = join(GAME, "left4dead2", "materials", "skybox");
  const written = ensureSkyMaterials(dir, name, palette);
  console.log(`[sky-mat] loose -> ${dir}（${written.length} 个文件）`);
}
