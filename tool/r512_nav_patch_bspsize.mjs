#!/usr/bin/env node
// =====================================================================
// tool/r512_nav_patch_bspsize.mjs —— 把 NAV 头里的 bsp_size 对齐到正式 BSP
// ---------------------------------------------------------------------
// 背景：R511/R512 用「夹具 BSP」（多注入了 logic_auto + point_servercommand）
//   生成 NAV。夹具与正式产物的几何完全一致，只多 2 个实体，因此 BSP 字节数
//   会差几十字节。NAV 头 offset 12 记录生成时所用 BSP 的长度，引擎装载时会
//   用它判断 NAV 是否过期；差 1 字节也会被判成「nav 过期」而重新生成。
//
// 本工具只改 offset 12 这 4 个字节，其余字节原样保留；改完回读校验。
//
// 用法：
//   node tool/r512_nav_patch_bspsize.mjs --nav <a.nav> --bsp <正式.bsp> [--out <b.nav>]
// 输出（供流水线抓取）：
//   NAV_PATCH_OK=1 old=... new=... bytes=...
// =====================================================================
import fs from 'node:fs';
import path from 'node:path';

// —— 解析命令行参数（保持极简，避免引入依赖）——
const args = process.argv.slice(2);
function argOf(name, def = null) {
  const i = args.indexOf(name);
  return i >= 0 && i + 1 < args.length ? args[i + 1] : def;
}

const navPath = argOf('--nav');
const bspPath = argOf('--bsp');
const outPath = argOf('--out', navPath);
if (!navPath || !bspPath) {
  console.error('用法：node tool/r512_nav_patch_bspsize.mjs --nav <a.nav> --bsp <b.bsp> [--out <c.nav>]');
  process.exit(2);
}

const NAV_MAGIC = 4277009102; // 0xFEEDFACE，NAV 文件魔数
const nav = fs.readFileSync(navPath);
const bspSize = fs.statSync(bspPath).size;

if (nav.length < 16) {
  console.error(`NAV 太短：${navPath} ${nav.length} B`);
  process.exit(3);
}
const magic = nav.readUInt32LE(0);
if (magic !== NAV_MAGIC) {
  console.error(`NAV magic 不对：${magic}（期望 ${NAV_MAGIC}）`);
  process.exit(3);
}

const oldSize = nav.readUInt32LE(12);
nav.writeUInt32LE(bspSize >>> 0, 12);
fs.writeFileSync(outPath, nav);

// —— 回读校验：magic 与 bsp_size 都必须正确，且文件长度不变 ——
const back = fs.readFileSync(outPath);
const okMagic = back.readUInt32LE(0) === NAV_MAGIC;
const okSize = back.readUInt32LE(12) === (bspSize >>> 0);
const okLen = back.length === nav.length;
console.log(`NAV_PATCH_OK=${okMagic && okSize && okLen ? 1 : 0} old=${oldSize} new=${bspSize} bytes=${back.length} out=${path.resolve(outPath)}`);
if (!(okMagic && okSize && okLen)) process.exit(4);
