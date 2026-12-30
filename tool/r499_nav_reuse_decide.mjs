// R499 · NAV 复用判定器
// 目的：判断「新编译出来的 BSP」能不能直接沿用旧 BSP 已经生成的 .nav，从而完全跳过引擎。
//
// 依据（全部来自本地泄露源码 game\server\nav_generate.cpp，非推测）：
//   1) 生成阶段所有采样 trace 用的都是 MASK_ZOMBIESOLID_BRUSHONLY
//      （第 116 / 194 / 209 / 235 / 252 / 329 / 346 / 532 / 539 / 556 / 623 / 1755 / 1768 / 4063 / 4127 / 4150 行）
//      BRUSHONLY 意味着只和 brush 碰撞，打不到模型 —— 所以 prop_static / prop_physics 对 NAV 无影响。
//   2) 生成阶段会主动查这些实体类：func_simpleladder / func_elevator / func_nav_blocker /
//      func_nav_connection_blocker / func_breakable / func_door / prop_door / prop_door_rotating，
//      以及任何 func_nav_* （见 nav_area.cpp:4708、nav_generate.cpp:157/4851、nav_mesh.cpp:1340）。
//   3) 光照 / 可见性 / 内嵌 pak 与 NAV 无关：
//      LIGHTING(8)、LIGHTING_HDR(53)、PAKFILE(40)、XZIP_PAKFILE(57)、GAME_LUMP(35 静态道具) 一律忽略。
//
// BSP 头（本工程实测为 v21）：ident 'VBSP' + version，随后 64 个 16 字节 lump_t。
// L4D2 的 lump_t 字段顺序是 {version, fileofs, filelen, fourCC}
// （Valve 官方 BSP/Game-Specific 页有明确写法，与本机逐 lump 实测一致；不要按 SDK2013 v20 的顺序读）。
//
// 用法：
//   node tool/r499_nav_reuse_decide.mjs --before <旧BSP，其 .nav 可复用> --after <新BSP> --nav <旧.nav>
//   可选参数 --ignore-disp-nondet：当独立两次 VBSP 取证已证明 DISPINFO(26)/PHYSDISP(28) 是编译器
//   非确定性派生字段、且 DISP_VERTS(33)/FACES(7)/VERTEXES(3) 等实际几何 lump 仍逐字节一致时，
//   忽略 26/28 的内容差异（默认关闭，不改变历史判定口径）。
// 退出码：0 = 可复用（REUSE_NAV）；3 = 必须重跑 nav_generate（NEED_NAVGEN）；1 = 参数/文件错误
// 输出末行固定为 VERDICT=REUSE_NAV 或 VERDICT=NEED_NAVGEN，方便 PowerShell 侧解析。

import { readFileSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';

// ---------- 参数解析 ----------
const argv = process.argv.slice(2);
function arg(name, def = null) {
  const i = argv.indexOf('--' + name);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : def;
}
const beforePath = arg('before');
const afterPath = arg('after');
const navPath = arg('nav');
// 是否启用位移派生 lump 非确定性豁免（仅当调用方持有同 VMF 两次 VBSP 证据时开启）
const ignoreDispNondet = argv.includes('--ignore-disp-nondet');

if (!beforePath || !afterPath) {
  console.error('用法：node tool/r499_nav_reuse_decide.mjs --before <旧BSP> --after <新BSP> [--nav <旧.nav>]');
  process.exit(1);
}

// ---------- 常量 ----------
const HEADER_LUMPS = 64;
const LUMP_SIZE = 16;

// 【判定口径：白名单，而不是黑名单】
// NAV 生成只用 BRUSHONLY 的 hull/line 去探"哪里能站人"，读的是实体 brush 的形状与表面。
// 因此这里只比对「几何类 lump」；光照、可见性、材质名表、内嵌 pak、静态道具一律不看。
// 为什么不用黑名单：R499 实测发现「只改 light_environment 亮度」也会牵动
//   lump 15 WORLDLIGHTS / 51 / 52 / 54 / 55 / 56（长度甚至 +1092 B），
//   若用黑名单会误判成「几何变了」，逼着白跑一轮引擎。
const GEOM_LUMPS = new Set([
  1,  // PLANES
  3,  // VERTEXES
  5,  // NODES
  6,  // TEXINFO（含 surface flags / lightmap 参数）
  7,  // FACES
  9,  // CLIPNODES
  // 10 LEAFS 有意排除：R505 实测（同一 VMF 加一个 env_fog_controller）
  //   只跑 vbsp：LEAFS 147360 B 逐字节相同；
  //   跑完 vvis -fast + vrad -fast -both：LEAFS 长度不变但 4605 字节不同（每 32 B 一个 leaf，改在偏移 7）。
  //   说明 L4D2 v21 的 LEAFS 里混了光照/可见性侧的数据，它不是纯几何。
  //   真正的几何改动会掀动 NODES/FACES/BRUSHES/EDGES 等，覆盖得到，不会漏判。
  12, // EDGES
  13, // SURFEDGES
  14, // MODELS（brush 实体模型）
  16, // LEAFFACES
  17, // LEAFBRUSHES
  18, // BRUSHES
  19, // BRUSHSIDES
  20, // AREAS
  21, // AREAPORTALS
  26, // DISPINFO
  27, // ORIGINALFACES
  28, // PHYSDISP
  // 29 PHYSCOLLIDE 有意排除：R499 实测 r496→r497 只改 light_environment 数值，
  //   该 lump 内容却变了（9cf0d161→af42393c，长度不变），说明它带非几何噪声。
  //   真几何改动会同时掀动 BRUSHSIDES/FACES/EDGES 等，覆盖得到，不会漏判。
  30, // VERTNORMALS
  31, // VERTNORMALINDICES
  33, // DISP_VERTS
]);
// 注：lump 0 ENTITIES 不整段比，改用「只比 NAV 相关实体」的策略（见下）；
//     lump 2 TEXDATA 只是材质名索引，不参与几何形状。
// 生成阶段真正会读取的实体类。
// 用正则而不是精确白名单：L4D2 里同一语义有多种派生类名，
// 例如安全屋门是 prop_door_rotating_checkpoint（本项目 15 图实测确实用到），
// 精确白名单会漏掉它 —— R499 首轮跑出「0 个相关实体」就是被这个漏报骗的。
const NAV_ENTITY_MATCHERS = [
  /^func_simpleladder$/,   // 梯子
  /^func_ladder$/,          // 梯子基类
  /^func_elevator$/,        // 电梯
  /^func_breakable(_surf)?$/, // 可破坏物（会改变 area 阻挡）
  /^func_door(_rotating)?$/,  // 门（brush 实体）
  /^prop_door(_.*)?$/,        // 门（模型实体，含 _rotating / _rotating_checkpoint 等派生）
  /^func_nav_/,               // func_nav_blocker / func_nav_connection_blocker / func_nav_attribute_region …
];

// 判断某个 classname 是否属于「会影响 NAV」的那一类
function isNavEntity(cls) {
  return NAV_ENTITY_MATCHERS.some((re) => re.test(cls));
}

// ---------- 读 BSP 头 ----------
function readBsp(p) {
  const buf = readFileSync(p);
  const ident = buf.toString('ascii', 0, 4);
  if (ident !== 'VBSP') throw new Error(`${p} 不是 BSP（ident=${ident}）`);
  const version = buf.readInt32LE(4);

  const lumps = [];
  for (let i = 0; i < HEADER_LUMPS; i++) {
    const off = 8 + i * LUMP_SIZE;
    // v21（L4D2）：version, fileofs, filelen, fourCC
    const lumpVersion = buf.readInt32LE(off + 0);
    const fileofs = buf.readInt32LE(off + 4);
    const filelen = buf.readInt32LE(off + 8);
    const fourCC = buf.toString('ascii', off + 12, off + 16);
    lumps.push({ i, lumpVersion, fileofs, filelen, fourCC });
  }
  return { path: p, buf, version, size: buf.length, lumps };
}

// 取某 lump 的内容；越界或空 lump 返回空 Buffer
function lumpData(bsp, idx) {
  const L = bsp.lumps[idx];
  if (!L.filelen || L.fileofs === 0) return Buffer.alloc(0);
  if (L.fileofs < 0 || L.fileofs + L.filelen > bsp.size) {
    throw new Error(`lump ${idx} 越过文件边界：ofs=${L.fileofs} len=${L.filelen} size=${bsp.size}`);
  }
  return bsp.buf.subarray(L.fileofs, L.fileofs + L.filelen);
}

const sha1 = (b) => createHash('sha1').update(b).digest('hex');

// ---------- 简易 KeyValues 解析（比上面逐字符更稳的版本，供实体段使用） ----------
// 上面那个扫描器只处理「对象型」块，实际 entities 文本形如：
//   {
//   "classname" "func_door"
//   "origin" "1 2 3"
//   }
// 所以这里用正则按块切，再解析块内的成对键值。
// 记录被判定为「与 NAV 相关」的 classname 数量，便于人工核对判定口径是否合理
const navClassHist = new Map();

function parseEntitiesKV(bsp) {
  navClassHist.clear(); // 每次解析前清空
  const buf = lumpData(bsp, 0);
  if (!buf.length) return new Map();
  const text = buf.toString('latin1');
  const out = new Map();
  // 逐个顶层 { ... } 块（实体块内部不会再嵌套）
  const blockRe = /\{([^{}]*)\}/g;
  let m;
  while ((m = blockRe.exec(text)) !== null) {
    const body = m[1];
    const kvRe = /"([^"]*)"\s+"([^"]*)"/g;
    const pairs = [];
    let kv;
    while ((kv = kvRe.exec(body)) !== null) pairs.push([kv[1], kv[2]]);
    if (!pairs.length) continue;
    const cls = (pairs.find(([k]) => k === 'classname') || [, ''])[1];
    const isNav = isNavEntity(cls);
    if (!isNav) continue;
    if (cls) navClassHist.set(cls, (navClassHist.get(cls) || 0) + 1);
    const drop = new Set(['hammerid']);
    const norm = pairs
      .filter(([k]) => !drop.has(k))
      .map(([k, v]) => `${k}=${v}`)
      .sort()
      .join('|');
    out.set(norm, (out.get(norm) || 0) + 1);
  }
  return out;
}

// ---------- NAV 头 ----------
function readNavHeader(p) {
  const buf = readFileSync(p);
  return {
    size: buf.length,
    magic: buf.readUInt32LE(0),
    version: buf.readUInt32LE(4),
    subVersion: buf.readUInt32LE(8),
    bspSize: buf.readInt32LE(12),
  };
}

// ---------- 主流程 ----------
const A = readBsp(beforePath); // 旧 BSP（已有可用 .nav）
const B = readBsp(afterPath);  // 新编译的 BSP

console.log(`旧 BSP：${path.basename(beforePath)}  ${A.size.toLocaleString()} B  v${A.version}`);
console.log(`新 BSP：${path.basename(afterPath)}  ${B.size.toLocaleString()} B  v${B.version}`);
console.log('');

if (A.version !== B.version) {
  console.log(`VERDICT=NEED_NAVGEN  BSP 版本不同（${A.version} vs ${B.version}），NAV 不可跨版本复用`);
  process.exit(3);
}

// 1) 逐 lump 比对（只比几何白名单）
let geomDiff = 0;
const diffList = [];
const ignoredDiff = [];
const ignoredDispNondet = [];
for (let i = 0; i < HEADER_LUMPS; i++) {
  const la = A.lumps[i];
  const lb = B.lumps[i];
  const changed =
    la.filelen !== lb.filelen ||
    (la.filelen > 0 && sha1(lumpData(A, i)) !== sha1(lumpData(B, i)));

  if (!GEOM_LUMPS.has(i)) {
    // 非几何 lump：只统计，不参与判定
    if (changed) ignoredDiff.push(i);
    continue;
  }
  // 位移派生 lump：仅在调用方显式开启豁免、且长度不变时忽略；真实位移高度由 lump 33 DISP_VERTS 兜底
  if (changed && ignoreDispNondet && (i === 26 || i === 28) && la.filelen === lb.filelen) {
    ignoredDispNondet.push(i);
    continue;
  }
  if (la.filelen !== lb.filelen) {
    geomDiff++;
    diffList.push(`lump ${i}：长度 ${la.filelen} → ${lb.filelen}`);
    continue;
  }
  if (la.filelen === 0) continue;
  const ha = sha1(lumpData(A, i));
  const hb = sha1(lumpData(B, i));
  if (ha !== hb) {
    geomDiff++;
    diffList.push(`lump ${i}：长度同 ${la.filelen} 但内容不同（${ha.slice(0, 8)} → ${hb.slice(0, 8)}）`);
  }
}

console.log(`【几何】白名单 ${GEOM_LUMPS.size} 个 lump 中，差异 ${geomDiff} 个`);
if (ignoredDiff.length) {
  console.log(`【已忽略】非几何 lump 有 ${ignoredDiff.length} 处变化：${ignoredDiff.join(', ')}`);
}
if (ignoredDispNondet.length) {
  console.log(`【位移派生豁免】按 --ignore-disp-nondet 忽略等长派生 lump：${ignoredDispNondet.join(', ')}（实际顶点仍由 lump 33 校验）`);
}
if (diffList.length) {
  for (const d of diffList.slice(0, 12)) console.log('   · ' + d);
  if (diffList.length > 12) console.log(`   · …… 另有 ${diffList.length - 12} 条`);
}
console.log('');

// 2) 比对与 NAV 相关的实体
const ea = parseEntitiesKV(A);
const eb = parseEntitiesKV(B);
let entDiff = 0;
const entOnlyA = [];
const entOnlyB = [];
for (const [k, n] of ea) {
  const m = eb.get(k) || 0;
  if (m !== n) {
    entDiff += Math.abs(n - m);
    if (n > m) entOnlyA.push(`${k}（旧 ${n} / 新 ${m}）`);
  }
}
for (const [k, n] of eb) {
  if (!ea.has(k)) {
    entDiff += n;
    entOnlyB.push(`${k}（新增 ${n}）`);
  }
}
const entTotalA = [...ea.values()].reduce((s, n) => s + n, 0);
const entTotalB = [...eb.values()].reduce((s, n) => s + n, 0);
console.log(`【NAV 相关实体】旧 ${entTotalA} 个 / 新 ${entTotalB} 个，差异 ${entDiff} 处`);
if (navClassHist.size) {
  console.log('   命中类别：' + [...navClassHist.entries()].map(([c, n]) => `${c}×${n}`).join('、'));
}
if (entOnlyA.length) for (const s of entOnlyA.slice(0, 6)) console.log('   · 消失：' + s);
if (entOnlyB.length) for (const s of entOnlyB.slice(0, 6)) console.log('   · 新增：' + s);
console.log('');

// 3) 判定
if (geomDiff > 0 || entDiff > 0) {
  const reason = geomDiff > 0 ? `几何/实体 lump 有 ${geomDiff} 处差异` : `NAV 相关实体有 ${entDiff} 处差异`;
  console.log(`结论：${reason} → 旧 NAV 不可复用`);
  console.log('VERDICT=NEED_NAVGEN');
  process.exit(3);
}

// 4) 可复用：检查 NAV 头 bspSize 是否要补
let patchNote = '无需改头';
if (navPath) {
  const h = readNavHeader(navPath);
  const magicOk = h.magic === 0xFEEDFACE;
  console.log(`【NAV 头】magic=0x${h.magic.toString(16).toUpperCase()} version=${h.version} sub=${h.subVersion} bspSize=${h.bspSize.toLocaleString()}`);
  if (!magicOk) {
    console.log('   ！magic 不对，可能不是 Source NAV 文件');
  }
  if (h.bspSize !== B.size) {
    patchNote = `需把 +12 的 bspSize 从 ${h.bspSize.toLocaleString()} 改为 ${B.size.toLocaleString()}（32 字节以内的就地改写，不必启引擎）`;
    console.log(`   → ${patchNote}`);
  } else {
    console.log('   → bspSize 已等于新 BSP 大小，头都不用改');
  }
} else {
  console.log('【NAV 头】未传 --nav，跳过校验');
}
console.log('');
console.log('结论：几何与 NAV 相关实体都没变 → 旧 NAV 可直接复用，跳过 nav_generate');
console.log('VERDICT=REUSE_NAV');
console.log(`PATCH_NOTE=${patchNote}`);
process.exit(0);
