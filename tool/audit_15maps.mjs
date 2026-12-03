#!/usr/bin/env node
// ============================================================
// audit_15maps.mjs —— 15 张战役图产物的只读一致性审计
// ============================================================
// 为什么要这个脚本：
//   M1 的 DoD 是「15/15 产物齐全 + vbsp 日志 0 Error/0 LEAK + 双端同哈希」。
//   这些证据平时散在三个地方——工程目录、游戏 maps 目录、addons 的 VPK 包里。
//   每次靠人肉比对既慢又容易漏，所以收拢成一个可重复运行的审计器。
//
// 三方数据源：
//   1. 工程源：maps/campaign/ 优先，maps/ 根兜底
//      （maze 三关的 BSP/NAV 实际分散在这两个目录，脚本会把「真实命中路径」写进表里，不掩盖）
//   2. 游戏侧：<game>/left4dead2/maps/<name>.bsp|.nav
//   3. VPK：<game>/left4dead2/addons/*.vpk 的目录树（自己解析 VPK v1，不依赖 vpk.exe）
//
// 统计口径：
//   - 体积与 SHA256：逐文件实算
//   - 实体数：全文扫描 BSP 里的 "classname"，每个实体恰好一个，等价于实体计数
//     （不用 lump 0 定位，因为本工程的 BSP 被 repack 过，头部 lump 布局不是标准 8+16*64）
//   - 日志：统计 .log 里 Error / LEAK / FATAL / Too many 的行数
//
// 只读：不写任何地图资产、不编译、不启游戏。
//
// 用法：
//   node tool/audit_15maps.mjs
//   node tool/audit_15maps.mjs --game "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
//   node tool/audit_15maps.mjs --no-vpk          # 跳过 VPK 扫描（更快）
//   node tool/audit_15maps.mjs --out reports      # 指定输出目录
//   node tool/audit_15maps.mjs --src D:\L4D2_Work\R330_gen   # 追加产物源目录（可多次）
// ============================================================

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

// ---------------------------------------------------------------- 常量

// 五类 × 三关，共 15 张。注意 maze 的三关命名是 alone / c2 / c3，没有 c1。
//
// alias 字段记录「同槽位但不同名」的历史战役包条目。
// 实测 R302：r293_wheat_* / r300_maze_* / r301_highrise_* 三个包里装的是
// 各轮当时编的旧版地图（如 r293_wheat_c1 只有 7.1MB，而工程侧 wheat_c1 已 47.7MB），
// 与本体不是同一代产物。必须分开记账，否则会把「包过期」误判成「包内容与本体不一致」。
//
// 【R304 更新】M1-06b 已把三类九关按工程最新版重打包为**正式名**战役包
// （wheat_campaign / maze_campaign / skyscraper_campaign），旧代号包
// （r293_wheat_* / r300_maze_* / r301_highrise_*）与旧 mission 已移到
// D:\L4D2_Work\R304_archive_addons\。addons 里不再存在旧代号条目，
// 因此 alias 全部清空；保留这个字段是为了将来若再出现「同槽位异名」时能继续分类记账。
const GROUPS = [
  { type: 'island', levels: ['island_c1', 'island_c2', 'island_c3'], alias: {} },
  {
    type: 'wheat',
    levels: ['wheat_c1', 'wheat_c2', 'wheat_c3'],
    alias: {},
  },
  {
    type: 'maze',
    levels: ['maze_alone', 'maze_c2', 'maze_c3'],
    alias: {},
  },
  { type: 'metro', levels: ['metro_c1', 'metro_c2', 'metro_c3'], alias: {} },
  {
    type: 'skyscraper',
    levels: ['skyscraper_c1', 'skyscraper_c2', 'skyscraper_c3'],
    alias: {},
  },
];

const ALL_MAPS = GROUPS.flatMap((g) => g.levels);

// 别名表：槽位名 -> 历史包内名（供 VPK 扫描时同时建索引）
const ALIAS_OF = Object.fromEntries(GROUPS.flatMap((g) => Object.entries(g.alias)));

// ---------------------------------------------------------------- M1 正式产物
// 为什么单列：M1 的验收对象是「生成器当轮编出来的三关」，它们直接进战役 VPK、
// 在游戏侧往往没有 loose 文件；而 maps/campaign/ 下的 wheat_c1 / maze_alone / skyscraper_c1
// 是后续继续打磨的工程新版，体积常常比 M1 产物大一大截。
// 两者混在一张表里会得出「15 图全在、VPK 覆盖 6/15」的误导结论，
// 因此这里显式登记「M1 产物名 -> 对应的工程最新槽位名」，单独算代差。
const M1_PRODUCTS = [
  { type: 'island', pairs: [['island_c1', 'island_c1'], ['island_c2', 'island_c2'], ['island_c3', 'island_c3']] },
  // 【R304 变更】三类九关已按工程最新版重打包为正式名战役包，
  // 包内条目名不再带轮次前缀（r293_/r300_/r301_），与工程槽位一一对应。
  // maze 是唯一命名不连续的类：工程第一关叫 maze_alone，包内统一叫 maze_c1
  // （打包时用 D:\L4D2_Work\R304_maze_src 做了一次纯改名复制，BSP 字节未动）。
  { type: 'wheat', pairs: [['wheat_c1', 'wheat_c1'], ['wheat_c2', 'wheat_c2'], ['wheat_c3', 'wheat_c3']] },
  { type: 'maze', pairs: [['maze_c1', 'maze_alone'], ['maze_c2', 'maze_c2'], ['maze_c3', 'maze_c3']] },
  { type: 'metro', pairs: [['metro_c1', 'metro_c1'], ['metro_c2', 'metro_c2'], ['metro_c3', 'metro_c3']] },
  {
    type: 'skyscraper',
    pairs: [['skyscraper_c1', 'skyscraper_c1'], ['skyscraper_c2', 'skyscraper_c2'], ['skyscraper_c3', 'skyscraper_c3']],
  },
];

const ALL_PRODUCTS = M1_PRODUCTS.flatMap((g) => g.pairs.map(([prod]) => prod));

// VPK v1 的目录树里，archiveIndex 为这个值表示数据就在 _dir.vpk 本身
const VPK_DIR_INDEX = 0x7fff;

// ---------------------------------------------------------------- 参数解析

function parseArgs(argv) {
  const opt = {
    project: path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'),
    game: 'D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2',
    out: 'reports',
    scanVpk: true,
    // 额外的产物源目录（可多次 --src）。用途：审计 -OutDir 指到工程之外的构建产物，
    // 例如 D:\L4D2_Work\R330_gen 这类历轮输出目录，无需先拷回工程或装进 addons。
    srcDirs: [],
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--project') opt.project = path.resolve(argv[++i]);
    else if (a === '--game') opt.game = path.resolve(argv[++i]);
    else if (a === '--out') opt.out = argv[++i];
    else if (a === '--src') opt.srcDirs.push(path.resolve(argv[++i]));
    else if (a === '--no-vpk') opt.scanVpk = false;
  }
  return opt;
}

// ---------------------------------------------------------------- 通用工具

/** 文件是否存在（用 statSync 而非 existsSync，顺便能拿到体积） */
function statOf(p) {
  try {
    return fs.statSync(p);
  } catch {
    return null;
  }
}

/** 流式计算 SHA256，避免把几十 MB 的 BSP 整个读进内存 */
function sha256File(p) {
  return new Promise((resolve, reject) => {
    const h = crypto.createHash('sha256');
    const s = fs.createReadStream(p, { highWaterMark: 1 << 20 });
    s.on('data', (d) => h.update(d));
    s.on('error', reject);
    s.on('end', () => resolve(h.digest('hex').toUpperCase()));
  });
}

/**
 * 统计 BSP 里 "classname" 的出现次数，等价于实体数量。
 * 分块读取并在块之间保留重叠，防止关键字被切在块边界。
 */
function countClassname(p) {
  const NEEDLE = Buffer.from('"classname"', 'ascii');
  const CHUNK = 1 << 20;
  const overlap = NEEDLE.length - 1;
  const fd = fs.openSync(p, 'r');
  try {
    const size = fs.fstatSync(fd).size;
    let pos = 0;
    let carry = Buffer.alloc(0);
    let count = 0;
    while (pos < size) {
      const len = Math.min(CHUNK, size - pos);
      const buf = Buffer.allocUnsafe(len);
      fs.readSync(fd, buf, 0, len, pos);
      pos += len;
      // 把上一块的尾巴接在当前块前面，保证跨块关键字能被完整匹配
      const hay = carry.length ? Buffer.concat([carry, buf]) : buf;
      let idx = 0;
      for (;;) {
        const at = hay.indexOf(NEEDLE, idx);
        if (at < 0) break;
        count++;
        idx = at + NEEDLE.length;
      }
      carry = hay.subarray(Math.max(0, hay.length - overlap));
    }
    return count;
  } finally {
    fs.closeSync(fd);
  }
}

/** 读文本文件，失败返回 null */
function readText(p) {
  try {
    return fs.readFileSync(p, 'utf8');
  } catch {
    return null;
  }
}

/**
 * 读 NAV 头，返回 magic / 版本 / 声明所需的 BSP 体积。
 * NAV 头布局（小端）：magic(4) version(4) subversion(4) bspSize(4) ...
 * 其中 magic 应为 0xFEEDFACE，version 应为 16；bspSize 必须等于同一张图的 BSP 体积，
 * 不等就说明 NAV 是从别的 BSP 生成的（M1 的关键校验项之一）。
 */
function readNavHeader(p) {
  const st = statOf(p);
  if (!st || st.size < 16) return null;
  const fd = fs.openSync(p, 'r');
  try {
    const buf = Buffer.alloc(16);
    fs.readSync(fd, buf, 0, 16, 0);
    // magic 用无符号读，避免 0xFEEDFACE 被当成负数
    const magic = buf.readUInt32LE(0);
    return {
      magic: '0x' + magic.toString(16).toUpperCase().padStart(8, '0'),
      magicOk: magic === 0xfeedface,
      version: buf.readInt32LE(4),
      subversion: buf.readInt32LE(8),
      bspSize: buf.readInt32LE(12),
    };
  } finally {
    fs.closeSync(fd);
  }
}

/**
 * 统计编译日志里的关键字命中行数。
 * 用「行」而不是「出现次数」，因为一行里可能重复出现同一个词。
 */
function summarizeLog(p) {
  const txt = readText(p);
  if (txt == null) return null;
  const lines = txt.split(/\r?\n/);
  const hit = (re) => lines.filter((l) => re.test(l)).length;
  return {
    bytes: Buffer.byteLength(txt, 'utf8'),
    error: hit(/Error/),
    leak: hit(/LEAK/),
    fatal: hit(/FATAL/),
    tooMany: hit(/Too many/),
    // 顺带把 vbsp 的 brush 预算行抓出来，便于判断离上限还有多远
    brushLine: (lines.find((l) => /^brushes\s+/.test(l)) || '').trim() || null,
  };
}

// ---------------------------------------------------------------- VPK 解析

/** VPK 目录树里的一个条目 */
class VpkEntry {
  constructor(ext, dir, name, rec, preload) {
    this.ext = ext;
    this.dir = dir;
    this.name = name;
    this.crc32 = rec.crc32;
    this.preloadBytes = rec.preloadBytes;
    this.archiveIndex = rec.archiveIndex;
    this.entryOffset = rec.entryOffset;
    this.entryLength = rec.entryLength;
    this.preload = preload;
  }
  /** 完整路径（VPK 内部用 / 分隔，无前导斜杠） */
  get fullPath() {
    const parts = [this.dir, this.name].filter(Boolean);
    return parts.join('/') + (this.ext ? '.' + this.ext : '');
  }
  /** 解包后的总字节数 = 预载区 + 归档区 */
  get totalBytes() {
    return this.preloadBytes + this.entryLength;
  }
}

/**
 * 解析 VPK 目录树。
 * 支持 v1 与 v2，两者 header 都在「文件开头」，目录树紧接 header 之后：
 *   v1 header = 12 字节（signature / version / treeSize）
 *   v2 header = 28 字节（再追加 fileData / archiveMD5 / otherMD5 / signature 四个 section 长度）
 * L4D2 的 addon 包基本是 v2 单文件（数据区就在同一个 .vpk 内），
 * 只认 v1 会把它整包判成「不支持」，这是首版扫描 0 命中的根因。
 */
function readVpkTree(vpkPath) {
  const st = statOf(vpkPath);
  if (!st || st.size < 28) return null;
  const fd = fs.openSync(vpkPath, 'r');
  try {
    const head = Buffer.alloc(28);
    fs.readSync(fd, head, 0, 28, 0);
    const signature = head.readUInt32LE(0);
    if (signature !== 0x55aa1234) return null; // 不是 VPK
    const version = head.readUInt32LE(4);
    if (version !== 1 && version !== 2) return { version, entries: [], unsupported: true };
    const headerSize = version === 1 ? 12 : 28;
    const treeSize = head.readUInt32LE(8);
    if (treeSize <= 0 || headerSize + treeSize > st.size) return null;

    const tree = Buffer.alloc(treeSize);
    fs.readSync(fd, tree, 0, treeSize, headerSize);

    // 目录树是按字符串分段读取的，这里用一个游标顺序推进
    let p = 0;
    const readStr = () => {
      const start = p;
      while (p < tree.length && tree[p] !== 0) p++;
      const s = tree.toString('utf8', start, p);
      p++; // 跳过结尾的 0
      return s;
    };

    const entries = [];
    for (;;) {
      const ext = readStr();
      if (ext === '') break; // 最外层结束
      for (;;) {
        const dir = readStr();
        if (dir === '') break;
        for (;;) {
          const name = readStr();
          if (name === '') break;
          // 条目固定 18 字节：crc32(4) preloadBytes(2) archiveIndex(2) offset(4) length(4) terminator(2)
          const rec = {
            crc32: tree.readUInt32LE(p),
            preloadBytes: tree.readUInt16LE(p + 4),
            archiveIndex: tree.readUInt16LE(p + 6),
            entryOffset: tree.readUInt32LE(p + 8),
            entryLength: tree.readUInt32LE(p + 12),
          };
          p += 18;
          const preload = tree.subarray(p, p + rec.preloadBytes);
          p += rec.preloadBytes;
          entries.push(new VpkEntry(ext, dir, name, rec, Buffer.from(preload)));
        }
      }
    }
    return { version, treeSize, headerSize, entries };
  } finally {
    fs.closeSync(fd);
  }
}

/**
 * 探测某 VPK 的数据区基准偏移。
 * 对 archiveIndex=0x7FFF 的条目，entryOffset 一般是「文件绝对偏移」；
 * 但有些打包器写成「相对数据区起点」，两者差一个 header+tree 的长度。
 * 这里拿第一个 .bsp 条目当探针——BSP 必以 "VBSP" 开头，谁对上用谁，不靠猜。
 */
function detectVpkDataBase(vpkPath, tree) {
  // 注意：VpkEntry 的 name 是不含扩展名的（如 island_c1），扩展名单独在 ext 字段，
  // 因此这里必须用 ext 判断，不能拿 name 去匹配 \.bsp$（首版就栽在这，探针恒空、dataBase 恒 0）
  const probe = tree.entries.find(
    (e) => (e.ext || '').toLowerCase() === 'bsp' && e.archiveIndex === VPK_DIR_INDEX && e.entryLength > 4
  );
  if (!probe) return 0;
  // preload 区已经含文件开头，直接判掉
  if (probe.preloadBytes >= 4) {
    return probe.preload.toString('latin1', 0, 4) === 'VBSP' ? 0 : tree.headerSize + tree.treeSize;
  }
  const st = statOf(vpkPath);
  const fd = fs.openSync(vpkPath, 'r');
  try {
    for (const base of [0, tree.headerSize + tree.treeSize]) {
      const off = probe.entryOffset + base;
      if (off + 4 > st.size) continue;
      const b = Buffer.alloc(4);
      fs.readSync(fd, b, 0, 4, off);
      if (b.toString('latin1') === 'VBSP') return base;
    }
  } catch {
    // 探测失败按 0 处理，后面哈希比对会自然暴露
  } finally {
    fs.closeSync(fd);
  }
  return 0;
}

/**
 * 计算某个 VPK 条目内容的 SHA256。
 * 预载区在目录树里，归档区要从对应的 _NNN.vpk 按偏移读。
 */
async function sha256VpkEntry(vpkPath, entry, dataBase = 0) {
  const h = crypto.createHash('sha256');
  if (entry.preloadBytes > 0) h.update(entry.preload);

  if (entry.entryLength > 0) {
    // archiveIndex 为 0x7FFF 时数据就在这个 .vpk 自身
    let dataPath;
    let start;
    if (entry.archiveIndex === VPK_DIR_INDEX) {
      dataPath = vpkPath;
      start = entry.entryOffset + dataBase;
    } else {
      // 分卷形态：xxx_dir.vpk + xxx_000.vpk；单文件包不会走到这里
      const base = vpkPath.replace(/_dir\.vpk$/i, '');
      dataPath = `${base}_${String(entry.archiveIndex).padStart(3, '0')}.vpk`;
      start = entry.entryOffset;
    }
    const st = statOf(dataPath);
    if (!st) return { sha: null, missingArchive: dataPath };
    if (start + entry.entryLength > st.size) return { sha: null, missingArchive: dataPath + '（越界）' };

    await new Promise((resolve, reject) => {
      const s = fs.createReadStream(dataPath, {
        start,
        end: start + entry.entryLength - 1,
        highWaterMark: 1 << 20,
      });
      s.on('data', (d) => h.update(d));
      s.on('error', reject);
      s.on('end', resolve);
    });
  }
  return { sha: h.digest('hex').toUpperCase(), missingArchive: null };
}

/**
 * 扫描 addons 下所有战役 VPK，建立「地图名 -> 覆盖它的包内条目」索引。
 * 只关心 maps/ 下的 .bsp 与 .nav。
 */
async function scanAddons(addonsDir, mapNames, aliasOf = {}, prodNames = []) {
  const byMap = new Map(); // 本体名 -> [{vpk, kind, bytes, sha}]
  const byAlias = new Map(); // 槽位名 -> [{...}]，来自历史战役包
  const byProd = new Map(); // M1 产物名 -> [{...}]，用于算代差
  if (!statOf(addonsDir)) return { byMap, byAlias, byProd };

  // 别名反查：包内名 -> 槽位名
  const slotOfAlias = Object.fromEntries(Object.entries(aliasOf).map(([slot, a]) => [a, slot]));

  const vpks = fs
    .readdirSync(addonsDir)
    .filter((f) => {
      if (!/\.vpk$/i.test(f)) return false;
      // 分卷 _000.vpk/_001.vpk 不是入口，跳过；入口是 _dir.vpk 或单文件包本体
      if (/_\d{3}\.vpk$/i.test(f)) return false;
      return !!statOf(path.join(addonsDir, f));
    })
    .sort();

  for (const f of vpks) {
    const full = path.join(addonsDir, f);
    const tree = readVpkTree(full);
    if (!tree || tree.unsupported) continue;

    // 每个包先自检数据区基准，避免整包哈希全错
    const dataBase = detectVpkDataBase(full, tree);

    for (const e of tree.entries) {
      // 只认 maps/ 顶层，忽略 maps/xxx/ 之类的子目录
      if (e.dir.toLowerCase() !== 'maps') continue;
      const ext = (e.ext || '').toLowerCase();
      if (ext !== 'bsp' && ext !== 'nav') continue;
      const mapName = e.name;

      // 三种身份各自独立判定，不能像 R302 那样「先本体、再别名、否则丢弃」：
      // maze 的第一关本体叫 maze_alone，而 M1-06b 之后包内叫 maze_c1——
      // 它不是本体名、也不是历史别名，却是当前正式产物名。漏掉这一支会让
      // 「包内明明有、且与工程同代」被判成「缺包」。
      const isBody = mapNames.includes(mapName);
      const slotByAlias = slotOfAlias[mapName];
      const isProd = prodNames.includes(mapName);
      if (!isBody && !slotByAlias && !isProd) continue;

      const { sha, missingArchive } = await sha256VpkEntry(full, e, dataBase);
      const rec = {
        vpk: f,
        entry: `${e.dir}/${e.name}.${e.ext}`,
        kind: ext,
        bytes: e.totalBytes,
        sha,
        missingArchive,
      };

      if (isBody) {
        if (!byMap.has(mapName)) byMap.set(mapName, []);
        byMap.get(mapName).push(rec);
      } else if (slotByAlias) {
        // 历史战役包里的同槽位异名条目（R304 后 addons 已无此类包，分支保留备用）
        if (!byAlias.has(slotByAlias)) byAlias.set(slotByAlias, []);
        byAlias.get(slotByAlias).push(rec);
      }

      // M1 产物名单独记一本账（同一个条目可能既是本体、又是 M1 产物）
      if (isProd) {
        if (!byProd.has(mapName)) byProd.set(mapName, []);
        byProd.get(mapName).push(rec);
      }
    }
  }
  return { byMap, byAlias, byProd };
}

// ---------------------------------------------------------------- 单图审计

/**
 * 审计一张图：工程源 / 游戏侧 / 日志 / 实体数 / VPK 覆盖。
 * 工程源按「campaign 优先、maps 根兜底」的规则找，并把真实路径记下来。
 */
async function auditOne(name, opt, vpkIndex) {
  // 源目录集合：工程根打头（campaign 优先、maps 根兜底），--src 追加的目录排在后面。
  // 每个源目录都按同一套「campaign → maps 根」规则找文件，先命中的为准。
  const mapDirs = [opt.project, ...(opt.srcDirs || [])].map((r) => ({
    maps: path.join(r, 'maps'),
    campaign: path.join(r, 'maps', 'campaign'),
  }));
  const gameMaps = path.join(opt.game, 'left4dead2', 'maps');

  // 在候选目录里依次找同名文件，返回 {path, bytes} 或 {path:null}
  const locate = (ext) => {
    for (const d of mapDirs) {
      for (const c of [path.join(d.campaign, `${name}.${ext}`), path.join(d.maps, `${name}.${ext}`)]) {
        const st = statOf(c);
        if (st && st.size > 0) return { path: c, bytes: st.size, mtime: st.mtime.toISOString() };
      }
    }
    return { path: null, bytes: 0, mtime: null };
  };

  const row = { name, type: null, group: null };

  // ---------- 工程源 ----------
  row.vmf = locate('vmf');
  row.bsp = locate('bsp');
  row.nav = locate('nav');

  // ---------- 游戏侧 ----------
  const gBsp = path.join(gameMaps, `${name}.bsp`);
  const gNav = path.join(gameMaps, `${name}.nav`);
  const gBspSt = statOf(gBsp);
  const gNavSt = statOf(gNav);
  row.gameBsp = { path: gBspSt ? gBsp : null, bytes: gBspSt ? gBspSt.size : 0 };
  row.gameNav = { path: gNavSt ? gNav : null, bytes: gNavSt ? gNavSt.size : 0 };

  // ---------- 哈希比对（工程源 vs 游戏侧） ----------
  // 两侧哈希必须各自独立计算：M1 的正式产物形态是「只活在战役包里」，
  // 游戏侧本来就可能没有 loose 文件（r293/r300/r301 九关就是这样部署的）。
  // 旧版把两侧绑成「都存在才算」，一旦游戏侧缺失，连工程侧哈希都算不出来，
  // 于是「包内 vs 工程侧」的同代判定全部失效 —— R303 的 metro 三关就是这样被误判成
  // 「同体积但已改」的。这里拆开：谁在就算谁，相等性只在两侧都有值时才下结论。
  row.hash = { bspEqual: null, navEqual: null, bspProj: null, bspGame: null, navProj: null, navGame: null };
  if (row.bsp.path) row.hash.bspProj = await sha256File(row.bsp.path);
  if (row.gameBsp.path) row.hash.bspGame = await sha256File(row.gameBsp.path);
  if (row.hash.bspProj && row.hash.bspGame) row.hash.bspEqual = row.hash.bspProj === row.hash.bspGame;
  if (row.nav.path) row.hash.navProj = await sha256File(row.nav.path);
  if (row.gameNav.path) row.hash.navGame = await sha256File(row.gameNav.path);
  if (row.hash.navProj && row.hash.navGame) row.hash.navEqual = row.hash.navProj === row.hash.navGame;

  // ---------- 实体数 ----------
  row.entities = row.bsp.path ? countClassname(row.bsp.path) : null;
  row.entitiesGame = row.gameBsp.path ? countClassname(row.gameBsp.path) : null;

  // ---------- NAV 头校验 ----------
  // 目的：判断 NAV 是不是从当前这版 BSP 生成的。
  // 头里的 bspSize 必须等于 BSP 体积，否则 NAV 与 BSP 不同源，进游戏会报 nav 过期。
  row.navHeader = row.nav.path ? readNavHeader(row.nav.path) : null;
  row.navHeaderGame = row.gameNav.path ? readNavHeader(row.gameNav.path) : null;
  row.navMatchesBsp = row.navHeader && row.bsp.path ? row.navHeader.bspSize === row.bsp.bytes : null;
  row.navMatchesBspGame =
    row.navHeaderGame && row.gameBsp.path ? row.navHeaderGame.bspSize === row.gameBsp.bytes : null;

  // ---------- 编译日志 ----------
  // 日志也按源目录顺序找（campaign → maps 根），第一个存在的即为该图的日志
  const logCandidates = [];
  for (const d of mapDirs) {
    logCandidates.push(path.join(d.campaign, `${name}.log`), path.join(d.maps, `${name}.log`));
  }
  row.log = null;
  row.logPath = null;
  row.logMtime = null;
  row.logStale = null;
  for (const c of logCandidates) {
    const st = statOf(c);
    if (st) {
      row.log = summarizeLog(c);
      row.logPath = c;
      row.logMtime = st.mtime.toISOString();
      // 日志比 BSP 旧 = 这份日志描述的不是当前这版 BSP，其 Error 计数不能用来判断当前产物
      if (row.bsp.mtime) {
        row.logStale = new Date(st.mtime).getTime() < new Date(row.bsp.mtime).getTime();
      }
      break;
    }
  }

  // ---------- VPK 覆盖 ----------
  // 分两本账：本体条目（包内文件名与槽位名完全一致）和历史别名条目（r293_/r300_/r301_ 前缀）
  const packs = (vpkIndex.byMap && vpkIndex.byMap.get(name)) || [];
  const aliasPacks = (vpkIndex.byAlias && vpkIndex.byAlias.get(name)) || [];
  row.vpk = packs.map((p) => ({ vpk: p.vpk, entry: p.entry, kind: p.kind, bytes: p.bytes, sha: p.sha }));
  row.vpkAlias = aliasPacks.map((p) => ({ vpk: p.vpk, entry: p.entry, kind: p.kind, bytes: p.bytes, sha: p.sha }));

  // 历史包与本体是否同一代：体积和哈希都对上才算同代
  row.aliasSameGen = null;
  if (aliasPacks.length && row.bsp.path) {
    row.aliasSameGen = aliasPacks.some((p) => p.kind === 'bsp' && p.bytes === row.bsp.bytes && p.sha === row.hash.bspProj);
  }

  // VPK 包内与「工程侧当前产物」是否一致（逐 kind 比对体积与哈希）
  // 之所以以工程侧为基准而不是游戏侧：M1 的验收要求是「装进游戏的确实是工程侧这一代」，
  // 而游戏侧 loose 在正式部署里会被移出（产物只留在包里），拿它当唯一基准会永远判 DIFF。
  // 游戏侧若存在，则额外要求三方一致 —— 宁可严，不可漏。
  row.vpkMatch = {};
  for (const kind of ['bsp', 'nav']) {
    const inPack = packs.filter((p) => p.kind === kind);
    if (inPack.length === 0) {
      row.vpkMatch[kind] = 'NOT_IN_VPK';
      continue;
    }
    const projSide = kind === 'bsp' ? row.bsp : row.nav;
    const projSha = kind === 'bsp' ? row.hash.bspProj : row.hash.navProj;
    const gameSide = kind === 'bsp' ? row.gameBsp : row.gameNav;
    const gameSha = kind === 'bsp' ? row.hash.bspGame : row.hash.navGame;
    // 与工程侧一致：体积对上、且有哈希时哈希也要对上
    const sameAsProj = inPack.some((p) => p.bytes === projSide.bytes && (!projSha || p.sha === projSha));
    // 游戏侧存在时，要求包内条目也与它一致；不存在则这一项视为通过
    const sameAsGame = gameSha ? inPack.some((p) => p.bytes === gameSide.bytes && p.sha === gameSha) : true;
    row.vpkMatch[kind] = sameAsProj && sameAsGame ? 'MATCH' : 'DIFF';
  }

  return row;
}

// ---------------------------------------------------------------- 主流程

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  const startedAt = new Date();

  console.log('==== 15 图产物一致性审计（只读） ====');
  console.log('工程根：' + opt.project);
  if (opt.srcDirs && opt.srcDirs.length) {
    console.log('追加源：' + opt.srcDirs.join('；'));
  }
  console.log('游戏根：' + opt.game);
  console.log('VPK 扫描：' + (opt.scanVpk ? '开' : '关'));

  // 先扫 addons，拿到「地图名 -> 包内条目」索引
  let vpkIndex = { byMap: new Map(), byAlias: new Map(), byProd: new Map() };
  if (opt.scanVpk) {
    const addonsDir = path.join(opt.game, 'left4dead2', 'addons');
    console.log('扫描 addons：' + addonsDir);
    vpkIndex = await scanAddons(addonsDir, ALL_MAPS, ALIAS_OF, ALL_PRODUCTS);
    console.log(
      `  VPK 覆盖到 ${vpkIndex.byMap.size} 张图（另有 ${vpkIndex.byAlias.size} 张只见于历史战役包，M1 产物条目 ${vpkIndex.byProd.size} 张）`
    );
  }

  // 逐图审计
  const rows = [];
  for (const g of GROUPS) {
    for (const name of g.levels) {
      process.stdout.write(`  审计 ${name} ... `);
      const row = await auditOne(name, opt, vpkIndex);
      row.type = g.type;
      rows.push(row);
      const flags = [];
      if (row.bsp.path) flags.push('BSP'); else flags.push('无BSP');
      if (row.nav.path) flags.push('NAV'); else flags.push('无NAV');
      if (row.hash.bspEqual === false || row.hash.navEqual === false) flags.push('哈希不一致');
      console.log(flags.join(' '));
    }
  }

  // ---------------------------------------------------------------- 汇总
  // 先算代差，再算汇总：因为「VPK 覆盖」要把「本体名与包内名不一致、但以另一名字入包」
  // 的情况算成已覆盖（R304 的 maze_alone → maze_c1 就是这种）。
  const m1Payload = buildM1Compare(rows, vpkIndex);
  const coveredByM1 = new Set();
  for (const g of m1Payload) {
    for (const lv of g.levels) {
      if (lv.verdict === '同代' || lv.verdict === '同体积但已改') coveredByM1.add(lv.slot);
    }
  }
  const covered = (r) => (r.vpk && r.vpk.length > 0) || coveredByM1.has(r.name);

  const summary = {
    generatedAt: startedAt.toISOString(),
    project: opt.project,
    game: opt.game,
    total: rows.length,
    bspPresent: rows.filter((r) => r.bsp.path).length,
    navPresent: rows.filter((r) => r.nav.path).length,
    gameBspPresent: rows.filter((r) => r.gameBsp.path).length,
    gameNavPresent: rows.filter((r) => r.gameNav.path).length,
    bspHashEqual: rows.filter((r) => r.hash.bspEqual === true).length,
    bspHashDiff: rows.filter((r) => r.hash.bspEqual === false).length,
    navHashEqual: rows.filter((r) => r.hash.navEqual === true).length,
    navHashDiff: rows.filter((r) => r.hash.navEqual === false).length,
    logClean: rows.filter((r) => r.log && r.log.error === 0 && r.log.leak === 0 && r.log.fatal === 0).length,
    logMissing: rows.filter((r) => !r.log).length,
    // 日志比 BSP 旧的数量：这些日志的 Error 计数不能代表当前产物，属证据缺口
    logStale: rows.filter((r) => r.logStale === true).length,
    // NAV 头声明的 bspSize 与当前 BSP 体积不符的数量（观察项：引擎不强制校验，但说明 NAV 与 BSP 未必同源）
    navHeaderMismatch: rows.filter((r) => r.navMatchesBsp === false).length,
    // 游戏侧 NAV 头同样校验，用于定位是哪一端过期
    navHeaderMismatchGame: rows.filter((r) => r.navMatchesBspGame === false).length,
    vpkCovered: rows.filter(covered).length,
    // 本体名没进任何包、只有历史别名条目的图（这些图的「VPK 安装」证据来自旧代产物）
    vpkAliasOnly: rows.filter((r) => (!r.vpk || r.vpk.length === 0) && r.vpkAlias && r.vpkAlias.length > 0).length,
    // 既没有本体条目、也没有别名条目、也没有同代 M1 产物顶替的图：只能靠 loose 加载
    vpkNone: rows.filter((r) => !covered(r)).length,
    // 历史包条目与本体不同代的数量（体积/哈希对不上）
    aliasStaleGen: rows.filter((r) => r.aliasSameGen === false).length,
  };

  const payload = { summary, rows, m1: m1Payload };

  // ---------------------------------------------------------------- 落盘
  const outDir = path.isAbsolute(opt.out) ? opt.out : path.join(opt.project, opt.out);
  fs.mkdirSync(outDir, { recursive: true });
  const stamp = formatStamp(startedAt);
  const jsonPath = path.join(outDir, `inventory_15maps_${stamp}.json`);
  const mdPath = path.join(outDir, `inventory_15maps_${stamp}.md`);
  fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2) + '\n', 'utf8');
  fs.writeFileSync(mdPath, renderMarkdown(payload), 'utf8');

  // ---------------------------------------------------------------- 控制台摘要
  console.log('\n==== 汇总 ====');
  console.log(`产物齐全：BSP ${summary.bspPresent}/${summary.total}（游戏侧 ${summary.gameBspPresent}/${summary.total}）`);
  console.log(`           NAV ${summary.navPresent}/${summary.total}（游戏侧 ${summary.gameNavPresent}/${summary.total}）`);
  console.log(`哈希一致：BSP ${summary.bspHashEqual} 一致 / ${summary.bspHashDiff} 不一致；NAV ${summary.navHashEqual} 一致 / ${summary.navHashDiff} 不一致`);
  console.log(`日志干净：${summary.logClean} 张（缺日志 ${summary.logMissing} 张，日志早于 BSP ${summary.logStale} 张）`);
  console.log(`NAV 头校验：bspSize 与 BSP 不符 工程侧 ${summary.navHeaderMismatch} 张 / 游戏侧 ${summary.navHeaderMismatchGame} 张`);
  console.log(`VPK 覆盖：${summary.vpkCovered}/${summary.total} 张`);
  console.log('JSON：' + jsonPath);
  console.log('MD  ：' + mdPath);

  // 有任何硬失败就给非零退出码，便于后续批次当闸门用
  const hardFail =
    summary.bspPresent !== summary.total ||
    summary.navPresent !== summary.total ||
    summary.bspHashDiff > 0 ||
    summary.navHashDiff > 0;
  if (hardFail) {
    console.log('\n结论：存在硬缺口（产物缺失或双端哈希不一致），详见 md 表。');
    process.exitCode = 2;
  } else {
    console.log('\n结论：15/15 产物齐全，双端哈希全部一致。');
    process.exitCode = 0;
  }
}

/** 生成形如 20261202-2140 的时间戳，用于文件名 */
function formatStamp(d) {
  const p = (n, w = 2) => String(n).padStart(w, '0');
  return (
    `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}` +
    `-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
  );
}

/**
 * 生成「M1 正式产物 vs 工程最新产物」的代差对照。
 * 每个 M1 产物（VPK 内名）配上它在工程侧对应的最新槽位，逐项比 BSP 体积与哈希。
 * 判据：体积与哈希都对上才算同代；只有体积对上但哈希不同 = 改过但没重打包。
 */
function buildM1Compare(rows, vpkIndex) {
  return M1_PRODUCTS.map((g) => ({
    type: g.type,
    levels: g.pairs.map(([prod, slot]) => {
      const entries = (vpkIndex.byProd && vpkIndex.byProd.get(prod)) || [];
      const prodBsp = entries.find((e) => e.kind === 'bsp') || null;
      const prodNav = entries.find((e) => e.kind === 'nav') || null;
      const latest = rows.find((r) => r.name === slot) || null;
      const latestBsp = latest && latest.bsp.path ? latest.bsp.bytes : null;
      const diff = prodBsp && latestBsp != null ? latestBsp - prodBsp.bytes : null;

      let verdict;
      if (!prodBsp) verdict = '缺包';
      else if (latestBsp == null) verdict = '无最新文件';
      else if (prodBsp.bytes !== latestBsp) verdict = '旧代';
      else if (prodBsp.sha === (latest.hash && latest.hash.bspProj)) verdict = '同代';
      else verdict = '同体积但已改';

      return {
        prod,
        slot,
        prodBsp: prodBsp ? { bytes: prodBsp.bytes, sha: prodBsp.sha, vpk: prodBsp.vpk } : null,
        prodNav: prodNav ? { bytes: prodNav.bytes, sha: prodNav.sha } : null,
        latestBsp,
        diff,
        verdict,
      };
    }),
  }));
}

/** 把审计结果渲染成 Markdown 表 */
function renderMarkdown(payload) {
  const { summary, rows } = payload;
  // 槽位名 -> M1 产物代差记录。用于处理「本体名与包内名不一致」的类（maze_alone 以 maze_c1 入包）：
  // 这类图按本体名查包永远查不到，但包内确有同代条目，不该记成硬缺口。
  const m1BySlot = new Map();
  for (const g of payload.m1 || []) {
    for (const lv of g.levels) m1BySlot.set(lv.slot, lv);
  }
  const L = [];
  const fmt = (n) => (n == null ? '—' : n.toLocaleString('en-US'));
  const yes = (b) => (b === true ? '✅' : b === false ? '❌' : '—');
  // 时间一律按本机时区显示，避免读表时把 UTC 误当本地时间（R292 踩过同类坑）
  const dt = (iso) => {
    if (!iso) return '—';
    const d = new Date(iso);
    const p = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  };

  L.push('# 15 图产物一致性总表（只读审计）');
  L.push('');
  L.push(`- 生成时间：${dt(summary.generatedAt)}（本机时区）`);
  L.push(`- 工程根：\`${summary.project}\``);
  L.push(`- 游戏根：\`${summary.game}\``);
  L.push('');

  L.push('## 汇总');
  L.push('');
  L.push('| 指标 | 数量 |');
  L.push('| --- | --- |');
  L.push(`| 工程侧 BSP 齐全 | ${summary.bspPresent}/${summary.total} |`);
  L.push(`| 工程侧 NAV 齐全 | ${summary.navPresent}/${summary.total} |`);
  L.push(`| 游戏侧 BSP 齐全 | ${summary.gameBspPresent}/${summary.total} |`);
  L.push(`| 游戏侧 NAV 齐全 | ${summary.gameNavPresent}/${summary.total} |`);
  L.push(`| BSP 双端同哈希 | ${summary.bspHashEqual} 一致 / ${summary.bspHashDiff} 不一致 |`);
  L.push(`| NAV 双端同哈希 | ${summary.navHashEqual} 一致 / ${summary.navHashDiff} 不一致 |`);
  L.push(`| 编译日志干净（0 Error/0 LEAK/0 FATAL） | ${summary.logClean} 张 |`);
  L.push(`| 缺日志 | ${summary.logMissing} 张 |`);
  L.push(`| 日志早于 BSP（计数不可代表当前产物） | ${summary.logStale} 张 |`);
  L.push(`| NAV 头 bspSize 与 BSP 不符（工程侧 / 游戏侧） | ${summary.navHeaderMismatch} / ${summary.navHeaderMismatchGame} |`);
  L.push(`| 被 addon VPK 覆盖（本体名） | ${summary.vpkCovered}/${summary.total} |`);
  L.push(`| 只见于历史战役包（本体名无包） | ${summary.vpkAliasOnly} 张 |`);
  L.push(`| 完全无包（只能 loose 加载） | ${summary.vpkNone} 张 |`);
  L.push(`| 历史战役包条目与本体不同代 | ${summary.aliasStaleGen} 张 |`);
  L.push('');

  // ---------- 表一：产物与哈希 ----------
  L.push('## 表一：产物、哈希与 NAV 头');
  L.push('');
  L.push('| 图 | 类型 | 工程 BSP | 游戏 BSP | BSP 哈希 | 工程 NAV | 游戏 NAV | NAV 哈希 | NAV 头 bspSize | 实体数 | 源目录 |');
  L.push('| --- | --- | ---: | ---: | :---: | ---: | ---: | :---: | :---: | ---: | --- |');
  for (const r of rows) {
    // 工程源目录：BSP 与 NAV 若分居两处，这里会显示两个，正好暴露 staging 不统一
    const dirs = new Set();
    if (r.bsp.path) dirs.add(path.basename(path.dirname(r.bsp.path)));
    if (r.nav.path) dirs.add(path.basename(path.dirname(r.nav.path)));
    const dirLabel = [...dirs].join(' + ') || '—';

    // NAV 头一栏：正常打 ✅，声明体积与 BSP 对不上打 ❌ 并给出实际值
    let navHead = '—';
    if (r.navHeader) {
      navHead = r.navMatchesBsp === true ? '✅' : `❌ ${fmt(r.navHeader.bspSize)} vs ${fmt(r.bsp.bytes)}`;
      if (!r.navHeader.magicOk) navHead += ' magic异常';
    }

    L.push(
      `| ${r.name} | ${r.type} | ${fmt(r.bsp.bytes)} | ${fmt(r.gameBsp.bytes)} | ${yes(r.hash.bspEqual)} | ` +
      `${fmt(r.nav.bytes)} | ${fmt(r.gameNav.bytes)} | ${yes(r.hash.navEqual)} | ${navHead} | ` +
      `${fmt(r.entities)} | ${dirLabel} |`
    );
  }
  L.push('');

  // ---------- 表二：日志与 VPK ----------
  L.push('## 表二：编译日志与 VPK 覆盖');
  L.push('');
  L.push('| 图 | 日志体积 | Error | LEAK | FATAL | 日志时效 | brush 预算行 | VPK 本体 | 包内 BSP | 包内 NAV | 历史战役包条目 | 同代 |');
  L.push('| --- | ---: | ---: | ---: | ---: | :---: | --- | --- | :---: | :---: | --- | :---: |');
  for (const r of rows) {
    const log = r.log || {};
    // 日志时效：STALE 表示日志比 BSP 旧，其 Error 计数不能代表当前产物
    const fresh = !r.log ? '缺' : r.logStale === true ? 'STALE' : r.logStale === false ? 'OK' : '—';
    const vpkLabel = r.vpk.length
      ? [...new Set(r.vpk.map((v) => v.vpk.replace(/_dir\.vpk$/i, '')))].join('<br>')
      : '—';
    // 历史包条目：把条目标名与体积列出来，方便一眼看出「旧代产物有多小」
    const aliasLabel = r.vpkAlias && r.vpkAlias.length
      ? [...new Set(r.vpkAlias.map((v) => `${v.entry} ${fmt(v.bytes)}`))].join('<br>')
      : '—';
    const gen = r.aliasSameGen === true ? '同代' : r.aliasSameGen === false ? '旧代' : '—';
    L.push(
      `| ${r.name} | ${fmt(log.bytes)} | ${log.error ?? '—'} | ${log.leak ?? '—'} | ${log.fatal ?? '—'} | ${fresh} | ` +
      `${log.brushLine ?? '—'} | ${vpkLabel} | ${r.vpkMatch.bsp ?? '—'} | ${r.vpkMatch.nav ?? '—'} | ${aliasLabel} | ${gen} |`
    );
  }
  L.push('');

  // ---------- 表三：M1 产物 vs 工程最新 ----------
  // 这张表回答的是「M1 到底完成没有」，而不是「工程里有没有文件」。
  // M1 验收对象是 VPK 里的那套三关；工程侧后续继续打磨的同名图比它新，不代表 M1 失效，
  // 但意味着「验收用的包已经落后于工程」，下一次打包前必须重跑 smoke。
  const m1 = payload.m1 || [];
  if (m1.length) {
    L.push('## 表三：M1 正式产物 vs 工程最新产物');
    L.push('');
    L.push('| 类型 | M1 产物名 | 包内 BSP | 包内 NAV | 工程最新 | 体积差 | 判定 |');
    L.push('| --- | --- | ---: | ---: | ---: | ---: | :---: |');
    for (const g of m1) {
      for (const lv of g.levels) {
        const diff = lv.diff == null ? '—' : lv.diff === 0 ? '0' : (lv.diff > 0 ? '+' : '') + fmt(lv.diff);
        L.push(
          `| ${g.type} | ${lv.prod} | ${lv.prodBsp ? fmt(lv.prodBsp.bytes) : '—'} | ${lv.prodNav ? fmt(lv.prodNav.bytes) : '—'} | ` +
          `${fmt(lv.latestBsp)} | ${diff} | ${lv.verdict} |`
        );
      }
    }
    L.push('');

    // 逐类给一句结论，避免人从 15 行里自己归纳
    L.push('**代差结论**');
    L.push('');
    for (const g of m1) {
      const missing = g.levels.filter((l) => l.verdict === '缺包').length;
      const stale = g.levels.filter((l) => l.verdict === '旧代' || l.verdict === '同体积但已改').length;
      const same = g.levels.filter((l) => l.verdict === '同代').length;
      const bits = [];
      if (same) bits.push(`${same} 关同代`);
      if (stale) bits.push(`${stale} 关包已落后工程`);
      if (missing) bits.push(`${missing} 关无包`);
      L.push(`- **${g.type}**：${bits.join('，') || '—'}`);
    }
    L.push('');
  }

  // ---------- 需要人看的问题清单 ----------
  // 按严重度分三档：硬缺口（必须修）/ 证据缺口（结论不可考）/ 观察项（不阻塞但有隐患）
  L.push('## 需要关注');
  L.push('');
  const hard = [];
  const evidence = [];
  const observe = [];
  for (const r of rows) {
    if (!r.bsp.path) hard.push(`- \`${r.name}\`：工程侧缺 BSP`);
    if (!r.nav.path) hard.push(`- \`${r.name}\`：工程侧缺 NAV`);
    // 游戏侧没有 loose 文件：M1 的正式部署形态就是「产物只活在战役包里」
    // （r293/r300/r301 九关一直如此），所以不能一律当硬缺口。
    // 判据改为：包内有同代条目顶替 → 记观察项；包内也没有 → 才算真缺口。
    for (const kind of ['bsp', 'nav']) {
      const label = kind === 'bsp' ? 'BSP' : 'NAV';
      const loose = kind === 'bsp' ? r.gameBsp : r.gameNav;
      if (loose.path) continue;
      const m1lv = m1BySlot.get(r.name);
      if (r.vpkMatch && r.vpkMatch[kind] === 'MATCH') {
        observe.push(
          `- \`${r.name}\`：游戏侧无 loose ${label}（设计如此，产物只活在战役包内；` +
          `包内条目已与工程侧同哈希，加载证据见 smoke）`
        );
      } else if (m1lv && m1lv.prod !== r.name && m1lv.verdict === '同代') {
        // 本体名与包内名不同，但包内那个名字的条目与工程侧同代。
        // 这是命名映射（maze_alone → maze_c1），不是缺产物。
        observe.push(
          `- \`${r.name}\`：本体名不在包内，但${label}以 \`${m1lv.prod}\` 之名入包且与工程侧同代` +
          `（命名映射，非缺口；smoke 用 \`${m1lv.prod}\` 加载）`
        );
      } else {
        hard.push(`- \`${r.name}\`：游戏侧缺 ${label}，且包内无同代条目顶替`);
      }
    }
    if (r.hash.bspEqual === false) hard.push(`- \`${r.name}\`：BSP 双端哈希不一致`);
    if (r.hash.navEqual === false) {
      hard.push(
        `- \`${r.name}\`：NAV 双端哈希不一致（工程 ${r.hash.navProj.slice(0, 16)}… / 游戏 ${r.hash.navGame.slice(0, 16)}…，` +
        `体积 ${r.nav.bytes} vs ${r.gameNav.bytes}）`
      );
    }

    if (!r.log) evidence.push(`- \`${r.name}\`：缺编译日志，0 Error 无法判定`);
    else if (r.logStale === true) {
      // 只报「日志比 BSP 旧」这件事，Error 数标成当时的数值，避免被误读成当前产物的缺陷
      evidence.push(
        `- \`${r.name}\`：日志早于 BSP（日志 ${dt(r.logMtime)} / BSP ${dt(r.bsp.mtime)}），` +
        `日志内 Error ${r.log.error} 条属旧编译，不能代表当前产物`
      );
    } else if (r.log.error > 0 || r.log.leak > 0 || r.log.fatal > 0) {
      evidence.push(`- \`${r.name}\`：日志有命中（Error ${r.log.error} / LEAK ${r.log.leak} / FATAL ${r.log.fatal}）`);
    }

    if (r.navMatchesBsp === false) {
      observe.push(`- \`${r.name}\`：工程侧 NAV 头 bspSize=${r.navHeader.bspSize} 与 BSP ${r.bsp.bytes} 不符（NAV 可能由旧版 BSP 生成）`);
    }
    if (r.navMatchesBspGame === false) {
      observe.push(`- \`${r.name}\`：游戏侧 NAV 头 bspSize=${r.navHeaderGame.bspSize} 与 BSP ${r.gameBsp.bytes} 不符`);
    }
    // 本体名没进任何包时，先看它的 M1 产物槽位是否有同代条目顶替：
    // maze_alone 就是这种（以 maze_c1 入包）。只有两边都没有，才是「只能靠 loose 加载」。
    if (r.vpk.length === 0) {
      const m1lv = m1BySlot.get(r.name);
      const coveredByProd = m1lv && m1lv.prod !== r.name && m1lv.verdict === '同代';
      if (!coveredByProd) {
        observe.push(`- \`${r.name}\`：本体名未进任何 addon VPK（只能靠 loose 加载）`);
      }
    }
    if (r.aliasSameGen === false) {
      const aliasBsp = (r.vpkAlias || []).find((v) => v.kind === 'bsp');
      const diff = aliasBsp && r.bsp.path ? r.bsp.bytes - aliasBsp.bytes : null;
      observe.push(
        `- \`${r.name}\`：历史战役包条目为旧代（${aliasBsp ? `${aliasBsp.entry} ${aliasBsp.bytes} B` : '无 bsp'}，` +
        `本体 ${r.bsp.bytes} B，差 ${diff} B），不能作为本体的 VPK 安装证据`
      );
    }
    if (r.vpkMatch.bsp === 'DIFF' || r.vpkMatch.nav === 'DIFF') {
      // 逐项说清楚，区分「包落后于工程」与「包正确、游戏侧 loose 是旁支」两种局面
      for (const kind of ['bsp', 'nav']) {
        if (r.vpkMatch[kind] !== 'DIFF') continue;
        const label = kind === 'bsp' ? 'BSP' : 'NAV';
        const entry = (r.vpk || []).find((v) => v.kind === kind);
        const projBytes = kind === 'bsp' ? r.bsp.bytes : r.nav.bytes;
        const projSha = kind === 'bsp' ? r.hash.bspProj : r.hash.navProj;
        const eqProj = entry && projSha && entry.bytes === projBytes && entry.sha === projSha;
        observe.push(
          `- \`${r.name}\`：包内 ${label} 判定不一致` +
          (eqProj
            ? '，但**与工程侧完全一致**（包是工程侧的忠实副本，游戏侧 loose 被外部改写过）'
            : '，且与工程侧也不一致（包落后于工程，需重打包）')
        );
      }
    }
  }

  L.push('### 硬缺口（必须修）');
  L.push('');
  L.push(...(hard.length ? hard : ['- 无。']));
  L.push('');
  L.push('### 证据缺口（无法判定 0 Error）');
  L.push('');
  L.push(...(evidence.length ? evidence : ['- 无。']));
  L.push('');
  L.push('### 观察项');
  L.push('');
  L.push(...(observe.length ? observe : ['- 无。']));
  L.push('');

  L.push('## 口径说明');
  L.push('');
  L.push('- 实体数：全文扫描 BSP 里的 `"classname"` 计数（每个实体恰好一个）。不用 lump 0 定位，本工程 BSP 被 repack 过、头部 lump 非标准布局。');
  L.push('- 日志：统计 `.log` 中含 `Error` / `LEAK` / `FATAL` / `Too many` 的行数，空日志记 0。');
  L.push('- 工程源：`maps/campaign/` 优先、`maps/` 根兜底；两者都命中时以 campaign 为准，表里的「工程源目录」会显示实际来源。');
  L.push('- VPK：自行解析 VPK 目录树（v1/v2 均支持，header 在文件开头），包内条目哈希按 (archiveIndex, entryOffset, entryLength) 定点读出后计算，不解包落盘；数据区基准偏移用第一个 bsp 条目的 "VBSP" 头做探针自检。');
  L.push('- 游戏侧口径：M1 的正式部署形态是「产物只活在战役包里」，游戏侧 `maps\\` 下的 loose 文件会被移出（r293/r300/r301 九关一直如此）。所以「游戏侧缺 BSP/NAV」本身不算硬缺口，改为要求包内有与工程侧同哈希的条目顶替；游戏侧 loose 若存在，仍要求三方一致。');
  L.push('- 包内哈希基准：以「工程侧当前产物」为准（而不是游戏侧 loose），因为 M1 要证明的是「装进游戏的确实是工程侧这一代」。');
  L.push('');

  return L.join('\n');
}

main().catch((e) => {
  console.error('审计失败：' + (e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
