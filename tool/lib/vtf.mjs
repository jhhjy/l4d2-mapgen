// tool/lib/vtf.mjs —— 自己生成 VTF 贴图（不依赖 vtex.exe，后者在部分环境会挂起）
//
// 格式依据：从 L4D2 的 pak01 里解出真实 VTF 样本对照
//   签名 "VTF\0" | 版本 7.4 | headerSize 104 | width/height | flags | numFrames |
//   reflectivity[3] | bumpScale | imageFormat | mipCount | lowRes 字段 | depth | numResources
// 数据区：从**最小 mip 到最大 mip** 依次存放；BGR888 未压缩时每 mip = w*h*3 字节，行序自下而上。

const FLAG_SRGB = 0x0040;
export const IMAGE_FORMAT_BGR888 = 3;

/**
 * @param {number} w @param {number} h
 * @param {(u:number,v:number)=>[number,number,number]} fn  返回 0-255 的 RGB
 * @param {{srgb?:boolean, mipmaps?:boolean}} opts
 * @returns {Buffer}
 */
export function buildVtf(w, h, fn, opts = {}) {
  const srgb = opts.srgb !== false;
  const wantMips = opts.mipmaps !== false;

  // 生成最大层像素（RGB，左上原点）
  const base = new Uint8Array(w * h * 3);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [r, g, b] = fn(x / w, y / h);
      const i = (y * w + x) * 3;
      base[i] = r; base[i + 1] = g; base[i + 2] = b;
    }
  }

  // 逐级降采样（盒式），得到 mip 链：mips[0] = 最大
  const mips = [base];
  if (wantMips) {
    let cw = w, ch = h, cur = base;
    while (cw > 1 || ch > 1) {
      const nw = Math.max(1, cw >> 1), nh = Math.max(1, ch >> 1);
      const next = new Uint8Array(nw * nh * 3);
      for (let y = 0; y < nh; y++) {
        for (let x = 0; x < nw; x++) {
          // 2x2 平均
          let r = 0, g = 0, b = 0, n = 0;
          for (let dy = 0; dy < 2; dy++) {
            for (let dx = 0; dx < 2; dx++) {
              const sx = Math.min(cw - 1, x * 2 + dx), sy = Math.min(ch - 1, y * 2 + dy);
              const si = (sy * cw + sx) * 3;
              r += cur[si]; g += cur[si + 1]; b += cur[si + 2]; n++;
            }
          }
          const di = (y * nw + x) * 3;
          next[di] = Math.round(r / n); next[di + 1] = Math.round(g / n); next[di + 2] = Math.round(b / n);
        }
      }
      mips.push(next);
      cw = nw; ch = nh; cur = next;
    }
  }

  // 平均色（reflectivity，供引擎估算表面高光）
  let ar = 0, ag = 0, ab = 0;
  for (let i = 0; i < base.length; i += 3) { ar += base[i]; ag += base[i + 1]; ab += base[i + 2]; }
  const px = w * h;
  const refl = [ar / px / 255, ag / px / 255, ab / px / 255];

  const HEADER = 104;
  const header = Buffer.alloc(HEADER);
  header.write("VTF\0", 0, "ascii");
  header.writeUInt32LE(7, 4);            // 主版本
  header.writeUInt32LE(4, 8);            // 次版本
  header.writeUInt32LE(HEADER, 12);      // headerSize
  header.writeUInt16LE(w, 16);
  header.writeUInt16LE(h, 18);
  header.writeUInt32LE(srgb ? FLAG_SRGB : 0, 20);
  header.writeUInt16LE(1, 24);           // numFrames
  header.writeUInt16LE(0, 26);           // firstFrame
  // 28..31 padding0
  header.writeFloatLE(refl[0], 32);
  header.writeFloatLE(refl[1], 36);
  header.writeFloatLE(refl[2], 40);
  // 44..47 padding1
  header.writeFloatLE(1.0, 48);          // bumpScale
  header.writeUInt32LE(IMAGE_FORMAT_BGR888, 52);
  header.writeUInt8(mips.length, 56);    // mipCount
  header.writeUInt32LE(0xffffffff, 57);  // lowResImageFormat = -1（不带低分辨率缩略图）
  header.writeUInt8(0, 61);
  header.writeUInt8(0, 62);
  header.writeUInt16LE(1, 63);           // depth
  // 65..67 padding2
  header.writeUInt32LE(0, 68);           // numResources
  // 72..103 padding3

  // 数据：最小 mip → 最大 mip；行序自下而上（VTF 约定）
  const chunks = [];
  for (let m = mips.length - 1; m >= 0; m--) {
    const mw = Math.max(1, w >> m), mh = Math.max(1, h >> m);
    const buf = Buffer.alloc(mw * mh * 3);
    const src = mips[m];
    for (let y = 0; y < mh; y++) {
      const sy = mh - 1 - y; // 翻转成自下而上
      for (let x = 0; x < mw; x++) {
        const si = (sy * mw + x) * 3;
        const di = (y * mw + x) * 3;
        buf[di] = src[si + 2];     // B
        buf[di + 1] = src[si + 1]; // G
        buf[di + 2] = src[si];     // R
      }
    }
    chunks.push(buf);
  }
  return Buffer.concat([header, ...chunks]);
}

export const IMAGE_FORMAT_BGRA8888 = 12;

/**
 * 【R487 新增】带 alpha 的 VTF（BGRA8888，未压缩）。
 * 为什么需要：原来的 buildVtf 只写 BGR888，没有 alpha 通道，做不了「半透明渐变面片」这类
 * 材质（海天线的雾带、光晕、半透明贴花都靠它）。VTF 枚举里 BGRA8888 = 12，逐像素 4 字节。
 *
 * @param {number} w @param {number} h
 * @param {(u:number,v:number)=>[number,number,number,number]} fn 返回 0-255 的 R,G,B,A
 * @param {{srgb?:boolean, mipmaps?:boolean}} opts
 * @returns {Buffer}
 */
export function buildVtfRGBA(w, h, fn, opts = {}) {
  const srgb = opts.srgb !== false;
  const wantMips = opts.mipmaps !== false;

  // 生成最大层像素（RGBA，左上原点）
  const base = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [r, g, b, a] = fn(x / w, y / h);
      const i = (y * w + x) * 4;
      base[i] = r; base[i + 1] = g; base[i + 2] = b; base[i + 3] = a;
    }
  }

  // 逐级盒式降采样（RGB 与 alpha 一起降，避免边缘出现黑边）
  const mips = [base];
  if (wantMips) {
    let cw = w, ch = h, cur = base;
    while (cw > 1 || ch > 1) {
      const nw = Math.max(1, cw >> 1), nh = Math.max(1, ch >> 1);
      const next = new Uint8Array(nw * nh * 4);
      for (let y = 0; y < nh; y++) {
        for (let x = 0; x < nw; x++) {
          let r = 0, g = 0, b = 0, a = 0, n = 0;
          for (let dy = 0; dy < 2; dy++) {
            for (let dx = 0; dx < 2; dx++) {
              const sx = Math.min(cw - 1, x * 2 + dx), sy = Math.min(ch - 1, y * 2 + dy);
              const si = (sy * cw + sx) * 4;
              r += cur[si]; g += cur[si + 1]; b += cur[si + 2]; a += cur[si + 3]; n++;
            }
          }
          const di = (y * nw + x) * 4;
          next[di] = Math.round(r / n); next[di + 1] = Math.round(g / n);
          next[di + 2] = Math.round(b / n); next[di + 3] = Math.round(a / n);
        }
      }
      mips.push(next);
      cw = nw; ch = nh; cur = next;
    }
  }

  // 平均色（reflectivity，含 alpha 一起统计，供引擎估算）
  let ar = 0, ag = 0, ab = 0;
  for (let i = 0; i < base.length; i += 4) { ar += base[i]; ag += base[i + 1]; ab += base[i + 2]; }
  const px = w * h;
  const refl = [ar / px / 255, ag / px / 255, ab / px / 255];

  const HEADER = 104;
  const header = Buffer.alloc(HEADER);
  header.write("VTF\0", 0, "ascii");
  header.writeUInt32LE(7, 4);
  header.writeUInt32LE(4, 8);
  header.writeUInt32LE(HEADER, 12);
  header.writeUInt16LE(w, 16);
  header.writeUInt16LE(h, 18);
  header.writeUInt32LE(srgb ? FLAG_SRGB : 0, 20);
  header.writeUInt16LE(1, 24);
  header.writeUInt16LE(0, 26);
  header.writeFloatLE(refl[0], 32);
  header.writeFloatLE(refl[1], 36);
  header.writeFloatLE(refl[2], 40);
  header.writeFloatLE(1.0, 48);          // bumpScale
  header.writeUInt32LE(IMAGE_FORMAT_BGRA8888, 52);
  header.writeUInt8(mips.length, 56);
  header.writeUInt32LE(0xffffffff, 57);
  header.writeUInt8(0, 61);
  header.writeUInt8(0, 62);
  header.writeUInt16LE(1, 63);
  header.writeUInt32LE(0, 68);

  // 数据同样「最小 mip → 最大 mip」，行序自下而上；每像素 BGRA 四字节
  const chunks = [];
  for (let m = mips.length - 1; m >= 0; m--) {
    const mw = Math.max(1, w >> m), mh = Math.max(1, h >> m);
    const buf = Buffer.alloc(mw * mh * 4);
    const src = mips[m];
    for (let y = 0; y < mh; y++) {
      const sy = mh - 1 - y;
      for (let x = 0; x < mw; x++) {
        const si = (sy * mw + x) * 4;
        const di = (y * mw + x) * 4;
        buf[di] = src[si + 2];     // B
        buf[di + 1] = src[si + 1]; // G
        buf[di + 2] = src[si];     // R
        buf[di + 3] = src[si + 3]; // A
      }
    }
    chunks.push(buf);
  }
  return Buffer.concat([header, ...chunks]);
}

/** 【R487】RGBA 版自检：签名/尺寸/mip/字节数一致，且格式必须是 BGRA8888 */
export function validateVtfRGBA(buf) {
  if (buf.toString("ascii", 0, 4) !== "VTF\0") return { ok: false, why: "签名不对" };
  const headerSize = buf.readUInt32LE(12);
  const w = buf.readUInt16LE(16), h = buf.readUInt16LE(18);
  const format = buf.readUInt32LE(52);
  const mips = buf.readUInt8(56);
  if (format !== IMAGE_FORMAT_BGRA8888) return { ok: false, why: "格式不是 BGRA8888" };
  let need = headerSize;
  for (let m = 0; m < mips; m++) {
    need += Math.max(1, w >> m) * Math.max(1, h >> m) * 4;
  }
  if (need !== buf.length) return { ok: false, why: `字节数不符：需要 ${need}，实际 ${buf.length}` };
  return { ok: true, w, h, mips };
}

export const IMAGE_FORMAT_DXT5 = 15;

/**
 * 【R487 新增】DXT5（BC3）压缩的 VTF，带 alpha。
 * 为什么要这条：实测 L4D2 读 BGRA8888（未压缩 32 位）时**alpha 被当成不透明**——
 *   alpha 全 0 的贴图照样满屏可见，连 $alphatest 也切不掉。换成引擎最常用的 DXT5
 *   （alpha 存在独立 8 字节 alpha block 里）才是可靠路线。
 * 编码质量：这是给「竖向平滑渐变」用的，块内取局部最大/最小做端点，误差很小。
 *
 * @param {number} w @param {number} h  必须是 4 的倍数
 * @param {(u:number,v:number)=>[number,number,number,number]} fn
 * @param {{srgb?:boolean}} opts
 * @returns {Buffer}
 */
export function buildVtfDXT5(w, h, fn, opts = {}) {
  const srgb = opts.srgb !== false;
  if (w % 4 || h % 4) throw new Error("DXT5 要求宽高都是 4 的倍数");

  // 先取 RGBA 源像素（左上原点）
  const src = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [r, g, b, a] = fn(x / w, y / h);
      const i = (y * w + x) * 4;
      src[i] = r; src[i + 1] = g; src[i + 2] = b; src[i + 3] = a;
    }
  }

  const blocks = [];
  for (let by = 0; by < h / 4; by++) {
    for (let bx = 0; bx < w / 4; bx++) {
      const px = [];
      for (let y = 0; y < 4; y++) {
        for (let x = 0; x < 4; x++) {
          const i = ((by * 4 + y) * w + (bx * 4 + x)) * 4;
          px.push([src[i], src[i + 1], src[i + 2], src[i + 3]]);
        }
      }
      blocks.push(encodeBC3Block(px));
    }
  }

  // 平均色（reflectivity）
  let ar = 0, ag = 0, ab = 0;
  for (let i = 0; i < src.length; i += 4) { ar += src[i]; ag += src[i + 1]; ab += src[i + 2]; }
  const pxCount = w * h;
  const refl = [ar / pxCount / 255, ag / pxCount / 255, ab / pxCount / 255];

  const HEADER = 104;
  const header = Buffer.alloc(HEADER);
  header.write("VTF\0", 0, "ascii");
  header.writeUInt32LE(7, 4);
  header.writeUInt32LE(4, 8);
  header.writeUInt32LE(HEADER, 12);
  header.writeUInt16LE(w, 16);
  header.writeUInt16LE(h, 18);
  header.writeUInt32LE(srgb ? FLAG_SRGB : 0, 20);
  header.writeUInt16LE(1, 24);
  header.writeUInt16LE(0, 26);
  header.writeFloatLE(refl[0], 32);
  header.writeFloatLE(refl[1], 36);
  header.writeFloatLE(refl[2], 40);
  header.writeFloatLE(1.0, 48);
  header.writeUInt32LE(IMAGE_FORMAT_DXT5, 52);
  header.writeUInt8(1, 56);              // 只做一层，不做 mip（渐变面片没有高频，省事也更稳）
  header.writeUInt32LE(0xffffffff, 57);  // 不带低分辨率缩略图
  header.writeUInt8(0, 61);
  header.writeUInt8(0, 62);
  header.writeUInt16LE(1, 63);
  header.writeUInt32LE(0, 68);

  return Buffer.concat([header, ...blocks]);
}

/** 单块 BC3：8 字节 alpha block + 8 字节 color block */
function encodeBC3Block(px) {
  // —— alpha block ——
  let aMax = 0, aMin = 255;
  for (const p of px) { if (p[3] > aMax) aMax = p[3]; if (p[3] < aMin) aMin = p[3]; }
  if (aMax === aMin) { if (aMax < 255) aMax++; else aMin--; }
  // 8 级调色板（a0 > a1 的六插值模式）
  const palette = [aMax, aMin];
  for (let i = 1; i <= 6; i++) palette.push(Math.round(((7 - i) * aMax + i * aMin) / 7));
  const ab = Buffer.alloc(8);
  ab[0] = aMax; ab[1] = aMin;
  const idxBits = [];
  for (const p of px) {
    let best = 0, bestD = 999;
    for (let i = 0; i < 8; i++) {
      const d = Math.abs(palette[i] - p[3]);
      if (d < bestD) { bestD = d; best = i; }
    }
    idxBits.push(best);
  }
  // 16 个 3bit 索引塞进 48 bit（小端）
  let bits = 0n;
  for (let i = 0; i < 16; i++) bits |= BigInt(idxBits[i]) << BigInt(i * 3);
  for (let i = 0; i < 6; i++) ab[2 + i] = Number((bits >> BigInt(i * 8)) & 0xffn);

  // —— color block ——
  // 渐变面片颜色基本恒定，取最亮/最暗两个端点即可（c0 必须 >= c1）
  const lum = (p) => p[0] * 0.299 + p[1] * 0.587 + p[2] * 0.114;
  let iMax = 0, iMin = 0;
  for (let i = 1; i < 16; i++) {
    if (lum(px[i]) > lum(px[iMax])) iMax = i;
    if (lum(px[i]) < lum(px[iMin])) iMin = i;
  }
  const to565 = (p) => ((p[0] >> 3) << 11) | ((p[1] >> 2) << 5) | (p[2] >> 3);
  const c0 = to565(px[iMax]), c1 = to565(px[iMin]);
  const cb = Buffer.alloc(8);
  cb.writeUInt16LE(c0, 0);
  cb.writeUInt16LE(c1, 2);
  // 调色板：c0、c1、2/3 c0+1/3 c1、1/3 c0+2/3 c1
  const expand = (v) => [((v >> 11) & 0x1f) << 3, ((v >> 5) & 0x3f) << 2, (v & 0x1f) << 3];
  const P0 = expand(c0), P1 = expand(c1);
  const P2 = [Math.round((2 * P0[0] + P1[0]) / 3), Math.round((2 * P0[1] + P1[1]) / 3), Math.round((2 * P0[2] + P1[2]) / 3)];
  const P3 = [Math.round((P0[0] + 2 * P1[0]) / 3), Math.round((P0[1] + 2 * P1[1]) / 3), Math.round((P0[2] + 2 * P1[2]) / 3)];
  let cbits = 0;
  for (let i = 0; i < 16; i++) {
    let best = 0, bestD = 1e9;
    for (let k = 0; k < 4; k++) {
      const P = [P0, P1, P2, P3][k];
      const d = (P[0] - px[i][0]) ** 2 + (P[1] - px[i][1]) ** 2 + (P[2] - px[i][2]) ** 2;
      if (d < bestD) { bestD = d; best = k; }
    }
    cbits |= best << (i * 2);
  }
  cb.writeUInt32LE(cbits >>> 0, 4);

  return Buffer.concat([ab, cb]);
}

/** 【R487】DXT5 自检：签名/尺寸/格式/字节数 */
export function validateVtfDXT5(buf, w, h) {
  if (buf.toString("ascii", 0, 4) !== "VTF\0") return { ok: false, why: "签名不对" };
  if (buf.readUInt32LE(52) !== IMAGE_FORMAT_DXT5) return { ok: false, why: "格式不是 DXT5" };
  const need = 104 + Math.ceil(w / 4) * Math.ceil(h / 4) * 16;
  if (buf.length !== need) return { ok: false, why: `字节数不符：需要 ${need}，实际 ${buf.length}` };
  return { ok: true, w, h };
}

/** 校验：能否被自己完整解析回来（尺寸/mip 数量/字节数一致） */
export function validateVtf(buf) {
  if (buf.toString("ascii", 0, 4) !== "VTF\0") return { ok: false, why: "签名不对" };
  const major = buf.readUInt32LE(4), minor = buf.readUInt32LE(8);
  const headerSize = buf.readUInt32LE(12);
  const w = buf.readUInt16LE(16), h = buf.readUInt16LE(18);
  const format = buf.readUInt32LE(52);
  const mips = buf.readUInt8(56);
  if (headerSize < 64 || headerSize > buf.length) return { ok: false, why: "headerSize 异常" };
  if (format !== IMAGE_FORMAT_BGR888) return { ok: false, why: "格式不是 BGR888" };
  let need = headerSize;
  for (let m = 0; m < mips; m++) {
    const mw = Math.max(1, w >> m), mh = Math.max(1, h >> m);
    need += mw * mh * 3;
  }
  if (need !== buf.length) return { ok: false, why: `字节数不符：需要 ${need}，实际 ${buf.length}` };
  return { ok: true, version: `${major}.${minor}`, w, h, mips };
}
