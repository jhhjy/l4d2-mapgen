// tool/model-exists.mjs —— 核对模型名是否在 VPK 里（vbsp 找不到会静默删实体）
import { listVpk } from "./lib/vpk.mjs";

const vpk = listVpk("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk");
const set = vpk.files.map((f) => f.toLowerCase());
const names = process.argv.slice(2);
let bad = 0;
for (const n of names) {
  const key = n.replace(/^models\//, "").replace(/\.mdl$/, "").toLowerCase();
  const hits = set.filter((f) => f.endsWith("/" + key + ".mdl"));
  if (!hits.length) { bad++; console.log("缺失", n); }
  else console.log("OK  ", n);
}
console.log(`共 ${names.length} 个，缺失 ${bad} 个`);
