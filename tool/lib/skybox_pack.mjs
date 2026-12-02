import { readdirSync, readFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { listVpk, extractFile } from "./vpk.mjs";

const SUFFIX = ["bk", "dn", "ft", "lf", "rt", "up"];

function baseNames(sky) {
  const out = [];
  for (const s of SUFFIX) { out.push(`${sky}${s}`, `${sky}_${s}`); }
  return out;
}

function match(path, names) {
  const lower = path.toLowerCase();
  if (!lower.includes("materials/skybox/")) return false;
  const base = lower.split("/").pop();
  return names.some((n) => base === n.toLowerCase() + ".vmt" || base === n.toLowerCase() + ".vtf");
}

/** 收集天空盒 6 面 VMT/VTF，并解析 VMT 引用的 VTF（HDR VMT 常指向 LDR 贴图） */
export function collectSkyboxFiles(sky, gameDir, workshopDir) {
  const names = baseNames(sky);
  const found = new Map();

  const loose = join(gameDir, "materials", "skybox");
  if (existsSync(loose)) {
    for (const f of readdirSync(loose)) {
      const p = join(loose, f).replace(/\\/g, "/");
      if (match(p, names)) found.set("materials/skybox/" + f, readFileSync(p));
    }
  }

  const vpks = [];
  const pak = join(gameDir, "pak01_dir.vpk");
  if (existsSync(pak)) vpks.push(pak);
  try { for (const f of readdirSync(workshopDir)) if (/\.vpk$/i.test(f)) vpks.push(join(workshopDir, f)); } catch {}

  const findInVpks = (wantPath) => {
    const want = wantPath.toLowerCase();
    for (const vpk of vpks) {
      let files;
      try { files = listVpk(vpk).files; } catch { continue; }
      const hit = files.find((f) => f.toLowerCase() === want);
      if (hit) {
        try { return extractFile(vpk, hit).data; } catch {}
      }
    }
    return null;
  };

  for (const vpk of vpks) {
    let files;
    try { files = listVpk(vpk).files; } catch { continue; }
    for (const f of files) {
      if (!match(f, names)) continue;
      const key = f.replace(/\\/g, "/");
      if (found.has(key)) continue;
      try { found.set(key, extractFile(vpk, f).data); } catch {}
    }
  }

  const wanted = new Set();
  for (const [path, data] of found) {
    if (!/\.vmt$/i.test(path)) continue;
    const txt = data.toString("latin1");
    for (const m of txt.matchAll(/\$(?:hdr)?basetexture(?:2)?\s+"?([^"\r\n]+)"?/gi)) {
      let mat = m[1].trim().replace(/\\/g, "/").replace(/^materials\//i, "");
      if (!mat) continue;
      wanted.add(`materials/${mat}.vtf`);
    }
  }
  for (const want of wanted) {
    const key = want.replace(/\\/g, "/");
    if (found.has(key)) continue;
    const looseFile = join(gameDir, key);
    if (existsSync(looseFile)) { try { found.set(key, readFileSync(looseFile)); continue; } catch {} }
    const data = findInVpks(key);
    if (data) found.set(key, data);
  }

  return [...found.entries()].map(([path, data]) => ({ path, data }));
}
