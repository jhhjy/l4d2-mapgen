// tool/lib/tga.mjs —— 极简 TGA 写出器（24 位无压缩），配合游戏的 vtex.exe 生成 VTF
//
// 为什么走 TGA→vtex 而不是手写 VTF：
//   VTF 头部/压缩格式细节多、易错；游戏自带的 vtex.exe 会把 TGA 正确编译成 VTF
//   （自动带 mipmap、按默认格式压缩），我们只负责生成像素，稳且省内存。

import { writeFileSync } from "node:fs";

/** rgb: Uint8Array 长度 w*h*3（顺序 R,G,B，行优先，左上原点） */
export function writeTga(path, w, h, rgb) {
  const header = Buffer.alloc(18);
  header.writeUInt8(0, 0);              // ID 长度
  header.writeUInt8(0, 1);              // 无颜色表
  header.writeUInt8(2, 2);              // 未压缩真彩色
  header.writeUInt16LE(0, 3);           // 颜色表首地址
  header.writeUInt16LE(0, 5);           // 颜色表长度
  header.writeUInt8(0, 7);              // 颜色表位深
  header.writeUInt16LE(0, 8);           // x 原点
  header.writeUInt16LE(0, 10);          // y 原点
  header.writeUInt16LE(w, 12);
  header.writeUInt16LE(h, 14);
  header.writeUInt8(24, 16);            // 24 位
  header.writeUInt8(0x20, 17);          // 顶部原点

  const out = Buffer.alloc(w * h * 3);
  for (let i = 0; i < w * h; i++) {
    out[i * 3 + 0] = rgb[i * 3 + 2];    // B
    out[i * 3 + 1] = rgb[i * 3 + 1];    // G
    out[i * 3 + 2] = rgb[i * 3 + 0];    // R
  }
  writeFileSync(path, Buffer.concat([header, out]));
}

// ---------------------------------------------------------------- 程序化纹理基元（全部可平铺）
const fract = (v) => v - Math.floor(v);
const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
const lerp = (a, b, t) => a + (b - a) * t;
export { clamp01, lerp, fract };

/** 可平铺的哈希噪声（整数格点） */
export function hash2(ix, iy, seed = 0) {
  let h = (ix * 374761393 + iy * 668265263 + seed * 1442695040888963407) | 0;
  h = (h ^ (h >>> 13)) | 0;
  h = Math.imul(h, 1274126177) | 0;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** 可平铺 value noise：period 为格子周期（必须整除尺寸），返回 [0,1) */
export function tileNoise(x, y, period, seed = 0) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const wrap = (v) => ((v % period) + period) % period;
  const a = hash2(wrap(ix), wrap(iy), seed);
  const b = hash2(wrap(ix + 1), wrap(iy), seed);
  const c = hash2(wrap(ix), wrap(iy + 1), seed);
  const d = hash2(wrap(ix + 1), wrap(iy + 1), seed);
  return lerp(lerp(a, b, sx), lerp(c, d, sx), sy);
}

/** 分形噪声（x,y 为归一化坐标 [0,1)；各八度周期成倍增长，保持可平铺） */
export function fbm(x, y, basePeriod = 8, octaves = 4, seed = 0) {
  let v = 0, amp = 1, norm = 0, freq = 1;
  for (let o = 0; o < octaves; o++) {
    v += tileNoise(x * freq, y * freq, basePeriod * freq, seed + o) * amp;
    norm += amp;
    amp *= 0.5;
    freq *= 2;
  }
  return v / norm;
}
