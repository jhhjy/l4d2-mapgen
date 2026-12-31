// R666：island / wheat 室外战役确定性补给计划（全中文注释）。
// 设计目标：
// 1) 不改任何世界刷体/地形/随机流，只在 VMF 实体层做后处理；
// 2) 去掉旧版通用 weapon_item_spawn 随机池与随机步枪/弹药/药片，改为沿真实路线固定 6 站补给；
// 3) 起点保留原有 3 枪 + 1 急救包，路线中段提供 3 把 T2 枪（自动霰弹/猎枪/沙漠步枪）、
//    4 份弹药、3 个急救包、2 个投掷物与 2 份短效治疗，形成风险回报与续航节奏。
// 这些实体都是点实体、非固体，不改变世界刷体，因此不会改变 NAV 拓扑。

// 【R697】复用城市模块已验证的刷体顶面解析/贴地工具：
// 海岛 c1 中段存在抬高的高架路面刷体，只按地形 H(x,y) 取高会把机关锚点/奖励埋到真实路面下方。
import { SUPPLY_HULL_MIN_Z, SUPPLY_GROUND_EPS, collectDocSolids, topSurfaceInRange } from "./urban_supplies.mjs";

const DROP_CLASSES = new Set([
  "weapon_item_spawn",   // 旧版通用随机池（岛/田每图 34~37 个，角色不可控）
  "weapon_rifle_spawn",  // 旧版沿路线随机 5 把步枪
  "weapon_ammo_spawn",   // 旧版随机 3 份弹药
  "weapon_pain_pills_spawn", // 旧版随机 2 份止痛药
]);

// 6 站固定补给：每站沿路线横向展开，每件物品按 k 递增 34u，均落在道路净宽内。
// spawnflags=2 表示 Must Exist（不让导演随机过滤），count=1 固定数量（沿用 R661 metro 口径）。
const STATIONS = [
  { frac: 0.16, items: [
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pipe_bomb_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.32, items: [
    { cls: "weapon_autoshotgun", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.48, items: [
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pain_pills_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.64, items: [
    { cls: "weapon_hunting_rifle", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.80, items: [
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_molotov_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_adrenaline_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.90, items: [
    { cls: "weapon_rifle_desert", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
];

function readClass(entityText) {
  // 从 VMF entity 文本块读取 classname
  const m = /"classname"\s+"([^"]+)"/.exec(entityText);
  return m ? m[1] : "";
}

function readOrigin(entityText) {
  // 从 VMF entity 文本块读取 origin，解析失败返回 null（R697 机关聚集审计复用城市口径）
  const m = /"origin"\s+"([^"]+)"/.exec(entityText);
  if (!m) return null;
  const p = m[1].trim().split(/\s+/).map(Number);
  if (p.length < 2 || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) return null;
  return { x: p[0], y: p[1], z: Number.isFinite(p[2]) ? p[2] : 0 };
}

function polyPointAt(routePts, t) {
  // 按路线折线累计长度取 t∈[0,1] 处的点与切线方向；找不到时返回 null
  if (!Array.isArray(routePts) || routePts.length < 2) return null;
  const segs = [];
  let total = 0;
  for (let i = 0; i + 1 < routePts.length; i++) {
    const a = routePts[i], b = routePts[i + 1];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len > 1) { segs.push({ a, b, dx, dy, len }); total += len; }
  }
  if (total < 1) return null;
  let want = Math.max(0, Math.min(1, t)) * total;
  for (const s of segs) {
    if (want <= s.len || s === segs[segs.length - 1]) {
      const k = Math.max(0, Math.min(1, want / s.len));
      return {
        x: s.a[0] + s.dx * k,
        y: s.a[1] + s.dy * k,
        ux: s.dx / s.len,
        uy: s.dy / s.len,
        len: total,
      };
    }
    want -= s.len;
  }
  return null;
}

function stationRange(routePts, startRoomCenter, endRoomCenter) {
  // 计算 6 站沿路线分布的内部区间 [lo,hi]，避开起终点安全屋 650u
  if (!Array.isArray(routePts) || routePts.length < 2) return { lo: 0.16, hi: 0.90, total: 0 };
  let total = 0;
  for (let i = 0; i + 1 < routePts.length; i++) {
    total += Math.hypot(routePts[i + 1][0] - routePts[i][0], routePts[i + 1][1] - routePts[i][1]);
  }
  if (total < 900) return { lo: 0.16, hi: 0.86, total };
  // 起终点附近各留 650u（约 16.5m）安全区，避免补给压进安全屋/触发区
  const lo = Math.min(0.42, Math.max(0.10, 650 / total));
  const hi = Math.min(0.92, Math.max(lo + 0.35, 1 - 650 / total));
  return { lo, hi, total };
}

export function applyOutdoorSupplyPlan(doc, ctx) {
  // 只处理 island 与 wheat（opt.farm），且只在 gameplay 模式生效；返回写入 stats 的可核对摘要
  const { opt, routePts, startRoomCenter, endRoomCenter, H, stats, r2 } = ctx;
  if (!opt || !(opt.island || opt.farm) || !Array.isArray(doc.entities)) return null;

  // 1) 移除旧随机补给实体；保留起点安全屋 3 把枪 + 1 急救包与其它非补给实体
  const removed = {};
  doc.entities = doc.entities.filter((e) => {
    const cls = readClass(e);
    if (DROP_CLASSES.has(cls)) {
      removed[cls] = (removed[cls] || 0) + 1;
      return false;
    }
    return true;
  });

  // 2) 按路线折线布 6 站确定性补给；点实体不增加固体碰撞。
  // 【R697 现场审计修正】R666 旧口径 z=H+8 只按地形基面取高；island/wheat 的抬高铺装路/桥面比地形 H 高 110~155u，
  // 导致 6 图共 30 件站点补给埋进路面下方（NAV 高度差达 153~195u）。这里复用机关同款真实朝上顶面取样：
  // 在 [H-12,H+180] 内取非 TOOLS/* 最高顶面，落点 z=真实面+8（保持 R666 的 +8 点实体口径），找不到才回落 H+8。
  const solids = collectDocSolids(doc);
  const groundZ = (x, y) => {
    const h = H(x, y);
    if (!Number.isFinite(h)) return null;
    const surf = topSurfaceInRange(solids, x, y, h - 12, h + 180, (mat) => !mat.toLowerCase().startsWith("tools/"));
    if (surf && Number.isFinite(surf.z)) {
      return { z: surf.z + 8, surface_z: surf.z, terrain_h: h, from_solid: true, surface_material: surf.mat };
    }
    return { z: h + 8, surface_z: h, terrain_h: h, from_solid: false, surface_material: "terrain_H" };
  };
  const range = stationRange(routePts, startRoomCenter, endRoomCenter);
  const added = [];
  let missing = 0;
  let snappedBuried = 0;
  for (let si = 0; si < STATIONS.length; si++) {
    const st = STATIONS[si];
    const frac = range.lo + (range.hi - range.lo) * (st.frac - 0.10) / 0.82; // 在安全区内部保持 6 站均匀
    const pt = polyPointAt(routePts, Math.max(0.08, Math.min(0.92, frac)));
    if (!pt) { missing += st.items.length; continue; }
    // 交替左右侧，离中线 72u 起步、每件再错开 34u，保证都在 45m 宽道路带内
    const side = si % 2 === 0 ? 1 : -1;
    const nx = -pt.uy, ny = pt.ux;
    const yaw = (Math.atan2(pt.uy, pt.ux) * 180 / Math.PI).toFixed(1);
    for (let k = 0; k < st.items.length; k++) {
      const off = side * (72 + k * 34);
      const x = pt.x + nx * off;
      const y = pt.y + ny * off;
      const g = groundZ(x, y) || { z: H(x, y) + 8, surface_z: H(x, y), terrain_h: H(x, y), from_solid: false, surface_material: "terrain_H" };
      const z = g.z;
      if (Math.abs(g.surface_z - g.terrain_h) > 24) snappedBuried++;
      const kv = {
        origin: `${r2(x)} ${r2(y)} ${r2(z)}`,
        angles: `0 ${yaw} 0`,
        ...st.items[k].kv,
      };
      doc.entity(st.items[k].cls, kv);
      added.push({
        station: si + 1, frac: Number(frac.toFixed(4)), cls: st.items[k].cls,
        x: Number(r2(x)), y: Number(r2(y)), z: Number(r2(z)),
        surface_z: Number(r2(g.surface_z)), terrain_h: Number(r2(g.terrain_h)),
        from_solid: g.from_solid, surface_material: g.surface_material,
      });
    }
  }

  // 3) 写入统计，方便审计脚本核对数量、真实顶面取样与修正埋地件数
  const counts = {};
  for (const a of added) counts[a.cls] = (counts[a.cls] || 0) + 1;
  const out = {
    mode: opt.island ? "island" : "wheat",
    removed,
    added_count: added.length,
    missing_count: missing,
    station_range: { lo: Number(range.lo.toFixed(4)), hi: Number(range.hi.toFixed(4)), route_len: Number(range.total.toFixed(1)) },
    added_by_class: counts,
    stations: added,
    ground_snap: { method: "topSurfaceInRange(H-12,H+180,exclude TOOLS/*)+8u", lifted_over_24u: snappedBuried },
    start_loadout: 4, // 起点安全屋原有 3 枪 + 1 急救包保留
  };
  if (stats) stats.outdoorSupplyPlan = out;
  return out;
}

// 【R697】island / wheat 户外双战役「野地应急气象站」守点机关布点（全中文注释）。
// 设计目标（质量优先，不新增任何阻挡几何）：
// 1) 只追加 13 个 outdoor_mech_* 点实体与 4 件模板奖励，交给 outdoor_gameplay.nut 驱动；
// 2) 锚点从路线全区间扫描，硬约束：完成后 512u 最大补给聚集 ≤6、4 件奖励散布 ≤120u、
//    距既有补给 ≥118u、避开起点/终点安全屋与既有道具点；无候选直接抛错拒绝交付；
// 3) 4 件奖励为自动霰弹枪 + 弹药 + 急救包 + 管状炸弹，落点高度沿用 R666 户外补给 H+8 口径；
// 4) 输出完整审计 stats（锚点、候选数、聚集峰值、奖励落点、避让道具数）。
export function addOutdoorHoldoutMechanism(doc, ctx, plan) {
  const { opt, routePts, startRoomCenter, endRoomCenter, H, stats, r2 } = ctx;
  if (!opt || !(opt.island || opt.farm) || !Array.isArray(doc.entities)) return null;
  if (!plan || !plan.station_range || !Array.isArray(routePts) || routePts.length < 2) {
    throw new Error("[R697] 户外机关缺少补给计划或路线折线，无法确定锚点");
  }
  const range = stationRange(routePts, startRoomCenter, endRoomCenter);
  const targetFrac = 0.56;                 // 首选路线 56%，落在站 3（0.48）与站 4（0.64）之间
  const REWARD_SCATTER_MAX = 120;          // 与 R696 城市机关同口径：4 件奖励散布圆半径 120u
  // 【R697 学习线修正】海岛 c1 中段有高出地形 H 的铺装路面刷体；先解析 world+func_detail 刷体，
  // 对任意 (x,y) 先查 [H-12, H+180] 内最高朝上顶面（真实可行走路面），找不到才回落到地形 H。
  const solids = collectDocSolids(doc);
  const surfaceAt = (x, y) => {
    const h = H(x, y);
    if (!Number.isFinite(h)) return null;
    // 排除 TOOLS/*（触发/裁剪/阻挡等工具刷体）：它们不是可行走面，在 island_c3/wheat_c2 会高出真实地面 140u
    const surf = topSurfaceInRange(solids, x, y, h - 12, h + 180, (mat) => !mat.toLowerCase().startsWith("tools/"));
    if (surf) return { z: surf.z, mat: surf.mat, from_solid: true, terrain_h: h };
    return { z: h, mat: "terrain_H", from_solid: false, terrain_h: h };
  };

  // 1) 记录当前 VMF 全部 weapon_* 补给点（起点 4 件 + 6 站 13 件），作为聚集基线与避让清单
  const baselinePts = [];
  for (const e of doc.entities) {
    const cls = readClass(e);
    if (!cls || !cls.startsWith("weapon_")) continue;
    const o = readOrigin(e);
    if (o && Number.isFinite(o.x) && Number.isFinite(o.y)) baselinePts.push({ x: o.x, y: o.y, z: o.z, cls });
  }
  const cluster512 = (pts) => {
    // 与 R661/R670/R696 同口径：以每个补给点为圆心统计 512u 内补给数（含自身）取最大值
    let best = 0;
    for (let i = 0; i < pts.length; i++) {
      let n = 0;
      for (let j = 0; j < pts.length; j++) {
        if (Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y) <= 512.0) n++;
      }
      if (n > best) best = n;
    }
    return best;
  };
  const baselineCluster = cluster512(baselinePts);

  // 2) 收集既有道具点（树/建筑附件/车辆等带 model 的非 weapon 实体），奖励与锚点须避让
  const propPts = [];
  for (const e of doc.entities) {
    const cls = readClass(e);
    if (!cls || cls.startsWith("weapon_")) continue;
    if (!/"model"\s+"/.test(e)) continue;
    const o = readOrigin(e);
    if (o && Number.isFinite(o.x) && Number.isFinite(o.y)) propPts.push({ x: o.x, y: o.y, z: o.z, cls });
  }
  const roomAvoid = [];
  const addRoom = (p) => {
    if (Array.isArray(p) && Number.isFinite(p[0]) && Number.isFinite(p[1])) roomAvoid.push({ x: p[0], y: p[1] });
    else if (p && Number.isFinite(p.x) && Number.isFinite(p.y)) roomAvoid.push({ x: p.x, y: p.y });
  };
  addRoom(startRoomCenter);
  addRoom(endRoomCenter);
  const nearAny = (pts, x, y, minDist) => {
    for (const p of pts) if (Math.hypot(p.x - x, p.y - y) < minDist) return true;
    return false;
  };
  const minDist = (pts, x, y) => {
    let best = Infinity;
    for (const p of pts) best = Math.min(best, Math.hypot(p.x - x, p.y - y));
    return best;
  };

  // 3) 锚点周边 120u 内紧凑奖励候选偏移（切向 al / 法向 nr，同心环由近到远，确定性排序）
  const offsets = [];
  for (let rad = 0; rad <= REWARD_SCATTER_MAX; rad += 20) {
    const n = rad === 0 ? 1 : (rad <= 40 ? 6 : 12);
    for (let k = 0; k < n; k++) {
      const ang = -Math.PI / 2.0 + (2.0 * Math.PI * k) / n;
      offsets.push({
        al: Number((rad * Math.cos(ang)).toFixed(3)),
        nr: Number((rad * Math.sin(ang)).toFixed(3)),
        dist: rad,
      });
    }
  }
  offsets.sort((a, b) => a.dist - b.dist || a.al - b.al || a.nr - b.nr);

  // 在候选锚点周围为 4 件奖励逐件找合规落点；失败返回 null。
  // 【R697 实拍前静态修正】4 件奖励必须与锚点处于同一可行走面（高差≤24u）：
  // island_c1 高架路段 60u 外即为低 106u 的地面，若只按 XY 扫描会把弹药掉到桥下。
  const tryCompactRewards = (pt, anchorSurf) => {
    const nx = -pt.uy;
    const ny = pt.ux;
    const placed = [];
    const placedIdx = new Set();
    for (let k = 0; k < 4; k++) {
      let found = null;
      for (let oi = 0; oi < offsets.length; oi++) {
        if (placedIdx.has(oi)) continue;
        const off = offsets[oi];
        const x = pt.x + pt.ux * off.al + nx * off.nr;
        const y = pt.y + pt.uy * off.al + ny * off.nr;
        const rs = surfaceAt(x, y);
        if (!rs || !Number.isFinite(rs.z)) continue;
        if (Math.abs(rs.z - anchorSurf.z) > 24) continue;   // 必须与锚点同一可行走面，防奖励掉下高架/台阶
        if (nearAny(baselinePts, x, y, 118)) continue;     // 距既有补给至少 118u，避免叠加/重叠
        if (nearAny(propPts, x, y, 120)) continue;         // 避让树木/建筑附件等既有道具点
        if (nearAny(roomAvoid, x, y, 180)) continue;       // 避让起点/终点安全屋中心
        if (placed.some((p) => Math.hypot(x - p.x, y - p.y) < 55)) continue;
        found = { x, y, al: off.al, nr: off.nr, dist: Number(Math.hypot(x - pt.x, y - pt.y).toFixed(1)), idx: oi, surf: rs };
        break;
      }
      if (!found) return null;
      placedIdx.add(found.idx);
      placed.push(found);
    }
    return placed;
  };

  // 4) 全路线安全区候选扫描：硬约束齐全后才进入打分，宁可不放也不破红线
  const scanned = [];
  const clusterOk = [];
  const fLo = Math.min(range.hi, range.lo + 0.02);
  const fHi = Math.max(range.lo, range.hi - 0.02);
  for (let f = fLo; f <= fHi + 1e-9; f += 0.005) {
    const p = polyPointAt(routePts, f);
    if (!p) continue;
    scanned.push(Number(f.toFixed(3)));
    if (!Number.isFinite(H(p.x, p.y))) continue;
    const anchorSurf = surfaceAt(p.x, p.y);
    if (!anchorSurf || !Number.isFinite(anchorSurf.z)) continue;
    if (nearAny(propPts, p.x, p.y, 100)) continue;         // 锚点圆心本身也要避开道具/树
    if (nearAny(roomAvoid, p.x, p.y, 220)) continue;       // 不压进起终点安全屋/触发区
    const rewardsTry = tryCompactRewards(p, anchorSurf);
    if (!rewardsTry) continue;
    const combined = [
      ...baselinePts.map((q) => ({ x: q.x, y: q.y })),
      ...rewardsTry.map((q) => ({ x: q.x, y: q.y })),
    ];
    const clusterAfter = cluster512(combined);
    if (clusterAfter > 6) continue;                        // 512u 聚集红线 ≤6
    const minSupply = minDist(baselinePts, p.x, p.y);
    const scatter = Math.max(...rewardsTry.map((q) => Math.hypot(q.x - p.x, q.y - p.y)));
    if (scatter > REWARD_SCATTER_MAX + 1e-6) continue;
    const score = clusterAfter * 10000
      + Math.abs(f - targetFrac) * range.total * 0.4
      + Math.max(0, 512 + REWARD_SCATTER_MAX - minSupply) * 1.0;
    clusterOk.push({ f, pt: p, rewards: rewardsTry, clusterAfter, minSupply, scatter, score, anchorSurf });
  }
  if (!clusterOk.length) {
    throw new Error(`[R697] 路线扫描无合格锚点：扫描 ${scanned.length} 点，无候选同时满足 512u 聚集≤6、奖励散布≤120u、4 件合规落位`);
  }
  clusterOk.sort((a, b) => a.score - b.score || Math.abs(a.f - targetFrac) - Math.abs(b.f - targetFrac));
  const bestCand = clusterOk[0];
  const pt = bestCand.pt;
  // 锚点高度取真实可行走路面顶面 + 36u（玩家原点参考），不再直接用 H+36（海岛高架会偏低 100+u）
  const anchorZ = bestCand.anchorSurf.z + 36;
  if (!Number.isFinite(anchorZ)) throw new Error(`[R697] 机关锚点高度非法：${pt.x},${pt.y}`);

  // 5) 写入 4 件模板奖励实体（高度沿用 R666 的 H+8；名称供 point_template Template01..04 引用）
  const rewardDefs = [
    { cls: "weapon_autoshotgun", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pipe_bomb_spawn", kv: { spawnflags: "2", count: "1" } },
  ];
  const tplKv = {
    targetname: "outdoor_mech_tpl",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  };
  const rewards = [];
  for (let k = 0; k < rewardDefs.length; k++) {
    const def = rewardDefs[k];
    const rp = bestCand.rewards[k];
    const rpSurf = surfaceAt(rp.x, rp.y);
    if (!rpSurf || !Number.isFinite(rpSurf.z)) throw new Error(`[R697] 机关奖励 ${k + 1} 高度非法：${rp.x},${rp.y}`);
    const hullMin = SUPPLY_HULL_MIN_Z[def.cls];
    if (hullMin === undefined) throw new Error(`[R697] 机关奖励类 ${def.cls} 缺少 hull_min 常量，拒绝盲放`);
    // 与 R669/R696 城市贴地口径一致：真实顶面 - 模型 hull_min + 0.25u，防止埋入高架路面或悬空
    const zTo = Math.round((rpSurf.z - hullMin + SUPPLY_GROUND_EPS) * 100) / 100;
    if (!Number.isFinite(zTo)) throw new Error(`[R697] 机关奖励 ${k + 1} 高度非法：${rp.x},${rp.y}`);
    const nm = `outdoor_mech_reward_${k + 1}`;
    doc.entity(def.cls, {
      targetname: nm,
      origin: `${r2(rp.x)} ${r2(rp.y)} ${r2(zTo)}`,
      angles: "0 0 0",
      ...def.kv,
    });
    tplKv[`Template${String(k + 1).padStart(2, "0")}`] = nm;
    rewards.push({
      index: k + 1,
      cls: def.cls,
      targetname: nm,
      x: Number(r2(rp.x)),
      y: Number(r2(rp.y)),
      terrain_h: Number(r2(rpSurf.terrain_h)),
      surface_z: Number(r2(rpSurf.z)),
      surface_material: rpSurf.mat,
      surface_from_solid: rpSurf.from_solid,
      hull_min_z: hullMin,
      z: Number(r2(zTo)),
      delta_from_terrain_z: Number(r2(zTo - (rpSurf.terrain_h + 8))),
      offset: rp.nr,
      along: rp.al,
      dist_from_anchor: rp.dist,
    });
  }

  // 6) 核心点实体：全部落在锚点附近，无任何碰撞体积，不触碰世界刷体与 NAV 拓扑
  doc.entity("info_target", {
    targetname: "outdoor_mech_zone",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  });
  // 【R700 音效同源缺陷修复】spawnflags 由 0 改 48（16 START_SILENT 静默起始 + 32 NOT_LOOPING 单次不循环），
  // 否则开图即循环且 m_fActive=true 会让 VScript 的 PlaySound 失效；health 才是音量（0~10），删无效 volume 键。
  // 主题：野地「应急气象站」——激活用 level/countdown.wav（3.01s 三声间隔约 1s 的提示音，官方 WAM.CountDown 同源，像天气预警/守点倒计时）；
  // 守满解锁用 ambient/machines/floodgate_stop1.wav（3.36s 闸门落位，官方 floodgate_stop 同源；海岛潮闸/麦田水田灌溉闸都贴题）。
  // health 按 R700 学习线实测样本 RMS 校准：countdown 每声段 RMS≈0.164 取 6（段内有效≈0.098）；
  // floodgate_stop1 RMS≈0.338 取 3（有效≈0.101，≈旧 alarm1@health4 的 0.118，不宜再高）。半径沿用 1200/1000。
  doc.entity("ambient_generic", {
    targetname: "outdoor_mech_alarm",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    message: "level/countdown.wav",
    health: "6", radius: "1200", spawnflags: "48", pitch: "100",
  });
  doc.entity("ambient_generic", {
    targetname: "outdoor_mech_bell",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    message: "ambient/machines/floodgate_stop1.wav",
    health: "3", radius: "1000", spawnflags: "48", pitch: "100",
  });
  doc.entity("env_shake", {
    targetname: "outdoor_mech_shake",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
    amplitude: "7", frequency: "85", duration: "1.4", radius: "1100", spawnflags: "1",
  });
  doc.entity("point_servercommand", {
    targetname: "outdoor_mech_cmd",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  });
  // 信标灯：琥珀=待机，红=守点，绿=完成；4 分量 rendercolor + rendermode=5(Additive) + GlowProxySize
  // 沿用 R696 抬高到 anchorZ+160 防整屏绿雾，同时考虑海岛白昼/麦田黄昏背景，scale 取 1.5 提高远距可读性
  doc.entity("env_sprite", {
    targetname: "outdoor_mech_beacon",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 160)}`,
    model: "sprites/light_glow03.vmt",
    rendermode: "5", rendercolor: "255 160 48 255", renderamt: "255", scale: "1.5", spawnflags: "1", GlowProxySize: "10",
  });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", {
    targetname: "outdoor_mech_maker",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
    EntityTemplate: "outdoor_mech_tpl",
  });
  // 独立 logic_script，与户外战役既有 urban_random.nut 分属两个脚本实体，互不覆盖
  doc.entity("logic_script", {
    targetname: "outdoor_mech_script",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    vscripts: "outdoor_gameplay",
  });

  // 7) 生成后复核 512u 聚集峰值，超出红线 6 直接抛错拒绝交付
  const postCluster = cluster512([
    ...baselinePts.map((q) => ({ x: q.x, y: q.y })),
    ...rewards.map((q) => ({ x: q.x, y: q.y })),
  ]);
  if (postCluster > 6) {
    throw new Error(`[R697] 户外机关生成后 512u 聚集=${postCluster} 超出红线 6，拒绝交付`);
  }
  const stationDist = (() => {
    const ds = baselinePts.map((p) => Math.hypot(p.x - pt.x, p.y - pt.y)).sort((a, b) => a - b);
    return { nearest: ds.length ? Number(ds[0].toFixed(1)) : null, second: ds.length > 1 ? Number(ds[1].toFixed(1)) : null };
  })();
  const out = {
    enabled: true,
    mode: opt.island ? "island" : "wheat",
    anchor: {
      x: Number(r2(pt.x)),
      y: Number(r2(pt.y)),
      z: Number(r2(anchorZ)),
      floor_z: Number(r2(bestCand.anchorSurf.z)),
      floor_terrain_h: Number(r2(bestCand.anchorSurf.terrain_h)),
      floor_surface_material: bestCand.anchorSurf.mat,
      floor_surface_from_solid: bestCand.anchorSurf.from_solid,
      floor_above_terrain: Number(r2(bestCand.anchorSurf.z - bestCand.anchorSurf.terrain_h)),
      frac: Number(bestCand.f.toFixed(4)),
      frac_target: targetFrac,
      yaw: Number((Math.atan2(pt.uy, pt.ux) * 180 / Math.PI).toFixed(1)),
      nearest_supply_dist: stationDist.nearest,
      second_supply_dist: stationDist.second,
      score: Number(bestCand.score.toFixed(1)),
    },
    zone: { shape: "circle", radius: REWARD_SCATTER_MAX, note: "XY 平面圆 r=120u，落在 45m 宽道路走廊内，玩家可绕行不卡路" },
    hold_sec: 16,
    leave_reset_sec: 6,
    retry_cd_sec: 8,
    wave_times_sec: [1, 8],
    beacon: { model: "sprites/light_glow03.vmt", color_rgba: [255, 160, 48, 255], scale: 1.5, z_offset: 160 },
    rewards,
    clusters: {
      baseline_points: baselinePts.length,
      baseline_512_max: baselineCluster,
      post_points: baselinePts.length + rewards.length,
      post_512_max: postCluster,
      redline_max: 6,
      ok: postCluster <= 6,
      reward_scatter_max: Number(bestCand.scatter.toFixed(1)),
      reward_scatter_limit: REWARD_SCATTER_MAX,
    },
    candidates: {
      scanned: scanned.length,
      cluster_ok: clusterOk.length,
      range: [Number(fLo.toFixed(3)), Number(fHi.toFixed(3))],
    },
    prop_avoidance: { prop_entities_indexed: propPts.length, room_centers: roomAvoid.length },
  };
  if (stats) stats.outdoorHoldoutMechanism = out;
  return out;
}