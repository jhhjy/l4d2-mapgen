#!/usr/bin/env node
// tool/r506_staticize_props.mjs —— 把「本来就是死物」的 prop_dynamic 改成 prop_static（VMF 级，编译前）
//
// 【R506 V-05】maze c2/c3 里有 126/98 个 prop_dynamic，绝大多数是石头/碎砖/木箱/托盘/线轴，
// 没有任何动画、父子关系或交互，挂在 dynamic 上只会白烧实体预算和动态光照。
// 只转白名单模型，并且硬性排除这些键：parentname / animation / disablereceiveshadows 之外的交互类。
// 明确不转：barrel_fire（有火动画）、gascan、generator_switch_01（按钮交互）、
//           checkpoint_doorframe_02（门框带动画）、light_construction（灯具）。
//
// 用法：
//   node tool/r506_staticize_props.mjs --check <vmf...>
//   node tool/r506_staticize_props.mjs --apply <vmf...>     # 原地改，先写 .bak
//
// 输出：每张图的「转换数 / 保留数 / 跳过原因计数」，JSON 报告可选 --report <path>。

import { readFileSync, writeFileSync, copyFileSync, existsSync } from 'node:fs';

// 死物白名单：按模型名精确匹配（不含 .mdl 也行，这里统一带后缀比较）
// 注意：wood_crate002a / wood_pallet001a 被 vbsp 判为「只能用动态实体」，硬转会直接被删，故不入表。
const WHITELIST = [
  'models/props_foliage/swamp_rock01.mdl',
  'models/props_foliage/swamp_rock02.mdl',
  'models/props_debris/corner_rubble1.mdl',
  'models/props_debris/floor_rubble1.mdl',
  'models/props_industrial/wire_spool_01.mdl',
  'models/props_street/electrical_box01.mdl',
  'models/props_industrial/warehouse_shelf001.mdl',
  'models/props_mill/pipeset32d_128a.mdl',
];
// 出现这些键就不转：说明它被别的实体引用或本身会动
const FORBID_KEYS = ['parentname', 'animation', 'sequencename', 'spawnflags'];

const argv = process.argv.slice(2);
const apply = argv.includes('--apply');
const reportIdx = argv.indexOf('--report');
const reportPath = reportIdx >= 0 ? argv[reportIdx + 1] : '';
const files = argv.filter((a, i) => !a.startsWith('--') && i !== reportIdx + 1);
if (!files.length) {
  console.error('用法：node tool/r506_staticize_props.mjs --check|--apply <vmf...> [--report x.json]');
  process.exit(2);
}

// 逐行扫，用花括号深度切出「顶层实体块」；VMF 里世界块与实体块都是顶层 { ... }
function splitTopBlocks(text) {
  const lines = text.split(/\r?\n/);
  const blocks = [];
  let depth = 0, start = -1;
  for (let i = 0; i < lines.length; i++) {
    const t = lines[i].trim();
    if (depth === 0 && t === '{') { start = i; depth = 1; continue; }
    if (start >= 0) {
      if (t === '{') depth++;
      else if (t === '}') { depth--; if (depth === 0) { blocks.push([start, i]); start = -1; } }
    }
  }
  return { lines, blocks };
}

const summary = [];
for (const file of files) {
  if (!existsSync(file)) { console.warn(`跳过（不存在）：${file}`); continue; }
  const raw = readFileSync(file, 'utf8');
  // 原样保留换行符：VMF 大概率是 CRLF，统一写 CRLF 会让非 CRLF 文件凭空变大
  const eol = raw.includes('\r\n') ? '\r\n' : '\n';
  const { lines, blocks } = splitTopBlocks(raw);
  let converted = 0, kept = 0;
  const skip = {};
  const bump = (k) => { skip[k] = (skip[k] || 0) + 1; };

  for (const [a, b] of blocks) {
    const block = lines.slice(a, b + 1).join('\n');
    const cls = (block.match(/"classname"\s+"([^"]+)"/) || [])[1];
    if (cls !== 'prop_dynamic') continue;
    const model = (block.match(/"model"\s+"([^"]+)"/) || [])[1] || '';
    if (!WHITELIST.includes(model)) { bump('model_not_whitelisted'); kept++; continue; }
    const forbidden = FORBID_KEYS.find((k) => new RegExp(`"${k}"\\s+"`).test(block));
    if (forbidden) { bump(`has_${forbidden}`); kept++; continue; }

    for (let i = a; i <= b; i++) {
      if (/"classname"\s*"prop_dynamic"/.test(lines[i])) {
        lines[i] = lines[i].replace('"prop_dynamic"', '"prop_static"');
      } else if (/"solid"\s*"1"/.test(lines[i])) {
        // prop_static 没有 solid 键，留着会被 vbsp 当未知键，删掉更干净
        lines[i] = '';
      }
    }
    converted++;
  }
  summary.push({ file, converted, kept, skip });

  if (apply && converted > 0) {
    copyFileSync(file, file + '.bak');
    writeFileSync(file, lines.join(eol), 'utf8');
    console.log(`${file}: 转换 ${converted} 个 prop_dynamic→prop_static（已写 .bak）`);
  } else {
    console.log(`${file}: 可转换 ${converted} 个，保留 ${kept} 个；跳过原因 ${JSON.stringify(skip)}`);
  }
}
if (reportPath) writeFileSync(reportPath, JSON.stringify({ when: new Date().toISOString(), apply, files: summary }, null, 2), 'utf8');
