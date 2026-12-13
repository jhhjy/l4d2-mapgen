// R488 官方 VTF 的 alpha 分布扫描器
// 【目的】R487 全线失败的根因没收敛：到底是「我们造的 alpha 不对」还是「引擎不认 $translucent」。
//   本轮先把事实钉死——从 pak01 里挑一批官方半透明贴图，逐张解码出 alpha 直方图，
//   找一个「alpha 真的有渐变、RGB 又够亮」的现成贴图，直接原样复制进地图测。
//   如果连官方贴图都渲染不透明，就说明是本机这套 shader/几何路径不认 alpha，永久关掉这条分支。
//
// 【用法】node tool\r488_vtf_alpha_probe.mjs [--out D:\L4D2_Work\reports\r488_vtf_alpha_scan.json]

import fs from "node:fs";
import path from "node:path";
import { openVpk, entriesByExt, readEntry } from "./lib/vpk.mjs";

// ---------- 基本参数 ----------
const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const VPK = path.join(GAME, "left4dead2", "pak01_dir.vpk");
const MAX_BYTES = 400 * 1024; // 单张贴图上限，太大的跳过（本轮只要小的 sprite/effect）
// 【R488 修正】VPK 内条目名带 `materials/` 前缀（样例：materials/sprites/light_glow02.vtf），
// 原正则只写了 sprites/ 前缀，结果一条都扫不到；这里两种写法都兼容。
const DIR_PREFIX = /^(materials\/)?(sprites|effects|particle|particles)\//i;
const outArgIdx = process.argv.indexOf("--out");
const OUT = outArgIdx > 0 ? process.argv[outArgIdx + 1] : "D:\\L4D2_Work\\reports\\r488_vtf_alpha_scan.json";

// ---------- VTF 头解析（只取本轮用得到的字段） ----------
// VTF 头布局（7.2/7.3 通用部分）：
//   0 签名 VTF\0 | 4 版本主 | 8 版本次 | 12 headerSize | 16 宽 | 18 高 | 20 flags
//   24 帧数 | 26 首帧 | 52 highResImageFormat | 56 mip 数 | 60 低分辨率格式 | 64/65 低分辨率宽高
function parseHeader(buf) {
  if (buf.toString("ascii", 0, 4) !== "VTF\0") throw new Error("不是 VTF");
  const h = {
    major: buf.readUInt32LE(4),
    minor: buf.readUInt32LE(8),
    headerSize: buf.readUInt32LE(12),
    width: buf.readUInt16LE(16),
    height: buf.readUInt16LE(18),
    flags: buf.readUInt32LE(20),
    frames: buf.readUInt16LE(24),
    format: buf.readUInt32LE(52),
    mipCount: buf.readUInt8(56),
  };
  return h;
}

// ---------- 各格式的 alpha 解码（只覆盖本轮常见格式） ----------
// 12 = BGRA8888：每像素 4 字节，alpha 在 +3
// 13 = DXT1：alpha 只有 1 位（这里记 0/255，且提示「1 位」）
// 14 = DXT3：每块前 8 字节就是 4 位显式 alpha
// 15 = DXT5：每块前 8 字节是 2 个端点 + 48 位索引
function decodeAlpha(buf, h) {
  const dataStart = h.headerSize;
  const w = h.width, ht = h.height;
  const out = new Uint8Array(w * ht);
  let lumaSum = 0, lumaCnt = 0;

  if (h.format === 12) {
    // BGRA8888，BGR 顺序
    for (let i = 0; i < w * ht; i++) {
      const o = dataStart + i * 4;
      const b = buf[o], g = buf[o + 1], r = buf[o + 2], a = buf[o + 3];
      out[i] = a;
      lumaSum += 0.114 * b + 0.587 * g + 0.299 * r; lumaCnt++;
    }
    return { alpha: out, luma: lumaSum / Math.max(1, lumaCnt), kind: "8 位" };
  }

  if (h.format === 15 || h.format === 14) {
    // DXT5 / DXT3：4×4 块，每块 16 字节
    const bw = Math.ceil(w / 4), bh = Math.ceil(ht / 4);
    for (let by = 0; by < bh; by++) {
      for (let bx = 0; bx < bw; bx++) {
        const blk = dataStart + (by * bw + bx) * 16;
        let alphas = new Array(16).fill(255);
        if (h.format === 15) {
          // DXT5 alpha：a0/a1 + 16 个 3 位索引（共 6 字节）
          const a0 = buf[blk], a1 = buf[blk + 1];
          const bits = [];
          for (let k = 0; k < 6; k++) bits.push(buf[blk + 2 + k]);
          for (let i = 0; i < 16; i++) {
            const bitPos = i * 3;
            const byteI = Math.floor(bitPos / 8), shift = bitPos % 8;
            let v = bits[byteI] >> shift;
            if (shift > 5) v |= bits[byteI + 1] << (8 - shift);
            const idx = v & 0x7;
            let val;
            if (a0 > a1) {
              // 8 插值模式
              if (idx === 0) val = a0; else if (idx === 1) val = a1;
              else val = ((8 - idx) * a0 + (idx - 1) * a1) / 7;
            } else {
              // 6 插值 + 0/255 端点
              if (idx === 0) val = a0; else if (idx === 1) val = a1;
              else if (idx === 2) val = 0; else if (idx === 3) val = 255;
              else val = ((6 - idx) * a0 + (idx - 3) * a1) / 5;
            }
            alphas[i] = Math.round(val);
          }
        } else {
          // DXT3 alpha：8 字节，每像素 4 位
          for (let i = 0; i < 16; i++) {
            const byteI = blk + Math.floor(i / 2);
            const nib = (i % 2 === 0) ? (buf[byteI] & 0x0f) : (buf[byteI] >> 4);
            alphas[i] = nib * 17;
          }
        }
        // 颜色块不解码了（DXT 颜色只影响亮度采样，本轮用「有 alpha + 不黑」代替粗判）
        for (let py = 0; py < 4; py++) {
          for (let px = 0; px < 4; px++) {
            const x = bx * 4 + px, y = by * 4 + py;
            if (x < w && y < ht) out[y * w + x] = alphas[py * 4 + px];
          }
        }
      }
    }
    // 粗略亮度：用 DXT 颜色块首字节的绿色分量估计（不精确，但足以区分全黑/有内容）
    let gsum = 0, gcnt = 0;
    for (let b = 0; b < bw * bh; b++) {
      const blk = dataStart + b * 16;
      gsum += buf[blk + 8 + 1]; gcnt++;
    }
    return { alpha: out, luma: gsum / Math.max(1, gcnt), kind: h.format === 15 ? "DXT5 8 位" : "DXT3 4 位" };
  }

  if (h.format === 13) {
    // DXT1：颜色块里的 c0/c1 比较可判 1 位 alpha（本机 sprite 很少用）
    return { alpha: out.fill(255), luma: 0, kind: "DXT1（1 位）" };
  }

  return null; // 其它格式本轮不处理
}

// ---------- 指标 ----------
function stats(a) {
  let min = 255, max = 0, lt250 = 0, lt128 = 0, lt40 = 0;
  for (const v of a) {
    if (v < min) min = v;
    if (v > max) max = v;
    if (v < 250) lt250++;
    if (v < 128) lt128++;
    if (v < 40) lt40++;
  }
  const n = a.length || 1;
  return {
    最小: min, 最大: max, 覆盖不足250占比: +(lt250 / n * 100).toFixed(1),
    半透以下占比: +(lt128 / n * 100).toFixed(1), 近乎全透占比: +(lt40 / n * 100).toFixed(1),
  };
}

// ---------- 主流程 ----------
const vpk = openVpk(VPK);
const vtfs = entriesByExt(vpk, "vtf").filter((e) => DIR_PREFIX.test(e.name) && e.len > 0 && e.len < MAX_BYTES);
console.log("候选 vtf 条目 = " + vtfs.length + "（前缀 sprites/effects/particle，单张 < " + MAX_BYTES + " B）");

const rows = [];
let tried = 0, skipped = 0;
for (const e of vtfs) {
  let buf;
  try { buf = readEntry(vpk, e).buffer; } catch { skipped++; continue; }
  let h, dec;
  try {
    h = parseHeader(buf);
    dec = decodeAlpha(buf, h);
  } catch { skipped++; continue; }
  if (!dec) { skipped++; continue; }
  const st = stats(dec.alpha);
  rows.push({
    名称: e.name, 格式: h.format, 说明: dec.kind, 宽: h.width, 高: h.height,
    字节: buf.length, 估计亮度: +dec.luma.toFixed(1), ...st,
  });
  tried++;
  if (tried % 200 === 0) console.log("已解码 " + tried + " 张…");
}

// 打分：要「真半透明（覆盖不足 250 占比高）+ 半透以下有一定比例（说明是渐变不是硬边）+ 亮度不黑」
const scored = rows
  .map((r) => ({ ...r, 分: (r.覆盖不足250占比 > 30 && r.半透以下占比 > 10 && r.估计亮度 > 60) ? r.覆盖不足250占比 + r.估计亮度 / 10 : -1 }))
  .sort((a, b) => b.分 - a.分);

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({ 扫描: rows.length, 跳过: skipped, 明细: rows }, null, 1), "utf8");
console.log("解码成功 " + rows.length + " 张，跳过 " + skipped + " 张 → " + OUT);
console.log("--- 前 8 名（按「有真 alpha + 亮度够」排序）");
for (const r of scored.slice(0, 8)) {
  console.log([r.分 >= 0 ? "可用" : "不合格", r.名称, r.说明, r.宽 + "x" + r.高, "亮" + r.估计亮度,
    "不足250:" + r.覆盖不足250占比 + "%", "半透以下:" + r.半透以下占比 + "%", "全透:" + r.近乎全透占比 + "%"].join(" | "));
}
