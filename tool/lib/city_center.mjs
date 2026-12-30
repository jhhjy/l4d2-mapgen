// tool/lib/city_center.mjs —— R571 城市中心区配景（高层天际线 + 塔楼广场街道家具）
//
// 目标（用户 2026-12-19 反馈“没有一点城市中心的感觉”）：
//   ① 以 T1 地标塔为中心，在半径 1.6–3.6km 级（Source units）空地布置 4–6 栋 33–67m 高层，
//      每栋三段式：裙房（streetwall）+ 主塔（退台）+ 塔冠/机房，材质用游戏自带玻璃幕墙/写字楼立面
//      （coord2map/window_glass、coord2map/city_comp3/5/7（R611 派生，基贴图来自官方 composite003/005/007）、facade_concrete），与塔楼一起形成中心区天际线；
//   ② 塔基人行道环布置行道树/路灯/长椅/花箱（prop_static，solid=0 不干扰 NAV），形成有人气的街道界面。
//
// 约束：
//   - 不消耗 rng（保证城市其他程序化内容与 R570 完全一致，不破坏既有地图布局）；
//   - 候选点必须 inRegion、离路线走廊 ≥760u、不与既有 obstacles 重叠、距塔心 ≥1650u；
//   - 每栋 5 个世界盒 + 4 根转角铝肋 detail + 1 个发光冠灯 = 10 把刷，6 栋共 60 把，控制在 8192 笔刷预算内。

const MAT_GLASS = "coord2map/window_glass";          // 自研深色玻璃幕墙（5×8 窗，uv 0.25）
const MAT_CONC = "coord2map/facade_concrete";        // 自研浅灰写字楼（4×6 窗，uv 0.25）
const MAT_COMP3 = "coord2map/city_comp3";            // 【R611】官方 composite003 派生幕墙 A（窗格蒙版反射，避免混凝土带噪点；uv 1.0）
const MAT_COMP5 = "coord2map/city_comp5";            // 【R611】官方 composite005 派生幕墙 B（窗格蒙版反射；uv 1.0）
const MAT_COMP7 = "coord2map/city_comp7";            // 【R611】官方 composite007 派生深色玻璃幕墙（窗格蒙版反射；uv 1.0）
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
// 【R585】配楼候选全面重排：旧 R571 的 12 个偏移是相对旧西南角塔心，R584 把塔心迁到 (-1200,1200) 后
//   旧偏移大多落到东北边缘/主路线旁（c1 实测仅 3 栋能落位，且 72–80m 压过 T1）。现按 R584 设计包 §1.2
//   改成 6 个优先地块（按总高从高到低排序，保证次高峰先落位），全部经 check_r585_candidates.py 预检：
//   总高 = 裙房 ph + 主塔 h + 塔冠 352u；6 栋 46–62m，均低于 T1 尖顶 3300u（83.8m），不再出现第二地标。
//   塔心 (-1200,1200) 对应绝对坐标：NE-2(1600,1600) / NW-1(-3400,1400) / NE-1(-400,3200)
//   / SW-1(-3000,-1000) / NW-2(-1800,3200) / SE-1(600,-1000)。
const CANDIDATES = [
  // 【R603-b】新增 pf（裙房层数）与 story（层高 u）：总高 h/ph 保持与 R600 完全一致，
  //   实体裙房高度 = 大堂 244u + (pf-1)×story；6 栋总高 784–1164u（19.9–29.6m），落在研究区间
  //   2–6 层 / 18.75–31.5m（738–1240u），层高 180–192u（4.57–4.88m）落在 3.96–6.88m。
  { name: "NE-2", dx: 2800, dy: 400, w: 760, d: 660, h: 1589, ph: 500, pf: 6, story: 184, mat: MAT_COMP7, uv: 1.0 },   // 东北近：深色玻璃次高峰 62.0m
  { name: "NW-1", dx: -2200, dy: 200, w: 720, d: 640, h: 1471, ph: 460, pf: 5, story: 192, mat: MAT_GLASS, uv: 0.25 }, // 正西：玻璃幕墙 58.0m
  { name: "NE-1", dx: 800, dy: 2000, w: 700, d: 620, h: 1353, ph: 460, pf: 5, story: 184, mat: MAT_COMP5, uv: 1.0 },   // 正北偏东：官幕墙 55.0m
  { name: "SW-1", dx: -1800, dy: -2200, w: 680, d: 620, h: 1176, ph: 440, pf: 4, story: 188, mat: MAT_GLASS, uv: 0.25 }, // 西南：玻璃幕墙 50.0m（主路线南侧）
  { name: "NW-2", dx: -600, dy: 2000, w: 680, d: 600, h: 1097, ph: 440, pf: 4, story: 184, mat: MAT_CONC, uv: 0.25 },  // 正北偏西：浅灰写字楼 48.0m
  { name: "SE-1", dx: 1800, dy: -2200, w: 600, d: 560, h: 1039, ph: 420, pf: 4, story: 180, mat: MAT_COMP3, uv: 1.0 },  // 东南：官幕墙 46.0m（主路与路线交汇外侧）
];

// 【R603-b/c】配楼实体裙房 + 大堂净高规格（与图纸研究 R603 对齐）：
//   - 裙房 2–6 层、总高 18.75–31.5m（738–1240u）；本实现 4–6 层、784–1164u；
//   - 层高 3.96–6.88m（156–271u）；本实现 180–192u；
//   - 首层大堂净高由 144u（3.66m）提至 224u（5.69m），入口门洞高 144u、宽 168u；
//   - 主塔下段从裙房顶起按 0.86 倍平面退台（裙房顶 zPodTop，总高与塔冠位置保持不变）。
const PODIUM_SPEC = Object.freeze({
  minFloors: 2, maxFloors: 6,
  storyMinU: 156, storyMaxU: 271,
  heightMinU: 738, heightMaxU: 1240,
  towerFootprintRatio: 0.86,
  lobbyClearU: 224,      // 5.69m，入口大堂净高
  lobbySlabU: 20,        // 首层顶板厚
  lobbyDoorW: 168,       // 4.27m 入口门洞宽
  lobbyDoorH: 144,       // 3.66m 入口门洞高（骑楼/入口净高下限 144u）
});

// 【R657】现代建筑结构图纸规则二期：在 R603 裙房基础上把“单一大盒”升级为
//   「3 层街墙基座 + 退台上段裙房 + 外露柱网/转换带/屋顶平台栏板」的三段式结构。
//   外部依据（完整引文与 URL 见 reports/r657_modern_architecture_structures.md）：
//   - City of Mississauga Built Form Standards：街墙最小 3 层、最大 5 层，裙房上部退台；
//   - City of Milton Tall Building Guidelines / City of Kelowna：首层最小 4.5m，裙房 2–6 层，塔楼在裙房上退台；
//   - SteelConstruction.info：立面柱距典型 5.4–7.5m，梁柱正交网格；
//   - WBDG UFGS 08 44 00 / 幕墙构造研究：幕墙由竖梃、横档与层间结构支承组成。
//   本规格只在首层大堂顶板 zSlabTop 以上改变体量；大堂地坪/吊顶/玻璃墙/门洞/NAV 地面全部不动。
const R657_STRUCTURE_SPEC = Object.freeze({
  baseFloors: 3,             // 街墙基座含首层大堂共 3 层（依据街墙 3–5 层取低值）
  upperTierRevealU: 6,       // 上段裙房比塔楼下段外皮每侧外凸 6u，形成收边阴影并避免共面
  minBayCount: 2,            // 每立面至少 2 跨，实配按立面长/7.5m 向上取整（约 5.08–7.11m）
  bayMaxSpacingU: Math.round(7.5 * 39.3701), // 立面柱距上限 7.5m（SteelConstruction.info）
  baseColumnU: 24,           // 基座外露柱 24×24u（约 0.61m）
  finU: 16,                  // 上段裙房竖向结构肋 16u（约 0.41m）
  transferBeltH: 36,         // 基座顶转换带/楼板边梁高 36u（约 0.91m）
  transferBeltOut: 14,       // 转换带外挑 14u（约 0.36m）
  parapetH: 44,              // 屋顶平台玻璃栏板+扶手高 44u（约 1.12m，游戏内视觉防护，不宣称规范值）
  parapetGlassU: 6,          // 玻璃栏板厚 6u
  parapetRailU: 8,           // 顶部铝扶手高 8u
});

// 塔基广场家具（局部坐标，相对塔心；北/东/西三面沿用 r=1120 环，南侧受主路限制）
// 【R584】塔心迁至 (-1200,1200) 后，塔基南缘绝对 y=400，主路在 y=0（256u 双车道，路缘 y=±128）；
//   旧的南排树 dy=-1120（绝对 y=80）、南角灯 dy=-1080（绝对 y=120）会落进主路路面！
//   现删除南排 4 棵树，入口两翼改 (±780,-960)（y=240）；南灯改 (±1050,-940)；南椅改 (±480,-980)；
//   南侧花箱改 (±360,-990) 与 (±680,-990) 四只夹出入口前场，入口中轴 x∈[-300,300] 保持净空。
const TREES = [
  // 南侧入口两翼（原南排 4 棵 dy=-1120 会压主路，已删除；这里只留两棵迎宾树）
  [-780, -960], [780, -960],
  // 北侧
  [-560, 1120], [-280, 1120], [280, 1120], [560, 1120],
  // 东侧
  [1120, -560], [1120, -280], [1120, 280], [1120, 560],
  // 西侧
  [-1120, -560], [-1120, -280], [-1120, 280], [-1120, 560],
];
const LAMPS = [[-1050, -940], [1050, -940], [-1080, 1080], [1080, 1080]];
const BENCHES = [[-1000, -80], [-1000, 80], [1000, -80], [1000, 80], [-480, -980], [480, -980]];
const PLANTERS = [[-680, -990], [-360, -990], [360, -990], [680, -990], [-720, 1000], [720, 1000]];

const TREE_MODELS = [
  "models/props_foliage/urban_streettree01_medium.mdl",
  "models/props_foliage/urban_tree01_medium.mdl",
  "models/props_foliage/urban_streettree01.mdl",
  "models/props_foliage/mall_tree_medium01.mdl",
];

// 【R625】形状感知配楼落点：
//   R624 的六栋配楼沿用固定绝对偏移，椭圆/哑铃/宽幅蒙版削掉四角后，out-region/near-border/near-route
//   直接整栋跳过（实测只剩 4/2/2 栋）。这里不改候选高度与风格，只把“固定锚点”升级为“锚点优先 +
//   轮廓内就近重定位”：先原样检查原锚点；失败则沿 120u 网格由近到远寻找满足
//   ① 实际平面 3×3 采样全部在 inRegion 内（形状感知，含 24u 装饰安全边）
//   ② 离塔心≥1650u、离边界保留 60u、离路线满足裙房净距、不压既有 obstacles/已落配楼
//   的新位置。搜索完全确定性、不消耗主 rng；高度排序与候选名保持唯一，供城市天际线追溯。
const ADAPT_GRID_STEP = 120;
const SHAPE_FOOTPRINT_MARGIN = 24;

// 校验单个配楼中心是否满足全部落位约束；返回统一结构供锚点检查与重定位复用
function validateTowerCenter(c, ctx, x, y) {
  const { tx, ty, RECT, inRegion, occAt2, routeDist, obstacles } = ctx;
  const half = Math.max(c.w, c.d) / 2;
  const podHalf = half + 150;
  const distTower = Math.hypot(x - tx, y - ty);
  if (distTower < 1650) return { ok: false, why: "near-tower", x, y, half, podHalf };
  // 形状感知：不只测中心点，而是用实际建筑平面外扩 24u 做 3×3 采样；
  // 这样椭圆圆角、H 形凹口与宽幅路线走廊的边界都不会切到塔身/屋檐装饰。
  const shapeHalf = half + SHAPE_FOOTPRINT_MARGIN;
  for (const ox of [-shapeHalf, 0, shapeHalf]) {
    for (const oy of [-shapeHalf, 0, shapeHalf]) {
      if (!inRegion([x + ox, y + oy])) return { ok: false, why: "out-region", x, y, half, podHalf };
    }
  }
  if (x - podHalf < RECT[0] + 60 || x + podHalf > RECT[2] - 60 || y - podHalf < RECT[1] + 60 || y + podHalf > RECT[3] - 60) {
    return { ok: false, why: "near-border", x, y, half, podHalf };
  }
  const rd = typeof routeDist === "function" ? routeDist(x, y) : Infinity;
  if (rd < 760 + podHalf * 0.35) return { ok: false, why: "near-route:" + Math.round(rd), x, y, half, podHalf };
  const padOcc = podHalf + 40;
  if (occAt2(x, y, padOcc)) {
    const hit = obstacles.find(([a, b, c, d]) => x >= a - padOcc && x <= c + padOcc && y >= b - padOcc && y <= d + padOcc);
    return { ok: false, why: "occupied:" + (hit ? hit.map((v) => Math.round(v)).join(",") : "?"), x, y, half, podHalf };
  }
  return { ok: true, x, y, half, podHalf, rd, distTower };
}

// 为一个候选寻找落点：原锚点优先；失败时在同轮廓内按到原锚点的距离确定性就近搜索
function resolveTowerSpot(c, ctx) {
  const { tx, ty, RECT } = ctx;
  const r = (v) => Math.round(v);
  const anchorX = r(tx + c.dx), anchorY = r(ty + c.dy);
  const first = validateTowerCenter(c, ctx, anchorX, anchorY);
  if (first.ok) {
    return { x: anchorX, y: anchorY, adapted: false, anchorWhy: null, shiftU: 0 };
  }
  // 以原锚点为原点的放射网格；排序键固定为格距、y、x，保证三关重复生成完全一致
  const maxN = Math.ceil(Math.max(RECT[2] - RECT[0], RECT[3] - RECT[1]) / ADAPT_GRID_STEP);
  const trials = [];
  for (let ix = -maxN; ix <= maxN; ix++) {
    for (let iy = -maxN; iy <= maxN; iy++) {
      if (ix === 0 && iy === 0) continue; // 原锚点已单独检查过
      const x = r(anchorX + ix * ADAPT_GRID_STEP), y = r(anchorY + iy * ADAPT_GRID_STEP);
      if (x < RECT[0] || x > RECT[2] || y < RECT[1] || y > RECT[3]) continue;
      trials.push({ x, y, d2: ix * ix + iy * iy });
    }
  }
  trials.sort((a, b) => (a.d2 - b.d2) || (a.y - b.y) || (a.x - b.x));
  for (const t of trials) {
    if (validateTowerCenter(c, ctx, t.x, t.y).ok) {
      return {
        x: t.x, y: t.y, adapted: true, anchorWhy: first.why,
        shiftU: Math.round(Math.hypot(t.x - anchorX, t.y - anchorY)),
      };
    }
  }
  return { x: anchorX, y: anchorY, adapted: false, anchorWhy: first.why, shiftU: 0, failed: true };
}

/**
 * 生成城市中心区配景高层 + 塔基广场街道家具。
 * @param {object} doc VMF 文档（doc.box / beginDetail / endDetail / entity）
 * @param {object} ctx { tx, ty, gz, RECT, obstacles, H, inRegion, occAt2, routeDist, log }
 * @returns {object} stats.cityCenterCluster
 */
export function buildCityCenterCluster(doc, ctx) {
  const { tx, ty, gz, RECT, H, log } = ctx;
  const r = (v) => Math.round(v);
  const obstacles = ctx.obstacles;
  const placed = [];
  const skipped = [];
  let washLightCount = 0; // 【R603-e】裙房檐口洗墙灯计数（循环内累加，结果里写 stats）

  for (const c of CANDIDATES) {
    if (placed.length >= 6) break;
    // 【R625】先按形状感知规则解析出合法落点；彻底找不到才登记 skipped（保留原锚点与原因）
    const spot = resolveTowerSpot(c, ctx);
    if (spot.failed) {
      skipped.push({ name: c.name, x: spot.x, y: spot.y, why: spot.anchorWhy, adapted: { ok: false, shiftU: 0 } });
      continue;
    }
    const x = spot.x, y = spot.y;
    const half = Math.max(c.w, c.d) / 2;
    const podHalf = half + 150;
    if (spot.adapted) {
      skipped.push({ name: c.name, x: r(tx + c.dx), y: r(ty + c.dy), why: spot.anchorWhy, adapted: { x, y, shiftU: spot.shiftU } });
      if (typeof log === "function") {
        log(`[R625] 配楼 ${c.name} 形状适配：原锚点 ${spot.anchorWhy} → (${x},${y}) 位移 ${spot.shiftU}u`);
      }
    }

    // 取四角地形：基座从最低地形下 120u 起，顶面高过最高地形 2u，保证不悬空、不露根
    let gMin = H(x, y), gMax = H(x, y);
    for (const [qx, qy] of [[x - podHalf, y - podHalf], [x + podHalf, y - podHalf], [x - podHalf, y + podHalf], [x + podHalf, y + podHalf]]) {
      const hz = H(qx, qy); gMin = Math.min(gMin, hz); gMax = Math.max(gMax, hz);
    }
    const gTop = r(gMax + 2);
    // 【R603-b】配楼实体裙房：试点模式只给第 1 栋加裙房，其余保持旧全平面塔身；正式跑六栋全上。
    const usePodium = !ctx.podiumOnlyFirst || placed.length === 0;
    const podiumFloors = usePodium ? (c.pf || 4) : 0;
    const lobbyClear = PODIUM_SPEC.lobbyClearU;        // 大堂净高 224u（5.69m）
    const lobbySlab = PODIUM_SPEC.lobbySlabU;          // 首层顶板厚 20u
    const podiumH = usePodium ? lobbyClear + lobbySlab + (podiumFloors - 1) * c.story : 0;
    const H1 = Math.round(c.h * 0.66);              // 主塔下段（退台前）
    const H2 = c.h;                                  // 主塔上段顶
    const ph = c.ph;                                 // 原裙房高（只用于保持配楼总高与塔冠位置）
    // 【R600/R603】底层改为可走入的玻璃大堂：净高 144→224u，门洞 168×144u；
    //   大堂上方（zSlabTop 起）为实体裙房（2–6 层），主塔从裙房顶 zPodTop 起按 0.86 倍平面退台。
    //   总高仍按原 ph 计算，塔冠/桅杆/天际线相对 R600 位置不变。
    const zFloor = gTop;                               // 大堂地坪顶（比地形 443 高 2u，NAV 可直接迈上）
    const zCeil = gTop + lobbyClear;                   // 大堂吊顶底：净高 224u
    const zSlabTop = zCeil + lobbySlab;                // 首层顶板厚 20u，上方裙房从 zSlabTop 起
    const zPodTop = gTop + podiumH;                    // 裙房顶标高（无裙房时等于地坪）
    // 【R657】街墙基座顶标高：含首层大堂共 baseFloors=3 层，
    //   即首层顶板以上再砌 (baseFloors-1)=2 层；上段裙房从 zStep 起退台收进。
    const zStep = zSlabTop + (R657_STRUCTURE_SPEC.baseFloors - 1) * c.story;
    const zBot = r(gMin - 24);                         // 墙脚/地坪埋入地面以下 24u，避免悬空
    const zP0 = gTop + ph;                             // 总高基准（保持总高、层间带与核心筒节奏）
    const zT1 = zP0 + H1, zT2 = zP0 + H2;
    // 【R603-b】主塔下段平面：有裙房时从裙房顶起按 0.86 倍退台；试点模式的非裙房楼保持旧全平面。
    const w1 = usePodium ? Math.round(c.w * PODIUM_SPEC.towerFootprintRatio) : c.w;
    const d1 = usePodium ? Math.round(c.d * PODIUM_SPEC.towerFootprintRatio) : c.d;
    const zLowerStart = usePodium ? zPodTop : zSlabTop;
    // 【R657】上段裙房平面：贴主塔下段外皮再每侧外凸 6u（避免与塔身共面，同时形成上段收边）。
    //   基座顶面到上段外皮之间留下整圈屋顶平台（600–760u 立面约 0.9–1.2m 宽），可读为退台。
    const pt0x = r(x - w1 / 2), pt1x = r(x + w1 / 2);
    const pt0y = r(y - d1 / 2), pt1y = r(y + d1 / 2);
    const r657Reveal = R657_STRUCTURE_SPEC.upperTierRevealU;
    const utx0 = pt0x - r657Reveal, utx1 = pt1x + r657Reveal;
    const uty0 = pt0y - r657Reveal, uty1 = pt1y + r657Reveal;
    const upperTierFloors = usePodium ? Math.max(1, podiumFloors - R657_STRUCTURE_SPEC.baseFloors) : 0;
    // 【R571j】配楼立面去贴图化：主塔四壁统一改 coord2map 真玻璃幕墙（uv 0.05 → 5×8 窗格/1280u，层高≈160u），
    //   并以 tower_clad 层间带 + frame_alu 竖肋做真实三维分段；不再用 build 官方烘焙窗格贴图当整面墙。
    const sideMats = { top: MAT_ROOF, side: MAT_GLASS_T, bottom: NODRAW, uv: 0.18 };
    const bandMats = { top: MAT_ALU, side: MAT_CLAD, bottom: NODRAW, uv: 0.075 };
    const aluMats = { top: MAT_ALU, side: MAT_ALU, bottom: NODRAW, uv: 0.05 };
    // 【R603-b】实体裙房材质：深色玻璃窗格幕墙（coord2map/window_glass，不发光，与主塔同一深蓝玻璃语言）；
//   试点实拍证明浅灰预制板 facade_concrete 在夜景暖灯下过亮发白，故改用深色玻璃 + 深炭铝腰线/檐口压边。
    const podiumMats = { top: MAT_ROOF, side: MAT_GLASS, bottom: NODRAW, uv: 0.25 };
    // —— 底层大堂材质（玻璃墙四面透明，深灰铝板做门楣与吊顶，浅灰石板做地坪）——
    const lobbyGlassMats = { top: NODRAW, side: MAT_GLASS_T, bottom: NODRAW, uv: 0.18 };
    const lobbyHeaderMats = { top: MAT_CLAD, side: MAT_CLAD, bottom: MAT_CLAD, uv: 0.075 };
    const lobbyFloorMats = { top: "coord2map/ground_plaza_city", side: MAT_CLAD, bottom: NODRAW, uv: 0.25 };
    const lobbyCeilMats = { top: MAT_CLAD, side: MAT_CLAD, bottom: MAT_CLAD, uv: 0.075 };
    const lobbyDoorW = PODIUM_SPEC.lobbyDoorW, lobbyDoorH = PODIUM_SPEC.lobbyDoorH, lobbyWallT = 24;
    const tx0 = r(x - c.w / 2), tx1 = r(x + c.w / 2), ty0 = r(y - c.d / 2), ty1 = r(y + c.d / 2);
    // 【R657】基座结构柱网：按立面长度除以柱距上限 7.5m 向上取整，两个方向分别求跨数，
    //   避免把短边硬切 3 跨后柱距低于典型区间；最小 2 跨，实配约 5.08–7.11m。
    const r657BaysX = Math.max(R657_STRUCTURE_SPEC.minBayCount, Math.ceil((tx1 - tx0) / R657_STRUCTURE_SPEC.bayMaxSpacingU));
    const r657BaysY = Math.max(R657_STRUCTURE_SPEC.minBayCount, Math.ceil((ty1 - ty0) / R657_STRUCTURE_SPEC.bayMaxSpacingU));
    const baseBayX = (tx1 - tx0) / r657BaysX;
    const baseBayY = (ty1 - ty0) / r657BaysY;
    const cxI = r(x), cyI = r(y);
    const dxA = cxI - lobbyDoorW / 2, dxB = cxI + lobbyDoorW / 2;
    const dyA = cyI - lobbyDoorW / 2, dyB = cyI + lobbyDoorW / 2;
    const doorTopZ = zFloor + lobbyDoorH;
    // 【R625】入口与招牌朝向按“适配后的真实坐标”计算，避免形状重定位后门脸仍朝旧方位
    const relX = x - tx, relY = y - ty;
    const entrAlongX = Math.abs(relX) >= Math.abs(relY);
    const sxT = relX > 0 ? -1 : 1;   // 朝塔楼的 X 面法向
    const syT = relY > 0 ? -1 : 1;   // 朝塔楼的 Y 面法向

    // ① 大堂地坪 + 吊顶（世界实体，给 NAV 提供平整可走地面；顶板同时封住大堂上方）
    doc.box(tx0, ty0, zBot, tx1, ty1, zFloor, lobbyFloorMats);
    doc.box(tx0, ty0, zCeil, tx1, ty1, zSlabTop, lobbyCeilMats);
    // ② 落地玻璃外墙环：入口面切成“左段 + 右段 + 门楣”，其余三面整段玻璃；门洞 168 宽 × 112 高
    if (entrAlongX) {
      // 南北两面整段（夹在东西墙内侧，避免体积重叠）
      doc.box(tx0 + lobbyWallT, ty0, zBot, tx1 - lobbyWallT, ty0 + lobbyWallT, zCeil, lobbyGlassMats);
      doc.box(tx0 + lobbyWallT, ty1 - lobbyWallT, zBot, tx1 - lobbyWallT, ty1, zCeil, lobbyGlassMats);
      // 背向塔楼的一面整段
      if (sxT > 0) doc.box(tx0, ty0, zBot, tx0 + lobbyWallT, ty1, zCeil, lobbyGlassMats);
      else doc.box(tx1 - lobbyWallT, ty0, zBot, tx1, ty1, zCeil, lobbyGlassMats);
      // 朝塔楼的入口面：门洞两侧 + 门楣
      const ex0 = sxT > 0 ? tx1 - lobbyWallT : tx0;
      const ex1 = sxT > 0 ? tx1 : tx0 + lobbyWallT;
      doc.box(ex0, ty0, zBot, ex1, dyA, zCeil, lobbyGlassMats);
      doc.box(ex0, dyB, zBot, ex1, ty1, zCeil, lobbyGlassMats);
      doc.box(ex0, dyA, doorTopZ, ex1, dyB, zCeil, lobbyHeaderMats);
    } else {
      // 东西两面整段（夹在南北墙内侧）
      doc.box(tx0, ty0 + lobbyWallT, zBot, tx0 + lobbyWallT, ty1 - lobbyWallT, zCeil, lobbyGlassMats);
      doc.box(tx1 - lobbyWallT, ty0 + lobbyWallT, zBot, tx1, ty1 - lobbyWallT, zCeil, lobbyGlassMats);
      // 背向塔楼的一面整段
      if (syT > 0) doc.box(tx0, ty0, zBot, tx1, ty0 + lobbyWallT, zCeil, lobbyGlassMats);
      else doc.box(tx0, ty1 - lobbyWallT, zBot, tx1, ty1, zCeil, lobbyGlassMats);
      // 朝塔楼的入口面：门洞两侧 + 门楣
      const ey0 = syT > 0 ? ty1 - lobbyWallT : ty0;
      const ey1 = syT > 0 ? ty1 : ty0 + lobbyWallT;
      doc.box(tx0, ey0, zBot, dxA, ey1, zCeil, lobbyGlassMats);
      doc.box(dxB, ey0, zBot, tx1, ey1, zCeil, lobbyGlassMats);
      doc.box(dxA, ey0, doorTopZ, dxB, ey1, zCeil, lobbyHeaderMats);
    }
    // ③ 【R603-b/R657】实体裙房（2–6 层，世界实体）+ 主塔下段（从裙房顶 zPodTop 退台起，0.86 倍平面）
    if (usePodium) {
      // 【R657】三段式体量：街墙基座（首层大堂+2 层，zSlabTop→zStep）保持满平面 tx0..tx1，
      //   上段裙房（zStep→zPodTop，1–3 层）退到主塔下段外皮+6u 的 utx0..utx1，形成整圈屋顶平台。
      //   两段均为世界实体，仍在大堂正上方，不改变大堂净高/门洞/地面 NAV。
      doc.box(tx0, ty0, zSlabTop, tx1, ty1, r(zStep), podiumMats);
      doc.box(utx0, uty0, r(zStep), utx1, uty1, r(zPodTop), podiumMats);
    }
    doc.box(r(x - w1 / 2), r(y - d1 / 2), zLowerStart, r(x + w1 / 2), r(y + d1 / 2), r(zT1), sideMats);
    // ④ 主塔上段（退台：0.78 倍平面）
    const w2 = Math.round(c.w * 0.78), d2 = Math.round(c.d * 0.78);
    doc.box(r(x - w2 / 2), r(y - d2 / 2), r(zT1), r(x + w2 / 2), r(y + d2 / 2), r(zT2), sideMats);
    // ④ 塔冠（0.56 倍平面，铝板收口）
    const w3 = Math.round(c.w * 0.56), d3 = Math.round(c.d * 0.56);
    doc.box(r(x - w3 / 2), r(y - d3 / 2), r(gTop + ph + H2), r(x + w3 / 2), r(y + d3 / 2), r(gTop + ph + H2 + 170), aluMats);
    // ⑤ 屋顶机房/桅杆基座（0.30 倍平面）
    const w4 = Math.round(c.w * 0.30), d4 = Math.round(c.d * 0.30);
    doc.box(r(x - w4 / 2), r(y - d4 / 2), r(gTop + ph + H2 + 170), r(x + w4 / 2), r(y + d4 / 2), r(gTop + ph + H2 + 330), aluMats);

    // ⑥ 四角竖向铝肋（detail，24×24，从首层顶板到主塔顶）：强化竖向线条并遮挡盒子转角
    const fx = c.w / 2, fy = c.d / 2;
    const hw1 = w1 / 2, hd1 = d1 / 2;   // 主塔下段半平面（有裙房时为 0.86 倍退台）
    // 【R657】上段裙房相对塔心半宽/半深，供退台体量、栏板与洗墙灯定位复用
    const uHw = Math.max(Math.abs(utx1 - x), Math.abs(utx0 - x));
    const uHd = Math.max(Math.abs(uty1 - y), Math.abs(uty0 - y));
    const balGlassMats = { top: MAT_ALU, side: MAT_GLASS_T, bottom: NODRAW, uv: 0.18 };
    doc.beginDetail();
    // ⑥0 【R603-b/R657】实体裙房立面与结构表达（detail，不切 leaf、不增 NAV 阻挡）：
    //   R603 的“单一大盒+腰线+檐口+四角壁柱”升级为：
    //   ① 3 层满平面街墙基座 + 退台上段裙房（腰线各自绕本段平面闭合）；
    //   ② 基座外露柱网 3 跨（角柱+每面 2 根中柱，止于转换带底）；
    //   ③ 基座顶 36u 高转换带兼屋顶平台板边梁，平台外沿 1.1m 玻璃栏板+铝扶手；
    //   ④ 上段裙房四角柱 + 每面 2 根竖向结构肋，与塔楼下段竖肋对齐。
    if (usePodium) {
      // 腰线按所属段分别包住基座/上段；k=baseFloors 的层线由转换带代替，避免重复装饰。
      for (let k = 1; k < podiumFloors; k++) {
        if (k === R657_STRUCTURE_SPEC.baseFloors) continue;
        const zb = zSlabTop + k * c.story;
        const isUpper = k > R657_STRUCTURE_SPEC.baseFloors;
        const a0 = isUpper ? utx0 : tx0, a1 = isUpper ? utx1 : tx1;
        const b0 = isUpper ? uty0 : ty0, b1 = isUpper ? uty1 : ty1;
        doc.box(a0 - 8, b0 - 8, r(zb - 9), a1 + 8, b1 + 8, r(zb + 9), bandMats);
      }
      doc.box(utx0 - 12, uty0 - 12, r(zPodTop - 12), utx1 + 12, uty1 + 12, r(zPodTop + 12), bandMats);
      // 基座四角柱与每立面 2 根中柱：24×24u，从首层顶板起，柱顶止于转换带底（不落地面、不影响 NAV）
      const colHalf = R657_STRUCTURE_SPEC.baseColumnU / 2;
      const colTop = r(zStep - R657_STRUCTURE_SPEC.transferBeltH / 2);
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
        const px0 = sx > 0 ? tx1 : tx0, py0 = sy > 0 ? ty1 : ty0;
        doc.box(r(px0 - colHalf), r(py0 - colHalf), r(zSlabTop), r(px0 + colHalf), r(py0 + colHalf), colTop, aluMats);
      }
      for (let bi = 1; bi < r657BaysX; bi++) {
        const px = r(tx0 + baseBayX * bi);
        doc.box(r(px - colHalf), ty0 - 10, r(zSlabTop), r(px + colHalf), ty0 + 4, colTop, aluMats); // 南立面
        doc.box(r(px - colHalf), ty1 - 4, r(zSlabTop), r(px + colHalf), ty1 + 10, colTop, aluMats); // 北立面
      }
      for (let bi = 1; bi < r657BaysY; bi++) {
        const py = r(ty0 + baseBayY * bi);
        doc.box(tx0 - 10, r(py - colHalf), r(zSlabTop), tx0 + 4, r(py + colHalf), colTop, aluMats); // 西立面
        doc.box(tx1 - 4, r(py - colHalf), r(zSlabTop), tx1 + 10, r(py + colHalf), colTop, aluMats); // 东立面
      }
      // 基座顶转换带/屋面板边梁：完整包住基座顶面，顶面作为屋顶平台面（zStep + 18）
      const tbh = R657_STRUCTURE_SPEC.transferBeltH / 2;
      const tbo = R657_STRUCTURE_SPEC.transferBeltOut;
      const ox0 = tx0 - tbo, ox1 = tx1 + tbo, oy0 = ty0 - tbo, oy1 = ty1 + tbo;
      const zDeck = r(zStep + tbh);
      doc.box(ox0, oy0, r(zStep - tbh), ox1, oy1, zDeck, bandMats);
      // 屋顶平台玻璃栏板（44u≈1.12m）+ 8u 铝扶手：沿转换带外沿内侧 4u 贴边，四角不重叠
      const pIn = 4, pThick = R657_STRUCTURE_SPEC.parapetGlassU;
      const pTop = r(zDeck + R657_STRUCTURE_SPEC.parapetH);
      const railTop = r(pTop + R657_STRUCTURE_SPEC.parapetRailU);
      const gS0 = oy0 + pIn, gS1 = oy0 + pIn + pThick;
      const gN0 = oy1 - pIn - pThick, gN1 = oy1 - pIn;
      const gW0 = ox0 + pIn, gW1 = ox0 + pIn + pThick;
      const gE0 = ox1 - pIn - pThick, gE1 = ox1 - pIn;
      doc.box(gW0, gN0, zDeck, gE1, gN1, pTop, balGlassMats); // 北侧玻璃
      doc.box(gW0, gS0, zDeck, gE1, gS1, pTop, balGlassMats); // 南侧玻璃
      doc.box(gW0, gS1, zDeck, gW1, gN0, pTop, balGlassMats); // 西侧玻璃
      doc.box(gE0, gS1, zDeck, gE1, gN0, pTop, balGlassMats); // 东侧玻璃
      doc.box(gW0, gN0, pTop, gE1, gN1, railTop, aluMats);   // 北扶手
      doc.box(gW0, gS0, pTop, gE1, gS1, railTop, aluMats);   // 南扶手
      doc.box(gW0, gS1, pTop, gW1, gN0, railTop, aluMats);   // 西扶手
      doc.box(gE0, gS1, pTop, gE1, gN0, railTop, aluMats);   // 东扶手
      // 上段裙房四角柱 + 每面 2 根竖向结构肋（延续塔楼下段中竖肋节奏，v1 对齐 w1*0.28/d1*0.28）
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
        const px0 = sx > 0 ? utx1 : utx0, py0 = sy > 0 ? uty1 : uty0;
        doc.box(r(px0 - 14), r(py0 - 14), r(zStep), r(px0 + 14), r(py0 + 14), r(zPodTop), aluMats);
      }
      const finHalf = R657_STRUCTURE_SPEC.finU / 2;
      for (const f of [-1, 1]) {
        const mx = r(x + f * (w1 * 0.28));
        doc.box(r(mx - finHalf), uty0 - 6, r(zStep), r(mx + finHalf), uty0 + 4, r(zPodTop), aluMats); // 南面
        doc.box(r(mx - finHalf), uty1 - 4, r(zStep), r(mx + finHalf), uty1 + 6, r(zPodTop), aluMats); // 北面
        const my = r(y + f * (d1 * 0.28));
        doc.box(utx0 - 6, r(my - finHalf), r(zStep), utx0 + 4, r(my + finHalf), r(zPodTop), aluMats); // 西面
        doc.box(utx1 - 4, r(my - finHalf), r(zStep), utx1 + 6, r(my + finHalf), r(zPodTop), aluMats); // 东面
      }
    }
    // ⑥a 【R600】入口雨棚 + 大堂接待台：雨棚沿入口面向外挑 96u（深灰铝板），接待台放在背向入口一侧（拉丝钢台面）
    //   二者都是 func_detail，不切 leaf、不挡 168u 门洞中轴；玩家进大堂后可见完整前台。
    if (entrAlongX) {
      const cx0 = sxT > 0 ? tx1 : tx0 - 96, cx1 = sxT > 0 ? tx1 + 96 : tx0;
      doc.box(cx0, cyI - 116, zCeil - 10, cx1, cyI + 116, zCeil + 6, aluMats);
      const kx = x - sxT * (fx - 110);
      doc.box(r(kx - 28), r(y - 110), zFloor, r(kx + 28), r(y + 110), zFloor + 44, aluMats);
    } else {
      const cy0 = syT > 0 ? ty1 : ty0 - 96, cy1 = syT > 0 ? ty1 + 96 : ty0;
      doc.box(cxI - 116, cy0, zCeil - 10, cxI + 116, cy1, zCeil + 6, aluMats);
      const ky = y - syT * (fy - 110);
      doc.box(r(x - 110), r(ky - 28), zFloor, r(x + 110), r(ky + 28), zFloor + 44, aluMats);
    }
    // ⑥b 大堂室内暖白灯：两盏点光落在吊顶下 26u，一盏洗前台、一盏洗入口，保证夜景透过玻璃能读到室内进深
    doc.entity("light", {
      origin: `${cxI} ${cyI} ${zCeil - 26}`,
      _light: "255 226 188 210", _distance: "620", _lightHDR: "-1 -1 -1 1",
    });
    if (entrAlongX) {
      doc.entity("light", {
        origin: `${r(x - sxT * (fx - 130))} ${r(y)} ${zCeil - 30}`,
        _light: "255 214 170 150", _distance: "460", _lightHDR: "-1 -1 -1 1",
      });
    } else {
      doc.entity("light", {
        origin: `${r(x)} ${r(y - syT * (fy - 130))} ${zCeil - 30}`,
        _light: "255 214 170 150", _distance: "460", _lightHDR: "-1 -1 -1 1",
      });
    }
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        // 【R603-b】下段转角铝肋贴退台后的主塔下段（hw1/hd1），从裙房顶/首层顶板起
        const cx0 = x + sx * hw1, cy0 = y + sy * hd1;
        doc.box(r(cx0 - 12), r(cy0 - 12), r(zLowerStart), r(cx0 + 12), r(cy0 + 12), r(zT1), aluMats);
      }
    }
    // ⑦ 冠顶发光条（UnlitGeneric，夜里天际线识别点）
    doc.box(r(x - w4 / 2 - 8), r(y - d4 / 2 - 8), r(zT2 + 330), r(x + w4 / 2 + 8), r(y + d4 / 2 + 8), r(zT2 + 352),
      { top: MAT_LIT, side: MAT_LIT, bottom: MAT_LIT, uv: 0.09 });
    // ⑧ 【R571j】真实层间带（每 288u=6.86m 一道深灰铝板，外凸 7u，1 笔刷/道）：
    //   下段（落地玻璃幕墙）与上段（0.78 倍平面）分别绕各自平面，形成真实楼板阴影线，配玻璃幕墙不再平面化。
    for (let zb = zLowerStart + 288; zb < zT1 - 80; zb += 288) {
      doc.box(r(x - hw1 - 7), r(y - hd1 - 7), r(zb - 10), r(x + hw1 + 7), r(y + hd1 + 7), r(zb + 10), bandMats);
    }
    doc.box(r(x - hw1 - 9), r(y - hd1 - 9), r(zT1 - 14), r(x + hw1 + 9), r(y + hd1 + 9), r(zT1 + 14), bandMats); // 退台腰线（贴退台后的主塔下段）
    for (let zb = zT1 + 288; zb < zT2 - 60; zb += 288) {
      doc.box(r(x - w2 / 2 - 7), r(y - d2 / 2 - 7), r(zb - 10), r(x + w2 / 2 + 7), r(y + d2 / 2 + 7), r(zb + 10), bandMats);
    }
    // ⑧b 【R571j-v2】玻璃后的深色内芯 + 室内发光楼板线：
    //   真透明 curtain_glass 需要背后有可读的进深，否则会看穿到天空/虚空。内芯按上段平面内缩 44u
    //   （下段因此有约 119u 的幕墙进深腔），每层板位藏一圈 UnlitGeneric 冷白灯带，夜里透出楼层光。
    //   【R600】内芯从首层顶板 zSlabTop+2 起（大厅内部留空，仅上层塔身有内芯），不会堵住可走入的底层大堂。
    const coreW = w2 - 88, coreD = d2 - 88;
    const coreMats = { top: MAT_CLAD, side: MAT_CLAD, bottom: NODRAW, uv: 0.075 };
    doc.box(r(x - coreW / 2), r(y - coreD / 2), r(zLowerStart + 2), r(x + coreW / 2), r(y + coreD / 2), r(zT2 - 6), coreMats);
    for (let zg = zLowerStart + 288; zg < zT2 - 80; zg += 288) {
      doc.box(r(x - coreW / 2 - 4), r(y - coreD / 2 - 4), r(zg - 14), r(x + coreW / 2 + 4), r(y + coreD / 2 + 4), r(zg - 8),
        { top: MAT_LIT, side: MAT_LIT, bottom: MAT_LIT, uv: 0.09 });
    }
    // ⑨ 上段四角铝肋 + 下段侧面中竖肋（每面 2 根，外凸 5u，打断整面玻璃的单调感）
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      const cx0 = x + sx * (w2 / 2), cy0 = y + sy * (d2 / 2);
      doc.box(r(cx0 - 11), r(cy0 - 11), r(zT1), r(cx0 + 11), r(cy0 + 11), r(zT2), aluMats);
    }
    for (const f of [-1, 1]) {
      const mx = x + f * (w1 * 0.28), my = y + f * (d1 * 0.28);
      // 南北面（y=±hd1）与东西面（x=±hw1）各 2 根中竖肋（从裙房顶/首层顶板起，避免穿进大堂或裙房）
      doc.box(r(mx - 9), r(y - hd1 - 6), r(zLowerStart), r(mx + 9), r(y - hd1 + 4), r(zT1), aluMats); // 南面
      doc.box(r(mx - 9), r(y + hd1 - 4), r(zLowerStart), r(mx + 9), r(y + hd1 + 6), r(zT1), aluMats); // 北面
      doc.box(r(x - hw1 - 6), r(my - 9), r(zLowerStart), r(x - hw1 + 4), r(my + 9), r(zT1), aluMats); // 西面
      doc.box(r(x + hw1 - 4), r(my - 9), r(zLowerStart), r(x + hw1 + 6), r(my + 9), r(zT1), aluMats); // 东面
    }

    // ⑨b 【R593】夜景亮窗外挂面板：在透明幕墙外侧贴 UnlitGeneric 亮窗（暖光 window_lit_warm / 冷光 window_lit_cool），
    //   每块 196×130u 显示 2 扇办公窗，模拟夜里不同办公室开灯。只占 detail 刷、不切 leaf；
    //   按“楼层×立面×3 个开间槽位”用确定性 LCG 选点（不消耗主 rng，保证其他布局逐刷不变），约 12 刷/栋。
    {
      // 确定性伪随机：以配楼下标 + 坐标做种，与主 rng 完全隔离
      let _s = (Math.imul((placed.length + 7) | 0, 2654435761) ^ Math.imul((x | 0) + 1200, 40503) ^ Math.imul((y | 0) - 1200, 69069)) >>> 0;
      if (_s === 0) _s = 0x9e3779b9;
      const _rnd = () => { _s = (Math.imul(_s, 1664525) + 1013904223) >>> 0; return _s / 4294967296; };
      const _pw = 196, _ph = 130, _t = 6;
      // 对下段（退台后的 w1×d1，zLowerStart→zT1）与上段（w2×d2，zT1→zT2）分别铺
      const _segs = [
        { hw: hw1, hd: hd1, zA: zLowerStart, zB: zT1 },
        { hw: w2 / 2, hd: d2 / 2, zA: zT1, zB: zT2 },
      ];
      // 【R602b】亮窗“逐间开灯”升级为三档变体（hi 整间全亮 / dim 百叶调暗 / sil 只留台灯显示器）：
      //   借鉴真实办公塔夜景“成层成片开灯”的规律：每栋先抽 1–2 个热层（P≈0.70 立面开灯），
      //   其余层是零散加班层（P≈0.20）；同一立面的 3 个开间槽位共享该层/该面的开灯意向，
      //   相邻 2–3 槽一起亮，读起来像一整间大办公室而非均匀噪点。全部走本块独立 LCG，不耗主 rng。
      //   配楼角色色温：酒店/商业偏暖（0.68），办公/电玩偏冷（0.42–0.50）。
      const _warmBias = [0.42, 0.68, 0.50, 0.58, 0.50, 0.68][placed.length % 6];
      // 先统计总层数并抽“热层”集合（1–2 个）
      const _floorCounts = _segs.map((sg) => Math.max(0, Math.floor((sg.zB - sg.zA - 96) / 288)));
      const _totalFloors = _floorCounts.reduce((a, b) => a + b, 0);
      const _hotFloors = new Set();
      if (_totalFloors > 0) {
        const f1 = Math.min(_totalFloors - 1, Math.floor(_rnd() * _totalFloors));
        _hotFloors.add(f1);
        if (_totalFloors > 2 && _rnd() < 0.58) {
          const f2 = (f1 + 1 + Math.floor(_rnd() * Math.max(1, _totalFloors - 1))) % _totalFloors;
          if (f2 !== f1) _hotFloors.add(f2);
        }
      }
      let panels = 0;
      let _gf = 0; // 跨上/下段连续楼层号
      for (const sg of _segs) {
        const floors = Math.floor((sg.zB - sg.zA - 96) / 288);
        for (let f = 0; f < floors; f++, _gf++) {
          const pz0 = sg.zA + f * 288 + 78, pz1 = pz0 + _ph;
          const _isHot = _hotFloors.has(_gf);
          // 四个立面：0=南(y-)、1=北(y+)、2=西(x-)、3=东(x+)
          for (let face = 0; face < 4; face++) {
            const alongX = face < 2; // 南北面沿 x 排开间，东西面沿 y 排
            const half = alongX ? sg.hw : sg.hd;
            // 该层该立面是否“开间成片亮”：热层 0.78、普通层 0.20
            const _faceOpen = _rnd() < (_isHot ? 0.78 : 0.20);
            for (const slot of [-0.26, 0, 0.26]) {
              const _r1 = _rnd();
              const _r2 = _rnd();
              const _r3 = _rnd();
              if (!_faceOpen || _r1 > (_isHot ? 0.80 : 0.72)) continue; // 未开放立面/槽位不亮
              const pc = slot * half;
              // 面板不能越过幕墙边角（留 14u 给角肋）
              if (Math.abs(pc) + _pw / 2 > half - 14) continue;
              // 三档：hi 最亮 46%，dim 中亮 32%，sil 暗档（只留局部灯）22%
              const _tier = _r2 < 0.46 ? "hi" : (_r2 < 0.78 ? "dim" : "sil");
              const _col = _r3 < _warmBias ? "warm" : "cool";
              const litMat = `coord2map/window_lit_${_col}_${_tier}`;
              const mats = { top: NODRAW, side: litMat, bottom: NODRAW, uv: 0.25 };
              if (face === 0) doc.box(r(x + pc - _pw / 2), r(y - sg.hd - 5), r(pz0), r(x + pc + _pw / 2), r(y - sg.hd + 1), r(pz1), mats);
              else if (face === 1) doc.box(r(x + pc - _pw / 2), r(y + sg.hd - 1), r(pz0), r(x + pc + _pw / 2), r(y + sg.hd + 5), r(pz1), mats);
              else if (face === 2) doc.box(r(x - sg.hw - 5), r(y + pc - _pw / 2), r(pz0), r(x - sg.hw + 1), r(y + pc + _pw / 2), r(pz1), mats);
              else doc.box(r(x + sg.hw - 1), r(y + pc - _pw / 2), r(pz0), r(x + sg.hw + 5), r(y + pc + _pw / 2), r(pz1), mats);
              panels++;
            }
          }
        }
      }
      if (placed.length === 0) log(`[R602b] 亮窗三档变体面板：首栋 ${panels} 块（热层 ${_hotFloors.size}/${_totalFloors}；每块 1 detail 刷）`);
    }

    // ⑩ 【R587】配楼裙房霓虹系统：每栋 2 块灯箱招牌 + 2 条檐口灯带 + 1 根转角竖灯管 = 5 detail 刷，
    //   全部贴在裙房朝塔楼/广场的两个立面外侧，不占 NAV 通行断面；6 栋共 30 刷（8066→8096 ≤8192）。
    //   材质沿用 T1 已验证的 coord2map/neon_sign_*、neon_bar_*、neon_tube_*（UnlitGeneric 自发光），
    //   另配 2 盏彩色点光 + 1 个 env_sprite 光晕（实体 0 刷），把城市中心夜景从“亮白灯箱”推向霓虹街区。
    const neonStyle = [
      { sign: "city",   bar: "cyan",    tube: "cyan",    light: "70 220 255" },   // 青 · 办公段
      { sign: "hotel",  bar: "magenta", tube: "magenta", light: "255 64 205" },   // 品红 · 酒店段
      { sign: "night",  bar: "amber",   tube: "amber",   light: "255 170 70" },   // 琥珀 · 夜市段
      { sign: "open",   bar: "cyan",    tube: "cyan",    light: "90 230 255" },   // 青 · 24H 便利店
      { sign: "arcade", bar: "violet",  tube: "violet",  light: "160 96 255" },   // 紫 · 电玩城
      { sign: "hotel",  bar: "magenta", tube: "magenta", light: "255 80 190" },   // 品红 · 酒店次入口
    ];
    const st1 = neonStyle[placed.length % neonStyle.length];
    const st2 = neonStyle[(placed.length + 2) % neonStyle.length];
    const signMats = (name) => ({ top: NODRAW, side: `coord2map/neon_sign_${name}`, bottom: NODRAW, uv: 0.625 }); // 304×76 → 4:1
    const barMats = (color) => ({ top: NODRAW, side: `coord2map/neon_bar_${color}`, bottom: NODRAW, uv: +(14 / 64).toFixed(5) });
    const tubeMats = (color) => ({ top: `coord2map/neon_tube_${color}`, side: `coord2map/neon_tube_${color}`, bottom: NODRAW, uv: +(14 / 64).toFixed(5) });
    // 主立面 = 朝塔楼的主轴面；次立面 = 朝塔楼的另一轴面；二者在靠塔楼一角相交
    const mainAlongX = Math.abs(relX) >= Math.abs(relY);
    // 【R600】原裙房已改为落地大堂，霓虹全部改挂到主塔落地玻璃幕墙上：
    //   小灯箱位于首层顶板之上 36u（离街约 4.5m），不遮挡 168×112 门洞与室内前台。
    const signZ0 = zSlabTop + 36, signZ1 = signZ0 + 76;
    // (a) 主/次立面灯箱招牌：宽 304u（约 7.7m）、高 76u（约 1.9m）、外凸 12u
    const putSign = (alongX, sgn, matName) => {
      if (alongX) {
        const fx = x + sgn * (c.w / 2);
        doc.box(r(Math.min(fx, fx + sgn * 12)), r(y - 152), r(signZ0), r(Math.max(fx, fx + sgn * 12)), r(y + 152), r(signZ1), signMats(matName));
      } else {
        const fy = y + sgn * (c.d / 2);
        doc.box(r(x - 152), r(Math.min(fy, fy + sgn * 12)), r(signZ0), r(x + 152), r(Math.max(fy, fy + sgn * 12)), r(signZ1), signMats(matName));
      }
    };
    if (mainAlongX) { putSign(true, sxT, st1.sign); putSign(false, syT, st2.sign); }
    else { putSign(false, syT, st1.sign); putSign(true, sxT, st2.sign); }
    // (b) 主/次立面首层顶板霓虹带：贴落地幕墙 +22u，厚 14u，长度收进两端 70u 避开转角
    const barZ = zSlabTop + 22;
    const putBar = (alongX, sgn, color) => {
      if (alongX) {
        const fx = x + sgn * (c.w / 2);
        doc.box(r(Math.min(fx, fx + sgn * 10)), r(y - (c.d / 2 - 70)), r(barZ - 7), r(Math.max(fx, fx + sgn * 10)), r(y + (c.d / 2 - 70)), r(barZ + 7), barMats(color));
      } else {
        const fy = y + sgn * (c.d / 2);
        doc.box(r(x - (c.w / 2 - 70)), r(Math.min(fy, fy + sgn * 10)), r(barZ - 7), r(x + (c.w / 2 - 70)), r(Math.max(fy, fy + sgn * 10)), r(barZ + 7), barMats(color));
      }
    };
    if (mainAlongX) { putBar(true, sxT, st1.bar); putBar(false, syT, st2.bar); }
    else { putBar(false, syT, st1.bar); putBar(true, sxT, st2.bar); }
    // (c) 靠塔楼转角竖向霓虹灯管：14×14 截面，挂在立面转角外侧 16–30u。
    //   【R603-b】有实体裙房时分成两段：裙房段贴裙房转角（zSlabTop→zPodTop），塔段贴退台后下段转角（zPodTop→zT1）。
    const putTube = (hx, hy, sxT, syT, zLo, zHi, color) => {
      if (zHi - zLo < 40) return;
      const txA = x + sxT * (hx + 16), tyA = y + syT * (hy + 16);
      const txB = x + sxT * (hx + 30), tyB = y + syT * (hy + 30);
      doc.box(r(Math.min(txA, txB)), r(Math.min(tyA, tyB)), r(zLo), r(Math.max(txA, txB)), r(Math.max(tyA, tyB)), r(zHi), tubeMats(color));
    };
    if (usePodium) {
      // 【R657】竖灯管按三段结构分别贴角：基座角（至转换带前）→上段裙房退台角→主塔下段角；
      //   上段角坐标由 utx/uty 按当前朝向动态求，避免固定 c.w/2 悬空。
      const tux1 = sxT > 0 ? utx1 - x : x - utx0;
      const tuy1 = syT > 0 ? uty1 - y : y - uty0;
      putTube(fx, fy, sxT, syT, zSlabTop + 36, zStep - 36, st1.tube);
      putTube(tux1, tuy1, sxT, syT, zStep + 36, zPodTop - 24, st1.tube);
      putTube(hw1, hd1, sxT, syT, zPodTop + 24, zT1 - 36, st1.tube);
    } else {
      putTube(fx, fy, sxT, syT, zSlabTop + 36, zT1 - 36, st1.tube);
    }

    // (c2) 【R593/R600】三条新增自发光霓虹几何（UnlitGeneric，不受夜景灯光总闸压暗，越暗越亮）：
    //   ① 主塔下段高位巨型招牌（520×108，主/次立面各 1 块，退台下方 190u）：远处广场/俯瞰可读的文字灯箱；
    //   ② 对侧转角第二根竖灯管（次立面颜色），让背向主立面的街角也有霓虹轮廓；
    //   ③ 主塔上段冠顶霓虹环边（朝塔楼两面各 1 条）：天际线上彩色描边。
    //   每栋 5 刷、6 栋 30 刷（7982→8012，仍 ≤8192）。
    const bigSignMats = (name) => ({ top: NODRAW, side: `coord2map/neon_sign_${name}`, bottom: NODRAW, uv: 1.0 }); // 512×128 ≈ 520×108
    const roofSignZ0 = Math.round(zT1 - 190), roofSignZ1 = roofSignZ0 + 108;
    const putRoofSign = (alongX, sgn, matName) => {
      if (alongX) {
        const fx2 = x + sgn * hw1;
        doc.box(r(Math.min(fx2, fx2 + sgn * 14)), r(y - 260), r(roofSignZ0), r(Math.max(fx2, fx2 + sgn * 14)), r(y + 260), r(roofSignZ1), bigSignMats(matName));
      } else {
        const fy2 = y + sgn * hd1;
        doc.box(r(x - 260), r(Math.min(fy2, fy2 + sgn * 14)), r(roofSignZ0), r(x + 260), r(Math.max(fy2, fy2 + sgn * 14)), r(roofSignZ1), bigSignMats(matName));
      }
    };
    putRoofSign(mainAlongX, mainAlongX ? sxT : syT, st1.sign);
    putRoofSign(!mainAlongX, !mainAlongX ? sxT : syT, st2.sign);
    // ② 对侧转角竖灯管（次立面远端角，同样按裙房段/塔段分开）
    if (usePodium) {
      const tux2 = (-sxT) > 0 ? utx1 - x : x - utx0;
      const tuy2 = syT > 0 ? uty1 - y : y - uty0;
      putTube(fx, fy, -sxT, syT, zSlabTop + 36, zStep - 36, st2.tube);
      putTube(tux2, tuy2, -sxT, syT, zStep + 36, zPodTop - 24, st2.tube);
      putTube(hw1, hd1, -sxT, syT, zPodTop + 24, zT1 - 36, st2.tube);
    } else {
      putTube(fx, fy, -sxT, syT, zSlabTop + 36, zT1 - 36, st2.tube);
    }
    // ③ 主塔上段冠顶霓虹环边（朝塔楼的主、次两面，位于上段顶下 24u，外凸 8u）
    const crownZ = zT2 - 24, crownW = Math.max(120, w2 - 120), crownD = Math.max(120, d2 - 120);
    if (mainAlongX) {
      const fx1 = x + sxT * (w2 / 2), fx2 = x + sxT * (w2 / 2 + 8);
      const fy1 = y + syT * (d2 / 2), fy2 = y + syT * (d2 / 2 + 8);
      doc.box(r(Math.min(fx1, fx2)), r(y - crownD / 2), r(crownZ - 8), r(Math.max(fx1, fx2)), r(y + crownD / 2), r(crownZ + 8), barMats(st1.bar));
      doc.box(r(x - crownW / 2), r(Math.min(fy1, fy2)), r(crownZ - 8), r(x + crownW / 2), r(Math.max(fy1, fy2)), r(crownZ + 8), barMats(st2.bar));
    } else {
      const fx1 = x + sxT * (w2 / 2), fx2 = x + sxT * (w2 / 2 + 8);
      const fy1 = y + syT * (d2 / 2), fy2 = y + syT * (d2 / 2 + 8);
      doc.box(r(Math.min(fx1, fx2)), r(y - crownD / 2), r(crownZ - 8), r(Math.max(fx1, fx2)), r(y + crownD / 2), r(crownZ + 8), barMats(st2.bar));
      doc.box(r(x - crownW / 2), r(Math.min(fy1, fy2)), r(crownZ - 8), r(x + crownW / 2), r(Math.max(fy1, fy2)), r(crownZ + 8), barMats(st1.bar));
    }

    // (d) 彩色点光 + 光晕（实体，0 刷）：主招牌洗墙灯、次招牌补光、主招牌外侧 env_sprite
    const signMidZ = Math.round((signZ0 + signZ1) / 2);
    const mainFacePos = mainAlongX ? [x + sxT * (c.w / 2 + 66), y] : [x, y + syT * (c.d / 2 + 66)];
    const secFacePos = mainAlongX ? [x, y + syT * (c.d / 2 + 66)] : [x + sxT * (c.w / 2 + 66), y];
    const glowPos = mainAlongX ? [x + sxT * (c.w / 2 + 22), y] : [x, y + syT * (c.d / 2 + 22)];
    doc.entity("light", {
      origin: `${r(mainFacePos[0])} ${r(mainFacePos[1])} ${r(signMidZ)}`,
      _light: `${st1.light} 125`, _distance: "460", _lightHDR: "-1 -1 -1 1",
    });
    doc.entity("light", {
      origin: `${r(secFacePos[0])} ${r(secFacePos[1])} ${r(signMidZ)}`,
      _light: `${st2.light} 85`, _distance: "380", _lightHDR: "-1 -1 -1 1",
    });
    // 【R603-e】裙房檐口洗墙灯（实体，0 刷，仅夜间补光）：试拍门禁 shot.too_dark 报 NEON HOTEL 仰拍 mean≈37.7–
    //   38.6（低于 40），目检画面正常但深色玻璃裙房上段在仰角里偏黑。按真实商业裙房“檐口下洗墙”做法，
    //   主立面与次立面各 2 盏 2700K 暖白洗墙灯（距墙 120u、距顶 150u、沿面两端内收 90u），
    //   照亮裙房上部玻璃/腰线与外挑檐口，形成连续街墙光带；不落地扰民也不改变几何/NAV；仅新增实体，不耗 rng。
    let washLightCountLocal = 0;
    if (usePodium) {
      const washZ = zPodTop - 150;
      const putWash = (wx, wy) => {
        doc.entity("light", {
          origin: `${r(wx)} ${r(wy)} ${r(washZ)}`,
          // 【R603-e2】注意：本灯最终还要被 --night-light-scale 0.20 统一缩放（20 倍衰减）；
          //   首版写 85 实拍只剩 17，24 盏也只抬 0.7 码值；这里按未缩放 480（c1/c2）写入 → 最终 96，
          //   量级与街灯（最终 48–68）同档偏高，作为檐口洗墙泛光灯（distance 600、离墙 120u）；
          //   c3 因仰拍余量不足 0.8 由 --wash-light 720 微调（最终 144），通过 ctx.washLight 传入。
          _light: `255 224 188 ${Math.round(ctx.washLight || 480)}`, _distance: "600", _lightHDR: "-1 -1 -1 1",
        });
        washLightCountLocal++;
      };
      // 【R657】洗墙灯随上段退台裙房向内收，保持灯到上段幕墙 120u、沿立面内收 90u 的原始距离，
      //   使 R603-e 定标的夜景洗墙亮度（NEON HOTEL 仰拍门槛）不因退台而衰减。
      const washX = (sgn) => sgn > 0 ? utx1 + 120 : utx0 - 120;
      const washY = (sgn) => sgn > 0 ? uty1 + 120 : uty0 - 120;
      for (const side of [-1, 1]) {
        if (mainAlongX) {
          putWash(washX(sxT), y + side * (uHd - 90));   // 主立面（法向 X）
          putWash(x + side * (uHw - 90), washY(syT));   // 次立面（法向 Y）
        } else {
          putWash(x + side * (uHw - 90), washY(syT));   // 主立面（法向 Y）
          putWash(washX(sxT), y + side * (uHd - 90));   // 次立面（法向 X）
        }
      }
      washLightCount += washLightCountLocal;
    }
    doc.entity("env_sprite", {
      origin: `${r(glowPos[0])} ${r(glowPos[1])} ${r(signMidZ)}`,
      // 【R590】改用官方 VPK 内真实存在的 sprites/light_glow03.vmt（自适应柔光晕），
      //   并把 scale 从 1.6 提到 5.5：1.6 只有几十像素、叠加深色夜景里几乎看不见。
      model: "sprites/light_glow03.vmt",
      // 【R691 修复 v2】实测 VBSP 会把实体 key 按字母序重排：renderamt 排在 rendercolor 前面，
      //   运行期先设 alpha=255 再被 3 分量 rendercolor 的 alpha=0 覆盖（实机 NetProps m_clrRender 高字节=0，精灵不可见）。
      //   因此 rendercolor 必须直接写成 4 分量并带 alpha=255（V_StringToColor32 解析第 4 值到 a），
      //   与 renderamt=255 双保险；rendermode=Additive(5)，GlowProxySize=10 仅作切回 3/9 的防御值。
      rendermode: "5", rendercolor: st1.light + " 255", renderamt: "255",
      // 【R593】scale 5.5→8.5：夜里 6 个光晕要能在远景俯瞰里读出来。
      scale: "8.5", spawnflags: "1", GlowProxySize: "10",
    });
    doc.endDetail();

    obstacles.push([r(x - podHalf), r(y - podHalf), r(x + podHalf), r(y + podHalf)]);
    // 【R600】每栋配楼一层玻璃大堂：记录门洞朝向/尺寸/地坪标高与室内净高，供验收脚本核对可达性
    placed.push({
      name: c.name,
      x, y, w: c.w, d: c.d, h: c.h,
      // 【R625】落位追溯：anchored 为设计锚点偏移，placed 为形状适配后的真实相对塔心向量
      anchoredDx: c.dx, anchoredDy: c.dy, placedDx: relX, placedDy: relY,
      shapeAdapted: spot.adapted, anchorWhy: spot.anchorWhy, shiftU: spot.shiftU,
      podiumH: usePodium ? podiumH : 0,   // 实体裙房总高（含首层大堂 244u）；无裙房试点楼为 0
      legacyPh: ph,                       // 原裙房高（只用于保持总高与塔冠位置）
      topZ: zT2 + 352, mat: c.mat, gTop,
      // 【R603-b】实体裙房元数据：层数/层高/总高/顶标高/平面/塔下段退台平面，供 drawings probe 核对
      // 【R657】补充两段式裙房的退台字段：基座/上段层数、转换带标高、上段平面、四向退距、柱网跨距。
      podium: usePodium ? {
        floors: podiumFloors,
        storyHeightU: c.story,
        heightU: podiumH,
        topZ: zPodTop,
        footprint: [tx0, ty0, tx1, ty1],
        towerLowerFootprint: [pt0x, pt0y, pt1x, pt1y],
        solid: true,
        material: MAT_GLASS,
        twoTier: true,
        baseFloors: R657_STRUCTURE_SPEC.baseFloors,
        upperFloors: upperTierFloors,
        stepZ: r(zStep),
        upperFootprint: [utx0, uty0, utx1, uty1],
        stepBackU: [utx0 - tx0, uty0 - ty0, tx1 - utx1, ty1 - uty1],
        terraceDeckZ: r(zStep + R657_STRUCTURE_SPEC.transferBeltH / 2),
        structuralBayCount: [r657BaysX, r657BaysY],
        baySpacingU: [+baseBayX.toFixed(1), +baseBayY.toFixed(1)],
        baseColumnU: R657_STRUCTURE_SPEC.baseColumnU,
        upperFinU: R657_STRUCTURE_SPEC.finU,
        transferBeltH: R657_STRUCTURE_SPEC.transferBeltH,
        transferBeltOut: R657_STRUCTURE_SPEC.transferBeltOut,
        parapetH: R657_STRUCTURE_SPEC.parapetH,
        structuralElements: {
          baseBayColumns: (r657BaysX - 1) * 2 + (r657BaysY - 1) * 2, // 南北/东西每立面中柱
          baseCornerColumns: 4,
          upperCornerColumns: 4,
          upperFins: 8,
          transferBelts: 1,
          parapetSegments: 8,                     // 4 段玻璃 + 4 段铝扶手
        },
      } : null,
      lobby: {
        entranceFace: entrAlongX ? (sxT > 0 ? "E" : "W") : (syT > 0 ? "N" : "S"),
        doorWidth: lobbyDoorW, doorHeight: lobbyDoorH,
        floorZ: zFloor, ceilZ: zCeil, clearHeight: zCeil - zFloor,
        footprint: [tx0, ty0, tx1, ty1],
      },
    });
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
    // 【R601】花箱补植：planter001_128 是 138×138×34u 的空木纹花槽，R600 实拍（entry_close 前景）
    //   只是一排空箱像未完工。花槽内沿 z≈+31u 处补一株绿植（奇偶交替：灌木 / 大叶室内植物，均为
    //   大厅已有 prop_static 模型、solid=0 不影响 NAV），花箱从“空槽”变为完整广场绿化。
    ent(i % 2 ? "models/props_foliage/mall_bigleaves_plant01.mdl" : "models/props_foliage/urban_bush01.mdl", lx, ly, 32, (i * 67 + 20) % 360);
    propCount += 2;
  });
  // 4 盏广场暖光（落在四角路灯附近，不新增路灯模型；只补光让树/铺装夜间可读）
  for (const [lx, ly] of LAMPS) {
    doc.entity("light", {
      origin: `${r(tx + lx)} ${r(ty + ly)} ${r(gz + 250)}`,
      // 【R601】广场四角暖光由 150/480 提到 190/420：光池更亮更集中，首层铺装出现椭圆暖光斑，
      //   与青/品红霓虹形成冷暖层次；不压环境光，暗片门禁更稳。
      _light: "255 214 158 190", _distance: "420", _lightHDR: "-1 -1 -1 1",
    });
  }
  // 【R601】选景树上照灯（5 棵，其余树保留暗部做对比）：
  //   A 报告规则：景观树在 1/3 树高处设 2700–3000K 上照灯，树冠出现受光面而非纯黑团。
  //   选点对应 key54 视野：南入口迎宾树 2 棵、北广场 1 棵、东/西步道各 1 棵；仅新增实体，不耗 rng。
  for (const ti of [0, 1, 4, 6, 10]) {
    const [lx, ly] = TREES[ti];
    doc.entity("light", {
      origin: `${r(tx + lx)} ${r(ty + ly)} ${r(gz + 78)}`,
      _light: "255 214 160 105", _distance: "280", _lightHDR: "-1 -1 -1 1",
    });
  }

  const result = {
    method: "R571j/R603/R657-city-center-cluster(three-tier podium + structural grid + transfer belt + terrace + glass curtain + beacon) + plaza-furniture",
    towers: placed,
    attempted: CANDIDATES.length,
    skipped,
    // 【R625】形状适配审计：记录网格步长、平面采样安全边与真实重定位栋数/位移
    adaptation: {
      policy: "anchor-first + shape-footprint-3x3 + deterministic-nearest-grid",
      gridStepU: ADAPT_GRID_STEP,
      footprintMarginU: SHAPE_FOOTPRINT_MARGIN,
      adaptedTowers: placed.filter((p) => p.shapeAdapted).length,
      shiftsU: placed.filter((p) => p.shapeAdapted).map((p) => ({ name: p.name, shiftU: p.shiftU })),
    },
    // 【R601】广场四角暖光 4 盏 + 5 棵选景树上照灯（均 0 刷实体）
    furniture: { trees: TREES.length, lamps: LAMPS.length, benches: BENCHES.length, planters: PLANTERS.length, planterPlants: PLANTERS.length, treeUplights: 5, props: propCount, lights: LAMPS.length + 5 },
    // 【R587/R603-b】裙房霓虹：每栋 2 灯箱 + 2 檐口带 + 1 转角竖管（有裙房时拆裙房段/塔段 2 刷）
    neon: { signsPerTower: 2, barsPerTower: 2, tubesPerTower: 1, brushes: placed.length * 5, lights: placed.length * 2, sprites: placed.length },
    podium: {
      spec: PODIUM_SPEC,
      // 【R657】现代结构规格与三段式裙房汇总（供 r657_structure_probe 核对）
      structureSpec: R657_STRUCTURE_SPEC,
      twoTier: true,
      towers: placed.filter((p) => p.podium).length,
      floors: placed.filter((p) => p.podium).map((p) => p.podium.floors),
      heightsU: placed.filter((p) => p.podium).map((p) => p.podium.heightU),
      baseFloors: placed.filter((p) => p.podium).map((p) => p.podium.baseFloors),
      upperFloors: placed.filter((p) => p.podium).map((p) => p.podium.upperFloors),
      upperFootprints: placed.filter((p) => p.podium).map((p) => p.podium.upperFootprint),
      bayCounts: placed.filter((p) => p.podium).map((p) => p.podium.structuralBayCount),
      stepBackMinU: Math.min(...placed.filter((p) => p.podium).flatMap((p) => p.podium.stepBackU)),
      // 【R603-e】每栋 2 盏裙房檐口洗墙灯（实体，0 刷），供门禁/报告核对
      washLights: washLightCount,
    },
    brushEstimate: placed.length * 74,
  };
  if (typeof log === "function") {
    const podN = placed.filter((p) => p.podium).length;
    log(`城市中心配景：高层 ${placed.length} 栋（实体裙房 ${podN} 栋，最高 ${Math.max(0, ...placed.map((p) => p.h))}u），广场家具 ${propCount} 件`);
  }
  return result;
}

// 【R585】360° 远景城市幕墙：R578 的 15 栋偏移是相对旧西南角塔心，R584 迁塔到 (-1200,1200) 后
//   若继续沿用会整体移进可玩区西北侧（压配楼/路线）。现改为围绕地图中心沿“方形外环”自动生成 24 栋：
//   近环 1.16–1.20 倍半幅、高 22–31m；远环 1.46–1.51 倍半幅、高 32–40m；所有中心都落在 RECT 外且
//   内侧面距边界 ≥370u，绝不进入可玩区/不占 obstacles。近低远高形成两层剪影，四面都有天际线。
//   每栋 1 把世界刷（24 栋≈+9 栋 vs R578 15 栋），不消耗 rng。
const BACKDROP_MATS = [MAT_COMP7, MAT_COMP5, MAT_COMP3, MAT_GLASS, MAT_COMP7, MAT_COMP5];
const BACKDROP_COUNT = 24;

export function buildBackdropSkyline(doc, ctx) {
  const { RECT, H, log } = ctx;
  const r = (v) => Math.round(v);
  const ccx = (RECT[0] + RECT[2]) / 2, ccy = (RECT[1] + RECT[3]) / 2;
  const hx = (RECT[2] - RECT[0]) / 2, hy = (RECT[3] - RECT[1]) / 2;
  let n = 0;
  for (let i = 0; i < BACKDROP_COUNT; i++) {
    // 角度错开 0.13rad，避免正好堵在主路/主路线轴线尽头显得像一堵墙
    const a = (i / BACKDROP_COUNT) * Math.PI * 2 + 0.13;
    const far = i % 2 === 1;
    // 方形等距外环：按方向向量除以 max(|cos|,|sin|)，让环贴合方形地图边界而非圆形
    const ux = Math.cos(a), uy = Math.sin(a);
    const m = Math.max(Math.abs(ux), Math.abs(uy)) || 1;
    const ring = far ? 1.46 + 0.05 * (((i * 7) % 5) / 4) : 1.16 + 0.04 * (((i * 5) % 4) / 3);
    const x = Math.round(ccx + (ux / m) * hx * ring);
    const y = Math.round(ccy + (uy / m) * hy * ring);
    const w = 620 + ((i * 37) % 5) * 28;   // 620–732u 宽
    const d = 580 + ((i * 29) % 5) * 26;   // 580–684u 深
    const h = far ? 1250 + ((i * 53) % 4) * 110 : 850 + ((i * 41) % 4) * 120; // 远 32–40m / 近 22–31m
    const mat = BACKDROP_MATS[(i + (far ? 2 : 0)) % BACKDROP_MATS.length];
    const g = Math.round(H(x, y));
    const sideMats = { top: MAT_ROOF, side: mat, bottom: NODRAW, uv: 1.0 };
    doc.box(x - w / 2, y - d / 2, g - 300, x + w / 2, y + d / 2, g + h, sideMats);
    n++;
  }
  if (typeof log === "function") log(`远景城市幕墙：${n} 栋单盒剪影（360° 方形外环，世界边界外，不占可玩区）`);
  return { towers: n, method: "R585-360-square-ring-backdrop" };
}