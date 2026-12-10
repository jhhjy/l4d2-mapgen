// ============================================================
// scan_artifacts.mjs —— 扫产物目录，生成 BSP/NAV 清单（R506 A3 的账本）
// ============================================================
// 为什么单独做扫描器：build_manifest.json 之前只在 build_all_15maps.ps1 里生成，
// 而实际编译经常是「单类直接调 build_type_campaign」跑的，账单就丢了。
// 这里按文件名 all15_<type>[_tag]_c<N>.{bsp,nav} 扫，不重新编译、不改产物。
//
// 用法：node tool/scan_artifacts.mjs --root D:\L4D2_Work\_r506\compile [--out reports\build_manifest.json]
// ============================================================

import { readdirSync, statSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, basename, dirname } from 'node:path';
import { readFileSync } from 'node:fs';

const argv = process.argv.slice(2);
const getArg = (name, def = '') => {
  const i = argv.indexOf(name);
  return i >= 0 ? argv[i + 1] : def;
};

const root = getArg('--root');
if (!root) {
  console.error('用法：node tool/scan_artifacts.mjs --root <产物目录> [--out <manifest.json>]');
  process.exit(2);
}
const outPath = getArg('--out', join(root, 'build_manifest.json'));

const sha = (p) => {
  const buf = readFileSync(p);
  return createHash('sha256').update(buf).digest('hex').toUpperCase();
};

// 【R506 A3 判据修订】几何哈希：只算结构 lump，排除光照/PVS/pakfile 的抖动。
// 与 tool/bsp_geometry_hash.mjs 保持同一套编号与 lump 表起始偏移（L4D2 v21 是 12，
// 不是 8；编号也因多插了 VISIBILITY 而整体后移），改一处必须改两处。
const STRUCT_LUMPS = [
  0, 1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19,
  27, 30, 31, 37, 39, 43, 44, 45, 46, 47,
];
const geomSha = (p) => {
  const buf = readFileSync(p);
  if (buf.toString('latin1', 0, 4) !== 'VBSP') return '';
  const h = createHash('sha256');
  for (const idx of STRUCT_LUMPS) {
    const e = 12 + idx * 16;
    if (e + 16 > buf.length) break;
    const off = buf.readUInt32LE(e), len = buf.readUInt32LE(e + 4);
    if (!off || !len || off + len > buf.length) { h.update(`${idx}:0\n`); continue; }
    h.update(`${idx}:${len}\n`);
    h.update(buf.subarray(off, off + len));
  }
  return h.digest('hex').toUpperCase();
};

const maps = [];
// 文件名拆两段：最后一段 `_c<N>` 是关卡号，前面整个是图名（可能带批次 tag）。
const re = /^(.*)_c(\d+)\.(bsp|nav)$/i;

const dirs = [root, ...readdirSync(root).map((d) => join(root, d)).filter((d) => {
  try { return statSync(d).isDirectory(); } catch { return false; }
})];

for (const dir of dirs) {
  let files = [];
  try { files = readdirSync(dir); } catch { continue; }
  const byMap = new Map();
  for (const f of files) {
    const m = f.match(re);
    if (!m) continue;
    const [, map, level, ext] = m;
    // 同一个图名会出现在 c1/c2/c3 三个文件里，键必须带关卡号，否则后写覆盖前写。
    const key = `${map}_c${level}`;
    if (!byMap.has(key)) byMap.set(key, { map: key, level: Number(level), type: '', bsp_bytes: 0, bsp_sha256: '', bsp_geometry_sha256: '', nav_bytes: 0, nav_sha256: '' });
    const e = byMap.get(key);
    const p = join(dir, f);
    if (ext.toLowerCase() === 'bsp') {
      e.bsp_bytes = statSync(p).size;
      e.bsp_sha256 = sha(p);
      e.bsp_geometry_sha256 = geomSha(p);
    } else {
      e.nav_bytes = statSync(p).size;
      e.nav_sha256 = sha(p);
    }
  }
  for (const [map, e] of byMap) {
    // all15_maze_c1 → type=maze；all15_maze_r506_c1 → type=maze（tag 丢进 name 里，不拆）
    const parts = map.split('_');
    e.type = parts[1] || '';
    maps.push(e);
  }
}

maps.sort((a, b) => (a.type + a.level.toString().padStart(2, '0')).localeCompare(b.type + b.level.toString().padStart(2, '0')));

const manifest = {
  schema: 1,
  batch: new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14),
  source_root: root,
  maps,
  generated_at: new Date().toISOString(),
};
mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath, JSON.stringify(manifest, null, 2), 'utf8');

console.log(`扫描 ${root}：${maps.length} 张图 → ${outPath}`);
for (const m of maps) {
  console.log(`  ${m.map}\tbsp=${m.bsp_bytes}\t${m.bsp_sha256.slice(0, 12)}\tgeom=${m.bsp_geometry_sha256.slice(0, 12)}\tnav=${m.nav_bytes}\t${m.nav_sha256.slice(0, 12)}`);
}
