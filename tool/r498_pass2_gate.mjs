// tool\r498_pass2_gate.mjs —— 判定「nav_generate 之后到底需不需要再跑第二遍」
//
// 背景（R498 实测结论）：
//   nav_generate 首次运行会把 BSP 从 10,513,300 B 改写成 12,005,088 B（Δ+1,491,788 B）。
//   逐 lump 对比证明：**只有 lump 40 PAKFILE 变了**（265,273 → 1,757,064 B），
//   其余 63 个 lump 的长度全部一字不差，几何/Lightmap/Vis/实体全都没动；
//   新增内容是一包 cfg/scripts 资源清单（cpu_level_*.ekv、dsp_presets.txt、instructor_lessons.txt 等），
//   属于引擎「把地图依赖的配置脚本塞进内嵌 pak」的行为，与导航几何无关。
//   同时实测：第一遍写出的 .nav 头部 bspSize 字段已经是 12,005,088（= 改写后的最终值），
//   也就是说「首遍 NAV 与最终几何错配」这个假设在本图族上不成立。
//
// 因此本工具把「是否需要第二遍」变成一个可计算的判定：
//   ① 除 PAKFILE 外的 63 个 lump 长度与内容都相同  → 几何未变
//   ② NAV 头部记录的 bspSize == 改写后 BSP 的实际大小 → 头部已对齐
//   两条同时成立 → 第二遍没有几何意义，可以跳过（省一整轮游戏启动 + nav_generate）。
//
// 用法：
//   node tool/r498_pass2_gate.mjs --before <改前.bsp> --after <改后.bsp> --nav <生成的.nav>
// 退出码：0 = 可跳过第二遍；3 = 需要第二遍（并打印原因）

import { readFileSync } from "node:fs";
import * as crypto from "node:crypto";

const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const BEFORE = arg("--before", ""), AFTER = arg("--after", ""), NAV = arg("--nav", "");
if (!BEFORE || !AFTER || !NAV) {
  console.error("用法: --before <改前.bsp> --after <改后.bsp> --nav <nav>");
  process.exit(2);
}

const LUMP_NAMES = {
  0: "ENTITIES", 1: "PLANES", 2: "TEXDATA", 3: "VERTEXES", 4: "VISIBILITY", 5: "NODES",
  6: "TEXINFO", 7: "FACES", 8: "LIGHTING", 9: "OCCLUSION", 10: "LEAFS", 11: "FACEIDS",
  12: "EDGES", 13: "SURFEDGES", 14: "MODELS", 15: "WORLDLIGHTS", 16: "LEAF_FACES",
  17: "LEAF_BRUSHES", 18: "BRUSHES", 19: "BRUSH_SIDES", 20: "AREAS", 21: "AREA_PORTALS",
  22: "PORTALS", 23: "CLUSTERS", 24: "PORTALVERTS", 25: "CLUSTER_PORTALS",
  26: "DISPLACEMENT_INFO", 27: "ORIGINAL_FACES", 28: "PHYSICS_DISPLACEMENT",
  29: "PHYSICS_COLLIDE", 30: "VERTNORMALS", 31: "VERTNORMAL_INDICES",
  32: "DISPLACEMENT_LIGHTMAP_ALPHAS", 33: "DISPLACEMENT_VERTICES",
  34: "DISPLACEMENT_LIGHTMAP_SAMPLE_POSITIONS", 35: "GAME_LUMP", 36: "LEAF_WATER_DATA",
  37: "PRIMITIVES", 38: "PRIMITIVE_VERTICES", 39: "PRIMITIVE_INDICES", 40: "PAKFILE",
  41: "CLIP_PORTAL_VERTICES", 42: "CUBEMAPS", 43: "TEXDATA_STRING_DATA",
  44: "TEXDATA_STRING_TABLE", 45: "OVERLAYS", 46: "LEAF_MIN_DIST_TO_WATER",
  47: "FACE_MACRO_TEXTURE_INFO", 48: "DISPLACEMENT_TRIANGLES", 49: "PHYSICS_COLLIDE_SURFACE",
  50: "WATER_OVERLAYS", 51: "LEAF_AMBIENT_INDEX_HDR", 52: "LEAF_AMBIENT_INDEX",
  53: "LIGHTING_HDR", 54: "WORLD_LIGHTS_HDR", 55: "LEAF_AMBIENT_LIGHTING_HDR",
  56: "LEAF_AMBIENT_LIGHTING", 57: "XZIP_PAKFILE", 58: "FACES_HDR", 59: "MAP_FLAGS",
  60: "OVERLAY_FADES", 61: "UNUSED_61", 62: "UNUSED_62", 63: "UNUSED_63",
};

// 读 BSP 头：lump 字段顺序 {version, fileofs, filelen, charindex}（v21，实测反推见 r498_bsp_lumpdiff.mjs）
function lumpsOf(buf) {
  const out = [];
  for (let i = 0; i < 64; i++) {
    const b = 8 + i * 16;
    out.push({ i, name: LUMP_NAMES[i] || `LUMP_${i}`, ver: buf.readInt32LE(b), off: buf.readInt32LE(b + 4), len: buf.readInt32LE(b + 8) });
  }
  return out;
}

const a = readFileSync(BEFORE), b = readFileSync(AFTER), nav = readFileSync(NAV);
const la = lumpsOf(a), lb = lumpsOf(b);

const reasons = [];
let geoChanged = 0;

// ① 逐个 lump 比对（PAKFILE=40 与它的 zip 版 57 单独放行：它们只是「地图依赖文件包」，不参与几何）
for (let i = 0; i < 64; i++) {
  const x = la[i], y = lb[i];
  const skip = (i === 40 || i === 57);
  if (x.len !== y.len) {
    if (skip) continue;
    reasons.push(`lump ${i} ${x.name} 长度变化 ${x.len} → ${y.len}`);
    geoChanged++;
    continue;
  }
  if (x.len === 0) continue;
  const ha = crypto.createHash("sha1").update(a.subarray(x.off, x.off + x.len)).digest("hex");
  const hb = crypto.createHash("sha1").update(b.subarray(y.off, y.off + y.len)).digest("hex");
  if (ha !== hb) {
    if (skip) continue;
    reasons.push(`lump ${i} ${x.name} 内容变化（长度同为 ${x.len}）`);
    geoChanged++;
  }
}

// ② NAV 头部 bspSize 是否等于改写后 BSP 的实际大小
//    NAV v16 头：+0 magic(0xFEEDFACE) +4 version(16) +8 ?(=14) +12 bspSize
const navMagic = nav.readUInt32LE(0), navVer = nav.readUInt32LE(4), navBspSize = nav.readUInt32LE(12);
const sizeAligned = navBspSize === b.length;

console.log(`改前 BSP = ${a.length} B`);
console.log(`改后 BSP = ${b.length} B   (Δ = ${b.length - a.length})`);
console.log(`NAV       = ${nav.length} B   magic=${navMagic} ver=${navVer} 头部 bspSize=${navBspSize}`);
console.log(`① 除 PAKFILE 外的几何 lump：${geoChanged === 0 ? "全部一致" : geoChanged + " 个变化"}`);
console.log(`② NAV 头部 bspSize == 改写后 BSP 大小：${sizeAligned}`);
if (reasons.length) { console.log("变化明细："); reasons.slice(0, 20).forEach((r) => console.log("  - " + r)); }

const canSkip = geoChanged === 0 && sizeAligned;
console.log("");
if (canSkip) {
  console.log("VERDICT=SKIP_PASS2   几何未变且 NAV 头部已对齐，第二遍无意义（省一整轮启动 + nav_generate）");
  process.exit(0);
} else {
  console.log("VERDICT=NEED_PASS2   " + (!sizeAligned ? "NAV 头部 bspSize 未对齐；" : "") + (geoChanged ? "几何 lump 有变化；" : ""));
  process.exit(3);
}
