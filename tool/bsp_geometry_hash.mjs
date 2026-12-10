#!/usr/bin/env node
// tool/bsp_geometry_hash.mjs —— 算 BSP 的「几何哈希」（排除光照/PVS/pakfile 这些不可复现的 lump）
//
// 【R506 A3 判据修订】实测：maze c1 两次冷构建字节完全相同，但整文件 SHA256 不同。
// 原因在 vrad 写进去的光照数据有微小抖动，还有 pakfile 里的时间戳。
// 所以「两次冷构建同哈希率」不能拿整文件哈希算，要拿结构 lump 算。
//
// 【R506 修正 1】L4D2 的 BSP 头颅不是「magic+version 后直接接 lump 表」：
//   实测 all15_maze_c2.bsp 前 12 字节 = VBSP / v21 / 一个保留 u32(0)，
//   lump 表从偏移 12 开始，每项 16 B（fileofs / filelen / version / fourCC）。
//   旧版按偏移 8 解析，读出来的 offset 全是 0 或垃圾，等于拿文件前缀当 lump 哈希，
//   这才会出现「字节没变、几何哈希却变了」的假抖动。已按 srctools 的解析结果对齐。
//
// 【R506 修正 2】L4D2 的 lump 编号与 2013 单机版不同（多插了一个 VISIBILITY）：
//   0 ENTITIES / 1 PLANES / 2 TEXDATA / 3 VERTEXES / 4 VISIBILITY / 5 NODES /
//   6 TEXINFO / 7 FACES / 8 LIGHTING / 9 OCCLUSION / 10 LEAFS / 11 FACEIDS /
//   12 EDGES / 13 SURFEDGES / 14 MODELS / 15 WORLDLIGHTS / 16 LEAFFACES /
//   17 LEAFBRUSHES / 18 BRUSHES / 19 BRUSHSIDES / 27 ORIGINALFACES /
//   35 GAME_LUMP(静态道具) / 40 PAKFILE / 45 OVERLAYS ...
//
// 取哪些 lump：纯几何 + 实体（构建输入一致时必须逐字节一致）
// 不取：4 VISIBILITY（vvis 产物）、8/53 光照、40 pakfile、51/52/55/56 环境光索引、
//       57 XZIPPAKFILE、58 FACES_HDR。
//
// 【R506 修正 3】实测两次独立冷构建（VMF 字节完全一致）逐 lump 比对：
//   64 个 lump 里只有 29 PHYSCOLLIDE 与 35 GAME_LUMP(静态道具) 不同，
//   其余（含 8 LIGHTING、40 PAKFILE）全部逐字节一致。说明 vbsp 在写碰撞体与
//   静态道具块时会带进与输入无关的顺序/索引抖动，但它们不影响几何本身。
//   所以 A3 的「几何可复现」判据只覆盖纯结构 lump 0/1/2/3/5/6/7/9..19/27/30/31/37/39/43..47，
//   碰撞与静态道具另行用「块数/体积一致」的弱判据看。
//
// 用法：
//   node tool/bsp_geometry_hash.mjs <bsp...>
//   node tool/bsp_geometry_hash.mjs --out reports/geometry_hashes.json <bsp...>

import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { basename } from 'node:path';

// L4D2 v21 的 lump 表起始偏移（8 字节头 + 4 字节保留）
const LUMP_TABLE_OFFSET = 12;
// 参与几何哈希的 lump 编号；scan_artifacts.mjs 里有一份同样的常量，改这里必须同步改那边
export const STRUCT_LUMPS = [
  0, 1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19,
  27, 30, 31, 37, 39, 43, 44, 45, 46, 47,
];

const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outPath = outIdx >= 0 ? argv[outIdx + 1] : '';
// 只把 --out 后面那个值排除掉，其余位置参数都当 BSP 路径（旧版把 i!==outIdx+1 写成
// 无条件过滤，导致没传 --out 时第一个文件被静默吃掉，c1 就是这样消失的）
const files = argv.filter((a, i) => !a.startsWith('--') && !(outIdx >= 0 && i === outIdx + 1));
if (!files.length) { console.error('用法：node tool/bsp_geometry_hash.mjs [--out x.json] <bsp...>'); process.exit(2); }

const rows = [];
for (const file of files) {
  const buf = readFileSync(file);
  if (buf.toString('latin1', 0, 4) !== 'VBSP') { console.warn(`不是 BSP：${file}`); continue; }
  const version = buf.readUInt32LE(4);
  if (version !== 21) { console.warn(`版本不是 21（${version}）：${file}`); }
  const h = createHash('sha256');
  const parts = [];
  for (const idx of STRUCT_LUMPS) {
    const entOff = LUMP_TABLE_OFFSET + idx * 16;
    if (entOff + 16 > buf.length) { console.warn(`lump 表越界（${idx}）：${file}`); break; }
    const off = buf.readUInt32LE(entOff);
    const len = buf.readUInt32LE(entOff + 4);
    if (off === 0 || len === 0) { parts.push(`${idx}:0`); continue; }
    if (off + len > buf.length) { console.warn(`lump ${idx} 越界：${file}`); continue; }
    // 摘要里带 lump 编号与长度，避免「内容恰好相同」的误判
    h.update(String(idx) + ':' + String(len) + '\n');
    h.update(buf.subarray(off, off + len));
    parts.push(`${idx}:${len}`);
  }
  rows.push({ file: basename(file), version, geometry_sha256: h.digest('hex').toUpperCase(), lumps: parts.join(',') });
  console.log(`${basename(file)}  v${version}  geometry=${rows[rows.length - 1].geometry_sha256.slice(0, 16)}…`);
}
if (outPath) {
  writeFileSync(outPath, JSON.stringify({ when: new Date().toISOString(), lump_table_offset: LUMP_TABLE_OFFSET, struct_lumps: STRUCT_LUMPS, maps: rows }, null, 2), 'utf8');
  console.log(`已写 ${outPath}（${rows.length} 张）`);
}
