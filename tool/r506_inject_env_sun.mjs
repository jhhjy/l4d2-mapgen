#!/usr/bin/env node
// tool/r506_inject_env_sun.mjs —— 给缺 env_sun 的 VMF 补一个太阳光晕实体（P3/C2）
//
// 为什么需要：R506 P3 审计发现 15 张图里有 5 张没有 env_sun
// （maze c1/c2/c3、highrise c3、island c3），天空只有 light_environment 的方向光，
// 没有可见的太阳圆盘/光晕，天空看起来是「平的」。
//
// 做法：不动任何刷子几何，只在实体段末尾追加一个 env_sun：
//   - pitch 抄同图 light_environment 的 pitch（仰角一致，光晕才和光照方向对得上）
//   - angles 抄 light_environment 的 angles（没有就 0 0 0）
//   - origin 抄 light_environment 的 origin（env_sun 本身不吃 origin，但 Hammer 里好找）
//   - rendercolor 用暖白 255 214 166、size 16、overlaysize 48（和 island c1 现成的一致）
// 追加位置放在文件尾部的 cordons 段之前，保持 VMF 段序（entities 在 cordons 前）。
// id 统一交给 lib/vmf.mjs 的 normalizeVmfIds 重排，避免又造出重复 id。
//
// 用法：
//   node tool/r506_inject_env_sun.mjs --check <vmf...>     # 只报有没有 env_sun
//   node tool/r506_inject_env_sun.mjs --apply <vmf...>     # 缺就补，写 .bak
//   node tool/r506_inject_env_sun.mjs --apply --dry <vmf>  # 预演，不落盘

import { readFileSync, writeFileSync, copyFileSync, existsSync } from 'node:fs';
import { basename } from 'node:path';
import { normalizeVmfIds } from './lib/vmf.mjs';

const argv = process.argv.slice(2);
const apply = argv.includes('--apply');
const dryRun = argv.includes('--dry');
const check = argv.includes('--check');
const files = argv.filter((a) => !a.startsWith('--'));
if (!files.length) {
  console.error('用法：node tool/r506_inject_env_sun.mjs [--check|--apply] [--dry] <vmf...>');
  process.exit(2);
}

// 取 light_environment 的 pitch / angles / origin，作为 env_sun 的朝向依据
function readLightEnv(text) {
  const idx = text.indexOf('"classname" "light_environment"');
  if (idx < 0) return null;
  // 往前找到本条 entity 的开头，往后截一段（实体块通常几十行）
  const start = Math.max(0, text.lastIndexOf('entity', idx));
  const end = Math.min(text.length, idx + 1200);
  const seg = text.slice(start, end);
  const kv = (name, def = '') => {
    const m = seg.match(new RegExp(`"${name}"\\s+"([^"]*)"`));
    return m ? m[1] : def;
  };
  return { pitch: kv('pitch', '-30'), angles: kv('angles', '0 0 0'), origin: kv('origin', '0 0 0') };
}

let changed = 0;
let skipped = 0;
let warned = 0;
for (const file of files) {
  if (!existsSync(file)) { console.warn(`文件不存在：${file}`); warned++; continue; }
  const raw = readFileSync(file, 'utf8');
  const eol = raw.includes('\r\n') ? '\r\n' : '\n';
  if (raw.includes('"classname" "env_sun"')) {
    if (check) console.log(`${basename(file)}  已有 env_sun，跳过`);
    skipped++;
    continue;
  }
  if (check) { console.log(`${basename(file)}  缺 env_sun`); continue; }
  const le = readLightEnv(raw);
  if (!le) { console.warn(`${basename(file)}  找不到 light_environment，不敢瞎补`); warned++; continue; }

  // 拼实体块：制表符缩进与现有 VMF 保持一致；id 先写占位，随后统一归一
  const lines = [
    'entity',
    '{',
    '\t"id" "999999"',
    '\t"classname" "env_sun"',
    `\t"origin" "${le.origin}"`,
    '\t"angles" "' + le.angles + '"',
    `\t"pitch" "${le.pitch}"`,
    '\t"rendercolor" "255 214 166"',
    '\t"size" "16"',
    '\t"overlaysize" "48"',
    '\teditor',
    '\t{',
    '\t\t"color" "0 0 0"',
    '\t\t"visgroupshown" "1"',
    '\t\t"visgroupautoshown" "1"',
    '\t}',
    '}',
    '',
  ];
  const block = lines.join(eol);

  // 插到最后一个 cordons 段之前（没有就追加到文件尾）
  const cordonIdx = raw.lastIndexOf(`${eol}cordons${eol}`);
  let out;
  if (cordonIdx >= 0) out = raw.slice(0, cordonIdx + eol.length) + block + eol + raw.slice(cordonIdx + eol.length);
  else out = raw + block + eol;

  // 统一 id：新加的 999999 会被重排成最大值+1，原有重复 id 也一起修掉
  out = normalizeVmfIds(out);
  if (!dryRun) {
    copyFileSync(file, `${file}.bak-envsun`);
    writeFileSync(file, out, 'utf8');
  }
  console.log(`${basename(file)}  已补 env_sun（pitch=${le.pitch} angles=${le.angles}${dryRun ? '，预演未落盘' : ''}）`);
  changed++;
}
console.log(`汇总：补 ${changed} 张、跳过 ${skipped} 张、告警 ${warned} 张`);
