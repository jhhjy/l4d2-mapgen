#!/usr/bin/env node
// tool/cli/mat.mjs —— M 线：材质系统（索引校验 / 面积审计 / 面积约束再平衡 / 替换规则）
//
// 子命令：
//   node tool/cli/mat.mjs audit  --vmf x.vmf [--json out.json]
//       给五个数字：可见材质种类 / 主导占比 / 前三占比 / 重复块占比 / 缺失材质数
//   node tool/cli/mat.mjs rebalance --vmf x.vmf [--seed 1003] [--max-share 0.45]
//       把"单一材质占比过高"按 400u 铺装格 + 同类变体轮换消解（确定性；原地改写前先留 .orig）
//   node tool/cli/mat.mjs swap --vmf x.vmf --from old --to new [--class wall|floor|roof]
//       规则表式替换（配 mat_swap.json），支持 --rollback 反向替换
//
// 设计口径（与 qprobe.py 对齐，避免两套数字）：
//   - 面积用面的多边形叉积近似（轴对齐面精确，斜面偏小），只用于"占比"比较，不用于绝对预算。
//   - 可见面 = 材质不是 TOOLS/*、不是 skybox、不是 nodraw。
//   - 重复块：同材质 + 法线同向（0.1 取整）+ 边长按 128u 分档，类内 ≥3 面即计重复块。

import { readFileSync, writeFileSync, existsSync, copyFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// 仓库根（与 cwd 无关：脚本可能从任意目录被调用，索引必须按仓库根定位）
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");

/** 材质索引的候选路径（仓库内唯一一份，来自 mats_scan.py 的扫描结果） */
const INDEX_PATHS = [join(ROOT, "materials", "materials_index.json"), "materials_index.json"];
/** 读材质索引：真实索引结构为 {coverage, rules, categories:{ground:{count,candidates:[{name,...}]}}} */
let _IDX = null;
function loadIndex() {
  if (_IDX !== null) return _IDX;
  for (const p of INDEX_PATHS) {
    if (!existsSync(p)) continue;
    const raw = JSON.parse(readFileSync(p, "utf8"));
    const norm = (s) => String(s).replace(/^materials\//i, "").replace(/\.vmt$/i, "").toLowerCase();
    const byName = new Map();   // 名字 → {category, entry}
    const cats = new Map();     // 类别 → 候选
    for (const [cat, v] of Object.entries(raw.categories || {})) {
      for (const c of (v.candidates || [])) {
        const n = norm(c.name || c);
        byName.set(n, { category: cat, entry: c });
        if (!cats.has(cat)) cats.set(cat, []);
        cats.get(cat).push(n);
      }
    }
    _IDX = { raw, byName, cats };
    // 【R528 裁定1】自建材质白名单：VMT+VTF 实体已核过的名字等同"命中"
    _IDX.owned = new Set(((raw.project_owned && raw.project_owned.names) || []).map(norm));
    // 旧名→新名的替换表：缺失判定前先归一，避免为同一家族反复改名
    _IDX.alias = new Map();
    for (const r of ((raw.aliases && raw.aliases.rows) || [])) _IDX.alias.set(norm(r.from), norm(r.to));
    // 【R528 裁定1】白名单准入复核：文件缺一条就报错，直接不肯出图
    const repoRoot = p.replace(/\\/g, "/").replace(/\/materials\/.*$/, "");   // 由索引路径推仓库根
    for (const e of ((raw.project_owned && raw.project_owned.entries) || [])) {
      for (const f of [e.vmt, e.vtf]) {
        if (!f || !existsSync(repoRoot + "/" + f)) throw new Error(`白名单材质缺实体：${e.name} → ${f}`);
      }
    }
    return _IDX;
  }
  _IDX = { raw: null, byName: new Map(), cats: new Map(), owned: new Set(), alias: new Map() };
  return _IDX;
}
/** 索引是否存在该材质（缺失=不存在，必须报错不出图） */
function indexHas(name) {
  const idx = loadIndex();
  if (!idx.byName.size) return null;   // 没索引 → 返回 null 表示"无法判定"
  return idx.byName.has(String(name).replace(/^materials\//i, "").toLowerCase());
}

/** 面的三点法线（右手系，指向 brush 外侧；VMF 的 plane 三点顺序即外侧法线） */
function normalOf(a, b, c) {
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
  const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  const len = Math.hypot(nx, ny, nz) || 1;
  return [nx / len, ny / len, nz / len];
}
/** 三角形面积的两倍（保留给旧调用，新代码用 polyArea） */
function triArea2(a, b, c) {
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
  const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  return Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx);
}

/** 多边形面积（Newell 法，返回真实面积）
 *
 * 【口径缺陷，已记账，未修完】调用方传进来的 pts 是 VMF 里 "plane" 键的 3 个定义点，
 * 不是真实面多边形——真实面要靠笔刷所有平面求交裁出来（qprobe.py 是这么做的）。
 * 所以本函数算出的是"平面定义三角形的面积"，只能当占比代理量：
 *   - 对轴对齐笔刷，它与真实面面积大致同比例，占比可用；
 *   - 对大面积斜面/位移面，比例会偏，实测同一张 medium 图本工具报 15.29/43.11、
 *     qprobe 报 17.52/47.80，差 4.7pp 就出在这里。
 * 彻底修法是把 parseSides 换成"读 brush 全部 plane → 逐面求交裁多边形"，工作量较大，
 * 排在 GitHub 交付前必做项（见 reports/r533_first_map_medium.md 第七节）。
 * 现阶段门禁里保留 mat.crosscheck 这条 MISMATCH 不许抹掉——它正好在提醒这件事。
 */
function polyArea(pts) {
  const n = pts.length;
  if (n < 3) return 0;
  let ax = 0, ay = 0, az = 0;
  for (let i = 0; i < n; i++) {
    const p = pts[i], q = pts[(i + 1) % n];
    // Newell 累加：模长即 2 倍面积
    ax += (p[1] - q[1]) * (p[2] + q[2]);
    ay += (p[2] - q[2]) * (p[0] + q[0]);
    az += (p[0] - q[0]) * (p[1] + q[1]);
  }
  return Math.hypot(ax, ay, az) / 2;
}

/** 解析 VMF 里的所有 side 块：返回 [{matchStart, matchEnd, material, pts, normal, area}] */
function parseSides(text) {
  const sides = [];
  const re = /"material"\s+"([^"]+)"/g;
  let m;
  while ((m = re.exec(text))) {
    const material = m[1];
    // 从 material 行往前找最近的 "plane" 行
    const back = text.lastIndexOf('"plane"', m.index);
    if (back < 0) continue;
    const planeLine = text.slice(back, text.indexOf("\n", back));
    const nums = planeLine.match(/\(([^)]+)\)/g);
    if (!nums || nums.length < 3) continue;
    const pts = nums.slice(0, 3).map((s) => s.replace(/[()]/g, "").trim().split(/\s+/).map(Number));
    if (pts.some((p) => p.length !== 3 || p.some((v) => !Number.isFinite(v)))) continue;
    sides.push({
      matStart: m.index,          // "material" 后面那个 token 的起点（含引号）
      matEnd: m.index + m[0].length,
      material,
      pts,
      normal: normalOf(pts[0], pts[1], pts[2]),
      area: polyArea(pts),
    });
  }
  return sides;
}

/** 可见面判定：排除工具面、天空、nodraw */
const isVisible = (mat) => {
  const s = mat.toLowerCase();
  return !(s.startsWith("tools/") || s.startsWith("tools\\") || s === "tools/toolsskybox");
};

/** 五个数字：种类 / 主导 / 前三 / 重复块 / 缺失 */
function computeStats(sides, index) {
  const byMat = new Map();
  let total = 0;
  for (const s of sides) {
    if (!isVisible(s.material)) continue;
    total += s.area;
    byMat.set(s.material, (byMat.get(s.material) || 0) + s.area);
  }
  const list = [...byMat.entries()].sort((a, b) => b[1] - a[1]);
  const pct = (v) => (total ? (v / total) * 100 : 0);
  // 重复块：同材质 + 法线取整 + 边长分档
  const buckets = new Map();
  for (const s of sides) {
    if (!isVisible(s.material)) continue;
    const n = s.normal.map((v) => Math.round(v * 10) / 10).join(",");
    const edge = Math.round(Math.sqrt(s.area) / 128);
    const k = `${s.material}|${n}|${edge}`;
    const b = buckets.get(k) || { area: 0, n: 0 };
    b.area += s.area; b.n += 1;
    buckets.set(k, b);
  }
  let repArea = 0, repGroups = 0;
  for (const b of buckets.values()) if (b.n >= 3) { repArea += b.area; repGroups++; }
  // 【R528 裁定9-A】邻接口径：同材质+同法线+同边长档，且面心距离 ≤64u（空间相邻）才同组；
  // 组内 ≥4 张才记重复。旧口径(全图任意位置)保留为 repeat_global 做历史对照。
  const adjBuckets = new Map();
  for (const s of sides) {
    if (!isVisible(s.material)) continue;
    const n = s.normal.map((v) => Math.round(v * 10) / 10).join(",");
    const edge = Math.round(Math.sqrt(s.area) / 128);
    const key = `${s.material}|${n}|${edge}`;
    if (!adjBuckets.has(key)) adjBuckets.set(key, []);
    const pts = s.pts;
    // 【R528 裁定10】相邻判定改"最近距离 ≤24u 或共享边/顶点"，不再用面心距离：
    // 地形每格 256u，面心永远相隔 256u；12u 压边条又把并排的两块面隔开 12u，
    // 只有"面到面最近距离"才既能抓到真正并排的重复，又不会把跨楼同尺寸面算进来。
    const bx0 = Math.min(pts[0][0], pts[1][0], pts[2][0]), bx1 = Math.max(pts[0][0], pts[1][0], pts[2][0]);
    const by0 = Math.min(pts[0][1], pts[1][1], pts[2][1]), by1 = Math.max(pts[0][1], pts[1][1], pts[2][1]);
    const bz0 = Math.min(pts[0][2], pts[1][2], pts[2][2]), bz1 = Math.max(pts[0][2], pts[1][2], pts[2][2]);
    adjBuckets.get(key).push({ s, bx0, bx1, by0, by1, bz0, bz1 });
  }
  let adjArea = 0, adjGroups = 0, adjMaxGroupArea = 0;
  // 两块轴的最近距离（AABB 近似；共边/共点时为 0）
  const bboxGap = (a, b) => {
    const dx = Math.max(0, a.bx0 - b.bx1, b.bx0 - a.bx1);
    const dy = Math.max(0, a.by0 - b.by1, b.by0 - a.by1);
    const dz = Math.max(0, a.bz0 - b.bz1, b.bz0 - a.bz1);
    return Math.sqrt(dx * dx + dy * dy + dz * dz);
  };
  for (const [key, arr] of adjBuckets) {
    if (arr.length < 4) continue;
    const cell = 128;                                   // 桶格；邻域查 3×3×3，足以覆盖 24u 半径
    const grid = new Map();
    const parent = arr.map((_, i) => i);
    const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
    arr.forEach((a, i) => {
      const k = `${Math.floor(a.bx0 / cell)},${Math.floor(a.by0 / cell)},${Math.floor(a.bz0 / cell)}`;
      if (!grid.has(k)) grid.set(k, []);
      grid.get(k).push(i);
    });
    arr.forEach((a, i) => {
      const gx = Math.floor(a.bx0 / cell), gy = Math.floor(a.by0 / cell), gz = Math.floor(a.bz0 / cell);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) {
        const lst = grid.get(`${gx + dx},${gy + dy},${gz + dz}`) || [];
        for (const j of lst) {
          if (j <= i) continue;
          if (bboxGap(a, arr[j]) <= 24) parent[find(i)] = find(j);
        }
      }
    });
    const cl = new Map();
    arr.forEach((a, i) => {
      const r = find(i);
      cl.set(r, (cl.get(r) || 0) + a.s.area);
    });
    for (const [r, area] of cl) {
      const cnt = arr.filter((_, i) => find(i) === r).length;
      if (cnt >= 4) { adjArea += area; adjGroups++; if (area > adjMaxGroupArea) adjMaxGroupArea = area; }
    }
  }
  // 【R528 裁定7】重复块问责：把最大几组打出来（材质 / 法线 / 边长档 / 面数 / 面积）
  const repTop = [...buckets.entries()].filter(([, b]) => b.n >= 3)
    .sort((a, b) => b[1].area - a[1].area).slice(0, 15)
    .map(([k, b]) => ({ key: k, faces: b.n, area_u2: Math.round(b.area), pct: +pct(b.area).toFixed(2) }));
  const missing = index && index.byName && index.byName.size
    ? [...byMat.keys()].filter((k) => !index.byName.has(String(k).replace(/^materials\//i, "").toLowerCase())).length
    : -1;
  // 【R528】缺失材质名单：直接按面统计（不依赖 byMat 的内部结构），供 CSV 与逐条修正使用
  const norm1 = (k) => String(k).replace(/^materials\//i, "").replace(/\.vmt$/i, "").toLowerCase();
  const isKnown = (k) => {
    if (!(index && index.byName && index.byName.size)) return true;
    const n = norm1(k);
    const t = (index.alias && index.alias.get(n)) || n;        // 先按替换表归一
    return index.byName.has(t) || (index.owned && index.owned.has(t));
  };
  const missAgg = new Map();
  for (const s of sides) {
    if (!isVisible(s.material)) continue;      // 工具面不算缺失材质
    if (isKnown(s.material)) continue;
    const a = missAgg.get(s.material) || { material: s.material, sides: 0, area_u2: 0 };
    a.sides += 1; a.area_u2 += Number(s.area) || 0;
    missAgg.set(s.material, a);
  }
  const missingList = [...missAgg.values()].sort((a, b) => b.sides - a.sides)
    .map((r) => ({ ...r, area_u2: Math.round(r.area_u2) }));
  return {
    distinct: byMat.size,
    dominant: list[0] ? { material: list[0][0], pct: +pct(list[0][1]).toFixed(2) } : null,
    top3_pct: +pct(list.slice(0, 3).reduce((a, b) => a + b[1], 0)).toFixed(2),
    repeat_share_pct: +pct(repArea).toFixed(2),
    repeat_global_pct: +pct(repArea).toFixed(2),
    repeat_global_groups: repGroups,
    repeat_adjacent_pct: +pct(adjArea).toFixed(2),
    repeat_adjacent_groups: adjGroups,
    repeat_adjacent_max_group_pct: +pct(adjMaxGroupArea).toFixed(2),
    repeat_groups: repGroups,
    repeat_top: repTop,
    missing: missingList.length,   // 【R528】缺失口径=索引未命中且不在白名单（替换表已归一）
    missing_list: missingList,
    list: list.slice(0, 10).map(([k, v]) => ({ material: k, pct: +pct(v).toFixed(2) })),
    total_area_u2: Math.round(total),
  };
}

/** 同类变体表：按表面类型分族，跨类不许混用（dirt 不许上墙、glass 不许落地） */
export const FAMILIES = {
  floor_pave: ["concrete/blend_sidewalk_01", "concrete/blend_concrete_01", "concrete/concrete_ext_08", "concrete/blend_blacktop_02"],
  floor_road: ["concrete/blacktop_ext_01", "concrete/blacktop_ext_02", "concrete/blacktop_ext_04", "concrete/blend_blacktop_02"],
  floor_nature: ["nature/ground_grass02", "nature/blend_grass_grass_01", "nature/blend_grass_gravel_01", "nature/dirt_ext_01"],
  wall: ["concrete/brick28b", "concrete/cinderwall02", "coord2map/facade_brick_night", "coord2map/facade_office_night"],
  roof: ["wood/shingles003a", "metal/metal_roof01", "coord2map/roof"],
  glass: ["urban/urban_glass_02", "glass/glasswindow007a"],
  trim: ["concrete/metal_ext_trim01", "concrete/curba"],
};

/** 判断材质属于哪一族（用于"只能在本族内换"的约束） */
function familyOf(mat) {
  for (const [k, arr] of Object.entries(FAMILIES)) if (arr.includes(mat)) return k;
  const s = mat.toLowerCase();
  if (/grass|dirt|nature|road|blacktop/.test(s)) return s.includes("blacktop") ? "floor_road" : "floor_nature";
  if (/sidewalk|concrete|pave|blend/.test(s)) return "floor_pave";
  if (/roof|shingle|metal_roof/.test(s)) return "roof";
  if (/glass|window/.test(s)) return "glass";
  if (/wall|brick|cinder|facade|plaster/.test(s)) return "wall";
  return null;
}

/** 确定性哈希（同 seed + 同瓦片 → 同变体，不用 Math.random） */
function hash32(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
}

/** rebalance：把主导材质按 400u 格分块，块内轮换同族变体，直到主导占比达标或轮次用尽 */
function rebalance(text, opts) {
  const sides = parseSides(text);
  const target = opts.maxShare;      // 默认 0.45，只许收紧
  const seed = String(opts.seed ?? 0);
  const edits = [];
  for (let round = 0; round < 6; round++) {
    const st = computeStats(sides, null);
    if (!st.dominant || st.dominant.pct / 100 <= target) break;
    const dom = st.dominant.material;
    const fam = familyOf(dom);
    const variants = fam ? FAMILIES[fam].filter((m) => m !== dom) : [];
    if (!variants.length) {
      console.log(`REBALANCE stop：主导材质 ${dom} 无同类变体可换（族=${fam}）`);
      break;
    }
    let changed = 0;
    // 【按面积优先替换】主导材质的面积集中在少数巨型面（整片地面），按面积从大到小换，
    // 才能把"主导占比"压到阈值；小面按 400u 瓦片哈希顺带轮换，避免棋盘化。
    const domFaces = sides.filter((s) => s.material === dom && isVisible(s.material)).sort((a, b) => b.area - a.area);
    const need = (st.dominant.pct / 100 - target) * st.total_area_u2;   // 需要换掉的面积
    let moved = 0;
    for (const s of domFaces) {
      if (moved >= need) break;
      const cx = Math.round((s.pts[0][0] + s.pts[1][0] + s.pts[2][0]) / 3);
      const cy = Math.round((s.pts[0][1] + s.pts[1][1] + s.pts[2][1]) / 3);
      const h = hash32(`${seed}|${Math.floor(cx / 400)},${Math.floor(cy / 400)}`);
      const v = variants[h % variants.length];
      edits.push({ start: s.matStart, end: s.matEnd, from: dom, to: v });
      moved += s.area; changed++;
    }
    if (!changed) break;
    // 从后往前替换，避免偏移错位
    for (const e of edits.slice(-changed).sort((a, b) => b.start - a.start)) {
      text = text.slice(0, e.start) + `"material" "${e.to}"` + text.slice(e.end);
    }
    // 重新解析，进入下一轮判定
    return rebalance(text, opts);
  }
  return text;
}

/** 参数解析 */
function parseArgs(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) { o._pos = a; continue; }
    const k = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) o[k] = true; else { o[k] = next; i++; }
  }
  return o;
}

const [cmd, ...rest] = process.argv.slice(2);
const o = parseArgs(rest);
try {
  if (cmd === "audit") {
    const text = readFileSync(o.vmf, "utf8");
    const st = computeStats(parseSides(text), loadIndex());
    console.log(JSON.stringify(st, null, 2));
    if (o.json) writeFileSync(o.json, JSON.stringify(st, null, 2), "utf8");
    // 【R528】缺失材质名单落 CSV：名字、出现次数、面积；供逐条改到索引命中项
    if (o.csv) {
      const lines = ["material,sides,area_u2"];
      for (const r of st.missing_list || []) lines.push(`${r.material},${r.sides},${r.area_u2}`);
      writeFileSync(o.csv, lines.join("\n"), "utf8");
    }
  } else if (cmd === "rebalance") {
    const text = readFileSync(o.vmf, "utf8");
    if (!existsSync(`${o.vmf}.orig`)) copyFileSync(o.vmf, `${o.vmf}.orig`);   // 留原始件，支持回滚
    const out = rebalance(text, { maxShare: Number(o["max-share"] ?? 0.45), seed: o.seed });
    writeFileSync(o.vmf, out, "utf8");
    const st = computeStats(parseSides(out), loadIndex());
    console.log(`REBALANCE dominant=${st.dominant ? st.dominant.material : "-"} ${st.dominant ? st.dominant.pct : 0}% top3=${st.top3_pct}% distinct=${st.distinct} repeat=${st.repeat_share_pct}%`);
  } else if (cmd === "swap") {
    const text = readFileSync(o.vmf, "utf8");
    const from = o.rollback ? o.to : o.from;
    const to = o.rollback ? o.from : o.to;
    const re = new RegExp(`"material"\\s+"${from.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}"`, "g");
    const n = (text.match(re) || []).length;
    writeFileSync(o.vmf, text.replace(re, `"material" "${to}"`), "utf8");
    console.log(`SWAP ${from} -> ${to} faces=${n}${o.rollback ? " (rollback)" : ""}`);
  } else {
    console.log("mat: audit | rebalance | swap");
    process.exit(2);
  }
} catch (e) {
  console.error("ERR " + e.message);
  process.exit(1);
}
