// 【R619 地图形状规划】把"方形包围盒"改成按主题规划的可用轮廓。
// 设计口径（与 reports/r619_map_shape_plan.md 对齐）：
//   - wide / tall：把 1:1 方形包围盒改成 3:2 / 2:3 长方形，直接砍掉一整条不使用地带（面积降 1/3）。
//   - l / l2：对角路线的两种 L 形街块——一条横带 + 一条竖带，切掉大片死角（有效面积约 82%）。
//   - i：上下两条横带 + 中央竖带（工字/哑铃形），切掉左右两侧中段（有效面积约 85%）。
//   - oval：圆角椭圆（超椭圆 p=2.5，按 24 条水平带量化为轴对齐矩形），切掉四角（约 85%）。
//   - square：保留旧行为；auto：按主题给默认规划（海岛/地铁用宽幅，城市/田类用 L 形）。
// 所有轮廓都由一组轴对齐矩形组成，复用现有 inRegion / 地形格子 / 128u 边界墙这条密闭路径，
// 不改 Source 世界边界，也不引入多边形裁剪。

// 允许的形状名（对外 CLI：--map-shape <name>）
export const MAP_SHAPE_NAMES = ["auto", "square", "wide", "tall", "l", "l2", "i", "h", "oval"];

// 需要按轮廓裁切可玩区/地形的"蒙版形状"（其余是只改宽高比的矩形形状）
export const MASK_SHAPES = new Set(["l", "l2", "i", "h", "oval"]);

// 规范化用户输入；未知值回退 auto 并返回错误信息由调用方记录
export function normalizeMapShape(raw) {
  const s = String(raw ?? "auto").trim().toLowerCase();
  return MAP_SHAPE_NAMES.includes(s) ? s : null;
}

// 按主题给 auto 选默认轮廓：
//   - 海岛：宽幅 3:2，把圆盘拉成椭圆岛，减少四角空海面；
//   - 地铁：宽幅 3:2，先缩外包方盒，非矩形地下壳留给 R620；
//   - 田类：l（田块沿 L 形田埂/水渠布置）；城市/其它路线图：l；
//   - 无路线：square。
export function resolveMapShapeName(requested, opt) {
  const s = normalizeMapShape(requested);
  if (s && s !== "auto") return s;
  if (opt && opt.island) return "wide";
  if (opt && opt.metro) return "wide";
  if (opt && opt.route && !opt.cityFull) return "l";
  return "square";
}

// 计算宽幅/高幅后的半宽高：保持长轴 = 原最大边长，短轴缩为长轴 / 1.5（3:2）。
// 若原区域已经比 3:2 更瘦，则不放大短轴（min 保证只缩不放）。
export function aspectHalfExtents(shapeName, halfX, halfY) {
  let hx = halfX, hy = halfY;
  if (shapeName === "wide") hy = Math.min(hy, hx / 1.5);
  else if (shapeName === "tall") hx = Math.min(hx, hy / 1.5);
  return { halfX: hx, halfY: hy };
}

// 生成蒙版形状的轴对齐矩形列表（坐标单位 units，与 RECT 一致）；矩形形状返回 null。
// 约定路线起点在西南 (-,-)、终点在东北 (+,+)：
//   l  = 底带 + 右带（切掉左上角）；l2 = 左带 + 顶带（切掉右下角）；两者都天然包住对角路线。
export function buildShapeMask(shapeName, RECT) {
  if (!MASK_SHAPES.has(shapeName)) return null;
  const [x0, y0, x1, y1] = RECT;
  const w = x1 - x0, h = y1 - y0;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const r2 = (v) => Math.round(v);
  if (shapeName === "l") {
    const a = 0.42; // 底带高 42%，右带宽 42% → 切掉左上角 42%×42% ≈ 17.6%
    return [
      [x0, y0, x1, y0 + h * a],
      [x1 - w * a, y0, x1, y1],
    ].map((r) => r.map(r2));
  }
  if (shapeName === "l2") {
    const a = 0.42;
    return [
      [x0, y0, x0 + w * a, y1],
      [x0, y1 - h * a, x1, y1],
    ].map((r) => r.map(r2));
  }
  if (shapeName === "i") {
    const a = 0.32; // 上下横带各 32%，中央竖带 60% 宽 → 两侧中段各切 20%×36%
    return [
      [x0, y0, x1, y0 + h * a],
      [cx - w * 0.30, y0, cx + w * 0.30, y1],
      [x0, y1 - h * a, x1, y1],
    ].map((r) => r.map(r2));
  }
  if (shapeName === "h") {
    // 哑铃形：上下横带各 32%（全宽）+ 中央窄竖带 32% 宽 → 两侧中段各切 34%×36%，覆盖约 75.5%
    const a = 0.32;
    return [
      [x0, y0, x1, y0 + h * a],
      [cx - w * 0.16, y0, cx + w * 0.16, y1],
      [x0, y1 - h * a, x1, y1],
    ].map((r) => r.map(r2));
  }
  if (shapeName === "oval") {
    // 超椭圆 |u|^p + |v|^p <= 1，p=2.5 比正椭圆更饱满（保留更多可用面积），四角仍明显削圆。
    const p = 2.5;
    const N = 24;
    const rects = [];
    for (let i = 0; i < N; i++) {
      const ya = y0 + (h * i) / N, yb = y0 + (h * (i + 1)) / N;
      // 条带内最靠外的 |v| 决定半宽（宁可略窄，保证矩形完全落在轮廓内）
      const vmax = Math.max(Math.abs(ya - cy), Math.abs(yb - cy)) / (h / 2);
      if (vmax >= 1) continue;
      const halfW = (w / 2) * Math.pow(1 - Math.pow(vmax, p), 1 / p);
      if (halfW < 4) continue;
      rects.push([r2(cx - halfW), r2(ya), r2(cx + halfW), r2(yb)]);
    }
    return rects;
  }
  return null;
}

// 点是否落在轮廓矩形并集内
export function pointInShapeRects(rects, x, y) {
  if (!rects) return true;
  for (const [a, b, c, d] of rects) {
    if (x >= a && x <= c && y >= b && y <= d) return true;
  }
  return false;
}

// 采样估算轮廓面积占某个参考包围盒的比例（用于报告/门禁：有效面积比 = 消除的方形死角比例）。
export function coverageOfRects(rects, RECT, samples = 96) {
  if (!rects) return 1;
  const [x0, y0, x1, y1] = RECT;
  let hit = 0, total = 0;
  for (let i = 0; i < samples; i++) {
    const x = x0 + ((i + 0.5) / samples) * (x1 - x0);
    for (let j = 0; j < samples; j++) {
      const y = y0 + ((j + 0.5) / samples) * (y1 - y0);
      total++;
      if (pointInShapeRects(rects, x, y)) hit++;
    }
  }
  return hit / Math.max(1, total);
}