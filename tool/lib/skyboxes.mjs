import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { listVpk } from "./vpk.mjs";

const FACE = /_?(bk|ft|lf|rt|up|dn)$/i;

function addFromFiles(files, set) {
  for (const f of files) {
    if (!/^materials\/skybox\/.+\.vmt$/i.test(f)) continue;
    const base = f.split("/").pop().replace(/\.vmt$/i, "");
    const name = base.replace(FACE, "");
    if (name) set.add(name);
  }
}

/** 扫描游戏与创意工坊里可用的天空盒（materials/skybox/*.vmt） */
export function listSkyboxes(gameDir, workshopDir) {
  const set = new Set();
  const loose = join(gameDir, "materials", "skybox");
  try {
    for (const f of readdirSync(loose)) {
      const name = f.replace(/\.vmt$/i, "").replace(FACE, "");
      if (name) set.add(name);
    }
  } catch {}
  try {
    for (const f of readdirSync(workshopDir)) {
      if (!/\.vpk$/i.test(f)) continue;
      try { addFromFiles(listVpk(join(workshopDir, f)).files, set); } catch {}
    }
  } catch {}
  return [...set].filter((n) => /^sky_.*_hdr$/i.test(n)).sort();
}



