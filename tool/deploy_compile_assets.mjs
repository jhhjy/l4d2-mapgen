#!/usr/bin/env node
// =====================================================================
// deploy_compile_assets.mjs —— 编译前把本轮 VMF/.assets 需要的自制资产部署到目标 GameDir
// =====================================================================
// 【R643】背景：干净 GameDir（只有官方 VPK + 编译器 bin + 根配置）里没有仓库的
// 自制材质/模型/脚本。vbsp 在缺自制材质时会静默缩减材质表/texinfo，导致控制台
// `-Compile` 产出与正式终版口径不一致。本脚本在每次编译前执行：
// 【R644】该部署器已覆盖六类地图：island/wheat/highrise/metro 与 maze/bridge
// 的首次编译都经 build_type_campaign.ps1 的 Invoke-StageCompileCached 先调用本脚本。
//   1) 复制本轮产出 <map>.assets 全部文件到 <GameDir>\left4dead2（地图私有资产优先）；
//   2) 解析终版 VMF 的 material / model / vscripts / skyname 引用，从仓库
//      materials/models/scripts 或 .assets 定位自制资产及其 VTF 依赖闭包；
//   3) 逐个复制到目标 left4dead2，并做 SHA256 复核与“缺失=0”校验；
//   4) 输出机器可读 manifest 供构建报告与验收统计引用。
// 【R649】新增可选 `--stage-dir`：同一份 VMF/.assets/仓库闭包解析逻辑可直接把
// 三关打包所需的全部自制素材复制进 `-Package` 的 staging 目录，避免旧流程只拷
// `.assets` 并依赖仓库中不存在的 `maps/_pack_island`。该模式只写显式 staging，
// 不读写真实游戏，也不改变默认编译前部署到 `<GameDir>\left4dead2` 的行为。
//
// 安全边界：只允许写入传入的 <GameDir>\left4dead2（或显式 `--stage-dir`）目录，
// 拒绝 .. 与绝对路径；是否允许写默认真实游戏由 build_type_campaign.ps1 的开关与
// 目标判断控制。所有代码注释使用中文；只读仓库，不改仓库源文件。
// =====================================================================

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

// ------------------------------ 命令行参数 ---------------------------------
function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const key = a.slice(2);
    const val = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : 'true';
    out[key] = val;
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const required = ['vmf', 'assets', 'repo', 'l4d2', 'manifest'];
for (const k of required) {
  if (!args[k]) {
    console.error(`[资产部署] 缺少参数 --${k}`);
    process.exit(2);
  }
}

const vmfPath = path.resolve(args.vmf);
const assetsDir = path.resolve(args.assets);
const repoRoot = path.resolve(args.repo);
const l4d2Root = path.resolve(args.l4d2);
const manifestPath = path.resolve(args.manifest);
// 【R649】可选打包 staging 模式：传入 --stage-dir 时全部闭包文件复制到该目录，
// 供 build_type_campaign.ps1 的 -Package 生成 VPK；未传入时保持原有编译前部署路径。
const stageDir = args['stage-dir'] ? path.resolve(args['stage-dir']) : null;
const targetRoot = stageDir || l4d2Root;

// 目标目录必须是 ...\left4dead2，防止路径误传造成越界写入。
if (path.basename(l4d2Root).toLowerCase() !== 'left4dead2') {
  console.error(`[资产部署] 目标目录最后一段必须为 left4dead2：${l4d2Root}`);
  process.exit(2);
}
if (!fs.existsSync(vmfPath) || !fs.statSync(vmfPath).isFile()) {
  console.error(`[资产部署] 找不到终版 VMF：${vmfPath}`);
  process.exit(2);
}
if (!fs.existsSync(l4d2Root) || !fs.statSync(l4d2Root).isDirectory()) {
  console.error(`[资产部署] 找不到目标 left4dead2 目录：${l4d2Root}`);
  process.exit(2);
}
if (stageDir && (!fs.existsSync(stageDir) || !fs.statSync(stageDir).isDirectory())) {
  console.error(`[资产部署] 找不到打包 staging 目录：${stageDir}`);
  process.exit(2);
}

// ------------------------------ 基础工具 -----------------------------------
// 统一转成小写斜杠相对路径；拒绝绝对路径与 .. 穿越。
function cleanRel(p) {
  const s = String(p || '').replace(/\\/g, '/').replace(/^\/+/, '');
  if (!s || s.includes('..') || /^[a-zA-Z]:/.test(s)) {
    throw new Error(`非法相对路径：${p}`);
  }
  return s;
}

function cleanRelLower(p) {
  return cleanRel(p).toLowerCase();
}

// 计算文件 SHA256；同时用于复制前比较与复制后复核。
function sha256File(file) {
  const h = crypto.createHash('sha256');
  h.update(fs.readFileSync(file));
  return h.digest('hex');
}

// 递归枚举目录内文件，返回相对路径（斜杠）与绝对路径。
function walkFiles(root) {
  const result = [];
  if (!fs.existsSync(root)) return result;
  const stack = [root];
  while (stack.length) {
    const cur = stack.pop();
    for (const ent of fs.readdirSync(cur, { withFileTypes: true })) {
      const full = path.join(cur, ent.name);
      if (ent.isDirectory()) stack.push(full);
      else if (ent.isFile()) result.push({ rel: path.relative(root, full).replace(/\\/g, '/'), full });
    }
  }
  result.sort((a, b) => a.rel.localeCompare(b.rel));
  return result;
}

// 自制材质命名空间：coord2map/ 以及仓库/资产包中带 coord2map 前缀的派生材质。
function isCustomMaterialName(name) {
  const n = cleanRelLower(name);
  return n.startsWith('coord2map/') || n.startsWith('models/coord2map/') ||
    n.startsWith('models/props_foliage/coord2map_') || n.startsWith('decals/coord2map_');
}

// 自制模型命名空间：models/coord2map/ 或文件名带 coord2map_ 的派生模型。
function isCustomModelName(name) {
  const n = cleanRelLower(name);
  if (n.startsWith('models/coord2map/')) return true;
  const base = n.split('/').pop() || '';
  return base.includes('coord2map_');
}

function isCustomScriptName(name) {
  const n = cleanRelLower(name).replace(/\.nut$/i, '');
  const base = n.split('/').pop() || '';
  return base.startsWith('urban_') || base.startsWith('r88_') || base.includes('coord2map');
}

// 在 .assets 与仓库之间按固定优先级查找单个文件；返回来源信息或 null。
function resolveAssetFile(rel, category) {
  const r = cleanRel(rel);
  const candidates = [
    { source: 'assets', abs: path.join(assetsDir, ...r.split('/')) },
    { source: 'repo', abs: path.join(repoRoot, ...r.split('/')) },
  ];
  for (const c of candidates) {
    if (fs.existsSync(c.abs) && fs.statSync(c.abs).isFile()) {
      return { rel: r, abs: c.abs, source: c.source, category };
    }
  }
  return null;
}

// ------------------------------ 读取 VMF 引用 -------------------------------
const vmfText = fs.readFileSync(vmfPath, 'utf8');

const uniq = (arr) => [...new Set(arr)];
const materialRefs = uniq([...vmfText.matchAll(/"material"\s+"([^"]+)"/gi)].map((m) => cleanRelLower(m[1])));
const modelRefs = uniq([...vmfText.matchAll(/"model"\s+"([^"]+)"/gi)].map((m) => cleanRelLower(m[1])));
const skyRefs = uniq([...vmfText.matchAll(/"skyname"\s+"([^"]+)"/gi)].map((m) => cleanRelLower(m[1])));

// vscripts 引用：既抓 `"vscripts" "urban_random"`，也抓直接写在字符串里的 scripts/vscripts/xxx.nut。
const scriptNameRefs = uniq([...vmfText.matchAll(/"vscripts"\s+"([^"]+)"/gi)].map((m) => {
  const raw = m[1].trim().replace(/\\/g, '/').replace(/\.nut$/i, '');
  return raw.toLowerCase();
}));
const scriptPathRefs = uniq([...vmfText.matchAll(/scripts\/vscripts\/[a-z0-9_./-]+\.nut/gi)].map((m) => m[0].toLowerCase()));

// 统计与计划集合：key 为小写相对路径，assets 覆盖 repo。
const plan = new Map();
const repoPlan = new Map();
const assetsPlan = new Map();
const missing = {
  custom_materials: [],
  custom_textures: [],
  custom_models: [],
  custom_scripts: [],
  custom_skybox: [],
};
const resolved = {
  vmt: [],
  vtf: [],
  models: [],
  scripts: [],
  skybox: [],
};

function putPlan(target, item) {
  const key = cleanRelLower(item.rel);
  if (!target.has(key)) target.set(key, item);
}

// ------------------------------ 第一步：收集 .assets 全部文件 --------------
const assetsFiles = walkFiles(assetsDir);
for (const f of assetsFiles) {
  const rel = cleanRel(f.rel);
  const top = rel.split('/')[0].toLowerCase();
  const category = top === 'materials' ? 'materials' : top === 'models' ? 'models' : top === 'scripts' ? 'scripts' : 'other';
  putPlan(assetsPlan, { rel, abs: f.full, source: 'assets', category });
}

// ------------------------------ 第二步：解析自制材质与 VTF 闭包 -----------
// 从 VMT 中提取贴图依赖：覆盖常见贴图键，并兼容含 "/" 的贴图路径值。
const TEXTURE_KEYS = new Set([
  '$basetexture', '$basetexture2', '$bumpmap', '$bumpmap2', '$envmapmask',
  '$detail', '$detailtexture', '$selfillummask', '$hdrcompressedtexture',
  '$hdrcompressedtexture2', '$blendmodulatetexture', '$normalmap',
  '$parallaxmap', '$refracttexture', '$lightwarptexture',
]);

function parseVmtDeps(vmtText) {
  const deps = new Set();
  const re = /"([^"]+)"\s+"([^"]*)"/g;
  let m;
  while ((m = re.exec(vmtText)) !== null) {
    const key = m[1].trim().toLowerCase();
    const rawVal = m[2].trim();
    if (!rawVal) continue;
    // 排除颜色数组、纯数字、变换/颜色类参数与无斜杠的非贴图键。
    if (rawVal.startsWith('[') || /^[-+0-9.\s]+$/.test(rawVal)) continue;
    if (/transform|tint|color|exponent|scale|origin|orientation|surfaceprop/.test(key)) continue;
    if (!TEXTURE_KEYS.has(key) && !(key.startsWith('$') && rawVal.includes('/'))) continue;
    if (rawVal === 'env_cubemap' || /\s/.test(rawVal)) continue;
    let v = rawVal.replace(/\\/g, '/').toLowerCase();
    v = v.replace(/^materials\//, '').replace(/\.vtf$/, '');
    if (!v || v.includes('..') || !/^[a-z0-9_./-]+$/.test(v)) continue;
    deps.add(v);
  }
  return [...deps];
}

for (const mat of materialRefs) {
  const vmtRel = `materials/${mat}.vmt`;
  const vmtSrc = resolveAssetFile(vmtRel, 'materials');
  if (!vmtSrc) {
    // 仓库/资产包都没有的 coord2map 命名空间材质视为缺件；其它命名空间按官方 VPK 处理。
    if (isCustomMaterialName(mat)) missing.custom_materials.push(`${mat}（缺 ${vmtRel}）`);
    continue;
  }
  putPlan(repoPlan, vmtSrc);
  resolved.vmt.push({ material: mat, rel: vmtSrc.rel, source: vmtSrc.source });
  const vmtText = fs.readFileSync(vmtSrc.abs, 'utf8');
  for (const tex of parseVmtDeps(vmtText)) {
    const vtfRel = `materials/${tex}.vtf`;
    const vtfSrc = resolveAssetFile(vtfRel, 'materials');
    if (vtfSrc) {
      putPlan(repoPlan, vtfSrc);
      resolved.vtf.push({ texture: tex, rel: vtfSrc.rel, source: vtfSrc.source, from: mat });
    } else if (isCustomMaterialName(tex) || tex.startsWith('models/props_foliage/coord2map_') || tex.startsWith('decals/coord2map_')) {
      missing.custom_textures.push(`${tex}（由 ${vmtSrc.rel} 引用，缺 ${vtfRel}）`);
    }
  }
}

// ------------------------------ 第三步：解析自制模型四件套 ----------------
for (const model of modelRefs) {
  const mdlRel = cleanRel(model);
  if (!mdlRel.toLowerCase().endsWith('.mdl')) continue;
  const mdlSrc = resolveAssetFile(mdlRel, 'models');
  if (!mdlSrc) {
    if (isCustomModelName(mdlRel)) missing.custom_models.push(`${mdlRel}（找不到模型文件）`);
    continue;
  }
  // 以 .mdl 所在目录与文件名为基准，复制同名 .mdl/.vvd/.dx90.vtx/.phy 等全部组件。
  const dirRel = path.posix.dirname(mdlRel);
  const stem = path.posix.basename(mdlRel).replace(/\.mdl$/i, '');
  const srcRoot = mdlSrc.source === 'assets' ? assetsDir : repoRoot;
  const srcDirAbs = path.join(srcRoot, ...dirRel.split('/'));
  const siblings = [];
  for (const name of fs.readdirSync(srcDirAbs)) {
    if (name.toLowerCase().startsWith(stem.toLowerCase() + '.')) siblings.push(name);
  }
  siblings.sort();
  const present = new Set(siblings.map((s) => s.toLowerCase()));
  for (const reqExt of ['.mdl', '.vvd', '.dx90.vtx']) {
    if (!present.has((stem + reqExt).toLowerCase())) {
      missing.custom_models.push(`${dirRel}/${stem}${reqExt}（模型组件缺失）`);
    }
  }
  for (const name of siblings) {
    const rel = cleanRel(`${dirRel}/${name}`);
    const abs = path.join(srcDirAbs, name);
    putPlan(repoPlan, { rel, abs, source: mdlSrc.source, category: 'models' });
  }
  resolved.models.push({ model: mdlRel, source: mdlSrc.source, files: siblings.length });
}

// ------------------------------ 第四步：解析自制脚本与天空盒 --------------
const scriptCandidates = new Set();
for (const n of scriptNameRefs) {
  // vscripts 值通常是脚本名（不带 scripts/vscripts 前缀），也兼容写全路径的情况。
  const rel = n.includes('/') ? n : `scripts/vscripts/${n}.nut`;
  scriptCandidates.add(rel.toLowerCase().endsWith('.nut') ? rel : `${rel}.nut`);
}
for (const p of scriptPathRefs) scriptCandidates.add(p);
for (const relRaw of scriptCandidates) {
  const rel = cleanRel(relRaw);
  const src = resolveAssetFile(rel, 'scripts');
  if (src) {
    putPlan(repoPlan, src);
    resolved.scripts.push({ script: rel, source: src.source });
  } else if (isCustomScriptName(rel)) {
    missing.custom_scripts.push(`${rel}（找不到脚本文件）`);
  }
}

// 天空盒：若 .assets/仓库里存在该 skyname 的自制天空盒包装 VMT，则要求 6 面齐全。
const skySuffixes = ['bk', 'dn', 'ft', 'lf', 'rt', 'up'];
for (const sky of skyRefs) {
  const anyHit = skySuffixes.some((suf) => {
    const rel = `materials/skybox/${sky}${suf}.vmt`;
    return fs.existsSync(path.join(assetsDir, ...rel.split('/'))) || fs.existsSync(path.join(repoRoot, ...rel.split('/')));
  });
  if (!anyHit) continue;
  for (const suf of skySuffixes) {
    const rel = `materials/skybox/${sky}${suf}.vmt`;
    const src = resolveAssetFile(rel, 'materials');
    if (!src) {
      missing.custom_skybox.push(`${rel}（自制天空盒面缺失）`);
    } else {
      putPlan(repoPlan, src);
      resolved.skybox.push({ sky, face: suf, source: src.source, rel: src.rel });
    }
  }
}

// 合并计划：仓库依赖先入，.assets 最后覆盖（地图私有版本优先）。
for (const [k, v] of repoPlan) plan.set(k, v);
for (const [k, v] of assetsPlan) plan.set(k, v);

// 统计缺失总数；有缺件立即失败，绝不进入半残编译。
let missingTotal = 0;
for (const arr of Object.values(missing)) missingTotal += arr.length;

// 【R649】记录 stage 模式遇到的同名异内容冲突（保留已有版本，不覆盖）。
const stageConflicts = [];

function writeManifest(ok, files, summary, error = '') {
  const doc = {
    // 编译前部署沿用 R644 口径；打包 staging 使用 R649 标识，便于验收脚本区分两种目标。
    round: stageDir ? 'R649' : 'R644',
    mode: stageDir ? 'package-stage' : 'compile-deploy',
    generated_at: new Date().toISOString(),
    ok,
    error,
    source: {
      vmf: vmfPath,
      assets_dir: assetsDir,
      repo_root: repoRoot,
      target_left4dead2: l4d2Root,
      package_stage_dir: stageDir || '',
      write_root: targetRoot,
    },
    summary,
    // 【R649】stage 模式同名异内容冲突：保留先入（首图）版本，不静默覆盖，交由构建器校验白名单。
    stage_conflicts: stageConflicts,
    files,
  };
  fs.mkdirSync(path.dirname(manifestPath), { recursive: true });
  fs.writeFileSync(manifestPath, JSON.stringify(doc, null, 2), 'utf8');
}

const baseSummary = {
  vmf_material_refs_total: materialRefs.length,
  vmf_custom_material_refs: resolved.vmt.length,
  vmf_model_refs_total: modelRefs.length,
  vmf_custom_model_refs: resolved.models.length,
  vmf_script_refs_total: scriptCandidates.size,
  vmf_custom_script_refs: resolved.scripts.length,
  vmf_skyname_refs: skyRefs,
  custom_vmt_files: resolved.vmt.length,
  custom_vtf_files: resolved.vtf.length,
  custom_model_refs: resolved.models.length,
  custom_model_files: [...plan.values()].filter((x) => x.category === 'models').length,
  custom_script_files: resolved.scripts.length,
  custom_skybox_files: resolved.skybox.length,
  assets_files_total: assetsFiles.length,
  files_planned: plan.size,
  missing_custom_total: missingTotal,
  missing,
};

if (missingTotal > 0) {
  const msg = `编译前自制资产缺件 ${missingTotal} 项`;
  console.error(`[资产部署] ${msg}`);
  for (const [k, arr] of Object.entries(missing)) {
    for (const it of arr.slice(0, 20)) console.error(`  - ${k}: ${it}`);
  }
  writeManifest(false, [], baseSummary, msg);
  process.exit(1);
}

// ------------------------------ 第五步：复制并逐文件复核 -------------------
const summary = {
  ...baseSummary,
  // 【R649】打包 staging 模式标记：编译部署为 false，三关 VPK 打包为 true。
  package_stage: Boolean(stageDir),
  files_copied: 0,
  files_unchanged: 0,
  // 【R649】stage 模式保留已有版本的同名异内容文件数（不计入复制/已存在）。
  files_conflict_kept: 0,
  files_verified: 0,
  bytes_total: 0,
  repo_files: 0,
  assets_files: 0,
  materials_files: 0,
  models_files: 0,
  scripts_files: 0,
};
const fileRows = [];

for (const item of [...plan.values()].sort((a, b) => a.rel.localeCompare(b.rel))) {
  const rel = cleanRel(item.rel);
  // 【R649】stageDir 存在时复制到打包 staging 根目录；否则仍复制到 GameDir\left4dead2。
  const dest = path.join(targetRoot, ...rel.split('/'));
  // 防御路径逃逸：解析后的目标必须严格位于当前写入根目录内。
  const relCheck = path.relative(targetRoot, dest);
  if (relCheck.startsWith('..') || path.isAbsolute(relCheck)) {
    console.error(`[资产部署] 拒绝越界写入：${dest}`);
    process.exit(1);
  }
  const srcHash = sha256File(item.abs);
  let action = 'copied';
  let unchanged = false;
  let conflictKept = false;
  let existingHash = '';
  if (fs.existsSync(dest) && fs.statSync(dest).isFile()) {
    existingHash = sha256File(dest);
    if (existingHash === srcHash) {
      unchanged = true;
      action = 'unchanged';
    } else if (stageDir) {
      // 【R649】打包 staging 同名文件来自不同关卡且内容不同：保留先入（首图）版本，
      // 不静默覆盖，并写入 stage_conflicts 交由构建器做差异白名单校验。
      conflictKept = true;
      action = 'conflict_kept_existing';
      stageConflicts.push({
        rel,
        kept_sha256: existingHash,
        incoming_sha256: srcHash,
        incoming_source: item.abs,
      });
    }
  }
  if (!unchanged && !conflictKept) {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(item.abs, dest);
  }
  const destHash = sha256File(dest);
  const expectedHash = conflictKept ? existingHash : srcHash;
  if (destHash !== expectedHash) {
    const msg = conflictKept ? `保留已有版本后校验失败：${rel}` : `复制后校验失败：${rel}`;
    console.error(`[资产部署] ${msg}`);
    writeManifest(false, fileRows, summary, msg);
    process.exit(1);
  }
  if (unchanged) summary.files_unchanged++;
  else if (conflictKept) summary.files_conflict_kept++;
  else summary.files_copied++;
  summary.files_verified++;
  summary.bytes_total += fs.statSync(item.abs).size;
  if (!conflictKept) {
    if (item.source === 'assets') summary.assets_files++;
    else summary.repo_files++;
    if (item.category === 'materials') summary.materials_files++;
    else if (item.category === 'models') summary.models_files++;
    else if (item.category === 'scripts') summary.scripts_files++;
  }
  const row = {
    rel,
    source: item.source,
    category: item.category,
    bytes: conflictKept ? fs.statSync(dest).size : fs.statSync(item.abs).size,
    sha256: conflictKept ? existingHash : srcHash,
    action,
  };
  // 【R649】冲突行同时保留来件哈希，验收时能同时核对 staging 现有内容与来件原文。
  if (conflictKept) row.incoming_sha256 = srcHash;
  fileRows.push(row);
}

writeManifest(true, fileRows, summary);

console.log(
  `[资产部署] ${path.basename(vmfPath)} -> ${targetRoot}${stageDir ? '（打包 staging）' : ''}  ` +
  `材质引用=${summary.vmf_custom_material_refs}（VMT ${summary.custom_vmt_files}/VTF ${summary.custom_vtf_files}） ` +
  `模型=${summary.vmf_custom_model_refs}（文件 ${summary.custom_model_files}） ` +
  `脚本=${summary.vmf_custom_script_refs}  资产包=${summary.assets_files_total}  ` +
  `计划=${summary.files_planned} 复制=${summary.files_copied} 已存在=${summary.files_unchanged} ` +
  `冲突保留=${summary.files_conflict_kept} 校验=${summary.files_verified} 缺失=${summary.missing_custom_total}  ` +
  `流量=${(summary.bytes_total / 1048576).toFixed(2)} MiB`
);