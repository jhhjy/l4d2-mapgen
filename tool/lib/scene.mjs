// tool/lib/scene.mjs —— 真实感图层几何：道路带状体、绿地/水面片、树木散点
import { UNITS_PER_METER, bboxOfPoly, convexHull, ensureCCW, isConvex, signedArea } from "./geo.mjs";

/** 确定性随机（同一区域每次生成结果一致，便于复现） */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** 道路类型 → 默认宽度（米）；按 Source 标准：双车道 256u / 四车道 512u / 高速 1024u */
export function highwayWidth(tags) {
  const w = tags.width ? parseFloat(String(tags.width).replace(/[^\d.]/g, "")) : NaN;
  if (Number.isFinite(w) && w > 0.5 && w < 60) return w;
  const U = 0.0254; // 1 unit = 25.4 mm
  const lanes = tags.lanes ? parseInt(tags.lanes, 10) : NaN;
  if (Number.isFinite(lanes) && lanes > 0) return Math.max(lanes * 128, 2) * U;
  const byType = {
    motorway: 1024, motorway_link: 1024, trunk: 1024, trunk_link: 1024,
    primary: 512, primary_link: 512, secondary: 512, secondary_link: 512,
    tertiary: 512, tertiary_link: 512,
    residential: 256, unclassified: 256, living_street: 256, service: 256,
    pedestrian: 128, footway: 64, path: 64, cycleway: 64, steps: 64, track: 96,
  };
  return (byType[String(tags.highway)] ?? 256) * U;
}

/** 折线 → 每段一个矩形（单位 units），用于生成道路笔刷 */
export function roadQuads(lineUnits, widthUnits) {
  const quads = [];
  const hw = widthUnits / 2;
  for (let i = 0; i < lineUnits.length - 1; i++) {
    const [x1, y1] = lineUnits[i];
    const [x2, y2] = lineUnits[i + 1];
    const dx = x2 - x1, dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    if (len < 1) continue;
    // 法向
    const nx = (-dy / len) * hw, ny = (dx / len) * hw;
    // 稍微延伸端点，避免拐角出现细缝
    const ex = (dx / len) * hw * 0.6, ey = (dy / len) * hw * 0.6;
    const a = [x1 - ex + nx, y1 - ey + ny];
    const b = [x2 + ex + nx, y2 + ey + ny];
    const c = [x2 + ex - nx, y2 + ey - ny];
    const d = [x1 - ex - nx, y1 - ey - ny];
    quads.push(ensureCCW([a, b, c, d]));
  }
  return quads;
}

/** 射线法：点是否在多边形内 */
export function pointInPoly([px, py], poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** 在多边形内按网格+抖动撒点，返回 [{x,y,rot,scale}]（单位 units） */
export function scatterInPolygon(poly, spacingUnits, rng, { jitter = 0.55, minScale = 0.8, maxScale = 1.25 } = {}) {
  const [x0, y0, x1, y1] = bboxOfPoly(poly);
  const out = [];
  for (let y = y0 + spacingUnits * 0.5; y <= y1; y += spacingUnits) {
    for (let x = x0 + spacingUnits * 0.5; x <= x1; x += spacingUnits) {
      const px = x + (rng() - 0.5) * spacingUnits * jitter * 2;
      const py = y + (rng() - 0.5) * spacingUnits * jitter * 2;
      if (!pointInPoly([px, py], poly)) continue;
      out.push({ x: px, y: py, rot: rng() * 360, scale: minScale + rng() * (maxScale - minScale) });
    }
  }
  return out;
}

/** 多边形片（绿地/水面）：凹形用凸包兜底，返回可做笔刷的多边形 */
export function patchPolygon(poly) {
  if (poly.length < 3) return null;
  const p = ensureCCW(poly);
  if (Math.abs(signedArea(p)) < 1) return null;
  if (isConvex(p)) return p;
  const hull = convexHull(p);
  return hull.length >= 3 ? hull : null;
}

/** 米 → units 的便捷封装 */
export const m2u = (m) => m * UNITS_PER_METER;
