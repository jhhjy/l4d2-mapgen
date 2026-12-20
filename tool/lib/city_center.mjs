// tool/lib/city_center.mjs —— R571 城市中心区配景（高层天际线 + 塔楼广场街道家具）
//
// 目标（用户 2026-12-19 反馈“没有一点城市中心的感觉”）：
//   ① 以 T1 地标塔为中心，在半径 1.6–3.6km 级（Source units）空地布置 4–6 栋 33–67m 高层，
//      每栋三段式：裙房（streetwall）+ 主塔（退台）+ 塔冠/机房，材质用游戏自带玻璃幕墙/写字楼立面
//      （coord2map/window_glass、buildings/composite003/005/007、facade_concrete），与塔楼一起形成中心区天际线；
//   ② 塔基人行道环布置行道树/路灯/长椅/花箱（prop_static，solid=0 不干扰 NAV），形成有人气的街道界面。
//
// 约束：
//   - 不消耗 rng（保证城市其他程序化内容与 R570 完全一致，不破坏既有地图布局）；
//   - 候选点必须 inRegion、离路线走廊 ≥760u、不与既有 obstacles 重叠、距塔心 ≥1650u；
//   - 每栋 5 个世界盒 + 4 根转角铝肋 detail + 1 个发光冠灯 = 10 把刷，6 栋共 60 把，控制在 8192 笔刷预算内。

const MAT_GLASS = "coord2map/window_glass";          // 自研深色玻璃幕墙（5×8 窗，uv 0.25）
const MAT_CONC = "coord2map/facade_concrete";        // 自研浅灰写字楼（4×6 窗，uv 0.25）
const MAT_COMP3 = "buildings/composite003";          // 官方写字楼幕墙 A（uv 1.0）
const MAT_COMP5 = "buildings/composite005";          // 官方写字楼幕墙 B（uv 1.0）
const MAT_COMP7 = "buildings/composite007";          // 官方深色玻璃幕墙（uv 1.0）
const MAT_ALU = "coord2map/frame_alu";
const MAT_ROOF = "coord2map/metal_panel";
const MAT_PODIUM = "coord2map/shopfront";
const MAT_LIT = "coord2map/tower_win_lit_cool";
const MAT_WIN = "coord2map/window_glass";        // 【R571j】真玻璃幕墙（带切线法线+phong），替代配楼烘焙窗格贴图
const MAT_WINLIT = "coord2map/window_glass_lit2"; // 部分楼层亮窗变体（自发光），夜景天际线有呼吸
const MAT_CLAD = "coord2map/tower_clad";          // 深炭灰石墨铝板（层间带/竖肋，与 T1 同一材质体系）
const MAT_GLASS_T = "coord2map/curtain_glass";    // 【R571j-v2】真透明玻璃幕墙（$translucent 1 + $nocull 1，与 T1 同款）
const NODRAW = "TOOLS/TOOLSNODRAW";

// 候选配景高层：dx/dy 相对塔心；w/d 主塔平面；h 主塔高（world units，约 33–67m）；
// mat/uv 为立面材质与 uv；ph 裙房高（约 9–13m）。顺序=优先级（先保证近中景，再补远景）。
//   注：实际总高 = 裙房 ph + 主塔 h + 塔冠/机房/冠灯 352u；最高配楼控制在 ~3150u（≈80m），
//   低于 T1 地标塔尖顶 3300u（局部），保证 T1 仍是天际线制高点。
const CANDIDATES = [
  { dx: 2900, dy: -700, w: 680, d: 620, h: 2000, ph: 480, mat: MAT_COMP7, uv: 1.0 },  // 东南：深色玻璃地标配楼 ~72m
  { dx: 1300, dy: 2800, w: 700, d: 640, h: 1850, ph: 460, mat: MAT_GLASS, uv: 0.25 }, // 北偏西：玻璃幕墙 ~68m
  { dx: 4300, dy: 1000, w: 720, d: 640, h: 2300, ph: 500, mat: MAT_COMP5, uv: 1.0 },  // 东北：次高配楼 ~80m
  { dx: 2300, dy: 3700, w: 640, d: 600, h: 1700, ph: 440, mat: MAT_CONC, uv: 0.25 },  // 北：浅灰写字楼 ~63m
  { dx: 4300, dy: 2900, w: 680, d: 620, h: 1800, ph: 460, mat: MAT_GLASS, uv: 0.25 }, // 东北远：玻璃幕墙 ~66m
  { dx: 1800, dy: 1850, w: 600, d: 560, h: 1500, ph: 420, mat: MAT_COMP3, uv: 1.0 },  // 近景：中高层 ~58m
  { dx: 3700, dy: -300, w: 660, d: 600, h: 1650, ph: 440, mat: MAT_COMP7, uv: 1.0 },
  { dx: 1100, dy: 4050, w: 640, d: 600, h: 1450, ph: 420, mat: MAT_COMP5, uv: 1.0 },  // ~56m
  { dx: 3550, dy: 4200, w: 660, d: 620, h: 1700, ph: 440, mat: MAT_COMP3, uv: 1.0 },
  { dx: 4550, dy: 1900, w: 640, d: 600, h: 1450, ph: 420, mat: MAT_GLASS, uv: 0.25 },
  { dx: 1500, dy: 2200, w: 560, d: 520, h: 1300, ph: 400, mat: MAT_CONC, uv: 0.25 },
  { dx: 3300, dy: 2600, w: 600, d: 560, h: 1400, ph: 420, mat: MAT_GLASS, uv: 0.25 },
];

// 塔基广场家具（局部坐标，相对塔心；r 落在人行道环 900–1250u 内、避开南入口中轴）
const TREES = [
  // 南侧（绕开主入口 x=0）
  [-560, -1120], [-280, -1120], [280, -1120], [560, -1120],
  // 北侧
  [-560, 1120], [-280, 1120], [280, 1120], [560, 1120],
  // 东侧
  [1120, -560], [1120, -280], [1120, 280], [1120, 560],
  // 西侧
  [-1120, -560], [-1120, -280], [-1120, 280], [-1120, 560],
];
const LAMPS = [[-1080, -1080], [1080, -1080], [-1080, 1080], [1080, 1080]];
const BENCHES = [[-1000, -80], [-1000, 80], [1000, -80], [1000, 80], [-160, -1010], [160, -1010]];
const PLANTERS = [[-720, -1000], [720, -1000], [-720, 1000], [720, 1000]];

const TREE_MODELS = [
  "models/props_foliage/urban_streettree01_medium.mdl",
  "models/props_foliage/urban_tree01_medium.mdl",
  "models/props_foliage/urban_streettree01.mdl",
  "models/props_foliage/mall_tree_medium01.mdl",
];

/**
 * 生成城市中心区配景高层 + 塔基广场街道家具。
 * @param {object} doc VMF 文档（doc.box / beginDetail / endDetail / entity）
 * @param {object} ctx { tx, ty, gz, RECT, obstacles, H, inRegion, occAt2, routeDist, log }
 * @returns {object} stats.cityCenterCluster
 */
export function buildCityCenterCluster(doc, ctx) {
  const { tx, ty, gz, RECT, inRegion, occAt2, routeDist, log } = ctx;
  const r = (v) => Math.round(v);
  const H = ctx.H;
  const obstacles = ctx.obstacles;
  const placed = [];
  const skipped = [];

  for (const c of CANDIDATES) {
    if (placed.length >= 6) break;
    const x = r(tx + c.dx), y = r(ty + c.dy);
    const half = Math.max(c.w, c.d) / 2;
    const podHalf = half + 150;
    const distTower = Math.hypot(x - tx, y - ty);
    if (distTower < 1650) { skipped.push({ x, y, why: "near-tower" }); continue; }
    if (!inRegion([x, y])) { skipped.push({ x, y, why: "out-region" }); continue; }
    if (x - podHalf < RECT[0] + 60 || x + podHalf > RECT[2] - 60 || y - podHalf < RECT[1] + 60 || y + podHalf > RECT[3] - 60) {
      skipped.push({ x, y, why: "near-border" }); continue;
    }
    const rd = typeof routeDist === "function" ? routeDist(x, y) : Infinity;
    if (rd < 760 + podHalf * 0.35) { skipped.push({ x, y, why: "near-route:" + Math.round(rd) }); continue; }
    const padOcc = podHalf + 40;
    if (occAt2(x, y, padOcc)) {
      const hit = obstacles.find(([a, b, c, d]) => x >= a - padOcc && x <= c + padOcc && y >= b - padOcc && y <= d + padOcc);
      skipped.push({ x, y, why: "occupied:" + (hit ? hit.map((v) => Math.round(v)).join(",") : "?") });
      continue;
    }

    // 取四角地形：基座从最低地形下 120u 起，顶面高过最高地形 2u，保证不悬空、不露根
    let gMin = H(x, y), gMax = H(x, y);
    for (const [qx, qy] of [[x - podHalf, y - podHalf], [x + podHalf, y - podHalf], [x - podHalf, y + podHalf], [x + podHalf, y + podHalf]]) {
      const hz = H(qx, qy); gMin = Math.min(gMin, hz); gMax = Math.max(gMax, hz);
    }
    const gBot = r(gMin - 140);
    const gTop = r(gMax + 2);
    const H1 = Math.round(c.h * 0.66);              // 主塔下段（退台前）
    const H2 = c.h;                                  // 主塔上段顶
    const ph = c.ph;                                 // 裙房高
    // 【R571j】配楼立面去贴图化：主塔四壁统一改 coord2map 真玻璃幕墙（uv 0.05 → 5×8 窗格/1280u，层高≈160u），
    //   并以 tower_clad 层间带 + frame_alu 竖肋做真实三维分段；不再用 build 官方烘焙窗格贴图当整面墙。
    const sideMats = { top: MAT_ROOF, side: MAT_GLASS_T, bottom: NODRAW, uv: 0.18 };
    const bandMats = { top: MAT_ALU, side: MAT_CLAD, bottom: NODRAW, uv: 0.075 };
    const aluMats = { top: MAT_ALU, side: MAT_ALU, bottom: NODRAW, uv: 0.05 };
    const podMats = { top: MAT_ROOF, side: MAT_PODIUM, bottom: NODRAW, uv: 0.25 };

    // ① 裙房（streetwall，约 11–13m）+ 勒脚深色基座（裙房材质区）
    doc.box(r(x - podHalf), r(y - podHalf), gBot, r(x + podHalf), r(y + podHalf), r(gTop + ph), podMats);
    // ② 主塔下段（退台前）
    doc.box(r(x - c.w / 2), r(y - c.d / 2), gTop, r(x + c.w / 2), r(y + c.d / 2), r(gTop + ph + H1), sideMats);
    // ③ 主塔上段（退台：0.78 倍平面）
    const w2 = Math.round(c.w * 0.78), d2 = Math.round(c.d * 0.78);
    doc.box(r(x - w2 / 2), r(y - d2 / 2), r(gTop + ph + H1), r(x + w2 / 2), r(y + d2 / 2), r(gTop + ph + H2), sideMats);
    // ④ 塔冠（0.56 倍平面，铝板收口）
    const w3 = Math.round(c.w * 0.56), d3 = Math.round(c.d * 0.56);
    doc.box(r(x - w3 / 2), r(y - d3 / 2), r(gTop + ph + H2), r(x + w3 / 2), r(y + d3 / 2), r(gTop + ph + H2 + 170), aluMats);
    // ⑤ 屋顶机房/桅杆基座（0.30 倍平面）
    const w4 = Math.round(c.w * 0.30), d4 = Math.round(c.d * 0.30);
    doc.box(r(x - w4 / 2), r(y - d4 / 2), r(gTop + ph + H2 + 170), r(x + w4 / 2), r(y + d4 / 2), r(gTop + ph + H2 + 330), aluMats);

    // ⑥ 四角竖向铝肋（detail，24×24，从裙房顶到主塔顶）：强化竖向线条并遮挡盒子转角
    const fx = c.w / 2, fy = c.d / 2;
    doc.beginDetail();
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        const cx0 = x + sx * fx, cy0 = y + sy * fy;
        doc.box(r(cx0 - 12), r(cy0 - 12), r(gTop + ph), r(cx0 + 12), r(cy0 + 12), r(gTop + ph + H1), aluMats);
      }
    }
    // ⑦ 冠顶发光条（UnlitGeneric，夜里天际线识别点）
    doc.box(r(x - w4 / 2 - 8), r(y - d4 / 2 - 8), r(gTop + ph + H2 + 330), r(x + w4 / 2 + 8), r(y + d4 / 2 + 8), r(gTop + ph + H2 + 352),
      { top: MAT_LIT, side: MAT_LIT, bottom: MAT_LIT, uv: 0.09 });
    // ⑧ 【R571j】真实层间带（每 288u=6.86m 一道深灰铝板，外凸 7u，1 笔刷/道）：
    //   下段（退台前）与上段（0.78 倍平面）分别绕各自平面，形成真实楼板阴影线，配玻璃幕墙不再平面化。
    const zP0 = gTop + ph, zT1 = zP0 + H1, zT2 = zP0 + H2;
    for (let zb = zP0 + 288; zb < zT1 - 80; zb += 288) {
      doc.box(r(x - c.w / 2 - 7), r(y - c.d / 2 - 7), r(zb - 10), r(x + c.w / 2 + 7), r(y + c.d / 2 + 7), r(zb + 10), bandMats);
    }
    doc.box(r(x - c.w / 2 - 9), r(y - c.d / 2 - 9), r(zT1 - 14), r(x + c.w / 2 + 9), r(y + c.d / 2 + 9), r(zT1 + 14), bandMats); // 退台腰线
    for (let zb = zT1 + 288; zb < zT2 - 60; zb += 288) {
      doc.box(r(x - w2 / 2 - 7), r(y - d2 / 2 - 7), r(zb - 10), r(x + w2 / 2 + 7), r(y + d2 / 2 + 7), r(zb + 10), bandMats);
    }
    // ⑧b 【R571j-v2】玻璃后的深色内芯 + 室内发光楼板线：
    //   真透明 curtain_glass 需要背后有可读的进深，否则会看穿到天空/虚空。内芯按上段平面内缩 44u
    //   （下段因此有约 119u 的幕墙进深腔），每层板位藏一圈 UnlitGeneric 冷白灯带，夜里透出楼层光。
    const coreW = w2 - 88, coreD = d2 - 88;
    const coreMats = { top: MAT_CLAD, side: MAT_CLAD, bottom: NODRAW, uv: 0.075 };
    doc.box(r(x - coreW / 2), r(y - coreD / 2), r(zP0 + 2), r(x + coreW / 2), r(y + coreD / 2), r(zT2 - 6), coreMats);
    for (let zg = zP0 + 288; zg < zT2 - 80; zg += 288) {
      doc.box(r(x - coreW / 2 - 4), r(y - coreD / 2 - 4), r(zg - 14), r(x + coreW / 2 + 4), r(y + coreD / 2 + 4), r(zg - 8),
        { top: MAT_LIT, side: MAT_LIT, bottom: MAT_LIT, uv: 0.09 });
    }
    // ⑨ 上段四角铝肋 + 下段侧面中竖肋（每面 2 根，外凸 5u，打断整面玻璃的单调感）
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      const cx0 = x + sx * (w2 / 2), cy0 = y + sy * (d2 / 2);
      doc.box(r(cx0 - 11), r(cy0 - 11), r(zT1), r(cx0 + 11), r(cy0 + 11), r(zT2), aluMats);
    }
    for (const f of [-1, 1]) {
      const mx = x + f * (c.w * 0.28), my = y + f * (c.d * 0.28);
      // 南北面（y=±c.d/2）与东西面（x=±c.w/2）各 2 根中竖肋（只做下段，避免与上段错位）
      doc.box(r(mx - 9), r(y - c.d / 2 - 6), r(zP0), r(mx + 9), r(y - c.d / 2 + 4), r(zT1), aluMats); // 南面
      doc.box(r(mx - 9), r(y + c.d / 2 - 4), r(zP0), r(mx + 9), r(y + c.d / 2 + 6), r(zT1), aluMats); // 北面
      doc.box(r(x - c.w / 2 - 6), r(my - 9), r(zP0), r(x - c.w / 2 + 4), r(my + 9), r(zT1), aluMats); // 西面
      doc.box(r(x + c.w / 2 - 4), r(my - 9), r(zP0), r(x + c.w / 2 + 6), r(my + 9), r(zT1), aluMats); // 东面
    }
    doc.endDetail();

    obstacles.push([r(x - podHalf), r(y - podHalf), r(x + podHalf), r(y + podHalf)]);
    placed.push({ x, y, w: c.w, d: c.d, h: c.h, podiumH: ph, topZ: gTop + ph + H2 + 352, mat: c.mat, gTop });
  }

  // ── 塔基广场街道家具（prop_static，solid=0，只做视觉不干扰 NAV）──
  const ent = (model, lx, ly, lz, yaw, solid = "0") => {
    doc.entity("prop_static", {
      model,
      origin: `${r(tx + lx)} ${r(ty + ly)} ${r(gz + lz)}`,
      angles: `0 ${yaw} 0`, skin: "0", solid,
    });
  };
  let propCount = 0;
  TREES.forEach(([lx, ly], i) => {
    ent(TREE_MODELS[i % TREE_MODELS.length], lx, ly, 2, (i * 73) % 360);
    propCount++;
  });
  LAMPS.forEach(([lx, ly], i) => {
    ent("models/props_urban/streetlight001.mdl", lx, ly, 2, (i * 90) % 360);
    propCount++;
  });
  BENCHES.forEach(([lx, ly], i) => {
    ent("models/props_urban/bench001.mdl", lx, ly, 2, (i % 2 ? 180 : 0) + (lx > 0 ? 90 : -90));
    propCount++;
  });
  PLANTERS.forEach(([lx, ly], i) => {
    ent("models/props_urban/planter001_128.mdl", lx, ly, 2, (i * 90) % 360);
    propCount++;
  });
  // 4 盏广场暖光（落在四角路灯附近，不新增路灯模型；只补光让树/铺装夜间可读）
  for (const [lx, ly] of LAMPS) {
    doc.entity("light", {
      origin: `${r(tx + lx)} ${r(ty + ly)} ${r(gz + 250)}`,
      _light: "255 214 158 150", _distance: "480", _lightHDR: "-1 -1 -1 1",
    });
  }

  const result = {
    method: "R571j-city-center-cluster(glass curtain + band/fins + beacon) + plaza-furniture",
    towers: placed,
    attempted: CANDIDATES.length,
    skipped,
    furniture: { trees: TREES.length, lamps: LAMPS.length, benches: BENCHES.length, planters: PLANTERS.length, props: propCount, lights: LAMPS.length },
    brushEstimate: placed.length * 36,
  };
  if (typeof log === "function") {
    log(`城市中心配景：高层 ${placed.length} 栋（最高 ${Math.max(0, ...placed.map((p) => p.h))}u），广场家具 ${propCount} 件`);
  }
  return result;
}

// 【R578】远景城市幕墙（BOX 剪影）：T1 地标塔位于 playable 矩形西南角（中心距西/南边界仅 ~1300–1550u），
//   从广场东缘向西/向南看会直接看到世界边界外的荒漠地平线（实拍 far_e / far_w / far_se / far_se2）。
//   在世界边界之外（RECT 外，玩家不可达、不参与 NAV/门禁统计）沿西、西南、南三面放 18 栋单盒高楼，
//   用官方 composite 窗格立面贴图（×1.0）+ 深灰顶，底部下沉 300u 埋入地平以下，只作天空线剪影。
//   每栋 1 把世界刷（18 把），不消耗 rng，不改任何可玩区 obstacles。
// 15 栋：西/西南 5（far_w/far_se2）、南 4（far_se/roof 俯瞰）、东南—东 5（far_e/far_se2 东向地平线）、西南远 1。
//   R578 实测每栋 doc.box 在世界编辑后落成 3 个 solid（15 栋 ≈45 solid），加上楼内 +11 → solids ≈8090 < 8192 上限。
const BACKDROP_TOWERS = [
  // 西 / 西南（dx 负、dy 近 0，正对 far_w 机位）
  [-1780, 260, 620, 560, 1500, MAT_COMP7], [-1900, -380, 660, 600, 2100, MAT_COMP5],
  [-2060, 980, 640, 600, 1300, MAT_GLASS], [-2420, 720, 700, 640, 1700, MAT_COMP7],
  [-2520, -260, 640, 620, 2500, MAT_COMP3],
  // 南（dy < -1580，世界 y 越过 -4948 边界）
  [-1120, -1820, 620, 600, 1700, MAT_GLASS], [-420, -1960, 640, 600, 2200, MAT_COMP7],
  [260, -1880, 600, 580, 1450, MAT_COMP5], [-1560, -2080, 640, 600, 2500, MAT_COMP3],
  [-760, -2660, 680, 640, 2800, MAT_COMP5], [1380, -1820, 600, 580, 1650, MAT_COMP3],
  // 东南—东（dx 3400..6200、dy≈-1800..-2600：落在 far_e 东向视锥内且在世界南界之外）
  [2500, -2300, 700, 640, 2700, MAT_COMP7], [4200, -1900, 700, 660, 2400, MAT_COMP5],
  [5200, -2600, 720, 680, 2800, MAT_COMP3], [6200, -1800, 700, 660, 2000, MAT_GLASS],
];

export function buildBackdropSkyline(doc, ctx) {
  const { tx, ty, H, log } = ctx;
  const r = (v) => Math.round(v);
  let n = 0;
  for (const [dx, dy, w, d, h, mat] of BACKDROP_TOWERS) {
    const x = r(tx + dx), y = r(ty + dy);
    const g = r(H(x, y));
    const sideMats = { top: MAT_ROOF, side: mat, bottom: NODRAW, uv: 1.0 };
    doc.box(r(x - w / 2), r(y - d / 2), g - 300, r(x + w / 2), r(y + d / 2), g + h, sideMats);
    n++;
  }
  if (typeof log === "function") log(`远景城市幕墙：${n} 栋单盒剪影（世界边界外，补西/南地平线）`);
  return { towers: n, method: "R578-backdrop-single-box-skyline" };
}