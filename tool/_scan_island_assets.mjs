// 临时资产侦察：搜索 L4D2 官方/工坊 VPK 中的海岛、灯塔、船只、海水相关模型与材质。
// 只读文件名清单，不解包；用于决定海岛图能直接用哪些游戏自带素材。
import { readdirSync, existsSync } from "node:fs";
import { join } from "node:path";
import { listVpk } from "./lib/vpk.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const WORKSHOP = join(GAME, "left4dead2", "addons", "workshop");
const vpks = [join(GAME, "left4dead2", "pak01_dir.vpk")];
try {
  for (const f of readdirSync(WORKSHOP)) if (/\.vpk$/i.test(f)) vpks.push(join(WORKSHOP, f));
} catch {}

const patterns = [
  /lighthouse/i,
  /coast|shore|beach|ocean|sea_|seawall|dock|pier|harbor/i,
  /boat|ferry|yacht|ship|tug|fishing/i,
  /island|rocky|cliff/i,
  /water.*(ocean|sea|coast|shore)/i,
  /generator|gascan|gas_can|hamradio|c130|helicopter|propane|fuel/i,
];
const found = new Map();
for (const vpk of vpks) {
  if (!existsSync(vpk)) continue;
  try {
    for (const f of listVpk(vpk).files) {
      if (!/^(models|materials)\//i.test(f)) continue;
      if (!patterns.some((p) => p.test(f))) continue;
      const key = f.toLowerCase();
      if (!found.has(key)) found.set(key, { file: f, vpk });
    }
  } catch (e) {
    console.log(`[skip] ${vpk}: ${e.message}`);
  }
}
for (const { file, vpk } of [...found.values()].sort((a, b) => a.file.localeCompare(b.file))) {
  console.log(`${file}\t${vpk}`);
}
console.log(`TOTAL=${found.size}`);
