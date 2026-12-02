// tool/find-materials.mjs —— 从 L4D2 的 VPK 目录里列出真实存在的材质，供 --material-* 使用
// 用法：node tool/find-materials.mjs [关键字...]
// 例：  node tool/find-materials.mjs concrete floor dev measure
import { join } from "node:path";
import { listVpk, findMaterials } from "./lib/vpk.mjs";

const GAME = process.argv[2] && process.argv[2].match(/[\\/]/) ? process.argv[2] : "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const kws = process.argv.slice(2).filter((a) => !a.match(/[\\/]/));
const dir = join(GAME, "left4dead2", "pak01_dir.vpk");

const { version, files } = listVpk(dir);
console.log(`VPK 版本 ${version}，条目 ${files.length} 个`);
const keywords = kws.length ? kws : ["concrete", "dev", "brick", "plaster", "tile"];
const mats = findMaterials(files, keywords).map((f) => f.replace(/^materials\//, "").replace(/\.vmt$/i, ""));
console.log(`匹配材质 ${mats.length} 个（关键字：${keywords.join(" / ")}）\n`);
for (const m of mats.slice(0, 80)) console.log("  " + m);
if (mats.length > 80) console.log(`  …另有 ${mats.length - 80} 个`);

// 顺便确认几个"通用材质"是否存在
console.log("\n常见基础材质检查：");
for (const probe of ["dev/dev_measuregeneric01", "dev/dev_measuregeneric01b", "dev/dev_measurewall01a", "tools/toolsnodraw", "concrete/concretefloor001a", "concrete/concretewall001a", "brick/brickwall001a"]) {
  const found = mats.some((m) => m.toLowerCase() === probe);
  console.log(`  ${found ? "✅" : "❌"} ${probe}`);
}
