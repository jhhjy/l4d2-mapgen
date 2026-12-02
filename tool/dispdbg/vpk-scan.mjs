// tool/dispdbg/vpk-scan.mjs —— 列 VPK 里符合关键字的资源路径（雨雪粒子、雪地材质等）
// 用法: node tool/dispdbg/vpk-scan.mjs [正则1] [正则2] ...
import { listVpk } from "../lib/vpk.mjs";

const VPK = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk";
const pats = process.argv.slice(2).length
  ? process.argv.slice(2).map((s) => new RegExp(s, "i"))
  : [/particles\/.*(rain|snow|storm|weather|fog)/i, /materials\/.*(snow|slush|ice|wet)/i];

const { files } = listVpk(VPK);
for (const re of pats) {
  const hit = files.filter((f) => re.test(f));
  console.log(`== ${re} == 命中 ${hit.length}`);
  console.log(hit.slice(0, 50).join("\n") || "(none)");
}
