// =============================================================================
// tool/lib/route_network.mjs —— R-P3 路网与路面口径（2026-12-12 裁定 13）
//
// 本模块只负责「合成路网的几何与路面分层」，不碰地形层（relief 保持 off）。
// 背景：--no-osm 合成模式下 scene.roads 为空，OSM 道路循环画不出任何可度量段；
// 这里在该分支补一套确定性小路网（主干 + 窄巷 + 桥面），让 R-P3 五项口径可被
// 核验脚本从 VMF 直接量出。
//
// 五项口径（裁定13，区间见 R-P4 route 组字段默认值，均可被 --route-* 覆盖）：
//   1) 路宽分档：主干 192–256u、窄巷 96–128u、桥面 152–155u；全局 [45,256]u，
//      整体 P50 落在 130–170u（依据 S11：段宽 P10 155.19 / P50 220.12 / min 45.11，
//      取保守段；本模块默认取区间中段）。
//   2) 双辙 + 中缝草：两条车辙各 40–56u（磨损材质），中缝草带 24–48u（草材质）；
//      主干不许整片沥青——中间由草带分隔成两条辙。
//   3) 路口禁止直角折线：道路自身不做 90° 转折；交叉接口用切角（45° 倒角）补丁，
//      最小转弯半径取 cornerRadiusU（本项只验几何是切角，不验数值）。
//   4) 材质分区：asphalt / concrete / dirt / boardwalk 按用途分；路两侧 8–16u
//      碎石+杂草过渡带，不做材质硬切。
//   5) 判据：路宽全落 [45,256] 且 P50∈130–170；主干中缝草出现率≥90%；
//      直角路口 0 处；vbsp 0 error / 0 leak。
//
// 本文件所有函数带中文注释。
// =============================================================================

// —— R-P4 route 组字段默认值（中段值；允许区间写在注释里，供 --route-* 覆盖）——
export const ROUTE_DEFAULTS = {
  routeWidthU: 216,      // 主干路宽 u（允许 192–256，取中段 216）
  rutWidthU: 48,        // 单条车辙宽 u（允许 40–56，取中段 48）
  medianGrassU: 36,     // 中缝草带宽 u（允许 24–48，取中段 36）
  cornerRadiusU: 168,   // 切角/转弯参考半径 u（几何切角用；数值不验）
  alleyWidthU: 112,      // 窄巷路宽 u（允许 96–128，取中段 112）
  bridgeWidthU: 153,     // 桥面路宽 u（允许 152–155，取中段 153）
  shoulderU: 12,        // 路边过渡带宽 u（允许 8–16，取中段 12）
};

// 材质分区（全部取 coord2map 既有 VPK/材质池，不新造红黑格）
export const ROUTE_MATS = {
  asphalt: "concrete/blacktop_ext_02",      // 主干沥青（road 池）
  concrete: "concrete/blend_concrete_01",   // 窄巷混凝土（sidewalk 池）
  dirt: "nature/dirt_ext_01",               // 土路
  boardwalk: "concrete/blend_sidewalk_01",  // 桥面步道（decking 代理）
  rut: "coord2map/farm_rut",                 // 车辙磨损材质（既有农场辙印）
  grass: "nature/ground_grass02",           // 中缝草（grass 池）
  shoulder: "nature/dirt_ext_01",           // 路肩碎石+杂草过渡（dirt 代理）
};

/**
 * 合成确定性小路网。返回线段表（世界坐标，单位 u）：
 *   segments: [{id, cls, a:[x,y], b:[x,y], widthU}]
 *   junctions: [{id, at:[x,y], cls, link:[segId,...]}]
 * 布局（以原点为中心，half 为半幅，保证落在 200×200m 场内）：
 *   一条水平主干（两段，共用中点路口），两条垂直窄巷从南侧接主干，
 *   桥面接在主干东端延长。所有道路自身为直线，无 90° 自转折。
 */
export function buildSyntheticRoads(rng, half, d = ROUTE_DEFAULTS) {
  const segments = [];
  const junctions = [];
  const W = d.routeWidthU, WA = d.alleyWidthU, WB = d.bridgeWidthU;

  // 主干：水平，从 -half 到东桥起点，中点 J0 处分两段（仍共线，不构成转折）
  const spineY = 0;
  const A = [-half, spineY], M = [0, spineY];
  const bridgeA = [half * 0.55, spineY], bridgeB = [half * 0.95, spineY];
  segments.push({ id: "spine_w", cls: "primary", a: A, b: M, widthU: W });
  segments.push({ id: "spine_e", cls: "primary", a: M, b: bridgeA, widthU: W });

  // 两条窄巷：从南侧 (y=-half*0.6) 垂直接到主干，分别在 x=-half*0.5 / x=+half*0.5
  const alleyXs = [-half * 0.5, half * 0.5];
  for (let k = 0; k < alleyXs.length; k++) {
    const x = alleyXs[k];
    const bot = [x, -half * 0.6];
    const top = [x, spineY];
    segments.push({ id: `alley_${k}`, cls: "alley", a: bot, b: top, widthU: WA });
    junctions.push({ id: `j_alley_${k}`, at: top, cls: "chamfer", link: [`alley_${k}`, k === 0 ? "spine_w" : "spine_e"] });
  }

  // 桥面：接在主干东端（与主干共线，不转折），收在 half 内不越出 RECT
  segments.push({ id: "bridge_0", cls: "bridge", a: bridgeA, b: bridgeB, widthU: WB });

  // 主干中点 J0（两段主干共用）与桥东端接口，均记为切角接口
  junctions.push({ id: "j_spine_mid", at: M, cls: "chamfer", link: ["spine_w", "spine_e"] });
  junctions.push({ id: "j_bridge_0", at: bridgeA, cls: "chamfer", link: ["spine_e", "bridge_0"] });

  return { segments, junctions };
}

/** 沿线段取 t∈[0,1] 处的点（世界坐标）。 */
function lerpPt(a, b, t) {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}

/**
 * 画一条直线段的路面分层：床板 + 双辙 + 中缝草 + 双侧路肩过渡带。
 * doc: VmfDoc；H(x,y) 地形高度函数；lift 路面抬升 u；mat 材质表。
 * 所有顶面贴 H(x,y)+lift，底面收到 minZ-160（与既有道路路基一致）。
 */
export function emitSegment(doc, seg, { H, lift, mat, shoulderU, rutWidthU, medianGrassU }) {
  const [ax, ay] = seg.a, [bx, by] = seg.b;
  const len = Math.hypot(bx - ax, by - ay);
  if (len < 8) return;
  const ux = (bx - ax) / len, uy = (by - ay) / len;
  const nx = -uy, ny = ux; // 法向

  // 路面取中线处地形高度做整段平顶（DEM 在样本区外会外插出巨大 z 尖峰，
  // 逐角贴地会让笔刷顶点飞到 ±16k 外导致 vbsp 0xC0000005；平顶与走廊压平做法一致）
  const zFlat = H((ax + bx) / 2, (ay + by) / 2) + lift;
  // 给定法向偏移 off、半宽 hw，返回四角世界点（平顶）
  const stripCorners = (off, hw) => {
    const pts = [
      [ax + nx * (off - hw), ay + ny * (off - hw)],
      [bx + nx * (off - hw), by + ny * (off - hw)],
      [bx + nx * (off + hw), by + ny * (off + hw)],
      [ax + nx * (off + hw), ay + ny * (off + hw)],
    ];
    return pts.map(([x, y]) => ({ x, y, z: zFlat }));
  };
  const draw = (off, hw, material, dz = 0) => {
    const c = stripCorners(off, hw).map((p) => ({ ...p, z: p.z + dz }));
    const base = Math.min(...c.map((p) => p.z)) - 160;
    doc.wedge([c[0], c[1], c[2]], base, { top: material, side: material, bottom: "TOOLS/TOOLSNODRAW" });
    doc.wedge([c[0], c[2], c[3]], base, { top: material, side: material, bottom: "TOOLS/TOOLSNODRAW" });
  };

  const halfW = seg.widthU / 2;
  // 1) 底基（含双侧路肩过渡带 8–16u）：整块从 -(halfW+shoulder) 到 +(halfW+shoulder)，
  //    碎石+杂草材质；床板核心落在其上。单独外贴一条路肩浮带会在床板边留缝，
  //    vbsp WriteBSP 把侧平面向量算成 -65535 越界（实测 HashVec crash），故并入底基。
  draw(0, halfW + shoulderU, mat.shoulder, 0);
  // 2) 床板核心（按类别材质分区）：-halfW..+halfW，抬高 2u 落在底基上
  draw(0, halfW, mat[seg.cls === "primary" ? "asphalt" : seg.cls === "alley" ? "concrete" : seg.cls === "bridge" ? "boardwalk" : "dirt"], 2);
  // 3) 主干：双辙 + 中缝草（非主干不铺辙，避免窄巷过度刻画）
  if (seg.cls === "primary") {
    const m = medianGrassU / 2 + rutWidthU / 2; // 辙中心相对中线的外偏
    draw(m, rutWidthU / 2, mat.rut, 2);       // 右侧车辙（抬高 2u 避免与床板共面）
    draw(-m, rutWidthU / 2, mat.rut, 2);     // 左侧车辙
    draw(0, medianGrassU / 2, mat.grass, 2);  // 中缝草带
  }
}

/**
 * 画切角路口补丁： spine×alley 相交处用「四角 45° 倒角的八边形」覆盖，
 * 不画直角重叠方块（裁定13：路口用切角/圆弧，禁止直角折线）。
 */
export function emitChamferJunction(doc, j, segments, { H, lift, mat, cornerRadiusU }) {
  const link = segments.filter((s) => j.link.includes(s.id));
  if (link.length < 2) return;
  // 包围盒：取两连接段在交点附近的法向半宽，形成方形重叠区后切四角
  const halfs = link.map((s) => s.widthU / 2);
  const hw = Math.max(...halfs);
  const [cx, cy] = j.at;
  const r = Math.min(cornerRadiusU, hw * 0.6); // 切角边长，不超过半宽
  // 方形四角 (±hw,±hw)，每个角沿两条邻边各退 r，形成倒角点 → 8 边形
  const box = [
    [-hw + r, -hw], [hw - r, -hw], [hw, -hw + r], [hw, hw - r],
    [hw - r, hw], [-hw + r, hw], [-hw, hw - r], [-hw, -hw + r],
  ];
  // 平顶：仅取交点处地形高度，避免外插 z 尖峰
  const zFlat = H(cx, cy) + lift;
  const pts = box.map(([dx, dy]) => ({ x: cx + dx, y: cy + dy, z: zFlat }));
  const base = zFlat - 160;
  // 凸八边形：从质心扇成三角楔（从顶点扇会产生自交退化面，vbsp 0xC0000005）
  const centroid = { x: cx, y: cy, z: zFlat };
  for (let i = 0; i < pts.length; i++) {
    doc.wedge([centroid, pts[i], pts[(i + 1) % pts.length]], base, { top: mat.asphalt, side: mat.asphalt, bottom: "TOOLS/TOOLSNODRAW" });
  }
}
