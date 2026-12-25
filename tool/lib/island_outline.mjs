// tool/lib/island_outline.mjs —— R623 海岛有机轮廓（双瓣花生 / 月牙湾 / 三岬双湾）
//
// 设计原则（中文注释，便于后续维护）：
//   1. 轮廓函数返回“归一化离岸距离” s：s <= 1 为陆地，s > 1 为海；数值越小越靠岛心。
//   2. 同一函数同时驱动三处：地形高度海岸带、内容生成裁剪（inRegion）、统计与灯塔岬角锚点，
//      避免“地形一套轮廓、建筑一套轮廓”出现房屋站在海里的旧问题。
//   3. 三个形态分别对应三关，便于在生成参数里显式绑定：
//        peanut   —— 沿西南—东北对角线的双瓣花生，腰部两侧形成两个海湾；
//        crescent —— 北岸宽肩 + 南部月牙大湾，东南/西南两角伸出月牙岬；
//        cove     —— 北岸宽肩 + 南侧双湾，中央南岬与东、西两岬（三岬双湾）。
//   4. 仅增加低频小扰动（幅度约 0.04 归一化，≈4~6m），保留设计轮廓可读性，不做碎锯齿。
import { UNITS_PER_METER } from "./geo.mjs";

const SQ2 = Math.SQRT1_2;
export const ISLAND_OUTLINES = ["peanut", "crescent", "cove"];

/** 平滑阶跃：把 0..1 线性段变成连续可导过渡，避免海岸线出现折角台阶 */
function smooth01(t) {
  const x = Math.max(0, Math.min(1, t));
  return x * x * (3 - 2 * x);
}

/** 低频有机岸线扰动：三组不同频率/相位的谐波，幅度小，保证轮廓仍是设计形状 */
function coastPerturb(u, v, ph) {
  return 0.030 * Math.sin(2.3 * u + 1.9 * v + ph)
    + 0.022 * Math.sin(4.7 * u - 3.3 * v + 1.7 * ph)
    + 0.012 * Math.sin(8.1 * u + 6.4 * v + 2.3 * ph);
}

/** 基础轮廓场（不叠加岸线扰动）；u/v 为按 RECT 半宽半高归一化坐标 */
function baseField(name, u, v) {
  if (name === "peanut") {
    // 双瓣花生：旋转到西南—东北对角线，a 为长轴、b 为短轴；
    // 两瓣圆心 ±0.50、半轴 0.70×0.52，腰部自然收窄并覆盖两端 55m 路线广场。
    const a = (u + v) * SQ2;
    const b = (-u + v) * SQ2;
    let s = 99;
    for (const a0 of [-0.50, 0.50]) {
      const q = ((a - a0) / 0.70) ** 2 + (b / 0.52) ** 2;
      s = Math.min(s, Math.sqrt(q));
    }
    return s;
  }
  if (name === "crescent" || name === "cove") {
    // 主椭圆覆盖东/西/北三个 55m 广场；北肩椭圆补足东北/西北广场上沿，
    // 解决纯椭圆四角削圆会切掉路线广场的问题。
    const o1 = Math.sqrt((u / 0.985) ** 2 + ((v - 0.005) / 1.0) ** 2);
    const o2 = Math.sqrt((u / 0.90) ** 2 + ((v - 0.50) / 0.59) ** 2);
    const outer = Math.min(o1, o2);
    if (name === "crescent") {
      // 南部月牙湾：湾心在 (0.05,-1.05)，半轴 0.68×0.62；湾内 bay<1 => 2-bay>1（判海）。
      const bay = Math.sqrt(((u - 0.05) / 0.68) ** 2 + ((v + 1.05) / 0.62) ** 2);
      return Math.max(outer, 2.0 - bay);
    }
    // 三岬双湾：两个湾心压到南缘以下（v≈-1.04），避免湾口切到东/西路线广场的南角。
    const bay1 = Math.sqrt(((u + 0.46) / 0.34) ** 2 + ((v + 1.04) / 0.62) ** 2);
    const bay2 = Math.sqrt(((u - 0.58) / 0.32) ** 2 + ((v + 1.02) / 0.58) ** 2);
    // 三岬关保留双湾形态；肩部已加宽到 0.90×0.59，保证旧 loop 路线三个广场 3×3 采样全在陆内。
    return Math.max(outer, 2.0 - Math.min(bay1, bay2));
  }
  return 99; // 未知名称按海处理，调用方在入口已做白名单校验
}

/** 原始轮廓场（含岸线扰动）：传入归一化坐标 u/v 与形态名，返回 s（<=1 陆地） */
export function islandOutlineFieldUV(name, u, v) {
  const ph = name === "peanut" ? 0.4 : (name === "crescent" ? 1.4 : 2.6);
  return baseField(name, u, v) + coastPerturb(u, v, ph);
}

/** 世界坐标版轮廓场：以 RECT 中心/半宽半高做归一化，供地形、裁剪、统计共用 */
export function islandOutlineFieldAt(name, x, y, rect) {
  const cx = (rect[0] + rect[2]) / 2;
  const cy = (rect[1] + rect[3]) / 2;
  const hx = Math.max(1, (rect[2] - rect[0]) / 2);
  const hy = Math.max(1, (rect[3] - rect[1]) / 2);
  return islandOutlineFieldUV(name, (x - cx) / hx, (y - cy) / hy);
}

/** 判断世界点是否落在陆地轮廓内（供 inRegion / 生成裁剪使用） */
export function pointInIslandOutline(name, x, y, rect) {
  return islandOutlineFieldAt(name, x, y, rect) <= 1.0;
}

/**
 * 各形态的灯塔岬角锚点定义（归一化角度：0=+u 东，90=+v 北）：
 *   targetS —— 灯塔落点目标场值（0.88/0.94），越接近 1 越靠岬角尖端；
 *   peakRho —— 地形抬升“岬角肩台”的中心半径（在灯塔稍内侧，保证基座站在岩台上）。
 */
export const ISLAND_OUTLINE_CAPES = {
  peanut: { angleDeg: 45, label: "东北双瓣主岬", targetS: 0.88, peakRho: 0.95 },
  crescent: { angleDeg: -32, label: "东南月牙岬", targetS: 0.88, peakRho: 0.72 },
  cove: { angleDeg: 178, label: "西侧三岬之西岬", targetS: 0.90, peakRho: 0.80 },
};

/** 取形态对应灯塔岬角说明；未知形态返回 null */
export function islandOutlineCape(name) {
  return ISLAND_OUTLINE_CAPES[name] || null;
}

/** 沿指定归一化角度求岸线半径（二分 field=1）；返回归一化 rho，找不到返回 0 */
export function outlineShoreRho(name, angleRad) {
  const ca = Math.cos(angleRad), sa = Math.sin(angleRad);
  // 先确认中心是陆地；若中心不是陆地（异常配置）直接返回 0，避免二分失效。
  if (islandOutlineFieldUV(name, 0, 0) > 1) return 0;
  let lo = 0, hi = 1.55;
  for (let k = 0; k < 26; k++) {
    const mid = (lo + hi) / 2;
    if (islandOutlineFieldUV(name, ca * mid, sa * mid) <= 1.0) lo = mid;
    else hi = mid;
  }
  return lo;
}

/**
 * 组织轮廓统计（面积、海岸线长、紧凑度、岬/湾数量、相对请求方形与宽幅占比）：
 * 用 192×192 的归一化网格做确定性估算，不依赖随机，可在报告中复核。
 */
export function islandOutlineMetrics(name, rect, requestedSquareAreaM2, wideBboxAreaU2) {
  const N = 192;
  const hx = (rect[2] - rect[0]) / 2, hy = (rect[3] - rect[1]) / 2;
  const inside = (u, v) => islandOutlineFieldUV(name, u, v) <= 1.0;
  let land = 0, minU = 9, maxU = -9, minV = 9, maxV = -9;
  // 岸线长度：按网格四邻跨岸求交界面长度；u 方向相邻格边界竖边长度 dv*hy，v 方向横边长度 du*hx；
  // 网格外按海处理，保证贴到 ±1 的岸线也被计入。上下左右每个交界面只累计一次。
  const du = 2 / N, dv = 2 / N;
  let cross = 0;
  for (let j = 0; j < N; j++) {
    const v = -1 + (j + 0.5) * dv;
    for (let i = 0; i < N; i++) {
      const u = -1 + (i + 0.5) * du;
      const in0 = inside(u, v);
      if (in0) {
        land++;
        if (u < minU) minU = u;
        if (u > maxU) maxU = u;
        if (v < minV) minV = v;
        if (v > maxV) maxV = v;
      }
      const nextU = i + 1 < N ? inside(u + du, v) : false;
      const nextV = j + 1 < N ? inside(u, v + dv) : false;
      if (in0 !== nextU) cross += dv * hy;
      if (in0 !== nextV) cross += du * hx;
    }
  }
  const areaU2 = (land / (N * N)) * 4 * hx * hy;
  const areaM2 = areaU2 / (UNITS_PER_METER * UNITS_PER_METER);
  const perimeter = cross; // units：已按物理边长换算，直接用于周长/紧凑度
  const perimeterM = perimeter / UNITS_PER_METER;
  // 岬/湾数量：72 个方向求岸线半径，用局部极值+突出度阈值（0.07）统计。
  const K = 72;
  const raw = [];
  for (let i = 0; i < K; i++) raw.push(outlineShoreRho(name, (i / K) * Math.PI * 2));
  // 先做 3 点循环平滑，压掉噪声小毛刺；再用 ±8 格（±40°）窗口内的突出度统计岬/湾。
  const rr = raw.map((_, i) => (raw[(i - 1 + K) % K] + raw[i] + raw[(i + 1) % K]) / 3);
  let capes = 0, bays = 0;
  for (let i = 0; i < K; i++) {
    const b = rr[i];
    const win = [];
    for (let k = -8; k <= 8; k++) win.push(rr[(i + k + K) % K]);
    const isMax = rr[(i - 2 + K) % K] < b && rr[(i - 1 + K) % K] <= b && b >= rr[(i + 1) % K] && b > rr[(i + 2) % K];
    const isMin = rr[(i - 2 + K) % K] > b && rr[(i - 1 + K) % K] >= b && b <= rr[(i + 1) % K] && b < rr[(i + 2) % K];
    // 突出度门槛 0.25：只统计设计级大岬/大湾，忽略北肩缓坡上的噪声小起伏与湾口小肩。
    if (isMax && b - Math.min(...win) >= 0.25) capes++;
    if (isMin && Math.max(...win) - b >= 0.25) bays++;
  }
  const compact = perimeter > 0 ? (4 * Math.PI * areaU2) / (perimeter * perimeter) : 0;
  return {
    areaU2: Math.round(areaU2),
    areaM2: Math.round(areaM2),
    perimeterU: Math.round(perimeter),
    perimeterM: Math.round(perimeterM),
    compactness: Number(compact.toFixed(3)),
    capes, bays,
    bboxNorm: { minU: Number(minU.toFixed(3)), maxU: Number(maxU.toFixed(3)), minV: Number(minV.toFixed(3)), maxV: Number(maxV.toFixed(3)) },
    coverageVsWideBbox: Number((areaU2 / Math.max(1, wideBboxAreaU2)).toFixed(4)),
    coverageVsRequestedSquare: Number((areaM2 / Math.max(1, requestedSquareAreaM2)).toFixed(4)),
    savedPercentVsRequested: Number(((1 - areaM2 / Math.max(1, requestedSquareAreaM2)) * 100).toFixed(1)),
  };
}

/** 供地形/生成器使用的平滑海岸掩码：s<=0.82 为内陆，s>=1.02 为海，中间平滑过渡 */
export function islandCoastMask(s) {
  return smooth01((1.03 - s) / 0.18);
}