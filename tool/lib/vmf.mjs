// tool/lib/vmf.mjs —— 最小但合规的 VMF 写出器
//
// 关键约定（已用 vbsp 实编译验证）：
//   每个 side 由平面上三点定义，法线 = cross(p2-p1, p3-p1)，**指向笔刷外侧**。
//   笔刷内部在三个平面点的「负侧」，即 dot(n, q - p) < 0。
//   坐标轴：X 东、Y 北、Z 上，单位 = inch。

import { r2 } from "./geo.mjs";

const V = (x, y, z) => `(${r2(x)} ${r2(y)} ${r2(z)})`;

function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function cross(a, b) {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}
function norm(a) {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
}

/** 由法线生成 (uaxis, vaxis)：正交且尽量贴世界轴 */
function axesFor(n, uvScale = 0.25, swap = false, vShift = 0) {
  const N = norm(n);
  let u;
  if (Math.abs(N[2]) > 0.9) u = [1, 0, 0];
  else u = norm(cross([0, 0, 1], N));
  let v = norm(cross(N, u));
  // 【R489】swap：把 U/V 轴对调 90°。金属墙板贴图的「条纹」默认沿 V（竖直）走，
  //   直接铺在船壳这种水平大面上会变成「一根根竖条」＝水泥/木板观感。对调后条纹沿 U（水平）走，
  //   正好读成船壳的「水平钢板列（strake）」。只影响贴图方向，不影响几何有效性。
  if (swap) {
    const t = u;
    u = v;
    v = [-t[0], -t[1], -t[2]];
  }
  // 贴图缩放：0.25 = 1 texel 覆盖 4 units（256px 贴图铺 26m，墙面纹理很粗）；
  // 【修正 108】允许每个材质单独指定 uvScale，窗带类材质调大后纹理按楼层重复，
  // 不用加一笔几何就能从"一整块大玻璃"变成"一排窗"。
  const s = Number.isFinite(uvScale) && uvScale > 0 ? uvScale : 0.25;
  // 【R490】vShift：v 轴平移量（texel）。VMF 的 uaxis/vaxis 第 4 个数就是它，
  //   用来把「贴图第 0 行」对齐到指定的世界高度，否则一条渐变墙会在海天线露接缝。
  const fmt = (vec, sh) => `[${r2(vec[0])} ${r2(vec[1])} ${r2(vec[2])} ${r2(sh || 0)}] ${s}`;
  return [fmt(u, 0), fmt(v, vShift)];
}

export class VmfDoc {
  constructor(opts = {}) {
    // 【R506 A1】worldspawn 在 toString() 里硬编码用 "id" "1"，所以发号器必须从 2 起步，
    // 否则第一把刷子/第一个实体会跟 worldspawn 撞号（历史上正是这里漏掉的）。
    this.nextId = 2;
    this.solids = [];
    this.detailSolids = null;
    this.entities = [];
    this.opts = {
      skyname: "sky_day01_01",
      mapName: "coord2map",
      ...opts,
    };
    // 默认 lightmap 精度：16 是 L4D2 常规值；细节面（招牌/玻璃）可临时下调到 4，
    // 大块无关面可上调到 32/64 省 vrad 时间（凯凯V2 P1-9）。per-brush 通过 mats.lightmap 覆盖。
    this.lightmapScale = opts.lightmapScale ?? 32;   // 第24批：16→32，BSP/VPK 体积减半（目标 15~25MB）
  }

  id() { return String(this.nextId++); }

  /** 内部：把刷子放进 world 或当前的细节层（func_detail） */
  _push(text) { (this.detailSolids || this.solids).push(text); }

  /** 开始收集"细节层"刷子（装饰、隔墙、掩体），结束时打包成一个 func_detail 实体，显著减少 BSP 面数 */
  beginDetail() { this.detailSolids = []; }

  endDetail() {
    if (!this.detailSolids || this.detailSolids.length === 0) { this.detailSolids = null; return 0; }
    const n = this.detailSolids.length;
    const out = ["entity", "{", `\t"id" "${this.id()}"`, '\t"classname" "func_detail"'];
    out.push(this.detailSolids.join("\n"));
    out.push("}");
    this.entities.push(out.join("\n"));
    this.detailSolids = null;
    return n;
  }

  /** 单面
   *
   * 关键约定（已用 vbsp 实编译验证）：
   *   Hammer 的 plane 三点是「从面外侧看**顺时针**」顺序，
   *   等价于 cross(p2-p1, p3-p1) 指向笔刷**内部**。
   *   之前按逆时针写（法线朝外）会导致所有笔刷内外翻转 —— vbsp 报
   *   "no visible sides on brush" 并崩溃（0xC0000005）。
   *   因此这里把三个点按 (p1, p3, p2) 写出。
   */
  side(p1, p2, p3, material, smooth = 0, lightmap, uvScale, uvSwap = false, uvShift = 0) {
    // 用于纹理轴的切向基（朝向只影响贴图方向，不影响几何有效性）
    const n = cross(sub(p2, p1), sub(p3, p1));
    if (Math.hypot(n[0], n[1], n[2]) < 1e-9) return null; // 退化面，丢弃
    const [ua, va] = axesFor(n, uvScale, uvSwap === true, uvShift || 0);
    const lm = lightmap ?? this.lightmapScale ?? 16;
    return [
      "\tside",
      "\t{",
      `\t\t"id" "${this.id()}"`,
      `\t\t"plane" "${V(...p1)} ${V(...p3)} ${V(...p2)}"`,
      `\t\t"material" "${material}"`,
      `\t\t"uaxis" "${ua}"`,
      `\t\t"vaxis" "${va}"`,
      `\t\t"rotation" "0"`,
      `\t\t"lightmapscale" "${lm}"`,
      `\t\t"smoothing_groups" "${smooth}"`,
      "\t}",
    ].join("\n");
  }

  /**
   * 凸棱柱笔刷：多边形 (CCW, 单位 units, [x,y]) 沿 z 从 z0 拉伸到 z1
   * mats: { top, side, bottom }
   */
  prism(poly, z0, z1, mats = {}) {
    const top = mats.top || "DEV/DEV_MEASUREGENERIC01B";
    const sideM = mats.side || top;
    const bottom = mats.bottom || "TOOLS/TOOLSNODRAW";
    const ids = this.id();
    const out = ["\tsolid", "\t{", `\t\t"id" "${ids}"`];
    const faces = [];
    const lm = mats.lightmap;   // per-brush lightmap 覆盖（细节面 4 / 大面 32+）
    const uv = mats.uv;         // 【修正 108】贴图缩放覆盖（窗带 2.2 → 纹理按楼层重复）
    const uvSwap = mats.uvSwap === true;  // 【R489】U/V 对调（船壳水平钢板列）
    const vsh = Number.isFinite(mats.vshift) ? mats.vshift : 0;   // 【R490】v 轴 texel 偏移（对齐渐变贴图第 0 行）

    // 顶面（CCW 三点 → 法线 +Z）
    if (poly.length >= 3) faces.push(this.side([poly[0][0], poly[0][1], z1], [poly[1][0], poly[1][1], z1], [poly[2][0], poly[2][1], z1], top, 0, lm, uv, uvSwap, vsh));
    // 底面（反向 → -Z）
    if (poly.length >= 3) faces.push(this.side([poly[0][0], poly[0][1], z0], [poly[2][0], poly[2][1], z0], [poly[1][0], poly[1][1], z0], bottom, 0, lm, uv, uvSwap, vsh));
    // 侧面：每条边一个面，法线朝外
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i], b = poly[(i + 1) % poly.length];
      if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6) continue;
      faces.push(this.side([a[0], a[1], z0], [b[0], b[1], z0], [a[0], a[1], z1], sideM, 0, lm, uv, uvSwap, vsh));
    }

    const kept = faces.filter(Boolean);
    if (kept.length < 4) return null;
    out.push(...kept);
    out.push("\t\teditor");
    out.push("\t\t{");
    out.push('\t\t\t"color" "0 180 0"');
    out.push('\t\t\t"visgroupshown" "1"');
    out.push('\t\t\t"visgroupautoshown" "1"');
    out.push('\t\t\t"logicalpos" "[0 0]"');
    out.push("\t\t}");
    out.push("\t}");
    const text = out.join("\n");
    this._push(text);
    return text;
  }

  /** 轴对齐盒笔刷（内部就是矩形棱柱） */
  box(x0, y0, z0, x1, y1, z1, mats = {}) {
    const [ax, bx] = x0 <= x1 ? [x0, x1] : [x1, x0];    const [ay, by] = y0 <= y1 ? [y0, y1] : [y1, y0];
    const [az, bz] = z0 <= z1 ? [z0, z1] : [z1, z0];
    // 【R528 裁定7】大面三件套：面积 >40,000 u² 的盒子沿长边切 2–4 块，
    // 块间留 12u 压边条（另一材质），块内换同族材质 —— 目的不是"为过指标而切"，
    // 而是让立面出现板缝 + 变色，视觉上本来就需要。默认关闭，由调用方开 this.splitLarge 才生效。
    if (this.splitLarge && mats.splitEligible !== false) {
      const area = (bx - ax) * (by - ay);
      if (area > 40000) return this.splitBox(ax, ay, az, bx, by, bz, mats);
    }
    const poly = [[ax, ay], [bx, ay], [bx, by], [ax, by]]; // CCW
    return this.prism(poly, az, bz, mats);
  }

  /** 大面切分器：沿长边切 n 块，块间插 12u 压边条（同族深色），块内材质按 seq 轮换 */
  splitBox(ax, ay, az, bx, by, bz, mats) {
    const w = bx - ax, d = by - ay;
    const n = w >= d ? Math.min(4, Math.max(2, Math.round(w / 512))) : Math.min(4, Math.max(2, Math.round(d / 512)));
    const long = w >= d;
    const span = long ? w : d;
    const trimW = 12;                                   // 压边条宽度（u），落在 8–16u 区间
    const trimMat = mats.trim || mats.side || mats.top || "concrete/cinderwall02";
    const step = span / n;
    let pos = 0, out = 0;
    for (let i = 0; i < n; i++) {
      const a = long ? ax + pos : ay + pos;
      const b = long ? ax + Math.min(span, pos + step) : ay + Math.min(span, pos + step);
      // 块本体：材质在族内轮换（用 i 的奇偶决定，确定性）
      const bodyMats = { ...mats };
      if (mats.pool && mats.pool.length) {
        const pick = mats.pool[i % mats.pool.length];
        bodyMats.top = pick; bodyMats.side = pick;
      }
      if (long) this.prism([[a, ay], [b, ay], [b, by], [a, by]], az, bz, bodyMats);
      else this.prism([[ax, a], [bx, a], [bx, b], [ax, b]], az, bz, bodyMats);
      out += 1;
      // 压边条：切成 12u 宽的窄条，材质换成对比材质，形成可见板缝
      if (i < n - 1) {
        const t0 = b, t1 = Math.min(span + (long ? ax : ay), b + trimW);
        const strip = { top: trimMat, side: trimMat, bottom: trimMat, lightmap: mats.lightmap };
        if (long) this.prism([[t0, ay], [t1, ay], [t1, by], [t0, by]], az, bz, strip);
        else this.prism([[ax, t0], [bx, t0], [bx, t1], [ax, t1]], az, bz, strip);
        out += 1;
      }
      pos += step;
    }
    return out;
  }

  /** 【R528 裁定10-B③】面类型标签：生成时登记（勒脚/压边/店招/窗/地面/屋顶/自然），
   *  下游按 manifest 统计覆盖率，不再靠法线或高度反推（引擎线已证明反推会误判）。 */
  tag(kind, box) {
    if (!this.faceTagSink) this.faceTagSink = [];
    this.faceTagSink.push({ kind, box: box.map((v) => Math.round(v)), building: this.currentBuilding ?? -1 });
  }

  /**
   * 带笔刷的实体（Source 里的 brush entity），例如 func_precipitation / func_brush。
   * 盒子外形，6 个面；材质默认 TOOLS/TOOLSNODRAW（实体笔刷不参与可见渲染）。
   */
  brushEntity(classname, kv = {}, box = null, material = "TOOLS/TOOLSNODRAW", outputs = null) {
    if (!box) return null;
    const [x0, y0, z0, x1, y1, z1] = box;
    const [ax, bx] = x0 <= x1 ? [x0, x1] : [x1, x0];
    const [ay, by] = y0 <= y1 ? [y0, y1] : [y1, y0];
    const [az, bz] = z0 <= z1 ? [z0, z1] : [z1, z0];
    const P = (x, y, z) => [x, y, z];
    const faces = [];
    faces.push(this.side(P(ax, ay, az), P(bx, by, az), P(bx, ay, az), material)); // 底
    faces.push(this.side(P(ax, ay, az), P(bx, ay, az), P(ax, ay, bz), material)); // y-
    faces.push(this.side(P(bx, ay, az), P(bx, by, az), P(bx, ay, bz), material)); // x+
    faces.push(this.side(P(bx, by, az), P(ax, by, az), P(bx, by, bz), material)); // y+
    faces.push(this.side(P(ax, by, az), P(ax, ay, az), P(ax, by, bz), material)); // x-
    faces.push(this.side(P(ax, ay, bz), P(bx, ay, bz), P(bx, by, bz), material)); // 顶

    const out = ["entity", "{", `\t"id" "${this.id()}"`, `\t"classname" "${classname}"`];
    for (const [k, v] of Object.entries(kv)) {
      if (v === undefined || v === null) continue;
      out.push(`\t"${k}" "${String(v).replace(/"/g, '\\"')}"`);
    }
    if (Array.isArray(outputs) && outputs.length) {
      out.push("\tconnections", "\t{");
      for (const o of outputs) {
        const [name, target, input, param = "", delay = "0", times = "-1"] = o;
        out.push(`\t\t"${name}" "${target},${input},${param},${delay},${times}"`);
      }
      out.push("\t}");
    }
    // 笔刷几何必须在 solid { } 里，否则 vbsp 不会把它挂成 brush model
    out.push("\tsolid", "\t{", `\t\t"id" "${this.id()}"`);
    out.push(faces.filter(Boolean).join("\n"));
    out.push("\t}");
    out.push("}");
    const text = out.join("\n");
    this.entities.push(text);
    return text;
  }

  /**
   * 多笔刷实体：一个 entity 里挂 N 个 solid。
   * brushEntity() 只支持单块盒子，做载具（车身+尾梁+机翼+轮子…）必须多块，
   * 否则每块都会变成独立实体、没法整体隐藏/移动。
   * boxes: [[x0,y0,z0,x1,y1,z1], ...]；material 可为字符串或 {top,side,bottom}
   */
  brushEntityMulti(classname, kv = {}, boxes = [], material = "TOOLS/TOOLSNODRAW", outputs = null, uvScale = null) {
    if (!Array.isArray(boxes) || boxes.length === 0) return null;
    const matOf = (which) => {
      if (typeof material === "string") return material;
      return (material && material[which]) || material.side || "TOOLS/TOOLSNODRAW";
    };
    // 【R487 新增】uvScale：给 brush 实体逐面统一贴图缩放。
    // 为什么需要：竖向渐变面片（海天雾带）必须让 V 正好在整段高度上走完 0→1，
    //   默认 0.25 会让渐变每 4 单位重复一次，看上去就是一条条横纹。
    const uv = Number.isFinite(uvScale) && uvScale > 0 ? uvScale : undefined;
    const out = ["entity", "{", `\t"id" "${this.id()}"`, `\t"classname" "${classname}"`];
    for (const [k, v] of Object.entries(kv)) {
      if (v === undefined || v === null) continue;
      out.push(`\t"${k}" "${String(v).replace(/"/g, '\\"')}"`);
    }
    if (Array.isArray(outputs) && outputs.length) {
      out.push("\tconnections", "\t{");
      for (const o of outputs) {
        const [name, target, input, param = "", delay = "0", times = "-1"] = o;
        out.push(`\t\t"${name}" "${target},${input},${param},${delay},${times}"`);
      }
      out.push("\t}");
    }
    const sid = this.id();
    for (const b of boxes) {
      const [x0, y0, z0, x1, y1, z1] = b;
      const [ax, bx] = x0 <= x1 ? [x0, x1] : [x1, x0];
      const [ay, by] = y0 <= y1 ? [y0, y1] : [y1, y0];
      const [az, bz] = z0 <= z1 ? [z0, z1] : [z1, z0];
      const P = (x, y, z) => [x, y, z];
      const f = [];
      f.push(this.side(P(ax, ay, az), P(bx, by, az), P(bx, ay, az), matOf("bottom"), 0, null, uv)); // 底
      f.push(this.side(P(ax, ay, az), P(bx, ay, az), P(ax, ay, bz), matOf("side"), 0, null, uv)); // y-
      f.push(this.side(P(bx, ay, az), P(bx, by, az), P(bx, ay, bz), matOf("side"), 0, null, uv)); // x+
      f.push(this.side(P(bx, by, az), P(ax, by, az), P(bx, by, bz), matOf("side"), 0, null, uv)); // y+
      f.push(this.side(P(ax, by, az), P(ax, ay, az), P(ax, by, bz), matOf("side"), 0, null, uv)); // x-
      f.push(this.side(P(ax, ay, bz), P(bx, ay, bz), P(bx, by, bz), matOf("top"), 0, null, uv)); // 顶
      out.push("\tsolid", "\t{", `\t\t"id" "${sid}"`);
      out.push(f.filter(Boolean).join("\n"));
      out.push("\t}");
    }
    out.push("}");
    const text = out.join("\n");
    this.entities.push(text);
    return text;
  }

  /**
   * 楔形体：顶面是任意 3D 多边形（各顶点高度可不同），向下拉伸到 baseZ。
   * 用于地形（每个三角形/四边形一块，顶面倾斜，形成起伏）。
   *
   * topPts: [{x,y,z}]，要求俯视（XY）为逆时针，否则自动反转。
   */
  wedge(topPts, baseZ, mats = {}, smooth = 0) {
    if (!topPts || topPts.length < 3) return null;
    const top = mats.top || "DEV/DEV_MEASUREGENERIC01B";
    const sideM = mats.side || top;
    const bottom = mats.bottom || "TOOLS/TOOLSNODRAW";
    const lm = mats.lightmap;   // 修正 121：楔形顶面也要能覆盖 lightmap，否则土路仍是 32 的大格子
    const uv = mats.uv;

    // 保证俯视逆时针
    let pts = topPts.map((p) => ({ x: p.x, y: p.y, z: p.z }));
    let area = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      area += a.x * b.y - b.x * a.y;
    }
    if (area < 0) pts = pts.reverse();

    const out = ["\tsolid", "\t{", `\t\t"id" "${this.id()}"`];
    const faces = [];

    // 顶面：法线朝上（side 内部会按 (p1,p3,p2) 写出，故这里给逆时针三点）
    if (pts.length === 3) {
      faces.push(this.side([pts[0].x, pts[0].y, pts[0].z], [pts[1].x, pts[1].y, pts[1].z], [pts[2].x, pts[2].y, pts[2].z], top, smooth, lm, uv));
    } else {
      // 四边形：拆成两个三角形（保证平面性）
      faces.push(this.side([pts[0].x, pts[0].y, pts[0].z], [pts[1].x, pts[1].y, pts[1].z], [pts[2].x, pts[2].y, pts[2].z], top, smooth, lm, uv));
      faces.push(this.side([pts[0].x, pts[0].y, pts[0].z], [pts[2].x, pts[2].y, pts[2].z], [pts[3].x, pts[3].y, pts[3].z], top, 0, lm, uv));
    }

    // 底面：法线朝下（反向缠绕）
    const bp = pts.map((p) => [p.x, p.y, baseZ]);
    for (let i = 1; i < bp.length - 1; i++) {
      faces.push(this.side(bp[0], bp[i + 1], bp[i], bottom));
    }

    // 侧面：每条边一个面，法线朝外（已验证的绕序：a_top, b_base, b_top）
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      if (Math.hypot(b.x - a.x, b.y - a.y) < 1e-6) continue;
      faces.push(this.side([a.x, a.y, a.z], [b.x, b.y, baseZ], [b.x, b.y, b.z], sideM, 0, lm, uv));
    }

    const kept = faces.filter(Boolean);
    if (kept.length < 4) return null;
    out.push(...kept);
    out.push("\t\teditor", "\t\t{", '\t\t\t"color" "0 180 0"', '\t\t\t"visgroupshown" "1"',
      '\t\t\t"visgroupautoshown" "1"', '\t\t\t"logicalpos" "[0 0]"', "\t\t}", "\t}");
    const text = out.join("\n");
    this._push(text);
    return text;
  }

  /**
   * 四边形顶面楔形：自动拆成两个三角形。
   * 四个角贴地形（高度各不同）时，整块四边形会变成"凹笔刷"，Hammer++ 会报
   * "N solid(s) were not loaded correctly"；拆成三角形后每个笔刷都是凸的。
   */
  wedgeQuad(topPts, baseZ, mats = {}) {
    if (!topPts || topPts.length < 3) return null;
    if (topPts.length === 3) return this.wedge(topPts, baseZ, mats);
    const [a, b, c, d] = topPts;
    const r1 = this.wedge([a, b, c], baseZ, mats);
    const r2 = this.wedge([a, c, d], baseZ, mats);
    return r1 || r2;
  }
  /**
   * 生成一块带位移（displacement / dispinfo）的地形笔刷。
   *
   *   x0..x1 / y0..y1 : 顶面矩形（units）
   *   z0              : 底面（笔刷实心部分从 z0 到 zTop）
   *   zTop            : 顶面基准平面（dispinfo 的平面高度）
   *   heights[r][c]   : 9×9 抬升量（units，>=0），r 沿 +Y、c 沿 +X
   *                     （r/c 与世界的对应关系已用 BSP 回读验证：
   *                      tool/dispdbg/disp-terrain-test.mjs）
   *   material        : 顶面材质；sideMat 缺省同顶面
   *
   * 写法要点（每条都由 vbsp 实测得出）：
   *   1. 顶面必须是一个合法的四边形面，且 dispinfo 挂在**它自己**的 side 上；
   *   2. power 3 → 9×9：normals / distances / offsets / offset_normals / alphas
   *      各 9 行 ×9 个值；triangle_tags 8 行 ×16 个值；allowed_verts 一行 10 个 -1；
   *   3. 缺 offset_normals 或 alphas 会导致 vbsp 在
   *      "Finding displacement neighbors" 处 0xC0000005 崩溃；
   *   4. 抬升写在 distances（沿各点法线），offsets 保持 0——反过来写不崩，
   *      但地形会变成平的。
   */
  dispSolid(x0, y0, x1, y1, z0, zTop, heights, material = "TOOLS/TOOLSNODRAW", sideMat, alphas, texScale = 0.25) {
    const N = 9; // power 3
    if (!heights || heights.length !== N || !heights[0] || heights[0].length !== N) return false;
    if (!(zTop > z0)) return false;
    const sMat = sideMat || material;
    const out = ["\tsolid", "\t{", `\t\t"id" "${this.id()}"`];
    const faces = [];
    const P = (x, y, z) => [x, y, z];

    // 底面（法线 -Z，绕序同 prism）
    faces.push(this.side(P(x0, y0, z0), P(x1, y1, z0), P(x1, y0, z0), "TOOLS/TOOLSNODRAW"));
    // 四侧壁（法线朝外，绕序完全照抄 prism 的边处理）
    faces.push(this.side(P(x0, y0, z0), P(x1, y0, z0), P(x0, y0, zTop), sMat)); // y-
    faces.push(this.side(P(x1, y0, z0), P(x1, y1, z0), P(x1, y0, zTop), sMat)); // x+
    faces.push(this.side(P(x1, y1, z0), P(x0, y1, z0), P(x1, y1, zTop), sMat)); // y+
    faces.push(this.side(P(x0, y1, z0), P(x0, y0, z0), P(x0, y1, zTop), sMat)); // x-
    out.push(faces.filter(Boolean).join("\n"));

    // —— 顶面 + dispinfo ——
    const V = (p) => `(${r2(p[0])} ${r2(p[1])} ${r2(p[2])})`;
    const q0 = P(x0, y0, zTop), q1 = P(x1, y0, zTop), q2 = P(x1, y1, zTop), q3 = P(x0, y1, zTop);
    const top = [
      "\tside",
      "\t{",
      `\t\t"id" "${this.id()}"`,
      // 平面三点顺序与 side() 一致：(q0, q2, q1)
      `\t\t"plane" "${V(q0)} ${V(q2)} ${V(q1)}"`,
      `\t\t"material" "${material}"`,
      `\t\t"uaxis" "[1 0 0 0] ${texScale}"`,
      `\t\t"vaxis" "[0 -1 0 0] ${texScale}"`,
      '\t\t"rotation" "0"',
      '\t\t"lightmapscale" "16"',
      '\t\t"smoothing_groups" "0"',
      "\t\tdispinfo",
      "\t\t{",
      '\t\t\t"power" "3"',
      `\t\t\t"startposition" "[${r2(x0)} ${r2(y0)} ${r2(zTop)}]"`,
      '\t\t\t"flags" "0"',
      '\t\t\t"elevation" "0"',
      '\t\t\t"subdiv" "0"',
    ];
    const rows = (key, fn, count) => {
      top.push(`\t\t\t${key}`, "\t\t\t{");
      for (let r = 0; r < count; r++) top.push(`\t\t\t\t"row${r}" "${fn(r)}"`);
      top.push("\t\t\t}");
    };
    rows("normals", () => Array.from({ length: N }, () => "0 0 1").join(" "), N);
    rows("distances", (r) =>
      Array.from({ length: N }, (_, c) => String(heights[r][c] || 0)).join(" "), N);
    rows("offsets", () => Array.from({ length: N }, () => "0 0 0").join(" "), N);
    rows("offset_normals", () => Array.from({ length: N }, () => "0 0 1").join(" "), N);
    rows("alphas", (r) =>
      Array.from({ length: N }, (_, c) => String(
        (alphas && alphas[r] && alphas[r][c] !== undefined) ? alphas[r][c] : 0
      )).join(" "), N);
    // 【R330 修 B5】triangle_tags 每行的值数必须是「格子数 ×2」= 2*(N-1)，
    // 不是「顶点数 ×2」= 2*N。power=3 时 N=9、格子 8×8，每行 16 个值、共 8 行。
    // 旧写法每行 18 个，vbsp 容错能编译，但 srctools 严格校验会拒绝解析
    // （ValueError: ... must have a length of 16, not 18），导致所有依赖 srctools
    // 的后处理（如 clean_white_canopy.py 白色顶板清理）静默失效。
    rows("triangle_tags", () => Array.from({ length: 2 * (N - 1) }, () => "9").join(" "), N - 1);
    top.push('\t\t\tallowed_verts', "\t\t\t{", '\t\t\t\t"10" "-1 -1 -1 -1 -1 -1 -1 -1 -1 -1"', "\t\t\t}");
    top.push("\t\t}", "\t}"); // 结束 side
    out.push(top.join("\n"));

    out.push("\t\teditor", "\t\t{", '\t\t\t"color" "0 180 0"', '\t\t\t"visgroupshown" "1"',
      '\t\t\t"visgroupautoshown" "1"', '\t\t\t"logicalpos" "[0 0]"', "\t\t}", "\t}");
    const text = out.join("\n");
    this._push(text);
    return true;
  }

  /**
   * 带笔刷的实体：多边形棱柱，6 面写法与 prism 一致；用于 func_breakable 玻璃等。
   */
  prismEntity(classname, kv, poly, z0, z1, mats = {}, outputs = null) {
    const top = mats.top || "TOOLS/TOOLSNODRAW";
    const sideM = mats.side || top;
    const bottom = mats.bottom || "TOOLS/TOOLSNODRAW";
    const lm = mats.lightmap;
    const faces = [];
    if (poly.length >= 3) faces.push(this.side([poly[0][0], poly[0][1], z1], [poly[1][0], poly[1][1], z1], [poly[2][0], poly[2][1], z1], top, 0, lm));
    if (poly.length >= 3) faces.push(this.side([poly[0][0], poly[0][1], z0], [poly[2][0], poly[2][1], z0], [poly[1][0], poly[1][1], z0], bottom, 0, lm));
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i], b = poly[(i + 1) % poly.length];
      if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6) continue;
      faces.push(this.side([a[0], a[1], z0], [b[0], b[1], z0], [a[0], a[1], z1], sideM, 0, lm));
    }
    const kept = faces.filter(Boolean);
    if (kept.length < 4) return null;
    const out = ["entity", "{", `\t"id" "${this.id()}"`, `\t"classname" "${classname}"`];
    for (const [k, v] of Object.entries(kv || {})) {
      if (v === undefined || v === null) continue;
      out.push(`\t"${k}" "${String(v).replace(/"/g, '\\"')}"`);
    }
    if (Array.isArray(outputs) && outputs.length) {
      out.push("\tconnections", "\t{");
      for (const o of outputs) {
        const [name, target, input, param = "", delay = "0", times = "-1"] = o;
        out.push(`\t\t"${name}" "${target},${input},${param},${delay},${times}"`);
      }
      out.push("\t}");
    }
    out.push("\tsolid", "\t{", `\t\t"id" "${this.id()}"`);
    out.push(kept.join("\n"));
    out.push("\t}", "}");
    this.entities.push(out.join("\n"));
    return out.join("\n");
  }
  entity(classname, kv = {}, outputs = null) {
    const id = this.id();
    const lines = ["entity", "{", `\t"id" "${id}"`, `\t"classname" "${classname}"`];
    for (const [k, v] of Object.entries(kv)) {
      if (v === undefined || v === null) continue;
      lines.push(`\t"${k}" "${String(v).replace(/"/g, '\\"')}"`);
    }
    if (Array.isArray(outputs) && outputs.length) {
      lines.push("\tconnections", "\t{");
      for (const o of outputs) {
        const [name, target, input, param = "", delay = "0", times = "-1"] = o;
        lines.push(`\t\t"${name}" "${target},${input},${param},${delay},${times}"`);
      }
      lines.push("\t}");
    }
    lines.push("}");
    this.entities.push(lines.join("\n"));
    return id;
  }

  toString() {
    const L = [];
    L.push("versioninfo");
    L.push("{");
    L.push('\t"editorversion" "400"');
    L.push('\t"editorbuild" "8860"');
    L.push('\t"mapversion" "1"');
    L.push('\t"formatversion" "100"');
    L.push('\t"prefab" "0"');
    L.push("}");
    L.push("visgroups");
    L.push("{");
    L.push("}");
    L.push("viewsettings");
    L.push("{");
    L.push('\t"bSnapToGrid" "1"');
    L.push('\t"bShowGrid" "1"');
    L.push('\t"bShowLogicalGrid" "0"');
    L.push('\t"nGridSpacing" "128"');
    L.push('\t"bShow3DGrid" "0"');
    L.push("}");
    L.push("world");
    L.push("{");
    L.push(`\t"id" "1"`);
    L.push('\t"classname" "worldspawn"');
    L.push(`\t"skyname" "${this.opts.skyname}"`);
    L.push('\t"maxpropscreenwidth" "-1"');
    L.push("\t// 由 coord2map 生成");
    for (const s of this.solids) L.push(s);
    L.push("}");
    for (const e of this.entities) L.push(e);
    L.push("cameras");
    L.push("{");
    L.push(`\t"activecamera" "${this.opts.activeCamera ?? "-1"}"`);
    L.push("}");
    L.push("cordon");
    L.push("{");
    L.push('\t"active" "0"');
    L.push("}");
    // 【R506 A1】出口统一重编号：所有 "id" "N" 行按出现顺序改成 1..N。
    // 这样即使上层把多份 VmfDoc 拼接、或注入脚本各从 1 发号，最终文件也一定全局唯一。
    return normalizeVmfIds(L.join("\n") + "\n");
  }
}

/**
 * 把 VMF 文本里所有 `"id" "N"` 行按出现顺序重编成 1..N。
 * 为什么安全：VMF 内实体互引用用 targetname/parent 字符串名，没有任何地方用数字 id 指代对象。
 * 为什么必须在出口做：vbsp 容忍重复 id，第三方编辑器（HammeRR/Hammer++）会拒收
 *   "duplicate object ID 1; world, groups, entities and brushes must have distinct IDs"。
 */
export function normalizeVmfIds(text) {
  // 【重要】保留原文件的换行风格：CRLF 与 LF 差 1 字节/行，几十万行的 VMF 会被整篇改写，
  // 破坏「字节级替换」的审计口径（R506 第一版就踩了这个坑：−87,311 B 全是 CR 被吃掉）。
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const lines = text.split(/\r\n|\n/);
  let next = 1;
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(/^(\s*)"id"\s+"(\d+)"\s*$/);
    if (!m) continue;
    lines[i] = `${m[1]}"id" "${next}"`;
    next++;
  }
  return lines.join(eol);
}







