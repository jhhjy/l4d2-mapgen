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

/** 解析 VMF 的全部 solid（含嵌在 func_detail 等实体块里的），逐个面裁出真实多边形。
 *
 * 【R535 修完口径缺陷】旧实现把 "plane" 的三个定义点直接当三角形求面积：
 *   - 对轴对齐面，三点跨的是两条整边，勉强同比例；
 *   - 对斜楔面/位移面，三点往往只是面上的一个小三角，面积被系统性偏小 ——
 *     这就是 mat.mjs 15.29/43.11 与 qprobe 17.52/47.80 差 4.7pp 的来源。
 * 现在按用户裁定的路子真做：plane 上起大方框 → 对其它所有 plane 做半空间裁切 → 真实多边形 → Newell。
 * 朝向：VMF plane 的法线方向取决于三点顺序，不一定朝外；用实体内点（各 plane 点均值）判内侧，
 * 裁剪时统一用指向外侧的法线。
 * matStart/matEnd 仍按原文绝对偏移记录，rebalance / swap 靠它回写，不许丢。
 */
function parseSides(text) {
  const n = text.length;
  const out = [];
  const EPS = 1e-3;          // 共面判定容差（单位 u）；越小面积越准（128³ 盒单测误差 <0.01 u²）
  const BIG = 1 << 16;       // 起始方框半边长，远大于任何 brush

  // ---- 小工具 ----
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = (v) => { const l = Math.hypot(v[0], v[1], v[2]); return l ? [v[0] / l, v[1] / l, v[2] / l] : [0, 0, 0]; };
  // Newell：返回真实面积（非两倍）
  const newell = (pts) => {
    const m = pts.length;
    if (m < 3) return 0;
    let ax = 0, ay = 0, az = 0;
    for (let i = 0; i < m; i++) {
      const p = pts[i], q = pts[(i + 1) % m];
      ax += (p[1] - q[1]) * (p[2] + q[2]);
      ay += (p[2] - q[2]) * (p[0] + q[0]);
      az += (p[0] - q[0]) * (p[1] + q[1]);
    }
    return Math.hypot(ax, ay, az) / 2;
  };
  // 平面上的正交基：取与法线最不平行的轴做起点
  const basis = (nrm) => {
    const ax = Math.abs(nrm[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0];
    const u = norm(cross(nrm, ax));
    const v = norm(cross(nrm, u));
    return [u, v];
  };
  // 半空间裁切（保留 dot(x-p0, nOut) <= EPS 的部分，nOut 指向外侧）
  const clip = (poly, p0, nOut) => {
    const res = [];
    const m = poly.length;
    for (let i = 0; i < m; i++) {
      const a = poly[i], b = poly[(i + 1) % m];
      const da = dot(sub(a, p0), nOut) - EPS;
      const db = dot(sub(b, p0), nOut) - EPS;
      const ina = da <= 0, inb = db <= 0;
      if (ina) res.push(a);
      if (ina !== inb) {                       // 跨过平面 → 求交点
        const t = da / (da - db);
        res.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]);
      }
    }
    return res;
  };

  // ---- 找 solid 块：独立成 token 的 solid 后面跟一个花括号 ----
  const isTokenAt = (idx, tok) => {
    if (!text.startsWith(tok, idx)) return false;
    const before = idx === 0 ? 32 : text.charCodeAt(idx - 1);
    const after = idx + tok.length >= n ? 32 : text.charCodeAt(idx + tok.length);
    const ws = (c) => c === 32 || c === 9 || c === 10 || c === 13 || c === 123 || c === 125;
    return ws(before) && ws(after);
  };
  let solidNo = 0, fbCount = 0;
  for (let i = 0; i < n; i++) {
    if (text.charCodeAt(i) !== 115 /* s */) continue;              // 只从 's' 起判，省掉大量比较
    if (!isTokenAt(i, "solid")) continue;
    // 定位块起始 '{'
    let j = i + 5;
    while (j < n && text.charCodeAt(j) !== 123) j++;
    if (j >= n) break;
    // 花括号配对找块尾
    let depth = 0, k = j;
    for (; k < n; k++) {
      const c = text.charCodeAt(k);
      if (c === 123) depth++;
      else if (c === 125) { depth--; if (depth === 0) break; }
    }
    const blkStart = j + 1, blkEnd = k;                            // 块内容区间 [blkStart, blkEnd)
    solidNo++;

    // ---- 块内所有 side：先只收平面与材质 ----
    const sides = [];
    for (let p = blkStart; p < blkEnd; p++) {
      if (text.charCodeAt(p) !== 115) continue;
      if (!isTokenAt(p, "side")) continue;
      let q = p + 4;
      while (q < blkEnd && text.charCodeAt(q) !== 123) q++;
      if (q >= blkEnd) break;
      let d2 = 0, r = q;
      for (; r < blkEnd; r++) {
        const c = text.charCodeAt(r);
        if (c === 123) d2++;
        else if (c === 125) { d2--; if (d2 === 0) break; }
      }
      const body = text.slice(q + 1, r);
      const pm = body.match(/"plane"\s*"([^"]*)"/);
      const mm = body.match(/"material"\s+"([^"]+)"/);
      if (!pm || !mm) continue;
      const nums = pm[1].match(/\(([^)]+)\)/g) || [];
      if (nums.length < 3) continue;
      const pts = nums.slice(0, 3).map((s2) => s2.replace(/[()]/g, "").trim().split(/\s+/).map(Number));
      if (pts.some((v) => v.length !== 3 || v.some((x) => !Number.isFinite(x)))) continue;
      // 材质 token 在原文中的绝对偏移（rebalance / swap 回写用）
      const matOff = q + 1 + body.indexOf(mm[0]);
      sides.push({ pts, material: mm[1], matStart: matOff, matEnd: matOff + mm[0].length });
    }
    if (!sides.length) continue;

    // ---- 实体内点：所有 plane 定义点的均值（凸笔刷必然在内部）----
    let cx = 0, cy = 0, cz = 0;
    for (const s of sides) { cx += s.pts[0][0] + s.pts[1][0] + s.pts[2][0]; cy += s.pts[0][1] + s.pts[1][1] + s.pts[2][1]; cz += s.pts[0][2] + s.pts[1][2] + s.pts[2][2]; }
    const cnt = sides.length * 3;
    const inside = [cx / cnt, cy / cnt, cz / cnt];

    // ---- 每面求一次平面法线，并按实体内点统一成"指向外侧" ----
    const planes = sides.map((s) => {
      const p0 = s.pts[0];
      let nrm = norm(cross(sub(s.pts[1], s.pts[0]), sub(s.pts[2], s.pts[0])));
      if (nrm[0] === 0 && nrm[1] === 0 && nrm[2] === 0) return null;   // 三点共线：坏面
      // 内点在法线正侧 → 说明这个法线朝内，翻向
      if (dot(sub(inside, p0), nrm) > 0) nrm = [-nrm[0], -nrm[1], -nrm[2]];
      return { p0, n: nrm };
    });

    // ---- 逐面裁真实多边形 ----
    for (let si = 0; si < sides.length; si++) {
      const s = sides[si];
      const pl = planes[si];
      let poly = null;
      if (pl) {
        const [u, v] = basis(pl.n);
        const c = pl.p0;
        poly = [
          [c[0] - u[0] * BIG - v[0] * BIG, c[1] - u[1] * BIG - v[1] * BIG, c[2] - u[2] * BIG - v[2] * BIG],
          [c[0] + u[0] * BIG - v[0] * BIG, c[1] + u[1] * BIG - v[1] * BIG, c[2] + u[2] * BIG - v[2] * BIG],
          [c[0] + u[0] * BIG + v[0] * BIG, c[1] + u[1] * BIG + v[1] * BIG, c[2] + u[2] * BIG + v[2] * BIG],
          [c[0] - u[0] * BIG + v[0] * BIG, c[1] - u[1] * BIG + v[1] * BIG, c[2] - u[2] * BIG + v[2] * BIG],
        ];
        for (let pj = 0; pj < planes.length && poly.length >= 3; pj++) {
          if (pj === si) continue;
          const other = planes[pj];
          if (!other) continue;
          poly = clip(poly, other.p0, other.n);
        }
      }
      let area = poly && poly.length >= 3 ? newell(poly) : 0;
      // 退化兜底：三点平行四边形（旧口径），并计数，避免静默把面积算成 0
      if (!(area > 1e-6)) {
        const c2 = cross(sub(s.pts[1], s.pts[0]), sub(s.pts[2], s.pts[0]));
        area = Math.hypot(c2[0], c2[1], c2[2]);
        fbCount++;
        poly = s.pts.slice();
      }
      out.push({
        material: s.material,
        pts: poly,                                            // 真实多边形顶点（bbox / 面心都按它算）
        planePts: s.pts,                                      // 原始三点（留档）
        normal: pl ? pl.n : normalOf(s.pts[0], s.pts[1], s.pts[2]),
        area,
        matStart: s.matStart,
        matEnd: s.matEnd,
        solid: solidNo,
      });
    }
  }
  out.fallbackFaces = fbCount;
  out.solidCount = solidNo;
  return out;
}

/** 【R563 二十三次裁定】水面/海面不算"建造材质"：
 *  海岛图（--island）结构上就是"一小块陆地被大片海包住"，实测 island_c1 里
 *  coord2map/ocean_flat 独占 76.71% 可见面积，把 mat.dominant<=45% 这条判据永久压死。
 *  这条判据的本意是"别让整城都是同一块砖"，与海无关，所以水面只从"占比分母"里剔除，
 *  仍然算一种材质（不改变材质种类数），不影响重复块/缺失材质统计。 */
const isLiquid = (mat) => {
  const s = mat.toLowerCase();
  // 【R619-M8】自研海岛海面命名 coord2map/island_ocean 不含 ocean[_-] 前缀，补 (island[_-])?ocean 规则；
  // 与旧 coord2map/ocean_flat 同口径：海面不算建造材质，仅从占比分母剔除，仍计入材质种类。
  return s.startsWith("water/") || /(^|\/)(island[_-])?ocean([_-]|$)/.test(s) || /(^|\/)water[_-]/.test(s);
};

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
    if (isLiquid(s.material)) continue;   // 水面不参与占比（见 isLiquid 注释）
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
    // 【R535】pts 现在是真实多边形（可能 4~8 个顶点），bbox 必须遍历全部顶点，不能只取前三个。
    let bx0 = Infinity, bx1 = -Infinity, by0 = Infinity, by1 = -Infinity, bz0 = Infinity, bz1 = -Infinity;
    for (const p of pts) {
      if (p[0] < bx0) bx0 = p[0]; if (p[0] > bx1) bx1 = p[0];
      if (p[1] < by0) by0 = p[1]; if (p[1] > by1) by1 = p[1];
      if (p[2] < bz0) bz0 = p[2]; if (p[2] > bz1) bz1 = p[2];
    }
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

/** 把"面 → 三点"的解析式多面体拼成最小 VMF 文本（selftest 用；不含实体） */
function _vmfFromFaces(faces, mat = "TEST/S") {
  let s = 'versioninfo\n{\n\t"editorversion" "400"\n}\nworld\n{\n\t"classname" "worldspawn"\n\tsolid\n\t{\n\t\t"id" "10"\n';
  let id = 100;
  for (const f of faces) {
    s += `\t\tside\n\t\t{\n\t\t\t"id" "${id++}"\n`;
    s += `\t\t\t"plane" "(${f[0].join(" ")}) (${f[1].join(" ")}) (${f[2].join(" ")})"\n`;
    s += `\t\t\t"material" "${mat}"\n\t\t}\n`;
  }
  s += "\t}\n}\n";
  return s;
}

/** 自检：解析式面积必须与裁切结果逐位对上（面积口径的唯一硬证据，不依赖别的工具）
 *  用例 1 立方体 128³：6×16,384 = 98,304
 *  用例 2 三棱柱（横截面 200×100 直角三角形，沿 x 拉 400）：
 *        2 三角面 10,000×2 + 三张矩形 40×(200+100+223.607) = 40,944.27
 *  用例 3 楔形棱柱（横截面梯形：底 200、顶 100、高 100，沿 x 拉 400）：
 *        底 80,000 + 顶 40,000 + 斜面 400×141.421 + 两端梯形 15,000×2 = 206,568.53
 *  这三张覆盖了"三角面 / 斜四边面 / 轴对齐面"三类，旧口径（三点三角形、平行四边形）都会错。
 */
function selftest() {
  const V = (x, y, z) => [x, y, z];
  const cases = [];

  // 用例 1：立方体 128³（全轴对齐面，6×16,384）
  cases.push({
    name: "cube128", expect: 6 * 128 * 128,
    faces: [
      [V(-64, -64, -64), V(-64, 64, -64), V(64, 64, -64)],   // z- 底
      [V(-64, -64, 64), V(64, -64, 64), V(64, 64, 64)],      // z+ 顶
      [V(-64, -64, -64), V(64, -64, -64), V(64, -64, 64)],   // y-
      [V(-64, 64, -64), V(-64, 64, 64), V(64, 64, 64)],      // y+
      [V(-64, -64, -64), V(-64, -64, 64), V(-64, 64, 64)],   // x-
      [V(64, -64, -64), V(64, 64, -64), V(64, 64, 64)],      // x+
    ],
  });

  // 用例 2：三棱柱（横截面 (y,z)=(0,0)(200,0)(0,100)，沿 x 拉 400，5 个面）
  //   底 400×200 + 背 400×100 + 斜 400×223.607 + 两端三角 2×10,000
  {
    const tri = (200 * 100) / 2;
    cases.push({
      name: "triprism", expect: 400 * 200 + 400 * 100 + 400 * Math.hypot(200, 100) + tri * 2,
      faces: [
        [V(0, 0, 0), V(400, 200, 0), V(400, 0, 0)],          // 底 z=0
        [V(0, 0, 0), V(400, 0, 0), V(400, 0, 100)],          // 背 y=0
        [V(0, 200, 0), V(400, 200, 0), V(400, 0, 100)],      // 斜面
        [V(0, 0, 0), V(0, 200, 0), V(0, 0, 100)],            // x=0 端
        [V(400, 0, 0), V(400, 200, 0), V(400, 0, 100)],      // x=400 端
      ],
    });
  }

  // 用例 3：楔形棱柱（横截面梯形：底 200、顶 100、高 100，沿 x 拉 400，6 个面）
  //   底 400×200 + 顶 400×100 + 侧 y=0 400×100 + 斜 400×141.421 + 两端梯形 2×15,000
  {
    const endArea = ((200 + 100) / 2) * 100;
    cases.push({
      name: "wedge_trapezoid", expect: 400 * 200 + 400 * 100 + 400 * 100 + 400 * Math.hypot(100, 100) + endArea * 2,
      faces: [
        [V(0, 0, 0), V(400, 200, 0), V(400, 0, 0)],          // 底 z=0
        [V(0, 0, 100), V(400, 100, 100), V(400, 0, 100)],    // 顶 z=100（宽 100）
        [V(0, 0, 0), V(400, 0, 0), V(400, 0, 100)],          // 侧 y=0
        [V(0, 200, 0), V(400, 200, 0), V(400, 100, 100)],    // 斜面
        [V(0, 0, 0), V(0, 200, 0), V(0, 100, 100)],          // x=0 端
        [V(400, 0, 0), V(400, 200, 0), V(400, 100, 100)],    // x=400 端
      ],
    });
  }

  let bad = 0;
  for (const c of cases) {
    const st = computeStats(parseSides(_vmfFromFaces(c.faces)), null);
    const got = st.total_area_u2;
    const rel = Math.abs(got - c.expect) / c.expect;
    const ok = rel <= 1e-3;                                  // 容差 0.1%（EPS 裁切带来的量级）
    if (!ok) bad++;
    console.log(`${ok ? "PASS" : "FAIL"} ${c.name.padEnd(18)} 期望 ${c.expect.toFixed(1).padStart(12)}  实得 ${got.toFixed(1).padStart(12)}  Δ ${(rel * 100).toFixed(3)}%`);
  }
  return bad;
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
  } else if (cmd === "selftest") {
    // 【R535】面积口径自检：解析式多面体的面积必须与裁切结果对上，不依赖 qprobe
    const bad = selftest();
    if (bad) process.exit(1);
  } else {
    console.log("mat: audit | rebalance | swap | selftest");
    process.exit(2);
  }
} catch (e) {
  console.error("ERR " + e.message);
  process.exit(1);
}
