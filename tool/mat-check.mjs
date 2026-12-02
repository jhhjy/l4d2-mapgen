// tool/mat-check.mjs —— 用 VPK 清单核对一张 VMF 里用到的材质是否真实存在
import { listVpk } from "./lib/vpk.mjs";
import fs from "node:fs";

const vmf = process.argv[2];
const vpk = listVpk("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk");
const set = new Set(vpk.files.map((f) => f.toLowerCase()));
const loose = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/materials/";
const txt = fs.readFileSync(vmf, "utf8");
const mats = [...new Set([...txt.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))];

let bad = 0;
for (const m of mats) {
  const p = "materials/" + m.toLowerCase() + ".vmt";
  const inVpk = set.has(p);
  const onDisk = fs.existsSync(loose + m + ".vmt");
  const ok = inVpk || onDisk;
  if (!ok) bad++;
  console.log((ok ? "OK   " : "缺失 ") + m + (onDisk ? "  (loose)" : inVpk ? "  (vpk)" : ""));
}
console.log(`\n共 ${mats.length} 种材质，缺失 ${bad} 种`);
process.exit(bad ? 1 : 0);
