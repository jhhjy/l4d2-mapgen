import { mkdirSync, writeFileSync, readdirSync, copyFileSync } from "node:fs";
import { join } from "node:path";
import { extractFile } from "./lib/vpk.mjs";
const pak = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk";
const out = "maps/_skyadd/materials/skybox";
mkdirSync(out, { recursive: true });
const bases = ["sky_l4d_c1_1_hdrbk", "sky_l4d_c1_1_hdrdn", "sky_l4d_c1_1_hdrft", "sky_l4d_c1_1_hdrlf", "sky_l4d_c1_1_hdrrt", "sky_l4d_c1_1_hdrup"];
let n = 0;
for (const base of bases) {
  for (const ext of [".vmt", ".vtf"]) {
    const f = "materials/skybox/" + base + ext;
    const r = extractFile(pak, f);
    if (!r) { console.log("missing", f); continue; }
    writeFileSync(join(out, base + ext), r.data);
    n++;
  }
}
for (const suf of ["bk", "dn", "ft", "lf", "rt", "up"]) {
  const base = "sky_l4d_c1_1_" + suf;
  writeFileSync(join(out, base + ".vmt"), `"SkyBox"\n{\n\t"$basetexture" "skybox/sky_l4d_c1_1_hdr${suf}"\n\t"$nofog" 1\n\t"$ignorez" 1\n}\n`, "utf8");
  n++;
}
console.log("sky files staged", n);
