// 把一张 VMF 里用到的 L4D2 材质（VMT + 它引用的贴图）从 pak01_dir.vpk 里抽出来，做成"离线相机内容包"。
//
// 为什么需要：HammeRR 的视口不直接挂 L4D2 的 pak01 VPK，官方材质全在包里，
// 于是它只能渲染成品红/黑棋盘格（missing material）。把用到的几个材质变成散装文件放进
// 一个自带 gameinfo.txt 的内容目录，视口就能显示真实贴图，从而当"不启动游戏的离线相机"用。
//
// 用法：node tool/hammerr_extract_mats.mjs <in.vmf> <outContentDir> [--vpk <pak01_dir.vpk>]
// 输出：<outContentDir>/materials/**.vmt|vtf，以及 <outContentDir>/gameinfo.txt（从游戏目录复制）

import { readFileSync, writeFileSync, mkdirSync, copyFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { extractFile, listVpk } from './lib/vpk.mjs';

const gameDir = 'D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2\\left4dead2';
const args = process.argv.slice(2);
const vmfPath = args[0];
const outDir = args[1];
const vpkFlagIdx = args.indexOf('--vpk');
const vpkPath = vpkFlagIdx >= 0 ? args[vpkFlagIdx + 1] : join(gameDir, 'pak01_dir.vpk');

if (!vmfPath || !outDir) {
  console.error('用法：node tool/hammerr_extract_mats.mjs <in.vmf> <outContentDir> [--vpk <pak01_dir.vpk>]');
  process.exit(2);
}

const vmf = readFileSync(vmfPath, 'utf8');
const mats = [...new Set([...vmf.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1].toLowerCase()))]
  // 跳过工具材质：它们在 tools 包里，编辑器自己有兜底
  .filter((m) => !/^\d+$/.test(m));

console.log(`VMF 引用材质 ${mats.length} 个（已去掉 tools/）`);

const { files } = listVpk(vpkPath);
const fileMap = new Map(files.map((f) => [f.toLowerCase(), f]));

mkdirSync(join(outDir, 'materials'), { recursive: true });

let okVmt = 0, okVtf = 0, miss = [];

function dump(vpkRel, destRel) {
  const real = fileMap.get(vpkRel.toLowerCase());
  if (!real) return false;
  const res = extractFile(vpkPath, real);
  if (!res) return false;
  const dest = join(outDir, destRel);
  mkdirSync(dirname(dest), { recursive: true });
  writeFileSync(dest, res.data);
  return true;
}

// 收集每个 VMT 依赖的贴图键
const texKeys = ['$basetexture', '$basetexture2', '$bumpmap', '$normalmap', '$detail', '$detail2',
  '$ssbump', '$phongexponenttexture', '$envmapmask', '$blendmodulatetexture', '$surfaceprop', '$hdrbasetexture', '$hdrcompressedtexture'];

for (const m of mats) {
  const vmtRel = `materials/${m}.vmt`;
  const real = fileMap.get(vmtRel.toLowerCase());
  if (!real) { miss.push(vmtRel); continue; }
  const res = extractFile(vpkPath, real);
  if (!res) { miss.push(vmtRel); continue; }
  mkdirSync(dirname(join(outDir, vmtRel)), { recursive: true });
  writeFileSync(join(outDir, vmtRel), res.data);
  okVmt++;

  // 解析 VMT 文本，抽出贴图路径。注意 VMT 的键不加引号是常态：
  //   $baseTexture "concrete/concrete_floor_01"
  // 也有加引号的写法："$basetexture" "..."，所以这里两种都认。
  const txt = res.data.toString('latin1');
  const deps = new Set();
  for (const key of texKeys) {
    if (key === '$surfaceprop') continue;
    const re = new RegExp(`"?'?\\${key}"?'?\\s+"([^"]+)"`, 'gi');
    for (const mm of txt.matchAll(re)) {
      let t = mm[1].trim().toLowerCase().replace(/^materials\//, '').replace(/\\/g, '/');
      if (!t || t.startsWith('#')) continue;
      deps.add(t.endsWith('.vtf') ? t : t + '.vtf');
    }
  }
  for (const t of deps) {
    const rel = `materials/${t}`;
    if (dump(rel, rel)) okVtf++;
    else miss.push(rel);
  }
}

// 附带 gameinfo.txt，让 HammeRR 从这个目录解析内容
const gi = join(gameDir, 'gameinfo.txt');
if (existsSync(gi)) copyFileSync(gi, join(outDir, 'gameinfo.txt'));

console.log(`抽出 VMT ${okVmt}/${mats.length}，贴图 ${okVtf} 张，缺失 ${miss.length} 个`);
if (miss.length) console.log('缺失示例：' + miss.slice(0, 6).join(', '));
console.log(`内容目录：${outDir}`);


