import { readdirSync, readFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { listVpk } from "./vpk.mjs";

const FACE = /_?(bk|dn|ft|lf|rt|up)$/i;
const FACE_SET = new Set(["bk", "dn", "ft", "lf", "rt", "up"]);

export function skyCategory(name) {
  const n = name.toLowerCase();
  if (/dawn|morning|sunrise|sunup|early/.test(n)) return "morning";
  if (/noon|midday|day|sunny|clear|bright/.test(n)) return "noon";
  if (/dusk|evening|sunset|twilight|golden/.test(n)) return "evening";
  if (/night|dark|midnight|moon|stars|predawn/.test(n)) return "night";
  return "other";
}

// 自动天空按时段优先选这些官方天空盒；显式 --skyname / --sky-category 仍优先。
// dusk 没有专属官方天空，这里用三张偏暗的候选，不做“黄昏=某个固定天空”的过度承诺。
export const SKY_BY_TIME = {
  day: ["sky_l4d_c1_1_hdr", "sky_l4d_c1_2_hdr"],
  dusk: ["sky_l4d_c2m1_hdr", "sky_l4d_c4m1_hdr", "sky_l4d_c4m4_hdr"],
  night: ["sky_l4d_night02_hdr"],
  predawn: ["sky_l4d_predawn02_hdr"],
};

export function preferredSkyNames(time) {
  return SKY_BY_TIME[String(time || "").toLowerCase()] || [];
}

/** 扫描天空盒：返回 {name, faces, category}，只保留 6 面齐全的 HDR 天空盒 */
export function skyboxCatalog(gameDir, workshopDir) {
  const faces = new Map(); // name -> Set(face)
  const addPath = (path) => {
    const p = path.replace(/\\/g, "/");
    const m = p.match(/^materials\/skybox\/([^/]+)\.vmt$/i);
    if (!m) return;
    const base = m[1];
    const f = base.match(/(bk|dn|ft|lf|rt|up)$/i)?.[1]?.toLowerCase();
    if (!f) return;
    const name = base.replace(FACE, "");
    if (!/_hdr$/i.test(name)) return;
    if (!faces.has(name)) faces.set(name, new Set());
    faces.get(name).add(f);
  };

  const loose = join(gameDir, "materials", "skybox");
  try { for (const f of readdirSync(loose)) addPath("materials/skybox/" + f); } catch {}

  const vpks = [];
  const pak = join(gameDir, "pak01_dir.vpk");
  if (existsSync(pak)) vpks.push(pak);
  try { for (const f of readdirSync(workshopDir)) if (/\.vpk$/i.test(f)) vpks.push(join(workshopDir, f)); } catch {}
  for (const vpk of vpks) {
    try { for (const f of listVpk(vpk).files) addPath(f); } catch {}
  }

  return [...faces.entries()]
    .filter(([, set]) => draw(set) >= 6)
    .map(([name]) => ({ name, faces: 6, category: skyCategory(name) }));
}

function draw(set) { return FACE_SET.size ? [...set].filter((f) => FACE_SET.has(f)).length : 0; }
