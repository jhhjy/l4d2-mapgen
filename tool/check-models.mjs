// tool/check-models.mjs —— 检查 MDL 模型引用的材质是否齐全（避免 Hammer++/游戏里紫黑格）
//
// 原理：MDL v49 头部记录 cdmaterials（材质目录）与 textures（材质名），
//       完整材质路径 = materials/<cdmaterial>/<texture>.vmt。
//       逐一在游戏 VPK 里查找；缺失则说明该模型会显示紫黑格。
//
// 用法：
//   node tool/check-models.mjs models/props_urban/bench01.mdl [...]
//   node tool/check-models.mjs --scan models/props_urban/     # 扫描某目录前缀下的全部模型
//   node tool/check-models.mjs --scan models/props_urban/ --json tool/.cache/models-ok.json

import { join } from "node:path";
import { writeFileSync, mkdirSync } from "node:fs";
import { listVpk, extractFile } from "./lib/vpk.mjs";

const GAME = process.env.L4D2_DIR || "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const DIR_VPK = join(GAME, "left4dead2", "pak01_dir.vpk");

const args = process.argv.slice(2);
const scanIdx = args.indexOf("--scan");
const jsonIdx = args.indexOf("--json");
const scanPrefix = scanIdx >= 0 ? args[scanIdx + 1] : null;
const jsonOut = jsonIdx >= 0 ? args[jsonIdx + 1] : null;
const models = scanIdx >= 0 ? [] : args.filter((a) => !a.startsWith("--") && !a.startsWith("models/") === false && a.endsWith(".mdl"));

const { files } = listVpk(DIR_VPK);
const vmtSet = new Set(files.filter((f) => f.endsWith(".vmt")).map((f) => f.toLowerCase()));

function readStr(buf, off) {
  let e = off;
  while (e < buf.length && buf[e] !== 0) e++;
  return buf.toString("utf8", off, e);
}

/** 解析 MDL，返回 { materials: [...], modelName } */
function parseMdl(buf) {
  if (buf.toString("ascii", 0, 4) !== "IDST") return null;
  const numCd = buf.readInt32LE(212);
  const offCd = buf.readInt32LE(216);
  const numTex = buf.readInt32LE(204);
  const offTex = buf.readInt32LE(208);
  const cds = [];
  for (let i = 0; i < numCd; i++) {
    const strOff = buf.readInt32LE(offCd + i * 4);
    cds.push(readStr(buf, strOff).replace(/\\/g, "/").replace(/^\/+|\/+$/g, ""));
  }
  const names = [];
  for (let i = 0; i < numTex; i++) {
    const texBase = offTex + i * 64; // mstudiotexture_t 至少 64 字节
    const nameOff = buf.readInt32LE(texBase);
    names.push(readStr(buf, nameOff));
  }
  const mats = [];
  for (const cd of cds) {
    for (const n of names) {
      const p = `materials/${cd ? cd + "/" : ""}${n}.vmt`.toLowerCase();
      mats.push(p);
    }
  }
  return { materials: [...new Set(mats)] };
}

function checkModel(path) {
  const r = extractFile(DIR_VPK, path);
  if (!r) return { path, ok: false, reason: "模型文件不存在" };
  const parsed = parseMdl(r.data);
  if (!parsed) return { path, ok: false, reason: "不是有效 MDL" };
  const missing = parsed.materials.filter((m) => !vmtSet.has(m));
  return { path, ok: missing.length === 0, materials: parsed.materials.length, missing };
}

let list = models;
if (scanPrefix) {
  list = files.filter((f) => f.startsWith(scanPrefix) && f.endsWith(".mdl"));
}
if (!list.length) {
  console.error("用法：node tool/check-models.mjs <模型路径...> | --scan <目录前缀> [--json out]");
  process.exit(2);
}

console.log(`检查 ${list.length} 个模型（${scanPrefix ? "扫描 " + scanPrefix : "指定列表"}）…`);
const ok = [];
const bad = [];
for (const m of list) {
  const r = checkModel(m);
  if (r.ok) ok.push(m);
  else bad.push(r);
}
console.log(`\n✅ 材质齐全：${ok.length}`);
console.log(`❌ 材质缺失：${bad.length}`);
for (const b of bad.slice(0, 15)) {
  console.log(`  ${b.path}  (缺 ${b.missing ? b.missing.length : "?"}: ${(b.missing || [b.reason]).slice(0, 2).join(", ")})`);
}
console.log("\n可用模型（前 60）：");
for (const m of ok.slice(0, 60)) console.log("  " + m);

if (jsonOut) {
  mkdirSync(join(jsonOut, ".."), { recursive: true });
  writeFileSync(jsonOut, JSON.stringify({ ok, bad: bad.map((b) => b.path) }, null, 2), "utf8");
  console.log(`\n已写出：${jsonOut}`);
}
