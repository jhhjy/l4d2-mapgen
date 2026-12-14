// tool/metrics/landshare.mjs —— 【R530 裁定19】三项可复算指标：占地 / 铺装 / 主路径可见
//
// 为什么要有这个工具：缺陷 #3「地面无分区」和"图显不空"以前只能靠照片吵，没有可验收的数。
// 本工具把用户提的三个数变成对**任意 VMF** 都能复算的指标，指标名固定：
//   land_cover_ratio        建筑占地率 = 建筑足迹面积合计 / 世界面积
//   pavement_face_share     铺装面占比 = 铺装类面数 / 全部带材质面数
//   mainpath_visible_share  主路径可辨识率 = 视野内能看到铺装的机位数 / 主路径机位数
// 另附 pavement_buried_share（铺装被地表埋没的比例），用来验收"铺装抬到地表以上"这一步。
//
// 口径全部写死在文件里，任何人跑同一份 VMF 得同一个数；口径变了必须改这里、不能口头改。
//
// 用法：
//   node tool/metrics/landshare.mjs --vmf <x.vmf> [--stats <x.gen.stats.json>]
//                                   [--plan <shotplan.json>] [--json <out.json>]
//
// 世界面积口径：2×brushAudit.maxCoord 的平方（大图 = 19,665.64² = 386,737,397 u²，
// 与用户给的分母逐位一致）。没有 stats 时退到"VMF 里所有带材质面的 XY 包围盒"并明确标注。

import fs from "node:fs";
import path from "node:path";

// ── 参数解析 ─────────────────────────────────────────────────────────
const argv = process.argv.slice(2);
const arg = (k, d = null) => {
  const i = argv.indexOf(`--${k}`);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : d;
};
const VMF = arg("vmf");
const STATS = arg("stats");
const PLAN = arg("plan");
const OUT = arg("json");
if (!VMF) {
  console.error("用法: node tool/metrics/landshare.mjs --vmf <x.vmf> [--stats ...] [--plan ...] [--json ...]");
  process.exit(2);
}

// ── 材质分类表（与 qprobe/_visual_probe.py 的 FAM 同一套语义，只多一层"铺装"细分）──
// 铺装 = 车道沥青 / 人行道混合 / 土车辙 / 街道贴片 / 斑马线（用户基线口径：4,277 面 / 27,208 面）
const PAVEMENT_PREFIX = [
  "concrete/blacktop",
  "concrete/blend_sidewalk",
  "coord2map/farm_rut",
  "concrete/street_overlay",
  "concrete/roadcrosswalk",
];
// 工具面：不参与"可见观感"统计，但保留在总面数分母里（与用户 15.7% 的口径一致）
const isTool = (m) => m.startsWith("tools/");
const isSky = (m) => m.startsWith("tools/toolsskybox");
const isPavement = (m) => PAVEMENT_PREFIX.some((p) => m.startsWith(p));
// 建筑体量判定用的屋顶类材质（land_cover 的几何兜底口径）
const isRoofMat = (m) => /roof|shingle/.test(m);

// ── 读 VMF 文本 ─────────────────────────────────────────────────────
const txt = fs.readFileSync(VMF, "utf8");
const lines = txt.split("\n");

// ── 逐行扫：plane 在前、material 在后，成对提取一张面 ─────────────────
const planeRe = /"plane"\s+"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"/;
const matLineRe = /"material"\s+"([^"]+)"/;
const faces = [];            // { mat, cx, cy, cz, nz, area? }
let matCount = 0;
let pend = null;
for (const line of lines) {
  const pm = line.match(planeRe);
  if (pm) {
    const p = [pm[1], pm[2], pm[3]].map((s) => s.trim().split(/\s+/).map(Number));
    // 三角重心（VMF 存的是 3 个平面点，取均值即面上一可靠代表点）
    pend = {
      cx: (p[0][0] + p[1][0] + p[2][0]) / 3,
      cy: (p[0][1] + p[1][1] + p[2][1]) / 3,
      cz: (p[0][2] + p[1][2] + p[2][2]) / 3,
      // 法线 z 分量：用来判"顶面"（铺装只看顶面，侧立面不算路面）
      nz: normalZ(p[0], p[1], p[2]),
    };
    continue;
  }
  const mm = line.match(matLineRe);
  if (mm) {
    matCount++;
    if (pend) faces.push({ mat: mm[1].toLowerCase(), ...pend });
    pend = null;
  }
}
function normalZ(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const L = Math.hypot(...n) || 1;
  return n[2] / L;
}

// ── 指标 1：建筑占地率 ───────────────────────────────────────────────
// 首选口径（与用户基线逐位一致）：stats.faceTags 里 kind=trim 的 57 个盒子，
//   按 building 分组取足迹（dx×dy），分母 = (2×brushAudit.maxCoord)²。
// 兜底口径：没有 stats 时，按"屋顶材质顶面"在世界 XY 上栅格化（128u 格），
//   统计被建筑覆盖的格子占比 —— 用来量"新加的背景体量"是否真的让图变密。
const GRID = 128;
function landCover() {
  const out = { mode: "none", ratio: null };
  if (STATS && fs.existsSync(STATS)) {
    const st = JSON.parse(fs.readFileSync(STATS, "utf8"));
    const tags = (st.faceTags || []).filter((t) => t.kind === "trim");
    const byB = new Map();
    for (const t of tags) {
      const b = t.box;
      const w = Math.abs(b[3] - b[0]), d = Math.abs(b[4] - b[1]);
      const prev = byB.get(t.building);
      // 同一栋楼可能有多个 trim 标签（不同立面/不同高度段），取最大足迹
      if (!prev || w * d > prev.w * prev.d) byB.set(t.building, { w, d, box: b });
    }
    let foot = 0;
    const widths = [];
    for (const v of byB.values()) { foot += v.w * v.d; widths.push(v.w); }
    const mx = st.brushAudit?.maxCoord;
    const world = mx ? (2 * mx) * (2 * mx) : null;
    widths.sort((a, b) => a - b);
    out.mode = "stats.faceTags(trim)";
    out.buildings = byB.size;
    out.footprint_u2 = Math.round(foot);
    out.world_u2 = world ? Math.round(world) : null;
    out.ratio = world ? +(foot / world).toFixed(4) : null;
    out.width_median_u = widths.length ? widths[Math.floor(widths.length / 2)] : null;
    out.width_max_u = widths.length ? widths[widths.length - 1] : null;
    return out;
  }
  // 兜底：屋顶顶面栅格化
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const f of faces) {
    minX = Math.min(minX, f.cx); maxX = Math.max(maxX, f.cx);
    minY = Math.min(minY, f.cy); maxY = Math.max(maxY, f.cy);
  }
  if (!Number.isFinite(minX)) return out;
  const cell = new Set();
  for (const f of faces) {
    if (!isRoofMat(f.mat) || Math.abs(f.nz) < 0.7) continue;   // 只要朝上的屋顶面
    const gx = Math.floor((f.cx - minX) / GRID), gy = Math.floor((f.cy - minY) / GRID);
    // 近似：以该面代表点为中心补一小簇格子（面心点到面覆盖会低估，补 2×2 缓解）
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) cell.add(`${gx + a},${gy + b}`);
  }
  const total = Math.ceil((maxX - minX) / GRID) * Math.ceil((maxY - minY) / GRID);
  out.mode = "vmf.roofFaces(grid128)";
  out.ratio = total ? +(cell.size / total).toFixed(4) : null;
  out.cells = cell.size;
  out.cells_total = total;
  out.note = "兜底口径偏低估（只数屋顶面代表点），仅供同版本之间比相对变化";
  return out;
}

// ── 指标 2：铺装面占比 ───────────────────────────────────────────────
function pavementShare() {
  let pave = 0, tool = 0, sky = 0;
  for (const f of faces) {
    if (isPavement(f.mat)) pave++;
    if (isTool(f.mat)) tool++;
    if (isSky(f.mat)) sky++;
  }
  const all = matCount || 1;
  return {
    pavement_faces: pave,
    total_faces: all,
    share: +(pave / all).toFixed(4),                    // 分母含工具面（= 用户 15.7% 的口径）
    share_non_tool: +(pave / Math.max(1, all - tool)).toFixed(4),
    tool_faces: tool,
    sky_faces: sky,
    tool_share: +(tool / all).toFixed(4),
    sky_share: +(sky / all).toFixed(4),
  };
}

// ── 指标 3：主路径可辨识率 ───────────────────────────────────────────
// 口径：主路径机位（plan 里 dim=D2）逐个看"视野锥内 ≤2,000u 有没有铺装顶面"。
//   视野锥 = 与视线前向夹角 ≤ fov/2（水平半角），不做遮挡（与用户脚本同口径，便于前后对齐）。
//   顶面判定 |nz| ≥ 0.5：只认水平铺装（竖直的街沿立面不算"看得见路面"）。
// ⚠ pitch 符号：Source 引擎里 pitch 正 = 向下，前向量 z = -sin(pitch)。
//   用户的 audit_road_visibility.mjs 第 68 行用的正是 dz = -sin(pitch)。
//   但本工程 shotplan 的 pitch 负值（-7/-10）在 plan6 的射线里表示"向下"（dz=+sin），
//   两套约定相反 → 本工具**两种符号都算一遍**并同时报出，谁对由实拍定，不许只报一个数。
const NEAR_U = 2000;
function mainpathVisible() {
  if (!PLAN || !fs.existsSync(PLAN)) return { status: "SKIP", reason: "没给 --plan" };
  const plan = JSON.parse(fs.readFileSync(PLAN, "utf8"));
  const cams = (plan.cameras || []).filter((c) => c.dim === "D2");
  const paveTops = faces.filter((f) => isPavement(f.mat) && Math.abs(f.nz) >= 0.5);
  const fwd = (pitchDeg, yawDeg, sign) => {
    const p = (pitchDeg * Math.PI) / 180, y = (yawDeg * Math.PI) / 180;
    const cp = Math.cos(p);
    return [cp * Math.cos(y), cp * Math.sin(y), sign * Math.sin(p)];
  };
  const rows = [];
  for (const c of cams) {
    const [ox, oy, oz] = c.origin;
    const pitch = c.pitch ?? c.angles?.[0] ?? 0;
    const yaw = c.yaw ?? c.angles?.[1] ?? 0;
    const half = (c.fov ?? 75) / 2;
    const one = (sign) => {
      const f = fwd(pitch, yaw, sign);
      let inFov = 0, nearest = Infinity;
      for (const p of paveTops) {
        const dx = p.cx - ox, dy = p.cy - oy, dz = p.cz - oz;
        const d = Math.hypot(dx, dy, dz);
        if (d < 1) continue;
        if (d < nearest) nearest = d;
        const cosA = (dx * f[0] + dy * f[1] + dz * f[2]) / d;
        const ang = (Math.acos(Math.max(-1, Math.min(1, cosA))) * 180) / Math.PI;
        if (ang <= half && d <= NEAR_U) inFov++;
      }
      return { in_fov: inFov, nearest_u: Math.round(nearest) };
    };
    // sign=-1 是 Source 引擎约定（pitch 正=向下）；sign=+1 是 plan6 射线约定
    const eng = one(-1), planConv = one(+1);
    rows.push({
      pvc: c.pvc, tag: c.tag, pitch, yaw,
      in_fov_engine: eng.in_fov, in_fov_plan: planConv.in_fov,
      nearest_u: Math.min(eng.nearest_u, planConv.nearest_u),
    });
  }
  const okEngine = rows.filter((r) => r.in_fov_engine > 0).length;
  const okPlan = rows.filter((r) => r.in_fov_plan > 0).length;
  return {
    mainpath_cams: rows.length,
    visible_engine_pitch: okEngine,
    visible_plan_pitch: okPlan,
    share_engine: rows.length ? +(okEngine / rows.length).toFixed(4) : null,
    share_plan: rows.length ? +(okPlan / rows.length).toFixed(4) : null,
    nearest_u_avg: rows.length ? Math.round(rows.reduce((a, r) => a + r.nearest_u, 0) / rows.length) : null,
    rows,
    note: "share_engine = 按 Source 引擎 pitch 约定（正=向下）；share_plan = 按 plan6 射线约定（负=向下）。两者不一致时必须先定 pitch 符号，否则这个数不能当判据。",
  };
}

// ── 指标 4：铺装被地表埋没率 ─────────────────────────────────────────
// 口径：铺装顶面代表点 (x,y,z)，与"该 (x,y) 处地表高度"比较，z 低于地表 → 被埋。
//   地表高度从 displ 的 dispinfo（startposition + 9×9 distances）双线性还原（与 R529 同一套还原法）。
//   没有 disp 的图返回 null（不猜）。
function pavementBuried() {
  const disps = parseDisps(txt);
  if (!disps.length) return { status: "SKIP", reason: "VMF 里没有可解析的 dispinfo" };
  // 只对"铺装顶面"取样
  const tops = faces.filter((f) => isPavement(f.mat) && Math.abs(f.nz) >= 0.5);
  if (!tops.length) return { status: "SKIP", reason: "没有铺装顶面" };
  let buried = 0, checked = 0, worst = 0, unmatched = 0;
  const gaps = [];
  for (const t of tops) {
    const dp = disps.find((d) => t.cx >= d.minX - 1 && t.cx <= d.maxX + 1 && t.cy >= d.minY - 1 && t.cy <= d.maxY + 1);
    if (!dp) { unmatched++; continue; }
    const h = dispSurfaceZ(dp, t.cx, t.cy);
    if (h === null) { unmatched++; continue; }
    checked++;
    const gap = t.cz - h;
    gaps.push(gap);
    if (gap < 0) { buried++; worst = Math.min(worst, gap); }
  }
  gaps.sort((a, b) => a - b);
  const pct = (q) => (gaps.length ? Math.round(gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * q))]) : null);
  return {
    checked_faces: checked,
    unmatched_faces: unmatched,
    buried_faces: buried,
    share: checked ? +(buried / checked).toFixed(4) : null,
    worst_gap_u: Math.round(worst),
    // 分位数：用户口头用过"地表 10 分位 −168u"，这里给出同一份分布的分位数，口径可对齐
    gap_p10_u: pct(0.1),
    gap_p50_u: pct(0.5),
    gap_p90_u: pct(0.9),
    note: "gap = 铺装顶面 z − 该处地表高度（位移面 9×9 双线性还原）；负值表示被埋。取样点是面代表点，不是整面。",
  };
}

// 解析所有位移面：从 solid 块里取 plane 点算 XY 包围盒，再取 dispinfo 的 startposition/elevation/distances。
// 为什么不用正则整块抠 dispinfo：VMF 里 dispinfo 嵌套在 brush→side 下，缩进不固定，正则会漏块。
function parseDisps(text) {
  const out = [];
  const solidRe = /\bsolid\b\s*\{/g;
  let m;
  while ((m = solidRe.exec(text))) {
    const start = text.indexOf("{", m.index + m[0].length - 1);
    let depth = 0, i = start;
    for (; i < text.length; i++) {
      if (text[i] === "{") depth++;
      else if (text[i] === "}") { depth--; if (depth === 0) break; }
    }
    const blk = text.slice(start, i + 1);
    if (!blk.includes("dispinfo")) continue;
    const sp = blk.match(/"startposition"\s+"\[([^\]]+)\]/);
    // VMF 里顶点数由 "power" 决定（power=3 → 每边 9 个顶点），不是 elevation。
    // distances 是 row0..row(n-1) 的独立键，**值是绝对 z 坐标**（见 vmf.mjs dispSolid 的 rows("distances")），
    // 不是相对 startposition 的偏移 —— 这一点搞错，埋没率会整体偏掉一整层楼高。
    const pw = blk.match(/"power"\s+"(\d+)"/);
    const dBlk = blk.match(/(?:^|\n)\s*distances\s*\{([\s\S]*?)\n\s*\}/);
    if (!sp || !pw || !dBlk) continue;
    const [sx, sy, sz] = sp[1].trim().split(/\s+/).map(Number);
    const n = Math.pow(2, Number(pw[1])) + 1;
    const d = [];
    for (const rm of dBlk[1].matchAll(/"row\d+"\s+"([^"]+)"/g)) {
      for (const v of rm[1].trim().split(/\s+/)) d.push(Number(v));
    }
    if (d.length < n * n) continue;
    // 该位移面所在笔刷的 XY 包围盒（plane 点里取）
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const re = /\(\s*(-?[\d.eE+]+)\s+(-?[\d.eE+]+)\s+(-?[\d.eE+]+)\s*\)/g;
    let q;
    while ((q = re.exec(blk))) {
      const x = Number(q[1]), y = Number(q[2]);
      minX = Math.min(minX, x); maxX = Math.max(maxX, x);
      minY = Math.min(minY, y); maxY = Math.max(maxY, y);
    }
    if (!Number.isFinite(minX) || maxX - minX < 8 || maxY - minY < 8) continue;
    out.push({ minX, maxX, minY, maxY, sx, sy, sz, n, d });
  }
  return out;
}

// 位移面地表高度 = 该笔刷顶面基准 z（distances 的 startposition 第三个数）+ 双线性插值的高度偏移。
// 依据：terrain-proc.mjs buildDisp 里 zTop = minH、写进去的是 rows.map(h => h - minH)（相对偏移），
// 所以 distances 不是绝对 z，必须加回 startposition.z。
function dispSurfaceZ(dp, x, y) {
  const L = dp.maxX - dp.minX, D = dp.maxY - dp.minY;
  const u = (x - dp.sx) / (L || 1), v = (y - dp.sy) / (D || 1);
  if (u < -0.05 || u > 1.05 || v < -0.05 || v > 1.05) return null;
  const nn = dp.n - 1;
  const gx = Math.max(0, Math.min(nn, u * nn)), gy = Math.max(0, Math.min(nn, v * nn));
  const i0 = Math.floor(gx), j0 = Math.floor(gy);
  const fx = gx - i0, fy = gy - j0;
  const at = (i, j) => dp.d[Math.min(nn, j) * dp.n + Math.min(nn, i)];
  const a = at(i0, j0), b = at(i0 + 1, j0), c = at(i0, j0 + 1), dd = at(i0 + 1, j0 + 1);
  return dp.sz + (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + dd * fx * fy);
}

// ── 汇总输出 ─────────────────────────────────────────────────────────
const res = {
  vmf: path.resolve(VMF),
  stats: STATS ? path.resolve(STATS) : null,
  plan: PLAN ? path.resolve(PLAN) : null,
  faces_total_with_material: matCount,
  land_cover: landCover(),
  pavement: pavementShare(),
  mainpath: mainpathVisible(),
  pavement_buried: pavementBuried(),
};
console.log(`VMF: ${res.vmf}`);
console.log(`带材质面数: ${matCount}`);
console.log(`land_cover_ratio: ${res.land_cover.ratio}  (口径 ${res.land_cover.mode}${res.land_cover.buildings ? `, ${res.land_cover.buildings} 栋` : ""})`);
console.log(`pavement_face_share: ${res.pavement.share}  (${res.pavement.pavement_faces}/${res.pavement.total_faces}; 去工具面 ${res.pavement.share_non_tool})`);
if (res.mainpath.status !== "SKIP") {
  console.log(`mainpath_visible_share: engine=${res.mainpath.share_engine} (${res.mainpath.visible_engine_pitch}/${res.mainpath.mainpath_cams})  plan=${res.mainpath.share_plan} (${res.mainpath.visible_plan_pitch}/${res.mainpath.mainpath_cams})  最近铺装均 ${res.mainpath.nearest_u_avg}u`);
} else {
  console.log(`mainpath_visible_share: SKIP (${res.mainpath.reason})`);
}
if (res.pavement_buried.status !== "SKIP") {
  console.log(`pavement_buried_share: ${res.pavement_buried.share}  (${res.pavement_buried.buried_faces}/${res.pavement_buried.checked_faces}, 最深 ${res.pavement_buried.worst_gap_u}u)`);
} else {
  console.log(`pavement_buried_share: SKIP (${res.pavement_buried.reason})`);
}
if (OUT) {
  fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(res, null, 1), "utf8");
  console.log(`JSON -> ${path.resolve(OUT)}`);
}