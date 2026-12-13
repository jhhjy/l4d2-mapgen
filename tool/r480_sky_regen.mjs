// r480_sky_regen.mjs —— 只重生成天空盒贴图，不碰 VMF、不触发编译
// 用途：改完 tool/lib/skybox.mjs 的 GAIN 与色标后，把六个面直接写进游戏 loose 目录，
//       启动游戏即可看到新天空（材质是启动时从磁盘读的，不需要重编地图）。
// 中文注释：本脚本只做两件事——调 ensureSkyMaterials，打印写出的文件字节数。
import { statSync } from "node:fs";
import { ensureSkyMaterials, SEA_SKY_NAME, DAY_SKY_NAME } from "./lib/skybox.mjs";

const GAME = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2";
const OUT = "D:/L4D2_Work/R479_gen"; // 仅作对照输出目录，可不存在

const targets = [
  { dir: `${GAME}/left4dead2/materials/skybox`, name: SEA_SKY_NAME, palette: "ocean", tag: "游戏loose-邮轮" },
  { dir: `${OUT}/all15_cruise_r479s_c1.assets/materials/skybox`, name: SEA_SKY_NAME, palette: "ocean", tag: "assets-邮轮" },
  { dir: `${GAME}/left4dead2/materials/skybox`, name: DAY_SKY_NAME, palette: "garden", tag: "游戏loose-天空岛" },
];

for (const t of targets) {
  const files = ensureSkyMaterials(t.dir, t.name, t.palette);
  const bytes = files.reduce((a, f) => a + statSync(f).size, 0);
  console.log(`[sky] ${t.tag} ${t.name}: ${files.length} 个文件 ${bytes} B`);
}
