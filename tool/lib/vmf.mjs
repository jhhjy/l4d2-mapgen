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
  // 贴图缩放（uvScale = 每个纹素覆盖的世界单位数，VMF uaxis 尾值原样直写）：
  //   0.25 = 1 纹素 0.25u → 512px 贴图铺 128u（2.4m，起源默认口径）；
  //   1024px 贴图铺 1024*uvScale 世界单位：0.25 → 256u(6.5m)，4.06 → 4157u(105m，整面糊成一片)。
  //   【R567 裁定】uvScale 调大 = 贴图像素被放大（更糊、重复更少）；要更细/更密必须调小。
  // 【修正 108】允许每个材质单独指定 uvScale，窗带类材质调小后纹理重复变密，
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
    // 【裁定11/12】引擎可加载前置自检账本：每把刷子写盘时就查平面唯一性与坐标边界，
    // 有重复平面或越界就在落盘前拒绝输出（不再等 vbsp 编译完才发现）。
    this.audit = { dupPlanes: 0, boundsOut: 0, solids: 0, faces: 0, maxCoord: 0, badIds: [] };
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
    // 【R567】自研材质「默认贴图缩放表」：{ "材质名": 世界单位/纹素 }（与 VMF uaxis 尾值同口径）。
    //   背景：R567 实拍复盘发现整套城市自研材质的缩放方向写反了（误当成 texel/unit），
    //   facade_concrete 给 4.06 → 1024 贴图铺 4157u≈105m，1.6m 的板被拉成 52m，板缝/孔列全被糊没。
    //   正解：VMF 的 uvScale = 1 个纹素占多少世界单位（越小越细），0.25 时 1024 贴图铺 256u≈6.5m。
    //   城市线在 coord2map.mjs 构造 VmfDoc 时传入本表，逐材质兜底；显式传 uvScale 的调用不受影响
    //   （调用方同样必须按「世界单位/纹素」给小值）。
    this.uvDefaultByMat = (opts.uvDefaultByMat && typeof opts.uvDefaultByMat === "object") ? opts.uvDefaultByMat : null;
  }

  id() { return String(this.nextId++); }

  /** 内部：把刷子放进 world 或当前的细节层（func_detail） */
  _push(text) {
    if (this.detailSolids || text.startsWith("\tsolid")) {   // 每把刷子入库即自检
      this._auditSolid(text);
      // 【R563 十三次】"开口刷子"闸门：island 有 13 把刷子的真实平面根本围不出有限体积，
      //   vbsp 会给它们补 6 张 ±99,999 的封口平面，于是 world 包围盒变成 ±99,999，
      //   引擎加载直接 "Host_EndGame: Map coordinate extents are too large!!"。
      //   这里在落盘前做一次几何封闭性检查：三平面求交、只保留落在所有平面内侧的点，
      //   若包围盒跨度 > 20,000u 或一个点都求不出，就判定"开口刷子"，直接丢弃并记账。
      if (!this._solidSane(text)) {
        this.audit.openSolids = (this.audit.openSolids || 0) + 1;
        const idm = /"id"\s+"(\d+)"/.exec(text);
        (this.audit.openIds || (this.audit.openIds = [])).push(idm ? idm[1] : "?");
        return;
      }
    }
    (this.detailSolids || this.solids).push(text);
  }

  /** 判断一把刷子的平面是否围出有限体积（见 _push 注释）。 */
  _solidSane(text) {
    const planes = [];
    const re = /\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)/g;
    let m;
    while ((m = re.exec(text))) {
      const p1 = [+m[1], +m[2], +m[3]], p2 = [+m[4], +m[5], +m[6]], p3 = [+m[7], +m[8], +m[9]];
      const u = [p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]];
      const v = [p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]];
      let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) continue;                    // 零面积面本来就不参与包围盒
      n = [n[0] / len, n[1] / len, n[2] / len];
      // 与 _auditSolid 一致：法线统一指向刷子内部（Hammer 三点顺序的约定）
      planes.push([n[0], n[1], n[2], n[0] * p1[0] + n[1] * p1[1] + n[2] * p1[2]]);
    }
    if (planes.length < 4) return false;
    // 【R563 十四次】近平行重合面：同一把刷子里两张法线几乎相同、距离只差不到 1u 的面，
    //   vbsp 合并平面后会出现 duplicate plane，笔刷退化成开口体，包围盒飞到大数。
    //   这类面在画面上不可见（间距 <1u），整把刷子丢弃最省事。
    for (let i = 0; i < planes.length; i++) {
      for (let j = i + 1; j < planes.length; j++) {
        const dot = planes[i][0] * planes[j][0] + planes[i][1] * planes[j][1] + planes[i][2] * planes[j][2];
        if (dot > 0.9999 && Math.abs(planes[i][3] - planes[j][3]) < 1.0) return false;
      }
    }
    let hi = 0;
    let found = 0;
    for (let a = 0; a < planes.length; a++) {
      for (let b = a + 1; b < planes.length; b++) {
        for (let c = b + 1; c < planes.length; c++) {
          const A = planes[a], B = planes[b], C = planes[c];
          const det =
            A[0] * (B[1] * C[2] - B[2] * C[1]) -
            A[1] * (B[0] * C[2] - B[2] * C[0]) +
            A[2] * (B[0] * C[1] - B[1] * C[0]);
          if (Math.abs(det) < 1e-7) continue;
          const dx =
            A[3] * (B[1] * C[2] - B[2] * C[1]) -
            A[1] * (B[3] * C[2] - B[2] * C[3]) +
            A[2] * (B[3] * C[1] - B[1] * C[3]);
          const dy =
            A[0] * (B[3] * C[2] - B[2] * C[3]) -
            A[3] * (B[0] * C[2] - B[2] * C[0]) +
            A[2] * (B[0] * C[3] - B[3] * C[0]);
          const dz =
            A[0] * (B[1] * C[3] - B[3] * C[1]) -
            A[1] * (B[0] * C[3] - B[3] * C[0]) +
            A[3] * (B[0] * C[1] - B[1] * C[0]);
          const x = dx / det, y = dy / det, z = dz / det;
          let inside = true;
          for (const q of planes) {
            if (q[0] * x + q[1] * y + q[2] * z - q[3] < -0.05) { inside = false; break; }
          }
          if (!inside) continue;
          found += 1;
          hi = Math.max(hi, Math.abs(x), Math.abs(y), Math.abs(z));
        }
      }
    }
    return found > 0 && hi <= 12000;
  }

  /**
   * 【裁定11/12】单把刷子的平面自检：
   *   ① 面数 = 6（坡顶/棱柱笔刷）且法线+平面距离去重后必须等于面数，否则记 dupPlanes 并留 id；
   *   ② 顶点坐标必须落在 ±32768u 内（引擎世界坐标上限），越界记 boundsOut。
   * 只要任一计数非 0，coord2map 落盘前会拒绝输出并报 brush id。
   */
  _auditSolid(text) {
    const a = this.audit;
    if (!a) return;
    a.solids += 1;
    const idm = /"id"\s+"(\d+)"/.exec(text);
    const id = idm ? idm[1] : "?";
    const nPlanes = text.length;
    void nPlanes;
    const pts = [...text.matchAll(/\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)/g)];
    a.faces += pts.length;
    const keys = new Map();
    let dup = 0;
    for (const m of pts) {
      const p1 = [+m[1], +m[2], +m[3]], p2 = [+m[4], +m[5], +m[6]], p3 = [+m[7], +m[8], +m[9]];
      for (const c of [p1, p2, p3]) {
        const mx = Math.max(Math.abs(c[0]), Math.abs(c[1]), Math.abs(c[2]));
        if (mx > a.maxCoord) a.maxCoord = mx;
      }
      // 法线 = cross(p2-p1, p3-p1)；球面方向符号归一到"首个非零分量为正"，平面距离 d = n·p1
      const u = [p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]];
      const v = [p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]];
      let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) continue;
      n = [n[0] / len, n[1] / len, n[2] / len];
      const first = Math.abs(n[0]) > 1e-6 ? 0 : Math.abs(n[1]) > 1e-6 ? 1 : 2;
      if (n[first] < 0) n = [-n[0], -n[1], -n[2]];
      const d = n[0] * p1[0] + n[1] * p1[1] + n[2] * p1[2];
      const key = [n[0].toFixed(3), n[1].toFixed(3), n[2].toFixed(3), (Math.round(d * 100) / 100).toFixed(2)].join("|");
      const prev = keys.get(key);
      if (prev) dup += 1;
      keys.set(key, (prev || 0) + 1);
    }
    if (dup > 0) {
      a.dupPlanes += dup;
      a.badIds.push({ id, dup, faces: pts.length });
    }
    for (const m of pts) {
      for (const v of [[+m[1], +m[2], +m[3]], [+m[4], +m[5], +m[6]], [+m[7], +m[8], +m[9]]]) {
        if (Math.abs(v[0]) > 32768 || Math.abs(v[1]) > 32768 || Math.abs(v[2]) > 32768) { a.boundsOut += 1; break; }
      }
    }
  }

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
    // 【R567】未显式给 uvScale 时，按材质名查「默认贴图密度表」兜底（查不到才落 0.25）
    let uvEff = uvScale;
    if (!(Number.isFinite(uvEff) && uvEff > 0) && this.uvDefaultByMat) {
      const d = this.uvDefaultByMat[material];
      if (Number.isFinite(d) && d > 0) uvEff = d;
    }
    const [ua, va] = axesFor(n, uvEff, uvSwap === true, uvShift || 0);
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

    // 【R563 八次裁定】细长/退化三角必须直接丢掉，不能落盘：
    //   island_c1 的刷 #22024（路肩楔形）把 vbsp 崩在 FixTjuncs：
    //   "HashVec: Vector 65536.00 20340.95 766.00 outside valid range" ——
    //   三角三个点里有两个只差 1u（766 / 767）、第三点在 877，形成近退化平面，
    //   三张几乎平行的平面求交时交点飞到 65536。这里用 3D 面积做闸门：
    //   < 24 u²（约 7u×7u/2 的三角）没有任何可见贡献，直接不生成。
    if (pts.length === 3) {
      const ux = pts[1].x - pts[0].x, uy = pts[1].y - pts[0].y, uz = pts[1].z - pts[0].z;
      const vx = pts[2].x - pts[0].x, vy = pts[2].y - pts[0].y, vz = pts[2].z - pts[0].z;
      const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
      if (Math.hypot(cx, cy, cz) * 0.5 < 24) return null;
    }
    // 【R563 八次裁定·续】四边形同样要防"两个角几乎重合"：路肩楔形落在地形上时，
    //   外沿两点可能只差 1u，共面判据（<1u 算共面）会把它当四坡板写成 6 面，
    //   那两张几乎重合的侧面照样把 vbsp 的平面求交顶飞。这里先按 8u 去重相邻点。
    if (pts.length > 3) {
      const ded = [pts[0]];
      for (let i = 1; i < pts.length; i += 1) {
        const q = ded[ded.length - 1], pp = pts[i];
        if (Math.hypot(pp.x - q.x, pp.y - q.y, pp.z - q.z) >= 8) ded.push(pp);
      }
      const q0 = ded[0], qn = ded[ded.length - 1];
      if (ded.length > 1 && Math.hypot(qn.x - q0.x, qn.y - q0.y, qn.z - q0.z) < 8) ded.pop();
      if (ded.length < 3) return null;
      pts = ded;
    }
    // 【R563 十六次】共线点会造出"两张同法线侧面"，vbsp 合并后整把刷子退化（包围盒飞到 65,536）。
    //   相邻边夹角 < 0.4° 的中间点直接删掉；删到不足 3 点就整把丢弃。
    if (pts.length > 3) {
      let guard = 0;
      let changed = true;
      while (changed && guard++ < 8) {
        changed = false;
        for (let i = 0; i < pts.length && pts.length > 3; i += 1) {
          const a = pts[(i - 1 + pts.length) % pts.length], b = pts[i], c = pts[(i + 1) % pts.length];
          const e1 = [b.x - a.x, b.y - a.y, b.z - a.z];
          const e2 = [c.x - b.x, c.y - b.y, c.z - b.z];
          const l1 = Math.hypot(e1[0], e1[1], e1[2]), l2 = Math.hypot(e2[0], e2[1], e2[2]);
          if (l1 < 1e-6 || l2 < 1e-6) { pts.splice(i, 1); changed = true; break; }
          const cr = Math.hypot(
            e1[1] * e2[2] - e1[2] * e2[1],
            e1[2] * e2[0] - e1[0] * e2[2],
            e1[0] * e2[1] - e1[1] * e2[0]
          );
          if (cr / (l1 * l2) < 0.007) { pts.splice(i, 1); changed = true; break; }
        }
      }
      if (pts.length < 3) return null;
    }

    const out = ["\tsolid", "\t{", `\t\t"id" "${this.id()}"`];
    const faces = [];

    // 【裁定11 定案 2026-12-14】多边形顶面必须判共面，绝不能再把平面四边形拆成两个三角形：
    //   三角形 [0,1,2] 与 [0,2,3] 同一平面 -> vbsp 报 duplicate plane（_d3_large 实测 59 把坡顶刷 ×2 对）；
    //   底面被三角化后两个三角形也都落在 z=baseZ 同平面 -> 再贡献一对重复面；
    //   笔刷平面退化后包围盒解出无穷值 -> 引擎 "Map coordinate extents are too large!!"。
    // 规则：共面多边形 = 1 顶面 + 1 底面 + N 侧（四坡板正好 6 个互不相同平面）；
    //       不共面多边形（地形四角贴地）= 拆成两个独立三棱柱，各 5 面，不允许同笔刷内出现相同平面。
    const _coplanar = (() => {
      if (pts.length === 3) return true;
      const p0 = pts[0], p1 = pts[1], p2 = pts[2];
      const u = [p1.x - p0.x, p1.y - p0.y, p1.z - p0.z];
      const v = [p2.x - p0.x, p2.y - p0.y, p2.z - p0.z];
      const n = cross(u, v);
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) return false;
      for (let i = 3; i < pts.length; i += 1) {
        const w = [pts[i].x - p0.x, pts[i].y - p0.y, pts[i].z - p0.z];
        const dist = Math.abs(n[0] * w[0] + n[1] * w[1] + n[2] * w[2]) / len;
        if (dist >= 0.02) return false;     // R563 九次：阈值收到 0.02u，斜地四坡板只要有一点点挠曲就拆成两个三棱柱
      }
      return true;
    })();

    if (pts.length > 3 && !_coplanar) {
      // 不共面：按扇形拆成两个三棱柱，每个都是独立笔刷（各自平面唯一）
      const r1 = this.wedge([pts[0], pts[1], pts[2]], baseZ, mats, smooth);
      const r2 = this.wedge([pts[0], pts[2], pts[3]], baseZ, mats, 0);
      return r1 || r2;
    }

    // 【裁定11 定案 2026-12-14】所有面统一走"朝内法线"判定：
    //   side() 的几何法线 = cross(p2-p1, p3-p1)；这里用顶点质心当内部参考点，
    //   法线若背离质心就交换 p2/p3 翻转。斜坡笔刷的某些侧面在旧写法下会朝外
    //   （实测 solid 5650 的 x=-2849.67 面朝 +x、屋檐面朝 -y），vbsp 就报
    //   "bounds out of range" + 引擎 "Map coordinate extents are too large!!"。
    const cx = pts.reduce((t, q) => t + q.x, 0) / pts.length;
    const cy = pts.reduce((t, q) => t + q.y, 0) / pts.length;
    const cz = (pts.reduce((t, q) => t + q.z, 0) / pts.length + baseZ) / 2;   // 顶面与底面的中间高度
    const faceAt = (p1, p2, p3, m, sm) => {
      const n = cross(sub(p2, p1), sub(p3, p1));
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) return null;                    // 三点共线，换点由调用方负责
      const toIn = [cx - p1[0], cy - p1[1], cz - p1[2]];
      const dot = n[0] * toIn[0] + n[1] * toIn[1] + n[2] * toIn[2];
      // 用已验收的 box() 笔刷标定过：side() 写出顺序是 (p1,p3,p2)，按该顺序算出的法线是
      // **朝外**的（box 笔刷 60/60 全成立）。所以这里 dot<0（法线背离质心=朝外）才是正确写法，
      // dot>0 说明这把刷子整个内外翻转了 -> 交换二三参数翻转回来。
      return dot <= 0
        ? this.side(p1, p2, p3, m, sm, lm, uv)
        : this.side(p1, p3, p2, m, sm, lm, uv);
    };

    // 顶面：只写一次（共面四边形的坡板不再拆三角形）
    faces.push(faceAt([pts[0].x, pts[0].y, pts[0].z], [pts[1].x, pts[1].y, pts[1].z], [pts[2].x, pts[2].y, pts[2].z], top, smooth));

    // 底面：只写一次（裁定11：底面禁止写两遍）
    const bp = pts.map((q) => [q.x, q.y, baseZ]);
    faces.push(faceAt(bp[0], bp[2], bp[1], bottom));

    // 侧面：每条边一个面；退化的候选点依次替换，保证每个封闭面都能写出
    for (let i = 0; i < pts.length; i += 1) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      if (Math.hypot(b.x - a.x, b.y - a.y) < 1e-6) continue;      // 完全竖直的棱，侧面无面积
      const A = [a.x, a.y, a.z], B = [b.x, b.y, baseZ], BT = [b.x, b.y, b.z];
      const AB = [a.x, a.y, baseZ];
      // 依次尝试：正常三点 -> 换第三个点(a_base) -> 屋檐边(同竖直平面内抬 1u) -> 反向屋檐
      let f = faceAt(A, B, BT, sideM, 0);
      if (!f) f = faceAt(A, B, AB, sideM, 0);
      if (!f) f = faceAt(A, B, [a.x, a.y, baseZ + 1], sideM, 0);
      if (!f) f = faceAt(BT, A, [b.x, b.y, baseZ + 1], sideM, 0);
      faces.push(f);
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

    // 【R563 八次裁定】细长/退化三角必须直接丢掉，不能落盘：
    //   island_c1 的刷 #22024（路肩楔形）把 vbsp 崩在 FixTjuncs：
    //   "HashVec: Vector 65536.00 20340.95 766.00 outside valid range" ——
    //   三角三个点里有两个只差 1u（766 / 767）、第三点在 877，形成近退化平面，
    //   三张几乎平行的平面求交时交点飞到 65536。这里用 3D 面积做闸门：
    //   < 24 u²（约 7u×7u/2 的三角）没有任何可见贡献，直接不生成。
    if (pts.length === 3) {
      const ux = pts[1].x - pts[0].x, uy = pts[1].y - pts[0].y, uz = pts[1].z - pts[0].z;
      const vx = pts[2].x - pts[0].x, vy = pts[2].y - pts[0].y, vz = pts[2].z - pts[0].z;
      const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
      if (Math.hypot(cx, cy, cz) * 0.5 < 24) return null;
    }
    // 【R563 八次裁定·续】四边形同样要防"两个角几乎重合"：路肩楔形落在地形上时，
    //   外沿两点可能只差 1u，共面判据（<1u 算共面）会把它当四坡板写成 6 面，
    //   那两张几乎重合的侧面照样把 vbsp 的平面求交顶飞。这里先按 8u 去重相邻点。
    if (pts.length > 3) {
      const ded = [pts[0]];
      for (let i = 1; i < pts.length; i += 1) {
        const q = ded[ded.length - 1], pp = pts[i];
        if (Math.hypot(pp.x - q.x, pp.y - q.y, pp.z - q.z) >= 8) ded.push(pp);
      }
      const q0 = ded[0], qn = ded[ded.length - 1];
      if (ded.length > 1 && Math.hypot(qn.x - q0.x, qn.y - q0.y, qn.z - q0.z) < 8) ded.pop();
      if (ded.length < 3) return null;
      pts = ded;
    }
    // 【R563 十六次】共线点会造出"两张同法线侧面"，vbsp 合并后整把刷子退化（包围盒飞到 65,536）。
    //   相邻边夹角 < 0.4° 的中间点直接删掉；删到不足 3 点就整把丢弃。
    if (pts.length > 3) {
      let guard = 0;
      let changed = true;
      while (changed && guard++ < 8) {
        changed = false;
        for (let i = 0; i < pts.length && pts.length > 3; i += 1) {
          const a = pts[(i - 1 + pts.length) % pts.length], b = pts[i], c = pts[(i + 1) % pts.length];
          const e1 = [b.x - a.x, b.y - a.y, b.z - a.z];
          const e2 = [c.x - b.x, c.y - b.y, c.z - b.z];
          const l1 = Math.hypot(e1[0], e1[1], e1[2]), l2 = Math.hypot(e2[0], e2[1], e2[2]);
          if (l1 < 1e-6 || l2 < 1e-6) { pts.splice(i, 1); changed = true; break; }
          const cr = Math.hypot(
            e1[1] * e2[2] - e1[2] * e2[1],
            e1[2] * e2[0] - e1[0] * e2[2],
            e1[0] * e2[1] - e1[1] * e2[0]
          );
          if (cr / (l1 * l2) < 0.007) { pts.splice(i, 1); changed = true; break; }
        }
      }
      if (pts.length < 3) return null;
    }

    const out = ["\tsolid", "\t{", `\t\t"id" "${this.id()}"`];
    const faces = [];

    // 【裁定11 定案 2026-12-14】多边形顶面必须判共面，绝不能再把平面四边形拆成两个三角形：
    //   三角形 [0,1,2] 与 [0,2,3] 同一平面 -> vbsp 报 duplicate plane（_d3_large 实测 59 把坡顶刷 ×2 对）；
    //   底面被三角化后两个三角形也都落在 z=baseZ 同平面 -> 再贡献一对重复面；
    //   笔刷平面退化后包围盒解出无穷值 -> 引擎 "Map coordinate extents are too large!!"。
    // 规则：共面多边形 = 1 顶面 + 1 底面 + N 侧（四坡板正好 6 个互不相同平面）；
    //       不共面多边形（地形四角贴地）= 拆成两个独立三棱柱，各 5 面，不允许同笔刷内出现相同平面。
    const _coplanar = (() => {
      if (pts.length === 3) return true;
      const p0 = pts[0], p1 = pts[1], p2 = pts[2];
      const u = [p1.x - p0.x, p1.y - p0.y, p1.z - p0.z];
      const v = [p2.x - p0.x, p2.y - p0.y, p2.z - p0.z];
      const n = cross(u, v);
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) return false;
      for (let i = 3; i < pts.length; i += 1) {
        const w = [pts[i].x - p0.x, pts[i].y - p0.y, pts[i].z - p0.z];
        const dist = Math.abs(n[0] * w[0] + n[1] * w[1] + n[2] * w[2]) / len;
        if (dist >= 0.02) return false;     // R563 九次：阈值收到 0.02u，斜地四坡板只要有一点点挠曲就拆成两个三棱柱
      }
      return true;
    })();

    if (pts.length > 3 && !_coplanar) {
      // 不共面：按扇形拆成两个三棱柱，每个都是独立笔刷（各自平面唯一）
      const r1 = this.wedge([pts[0], pts[1], pts[2]], baseZ, mats, smooth);
      const r2 = this.wedge([pts[0], pts[2], pts[3]], baseZ, mats, 0);
      return r1 || r2;
    }

    // 顶面：只写一次（法线朝上；side 内部按 (p1,p3,p2) 写出，故这里给逆时针三点）
    faces.push(this.side([pts[0].x, pts[0].y, pts[0].z], [pts[1].x, pts[1].y, pts[1].z], [pts[2].x, pts[2].y, pts[2].z], top, smooth, lm, uv));

    // 底面：只写一次（裁定11：底面禁止写两遍）
    const bp = pts.map((p) => [p.x, p.y, baseZ]);
    faces.push(this.side(bp[0], bp[2], bp[1], bottom));

    // 侧面：每条边一个面，法线朝外（已验证的绕序：a_top, b_base, b_top）
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      if (Math.hypot(b.x - a.x, b.y - a.y) < 1e-6) continue;
      // 【裁定11 补充 2026-12-14】坡板屋檐边（顶面角点本身就落在 baseZ 上）会让
      // (a_top, b_base, b_top) 里后两点重合 -> side 判退化返回 null -> 该侧面整个丢失 ->
      // 笔刷只剩 4 个平面、向 -y 方向不封闭 -> vbsp "bounds out of range"（实测 25 把）。
      // 补齐策略：退化时换一组同平面但不共线的点；这个侧面是笔刷的封闭边界，必须写出。
      // 注意：换点时只能换"第三个点"，p2 必须留在原位，否则平面法线朝向翻转 -> 笔刷内外翻转。
      let f = this.side([a.x, a.y, a.z], [b.x, b.y, baseZ], [b.x, b.y, b.z], sideM, 0, lm, uv);
      if (!f) f = this.side([a.x, a.y, a.z], [b.x, b.y, baseZ], [a.x, a.y, baseZ], sideM, 0, lm, uv); // a_top, b_base, a_base（同平面、不共线）
      // 屋檐边（a、b 都在 baseZ、厚度为 0）：上面那条也拿不到第三个不共线点，
      // 这个面是笔刷在 -y 侧的封闭边界，必须显式写出：在同一个竖直平面内取一个 z 偏移点。
      if (!f) f = this.side([a.x, a.y, a.z], [b.x, b.y, baseZ], [a.x, a.y, baseZ + 1], sideM, 0, lm, uv);
      if (!f) f = this.side([b.x, b.y, b.z], [a.x, a.y, baseZ], [b.x, b.y, baseZ + 1], sideM, 0, lm, uv);
      faces.push(f);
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
  // 【R645】按行保留各自原有的换行符：迷宫/桥 c3 的 Convert-FinaleExitToGameEnd 会插入
  // 6 行 LF 块，与既有 CRLF 主体混排；旧实现统一按主导换行重写，导致生成件比正式终版多 6 B。
  // 用捕获组切分：偶数位是行文本、奇数位是原换行，仅替换 "id" 行，其余内容与混合换行原样保留。
  const parts = text.split(/(\r\n|\n)/);
  let next = 1;
  for (let i = 0; i < parts.length; i += 2) {
    const m = parts[i].match(/^(\s*)"id"\s+"(\d+)"\s*$/);
    if (!m) continue;
    parts[i] = `${m[1]}"id" "${next}"`;
    next++;
  }
  return parts.join('');
}







