// tool/auto-material-scan.mjs —— 第20批 P-11：自动素材发现 + 入库
// 只读扫描：L4D2 VPK（pak01_dir.vpk）里的 models/materials + 磁盘 sound/ 目录；
// 分类 → 安全过滤 → 写 tool/lib/material-pools-auto.mjs（自动追加进素材池）→ 扫描报告。
//
// 用法：
//   node tool/auto-material-scan.mjs [--game <left4dead2 目录>] [--out maps/scan-report.json] [--per-cat 6]
// 环境变量：L4D2_PATH 可覆盖游戏路径（指向 left4dead2 目录）。
import { readFileSync, writeFileSync, existsSync, readdirSync, statSync } from "node:fs";
import { join, dirname, extname } from "node:path";
import { fileURLToPath } from "node:url";
import { listVpk } from "./lib/vpk.mjs";
import { MATERIAL_POOLS, MATERIAL_WHITELIST } from "./lib/material-pools.mjs";

// 路径一律锚定到脚本自身所在目录（...\tool），不依赖 process.cwd()。
// 否则换一个工作目录运行，读黑名单和写自动池就会落到错误位置，或者直接读不到配置。
const TOOL_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = join(TOOL_DIR, "..");

const args = process.argv.slice(2);
const getArg = (name, def) => {
  const i = args.indexOf("--" + name);
  return i >= 0 && args[i + 1] ? args[i + 1] : def;
};
const GAME = getArg("game", process.env.L4D2_PATH || "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2");
const OUT = getArg("out", join(ROOT_DIR, "maps", "scan-report.json"));
const PER_CAT = Math.max(1, Number(getArg("per-cat", "6")) || 6);
const VMF = getArg("vmf", "");
const PRUNE = args.includes("--prune-unused");
const DIR_VPK = join(GAME, "pak01_dir.vpk");

// —— 安全过滤：剔除动态/碎片/动画/特供件（静态 prop 用不了或容易崩）——
const BAD_RE = /(_chunk|gib|deadbod|editor\/|effects\/|particle|\/c[1-5]m\d|c[1-5]m\d_|destruction|_glass|_spawn|_lod|wildlife|butterfly|_phys|test|debug|template|_rotating|_animated|skybox|breakable|_break|_debris_set|_door_)/i;
// 类别判定（按路径，顺序优先）
const RULES = [
  ["barricades", /(barricade|sandbag|jersey|traffic_cone|cone_)/i],
  ["debris", /(debris|rubble|broken|wreck)/i],
  ["crates", /(crate|barrel|drum|container|tire)/i],
  ["crates", /props_junk\//i],
  ["signs", /props_signs\//i],
  ["rooftop", /(watertower|roof|vent|antenna|hvac|ac_wall|aircon|chimney)/i],
  ["equipment", /props_equipment\//i],
  ["industrial", /(props_mill|props_industrial|generator|boiler|pipe|valve|pump)/i],
  ["interiors", /props_interiors\/|props_downtown\/.*(chair|table|bed|book|sofa|couch|cabinet|desk|shelf)/i],
  ["doors", /props_doors\//i],
  ["buildings", /props_buildings\//i],
  ["vehicles", /props_vehicles\//i],
  ["street", /props_street\//i],
  ["urban", /props_urban\//i],
  ["downtown", /props_downtown\//i],
  ["fairgrounds", /props_fairgrounds\//i],
  ["unique", /props_unique\//i],
  ["junk", /props_junk\//i],
  ["foliage", /props_foliage\/|props_vegetation\/|props_swamp\//i],
];

const scanReport = { game: GAME, generatedAt: new Date().toISOString(), sources: {}, added: {}, skipped: {}, sounds: {}, waterMaterials: [] };

function walkFiles(root, out = [], depth = 0) {
  if (depth > 6 || !existsSync(root)) return out;
  for (const name of readdirSync(root)) {
    const p = join(root, name);
    let st;
    try { st = statSync(p); } catch { continue; }
    if (st.isDirectory()) walkFiles(p, out, depth + 1);
    else out.push(p);
  }
  return out;
}

// 1) 全量模型（VPK + 磁盘 models 目录，磁盘优先覆盖）
const modelPaths = new Set();
try {
  const { files } = listVpk(DIR_VPK);
  scanReport.sources.vpk = DIR_VPK;
  scanReport.sources.vpkFiles = files.length;
  for (const f of files) if (/\.mdl$/i.test(f)) modelPaths.add(f);
} catch (e) {
  scanReport.vpkError = String(e.message);
  console.error(`⚠ 无法读取 VPK：${e.message}`);
}
for (const p of walkFiles(join(GAME, "models"))) {
  if (/\.mdl$/i.test(p)) modelPaths.add(p.replace(/\\/g, "/").replace(/^.*?left4dead2\//i, "").replace(/^models\//i, "models/"));
}
scanReport.sources.modelCandidates = modelPaths.size;

// 2) 已入库 / 黑名单
const existing = new Set(MATERIAL_WHITELIST);
let blocklist = [];
try { blocklist = JSON.parse(readFileSync(join(TOOL_DIR, "lib", "material-blocklist.json"), "utf8")); } catch {}
const blocked = new Set(blocklist.map((x) => (typeof x === "string" ? x : x.model)));

// 3) 分类 + 过滤 + 追加（每类最多 PER_CAT 个）
import { AUTO_ADDITIONS as PREV_ADDITIONS } from "./lib/material-pools-auto.mjs";
const additions = {};
for (const cat of Object.keys(MATERIAL_POOLS)) additions[cat] = [...(PREV_ADDITIONS[cat] || [])];
const reason = { badName: 0, blocked: 0, existing: 0, unknown: 0, empty: 0 };

// 继承旧池时也要过一遍黑名单和坏名过滤。
// 原因：黑名单是后期才补的，旧池里的条目不会经过下面的"新候选扫描"那一段，
// 于是 vbsp 每张图都刷 "prop_static using model ..., which must be used on a dynamic
// entity (i.e. prop_physics). Deleted."，模型被静默删掉、白占实体预算。
for (const cat of Object.keys(additions)) {
  additions[cat] = (additions[cat] || []).filter((p) => {
    const low = String(p).toLowerCase();
    if (blocked.has(low)) {
      reason.blocked++;
      scanReport.skipped[low] = "blocklist(动态实体误用)·继承清洗";
      return false;
    }
    if (BAD_RE.test(low)) { reason.badName++; return false; }
    return true;
  });
}
for (const raw of [...modelPaths].sort()) {
  const path = raw.toLowerCase();
  if (!/^models\//.test(path)) continue;
  if (existing.has(path)) { reason.existing++; continue; }
  if (blocked.has(path)) { reason.blocked++; scanReport.skipped[path] = "blocklist(动态实体误用)"; continue; }
  if (BAD_RE.test(path)) { reason.badName++; continue; }
  let cat = null;
  for (const [c, re] of RULES) if (re.test(path)) { cat = c; break; }
  if (!cat) { reason.unknown++; continue; }
  if (!MATERIAL_POOLS[cat]) { reason.unknown++; continue; }
  if ((additions[cat] || []).length >= PER_CAT) continue;
  if ((MATERIAL_POOLS[cat] || []).includes(path)) continue;
  additions[cat].push(path);
}
for (const [cat, arr] of Object.entries(additions)) {
  if (!arr.length) continue;
  scanReport.added[cat] = arr;
}
scanReport.reasons = reason;

// 4) 音效：扫描磁盘 sound/（L4D2 音效是 loose files，不在 VPK 目录里）
const soundRoot = join(GAME, "sound");
const sounds = { thunder: [], lightning: [], rain: [], storm: [] };
for (const f of walkFiles(soundRoot)) {
  const rel = f.replace(/\\/g, "/").split(/left4dead2\/sound\//i).pop();
  if (!/\.(wav|mp3)$/i.test(rel)) continue;
  const low = rel.toLowerCase();
  if (/weather\/thunderstorm\/|thunder_/.test(low)) sounds.thunder.push("sound/" + rel);
  if (/lightning/.test(low)) sounds.lightning.push("sound/" + rel);
  if (/rainscapes\/|(^|\/)rain|_rain_loop/.test(low)) sounds.rain.push("sound/" + rel);
  if (/storm|weather/.test(low)) sounds.storm.push("sound/" + rel);
}
for (const k of Object.keys(sounds)) sounds[k] = sounds[k].slice(0, 8);
scanReport.sounds = { ...sounds, soundFiles: walkFiles(soundRoot).length };

// 5) 水体材质：VPK 里 materials/liquids/*.vmt
try {
  const { files } = listVpk(DIR_VPK);
  scanReport.waterMaterials = files.filter((f) => /^materials\/liquids\/.*water.*\.vmt$/i.test(f))
    .map((f) => f.replace(/^materials\//, "").replace(/\.vmt$/i, "")).slice(0, 30);
} catch {}
if (!scanReport.waterMaterials.length) {
  for (const n of walkFiles(join(GAME, "materials", "liquids"))) {
    if (/water.*\.vmt$/i.test(n)) scanReport.waterMaterials.push("liquids/" + n.split(/[\\/]/).pop().replace(/\.vmt$/i, ""));
  }
}

// 6) 写自动入库模块
const auto = `// 自动生成：tool/auto-material-scan.mjs（第20批 P-11）— 勿手改，重跑扫描即可更新
// 生成时间：${scanReport.generatedAt}
export const AUTO_ADDITIONS = ${JSON.stringify(additions, null, 1)};

export const SOUND_POOLS = ${JSON.stringify(sounds, null, 1)};

export const WATER_MATERIALS = ${JSON.stringify(scanReport.waterMaterials, null, 1)};
`;
writeFileSync(join(TOOL_DIR, "lib", "material-pools-auto.mjs"), auto, "utf8");

// 7) 报告
const addedCount = Object.values(additions).reduce((a, b) => a + b.length, 0);
scanReport.summary = {
  addedModels: addedCount,
  addedByCategory: Object.fromEntries(Object.entries(additions).map(([k, v]) => [k, v.length])),
  whitelistBefore: MATERIAL_WHITELIST.length,
  whitelistAfter: MATERIAL_WHITELIST.length + addedCount,
  thunderSounds: sounds.thunder.length,
  lightningSounds: sounds.lightning.length,
  rainSounds: sounds.rain.length,
};
writeFileSync(OUT, JSON.stringify(scanReport, null, 1), "utf8");
console.log(`素材扫描完成：新增 ${addedCount} 个模型（白名单 ${MATERIAL_WHITELIST.length} → ${MATERIAL_WHITELIST.length + addedCount}）`);
console.log("分类新增：" + JSON.stringify(scanReport.summary.addedByCategory));
console.log(`音效：雷声 ${sounds.thunder.length} / 闪电 ${sounds.lightning.length} / 雨声 ${sounds.rain.length}（示例：${(sounds.thunder[0] || sounds.rain[0] || "无")})`);
console.log(`水体材质：${scanReport.waterMaterials.slice(0, 6).join(", ")}`);
console.log(`报告：${OUT}；自动池：tool/lib/material-pools-auto.mjs`);




