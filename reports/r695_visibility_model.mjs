// ============================================================================
// R695 只读学习线：func_precipitation（preciptype=0 雨）静态帧可见性模型
// ----------------------------------------------------------------------------
// 用途：把 l4d2_src 里 c_effects.cpp 的「雨丝渲染公式 / 发射公式」搬成可复算的小模型，
//       量化回答「为什么静态帧几乎看不见雨」以及「哪些杠杆能把可见性拉上去、代价是多少」。
// 边界：纯计算、纯只读；不访问仓库、不启动游戏、不写 D 盘以外路径（本轮产物统一在 _r695_study）。
// 依赖：Node.js 22（只用到内置 Math）。
// 版权说明：公式常量全部来自 l4d2_src/main game/client/c_effects.cpp（R694 已逐行核实并留证据）。
// ============================================================================

// ---------------------------------------------------------------------------
// 1) 引擎常量（均取自 c_effects.cpp 的 ConVar 默认值 / #define）
// ---------------------------------------------------------------------------
const ENGINE = {
  r_rainalpha: 0.4,          // 雨丝基础 alpha（ConVar 默认）
  r_rainalphapow: 0.8,       // alpha 幂次（ConVar 默认）
  r_rainwidth: 0.5,          // 雨丝世界宽度（单位：u）
  r_rainlength: 0.1,         // 雨丝长度系数（秒；长度 = 系数 × 速度）
  r_rainspeed: 600,          // 下落速度 u/s
  r_RainRadius: 1500,        // 玩家周围发射盒边长
  minScreenSpaceWidth: 1,    // MIN_SCREENSPACE_RAIN_WIDTH，屏幕空间最小宽度 1px
  densityCoef: 0.001,        // EmitParticles 里硬编码的密度系数（r_raindensity 是死变量）
  densityCap: 0.01,          // EmitParticles 里的 density 上限（alpha<=255 时永远触不到）
  playerHeight: 72,          // 站立玩家：脚位 0 → 中心 +36 → 眼位 +64（Source 常见值，见 §1 说明）
  playerCenterOffset: 36,
  playerEyeOffset: 64,
};

// 屏幕参数：默认 1280x720（R695 实拍脚本用的分辨率），可切 1920x1080
const SCREEN_720 = { w: 1280, h: 720, hfovDeg: 90 };

// ---------------------------------------------------------------------------
// 2) 单根雨丝的屏幕空间渲染：宽/长/alpha（对应 c_effects.cpp RenderParticle :690-703）
//    输入 dist = 相机到雨丝起点距离（u）；返回 { ssw, widthPx, alpha, lenPx }
// ---------------------------------------------------------------------------
function streakOnScreen(dist, screen = SCREEN_720, opts = {}) {
  const alpha0 = opts.rainalpha ?? ENGINE.r_rainalpha;
  const alphaPow = opts.rainalphapow ?? ENGINE.r_rainalphapow;
  const rainWidth = opts.rainwidth ?? ENGINE.r_rainwidth;
  const rainLen = opts.rainlength ?? ENGINE.r_rainlength;
  const speed = opts.rainspeed ?? ENGINE.r_rainspeed;

  const halfW = screen.w / 2;                                   // m_flHalfScreenWidth = ScreenWidth()/2（像素）
  const ssw = rainWidth * halfW / Math.max(dist, 1e-3);         // flScreenSpaceWidth = flWidth * halfW / -start.z
  let a = alpha0;
  let widthPx = ssw;
  if (ssw < ENGINE.minScreenSpaceWidth) {                       // 屏幕空间宽度不足 1px：压 alpha，宽度保底 1px
    a *= ssw / ENGINE.minScreenSpaceWidth;
    widthPx = ENGINE.minScreenSpaceWidth;
  }
  a = Math.pow(a, alphaPow);                                    // flAlpha = pow(flAlpha, r_rainalphapow)
  const lenWorld = rainLen * speed;                             // 长度 = r_rainlength × r_rainspeed = 60u
  const lenPx = lenWorld * halfW / Math.max(dist, 1e-3);        // 透视投影到屏幕的像素长度（垂直屏幕近似）
  return { ssw, widthPx, alpha: a, lenPx };
}

// ---------------------------------------------------------------------------
// 3) 发射与稳态数量（对应 EmitParticles :1614-1706 与 ComputeEmissionArea :945-996）
//    renderamt（m_clrRender.a）→ m_flDensity = renderamt/100（RemapVal 不 clamp）
//    发射率 E(条/秒) = 发射面积(≤1500×1500) × (m_flDensity × 0.001)
//    寿命 life(s) = (发射高度 − 玩家中心高度) / 600
//    稳态条数 N = E × life（未计遮挡 continue）
// ---------------------------------------------------------------------------
function emissionModel({ renderamt = 140, areaSide = 1500, emissionHeight = 440, playerFeetZ = 4, radius = ENGINE.r_RainRadius } = {}) {
  const density = renderamt / 100;                              // RemapVal(alpha,0,100,0,1) 无 clamp
  const coef = density * ENGINE.densityCoef;                    // 每 u² 每秒发射数
  const area = Math.min(areaSide, radius) ** 2;                 // 发射盒被玩家 1500 盒截断
  const rate = area * coef;                                     // 条/秒
  const centerZ = playerFeetZ + ENGINE.playerCenterOffset;      // 玩家中心 z
  const effHeight = emissionHeight - centerZ;                   // 实际下落高度
  const life = effHeight / ENGINE.r_rainspeed;                 // 寿命 s
  const steady = rate * life;                                   // 稳态雨丝条数
  const verts = steady * 4;                                     // 每根雨丝按一个 quad=4 顶点估（仅数量级）
  return { density, coef, area, rate, effHeight, life, steady, verts };
}

// ---------------------------------------------------------------------------
// 4) 蒙特卡洛：相机在玩家眼位，取样发射盒内的稳态雨丝，统计「视锥内条数 / 平均 alpha / 等效满遮像素占比」
//    - 相位分布假设：XY 在发射盒内均匀；Z 在 (玩家中心, 发射高度) 均匀（匀速下落 → 定常均匀）
//    - 不计近裁剪/遮挡；仅用于量级比较
// ---------------------------------------------------------------------------
function mulberry32(seed) {                                     // 可复现的确定性伪随机
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function monteCarlo({
  renderamt = 140, areaSide = 1500, emissionHeight = 440, playerFeetZ = 4,
  screen = SCREEN_720, samples = 400000, seed = 20261230,
  pitch = 0, yaw = 0, radius = ENGINE.r_RainRadius,
  opts = {},
} = {}) {
  const rnd = mulberry32(seed);
  const m = emissionModel({ renderamt, areaSide, emissionHeight, playerFeetZ, radius });
  const half = Math.min(areaSide, radius) / 2;                  // 发射盒半边（被 r_RainRadius 截断）
  const eye = [0, 0, playerFeetZ + ENGINE.playerEyeOffset];
  const fwd = [Math.cos(pitch) * Math.cos(yaw), Math.cos(pitch) * Math.sin(yaw), Math.sin(pitch)];
  const right = [-Math.sin(yaw), Math.cos(yaw), 0];            // 相机右向量（无 roll）
  const up = [-Math.sin(pitch) * Math.cos(yaw), -Math.sin(pitch) * Math.sin(yaw), Math.cos(pitch)]; // 相机上向量（含俯仰）
  const tanH = Math.tan((screen.hfovDeg * Math.PI / 180) / 2);  // 水平半视锥
  const tanV = tanH * (screen.h / screen.w);                    // 垂直半视锥（按宽高比换算）
  const centerZ = playerFeetZ + ENGINE.playerCenterOffset;
  const zMin = centerZ, zMax = emissionHeight;

  let inFrustum = 0, sumAlpha = 0, sumInk = 0, sumLen = 0;
  for (let i = 0; i < samples; i++) {
    const x = (rnd() * 2 - 1) * half;
    const y = (rnd() * 2 - 1) * half;
    const z = zMin + rnd() * (zMax - zMin);
    const dx = x - eye[0], dy = y - eye[1], dz = z - eye[2];
    const along = dx * fwd[0] + dy * fwd[1] + dz * fwd[2];
    if (along <= 1) continue;                                   // 在相机后面
    const sx = dx * right[0] + dy * right[1];                   // 右向分量
    const sy = dx * up[0] + dy * up[1] + dz * up[2];            // 上向分量（随俯仰变化）
    if (Math.abs(sx) > along * tanH) continue;                  // 视锥外
    if (Math.abs(sy) > along * tanV) continue;
    const d = Math.hypot(dx, dy, dz);
    const s = streakOnScreen(d, screen, opts);
    inFrustum++;
    sumAlpha += s.alpha;
    sumLen += s.lenPx;
    sumInk += s.alpha * s.lenPx * s.widthPx;                    // 等效「满遮像素」（alpha×像素面积）
  }
  const totalPx = screen.w * screen.h;
  const totalStreaks = m.steady;
  const frac = inFrustum / samples;                             // 落在视锥内的概率
  const visible = totalStreaks * frac;                          // 视锥内条数期望
  const inkFrac = (sumInk / samples) * totalStreaks / totalPx;  // 等效满遮像素占全屏比例
  return {
    param: { renderamt, areaSide, emissionHeight, playerFeetZ, screen: `${screen.w}x${screen.h}`, fovH: screen.hfovDeg },
    steadyStreaks: +totalStreaks.toFixed(1),
    frustumFraction: +frac.toFixed(4),
    streaksInFrustum: +visible.toFixed(1),
    meanAlphaInFrustum: inFrustum ? +(sumAlpha / inFrustum).toFixed(4) : 0,
    meanLenPx: inFrustum ? +(sumLen / inFrustum).toFixed(1) : 0,
    inkPixels: +(inkFrac * totalPx).toFixed(1),
    inkFracPercent: +(inkFrac * 100).toFixed(4),
    verticesEst: Math.round(m.verts),
    emissionRate: +m.rate.toFixed(1),
    lifetimeS: +m.life.toFixed(3),
  };
}

// ---------------------------------------------------------------------------
// 5) 对比度表：白色雨丝 alpha 混合在背景亮度 L 上，像素亮度增量 ΔL = alpha × (255 − L)
// ---------------------------------------------------------------------------
function contrastTable(alphas, bgs = [30, 60, 120, 170, 210, 235]) {
  const rows = [];
  for (const a of alphas) {
    const r = { alpha: a };
    for (const L of bgs) r[`bg${L}`] = +(a * (255 - L)).toFixed(1);
    rows.push(r);
  }
  return rows;
}

// ---------------------------------------------------------------------------
// 6) 主程序：打印所有表格（JSON 同时落盘，便于报告引用）
// ---------------------------------------------------------------------------
function main() {
  const out = {};

  // 6.1 单根雨丝随距离的衰减（1280x720 / 1920x1080 各一）
  const dists = [64, 128, 256, 320, 480, 640, 800, 1000, 1200, 1500, 2000, 2500, 3000];
  out.distanceDecay_1280 = dists.map((d) => ({ dist: d, ...streakOnScreen(d, SCREEN_720) }));
  out.distanceDecay_1920 = dists.map((d) => ({ dist: d, ...streakOnScreen(d, { w: 1920, h: 1080, hfovDeg: 90 }) }));

  // 6.2 场景算例（以 R695 探针假设：体积顶 440，地面 z=4，玩家站立）
  out.emissionTable = {};
  for (const renderamt of [0, 50, 100, 140, 200, 255]) {
    out.emissionTable[`amt${renderamt}`] = emissionModel({ renderamt, emissionHeight: 440, playerFeetZ: 4 });
  }

  // 6.3 蒙特卡洛：平视 vs 抬头 12°，renderamt 100 / 140 / 255
  out.monteCarlo = [];
  for (const renderamt of [100, 140, 255]) {
    for (const pitchDeg of [0, 12]) {
      out.monteCarlo.push(monteCarlo({ renderamt, pitch: pitchDeg * Math.PI / 180 }));
    }
  }

  // 6.4 放大杠杆对照（全部只作为「验证/调参」参考，游戏侧 convar 都是 cheat）
  out.levers = {
    base: monteCarlo({ renderamt: 140 }),
    alpha_only: monteCarlo({ renderamt: 140, opts: { rainalpha: 1.0 } }),
    alpha_pow05: monteCarlo({ renderamt: 140, opts: { rainalpha: 1.0, rainalphapow: 0.5 } }),
    width_2: monteCarlo({ renderamt: 140, opts: { rainwidth: 2.0 } }),
    length_3x: monteCarlo({ renderamt: 140, opts: { rainlength: 0.3 } }),
    radius_3000: monteCarlo({ renderamt: 140, areaSide: 3000, radius: 3000 }),
    amt_255: monteCarlo({ renderamt: 255 }),
    all_boost: monteCarlo({ renderamt: 255, areaSide: 3000, radius: 3000, opts: { rainalpha: 1.0, rainalphapow: 0.5, rainwidth: 2.0, rainlength: 0.3 } }),
  };

  // 6.5 对比度表：典型 alpha（近/中/远）
  const s = (d) => streakOnScreen(d).alpha;
  out.contrastTable = contrastTable([s(320), s(640), s(1000), s(1500), s(2500), 0.48, 1.0]);

  // 6.6 顶点预算（wiki: >32000 顶点会崩）；按 4 顶点/条估
  out.vertexBudget = {
    note: '每条雨丝按 1 个 quad=4 顶点估；32000 顶点上限来自 Valve wiki（Precipitation issues）',
    single_140: Math.round(emissionModel({ renderamt: 140 }).verts),
    single_255: Math.round(emissionModel({ renderamt: 255 }).verts),
    two_overlapping_255: Math.round(emissionModel({ renderamt: 255 }).verts * 2),
    three_overlapping_255: Math.round(emissionModel({ renderamt: 255 }).verts * 3),
  };

  console.log(JSON.stringify(out, null, 2));
  return out;
}

// 仅在直接运行时打印；被 require 时不打印（保持纯模块，便于复算）
if (process.argv[1] && process.argv[1].endsWith('r695_visibility_model.mjs')) main();

export { ENGINE, SCREEN_720, streakOnScreen, emissionModel, monteCarlo, contrastTable };