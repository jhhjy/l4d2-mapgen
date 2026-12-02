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

/** 时段权重 */
export const TIME_TABLE = [
  { id: "day", p: 0.7, label: "白天" },
  { id: "dusk", p: 0.15, label: "黄昏" },
  { id: "night", p: 0.15, label: "夜晚" },
  // predawn 不参与自动抽签（p=0），只在 GUI/命令行手动选“清晨”时使用，
  // 避免旧地图的自动天气分布被新预设悄悄改变。
  { id: "predawn", p: 0, label: "清晨" },
];

/** 各时段的基准光照（RGB + 亮度，Source 的 light 值是 "R G B 亮度"） */
const TIME_BASE = {
  day: {
    label: "白天", pitch: "-50",
    sky: [255, 248, 232], skyBright: 600,
    amb: [130, 140, 155], ambBright: 260,
    fog: [176, 196, 214], fogStart: 900, fogEnd: 14000,
    sun: true, sunColor: [255, 252, 238], sunSize: 12,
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
 */
export function decideWeather({ weather = "auto", time = "auto", seed = null, rng } = {}) {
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
  const fogEnd = Math.round(base.fogEnd * mod.fogEnd);
  const fogStart = Math.round(base.fogStart * mod.fogStartMul);

  return {
    weather: wPick.id, weatherLabel: mod.label,
    time: tPick.id, timeLabel: base.label,
    auto: wAuto || tAuto, seed,
    light, ambient, pitch: base.pitch,
    fog: `${fogRGB[0]} ${fogRGB[1]} ${fogRGB[2]}`,
    fogStart: Math.max(64, fogStart), fogEnd: Math.max(2600, fogEnd),
    // 雾密度：默认 1.0；predawn 用 0.95，和七图最终 BSP 的 env_fog_controller 保持一致。
    fogDensity: base.fogDensity ?? 1.0,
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


