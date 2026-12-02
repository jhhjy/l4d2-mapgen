// tool/lib/vpk.mjs —— 极简 VPK 读取器（只读取文件名清单）
//
// VPK 结构（v1）：
//   Header: signature 0x55AA1234 | version | treeSize
//   Tree:   按「扩展名 / 路径 / 文件名」三层组织的 null 结尾字符串，
//           每个文件附带 18 字节条目（crc, preloadBytes, archiveIndex, offset, length, 0xFFFF）
//           v2 在 Header 后多 4 个 DWORD。
//
// 用途：不需要解包，就能知道游戏里到底有哪些材质/模型路径。

import { readFileSync } from "node:fs";

export function listVpk(dirVpkPath) {
  const buf = readFileSync(dirVpkPath);
  if (buf.readUInt32LE(0) !== 0x55aa1234) throw new Error("不是 VPK 文件：" + dirVpkPath);
  const version = buf.readUInt32LE(4);
  const treeSize = buf.readUInt32LE(8);
  let p = version === 2 ? 28 : 12;
  const treeEnd = p + treeSize;
  const files = [];
  const entries = [];

  const readStr = () => {
    let e = p;
    while (e < buf.length && buf[e] !== 0) e++;
    const s = buf.toString("utf8", p, e);
    p = e + 1;
    return s;
  };

  while (p < treeEnd) {
    const ext = readStr();
    if (ext === "") break;
    while (p < treeEnd) {
      const path = readStr();
      if (path === "") break;
      while (p < treeEnd) {
        const name = readStr();
        if (name === "") break;
        // 条目：crc(4) preloadBytes(2) archiveIndex(2) offset(4) length(4) terminator(2) = 18 字节
        const preloadBytes = buf.readUInt16LE(p + 4);
        const archiveIndex = buf.readUInt16LE(p + 6);
        const offset = buf.readUInt32LE(p + 8);
        const length = buf.readUInt32LE(p + 12);
        p += 18;
        // 条目之后紧跟 preloadBytes 字节的预载数据（小文件经常整段放在这里，必须保存偏移）
        const preloadOffset = p;
        p += preloadBytes;
        const dir = path === " " ? "" : path;
        const full = `${dir ? dir + "/" : ""}${name}.${ext}`;
        files.push(full);
        entries.push({ path: full, preloadBytes, preloadOffset, archiveIndex, offset, length });
      }
    }
  }
  return { version, treeSize, files, entries };
}

/** 从 VPK 体系里取出某个文件的字节（自动处理分卷与预载） */
export function extractFile(dirVpkPath, targetPath, readFile = readFileSync) {
  const { entries, version, treeSize } = listVpk(dirVpkPath);
  const e = entries.find((x) => x.path.toLowerCase() === targetPath.toLowerCase());
  if (!e) return null;
  // vpk.exe 打包的 addon：dir 内的 offset 是相对数据区（header+tree）的 0 基偏移；
  // Valve 官方 pak 的 offset 是绝对偏移。用"offset 是否小于数据区起点"判断。
  const dir = dirVpkPath.replace(/[\\/][^\\/]+$/, "");
  const base = dirVpkPath.replace(/\\/g, "/").split("/").pop().replace(/_dir\.vpk$/i, "");
  const dirBuf = readFile(dirVpkPath);
  const headerSize = version === 2 ? 28 : 12;
  const dataStart = headerSize + treeSize;
  // vpk.exe 生成的 addon：所有 dir 内条目 offset 都相对 dataStart；
  // Valve 官方 pak：offset 是绝对偏移。用"是否存在小于 dataStart 的条目"整体判断布局。
  const relLayout = entries.some((x) => x.archiveIndex === 0x7fff && x.length > 0 && x.offset < dataStart);
  const absOffset = (idx, offset) => (idx === 0x7fff && relLayout ? dataStart + offset : offset);
  const parts = [];
  if (e.preloadBytes > 0) parts.push(dirBuf.subarray(e.preloadOffset, e.preloadOffset + e.preloadBytes));
  if (e.length > 0) {
    if (e.archiveIndex === 0x7fff) {
      parts.push(dirBuf.subarray(absOffset(e.archiveIndex, e.offset), absOffset(e.archiveIndex, e.offset) + e.length));
    } else {
      const vol = `${dir}\\${base}_${String(e.archiveIndex).padStart(3, "0")}.vpk`;
      const volBuf = readFile(vol);
      parts.push(volBuf.subarray(e.offset, e.offset + e.length));
    }
  }
  return { entry: e, data: Buffer.concat(parts) };
}

/** 按关键字过滤材质路径 */
export function findMaterials(files, keywords = ["concrete", "dev/", "brick", "tools/", "concrete/"]) {
  const mats = files.filter((f) => f.startsWith("materials/") && f.endsWith(".vmt"));
  const hit = (f) => keywords.some((k) => f.toLowerCase().includes(k.toLowerCase()));
  return mats.filter(hit);
}



