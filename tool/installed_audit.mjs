#!/usr/bin/env node
// =====================================================================
// installed_audit.mjs —— 已安装包 与 工程当前代次 一致性审计（只读）
// ---------------------------------------------------------------------
// 用途：
//   游戏真正加载的是 left4dead2/addons 下的 <type>_campaign.vpk，
//   而生成器当前代次在 D:\L4D2_Work\ALL15_gen 里。两者是否同一份字节，
//   靠时间戳判断不可靠，本工具给出可审计的逐关裁决。
//
// 做法（不依赖 vpk.exe）：
//   1) 读 all15_ledger_*.json，取每类「当前代次」每关 BSP/NAV 的 sha256；
//   2) 直接解析 VPK 目录树（signature 0x55AA1234，v1/v2 都支持），
//      只挑 maps/*.bsp、maps/*.nav，在内存里分块算 sha256；
//   3) 用条目自带的 CRC32 做一次自校验——对不上说明解析错位，直接报错不猜；
//   4) 与当前代次比对：
//        MATCH        —— 字节与工程当前代次完全相同
//        STALE:<tag>  —— 命中了台账里另一个历史代次的 sha（装的是旧包）
//        UNKNOWN      —— 两边都对不上（外来包或被改写过）
//   5) 输出 JSON + Markdown，退出码：0 全一致 / 1 存在不一致 / 3 运行错误。
//
// 为什么不用 vpk.exe x：
//   本机实测 `vpk.exe x <包> <文件>` 退出码 0 但一个文件都不落地（多次换 cwd、
//   换相对/绝对路径、换分隔符都一样）。与其依赖不可靠的外部行为，不如按格式解析。
//
// 安全边界：
//   * 只读 addons，不写、不删、不改名；
//   * 不落盘（哈希在内存里算），不启游戏、不编译。
// =====================================================================

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

// ---------- 命令行参数（极简解析，够用即可） ----------
function parseArgs(argv) {
  const out = {
    ledger: '',
    addons: 'D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2\\left4dead2\\addons',
    out: 'reports',
    only: '' // 只审计某一类（样板阶段用）
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--ledger') out.ledger = argv[++i];
    else if (a === '--addons') out.addons = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--only') out.only = String(argv[++i] || '').toLowerCase();
  }
  return out;
}

// ---------- 小工具 ----------
// 时间戳：只用本地实际时间，不猜
function stamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

// 分块算 sha256，避免把几十 MB 的数据一次读进内存
function readChunks(fd, start, length, onChunk) {
  const buf = Buffer.allocUnsafe(4 * 1024 * 1024);
  let remaining = length;
  let pos = start;
  while (remaining > 0) {
    const n = fs.readSync(fd, buf, 0, Math.min(buf.length, remaining), pos);
    if (n <= 0) break;
    onChunk(buf.subarray(0, n));
    remaining -= n;
    pos += n;
  }
  return length - remaining; // 实际读出字节数，供调用方核对
}

// CRC32（VPK 条目自带的校验值，用来验证我们解析没跑偏）
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i += 1) {
    let c = i;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[i] = c >>> 0;
  }
  return t;
})();
function crc32Init() { return 0xffffffff; }
function crc32Update(state, buf) {
  let c = state;
  for (let i = 0; i < buf.length; i += 1) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return c >>> 0;
}
function crc32Final(state) { return (state ^ 0xffffffff) >>> 0; }

// 找 reports 下最新的台账 JSON
function latestLedger(reportsDir) {
  const files = fs.readdirSync(reportsDir)
    .filter((f) => /^all15_ledger_.*\.json$/i.test(f))
    .map((f) => ({ f, t: fs.statSync(path.join(reportsDir, f)).mtimeMs }))
    .sort((a, b) => b.t - a.t);
  return files.length ? path.join(reportsDir, files[0].f) : '';
}

// 类名 → 正式包名（skyscraper 的目录别名是 highrise，但包名用 skyscraper）
function pkgNameFor(type, alias) {
  const t = String(type || '').toLowerCase();
  if (t === 'skyscraper' || t === 'highrise') return 'skyscraper_campaign.vpk';
  if (alias) return `${String(alias).toLowerCase()}_campaign.vpk`;
  return `${t}_campaign.vpk`;
}

// ---------- VPK 解析 ----------
// 返回 { version, total, files:[{name, bytes, sha256, crcOk}] }，只保留 BSP/NAV
function parseVpk(vpkPath) {
  const fd = fs.openSync(vpkPath, 'r');
  try {
    const hdr = Buffer.alloc(28);
    fs.readSync(fd, hdr, 0, 28, 0);
    const sig = hdr.readUInt32LE(0);
    if (sig !== 0x55aa1234) throw new Error(`signature=0x${sig.toString(16)}，不是 VPK`);
    const version = hdr.readUInt32LE(4);
    let headerSize = 0;
    let treeSize = 0;
    if (version === 1) {
      treeSize = hdr.readUInt32LE(8);
      headerSize = 12;
    } else if (version === 2) {
      treeSize = hdr.readUInt32LE(8);
      headerSize = 28; // v2 头：sig/ver/treeSize 之外还有 4 个 section size
    } else {
      throw new Error(`未知 VPK 版本 ${version}`);
    }
    if (treeSize <= 0 || treeSize > 64 * 1024 * 1024) throw new Error(`treeSize 异常：${treeSize}`);

    const tree = Buffer.alloc(treeSize);
    const got = fs.readSync(fd, tree, 0, treeSize, headerSize);
    if (got !== treeSize) throw new Error('目录树读取不完整');

    // 目录树是三层嵌套结构：扩展名 → 路径 → 文件名，空串表示该层结束；
    // 每条文件记录紧随其后：crc32(4) preload(2) archiveIndex(2) off(4) len(4) term(2) [preload...]
    // 早期误以为每条都重复写 ext/dir，导致解析在第二条就错位（已修）。
    const readStr = (state) => {
      const s = state.p;
      while (state.p < tree.length && tree[state.p] !== 0) state.p += 1;
      const v = tree.toString('utf8', s, state.p);
      state.p += 1;
      return v;
    };
    const state = { p: 0 };
    const entries = [];
    for (let ext = readStr(state); ext !== ''; ext = readStr(state)) {
      for (let dir = readStr(state); dir !== ''; dir = readStr(state)) {
        for (let base = readStr(state); base !== ''; base = readStr(state)) {
          if (state.p + 18 > tree.length) throw new Error('目录树在记录中途截断');
          const crc = tree.readUInt32LE(state.p); state.p += 4;
          const preloadBytes = tree.readUInt16LE(state.p); state.p += 2;
          const archiveIndex = tree.readUInt16LE(state.p); state.p += 2;
          const off = tree.readUInt32LE(state.p); state.p += 4;
          const len = tree.readUInt32LE(state.p); state.p += 4;
          const term = tree.readUInt16LE(state.p); state.p += 2;
          if (term !== 0xffff) throw new Error(`条目 ${base}.${ext} 终止符异常：0x${term.toString(16)}`);
          const preloadStart = state.p;
          state.p += preloadBytes;
          const name = `${dir ? `${dir}/` : ''}${base}${ext ? `.${ext}` : ''}`;
          entries.push({ name, crc, preloadBytes, preloadStart, archiveIndex, off, len });
        }
      }
    }

    // 只对 BSP/NAV 算 sha256（其余条目只计数，不读数据）
    const files = [];
    for (const e of entries) {
      if (!/\.(bsp|nav)$/i.test(e.name)) continue;
      let dataFd = fd;
      let dataStart = headerSize + treeSize + e.off; // 内嵌数据：off 相对数据段起点
      let closeAfter = false;
      if (e.archiveIndex !== 0x7fff) {
        // 多卷包：数据在 <基名>_NNN.vpk 里
        const vol = `${vpkPath.replace(/\.vpk$/i, '')}_${String(e.archiveIndex).padStart(3, '0')}.vpk`;
        if (!fs.existsSync(vol)) throw new Error(`${e.name} 指向缺失分卷 ${path.basename(vol)}`);
        dataFd = fs.openSync(vol, 'r');
        dataStart = e.off;
        closeAfter = true;
      }
      const h = crypto.createHash('sha256');
      let crc = crc32Init();
      let bytes = 0;
      try {
        if (e.preloadBytes) {
          const pre = tree.subarray(e.preloadStart, e.preloadStart + e.preloadBytes);
          h.update(pre);
          crc = crc32Update(crc, pre);
          bytes += pre.length;
        }
        if (e.len) {
          const read = readChunks(dataFd, dataStart, e.len, (chunk) => {
            h.update(chunk);
            crc = crc32Update(crc, chunk);
          });
          bytes += read;
          if (read !== e.len) throw new Error(`${e.name} 数据不完整：期望 ${e.len} 实读 ${read}`);
        }
        files.push({ name: e.name, bytes, sha256: h.digest('hex'), crcOk: crc32Final(crc) === (e.crc >>> 0) });
      } finally {
        if (closeAfter) fs.closeSync(dataFd);
      }
    }
    return { version, total: entries.length, files };
  } finally {
    fs.closeSync(fd);
  }
}

// 在台账里反查某个 sha 属于哪个代次哪一关（用于判定 STALE:<tag>）
function lookupSha(index, sha, kind) {
  return index.get(`${kind}:${sha}`) || null;
}

// ---------- 主流程 ----------
function main() {
  const args = parseArgs(process.argv.slice(2));
  const reportDir = path.resolve(args.out);
  const ledgerPath = args.ledger ? path.resolve(args.ledger) : latestLedger(reportDir);
  if (!ledgerPath || !fs.existsSync(ledgerPath)) {
    console.error(`[错误] 找不到台账 JSON：${ledgerPath || '(reports 下无 all15_ledger_*.json)'}`);
    process.exit(3);
  }
  if (!fs.existsSync(args.addons)) {
    console.error(`[错误] 找不到 addons 目录：${args.addons}`);
    process.exit(3);
  }

  const ledger = JSON.parse(fs.readFileSync(ledgerPath, 'utf8'));

  // 建立 sha 索引：kind:sha -> {tag, level, type}，供 STALE 判定
  const shaIndex = new Map();
  for (const t of ledger.types || []) {
    for (const tag of t.tags || []) {
      for (const lv of tag.levels || []) {
        if (lv.bsp?.sha256) shaIndex.set(`bsp:${lv.bsp.sha256}`, { tag: tag.tag, level: lv.level, type: t.type });
        if (lv.nav?.sha256) shaIndex.set(`nav:${lv.nav.sha256}`, { tag: tag.tag, level: lv.level, type: t.type });
      }
    }
  }

  const rows = [];
  const pkgResults = [];

  for (const t of ledger.types || []) {
    if (args.only && String(t.type).toLowerCase() !== args.only) continue;

    const pkgFile = path.join(args.addons, pkgNameFor(t.type, t.campaign_alias));
    const cur = (t.tags || []).find((x) => x.tag === t.current_tag) || null;
    const res = {
      type: t.type,
      current_tag: t.current_tag,
      package: path.basename(pkgFile),
      package_exists: fs.existsSync(pkgFile),
      package_bytes: 0,
      package_sha256_16: '',
      vpk_version: 0,
      vpk_entries: 0,
      crc_fail: [],
      levels: [],
      verdict: 'UNKNOWN',
      note: ''
    };

    if (!res.package_exists) {
      // 包不在 addons：类内所有关卡判 MISSING_PACKAGE
      res.verdict = 'MISSING_PACKAGE';
      for (const lv of cur?.levels || []) {
        rows.push({
          type: t.type, level: lv.level, package: res.package,
          bsp: { verdict: 'MISSING_PACKAGE', installed_bytes: 0, project_bytes: lv.bsp.bytes },
          nav: { verdict: 'MISSING_PACKAGE', installed_bytes: 0, project_bytes: lv.nav.bytes }
        });
      }
      pkgResults.push(res);
      continue;
    }

    res.package_bytes = fs.statSync(pkgFile).size;
    res.package_sha256_16 = crypto.createHash('sha256').update(fs.readFileSync(pkgFile)).digest('hex').slice(0, 16);

    const parsed = parseVpk(pkgFile);
    res.vpk_version = parsed.version;
    res.vpk_entries = parsed.total;
    res.crc_fail = parsed.files.filter((f) => !f.crcOk).map((f) => f.name);

    // 按 sha 建「已安装」索引
    const installed = { bsp: new Map(), nav: new Map() };
    for (const f of parsed.files) {
      const ext = path.extname(f.name).toLowerCase();
      if (ext === '.bsp') installed.bsp.set(f.sha256, f);
      if (ext === '.nav') installed.nav.set(f.sha256, f);
    }

    let allMatch = true;
    for (const lv of cur?.levels || []) {
      const judge = (kind) => {
        const want = lv[kind]?.sha256;
        const got = installed[kind].get(want);
        if (got) return { verdict: 'MATCH', installed_bytes: got.bytes, project_bytes: lv[kind].bytes, installed_name: got.name };
        // 没命中当前代次：看看是不是命中某个历史代次
        let staleTag = '';
        for (const [sha, item] of installed[kind]) {
          const hit = lookupSha(shaIndex, sha, kind);
          if (hit && hit.type === t.type && hit.level === lv.level) { staleTag = hit.tag; break; }
        }
        // 报一个「最可能的对照件」：优先同关名（installed_name 含 _cN）
        const pool = [...installed[kind].values()];
        const sameLevel = pool.find((x) => new RegExp(`_${lv.level}\\.${kind === 'bsp' ? 'bsp' : 'nav'}$`, 'i').test(x.name)) || pool[0] || null;
        return {
          verdict: staleTag ? `STALE:${staleTag}` : 'UNKNOWN',
          installed_bytes: sameLevel ? sameLevel.bytes : 0,
          project_bytes: lv[kind].bytes,
          installed_name: sameLevel ? sameLevel.name : ''
        };
      };
      const bspJ = judge('bsp');
      const navJ = judge('nav');
      if (bspJ.verdict !== 'MATCH' || navJ.verdict !== 'MATCH') allMatch = false;
      res.levels.push({ level: lv.level, bsp: bspJ, nav: navJ });
      rows.push({ type: t.type, level: lv.level, package: res.package, bsp: bspJ, nav: navJ });
    }
    res.verdict = allMatch ? 'MATCH_CURRENT' : 'STALE_OR_UNKNOWN';
    pkgResults.push(res);
  }

  const totalLevels = rows.length;
  const matchedLevels = rows.filter((x) => x.bsp.verdict === 'MATCH' && x.nav.verdict === 'MATCH').length;

  const summary = {
    generated_at: new Date().toISOString(),
    ledger: ledgerPath,
    addons: args.addons,
    packages: pkgResults.length,
    total_levels: totalLevels,
    matched_levels: matchedLevels,
    stale_packages: pkgResults.filter((p) => p.verdict !== 'MATCH_CURRENT').map((p) => p.package),
    crc_fail_total: pkgResults.reduce((n, p) => n + p.crc_fail.length, 0),
    ok: matchedLevels === totalLevels && totalLevels > 0
  };

  // ---------- 输出 ----------
  fs.mkdirSync(reportDir, { recursive: true });
  const st = stamp();
  const jsonPath = path.join(reportDir, `r343_installed_audit_${st}.json`);
  fs.writeFileSync(jsonPath, JSON.stringify({ summary, packages: pkgResults, rows }, null, 2), 'utf8');

  const L = [];
  L.push('# R343 已安装包 vs 工程当前代次 一致性审计');
  L.push('');
  L.push(`- 生成时间：${new Date().toLocaleString('zh-CN')}`);
  L.push(`- 台账来源：\`${ledgerPath}\``);
  L.push(`- addons：\`${args.addons}\``);
  L.push(`- 解析自校验：BSP/NAV 条目 CRC32 不匹配数 = **${summary.crc_fail_total}**`);
  L.push(`- **结论：${summary.matched_levels}/${summary.total_levels} 关在当前代次上完全一致**${summary.ok ? '（全部一致）' : '（存在不一致）'}`);
  L.push('');
  L.push('## 一、包级裁决');
  L.push('');
  L.push('| 类 | 当前代次 | 安装包 | 包字节 | 包 SHA(16) | VPK 条目 | 包裁决 |');
  L.push('|---|---|---|---|---|---|---|');
  for (const p of pkgResults) {
    L.push(`| ${p.type} | ${p.current_tag} | ${p.package} | ${p.package_bytes} | ${p.package_sha256_16} | ${p.vpk_entries} | ${p.verdict} |`);
  }
  L.push('');
  L.push('## 二、逐关裁决（BSP / NAV）');
  L.push('');
  L.push('| 类 | 关 | 安装 BSP 字节 | 工程 BSP 字节 | BSP | 安装 NAV 字节 | 工程 NAV 字节 | NAV |');
  L.push('|---|---|---|---|---|---|---|---|');
  for (const r of rows) {
    L.push(`| ${r.type} | ${r.level} | ${r.bsp.installed_bytes} | ${r.bsp.project_bytes} | ${r.bsp.verdict} | ${r.nav.installed_bytes} | ${r.nav.project_bytes} | ${r.nav.verdict} |`);
  }
  L.push('');
  L.push('## 三、口径说明');
  L.push('');
  L.push('- `MATCH`：包内件 sha256 与台账「当前代次」该关同类型产物完全相同。');
  L.push('- `STALE:<tag>`：包内件 sha256 命中了台账里另一个历史代次，说明 addons 里装的是旧包。');
  L.push('- `UNKNOWN`：两边都对不上（外来包或被改写过）。');
  L.push('- `MISSING_PACKAGE`：addons 里没有这个正式名包。');
  L.push('- 本审计只读：不落盘解包、不改 addons、不启游戏；不依赖 vpk.exe（本机实测其 x 子命令不落地文件）。');
  const mdPath = path.join(reportDir, `r343_installed_audit_${st}.md`);
  fs.writeFileSync(mdPath, L.join('\r\n'), 'utf8');

  console.log(`AUDIT_JSON=${jsonPath}`);
  console.log(`AUDIT_MD=${mdPath}`);
  console.log(`LEVELS=${summary.matched_levels}/${summary.total_levels}`);
  console.log(`STALE_PACKAGES=${summary.stale_packages.join(',') || '(none)'}`);
  console.log(`CRC_FAIL=${summary.crc_fail_total}`);
  console.log(`VERDICT=${summary.ok ? 'ALL_MATCH_CURRENT' : 'MISMATCH'}`);
  process.exit(summary.ok ? 0 : 1);
}

main();
