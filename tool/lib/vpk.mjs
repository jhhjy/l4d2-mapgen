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

// =====================================================================
// 以下为 R345 追加：目录项级 API（读数据 / CRC32 自校验 / 按扩展名列举）
// 说明：旧的 listVpk / extractFile / findMaterials 原样保留在上方，
//       因为 auto-material-scan / build_campaign / coord2map 等十余个工具
//       仍在用它们，不能改名或删除。
// =====================================================================

// =====================================================================
// tool/lib/vpk.mjs —— VPK 只读解析公共库（无第三方依赖）
// ---------------------------------------------------------------------
// 为什么要有这个库：
//   本机实测 vpk.exe x <包> <文件> 退出码 0 但一个文件都不落地（换 cwd、
//   换相对/绝对路径、换正反斜杠都无效）。与其依赖不可靠的外部行为，不如
//   按格式自己解析；同时 installed_audit 与 mission_audit 两个工具都要读
//   包内条目，抽成库避免重复实现。
//
// VPK 格式要点（本库只读，不写）：
//   * 文件头：signature = 0x55AA1234（小端），随后是 version；
//     v1 头 12 字节（sig/ver/treeSize），v2 头 28 字节（多 4 个 section 尺寸）。
//   * 目录树：三层嵌套 —— 扩展名层 -> 路径层 -> 文件名层，空串表示该层结束；
//     每条文件记录 18 字节：crc32(4) preloadBytes(2) archiveIndex(2)
//     offset(4) length(4) 终止符(2=0xFFFF)，其后跟 preloadBytes 字节的
//     「预载数据」（小文件直接内嵌在目录树里）。
//   * 数据段：紧跟目录树之后；条目 offset 相对数据段起点。
//     archiveIndex == 0x7FFF 表示数据在本文件内，否则在分卷
//     <基名>_NNN.vpk 里。
// =====================================================================

import fs from "node:fs";
import path from "node:path";

// ---------- CRC32 查表（VPK 每条记录自带该条目原始数据的 crc32） ----------
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i += 1) {
    let c = i;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[i] = c >>> 0;
  }
  return t;
})();

/** 计算缓冲区增量 CRC32 的初始状态 */
export function crc32Init() { return 0xffffffff; }

/** 把一块数据并入 CRC32 状态 */
export function crc32Update(state, buf) {
  let c = state;
  for (let i = 0; i < buf.length; i += 1) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return c >>> 0;
}

/** 收敛 CRC32 状态为最终值 */
export function crc32Final(state) { return (state ^ 0xffffffff) >>> 0; }

/**
 * 打开一个 VPK，解析目录树（不读数据段，速度快）。
 * @param {string} vpkPath VPK 绝对路径
 */
export function openVpk(vpkPath) {
  const fd = fs.openSync(vpkPath, "r");
  try {
    const hdr = Buffer.alloc(28);
    fs.readSync(fd, hdr, 0, 28, 0);
    const sig = hdr.readUInt32LE(0);
    if (sig !== 0x55aa1234) throw new Error("signature=0x" + sig.toString(16) + "，不是 VPK：" + vpkPath);
    const version = hdr.readUInt32LE(4);
    let headerSize;
    if (version === 1) headerSize = 12;
    else if (version === 2) headerSize = 28;
    else throw new Error("未知 VPK 版本 " + version + "：" + vpkPath);

    const treeSize = hdr.readUInt32LE(8);
    if (treeSize <= 0 || treeSize > 64 * 1024 * 1024) throw new Error("treeSize 异常：" + treeSize);

    const tree = Buffer.alloc(treeSize);
    if (fs.readSync(fd, tree, 0, treeSize, headerSize) !== treeSize) throw new Error("目录树读取不完整");

    // 三层嵌套扫描
    const st = { p: 0 };
    const readStr = () => {
      const s = st.p;
      while (st.p < tree.length && tree[st.p] !== 0) st.p += 1;
      const v = tree.toString("utf8", s, st.p);
      st.p += 1;
      return v;
    };

    const entries = [];
    for (let ext = readStr(); ext !== ""; ext = readStr()) {
      for (let dir = readStr(); dir !== ""; dir = readStr()) {
        for (let base = readStr(); base !== ""; base = readStr()) {
          if (st.p + 18 > tree.length) throw new Error("目录树在记录中途截断");
          const crc = tree.readUInt32LE(st.p); st.p += 4;
          const preloadBytes = tree.readUInt16LE(st.p); st.p += 2;
          const archiveIndex = tree.readUInt16LE(st.p); st.p += 2;
          const off = tree.readUInt32LE(st.p); st.p += 4;
          const len = tree.readUInt32LE(st.p); st.p += 4;
          const term = tree.readUInt16LE(st.p); st.p += 2;
          if (term !== 0xffff) throw new Error("条目 " + base + "." + ext + " 终止符异常：0x" + term.toString(16));
          const preloadStart = st.p;
          st.p += preloadBytes;
          const name = (dir ? dir + "/" : "") + base + (ext ? "." + ext : "");
          entries.push({ name, crc, preloadBytes, preloadStart, archiveIndex, off, len });
        }
      }
    }

    return { path: vpkPath, version, headerSize, treeSize, entries, names: entries.map((e) => e.name), tree };
  } finally {
    fs.closeSync(fd);
  }
}

/**
 * 分块读取一条条目的完整内容（preload + 数据段），并做 CRC32 自校验。
 * @param {object} vpk openVpk 的返回值
 * @param {object} entry 目录树里的条目
 * @param {(chunk:Buffer)=>void} [onChunk] 每块数据的回调（用于边读边算哈希）
 */
export function readEntry(vpk, entry, onChunk) {
  const mainFd = fs.openSync(vpk.path, "r");
  let dataFd = mainFd;
  let closeAfter = false;
  const chunks = [];
  try {
    const dataBase = vpk.headerSize + vpk.treeSize;
    // vpk.exe 打的 addon：offset 相对数据区；Valve 官方 pak：offset 是文件内绝对偏移
    const relLayout = vpk.entries.some((x) => x.archiveIndex === 0x7fff && x.len > 0 && x.off < dataBase);
    let dataStart = entry.archiveIndex === 0x7fff && relLayout ? dataBase + entry.off : entry.off;
    if (entry.archiveIndex !== 0x7fff) {
      // 【R487 修正】分卷文件名是 pak01_011.vpk，而不是 pak01_dir_011.vpk：
      //   原来的写法只去掉了 ".vpk"，没去掉 "_dir" 后缀，导致读任何跨分卷条目都报
      //   「指向缺失分卷 pak01_dir_011.vpk」。这里连同 _dir 一起剥掉。
      const vol = vpk.path.replace(/_dir\.vpk$/i, "").replace(/\.vpk$/i, "") + "_" + String(entry.archiveIndex).padStart(3, "0") + ".vpk";
      if (!fs.existsSync(vol)) throw new Error(entry.name + " 指向缺失分卷 " + path.basename(vol));
      dataFd = fs.openSync(vol, "r");
      dataStart = entry.off;
      closeAfter = true;
    }

    let crc = crc32Init();
    let bytes = 0;
    const emit = (buf) => {
      crc = crc32Update(crc, buf);
      bytes += buf.length;
      if (onChunk) onChunk(buf);
      // 【R662 修正】不带回调时必须复制本块：4MB 读缓冲会被后续 readSync 复用，
      //   超过 4MB 的条目（如 4,194,524 B 的 VTF）若只存 subarray 视图，首块前若干字节会被尾块覆盖；
      //   CRC 仍按真实数据流计算并通过，但返回的 buffer 已与 CRC 不符（R656 曾披露此债）。
      //   带回调模式由调用方同步消费，无需复制。
      else chunks.push(Buffer.from(buf));
    };

    // 预载数据内嵌在目录树里
    if (entry.preloadBytes) {
      emit(vpk.tree.subarray(entry.preloadStart, entry.preloadStart + entry.preloadBytes));
    }

    // 数据段分块读取（每块 4 MB，避免大 BSP 一次进内存）
    if (entry.len) {
      const buf = Buffer.allocUnsafe(4 * 1024 * 1024);
      let remaining = entry.len;
      let pos = dataStart;
      while (remaining > 0) {
        const n = fs.readSync(dataFd, buf, 0, Math.min(buf.length, remaining), pos);
        if (n <= 0) throw new Error(entry.name + " 数据不完整：期望 " + entry.len + " 实读 " + (entry.len - remaining));
        emit(buf.subarray(0, n));
        remaining -= n;
        pos += n;
      }
    }

    return { bytes, crcOk: crc32Final(crc) === (entry.crc >>> 0), buffer: onChunk ? null : Buffer.concat(chunks) };
  } finally {
    if (closeAfter) fs.closeSync(dataFd);
    fs.closeSync(mainFd);
  }
}

/** 便捷方法：把一条条目直接读成 UTF-8 字符串（用于 mission / addoninfo 这类小文本） */
export function readEntryText(vpk, entry) {
  return readEntry(vpk, entry).buffer.toString("utf8");
}

/** 便捷方法：列出某扩展名（不含点，如 bsp）的全部条目 */
export function entriesByExt(vpk, ext) {
  const suffix = "." + String(ext).toLowerCase().replace(/^\./, "");
  return vpk.entries.filter((e) => e.name.toLowerCase().endsWith(suffix));
}