// tool/find-files.mjs —— 在 VPK 里按关键字列任意文件（不限于材质）
// 为什么需要：找沙袋、路灯这类"能不能直接用现成模型"，光查材质表查不到，
// 得直接看 models/ 下有没有对应的 .mdl。
// 用法：node tool/find-files.mjs sandbag street_lamp garbage_can
import { join } from "node:path";
import { listVpk } from "./lib/vpk.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const dir = join(GAME, "left4dead2", "pak01_dir.vpk");
const kws = process.argv.slice(2).map((s) => s.toLowerCase());
if (!kws.length) { console.error("用法: node tool/find-files.mjs <关键字...>"); process.exit(1); }

const { files } = listVpk(dir);
const hits = files.filter((f) => f.toLowerCase().endsWith(".mdl") && kws.some((k) => f.toLowerCase().includes(k)));
console.log(`VPK 条目 ${files.length} 个，命中 .mdl ${hits.length} 个`);
for (const h of hits.slice(0, 60)) console.log("  " + h.replace(/^models\//, ""));
if (hits.length > 60) console.log(`  …另有 ${hits.length - 60} 个`);
