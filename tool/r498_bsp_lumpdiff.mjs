// tool\r498_bsp_lumpdiff.mjs —— 对比「编译产物」与「nav_generate 改写后」两份 BSP 的 lump 差异
//
// 为什么需要它：nav_generate 每次都会把 BSP 改写约 1.49 MB，导致首遍 NAV 与最终几何错配，
// 脚本必须跑第二遍。这一轮要把「那 1.49 MB 到底是什么」查清楚——只有查清楚，才可能做到单遍收敛。
//
// 用法：
//   node tool/r498_bsp_lumpdiff.mjs --a <原始.bsp> --b <改写后.bsp>
//
// 说明：只读，不写任何文件（除 stdout / 可选 --json 输出）。

import { readFileSync, writeFileSync } from "node:fs";

const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const A = arg("--a", ""), B = arg("--b", ""), JSONOUT = arg("--json", "");
if (!A || !B) { console.error("用法: --a <原始.bsp> --b <改写后.bsp> [--json out.json]"); process.exit(2); }

// BSP v21 头实测布局（本工程的 BSP 由 vbsp 生成，逐字段反推确认）：
//   +0 ident 'VBSP'   +4 version(=21)   +8 起 64 个 lump，每个 16 字节
//   lump 字段顺序是 {version, fileofs, filelen, charindex}，不是 SDK v20 的 {fileofs, filelen, version, charindex}
//   证据：lump 8 LIGHTING 的 fileofs=1,396,644 / filelen=3,840,176，与逐 lump 求 sha 的实测长度一致；
//         lump 0 ENTITIES filelen=19,155（合理性检查：实体文本 19 KB）。
const LUMP_NAMES = [
  "ENTITIES", "PLANES", "TEXDATA", "VERTEXES", "VISIBILITY", "NODES", "TEXINFO", "FACES",
  "LIGHTING", "OCCLUSION", "LEAFS", "FACEIDS", "EDGES", "SURFEDGES", "MODELS", "WORLDLIGHTS",
  "LEAF_FACES", "LEAF_BRUSHES", "BRUSHES", "BRUSH_SIDES", "AREAS", "AREA_PORTALS", "PORTALS",
  "CLUSTERS", "PORTALVERTS", "CLUSTER_PORTALS", "DISPLACEMENT_INFO", "ORIGINAL_FACES",
  "PHYSICS_DISPLACEMENT", "PHYSICS_COLLIDE", "VERTNORMALS", "VERTNORMAL_INDICES",
  "DISPLACEMENT_LIGHTMAP_ALPHAS", "DISPLACEMENT_VERTICES", "DISPLACEMENT_LIGHTMAP_SAMPLE_POSITIONS",
  "GAME_LUMP", "LEAF_WATER_DATA", "PRIMITIVES", "PRIMITIVE_VERTICES", "PRIMITIVE_INDICES",
  "PAKFILE", "CLIP_PORTAL_VERTICES", "CUBEMAPS", "TEXDATA_STRING_DATA", "TEXDATA_STRING_TABLE",
  "OVERLAYS", "LEAF_MIN_DIST_TO_WATER", "FACE_MACRO_TEXTURE_INFO", "DISPLACEMENT_TRIANGLES",
  "PHYSICS_COLLIDE_SURFACE", "WATER_OVERLAYS", "LEAF_AMBIENT_INDEX_HDR", "LEAF_AMBIENT_INDEX",
  "LIGHTING_HDR", "WORLD_LIGHTS_HDR", "LEAF_AMBIENT_LIGHTING_HDR", "LEAF_AMBIENT_LIGHTING",
  "XZIP_PAKFILE", "FACES_HDR", "MAP_FLAGS", "OVERLAY_FADES", "UNUSED_63",
];

function readHeader(buf) {
  const ident = buf.readInt32LE(0), version = buf.readInt32LE(4);
  const lumps = [];
  for (let i = 0; i < 64; i++) {
    const base = 8 + i * 16;
    lumps.push({
      i,
      name: LUMP_NAMES[i] || `LUMP_${i}`,
      version: buf.readInt32LE(base + 0),
      offset: buf.readInt32LE(base + 4),
      len: buf.readInt32LE(base + 8),
      charindex: buf.readInt32LE(base + 12),
    });
  }
  return { ident, version, lumps };
}

const bufA = readFileSync(A), bufB = readFileSync(B);
const hA = readHeader(bufA), hB = readHeader(bufB);

console.log(`A = ${A}  (${bufA.length} B)`);
console.log(`B = ${B}  (${bufB.length} B)`);
console.log(`体积差 = ${bufB.length - bufA.length} B`);
console.log(`ident=0x${hA.ident.toString(16)} / 0x${hB.ident.toString(16)}  version=${hA.version} / ${hB.version}`);
console.log("");
console.log("lump                       A.len        B.len         Δlen       Δoff   备注");
console.log("-".repeat(96));

const rows = [];
for (let i = 0; i < 64; i++) {
  const a = hA.lumps[i], b = hB.lumps[i];
  const dl = b.len - a.len;
  const doff = b.offset - a.offset;
  if (a.len === 0 && b.len === 0) continue;         // 两边都空，跳过
  const changed = dl !== 0 || doff !== 0 || a.version !== b.version;
  rows.push({ i, name: a.name, aLen: a.len, bLen: b.len, dLen: dl, dOff: doff, changed });
  console.log(
    `${String(i).padStart(2)} ${a.name.padEnd(22)} ${String(a.len).padStart(10)} ${String(b.len).padStart(12)} `
    + `${String(dl).padStart(9)} ${String(doff).padStart(8)}   ${changed ? "*" : ""}`
  );
}
console.log("-".repeat(96));

// 两份文件的 lump 长度全相同 → 说明只是「重排/重打包」，内容没增删
const sameLens = rows.every((r) => r.dLen === 0);
console.log(sameLens ? "结论：所有 lump 长度一致 → 只重排了偏移（重打包），没有新增数据。" : "结论：存在 lump 长度变化，见上表 * 行。");

// 逐 lump 内容比对（只在长度相同时才做），找出真正被改写的 lump
if (sameLens) {
  const crypto = await import("node:crypto");
  const changed = [];
  for (const r of rows) {
    const a = hA.lumps[r.i], b = hB.lumps[r.i];
    if (a.len === 0) continue;
    const ha = crypto.createHash("sha1").update(bufA.subarray(a.offset, a.offset + a.len)).digest("hex");
    const hb = crypto.createHash("sha1").update(bufB.subarray(b.offset, b.offset + b.len)).digest("hex");
    if (ha !== hb) changed.push(`${r.i} ${r.name} (${a.len} B) sha ${ha.slice(0, 8)} → ${hb.slice(0, 8)}`);
  }
  console.log("");
  console.log("内容被改写的 lump：" + (changed.length ? "" : "无"));
  changed.forEach((s) => console.log("  " + s));
}

if (JSONOUT) {
  writeFileSync(JSONOUT, JSON.stringify({ A, B, sizeA: bufA.length, sizeB: bufB.length, rows }, null, 2), "utf8");
  console.log("\nJSON 已写：" + JSONOUT);
}
