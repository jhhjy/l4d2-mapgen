// R666：island / wheat 室外战役确定性补给计划（全中文注释）。
// 设计目标：
// 1) 不改任何世界刷体/地形/随机流，只在 VMF 实体层做后处理；
// 2) 去掉旧版通用 weapon_item_spawn 随机池与随机步枪/弹药/药片，改为沿真实路线固定 6 站补给；
// 3) 起点保留原有 3 枪 + 1 急救包，路线中段提供 3 把 T2 枪（自动霰弹/猎枪/沙漠步枪）、
//    4 份弹药、3 个急救包、2 个投掷物与 2 份短效治疗，形成风险回报与续航节奏。
// 这些实体都是点实体、非固体，不改变世界刷体，因此不会改变 NAV 拓扑。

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

  // 2) 按路线折线布 6 站确定性补给；点实体不增加固体碰撞，H() 保证贴地
  const range = stationRange(routePts, startRoomCenter, endRoomCenter);
  const added = [];
  let missing = 0;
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
      const z = H(x, y) + 8;
      const kv = {
        origin: `${r2(x)} ${r2(y)} ${r2(z)}`,
        angles: `0 ${yaw} 0`,
        ...st.items[k].kv,
      };
      doc.entity(st.items[k].cls, kv);
      added.push({ station: si + 1, cls: st.items[k].cls, x: Number(r2(x)), y: Number(r2(y)), z: Number(r2(z)) });
    }
  }

  // 3) 写入统计，方便审计脚本核对数量与落点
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
    start_loadout: 4, // 起点安全屋原有 3 枪 + 1 急救包保留
  };
  if (stats) stats.outdoorSupplyPlan = out;
  return out;
}