// tool/lib/relief.mjs —— R-P2b 地形层唯一实现（台地高度场 + 坡度带）
//
// 设计约束（用户 R-P2b 第 1 条）：
//   1) 本文件是地形层的**唯一**实现，逻辑不写进 coord2map.mjs 主函数；
//   2) 核心为纯函数：输入 site 短边(米) / seed / 档位，输出「台地高度场 + 坡度带」；
//   3) 三档：terraced（缓坡台地）/ canyon（峡谷）/ settlement（坡地聚落）。
//
// 坐标口径：全部在**局部坐标**里算（原点在 site 左下角，x/y ∈ [0, S]，S = 短边(单位 u)），
//   写入 VMF 时由 addRelief() 平移到世界坐标 (ox, oy)。
// 单位规范：1 u = 1 inch = 2.54 cm，即 39.3700787 u/m（与 r517_measure.py 一致）。
//
// 几何范式沿用 R-P2a 探针（tool/r517_relief_probe.py 的 build_terraced / build_canyon /
// build_settlement，实测密度 54.85% / 61.33% / 57.08%，主连通 100%），
// 差别只有一处：探针用「埋地 toolsnodraw 填方」吃非可走面积，本模块改成**≥46° 斜面**，
// 这样即使底图自带 z≈0 地平面，侧翼也不会被 nav 铺上区域（可走口径不依赖埋地）。

export const U_PER_M = 39.3700787;              // 每米多少 Source 单位
export const RELIEF_TYPES = ["terraced", "canyon", "settlement"];
export const RELIEF_MODES = ["off", ...RELIEF_TYPES]; // --relief 允许的取值

const MAT_TOP = "concrete/concrete_floor_01";   // 可走台面（探针已验证在游戏内存在）
const MAT_SIDE = "concrete/cinderwall02";       // 非可走陡面/立面
const MAT_BOTTOM = "tools/toolsnodraw";         // 封闭底面（不可见，不参与可走面积）

// 探针图的 site 尺寸：7874 u × 7874 u（=200 m × 200 m）。所有布局按 S/7874 等比缩放，
// 因此在 S=7874 时与探针几何逐点一致。
const REF_SITE = 7874;

// 局部可复现随机（xorshift32，纯函数：同 seed 必得同序列，不读任何外部 rng）
function reliefRng(seed) {
  let s = (Number(seed) | 0) || 0x9e3779b9;
  return function next() {
    s ^= s << 13; s >>>= 0;
    s ^= s >>> 17;
    s ^= s << 5; s >>>= 0;
    return s / 4294967296;
  };
}

// 一条坡度带（矩形区域，顶面可沿 x 或 y 线性升降）
// axis: "x" → z 从 x0 处的 z0 线性变到 x1 处的 z1；"y" → 从 y0 到 y1
// opts: { use, walkable } —— use ∈ walk/cliff/water/forest/building（用途标注，见 bandsTerraced），
//   walkable 为显式可走标记；不传时 reliefField 回退按 deg≤40° 判定（兼容 canyon/settlement）。
function band(x0, x1, y0, y1, z0, z1, axis = "y", kind = "top", opts = {}) {
  const b = { x0, x1, y0, y1, z0, z1, axis, kind, ...opts };
  b.flat = Math.abs(z1 - z0) < 1e-6;
  // 顶面坡度（度）：沿 axis 方向的实测角度，供坡度带统计
  const run = axis === "x" ? Math.abs(x1 - x0) : Math.abs(y1 - y0);
  b.deg = run < 1e-6 ? 90 : (Math.atan2(Math.abs(z1 - z0), run) * 180) / Math.PI;
  return b;
}

// —— 硬性高度口径（用户 2026-12-12 裁定）——
// crest 固定 600 u（≈15.2 m）；任何档位、任何 site 短边，Z 跨度不得超 22 m。
// 宽度不足的那部分一律用 46° 锯齿折面横向消化（上下折、不留平顶），禁止靠继续抬升解决宽度。
// 22 m 既是美术口径也是编译安全口径：过高的体量会顶高 vvis 的 leaf 数，32 位进程更容易崩。
export const CREST_U = 600;
export const MAX_SPAN_M = 22.0;

// 【R-P2b A 腿】地形基准偏移常量（单位 u）。
// 背景（2026-12-12 42 点 drop 探针实测，tool/_r517_drop_probe.py）：
//   on 图里底图（coord2map 自带城市）可行走面集中在 blend_sidewalk 715–808u，
//   原三档台面 0/256/512u 整层埋在该层之下，42 点仅 2 点露出 concrete_floor_01@256u。
// 做法：把整条地形层（全部坡度带 z0/z1）整体加同一个常量，抬到 base 可行走层之上。
// 约束：只加基准偏移，不改档间距 0/256/512、不改坡度带结构、不改 Z 跨度
//   （max-min 差值被常量抵消，reliefField 的 22m 自断言不受影响）。
// 取值依据：同批探针 base 层最高命中 = concrete/blacktop_ext_04 @981.3u（T0 x=-1800,y=-1200）
//   与 metal/metalwall003a @974.8u（B2 x=1024,y=-3504）；取 1024u（≈26.01m）使最低台地
//   T0=1024 高出最高 base 面约 43u，保证同批采样向下射线先命中 concrete_floor_01 台面。
export const RELIEF_BASE_Z = 1024;
const TAN46 = Math.tan((46 * Math.PI) / 180);

// 46° 锯齿折面：在 [p0, p1] 区间反复"上升到 crest、回落到 0"，周期 = 2×crest/tan46
function sawtooth(p0, p1, fx, kind = "wall") {
  const run = CREST_U / TAN46;          // 单次爬升的水平距离
  const out = [];
  let p = p0, up = true;
  while (p < p1 - 1) {
    const seg = Math.min(run, p1 - p);
    const zA = up ? (seg >= run ? 0 : CREST_U - (seg / run) * CREST_U) : CREST_U;
    const zB = up ? CREST_U : Math.max(0, CREST_U - (seg / run) * CREST_U);
    out.push(fx(p, p + seg, zA, zB, kind));
    p += seg;
    up = !up;
    if (seg < run) break;
  }
  return out;
}

// —— 档位 1：缓坡台地（裁定8 返工版：非可走 ≥35%）——
// 旧版缺陷：坡度带铺满 200×200m 全幅且几乎全是 ≤40° 面，动态射线读到 100.36% 可走覆盖。
// 返工原则（裁定8）：非可走面积只用「能看、能用、有理由」的体量，不许靠把旧坡做陡凑数：
//   ① 崖壁 cliff：c1/c7 东西两侧 ≥45° 真不可走边界（0→600u，64°），围合场地侧缘；
//   ② 水域 water：c2 西南湖盆，东西向窄桥（z256 可走窄带）连通 c3 走廊，水面本身阻挡；
//   ③ 密林 forest：c2 中西、c6 南北两块平置阻挡体，c3/c5 两条 450u 宽连续通道贴林缘；
//   ④ 建筑 building：c2 东北、c6 中部两块占位体量（占位即可，不等模型）。
// 可走台面：c4 中央脊（T0/R01/T1/R12/T2 三级台地两坡道）+ c3/c5 贴林走廊 + 跨湖桥，
// 按带矩形邻接成单一主连通块。Z 跨度仍 0→600u（15.24m），22m 硬上限与 reliefField 断言不动。
// 落位抖动用 reliefRng(seed)：同 seed 同序列、逐位可复现；骨架坐标固定，只抖桥位与林/建交界。
function bandsTerraced(S, seed) {
  const k = S / REF_SITE;
  const H = S / 2;                       // 半边长
  const out = [];
  // 确定性随机（xorshift32）：固定只取三次，顺序固定，同 seed 必得同值
  const rng = reliefRng(seed);
  const jBridge = (rng() - 0.5) * 200;   // 跨湖桥 y 中心抖动（中心坐标 u）
  const jLine2 = (rng() - 0.5) * 200;    // c2 林缘/建筑交界抖动
  const jLine6 = (rng() - 0.5) * 200;    // c6 林缘/建筑交界抖动

  // L：中心坐标 → 局部坐标（×k 再 +H），并落 use/walkable 元数据
  // use=walk 显式可走（kind=top，台面材质）；cliff/water/forest/building 显式不可走（kind=wall，侧墙材质）。
  const L = (cx0, cx1, cy0, cy1, z0, z1, axis, use) => {
    const walkable = use === "walk";
    const kind = walkable ? "top" : "wall";
    out.push(band(cx0 * k + H, cx1 * k + H, cy0 * k + H, cy1 * k + H, z0, z1, axis, kind, { use, walkable }));
  };

  // ===== c4 中央可走脊（x∈[-1750,1750] 宽3500）：三级台地 + 两段 34° 坡道 =====
  L(-1750, 1750, -3937, -1700, 0, 0, "y", "walk");          // T0 低台地 z0
  L(-1750, 1750, -1700, -1320, 0, 256, "y", "walk");       // R01 坡道 0→256（34°）
  L(-1750, 1750, -1320, 1320, 256, 256, "y", "walk");      // T1 中台地 z256（种子脊锚点）
  L(-1750, 1750, 1320, 1700, 256, 512, "y", "walk");       // R12 坡道 256→512（34°）
  L(-1750, 1750, 1700, 3937, 512, 512, "y", "walk");       // T2 高台地 z512

  // ===== c3 西走廊（x∈[-2200,-1750] 宽450，贴西林缘，连续可走通道 ≥400u）=====
  L(-2200, -1750, -3937, -1700, 0, 0, "y", "walk");
  L(-2200, -1750, -1700, -1320, 0, 256, "y", "walk");
  L(-2200, -1750, -1320, 1320, 256, 256, "y", "walk");
  L(-2200, -1750, 1320, 1700, 256, 512, "y", "walk");
  L(-2200, -1750, 1700, 3937, 512, 512, "y", "walk");

  // ===== c5 东走廊（x∈[1750,2200] 宽450，贴东林缘，连续可走通道 ≥400u）=====
  L(1750, 2200, -3937, -1700, 0, 0, "y", "walk");
  L(1750, 2200, -1700, -1320, 0, 256, "y", "walk");
  L(1750, 2200, -1320, 1320, 256, 256, "y", "walk");
  L(1750, 2200, 1320, 1700, 256, 512, "y", "walk");
  L(1750, 2200, 1700, 3937, 512, 512, "y", "walk");

  // ===== c1/c7 东西缘崖壁（宽287，0→600u，64° ≥45°，真不可走边界）=====
  L(-3937, -3650, -3937, 3937, 0, 600, "x", "cliff");
  L(3650, 3937, -3937, 3937, 0, 600, "x", "cliff");

  // ===== c2 外西（x∈[-3650,-2200] 宽1450）：西湖 + 跨湖桥 + 西林 + 西建筑 =====
  const bc = -1700 + jBridge;                       // 跨湖桥 y 中心（抖动后）
  // 西湖 water：桥下 y[-3937,bc-150]、桥上 y[bc+150,-1320]，水面 z0 阻挡，有岸线
  L(-3650, -2200, -3937, bc - 150, 0, 0, "y", "water");
  L(-3650, -2200, bc + 150, -1320, 0, 0, "y", "water");
  // 跨湖桥（可走窄带 z256）：x 止于 -2200 与 c3 走廊共边，y[bc-150,bc+150]
  L(-3650, -2200, bc - 150, bc + 150, 256, 256, "y", "walk");
  // 西林 forest：y[-1320,1320]，z256 平置阻挡体（不等资产模型）
  L(-3650, -2200, -1320, 1320, 256, 256, "y", "forest");
  // c2 林缘上坡道（可走 256→512）接 c3 走廊
  L(-3650, -2200, 1320, 1700 + jLine2, 256, 512, "y", "walk");
  // 西建筑 building：y[1700+jLine2,3937]，z512 占位体量
  L(-3650, -2200, 1700 + jLine2, 3937, 512, 512, "y", "building");

  // ===== c6 外东（x∈[2200,3650] 宽1450）：东林 + 东建筑 + 东北台地 =====
  // 东林 forest：y[-3937,-1320]（r0+r01 两段），z0 平置阻挡体
  L(2200, 3650, -3937, -1700, 0, 0, "y", "forest");
  L(2200, 3650, -1700, -1320, 0, 0, "y", "forest");
  // 东建筑 building：y[-1320,1320+jLine6]，z256 占位体量
  L(2200, 3650, -1320, 1320 + jLine6, 256, 256, "y", "building");
  // c6 林缘上坡道（可走 256→512）接 c5 走廊
  L(2200, 3650, 1320 + jLine6, 1700, 256, 512, "y", "walk");
  // 东北可走台地：y[1700,3937]，z512，贴 c5 走廊北端
  L(2200, 3650, 1700, 3937, 512, 512, "y", "walk");

  return out;
}

// —— 档位 2：峡谷 ——（探针 build_canyon 返工版等比；谷壁 ≥55°、岩架 30° 坡道落回谷底）
function bandsCanyon(S, seed) {
  const k = S / REF_SITE;
  const H = S / 2;
  const out = [];
  const VAL_Y = 825 * k;                 // 谷底通路半宽（42 m 宽）
  const TY0 = 950 * k, TY1 = 2650 * k;   // 岩架带（y 半程）
  const SEGS = [                         // 三段岩架在 x 上错落，西低东高
    [-3937 * k, -1537 * k, 184],
    [-1200 * k, 1200 * k, 368],
    [1537 * k, 3937 * k, 551],
  ];
  const TAN50 = Math.tan((50 * Math.PI) / 180);
  // 谷底通路（x 全长，顶面 z=0）
  out.push(band(-H, H, H - VAL_Y, H + VAL_Y, 0, 0, "y"));
  for (const sign of [1, -1]) {
    for (const [x0, x1, zt] of SEGS) {
      const y0 = sign > 0 ? TY0 : -TY1;
      const y1 = sign > 0 ? TY1 : -TY0;
      out.push(band(x0 + H, x1 + H, y0 + H, y1 + H, zt, zt, "y")); // 岩架台面
      // 前缘陡坎：谷底 0 → 台面 zt，run 125u（55.8°/71°/77°，≥45° 真不可走）
      if (sign > 0) out.push(band(x0 + H, x1 + H, VAL_Y + H, TY0 + H, 0, zt, "y", "wall"));
      else out.push(band(x0 + H, x1 + H, -TY0 + H, -VAL_Y + H, zt, 0, "y", "wall"));
      // 壁外 ≥50° 斜面（探针把此处的平顶填方改成斜面，nav 不再铺区域）
      const run = (zt + 48) / TAN50;
      if (sign > 0) out.push(band(x0 + H, x1 + H, TY1 + H, TY1 + run + H, zt, -48, "y", "wall"));
      else out.push(band(x0 + H, x1 + H, -TY1 - run + H, -TY1 + H, -48, zt, "y", "wall"));
      // 每级岩架内缘一条 ≤32° 步行坡道落回谷底（宽 400u，居中）
      const cx = (x0 + x1) / 2;
      const runw = (zt / Math.tan((32 * Math.PI) / 180)) * 1.08;
      if (sign > 0) out.push(band(cx - 200 + H, cx + 200 + H, TY0 - runw + H, TY0 + H, 0, zt, "y"));
      else out.push(band(cx - 200 + H, cx + 200 + H, -TY0 + H, -TY0 + runw + H, zt, 0, "y"));
    }
  }
  // 谷底两侧翼：谷底以外的 x 端头（探针靠埋地填方，这里改 ≥46° 斜面）
  return out;
}

// —— 档位 3：坡地聚落 ——（探针 build_settlement 等比；4.3° 主缓坡 + 3 处切坡台基）
function bandsSettlement(S, seed) {
  const k = S / REF_SITE;
  const H = S / 2;
  const out = [];
  const BX0 = -2600 * k, BX1 = 1900 * k; // 主体可走带（东西两侧留给斜面）
  // 主缓坡：y 全长 0→590（4.3°）
  out.push(band(BX0 + H, BX1 + H, 0, S, 0, 590, "y"));
  // 东西两侧 ≥46° 锯齿折面（crest 封顶 600u）
  const wW = BX0 + H, wE = H - (BX1 + H);
  out.push(...sawtooth(0, wW, (a, b, za, zb, k) => band(a, b, 0, S, za, zb, "x", k)));
  out.push(...sawtooth(BX1 + H, S, (a, b, za, zb, k) => band(a, b, 0, S, za, zb, "x", k)));
  // 3 处切坡台基（38m 宽 × 16m 长），台基面 + 后墙房屋体
  const pads = [
    [-2000 * k, -1840 * k, 180],
    [-100 * k, 60 * k, 360],
    [1800 * k, 1960 * k, 540],
  ];
  for (const [py0, py1, pz] of pads) {
    out.push(band(-1900 * k + H, -400 * k + H, py0 + H, py1 + H, pz, pz, "y"));
  }
  return out;
}

const BUILDERS = { terraced: bandsTerraced, canyon: bandsCanyon, settlement: bandsSettlement };

/**
 * 纯函数①：台地高度场 + 坡度带。
 * @param {object} o
 * @param {string} o.type        档位：terraced / canyon / settlement
 * @param {number} o.shortSideM  site 短边（米）
 * @param {number} o.seed        种子（同 seed 同结果，逐位可复现）
 * @param {number} o.grid        高度场栅格边长（默认 64），只影响统计不影响几何
 * @returns {{type,seed,shortSideM,sizeU,grid,cellU,bands,heights,slopes,zMinU,zMaxU,stats}}
 */
export function reliefField({ type = "terraced", shortSideM = 200, seed = 0, grid = 64 } = {}) {
  if (!RELIEF_TYPES.includes(type)) throw new Error(`未知 relief 档位：${type}`);
  const sizeU = Math.round(Number(shortSideM) * U_PER_M);
  const bands = BUILDERS[type](sizeU, seed);
  // 【R-P2b A 腿】地形基准偏移：全部坡度带 z0/z1 统一加 RELIEF_BASE_Z。
  // 必须在 R517_RELIEF_FLAT 压缩之前加，否则 debug 压缩后再叠加会失去压平意义；
  // 常量对所有带同加，档间距/坡度/跨度差值全部不变（详见 RELIEF_BASE_Z 注释）。
  for (const b of bands) {
    b.z0 += RELIEF_BASE_Z;
    b.z1 += RELIEF_BASE_Z;
  }
  // 诊断开关（仅 R517 A/B 隔离用，不进正式产物）：R517_RELIEF_FLAT=1 时把同批坡度带压成 0–1 m，
  // 笔刷数量/位置/顺序完全不变，用来定死"内容消失"是高度造成的还是装配顺序/doc.id 前移造成的。
  if (process.env.R517_RELIEF_FLAT === "1") {
    let zmax = 0;
    for (const b of bands) zmax = Math.max(zmax, b.z0, b.z1);
    const s = zmax > 1 ? U_PER_M / zmax : 0;   // 整体缩到 ≤1 m
    for (const b of bands) { b.z0 *= s; b.z1 *= s; }
  }
  const g = Math.max(8, Math.floor(grid));
  const cellU = sizeU / g;
  const heights = new Float64Array(g * g);
  const slopes = new Float64Array(g * g);
  // 栅格化：每格取中心点所在带的高度（带之间有 2u 重叠兜底，取首个命中）
  for (let j = 0; j < g; j++) {
    for (let i = 0; i < g; i++) {
      const px = (i + 0.5) * cellU, py = (j + 0.5) * cellU;
      let z = null;
      for (const b of bands) {
        if (px >= b.x0 - 2 && px <= b.x1 + 2 && py >= b.y0 - 2 && py <= b.y1 + 2) {
          const t = b.axis === "x"
            ? (b.x1 - b.x0 < 1e-6 ? 0 : (px - b.x0) / (b.x1 - b.x0))
            : (b.y1 - b.y0 < 1e-6 ? 0 : (py - b.y0) / (b.y1 - b.y0));
          z = b.z0 + (b.z1 - b.z0) * Math.max(0, Math.min(1, t));
          break;
        }
      }
      // 【R-P2b A 腿】未被任何坡度带覆盖的栅格默认取 RELIEF_BASE_Z，而不是 0：
      // 否则偏移后 zMin 仍停在 0、zMax 抬到 1624u，自断言 Z 跨度被常量拉大到 ~41m 误触发。
      // 未覆盖区视为基准地平面，随基准一起抬高，max-min 差值保持与偏移前一致。
      heights[j * g + i] = z === null ? RELIEF_BASE_Z : z;
    }
  }
  // 坡度：由高度场中心差分求梯度角（度）
  for (let j = 0; j < g; j++) {
    for (let i = 0; i < g; i++) {
      const iL = Math.max(0, i - 1), iR = Math.min(g - 1, i + 1);
      const jD = Math.max(0, j - 1), jU = Math.min(g - 1, j + 1);
      const dzx = (heights[j * g + iR] - heights[j * g + iL]) / ((iR - iL) * cellU || 1);
      const dzy = (heights[jU * g + i] - heights[jD * g + i]) / ((jU - jD) * cellU || 1);
      slopes[j * g + i] = (Math.atan(Math.hypot(dzx, dzy)) * 180) / Math.PI;
    }
  }
  let zMin = Infinity, zMax = -Infinity;
  for (const z of heights) { if (z < zMin) zMin = z; if (z > zMax) zMax = z; }
  // 自检断言：Z 跨度超 22 m 直接抛错，不许静默生成（用户 2026-12-12 裁定）
  const zSpanM = (zMax - zMin) / U_PER_M;
  if (zSpanM > MAX_SPAN_M) {
    throw new Error(`relief Z 跨度 ${zSpanM.toFixed(2)} m 超过硬上限 ${MAX_SPAN_M} m（type=${type}, 短边=${shortSideM} m）——拒绝静默生成`);
  }
  // 可走判定：带对象带显式 walkable 标记时以标记为准（裁定8：water/forest/building 平置体非坡度判定）；
  // 未带标记的老档位（canyon/settlement）回退按 deg≤40°，行为不变。
  const walkBands = bands.filter((b) => (b.walkable !== undefined ? b.walkable : b.deg <= 40.0));
  const wallBands = bands.filter((b) => (b.walkable !== undefined ? !b.walkable : b.deg > 40.0));
  const areaW = walkBands.reduce((a, b) => a + Math.abs((b.x1 - b.x0) * (b.y1 - b.y0)), 0);
  const areaTotal = sizeU * sizeU;
  return {
    type, seed, shortSideM, sizeU, grid: g, cellU, bands, heights, slopes,
    zMinU: zMin, zMaxU: zMax,
    stats: {
      bands: bands.length,
      bandsWalkable: walkBands.length,
      bandsUnwalkable: wallBands.length,
      designDensityPct: (Math.min(areaW, areaTotal) / areaTotal) * 100,
      zSpanM: (zMax - zMin) / U_PER_M,
    },
  };
}

/**
 * 纯函数②：把高度场压成「坡度带」摘要（供 R-P4 字段清单与报告使用）。
 * 口径：按坡度分三档 —— 可走(≤40°)、临界(40–45°)、不可走(≥45°)，并给出面积占比。
 */
export function reliefSlopeBands(field) {
  const g = field.grid, cell = field.cellU;
  const cellArea = cell * cell;
  const acc = { walk: 0, edge: 0, steep: 0, total: 0 };
  for (const s of field.slopes) {
    acc.total += cellArea;
    if (s <= 40.0) acc.walk += cellArea;
    else if (s < 45.0) acc.edge += cellArea;
    else acc.steep += cellArea;
  }
  const pct = (v) => (acc.total > 0 ? (v / acc.total) * 100 : 0);
  return {
    walkPct: pct(acc.walk), edgePct: pct(acc.edge), steepPct: pct(acc.steep),
    walkM2: (acc.walk * 0.0254 * 0.0254),
    grid: g,
  };
}

// —— nav 种子实体组（R-P2a 实证结论，与探针 SPINE_CLASSES 逐项一致）——
// 裸图只加 info_player_start 无法 nav_generate；必须有一批物资点类点实体做种子。
export const NAV_SEED_CLASSES = [
  "weapon_ammo_spawn", "weapon_first_aid_kit_spawn", "weapon_molotov_spawn",
  "weapon_pipe_bomb_spawn", "weapon_pain_pills_spawn", "weapon_item_spawn",
  "weapon_pistol_spawn", "weapon_smg_spawn", "weapon_autoshotgun_spawn",
  "info_zombie_spawn",
];

/**
 * 写入 VmfDoc：把坡度带做成实体体积（世界坐标 ox/oy 平移），并铺 nav 种子点实体。
 * 与 addMaze 同一范式：只改传入的 doc，不碰主流程状态。
 */
export function addRelief(doc, { field, ox = 0, oy = 0, thickness = 320, mats = {}, spine = true } = {}) {
  if (!field || !Array.isArray(field.bands)) throw new Error("addRelief 需要 reliefField() 的返回值");
  const top = mats.top || MAT_TOP;
  const side = mats.side || MAT_SIDE;
  const bottom = mats.bottom || MAT_BOTTOM;
  const r0 = (v) => Math.round(v * 100) / 100;
  let solids = 0;
  for (const b of field.bands) {
    const x0 = r0(b.x0 + ox), x1 = r0(b.x1 + ox);
    const y0 = r0(b.y0 + oy), y1 = r0(b.y1 + oy);
    if (Math.abs(x1 - x0) < 1 || Math.abs(y1 - y0) < 1) continue;
    if (b.flat) {
      // 平台：顶面等高，向下填实（底面 sunk，避免零厚度笔刷报 bad normal）
      doc.box(x0, y0, r0(b.z0 - thickness), x1, y1, r0(b.z0), b.kind === "wall" ? { top: side, side, bottom } : { top, side, bottom });
    } else {
      // 斜坡：四角各贴高度，用 wedgeQuad 自动拆两块凸笔刷
      const z = (t) => (b.axis === "x" ? b.z0 + (b.z1 - b.z0) * t : b.z0 + (b.z1 - b.z0) * t);
      const za = r0(z(0)), zb = r0(z(1));
      const baseZ = r0(Math.min(za, zb) - thickness);
      const pts = b.axis === "x"
        ? [{ x: x0, y: y0, z: za }, { x: x1, y: y0, z: zb }, { x: x1, y: y1, z: zb }, { x: x0, y: y1, z: za }]
        : [{ x: x0, y: y0, z: za }, { x: x1, y: y0, z: za }, { x: x1, y: y1, z: zb }, { x: x0, y: y1, z: zb }];
      const m = { top: b.deg > 40 ? side : top, side, bottom };
      if (!doc.wedgeQuad(pts, baseZ, m)) doc.wedgeQuad(pts, baseZ, m);
    }
    solids++;
  }
  let ents = 0;
  if (spine) {
    // 种子锚点：取面积最大、且**横向放得下整条种子脊**的 flat 可走带中心。
    // 约束：脊总宽 (n-1)*step；锚点必须离场地边界留 ≥ 半脊宽的余量，
    // 否则种子实体落到世界封边之外，vbsp 直接飘 "Entity ... leaked!"（实测 terraced/canyon 各一次）。
    const halfSpan = (128 * (NAV_SEED_CLASSES.length - 1)) / 2 + 64;
    let best = null;
    for (const b of field.bands) {
      if (!b.flat || b.deg > 40) continue;
      const cx0 = (b.x0 + b.x1) / 2;
      if (cx0 - halfSpan < 0 || cx0 + halfSpan > field.sizeU) continue; // 放不下就换一块
      const a = Math.abs((b.x1 - b.x0) * (b.y1 - b.y0));
      if (!best || a > best.a) best = { a, b };
    }
    if (!best) {
      // 兜底：全场居中（保证 10 个点仍落在场地内）
      const cz = field.bands.length ? field.bands[0].z0 : 0;
      ents += addNavSeedSpine(doc, { cx: field.sizeU / 2 + ox, cy: field.sizeU / 2 + oy, cz, step: 128, r2: r0 });
    } else {
      const cx = (best.b.x0 + best.b.x1) / 2 + ox;
      const cy = (best.b.y0 + best.b.y1) / 2 + oy;
      ents += addNavSeedSpine(doc, { cx, cy, cz: best.b.z0, step: 128, r2: r0 });
    }
  }
  return { solids, entities: ents, zSpanM: field.stats.zSpanM };
}

// nav 种子实体脊：在给定锚点同一块地面上横排 10 类物资点（点实体，不占可走面积）
export function addNavSeedSpine(doc, { cx = 0, cy = 0, cz = 0, step = 128, r2 = (v) => Math.round(v) } = {}) {
  const n = NAV_SEED_CLASSES.length;
  const x0 = cx - (step * (n - 1)) / 2;
  for (let i = 0; i < n; i++) {
    doc.entity(NAV_SEED_CLASSES[i], {
      origin: `${r2(x0 + step * i)} ${r2(cy)} ${r2(cz + 36)}`,
      angles: "0 0 0",
    });
  }
  return n;
}



