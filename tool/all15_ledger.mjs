#!/usr/bin/env node
// all15_ledger.mjs —— 15 图产物「代次台账」生成器（R341 新增）
//
// 用途：扫描 ALL15_gen 下五类产物，按 tag 分组，逐个实取 BSP/NAV/VPK 的字节数与 SHA256，
//       校验 NAV 头里的 bsp_size 是否与 BSP 等长（几何对齐），并把「当前代次」显式写进 JSON/Markdown。
// 为什么需要：metro 目录同时存在 r337full 与 r340m1f 两代产物，而审计脚本按「目录内最新文件」取值；
//       缺一份显式台账，跨轮交接容易误判代次，也无法回答「当前这一代到底是不是通过 smoke 的那一代」。
// 用法：
//   node tool/all15_ledger.mjs --src D:\L4D2_Work\ALL15_gen --out reports
// 退出码：0 = 五类×三关齐全且全部对齐；1 = 有缺件或对齐异常（详情见输出与生成的 MD）。

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

// 五类产物目录名（与生成器 -Type 取值一致）；高楼在游戏侧正式包名用 skyscraper，这里单独记别名
const TYPES = ['island', 'wheat', 'maze', 'highrise', 'metro'];
const TYPE_CN = { island: '海岛', wheat: '麦田', maze: '迷宫', highrise: '高楼', metro: '地铁' };
const CAMPAIGN_ALIAS = { highrise: 'skyscraper' };

// 解析命令行参数：只支持 --src / --out，默认值与历轮约定一致
function parseArgs(argv) {
  const out = { src: 'D:\\L4D2_Work\\ALL15_gen', out: 'reports' };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--src') out.src = argv[++i];
    else if (argv[i] === '--out') out.out = argv[++i];
  }
  return out;
}

// 分块计算 SHA256：VPK 动辄 100 MB，整文件读入会白占内存
function sha256(file) {
  const h = crypto.createHash('sha256');
  const fd = fs.openSync(file, 'r');
  const buf = Buffer.allocUnsafe(1 << 20);
  try {
    for (;;) {
      const n = fs.readSync(fd, buf, 0, buf.length, null);
      if (!n) break;
      h.update(buf.subarray(0, n));
    }
  } finally {
    fs.closeSync(fd);
  }
  return h.digest('hex');
}

// 读取 NAV 头：offset0 magic(0xFEEDFACE) / offset4 version / offset8 subversion / offset12 bsp_size
// 注意 0xFEEDFACE 在 PowerShell 里是负 Int32，这里用无符号读法避免同坑
function readNavHeader(navFile) {
  const fd = fs.openSync(navFile, 'r');
  const buf = Buffer.alloc(16);
  try {
    fs.readSync(fd, buf, 0, 16, 0);
  } finally {
    fs.closeSync(fd);
  }
  const magic = buf.readUInt32LE(0);
  if (magic !== 4277009102) return { magic, version: null, bspSize: null };
  return { magic, version: buf.readUInt32LE(4), bspSize: buf.readUInt32LE(12) };
}

function statSafe(p) {
  try { return fs.statSync(p); } catch { return null; }
}

// 统计编译日志里的 Error / LEAK / FATAL 行数（与 R339/R340 手工扫描同口径，区分大小写）
// 为什么放进台账：M1 的 DoD 是「每张图 0 Error / 0 LEAK」，台账要能自证，不能只记文件大小
function summarizeLog(logFile) {
  const st = statSafe(logFile);
  if (!st) return null;
  const lines = fs.readFileSync(logFile, 'utf8').split(/\r?\n/);
  const count = (re) => lines.filter((l) => re.test(l)).length;
  return {
    bytes: st.size,
    lines: lines.length,
    error: count(/Error|ERROR/),
    leak: count(/LEAK/),
    fatal: count(/FATAL/),
    mtime: st.mtime.toISOString(),
  };
}

// 取本地时间字符串（Asia/Shanghai），用于台账落款，避免 UTC 与本地时间混淆
function nowLocal() {
  const d = new Date();
  const p = new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  }).formatToParts(d).reduce((acc, x) => (acc[x.type] = x.value, acc), {});
  return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}:${p.second}`;
}

function main() {
  const args = parseArgs(process.argv);
  const srcRoot = path.resolve(args.src);
  const outDir = path.resolve(args.out);
  if (!fs.existsSync(srcRoot)) {
    console.error(`[致命] 产物根不存在：${srcRoot}`);
    process.exit(2);
  }
  fs.mkdirSync(outDir, { recursive: true });

  const report = { generated_at: nowLocal(), src: srcRoot, types: [], summary: {} };
  let missing = 0;
  let misaligned = 0;
  let levelTotal = 0;
  let vpkTotal = 0;

  for (const type of TYPES) {
    const dir = path.join(srcRoot, type);
    const entry = { type, type_cn: TYPE_CN[type], dir, campaign_alias: CAMPAIGN_ALIAS[type] || type, current_tag: null, tags: [] };
    if (!fs.existsSync(dir)) {
      entry.error = '目录不存在';
      report.types.push(entry);
      missing += 3;
      continue;
    }
    const files = fs.readdirSync(dir).filter((f) => !f.includes('.bak-'));
    // 按 tag 归组：文件名形如 all15_<type>_<tag>_c1.bsp / all15_<type>_<tag>_campaign.vpk
    const tagSet = new Set();
    const reLevel = new RegExp(`^all15_${type}_([A-Za-z0-9]+)_c([123])\\.(bsp|nav|vmf|log)$`);
    const reVpk = new RegExp(`^all15_${type}_([A-Za-z0-9]+)_campaign\\.vpk$`);
    for (const f of files) {
      let m = f.match(reLevel);
      if (m) { tagSet.add(m[1]); continue; }
      m = f.match(reVpk);
      if (m) tagSet.add(m[1]);
    }

    for (const tag of Array.from(tagSet).sort()) {
      const tagEntry = { tag, levels: [], vpk: null, newest_mtime: 0 };
      for (const c of [1, 2, 3]) {
        const base = `all15_${type}_${tag}_c${c}`;
        const bspPath = path.join(dir, `${base}.bsp`);
        const navPath = path.join(dir, `${base}.nav`);
        const vmfPath = path.join(dir, `${base}.vmf`);
        const logPath = path.join(dir, `${base}.log`);
        const lv = { level: `c${c}`, name: base, bsp: null, nav: null, vmf_bytes: 0, log_bytes: 0, aligned: null };
        const bs = statSafe(bspPath);
        if (bs) {
          lv.bsp = { bytes: bs.size, sha256: sha256(bspPath), mtime: bs.mtime.toISOString() };
          tagEntry.newest_mtime = Math.max(tagEntry.newest_mtime, bs.mtimeMs);
        }
        const ns = statSafe(navPath);
        if (ns) {
          const hdr = readNavHeader(navPath);
          lv.nav = { bytes: ns.size, sha256: sha256(navPath), magic: hdr.magic, version: hdr.version, bsp_size_in_header: hdr.bspSize, mtime: ns.mtime.toISOString() };
          tagEntry.newest_mtime = Math.max(tagEntry.newest_mtime, ns.mtimeMs);
          // 对齐判据：NAV 头 bsp_size 必须等于 BSP 实际字节数，否则引擎会按错配几何加载
          if (lv.bsp) lv.aligned = hdr.bspSize === lv.bsp.bytes;
        }
        const vs = statSafe(vmfPath); if (vs) lv.vmf_bytes = vs.size;
        lv.log = summarizeLog(logPath);
        tagEntry.levels.push(lv);
      }
      const vpkPath = path.join(dir, `all15_${type}_${tag}_campaign.vpk`);
      const ps = statSafe(vpkPath);
      if (ps) {
        tagEntry.vpk = { name: path.basename(vpkPath), bytes: ps.size, sha256: sha256(vpkPath), mtime: ps.mtime.toISOString() };
        tagEntry.newest_mtime = Math.max(tagEntry.newest_mtime, ps.mtimeMs);
      }
      // 冒烟产物（只跑 VMF、不编译）不算一代产物：只有出现 BSP 或 VPK 才登记为正式代次，
      // 否则 island/wheat 的 r337smoke2 会被算成「缺 6 件」，把台账结论误判成 FAIL
      const hasBsp = tagEntry.levels.some((l) => !!l.bsp);
      if (!hasBsp && !tagEntry.vpk) {
        (entry.ignored_tags ||= []).push({ tag, reason: '仅 VMF（冒烟产物，不计代次）' });
        continue;
      }
      const missingLevels = tagEntry.levels.filter((l) => !l.bsp || !l.nav).length;
      missing += missingLevels;
      misaligned += tagEntry.levels.filter((l) => l.aligned === false).length;
      levelTotal += tagEntry.levels.length;
      if (tagEntry.vpk) vpkTotal += 1;
      tagEntry.missing_levels = missingLevels;
      tagEntry.complete = missingLevels === 0 && !!tagEntry.vpk;
      entry.tags.push(tagEntry);
    }

    // 当前代次 = 该类型下「最新文件时间」最大的 tag（与审计脚本的取值口径保持一致）
    const sorted = entry.tags.slice().sort((a, b) => b.newest_mtime - a.newest_mtime);
    if (sorted.length) {
      entry.current_tag = sorted[0].tag;
      const cur = sorted[0];
      entry.current = {
        tag: cur.tag,
        bsp_bytes: cur.levels.map((l) => (l.bsp ? l.bsp.bytes : null)),
        nav_bytes: cur.levels.map((l) => (l.nav ? l.nav.bytes : null)),
        aligned: cur.levels.map((l) => l.aligned),
        vpk: cur.vpk ? { name: cur.vpk.name, bytes: cur.vpk.bytes, sha256: cur.vpk.sha256 } : null,
      };
      // 同类型存在两代以上时，把「非当前代」显式标成归档，避免下一轮再猜
      entry.archived_tags = sorted.slice(1).map((t) => ({ tag: t.tag, vpk_bytes: t.vpk ? t.vpk.bytes : null, vpk_sha256: t.vpk ? t.vpk.sha256 : null }));
    } else {
      entry.error = '无任何产物';
      missing += 3;
    }
    report.types.push(entry);
  }

  const completeTypes = report.types.filter((t) => t.current && t.current.aligned.every((x) => x === true) && t.current.vpk).length;
  // 当前代次的日志体检：只统计「当前代次」的三关，避免把归档代次或冒烟轮次的日志混进来
  const currentLevels = report.types.flatMap((t) => {
    const cur = t.tags.find((x) => x.tag === t.current_tag);
    return cur ? cur.levels : [];
  });
  const logsTotal = currentLevels.filter((l) => !!l.log).length;
  const logsClean = currentLevels.filter((l) => l.log && l.log.error === 0 && l.log.leak === 0 && l.log.fatal === 0).length;
  report.summary = {
    types_total: TYPES.length,
    types_complete: completeTypes,
    levels_total: levelTotal,
    levels_missing: missing,
    levels_misaligned: misaligned,
    vpk_total: vpkTotal,
    logs_total: logsTotal,
    logs_clean: logsClean,
    ok: missing === 0 && misaligned === 0 && completeTypes === TYPES.length && logsClean === TYPES.length * 3,
  };

  // 输出 JSON（稳定缩进，便于 git diff）
  const stamp = report.generated_at.replace(/[-: ]/g, '').slice(0, 14);
  const jsonPath = path.join(outDir, `all15_ledger_${stamp}.json`);
  const mdPath = path.join(outDir, `all15_ledger_${stamp}.md`);
  fs.writeFileSync(jsonPath, JSON.stringify(report, null, 2), 'utf8');

  // 输出 Markdown 摘要：一行一类，方便人眼扫「当前代次」与对齐情况
  const md = [];
  md.push(`# 15 图产物代次台账（${report.generated_at}）`);
  md.push('');
  md.push(`- 产物根：\`${srcRoot}\``);
  md.push(`- 结论：${report.summary.ok ? '**五类×三关齐全、NAV 与 BSP 全部对齐、日志零错**' : `**存在缺口**（缺件 ${missing} / 错配 ${misaligned} / 日志零错 ${logsClean}/${logsTotal}）`}`);
  md.push('');
  md.push(`- 当前代次日志体检：${logsClean}/${logsTotal} 关为 \`Error 0 / LEAK 0 / FATAL 0\``);
  md.push('| 类型 | 当前代次 | c1 BSP/NAV | c2 BSP/NAV | c3 BSP/NAV | 对齐 | 日志零错 | 当前 VPK | 归档代次 |');
  md.push('| --- | --- | --- | --- | --- | --- | --- | --- | --- |');
  for (const t of report.types) {
    if (!t.current) { md.push(`| ${t.type}（${t.type_cn}） | — | — | — | — | — | — | — | — |`); continue; }
    const fmt = (i) => `${t.current.bsp_bytes[i]} / ${t.current.nav_bytes[i]}`;
    const align = t.current.aligned.every(Boolean) ? '全对齐' : '有错配';
    const curTag = t.tags.find((x) => x.tag === t.current_tag);
    const cleanN = curTag ? curTag.levels.filter((l) => l.log && l.log.error === 0 && l.log.leak === 0 && l.log.fatal === 0).length : 0;
    const vpk = t.current.vpk ? `${t.current.vpk.name} ${t.current.vpk.bytes} B\`${t.current.vpk.sha256.slice(0, 12)}…\`` : '缺';
    const arch = (t.archived_tags || []).map((a) => a.tag).join(', ') || '—';
    md.push(`| ${t.type}（${t.type_cn}） | ${t.current.tag} | ${fmt(0)} | ${fmt(1)} | ${fmt(2)} | ${align} | ${cleanN}/3 | ${vpk} | ${arch} |`);
  }
  md.push('');
  md.push('> 说明：BSP/NAV 列单位为字节，实取于磁盘；NAV 头 `bsp_size` 与 BSP 字节数相等才算「对齐」。');
  fs.writeFileSync(mdPath, md.join('\n'), 'utf8');

  console.log(`[台账] JSON: ${jsonPath}`);
  console.log(`[台账] MD  : ${mdPath}`);
  console.log(`[台账] 类型完整 ${completeTypes}/${TYPES.length}；三关 ${levelTotal} 条，缺件 ${missing}，错配 ${misaligned}，VPK ${vpkTotal} 个，日志零错 ${logsClean}/${logsTotal}`);
  for (const t of report.types) {
    if (t.current) {
      console.log(`  - ${t.type}: 当前 ${t.current.tag}，BSP ${t.current.bsp_bytes.join(' / ')}，NAV ${t.current.nav_bytes.join(' / ')}，对齐 ${t.current.aligned.join('/')}，归档 ${(t.archived_tags || []).map((a) => a.tag).join(',') || '无'}`);
    } else {
      console.log(`  - ${t.type}: ${t.error || '无产物'}`);
    }
  }
  console.log(`[台账] 判定：${report.summary.ok ? 'OK' : 'FAIL'}`);
  process.exit(report.summary.ok ? 0 : 1);
}

main();
