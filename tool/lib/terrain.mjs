// tool/lib/terrain.mjs —— 由真实高程（DEM）生成起伏地形几何
//
// 思路：
//   1) 在地图矩形上按 cellUnits 铺规则网格，逐点向 DEM 取海拔（米）；
//   2) 归一化到「相对最低点」的高度（units），可整体夸张；
//   3) 每格拆成两个三角形楔形体（平面三角形，无裂缝，笔刷合法），向下拉伸到基面；
//   4) 建筑/道路/树木/路灯/出生点都按取样高度落地，保证贴地而不是浮空。
//
// 不用 Source displacement：写法复杂且易被 vbsp 拒绝；低多边形地形对街区图足够，
// 而且每个三角形都是合法凸笔刷，编译稳定。

import { UNITS_PER_METER } from "./geo.mjs";

/** 建立 DEM 取样器：在 units 空间上做双线性插值 */
export async function buildHeights(dem, bbox, rect, opts = {}) {
  const cell = opts.cellUnits || 512;
  const [x0, y0, x1, y1] = rect;
  const spanX = x1 - x0, spanY = y1 - y0;
  const nx = Math.max(2, Math.ceil(spanX / cell) + 1);
  const ny = Math.max(2, Math.ceil(spanY / cell) + 1);

  // units → 经纬度（与 makeProjector 的线性映射互逆）
  const lat0 = (bbox.minLat + bbox.maxLat) / 2;
  const lon0 = (bbox.minLon + bbox.maxLon) / 2;
  const kx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const ky = 110540;
  const uToLat = (y) => lat0 + y / UNITS_PER_METER / ky;
  const uToLon = (x) => lon0 + x / UNITS_PER_METER / kx;

  const heights = new Float32Array(nx * ny);
  let min = Infinity, max = -Infinity, okCount = 0;

  // 先把这个矩形覆盖的瓦片并发拉下来（串行下载是最大的性能杀手）
  if (typeof dem.prefetchRect === "function") {
    const rectLL = {
      minLat: uToLat(y0), maxLat: uToLat(y1),
      minLon: uToLon(x0), maxLon: uToLon(x1),
    };
    const prefetchInfo = await dem.prefetchRect(rectLL, {
      concurrency: 6,
      onProgress: (done, total) => {
        if (opts.onProgress) opts.onProgress(Math.round((done / Math.max(1, total)) * 70), `下载高程瓦片 ${done}/${total}`);
      },
    });
    // 【R642】只要有一张瓦片缺失败就中止：把缺失瓦片当 0m 会让地形/建筑基准高度整体漂移，
    // 静默产出与正式交付不同的地图；宁可直接报错让用户重试，也不交半成品。
    if (prefetchInfo && prefetchInfo.failed > 0) {
      throw new Error(`DEM 瓦片缺失 ${prefetchInfo.failed}/${prefetchInfo.tiles} 张，禁止以 0m 代替继续生成`);
    }
  }

  for (let j = 0; j < ny; j++) {
    const y = y0 + (spanY * j) / (ny - 1);
    for (let i = 0; i < nx; i++) {
      const x = x0 + (spanX * i) / (nx - 1);
      const h = await dem.sample(uToLat(y), uToLon(x));
      const v = h === null ? 0 : h;
      if (h !== null) { okCount++; if (v < min) min = v; if (v > max) max = v; }
      heights[j * nx + i] = v;
    }
    if (opts.onProgress && (j % 8 === 0 || j === ny - 1)) {
      opts.onProgress(70 + Math.round(((j + 1) / ny) * 30), `采样高程 ${j + 1}/${ny} 行`);
    }
  }
  // 【R642】采样点不允许缺失：若仍有 null（例如缓存损坏），直接中止而不是补 0。
  if (okCount < nx * ny) {
    throw new Error(`DEM 采样缺失 ${nx * ny - okCount}/${nx * ny} 点，禁止以 0m 代替继续生成`);
  }
  if (okCount === 0) return null;

  // 缺失瓦片会被当成 0 m，个别 0 会把"最低点"拉到海平面，导致整张图高度被撑到上万 units
  // （实测出现过地形顶面 12000 units、静态道具 z≈12300 被判 "outside the map"）。
  // 改用 2% / 98% 分位作有效高低点，并把越界值夹回去。
  {
    const vals = [];
    for (let k = 0; k < heights.length; k++) if (heights[k] !== 0 || min !== 0) vals.push(heights[k]);
    vals.sort((a, b) => a - b);
    const pick = (q) => vals[Math.min(vals.length - 1, Math.max(0, Math.floor(q * (vals.length - 1))))];
    const lo = pick(0.02), hi = pick(0.98);
    if (hi > lo) {
      for (let k = 0; k < heights.length; k++) heights[k] = Math.min(hi, Math.max(lo, heights[k]));
      min = lo;
      max = hi;
    }
  }

  const sampleScale = opts.exaggerate === undefined ? 1 : opts.exaggerate;
  // 归一化：最低点 = 0，向上乘 exaggeration
  const norm = (h) => (h - min) * UNITS_PER_METER * sampleScale;

  // 可选：沿某个方向整体抬升（让起点/终点有高低差，增强立体感）
  //   tilt = { dx, dy, rise }: dx/dy 是单位方向（units 空间），rise 是总抬升（units）
  let tiltAt = () => 0;
  if (opts.tilt) {
    const { dx, dy, rise } = opts.tilt;
    const proj = (x, y) => x * dx + y * dy;
    const corners = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([px, py]) => proj(px, py));
    const pmin = Math.min(...corners), pmax = Math.max(...corners);
    const span = pmax - pmin || 1;
    tiltAt = (x, y) => {
      const t = Math.max(0, Math.min(1, (proj(x, y) - pmin) / span));
      return rise * t;
    };
  }

  const gx = (i) => x0 + (spanX * i) / (nx - 1);
  const gy = (j) => y0 + (spanY * j) / (ny - 1);

  return {
    nx, ny, minElev: min, maxElev: max,
    cellX: spanX / (nx - 1), cellY: spanY / (ny - 1),
    /** 世界坐标（units）→ 地形高度（units） */
    heightAt(x, y) {
      const fx = Math.max(0, Math.min(nx - 1, (x - x0) / (spanX / (nx - 1))));
      const fy = Math.max(0, Math.min(ny - 1, (y - y0) / (spanY / (ny - 1))));
      const i0 = Math.floor(fx), j0 = Math.floor(fy);
      const i1 = Math.min(nx - 1, i0 + 1), j1 = Math.min(ny - 1, j0 + 1);
      const tx = fx - i0, ty = fy - j0;
      const h00 = heights[j0 * nx + i0], h10 = heights[j0 * nx + i1];
      const h01 = heights[j1 * nx + i0], h11 = heights[j1 * nx + i1];
      return norm((h00 * (1 - tx) + h10 * tx) * (1 - ty) + (h01 * (1 - tx) + h11 * tx) * ty) + tiltAt(x, y);
    },
    maxHeightUnits: norm(max) + (opts.tilt ? opts.tilt.rise : 0),

    /**
     * 按**实际三角面**取高度（不是双线性）。地形每格拆两个三角形，双线性插值
     * 在格子内部会与三角面有偏差，道路/建筑按双线性落地就会"陷进地形/浮空"。
     * 这里复刻 build() 的三角形划分，返回三角面上的精确高度。
     */
    surfaceHeightAt(x, y) {
      const cw = spanX / (nx - 1), ch2 = spanY / (ny - 1);
      const fx = Math.max(0, Math.min(nx - 1.000001, (x - x0) / cw));
      const fy = Math.max(0, Math.min(ny - 1.000001, (y - y0) / ch2));
      const i = Math.floor(fx), j = Math.floor(fy);
      const u2 = fx - i, v2 = fy - j;
      const ha = this.heightAt(x0 + i * cw, y0 + j * ch2);
      const hb = this.heightAt(x0 + (i + 1) * cw, y0 + j * ch2);
      const hc = this.heightAt(x0 + (i + 1) * cw, y0 + (j + 1) * ch2);
      const hd = this.heightAt(x0 + i * cw, y0 + (j + 1) * ch2);
      // 三角 1: (a,b,c) 覆盖 u>=v；三角 2: (a,c,d) 覆盖 u<v
      return u2 >= v2
        ? ha + u2 * (hb - ha) + v2 * (hc - hb)
        : ha + u2 * (hc - hd) + v2 * (hd - ha);
    },
    /** 生成地形笔刷（mask 可选：只铺 mask 内的格子，用于非矩形区域） */
    build(doc, mats, opts = {}) {
      const baseZ = -256;
      const mask = typeof opts.mask === "function" ? opts.mask : null;
      const maskCell = typeof opts.maskCell === "function" ? opts.maskCell : null;
      const m = { top: mats.top, side: mats.side || mats.top, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap };
      // 【R526 M 线】逐格材质：整片地形不许一个材质铺满，按格（≥256u）确定性取池中变体
      const topFor = typeof opts.topFor === "function" ? opts.topFor : null;
      let brushes = 0;
      for (let j = 0; j < ny - 1; j++) {
        for (let i = 0; i < nx - 1; i++) {
          const xa = gx(i), xb = gx(i + 1), ya = gy(j), yb = gy(j + 1);
          // maskCell：格子与区域"有交集"就铺——只按中心点判断会在格边与墙之间留缝 → 泄漏
          if (maskCell) { if (!maskCell(xa, ya, xb, yb)) continue; }
          else if (mask && !mask([(xa + xb) / 2, (ya + yb) / 2])) continue;
          const ha = this.heightAt(xa, ya), hb = this.heightAt(xb, ya);
          const hc = this.heightAt(xb, yb), hd = this.heightAt(xa, yb);
          // 第63批：平顶盒子代替楔形三角，消除异常三角面/黑色尖刺
          const hAvg = (ha + hb + hc + hd) / 4;
          // 逐格材质：同格只取一种，避免"一格四色"碎成棋盘；side 跟随 top 保证边口一致
          if (topFor) {
            // 【R528 裁定2】512u 大格会把分区哈希抹平（一格只算一次），
            // 所以把每格再切成 ≤256u 的子块，逐子块取材质，才真正落到"按区域换材质"。
            const SPLIT = Math.max(1, Math.min(4, Math.round((xb - xa) / 256)));
            const sdx = (xb - xa) / SPLIT, sdy = (yb - ya) / SPLIT;
            for (let sj = 0; sj < SPLIT; sj++) {
              for (let si = 0; si < SPLIT; si++) {
                const sx0 = xa + si * sdx, sx1 = sx0 + sdx;
                const sy0 = ya + sj * sdy, sy1 = sy0 + sdy;
                const t = topFor(sx0, sy0, sx1, sy1);
                // 子块高度仍用四角均值，保证拼起来与原格等高，不留台阶
                const sh = (this.heightAt(sx0, sy0) + this.heightAt(sx1, sy0) + this.heightAt(sx1, sy1) + this.heightAt(sx0, sy1)) / 4;
                if (t) doc.box(sx0, sy0, baseZ, sx1, sy1, sh, { ...m, top: t, side: t });
                else doc.box(sx0, sy0, baseZ, sx1, sy1, sh, m);
                brushes += 1;
              }
            }
          } else doc.box(xa, ya, baseZ, xb, yb, hAvg, m);
          brushes += 1;
        }
      }
      return brushes;
    },

    /**
     * 用 Source 位移面（dispinfo）铺地形：一个格子 = 一个笔刷，但顶面 8×8 细分，
     * 细节比楔形体高一个数量级，笔刷数量却只有 1/64 —— 官方地图就是这么做的。
     * 需要在 VmfDoc 上有 dispSolid()。
     */
    buildDisp(doc, mats, opts = {}) {
      if (typeof doc.dispSolid !== "function") return 0;
      const baseZ = -256;
      const N = 9; // power 3
      const maskCell = typeof opts.maskCell === "function" ? opts.maskCell : null;
      let brushes = 0;
      for (let j = 0; j < ny - 1; j++) {
        for (let i = 0; i < nx - 1; i++) {
          const xa = gx(i), xb = gx(i + 1), ya = gy(j), yb = gy(j + 1);
          if (maskCell && !maskCell(xa, ya, xb, yb)) continue;
          // 取 9×9 高度，把整块抬到"本格最低点"之上（位移只能朝上）
          const rows = [];
          let maxH = -Infinity;
          for (let r = 0; r < N; r++) {
            const row = [];
            const y = ya + ((yb - ya) * r) / (N - 1);
            for (let c = 0; c < N; c++) {
              const x = xa + ((xb - xa) * c) / (N - 1);
              const h = this.heightAt(x, y);
              row.push(h);
              if (h > maxH) maxH = h;
            }
            rows.push(row);
          }
          const rel = rows.map((row) => row.map((h) => h - maxH));
          if (doc.dispSolid(xa, ya, xb, yb, baseZ, maxH, rel, mats.top, mats.side || mats.top)) brushes++;
        }
      }
      return brushes;
    },
  };
}

