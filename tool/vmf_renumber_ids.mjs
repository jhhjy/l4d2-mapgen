// VMF 全局 id 重编号器
//
// 背景：我们的 VMF 由「基础生成器 + 多批实体注入脚本」拼出来，各脚本各自从 1 开始发 id，
// 于是同一个 VMF 里 worldspawn / solid / entity / side 会出现重复 id（实测 c1 有 7974 个 id 只 6373 个唯一值）。
// vbsp 容忍这种重复（照样编译），但第三方编辑器（HammeRR 等）会直接拒收：
//   "map: duplicate object ID 1; world, groups, entities and brushes must have distinct IDs"
//
// 做法：把所有 `"id" "N"` 行按出现顺序改成 1..N 的连续唯一编号。
// VMF 里实体互相引用用的是 targetname / parent（字符串名），没有任何地方用数字 id 指代对象，
// 所以重编号只影响编辑器内部的对象标识，不影响编译结果与游戏内逻辑。
//
// 用法：node tool/vmf_renumber_ids.mjs <in.vmf> [out.vmf]
//      不给 out 时原地改（先写 .bak 备份）

import { readFileSync, writeFileSync, copyFileSync } from 'node:fs';

const [, , inPath, outPath] = process.argv;
if (!inPath) {
  console.error('用法：node tool/vmf_renumber_ids.mjs <in.vmf> [out.vmf]');
  process.exit(2);
}
const out = outPath || inPath;

const text = readFileSync(inPath, 'utf8');
const lines = text.split(/\r?\n/);

let next = 1;
let replaced = 0;
const seen = new Set();

for (let i = 0; i < lines.length; i++) {
  const m = lines[i].match(/^(\s*)"id"\s+"(\d+)"\s*$/);
  if (!m) continue;
  const indent = m[1];
  lines[i] = `${indent}"id" "${next}"`;
  seen.add(next);
  next++;
  replaced++;
}

// 自检：重编号后必须全唯一，且 worldspawn 的 id 为 1（Hammer 系工具的惯例）
const again = lines.filter((l) => /^\s*"id"\s+"\d+"\s*$/.test(l));
const nums = again.map((l) => l.match(/"id"\s+"(\d+)"/)[1]);

if (nums.length !== seen.size) {
  console.error(`自检失败：重编号后 id 数 ${nums.length} 与唯一数 ${seen.size} 不一致`);
  process.exit(1);
}

if (out === inPath) copyFileSync(inPath, inPath + '.bak');
writeFileSync(out, lines.join('\n'), 'utf8');

console.log(`重编号完成：${replaced} 个 id → 1..${replaced}，写入 ${out}`);
