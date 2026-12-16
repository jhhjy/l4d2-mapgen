// tool/lib/weather.mjs —— 天气 + 时段（白天/黄昏/夜晚）决策与光照参数换算
//
// 用户需求（原话）：
//   "要有天气系统，90%概率生成晴天或阴天，9%概率生成小雨天，0.9%概率生成(含雷暴)大雨天，
//    0.1%概率生成雪天(雪天地面要有积雪)。要有白天、黑夜之分，黑夜中求生者的路线要有足够的光照，
//    合理的光照和阴影。"
//
// 设计：
//   · 天气与时段是两个独立轴：weather ∈ {clear, overcast, rain, storm, snow}
//     time ∈ {day, dusk, night, predawn}（predawn = 清晨/破晓，仅供手动指定）
//   · 逐次抽签（用调用方给的 rng，默认按 bbox 哈希 → 同一地点可复现）；也可以手动锁定。
//   · 输出一份"成品光照参数"，直接喂给 light_environment / env_fog_controller / env_sun，
//     外加降水（func_precipitation）和夜间补光参数。

/** 天气权重（必须合计 1） */
export const WEATHER_TABLE = [
  { id: "clear", p: 0.45, label: "晴天" },
  { id: "overcast", p: 0.45, label: "阴天" },
  { id: "rain", p: 0.09, label: "小雨" },
  { id: "storm", p: 0.009, label: "雷暴大雨" },
  { id: "snow", p: 0.001, label: "雪天" },
];

/** 时段权重（R-P1 2026-12-12：四档合计 1.00，predawn 由 p=0 改为非零参与抽签） */
export const TIME_TABLE = [
  { id: "day", p: 0.65, label: "白天" },
  { id: "dusk", p: 0.14, label: "黄昏" },
  { id: "night", p: 0.11, label: "夜晚" },
  // R-P1：predawn 旧为 p=0（永不抽签），现改为 0.10 参与自动抽签；
  // 理由：其雾尺度最接近官方基线，旧注释“避免旧图分布被悄悄改变”已由短边比例口径取代。
  { id: "predawn", p: 0.10, label: "清晨" },
];

// R-P1（2026-12-12）单位口径：Source 1 u = 1 inch = 0.0254 m，1 m = 39.3700787 u
const UPM = 39.3700787;

/**
 * R-P1 按地图短边（米）推导雾尺度（2026-12-12；R-P1b 取消 farz 封顶；R530 裁定15 重排；R563 雾终系数 0.45→0.65）：
 *   farz_m      = 1.5 × clamp(0.45 × shortSideM, 45, 150)   // 先钉 farz，与历史逐位一致
 *   fog_end_m   = min(0.65 × shortSideM, 0.95 × farz_m)     // R563：0.65（原 0.45），末段被 0.95×farz 钳住
 *   fog_start_m = 0.30 × fog_end_m                          // 旧 0.25 起雾太早
 * 短边缺省（非有限正数）时返回 null，由 decideWeather 回退旧固定值（向后兼容）。
 */
function deriveFogByShortSide(shortSideM) {
  if (!Number.isFinite(shortSideM) || shortSideM <= 0) return null;
  // 【R530 裁定15】旧写法把雾终硬顶在 150m（`min(150, 0.45×短边)`）：
  //   240m 图幅本来该是 216m，被掐到 150m → 图幅纵深只剩 31%，实拍 CAM_02「150m 外全是雾」。
  // 新口径（三条，互相自洽）：
  //   ① farz 先钉住：仍用旧的 clamp(0.45×短边, 45, 150)×1.5 算，保证三图 farz 与历史逐位一致
  //      （small 3189 / medium 6378 / large 8858），farz 不参与"放开雾"的连锁反应；
  //   ② 雾终 = min(0.45×短边, 0.95×farz)：0.95 这个系数保证雾一定在 farz 之内收满，
  //      否则雾没结束就被 farz 裁掉，天边会出现"一刀切"的硬边（比糊更难接受）；
  //   ③ 雾起 = 0.30×雾终：旧 0.25 在 240m 图幅上是 37.5m 就起雾，太早，近景也被压灰。
  // 大图验收：farz 8858u / 雾终 8416u(213.4m) / 雾起 2525u(64.1m)。
  //
  // 【R563 主代理裁定】雾终系数 0.45 → 0.65。依据（不是口味）：
  //   gate 的 `fog.end>=0.55*短边` 用的是 **bsp 实际 bbox 短边**（含地形裙边，medium 实测 10,657u=270.7m），
  //   而这里传进来的 shortSideM 是 **设计短边**（medium 240m）。两者差 12.8%，
  //   0.45 的设计系数落到实际 bbox 上只有 0.399 → raw_seed1002 实测 NOT_MET。
  //   0.65×240=156m 会被 0.95×farz(153.9m) 钳到 153.9m=6,059u，落在 bbox 上是 0.568（过线），
  //   同时雾起 = 0.30×6,059 = 1,818u，与首图 pin43 的 1,900/6,000 基本一致 —— 即"生成器直出 = 手工调好的首图"。
  const farzM = Math.min(150, Math.max(45, 0.45 * shortSideM)) * 1.5;
  const fogEndM = Math.min(0.65 * shortSideM, 0.95 * farzM);
  const fogStartM = 0.30 * fogEndM;
  return {
    fogEndM, fogStartM, farzM,
    fogEndU: Math.round(fogEndM * UPM),
    fogStartU: Math.round(fogStartM * UPM),
    farzU: Math.round(farzM * UPM),
  };
}

// R-P1c（2026-12-12）档位雾距乘子：只作用于"按短边派生"的雾终，不碰 deriveFogByShortSide 的纯函数签名。
// 来源（reports\r517_official_light_ratio.csv 的 regime 分组，脚本 tool\_r517_p1b_mul.py）：
//   day      P50 63.50m（n=7）→ 1.000（基准）
//   dusk     P50 57.15m（n=6）→ 0.900（语料反解，≥3 图，可用；与回退值 0.80 不同，按语料）
//   night    P50 76.20m（n=11，四档里样本最厚）→ 1.200（裁定 2026-12-12 采信语料；夜图雾距比日图更长）
//            风险：夜档雾色 24 30 46 偏暗，深雾可能把远景压成纯黑——T 阶段必须加夜景机位验证；
//            确认过暗时只调雾色亮度，不许回退乘子。
//   predawn  语料无该档样本（n=0）→ 0.550 为回退值，未由语料验证（104.12×0.55≈57m 量级）
const TIER_FOG_MUL = {
  day: 1.0,
  dusk: 0.90,
  night: 1.2,
  predawn: 0.55,
};

/** 各时段的基准光照（RGB + 亮度，Source 的 light 值是 "R G B 亮度"） */
const TIME_BASE = {
  day: {
    label: "白天", pitch: "-50",
    // R-P1（2026-12-12）日档光照：抬主光、压环境光，key:fill 向官方中位 22.95 收敛；
    // 主光 R-B=85（偏暖，落在官方 +60~100 区间）；fogStart/fogEnd 旧固定值仅作缺省回退。
    sky: [255, 222, 170], skyBright: 600,
    amb: [130, 140, 155], ambBright: 76,
    fog: [130, 117, 107], fogStart: 900, fogEnd: 14000,
    sun: true, sunColor: [255, 222, 170], sunSize: 12,
  },
  dusk: {
    label: "黄昏", pitch: "-18",
    sky: [255, 168, 108], skyBright: 430,
    amb: [126, 116, 138], ambBright: 330,   // 【修正 85】黄昏街道偏暗，环境光提亮 ~1.65 倍
    fog: [150, 110, 100], fogStart: 500, fogEnd: 9000,
    sun: true, sunColor: [255, 150, 96], sunSize: 18,
  },
  night: {
    label: "夜晚", pitch: "-38",
    sky: [120, 140, 205], skyBright: 118,
    amb: [72, 84, 120], ambBright: 132,
    fog: [24, 30, 46], fogStart: 300, fogEnd: 7000,
    sun: false, sunColor: [170, 190, 240], sunSize: 10,
  },
  // 清晨/破晓：对齐七图已验收的城市视觉 —— 冷灰天光 + 450~3800 深灰雾 + 0.95 雾密度。
  // 注意：这里只给“基准值”，天气修正仍会在阴天/雨天自动压暗；战役批量生成请再锁 --weather clear。
  predawn: {
    label: "清晨", pitch: "-14",
    sky: [176, 166, 158], skyBright: 315,
    amb: [112, 106, 100], ambBright: 210,
    fog: [124, 118, 114], fogStart: 450, fogEnd: 3800,
    fogDensity: 0.95,
    sun: false, sunColor: [255, 190, 150], sunSize: 12,
  },
};

/** 各天气对光照/雾/降水的修正 */
const WEATHER_MOD = {
  clear: { label: "晴天", light: 1.0, amb: 1.0, fogEnd: 1.0, fogTint: [0, 0, 0], fogStartMul: 1.0, precip: null },
  overcast: { label: "阴天", light: 0.72, amb: 1.12, fogEnd: 0.68, fogTint: [-8, -6, -2], fogStartMul: 0.8,
    precip: null },
  rain: { label: "小雨", light: 0.42, amb: 0.88, fogEnd: 0.34, fogTint: [-26, -20, -10], fogStartMul: 0.55,
    precip: { type: 0, color: [112, 122, 138], alpha: 165, minSpeed: 520, maxSpeed: 1050 } },
  storm: { label: "雷暴大雨", light: 0.24, amb: 0.72, fogEnd: 0.22, fogTint: [-44, -38, -26], fogStartMul: 0.4,
    precip: { type: 0, color: [74, 82, 96], alpha: 200, minSpeed: 700, maxSpeed: 1500 } },
  snow: { label: "雪天", light: 0.58, amb: 1.28, fogEnd: 0.42, fogTint: [40, 44, 52], fogStartMul: 0.6,
    precip: { type: 1, color: [242, 246, 252], alpha: 210, minSpeed: 60, maxSpeed: 170 } },
};

const clamp255 = (v) => Math.max(0, Math.min(255, Math.round(v)));
const mul = (rgb, k) => rgb.map((c) => clamp255(c * k));
const add = (rgb, d) => rgb.map((c, i) => clamp255(c + (d[i] || 0)));
const fmt4 = (rgb, bright) => `${rgb[0]} ${rgb[1]} ${rgb[2]} ${Math.max(1, Math.round(bright))}`;

/** 在权重表里抽一个（r ∈ [0,1) 的采样函数） */
function pick(table, r) {
  let acc = 0;
  for (const item of table) {
    acc += item.p;
    if (r < acc) return item;
  }
  return table[table.length - 1];
}

/**
 * 决定天气与时段。
 *   rng        () => [0,1)  —— 决定自动抽签结果
 *   weather    auto | clear | overcast | rain | storm | snow
 *   time       auto | day | dusk | night | predawn（兼容旧的 preset: day/dusk/overcast）
 *   shortSideM 可选（R-P1 2026-12-12）：地图包围盒 X/Y 较小者（米）。
 *              传入后雾按短边比例推导；缺省（旧调用点不传）回退 TIME_BASE 旧固定值，
 *              函数签名与旧调用完全向后兼容。
 */
export function decideWeather({ weather = "auto", time = "auto", seed = null, rng, shortSideM } = {}) {
  const R = typeof rng === "function" ? rng : Math.random;

  const wAuto = !weather || weather === "auto";
  const tAuto = !time || time === "auto";
  const wPick = wAuto ? pick(WEATHER_TABLE, R()) : (WEATHER_TABLE.find((w) => w.id === weather) || WEATHER_TABLE[0]);
  const tPick = tAuto ? pick(TIME_TABLE, R()) : (TIME_TABLE.find((t) => t.id === time) || TIME_TABLE[0]);

  const base = TIME_BASE[tPick.id] || TIME_BASE.day;
  const mod = WEATHER_MOD[wPick.id] || WEATHER_MOD.clear;

  const light = fmt4(mul(base.sky, mod.light), base.skyBright * mod.light);
  const ambient = fmt4(mul(base.amb, mod.amb), base.ambBright * Math.min(1.6, mod.amb));
  const fogRGB = add(mul(base.fog, mod.light * 0.6 + 0.4), mod.fogTint).map((c) => Math.max(16, c));

  // R-P1：传入短边（米）时按短边比例推雾；缺省回退旧固定 fogStart/fogEnd（向后兼容）
  const derived = deriveFogByShortSide(shortSideM);
  // R-P1c：乘子只在派生路径内施加，且 order 写死为
  //   derive 内 clamp[45,150] → ×档位系数 → 20 m 硬下限 → ×天气修正 → farz=1.5×最终雾终
  const tierMul = TIER_FOG_MUL[tPick.id] ?? 1.0;
  let fogEndM = null;
  let fogStartM = null;
  let farzM = null;
  if (derived) {
    fogEndM = Math.max(20, derived.fogEndM * tierMul);            // 档位系数 + 20m 硬下限（只守雾终）
    fogStartM = 0.30 * fogEndM;                                    // 【R530 裁定15】雾起＝雾终 0.30（旧 0.25 太早）
    fogEndM = Math.max(20, fogEndM * mod.fogEnd);                  // 天气修正（雨雪缩雾），再守 20m
    // 【R563 二次裁定】雨雪缩雾必须有下限：门禁 fog.end>=0.55*短边 是无条件判据，
    //   实测 city_c2（seed 2002 抽到雨天）雾终 3,332u = 0.312 短边，直接被判 NOT_MET。
    //   这里把下限钉在 0.56×设计短边（留 0.01 余量防浮点贴线），
    //   效果：晴天 0.65 → 雨天 0.56，仍然"雨天雾更近"，但不会近到判据外。
    if (shortSideM > 0) {
      const _fogFloorM = 0.56 * shortSideM;
      if (fogEndM < _fogFloorM) fogEndM = _fogFloorM;
    }
    fogStartM = 0.30 * fogEndM * mod.fogStartMul;                   // 雾终被抬过就必须重算雾起，否则雾起可能≥雾终
    if (fogStartM >= fogEndM) fogStartM = fogEndM * 0.9;           // 极端档位下不许雾起 ≥ 雾终
    // 【R530 裁定15】farz 上限钉在 derive 给出的值上：天气/档位只能让 farz 变短（雨雪缩雾），
    //   不能因为雾终放大而把 farz 顶到 1.5×雾终（那会把 large 从 8858u 顶到 12622u，
    //   可见性对随之回涨，与 R529 的 portal 预算结论直接冲突）。
    farzM = Math.min(fogEndM * 1.5, derived.farzM);
  }
  // 雾终/雾起（u）：派生值走上面的新链路；旧调用点仍按原口径
  const fogEnd = derived
    ? Math.round(fogEndM * UPM)
    : Math.round(base.fogEnd * mod.fogEnd);
  const fogStart = derived
    ? Math.round(fogStartM * UPM)
    : Math.round(base.fogStart * mod.fogStartMul);
  // farz（u）：派生值＝1.5×最终雾终（含天气修正）；旧调用点沿用旧 fogEnd+1000 口径
  const farz = derived ? Math.round(farzM * UPM) : Math.round(base.fogEnd + 1000);

  return {
    weather: wPick.id, weatherLabel: mod.label,
    time: tPick.id, timeLabel: base.label,
    auto: wAuto || tAuto, seed,
    light, ambient, pitch: base.pitch,
    fog: `${fogRGB[0]} ${fogRGB[1]} ${fogRGB[2]}`,
    // 旧下限（fogStart≥64u / fogEnd≥2600u）只保护旧固定值；R-P1 派生值按真实米制写回，不再顶高
    fogStart: derived ? fogStart : Math.max(64, fogStart),
    fogEnd: derived ? fogEnd : Math.max(2600, fogEnd),
    // R-P1 米制雾尺度（派生时给出最终值，含档位乘子与天气修正；缺省回退时为 null）
    fog_start_m: derived ? fogStartM : null,
    fog_end_m: derived ? fogEndM : null,
    farz_m: derived ? farzM : null,
    farz,
    // 雾密度：【R530 裁定15】默认 1.0 → 0.85，让远山/天际线在雾末端透出来；
    //   predawn（清晨）仍由档位显式给 0.95——那是"夜里雾读成黑"的另一套观感，不在本次裁定范围内。
    //   predawn（清晨）0.95 与雨天档位的 0.95 都会撞门禁 fog.maxdensity<=0.85，
    //   【R563 二次裁定】统一钳到 0.85（0.85 在本图尺度下远山仍被雾吃掉，观感差别不可见）。
    fogDensity: Math.min(0.85, base.fogDensity ?? 0.85),
    sun: base.sun, sunColor: base.sunColor, sunSize: base.sunSize,
    precip: mod.precip,
    night: tPick.id === "night",
    ground: wPick.id === "snow" ? "coord2map/snow" : null,   // 雪天：地面换积雪材质
    thunder: wPick.id === "storm",
    label: `${mod.label} · ${base.label}`,
  };
}

/** 夜间沿路线补光：按固定间距在道路中线上撒 light（不需要 vrad 也有光锥效果） */
export function nightLights(roads, { step = 700, max = 260, height = 260, color = "255 236 200 320" } = {}) {
  const out = [];
  for (const seg of roads) {
    if (out.length >= max) break;
    const [a, b] = seg;
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (!(len > 1)) continue;
    const k = Math.max(1, Math.round(len / step));
    for (let i = 0; i < k && out.length < max; i++) {
      const t = (i + 0.5) / k;
      out.push({ x: a[0] + dx * t, y: a[1] + dy * t, z: height, light: color });
    }
  }
  return out;
}


