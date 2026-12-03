#!/usr/bin/env node
// tool_allowlist.mjs —— tool\ 调用链白名单草案生成器（R342 新增，M4-02 首批）
//
// 目的：M4-01 的「瘦身到 ≤1,500 文件」不能靠文件名猜，必须先知道谁引用谁。
//       本工具只读扫描 git 跟踪的文本文件，按「文件名引用」建图，从入口做传递闭包，
//       把 tool\ 下的文件分成：入口可达（keep）/ 一次性探针（archive 候选）/ 真孤儿（人工复核）。
// 边界（必须如实告知）：
//   1) 静态扫描只认「文件名出现在文本里」，脚本用变量拼路径、或用通配符批量调用时抓不到；
//   2) 同名文件（如多个 build.ps1）按 basename 合并计算，偏保守（宁可多留）；
//   3) 本工具**只出草案**，不移动、不删除任何文件。
// 用法：node tool/tool_allowlist.mjs [--out reports]
// 退出码：0 = 正常产出（无论草案结论如何）。

import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const TOOL_EXT = new Set(['.mjs', '.ps1', '.py', '.js', '.cjs', '.cmd', '.bat']);
const TEXT_EXT = new Set([...TOOL_EXT, '.md', '.json', '.yml', '.yaml', '.txt']);
const MAX_READ = 2 * 1024 * 1024; // 超过 2 MB 的文本不读，避免把大日志拖进来

const root = process.cwd();
const outArgIdx = process.argv.indexOf('--out');
const outDir = path.resolve(outArgIdx > 0 ? process.argv[outArgIdx + 1] : 'reports');

// 统一成正斜杠，后续所有比较都用相对路径
const tracked = execSync('git ls-files', { cwd: root, maxBuffer: 64 * 1024 * 1024 })
  .toString('utf8').split(/\r?\n/).filter(Boolean).map((f) => f.replace(/\\/g, '/'));

const toolFiles = tracked.filter((f) => f.startsWith('tool/') && TOOL_EXT.has(path.extname(f).toLowerCase()));
// basename -> 相对路径数组（同名文件合并，保守处理）
const byBase = new Map();
for (const f of toolFiles) {
  const b = path.basename(f);
  if (!byBase.has(b)) byBase.set(b, []);
  byBase.get(b).push(f);
}

// 入口来源：README / package.json / 仓库根脚本 / 未来 GUI 目录（app、src、gui、ui）
function isEntrySource(f) {
  if (f === 'README.md' || f === 'package.json') return true;
  if (!f.includes('/') && TOOL_EXT.has(path.extname(f).toLowerCase())) return true;
  return /^(app|src|gui|ui)\//.test(f);
}

// 读文本：按扩展名过滤、按大小截断；读失败就跳过，不让单个坏文件中断全量
function readText(f) {
  try {
    const st = fs.statSync(path.join(root, f));
    if (st.size > MAX_READ) return null;
    return fs.readFileSync(path.join(root, f), 'utf8');
  } catch { return null; }
}

const tokenRe = /([A-Za-z0-9_.\-]+\.(?:mjs|ps1|py|js|cjs|cmd|bat))/g;
const edges = new Map();      // from -> Set(to)，只记 tool 内部依赖
const inbound = new Map();    // to -> Set(from)，含来自非 tool 的入口来源
const entryRefs = new Map();  // to -> Set(entry source)

function addEdge(from, to) {
  if (from === to) return;
  if (!edges.has(from)) edges.set(from, new Set());
  edges.get(from).add(to);
  if (!inbound.has(to)) inbound.set(to, new Set());
  inbound.get(to).add(from);
}

let scanned = 0;
for (const f of tracked) {
  if (!TEXT_EXT.has(path.extname(f).toLowerCase())) continue;
  if (f.endsWith('tool_allowlist.mjs')) continue; // 不把本工具自身算作引用者
  const txt = readText(f);
  if (!txt) continue;
  scanned += 1;
  const seen = new Set();
  let m;
  while ((m = tokenRe.exec(txt)) !== null) {
    const base = m[1];
    if (seen.has(base)) continue;
    seen.add(base);
    const targets = byBase.get(base);
    if (!targets) continue;
    for (const t of targets) {
      if (t === f) continue;
      addEdge(f, t);
      if (isEntrySource(f)) {
        if (!entryRefs.has(t)) entryRefs.set(t, new Set());
        entryRefs.get(t).add(f);
      }
    }
  }
}

// Python 的 import 不写扩展名（`import r144_launch_capture`），只靠文件名正则抓不到，
// 这里单独补一遍「import 名 → 同名 .py」的边，否则在用的工具会被误判成探针
for (const f of tracked) {
  if (!f.endsWith('.py')) continue;
  const txt = readText(f);
  if (!txt) continue;
  const impRe = /^\s*(?:from|import)\s+([A-Za-z0-9_]+)/gm;
  let im;
  while ((im = impRe.exec(txt)) !== null) {
    const targets = byBase.get(`${im[1]}.py`);
    if (!targets) continue;
    for (const t of targets) {
      if (t === f) continue;
      addEdge(f, t);
      if (isEntrySource(f)) {
        if (!entryRefs.has(t)) entryRefs.set(t, new Set());
        entryRefs.get(t).add(f);
      }
    }
  }
}

// 入口集合 = 被入口来源引用到的 tool 文件；另把本轮新增、尚未被 README 收录的两个工具
// 显式登记为入口，否则它们会被误判成「孤儿」（工具刚落地还没人引用是正常状态）
const entries = Array.from(entryRefs.keys()).sort();
for (const e of ['tool/tool_allowlist.mjs', 'tool/all15_ledger.mjs']) {
  if (tracked.includes(e) && !entries.includes(e)) entries.push(e);
}
// 启发式入口：名字带 smoke / capture 的操作类脚本（当前轮的回归工具），
// README 不一定收录，但事实上是「人直接调用」的入口，必须保留。单独记集合以便在报告里标注来源。
const heuristicEntries = new Set();
for (const f of toolFiles) {
  if (/(smoke|capture)/i.test(path.basename(f)) && !entries.includes(f)) {
    entries.push(f);
    heuristicEntries.add(f);
  }
}
entries.sort();

// 从入口做传递闭包（BFS）
const keep = new Set();
const queue = [...entries];
while (queue.length) {
  const cur = queue.shift();
  if (keep.has(cur)) continue;
  keep.add(cur);
  const outs = edges.get(cur);
  if (!outs) continue;
  for (const nx of outs) if (!keep.has(nx)) queue.push(nx);
}

// 未进闭包的文件分成：探针候选（命名像一次性脚本）与真孤儿（需要人工判断）
const probe = [];
const orphan = [];
for (const f of toolFiles) {
  if (keep.has(f)) continue;
  const b = path.basename(f);
  if (/^r\d+_/.test(b) || /probe/i.test(b) || b.startsWith('_') || /^test_/i.test(b)) probe.push(f);
  else orphan.push(f);
}

const repoTotal = tracked.length;
const TARGET = 1500;
const summary = {
  generated_at: new Date().toISOString(),
  repo_tracked_total: repoTotal,
  tool_files_total: toolFiles.length,
  text_files_scanned: scanned,
  entries: entries.length,
  entries_heuristic: heuristicEntries.size,
  keep_in_closure: keep.size,
  probe_candidates: probe.length,
  orphan_candidates: orphan.length,
  target_total: TARGET,
  need_cut: Math.max(0, repoTotal - TARGET),
  cuttable_if_archive_probe: Math.max(0, repoTotal - probe.length - TARGET),
  note: '探针/孤儿只是候选，删除前需人工复核变量拼接与通配符调用',
};

// 输出目录与文件名带时间戳，避免覆盖历史草案
const stamp = new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14);
fs.mkdirSync(outDir, { recursive: true });
const jsonPath = path.join(outDir, `r342_tool_allowlist_${stamp}.json`);
const mdPath = path.join(outDir, `r342_tool_allowlist_${stamp}.md`);

const detail = {
  summary,
  entries: entries.map((f) => ({
    file: f,
    kind: heuristicEntries.has(f) ? 'heuristic(smoke/capture)' : (entryRefs.has(f) ? 'referenced' : 'explicit'),
    referenced_by: Array.from(entryRefs.get(f) || []).slice(0, 5),
  })),
  keep: Array.from(keep).sort().map((f) => ({ file: f, inbound: Array.from(inbound.get(f) || []).slice(0, 3) })),
  probe_candidates: probe.sort(),
  orphan_candidates: orphan.sort().map((f) => ({ file: f, inbound: Array.from(inbound.get(f) || []).slice(0, 3) })),
};
fs.writeFileSync(jsonPath, JSON.stringify(detail, null, 2), 'utf8');

// Markdown：只放结论与样本，完整清单在 JSON
const md = [];
md.push(`# tool\ 调用链白名单草案（${summary.generated_at}）`);
md.push('');
md.push('## 一、汇总');
md.push('');
md.push('| 指标 | 数值 |');
md.push('| --- | --- |');
md.push(`| 仓库跟踪文件总数 | ${repoTotal} |`);
md.push(`| tool\ 下脚本文件（mjs/ps1/py/js/cjs/cmd/bat） | ${toolFiles.length} |`);
md.push(`| 参与扫描的文本文件 | ${scanned} |`);
md.push(`| 入口文件数 | ${entries.length} |`);
md.push(`| 其中启发式入口（名字含 smoke/capture） | ${summary.entries_heuristic} |`);
md.push(`| 入口传递闭包内（建议 keep） | ${keep.size} |`);
md.push(`| 探针候选（命名像一次性脚本，archive 候选） | ${probe.length} |`);
md.push(`| 真孤儿候选（无人引用，需人工判断） | ${orphan.length} |`);
md.push(`| M4-01 目标文件数 | ${TARGET} |`);
md.push(`| 距目标需削减 | ${summary.need_cut} |`);
md.push('');
md.push('## 二、入口清单（前 40 条）');
md.push('');
for (const e of detail.entries.slice(0, 40)) {
  md.push(`- \`${e.file}\` ← ${e.referenced_by.map((x) => '`' + x + '`').join('、')}`);
}
md.push('');
md.push('## 三、探针候选样本（前 30 条，共 ' + probe.length + '）');
md.push('');
for (const p of detail.probe_candidates.slice(0, 30)) md.push(`- \`${p}\``);
md.push('');
md.push('## 四、孤儿候选样本（前 30 条，共 ' + orphan.length + '）');
md.push('');
for (const o of detail.orphan_candidates.slice(0, 30)) md.push(`- \`${o.file}\`${o.inbound.length ? '（入边：' + o.inbound.map((x) => '`' + x + '`').join('、') + '）' : ''}`);
md.push('');
md.push('## 五、口径与限制（如实记）');
md.push('');
md.push('- 只认「文件名出现在文本里」的引用；用变量拼路径、`Get-ChildItem *.ps1 | ...` 这类通配调用扫不到，**删除前必须人工复核**。');
md.push('- 同名文件按 basename 合并（如多个 `build.ps1`），宁可多留，不会误删。');
md.push(`- 完整清单（含每个 keep 文件的入边证据）：\`${path.basename(jsonPath)}\`。`);
fs.writeFileSync(mdPath, md.join('\n'), 'utf8');

console.log(`[白名单] JSON: ${jsonPath}`);
console.log(`[白名单] MD  : ${mdPath}`);
console.log(`[白名单] 仓库 ${repoTotal} 文件；tool ${toolFiles.length}；入口 ${entries.length}；闭包 keep ${keep.size}；探针候选 ${probe.length}；孤儿候选 ${orphan.length}`);
console.log(`[白名单] 距 ≤${TARGET} 目标需削减 ${summary.need_cut}；仅归档探针后仍需削减 ${summary.cuttable_if_archive_probe}`);
console.log(`[白名单] 入口样本：${entries.slice(0, 8).join(', ')}${entries.length > 8 ? ' …' : ''}`);
process.exit(0);
