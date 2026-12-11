#!/usr/bin/env node
// =============================================================================
// bsp_ldr_to_hdr.mjs —— 把 BSP 里的 LDR 光照块复制到对应 HDR 块（R507 提速）
//
// 背景：实测 15 张现役图的 LIGHTING 与 LIGHTING_HDR 字节完全相同，
// vrad -fast -both 等于把同一份光照算了两遍（每遍约 28–47 秒）。
// 先跑 vrad -fast -LDR 只算一遍，再用本工具把 HDR 块用 LDR 块补齐，
// 输出与 -both 的光照数据逐字节一致；若某张图的 HDR 块本来就不等于 LDR，
// 本工具会拒绝复制（--check 返回 1），调用方应回退到 -both 重跑。
//
// 复制映射（L4D2 编号）：
//   FACES 7                -> FACES_HDR 58
//   LIGHTING 8             -> LIGHTING_HDR 53
//   WORLDLIGHTS 15         -> WORLDLIGHTS_HDR 54
//   LEAF_AMBIENT_INDEX 52  -> LEAF_AMBIENT_INDEX_HDR 51
//   LEAF_AMBIENT_LIGHTING 56 -> LEAF_AMBIENT_LIGHTING_HDR 55
//
// 用法：
//   node tool/bsp_ldr_to_hdr.mjs --check <bsp>
//   node tool/bsp_ldr_to_hdr.mjs --apply <bsp>
// =============================================================================

import { readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { createHash } from 'node:crypto';

// L4D2 BSP v21：lump 表从偏移 12 开始，每项 16 字节
const LUMP_TABLE_OFFSET = 12;
const LUMP_COUNT = 64;
const LUMP_ENTRY_SIZE = 16;

// [LDR lump 编号, HDR lump 编号]
const PAIRS = [
  [7, 58],   // FACES -> FACES_HDR
  [8, 53],   // LIGHTING -> LIGHTING_HDR
  [15, 54],  // WORLDLIGHTS -> WORLDLIGHTS_HDR
  [52, 51],  // LEAF_AMBIENT_INDEX -> LEAF_AMBIENT_INDEX_HDR
  [56, 55],  // LEAF_AMBIENT_LIGHTING -> LEAF_AMBIENT_LIGHTING_HDR
];

// 严格块：这三块如果有非空且不同的 HDR 数据，说明该图确实有独立 HDR 光照，不能强补。
// 环境光两块（51/55）在 -LDR 空 BSP 上会以 HDR 低精度格式先写一份，
// 但 -both 的最终结果与 LDR 块相同，因此允许用 LDR 块覆盖。
const STRICT_LDR = new Set([7, 8, 15]);

// HDR 块的「数据版本字」（lump 表 off+12 的 fourCC）必须写 HDR 自己的值，
// 不能跟着 LDR 数据一起搬——R507 首版就是照搬，结果 15 张图进游戏直接
//   Host_Error: Invalid worldlight lump version!  被顶回主菜单（R511 实测）。
// 取值来源：5 张 -both 时代、游戏内能加载的成品 BSP（cruise r474a c1/c2/c3、r498 c2/c3）
// 逐张读表，51/53/54/55/58 五块完全一致；57 是弃用块（XZIPPAKFILE），
// vbsp 写 0，而 -both 产物恒写 1，按后者对齐。
const HDR_FOURCC = new Map([[51, 0], [53, 1], [54, 1], [55, 1], [58, 0]]);
const EMPTY_FOURCC = new Map([[57, 1]]);

// 检查 HDR 块的版本字是否已经是引擎期望值；返回不匹配清单
function checkHdrVersions(entries) {
  const bad = [];
  for (const [idx, want] of HDR_FOURCC) {
    const got = entries[idx].fourcc.charCodeAt(0);
    if (got !== want) bad.push({ lump: idx, want, got });
  }
  return bad;
}

function strictConflict(diffs) {
  return diffs.some((d) => STRICT_LDR.has(d.ldr) && d.hdr_len > 0);
}

function sha(buf) {
  return createHash('sha256').update(buf).digest('hex').slice(0, 12);
}

function readLumps(buf) {
  if (buf.toString('latin1', 0, 4) !== 'VBSP') throw new Error('不是 VBSP 文件');
  const version = buf.readUInt32LE(4);
  if (version !== 21) throw new Error(`BSP 版本不是 v21：${version}`);
  const entries = [];
  for (let i = 0; i < LUMP_COUNT; i++) {
    const off = LUMP_TABLE_OFFSET + i * LUMP_ENTRY_SIZE;
    entries.push({
      index: i,
      offset: buf.readUInt32LE(off),
      length: buf.readUInt32LE(off + 4),
      version: buf.readUInt32LE(off + 8),
      fourcc: buf.toString('latin1', off + 12, off + 16),
    });
  }
  return { version, entries };
}

function lumpData(buf, entry) {
  if (entry.length === 0) return Buffer.alloc(0);
  return buf.subarray(entry.offset, entry.offset + entry.length);
}

// 检查当前文件里每对 LDR/HDR 是否已经相同；返回不一致列表
function checkPairs(buf, entries) {
  const diffs = [];
  for (const [ldr, hdr] of PAIRS) {
    const a = lumpData(buf, entries[ldr]);
    const b = lumpData(buf, entries[hdr]);
    if (!a.equals(b)) {
      diffs.push({
        ldr, hdr,
        ldr_len: a.length, hdr_len: b.length,
        ldr_sha: sha(a), hdr_sha: sha(b),
      });
    }
  }
  return diffs;
}

// 重建 BSP：按 lump 编号顺序重新排布，4 字节对齐，目标 HDR 块用 LDR 数据替换
function rebuildWithHdr(buf, entries) {
  const header = buf.subarray(0, LUMP_TABLE_OFFSET);
  const table = Buffer.alloc(LUMP_COUNT * LUMP_ENTRY_SIZE);
  const chunks = [];
  let offset = LUMP_TABLE_OFFSET + table.length;

  // 找出需要替换的 HDR lump 集合
  const replaceMap = new Map(PAIRS.map(([ldr, hdr]) => [hdr, ldr]));

  for (const entry of entries) {
    let data = lumpData(buf, entry);
    let dataVersion = entry.version;
    let dataFourcc = entry.fourcc;

    if (replaceMap.has(entry.index)) {
      const srcIndex = replaceMap.get(entry.index);
      const src = entries[srcIndex];
      data = lumpData(buf, src);
      dataVersion = src.version;
      // 关键：版本字取 HDR 块自己的期望值，不能照抄 LDR 的（否则引擎按错版本解析）
      const want = HDR_FOURCC.get(entry.index);
      dataFourcc = Buffer.from([want, 0, 0, 0]).toString('latin1');
    }
    // 弃用块 XZIPPAKFILE：与 -both 产物对齐，空表也写版本 1
    if (EMPTY_FOURCC.has(entry.index)) {
      const want = EMPTY_FOURCC.get(entry.index);
      dataFourcc = Buffer.from([want, 0, 0, 0]).toString('latin1');
    }

    // 空 lump 保持 offset=0/len=0，和 Valve 的写法一致
    if (data.length === 0) {
      const off = entry.index * LUMP_ENTRY_SIZE;
      table.writeUInt32LE(0, off);
      table.writeUInt32LE(0, off + 4);
      table.writeUInt32LE(dataVersion, off + 8);
      table.write(dataFourcc, off + 12, 4, 'latin1');
      continue;
    }

    // 4 字节对齐
    const pad = (4 - (offset % 4)) % 4;
    if (pad > 0) {
      chunks.push(Buffer.alloc(pad));
      offset += pad;
    }

    const off = entry.index * LUMP_ENTRY_SIZE;
    table.writeUInt32LE(offset, off);
    table.writeUInt32LE(data.length, off + 4);
    table.writeUInt32LE(dataVersion, off + 8);
    table.write(dataFourcc, off + 12, 4, 'latin1');
    chunks.push(data);
    offset += data.length;
  }

  return Buffer.concat([header, table, ...chunks]);
}

// 【R516 修复】重排后必须回填 game lump（lump 35，静态道具 prps/prpd）的内部绝对偏移。
// 为什么：lump 按编号重新排布后，原本在 lightmap 之后的 lump 整体前移了（本次构建里
//   前移 60 万～190 万字节不等）；lump 表里的 offset 我们已经重算，但 game lump 内部
//   条目（GameLump_t.fileofs）仍是重排前的绝对偏移。引擎按旧偏移去读静态道具模型名，
//   读到的是 lightmap 字节，模型名解析成空串，于是
//   CModelLoader::FindModel: NULL name 直接 Sys_Error（R516 实测：15/15 图必崩）。
// 做法：game lump 的数据区紧跟条目表，按条目长度顺次推算真实位置并回填。
function fixGameLumpOffsets(out) {
  const tableOff = LUMP_TABLE_OFFSET + 35 * LUMP_ENTRY_SIZE;
  const lumpOff = out.readUInt32LE(tableOff);
  const lumpLen = out.readUInt32LE(tableOff + 4);
  if (lumpOff === 0 || lumpLen < 4) return { patched: 0, entries: 0 };
  const count = out.readInt32LE(lumpOff);
  if (count < 0 || count > 16) return { patched: 0, entries: count };
  let cursor = lumpOff + 4 + 16 * count;
  let patched = 0;
  for (let i = 0; i < count; i++) {
    const pos = lumpOff + 4 + 16 * i;
    const oldOfs = out.readInt32LE(pos + 8);
    const len = out.readInt32LE(pos + 12);
    if (oldOfs !== cursor) {
      out.writeInt32LE(cursor, pos + 8);
      patched++;
    }
    cursor += len;
  }
  if (cursor > lumpOff + lumpLen || cursor > out.length) {
    throw new Error(`game lump 条目越界：${cursor} > ${lumpOff + lumpLen}`);
  }
  return { patched, entries: count };
}

function main() {
  const args = process.argv.slice(2);
  const checkOnly = args.includes('--check');
  const apply = args.includes('--apply');
  const ensure = args.includes('--ensure');
  const bspPath = args.find((a) => !a.startsWith('--'));
  if (!bspPath || (!checkOnly && !apply && !ensure)) {
    console.error('用法：node tool/bsp_ldr_to_hdr.mjs --check|--apply|--ensure <bsp>');
    process.exit(2);
  }

  const buf = readFileSync(bspPath);
  const { entries } = readLumps(buf);
  const diffs = checkPairs(buf, entries);
  const hdrBad = checkHdrVersions(entries);

  if (checkOnly) {
    // 三种状态：
    //   equal      ：LDR/HDR 已经相同且版本字正确，无需处理
    //   fillable   ：严格块（faces/lighting/worldlights）的 HDR 为空，可安全补齐
    //   conflict   ：严格块的 HDR 非空且不同，说明这张图有独立 HDR 数据，必须回退 -both
    const conflict = strictConflict(diffs);
    const fillable = diffs.length > 0 && !conflict;
    const status = (diffs.length === 0 && hdrBad.length === 0) ? 'equal' : (fillable ? 'fillable' : 'conflict');
    console.log(JSON.stringify({ file: basename(bspPath), status, header_ok: hdrBad.length === 0, hdr_bad: hdrBad, diffs }, null, 2));
    process.exit(conflict ? 1 : 0);
  }

  // ensure = 构建链用的幂等入口：
  //   数据已相同且版本字正确 -> 直接返回 0，不重写文件；
  //   可补齐 / 只需修版本字 -> 重写后返回 0；
  //   有独立 HDR -> 返回 1，调用方回退 vrad -both。
  // 注意：R507 首版只比数据不比版本字，导致「数据一致但版本字错」的文件被当成合格，
  // 这里必须把 hdrBad 一起纳入幂等判据。
  if (ensure && diffs.length === 0 && hdrBad.length === 0) {
    console.log(JSON.stringify({ file: basename(bspPath), status: 'equal', applied: false }, null, 2));
    process.exit(0);
  }

  // apply / ensure 只处理两种情况：已经相同（只修版本字）或严格块的 HDR 为空（安全补齐）。
  // 严格块 HDR 非空且不同时拒绝，避免把有独立 HDR 光照的图悄悄改成 LDR。
  if (strictConflict(diffs)) {
    console.log(JSON.stringify({ file: basename(bspPath), applied: false, reason: 'HDR 光照块非空且与 LDR 不同，拒绝复制', diffs }, null, 2));
    process.exit(1);
  }

  const out = rebuildWithHdr(buf, entries);
  // 重排后回填 game lump 内部绝对偏移（否则静态道具表读歪 -> FindModel NULL name 崩图）
  const gamelump = fixGameLumpOffsets(out);
  writeFileSync(bspPath, out);

  // 写完立刻回读校验：五对 LDR/HDR 必须逐字节相同，且 HDR 版本字必须落到期望值
  const outBuf = readFileSync(bspPath);
  const outEntries = readLumps(outBuf).entries;
  const outDiffs = checkPairs(outBuf, outEntries);
  const outHdrBad = checkHdrVersions(outEntries);
  if (outDiffs.length > 0 || outHdrBad.length > 0) {
    console.error(JSON.stringify({ file: basename(bspPath), applied: false, reason: '补齐后校验失败', diffs: outDiffs, hdr_bad: outHdrBad }, null, 2));
    process.exit(1);
  }

  console.log(JSON.stringify({
    file: basename(bspPath),
    applied: true,
    verified: true,
    repaired_version_only: diffs.length === 0,
    before_bytes: buf.length,
    after_bytes: out.length,
    gamelump,
    copied_pairs: PAIRS,
  }, null, 2));
}

main();
