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
