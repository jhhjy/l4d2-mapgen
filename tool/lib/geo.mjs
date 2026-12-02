// tool/lib/geo.mjs —— 现实坐标 ↔ Source 坐标 换算与几何工具
//
// 单位基准（Source / Hammer 通用）：
//   1 unit = 1 inch = 0.0254 m      →  1 m = 39.3700787 units
//   16 units ≈ 1 foot；玩家身高约 72 units（约 1.83 m）
//
// 坐标轴（Source 是 Z 轴向上）：
//   X+ = 东    Y+ = 北    Z+ = 上
//
// 平面换算：以区域中心为原点做等距圆柱近似（城市尺度足够精确，误差 ≪ 1%）
//   dx_m = (lon - lon0) * 111320 * cos(lat0)
//   dy_m = (lat - lat0) * 110540

export const UNITS_PER_METER = 39.3700787;
/** Hammer 单个笔刷的安全坐标范围（超出会被切分/报错） */
export const SAFE_LIMIT = 15000;

/** 由中心点与半径(米)推算经纬度包围盒 */
export function bboxFromCenter(lat, lon, radiusM) {
  const dLat = radiusM / 110540;
  const dLon = radiusM / (111320 * Math.cos((lat * Math.PI) / 180));
  return { minLat: lat - dLat, minLon: lon - dLon, maxLat: lat + dLat, maxLon: lon + dLon };
}

/** 建立 经纬度 → 本地米 的换算器（原点 = 包围盒中心） */
export function makeProjector(bbox) {
  const lat0 = (bbox.minLat + bbox.maxLat) / 2;
  const lon0 = (bbox.minLon + bbox.maxLon) / 2;
  const kx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const ky = 110540;
  return {
    lat0,
    lon0,
    /** 返回 [x东, y北]（米） */
    toMeters(lat, lon) {
      return [(lon - lon0) * kx, (lat - lat0) * ky];
    },
    /** 返回 [x东, y北]（Source units） */
    toUnits(lat, lon) {
      const [mx, my] = this.toMeters(lat, lon);
      return [mx * UNITS_PER_METER, my * UNITS_PER_METER];
    },
    /** 米 → units */
    m2u: (m) => m * UNITS_PER_METER,
  };
}

/** 多边形有向面积（正=逆时针），单位任意 */
export function signedArea(poly) {
  let a = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i];
    const [x2, y2] = poly[(i + 1) % poly.length];
    a += x1 * y2 - x2 * y1;
  }
  return a / 2;
}

export function ensureCCW(poly) {
  return signedArea(poly) < 0 ? [...poly].reverse() : poly;
}

/** 判断多边形是否为凸（用于决定能否直接做成棱柱笔刷） */
export function isConvex(poly, eps = 1e-6) {
  const n = poly.length;
  if (n < 3) return false;
  let sign = 0;
  for (let i = 0; i < n; i++) {
    const a = poly[i], b = poly[(i + 1) % n], c = poly[(i + 2) % n];
    const cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
    if (Math.abs(cross) < eps) continue;
    const s = Math.sign(cross);
    if (sign === 0) sign = s;
    else if (s !== sign) return false;
  }
  return true;
}

/** 去除连续重复点（OSM 里偶有重复节点） */
export function dedupe(poly, eps = 1e-9) {
  const out = [];
  for (const p of poly) {
    const last = out[out.length - 1];
    if (!last || Math.abs(last[0] - p[0]) > eps || Math.abs(last[1] - p[1]) > eps) out.push(p);
  }
  if (out.length > 2) {
    const a = out[0], b = out[out.length - 1];
    if (Math.abs(a[0] - b[0]) < eps && Math.abs(a[1] - b[1]) < eps) out.pop();
  }
  return out;
}

export function bboxOfPoly(poly) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of poly) {
    if (x < x0) x0 = x; if (x > x1) x1 = x;
    if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  return [x0, y0, x1, y1];
}

/** 凸包（Andrew monotone chain），用于把凹多边形兜底成可笔刷化的凸形 */
export function convexHull(points) {
  const pts = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (pts.length <= 2) return pts;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (let i = pts.length - 1; i >= 0; i--) {
    const p = pts[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  lower.pop(); upper.pop();
  return lower.concat(upper);
}

/** 数值取整（VMF 里用整数更干净；Hammer 允许浮点，这里保留 2 位小数） */
export const r2 = (v) => Math.round(v * 100) / 100;

// ---------------------------------------------------------------- 裁剪（控制地图尺寸的核心）
//
// Source 的世界范围有限（±16384，安全值建议 ±12000）。OSM 的道路/水面往往延伸到查询框之外，
// 如果不裁剪，地图会被撑到几百米甚至几公里，导致 vbsp 报
// "HashVec ... outside valid range" 或游戏加载崩溃。

/** Sutherland–Hodgman：把多边形裁到轴对齐矩形内（rect = [x0,y0,x1,y1]） */
export function clipPolyToRect(poly, rect) {
  const [x0, y0, x1, y1] = rect;
  let out = poly;
  const clipEdge = (pts, inside, intersect) => {
    const res = [];
    for (let i = 0; i < pts.length; i++) {
      const cur = pts[i];
      const prev = pts[(i + pts.length - 1) % pts.length];
      const curIn = inside(cur), prevIn = inside(prev);
      if (curIn) {
        if (!prevIn) res.push(intersect(prev, cur));
        res.push(cur);
      } else if (prevIn) {
        res.push(intersect(prev, cur));
      }
    }
    return res;
  };
  const ix = (a, b, x) => {
    const t = (x - a[0]) / (b[0] - a[0]);
    return [x, a[1] + (b[1] - a[1]) * t];
  };
  const iy = (a, b, y) => {
    const t = (y - a[1]) / (b[1] - a[1]);
    return [a[0] + (b[0] - a[0]) * t, y];
  };
  out = clipEdge(out, (p) => p[0] >= x0, (a, b) => ix(a, b, x0));
  out = clipEdge(out, (p) => p[0] <= x1, (a, b) => ix(a, b, x1));
  out = clipEdge(out, (p) => p[1] >= y0, (a, b) => iy(a, b, y0));
  out = clipEdge(out, (p) => p[1] <= y1, (a, b) => iy(a, b, y1));
  return out;
}

/** 折线裁到矩形：逐段裁剪（Liang–Barsky） */
export function clipLineToRect(line, rect) {
  const [x0, y0, x1, y1] = rect;
  const out = [];
  for (let i = 0; i < line.length - 1; i++) {
    let [ax, ay] = line[i];
    let [bx, by] = line[i + 1];
    let t0 = 0, t1 = 1;
    const dx = bx - ax, dy = by - ay;
    const p = [-dx, dx, -dy, dy];
    const q = [ax - x0, x1 - ax, ay - y0, y1 - ay];
    let ok = true;
    for (let k = 0; k < 4; k++) {
      if (p[k] === 0) { if (q[k] < 0) { ok = false; break; } continue; }
      const r = q[k] / p[k];
      if (p[k] < 0) { if (r > t1) { ok = false; break; } if (r > t0) t0 = r; }
      else { if (r < t0) { ok = false; break; } if (r < t1) t1 = r; }
    }
    if (!ok || t1 <= t0) continue;
    const a2 = [ax + dx * t0, ay + dy * t0];
    const b2 = [ax + dx * t1, ay + dy * t1];
    out.push([a2, b2]);
  }
  return out;
}
