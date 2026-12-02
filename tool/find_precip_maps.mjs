import { readdirSync } from "node:fs";
import { join } from "node:path";
import { listVpk, extractFile } from "./lib/vpk.mjs";
const wd = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/workshop";
for (const f of readdirSync(wd)) {
  if (!/\.vpk$/i.test(f)) continue;
  const p = join(wd, f);
  let files;
  try { files = listVpk(p).files; } catch { continue; }
  for (const bsp of files.filter((x) => /^maps\/.*\.bsp$/i.test(x))) {
    let d;
    try { d = extractFile(p, bsp).data; } catch { continue; }
    if (d.length < 20 || d.readUInt32LE(0) !== 0x50534256) continue;
    const l = 12, ofs = d.readUInt32LE(l), len = d.readUInt32LE(l + 4);
    const t = d.subarray(ofs, ofs + len).toString("latin1");
    let i = t.indexOf('"classname" "func_precipitation"');
    if (i < 0) continue;
    console.log("=== ", f, bsp);
    console.log(t.slice(Math.max(0, i - 450), i + 350).replace(/\s+/g, " "));
  }
}
