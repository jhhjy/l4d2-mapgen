// 灰泥墙贴图参数离线探针：只算 mean/std，不出 VTF，用于快速调参
// 用法: node tool/lightprobe/_facade_probe.mjs
import { fbm, hash2, clamp01 } from "../lib/tga.mjs";

const SIZE = 256;

// 候选方案：同一套结构，扫不同强度
const CANDIDATES = [
  { tag: "C128", base: 128, n1amp: 70, thr: 0.55, depth: 58, streak: 38, dust: 22, grain: 18 },
  { tag: "C131", base: 131, n1amp: 70, thr: 0.55, depth: 58, streak: 38, dust: 22, grain: 18 },
  { tag: "C134", base: 134, n1amp: 70, thr: 0.55, depth: 58, streak: 38, dust: 22, grain: 18 },
];

for (const C of CANDIDATES) {
  let sum = 0, sum2 = 0, n = 0, mn = 255, mx = 0;
  let patchPx = 0;
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = x / SIZE, v = y / SIZE;
      const n1 = fbm(u * 1.5, v * 1.5, 8, 3, 31);
      let b = C.base + (n1 - 0.5) * C.n1amp;
      const p = fbm(u * 2.2, v * 2.2, 10, 2, 61);
      if (p > C.thr) { b -= C.depth; patchPx++; }
      const streak = clamp01((fbm(u * 9, v * 0.35, 12, 3, 41) - 0.45) * 2.6);
      b -= streak * C.streak;
      b -= clamp01((v - 0.55) / 0.45) * C.dust;
      b += (hash2(x, y, 1307) - 0.5) * C.grain;
      b = Math.max(56, Math.min(176, b));
      sum += b; sum2 += b * b; n++;
      if (b < mn) mn = b;
      if (b > mx) mx = b;
    }
  }
  const mean = sum / n, std = Math.sqrt(sum2 / n - mean * mean);
  console.log(`[${C.tag}] mean=${mean.toFixed(2)} std=${std.toFixed(2)} min=${mn.toFixed(0)} max=${mx.toFixed(0)} 补丁占比=${(patchPx / n * 100).toFixed(1)}%`);
}
