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
// 【R671】city/highrise 起点 3 枪改为原生世界武器实体（weapon_smg / weapon_pumpshotgun / weapon_pistol），
// 与 metro 口径一致；旧 *_spawn 类名保留以兼容历史版本统计读取。
const KEEP_SUPPLY_CLASSES = new Set([
  "weapon_smg_spawn",
  "weapon_pumpshotgun_spawn",
  "weapon_pistol_spawn",
  "weapon_smg",
  "weapon_pumpshotgun",
  "weapon_pistol",
  "weapon_first_aid_kit_spawn",
]);

// 【R669】各类补给世界模型的 hull_min.z（从本机 pak01 VPK 内 MDL studiohdr 偏移 104 实读，单位 u，带符号）。
// 贴地口径：origin.z = 可行走顶面 z - hull_min.z + 0.25（0.25u 防共面），
// 让模型碰撞盒底面刚好落在真实路面/广场顶面上，而不是统一用 H+8 导致悬空或埋入路面。
// 【R697】导出以下贴地辅助给 outdoor_supplies 复用（海岛高架路面不能只信 H() 地形高度）
export const SUPPLY_HULL_MIN_Z = {
  weapon_ammo_spawn: -1.16,
  weapon_first_aid_kit_spawn: -0.18,
  weapon_pain_pills_spawn: -0.25,
  weapon_adrenaline_spawn: -0.46,
  weapon_pipe_bomb_spawn: -4.90,
  weapon_molotov_spawn: -5.25,
  weapon_autoshotgun: -2.29,
  weapon_hunting_rifle: -1.89,
  weapon_rifle_desert: -5.33,
  weapon_smg_spawn: -5.60,
  weapon_pumpshotgun_spawn: -3.04,
  weapon_pistol_spawn: -1.92,
  // 【R671】原生世界武器实体与旧 spawner 共用同一世界模型，hull_min.z 沿用同值
  weapon_smg: -5.60,
  weapon_pumpshotgun: -3.04,
  weapon_pistol: -1.92,
};
export const SUPPLY_GROUND_EPS = 0.25;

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

// 【R669b】按模型名估算道具的水平占位半径（u）。道具不在 coord2map 的 occ 占位表里
// （街景道具/车辆/花池多为后置点实体），若只查 occFree 会把补给放进报刊亭、垃圾桶、
// 沙袋甚至车厢内部（R669 首轮静态邻近审计实测最小中心距仅 4.0u）。这里只做保守圆盘估算，
// 宁可让补给换一个候选点，也不允许穿模。
const PROP_RADIUS_RULES = [
  [/props_vehicles\//i, 145],                         // 轿车/皮卡/警车：车身长边半对角线保守值
  [/wood_pallet/i, 58],                               // 木托盘（含碎托盘堆）
  [/concretebags/i, 62],                              // 沙袋堆
  [/newspaper_dispensers/i, 46],                      // 报刊亭
  [/garbage_can/i, 36],                               // 垃圾桶
  [/dumpster/i, 90],                                  // 垃圾箱
  [/highway_barrel/i, 32],                            // 公路油桶
  [/oil_drum/i, 32],
  [/orange_cone/i, 18],                               // 锥桶
  [/firehydrant/i, 20],                               // 消防栓
  [/mail_dropbox/i, 36],
  [/electrical_box/i, 38],
  [/street_lamp|trafficlight/i, 22],                  // 灯杆/信号灯杆
  [/bollards_512/i, 96],                              // 一排防撞柱
  [/barricade/i, 84],
  // 【R672】花池家族有三档长度（128/256 方槽与 192/320 长槽），此前只匹配 128，
  //   导致 c2 站3 止痛药落在 planter001_192 碰撞体内部（中心距 87.2u < 96+38），
  //   主机传送到落点后被抬到花池顶 517.5u、+use 永远打不到 500.5u 的实体。
  //   192 型单独按 120 半径（含池沿与玩家活动外扩）避让：96 时下一个候选 (1185.03,-22.77)
  //   落在旧 NAV 斜坡楔块（z500→517.5，点高 508.8）上，仍会顶起主机；120 后改落
  //   (1212.07,-58.74)，NAV 平整 z500 且距最近道具 109.2u，离线核验安全。
  //   同规则在 highrise/city c1 站3 会把止痛药从距 192 花池 154.5u 的落点移到 183.5u 落点，
  //   离线核对新点 NAV 更平整（area_z=440.03，|dz|=0.03u vs 旧 2.8u），属正向避让。
  //   128 型保持既有 96 半径不动。
  [/planter001_(256|320)/i, 160],                     // 长花池（256/320）
  [/planter001_128/i, 96],                            // 花池（128）保持既有半径
  [/planter001_192/i, 120],                           // 花池（192）独立取 120 保守半径
  [/bench/i, 72],                                     // 长椅
  [/shopping_cart/i, 40],
  [/booth02/i, 84],
  [/tire001/i, 26],
  [/plasticcrate|static_crate_40/i, 32],
  [/mall_big_plant|mall_bigleaves_plant/i, 62],       // 大型盆栽
  [/urban_bush|mall_grass_bush/i, 46],                // 灌木
  [/handrail/i, 48],
  [/coffee_table/i, 50],
  [/ac_outdoor/i, 40],
  [/chair/i, 30],
  [/computer_monitor/i, 18],
];

function propRadiusFor(model) {
  // 返回模型保守占位半径；未列出的道具按 32u 小件处理，避免漏掉未知碰撞体。
  for (const [rx, r] of PROP_RADIUS_RULES) if (rx.test(model)) return r;
  return 32;
}

// 【R669b】扫描 doc.entities 里全部 prop_* 实体，产出带半径的占位圆盘表。
// 只读取 classname/origin/model，不修改实体；func_detail 等刷体实体不在此列。
function collectPropObstacles(doc) {
  const out = [];
  for (const e of doc.entities || []) {
    const cls = readClass(e);
    if (!cls.startsWith("prop_")) continue;
    const origin = readOrigin(e);
    if (!origin) continue;
    const m = /"model"\s+"([^"]+)"/.exec(e);
    const model = m ? m[1] : "";
    out.push({ x: origin.x, y: origin.y, z: origin.z, r: propRadiusFor(model), model, cls });
  }
  return out;
}

// 【R669】从一段 VMF 文本中拆出全部 solid 块（用于 func_detail 实体内部刷体）。
// 说明：VmfDoc.solids 只存 world 刷体，而 R603 之后的城市路面/广场大量刷体在 func_detail 里，
// 只看 world 会漏掉真正可行走面，因此必须连同 doc.entities 中的 func_detail 一并解析。
function extractSolidBlocks(text) {
  const out = [];
  const re = /^[ \t]*solid[ \t]*$/gm;
  let m;
  while ((m = re.exec(text))) {
    const brace = text.indexOf("{", m.index + m[0].length);
    if (brace < 0) break;
    let depth = 0, end = -1;
    for (let i = brace; i < text.length; i++) {
      const c = text[i];
      if (c === "{") depth++;
      else if (c === "}") {
        depth--;
        if (depth === 0) { end = i + 1; break; }
      }
    }
    if (end < 0) break;
    out.push(text.slice(brace, end));
    re.lastIndex = end;
  }
  return out;
}

// 【R669】解析一把刷子为平面半空间集合：外法向 n = -cross(p2-p1, p3-p1)（与 vmf.mjs 写出顺序一致）。
// 同时记录面材质，供落点审计区分真实路面与装饰/工具面。
function parseBrushPlanes(solidText) {
  const planes = [];
  const re = /"plane"\s+"\(([^)]+)\)\s+\(([^)]+)\)\s+\(([^)]+)\)"[\s\S]{0,240}?"material"\s+"([^"]+)"/g;
  let m;
  while ((m = re.exec(solidText))) {
    const a = m[1].trim().split(/\s+/).map(Number);
    const b = m[2].trim().split(/\s+/).map(Number);
    const c = m[3].trim().split(/\s+/).map(Number);
    if (a.length < 3 || b.length < 3 || c.length < 3) continue;
    if (![...a, ...b, ...c].every(Number.isFinite)) continue;
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const L = Math.hypot(nx, ny, nz);
    if (L < 1e-9) continue;
    // VMF 平面三点顺序使叉积朝内，取反得到外法向；点位于所有外法向平面负侧即刷体内部。
    nx = -nx / L; ny = -ny / L; nz = -nz / L;
    planes.push({ px: a[0], py: a[1], pz: a[2], nx, ny, nz, mat: m[4] });
  }
  if (planes.length < 4) return null;
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
  for (const p of planes) {
    if (p.px < x0) x0 = p.px; if (p.px > x1) x1 = p.px;
    if (p.py < y0) y0 = p.py; if (p.py > y1) y1 = p.py;
    if (p.pz < z0) z0 = p.pz; if (p.pz > z1) z1 = p.pz;
  }
  return { planes, x0, y0, z0, x1, y1, z1 };
}

// 【R669】构建全图刷体表（world + func_detail），只在每次补给落点抬升时构建一次。
export function collectDocSolids(doc) {
  const solids = [];
  const take = (txt) => {
    const b = parseBrushPlanes(txt);
    if (b) solids.push(b);
  };
  for (const s of doc.solids || []) take(s);
  for (const e of doc.entities || []) {
    if (!/^[ \t]*solid[ \t]*$/m.test(e)) continue;
    for (const sb of extractSolidBlocks(e)) take(sb);
  }
  return solids;
}

// 【R669】判断点是否在刷体内部（外法向半空间交集，容差 1u 抵消浮点误差）。
function pointInsideBrush(b, x, y, z) {
  for (const p of b.planes) {
    const d = p.nx * (x - p.px) + p.ny * (y - p.py) + p.nz * (z - p.pz);
    if (d > 1.0) return false;
  }
  return true;
}

// 【R669】查询 (x,y) 处、高度落在 [zLo,zHi] 内的最高上表面，返回 { z, mat } 或 null。
export function topSurfaceInRange(solids, x, y, zLo, zHi, matFilter = null) {
  let best = null;
  for (const b of solids) {
    if (x < b.x0 - 1 || x > b.x1 + 1 || y < b.y0 - 1 || y > b.y1 + 1) continue;
    if (b.z1 + 1 < zLo || b.z0 - 1 > zHi) continue;
    for (const p of b.planes) {
      if (p.nz <= 1e-4) continue; // 只考虑朝上的顶面
      // 【R697】可选材质过滤：户外机关需排除 TOOLS/* 触发/裁剪体积顶面，只保留真实可走刷体面
      if (matFilter && !matFilter(p.mat || "")) continue;
      const z = p.pz - (p.nx * (x - p.px) + p.ny * (y - p.py)) / p.nz;
      if (z < zLo || z > zHi) continue;
      if (!pointInsideBrush(b, x, y, z)) continue;
      if (!best || z > best.z) best = { z, mat: p.mat };
    }
  }
  return best;
}

// 【R669】补给实体统一竖向拍面：
// 1) 不改变任何 XY、站点顺序、随机流、刷体、灯光与实体 id；
// 2) 若 origin 被最终路面/高架广场/斑马线刷体盖住（上方 0~64u 内有顶面），取该真实顶面；
// 3) 否则取 origin 下方 128u 内最高顶面（如屋顶急救包，按真实楼板高度贴地而不是悬空 8u）；
// 4) 目标高度 = 真实顶面 - 模型 hull_min.z + 0.25u，按类贴地而非一律 top+8；
// 5) 找不到上下表面的保持原状并记入 unresolved，绝不猜坐标。
function snapUrbanSupplyEntities(doc) {
  const solids = collectDocSolids(doc);
  const adjusted = [];
  const unchanged = [];
  const unresolved = [];
  let scanned = 0;
  for (let i = 0; i < doc.entities.length; i++) {
    const e = doc.entities[i];
    const cls = readClass(e);
    // 只处理已知贴地偏移的 weapon_* 补给；其他点实体一律不动。
    if (!(cls in SUPPLY_HULL_MIN_Z)) continue;
    const origin = readOrigin(e);
    if (!origin) continue;
    const m = /"origin"\s+"([^"]+)"/.exec(e);
    if (!m) continue;
    scanned++;
    const hullMin = SUPPLY_HULL_MIN_Z[cls];
    // 先查 origin 上方 64u 内是否有刷体顶面（埋地/埋入高架广场），再查下方 128u 内最高面。
    let surf = topSurfaceInRange(solids, origin.x, origin.y, origin.z + 0.05, origin.z + 64);
    if (!surf) surf = topSurfaceInRange(solids, origin.x, origin.y, origin.z - 128, origin.z + 0.05);
    if (!surf) {
      unresolved.push({ cls, x: origin.x, y: origin.y, z: origin.z });
      continue;
    }
    const toZ = Math.round((surf.z - hullMin + SUPPLY_GROUND_EPS) * 100) / 100;
    const deltaZ = Math.round((toZ - origin.z) * 100) / 100;
    const rec = {
      cls,
      x: Math.round(origin.x * 100) / 100,
      y: Math.round(origin.y * 100) / 100,
      from_z: Math.round(origin.z * 100) / 100,
      to_z: toZ,
      surface_z: Math.round(surf.z * 100) / 100,
      hull_min_z: hullMin,
      offset_above_surface: Math.round((toZ - surf.z) * 100) / 100,
      delta_z: deltaZ,
      surface_material: surf.mat,
    };
    if (Math.abs(deltaZ) <= 0.05) {
      unchanged.push(rec);
      continue;
    }
    const bits = m[1].trim().split(/\s+/);
    bits[2] = String(toZ);
    doc.entities[i] = e.replace(m[0], `"origin" "${bits.slice(0, 3).join(" ")}"`);
    adjusted.push(rec);
  }
  return {
    scanned,
    adjusted_count: adjusted.length,
    unchanged_count: unchanged.length,
    unresolved_count: unresolved.length,
    items: adjusted,
    unchanged,
    unresolved,
  };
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
  // 【R669b】offset=0（道路中心/车道中线）从原第 6 位挪到末位：只有在两侧 45~165u
  // 全部被占时才允许落中线，避免道具避让触发后直接把补给塞到车道中央。
  const offs = [offBase, Math.max(70, pref * 0.65) + itemIdx * 34, 72 + itemIdx * 30, 120, 165, 45, 0];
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
  // 【R669b】兜底层顺序修正：先试道路中线两侧 ±30~±180（由近及远），把 offset=0 的车道中心
  // 挪到最后；R669b 实测 fbOffs 原来以 0 开头，道具避让一旦触发就优先把补给放到路中央，
  // 使 c3 中线落点从 4 件涨到 7 件。车道中心只作最后兜底，与"不占车道"的落点原则一致。
  const fbOffs = [30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180, -180, 0];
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
    if (!occFree(x, y, 22)) { diag.occupied++; continue; }
    if (tooClose(x, y)) { diag.too_close++; continue; }
    const z = H(x, y) + 8;
    if (!Number.isFinite(z)) { diag.bad_z++; continue; }
    diag.fallback_used = true;
    return { spot: { x, y, z, offset: 0, along: al }, diag };
  }
  // 【R669b】第四层：道具密集街口网格兜底。当三层候选都被后置道具圆盘占满
  // （R669b 实测 c2 站 4 弹药 158 个候选全被占）时，在站点周围 320u 内按 25u 网格
  // 由近到远搜索第一个合规点，保证 7 站 14 件不因街景道具而缺件。
  const gridStep = 25, gridMax = 320;
  const gridCands = [];
  for (let gx = -gridMax; gx <= gridMax; gx += gridStep) {
    for (let gy = -gridMax; gy <= gridMax; gy += gridStep) {
      const d = Math.hypot(gx, gy);
      if (d > 1 && d <= gridMax) gridCands.push({ gx, gy, d });
    }
  }
  gridCands.sort((a, b) => a.d - b.d || a.gx - b.gx || a.gy - b.gy);
  for (const c of gridCands) {
    diag.candidates++;
    const x = pt.x + c.gx, y = pt.y + c.gy;
    if (!inRegion([x, y])) { diag.out_region++; continue; }
    if (!occFree(x, y, 22)) { diag.occupied++; continue; }
    if (tooClose(x, y)) { diag.too_close++; continue; }
    const z = H(x, y) + 8;
    if (!Number.isFinite(z)) { diag.bad_z++; continue; }
    diag.fallback_used = true;
    const off = c.gx * nx + c.gy * ny; // 投影到路线法向/切向，保持站点统计可读
    const al = c.gx * pt.ux + c.gy * pt.uy;
    return { spot: { x, y, z, offset: Number(off.toFixed(1)), along: Number(al.toFixed(1)) }, diag };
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
  // 【R669b】把后置街景道具接入占位判定：先查原 occ 表，再查带半径的道具圆盘；
  // 这样 findSpot 三层候选（含兜底层）都会避开报刊亭/车辆/花池等真实碰撞体。
  const propObs = collectPropObstacles(doc);
  let propRejectCandidates = 0;
  const baseOccFree = ctx.occFree;
  const propAwareOccFree = (x, y, r) => {
    if (!baseOccFree(x, y, r)) return false;
    const zRef = ctx.H(x, y) + 8;
    const rp = Math.max(r, 38); // 兜底层 r=22 也强制保留 38u 玩家/武器活动半宽
    for (const p of propObs) {
      if (Math.abs(p.z - zRef) > 180) continue; // 只比较同一高度层的道具（±180u）
      if (Math.hypot(p.x - x, p.y - y) < p.r + rp) { propRejectCandidates++; return false; }
    }
    return true;
  };
  const spotCtx = { ...ctx, occFree: propAwareOccFree };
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
      const found = findSpot(pt, spotCtx, si, k, existingPts);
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

  // 2.5【R669】统一把全部 weapon_* 补给竖向拍到真实顶面：按模型 hull_min 逐类贴地，
  // 解决 R668 全图补给埋入 ROAD_LIFT(20) 路面 / 高架广场 32u 的穿模问题；只改 origin 的 z。
  const snap = snapUrbanSupplyEntities(doc);
  for (const a of added) {
    const hit = snap.items.find((it) => Math.abs(it.x - a.x) <= 0.02 && Math.abs(it.y - a.y) <= 0.02);
    if (hit) a.z = hit.to_z;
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
    // 【R669b】道具占位避让审计：索引的 prop_* 数量与因贴近道具被拒的候选点数
    prop_avoidance: {
      props_indexed: propObs.length,
      reject_candidates: propRejectCandidates,
    },
    // 【R669】竖向拍面审计：adjusted_count 为修正过 z 的补给数（含埋地抬升与屋顶悬空下调），
    // unchanged 为已正确贴地的，unresolved 为上下都找不到顶面的（应为 0）。
    surface_snap: {
      scanned: snap.scanned,
      adjusted_count: snap.adjusted_count,
      unchanged_count: snap.unchanged_count,
      unresolved_count: snap.unresolved_count,
      items: snap.items,
      unchanged: snap.unchanged,
      unresolved: snap.unresolved,
    },
  };
  if (stats) stats.urbanSupplyPlan = out;
  return out;
}

// 【R696】城市双战役（city / highrise）街道「应急信号塔」守点机关布点。
// 设计约束（采纳 R696 只读学习线平衡评审，红线优先于“贴近路线中点”）：
// 1) 只追加点实体与 VScript 挂载，不增加任何世界刷体/碰撞体，NAV 与主路径零改动；
// 2) 逐图扫描路线候选锚点，硬约束“完成后 512u 最大聚集 ≤6”（R661-10/R670 红线）与
//    4 件奖励散布半径 ≤120u；无合格候选直接抛错终止生成，禁止悄悄交付破线机关；
// 3) 4 件奖励复用已验证 hull_min 的补给类（自动霰弹/弹药/急救包/管雷）与统一贴地拍面，
//    在锚点周边 120u 紧凑落位并避开既有补给/街景道具/建筑；
// 4) 输出完整 stats（锚点、候选数、基线/完成后聚集、最近/次近补给站距、奖励落点）供审计。
export function addUrbanHoldoutMechanism(doc, ctx, plan) {
  const { opt, routePts, H, inRegion, startRoomCenter, endRoomCenter, stats, r2 } = ctx;
  if (!opt || opt.island || opt.farm || opt.metro || opt.maze || !Array.isArray(doc.entities)) return null;
  if (!plan || !plan.station_range || !Array.isArray(routePts) || routePts.length < 2) {
    throw new Error("[R696] 城市机关缺少补给计划或玩法路线，无法确定锚点");
  }
  const route = buildRoute(routePts, plan.station_range.route_start_idx || 0);
  const range = stationRange(route);
  const targetFrac = 0.575;
  const REWARD_SCATTER_MAX = 120;

  // 1) 记录当前 VMF 中全部 weapon_* 补给点（含起点 3 枪、关卡急救包与 7 站 14 件），
  //    作为 512u 聚集红线基线、奖励避让与既有补给距离统计的统一口径。
  const baselinePts = [];
  for (const e of doc.entities) {
    const cls = readClass(e);
    if (!cls || !cls.startsWith("weapon_")) continue;
    const o = readOrigin(e);
    if (o && Number.isFinite(o.x) && Number.isFinite(o.y)) baselinePts.push({ x: o.x, y: o.y, z: o.z, cls });
  }
  const cluster512 = (pts) => {
    // 与 R661/R670 审计同口径：以每个补给点为圆心，统计 512u 内补给数量（含自身），取最大值。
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
  // 避让点：既有补给 + 起点/终点房中心（防止奖励落进安全屋/换关触发区）
  const avoidPts = baselinePts.map((p) => ({ x: p.x, y: p.y }));
  const addAvoidCenter = (p) => {
    if (Array.isArray(p) && Number.isFinite(p[0]) && Number.isFinite(p[1])) avoidPts.push({ x: p[0], y: p[1] });
    else if (p && Number.isFinite(p.x) && Number.isFinite(p.y)) avoidPts.push({ x: p.x, y: p.y });
  };
  addAvoidCenter(startRoomCenter);
  addAvoidCenter(endRoomCenter);
  const stationPts = (plan.stations || []).map((s) => ({ x: s.x, y: s.y }));
  const distStats = (x, y) => {
    const ds = stationPts.map((p) => Math.hypot(x - p.x, y - p.y)).sort((a, b) => a - b);
    return {
      nearest: ds.length ? Number(ds[0].toFixed(1)) : null,
      second: ds.length > 1 ? Number(ds[1].toFixed(1)) : null,
    };
  };
  const minDistTo = (pts, x, y) => {
    let best = Infinity;
    for (const p of pts) best = Math.min(best, Math.hypot(x - p.x, y - p.y));
    return best;
  };

  // 2) 道具占位半径：与 R667b/R669b 补给计划一致，奖励不压车辆/报刊亭/花池等街景碰撞体
  const propObs = collectPropObstacles(doc);
  const baseOccFree = ctx.occFree;
  const propAwareOccFree = (x, y, r) => {
    if (!baseOccFree(x, y, r)) return false;
    const zRef = H(x, y) + 8;
    const rp = Math.max(r, 32);
    for (const p of propObs) {
      if (Math.abs(p.z - zRef) > 180) continue;
      if (Math.hypot(p.x - x, p.y - y) < p.r + rp) return false;
    }
    return true;
  };

  // 3) 锚点周边 120u 内的紧凑奖励候选偏移（沿路线切向 al / 法向 nr，同心环由近到远）：
  //    半径 0/20/40/60/80/100/120 分层取样，保证确定性且优先靠近锚点，降低 512u 聚集峰值。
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

  // 在给定路线点周围尝试放 4 件紧凑奖励；失败返回 null
  const tryCompactRewards = (pt) => {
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
        if (!inRegion([x, y])) continue;
        if (ctx.inBuilding && ctx.inBuilding(x, y, 22)) continue;
        if (!propAwareOccFree(x, y, 26)) continue;
        if (avoidPts.some((p) => Math.hypot(x - p.x, y - p.y) < 118)) continue;
        if (placed.some((p) => Math.hypot(x - p.x, y - p.y) < 55)) continue;
        found = { x, y, al: off.al, nr: off.nr, dist: Number(Math.hypot(x - pt.x, y - pt.y).toFixed(1)), idx: oi };
        break;
      }
      if (!found) return null;
      placedIdx.add(found.idx);
      placed.push(found);
    }
    return placed;
  };

  // 4) 全路线候选扫描：约束可玩区/建筑外/锚点空位/奖励 4 件可落位/完成后 512u 聚集 ≤6
  const scanned = [];
  const clusterOk = [];
  const fLo = Math.min(range.hi, range.lo + 0.02);
  const fHi = Math.max(range.lo, range.hi - 0.02);
  for (let f = fLo; f <= fHi + 1e-9; f += 0.005) {
    const p = pointAt(route, f);
    if (!p) continue;
    scanned.push(Number(f.toFixed(3)));
    if (!inRegion([p.x, p.y])) continue;
    if (ctx.inBuilding && ctx.inBuilding(p.x, p.y, 26)) continue;
    if (!propAwareOccFree(p.x, p.y, 26)) continue; // 锚点圆心可站立即可，4 件奖励在其 120u 环内另找空位
    const rewardsTry = tryCompactRewards(p);
    if (!rewardsTry) continue;
    const combined = [
      ...baselinePts.map((q) => ({ x: q.x, y: q.y })),
      ...rewardsTry.map((q) => ({ x: q.x, y: q.y })),
    ];
    const clusterAfter = cluster512(combined);
    if (clusterAfter > 6) continue;
    const minSupply = minDistTo(baselinePts, p.x, p.y);
    const scatter = Math.max(...rewardsTry.map((q) => Math.hypot(q.x - p.x, q.y - p.y)));
    if (scatter > REWARD_SCATTER_MAX + 1e-6) continue;
    const score = clusterAfter * 10000
      + Math.abs(f - targetFrac) * route.total * 0.4
      + Math.max(0, 512 + REWARD_SCATTER_MAX - minSupply) * 1.0;
    clusterOk.push({ f, pt: p, rewards: rewardsTry, clusterAfter, minSupply, scatter, score });
  }
  if (!clusterOk.length) {
    throw new Error(`[R696] 路线扫描无合格锚点：扫描 ${scanned.length} 点，无候选同时满足 512u 聚集≤6、奖励散布≤120u、4 件合规落位`);
  }
  clusterOk.sort((a, b) => a.score - b.score || Math.abs(a.f - targetFrac) - Math.abs(b.f - targetFrac));
  const bestCand = clusterOk[0];
  const pt = bestCand.pt;
  const anchorZ = H(pt.x, pt.y) + 36; // 玩家原点参考高度，与 metro_mech_zone / R656 口径一致
  if (!Number.isFinite(anchorZ)) throw new Error(`[R696] 机关锚点高度非法：${pt.x},${pt.y}`);
  const stDist = distStats(pt.x, pt.y);

  // 5) 生成 4 件奖励模板实体（先按 H+8 落位，稍后统一贴地拍面）
  const rewardDefs = [
    { cls: "weapon_autoshotgun", kv: {} },
    { cls: "weapon_ammo_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_first_aid_kit_spawn", kv: { spawnflags: "2", count: "1" } },
    { cls: "weapon_pipe_bomb_spawn", kv: { spawnflags: "2", count: "1" } },
  ];
  const rewards = [];
  const snapItems = [];
  // 仅对新增 4 件奖励做逐件贴地拍面：原有 14+ 件补给已在 applyUrbanSupplyPlan 内拍过面，
  // 绝不可再次全量 snap（重复拍面会把已贴地武器抬到建筑/雨棚顶面，R696 已实证 +58u 回归）。
  const solids = collectDocSolids(doc);
  const tplKv = {
    targetname: "city_mech_tpl",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  };
  for (let k = 0; k < rewardDefs.length; k++) {
    const def = rewardDefs[k];
    const rp = bestCand.rewards[k];
    const z0 = H(rp.x, rp.y) + 8;
    if (!Number.isFinite(z0)) throw new Error(`[R696] 机关奖励 ${k + 1} 高度非法：${rp.x},${rp.y}`);
    const hullMin = SUPPLY_HULL_MIN_Z[def.cls];
    if (hullMin === undefined) throw new Error(`[R696] 机关奖励类 ${def.cls} 缺少 hull_min 常量，拒绝盲放`);
    // 与 R669 贴地口径逐字一致：先查 origin 上方 64u 内埋入顶面，再查下方 128u 内最高顶面
    let surf = topSurfaceInRange(solids, rp.x, rp.y, z0 + 0.05, z0 + 64);
    if (!surf) surf = topSurfaceInRange(solids, rp.x, rp.y, z0 - 128, z0 + 0.05);
    if (!surf) throw new Error(`[R696] 机关奖励 ${k + 1} 在 (${rp.x},${rp.y}) 找不到贴地顶面，拒绝悬空交付`);
    const zTo = Math.round((surf.z - hullMin + SUPPLY_GROUND_EPS) * 100) / 100;
    const nm = `city_mech_reward_${k + 1}`;
    const kv = {
      targetname: nm,
      origin: `${r2(rp.x)} ${r2(rp.y)} ${r2(zTo)}`,
      angles: "0 0 0",
      ...def.kv,
    };
    doc.entity(def.cls, kv);
    tplKv[`Template${String(k + 1).padStart(2, "0")}`] = nm;
    const rec = {
      cls: def.cls,
      x: Number(r2(rp.x)),
      y: Number(r2(rp.y)),
      from_z: Number(r2(z0)),
      to_z: zTo,
      surface_z: Number(r2(surf.z)),
      hull_min_z: hullMin,
      delta_z: Number(r2(zTo - z0)),
      surface_material: surf.mat,
    };
    snapItems.push(rec);
    rewards.push({
      index: k + 1,
      cls: def.cls,
      targetname: nm,
      x: rec.x,
      y: rec.y,
      z: zTo,
      surface_z: rec.surface_z,
      hull_min_z: hullMin,
      delta_z: rec.delta_z,
      offset: rp.nr, // 法向偏移（垂直于路线方向，由路线切向 (-uy, ux) 定义）
      along: rp.al, // 切向偏移（沿路线前进方向）
      dist_from_anchor: rp.dist,
    });
  }

  // 6) 核心点实体：全部挂在锚点附近，不产生任何碰撞体积
  doc.entity("info_target", {
    targetname: "city_mech_zone",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  });
  // 【R700 音效同源缺陷修复】旧写法 spawnflags=0 会让 ambient_generic 开图即自动循环且 m_fActive=true，
  // 导致 VScript 的 PlaySound 输入被 InputPlaySound 的 if(!m_fActive) 守卫吞掉；按本地 L4D2 源码 ambientgeneric.h
  // 改 spawnflags=48（16 START_SILENT 静默起始 + 32 NOT_LOOPING 单次不循环），每次 PlaySound 播一次且播完可再次触发。
  // health 才是音量（0~10，每点 10%），旧 volume="0.8" 键不被 CAmbientGeneric::KeyValue 解析已删除。
  // 主题：城市/高楼「应急信号塔」——激活用周界警报 perimeter_alarm.wav（2.24s 单次衰减，官方 c5m2.Security_alarm / perimeter.Alarm 同源）；
  // 守满解锁用 arena_lights_on_01.wav（2.30s 场馆/塔灯通电亮起声，官方 c2m5.stage_light_on 同源，贴合信号塔恢复供电）。
  // health 按 R700 学习线实测样本 RMS 校准：perimeter_alarm RMS≈0.205 取 5（有效≈0.103，≈旧 alarm1@health4 的 0.118）；
  // arena_lights_on_01 RMS≈0.199 取 4（有效≈0.080；旧 timer_bell@health3 仅 0.035，明显偏轻）。半径沿用 1000/800。
  doc.entity("ambient_generic", {
    targetname: "city_mech_alarm",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    message: "ambient/alarms/perimeter_alarm.wav",
    health: "5", radius: "1000", spawnflags: "48", pitch: "100",
  });
  doc.entity("ambient_generic", {
    targetname: "city_mech_bell",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    message: "ambient/atmosphere/arena_lights_on_01.wav",
    health: "4", radius: "800", spawnflags: "48", pitch: "100",
  });
  doc.entity("env_shake", {
    targetname: "city_mech_shake",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
    amplitude: "7", frequency: "85", duration: "1.4", radius: "900", spawnflags: "1",
  });
  doc.entity("point_servercommand", {
    targetname: "city_mech_cmd",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
  });
  // 信标灯：琥珀=待机，红=守点，绿=完成；rendercolor 必须 4 分量，rendermode=5(Additive)
  // 【R696 实拍修正】原 origin=anchorZ+60 与玩家站立时的眼高（anchorZ+64）几乎重合，
  // 站在守点中心会被加法光晕铺满整屏（city_c1 done 实拍出现大面积绿雾遮挡）；
  // 抬高到 anchorZ+160（约地面以上 196u、眼高上方约 96u），作为悬在街道上空的应急信号灯光球，
  // scale 1.4→1.2 收敛近距占屏，仍保证从街道来向可远远看到并避免遮挡第一人称视野。
  doc.entity("env_sprite", {
    targetname: "city_mech_beacon",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 160)}`,
    model: "sprites/light_glow03.vmt",
    rendermode: "5", rendercolor: "255 160 48 255", renderamt: "255", scale: "1.2", spawnflags: "1",
  });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", {
    targetname: "city_mech_maker",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ)}`,
    EntityTemplate: "city_mech_tpl",
  });
  // 独立 logic_script，与 urban_random.nut 分属两个脚本实体，互不覆盖
  doc.entity("logic_script", {
    targetname: "city_mech_script",
    origin: `${r2(pt.x)} ${r2(pt.y)} ${r2(anchorZ + 32)}`,
    vscripts: "city_gameplay",
  });

  // 7) 仅针对新增 4 件奖励做贴地校验汇总（原有补给不再二次拍面，防止整体抬升回归）
  const adjustedCount = snapItems.filter((it) => Math.abs(it.delta_z) > 0.05).length;
  const unchangedCount = snapItems.length - adjustedCount;
  // 8) 生成后复核 512u 聚集（坐标未变，仍按已落位奖励坐标复算）并写入可审计 stats
  const postCluster = cluster512([
    ...baselinePts.map((q) => ({ x: q.x, y: q.y })),
    ...rewards.map((q) => ({ x: q.x, y: q.y })),
  ]);
  if (postCluster > 6) {
    throw new Error(`[R696] 机关生成后 512u 聚集=${postCluster} 超出红线 6，拒绝交付`);
  }
  const out = {
    enabled: true,
    anchor: {
      x: Number(r2(pt.x)),
      y: Number(r2(pt.y)),
      z: Number(r2(anchorZ)),
      floor_z: Number(r2(anchorZ - 36)),
      frac: Number(bestCand.f.toFixed(4)),
      frac_target: targetFrac,
      frac_shift: Number((bestCand.f - targetFrac).toFixed(4)),
      supply_dist: Number(bestCand.minSupply.toFixed(1)),
      nearest_station_dist: stDist.nearest,
      second_station_dist: stDist.second,
      yaw: Number((Math.atan2(pt.uy, pt.ux) * 180 / Math.PI).toFixed(1)),
      score: Number(bestCand.score.toFixed(1)),
    },
    zone: { shape: "circle", radius: REWARD_SCATTER_MAX, note: "XY 平面圆 r=120u，贴合车道半宽并保留路缘绕行空间" },
    hold_sec: 16,
    leave_reset_sec: 6,
    retry_cd_sec: 8,
    wave_times_sec: [1, 8],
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
    reward_snap: {
      scanned: snapItems.length,
      adjusted_count: adjustedCount,
      unchanged_count: unchangedCount,
      unresolved_count: 0,
      items: snapItems,
    },
  };
  if (stats) stats.urbanHoldoutMechanism = out;
  return out;
}
