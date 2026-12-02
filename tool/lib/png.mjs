// tool/lib/png.mjs —— 最小 PNG 解码器（只支持 8 位 RGB/RGBA、非隔行）
//
// 用途：读取地形高程瓦片（Terrarium 编码：elevation = R*256 + G + B/256 - 32768 米）。
// 不引入任何依赖：PNG 规范本身只需要 zlib inflate（node:zlib 自带）+ 逐行反滤波。

import { inflateSync } from "node:zlib";

/** @returns {{width:number, height:number, channels:number, data:Uint8Array}} */
export function decodePng(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error("不是 PNG");

  let p = 8;
  let width = 0, height = 0, bitDepth = 0, colorType = 0, interlace = 0;
  const idat = [];

  while (p < buf.length) {
    const len = buf.readUInt32BE(p);
    const type = buf.toString("ascii", p + 4, p + 8);
    const dataStart = p + 8;
    const data = buf.subarray(dataStart, dataStart + len);
    if (type === "IHDR") {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
      interlace = data[12];
    } else if (type === "IDAT") {
      idat.push(data);
    } else if (type === "IEND") {
      break;
    }
    p = dataStart + len + 4; // + CRC
  }
  if (bitDepth !== 8) throw new Error(`只支持 8 位深度，实际 ${bitDepth}`);
  if (interlace !== 0) throw new Error("不支持隔行 PNG");
  const channels = colorType === 2 ? 3 : colorType === 6 ? 4 : colorType === 0 ? 1 : 0;
  if (!channels) throw new Error(`不支持的 colorType ${colorType}`);

  const raw = inflateSync(Buffer.concat(idat));
  const stride = width * channels;
  const out = new Uint8Array(width * height * channels);
  let prev = new Uint8Array(stride);
  let off = 0;

  for (let y = 0; y < height; y++) {
    const filter = raw[off++];
    const line = new Uint8Array(stride);
    for (let i = 0; i < stride; i++) line[i] = raw[off++];
    // 反滤波
    for (let i = 0; i < stride; i++) {
      const a = i >= channels ? line[i - channels] : 0;   // 左
      const b = prev[i];                                  // 上
      const c = i >= channels ? prev[i - channels] : 0;   // 左上
      let v = line[i];
      if (filter === 1) v += a;
      else if (filter === 2) v += b;
      else if (filter === 3) v += (a + b) >> 1;
      else if (filter === 4) {
        const p0 = a + b - c;
        const pa = Math.abs(p0 - a), pb = Math.abs(p0 - b), pc = Math.abs(p0 - c);
        v += (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c);
      }
      line[i] = v & 0xff;
    }
    out.set(line, y * stride);
    prev = line;
  }
  return { width, height, channels, data: out };
}

/** 取像素（RGB） */
export function pixelAt(img, x, y) {
  const i = (y * img.width + x) * img.channels;
  return [img.data[i], img.data[i + 1], img.data[i + 2]];
}
