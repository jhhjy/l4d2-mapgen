// ============================================================
// vmf_normalize_ids.mjs —— VMF 全局 id 归一（R506 A1）
// ============================================================
// 背景：我们的 VMF 由「基础生成器 + 多批注入脚本 / 多份 VmfDoc」拼出来，各家都会从 1 开始发号。
//   实测 maze c1：7974 个 id 只有 6373 个唯一值，id 1..1601 每个出现 3 次。
//   vbsp 容忍重复，但第三方编辑器（HammeRR/Hammer++）直接拒收：
//   "map: duplicate object ID 1; world, groups, entities and brushes must have distinct IDs"。
//
// 做法：把每行 `"id" "N"` 按出现顺序重编成 1..N。VMF 里实体互引用靠 targetname/parent 字符串，
//   没有数字 id 互引用，所以只影响编辑器内部标识，不影响编译结果与游戏逻辑。
//
// 用法：
//   node tool/vmf_normalize_ids.mjs <in.vmf> [out.vmf]   # 不给 out 就原地改（先写 .bak）
//   node tool/vmf_normalize_ids.mjs --check <in.vmf>     # 只检查，不改文件；有重复则 exit 1
// ============================================================

import { readFileSync, writeFileSync, copyFileSync } from 'node:fs';
import { normalizeVmfIds } from './lib/vmf.mjs';

const argv = process.argv.slice(2);
const checkOnly = argv[0] === '--check';
const inPath = checkOnly ? argv[1] : argv[0];
const outPath = checkOnly ? null : (argv[1] || argv[0]);

if (!inPath) {
  console.error('用法：node tool/vmf_normalize_ids.mjs [--check] <in.vmf> [out.vmf]');
  process.exit(2);
}

const text = readFileSync(inPath, 'utf8');
// 先统计原始重复情况，作为报告数字（不依赖重编号结果）
const ids = [...text.matchAll(/^\s*"id"\s+"(\d+)"\s*$/gm)].map((m) => m[1]);
const uniq = new Set(ids);

if (checkOnly) {
  const dup = ids.length - uniq.size;
  console.log(`检查：${inPath}`);
  console.log(`  id 总数=${ids.length} 唯一=${uniq.size} 重复=${dup}`);
  process.exit(dup === 0 ? 0 : 1);
}

const normalized = normalizeVmfIds(text);

// 自检：归一后必须全唯一，且从 1 连续到 N
const after = [...normalized.matchAll(/^\s*"id"\s+"(\d+)"\s*$/gm)].map((m) => Number(m[1]));
const afterUniq = new Set(after);
if (afterUniq.size !== after.length) {
  console.error(`自检失败：归一后仍有重复（总数 ${after.length}，唯一 ${afterUniq.size}）`);
  process.exit(1);
}
for (let i = 0; i < after.length; i++) {
  if (after[i] !== i + 1) {
    console.error(`自检失败：编号不连续，第 ${i + 1} 个是 ${after[i]}`);
    process.exit(1);
  }
}

if (outPath === inPath) copyFileSync(inPath, inPath + '.bak');
writeFileSync(outPath, normalized, 'utf8');

const deltaBytes = normalized.length - text.length;
console.log(`归一完成：${ids.length} 个 id（原唯一 ${uniq.size}）→ 1..${after.length}，字节增量 ${deltaBytes >= 0 ? '+' : ''}${deltaBytes}，写入 ${outPath}`);
