// tool/lib/ambience.mjs —— 城市声景分区（凯凯V2 P0-4）
//
// 用 env_soundscape 按区域给地图铺声景：
//   · 街道/主干道 → urban.street
//   · 公园/绿地   → smalltown_05.park
//   · 河岸/水面   → smalltown_01.river
//
// 这些 soundscape 名不是猜的：直接从游戏 pak01_dir.vpk 里提取
// scripts/soundscapes_urban.res / soundscapes_smalltown.res 核对过（2026-10-24）。
// 所以不需要自建 soundscapes_urban.txt，也不会出现"名字找不到 → 全程无声"。
//
// env_soundscape 的 radius 决定触发半径；-1 = 视野内都播（这里不用，避免整图混响）。

export const SOUNDSCAPE_NAMES = {
  street: "urban.street",
  alley: "urban.alley",
  park: "smalltown_05.park",
  river: "smalltown_01.river",
  rooftop: "urban.rooftop",
};

/**
 * 规划声景点位。
 * @param {object} o
 * @param {Array<[number[],number[]]>} o.roads   道路线段（units）
 * @param {number[][][]} o.greens                绿地多边形
 * @param {number[][][]} o.waterPolys            水面多边形
 * @param {(p:number[]) => boolean} o.inRect     是否在生成矩形内
 * @param {(x:number,y:number) => number} o.H    地形高度采样
 * @param {() => number} [o.rng]                 随机数
 * @param {number} [o.maxStreet]                 街道声景上限
 * @param {number} [o.maxPark]                   公园声景上限
 * @param {number} [o.maxRiver]                  河岸声景上限
 * @returns {{x:number,y:number,z:number,soundscape:string,radius:number,kind:string}[]}
 */
export function planSoundscapes({
  roads = [],
  greens = [],
  waterPolys = [],
  inRect = () => true,
  H = () => 0,
  rng = Math.random,
  maxStreet = 26,
  maxPark = 16,
  maxRiver = 12,
} = {}) {
  const out = [];
  const add = (x, y, soundscape, radius, kind) => {
    if (!inRect([x, y])) return;
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    out.push({ x, y, z: Math.round(H(x, y)) + 24, soundscape, radius, kind });
  };

  // 街道：沿每条道路线段按约 1400 units 采样
  let street = 0;
  for (const [a, b] of roads) {
    if (street >= maxStreet) break;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (!(len > 64)) continue;
    const n = Math.max(1, Math.min(4, Math.round(len / 1400)));
    for (let i = 0; i < n && street < maxStreet; i++) {
      const t = (i + 0.5) / n;
      add(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, SOUNDSCAPE_NAMES.street, 640, "street");
      street++;
    }
  }

  // 公园/绿地：每个地块中心一个
  let park = 0;
  for (const poly of greens) {
    if (park >= maxPark || !poly || poly.length < 3) break;
    const cx = poly.reduce((s, p) => s + p[0], 0) / poly.length;
    const cy = poly.reduce((s, p) => s + p[1], 0) / poly.length;
    add(cx, cy, SOUNDSCAPE_NAMES.park, 560, "park");
    park++;
  }

  // 河岸/水面
  let river = 0;
  for (const poly of waterPolys) {
    if (river >= maxRiver || !poly || poly.length < 3) break;
    const cx = poly.reduce((s, p) => s + p[0], 0) / poly.length;
    const cy = poly.reduce((s, p) => s + p[1], 0) / poly.length;
    add(cx, cy, SOUNDSCAPE_NAMES.river, 768, "river");
    river++;
  }

  // 去掉互相重叠的点（同 kind 200 units 内只留一个）
  const kept = [];
  for (const s of out) {
    if (kept.some((k) => k.kind === s.kind && Math.hypot(k.x - s.x, k.y - s.y) < 200)) continue;
    kept.push(s);
  }
  // 轻微打散，避免完全对齐的"网格感"
  for (const s of kept) {
    s.x += (rng() - 0.5) * 96;
    s.y += (rng() - 0.5) * 96;
  }
  return kept;
}
