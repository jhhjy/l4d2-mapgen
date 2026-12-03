// tool/vscript_lint.mjs —— 生成出来的 urban_random.nut 静态体检（R351 新增）
// 为什么要有它：VScript 的参数个数错误是「运行到那一行才抛」的，编译期完全看不出来。
// R349 修完 OnPostSpawn 才露出 EntFire 多一个 caller 的问题，白白藏了 300+ 轮。
// 用法：node tool/vscript_lint.mjs <nut 路径>   （退出码 0=通过，1=有问题）
//
// 检查项：
//   1) 引擎回调 OnPostSpawn / WeatherThink 必须是可变参数 (...)，零参数会抛错；
//   2) EntFire 只能 5 个参数（第 6 个 caller 会抛 "wrong number of parameters"）；
//   3) EntFireByHandle 必须 6 个参数（少给 caller 同样会抛错）；
//   4) 脚本里必须至少有一处 printl，否则失败时无法定位卡在哪一段。

import fs from 'node:fs';

// 引擎直接调用的入口，签名必须可变参数
const ENGINE_CALLBACKS = ['OnPostSpawn', 'WeatherThink', 'OnGameEvent', 'OnTakeDamage'];

// 从 '(' 位置起数参数个数（跳过字符串里的逗号，按括号层级只数最外层）
function countArgs(src, openIdx) {
  let depth = 0, inStr = false, args = 1, hasContent = false;
  for (let i = openIdx; i < src.length; i++) {
    const c = src[i];
    if (inStr) {
      if (c === '\\') { i++; continue; }
      if (c === '"') { inStr = false; }
      continue;
    }
    if (c === '"') { inStr = true; hasContent = true; continue; }
    if (c === '(') { depth++; continue; }
    if (c === ')') { depth--; if (depth === 0) return hasContent ? args : 0; continue; }
    if (c === ',' && depth === 1) { args++; continue; }
    if (!/\s/.test(c)) hasContent = true;
  }
  return -1; // 括号没闭合
}

export function lintNut(src) {
  const issues = [];

  // 1) 引擎回调签名
  for (const name of ENGINE_CALLBACKS) {
    const re = new RegExp(`function\\s+${name}\\s*\\(([^)]*)\\)`);
    const m = re.exec(src);
    if (m && m[1].trim() === '') issues.push(`引擎回调 ${name} 是零参数签名，运行时会抛 wrong number of parameters`);
  }

  // 2) EntFire 参数个数（用负向断言排除 EntFireByHandle）
  const reEntFire = /(?<!ByHandle)\bEntFire\s*\(/g;
  let m;
  while ((m = reEntFire.exec(src))) {
    const openIdx = src.indexOf('(', m.index);
    const n = countArgs(src, openIdx);
    if (n !== 5) {
      const line = src.slice(0, m.index).split('\n').length;
      issues.push(`第 ${line} 行 EntFire 传了 ${n} 个参数，应为 5 个（target, action, value, delay, activator）`);
    }
  }

  // 3) 禁用按句柄的输入函数：L4D2 运行时全局表里没有它们（R351 实测）
  const reHandle = /\b(EntFireByHandle|DoEntFireByHandle)\s*\(/g;
  while ((m = reHandle.exec(src))) {
    const line = src.slice(0, m.index).split('\n').length;
    issues.push(`第 ${line} 行用了 ${m[1]}，L4D2 没有这个全局函数（会抛 index does not exist），请改用 FireInput 那套「先起名再 EntFire」`);
  }

  // 4) 至少一处 printl，保证失败可定位
  if (!/\bprintl\s*\(/.test(src)) issues.push('脚本里没有任何 printl，运行时失败将无法定位');

  return { ok: issues.length === 0, issues };
}

// 直接命令行运行时的入口
if (process.argv[1] && process.argv[1].endsWith('vscript_lint.mjs')) {
  const path = process.argv[2];
  if (!path) { console.log('用法：node tool/vscript_lint.mjs <nut 路径>'); process.exit(2); }
  const src = fs.readFileSync(path, 'utf8');
  const r = lintNut(src);
  console.log(`检查 ${path}（${src.length} 字符）`);
  if (r.ok) console.log('LINT_OK 全部通过');
  else r.issues.forEach((s) => console.log('  [问题] ' + s));
  process.exit(r.ok ? 0 : 1);
}
