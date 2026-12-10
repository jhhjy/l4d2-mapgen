// R499 · 把旧 BSP 的内嵌 pak（lump 40）原样移植到新编译的 BSP 上
//
// 为什么需要这一步：
//   nav_generate 会给 BSP 追加约 1.49 MB 的 lump 40 PAKFILE（cfg/cpu_level_*.ekv、
//   scripts/dsp_presets.txt 这类地图依赖脚本包），这一步和导航几何毫无关系（R498 已逐 lump 证过）。
//   如果我们要跳过 nav_generate 直接复用旧 .nav，就必须自己把这块 pak 补回去，
//   否则新 BSP 少了这些脚本，可能影响运行期行为，而且 .nav 头的 bspSize 也对不上。
//
// 做法：读旧 BSP 的 lump 40 内容，按 4 字节对齐追加到新 BSP 末尾，改写头部对应项。
// 不改动新 BSP 的任何几何 lump，属于纯追加，可回滚（原始文件不动，输出另存）。
//
// 用法：
//   node tool/r499_bsp_graft_pak.mjs --from <旧BSP（含pak）> --to <新BSP> --out <输出BSP>
// 可选 --lump <编号，默认 40>；--force 允许目标已有该 lump 时覆盖
// 退出码：0 成功；2 参数/前置条件不满足

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
const arg = (n, d = null) => {
  const i = argv.indexOf('--' + n);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : d;
};
const has = (n) => argv.includes('--' + n);

const fromPath = arg('from');
const toPath = arg('to');
const outPath = arg('out');
const lumpIdx = Number(arg('lump', '40'));

if (!fromPath || !toPath || !outPath) {
  console.error('用法：node tool/r499_bsp_graft_pak.mjs --from <旧BSP> --to <新BSP> --out <输出BSP> [--lump 40] [--force]');
  process.exit(2);
}
if (!existsSync(fromPath) || !existsSync(toPath)) {
  console.error('输入文件不存在');
  process.exit(2);
}

const HEADER_LUMPS = 64;

// 读头部（v21 / L4D2：version, fileofs, filelen, fourCC）
function readHead(buf, tag) {
  const ident = buf.toString('ascii', 0, 4);
  if (ident !== 'VBSP') throw new Error(`${tag} 不是 BSP（ident=${ident}）`);
  const version = buf.readInt32LE(4);
  const lumps = [];
  for (let i = 0; i < HEADER_LUMPS; i++) {
    const o = 8 + i * 16;
    lumps.push({
      version: buf.readInt32LE(o),
      fileofs: buf.readInt32LE(o + 4),
      filelen: buf.readInt32LE(o + 8),
      fourCC: buf.toString('ascii', o + 12, o + 16),
    });
  }
  return { version, lumps, size: buf.length };
}

const src = readFileSync(fromPath);
const dst = readFileSync(toPath);
const S = readHead(src, path.basename(fromPath));
const D = readHead(dst, path.basename(toPath));

if (S.version !== D.version) {
  console.error(`版本不同（${S.version} vs ${D.version}），拒绝移植`);
  process.exit(2);
}

const L = S.lumps[lumpIdx];
if (!L.filelen) {
  console.error(`旧 BSP 的 lump ${lumpIdx} 是空的，没有可移植内容`);
  process.exit(2);
}
const payload = src.subarray(L.fileofs, L.fileofs + L.filelen);

const Dst = D.lumps[lumpIdx];
if (Dst.filelen > 0 && !has('force')) {
  console.error(`目标 BSP 的 lump ${lumpIdx} 已存在（${Dst.filelen} B），需要 --force 才覆盖`);
  process.exit(2);
}

// 【为什么不是简单追加】
// 实测 nav_generate 是把原 pak 就地"顶掉"：它把合并后的 pak 写回原起点（向下对齐到 4），
// 后面的字节直接截断。r497 的算术证据：
//   编译产物 10,513,300 - 原 pak 265,273 = 10,248,027 → 对齐到 10,248,024
//   10,248,024 + 合并 pak 1,757,064 = 12,005,088 = 收口后的真实大小（一个字节不差）
// 所以这里也按"原位替换"来做，才能复现出与 nav_generate 完全相同的文件。
let start;
if (Dst.filelen > 0) {
  start = Dst.fileofs - (Dst.fileofs % 4);
  // 安全检查：不允许有别的 lump 落在这个起点之后，否则截断会伤到它们
  for (let i = 0; i < HEADER_LUMPS; i++) {
    if (i === lumpIdx) continue;
    const o = D.lumps[i];
    if (o.filelen > 0 && o.fileofs >= start) {
      console.error(`lump ${i} 位于 pak 起点之后（${o.fileofs} >= ${start}），拒绝截断`);
      process.exit(2);
    }
  }
} else {
  start = dst.length + ((4 - (dst.length % 4)) % 4);
}
let out = Buffer.concat([dst.subarray(0, start), payload]);
const newOfs = start;

// 改写头部该项
out.writeInt32LE(L.version, 8 + lumpIdx * 16 + 0);
out.writeInt32LE(newOfs, 8 + lumpIdx * 16 + 4);
out.writeInt32LE(payload.length, 8 + lumpIdx * 16 + 8);
out.writeInt32LE(0, 8 + lumpIdx * 16 + 12); // fourCC 写 0（实测 nav_generate 收口后这里就是 0x00000000，不是空格）

// 【R503 修正】nav_generate 收口后的文件总长会补 0 到 4 字节倍数（尾部填充，不计入任何 lump）。
// 实测 all15_cruise_r498_c2：我们拼出 11,826,987 B，引擎成品 11,826,988 B，末尾多一个 0x00。
// 不补的后果：BSP 与 NAV 头里的 bspSize 都少 1，虽然自洽、引擎也能读，但和「真跑一遍引擎」
// 的结果不再逐字节一致，复现性这条最重要的性质就打折了。
const pad = (4 - (out.length % 4)) % 4;
if (pad > 0) {
  out = Buffer.concat([out, Buffer.alloc(pad, 0)]);
}

writeFileSync(outPath, out);

console.log(`源：${path.basename(fromPath)}  ${S.size.toLocaleString()} B  lump ${lumpIdx} = ${L.filelen.toLocaleString()} B`);
console.log(`目标：${path.basename(toPath)}  ${D.size.toLocaleString()} B`);
console.log(`输出：${path.basename(outPath)}  ${out.length.toLocaleString()} B（追加 ${payload.length.toLocaleString()} B，偏移 ${newOfs.toLocaleString()}）`);
console.log('GRAFT_OK');
