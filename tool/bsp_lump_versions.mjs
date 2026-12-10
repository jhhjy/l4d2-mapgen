#!/usr/bin/env node
// tool/bsp_lump_versions.mjs —— 打印 BSP 指定 lump 的 (fileofs, filelen, version)，用于查版本字段一致性
//
// 背景：R508 发现对打完 HDR 补丁的 BSP 再跑 vvis，会被判
//   "ValidateLump: old version for lump 58 in map!" 而直接退出。
// 需要确认是我们补丁写坏了 version，还是 vbsp 本来就写这个值。
//
// 用法：node tool/bsp_lump_versions.mjs <bsp...> [--lumps 57,58,7]
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';

const args = process.argv.slice(2);
const files = args.filter((a) => !a.startsWith('--'));
let lumps = [7, 8, 53, 57, 58];
const li = args.indexOf('--lumps');
if (li >= 0 && args[li + 1]) lumps = args[li + 1].split(',').map(Number);

for (const f of files) {
  const buf = readFileSync(f);
  const magic = buf.toString('latin1', 0, 4);
  const ver = buf.readInt32LE(4);
  const tableAt = 12; // L4D2 头颅多 4 字节保留
  const out = [];
  for (const id of lumps) {
    const off = tableAt + id * 16;
    if (off + 16 > buf.length) continue;
    const fileofs = buf.readUInt32LE(off);
    const filelen = buf.readUInt32LE(off + 4);
    const version = buf.readUInt32LE(off + 8);
    const fourCC = buf.toString('latin1', off + 12, off + 16);
    out.push(`${id}:[ofs=${fileofs} len=${filelen} ver=${version} cc=${JSON.stringify(fourCC)}]`);
  }
  console.log(`${basename(f)} ${magic} v${ver}  ${out.join('  ')}`);
}
