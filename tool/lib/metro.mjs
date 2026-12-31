// =============================================================================
// tool/lib/metro.mjs —— R603 metro 地铁地下网络独立构建模块（M23 拆分自 coord2map.mjs）
// 输入 ctx：{ doc, opt, stats, routePts, gx0, gx1, gy0, gy1, UNITS_PER_METER, r2, rng, log, propEntity, isPhysicsOnly, ensureCCW }
// 职责：地下整层/四站厅及三层枢纽/隧道侧壁与拱肋/地面竖井/照明声景；所有几何写入 doc，统计写 stats。
// 说明：R603-M23 拆分要求“零行为变化”：W0–W3 逻辑原样迁入，随后 W4/W5 才在此模块内演进。
// =============================================================================
// —— R603-Q4 参数化本地 PRNG：只服务枢纽装饰/种子差异，不污染既有全局 rng 序列 ——
function metroHashSeed(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
}
function metroMulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// 三种枢纽主题：0 换乘大厅（蓝线/冷白）、1 中庭挑空（橙线/暖白）、2 展厅商业（黄线/青白）
const METRO_HUB_THEMES = [
  { key: "transfer", accent: "coord2map/metro_line_a", light: "210 232 255", nameCn: "换乘大厅" },
  // 【R603-Q4 曝光终修】原暖白 255 228 190 的 R=255 使白瓷砖必达饱和（c2 Q5_f p_any250 27.3%）；压到 240 212 178，
  //   仍为暖白（色比同 255:228:190），峰值低于 250 阈值后过曝面积大幅下降；c1/c3 冷白青白本来 max<250 不动
  { key: "atrium", accent: "coord2map/metro_line_b", light: "240 212 178", nameCn: "中庭挑空" },
  { key: "gallery", accent: "coord2map/metro_tactile_yellow", light: "200 240 225", nameCn: "展厅商业" },
];
const METRO_AUTO_SCALE = [1.00, 1.04, 1.08];

// =============================================================================
// R620 地下壳非矩形足迹工具
//   · metroUnionRects：把任意轴对齐矩形并集压成互不重叠的矩形块（坐标压缩 + 行/列合并）
//   · metroPerimeterWallBoxes：沿并集外边界生成 64u 厚内封边墙（含凸角方块补洞）
// 只处理 2D 平面 (x0,y0,x1,y1)，z 区间由调用方统一传入，便于底/顶/填实共用同一份足迹。
// =============================================================================
function metroUnionRects(rects) {
  const xs = [...new Set(rects.flatMap((r) => [r[0], r[2]]))].sort((a, b) => a - b);
  const ys = [...new Set(rects.flatMap((r) => [r[1], r[3]]))].sort((a, b) => a - b);
  const nx = xs.length - 1, ny = ys.length - 1;
  if (nx <= 0 || ny <= 0) return [];
  // 逐格判断是否落在任一原始矩形内（用格心测试，避免边界归属歧义）
  const inside = (i, j) => {
    const cx = (xs[i] + xs[i + 1]) / 2, cy = (ys[j] + ys[j + 1]) / 2;
    return rects.some((r) => cx > r[0] && cx < r[2] && cy > r[1] && cy < r[3]);
  };
  // 先按行并成长条，再把上下相邻且 x 区间完全相同的长条并成整块矩形
  const merged = [];
  const lastBySpan = new Map();
  for (let j = 0; j < ny; j++) {
    let i = 0;
    while (i < nx) {
      if (!inside(i, j)) { i++; continue; }
      let k = i;
      while (k < nx && inside(k, j)) k++;
      const key = `${xs[i]}|${xs[k]}`;
      const prev = lastBySpan.get(key);
      if (prev && Math.abs(prev[3] - ys[j]) < 1e-6) {
        prev[3] = ys[j + 1];                 // 与上一行同 x 段相接：向上长高，不新增块
      } else {
        const rect = [xs[i], ys[j], xs[k], ys[j + 1]];
        merged.push(rect);
        lastBySpan.set(key, rect);
      }
      i = k;
    }
  }
  return merged;
}

// 并集外边界封边墙：返回 2D 矩形列表（已含 64u 向外厚度），调用方负责加 z 区间与材质。
function metroPerimeterWallBoxes(rects, t = 64) {
  if (!rects.length) return [];
  const xs = [...new Set(rects.flatMap((r) => [r[0], r[2]]))].sort((a, b) => a - b);
  const ys = [...new Set(rects.flatMap((r) => [r[1], r[3]]))].sort((a, b) => a - b);
  const nx = xs.length - 1, ny = ys.length - 1;
  const ins = Array.from({ length: nx }, (_, i) =>
    Array.from({ length: ny }, (_, j) => {
      const cx = (xs[i] + xs[i + 1]) / 2, cy = (ys[j] + ys[j + 1]) / 2;
      return rects.some((r) => cx > r[0] && cx < r[2] && cy > r[1] && cy < r[3]);
    }));
  const isIn = (i, j) => i >= 0 && j >= 0 && i < nx && j < ny && ins[i][j];
  // 收集边界单元边：key 为「同一坐标 + 同一朝外方向」，稍后合并共线连续段
  const vEdges = [], hEdges = [];
  for (let i = 0; i < nx; i++) {
    for (let j = 0; j < ny; j++) {
      if (!ins[i][j]) continue;
      if (!isIn(i - 1, j)) vEdges.push({ x: xs[i], a: ys[j], b: ys[j + 1], dir: -1 });
      if (!isIn(i + 1, j)) vEdges.push({ x: xs[i + 1], a: ys[j], b: ys[j + 1], dir: 1 });
      if (!isIn(i, j - 1)) hEdges.push({ y: ys[j], a: xs[i], b: xs[i + 1], dir: -1 });
      if (!isIn(i, j + 1)) hEdges.push({ y: ys[j + 1], a: xs[i], b: xs[i + 1], dir: 1 });
    }
  }
  // 共线合并：同线同方向且首尾相接的段并成一条，减少笔刷数量
  const mergeSegs = (arr, lineKey, posKey) => {
    arr.sort((p, q) => p[lineKey] - q[lineKey] || p.dir - q.dir || p.a - q.a);
    const out = [];
    for (const s of arr) {
      const prev = out[out.length - 1];
      if (prev && prev[lineKey] === s[lineKey] && prev.dir === s.dir && Math.abs(prev.b - s.a) < 1e-6) {
        prev.b = s.b;
      } else {
        out.push({ ...s });
      }
    }
    return out;
  };
  const boxes = [];
  for (const s of mergeSegs(vEdges, "x", "a")) {
    const x0 = s.dir < 0 ? s.x - t : s.x, x1 = s.dir < 0 ? s.x : s.x + t;
    boxes.push([x0, s.a, x1, s.b]);
  }
  for (const s of mergeSegs(hEdges, "y", "a")) {
    const y0 = s.dir < 0 ? s.y - t : s.y, y1 = s.dir < 0 ? s.y : s.y + t;
    boxes.push([s.a, y0, s.b, y1]);
  }
  // 凸角补洞：四个相邻格里只有 1 格在并集内时，两条边墙会漏掉角上 t×t 方块，逐角补齐
  for (let i = 0; i <= nx; i++) {
    for (let j = 0; j <= ny; j++) {
      const cells = [[i - 1, j - 1], [i, j - 1], [i - 1, j], [i, j]].filter(([ci, cj]) => isIn(ci, cj));
      if (cells.length !== 1) continue;              // 直线边/凹角/整片内角都不补
      const [ci, cj] = cells[0];
      const vx = xs[i], vy = ys[j];
      const px0 = Math.abs(vx - xs[ci]) < 1e-6 ? vx - t : vx;
      const py0 = Math.abs(vy - ys[cj]) < 1e-6 ? vy - t : vy;
      boxes.push([px0, py0, px0 + t, py0 + t]);
    }
  }
  return boxes;
}

export function buildMetroNetwork(ctx) {
  // 展开外部上下文（与拆分前 coord2map.mjs 的闭包变量一一对应）
  const { doc, opt, stats, routePts, gx0, gx1, gy0, gy1, UNITS_PER_METER, r2, rng, log, propEntity, isPhysicsOnly, ensureCCW } = ctx;
      const zF = -768, zC = -192;                                  // 轨床面 / 隧道顶
      // 【R603-Q4-M30】三图差异化参数：
      //   variant 默认按主种子相对 2011 取模（c1/c2/c3=2011/2012/2013 → 0/1/2），决定枢纽主题与站体倍率；
      //   stationScale 默认按 variant 查表（1.00/1.04/1.08），显式传入则覆盖；metroSeed 决定装饰随机流。
      const _seedBase = Number.isFinite(opt.seed) ? opt.seed : 2011;
      const _variant = (Number.isInteger(opt.metroVariant) && opt.metroVariant >= 0)
        ? opt.metroVariant
        : ((((_seedBase - 2011) % 3) + 3) % 3);
      // 【R603-Q5-M29】--metro-light-profile：默认 standard 原样沿用主题色；warm/cool 只轻微偏移枢纽主题光色，
      //   不改普通站厅硬编码灯光，避免无参生成与 Q4 基线出现任何差异。
      const _lightProfile = String(opt.metroLightProfile || "standard").toLowerCase();
      if (!["standard", "warm", "cool"].includes(_lightProfile)) {
        throw new Error(`未知 --metro-light-profile=${_lightProfile}（只支持 standard / warm / cool）`);
      }
      const _themeBase = METRO_HUB_THEMES[_variant];
      const _theme = { ..._themeBase };
      if (_lightProfile !== "standard") {
        // 主题光色为 "R G B" 字符串：warm 抬红压蓝，cool 抬蓝压红，均在 0..255 内夹紧
        const _rgb0 = _themeBase.light.split(/\s+/).map(Number);
        const _t = _lightProfile === "warm" ? [1.02, 1.00, 0.95] : [0.96, 1.00, 1.03];
        _theme.light = _rgb0.map((v, i) => Math.max(0, Math.min(255, Math.round(v * _t[i])))).join(" ");
      }
      const _stationScale = (opt.metroStationScale && opt.metroStationScale > 0)
        ? opt.metroStationScale
        : METRO_AUTO_SCALE[_variant];
      const _metroSeedUsed = (opt.metroSeed && opt.metroSeed > 0) ? opt.metroSeed : ((_seedBase * 2654435761) >>> 0);
      const _metroRng = metroMulberry32((_metroSeedUsed ^ metroHashSeed(`metro|${_variant}`)) >>> 0);
      const _hubIdx = 2;                                           // 主代理裁定：三层枢纽固定在第三站（routePts[2]），避开 P1 出生安全屋与 P3 终局安全屋/功能房
      stats.metroVariant = _variant;
      stats.metroTheme = _theme.key;
      stats.metroLightProfile = _lightProfile;
      stats.metroStationScale = _stationScale;
      stats.metroSeedUsed = _metroSeedUsed;
      stats.metroHubIdx = _hubIdx;
      // 【11-20 修正 54】TW 原来取 routeWidth(30 m) 的一半 = 591，
      // 于是"隧道"宽 1182（30 m）、"轨道带"宽 1182，列车（116 宽）孤零零停在中间，
      // 离月台 242（6 m）—— 看着像大厅里放了截集装箱，而不是停在站台的列车。
      // 真地铁隧道 8 m 左右、车厢 3 m、月台间隙 1 m：这里把 TW 收到 120（≈3 m 半宽），
      // 隧道总宽 320（8 m），月台边缘落在 ±160，列车半宽 58 → 间隙 44（1.1 m）。
      const TW = opt.metroTunnelHalfW ?? 120;                                            // 隧道半宽 / 轨道带半宽
      const HW = (opt.metroHallHalfW ?? 20) * UNITS_PER_METER * opt.scale * _stationScale; // 站厅半宽（米×倍率）
      const HD = (opt.metroHallHalfD ?? 14) * UNITS_PER_METER * opt.scale * _stationScale; // 站厅半深（米×倍率）
      const _PH = opt.metroPlatformRise ?? 44;                                           // 月台抬高（u）
      const _ceilH = opt.metroCeilingZ ?? 300;                                           // 普通站厅吊顶相对 zF 高度（u）
      const _ceilZ = zF + _ceilH;                                                        // 普通站厅吊顶世界 z（默认 -468）
      const mF = { top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "concrete/concrete_floor_01" };
      const mN = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" };
      const mMet = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
      // 【R603-W1】主代理裁定 R-1 / R-4 的共享尺度：
      //   PF = 月台边缘距轨道中心 60u（原 TW+40=160u，4 m 的假月台边）；PH 在站厅循环内为 44u（原 96u≈2.44 m）。
      //   R-3 隧道净高 TZ = zF + 340（原 zC=zF+576，14.6 m 高隧道像地下停车场）。
      const PF = 60;
      const TZ = zF + 340;
      // 【R603-W1-M16】出口指示牌重用官方 models/props_urban/exit_sign001.mdl（hull 26×17u，薄面法线朝 ±X）。
      //   yaw 约定：0 朝 +X，90 朝 +Y，180 朝 −X，270 朝 −Y。solid 0 不参与碰撞/NAV，仅作标识。
      const _exitModel = "models/props_urban/exit_sign001.mdl";
      const _placeExitSign = (ex, ey, ez, yaw, tag) => {
        doc.entity("prop_dynamic", {
          model: _exitModel,
          origin: `${r2(ex)} ${r2(ey)} ${r2(ez)}`,
          angles: `0 ${yaw} 0`, solid: "0", skin: "0", modelscale: "1", disableshadows: "1",
          targetname: tag || "metro_exit_sign",
        });
        stats.metroExitSigns = (stats.metroExitSigns || 0) + 1;
      };

      // 【R606】安全屋占位禁区：与 coord2map.mjs 的起点/终点安全屋算法保持一致（半宽 200），
      //   用于阻止地铁列车、月台长椅与 random 站厅杂物落进安全屋。旧版 key36 只拍枢纽站，
      //   导致 P1/P3 安全屋里的列车穿墙、门洞长椅和杂物一直未被发现。
      const _shelterRects = [];
      {
        const _vcx = (gx0 + gx1) / 2, _vcy = (gy0 + gy1) / 2;
        let _spawnIdx = 0, _spawnBest = Infinity;
        for (let i = 0; i < routePts.length; i++) {
          const _d = Math.hypot(routePts[i][0] - _vcx, routePts[i][1] - _vcy);
          if (_d < _spawnBest) { _spawnBest = _d; _spawnIdx = i; }
        }
        const _sp = routePts[_spawnIdx], _sn = routePts[1] || _sp;
        const _sdx = _sn[0] - _sp[0], _sdy = _sn[1] - _sp[1];
        const _sL = Math.hypot(_sdx, _sdy) || 1;
        const _sr = [_sp[0] - (_sdx / _sL) * 320, _sp[1] - (_sdy / _sL) * 320];
        const _ep = routePts[routePts.length - 1], _pp = routePts[routePts.length - 2] || _ep;
        const _edx = _ep[0] - _pp[0], _edy = _ep[1] - _pp[1];
        const _eL = Math.hypot(_edx, _edy) || 1;
        const _er = [_ep[0] + (_edx / _eL) * 320, _ep[1] + (_edy / _eL) * 320];
        for (const [_name, _rc] of [["start", _sr], ["end", _er]]) {
          // 外框 ±200 供列车/长椅等大件净空；内净空 ±182 = 200 − 墙厚16 − 2（与 coord2map.mjs carveRoomInterior 完全一致），
          // R607 用来判断墙挂站名灯箱是否哪怕擦进房间内净空，避免切割后残留 2u 蓝条在安全屋顶缘入镜。
          _shelterRects.push({ name: _name, x0: _rc[0] - 200, y0: _rc[1] - 200, x1: _rc[0] + 200, y1: _rc[1] + 200,
            ix0: _rc[0] - 182, iy0: _rc[1] - 182, ix1: _rc[0] + 182, iy1: _rc[1] + 182 });
        }
        stats.metroShelterRooms = _shelterRects.length;
      }
      // 1) 地下壳足迹先由 _metroArrivalX 决定；底板/顶板/填实/封边墙统一在下方按并集生成
      //   【R620】原 R563 的整块 3:2/方形底板、顶板、填实地块与四周边墙已删除：
      //   地下层只有「四站厅 + 三段 L 形隧道 + 竖井」真正被玩家使用，整片开放层四角都是死空腔。
      //   下面改由 metroUnionRects / metroPerimeterWallBoxes 沿实际足迹铺设，材料仍按块轮换
      //   （保留 R563 材质去瘤结论：底面 nodraw、顶面 nodraw、可见面 blend_concrete_01）。
      // 到站隧道入口 X 坐标：每段 L 形隧道竖段落在下一站南墙，
      const _metroArrivalX = (idx) => {
        const px = routePts[idx][0];
        if (idx <= 0) return px;
        if (idx === 1) return px + 400;
        if (idx === routePts.length - 1) return px - 400;
        return px;
      };

      // 1) 地下壳非矩形足迹：站厅外皮（HW+40 / HD+40） + 每段隧道的横/竖走廊带（TW+40 含侧墙）
      //    【R620】四角空腔不再铺底/封顶/填实/砌墙；并集外的世界只剩外圈 nodraw 防漏密封盒。
      const _shellWallT = 40;                              // 站厅外墙厚（与站厅四周墙段一致）
      const _shellOut = TW + _shellWallT;                  // 隧道侧墙外皮半宽 = 120+40 = 160
      const _shellParts = [];
      for (const [hx2, hy2] of routePts) {
        _shellParts.push([hx2 - HW - _shellWallT, hy2 - HD - _shellWallT, hx2 + HW + _shellWallT, hy2 + HD + _shellWallT]);
      }
      // 供通用物资/感染点/贴花改道的实际地下步行折线：站心 → 横段转弯 → 竖段 → 下一站心
      const _shellPath = [[routePts[0][0], routePts[0][1]]];
      for (let i = 0; i + 1 < routePts.length; i++) {
        const ax = routePts[i][0], ay = routePts[i][1];
        const bx = _metroArrivalX(i + 1), by = routePts[i + 1][1];
        _shellParts.push([Math.min(ax, bx) - _shellOut, ay - _shellOut, Math.max(ax, bx) + _shellOut, ay + _shellOut]);
        _shellParts.push([bx - _shellOut, Math.min(ay - TW, by), bx + _shellOut, Math.max(ay + TW, by)]);
        for (const p of [[bx, ay], [bx, by], [routePts[i + 1][0], by]]) {
          const last = _shellPath[_shellPath.length - 1];
          if (!last || Math.hypot(p[0] - last[0], p[1] - last[1]) > 1) _shellPath.push(p);
        }
      }
      // 压成互不重叠矩形块（底/顶/填实各铺一份，避免相邻笔刷重叠产生 Z-fighting）
      const _shellRects = metroUnionRects(_shellParts);
      const _shellArea = _shellRects.reduce((s, r) => s + (r[2] - r[0]) * (r[3] - r[1]), 0);
      const _boxArea = (gx1 - gx0) * (gy1 - gy0);          // R619 wide/tall 后的 3:2 包围盒旧整层面积
      const _savedPct = _boxArea > 0 ? (1 - _shellArea / _boxArea) * 100 : 0;
      const _floorTiles = ["concrete/concrete_floor_01", "concrete/concrete_floor_02", "concrete/concrete_floor_03", "concrete/concrete_floor_04"];
      const mCeil = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "concrete/blend_concrete_01" };
      for (let _ri = 0; _ri < _shellRects.length; _ri++) {
        const [x0, y0, x1, y1] = _shellRects[_ri];
        // 底板：顶面按块轮换 4 种水泥地防单一材质主导；底面与侧面全部藏在墙/空腔里，nodraw 不丢材质面积
        doc.box(x0, y0, zF - 32, x1, y1, zF, {
          top: _floorTiles[_ri % 4], side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW", splitEligible: false,
        });
        // 顶板（可见面 blend_concrete_01）+ 头顶填实（接到 outer_seal 上方，防漏光）
        doc.box(x0, y0, zC, x1, y1, zC + 32, mCeil);
        doc.box(x0, y0, zC + 32, x1, y1, 0, mN);
      }
      // 沿并集外边界补 64u 厚 nodraw 封边墙（隐藏在外墙之外；含凸角补洞，保证结构壳闭合）
      const _shellWalls = metroPerimeterWallBoxes(_shellRects, 64);
      for (const [x0, y0, x1, y1] of _shellWalls) {
        doc.box(x0, y0, zF - 32, x1, y1, zC + 32, mN);
      }
      stats.metroFloorTiles = _shellRects.length;
      stats.metroPerimeterWalls = _shellWalls.length;
      stats.metroShellShape = {
        wallThickness: _shellWallT, perimeterWallThickness: 64,
        bboxArea: Math.round(_boxArea), footprintArea: Math.round(_shellArea),
        savedPercent: Math.round(_savedPct * 10) / 10,
        sourceParts: _shellParts.length, rectCount: _shellRects.length, perimeterBoxes: _shellWalls.length,
        platformRise: _PH, platformEdge: PF, floorZ: zF, ceilingZ: zC, tunnelCeilingZ: TZ,
        halls: routePts.map(([hx2, hy2]) => [hx2 - HW, hy2 - HD, hx2 + HW, hy2 + HD]),
        rects: _shellRects.map((r) => r.map((v) => Math.round(v * 100) / 100)),
        path: _shellPath.map((p) => [Math.round(p[0] * 100) / 100, Math.round(p[1] * 100) / 100]),
      };
      log(`metro 非矩形壳：${_shellParts.length} 源块→${_shellRects.length} 并集块 + ${_shellWalls.length} 封边段；足迹 ${( _shellArea / 1e6).toFixed(2)}M u²，较 3:2 包围盒省 ${_savedPct.toFixed(1)}% 空腔`);

      // 3) 站厅：每个路线点一个。不 push obstacles——站厅是通路，push 了连通性自检会当死路。
      for (const [hx, hy] of routePts) {
        // 【R603-W1】站厅序号（0..3）在生成前锁定：瓷砖 A/B 交替、站名灯箱 1..4 都依赖它。
        const _hallIdx = stats.metroHalls || 0;
        const _snMat = `coord2map/metro_sign_station_${Math.min(4, _hallIdx + 1)}`;
        // 【R603-Q4-M24】第三站（_hubIdx=2）为三层枢纽站：B3 站台(-724) / B2 站厅(-544) / B1 地下街(-364)；
        //   其余三站保持 A 段单层站厅，形成“普通站—枢纽站—普通站”的节奏。层高 180u、板厚 20u、净高 160u。
        const _isHub = _hallIdx === _hubIdx;
        const _hubZ3 = zF + _PH;                       // 【R603-Q5-M29】B3 标高跟随 --metro-platform-rise（默认 44 = 原值）
        const _hubZ2 = _hubZ3 + 180;
        const _hubZ1 = _hubZ2 + 180;
        const _hubCeilZ = zC - 8;                    // 【R603-Q4 修正】B1 净空顶 = 结构顶下 8u 的 soffit 底面（-200），原误写成 z2-20=-564 会穿进 B2 层
        // 【11-20 修正 60】月台抬高 96（≈2.2 m 视感，实际引擎里是 1.5 个台阶的视觉台阶）。
        // 【R603-W1-R1】主代理裁定：月台高差 96→44u（≈1.12 m，对真实 1.05–1.13 m 站台）。
        // 【R603-Q5-M29】_PH 已在函数顶部读取 --metro-platform-rise（默认 44），此处不再重复声明。
        const mPlat = {
          // 【R603-W1-M09】站台地面从 blend_concrete_01 换成自制防滑水磨石砖 metro_platform_floor；
          //   侧面用 concrete_floor_02，让站台断面的“石材厚度”与地面有层次差。
          top: "coord2map/metro_platform_floor",
          side: "concrete/concrete_floor_02",
          bottom: "TOOLS/TOOLSNODRAW",
        };
        // 【R603 连通修复 v2】44u 月台高差落在 Source nav 的 StepHeight(24) 与 JumpCrouchHeight(64) 死区，
        //   既不能步行上台阶又不产生跳下边。改为在每侧月台内缘开一个 80u 宽的内嵌楼梯井（不向外墙开洞，
        //   避开 P0/P3 站厅外没有底板的外圈），三级 11u 踏步 + 36u 底部平台把月台面 zF+44 降回轨行区地面 zF，
        //   轨行区与隧道/站厅各层同高连通。楼梯井中心与安全栏乘降口对齐：2 节车在 x=hx−142，1 节车在 x=hx−128。
        const _carsEff = Math.max(1, Math.min(2, opt.metroTrainCars > 0 ? opt.metroTrainCars
          : ((_hallIdx === 0 || _hallIdx === routePts.length - 1) ? 2 : 1)));
        // 【R603 连通修复 v4】楼梯井全部移到列车两端之外（hx±650），避开 1/2 节车厢碰撞体
        //   （车厢即使 solid0 + spawnflags256 也可能被引擎当作碰撞体挡死轨行区）以及检查点安全屋：
        //   2 节车尾 hx±526、1 节车尾 hx±256，+650 正好落在月台端头空档；首站 P0 西墙在底板外，
        //   西轨行区无外圈地面可绕，故 P0 额外在 hx−650 再开一个楼梯井；其余站西轨行区经西墙检修门
        //   可通外圈地面，只保留东侧一个井。安全栏开口与楼梯井一一对应。
        const _notchOffs = (_hallIdx === 0) ? [-650, 650] : [650];
        const _notchHalf = 40;
        const _notchOuter = PF + 144;              // 楼梯井沿月台深度方向外沿：PF+144=204
        const _notchSpans = _notchOffs.map((o) => [hx + o - _notchHalf, hx + o + _notchHalf]).sort((a, b) => a[0] - b[0]);
        const _notchCx = hx + _notchOffs[_notchOffs.length - 1];
        // 【R664 终点安全屋出口体验】末站安全屋若骑在轨行区边（门外墙皮落进轨行区，正对侧站台端面），
        //   原结构只能下到轨床后沿轨行区侧向走 376~438u 去找 hx+650 的既有楼梯井；这里在正对门洞的
        //   侧站台端头补一组同规格 80u 宽上行踏步（36u 落地承台 + 三级 11u 踏步，踏步深度 3×36u），
        //   让玩家出门即能直上站台，同时在该侧安全栏开 80u 口、黄条/盲道同步断开。仅在门墙距对侧
        //   站台边 24~140u 且安全屋 x 落在站台范围内时启用（R664 实测 c2/c3 命中、c1 不命中）。
        let _stub = null;
        if (_hallIdx === routePts.length - 1) {
          const _erRect = _shelterRects.find((r) => r.name === "end");
          if (_erRect) {
            const _scx = (_erRect.x0 + _erRect.x1) / 2;
            // _erRect.y0 为安全屋南侧外皮；hy−PF 为对侧站台临轨边缘，差值即门外到对向站台的净距。
            const _gap = _erRect.y0 - (hy - PF);
            if (_gap > 24 && _gap < 140 && _scx > hx - HW + 90 && _scx < hx + HW - 90) {
              _stub = { cx: _scx, x0: _scx - _notchHalf, x1: _scx + _notchHalf, bs: -1, gap: _gap, doorWallY: _erRect.y0 };
              stats.metroEndStubHalls = (stats.metroEndStubHalls || 0) + 1;
              log(`终点安全屋对向站台端头补 80u 上行楼梯：x=${_scx.toFixed(1)}，门墙距站台边 ${_gap.toFixed(1)}u（第 ${_hallIdx + 1} 站）`);
            }
          }
        }
        // 从 x 分段里扣除一个区间（用于安全屋端头楼梯、到站入口楼梯槽的站台开槽，保证互不重叠）
        const _segsWithout = (segs, a0, a1) => {
          const out = [];
          for (const [_xa, _xb] of segs) {
            if (a1 <= _xa || a0 >= _xb) { out.push([_xa, _xb]); continue; }
            if (a0 - _xa > 1) out.push([_xa, a0]);
            if (_xb - a1 > 1) out.push([a1, _xb]);
          }
          return out;
        };
        // 【R603 连通修复 v6】到站隧道在站厅南侧月台内出口：挖一条宽 120u 的入口楼梯槽
        //   （x=_arrivalCx±60，南月台 d=HD−144..HD 外带），槽内 36u 落地承台 + 三级踏步
        //   上到月台面；这样隧道 zF 地面直接接月台，再经 +650 楼梯下轨行区，不再被 44u 月台挡死。
        const _arrivalCx = _hallIdx >= 1 ? _metroArrivalX(_hallIdx) : null;
        const _portalHalf = 80;                    // 入口楼梯槽半宽 80（净宽 160，与隧道中央可走带 150 对齐）
        const _portalInnerD = HD - 144;            // 楼梯槽内沿距离：HD−144≈407，内侧月台保留 PF..407
        // 月台在 X 方向扣除所有楼梯井后的实心段（给月台面/黄条/盲道共用）
        const _solidXSegs = [];
        {
          let _curX = hx - HW;
          for (const [_na, _nb] of _notchSpans) {
            if (_na - _curX > 1) _solidXSegs.push([_curX, _na]);
            _curX = Math.max(_curX, _nb);
          }
          if (hx + HW - _curX > 1) _solidXSegs.push([_curX, hx + HW]);
        }
        // 【R603-W1-R4】月台内收：边缘从 TW+40=160 改 PF=60（轨道沟宽 120u≈3.05 m，车厢半宽 59.6u 正好落沟）。
        //   每个楼梯井扣除 PF..HD 全深月台，再补 notchOuter..HD 的外侧台面，井底由踏步接回轨行区。
        for (const _bs of [-1, 1]) {
          const _ya = Math.min(hy + _bs * PF, hy + _bs * HD);
          const _yb = Math.max(hy + _bs * PF, hy + _bs * HD);
          const _yc0 = Math.min(hy + _bs * _notchOuter, hy + _bs * HD);
          const _yc1 = Math.max(hy + _bs * _notchOuter, hy + _bs * HD);
          // 南月台（bs=-1）且是到站厅：从实心段中挖掉入口楼梯槽 x=_arrivalCx±80，
          //   只保留内侧月台 PF..HD−144；外侧 d=HD−144..HD 交给入口承台+踏步。
          let _sideSegs = _solidXSegs;
          if (_bs === -1 && _arrivalCx != null) {
            _sideSegs = _segsWithout(_sideSegs, _arrivalCx - _portalHalf, _arrivalCx + _portalHalf);
          }
          // 【R664】端头楼梯只挖对向站台（_stub.bs=-1）的 PF..PF+144 槽，外侧 notchOuter..HD 台面仍保留
          if (_stub && _bs === _stub.bs) {
            _sideSegs = _segsWithout(_sideSegs, _stub.x0, _stub.x1);
          }
          for (const [_xa, _xb] of _sideSegs) {
            doc.box(_xa, _ya, zF, _xb, _yb, zF + _PH, mPlat);
          }
          for (const [_na, _nb] of _notchSpans) {
            doc.box(_na, _yc0, zF, _nb, _yc1, zF + _PH, mPlat);
          }
          if (_stub && _bs === _stub.bs) {
            // 【R664】端头楼梯槽外侧保留的站台面（notchOuter..HD，x 限踏步槽 80u 内）
            doc.box(_stub.x0, _yc0, zF, _stub.x1, _yc1, zF + _PH, mPlat);
          }
          if (_bs === -1 && _arrivalCx != null) {
            // 入口楼梯槽内侧保留的月台带（PF..HD−144）
            const _iy0 = Math.min(hy - PF, hy - _portalInnerD);
            const _iy1 = Math.max(hy - PF, hy - _portalInnerD);
            doc.box(_arrivalCx - _portalHalf, _iy0, zF, _arrivalCx + _portalHalf, _iy1, zF + _PH, mPlat);
          }
        }
        // 黄色安全警示条：贴着轨道一侧的月台边沿，宽 36、凸出 6；在所有楼梯井 x 区间断开。
        const mYellow = { top: "concrete/street_overlay_parkingstripe", side: "concrete/street_overlay_parkingstripe", bottom: "TOOLS/TOOLSNODRAW" };
        for (const _bs of [-1, 1]) {
          const _yy0 = Math.min(hy + _bs * PF, hy + _bs * (PF + 36));
          const _yy1 = Math.max(hy + _bs * PF, hy + _bs * (PF + 36));
          // 【R664】端头楼梯所在的站位黄条同样断开，避免警示条横在踏步口上方
          const _edgeSegs = (_stub && _bs === _stub.bs) ? _segsWithout(_solidXSegs, _stub.x0, _stub.x1) : _solidXSegs;
          for (const [_xa, _xb] of _edgeSegs) {
            doc.box(_xa, _yy0, zF + _PH, _xb, _yy1, zF + _PH + 6, mYellow);
          }
        }
        // 【R603-M07】启用盲道材质 coord2map/metro_tactile_yellow（原来落盘但 VMF 出现 0 次）：
        //   ① 两侧月台沿黄条内侧 6u 起铺 24u 宽 × 2u 厚纵向盲道（zF+_PH+1..+3），楼梯井处断开；
        //   ② 每厅闸机前（x=hx+120-70..-46，南北月台各一段）补 2 段横向提示盲道（24×120u）；
        //   每厅 4 块 × 4 厅 = 16 块，贴地 3u 不改变通行净空。
        // 【R603-W1】盲道起点随月台内收改为 PF+36+6=102，仍贴黄条内侧。
        {
          const mTactile = { top: "coord2map/metro_tactile_yellow", side: "coord2map/metro_tactile_yellow", bottom: "TOOLS/TOOLSNODRAW" };
          const _t0 = PF + 36 + 6, _t1 = _t0 + 24;
          for (const _bs of [-1, 1]) {
            const _ty0 = Math.min(hy + _bs * _t0, hy + _bs * _t1);
            const _ty1 = Math.max(hy + _bs * _t0, hy + _bs * _t1);
            // 【R664】盲道在端头楼梯口同步断开（黄条让位宽度与盲道一致）
            const _tSegs = (_stub && _bs === _stub.bs) ? _segsWithout(_solidXSegs, _stub.x0, _stub.x1) : _solidXSegs;
            for (const [_xa, _xb] of _tSegs) {
              doc.box(_xa, _ty0, zF + _PH + 1, _xb, _ty1, zF + _PH + 3, mTactile);
            }
          }
          doc.box(hx - 280 - 70, hy + 236, zF + _PH + 1, hx - 280 - 46, hy + 356, zF + _PH + 3, mTactile);
          doc.box(hx - 280 - 70, hy - 356, zF + _PH + 1, hx - 280 - 46, hy - 236, zF + _PH + 3, mTactile);
          stats.metroTactiles = (stats.metroTactiles || 0) + 4;
        }
        // 【R603 连通修复 v2/v4】内嵌楼梯三级踏步：靠月台面 44u → 33/22/11 三级 → 轨行区 zF。
        //   每个楼梯井中心各铺一组，南北月台对称。
        {
          const mStair = { top: "coord2map/metro_platform_floor", side: "concrete/concrete_floor_02", bottom: "TOOLS/TOOLSNODRAW" };
          for (const _ncx of _notchOffs.map((o) => hx + o)) {
            for (const _bs of [-1, 1]) {
              // 【R603 连通修复 v5】楼梯口落地承台：轨行区边 y=PF 到首级踏步 y=PF+36 之间
              //   原为 36u 宽踏空（P0 西井 / P3 东井在 ±4948 底板外更完全没有地面），
              //   NAV 走不到第一级踏步。补一块顶面=zF 的承台，接住轨行区与踏步。
              const _ly0 = Math.min(hy + _bs * PF, hy + _bs * (PF + 36));
              const _ly1 = Math.max(hy + _bs * PF, hy + _bs * (PF + 36));
              doc.box(_ncx - _notchHalf, _ly0, zF - 16, _ncx + _notchHalf, _ly1, zF, {
                top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "TOOLS/TOOLSNODRAW",
              });
              for (let k = 0; k < 3; k++) {
                const _st0 = PF + 36 + k * 36;
                const _st1 = _st0 + 36;
                const _sy0 = Math.min(hy + _bs * _st0, hy + _bs * _st1);
                const _sy1 = Math.max(hy + _bs * _st0, hy + _bs * _st1);
                const _zTop = zF + 11 * (k + 1);    // k=0 靠内（轨行区）顶 11，k=1 顶 22，k=2 靠外（月台面 44）顶 33
                doc.box(_ncx - _notchHalf, _sy0, zF, _ncx + _notchHalf, _sy1, _zTop, mStair);
              }
              stats.metroStairs = (stats.metroStairs || 0) + 3;
            }
          }
          // 【R664】终点安全屋正对站台端头的 80u 上行踏步：构造与既有内嵌楼梯完全一致
          //   （落地承台顶=zF、深 36u；三级踏步 11/22/33、每级深 36u；外侧接站台面 zF+44）。
          //   方向取 _stub.bs=-1：从轨行区向 hy−PF−144 方向上行，出门直行 78~99u 即踩上承台与踏步。
          if (_stub) {
            const _bs = _stub.bs;
            const _ly0 = Math.min(hy + _bs * PF, hy + _bs * (PF + 36));
            const _ly1 = Math.max(hy + _bs * PF, hy + _bs * (PF + 36));
            doc.box(_stub.x0, _ly0, zF - 16, _stub.x1, _ly1, zF, {
              top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "TOOLS/TOOLSNODRAW",
            });
            for (let k = 0; k < 3; k++) {
              const _st0 = PF + 36 + k * 36, _st1 = _st0 + 36;
              const _sy0 = Math.min(hy + _bs * _st0, hy + _bs * _st1);
              const _sy1 = Math.max(hy + _bs * _st0, hy + _bs * _st1);
              const _zTop = zF + 11 * (k + 1);    // k=0 靠轨行区顶 11，k=1 顶 22，k=2 靠站台面顶 33
              doc.box(_stub.x0, _sy0, zF, _stub.x1, _sy1, _zTop, mStair);
            }
            stats.metroEndStubStairs = (stats.metroEndStubStairs || 0) + 1;
            stats.metroEndStubSteps = (stats.metroEndStubSteps || 0) + 3;
            // 门外侧出口指示牌与门廊照明：牌面朝 -Y（yaw 270），分别钉在门洞两侧墙皮外 3u 处；
            //   高位暖白点光只照门廊/轨床交接区（dist 420），不抢站厅主灯。
            _placeExitSign(_stub.cx - 72, _stub.doorWallY - 3, zF + 104, 270, `metro_exit_rescue_${_hallIdx + 1}_w`);
            _placeExitSign(_stub.cx + 72, _stub.doorWallY - 3, zF + 104, 270, `metro_exit_rescue_${_hallIdx + 1}_e`);
            doc.entity("light", {
              origin: `${r2(_stub.cx)} ${r2(_stub.doorWallY - 44)} ${r2(zF + 128)}`,
              _light: "210 232 255 170", _distance: "420", _lightHDR: "-1 -1 -1 1",
            });
            stats.metroEndStubLights = (stats.metroEndStubLights || 0) + 1;
          }
        }
        // 【R603 连通修复 v6】到站隧道入口楼梯：南月台外带 d=HD−144..HD 已被挖成入口槽，
          //   墙边落地承台（d=HD−36..HD，top=zF）+ 三级踏步 11/22/33 上到月台面（d≤HD−144）。
          if (_arrivalCx != null) {
            const mPortalStair = { top: "coord2map/metro_platform_floor", side: "concrete/concrete_floor_02", bottom: "TOOLS/TOOLSNODRAW" };
            const _py0 = (d0, d1) => Math.min(hy - d0, hy - d1);
            const _py1 = (d0, d1) => Math.max(hy - d0, hy - d1);
            doc.box(_arrivalCx - _portalHalf, _py0(HD - 36, HD), zF - 16, _arrivalCx + _portalHalf, _py1(HD - 36, HD), zF, {
              top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "TOOLS/TOOLSNODRAW",
            });
            for (let k = 0; k < 3; k++) {
              const _d1 = HD - 36 - k * 36, _d0 = _d1 - 36;
              const _top = zF + 11 * (k + 1);      // k=0 靠墙顶 11，k=1 顶 22，k=2 靠月台面顶 33
              doc.box(_arrivalCx - _portalHalf, _py0(_d0, _d1), zF, _arrivalCx + _portalHalf, _py1(_d0, _d1), _top, mPortalStair);
            }
            stats.metroPortalStairs = (stats.metroPortalStairs || 0) + 3;
          }
        // 【修正 98】轨床补地 + 枕木换材质：实拍 metro50/51 轨道沟里一格一格的纯黑方块，
        // 不是缺地面，是枕木用了 `Tools/toolsblack`——它不参与光照，永远纯黑。
        // 枕木改深灰混凝土（会受灯），轨床再垫一块地面防止看穿到 void。
        doc.box(hx - HW, hy - PF, zF - 16, hx + HW, hy + PF, zF, {
          top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW",
        });
        // 轨道：枕木（每 80 一根）+ 两根钢轨（间距 60，metalwall003a）
        // 【R603 连通修复 v5】站内枕木/钢轨也压平：枕木 zF..zF+2、钢轨 zF..zF+4（原 8/20 高）。
        //   实测 20u 高的钢轨 + 8u 枕木会把 120u 轨行区切成 3 条窄带，NAV 只剩零散 25×25 小岛
        //   （P2 轨行区 L1/L2 区域全部无 NAV），楼梯口下来的玩家接不上隧道。压平后轨行区整宽可采样。
        {
          const mSleeper = { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
          for (let sx = hx - HW + 60; sx < hx + HW - 40; sx += 80) {
            // 【R664 实机修正】c2 有一根 2u 高枕木右边缘正好落在终点安全屋中轴 x=3131.41 上，
            //   玩家 32u 碰撞箱跨在枕木边与轨床之间，实走会出现偶发横向滑移被带离踏步口；
            //   端头楼梯口 x∈[cx−40,cx+40] 内把枕木裁剪掉，保证出门直行净带无 2u 台阶边。
            let _slSegs = [[sx, sx + 34]];
            if (_stub) _slSegs = _segsWithout(_slSegs, _stub.x0, _stub.x1);
            for (const [_qa, _qb] of _slSegs) {
              if (_qb - _qa > 4) doc.box(_qa, hy - 52, zF, _qb, hy + 52, zF + 2, mSleeper);
            }
          }
          doc.box(hx - HW, hy - 30, zF, hx + HW, hy - 22, zF + 4, mMet);
          doc.box(hx - HW, hy + 22, zF, hx + HW, hy + 30, zF + 4, mMet);
        }
        // 四角柱（撑到顶）：改成八边形柱 —— 地铁站厅的柱子是圆的，
        // 方柱一眼就成"地下室/停车场"。八边形用 prism 一次成型，
        // 外接半径 46 略大于原方柱半宽 40，仍贴站厅四角，不侵入月台。
        const _octPts = (ox, oy, r) => {
          const pts = [];
          for (let k = 0; k < 8; k++) {
            const a = Math.PI / 8 + k * Math.PI / 4;
            pts.push([ox + r * Math.cos(a), oy + r * Math.sin(a)]);
          }
          return ensureCCW(pts);
        };
        for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
          doc.prism(_octPts(hx + sx * HW, hy + sy * HD, 46), zF, zC, mF);
        }
        // 月台边缘黄线已经做在月台体上（见上），旧的两根金属条会埋在月台里，删掉
        // 【R603-W1-M15】厅主灯照度分级：9 盏主灯改 210 232 255 200 / 1500，并给两侧月台中线各补 1 盏
        //   200 228 255 170 / 1200（zF+250），让站台面/安全栏/车厢受光均匀、灯槽下方不过曝。
        // 【R608 灯光白平衡】R607 实拍 c3 H3_01_r 白瓷砖近墙任一通道≥250 达 27.33%、三通道同时≥250 9.03%，
        //   画面 RGB 均值 132/149/160 蓝偏明显（b-r=+28）；主灯由 210 232 255/200 改
        //   212 226 238/175：略去蓝偏并整体降约 15% 照度，同时压低 R/G/B 饱和，避免只降蓝通道
        //   导致红通道反升、三通道同白面积反而扩大（实验 190 档已证实）。
        // 【R608 热点收口】南北两排主灯原在 hy±0.5HD（距外墙仅 297u），近墙机位正对灯下墙面形成
        //   大片死白；两排主灯内收至 hy±0.40HD（距外墙约 357u），与月台中线补光错开约 90u 更均匀。
        // 【R603-Q4】枢纽站三层重新布灯（见 buildMetroHub），原单层 11 盏灯在枢纽内会被 B2 楼板埋住，跳过
        if (!_isHub) {
          for (let lx = -1; lx <= 1; lx++) {
            for (let ly = -1; ly <= 1; ly++) {
              doc.entity("light", {
                origin: `${r2(hx + lx * HW * 0.5)} ${r2(hy + ly * HD * 0.40)} ${r2(zF + 250)}`,
                _light: "212 226 238 175", _distance: "1500", _lightHDR: "-1 -1 -1 1",
              });
            }
          }
          // 【R608 灯光白平衡】月台中线 2 盏补光原 200 228 255/170 偏蓝，改 210 224 238/160 去蓝偏并略降照度。
          for (const _ps of [-1, 1]) {
            doc.entity("light", {
              origin: `${r2(hx)} ${r2(hy + _ps * (PF + (HD - PF) / 2))} ${r2(zF + 250)}`,
              _light: "210 224 238 160", _distance: "1200",
            });
          }
        }
        // 【11-20 修正 47】站厅顶盖：这是"抬头看天"的最后一块缺口。
        // 修正 46 只给隧道轴线封了顶，站厅（不在隧道轴上的那 48×36 m 大厅）
        // 仍然是露天的，所以玩家站在厅里抬头还能看到天空和树 —— 根本不是地下铁。
        // 这里给每个站厅补一片整顶（含四角八边形柱外的裙边），
        // 与隧道顶同一高度 zC，连成一个连续的地下大空间。
        // 【R603-Q4】枢纽站顶盖仍需保留（盖在 B1 顶棚 zC-8..zC 上方，封住 zC..zC+24）
        doc.box(hx - HW - 60, hy - HD - 60, zC, hx + HW + 60, hy + HD + 60, zC + 24, mF);
        stats.metroHallCaps = (stats.metroHallCaps || 0) + 1;

        // 【11-20 修正 53】吊顶必须压到离地 ~7 m（zF+300），不能再挂在 zC-64。
        // 结构顶 zC=-192 离地 576（≈14.6 m），地铁站厅根本没有这么高，
        // 拍出来整个大厅像街区广场。压到 zF+300 之后，墙体上也只会露出下半截，
        // 空间尺度立刻变成"站厅"。
        // 【修正 65】吊顶一次性填到结构顶（zF+300 → zC），中间不再留 236 高的空腔。
        // 实拍 metro28_c 顶部那条纯黑横带就是这层空腔：吊顶只有 40 厚，往上到 -192 是
        // 一整层没光的空腔，VRAD 光根本进不去，任何角度看到腔体边缘就是死黑。
        // 填实后顶面直接压住 -192，与结构顶板齐平，黑带根除。
        // 【R603-W1-M10】吊顶填实盒底面换 coord2map/metro_ceiling_panel（浅灰铝板分缝），
        //   顶面/侧面完全藏在结构顶与外墙里，直接 nodraw 省面积、避免无效材质占比。
        if (!_isHub) {
          doc.box(hx - HW, hy - HD, _ceilZ, hx + HW, hy + HD, zC, {
            top: "TOOLS/TOOLSNODRAW",
            side: "TOOLS/TOOLSNODRAW",
            bottom: "coord2map/metro_ceiling_panel",
          });
        } else {
          // 【R603-Q4-M24】枢纽站：整块 300..576 填实盒不再生成，改由 buildMetroHub 在 z2/z1 处铺两层楼板，
          //   B3 净高收到 160u（-724→-564），B2/B1 净高 160/164u；结构顶仍由全图 zC 顶板封闭。
          stats.metroHubOpenCore = 1;
        }
        // 【R563 二十次裁定】这一段是"入口大厅"路径（metroHallCaps），不是主站厅；
        //   灯箱统一改到主站厅（metroHallWalls 分支）里做，这里不再排队。

        // 【11-20 修正 48】站厅围合 —— 这一版最关键的一步。
        // 拍完 metro15 才确认：站厅四面墙一根都没有，只有四根角柱 + 顶盖。
        // 从厅内平视，视线直接穿过缺口落到 nodraw（不渲染）→ 看到的是 skybox 的"天空"，
        // 所以怎么拍都像露天街区，加多少家具都不像地铁。
        // 这里补四面墙（floor 到 ceiling），每面留一个门洞 + 门楣，
        // 门洞朝四个方向都开：L 形隧道的接入口方向不固定，四面开保证通路不被墙截死。
        {
          const _wt = 40;                      // 墙厚
          // 【R603-M05】门洞半宽对齐隧道侧壁外沿：原 TW+60=180 比侧壁外沿 TW+WT=160 每侧多 20u，
          //   门洞与隧道接口两侧各留一条 20u 宽、340u 高的漏缝；改为 TW+_wt（=160）后边界与侧壁外沿齐平。
          const _dhw = Math.round(TW + _wt);   // 「接隧道那面」的门洞半宽：与隧道侧壁外沿一致
          const _dw = 120;                     // 「不接隧道那面」的检修门半宽（240 宽，恢复原始尺度）
          const _dh = 340;                     // 门洞净高
          // 【R603-W1-M08】站厅墙砖：自制釉面瓷砖 metro_wall_tile_a/_b 按厅号 A/B 交替（白 / 米白），
        //   柱列共用 mWall，墙面 + 柱子形成统一的白瓷砖地铁站基调；边带仍保留黄漆腰线。
        const _wallTile = (_hallIdx % 2 === 0) ? "coord2map/metro_wall_tile_a" : "coord2map/metro_wall_tile_b";
        const mWall = { top: _wallTile, side: _wallTile, bottom: _wallTile };
        const mBand = { top: "concrete/street_overlay_parkingstripe", side: "concrete/street_overlay_parkingstripe", bottom: "concrete/street_overlay_parkingstripe" };
        // 吊牌金属框材质（原误标为灯带面板 mPanel，现只作金属件）
        const mPanel = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
          // 【11-20 修正 49】四面都开大洞的版本（修正 48）实拍 metro16_a 仍是大半面墙在漏：
          // 隧道半宽 TW≈591，门洞宽就成了 1302，占站厅面宽 1890 的七成，
          // 透过这个洞看出去就是街区/天空。现在先算出所有隧道段矩形，
          // 只有**真的从这一面穿进来**才开大门洞，其余三面只留一扇 240 宽的检修门。
          const _segsT = [];
          for (let i = 0; i + 1 < routePts.length; i++) {
            const [ax, ay2] = routePts[i], [, by2] = routePts[i + 1];
            // 【R603 连通修复 v6】竖段实际中心 vx 用 _metroArrivalX(i+1)，横段也收在 vx
            const vx = _metroArrivalX(i + 1);
            const loX = Math.min(ax, vx), hiX = Math.max(ax, vx);
            const loY = Math.min(ay2, by2), hiY = Math.max(ay2, by2);
            _segsT.push({ x0: loX - _wt, x1: hiX + _wt, y0: ay2 - TW - _wt, y1: ay2 + TW + _wt });
            _segsT.push({ x0: vx - TW - _wt, x1: vx + TW + _wt, y0: loY - _wt, y1: hiY + _wt });
          }
          const _crossT = (x0, x1, y0, y1) => _segsT.some(s => s.x1 > x0 && s.x0 < x1 && s.y1 > y0 && s.y0 < y1);
          // 南北墙（沿 X 展开，顺带盖住东西墙的角）
          for (const s of [1, -1]) {
            const yA = s > 0 ? hy + HD : hy - HD - _wt;
            const yB = s > 0 ? hy + HD + _wt : hy - HD;
            // 南墙门洞中心：到站隧道进门时按 _arrivalCx 偏移，其余按站厅中心 hx
            const _cW = (s < 0 && _arrivalCx != null) ? _arrivalCx : hx;
            const _tCross = _crossT(_cW - _dhw, _cW + _dhw, yA, yB);
            // 【R620】地下壳改为站厅+隧道并集后，非隧道侧不再是开放层，全部砌实墙；仅真接隧道那面开大门洞。
            const _w = _tCross ? _dhw : 0;              // 不接隧道那面封实（原非枢纽站留 240 宽检修门，已废弃）
            // 【R603 连通修复 v2/v6】南北墙各一单门洞；南墙到站厅门洞与偏移后的隧道入口对齐。
            doc.box(hx - HW - _wt, yA, zF, _cW - _w, yB, zC, mWall);
            doc.box(_cW + _w, yA, zF, hx + HW + _wt, yB, zC, mWall);
            if (_w > 0) doc.box(_cW - _w, yA, zF + _dh, _cW + _w, yB, zC, mWall);
            // 黄色腰线（贴在墙内侧 6 厚，只覆盖实墙段）
            const _by0 = s > 0 ? hy + HD - 6 : hy - HD;
            const _by1 = s > 0 ? hy + HD : hy - HD + 6;
            doc.box(hx - HW - _wt, _by0, zF + 150, _cW - _w, _by1, zF + 210, mBand);
            doc.box(_cW + _w, _by0, zF + 150, hx + HW + _wt, _by1, zF + 210, mBand);
            // 【R563 五次裁定】站厅南北实墙嵌两块广告灯箱（一个冷白窗玻 + 一个自发光灯箱）。
            //   依据：门禁 visual.family_ok>=5 要求至少 5 类材质家族，metro 长期只有
            //   ground/wall/roof/nature 四类（metro_c1 实测被判 NOT_MET）；这两块玻璃补上 glass 家族的两个变体，
            //   同时是地铁站最真实的识别物（站台灯箱广告）。只在实墙段放（_w<=120），不跨门洞。
            // 【R603-Q4】枢纽站 B3 净高压到 160u，原高度 zF+150..290 的灯箱会被 B2 楼板截断，统一交给 buildMetroHub 重做
            if (!_tCross && !_isHub) {
              const mAdA = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "coord2map/window_glass" };
              const mAdB = { top: "coord2map/window_glass_lit", side: "coord2map/window_glass_lit", bottom: "coord2map/window_glass_lit" };
              // 【R603-M04】墙面灯箱原来顶到 zF+470，被吊顶（zF+300 填实到 zC）截掉 170u，且与下方
              //   N/S 墙 shopfront 广告盒 x/z 重叠；现统一压到吊顶以下 zF+150..290（与东西墙同高），
              //   并在灯箱中心 zF+220 补暖光（取代被删的 N/S 墙广告盒补光，亮度/距离沿用 130/560）。
              doc.box(hx - HW + 90, _by0, zF + 150, hx - HW + 390, _by1, zF + 290, mAdA);
              doc.box(hx + HW - 390, _by0, zF + 150, hx + HW - 90, _by1, zF + 290, mAdB);
              const _adCy = (_by0 + _by1) / 2;
              for (const _adCx of [hx - HW + 240, hx + HW - 240]) {
                doc.entity("light", {
                  origin: `${r2(_adCx)} ${r2(_adCy)} ${r2(zF + 220)}`,
                  _light: "255 236 205 130", _distance: "560",
                });
              }
            }
            // 【R603-M03】原“吊顶下贴两块灯箱”位于 zC-10..zC-2，该区间已被 zF+300..zC 的吊顶填实
            //   整块占满（静态推断完全不可见，却仍计玻璃面积）；已删除，可见玻璃灯箱由 4646-4652 承担。
          }
          // 东西墙（只铺南北墙之间那一段，避免重叠笔刷）
          for (const s of [1, -1]) {
            const xA = s > 0 ? hx + HW : hx - HW - _wt;
            const xB = s > 0 ? hx + HW + _wt : hx - HW;
            // 【R620】非隧道侧封实墙：仅真接隧道那面开大门洞
            const _w = _crossT(xA, xB, hy - _dhw, hy + _dhw) ? _dhw : 0;
            doc.box(xA, hy - HD, zF, xB, hy - _w, zC, mWall);
            doc.box(xA, hy + _w, zF, xB, hy + HD, zC, mWall);
            if (_w > 0) doc.box(xA, hy - _w, zF + _dh, xB, hy + _w, zC, mWall);
            // 黄色腰线（东西墙，同样只铺实墙段）
            const _bx0 = s > 0 ? hx + HW - 6 : hx - HW;
            const _bx1 = s > 0 ? hx + HW : hx - HW + 6;
            doc.box(_bx0, hy - HD, zF + 150, _bx1, hy - _w, zF + 210, mBand);
            doc.box(_bx0, hy + _w, zF + 150, _bx1, hy + HD, zF + 210, mBand);
          }
          // 【R620】原 R603 检修门门槛台阶全部退休：非隧道侧已砌实墙，站厅与轨行区由内嵌楼梯井连通，
          //   不再有「门外大地面」及外圈开放层。
          stats.metroDoorSteps = 0;

          // 【R603 连通修复 v2】原外墙北/南/西三组台阶已删除：P0 西/南、P3 东/北都在
          //   ±4948 底板之外，台阶脚落不到地面且 P0 南侧贴着 y=-4948 边界墙。
          //   改为上一段每侧月台内嵌楼梯（_notchCx），直接接轨行区 zF 地面。
          // 【R603-W1-M11】半高站台安全栏：沿两侧站台缘内侧 y=hy±(PF+80)=±140 布置，
          //   玻璃栏板（window_glass）z0+2..z0+40 + 金属顶横杆 z0+40..z0+47 + 开口两侧立柱 z0..z0+52。
          //   开口与 M12 车厢门位对齐：2 节车 4 个门区（±142 / ±398，净宽 60），1 节车保留车门 ±128 + 两端疏散口 ±256；
          //   【R603 连通修复 v4】楼梯井全部移到列车两端之外（±650）：1 节车保留车门 ±128 + 两端疏散口 ±256；
          //   2 节车保留 ±142/±398 四个车门区（净宽 60），另在 ±650 楼梯口各开 80u。
          //   首站 P0 有 ±650 两个楼梯口，安全栏开口宽 2×60+2×80=280，栏长 1502.8 → 连续率 81.4%≥80%；
          //   其余站 3×60+1×80=260 → 连续率 82.7%≥80%，每侧开口 4 处。
          let _baseOpen = _carsEff === 2
            ? [[-398, 60], [-142, 60], [142, 60], [398, 60]]
            : [[-256, 44], [-128, 60], [128, 60], [256, 44]];
          // 【R603-Q4】枢纽站北侧废墟：安全栏开口与可进入废车厢南墙两门（x=hx−562 / hx−256，宽64）严格对齐，
          //   保留东侧上下客口与东端楼梯井口；中站仍为单节停放尺度。
          if (_isHub) _baseOpen = [[-562, 64], [-256, 64], [-128, 60], [128, 60], [256, 44]];
          const _openings = [..._baseOpen, ..._notchOffs.map((o) => [o, 80])].sort((a, b) => a[0] - b[0]);
          {
            const mRail = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
            const mRailGlass = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "coord2map/window_glass" };
            const _z0 = zF + _PH;
            const _rx0 = hx - HW + 36, _rx1 = hx + HW - 36;
            for (const _bs of [-1, 1]) {
              const _by = hy + _bs * (PF + 80);
              // 【R663 第三处修复】站台安全栏避让安全屋出口：
              //   实机 c1 终点门打开后，窗口玻璃栏板 y≈2757.64 横在门外约 41u，玩家跨完桥接台阶
              //   直接撞上栏板（碰撞停 y≈2781.67，z 已到平台 -721）。这里把落在安全屋南北墙外
              //   0~120u 门廊带内的栏杆线，在安全屋中心 x 处并入 120u 宽开口（门洞净宽 56，
              //   立柱落在门垛外），与车门/楼梯口一起按区间合并后切分栏板。
              const _rawOpen = _openings.map(([ox, ow]) => [hx + ox - ow / 2, hx + ox + ow / 2]);
              // 【R664】端头楼梯所在站台侧：安全栏在踏步口（80u，同既有楼梯井）同步开 80u 口，
              //   立柱由下方区间合并逻辑生成并压在开口两端，玩家上完踏步不会被玻璃栏板挡回。
              if (_stub && _bs === _stub.bs) {
                _rawOpen.push([_stub.cx - _notchHalf, _stub.cx + _notchHalf]);
              }
              for (const _r of _shelterRects) {
                const _scx = (_r.x0 + _r.x1) / 2;
                if (_scx < _rx0 || _scx > _rx1) continue;
                const _dS = _r.y0 - _by; // 栏杆线在安全屋南墙外（南墙 y0 比栏杆 y 大，正值向南出屋）
                const _dN = _by - _r.y1; // 栏杆线在安全屋北墙外（正值向北出屋）
                if ((_dS > -4 && _dS < 120) || (_dN > -4 && _dN < 120)) {
                  _rawOpen.push([_scx - 60, _scx + 60]);
                }
              }
              _rawOpen.sort((a, b) => a[0] - b[0]);
              const _openRanges = [];
              for (const [_a, _b] of _rawOpen) {
                const _last = _openRanges[_openRanges.length - 1];
                if (_last && _a <= _last[1] + 0.01) _last[1] = Math.max(_last[1], _b);
                else _openRanges.push([_a, _b]);
              }
              let _cur = _rx0;
              // 栏端立柱
              doc.box(_rx0, _by - 8, _z0, _rx0 + 14, _by + 8, _z0 + 52, mRail);
              doc.box(_rx1 - 14, _by - 8, _z0, _rx1, _by + 8, _z0 + 52, mRail);
              for (const [_g0, _g1] of _openRanges) {
                if (_g0 - _cur > 8) {
                  doc.box(_cur, _by - 2, _z0 + 2, _g0, _by + 2, _z0 + 40, mRailGlass);
                  doc.box(_cur, _by - 7, _z0 + 40, _g0, _by + 7, _z0 + 47, mRail);
                }
                // 开口两侧立柱（立柱压在栏板端头，不占开口净宽）
                doc.box(_g0 - 14, _by - 8, _z0, _g0, _by + 8, _z0 + 52, mRail);
                doc.box(_g1, _by - 8, _z0, _g1 + 14, _by + 8, _z0 + 52, mRail);
                _cur = _g1;
                stats.metroBarrierOpenings = (stats.metroBarrierOpenings || 0) + 1;
              }
              if (_rx1 - _cur > 8) {
                doc.box(_cur, _by - 2, _z0 + 2, _rx1, _by + 2, _z0 + 40, mRailGlass);
                doc.box(_cur, _by - 7, _z0 + 40, _rx1, _by + 7, _z0 + 47, mRail);
              }
              stats.metroBarrierSides = (stats.metroBarrierSides || 0) + 1;
            }
          }
          // 【R603-W1-M12】站台列车：官方 subwaycar_all_onetexture（hull X±256.4 / Y±59.6 / Z-2.1..156.3）。
          //   轨顶 zF+20，取 origin z=zF+46 让车厢地板面与月台面 zF+44 齐平（门区可跨入）。
          {
            const _trainCenters = _carsEff === 2 ? [hx - 270, hx + 270] : [hx];
            for (let _ti = 0; _ti < _trainCenters.length; _ti++) {
              const _tcx = _trainCenters[_ti];
              // 【R606】车厢模型半长 256.4 × 半宽 59.6，且 z 跨 -724..-566 与安全屋墙体/门洞重叠。
              //   命中安全屋（含 10u 净空）时不生成该节车：P1 单节车取消，P3 东端第二节取消、西端第一节保留。
              const _carHitShelter = _shelterRects.some((r) =>
                _tcx + 256.4 + 10 > r.x0 && _tcx - 256.4 - 10 < r.x1 &&
                hy + 59.6 + 10 > r.y0 && hy - 59.6 - 10 < r.y1);
              if (_carHitShelter) {
                stats.metroTrainSkippedForShelter = (stats.metroTrainSkippedForShelter || 0) + 1;
                continue;
              }
              const _trainTargetName = `metro_train_${_hallIdx + 1}_${_ti + 1}`;
              doc.entity("prop_dynamic", {
                model: opt.metroTrainModel,
                origin: `${r2(_tcx)} ${r2(hy)} ${r2(zF + 46)}`,
                // 【R603 连通修复 v2】solid 6→0：车厢模型半宽 59.6u 几乎塞满 120u 宽轨行区，
                //   实体碰撞会把站厅轨行区地面 NAV 切成两半并在车顶 z≈-564 生成孤岛
                //   （实测 44u 平台断流时主连通率只有 35.4%）。先保持无碰撞让轨行区 NAV 连续，
                //   车门/车体视觉保留；后续如需真实车体碰撞须做分段碰撞并留出乘降口通路。
                angles: "0 0 0", solid: "0", spawnflags: "256", skin: "0", modelscale: "1", disableshadows: "0",
                // spawnflags 256 = "Start with collision disabled"（base.fgd prop_dynamic_base）：
                //   solid 0 仍可能被 vbsp 当成碰撞体生成 NAV 障碍，加 256 双保险；楼梯也已避到车体两端。
                targetname: _trainTargetName,
              });
              stats.metroTrainCars = (stats.metroTrainCars || 0) + 1;
              // 【R684】记录列车锚点与模型包围盒（与官方 subwaycar_all_onetexture 实测一致）：
              //   末站官方终局链（TruckCheck 站台登车环带 / attr_rescue_vehicle / info_survivor_position）
              //   直接按末站列车实际位置推导，避免把坐标写死在 coord2map 后换种子即失配。
              stats.metroTrainAnchors = stats.metroTrainAnchors || [];
              stats.metroTrainAnchors.push({
                hall: _hallIdx + 1, car: _ti + 1, targetname: _trainTargetName,
                origin: [Number(r2(_tcx)), Number(r2(hy)), Number(r2(zF + 46))],
                bbox: [Number(r2(_tcx - 256.4)), Number(r2(hy - 59.6)), -724.1,
                       Number(r2(_tcx + 256.4)), Number(r2(hy + 59.2)), -565.6],
              });
            }
          }
          // 站厅细节（2026-11-20）：只上游戏自带模型 + 少量笔刷，控制笔刷数。
          // 长椅：默认两侧月台各 3 张，面朝轨道；可用 --metro-bench-* 换成末站 3 张室内大椅。
          // 【R603-W1】安全栏在 ±140，长椅后移到 PF+130=190，避免与栏板重叠（栏后净宽 404u）。
          const _benchOff = Math.min(PF + 130, HD - 120);
          const _benchY = [hy - _benchOff, hy + _benchOff].slice(0, opt.metroBenchSides);
          const _isLastHall = (stats.metroHalls || 0) === routePts.length - 1;
          // 【R603-Q4】枢纽站 B3 月台被折返梯/电梯/废车厢占用，原月台长椅由 buildMetroHub 的 B1/B2 长椅替代
          if (!_isHub && opt.metroBenchCount > 0 && _benchY.length > 0 && (!opt.metroBenchLastOnly || _isLastHall)) {
            // 排距不能超过站厅半宽：50m 图 HW≈300，450 排距会把第 3 张顶到墙外。
            // 按可用宽度自动夹紧，保证 3 张都落在月台内。
            const _maxSpacing = Math.max(100, ((HW - 100) * 2) / Math.max(1, opt.metroBenchCount - 1));
            const _spacing = Math.min(opt.metroBenchSpacing, _maxSpacing);
            // 【R603-Q5】官方地铁站室内椅 bench_indoor001a 的模型包围盒 z=[-19.9,18.5]（原点居中），
            //   落位只需抬 20u 即贴站台面；旧的公园木椅 bench001（z=[-1,47.4]）仍保留 30u 的兼容抬升。
            const _benchLift = /bench_indoor001a/.test(opt.metroBenchModel) ? 20 : 30;
            // 【R664】楼梯井/端头踏步占位表：既有 ±650 楼梯井与 R664 端头楼梯都会把月台挖开，
            //   原先 +620 的长椅（x 半宽 70）正压在 +650 井口上方，视觉悬空；现统一检测并把压井长椅
            //   向站厅中心平移 105u 到 ±515（包络外边 585 / 445，距井口立柱 596 仍有 11u 净距），
            //   保留长椅数量与掩体密度；只有平移后仍冲突才跳过并计数。
            //   【R664 末站】端头楼梯同侧（_stub.bs 侧）的 +620 外椅不再平移：该位置改作候车行李角，
            //   避免行李与平移后外椅互相冲突，仅本站该侧少 1 张外椅（其余长椅全部保留）。
            const _benchStairRects = [];
            for (const [_na, _nb] of _notchSpans) {
              for (const _bs2 of [-1, 1]) {
                const _ry0 = Math.min(hy + _bs2 * PF, hy + _bs2 * _notchOuter);
                const _ry1 = Math.max(hy + _bs2 * PF, hy + _bs2 * _notchOuter);
                _benchStairRects.push([_na - 6, _ry0 - 6, _nb + 6, _ry1 + 6]);
              }
            }
            if (_stub) {
              const _ry0 = Math.min(hy + _stub.bs * PF, hy + _stub.bs * _notchOuter);
              const _ry1 = Math.max(hy + _stub.bs * PF, hy + _stub.bs * _notchOuter);
              _benchStairRects.push([_stub.x0 - 6, _ry0 - 6, _stub.x1 + 6, _ry1 + 6]);
            }
            for (let _si = 0; _si < _benchY.length; _si++) {
              const by = _benchY[_si];
              for (let _bi = 0; _bi < opt.metroBenchCount; _bi++) {
                const _off = (_bi - (opt.metroBenchCount - 1) / 2) * _spacing;
                let bx = hx + _off;
                // 【R606】长椅包络约 140×220u（yaw90 后世界 X 半宽 70 / Y 半长 110）：
                //   原 P1 中间那张正落在安全屋南墙门洞上（bench_2_1_2），北侧同位置已被 insideSolid 删除；
                //   现按安全屋矩形显式跳过南北两张，使两侧各保留 2 张对称长椅，门洞与室内完全净空。
                const _benchHitShelter = (tx, ty) => _shelterRects.some((r) =>
                  tx + 70 > r.x0 - 6 && tx - 70 < r.x1 + 6 && ty + 110 > r.y0 - 6 && ty - 110 < r.y1 + 6);
                if (_benchHitShelter(bx, by)) {
                  stats.metroBenchSkippedForShelter = (stats.metroBenchSkippedForShelter || 0) + 1;
                  continue;
                }
                // 【R664】压住楼梯井/端头踏步的长椅先向站厅中心平移到 ±515；平移后仍冲突才跳过
                const _hitStair = (tx, ty) => _benchStairRects.some(([x0, y0, x1, y1]) =>
                  tx + 70 > x0 && tx - 70 < x1 && ty + 110 > y0 && ty - 110 < y1);
                if (_hitStair(bx, by)) {
                  // 【R664 末站】端头楼梯同侧的 +620 外椅位置改作候车行李角（见下方 _clX 挪位），
                  //   不再平移，直接跳过并单独计数；其余冲突长椅按 105u 向站厅中心平移。
                  const _onStubSide = _stub && ((_stub.bs < 0 && by < hy) || (_stub.bs > 0 && by > hy));
                  if (_onStubSide && _off > 0) {
                    stats.metroBenchSkippedForStub = (stats.metroBenchSkippedForStub || 0) + 1;
                    continue;
                  }
                  const _shift = _off >= 0 ? -105 : 105;
                  const _nx = bx + _shift;
                  if (!_hitStair(_nx, by) && !_benchHitShelter(_nx, by)) {
                    bx = _nx;
                    stats.metroBenchNudgedForStairs = (stats.metroBenchNudgedForStairs || 0) + 1;
                  } else {
                    stats.metroBenchSkippedForStairs = (stats.metroBenchSkippedForStairs || 0) + 1;
                    continue;
                  }
                }
                doc.entity("prop_dynamic", {
                  model: opt.metroBenchModel,
                  // 月台面是 zF+_PH；原点抬高 _benchLift 避免被道具兜底的 insideSolid 当成“埋在月台里”删掉。
                  origin: `${r2(bx)} ${r2(by)} ${r2(zF + _PH + _benchLift)}`,
                  angles: opt.metroBenchAngles || `0 ${by < hy ? 90 : 270} 0`,
                  solid: "0", skin: "0", modelscale: String(opt.metroBenchScale),
                  // 【R603-Q5 修正】原用 stats.metroHalls+1，首站尚未计入总数导致 targetname 出现 metro_bench_NaN
                  targetname: `metro_bench_${_hallIdx + 1}_${_si + 1}_${_bi + 1}`,
                  disableshadows: "1",
                });
                stats.metroBenches = (stats.metroBenches || 0) + 1;
              }
            }
            // 【R603-Q5 候车区行李角 + R607 瘦身】原版用官方 luggage_pile1.mdl（包围盒 188×158×120u，十几件行李堆成一坨）
            //   在 3m 外候车视角像“悬空垃圾山”（见 R606 c2 H3_01_f 证据），且 disableshadows=1 无落影。
            //   R607 改为 5 件单件行李（1.7~2.5m 尺度）自然散放成一组撤离遗留物：2 只立式箱 luggage1 + 3 只倒放箱
            //   luggage2/3/4 + 2 只纸箱；z 偏移按 MDL 头部 hull_min.z 校底（luggage1=0 / luggage2=2 / luggage3=3 /
            //   luggage4=1 / box01=2 / box04=13），统一开阴影（disableshadows=0）；仍 prop_dynamic solid=0 不挡 NAV。
            //   位置固定在相邻两张长椅的间隙（x=hx+_spacing/2，间距 620u 留 480u 空档）、长椅后侧 y=_benchOff+55。
            // 【R664】若候车行李角正落在端头楼梯顶口（c2/c3 的 hx+310 恰在本站端头踏步右侧），
            //   整组在右侧长椅间隙内微移到 hx+380（x 包络 hx+294..hx+472）：距端头楼梯槽 ≥20u、
            //   距既有 +650 井口立柱 ≥124u；同侧 +620 外椅已让位，不再与长椅冲突。
            let _clX = hx + _spacing * 0.5;
            if (_stub && Math.abs(_clX - _stub.cx) < 160) _clX = hx + 380;
            const _clY = hy + ((_hallIdx % 2 === 0) ? 1 : -1) * Math.min(HD - 115, _benchOff + 55);
            const _clFloor = zF + _PH;
            const _clProps = [
              // [模型, dx, dy, dz（模型底面到站台面的贴合偏移）, yaw 基准, 缩放]
              ["models/props_unique/airport/luggage1.mdl", -86, 8, 0, 25, 0.95],
              ["models/props_unique/airport/luggage1.mdl", -50, -24, 0, 160, 0.85],
              ["models/props_unique/airport/luggage2.mdl", -10, 20, 2, 115, 0.95],
              ["models/props_unique/airport/luggage3.mdl", 44, -8, 3, 75, 1.0],
              ["models/props_unique/airport/luggage4.mdl", 84, 26, 1, 320, 1.0],
              ["models/props/cs_office/cardboard_box01.mdl", 18, -42, 2, 25, 0.85],
              ["models/props_junk/cardboard_box04.mdl", 92, -24, 13, 320, 0.9],
            ];
            for (let _ci = 0; _ci < _clProps.length; _ci++) {
              const [mdl, dx, dy, dz, yaw0, sc] = _clProps[_ci];
              // 用站号+序号派生 ±14° 的固定偏转，不消耗 rng 流，避免打乱后续随机杂物与摆位
              const _yawJit = ((_hallIdx * 13 + _ci * 11) % 29) - 14;
              doc.entity("prop_dynamic", {
                model: mdl,
                origin: `${r2(_clX + dx)} ${r2(_clY + dy)} ${r2(_clFloor + dz)}`,
                angles: `0 ${yaw0 + _yawJit} 0`,
                solid: "0", skin: "0", modelscale: String(sc),
                disableshadows: "0", targetname: "metro_wait_luggage",
              });
              stats.metroWaitLuggage = (stats.metroWaitLuggage || 0) + 1;
            }
          }
          // 站厅后续细节（垃圾桶/柱列/闸机等）在下面继续生成。
          // 垃圾桶：四个角（枢纽站东南角被电梯井占用，统一改由 buildMetroHub 摆放）
          if (!_isHub) for (const [zx, zy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
            const px = hx + zx * (HW - 200), py = hy + zy * (HD - 200);
            doc.entity("prop_static", {
              model: "models/props_urban/garbage_can002.mdl",
              origin: `${r2(px)} ${r2(py)} ${r2(zF + _PH)}`,
              angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", disableshadows: "1",
            });
          }
          // 站厅柱列（修正 56）：6 根八边形柱撑到吊顶。
          // 之前只有四角四根，站在月台中间根本看不到柱子，大厅空得像仓库。
          // 柱高只到吊顶（zF+300），不戳穿天花板。
          // 【R603-Q4】枢纽站柱列改为贯穿 B3→B2→B1 撑到结构顶 zC（原只到 zF+300，会戳进 B2 楼厅 76u）
          const _colTop = _isHub ? zC : _ceilZ;
          // 【R609 安全屋圆柱清理】coord2map.mjs 的 carveRoomInterior 只切六面轴对齐墙体笔刷，切不到八边形柱（prism）。
          //   c3 末站西北角柱 (hx−460, hy+HD−170) 的 AABB 落在终点安全屋 H3_03 外框/内净空以内，实拍左右/后向边缘露出
          //   白瓷砖圆柱边沿（R606/R607/R608 既有）。这里用柱外接八边形 AABB（半径 30·cos22.5°≈27.72）与安全屋
          //   外框 ±200 相交判定跳过整根柱：c3 末站跳 1 根（剩 5 根），c1/c2 最近柱距外框 13.9u/23.8u 不命中，几何逐字节不变。
          const _colR = 30 * Math.cos(Math.PI / 8);
          const _colHitShelter = (cx, cy) => _shelterRects.some((r) =>
            cx + _colR > r.x0 && cx - _colR < r.x1 && cy + _colR > r.y0 && cy - _colR < r.y1);
          const _colBuilt = [];
          for (const cxOff of [-460, 0, 460]) {
            for (const cyOff of [-(HD - 170), HD - 170]) {
              if (_colHitShelter(hx + cxOff, hy + cyOff)) {
                stats.metroColumnSkippedForShelter = (stats.metroColumnSkippedForShelter || 0) + 1;
                continue;
              }
              doc.prism(_octPts(hx + cxOff, hy + cyOff, 30), zF + _PH, _colTop, mWall);
              _colBuilt.push([hx + cxOff, hy + cyOff]);
            }
          }
          // 【R660】普通单层站：在柱顶加“两纵三横”清水混凝土主梁 + 八边形柱帽。
          //   梁仅位于 z=ceilZ-36..ceilZ 高空，梁底到可走月台面净空 264u；柱网本身不改，
          //   安全屋切段由 helper 自动完成，_structCutRects 供下方灯槽/风管断开避让。
          let _structCutRects = [];
          if (!_isHub) {
            const _frameRes = metroBuildStructuralFrame({
              doc, octPts: _octPts, stats, hx, hy, HW, HD, zTop: _ceilZ,
              existingCols: _colBuilt, holes: [], shelterRects: _shelterRects,
              levelTag: `hall_${_hallIdx + 1}`,
            });
            _structCutRects = _frameRes.footprints;
          }
          // 【修正 66】站厅杂物：行李堆 / 交通锥 / 木托盘 / 塑料箱 / 高速护栏桶。
          // 上一版的站厅"干净得像刚开业"，地铁真正的味道是"人撤离过"——地上必有行李和杂物。
          // 全部落在月台面上（zF+96），靠轨道内侧到墙之间随机分布，两个厅各 10 件。
          {
            const _junk = [
              // 【R607】移除 188×158×120u 的 luggage_pile1 巨堆（视觉像垃圾山且与站厅尺度不符），
              //   改由 luggage1/2/3/4 单件行李组成随机散落撤离物；仍 8 种类型保持抽样分布不变。
              "models/props_unique/airport/luggage1.mdl",
              "models/props_unique/airport/luggage2.mdl",
              "models/props_unique/airport/luggage3.mdl",
              "models/props_unique/airport/luggage4.mdl",
              "models/props_fortifications/orange_cone001_reference.mdl",
              "models/props/de_prodigy/wood_pallet_01.mdl",
              "models/props_junk/plasticcrate01a.mdl",
              "models/props_urban/highway_barrel001.mdl",
            ];
            for (let q = 0; q < 10; q++) {
              const s2 = (q % 2) ? 1 : -1;
              // 【R603-W3-M20/M21】末站东侧留出功能房区，杂物 x 上限收到 HW−260；闸机排 x=hx+120±延伸带内跳过。
              const _jLast = _hallIdx === routePts.length - 1;
              const _jSpan = _jLast ? HW - 260 : HW - 200;
              const px = hx + (rng() * 2 - 1) * _jSpan;
              // 【R603-W1】杂物带随月台内收改到 PF+180（安全栏 147 之外）..HD−120；柱列在 HD−170 仍需避让。
              const py = hy + s2 * (PF + 180 + rng() * Math.max(40, HD - PF - 300));
              if (Math.abs(py - (hy + s2 * (HD - 170))) < 70) continue;   // 别和柱子重叠
              if (Math.abs(px - (hx - 280)) < 78 && Math.abs(py - hy) > 150) continue; // 避开西侧闸机排
              // 【R603 连通修复 v4】避开所有月台内嵌楼梯井（±650±40，y∈PF..PF+144 及上方净空）。
              if (_notchSpans.some(([na, nb]) => px > na - 35 && px < nb + 35 && Math.abs(py - hy) < _notchOuter + 55)) continue;
              // 【R603-Q4】枢纽站避开折返梯洞口（两组）、电梯井与北侧废车厢占位，防止杂物埋进楼梯/车体
              if (_isHub && (
                (px > hx + 120 && px < hx + 466 && py > hy + 105 && py < hy + 395) ||
                (px > hx - 556 && px < hx - 210 && py > hy - 395 && py < hy - 105) ||
                (px > hx + 486 && px < hx + 794 && py > hy - 494 && py < hy - 186) ||
                (px > hx - 740 && px < hx - 160 && py > hy + 185 && py < hy + 395) ||
                // 【R629-M26】避开新增南侧废车厢占位，防止杂物埋进车体
                (px > hx - 740 && px < hx - 160 && py > hy - 395 && py < hy - 185)
              )) continue;
              // 【R606】站厅随机杂物（托盘/塑料箱/纸箱等）不得落进安全屋或贴墙遮门；按安全屋外扩 90u 跳过。
              if (_shelterRects.some((r) => px > r.x0 - 90 && px < r.x1 + 90 && py > r.y0 - 90 && py < r.y1 + 90)) {
                stats.metroJunkSkippedForShelter = (stats.metroJunkSkippedForShelter || 0) + 1;
                continue;
              }
              const _jm = _junk[q % _junk.length];
              // 【R603-W0 收尾】airport/luggage1/3 在 vbsp 报「必须用动态实体」并被删除：
              //   行李类统一改 prop_dynamic + solid 0，既消掉编译报错也保留站厅撤离氛围。
              const _jdyn = /airport\/luggage/.test(_jm);
              const _jcls = _jdyn ? "prop_dynamic" : propEntity(_jm);
              doc.entity(_jcls, {
                model: _jm,
                origin: `${r2(px)} ${r2(py)} ${r2(zF + _PH)}`,
                angles: `0 ${Math.round(rng() * 360)} 0`,
                solid: _jdyn ? "0" : (isPhysicsOnly(_jm) ? "6" : "2"), skin: "0",
                // 【R607】站厅随机杂物统一开阴影（原 disableshadows=1 让单件行李/纸箱无落影，像贴图浮在地面）
                disableshadows: "0", targetname: "station_junk",
              });
            }
          }
          // 【R603-W3-M20】闸机阵列规范化：南北月台各 1 排 × 3 台（共 6 台/厅），
          //   机身 30×90×105，机间净通道 40u（1.0 m），外侧留 36u 靠墙通道（>玩家 32u 碰撞宽）；
          //   y 中心 ±210/±340/±470 → 机身边缘 [165,255][295,385][425,515]，通道 255..295、385..425。
          // 【R603-Q4】枢纽站 B3 不再设低矮闸机排（会与西侧折返梯冲突），闸机统一移至 B1 站厅层（更符合真实进站流线）
          if (!_isHub) {
            const _mtl = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
            const _gls = { top: "glass/urban_glass_03", side: "glass/urban_glass_03", bottom: "glass/urban_glass_03" };
            // 【R603 连通修复 v4】闸机排从 x=hx+120 移到西侧 x=hx−280：北门洞 x=hx±120 完全腾空，
            //   也不再压 P0 北侧外圈大地面入口、P3 功能房（x≥615）与安全屋（P1 x±200，闸机 x−295..−265 在外）。
            const _gateYs = [210, 340, 470, -210, -340, -470];
            const _gateX = hx - 280;
            for (const _gy of _gateYs) {
              doc.box(_gateX - 15, hy + _gy - 45, zF + _PH, _gateX + 15, hy + _gy + 45, zF + _PH + 105, _mtl);
              doc.box(_gateX - 18, hy + _gy - 48, zF + _PH + 105, _gateX + 18, hy + _gy + 48, zF + _PH + 113, _gls);
              stats.metroGates = (stats.metroGates || 0) + 1;
            }
          }
          // 【修正 75】站厅补"售票机排 + 竖向导视牌" —— 闸机有了、售票机没有，
          // 站厅还是像个空仓库。售票机用笔刷拼（游戏里没有现成 mdl），
          // 机身金属 + 正面一块玻璃当屏幕 + 一台一盏小灯，夜里能看出"还在通电"。
          {
            const _mtl2 = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
            const _scr = { top: "glass/urban_glass_03", side: "glass/urban_glass_03", bottom: "glass/urban_glass_03" };
            // 【R603 连通修复 v4】TVM 从北门中央分列到门洞两侧：西组 -640/-560，东组 380/460/540；
          //   北门洞 x=hx±120 与门内外通路彻底腾空；机身高度从 150 收到 105（顶 zF+149），
          //   不再顶住墙面玻璃灯箱下沿 zF+150；东组最右 x+575 < P3 功能房西墙 x+615，留 40u。
          const _tvY = hy + HD - 90;                 // 贴北墙内侧
          // 【R603-Q4】枢纽站北侧月台被废车厢占用、售票机沟槽移到 B1 站厅，B3 原 5 台 TVM 不再生成
          const _tvmOffs = _isHub ? [] : [-640, -560, 380, 460, 540];
          for (const _to of _tvmOffs) {
            const _tx = hx + _to;
            doc.box(_tx - 35, _tvY - 28, zF + _PH, _tx + 35, _tvY + 28, zF + _PH + 105, _mtl2);
            // 屏幕：正面（朝厅内，y 小的一侧）贴一块 2 厚的玻璃
            doc.box(_tx - 26, _tvY - 30, zF + _PH + 72, _tx + 26, _tvY - 28, zF + _PH + 96, _scr);
            doc.entity("light", {
              origin: `${r2(_tx)} ${r2(_tvY - 70)} ${r2(zF + _PH + 110)}`,
              _light: "190 225 255 90", _distance: "260",
            });
          }
          stats.metroTicketMachines = (stats.metroTicketMachines || 0) + _tvmOffs.length;
          }
          // 【R603-W3-M21】末站东侧功能房 2 间（车控室 / 设备间）：180×160u 净空（外皮 172×200u），
          //   西墙开 90×90u 观察窗（coord2map/window_glass），朝厅侧墙开 56u 净门洞 + prop_door_rotating
          //   （door_interior_112_01，高 111.6u 正好进 112u 门洞），室内补 1 盏灯；不动站厅外墙/不改 nav 主干。
          if (_hallIdx === routePts.length - 1) {
            const _rxA = hx + HW - 172;              // 房间西墙外皮 x=615
            const _rxB = hx + HW;                    // 贴站厅东墙内皮 x=787
            const _rcx = hx + HW - 86;               // 门洞/房间中心 x=701
            const _z0 = zF + _PH, _z1 = _ceilZ;
            const _mGlRoom = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "coord2map/window_glass" };
            for (const _rd of [{ yc: 370, y0: 270, y1: 470, door: "s" }, { yc: -370, y0: -470, y1: -270, door: "n" }]) {
              const _ry0 = hy + _rd.y0, _ry1 = hy + _rd.y1;
              const _gwy0 = hy + _rd.yc - 45, _gwy1 = hy + _rd.yc + 45;
              // 西墙（观察窗 y=yc±45，z=z0+100..+190）
              doc.box(_rxA, _ry0, _z0, _rxA + 10, _ry1, _z0 + 100, mWall);
              doc.box(_rxA, _ry0, _z0 + 190, _rxA + 10, _ry1, _z1, mWall);
              doc.box(_rxA, _ry0, _z0 + 100, _rxA + 10, _gwy0, _z0 + 190, mWall);
              doc.box(_rxA, _gwy1, _z0 + 100, _rxA + 10, _ry1, _z0 + 190, mWall);
              doc.box(_rxA + 3, _gwy0, _z0 + 100, _rxA + 7, _gwy1, _z0 + 190, _mGlRoom);
              // 门墙（A 在南墙 y0..y0+10；B 在北墙 y1−10..y1），门洞 x=rcx±28 净宽 56、高 112
              const _dy0 = _rd.door === "s" ? _ry0 : _ry1 - 10;
              const _dy1 = _dy0 + 10;
              const _dw0 = _rcx - 28, _dw1 = _rcx + 28;
              doc.box(_rxA, _dy0, _z0, _dw0, _dy1, _z1, mWall);
              doc.box(_dw1, _dy0, _z0, _rxB, _dy1, _z1, mWall);
              doc.box(_dw0, _dy0, _z0 + 112, _dw1, _dy1, _z1, mWall);
              // 另一侧整墙
              if (_rd.door === "s") doc.box(_rxA, _ry1 - 10, _z0, _rxB, _ry1, _z1, mWall);
              else doc.box(_rxA, _ry0, _z0, _rxB, _ry0 + 10, _z1, mWall);
              // 旋转门（默认门宽沿 Y，yaw 90 后沿 X 放进东西向门墙）
              doc.entity("prop_door_rotating", {
                model: "models/props_downtown/door_interior_112_01.mdl",
                origin: `${r2(_rcx)} ${r2((_dy0 + _dy1) / 2)} ${r2(_z0 + 1)}`,
                angles: "0 90 0", spawnflags: "0",
                targetname: `metro_room_door_${_hallIdx + 1}_${_rd.door}`,
              });
              // 室内灯（观察窗透出微光，让房间“有在用”）
              doc.entity("light", {
                origin: `${r2(_rcx)} ${r2(hy + _rd.yc)} ${r2(zF + 230)}`,
                _light: "220 235 255 110", _distance: "500",
              });
              stats.metroRooms = (stats.metroRooms || 0) + 1;
            }
          }
          // 【R603-Q4】以下 A 段 B3 吊顶/墙顶件全部按旧吊顶 zF+300 设计；枢纽站净高压到 160u 后由 buildMetroHub 统一重建
          if (!_isHub) {
          // 竖向导视牌：月台两端各一块，双面，顶上一盏小灯（地铁里最认得出的"出口/站台"牌）
          {
            // 【R603-W1-M14】竖向导视牌改用线路色带色块（蓝/橙分别对应 1/2 号线），不再贴 shopfront 卷帘门。
          //   每厅四角各一块，顶部小灯保留。
          for (const sx of [-1, 1]) {
              for (const sy of [-1, 1]) {
                const _sv = { top: "metal/metalwall003a", side: sy < 0 ? "coord2map/metro_line_a" : "coord2map/metro_line_b", bottom: "metal/metalwall003a" };
                // 【R603-W3-M21】末站东侧两间功能房占 x=615..787、y=±270..470，东侧两块导视牌内移到 HW−260。
                const _sx = hx + (sx > 0 && _hallIdx === routePts.length - 1 ? HW - 260 : sx * (HW - 130));
                const _sy2 = hy + sy * (HD - 120);
                doc.box(_sx - 6, _sy2 - 40, zF + 300 - 250, _sx + 6, _sy2 + 40, zF + 300 - 20, _sv);
                doc.entity("light", {
                  origin: `${r2(_sx)} ${r2(_sy2)} ${r2(zF + 300 - 270)}`,
                  _light: "255 240 210 70", _distance: "200",
                });
              }
            }
            stats.metroGuideSigns = (stats.metroGuideSigns || 0) + 4;
          }
          // 【修正 80】站名牌 + 吊顶风管 + 墙面海报框。
          // 站厅真正"不像地铁"的地方是：没有可读的站名、没有管线、墙上光秃秃。
          {
            // 【R603-W1-M14】站名牌改可读站名灯箱（蓝底白字中英站名，1..4 站对应 Metro 线路四站）。
            const _nm = { top: "metal/metalwall003a", side: _snMat, bottom: "metal/metalwall003a" };
            // 站名牌：南北墙各一块 760×16×120，挂在闸机上方；补两根吊杆避免浮空。
            // 【R607 安全屋蓝条修复】终点安全屋中心=末站中心沿 route 末段外推 320u，北墙站名牌（y=hy+HD-222、
            //   x=hx±380）在 c1/c3 恰好擦进安全屋室内净空 ±182：coord2map carveRoomInterior 会把穿入空气盒的
            //   部分切掉，却留下板顶 2u 残边从安全屋吊顶下沿露蓝条（R606 c1/c3 H3_03 实拍已见，c2 北牌与净空错开 9.5u 未中）。
            //   这里用内净空矩形 ±182 + 2u 容差判断，命中则整组跳过该侧牌面/两根吊杆/补光灯，避免任何残片入镜。
            let _nameBoards = 0;
            for (const _sy3 of [-1, 1]) {
              const _wy = hy + _sy3 * (HD - 222);
              const _nameBoardHitShelter = _shelterRects.some((r) =>
                hx + 380 > r.ix0 - 2 && hx - 380 < r.ix1 + 2 &&
                _wy + 8 > r.iy0 - 2 && _wy - 8 < r.iy1 + 2);
              if (_nameBoardHitShelter) {
                stats.metroNameBoardSkippedForShelter = (stats.metroNameBoardSkippedForShelter || 0) + 1;
                continue;
              }
              doc.box(hx - 380, _wy - 8, zF + 300 - 160, hx + 380, _wy + 8, zF + 300 - 40, _nm);
              for (const _rx of [-300, 300]) {
                doc.box(hx + _rx - 4, _wy - 4, zF + 260, hx + _rx + 4, _wy + 4, _ceilZ, mMet);
              }
              doc.entity("light", {
                origin: `${r2(hx)} ${r2(hy + _sy3 * (HD - 320))} ${r2(zF + 300 - 90)}`,
                _light: "230 240 255 110", _distance: "420",
              });
              _nameBoards++;
            }
            // 吊顶风管：沿两侧月台上方各一条 36×36 的镀锌风管（metal_corrugated03a）
            // 【R660】主梁落地后风管改走“梁下悬吊”并内收 40u：管顶贴梁底 z=ceilZ-36，
            //   与柱列/纵梁留出净距，不再穿柱穿梁；每 460u 一根 6×6 吊杆回到顶板。
            const _duct = { top: "metal/metal_corrugated03a", side: "metal/metal_corrugated03a", bottom: "metal/metal_corrugated03a" };
            const _ductTopZ = _ceilZ - 36;
            let _ductHangers = 0;
            for (const _dy of [-1, 1]) {
              const _yy = hy + _dy * (HD - 110);
              // 【R603-W3-M21】末站东侧两间功能房占 x≥615，风管提前在 HW−200 收口避免穿房间。
              const _ductEnd = (_hallIdx === routePts.length - 1) ? HW - 200 : HW - 40;
              doc.box(hx - HW + 40, _yy - 18, _ductTopZ - 36, hx + _ductEnd, _yy + 18, _ductTopZ, _duct);
              for (const _hxo of [-690, -230, 230, 690]) {
                if (Math.abs(_hxo) > HW - 70) continue;
                doc.box(hx + _hxo - 3, _yy - 3, _ductTopZ, hx + _hxo + 3, _yy + 3, _ceilZ, mMet);
                _ductHangers++;
              }
            }
            stats.metroDuctHangers = (stats.metroDuctHangers || 0) + _ductHangers;
            // 【R603-W1-M14】墙面海报框：每面墙 2 块（x=hx±290，避开中央检修门与 ±397..697 玻璃灯箱），
            //   88×10×166 竖版，贴 metro_poster_a/_b；原 _pk*520（±1040）实际悬在站厅墙外，已修。
            let _posterN = 0;
            for (const _py of [-1, 1]) {
              for (const _pxo of [-290, 290]) {
                const _px = hx + _pxo;
                const _y0p = hy + _py * (HD - 41), _y1p = hy + _py * (HD - 31);
                const _pm = ((_pxo > 0) !== (_py > 0)) ? "coord2map/metro_poster_a" : "coord2map/metro_poster_b";
                doc.box(_px - 44, Math.min(_y0p, _y1p), zF + 120, _px + 44, Math.max(_y0p, _y1p), zF + 286,
                  { top: "metal/metalwall003a", side: _pm, bottom: "metal/metalwall003a" });
                _posterN++;
              }
            }
            stats.metroNameBoards = _nameBoards; stats.metroDucts = 2; stats.metroPosters = _posterN;
          }
          // 【修正 82】站厅"生活物件"：售货机 2 台 + 电话亭 1 座 + 站区图牌 1 块。
          // 实拍 metro43_b 里站厅还是"墙 + 柱 + 灯"，缺的是人撤离后留下的日常设备。
          {
            for (const _vz of [-1, 1]) {
              doc.entity("prop_static", {
                model: "models/props_office/vending_machine01.mdl",
                origin: `${r2(hx - HW + 80)} ${r2(hy + _vz * 210)} ${r2(zF + _PH)}`,
                angles: `0 180 0`, solid: "2", skin: "0", disableshadows: "1",
              });
            }
            // 【R603-W3-M21】末站东侧功能房占用 x=615..787、y=270..470，电话亭移到西侧 y=−320 避开房门。
            const _pbLast = _hallIdx === routePts.length - 1;
            doc.entity("prop_static", {
              model: "models/props_equipment/phone_booth_indoor.mdl",
              origin: `${r2(_pbLast ? hx - HW + 110 : hx + HW - 90)} ${r2(_pbLast ? hy - 320 : hy + 250)} ${r2(zF + _PH)}`,
              angles: `0 ${_pbLast ? 90 : 270} 0`, solid: "2", skin: "0", disableshadows: "1",
            });
            // 【R603-W1-M14】站区图牌改贴 coord2map/metro_map，并移到西墙（x=hx−HW 内侧面）：
            //   原位置 y=HD−120 正好藏在北侧售票机机身后面（完全不可见），现挂西墙 y=hy+170..+370、zF+140..280，
            //   避开西墙中央检修门（±120）与玻璃灯箱；背后补一盏小灯。
            const _mapX = hx - HW;
            doc.box(_mapX + 4, hy + 170, zF + 140, _mapX + 14, hy + 370, zF + 280,
              { top: "metal/metalwall003a", side: "coord2map/metro_map", bottom: "metal/metalwall003a" });
            doc.entity("light", {
              origin: `${r2(_mapX + 70)} ${r2(hy + 270)} ${r2(zF + 210)}`,
              _light: "225 235 255 80", _distance: "260",
            });
            stats.metroVending = 2; stats.metroPhoneBooth = 1;
          }
          // 自动售货机：两侧月台端头各一台，贴墙摆（游戏自带模型 props_office/vending_machine01）
          // 【修正 60】原来 y 偏移 250 < 月台内侧 267，等于摆在轨道沟里 —— 挪到月台内 HD-110。
          // 【R603-W3-M21】末站东侧两间功能房占用该位置，跳过东侧角机（西墙两台售货机已在上面生成）。
          if (_hallIdx !== routePts.length - 1) {
            for (const s of [1, -1]) {
              doc.entity("prop_static", {
                model: "models/props_office/vending_machine01.mdl",
                origin: `${r2(hx + s * (HW - 90))} ${r2(hy + s * (HD - 110))} ${r2(zF + _PH)}`,
                angles: `0 ${s > 0 ? 180 : 0} 0`, solid: "2", skin: "0", disableshadows: "1",
              });
            }
          }
          // 【修正 66】四角上部补光：9 盏灯全在 zF+250 以下，墙体 zF+300 以上与吊顶边缘
          // 没有直接光，实拍 metro30_c 顶部那条黑带就是这片完全无光的交界。补 4 盏到 zF+330。
          for (const [ux2, uy2] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
            doc.entity("light", {
              origin: `${r2(hx + ux2 * (HW - 200))} ${r2(hy + uy2 * (HD - 200))} ${r2(zF + 330)}`,
              _light: "170 190 215 170", _distance: "1100", _lightHDR: "-1 -1 -1 1",
            });
          }
          // 【R563 第八轮·厅角壁灯】四角再补 4 盏低位壁灯（zF+210，170 亮 / 480 距，贴角 110u）：
          //   metro_c2 的 D2_l(4912.5,4787.5,-608) 朝北墙打在「墙面海报框」(hx+520, hy+HD-41, 140×10×190) 上
          //   mean 33.78（c1 第七轮 D4_l 同一位置 32.97）：上面那 4 盏 zF+330 角灯被 y=hy±(HD-150) 的
          //   吊顶风管挡住（射线 4696→4857 在 y=4747 处 z=-487 落在风管 -510..-474 内）。
          //   这 4 盏放到风管以下（zF+210=-558），专照四角墙面/海报框。
          for (const [ux3, uy3] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
            doc.entity("light", {
              origin: `${r2(hx + ux3 * (HW - 110))} ${r2(hy + uy3 * (HD - 110))} ${r2(zF + 210)}`,
              _light: "235 240 255 170", _distance: "480",
            });
          }
          // 墙面广告灯箱（四面各两块，贴在墙内侧）+ 一盏小灯给一点反光
          // 高度也压到吊顶以下（zF+210..330），否则会戳穿吊顶
          // 【R603-M04】删除 N/S 墙 _adMat（shopfront）广告盒：它们与南北实墙玻璃灯箱 x/z 重叠且会 z-fight，
          //   对应暖光补光已上移到玻璃灯箱中心 zF+220；东西墙广告不动。
          // 【R603-W1-M14】吊牌（导轨上方两侧各一块）改蓝底导向牌：520×20×60 的 ±Y 长面正好 8.67:1，
        //   与 1024×128 导向贴图匹配；底面也贴导向面，仰视时是蓝色而非黑块。
          const _hangMat = { top: "metal/metalwall003a", side: "coord2map/metro_sign_direction", bottom: "coord2map/metro_sign_direction" };
          for (const s of [1, -1]) {
            // 【R606 安全屋灯害剔除】站厅中央的悬挂导向牌与底部 2 盏补光灯正好跨进相邻安全屋（H2 出生屋
            //   居中、H3 终点屋偏东北）：白瓷砖改后 4 盏 150 亮补光把 400u 小屋打到过曝。这里按安全屋
            //   禁区剪掉重叠牌面及补光，保留未重叠的另一侧吊牌。
            const _hsY = hy + s * 170;
            const _hangHitShelter = _shelterRects.some((r) =>
              hx + 260 > r.x0 - 8 && hx - 260 < r.x1 + 8 &&
              _hsY + 10 > r.y0 - 8 && _hsY - 10 < r.y1 + 8);
            if (_hangHitShelter) {
              stats.metroHangSignSkippedForShelter = (stats.metroHangSignSkippedForShelter || 0) + 1;
              continue;
            }
            doc.box(hx - 260, hy + s * 170 - 10, zF + 180, hx + 260, hy + s * 170 + 10, zF + 240, _hangMat);
            // 【修正 66】补两根吊杆：原来 520×20×60 的白盒是"悬空浮着的"，实拍像浮空箱子
            doc.box(hx - 230, hy + s * 170 - 4, zF + 240, hx - 222, hy + s * 170 + 4, _ceilZ, mMet);
            doc.box(hx + 222, hy + s * 170 - 4, zF + 240, hx + 230, hy + s * 170 + 4, _ceilZ, mMet);
            // 【修正 70】黑带真身找到了：就是这块吊牌的**下表面**。
            // 几何反查：吊牌 y 267..287，机位 y=330 → 正前方 43~63；底面 z=-588，比眼高 22，
            // 俯视 -4° 时正好落在画面上方 ~8° 的一条带上，520 长比视野还宽 → 横贯全屏。
            // 而所有灯都在它上面和两侧，底面朝下永远吃不到直接光 → 纯黑。
            // 之前改吊顶厚度/材质/补光全无效，就是因为改的根本不是它。
            // 修法：在吊牌正下方补一盏小灯，把底面照亮，顺带变成"会发光的站名吊牌"。
            doc.entity("light", {
              origin: `${r2(hx - 150)} ${r2(hy + s * 170)} ${r2(zF + 174)}`,
              _light: "255 242 214 150", _distance: "420", _lightHDR: "-1 -1 -1 1",
            });
            doc.entity("light", {
              origin: `${r2(hx + 150)} ${r2(hy + s * 170)} ${r2(zF + 174)}`,
              _light: "255 242 214 150", _distance: "420", _lightHDR: "-1 -1 -1 1",
            });
          }
          // 【R603-W1-M16】应急出口标识与应急灯：
          //   ① 每厅南北墙各 1 块 exit_sign001（x=hx±360，避开海报 ±290 与玻璃灯箱 ±397..697，zF+230）；
          //   ② 每个隧道口 1 块（厅内一侧 zF+220，上方补 4×4 吊杆）；共 3 段×2 端=6 个口；
          //   ③ 每厅 4 盏低亮绿白应急灯（120 255 170 90 / 300，zF+200，贴四角内侧 80u）。
          _placeExitSign(hx - 360, hy + HD - 8, zF + 230, 270, `metro_exit_${_hallIdx + 1}_n`);
          _placeExitSign(hx + 360, hy - HD + 8, zF + 230, 90, `metro_exit_${_hallIdx + 1}_s`);
          if (_hallIdx + 1 < routePts.length) {
            const _nx = routePts[_hallIdx + 1][0];
            const _dx = Math.sign(_nx - hx) || 1;
            const _exx = hx + _dx * (HW - 8);
            _placeExitSign(_exx, hy, zF + 220, _dx > 0 ? 180 : 0, `metro_exit_mouth_${_hallIdx + 1}_x`);
            doc.box(_exx - 3, hy - 3, zF + 228, _exx + 3, hy + 3, _ceilZ, mMet);
          }
          if (_hallIdx > 0) {
            const _pyPrev = routePts[_hallIdx - 1][1];
            const _dy = Math.sign(hy - _pyPrev) || 1;
            const _eyy = hy + _dy * (HD - 8);
            _placeExitSign(hx, _eyy, zF + 220, _dy > 0 ? 270 : 90, `metro_exit_mouth_${_hallIdx + 1}_y`);
            doc.box(hx - 3, _eyy - 3, zF + 228, hx + 3, _eyy + 3, _ceilZ, mMet);
          }
          for (const [ux4, uy4] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
            doc.entity("light", {
              origin: `${r2(hx + ux4 * (HW - 80))} ${r2(hy + uy4 * (HD - 80))} ${r2(zF + 200)}`,
              _light: "120 255 170 90", _distance: "300",
            });
            stats.metroEmergencyLights = (stats.metroEmergencyLights || 0) + 1;
          }
          // 【R603-W1-M10】吊顶灯槽：原 2 排×5 个 220×60 小盒（k=-2..2 最外两盏在 HW=787 时 x=±1120 已伸出站厅外）
          //   改每厅 2 条连续发光灯槽：y=hy±HD*0.45，x=hx±(HW−90)，zF+292..300，底面 metro_light_tube（冷白自发光）。
          // 【R660】主梁横穿灯槽：连续灯槽在三榀横梁处断开成 4 段（留 4u 暗缝），
          //   避免与 z=ceilZ-36..ceilZ 的梁体互穿；横梁外仅灯槽原样保留。
          {
            const _mTube = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "coord2map/metro_light_tube" };
            let _stripCuts = 0;
            for (const s of [1, -1]) {
              const _ly = hy + s * (HD * 0.45);
              const _cuts = [];
              for (const [fx0, fy0, fx1, fy1] of _structCutRects) {
                if (_ly + 28 > fy0 && _ly - 28 < fy1) _cuts.push([fx0 - 4, fx1 + 4]);
              }
              _stripCuts += _cuts.length;
              for (const [a, b] of metroSplitIntervals(hx - (HW - 90), hx + (HW - 90), _cuts, 24)) {
                doc.box(a, _ly - 22, _ceilZ - 8, b, _ly + 22, _ceilZ, _mTube);
                stats.metroLightStrips = (stats.metroLightStrips || 0) + 1;
              }
            }
            stats.metroLightStripCuts = (stats.metroLightStripCuts || 0) + _stripCuts;
          }
          stats.metroHallWalls = (stats.metroHallWalls || 0) + 1;
          // 【R563 二十二次裁定】站台吊顶挂两块玻璃灯箱，专治 visual.family_ok 只有 4 类：
          //   metro 三张门禁实测家族恒为 ground/wall/roof/nature，缺 glass。
          //   玻璃家族要求"≥2 个不同变体"，所以这里一块用 window_glass_lit、一块用 window_glass_lit2
          //   （两者 VMT 都在 materials/coord2map/ 里，是真正的自发光窗玻）。
          //   位置：吊顶底面下方 8 厚，沿 X 各占 300 宽，不碰吊顶灯带（灯带在 hy±0.45HD 上）。
          {
            const mAdLit = { top: "coord2map/window_glass_lit", side: "coord2map/window_glass_lit", bottom: "coord2map/window_glass_lit" };
            const mAdLit2 = { top: "coord2map/window_glass_lit2", side: "coord2map/window_glass_lit2", bottom: "coord2map/window_glass_lit2" };
            const _adZ0 = zF + 284, _adZ1 = zF + 292;
            doc.box(hx - 340, hy - 150, _adZ0, hx - 40, hy + 150, _adZ1, mAdLit);
            doc.box(hx + 40, hy - 150, _adZ0, hx + 340, hy + 150, _adZ1, mAdLit2);
            stats.metroGlassPanels = (stats.metroGlassPanels || 0) + 2;
          }
        } // end 原导视牌/风管/海报/灯带大块
          } // end if (!_isHub)：A 段 B3 吊顶/墙顶件

        // 站名灯箱（两侧月台各一块，发光面板）——同样压到吊顶下方
        // 【R603-W1-M14】南墙站名灯箱改贴可读站名贴图（原为纯金属块）
        if (!_isHub) {
          doc.box(hx - 160, hy - HD + 24, zF + 120, hx + 160, hy - HD + 40, zF + 260,
            { top: "metal/metalwall003a", side: _snMat, bottom: "metal/metalwall003a" });
          doc.entity("light", { origin: `${r2(hx)} ${r2(hy - HD + 16)} ${r2(zF + 190)}`, _light: "180 230 255 200", _distance: "500" });
        }
        // 【R603-W3-M22】站厅 / 站台分层声景：
        //   站厅中心 urban.underground_2（带地下底噪 + 售票机/火源点声），半径 1300 覆盖 40×28m 大厅；
        //   两侧月台中心 urban.subway，半径 700，让站台与站厅音色有区分。
        if (opt.soundscapes) {
          doc.entity("env_soundscape", {
            origin: `${r2(hx)} ${r2(hy)} ${r2(zF + 150)}`,
            radius: "1300", soundscape: "urban.underground_2",
          });
          for (const _ss of [-1, 1]) {
            doc.entity("env_soundscape", {
              origin: `${r2(hx)} ${r2(hy + _ss * (PF + (HD - PF) / 2))} ${r2(zF + 150)}`,
              radius: "700", soundscape: "urban.subway",
            });
          }
          stats.metroSoundscapes = (stats.metroSoundscapes || 0) + 3;
          stats.soundscapes = (stats.soundscapes || 0) + 3;
        }
        // 【R603-Q4-M24–M29】三层枢纽站：B2/B1 楼板、折返梯两组、三停电梯、废车厢、侧巷杂物与主题装修全部在独立函数内完成
        if (_isHub) {
          buildMetroHub({
            doc, opt, stats, r2, hx, hy, HW, HD, zF, zC,
            z3: _hubZ3, z2: _hubZ2, z1: _hubZ1, ceilZ: _hubCeilZ,
            hallIdx: _hallIdx, snMat: _snMat, variant: _variant, theme: _theme,
            mrng: _metroRng, octPts: _octPts, placeExitSign: _placeExitSign,
            benchScale: opt.metroBenchScale, log, stationScale: _stationScale,
          });
        }
        // 【R620】原 R603-Q4-M28 施工围挡（外墙外 2m 一圈 + 四角 4 盏应急灯）随开放层一起退休：
        //   新地下壳紧贴站厅外墙外皮，外侧已是实心/外密封盒，围挡与角灯只会悬在壳外虚空里。
        stats.metroHoarding = 0;
        stats.metroHoardingLights = 0;
        stats.metroHalls = (stats.metroHalls || 0) + 1;
        // 【修正 72】记录站厅平面范围，末尾用来清掉"落在厅里"的楼体残墙
        stats.metroHallPts = (stats.metroHallPts || []).concat([[hx - HW, hy - HD, hx + HW, hy + HD]]);
      }

      // 4) 隧道：相邻站厅之间 L 形走（横段 + 竖段），只砌两侧壁（地板/顶板整层已铺）
      const WT = 40;
      // 【R603-W2-M18】隧道侧壁换自制管片混凝土 metro_tunnel_liner；M17 吊顶用 metro_ceiling_panel，
      //   填实到 TZ=zF+340..zC，形成 340u≈8.6m 净高的真实地铁圆形隧道观感（原 576u=14.6m）。
      const mTunWall = { top: "TOOLS/TOOLSNODRAW", side: "coord2map/metro_tunnel_liner", bottom: "TOOLS/TOOLSNODRAW" };
      const mTunCeil = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "coord2map/metro_ceiling_panel" };
      const mTunConc = { top: "concrete/concrete_floor_02", side: "concrete/concrete_floor_02", bottom: "TOOLS/TOOLSNODRAW" };
      const mTunStrip = { top: "concrete/street_overlay_parkingstripe", side: "concrete/street_overlay_parkingstripe", bottom: "TOOLS/TOOLSNODRAW" };
      const _nearHallL = (px, py) => routePts.some(([qx, qy]) =>
        Math.abs(px - qx) < HW + 120 && Math.abs(py - qy) < HD + 120);
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i];
        // 【R603 连通修复 v6】竖段中心改用到站偏移 _metroArrivalX(i+1)，横段也止于此 X；
        //   到站隧道不再正对安全屋/车厢，站厅南侧入口楼梯槽与之对齐。
        const bx = _metroArrivalX(i + 1), by = routePts[i + 1][1];
        const loX = Math.min(ax, bx), hiX = Math.max(ax, bx);
        const loY = Math.min(ay, by), hiY = Math.max(ay, by);
        const _sxD = Math.sign(bx - ax) || 1, _syD = Math.sign(by - ay) || 1;
        // 横段两侧壁（沿 X，中线 in ay）
        const _hDinA = ax + _sxD * HW, _hDinB = bx - _sxD * TW;
        const _hLo = Math.min(_hDinA, _hDinB), _hHi = Math.max(_hDinA, _hDinB);
        const _vDinA = ay + _syD * TW, _vDinB = by - _syD * HD;
        const _vLo = Math.min(_vDinA, _vDinB), _vHi = Math.max(_vDinA, _vDinB);
        // 【R603 连通修复 v4】L 形隧道拐角必须挖通：原横段南北两壁都从站厅墙一直铺到拐角东侧，
        //   横段北壁（syD 侧）整条横穿竖段 240u 净空，把竖隧道（含 P1→P2 竖段）彻底封死；
        //   竖段西壁也错误地南延到横段南壁，把拐角西半封死。改成按 L 形并集取边界：
        //     · 横段 syD 侧壁只铺到竖段西内沿 bx−sxD*TW；另一侧壁铺到竖段东内沿 bx+sxD*TW；
        //     · 竖段靠横段内角一侧的壁从 ay+syD*TW 起，另一侧从 ay−syD*TW 起。
        //   同时横段轨面细节/钢轨收口到 bx−sxD*TW，把拐角方块整个腾空给 NAV。
        const _hWallLo = Math.min(ax + _sxD * HW, bx + _sxD * TW);
        const _cornerFar = bx + _sxD * TW;                      // 竖段东内沿（拐角方块远边）
        const _cornerNear = bx - _sxD * TW;                     // 竖段西内沿（拐角方块近边）
        const _hWarNear = Math.min(_hWallLo, _cornerNear), _hWarNearHi = Math.max(_hWallLo, _cornerNear);
        const _hWarFar = Math.min(_hWallLo, _cornerFar), _hWarFarHi = Math.max(_hWallLo, _cornerFar);
        const _vEdgeA = ay + _syD * TW, _vEdgeB = ay - _syD * TW;
        const _vWestA = Math.min(_vEdgeA, _vDinB), _vWestB = Math.max(_vEdgeA, _vDinB);
        const _vEastA = Math.min(_vEdgeB, _vDinB), _vEastB = Math.max(_vEdgeB, _vDinB);
        // 横段两侧壁：syD 侧（内角侧）止于 _cornerNear；-syD 侧（外转角侧）到 _cornerFar
        const _hYPos0 = Math.min(ay + _syD * TW, ay + _syD * (TW + WT));
        const _hYPos1 = Math.max(ay + _syD * TW, ay + _syD * (TW + WT));
        const _hYNeg0 = Math.min(ay - _syD * TW, ay - _syD * (TW + WT));
        const _hYNeg1 = Math.max(ay - _syD * TW, ay - _syD * (TW + WT));
        doc.box(_hWarNear, _hYPos0, zF, _hWarNearHi, _hYPos1, zC, mTunWall);
        doc.box(_hWarFar, _hYNeg0, zF, _hWarFarHi, _hYNeg1, zC, mTunWall);
        // 竖段两侧壁：西侧（内角侧）从 ay+syD*TW 起；东侧（外转角侧）从 ay−syD*TW 起
        doc.box(bx - TW - WT, _vWestA, zF, bx - TW, _vWestB, zC, mTunWall);
        doc.box(bx + TW, _vEastA, zF, bx + TW + WT, _vEastB, zC, mTunWall);
        // 【R603-W2-M17】隧道吊顶填实：横段铺满到拐角方块远边 _cornerFar；竖段从 ay+syD*TW 起、到 B 站厅内墙
        doc.box(_hWallLo, ay - TW, TZ, _cornerFar, ay + TW, zC, mTunCeil);
        const _vCy0 = ay + _syD * TW;
        const _vCy1 = by - _syD * HD;
        if (Math.abs(_vCy1 - _vCy0) > 1) doc.box(bx - TW, Math.min(_vCy0, _vCy1), TZ, bx + TW, Math.max(_vCy0, _vCy1), zC, mTunCeil);
        // 【R603-W1-M13 连通修复】轨行区细节范围两端改到站厅墙内皮（HW / HD）：
        if (_hHi - _hLo > 60) {
          // 北侧第三轨槽 + 保护盖板（40 宽 × 26 高，离车厢半宽 59.6 留 14u 安全距）
          // 【R603 连通修复 v7】隧道第三轨也压平到 zF..zF+4（原顶部 42u 高、40u 宽），
          //   否则 NAV 会在第三轨保护盖板上生成一条 57 块/18 块的孤立窄带（z≈-729，x=662/4038），
          //   白白拉低主连通率近 5 个百分点；压平后与隧道地面连成一体。
          doc.box(_hLo, ay + TW - 46, zF, _hHi, ay + TW - 6, zF + 4, mMet);
          // 南侧疏散平台 44u 宽 + 黄边（【R603-Q4 NAV 修复】原顶 zF+40/黄边+44 高于 NAV 可跨步高 18u，
          //   在 c2 中庭/放大站体下生成 43+39+37 块孤立窄带仅主连通 91.7%；改为 12u 低台 + 4u 黄边（顶 16u），
          //   NAV 与轨床连成一体，视觉仍是隧道侧黄色检修台，不侵入车辆限界 ±60）
          doc.box(_hLo, ay - TW, zF, _hHi, ay - TW + 44, zF + 12, mTunConc);
          doc.box(_hLo, ay - TW + 40, zF + 12, _hHi, ay - TW + 44, zF + 16, mTunStrip);
          // 北壁电缆桥架 + 每 400u 一个支架
          doc.box(_hLo, ay + TW - 12, zF + 188, _hHi, ay + TW - 2, zF + 200, mMet);
          for (let x = Math.ceil((_hLo + 80) / 400) * 400; x < _hHi - 40; x += 400) {
            doc.box(x - 4, ay + TW - 40, zF + 184, x + 4, ay + TW, zF + 192, mMet);
          }
        }
        if (_vHi - _vLo > 60) {
          // 竖段同构：东侧第三轨、西侧疏散平台、东壁电缆（范围已避开拐角重叠）
          doc.box(bx + TW - 46, _vLo, zF, bx + TW - 6, _vHi, zF + 4, mMet);
          doc.box(bx - TW, _vLo, zF, bx - TW + 44, _vHi, zF + 12, mTunConc);
          doc.box(bx - TW + 40, _vLo, zF + 12, bx - TW + 44, _vHi, zF + 16, mTunStrip);
          doc.box(bx + TW - 12, _vLo, zF + 188, bx + TW - 2, _vHi, zF + 200, mMet);
          for (let y = Math.ceil((_vLo + 80) / 400) * 400; y < _vHi - 40; y += 400) {
            doc.box(bx + TW - 40, y - 4, zF + 184, bx + TW, y + 4, zF + 192, mMet);
          }
        }
        // 钢轨延伸进隧道（只铺两根轨，不做枕木，省笔刷）；【v2】范围与隧道侧壁一致，在站厅内墙收口，
        //   不再斜穿站厅月台内部。
        // 【R603 连通修复 v4】隧道内钢轨压到 zF..zF+4 贴地（原 zF+8..+20 高 20u），
        //   否则 NAV 采样会在 160u 宽竖隧道里被两根 8u 宽钢轨切成 3 条窄带（实测只剩左侧 25u 带），
        //   无法与楼梯井（x±40）及轨行区完整连通；贴地 4u 仍可辨识钢轨且不影响采样步高。
        doc.box(_hLo, ay - 30, zF, _hHi, ay - 22, zF + 4, mMet);
        doc.box(_hLo, ay + 22, zF, _hHi, ay + 30, zF + 4, mMet);
        doc.box(bx - 30, _vLo, zF, bx - 22, _vHi, zF + 4, mMet);
        doc.box(bx + 22, _vLo, zF, bx + 30, _vHi, zF + 4, mMet);
        // 隧道拱肋：每 320 单位一道，4 层逐级内收 —— 地铁隧道最认得出的特征就是"拱"。
        // 之前隧道是两壁直上直下 + 平顶，看着像地下停车场的通道。
        // 只用轴对齐 box 做阶梯近似（不引斜 brush，避免面数炸；拱只在离地 400 以上）。
        // 站厅范围内不放（站厅顶是开阔的，加了拱肋会把站厅顶盖住）。
        {
          // 【11-20 修正 44】320 间距 + 4 层把 c2/c3 顶点顶到 69k/72k（超 5 万）。
          // 改成 560 间距 + 3 层：肋数降到 57%、每道 3 个 box，体积约砍到三分之一，
          // 14 m 一道的节奏仍然看得出"拱"，不会退化成光板通道。
          const _ribStep = opt.metroRibStep ?? 560, _ribW = 46, _ribLayers = opt.metroRibLayers ?? 3;
          const _nearHall = (px, py) => routePts.some(([qx, qy]) =>
            Math.abs(px - qx) < HW + 120 && Math.abs(py - qy) < HD + 120);
          // 【R603 实拍修正】拱肋原用 mF（metro 分支即 coord2map/brick 红砖），仰拍时像
          //   悬空砖块压在吊顶下；改 mTunConc 管片混凝土，与 metro_tunnel_liner 侧壁成同一套。
          // 【R603-W2-M17】拱肋随净高下移：zb = TZ - 44*(r+1)（原 zC-44*(r+1)），3 层/560 步不变。
          for (let x = loX + _ribStep; x < hiX - 40; x += _ribStep) {
            if (_nearHall(x, ay)) continue;
            for (let r = 0; r < _ribLayers; r++) {
              const hw = TW * (1 - (r / _ribLayers) * 0.8);
              const zb = TZ - 44 * (r + 1);
              doc.box(x - _ribW / 2, ay - hw, zb, x + _ribW / 2, ay + hw, zb + 44, mTunConc);
            }
          }
          for (let y = loY + _ribStep; y < hiY - 40; y += _ribStep) {
            if (_nearHall(bx, y)) continue;
            for (let r = 0; r < _ribLayers; r++) {
              const hw = TW * (1 - (r / _ribLayers) * 0.8);
              const zb = TZ - 44 * (r + 1);
              doc.box(bx - hw, y - _ribW / 2, zb, bx + hw, y + _ribW / 2, zb + 44, mTunConc);
            }
          }
          // 【11-20 修正 45】顶盖：这才是"拍不到拱肋"的真凶。
          // 隧道顶 zC=-192、轨床 zF=-768（净高 576），但**从来没有顶盖**，
          // 抬头直接看天，所以任何机位的画面都是"地表 + 玻璃幕墙楼"。
          // 【11-20 修正 46】修正 45 的写法是"整段完全不在站厅才盖"，
          // 结果站厅附近整段裸奔——玩家抬头看天，整张图仍像"下沉的地表城市"，
          // 根本不是地下铁。改为沿轴向逐片封顶（每 400 一片）全部盖住，
          // 只留首尾竖井的洞，让地下连成一个封闭大空间。
          const _capT = 24;
          for (let cx = loX - WT; cx < hiX + WT; cx += 400) {
            const cx2 = Math.min(cx + 400, hiX + WT);
            doc.box(cx, ay - TW - WT, zC, cx2, ay + TW + WT, zC + _capT, mF);
            stats.metroCaps = (stats.metroCaps || 0) + 1;
          }
          for (let cy = loY - WT; cy < hiY + WT; cy += 400) {
            const cy2 = Math.min(cy + 400, hiY + WT);
            doc.box(bx - TW - WT, cy, zC, bx + TW + WT, cy2, zC + _capT, mF);
            stats.metroCaps = (stats.metroCaps || 0) + 1;
          }
        }
        // 【R603-W2-M17】隧道灯随吊顶下移到 zF+284，色温降为 200 225 255 190 / 800，且只在隧道可见范围内布灯
        //   （原每 800 从站厅中心起算且挂在 zC-56=-248，比站厅门洞顶 340 高 180u，站厅里根本看不到隧道灯）。
        if (_hHi - _hLo > 60) {
          for (let x = _hLo + 160; x < _hHi; x += 800) {
            doc.entity("light", { origin: `${r2(x)} ${r2(ay)} ${r2(zF + 284)}`, _light: "200 225 255 190", _distance: "800" });
          }
        }
        if (_vHi - _vLo > 60) {
          for (let y = _vLo + 160; y < _vHi; y += 800) {
            doc.entity("light", { origin: `${r2(bx)} ${r2(y)} ${r2(zF + 284)}`, _light: "200 225 255 190", _distance: "800" });
          }
        }
        stats.metroTunnelDetails = (stats.metroTunnelDetails || 0) + ((_hHi - _hLo > 60 ? 1 : 0) + (_vHi - _vLo > 60 ? 1 : 0));
        // 【R603-W3-M22】隧道分层声景：urban.underground_1（地下隆隆声 + subway 底噪）覆盖拐角与长段中点；
        //   隧道口加 ambient_generic 低频循环（官方 soundscapes_urban.res 已引用同路径，确保 VPK 可播放）。
        if (opt.soundscapes) {
          doc.entity("env_soundscape", {
            origin: `${r2(bx)} ${r2(ay)} ${r2(zF + 150)}`, radius: "1100", soundscape: "urban.underground_1",
          });
          let _ssN = 1;
          if (_hHi - _hLo > 1200) {
            doc.entity("env_soundscape", {
              origin: `${r2((_hLo + _hHi) / 2)} ${r2(ay)} ${r2(zF + 150)}`, radius: "1200", soundscape: "urban.underground_1",
            });
            _ssN++;
          }
          if (_vHi - _vLo > 1200) {
            doc.entity("env_soundscape", {
              origin: `${r2(bx)} ${r2((_vLo + _vHi) / 2)} ${r2(zF + 150)}`, radius: "1200", soundscape: "urban.underground_1",
            });
            _ssN++;
          }
          doc.entity("ambient_generic", {
            origin: `${r2(bx)} ${r2(ay)} ${r2(zF + 240)}`, targetname: `metro_tunnel_amb_${i + 1}`,
            message: "ambient/Ambience/crucial_UnderGroundRumbleTone_loop.wav",
            health: "6", radius: "1000", spawnflags: "0",
          });
          stats.metroSoundscapes = (stats.metroSoundscapes || 0) + _ssN;
          stats.metroAmbient = (stats.metroAmbient || 0) + 1;
          stats.soundscapes = (stats.soundscapes || 0) + _ssN;
        }
        stats.metroSegments = (stats.metroSegments || 0) + 1;
      }

      // 5) 首尾竖井：地下直通地面 + 楼梯 + 雨棚（其余位置不开洞，保证地下是单向可走的）
      for (const shIdx of [0, routePts.length - 1]) {
        const [ix, iy] = routePts[shIdx];
        // 【R398】记录竖井中心点，供安全屋判断「这间屋子是否正好卡在竖井正下方」——
        // 竖井内壁半宽 260、地下安全屋半宽 200，两者同轴时天花会留一圈 60u 环缝（抬头见黑区）。
        (stats.metroShaftPts = stats.metroShaftPts || []).push([ix, iy]);
        const SH = 260;
        doc.box(ix - SH - 48, iy - SH - 48, zC + 32, ix - SH, iy + SH + 48, 0, mF);
        doc.box(ix + SH, iy - SH - 48, zC + 32, ix + SH + 48, iy + SH + 48, 0, mF);
        doc.box(ix - SH, iy - SH - 48, zC + 32, ix + SH, iy - SH, 0, mF);
        doc.box(ix - SH, iy + SH, zC + 32, ix + SH, iy + SH + 48, 0, mF);
        // 楼梯 12 级（从隧道顶升到地面）
        for (let s = 0; s < 12; s++) {
          const zt = zC + 32 + (0 - (zC + 32)) * (s + 1) / 12;
          doc.box(ix - 160, iy - SH + s * 46, zt - 40, ix + 160, iy - SH + (s + 1) * 46, zt, mF);
        }
        // 【R603-W2-M19】竖井出入口标识：雨棚檐口挂 A/B 入口牌；竖井东西内墙各 1 块导向牌；
        //   楼梯两侧加 4 段金属扶手条（随台阶抬升，顶端夹在 z=-8 以下，不挡出口通行）。
        {
          const _shTag = shIdx === 0 ? "a" : "b";
          const _entMat = { top: "metal/metalwall003a", side: `coord2map/metro_entrance_${_shTag}`, bottom: "metal/metalwall003a" };
          const _sfy = iy - SH - 72;                    // 与雨棚南檐（ry0=iy−SH−64）外贴在一条线上
          doc.box(ix - 130, _sfy - 8, 286, ix + 130, _sfy, 350, _entMat);
          const _shSign = { top: "metal/metalwall003a", side: "coord2map/metro_sign_direction", bottom: "metal/metalwall003a" };
          const _syA = iy - SH + 10;
          doc.box(ix + SH - 8, _syA, -65, ix + SH, _syA + 280, -30, _shSign);
          doc.box(ix - SH, _syA, -65, ix - SH + 8, _syA + 280, -30, _shSign);
          for (const _hs of [-1, 1]) {
            const _hrx = ix + _hs * 172;
            for (let k = 0; k < 4; k++) {
              const _ry0 = iy - SH + k * 138, _ry1 = _ry0 + 132;
              const _midStep = k * 3 + 1.5;
              const _zt = (zC + 32) + (0 - (zC + 32)) * (_midStep / 12);
              const _zTop = Math.min(_zt + 80, -8);
              doc.box(_hrx - 7, _ry0, _zTop - 12, _hrx + 7, _ry1, _zTop, mMet);
            }
            for (let k = 0; k < 4; k++) {
              const _py = iy - SH + k * 138;
              const _midStep = k * 3;
              const _zt = (zC + 32) + (0 - (zC + 32)) * (_midStep / 12);
              const _zTop = Math.min(_zt + 80, -8);
              doc.box(_hrx - 7, _py - 7, Math.min(_zt - 10, _zTop - 12), _hrx + 7, _py + 7, _zTop, mMet);
            }
          }
          stats.metroShaftRails = (stats.metroShaftRails || 0) + 1;
        }
        // 【R563 第八轮】地面雨棚：四柱 + 坡顶站亭（原来是 360..392 的平板顶盒）。
        //   起因：metro 跳过城市合成楼后，离线探针 family_ok=4（ground/wall/glass/nature）、
        //   roof=0 变体、roof_form ridge=0/slope=0/mat=0 → visual.family_ok>=5 与 visual.roof_form 会挂。
        //   补偿：两座竖井雨棚改双坡顶（沿用 synthHouse/massing 已验收的 doc.wedge 写法）：
        //     · 竖井 0：屋脊沿 x（两坡朝 ±y），坡角 48°
        //     · 竖井 1：屋脊沿 y（两坡朝 ±x），坡角 55°
        //     · 屋面 3 种材质轮换（coord2map/roof / wood/shingles003a / metal/metal_roof01）
        //   坡度均 ≥48°（nz ≤ 0.669 < 0.7）：不落 roof_flat_ratio 的"可走屋顶面"，nav 也不会把坡顶落成孤岛。
        //   檐口底面下沉 24u（裁定11：底面与檐口齐平会出退化笔刷 → vbsp bounds out of range）。
        for (const [cx2, cy2] of [[ix - SH, iy - SH], [ix + SH, iy - SH], [ix - SH, iy + SH], [ix + SH, iy + SH]]) {
          doc.box(cx2 - 16, cy2 - 16, 0, cx2 + 16, cy2 + 16, 360, mMet);
        }
        {
          const _rx0 = ix - SH - 64, _rx1 = ix + SH + 64;
          const _ry0 = iy - SH - 64, _ry1 = iy + SH + 64;
          const _zT = 360;                      // 檐口高度（原平板顶下沿）
          const _rb = _zT - 24;                 // 檐口底面下沉 24u
          const _roofPool2 = ["coord2map/roof", "wood/shingles003a", "metal/metal_roof01"];
          const _P2 = (a, b, c) => ({ x: a, y: b, z: c });
          const _mkR = (m) => ({ top: m, side: m, bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 });
          if (shIdx === 0) {
            // 竖井 0：屋脊沿 x（两坡朝 ±y），48°（tan≈1.1106）
            const _rise = Math.round(((_ry1 - _ry0) / 2) * Math.tan((48 * Math.PI) / 180));
            const _ym = (_ry0 + _ry1) / 2;
            doc.wedge([_P2(_rx0, _ry0, _zT), _P2(_rx1, _ry0, _zT), _P2(_rx1, _ym, _zT + _rise), _P2(_rx0, _ym, _zT + _rise)], _rb, _mkR(_roofPool2[0]));
            doc.wedge([_P2(_rx0, _ym, _zT + _rise), _P2(_rx1, _ym, _zT + _rise), _P2(_rx1, _ry1, _zT), _P2(_rx0, _ry1, _zT)], _rb, _mkR(_roofPool2[1]));
          } else {
            // 竖井末：屋脊沿 y（两坡朝 ±x），55°（tan≈1.4281）
            const _rise = Math.round(((_rx1 - _rx0) / 2) * Math.tan((55 * Math.PI) / 180));
            const _xm = (_rx0 + _rx1) / 2;
            doc.wedge([_P2(_rx0, _ry0, _zT), _P2(_xm, _ry0, _zT + _rise), _P2(_xm, _ry1, _zT + _rise), _P2(_rx0, _ry1, _zT)], _rb, _mkR(_roofPool2[2]));
            doc.wedge([_P2(_xm, _ry0, _zT + _rise), _P2(_rx1, _ry0, _zT), _P2(_rx1, _ry1, _zT), _P2(_xm, _ry1, _zT + _rise)], _rb, _mkR(_roofPool2[0]));
          }
          stats.metroShaftRoofs = (stats.metroShaftRoofs || 0) + 1;
        }
        // 【R627】地铁家族补齐（gate visual.family_ok≥5）：在既有竖井雨棚上附着三类材质，不占地面通道：
        //   facade：四柱加干挂混凝土柱套带（z 0..48 / 300..332，比原 32 宽柱仅外扩 4u）
        //   interior：南檐下新增 10u 厚吸音吊顶板（tile/ceiling_tile01，位于檐口外沿下方不挡楼梯）
        //   ground：竖井两侧外墙 z=118..154 高处挂槽式绿化箱（两色草皮顶面，高于玩家头顶不改 NAV）
        {
          const _facCol = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "concrete/blend_sidewalk_01", uv: 0.7 };
          for (const [cx2, cy2] of [[ix - SH, iy - SH], [ix + SH, iy - SH], [ix - SH, iy + SH], [ix + SH, iy + SH]]) {
            doc.box(cx2 - 20, cy2 - 20, 0, cx2 + 20, cy2 + 20, 48, _facCol);
            doc.box(cx2 - 20, cy2 - 20, 300, cx2 + 20, cy2 + 20, 332, _facCol);
          }
          const _ceilMat = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "tile/ceiling_tile01", uv: 0.6 };
          doc.box(ix - SH - 40, iy - SH - 74, 320, ix + SH + 40, iy - SH - 52, 332, _ceilMat);
          const _grA = { top: "nature/ground_grass02", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete", uv: 0.8 };
          const _grB = { top: "nature/ground_grass03", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete", uv: 0.8 };
          for (const _sgn of [-1, 1]) {
            const _gx0 = _sgn < 0 ? ix - SH - 48 - 30 : ix + SH + 48;
            doc.box(_gx0, iy - SH + 96, 118, _gx0 + 30, iy - SH + 336, 154, _sgn < 0 ? _grA : _grB);
          }
          stats.metroFamilyFills = (stats.metroFamilyFills || 0) + 1;
        }
        doc.entity("light", { origin: `${r2(ix)} ${r2(iy - SH - 40)} 300`, _light: "220 235 255 300", _distance: "1200" });
        doc.entity("light", { origin: `${r2(ix)} ${r2(iy)} 280`, _light: "220 235 255 280", _distance: "1000" });
        stats.metroShafts = (stats.metroShafts || 0) + 1;
      }
      // 【R620】开放层顶灯网格（8×8 顶板下补光）随整片开放层一起退休：
      //   新壳在站厅+隧道并集内，隧道已有逐段灯带、站厅已有主灯与灯箱补光；原网格灯全变埋在填实里的死灯。
      stats.metroFloorLights = 0;
      log("开放层顶灯：0 盏（R620 非矩形壳无开放层，灯位全部收进站厅/隧道灯带）");
      log(`地铁网络：站厅 ${stats.metroHalls || 0} 个（No.${_hubIdx + 1} 三层枢纽 · ${_theme.nameCn} · 站体×${_stationScale.toFixed(2)}） / 隧道段 ${stats.metroSegments || 0} 段 / 地面竖井 ${stats.metroShafts || 0} 个（轨床 ${zF} / 顶 ${zC} / variant ${_variant} / metroSeed ${_metroSeedUsed}）`);
  return { ok: true };
}

// =============================================================================
// R603-Q4（M24–M29）三层枢纽站构造器与几何小工具
// 层级标高（相对 zF=-768）：B3 月台 z3=-724 → B2 站厅 z2=-544 → B1 地下街 z1=-364；
// 每层板厚 20、净高约 160；第三站 routePts[2] 固定为三层枢纽，其余三站保持 A 段单层站厅。
// =============================================================================
// =============================================================================
// R660 地铁现代结构体系：梁-板-柱主框架、柱帽与中庭洞口暗边梁（中文注释）
// 规则来源：reports/r660_metro_structure_rules_sources.md
//   ① 不新增落地柱：沿用现有 3×2 柱网（纵向 3 根柱线、横向两排柱），
//      以“两纵三横”现浇主梁把离散圆柱连成可读的门式框架；
//   ② 梁高 36u≈0.91m、梁宽 28u≈0.71m，对应大跨度地铁站 0.8–1.2m 主梁；
//   ③ 每个梁柱节点下方做八边形加宽柱帽（外接半径 46u、高 22u），
//      与白瓷砖圆柱形成“柱身—柱帽—主梁—板底”的完整传力层次；
//   ④ 枢纽三层（B3 顶/B2 顶/B1 顶）重复同一套板下框架；中庭洞口内沿
//      在板底暗藏 20u 宽×30u 深边梁，仰视可见清晰洞口加强框；
//   ⑤ 全部构件进 func_detail，梁底距各层可走地面≥102u（远高于玩家 72u），
//      不新增地面碰撞/NAV 障碍；遇楼板洞口、电梯核心筒外皮与安全屋自动断开。
// =============================================================================

/** 一维区间差集：从 [lo,hi] 中扣除若干切段，返回长度不小于 minLen 的剩余段。 */
function metroSplitIntervals(lo, hi, cuts, minLen = 24) {
  let spans = [[lo, hi]];
  for (const [c0, c1] of cuts) {
    const a = Math.min(c0, c1), b = Math.max(c0, c1);
    const next = [];
    for (const [s0, s1] of spans) {
      if (b <= s0 || a >= s1) { next.push([s0, s1]); continue; }
      if (a > s0) next.push([s0, Math.min(s1, a)]);
      if (b < s1) next.push([Math.max(s0, b), s1]);
    }
    spans = next;
  }
  return spans.filter(([a, b]) => b - a >= minLen);
}

/** 点到轴对齐矩形的最近距离（用于判断柱帽八边形是否探入洞口/安全屋）。 */
function metroPointRectDist(cx, cy, r) {
  const dx = Math.max(r[0] - cx, 0, cx - r[2]);
  const dy = Math.max(r[1] - cy, 0, cy - r[3]);
  return Math.hypot(dx, dy);
}

/**
 * 生成一层地铁结构框架（普通站 1 层、枢纽 3 层共用）。
 * 返回 footprints（梁+洞口边梁的平面矩形）供灯槽/风管避让，结构明细写入 stats.metroStructure。
 */
function metroBuildStructuralFrame(cfg) {
  const {
    doc, octPts, stats, hx, hy, HW, HD, zTop, existingCols = [],
    holes = [], shelterRects = [], atriumHole = null, levelTag = "frame",
    beamDepth = 36, beamWidth = 28, capitalHeight = 22, capitalRadius = 46,
    minLongitudinal = 48, minTransverse = 72,
  } = cfg;
  const r2 = (v) => Math.round(v * 100) / 100;
  // 梁顶与板底/吊顶紧贴，顶面不可见用 nodraw；梁底/梁侧为外露清水混凝土
  const matBeam = {
    top: "TOOLS/TOOLSNODRAW", side: "concrete/concrete_floor_02",
    bottom: "concrete/concrete_floor_02", uv: 0.8,
  };
  const matCap = {
    top: "concrete/concrete_floor_02", side: "concrete/concrete_floor_02",
    bottom: "concrete/concrete_floor_02", uv: 0.8,
  };
  const colsX = [-460, 0, 460].map((v) => hx + v);
  const rowS = hy - (HD - 170), rowN = hy + (HD - 170);
  const top = Math.round(zTop);
  const bottom = Math.round(zTop - beamDepth);
  const halfW = beamWidth / 2;
  const xEdge = 28;                      // 纵梁两端退离站墙 28u，避免穿门楣/洞口
  const level = {
    tag: levelTag, zTop: top, zBottom: bottom,
    rowYs: [r2(rowS), r2(rowN)], colXs: colsX.map(r2),
    beams: [], capitals: [], skippedCapitals: [], ringBeams: [],
    cutCount: 0,
  };
  const footprints = [];
  doc.beginDetail();                     // 全部进 func_detail：不切 VIS、不改 NAV 地面连通

  // —— 1) 两纵梁：沿 X 方向压在柱列上，贯通站厅全长 ——
  for (const [yc, axTag] of [[rowS, "rowS"], [rowN, "rowN"]]) {
    const cuts = [];
    for (const h of holes) {
      if (yc + halfW > h[1] + 0.01 && yc - halfW < h[3] - 0.01) cuts.push([h[0], h[2]]);
    }
    for (const s of shelterRects) {
      if (yc + halfW > s.y0 - 12 && yc - halfW < s.y1 + 12) cuts.push([s.x0 - 12, s.x1 + 12]);
    }
    level.cutCount += cuts.length;
    for (const [a, b] of metroSplitIntervals(hx - HW + xEdge, hx + HW - xEdge, cuts, minLongitudinal)) {
      const x0 = r2(a), x1 = r2(b), y0 = r2(yc - halfW), y1 = r2(yc + halfW);
      doc.box(x0, y0, bottom, x1, y1, top, matBeam);
      const rec = { axis: "x", tag: axTag, x0, y0, x1, y1, z0: bottom, z1: top };
      level.beams.push(rec);
      footprints.push([x0, y0, x1, y1]);
    }
  }

  // —— 2) 三横梁：每根柱线一榀，只跨两排柱之间（两端留给边跨悬挑板，不撞隧道门洞） ——
  for (const xc of colsX) {
    const cuts = [];
    for (const h of holes) {
      if (xc + halfW > h[0] + 0.01 && xc - halfW < h[2] - 0.01) cuts.push([h[1], h[3]]);
    }
    for (const s of shelterRects) {
      if (xc + halfW > s.x0 - 12 && xc - halfW < s.x1 + 12) cuts.push([s.y0 - 12, s.y1 + 12]);
    }
    level.cutCount += cuts.length;
    for (const [a, b] of metroSplitIntervals(rowS, rowN, cuts, minTransverse)) {
      const y0 = r2(a), y1 = r2(b), x0 = r2(xc - halfW), x1 = r2(xc + halfW);
      doc.box(x0, y0, bottom, x1, y1, top, matBeam);
      const rec = { axis: "y", tag: `col_${Math.round(xc - hx)}`, x0, y0, x1, y1, z0: bottom, z1: top };
      level.beams.push(rec);
      footprints.push([x0, y0, x1, y1]);
    }
  }

  // —— 3) 柱帽：八边形加宽柱头，位于梁底正下方；探入洞口/安全屋时跳过该节点 ——
  const capSafeR = capitalRadius * 0.98;   // 略保守：接近八边形内切圆半径 42.5u
  for (const [cx, cy] of existingCols) {
    let skip = "";
    if (holes.some((h) => metroPointRectDist(cx, cy, h) <= capSafeR)) skip = "hole";
    else if (shelterRects.some((s) => metroPointRectDist(cx, cy, [s.x0, s.y0, s.x1, s.y1]) <= capitalRadius)) skip = "shelter";
    if (skip) {
      level.skippedCapitals.push({ cx: r2(cx), cy: r2(cy), reason: skip });
      continue;
    }
    const z0 = bottom - capitalHeight;
    doc.prism(octPts(cx, cy, capitalRadius), z0, bottom, matCap);
    level.capitals.push({ cx: r2(cx), cy: r2(cy), z0, z1: bottom, r: capitalRadius });
  }

  // —— 4) 中庭暗边梁：藏在楼板洞口内沿、板底以下，不占洞口上方空间 ——
  if (atriumHole) {
    const [ax0, ay0, ax1, ay1] = atriumHole;
    const ew = 20, ed = 30;
    const ez1 = top, ez0 = top - ed;
    const ringRects = [
      [ax0, ay0, ax1, ay0 + ew],               // 南沿
      [ax0, ay1 - ew, ax1, ay1],               // 北沿
      [ax0, ay0 + ew, ax0 + ew, ay1 - ew],     // 西沿
      [ax1 - ew, ay0 + ew, ax1, ay1 - ew],     // 东沿
    ];
    for (const [x0, y0, x1, y1] of ringRects) {
      const rx0 = r2(x0), ry0 = r2(y0), rx1 = r2(x1), ry1 = r2(y1);
      if (rx1 - rx0 < 2 || ry1 - ry0 < 2) continue;
      // 边梁顶面/底面/内侧面从洞口仰视均可见，全部用清水混凝土
      doc.box(rx0, ry0, ez0, rx1, ry1, ez1, matCap);
      level.ringBeams.push({ x0: rx0, y0: ry0, x1: rx1, y1: ry1, z0: ez0, z1: ez1 });
      footprints.push([rx0, ry0, rx1, ry1]);
    }
  }

  doc.endDetail();

  // —— 5) 汇总到 stats.metroStructure（由 coord2map 写入 gen.stats.json 供探针核对） ——
  if (!stats.metroStructure) {
    stats.metroStructure = {
      version: "R660",
      spec: {
        colOffsetsU: [-460, 0, 460], rowOffsetFromCenterU: HD - 170,
        beamDepthU: beamDepth, beamWidthU: beamWidth,
        capitalHeightU: capitalHeight, capitalRadiusU: capitalRadius,
        atriumEdgeWidthU: 20, atriumEdgeDepthU: 30,
        beamMaterial: "concrete/concrete_floor_02", detailEntity: "func_detail",
      },
      levels: [], totals: { levels: 0, beams: 0, capitals: 0, skippedCapitals: 0, ringBeams: 0 },
    };
  }
  stats.metroStructure.levels.push(level);
  const t = stats.metroStructure.totals;
  t.levels = stats.metroStructure.levels.length;
  t.beams = stats.metroStructure.levels.reduce((n, l) => n + l.beams.length, 0);
  t.capitals = stats.metroStructure.levels.reduce((n, l) => n + l.capitals.length, 0);
  t.skippedCapitals = stats.metroStructure.levels.reduce((n, l) => n + l.skippedCapitals.length, 0);
  t.ringBeams = stats.metroStructure.levels.reduce((n, l) => n + l.ringBeams.length, 0);
  stats.metroStructuralFrameLevels = t.levels;
  stats.metroStructuralBeams = t.beams;
  stats.metroStructuralCapitals = t.capitals;
  stats.metroStructuralRingBeams = t.ringBeams;
  return { footprints, level };
}

// 矩形差集：从 base 矩形里挖掉若干洞，返回剩余矩形列表（四叉切分，保证不重叠）
export function metroSubtractRects(base, holes) {
  let rects = [base.slice()];
  for (const h of holes) {
    const [hx0, hy0, hx1, hy1] = h;
    const next = [];
    for (const [x0, y0, x1, y1] of rects) {
      // 无交叠：原样保留
      if (hx1 <= x0 || hx0 >= x1 || hy1 <= y0 || hy0 >= y1) { next.push([x0, y0, x1, y1]); continue; }
      // 下条带（y0..hy0）
      if (hy0 > y0) next.push([x0, y0, x1, Math.min(y1, hy0)]);
      // 上条带（hy1..y1）
      if (hy1 < y1) next.push([x0, Math.max(y0, hy1), x1, y1]);
      // 中间水平带按洞的 x 切成左右两块
      const my0 = Math.max(y0, hy0), my1 = Math.min(y1, hy1);
      if (my1 > my0) {
        if (hx0 > x0) next.push([x0, my0, Math.min(x1, hx0), my1]);
        if (hx1 < x1) next.push([Math.max(x0, hx1), my0, x1, my1]);
      }
    }
    rects = next;
  }
  return rects.filter(([x0, y0, x1, y1]) => x1 - x0 > 1 && y1 - y0 > 1);
}

// 一组双跑折返楼梯（两跑并行：北道向东上、东端休息平台折返、南道向西上）：
// 每跑 6 级、每级升 15、踏面 26；总升 180 正好一层。梯板厚 18（上下层叠时底面仍留足净空）。
function metroBuildSwitchback(doc, s, zStart, zEnd, stepMat) {
  const steps = 6, run = 26, rise = (zEnd - zStart) / (steps * 2);
  const lane = 88, gap = 14;
  const x0 = s.x0, cy = s.cy;
  // 北道 y∈[cy+7, cy+95]，南道 y∈[cy-95, cy-7]
  const nY0 = cy + gap / 2, nY1 = cy + gap / 2 + lane;
  const sY0 = cy - gap / 2 - lane, sY1 = cy - gap / 2;
  let n = 0;
  for (let k = 0; k < steps; k++) {
    const sx0 = x0 + k * run, sx1 = sx0 + run;
    const top = zStart + rise * (k + 1);
    // 【R603-Q4 视觉修正】踏步改为落地实心（从本层楼面 zStart 起砌），侧面用浅色石材而非金属板，
    //   避免原 18 厚悬空薄板从洞内仰视像一堆黑方块。
    doc.box(sx0, nY0, zStart, sx1, nY1, top, stepMat);
    n++;
  }
  const midX0 = x0 + steps * run, midX1 = x0 + 246;
  const midZ = zStart + rise * steps;
  // 东端休息平台：顶面 midZ，实心落地到 zStart（下接本层地面，视觉稳固且不挡梯道）
  doc.box(midX0, cy - 102, zStart, midX1, cy + 102, midZ, stepMat);
  for (let k = 0; k < steps; k++) {
    const sx1 = midX0 - k * run, sx0 = sx1 - run;
    const top = midZ + rise * (k + 1);
    doc.box(sx0, sY0, zStart, sx1, sY1, top, stepMat);
    n++;
  }
  return n;
}

// 洞口护栏：洞边沿外侧排 6 厚钢化玻璃 + 10 宽金属扶手（高 46），skipWest 留出楼梯入口
function metroBuildRail(doc, hole, z, skipWest) {
  const [x0, y0, x1, y1] = hole;
  const mG = { top: "glass/urban_glass_03", side: "glass/urban_glass_03", bottom: "glass/urban_glass_03" };
  const mM = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
  const edges = [];
  edges.push([x0, y1, x1, y1 + 6]);              // 北沿
  edges.push([x0, y0 - 6, x1, y0]);              // 南沿
  edges.push([x1, y0 - 6, x1 + 6, y1 + 6]);      // 东沿
  // 【R603-Q4 修正】skipWest 只留西侧「南半段」出口（上层到达道在南半段），北半段下潜梯口仍须围栏防坠落
  if (!skipWest) edges.push([x0 - 6, y0 - 6, x0, y1 + 6]); // 西沿整段（中庭四边）
  else edges.push([x0 - 6, (y0 + y1) / 2, x0, y1 + 6]);    // 西沿北半段
  let seg = 0;
  for (const [ax, ay, bx, by] of edges) {
    doc.box(ax, ay, z + 2, bx, by, z + 42, mG);
    doc.box(ax - 1, ay - 1, z + 42, bx + 1, by + 1, z + 48, mM);
    seg++;
  }
  return seg;
}

function buildMetroHub(c) {
  const {
    doc, opt, stats, r2, hx, hy, HW, HD, zF, zC,
    z3, z2, z1, ceilZ, hallIdx, snMat, variant, theme,
    mrng, octPts, placeExitSign, benchScale, log, stationScale,
  } = c;
  const S = Number.isFinite(stationScale) && stationScale > 0 ? stationScale : 1;
  const K = (v) => Math.round(v * S);
  const wallTile = (hallIdx % 2 === 0) ? "coord2map/metro_wall_tile_a" : "coord2map/metro_wall_tile_b";
  const mWall = { top: wallTile, side: wallTile, bottom: wallTile };
  const mMet = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
  const mAccent = { top: theme.accent, side: theme.accent, bottom: theme.accent };
  const mGlass = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "coord2map/window_glass" };
  const mGlassLit = { top: "coord2map/window_glass_lit", side: "coord2map/window_glass_lit", bottom: "coord2map/window_glass_lit" };
  const mGlassLit2 = { top: "coord2map/window_glass_lit2", side: "coord2map/window_glass_lit2", bottom: "coord2map/window_glass_lit2" };
  const mSlab2 = { top: "concrete/concrete_floor_02", side: "metal/metalwall003a", bottom: "coord2map/metro_ceiling_panel" };
  const mSlab1 = { top: "coord2map/metro_platform_floor", side: "metal/metalwall003a", bottom: "coord2map/metro_ceiling_panel" };
  const mSoffit = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "coord2map/metro_ceiling_panel" };
  const lw = 12; // 四周内衬厚度：封住 A 段外墙 z2 以上旧门洞并做 B1/B2 室内精装面

  // —— 关键锚点（乘站体倍率 S，保证 c1 1.00 / c2 1.04 / c3 1.08 按比例舒展）——
  const stairEN = { x0: hx + K(170), cy: hy + K(250), key: "en" };
  const stairWS = { x0: hx - K(506), cy: hy - K(250), key: "ws" };
  const stairs = [stairEN, stairWS];
  const ex = hx + K(640), ey = hy - K(340);        // 电梯井中心（东南象限）
  const shaftIn = opt.metroShaftHalfW ?? 96, shaftOut = shaftIn + 18, doorW = 60, doorH = 96;
  const elevName = "metro_hub_elevator";
  // 中庭洞口：仅 variant=1（橙线·中庭挑空）在 B2 楼板开洞，可俯瞰下方列车
  const atrium = variant === 1 ? [hx - K(260), hy - K(120), hx + K(420), hy + K(128)] : null;

  // —— 1) 洞表与 B2 / B1 楼板 ——
  // 【R603-Q4 NAV 修正】原两组楼梯在 B3→B2 与 B2→B1 共用同一平面洞口，踏步改为实心落地后，
  //   上层梯段恰好压在下层到达口上方，把 B2/B1 整层从 NAV 里封死；现改为每层各用一座独立梯井：
  //   EN 梯只走 B3→B2（开 B2 板洞），WS 梯只走 B2→B1（开 B1 板洞），中间经 B2 站厅自然换乘。
  const stairENHole = [stairEN.x0, stairEN.cy - 102, stairEN.x0 + 246, stairEN.cy + 102];
  const stairWSHole = [stairWS.x0, stairWS.cy - 102, stairWS.x0 + 246, stairWS.cy + 102];
  const elevHole = [ex - shaftIn, ey - shaftIn, ex + shaftIn, ey + shaftIn];
  const b2Holes = [stairENHole, elevHole].concat(atrium ? [atrium] : []);
  const b1Holes = [stairWSHole, elevHole];
  const hallRect = [hx - HW, hy - HD, hx + HW, hy + HD];
  let slabB2 = 0, slabB1 = 0;
  for (const [x0, y0, x1, y1] of metroSubtractRects(hallRect, b2Holes)) {
    doc.box(x0, y0, z2 - 20, x1, y1, z2, mSlab2); slabB2++;
  }
  for (const [x0, y0, x1, y1] of metroSubtractRects(hallRect, b1Holes)) {
    doc.box(x0, y0, z1 - 20, x1, y1, z1, mSlab1); slabB1++;
  }
  // B1 顶棚：在结构顶 zC 下方 8 厚铺一层 metro_ceiling_panel（底面 -200），封闭 B1 并压出 164u 净高
  doc.box(hx - HW, hy - HD, zC - 8, hx + HW, hy + HD, zC, mSoffit);
  stats.metroHubSlabPieces = slabB2 + slabB1;
  stats.metroHubAtrium = atrium ? 1 : 0;

  // —— 1a) 【R660】枢纽三层板下结构框架：B3 站台顶（B2 板底）、B2 站厅顶（B1 板底）、
  //   B1 地下街顶（结构 soffit 底）各做一套“两纵三横主梁 + 柱帽”。
  //   电梯井壁本身是核心筒，框架梁在核心筒外皮断开；中庭洞在 B3 顶做 20×30u 暗边梁。
  const elevatorBlock = [ex - shaftOut, ey - shaftOut, ex + shaftOut, ey + shaftOut];
  const hubCols = [];
  for (const cxOff of [-460, 0, 460]) {
    for (const cyOff of [-(HD - 170), HD - 170]) hubCols.push([hx + cxOff, hy + cyOff]);
  }
  const hubFrameB3 = metroBuildStructuralFrame({
    doc, octPts, stats, hx, hy, HW, HD, zTop: z2 - 20,
    existingCols: hubCols,
    holes: [stairENHole, elevatorBlock].concat(atrium ? [atrium] : []),
    atriumHole: atrium, levelTag: "hub_b3_ceiling", minLongitudinal: 48, minTransverse: 72,
  });
  const hubFrameB2 = metroBuildStructuralFrame({
    doc, octPts, stats, hx, hy, HW, HD, zTop: z1 - 20,
    existingCols: hubCols, holes: [stairWSHole, elevatorBlock],
    levelTag: "hub_b2_ceiling", minLongitudinal: 48, minTransverse: 72,
  });
  const hubFrameB1 = metroBuildStructuralFrame({
    doc, octPts, stats, hx, hy, HW, HD, zTop: zC - 8,
    existingCols: hubCols, holes: [],
    levelTag: "hub_b1_ceiling", minLongitudinal: 48, minTransverse: 72,
  });
  const hubCutB3 = hubFrameB3.footprints, hubCutB2 = hubFrameB2.footprints, hubCutB1 = hubFrameB1.footprints;

  // —— 1b) 三层吊顶灯槽（视觉发光条，配合实体 light 使用）：沿 X 向长条，遇楼板洞口自动断开 ——
  //   【R603-Q4 视觉精修】旧实拍 Q2/Q3 天花板是一整片灰铝板没有任何灯具，空得像仓库；补连续灯槽后
  //   天花有节奏，同时给出“光源在哪”的视觉依据。B3 吊顶=B2 板底，B2 吊顶=B1 板底，B1 吊顶=结构 soffit。
  {
    const mTube = { top: "TOOLS/TOOLSNODRAW", side: "metal/metalwall003a", bottom: "coord2map/metro_light_tube" };
    let tubeN = 0;
    const addStrips = (zUnder, holes, ys, halfW = 12) => {
      for (const yc of ys) {
        let spans = [[hx - HW + 70, hx + HW - 70]];
        for (const [hx0, hy0, hx1, hy1] of holes) {
          if (yc + halfW + 8 <= hy0 || yc - halfW - 8 >= hy1) continue;   // 这条灯槽不经过该洞口
          const next = [];
          for (const [a, b] of spans) {
            if (hx1 + 14 <= a || hx0 - 14 >= b) { next.push([a, b]); continue; }
            if (hx0 - 14 > a) next.push([a, hx0 - 14]);
            if (hx1 + 14 < b) next.push([hx1 + 14, b]);
          }
          spans = next;
        }
        for (const [a, b] of spans) {
          if (b - a < 48) continue;
          doc.box(a, yc - halfW, zUnder - 7, b, yc + halfW, zUnder, mTube);
          tubeN++;
        }
      }
    };
    // 【R660】灯槽同时避让楼板洞口与结构梁（梁宽 28u，addStrips 自带 14u 退让余量）
    addStrips(z2 - 20, b2Holes.concat(hubCutB3), [hy - HD * 0.34, hy, hy + HD * 0.34]);   // B3 站台吊顶
    addStrips(z1 - 20, b1Holes.concat(hubCutB2), [hy - HD * 0.30, hy + HD * 0.30]);        // B2 站厅吊顶
    addStrips(zC - 8, hubCutB1, [hy - HD * 0.34, hy, hy + HD * 0.34]);                     // B1 地下街吊顶
    stats.metroHubLightFixtures = tubeN;
  }

  // —— 2) 四周内衬墙：从 B2 板底 z2-20 一直到结构顶 zC，封住旧外墙门洞上半段 ——
  doc.box(hx - HW, hy - HD, z2 - 20, hx - HW + lw, hy + HD, zC, mWall);
  doc.box(hx + HW - lw, hy - HD, z2 - 20, hx + HW, hy + HD, zC, mWall);
  doc.box(hx - HW + lw, hy - HD, z2 - 20, hx + HW - lw, hy - HD + lw, zC, mWall);
  doc.box(hx - HW + lw, hy + HD - lw, z2 - 20, hx + HW - lw, hy + HD, zC, mWall);
  // 主题色腰带：B1/B2 四面各一圈 16 高（贴内衬内表面 4 厚），三图蓝/橙/黄一眼可辨
  let stripes = 0;
  for (const zz of [z1, z2]) {
    const zb = zz + 96, zt = zz + 112;
    doc.box(hx - HW + lw, hy - HD + lw, zb, hx - HW + lw + 4, hy + HD - lw, zt, mAccent);
    doc.box(hx + HW - lw - 4, hy - HD + lw, zb, hx + HW - lw, hy + HD - lw, zt, mAccent);
    doc.box(hx - HW + lw, hy - HD + lw, zb, hx + HW - lw, hy - HD + lw + 4, zt, mAccent);
    doc.box(hx - HW + lw, hy + HD - lw - 4, zb, hx + HW - lw, hy + HD - lw, zt, mAccent);
    stripes += 4;
  }
  stats.metroHubAccentStripes = stripes;

  // —— 3) 两组双跑折返楼梯 × 两层（B3→B2、B2→B1），共 48 级 ——
  // 【R603-Q4 视觉修正】踏面用水磨石防滑砖、侧面用浅色石材、底面省面，实心落地后不再像悬空金属块
  const mStep = { top: "coord2map/metro_platform_floor", side: "concrete/concrete_floor_02", bottom: "TOOLS/TOOLSNODRAW" };
  let flights = 0, stepsN = 0, railSeg = 0, stairLightN = 0;
  // 每层独立梯井：EN 梯 B3→B2，WS 梯 B2→B1，均为 12 级实心落地折返梯
  for (const [s, za, zb] of [[stairEN, z3, z2], [stairWS, z2, z1]]) {
    stepsN += metroBuildSwitchback(doc, s, za, zb, mStep);
    flights++;
    // 每座梯井补 2 盏小灯（下跑中段 + 东端休息平台上方），解决暗片实测 18%~26% 的问题
    for (const [lx, ly, lz] of [
      [s.x0 + 78, s.cy, za + 128],
      [s.x0 + 198, s.cy, za + 142],
    ]) {
      doc.entity("light", {
        origin: `${r2(lx)} ${r2(ly)} ${r2(lz)}`,
        // 【R603-Q4 曝光修正】楼梯井壁灯 155/440 使白瓷砖局部过曝（Q3_l 27%），降至 115/400
        // 【R603-Q5-M15】36 帧组均 94.1~98.9 低于 checklist 105–135；梯井壁灯回调至 132/450（仅 +15%，低于首版 155/440）
        _light: `${theme.light} 132`, _distance: "450", _lightHDR: "-1 -1 -1 1",
      });
      stairLightN++;
    }
  }
  railSeg += metroBuildRail(doc, stairENHole, z2, true); // B2 楼板洞口护栏（EN 梯到达口：西侧留南半）
  railSeg += metroBuildRail(doc, stairWSHole, z1, true); // B1 楼板洞口护栏（WS 梯到达口：西侧留南半）
  if (atrium) railSeg += metroBuildRail(doc, atrium, z2, false); // 中庭四边玻璃护栏
  stats.metroHubFlights = flights;
  stats.metroHubStairs = stepsN;
  stats.metroHubRailSegs = railSeg;
  stats.metroHubStairLights = stairLightN;

  // —— 4) 电梯（M25）：金属井道 + 轿厢 func_elevator + B3/B2/B1 三停 + 厅门/轿厢门/按钮/铃 ——
  const shaftMat = { top: wallTile, side: wallTile, bottom: "TOOLS/TOOLSNODRAW" };
  // 东 / 北 / 南三面整板
  doc.box(ex + shaftIn, ey - shaftIn, z3, ex + shaftOut, ey + shaftIn, zC, shaftMat);
  doc.box(ex - shaftIn, ey + shaftIn, z3, ex + shaftIn, ey + shaftOut, zC, shaftMat);
  doc.box(ex - shaftIn, ey - shaftOut, z3, ex + shaftIn, ey - shaftIn, zC, shaftMat);
  // 西面（面向站厅开门）：按三层门洞分段，每层门洞 y∈[ey-30,ey+30]、高 96
  const stops = [{ name: "b3", z: z3 }, { name: "b2", z: z2 }, { name: "b1", z: z1 }];
  const cabHalf = 84, cabH = 112, cabT = 12;
  let curZ = z3;
  for (const st of stops) {
    if (st.z > curZ + 0.5) doc.box(ex - shaftOut, ey - shaftIn, curZ, ex - shaftIn, ey + shaftIn, st.z, shaftMat);
    doc.box(ex - shaftOut, ey - shaftIn, st.z, ex - shaftIn, ey - doorW / 2, st.z + doorH, shaftMat);
    doc.box(ex - shaftOut, ey + doorW / 2, st.z, ex - shaftIn, ey + shaftIn, st.z + doorH, shaftMat);
    curZ = st.z + doorH;
  }
  doc.box(ex - shaftOut, ey - shaftIn, curZ, ex - shaftIn, ey + shaftIn, zC, shaftMat);

  // 【R662】三层电梯门槛板：井道西壁内皮 ex-shaftIn 到轿厢西面 ex-cabHalf 之间有 12u 净缝，
  // 原来只有空气，轿厢平层后跨门会踩空；补固定门槛（宽 56 与厅/轿门净门洞齐、厚 12、顶面=停靠层行走面）。
  let hubElevatorSills = 0;
  for (const st of stops) {
    doc.box(ex - shaftIn, ey - doorW / 2 + 2, st.z - 12, ex - cabHalf, ey + doorW / 2 - 2, st.z, mMet);
    hubElevatorSills++;
  }
  stats.metroHubElevatorSills = hubElevatorSills;

  // 轿厢：半宽 84、净高 112，西壁留 60×96 门洞；含扶手、按钮板与顶板（随 func_elevator 整体升降）
  const cabBoxes = [
    [ex - cabHalf, ey - cabHalf, z3 - 12, ex + cabHalf, ey + cabHalf, z3],                              // 地板
    [ex + cabHalf - cabT, ey - cabHalf, z3, ex + cabHalf, ey + cabHalf, z3 + cabH],                     // 东壁
    [ex - cabHalf, ey + cabHalf - cabT, z3, ex + cabHalf, ey + cabHalf, z3 + cabH],                     // 北壁
    [ex - cabHalf, ey - cabHalf, z3, ex + cabHalf, ey - cabHalf + cabT, z3 + cabH],                     // 南壁
    [ex - cabHalf, ey - cabHalf, z3, ex - cabHalf + cabT, ey - doorW / 2, z3 + cabH],                   // 西壁·门南柱
    [ex - cabHalf, ey + doorW / 2, z3, ex - cabHalf + cabT, ey + cabHalf, z3 + cabH],                   // 西壁·门北柱
    [ex - cabHalf, ey - doorW / 2, z3 + doorH, ex - cabHalf + cabT, ey + doorW / 2, z3 + cabH],         // 西壁·门楣
    [ex - cabHalf, ey - cabHalf, z3 + cabH, ex + cabHalf, ey + cabHalf, z3 + cabH + 12],                // 顶板
    [ex - cabHalf, ey - cabHalf, z3 - 3, ex + cabHalf, ey + cabHalf, z3 - 0.5],                          // 碰撞垫 1
    [ex - cabHalf - 32, ey - cabHalf - 32, z3 - 3, ex + cabHalf + 32, ey + cabHalf + 32, z3 - 0.5],      // 碰撞垫 2
    [ex + cabHalf - cabT - 5, ey - 56, z3 + 42, ex + cabHalf - cabT - 1, ey + 56, z3 + 46],             // 东壁扶手
    [ex - 56, ey + cabHalf - cabT - 5, z3 + 42, ex + 56, ey + cabHalf - cabT - 1, z3 + 46],             // 北壁扶手
    [ex - 56, ey - cabHalf + cabT + 1, z3 + 42, ex + 56, ey - cabHalf + cabT + 5, z3 + 46],             // 南壁扶手
    [ex + cabHalf - cabT - 5, ey - 46, z3 + 46, ex + cabHalf - cabT - 1, ey + 46, z3 + 80],             // 东壁按钮面板
  ];
  const elevOut = [
    ["OnReachedTop", `${elevName}_halldoor_b1`, "Open", "", "0", "-1"],
    ["OnReachedTop", `${elevName}_cabdoor`, "Open", "", "0", "-1"],
    ["OnReachedTop", `${elevName}_bell`, "PlaySound", "", "0", "-1"],
    ["OnReachedBottom", `${elevName}_halldoor_b3`, "Open", "", "0", "-1"],
    ["OnReachedBottom", `${elevName}_cabdoor`, "Open", "", "0", "-1"],
    ["OnReachedBottom", `${elevName}_bell`, "PlaySound", "", "0", "-1"],
  ];
  doc.brushEntityMulti("func_elevator", {
    targetname: elevName,
    origin: `${r2(ex)} ${r2(ey)} ${r2(z3)}`,
    top: `${r2(ex)} ${r2(ey)} ${r2(z1)}`,
    bottom: `${r2(ex)} ${r2(ey)} ${r2(z3)}`,
    speed: "44", acceleration: "44", spawnflags: "0",
  }, cabBoxes, "metal/metalwall003a", elevOut, 0.075);
  // 三层停靠点：B1 由 OnReachedTop、B3 由 OnReachedBottom 触发，B2 中间层由 info_elevator_floor.OnReachedFloor 触发
  for (const st of stops) {
    const isEnd = st.name === "b1" || st.name === "b3";
    const floorOut = isEnd ? [] : [
      ["OnReachedFloor", `${elevName}_halldoor_b2`, "Open", "", "0", "-1"],
      ["OnReachedFloor", `${elevName}_cabdoor`, "Open", "", "0", "-1"],
      ["OnReachedFloor", `${elevName}_bell`, "PlaySound", "", "0", "-1"],
    ];
    doc.entity("info_elevator_floor", {
      targetname: st.name,
      origin: `${r2(ex)} ${r2(ey)} ${r2(st.z + 16)}`,
    }, floorOut);
    // 厅门：贴井道西面，angles 0 90 0 让门板沿 Y 向一侧滑开，distance 60 全开
    doc.brushEntityMulti("func_door", {
      targetname: `${elevName}_halldoor_${st.name}`,
      origin: `${r2(ex - shaftOut + 9)} ${r2(ey)} ${r2(st.z + doorH / 2)}`,
      angles: "0 90 0", speed: "80", wait: "2", lip: "8", distance: "60", spawnflags: "0",
    }, [[ex - shaftOut, ey - doorW / 2 + 2, st.z, ex - shaftIn, ey + doorW / 2 - 2, st.z + doorH]], mMet, null, 0.05);
    // 厅外呼叫按钮（西侧候梯厅，门洞北旁）
    doc.entity("func_button", {
      targetname: `${elevName}_hallbtn_${st.name}`,
      origin: `${r2(ex - shaftOut - 14)} ${r2(ey + doorW / 2 + 22)} ${r2(st.z + 46)}`,
      wait: "1", speed: "5", lip: "0", spawnflags: "1024",
    }, [["OnPressed", elevName, "MoveToFloor", st.name, "0", "-1"]]);
    // 【R603-Q4 视觉精修】电梯门套（金属门框 + 主题色门槛 + 门楣到站灯牌 + 呼梯按钮实体面板）：
    //   旧实拍电梯只是白瓷砖盒子上一个黑洞；补门套后三层候梯厅一眼能认出电梯口。
    {
      const xF0 = ex - shaftOut - 6, xF1 = ex - shaftOut;
      doc.box(xF0, ey - doorW / 2 - 14, st.z, xF1, ey - doorW / 2, st.z + doorH + 10, mMet);
      doc.box(xF0, ey + doorW / 2, st.z, xF1, ey + doorW / 2 + 14, st.z + doorH + 10, mMet);
      doc.box(xF0, ey - doorW / 2 - 14, st.z + doorH, xF1, ey + doorW / 2 + 14, st.z + doorH + 10, mMet);
      // 门槛主题色条（与楼层腰带同色，贴地 4 高不挡通行）
      doc.box(xF0, ey - doorW / 2, st.z, xF0 + 2, ey + doorW / 2, st.z + 4, mAccent);
      // 门楣上方到站灯牌（自发光玻璃 + 金属外框），朝西面向候梯厅
      doc.box(xF0 - 2, ey - 20, st.z + doorH + 14, xF1, ey + 20, st.z + doorH + 34, mMet);
      doc.box(xF0 - 4, ey - 16, st.z + doorH + 17, xF0 - 2, ey + 16, st.z + doorH + 31, mGlassLit);
      // 呼梯按钮金属面板（在按钮实体正后方，给出可交互物的视觉落点）
      doc.box(xF1 - 10, ey + doorW / 2 + 14, st.z + 34, xF1, ey + doorW / 2 + 30, st.z + 58, mMet);
      doc.box(xF1 - 12, ey + doorW / 2 + 19, st.z + 43, xF1 - 10, ey + doorW / 2 + 25, st.z + 49, mAccent);
    }
    // 厢内选层按钮（parentname=电梯，随轿厢移动）
    const byOff = st.name === "b3" ? -28 : (st.name === "b2" ? 0 : 28);
    doc.entity("func_button", {
      targetname: `${elevName}_cabbtn_${st.name}`,
      parentname: elevName,
      origin: `${r2(ex + cabHalf - cabT - 6)} ${r2(ey + byOff)} ${r2(z3 + 64)}`,
      wait: "1", speed: "5", lip: "0", spawnflags: "1024",
    }, [["OnPressed", elevName, "MoveToFloor", st.name, "0", "-1"]]);
    stats.metroHubElevatorStops = (stats.metroHubElevatorStops || 0) + 1;
  }
  // 轿厢门（随电梯）：盖住轿厢西壁门洞
  doc.brushEntityMulti("func_door", {
    targetname: `${elevName}_cabdoor`,
    parentname: elevName,
    origin: `${r2(ex - cabHalf + 6)} ${r2(ey)} ${r2(z3 + doorH / 2)}`,
    angles: "0 90 0", speed: "80", wait: "2", lip: "8", distance: "60", spawnflags: "0",
  }, [[ex - cabHalf + 1, ey - doorW / 2 + 2, z3, ex - cabHalf + cabT, ey + doorW / 2 - 2, z3 + doorH]], mMet, null, 0.05);
  // 【R701】到层提示音：旧写法 message="plats/elevbell1.wav" 在游戏目录与 4 套 pak01 VPK 里都不存在（无音源），
  //   spawnflags="1"（EVERYWHERE，缺 START_SILENT=16｜NOT_LOOPING=32）会让 ambient_generic 开图即循环并置
  //   m_fActive=true 使到达时 PlaySound 被 if(!m_fActive) 吞掉，volume 也不是源码认的键。
  //   改：官方真实存在的 buttons/bell1.wav（0.69s 单次铃响，RMS≈0.251；health=4 → 有效响度≈0.10），
  //   spawnflags=48（静默起始+单次不循环）、pitch=100、radius=600；由到层输出 PlaySound 单次触发。
  doc.entity("ambient_generic", {
    targetname: `${elevName}_bell`,
    origin: `${r2(ex)} ${r2(ey)} ${r2(z3 + 64)}`,
    message: "buttons/bell1.wav", health: "4", radius: "600", pitch: "100", spawnflags: "48",
  });
  doc.entity("light", {
    parentname: elevName,
    origin: `${r2(ex)} ${r2(ey)} ${r2(z3 + cabH - 12)}`,
    _light: "255 240 210 210", _distance: "300", _lightHDR: "-1 -1 -1 1",
  });
  // 每层候梯厅补一盏小灯（照亮井道门外墙砖，避免电梯口黑洞；实拍 Q5_f 过曝 26%，强度 150→95；
  //   【R603-Q4 曝光再修】c2（×1.04 暖橙主题）Q5_f 白瓷砖过曝 27.3%，强度再降至 65/280，三图统一）
  for (const st of stops) {
    doc.entity("light", {
      origin: `${r2(ex - shaftOut - 60)} ${r2(ey)} ${r2(st.z + 128)}`,
      // 【R603-Q5-M15】候梯厅补光 65/280 偏暗（Q5 组均值垫底），略抬到 82/330；低于主灯避免白墙过曝
      _light: `${theme.light} 82`, _distance: "330",
    });
  }
  stats.metroHubElevators = 1;

  // 材料/装饰随机流：只使用 mrng（metroSeed 决定），与主线 rng 序列隔离，保证 A 段三图旧逻辑不受扰动
  const rnd = () => mrng();

// —— 5) 可进入废车厢 ×2（R629-M26）：北侧月台 + 南侧月台，固定车体 500×130、内净高 122 ——
  // 【R629-M26】车体长宽改为三图固定（不随站体 S 拉伸）：旧版用 K(700) 缩放车体但门洞仍固定 106/170 偏移，
  //   导致 c2/c3 北车门与安全栏开口错位（c3 仅重叠 8u，实际过不去）。改为固定 500×130 后，
  //   两扇南/北门中心恒为 hx−562 / hx−256，与枢纽站安全栏开口严格对齐；车体照常容纳两排座椅与拾取物。
  {
    const wx0 = hx - 700, wx1 = hx - 200;
    const cf = z3 + 10, cr = z3 + 132, ct = 12;
    // 【R603-Q4 视觉再修】metal/metalwall003a 实拍像脏混凝土，车体用自制不锈钢蒙皮/深蓝座椅/防滑地板。
    const mCarBody = { top: "coord2map/metro_car_body", side: "coord2map/metro_car_body", bottom: "coord2map/metro_car_body" };
    const mCarLivery = { top: theme.accent, side: theme.accent, bottom: theme.accent };
    const mCarFloor = { top: "coord2map/metro_car_floor", side: "coord2map/metro_car_body", bottom: "coord2map/metro_car_body" };
    const mCarSeat = { top: "coord2map/metro_car_seat", side: "coord2map/metro_car_seat", bottom: "coord2map/metro_car_seat" };
    const mWin = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "coord2map/window_glass" };
    const da = [wx0 + 106, wx0 + 170], db = [wx0 + 412, wx0 + 476]; // 64 宽门洞，与安全栏开口对齐
    const zw0 = cf, zw1 = cf + 58, zw2 = cf + 102, zw3 = cr; // 下墙带 / 窗带 / 上墙带
    // 车厢内行李/箱体摆放：相对“朝月台门墙”的距离 t 与横向 dx 定义，南北车镜像复用同一张表
    const carPropsSpec = [
      ["models/props_unique/airport/luggage1.mdl", 100, 70, 25],
      ["models/props_unique/airport/luggage2.mdl", 245, 64, 140],
      ["models/props_unique/airport/luggage3.mdl", 418, 58, 200],
      ["models/props_unique/airport/luggage4.mdl", 54, 64, 90],
      ["models/props_junk/plasticcrate01a.mdl", 360, 66, 35],
    ];

    for (const side of [1, -1]) {
      // side=+1 北车（门朝南/朝站台中心）；side=-1 南车（门朝北/朝站台中心）
      const wy0 = side > 0 ? hy + 215 : hy - 345;
      const wy1 = side > 0 ? hy + 345 : hy - 215;
      const wallFace = side > 0 ? wy0 : wy1;        // 朝站台的门墙外皮
      const farWall = side > 0 ? wy1 : wy0;         // 靠外墙一侧
      const ecy = (wy0 + wy1) / 2;
      const innerY = (t) => wallFace + side * t;    // 从门墙向车内量 t 的世界 Y
      const yPair = (ta, tb) => [Math.min(innerY(ta), innerY(tb)), Math.max(innerY(ta), innerY(tb))];
      const faceLo = Math.min(wallFace, wallFace + side * ct);
      const faceHi = Math.max(wallFace, wallFace + side * ct);
      const farLo = Math.min(farWall, farWall - side * ct);
      const farHi = Math.max(farWall, farWall - side * ct);
      const frameLo = Math.min(wallFace - side * 4, wallFace + side * ct);
      const frameHi = Math.max(wallFace - side * 4, wallFace + side * ct);
      const signLo = wallFace - 2, signHi = wallFace + 2;
      const keyId = side > 0 ? "alley" : "control";
      const cardMat = side > 0 ? "coord2map/neon_tube_amber" : "coord2map/neon_tube_cyan";
      // 【R692 修复】rendercolor 必须写 4 分量带 alpha=255：VBSP 会把实体 key 按字母序重排
      //   （renderamt 恒排在 rendercolor 前），3 分量颜色经 V_StringToColor32 会把 alpha 清 0，
      //   导致门禁卡光晕即使在 rm5/renderamt=255 下仍完全不可见。
      const glowColor = side > 0 ? "255 190 86 255" : "110 220 255 255";

      // 地板（顶面 z3+10，10u 一步可跨上）与车顶
      doc.box(wx0, wy0, z3 + 4, wx1, wy1, cf, mCarFloor);
      doc.box(wx0 - 4, wy0 - 4, cr, wx1 + 4, wy1 + 4, cr + 12, mCarBody);

      // 朝站台的门墙：沿 X 分段，门洞处不砌墙，窗带嵌玻璃，下裙线路色
      const sSegs = [[wx0, da[0]], [da[1], db[0]], [db[1], wx1]];
      for (const [xa, xb] of sSegs) {
        doc.box(xa, faceLo, zw0, xb, faceHi, zw1, mCarLivery);
        // 上下 5u 窗台/窗楣 + 中间凹 3u 真玻璃带
        doc.box(xa, faceLo, zw1, xb, faceHi, zw1 + 5, mCarBody);
        doc.box(xa, faceLo + 3, zw1 + 5, xb, faceHi - 3, zw2 - 5, mWin);
        doc.box(xa, faceLo, zw2 - 5, xb, faceHi, zw2, mCarBody);
        doc.box(xa, faceLo, zw2, xb, faceHi, zw3, mCarBody);
      }
      for (const d of [da, db]) {
        // 门洞上方门楣墙
        doc.box(d[0], faceLo, zw2, d[1], faceHi, zw3, mCarBody);
        // 门框两侧竖柱（朝站台凸出 4u，金属收边）
        doc.box(d[0] - 4, frameLo, zw0, d[0], frameHi, zw2, mCarBody);
        doc.box(d[1], frameLo, zw0, d[1] + 4, frameHi, zw2, mCarBody);
        // 门楣上方到站灯牌（自发光小横条）
        doc.box(d[0] + 16, signLo, zw2 + 4, d[1] - 16, signHi, zw2 + 16, mGlassLit);
      }

      // 外墙：下裙线路色 + 上下金属窗台/窗楣 + 中间真玻璃带
      doc.box(wx0, farLo, zw0, wx1, farHi, zw1, mCarLivery);
      doc.box(wx0, farLo, zw1, wx1, farHi, zw1 + 5, mCarBody);
      doc.box(wx0, farLo + 3, zw1 + 5, wx1, farHi - 3, zw2 - 5, mWin);
      doc.box(wx0, farLo, zw2 - 5, wx1, farHi, zw2, mCarBody);
      doc.box(wx0, farLo, zw2, wx1, farHi, zw3, mCarBody);

      // 西端墙：下裙线路色 + 金属窗台/窗楣 + 中间真玻璃带
      doc.box(wx0, wy0, zw0, wx0 + ct, wy1, zw1, mCarLivery);
      doc.box(wx0, wy0, zw1, wx0 + ct, wy1, zw1 + 5, mCarBody);
      doc.box(wx0 + 3, wy0 + 2, zw1 + 5, wx0 + ct - 3, wy1 - 2, zw2 - 5, mWin);
      doc.box(wx0, wy0, zw2 - 5, wx0 + ct, wy1, zw2, mCarBody);
      doc.box(wx0, wy0, zw2, wx0 + ct, wy1, zw3, mCarBody);

      // 东端墙：中心留 64×92 门洞通月台，下裙线路色
      doc.box(wx1 - ct, wy0, zw0, wx1, ecy - 32, zw1, mCarLivery);
      doc.box(wx1 - ct, ecy + 32, zw0, wx1, wy1, zw1, mCarLivery);
      doc.box(wx1 - ct, ecy - 32, zw2, wx1, ecy + 32, zw3, mCarBody);
      doc.box(wx1 - ct, wy0, zw1, wx1, ecy - 32, zw2, mCarBody);
      doc.box(wx1 - ct, ecy + 32, zw1, wx1, wy1, zw2, mCarBody);
      doc.box(wx1 - ct, wy0, zw1, wx1 - 4, ecy - 32, zw2, mCarBody);
      doc.box(wx1 - ct, ecy + 32, zw1, wx1 - 4, wy1, zw2, mCarBody);

      // 竖向金属框（门墙/外墙每 120u 一根 8 宽立柱，压在窗带上；门洞处避让）
      for (let mx = wx0 + 60; mx < wx1 - 30; mx += 120) {
        const inDoor = (mx > da[0] - 8 && mx < da[1] + 8) || (mx > db[0] - 8 && mx < db[1] + 8);
        if (!inDoor) doc.box(mx - 4, faceLo - 3, zw1 - 2, mx + 4, faceHi + 3, zw2 + 2, mCarBody);
        doc.box(mx - 4, farLo - 3, zw1 - 2, mx + 4, farHi + 3, zw2 + 2, mCarBody);
      }

      // 车内两排金属长椅（靠外墙一侧）+ 顶吊杆/立杆
      const [seatLo, seatHi] = yPair(74, 108);
      doc.box(wx0 + 60, seatLo, cf, wx0 + 190, seatHi, cf + 44, mCarSeat);
      doc.box(wx0 + 310, seatLo, cf, wx0 + 440, seatHi, cf + 44, mCarSeat);
      const [lipLo, lipHi] = yPair(68, 74);
      doc.box(wx0 + 60, lipLo, cf + 28, wx0 + 190, lipHi, cf + 44, mCarSeat);
      doc.box(wx0 + 310, lipLo, cf + 28, wx0 + 440, lipHi, cf + 44, mCarSeat);

      // 车顶纵向灯带（视觉发光条，配合车内三盏暖灯，避免仰视车顶只有黑钢板）
      const mCarStrip = { top: "TOOLS/TOOLSNODRAW", side: "metal/metalwall003a", bottom: "coord2map/metro_light_tube" };
      for (const ly of [ecy - 46, ecy + 46]) {
        doc.box(wx0 + 46, ly - 7, cr - 4, wx1 - 46, ly + 7, cr, mCarStrip);
      }
      for (const ry of [wy0 + 34, wy1 - 34]) {
        doc.box(wx0 + 30, ry - 3, cf + 104, wx1 - 18, ry + 3, cf + 108, mCarBody); // 顶部纵向扶杆
      }
      for (const rx of [wx0 + 84, wx0 + 230, wx0 + 370]) {
        doc.box(rx - 3, ecy - 3, cf, rx + 3, ecy + 3, cf + 108, mCarBody);          // 中央立杆
        doc.box(rx - 2, wy0 + 34, cf + 104, rx + 2, wy1 - 34, cf + 108, mCarBody); // 吊环横梁
      }

      // 车内道具：行李（必须 prop_dynamic+solid0）、塑料箱
      for (const [model, dx, t, yaw] of carPropsSpec) {
        doc.entity("prop_dynamic", {
          model, origin: `${r2(wx0 + dx)} ${r2(innerY(t))} ${r2(cf)}`, angles: `0 ${yaw} 0`,
          solid: "0", skin: "0", disableshadows: "0", targetname: "metro_wreck_car_prop",
        });
      }
      // 【R661】废车厢固定补给：北车必出急救包；南车必出止痛药 + 管雷（两类探索奖励）
      //   所有生成器均勾 Must Exist(2)+count=1，避免被导演随机池过滤或投掷物隐身。
      if (side > 0) {
        doc.entity("weapon_first_aid_kit_spawn", {
          origin: `${r2(wx0 + 285)} ${r2(innerY(78))} ${r2(cf + 6)}`, angles: "0 180 0",
          spawnflags: "2", count: "1",
        });
      } else {
        doc.entity("weapon_pain_pills_spawn", {
          origin: `${r2(wx0 + 285)} ${r2(innerY(78))} ${r2(cf + 6)}`, angles: "0 180 0",
          spawnflags: "2", count: "1",
        });
        // 管雷放在两排长椅之间的过道口（t=58 靠门侧，避开 t=64 的行李模型）
        doc.entity("weapon_pipe_bomb_spawn", {
          origin: `${r2(wx0 + 285)} ${r2(innerY(58))} ${r2(cf + 6)}`, angles: "0 180 0",
          spawnflags: "2", count: "1",
        });
      }
      doc.entity("info_target", {
        targetname: side > 0 ? "metro_wreck_car" : "metro_wreck_car_south",
        origin: `${r2((wx0 + wx1) / 2)} ${r2(ecy)} ${r2(cf + 60)}`,
      });

      // 门禁卡：贴在长椅坐面上，靠近过道一侧放 trigger_once；触碰即调用继电器 Unlock/Open 对应门
      // 【R688】func_brush 无碰撞必须用 FGD 有效键 solidity:"1"(Never Solid)；旧 solid:"0" 无效，
      //   缺省 Toggle 启用态实心会让这张小门禁卡变成多余碰撞体（挡准星/投掷物/贴边）。
      const kx = wx0 + 160, ky = innerY(88), kz = cf + 45.5;
      doc.brushEntityMulti("func_brush", {
        targetname: `metro_keycard_${keyId}`, solidity: "1", spawnflags: "0",
      }, [[kx - 11, ky - 7, kz - 1.5, kx + 11, ky + 7, kz + 1.5]], cardMat);
      doc.entity("env_sprite", {
        origin: `${r2(kx)} ${r2(ky)} ${r2(kz + 4)}`, model: "sprites/light_glow03.vmt",
        // 【R661 实拍修正】原 rendermode=9(WorldGlow) 无 renderamt，与 R656 证实的
        //   “WorldGlow 在开阔场景不显形”一致；统一改 Additive(5)+renderamt=255，门禁卡更易辨认。
        // 【R692】glowColor 已改 4 分量（带 alpha=255），避免 VBSP 键序重排清 alpha 导致光晕不可见。
        rendermode: "5", rendercolor: glowColor, renderamt: "255", scale: "1.5", spawnflags: "1",
        targetname: `metro_keyglow_${keyId}`,
      });
      const [trgLo, trgHi] = yPair(50, 72);
      doc.brushEntityMulti("trigger_once", {
        targetname: `metro_keytrig_${keyId}`, spawnflags: "1", wait: "0",
      }, [[kx - 24, trgLo, cf + 10, kx + 24, trgHi, cf + 86]], "TOOLS/TOOLSTRIGGER", [
        ["OnStartTouch", `metro_keyrelay_${keyId}`, "Trigger", "", "0", "-1"],
      ], 0.04);
      // 【R701】门禁卡拾取/解锁提示音：旧写法同样是缺失的 plats/elevbell1.wav + spawnflags="1" + 无效 volume；
      //   改官方真实存在的 buttons/latchunlocked2.wav（0.47s 门锁解锁扣响，RMS≈0.119；health=6 → 有效响度≈0.071），
      //   spawnflags=48（静默起始+单次不循环）、pitch=100、radius 沿用 420；由 metro_keyrelay OnTrigger 的 PlaySound 单次触发。
      doc.entity("ambient_generic", {
        targetname: `metro_keysnd_${keyId}`, origin: `${r2(kx)} ${r2(ky)} ${r2(kz + 6)}`,
        message: "buttons/latchunlocked2.wav", health: "6", radius: "420", pitch: "100", spawnflags: "48",
      });
      doc.entity("logic_relay", { targetname: `metro_keyrelay_${keyId}`, spawnflags: "0" }, [
        ["OnTrigger", `metro_keydoor_${keyId}`, "Unlock", "", "0", "-1"],
        ["OnTrigger", `metro_keydoor_${keyId}`, "Open", "", "0.15", "-1"],
        ["OnTrigger", `metro_keycard_${keyId}`, "Kill", "", "0", "-1"],
        ["OnTrigger", `metro_keyglow_${keyId}`, "Kill", "", "0", "-1"],
        ["OnTrigger", `metro_keytrig_${keyId}`, "Disable", "", "0.05", "-1"],
        ["OnTrigger", `metro_keysnd_${keyId}`, "PlaySound", "", "0", "-1"],
        ["OnTrigger", "metro_keycmd", "Command", `echo METRO_KEY_${keyId.toUpperCase()}_USED`, "0.1", "-1"],
      ]);

      // 车内照明：三盏 285/390（保持 R603-Q5 亮度档位）；门外平台补一盏 120/360 引路光
      for (const lx of [wx0 + 130, (wx0 + wx1) / 2, wx1 - 130]) {
        doc.entity("light", {
          origin: `${r2(lx)} ${r2(innerY(65))} ${r2(cf + 104)}`,
          _light: "255 238 205 285", _distance: "390",
        });
      }
      doc.entity("light", {
        origin: `${r2((wx0 + wx1) / 2)} ${r2(innerY(-55))} ${r2(z3 + 120)}`,
        _light: "235 240 255 120", _distance: "360",
      });
    }
    doc.entity("point_servercommand", { targetname: "metro_keycmd" });
    stats.metroHubWreckCar = 2;
    stats.metroHubWreckProps = 2 * (carPropsSpec.length + 1);
    stats.metroHubKeyCards = 2;
    stats.metroHubKeyTriggers = 2;
  }

  // —— 6) B1 东/南侧巷杂物间（M26）：隔墙 + 门洞 + 暖灯 + 8 件道具 ——
  {
    const rx0 = hx + 30, rx1 = hx + 400;
    const ry0 = hy - HD + lw, ry1 = ry0 + 120;
    const dr0 = hx + 150, dr1 = hx + 214; // 北墙门洞宽 64、高 96
    // 【R629-M26】西墙开 64×96 疏散门洞：锁钥北门 + 西侧常开洞口让侧巷成为 B1 南侧真正可绕行的 alternate path
    const aw0 = ry0 + 20, aw1 = ry0 + 84;
    // 西墙（北门洞两侧） / 东墙
    doc.box(rx0, ry0, z1, rx0 + 10, aw0, ceilZ, mWall);
    doc.box(rx0, aw1, z1, rx0 + 10, ry1 + 10, ceilZ, mWall);
    doc.box(rx0, aw0, z1 + 96, rx0 + 10, aw1, ceilZ, mWall);
    doc.box(rx0 - 4, aw0 - 4, z1, rx0 + 10, aw0, z1 + 100, mMet);
    doc.box(rx0 - 4, aw1, z1, rx0 + 10, aw1 + 4, z1 + 100, mMet);
    doc.box(rx1, ry0, z1, rx1 + 10, ry1 + 10, ceilZ, mWall);
    // 北墙：门洞两侧 + 门楣
    doc.box(rx0, ry1, z1, dr0, ry1 + 10, ceilZ, mWall);
    doc.box(dr1, ry1, z1, rx1 + 10, ry1 + 10, ceilZ, mWall);
    doc.box(dr0, ry1, z1 + 96, dr1, ry1 + 10, ceilZ, mWall);
    // 门框收边
    doc.box(dr0 - 4, ry1 - 4, z1, dr0, ry1 + 10, z1 + 100, mMet);
    doc.box(dr1, ry1 - 4, z1, dr1 + 4, ry1 + 10, z1 + 100, mMet);
    // 侧巷锁钥门（第一组）：初始锁定，由北废车厢里的琥珀门禁卡触发 Unlock+Open，沿 -X 藏入 120u 实墙段
    const mSteelDoor = { top: "metal/metaldoor028b", side: "metal/metaldoor028b", bottom: "metal/metaldoor028b" };
    doc.brushEntityMulti("func_door", {
      targetname: "metro_keydoor_alley",
      origin: `${r2((dr0 + dr1) / 2)} ${r2(ry1 + 5)} ${r2(z1 + 48)}`,
      spawnflags: "2304", // 2048 初始锁定 + 256 允许 +USE；不勾 NAV 阻挡保证门后 NAV 连通
      speed: "120", wait: "-1", lip: "0", distance: "64", movedir: "-1 0 0", // 【R629 修正】沿 -X 滑入西侧 120u 北墙实墙段，避免向巷内伸出挡路
      locked_sound: "10", locked_sentence: "4", unlocked_sound: "3", unlocked_sentence: "4",
    }, [[dr0, ry1, z1, dr1, ry1 + 10, z1 + 96]], mSteelDoor, null, 0.04);
    stats.metroHubKeyDoors = (stats.metroHubKeyDoors || 0) + 1;
    // 侧巷道具（全部 prop_dynamic + solid0，防止在 B1 楼板生成碎 nav 岛）
    const alley = [
      ["models/props/de_prodigy/wood_pallet_01.mdl", rx0 + 60, ry0 + 46, 12],
      ["models/props_junk/wood_crate002a.mdl", rx0 + 80, ry0 + 62, 30],
      ["models/props_junk/wood_crate002a.mdl", rx0 + 120, ry0 + 48, 65],
      ["models/props_junk/plasticcrate01a.mdl", rx0 + 165, ry0 + 55, 20],
      ["models/props_urban/highway_barrel001.mdl", rx0 + 240, ry0 + 52, 0],
      ["models/props_urban/highway_barrel001.mdl", rx0 + 285, ry0 + 66, 40],
      // 【R607】侧巷进深仅 120u，原 luggage_pile1（158u 深）必然穿墙；换两只单件行李（luggage1 立式 + luggage4 倒放）
      ["models/props_unique/airport/luggage1.mdl", rx0 + 330, ry0 + 46, 120],
      ["models/props_unique/airport/luggage4.mdl", rx0 + 296, ry0 + 70, 55],
    ];
    for (const [model, px, py, yaw] of alley) {
      doc.entity("prop_dynamic", {
        model, origin: `${r2(px)} ${r2(py)} ${r2(z1 + 2)}`, angles: `0 ${yaw} 0`,
        // 【R607】侧巷道具开阴影（原全部 disableshadows=1 无落影）
        solid: "0", skin: "0", disableshadows: "0", targetname: "metro_side_alley_prop",
      });
    }
    // 【R661】侧巷从「普通杂物间」升级为风险回报支路：
    //   东段 228u 为毒气检修带（CHEMICAL 8HP/s），西端留安全缓冲；奖励放北排避开南排杂物。
    const hazardX0 = rx0 + 140, hazardX1 = rx1 - 2;
    // 【R688】trigger_hurt 的 spawnflags 同时是触发过滤位：旧值 "0" 表示不含 Clients(1)/Everything(64)，
    //   PassesTriggerFilters 会把玩家全部过滤掉，毒气伤害完全失效；改为 "1"(Clients) 后才真正 4HP/0.5s 扣血。
    doc.brushEntityMulti("trigger_hurt", {
      targetname: "metro_alley_hazard", damage: "4", damagetype: "1048576",
      damagemodel: "0", nodmgforce: "1", spawnflags: "1",
    }, [[hazardX0, ry0 + 8, z1, hazardX1, ry1 - 2, z1 + 112]], "TOOLS/TOOLSTRIGGER", null, 0.04);
    // 琥珀自发光警示带（func_brush solidity=1 只做视觉，不产生碰撞/NAV 阻挡）：
    //   【R688】旧 solid:"0" 对 func_brush 无效，缺省 Toggle 启用态实心，会让地面贴条产生多余微碰撞；
    //   改 FGD 有效键 solidity:"1"(Never Solid) 后才真正“只做视觉”。
    //   西端安全缓冲尽头一条横贯侧巷，奖励区前再补一条提醒。
    const mHazardGlow = { top: "coord2map/neon_tube_amber", side: "coord2map/neon_tube_amber", bottom: "coord2map/neon_tube_amber" };
    doc.brushEntityMulti("func_brush", {
      targetname: "metro_alley_warnstrip", solidity: "1", spawnflags: "0",
    }, [
      [hazardX0 - 8, ry0 + 4, z1 + 1, hazardX0, ry1 - 4, z1 + 3],
      [rx0 + 246, ry0 + 78, z1 + 1, rx0 + 250, ry1 - 6, z1 + 3],
    ], mHazardGlow, null, 0.04);
    doc.entity("light", {
      origin: `${r2(rx0 + 300)} ${r2(ry1 - 40)} ${r2(z1 + 96)}`,
      _light: "255 150 55 70", _distance: "240",
    });
    // 风险回报：自动霰弹枪（真实实体）+ 弹药 + 肾上腺素，全在伤害带内
    doc.entity("weapon_autoshotgun", {
      origin: `${r2(rx0 + 258)} ${r2(ry1 - 28)} ${r2(z1 + 8)}`, angles: "0 20 0",
    });
    doc.entity("weapon_ammo_spawn", {
      origin: `${r2(rx0 + 300)} ${r2(ry1 - 30)} ${r2(z1 + 6)}`, angles: "0 0 0",
      spawnflags: "2", count: "1",
    });
    doc.entity("weapon_adrenaline_spawn", {
      origin: `${r2(rx0 + 345)} ${r2(ry1 - 28)} ${r2(z1 + 6)}`, angles: "0 0 0",
      spawnflags: "2", count: "1",
    });
    doc.entity("light", {
      origin: `${r2((rx0 + rx1) / 2)} ${r2((ry0 + ry1) / 2)} ${r2(z1 + 136)}`,
      _light: "230 190 140 170", _distance: "360",
    });
    stats.metroHubSideAlley = 1;
    stats.metroHubSideAlleyProps = alley.length + 1;
    stats.metroHubSideAlleyWestArch = 1;
    stats.metroAlleyHazard = 1;
  }

  // —— 6b) B1 东侧监控室（R629-M26，第二组真锁钥）：南废车厢青卡解锁西墙门，内有武器/止痛药 ——
  {
    const roomX1 = hx + HW - lw;              // 东内衬表面
    const roomX0 = roomX1 - 188;              // 室宽 188，避开电梯井（电梯井北沿 hy−226，室南墙 hy−210）
    const roomY0 = hy - K(210), roomY1 = hy - K(50); // 室深 160（c1）
    const doorW = 56, doorH = 96;
    const doorCy = (roomY0 + roomY1) / 2;
    const dy0 = doorCy - doorW / 2, dy1 = doorCy + doorW / 2;
    // 北墙 / 南墙 / 西墙（门洞两侧 + 门楣）；东侧沿用大厅既有东墙
    doc.box(roomX0, roomY1 - 10, z1, roomX1, roomY1, ceilZ, mWall);
    doc.box(roomX0, roomY0, z1, roomX1, roomY0 + 10, ceilZ, mWall);
    doc.box(roomX0, roomY0, z1, roomX0 + 10, dy0, ceilZ, mWall);
    doc.box(roomX0, dy1, z1, roomX0 + 10, roomY1, ceilZ, mWall);
    doc.box(roomX0, dy0, z1 + doorH, roomX0 + 10, dy1, ceilZ, mWall);
    doc.box(roomX0 - 4, dy0 - 4, z1, roomX0 + 10, dy0, z1 + doorH + 4, mMet);
    doc.box(roomX0 - 4, dy1, z1, roomX0 + 10, dy1 + 4, z1 + doorH + 4, mMet);
    // 门板沿 +Y 滑入北侧实墙段；滑动距离按该段净长自动夹紧（≥48，玩家碰撞宽 32 可过）
    const slideDist = Math.min(doorW, Math.max(48, Math.floor(roomY1 - dy1 - 1)));
    const mSteelDoor = { top: "metal/metaldoor028b", side: "metal/metaldoor028b", bottom: "metal/metaldoor028b" };
    doc.brushEntityMulti("func_door", {
      targetname: "metro_keydoor_control",
      origin: `${r2(roomX0 + 5)} ${r2(doorCy)} ${r2(z1 + doorH / 2)}`,
      spawnflags: "2304", // 2048 初始锁定 + 256 允许 +USE；不勾 NAV 阻挡保证门后 NAV 连通
      speed: "120", wait: "-1", lip: "0", distance: String(slideDist), movedir: "0 90 0",
      locked_sound: "10", locked_sentence: "4", unlocked_sound: "3", unlocked_sentence: "4",
    }, [[roomX0, dy0, z1, roomX0 + 10, dy1, z1 + doorH]], mSteelDoor, null, 0.04);
    stats.metroHubKeyDoors = (stats.metroHubKeyDoors || 0) + 1;

    // 室内控制台（贴东墙北角）：金属桌体 + 发光监控屏 + 键盘面板，不挡西侧门洞与奖励物资
    doc.box(roomX1 - 110, roomY1 - 74, z1, roomX1 - 20, roomY1 - 40, z1 + 30, mMet);
    doc.box(roomX1 - 108, roomY1 - 76, z1 + 30, roomX1 - 22, roomY1 - 38, z1 + 33, mAccent);
    doc.box(roomX1 - 86, roomY1 - 70, z1 + 34, roomX1 - 44, roomY1 - 64, z1 + 58, mMet);
    doc.box(roomX1 - 82, roomY1 - 72, z1 + 37, roomX1 - 48, roomY1 - 70, z1 + 55, mGlassLit);
    doc.box(roomX1 - 96, roomY1 - 56, z1 + 33, roomX1 - 34, roomY1 - 48, z1 + 36, mGlassLit2);
    // 【R661】控制室固定三件探索奖励：真实猎枪 + Must Exist 弹药 + Must Exist 止痛药；
    //   全放室内南侧空地，避开北侧控制台与西墙滑门轨迹。
    doc.entity("weapon_hunting_rifle", {
      origin: `${r2(roomX0 + 58)} ${r2(roomY0 + 44)} ${r2(z1 + 8)}`, angles: "0 15 0",
    });
    doc.entity("weapon_ammo_spawn", {
      origin: `${r2(roomX0 + 150)} ${r2(roomY0 + 42)} ${r2(z1 + 6)}`, angles: "0 0 0",
      spawnflags: "2", count: "1",
    });
    doc.entity("weapon_pain_pills_spawn", {
      origin: `${r2(roomX0 + 108)} ${r2(roomY0 + 42)} ${r2(z1 + 6)}`, angles: "0 0 0",
      spawnflags: "2", count: "1",
    });
    doc.entity("light", {
      origin: `${r2((roomX0 + roomX1) / 2)} ${r2((roomY0 + roomY1) / 2)} ${r2(z1 + 140)}`,
      _light: "215 230 255 165", _distance: "360",
    });
    stats.metroHubControlRoom = 1;
    stats.metroHubControlProps = 2;
  }

  // —— 7) B1 费区闸机 4 台 + 自动售票机 3 台 + B1/B2 站名牌/线网图/广告灯箱 ——
  {
    const gateX = hx - 60;
    for (const gy of [-330, -200, -70, 60]) {
      doc.box(gateX - 15, hy + gy - 45, z1, gateX + 15, hy + gy + 45, z1 + 105, mMet);
      doc.box(gateX - 18, hy + gy - 48, z1 + 105, gateX + 18, hy + gy + 48, z1 + 113, mGlass);
      doc.box(gateX - 15, hy + gy - 45, z1 + 8, gateX - 13, hy + gy + 45, z1 + 16, mAccent); // 闸机侧向指示灯带
      stats.metroGates = (stats.metroGates || 0) + 1;
    }
    // 北墙三台 TVM（屏幕朝南），贴 B1 北内衬
    const yInN = hy + HD - lw;
    const xInE = hx + HW - lw;   // 东内衬内表面（7b 墙面灯箱与后面锁闭门共用）
    for (const ox of [-500, -400, -300]) {
      const tx = hx + ox;
      doc.box(tx - 35, yInN - 56, z1, tx + 35, yInN, z1 + 110, mMet);
      doc.box(tx - 26, yInN - 58, z1 + 76, tx + 26, yInN - 56, z1 + 100, mGlassLit);
      doc.entity("light", {
        origin: `${r2(tx)} ${r2(yInN - 96)} ${r2(z1 + 116)}`, _light: "190 225 255 90", _distance: "260",
      });
      stats.metroTicketMachines = (stats.metroTicketMachines || 0) + 1;
    }
    // B1/B2 站名灯箱（北内衬墙面，x∈hx±200 避开 TVM）
    for (const zz of [z1, z2]) {
      doc.box(hx - 200, yInN - 8, zz + 82, hx + 200, yInN, zz + 138,
        { top: "metal/metalwall003a", side: snMat, bottom: "metal/metalwall003a" });
      doc.entity("light", {
        origin: `${r2(hx)} ${r2(yInN - 80)} ${r2(zz + 110)}`, _light: `230 240 255 100`, _distance: "380",
      });
      stats.metroNameBoards = (stats.metroNameBoards || 0) + 1;
    }
    // B1/B2 西墙线网图 + 广告灯箱
    const xInW = hx - HW + lw;
    doc.box(xInW, hy + 60, z1 + 44, xInW + 6, hy + 220, z1 + 132,
      { top: "metal/metalwall003a", side: "coord2map/metro_map", bottom: "metal/metalwall003a" });
    doc.entity("light", { origin: `${r2(xInW + 68)} ${r2(hy + 140)} ${r2(z1 + 100)}`, _light: "225 235 255 80", _distance: "260" });
    doc.box(xInW, hy - 210, z1 + 40, xInW + 6, hy - 60, z1 + 120,
      { top: "metal/metalwall003a", side: "coord2map/window_glass_lit", bottom: "metal/metalwall003a" });
    doc.box(xInW, hy + 300, z1 + 40, xInW + 6, hy + 430, z1 + 120,
      { top: "metal/metalwall003a", side: "coord2map/window_glass_lit2", bottom: "metal/metalwall003a" });
    // B2 西墙线网图 + 两块广告灯箱（避开楼梯洞）
    doc.box(xInW, hy + 80, z2 + 42, xInW + 6, hy + 220, z2 + 126,
      { top: "metal/metalwall003a", side: "coord2map/metro_map", bottom: "metal/metalwall003a" });
    doc.entity("light", { origin: `${r2(xInW + 68)} ${r2(hy + 150)} ${r2(z2 + 96)}`, _light: "225 235 255 80", _distance: "260" });
    doc.box(xInW, hy - 250, z2 + 40, xInW + 6, hy - 110, z2 + 120,
      { top: "metal/metalwall003a", side: "coord2map/window_glass_lit", bottom: "metal/metalwall003a" });
    doc.box(xInW, hy + 270, z2 + 40, xInW + 6, hy + 400, z2 + 120,
      { top: "metal/metalwall003a", side: "coord2map/window_glass_lit2", bottom: "metal/metalwall003a" });
    stats.metroHubAdBoxes = 6;
    stats.metroHubMaps = 2;
    // —— 7b) 【R603-Q4 视觉精修】墙面灯箱/海报矩阵：B1/B2 空白墙不再只有白瓷砖 ——
    {
      const yInS = hy - HD + lw;
      let adN = 0;
      const addWallAd = (wall, a0, a1, z0, z1, mat) => {
        const fr = 8, pn = 4;
        if (wall === "n") {
          doc.box(a0 - 4, yInN - fr, z0 - 4, a1 + 4, yInN, z1 + 4, mMet);
          doc.box(a0, yInN - fr - pn, z0, a1, yInN - fr, z1, { top: mat, side: mat, bottom: mat });
        } else if (wall === "s") {
          doc.box(a0 - 4, yInS, z0 - 4, a1 + 4, yInS + fr, z1 + 4, mMet);
          doc.box(a0, yInS + fr, z0, a1, yInS + fr + pn, z1, { top: mat, side: mat, bottom: mat });
        } else if (wall === "w") {
          doc.box(xInW, a0 - 4, z0 - 4, xInW + fr, a1 + 4, z1 + 4, mMet);
          doc.box(xInW + fr, a0, z0, xInW + fr + pn, a1, z1, { top: mat, side: mat, bottom: mat });
        } else {
          doc.box(xInE - fr, a0 - 4, z0 - 4, xInE, a1 + 4, z1 + 4, mMet);
          doc.box(xInE - fr - pn, a0, z0, xInE - fr, a1, z1, { top: mat, side: mat, bottom: mat });
        }
        adN++;
      };
      // B1 地下街
      addWallAd("n", hx - 720, hx - 570, z1 + 32, z1 + 122, "coord2map/window_glass_lit");
      addWallAd("n", hx + 520, hx + 700, z1 + 32, z1 + 122, "coord2map/window_glass_lit2");
      addWallAd("n", hx + 270, hx + 390, z1 + 36, z1 + 118, "coord2map/metro_poster_a");
      addWallAd("e", hy - 450, hy - 290, z1 + 30, z1 + 120, "coord2map/window_glass_lit2");
      addWallAd("s", hx - 690, hx - 500, z1 + 32, z1 + 122, "coord2map/window_glass_lit");
      addWallAd("s", hx - 450, hx - 310, z1 + 36, z1 + 118, "coord2map/metro_poster_b");
      addWallAd("w", hy - 430, hy - 280, z1 + 36, z1 + 118, "coord2map/metro_poster_a");
      // B2 换乘大厅
      addWallAd("n", hx - 700, hx - 520, z2 + 34, z2 + 122, "coord2map/window_glass_lit");
      addWallAd("n", hx + 420, hx + 660, z2 + 34, z2 + 122, "coord2map/window_glass_lit2");
      addWallAd("n", hx - 430, hx - 280, z2 + 36, z2 + 118, "coord2map/metro_poster_b");
      addWallAd("s", hx - 650, hx - 460, z2 + 34, z2 + 122, "coord2map/window_glass_lit2");
      addWallAd("s", hx + 300, hx + 480, z2 + 34, z2 + 122, "coord2map/window_glass_lit");
      addWallAd("e", hy + 0, hy + 160, z2 + 34, z2 + 122, "coord2map/window_glass_lit");
      addWallAd("e", hy + 220, hy + 380, z2 + 34, z2 + 122, "coord2map/window_glass_lit2");
      addWallAd("w", hy - 470, hy - 310, z2 + 36, z2 + 118, "coord2map/metro_poster_a");
      stats.metroHubWallAds = adN;
    }
    // —— 7c) 【R603-Q4】地面盲道引导带：B1 穿过闸机间隙 y=hy−135，B2 沿 y=hy+137 避开中庭与两组梯洞 ——
    {
      const mGuide = { top: "coord2map/metro_tactile_yellow", side: "coord2map/metro_tactile_yellow", bottom: "TOOLS/TOOLSNODRAW" };
      doc.box(hx - HW + 60, hy - 145, z1, hx + 180, hy - 125, z1 + 1.2, mGuide);
      doc.box(hx - HW + 80, hy + 129, z2, hx + HW - 110, hy + 145, z2 + 1.2, mGuide);
      stats.metroHubGuideStrips = 2;
    }
    // —— 7d) B3 站台西墙站名灯箱 + 两张竖幅海报（原先枢纽 B3 跳过了 A 段吊顶/墙顶件，整面西墙全空）——
    {
      const xW = hx - HW;
      doc.box(xW, hy - 190, z3 + 50, xW + 6, hy + 190, z3 + 144,
        { top: "metal/metalwall003a", side: snMat, bottom: "metal/metalwall003a" });
      doc.entity("light", { origin: `${r2(xW + 54)} ${r2(hy)} ${r2(z3 + 100)}`, _light: "225 238 255 90", _distance: "360" });
      // 【R629-M26】南侧新增废车厢后，西墙南幅海报会被车尾遮挡；两幅海报统一移到站名牌北侧成对布置
      const posterW = [["coord2map/metro_poster_a", hy + 200, hy + 286], ["coord2map/metro_poster_b", hy + 294, hy + 380]];
      for (const [pm, pa, pb] of posterW) {
        doc.box(xW, pa - 4, z3 + 22, xW + 6, pb + 4, z3 + 146, mMet);
        doc.box(xW + 6, pa, z3 + 26, xW + 10, pb, z3 + 142, { top: pm, side: pm, bottom: pm });
      }
      stats.metroB3WestBoard = 1;
      stats.metroB3WestPosters = 2;
    }
    // B1 吊挂导向牌：线路色板 + 导向牌面（B1 主牌放大到 360×48，B2 补一块）
    const mDir = { top: "metal/metalwall003a", side: "coord2map/metro_sign_direction", bottom: "coord2map/metro_sign_direction" };
    // 【R603-Q4 净空修正】B1 净高 164（顶 -200）、B2 净高 160（顶 -384），吊牌统一挂在楼面上 88..136，避免牌体穿进 soffit
    doc.box(hx - 230, hy + 150, z1 + 88, hx + 130, hy + 170, z1 + 136, mDir);
    doc.box(hx - 190, hy + 156, z1 + 136, hx - 186, hy + 164, ceilZ, mMet);
    doc.box(hx + 86, hy + 156, z1 + 136, hx + 90, hy + 164, ceilZ, mMet);
    doc.entity("light", { origin: `${r2(hx - 50)} ${r2(hy + 160)} ${r2(z1 + 80)}`, _light: "255 242 214 140", _distance: "360" });
    doc.box(hx - 190, hy - 12, z2 + 88, hx + 170, hy + 8, z2 + 136, mDir);
    doc.box(hx - 150, hy - 6, z2 + 136, hx - 146, hy + 2, z1 - 20, mMet);
    doc.box(hx + 126, hy - 6, z2 + 136, hx + 130, hy + 2, z1 - 20, mMet);
    doc.entity("light", { origin: `${r2(hx - 10)} ${r2(hy - 2)} ${r2(z2 + 80)}`, _light: "255 242 214 140", _distance: "360" });
    stats.metroHubDirSigns = 2;
    // 【R603-Q4 修正】售货机为静态模型，和 A 段一样用 prop_static solid=2；prop_dynamic 会被引擎/清理环节剔除
    for (const vx of [hx + 560, hx + 670]) {
      doc.entity("prop_static", {
        model: "models/props_office/vending_machine01.mdl",
        origin: `${r2(vx)} ${r2(yInN - 46)} ${r2(z1 + 1)}`, angles: "0 180 0",
        solid: "2", skin: "0", disableshadows: "1", targetname: "metro_hub_vending",
      });
    }
    stats.metroHubVending = 2;
    // 【R629-M26】原两樘纯装饰 prop_door_rotating 已由侧巷/监控室两扇真 func_door 锁钥门取代；
    //   统计保留 lockedDoors=2 兼容旧探针，真伪由 metroHubKeyDoors / KeyCards / KeyTriggers 另行计数。
    stats.metroLockedDoors = stats.metroHubKeyDoors || 0;
  }

  // —— 8) B1 / B2 家具与三套 variant 差异（M29） ——
  {
    const addDyn = (model, px, py, pz, yaw, scale, tag) => {
      doc.entity("prop_dynamic", {
        model, origin: `${r2(px)} ${r2(py)} ${r2(pz)}`, angles: `0 ${yaw} 0`,
        solid: "0", skin: "0", modelscale: String(scale || 1), disableshadows: "1", targetname: tag,
      });
    };
    const bs = benchScale || 1;
    let benchN = 0, plantN = 0;
    // B2 长椅：西侧两张（避开西-南梯洞）；【R661】西南长椅由 hy-K(210) 南移到 hy-K(390)，
    //   让出 B2 西南守点区（hy-K(230)±110 与奖励横排），避免补给刷进长椅模型内部。
    addDyn("models/props_mall/mall_bench.mdl", hx - K(610), hy + K(190), z2 + 1, 0, bs, "metro_hub_b2_bench"); benchN++;
    addDyn("models/props_mall/mall_bench.mdl", hx - K(610), hy - K(390), z2 + 1, 0, bs, "metro_hub_b2_bench"); benchN++;
    if (variant === 0) {
      addDyn("models/props_mall/mall_bench.mdl", hx - K(150), hy + K(195), z2 + 1, 0, bs, "metro_hub_b2_bench"); benchN++;
      addDyn("models/props_mall/mall_bench.mdl", hx - K(150), hy - K(195), z2 + 1, 0, bs, "metro_hub_b2_bench"); benchN++;
      addDyn("models/props_mall/mall_bench.mdl", hx + K(470), hy + K(310), z2 + 1, 90, bs, "metro_hub_b2_bench"); benchN++;
    }
    // B1 长椅：东侧两张（避开电梯井）+ 西北一张
    addDyn("models/props_mall/mall_bench.mdl", hx + HW - 140, hy + 150, z1 + 1, 180, bs, "metro_hub_b1_bench"); benchN++;
    // 【R629-M26】原 (hx+HW−140, hy−80) 长椅落在新建监控室内，改摆 B1 东北空区（避开售货机/绿植）
    addDyn("models/props_mall/mall_bench.mdl", hx + K(420), hy + K(330), z1 + 1, 180, bs, "metro_hub_b1_bench"); benchN++;
    addDyn("models/props_mall/mall_bench.mdl", hx - HW + 190, hy + K(230), z1 + 1, 0, bs, "metro_hub_b1_bench"); benchN++;
    // 【R603-Q4 视觉补量】三套 variant 统一补足座席（原 variant1/2 的 B2 只有两张长椅，大厅显得没人气）
    for (const [px, py, yaw] of [
      [hx + K(520), hy - K(60), 90], [hx - K(80), hy + K(250), 0], [hx - K(360), hy + K(250), 0],
    ]) {
      addDyn("models/props_mall/mall_bench.mdl", px, py, z2 + 1, yaw, bs, "metro_hub_b2_bench"); benchN++;
    }
    for (const [px, py, yaw] of [
      [hx - K(350), hy + K(120), 0], [hx - K(350), hy - K(145), 0], [hx + K(300), hy - K(100), 90],
    ]) {
      addDyn("models/props_mall/mall_bench.mdl", px, py, z1 + 1, yaw, bs, "metro_hub_b1_bench"); benchN++;
    }
    // 大绿植：B2 三角与 B1 两处
    const plants = [
      [hx - HW + 120, hy + HD - 120, z2 + 1],
      [hx + HW - 130, hy + HD - 150, z2 + 1],
      [hx - HW + 140, hy - HD + 120, z2 + 1],
      [hx - HW + 130, hy - HD + 120, z1 + 1],
      [hx + HW - 130, hy + HD - 130, z1 + 1],
    ];
    for (const [px, py, pz] of plants) {
      // 【R628 修正】官方大绿植实体路径为 props_foliage（旧写 props_mall 会被打包器
      // 判为缺失模型，进图也不显示）；位置/RNG 消费次数保持不变，仅纠正模型路径。
      addDyn("models/props_foliage/mall_big_plant01.mdl", px, py, pz, Math.round(rnd() * 360), 1, "metro_hub_plant");
      plantN++;
    }
    // B2 variant=2 展厅：展墙三组海报板 + 展签灯；B1 再补两组
    let panels = 0;
    if (variant === 2) {
      const yInN = hy + HD - lw;
      for (let i = 0; i < 3; i++) {
        const px = hx - 200 + i * 200;
        const pm = (i % 2 === 0) ? "coord2map/metro_poster_a" : "coord2map/metro_poster_b";
        doc.box(px - 70, yInN - 6, z2 + 34, px + 70, yInN, z2 + 130,
          { top: "metal/metalwall003a", side: pm, bottom: "metal/metalwall003a" });
        doc.entity("light", { origin: `${r2(px)} ${r2(yInN - 46)} ${r2(z2 + 136)}`, _light: "255 238 210 90", _distance: "240" });
        panels++;
      }
      for (let i = 0; i < 2; i++) {
        const px = hx + 120 + i * 170;
        const pm = (i % 2 === 0) ? "coord2map/metro_poster_b" : "coord2map/metro_poster_a";
        doc.box(px - 64, hy - HD + lw, z1 + 34, px + 64, hy - HD + lw + 6, z1 + 126,
          { top: "metal/metalwall003a", side: pm, bottom: "metal/metalwall003a" });
        doc.entity("light", { origin: `${r2(px)} ${r2(hy - HD + lw + 44)} ${r2(z1 + 132)}`, _light: "255 238 210 90", _distance: "220" });
        panels++;
      }
    }
    // 垃圾桶（B1/B2 各两只，避开梯口/电梯门）
    for (const [px, py, pz] of [
      [hx - HW + 80, hy + HD - 90, z2], [hx + HW - 90, hy + HD - 90, z2],
      [hx - HW + 80, hy + HD - 60, z1], [hx + 460, hy - 180, z1],
    ]) {
      doc.entity("prop_dynamic", {
        model: "models/props_urban/garbage_can002.mdl", origin: `${r2(px)} ${r2(py)} ${r2(pz)}`,
        angles: `0 ${Math.round(rnd() * 360)} 0`, solid: "0", disableshadows: "1", targetname: "metro_hub_bin",
      });
    }
    stats.metroHubBenches = benchN;
    stats.metroHubPlants = plantN;
    stats.metroHubGalleryPanels = panels;
  }

  // —— 9) 枢纽三层照明（主题色温）+ 出口标识 + 声景 ——
  {
    // B3 站台：3×3 矩阵，位于 B2 板底下方 30u；B2/B1 各 3×2
    for (const fx of [-0.5, 0, 0.5]) {
      for (const fy of [-0.45, 0, 0.45]) {
        const px = hx + fx * HW, py = hy + fy * HD;
        // 【R603-Q4 曝光终修】距电梯井最近的东南角顶灯（三图约 262–284u）贴候梯厅白瓷砖墙，
        //   c2 Q5_f p_any250 29.3→27.3→26.3 连续三次超 25%；仅这一盏降至 60/700（其余 8 盏维持 120/760），
        //   相邻灯仍覆盖该角，避免整层降亮导致 c1 暗片触底
        // 【R603-Q5-M15】B3 24 帧是组均主要短板：主灯 120/760→150/880、近电梯灯 60/700→75/780（仍低于首版 175/820）
        // 【R630 暖白主题墙砖过曝收口】c2（variant=1 中庭暖白 240 212 178）B3 站台近景白瓷砖墙
        //   HUB_B3A_r 任一通道≥250 达 25.3%（诊断阈值 25%）；仅对暖白主题把非近梯 8 盏 150→136（-9.3%），
        //   近梯灯仍 75/780、距离不变；c1/c3 保持 150/880 逐字节不变，避免影响冷白/青白主题既有曝光余量。
        const nearLift = Math.hypot(px - ex, py - ey) < 340;
        const b3Main = variant === 1 ? 136 : 150;
        doc.entity("light", {
          origin: `${r2(px)} ${r2(py)} ${r2(z3 + 132)}`,
          // 【R603-Q4 曝光修正】首轮实拍 B3 站台 3×3 顶灯 175/820 使白瓷砖反光过曝（Q3_l 27%/Q5_f 26%），降至 120/760
          _light: `${theme.light} ${nearLift ? 75 : b3Main}`, _distance: nearLift ? "780" : "880", _lightHDR: "-1 -1 -1 1",
        });
      }
    }
    for (const zz of [z2, z1]) {
      for (const fx of [-0.55, 0, 0.55]) {
        for (const fy of [-0.42, 0.42]) {
          // 避开电梯井正上方与梯井内，防止灯被实体包裹无效
          const px = hx + fx * HW, py = hy + fy * HD;
          if (Math.abs(px - ex) < 130 && Math.abs(py - ey) < 130) continue;
          doc.entity("light", {
            origin: `${r2(px)} ${r2(py)} ${r2(zz + 130)}`,
            // 【R603-Q4 曝光修正】B2/B1 顶灯 180/760 使墙面过曝（Q2_b 26%），降至 125/700
            // 【R603-Q5-M15】B2 保持 125/700 守住 Q2_b 过曝余量；B1 抬到 140/760 补 Q1 亮度（Q1 组均原 95.6~101.7）
            // 【R608 曝光收口】R607 c3 HUB_B2_b 正式口径最曝 14.61%（c1 12.96%），B2 六盏 125/700→100/700，
            //   实验 112 档仅降到 13.15%，100 档继续压白墙高光；B1 维持 140/760 不动（最暗帧 HUB_B3A_r 51.94 在 B3）。
            _light: `${theme.light} ${zz === z2 ? 100 : 140}`, _distance: zz === z2 ? "700" : "760", _lightHDR: "-1 -1 -1 1",
          });
        }
      }
    }
    stats.metroHubLights = 21;
    // B3 南北墙出口标识（与 A 段同模型同高度逻辑）
    placeExitSign(hx - 360, hy + HD - 8, z3 + 120, 270, `metro_exit_${hallIdx + 1}_n`);
    placeExitSign(hx + 360, hy - HD + 8, z3 + 120, 90, `metro_exit_${hallIdx + 1}_s`);
    // 枢纽专属声景：B3 站台沿用原 subway 两处；B2/B1 各补一处地下街底噪
    if (opt.soundscapes) {
      doc.entity("env_soundscape", {
        origin: `${r2(hx)} ${r2(hy)} ${r2(z2 + 80)}`, radius: "1400", soundscape: "urban.underground_2",
      });
      doc.entity("env_soundscape", {
        origin: `${r2(hx)} ${r2(hy)} ${r2(z1 + 80)}`, radius: "1400", soundscape: "urban.underground_2",
      });
      stats.metroSoundscapes = (stats.metroSoundscapes || 0) + 2;
      stats.soundscapes = (stats.soundscapes || 0) + 2;
    }
  }

  // —— 9b) 【R661】B2 应急供电闸守点机关（纯点实体 + VScript，不增阻挡几何）——
  //   位置：B2 西南侧靠西墙空地：x 取西墙内皮与 WS 折返梯西沿的中点（240×220u 守点区两侧各留 20u+），
  //   y=hy-K(230) 位于梯井以南/西侧长椅北侧；距 B3 废车厢南车 3 件≤300u、北车 1 件>530u（512 聚集≤6），
  //   同时与 B1 东侧控制室、南侧毒气侧巷拉开 >512u，避免三组奖励叠成 7 件以上聚集；
  //   流程：踏入 240×220u 供电区 → 16 秒守点（第 1/8 秒两波 ForcePanicEvent）→ ForceSpawn 4 件奖励；
  //   离开 6 秒复位、冷却 8 秒可重试；Script 通过 metro_mech_zone 运行时读取坐标，三关共用同一份 nut。
  {
    const mechX = hx - HW + Math.round((HW - K(506)) / 2), mechY = hy - K(230), mechZ = z2;
    doc.entity("info_target", {
      targetname: "metro_mech_zone",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 36)}`,
    });
    // 【R700 音效同源缺陷修复】spawnflags 由 0 改 48（16 START_SILENT + 32 NOT_LOOPING 单次不循环），
    // 修复开图即循环且 m_fActive=true 使 PlaySound 失效；health 才是音量（0~10），删除无效 volume 键。
    // 主题：地铁 B2「应急供电闸」——激活用 ambient/energy/zap1.wav（0.67s 电弧合闸打火，官方 ambient.electrical_zap_1 同源）；
    // 守满解锁用 level/generator_stop.wav（2.70s 应急发电机停机，官方 scavenge.generator_turnoff 同源，对应脚本
    // “Power restored! Emergency cache unlocked.” 市电恢复→发电机停机）。health 按 R700 学习线实测 RMS 校准：
    // zap1 RMS≈0.331 取 3（有效≈0.099）；generator_stop RMS≈0.169 取 4（有效≈0.068）；半径沿用 900/700。
    doc.entity("ambient_generic", {
      targetname: "metro_mech_alarm",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 68)}`,
      message: "ambient/energy/zap1.wav",
      health: "3", radius: "900", spawnflags: "48", pitch: "100",
    });
    doc.entity("ambient_generic", {
      targetname: "metro_mech_bell",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 68)}`,
      message: "level/generator_stop.wav",
      health: "4", radius: "700", spawnflags: "48", pitch: "100",
    });
    doc.entity("env_shake", {
      targetname: "metro_mech_shake",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 36)}`,
      amplitude: "7", frequency: "85", duration: "1.4", radius: "900", spawnflags: "1",
    });
    doc.entity("point_servercommand", {
      targetname: "metro_mech_cmd",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 36)}`,
    });
    // 信标：Additive(5)+renderamt 255，VScript 用 NetProps 直写颜色切 琥珀/红/绿
    // 【R692】rendercolor 补第 4 分量 alpha=255，确保编译后 Spawn 初始即可见（不依赖脚本首帧补救）
    doc.entity("env_sprite", {
      targetname: "metro_mech_beacon",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 96)}`,
      model: "sprites/light_glow03.vmt",
      rendermode: "5", rendercolor: "255 160 48 255", renderamt: "255", scale: "1.4", spawnflags: "1",
    });
    // 奖励模板（4 件横排，floor+8）：真实步枪 + 弹药 + 急救包 + 燃烧瓶
    const rewardItems = [
      ["weapon_rifle", -72],
      ["weapon_ammo_spawn", -24],
      ["weapon_first_aid_kit_spawn", 24],
      ["weapon_molotov_spawn", 72],
    ];
    const tplKv = {
      targetname: "metro_mech_reward_tpl",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 32)}`,
    };
    rewardItems.forEach(([cls, dx], i) => {
      const nm = `metro_mech_reward_${i + 1}`;
      const kv = {
        targetname: nm,
        origin: `${r2(mechX + dx)} ${r2(mechY)} ${r2(mechZ + 8)}`,
        angles: "0 0 0",
      };
      // 生成器必须 Must Exist(2)+count=1；真实步枪不写生成器键
      if (cls.endsWith("_spawn")) { kv.spawnflags = "2"; kv.count = "1"; }
      doc.entity(cls, kv);
      tplKv[`Template${String(i + 1).padStart(2, "0")}`] = nm;
    });
    doc.entity("point_template", tplKv);
    doc.entity("env_entity_maker", {
      targetname: "metro_mech_maker",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 32)}`,
      EntityTemplate: "metro_mech_reward_tpl",
    });
    doc.entity("logic_script", {
      targetname: "metro_mech_script",
      origin: `${r2(mechX)} ${r2(mechY)} ${r2(mechZ + 32)}`,
      vscripts: "metro_gameplay",
    });
    stats.metroMechanicHoldout = 1;
    stats.metroMechCenter = [Math.round(mechX * 100) / 100, Math.round(mechY * 100) / 100, mechZ];
  }

  // 汇总日志：供静态探针与报告引用
  log(`三层枢纽：站厅 No.${hallIdx + 1}（${theme.nameCn}，variant=${variant}，站体×${S.toFixed(2)}）B3=${z3}/B2=${z2}/B1=${z1}；楼板 ${slabB2 + slabB1} 块，折返梯 ${flights} 组/共 ${stepsN} 级，电梯 3 停，废车厢 ${stats.metroHubWreckCar || 0}，真锁钥门 ${stats.metroHubKeyDoors || 0}，侧巷 ${stats.metroHubSideAlleyProps || 0} 件，护栏 ${railSeg} 段`);
  stats.metroHubBuilt = 1;
}

