import { readFileSync } from "node:fs";
import { listVpk } from "./lib/vpk.mjs";
const base = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk";
const addon = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/chengdu_final.vpk";
const vpkMats = new Set();
for (const v of [base, addon]) {
  try {
    for (const f of listVpk(v).files) {
      const m = f.match(/^materials\/(.+)\.vmt$/i);
      if (m) vpkMats.add(m[1].toLowerCase());
    }
  } catch {}
}
const text = readFileSync("maps/chengdu_final.vmf", "utf8");
const mats = new Set();
for (const m of text.matchAll(/"material"\s+"([^"]+)"/g)) mats.add(m[1]);
const missing = [...mats].filter((m) => {
  const p = m.toLowerCase();
  if (p.startsWith("tools/")) return false;
  return !vpkMats.has(p);
});
console.log("materials", mats.size, "missing", missing.length);
for (const m of missing) console.log(m);
