#!/usr/bin/env node
// tool/merge_build_manifests.mjs —— 把多次 scan_artifacts.mjs 的分类型清单合并成一张总账
//
// 【R506 A3】build_all_15maps.ps1 一次只处理一个类型，产物分散在多个 OutDir；
// 合并后的 build_manifest.json 才是「一条命令可复现」的验收依据：
//   maps[] 每项含 map/level/type/bsp_bytes/bsp_sha256/nav_bytes/nav_sha256。
//
// 用法：
//   node tool/merge_build_manifests.mjs --in reports/_m_maze.json reports/_m_wheat.json \
//        --out reports/build_manifest.json
//
// 规则：同名键（map 名）冲突直接报错退出，避免把两次不同构建静默覆盖成一份。

import { readFileSync, writeFileSync } from 'node:fs';

const argv = process.argv.slice(2);
let inputs = [];
let out = 'reports/build_manifest.json';
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--in') { while (i + 1 < argv.length && !argv[i + 1].startsWith('--')) inputs.push(argv[++i]); }
  else if (argv[i] === '--out') { out = argv[++i]; }
}
if (!inputs.length) { console.error('缺少 --in <清单...>'); process.exit(2); }

const maps = [];
const seen = new Set();
const roots = [];
for (const f of inputs) {
  const j = JSON.parse(readFileSync(f, 'utf8'));
  if (j.source_root) roots.push(j.source_root);
  for (const m of j.maps || []) {
    if (seen.has(m.map)) { console.error(`同名图重复出现：${m.map}（${f}）`); process.exit(1); }
    seen.add(m.map);
    maps.push(m);
  }
}

const typeOrder = ['island', 'wheat', 'maze', 'highrise', 'metro'];
maps.sort((a, b) => {
  const ta = typeOrder.indexOf(a.type), tb = typeOrder.indexOf(b.type);
  if (ta !== tb) return (ta < 0 ? 99 : ta) - (tb < 0 ? 99 : tb);
  return a.level - b.level || a.map.localeCompare(b.map);
});

const payload = {
  schema: 2,
  generated_at: new Date().toISOString(),
  roots,
  total: maps.length,
  with_nav: maps.filter((m) => m.nav_bytes > 0).length,
  maps,
};
writeFileSync(out, JSON.stringify(payload, null, 2), 'utf8');
console.log(`合并 ${maps.length} 张图 → ${out}（含 NAV ${payload.with_nav} 张）`);
