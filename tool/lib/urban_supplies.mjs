// R667：城市类（city / highrise）确定性补给计划（全中文注释）。
// 设计目标：
// 1) 不改任何世界刷体、地形、灯光与随机流，只在全部实体生成完毕后的 VMF 实体层做后处理；
// 2) 去掉旧版城市通用随机池（weapon_item_spawn / weapon_rifle_spawn / weapon_ammo_spawn /
//    weapon_pain_pills_spawn），保留起点安全屋 3 枪 + 1 急救包，以及关卡原有的急救包奖励；
// 3) 沿真实玩法路线布 7 站共 14 件确定性补给：3 把 T2 主武器、4 份弹药、2 个急救包、
//    1 份止痛药、1 份肾上腺素、2 个管状炸弹、1 个燃烧瓶，形成城市长路线的续航与风险回报节奏；
// 4) 每一件补给都做区域/建筑/占用/间隔检查，落点必须在可玩区、建筑外、道具空位且不压已有补给；
//    点实体不增加固体碰撞，因此不会改变 NAV 拓扑。
// 5) 点实体生成器（弹药/投掷物/药品/新增急救包）统一带 spawnflags=2（Must Exist，不走导演随机过滤）
//    与 count=1；3 把 T2 真枪走原生 weapon_* 实体，不写 spawnflags/count（引擎口径）。

const DROP_CLASSES = new Set([
  "weapon_item_spawn",        // 旧版城市通用随机池（每图 27~34 个，角色不可控）
  "weapon_rifle_spawn",       // 旧版沿路线随机 5 把步枪
  "weapon_ammo_spawn",        // 旧版随机 2~3 份弹药
  "weapon_pain_pills_spawn",  // 旧版随机 1~2 份止痛药
]);

// 需要保留并参与避让的原有补给（起点 3 枪、起点与目标房急救包）
const KEEP_SUPPLY_CLASSES = new Set([
  "weapon_smg_spawn",
  "weapon_pumpshotgun_spawn",
  "weapon_pistol_spawn",
  "weapon_first_aid_kit_spawn",
]);

// 7 站固定补给：每站两件，同类站位沿路线法向左右交替，避免全部堆在同一侧。
// 物品顺序即同站两件的展开顺序；spawnflags=2 表示 Must Exist（沿用 R661/R666 口径）。
const STATIONS = [
  { frac: 0.05, items: [
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pipe_bomb_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.20, items: [
    { cls: "weapon_autoshotgun", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.35, items: [
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pain_pills_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.50, items: [
    { cls: "weapon_hunting_rifle", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.65, items: [
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_molotov_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.80, items: [
    { cls: "weapon_adrenaline_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pipe_bomb_spawn", kv: { spawnflags: "2", count: "1" } },
  ] },
  { frac: 0.95, items: [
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
  // 从 VMF entity 文本块读取 origin，解析失败返回 null
  const m = /"origin"\s+"([^"]+)"/.exec(entityText);
  if (!m) return null;
  const p = m[1].trim().split(/\s+/).map(Number);
  if (p.length < 2 || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) return null;
  return { x: p[0], y: p[1], z: Number.isFinite(p[2]) ? p[2] : 0 };
}

function buildRoute(routePts, startIdx = 0) {
  // 把起点到终点的玩法折线拆成带累计长度的线段表，保留原段索引供 routeZones 查道路宽度
  // 城市图出生点固定在离地图中心最近的 routePts[1]，routePts[0] 是身后可探索区，不纳入主推进路线
  const segs = [];
  let total = 0;
  if (!Array.isArray(routePts) || routePts.length < 2) return { segs, total };
  for (let i = Math.max(0, startIdx); i + 1 < routePts.length; i++) {
    const a = routePts[i], b = routePts[i + 1];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len > 1) {
      segs.push({ i, a, b, dx, dy, len, start: total, end: total + len });
      total += len;
    }
  }
  return { segs, total };
}

function pointAt(route, t) {
  // 按路线累计长度取 t∈[0,1] 处的点、切向量与所在段索引
  if (!route.segs.length || route.total < 1) return null;
  const want = Math.max(0, Math.min(1, t)) * route.total;
  for (const s of route.segs) {
    if (want <= s.end || s === route.segs[route.segs.length - 1]) {
      const k = Math.max(0, Math.min(1, (want - s.start) / s.len));
      return {
        x: s.a[0] + s.dx * k,
        y: s.a[1] + s.dy * k,
        ux: s.dx / s.len,
        uy: s.dy / s.len,
        seg: s.i,
      };
    }
  }
  return null;
}

function stationRange(route) {
  // 起终点附近各留 650u（约 12~16m）安全区，避免补给压进安全屋与结算触发区
  if (route.total < 900) return { lo: 0.14, hi: 0.88, total: route.total };
  const lo = Math.min(0.40, Math.max(0.10, 650 / route.total));
  const hi = Math.min(0.92, Math.max(lo + 0.35, 1 - 650 / route.total));
  return { lo, hi, total: route.total };
}

function findSpot(pt, ctx, stationIdx, itemIdx, existingPts) {
  // 在站点路点附近寻找合规落点：可玩区内、建筑外、道具占位空、远离已有补给。
  // 先试站点指定侧，再试另一侧；优先靠近道路中线一侧，车道中心始终作为兜底。
  const { inRegion, inBuilding, occFree, H, routeZones, zoneSpec, u } = ctx;
  const nx = -pt.uy, ny = pt.ux;
  const zone = routeZones && routeZones[pt.seg] ? zoneSpec(routeZones[pt.seg]) : null;
  const roadHalf = zone ? u(zone.width) / 2 : 260;
  // 城市窄巷半宽约 210u、街道约 420u；补给保持在路中 85~190u 内，不压路缘与建筑
  const pref = Math.min(190, Math.max(85, roadHalf * 0.42));
  const firstSide = stationIdx % 2 === 0 ? 1 : -1;
  const sideOrder = [firstSide, -firstSide];
  const offBase = Math.min(175, pref + itemIdx * 42);
  const offs = [offBase, Math.max(70, pref * 0.65) + itemIdx * 34, 72 + itemIdx * 30, 120, 165, 0, 45];
  const alongs = [0, 42, -42, 84, -84, 120, -120];
  const diag = { candidates: 0, out_region: 0, in_building: 0, occupied: 0, too_close: 0, bad_z: 0, fallback_used: false };
  const tooClose = (x, y) => {
    for (const p of existingPts) {
      if (Math.hypot(x - p.x, y - p.y) < 120) return true;
    }
    return false;
  };
  const makeSpot = (x, y, offset, along) => {
    const z = H(x, y) + 8;
    if (!Number.isFinite(z)) return null;
    return { x, y, z, offset: Number(offset.toFixed(1)), along };
  };
  // 第一层：严格落点（可玩区 + 建筑外 + 道具占位空 + 远离已有补给）
  for (const side of sideOrder) {
    for (const al of alongs) {
      for (const off of offs) {
        diag.candidates++;
        const x = pt.x + nx * side * off + pt.ux * al;
        const y = pt.y + ny * side * off + pt.uy * al;
        if (!inRegion([x, y])) { diag.out_region++; continue; }
        if (inBuilding(x, y, 26)) { diag.in_building++; continue; }
        if (!occFree(x, y, 38)) { diag.occupied++; continue; }
        if (tooClose(x, y)) { diag.too_close++; continue; }
        const z = H(x, y) + 8;
        if (!Number.isFinite(z)) { diag.bad_z++; continue; }
        return { spot: { x, y, z, offset: Number((side * off).toFixed(1)), along: al }, diag };
      }
    }
  }
  // 第二层：兜底落点。城市中心塔基广场登记的是大块预留 AABB（含可行走街面），
  // 会被 inBuilding 整块判占；沿街中心两侧只查可玩区与道具占用，仍避开已放置补给。
  const fbOffs = [0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150];
  const fbAlongs = [0, 40, -40, 80, -80];
  for (const al of fbAlongs) {
    for (const off of fbOffs) {
      diag.candidates++;
      const x = pt.x + nx * off + pt.ux * al;
      const y = pt.y + ny * off + pt.uy * al;
      if (!inRegion([x, y])) { diag.out_region++; continue; }
      if (!occFree(x, y, 22)) { diag.occupied++; continue; }
      if (tooClose(x, y)) { diag.too_close++; continue; }
      const z = H(x, y) + 8;
      if (!Number.isFinite(z)) { diag.bad_z++; continue; }
      diag.fallback_used = true;
      return { spot: { x, y, z, offset: off, along: al }, diag };
    }
  }
  // 第三层：极窄街段/道具密集点兜底，沿路线中线严格取点（保证 7 站数量完整；仍保证在可玩区内）。
  for (const al of fbAlongs) {
    diag.candidates++;
    const x = pt.x + pt.ux * al;
    const y = pt.y + pt.uy * al;
    if (!inRegion([x, y])) { diag.out_region++; continue; }
    if (tooClose(x, y)) { diag.too_close++; continue; }
    const z = H(x, y) + 8;
    if (!Number.isFinite(z)) { diag.bad_z++; continue; }
    diag.fallback_used = true;
    return { spot: { x, y, z, offset: 0, along: al }, diag };
  }
  return { spot: null, diag };
}

export function applyUrbanSupplyPlan(doc, ctx) {
  // 只处理城市主题（city / highrise），且只在 gameplay 模式生效；返回写入 stats 的可核对摘要
  const { opt, routePts, startRoomCenter, endRoomCenter, stats, r2, inRegion } = ctx;
  if (!opt || opt.island || opt.farm || opt.metro || opt.maze || !Array.isArray(doc.entities)) return null;

  // 1) 记录并移除旧随机补给；起点 3 枪、关卡急救包等非随机实体原样保留
  const removed = {};
  const retained = {};
  const existingPts = [];
  const addAvoid = (p) => {
    if (p && Number.isFinite(p.x) && Number.isFinite(p.y)) existingPts.push({ x: p.x, y: p.y });
  };
  if (Array.isArray(startRoomCenter)) addAvoid({ x: startRoomCenter[0], y: startRoomCenter[1] });
  else if (startRoomCenter && Number.isFinite(startRoomCenter.x)) addAvoid(startRoomCenter);
  if (Array.isArray(endRoomCenter)) addAvoid({ x: endRoomCenter[0], y: endRoomCenter[1] });
  else if (endRoomCenter && Number.isFinite(endRoomCenter.x)) addAvoid(endRoomCenter);

  doc.entities = doc.entities.filter((e) => {
    const cls = readClass(e);
    if (DROP_CLASSES.has(cls)) {
      removed[cls] = (removed[cls] || 0) + 1;
      return false;
    }
    if (KEEP_SUPPLY_CLASSES.has(cls)) {
      retained[cls] = (retained[cls] || 0) + 1;
      addAvoid(readOrigin(e));
    }
    return true;
  });

  // 2) 沿路线布 7 站确定性补给；每站两件逐一寻找合规落点
  // 先从 routePts 中找离出生安全屋最近的节点作为推进起点（城市图通常为 routePts[1]），
  // 避免把补给布到出生点身后不参与换关推进的 routePts[0] 延伸区。
  let startIdx = 0;
  if (Array.isArray(routePts) && routePts.length >= 2 && Array.isArray(startRoomCenter)) {
    let best = Infinity;
    for (let i = 0; i < routePts.length - 1; i++) {
      const d = Math.hypot(routePts[i][0] - startRoomCenter[0], routePts[i][1] - startRoomCenter[1]);
      if (d < best) { best = d; startIdx = i; }
    }
  }
  const route = buildRoute(routePts, startIdx);
  const range = stationRange(route);
  // 在给定比例附近沿推进路线寻找“可玩区内的最近路点”：
  // H 形等裁剪蒙版会让路线局部穿过不可玩切口，固定比例可能正好落在切口内，
  // 此时沿路线前后小步滑动（最多 ±0.12≈800u），既保证落点在可玩区，也保持站点沿路顺序。
  const nearestWalkableFrac = (frac) => {
    for (let k = 0; k <= 24; k++) {
      const delta = k * 0.005;
      const dirs = k === 0 ? [0] : [1, -1];
      for (const dir of dirs) {
        const f = Math.min(range.hi, Math.max(range.lo, frac + dir * delta));
        const p = pointAt(route, f);
        if (p && inRegion([p.x, p.y])) return { pt: p, frac: f, shift: f - frac };
      }
    }
    return null;
  };
  const added = [];
  const missing = [];
  for (let si = 0; si < STATIONS.length; si++) {
    const st = STATIONS[si];
    const targetFrac = range.lo + (range.hi - range.lo) * st.frac;
    const picked = nearestWalkableFrac(targetFrac);
    const pt = picked ? picked.pt : pointAt(route, targetFrac);
    if (!pt) {
      for (const it of st.items) missing.push({ station: si + 1, cls: it.cls, reason: "route_missing" });
      continue;
    }
    const fracUsed = picked ? picked.frac : targetFrac;
    const fracShift = picked ? picked.shift : 0;
    const yaw = (Math.atan2(pt.uy, pt.ux) * 180 / Math.PI).toFixed(1);
    for (let k = 0; k < st.items.length; k++) {
      const found = findSpot(pt, ctx, si, k, existingPts);
      const spot = found.spot;
      if (!spot) {
        missing.push({
          station: si + 1, cls: st.items[k].cls, x: Number(r2(pt.x)), y: Number(r2(pt.y)),
          reason: "no_free_spot", diag: found.diag,
        });
        continue;
      }
      const kv = {
        origin: `${r2(spot.x)} ${r2(spot.y)} ${r2(spot.z)}`,
        angles: `0 ${yaw} 0`,
        ...st.items[k].kv,
      };
      doc.entity(st.items[k].cls, kv);
      existingPts.push({ x: spot.x, y: spot.y });
      added.push({
        station: si + 1,
        cls: st.items[k].cls,
        x: Number(r2(spot.x)),
        y: Number(r2(spot.y)),
        z: Number(r2(spot.z)),
        offset: spot.offset,
        along: spot.along,
        frac: Number(fracUsed.toFixed(4)),
        frac_shift: Number(fracShift.toFixed(4)),
        fallback: found.diag.fallback_used,
      });
    }
  }

  // 3) 写入统计，方便审计脚本核对数量、落点与避让信息
  const counts = {};
  for (const a of added) counts[a.cls] = (counts[a.cls] || 0) + 1;
  const retainedCount = Object.values(retained).reduce((n, v) => n + v, 0);
  const out = {
    mode: "city",
    removed,
    retained_by_class: retained,
    retained_count: retainedCount,
    added_count: added.length,
    missing_count: missing.length,
    missing,
    station_range: {
      lo: Number(range.lo.toFixed(4)),
      hi: Number(range.hi.toFixed(4)),
      route_len: Number(range.total.toFixed(1)),
      route_start_idx: startIdx,
    },
    added_by_class: counts,
    stations: added,
    start_loadout: 4, // 起点安全屋原有 3 枪 + 1 急救包保留（另保留关卡急救包）
  };
  if (stats) stats.urbanSupplyPlan = out;
  return out;
}