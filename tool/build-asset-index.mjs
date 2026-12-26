// tool/build-asset-index.mjs —— 扫描官方素材，建立"材质齐全"的可用模型索引
//
// 为什么需要：L4D2 的 VPK 里模型很多，但有些引用材质不在包内（例如 urban_tree01），
// 直接用到地图里会显示紫黑格。这里逐个解析 MDL、核对 materials/*.vmt 是否存在，
// 只把"确认可用"的模型写进索引，供生成器大量调用官方素材。
//
// 用法：node tool/build-asset-index.mjs [--out tool/asset-index.json]
// 【R645】默认输出改为入库的 canonical 索引 tool/asset-index.json（由 script 目录定位，不依赖当前工作目录）；
// coord2map 以该文件为确定性输入，重新扫描后请核对差异再提交，避免生成结果随未跟踪缓存漂移。

import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { writeFileSync, mkdirSync } from "node:fs";
import { listVpk, extractFile } from "./lib/vpk.mjs";

const GAME = process.env.L4D2_DIR || "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const DIR_VPK = join(GAME, "left4dead2", "pak01_dir.vpk");
const args = process.argv.slice(2);
const outIdx = args.indexOf("--out");
const OUT = outIdx >= 0 ? args[outIdx + 1] : join(dirname(fileURLToPath(import.meta.url)), "asset-index.json");

const SCAN_DIRS = [
  "models/props_urban/", "models/props_street/", "models/props_buildings/", "models/props_fairgrounds/",
  "models/props_downtown/", "models/props_misc/", "models/props_vehicles/", "models/props_foliage/",
  "models/props_junk/", "models/props_equipment/", "models/props_signs/", "models/props_interiors/",
  "models/props_crates/", "models/props_unique/", "models/props_ambient/", "models/props_outdoor/",
];

const CATEGORIES = {
  bench: /bench|seat/i,
  trash: /trash|garbage|ashtray|dumpster|bin[0-9_]|rubbish/i,
  hydrant: /hydrant/i,
  light: /streetlight|trafficlight|lamppost|lamp_post|streetlamp/i,
  planter: /planter|flower_pot|pot_large|pot_square|pots01/i,
  sign: /sign_street|sign_park|sign_stop|sign_slow|sign_road|signs\//i,
  fence: /fence|barrier|bollard|railing/i,
  shelter: /bus_stop|booth|shelter|phone/i,
  car: /car[0-9_]|sedan|police_car|van[0-9_]|pickup|suv|taxi/i,
  crate: /crate|barrel|drum|pallet|cone[0-9_]|sandbag/i,
  tree: /props_foliage\/.*tree|props_foliage\/.*bush|props_foliage\/.*fern|props_foliage\/.*grass/i,
  plant: /props_foliage\/.*palm|props_foliage\/.*plant|props_foliage\/.*pot/i,
  rock: /rock|boulder|rubble_stone/i,
};

const { files } = listVpk(DIR_VPK);
const vmtSet = new Set(files.filter((f) => f.endsWith(".vmt")).map((f) => f.toLowerCase()));
const rd = (b, o) => { let e = o; while (e < b.length && b[e] !== 0) e++; return b.toString("utf8", o, e); };

/** 解析 MDL 的材质路径（nameindex 相对 texture 结构自身） */
function mdlMaterials(buf) {
  if (buf.length < 220 || buf.toString("ascii", 0, 4) !== "IDST") return null;
  const numTex = buf.readInt32LE(204);
  const offTex = buf.readInt32LE(208);
  const numCd = buf.readInt32LE(212);
  const offCd = buf.readInt32LE(216);
  if (numTex <= 0 || numTex > 64 || numCd < 0 || numCd > 8) return null;
  const cds = [];
  for (let i = 0; i < numCd; i++) {
    const so = buf.readInt32LE(offCd + i * 4);
    if (so <= 0 || so >= buf.length) return null;
    cds.push(rd(buf, so).replace(/\\/g, "/").replace(/\/+$/, ""));
  }
  const texs = [];
  for (let i = 0; i < numTex; i++) {
    const base = offTex + i * 64;
    const nameOff = buf.readInt32LE(base);
    texs.push(rd(buf, base + nameOff));
  }
  const mats = [];
  for (const cd of cds.length ? cds : [""]) {
    for (const t of texs) if (t) mats.push(`materials/${cd ? cd + "/" : ""}${t}.vmt`.toLowerCase());
  }
  return mats;
}

const candidates = files.filter((f) => f.endsWith(".mdl") && SCAN_DIRS.some((d) => f.startsWith(d)));
console.log(`扫描 ${candidates.length} 个模型…`);

const index = {};
for (const k of Object.keys(CATEGORIES)) index[k] = [];
const rejected = [];
let checked = 0;

for (const mdl of candidates) {
  if (/gib|_ref|physics|joint|wreck|debris|broken|anim|_end|card|deadbody|corpse/i.test(mdl)) continue;
  const r = extractFile(DIR_VPK, mdl);
  if (!r) continue;
  const mats = mdlMaterials(r.data);
  checked++;
  if (!mats || mats.length === 0) { rejected.push([mdl, "无材质信息"]); continue; }
  const missing = mats.filter((m) => !vmtSet.has(m));
  if (missing.length) { rejected.push([mdl, "缺 " + missing.length]); continue; }
  for (const [cat, re] of Object.entries(CATEGORIES)) {
    if (re.test(mdl)) { index[cat].push(mdl); break; }
  }
}

const total = Object.values(index).reduce((n, a) => n + a.length, 0);
console.log(`解析 ${checked} 个，可用 ${total} 个，剔除 ${rejected.length} 个（材质缺失等）`);
for (const [k, v] of Object.entries(index)) console.log(`  ${k}: ${v.length}`);

mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(OUT, JSON.stringify({ generatedAt: new Date().toISOString(), counts: Object.fromEntries(Object.entries(index).map(([k, v]) => [k, v.length])), index, rejected: rejected.slice(0, 200) }, null, 1), "utf8");
console.log(`\n已写出索引：${OUT}`);
