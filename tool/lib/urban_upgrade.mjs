// 城市可玩性升级：屋顶连通、穿城河与桥、地铁通风/检修连通
import { ensureCCW } from "./geo.mjs";

export function addUrbanUpgrade(doc, ctx) {
  const { buildings, water, H, r2, stats, opt, route, mapX0, mapY0, mapX1, mapY1 } = ctx;
  if (!buildings || !buildings.length) return;

  // 所有楼顶统一加矮金属栏杆
  {
    const railMat = { top: "coord2map/metal_panel", side: "coord2map/metal_panel", bottom: "coord2map/metal_panel", uv: 0.075 };
    for (let _bi = 0; _bi < buildings.length; _bi++) {
      const b = buildings[_bi];
      if (!b.poly || !b.height) continue;
      const xs = b.poly.map((q) => q[0]), ys = b.poly.map((q) => q[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const z = b.height + 16;
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      if (_bi % 3 === 0) {
        doc.box(x0 + 24, y0 + 24, z, x0 + 120, y0 + 120, z + 24, railMat);
        doc.entity("info_target", { targetname: `roof_jump_${_bi}`, origin: `${r2(x0 + 72)} ${r2(y0 + 72)} ${r2(z + 28)}` });
        continue;
      }
      doc.box(x0, y0, z, x1, y0 + 8, z + 16, railMat);
      doc.box(x0, y1 - 8, z, x1, y1, z + 16, railMat);
      doc.box(x0, y0, z, x0 + 8, y1, z + 16, railMat);
      doc.box(x1 - 8, y0, z, x1, y1, z + 16, railMat);
      doc.entity("prop_physics", { model: "models/props_junk/wood_crate001a.mdl", origin: `${r2(cx)} ${r2(cy)} ${r2(z + 24)}`, angles: "0 0 0" });
      if (_bi % 2 === 1) {
        doc.entity("weapon_item_spawn", { origin: `${r2(cx + 48)} ${r2(cy)} ${r2(z + 24)}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
        const _roofGun = ["weapon_smg_spawn", "weapon_rifle_spawn", "weapon_autoshotgun_spawn", "weapon_hunting_rifle_spawn"][_bi % 4];
        doc.entity(_roofGun, { origin: `${r2(cx - 48)} ${r2(cy)} ${r2(z + 24)}`, angles: "0 0 0" });
        doc.entity("weapon_melee_spawn", { melee_weapon: ["machete", "fireaxe", "katana", "crowbar"][_bi % 4], origin: `${r2(cx)} ${r2(cy + 48)} ${r2(z + 24)}`, angles: "0 0 0" });
      }
    }
  }

  // ---------- 1) 屋顶路线：相邻楼顶之间架天桥 ----------
  let links = 0;
  const used = new Set();
  for (let i = 0; i < buildings.length && links < 6; i++) {
    const a = buildings[i];
    if (!a.poly || !a.height) continue;
    const ca = centroid(a.poly);
    for (let j = i + 1; j < buildings.length && links < 14; j++) {
      const b = buildings[j];
      if (!b.poly || !b.height) continue;
      const cb = centroid(b.poly);
      const d = Math.hypot(cb[0] - ca[0], cb[1] - ca[1]);
      if (d < 180 || d > 2400) continue;
      if (Math.abs(a.height - b.height) > 700) continue;
      if (used.has(i + ":" + j)) continue;
      used.add(i + ":" + j);
      const z = Math.min(a.height, b.height) + 12;
      const pa = closestOnPoly(a.poly, cb), pb = closestOnPoly(b.poly, ca);
      const len = Math.hypot(pb[0] - pa[0], pb[1] - pa[1]);
      if (len < 120 || len > 1000) continue;
      const ux = (pb[0] - pa[0]) / len, uy = (pb[1] - pa[1]) / len;
      const nx = -uy, ny = ux;
      const midZ = H((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2);
      if (z - midZ < 260) continue;
      const half = 36, th = 12;
      const mat = { top: "coord2map/roof", side: "coord2map/metal_panel", bottom: "coord2map/metal_panel", uv: 0.075 };
      // 桥面
      const dx0 = Math.min(pa[0] - nx * half, pa[0] + nx * half, pb[0] - nx * half, pb[0] + nx * half);
      const dx1 = Math.max(pa[0] - nx * half, pa[0] + nx * half, pb[0] - nx * half, pb[0] + nx * half);
      const dy0 = Math.min(pa[1] - ny * half, pa[1] + ny * half, pb[1] - ny * half, pb[1] + ny * half);
      const dy1 = Math.max(pa[1] - ny * half, pa[1] + ny * half, pb[1] - ny * half, pb[1] + ny * half);
      doc.box(dx0, dy0, z, dx1, dy1, z + th, mat);
      // 两端落脚平台，桥面与楼顶之间不再悬空
      for (const _ep of [pa, pb]) {
        doc.box(_ep[0] - 48, _ep[1] - 48, z - 16, _ep[0] + 48, _ep[1] + 48, z + th, mat);
      }
      // 两侧护栏
      for (const s of [-1, 1]) {
        const ox = nx * half * s, oy = ny * half * s;
        const ax = pa[0] + ox, ay = pa[1] + oy, bx = pb[0] + ox, by = pb[1] + oy;
        doc.box(Math.min(ax, bx) - 8, Math.min(ay, by) - 8, z + th, Math.max(ax, bx) + 8, Math.max(ay, by) + 8, z + 48, { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" });
      }
      // 桥下支撑
      const midx = (pa[0] + pb[0]) / 2, midy = (pa[1] + pb[1]) / 2;
      const gz = H(midx, midy);
      // 屋顶掩体/补给
      const mx = (pa[0] + pb[0]) / 2, my = (pa[1] + pb[1]) / 2;
      doc.entity("prop_physics", { model: "models/props_junk/wood_crate001a.mdl", origin: `${r2(mx + nx * 24)} ${r2(my + ny * 24)} ${r2(z + th + 4)}`, angles: `0 ${Math.round(Math.atan2(uy, ux) * 180 / Math.PI)} 0` });
      if (links % 3 === 0) {
        doc.entity("weapon_item_spawn", { origin: `${r2(mx - nx * 24)} ${r2(my - ny * 24)} ${r2(z + th + 4)}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
      }
      doc.entity("info_target", { targetname: `roof_bridge_${links}`, origin: `${r2(mx)} ${r2(my)} ${r2(z + th + 8)}` });
      links++;
    }
  }
  // 兜底：仍不足 4 条时，用窄天桥连接任意较近楼顶
  if (false && links < 4) {
    for (let _i = 0; _i < buildings.length && links < 4; _i++) {
      for (let _j = _i + 1; _j < buildings.length && links < 4; _j++) {
        const _a = buildings[_i], _b = buildings[_j];
        if (!_a.poly || !_b.poly || !_a.height || !_b.height) continue;
        const _ca = [_a.poly.reduce((s, p) => s + p[0], 0) / _a.poly.length, _a.poly.reduce((s, p) => s + p[1], 0) / _a.poly.length];
        const _cb = [_b.poly.reduce((s, p) => s + p[0], 0) / _b.poly.length, _b.poly.reduce((s, p) => s + p[1], 0) / _b.poly.length];
        const _d = Math.hypot(_cb[0] - _ca[0], _cb[1] - _ca[1]);
        if (_d < 300 || _d > 1800) continue;
        const _z = Math.max(_a.height, _b.height) + 16;
        const _dx = (_cb[0] - _ca[0]) / _d, _dy = (_cb[1] - _ca[1]) / _d;
        const _len = _d - 120;
        const _cx = (_ca[0] + _cb[0]) / 2, _cy = (_ca[1] + _cb[1]) / 2;
        const _nx = -_dy, _ny = _dx, _w = 44;
        doc.prism(ensureCCW([
          [_ca[0] + _nx * _w, _ca[1] + _ny * _w],
          [_cb[0] + _nx * _w, _cb[1] + _ny * _w],
          [_cb[0] - _nx * _w, _cb[1] - _ny * _w],
          [_ca[0] - _nx * _w, _ca[1] - _ny * _w],
        ]), _z, _z + 12, { top: "concrete/blacktop_ext_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" });
        links++;
      }
    }
  }

  stats.roofBridges = links;

  // 街道掩体/路障：沿主路线两侧放置，制造 choke point 与战斗掩体
  // 【修正 293】农场图跳过：这段是城市口径（木箱路障 + 路边轿车），
  // 原来只判 route.length，只要图里有农舍就往麦田边撒城市轿车和路障，
  // 与 --farm 的农场只停皮卡/拖拉机口径自相矛盾。c2/c3 各 3 台 sedan 即此来源。
  if (!opt.farm && route && route.length > 1) {
    let coverN = 0;
    for (let i = 1; i < route.length; i++) {
      const ax = route[i - 1][0], ay = route[i - 1][1], bx = route[i][0], by = route[i][1];
      const len = Math.hypot(bx - ax, by - ay);
      if (len < 400) continue;
      const ux = (bx - ax) / len, uy = (by - ay) / len, nx = -uy, ny = ux;
      for (let d = 500; d < len - 300 && coverN < 28; d += 900) {
        const px = ax + ux * d + nx * (140 + (coverN % 2) * 80);
        const py = ay + uy * d + ny * (140 + (coverN % 2) * 80);
        const gz = H(px, py);
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate001a.mdl", origin: `${r2(px)} ${r2(py)} ${r2(gz + 6)}`, angles: `0 ${Math.round(Math.atan2(uy, ux) * 180 / Math.PI)} 0` });
        if (coverN % 3 === 0) doc.entity("prop_physics", { model: "models/props_junk/wood_crate001a.mdl", origin: `${r2(px + nx * 40)} ${r2(py + ny * 40)} ${r2(gz + 6)}`, angles: "0 0 0" });
        coverN++;
      }
    }
    stats.streetCover = coverN;
    // 路边车辆，增加街道生活感
    let carN = 0;
    for (let i = 1; i < route.length && carN < 18; i++) {
      const ax = route[i - 1][0], ay = route[i - 1][1], bx = route[i][0], by = route[i][1];
      const len = Math.hypot(bx - ax, by - ay);
      if (len < 500) continue;
      const ux = (bx - ax) / len, uy = (by - ay) / len, nx = -uy, ny = ux;
      const px = ax + ux * (len / 2) + nx * 260, py = ay + uy * (len / 2) + ny * 260;
      const gz = H(px, py);
      doc.entity("prop_physics", { model: "models/props_vehicles/cara_95sedan.mdl", origin: `${r2(px)} ${r2(py)} ${r2(gz + 4)}`, angles: `0 ${Math.round(Math.atan2(uy, ux) * 180 / Math.PI)} 0` });
      carN++;
    }
    stats.streetCars = carN;
  }

  // ---------- 1.5) 人行天桥：制造高低差路线 ----------
  if (false && Array.isArray(route) && route.length > 8) {
    const deckMat = { top: "concrete/blacktop_ext_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
    for (let _ri = 3; _ri < route.length - 3; _ri += 5) {
      const _p = route[_ri], _q = route[_ri + 1] || _p;
      let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
      const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
      const _nx = -_dy, _ny = _dx;
      const _z = H(_p[0], _p[1]) + 200;
      const _half = 760;
      const _ax = _p[0] - _nx * _half, _ay = _p[1] - _ny * _half;
      const _bx = _p[0] + _nx * _half, _by = _p[1] + _ny * _half;
      // 桥面
      doc.box(Math.min(_ax, _bx) - 48, Math.min(_ay, _by) - 48, _z, Math.max(_ax, _bx) + 48, Math.max(_ay, _by) + 48, _z + 16, deckMat);
      // 桥栏
      for (const s of [-1, 1]) {
        const ox = _nx * 44 * s, oy = _ny * 44 * s;
        doc.box(Math.min(_ax + ox, _bx + ox) - 4, Math.min(_ay + oy, _by + oy) - 4, _z + 16, Math.max(_ax + ox, _bx + ox) + 4, Math.max(_ay + oy, _by + oy) + 4, _z + 64, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
      }
      // 两端下行台阶
      for (const [_ex, _ey, _sx, _sy] of [[_ax, _ay, _nx, _ny], [_bx, _by, -_nx, -_ny]]) {
        for (let st = 0; st < 10; st++) {
          const _d = 16 * (10 - st);
          doc.box(_ex + _sx * _d - 48, _ey + _sy * _d - 48, H(_ex, _ey), _ex + _sx * _d + 48, _ey + _sy * _d + 48, H(_ex, _ey) + (st + 1) * 20, deckMat);
        }
      }
    }
  }

  // ---------- 2) 穿城河 + 可通行桥 ----------
  if (water && water.length) {
    // 河道沿 X 方向贯穿地图，放在水体附近
    const w = water[0];
    let y0 = Infinity, y1 = -Infinity;
    for (const p of w) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    const cy = (y0 + y1) / 2;
    const riverW = 760;
    const gx0 = Number.isFinite(mapX0) ? mapX0 : Math.min(...w.map((p) => p[0]));
    const gx1 = Number.isFinite(mapX1) ? mapX1 : Math.max(...w.map((p) => p[0]));
    const z = H((gx0 + gx1) / 2, cy) + 6;
    // 水面
    doc.box(gx0, cy - riverW / 2, z - 8, gx1, cy + riverW / 2, z, { top: "liquids/water_milltown_m1", side: "liquids/water_milltown_m1", bottom: "liquids/water_milltown_m1" });
    doc.box(gx0, cy - riverW / 2 - 520, z - 96, gx1, cy + riverW / 2 + 520, z - 8, { top: "concrete/concrete_floor_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" });
    // 河岸矮墙
    for (const s of [-1, 1]) {
      const yy = cy + s * riverW / 2;
      doc.box(gx0, yy - 16, z, gx1, yy + 16, z + 6, { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "TOOLS/TOOLSNODRAW" });
    }
    // 两座桥
    let bridges = 0;
    for (const bx of [gx0 + (gx1 - gx0) * 0.25, gx0 + (gx1 - gx0) * 0.75]) {
      const bz = z + 40, bw = 150;
      const matB = { top: "concrete/blacktop_ext_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
      doc.box(bx - bw, cy - riverW / 2 - 120, bz, bx + bw, cy + riverW / 2 + 120, bz + 16, matB);
      // 桥墩\n      for (const _px of [bx - bw + 24, bx + bw - 24]) {\n        doc.box(_px - 20, cy - riverW / 2 - 40, z - 64, _px + 20, cy - riverW / 2 + 40, bz, { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" });\n        doc.box(_px - 20, cy + riverW / 2 - 40, z - 64, _px + 20, cy + riverW / 2 + 40, bz, { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" });\n      }
      // 桥栏
      for (const s of [-1, 1]) {
        const yy = cy + s * (riverW / 2 + 104);
        doc.box(bx - bw, yy - 8, bz + 16, bx + bw, yy + 8, bz + 64, { top: "coord2map/metal_panel", side: "coord2map/metal_panel", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 });
      }
      // 桥头坡道
      // 桥头台阶：9 级升到桥面，避免整块垂直挡墙
      for (const s of [-1, 1]) {
        for (let _st = 0; _st < 5; _st++) {
          const _x0 = bx + s * (bw + _st * 16);
          const _x1 = bx + s * (bw + (_st + 1) * 16);
          doc.box(Math.min(_x0, _x1), cy - bw, z, Math.max(_x0, _x1), cy + bw, z + (_st + 1) * 8, matB);
        }
      }
      // 桥下通道净空灯
      doc.entity("light", { origin: `${r2(bx)} ${r2(cy)} ${r2(bz - 48)}`, _light: "180 200 220 180", _distance: "900", _lightHDR: "-1 -1 -1 1" });
      doc.entity("info_target", { targetname: `river_bridge_${bridges}`, origin: `${r2(bx)} ${r2(cy)} ${r2(bz + 24)}` });
      bridges++;
    }
    stats.riverBridges = bridges;
  } else if (opt.water === "river") {
    // OSM 没有水体时，自动生成一条穿城河，保证每张城图都有河
    const gx0 = Number.isFinite(mapX0) ? mapX0 : -6000;
    const gx1 = Number.isFinite(mapX1) ? mapX1 : 6000;
    const gy0 = Number.isFinite(mapY0) ? mapY0 : -6000;
    const gy1 = Number.isFinite(mapY1) ? mapY1 : 6000;
    const cy = (gy0 + gy1) / 2 + 900;
    const riverW = 760;
    const z = H((gx0 + gx1) / 2, cy) + 6;
    const waterMat = { top: "liquids/water_milltown_m1", side: "liquids/water_milltown_m1", bottom: "liquids/water_milltown_m1" };
    // 河床按曲线分段生成，避免直线矩形把河道视觉拉直
    // 曲线河道：两个波峰，桥位（25%/75%）落在过零点
    const _N = 32;
    const _pt = (t) => [gx0 + (gx1 - gx0) * t, cy + Math.sin(t * Math.PI * 4) * 760];
    for (let _i = 0; _i < _N; _i++) {
      const _a = _pt(_i / _N), _b = _pt((_i + 1) / _N);
      const _dx = _b[0] - _a[0], _dy = _b[1] - _a[1];
      const _L = Math.hypot(_dx, _dy) || 1;
      const _nx = -_dy / _L * riverW / 2, _ny = _dx / _L * riverW / 2;
      doc.prism(ensureCCW([
        [_a[0] + _nx, _a[1] + _ny],
        [_b[0] + _nx, _b[1] + _ny],
        [_b[0] - _nx, _b[1] - _ny],
        [_a[0] - _nx, _a[1] - _ny],
      ]), z - 8, z, waterMat);
      // 曲线河床
      doc.prism(ensureCCW([
        [_a[0] + _nx, _a[1] + _ny],
        [_b[0] + _nx, _b[1] + _ny],
        [_b[0] - _nx, _b[1] - _ny],
        [_a[0] - _nx, _a[1] - _ny],
      ]), z - 96, z - 8, { top: "concrete/concrete_floor_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" });
      // 两岸曲线路缘
      for (const _side of [-1, 1]) {
        const _ox = _nx * _side, _oy = _ny * _side;
        const _i0 = [_a[0] + _ox * (riverW / 2 - 28), _a[1] + _oy * (riverW / 2 - 28)];
        const _i1 = [_b[0] + _ox * (riverW / 2 - 28), _b[1] + _oy * (riverW / 2 - 28)];
        const _o0 = [_a[0] + _ox * (riverW / 2 + 28), _a[1] + _oy * (riverW / 2 + 28)];
        const _o1 = [_b[0] + _ox * (riverW / 2 + 28), _b[1] + _oy * (riverW / 2 + 28)];
        doc.prism(ensureCCW([_i0, _i1, _o1, _o0]), z, z + 24, { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "TOOLS/TOOLSNODRAW" });
      }
    }
    let bridges = 0;
    for (const bx of [gx0 + (gx1 - gx0) * 0.25, gx0 + (gx1 - gx0) * 0.75]) {
      const bz = z + 48, bw = 90;
      const y0 = cy - riverW / 2 - 120, y1 = cy + riverW / 2 + 120;
      const matB = { top: "concrete/blacktop_ext_01", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
      const girder = { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "concrete/concretewall007a" };
      // 桥面 + 两侧纵梁
      doc.box(bx - bw, y0, bz, bx + bw, y1, bz + 24, matB);
      for (const s of [-1, 1]) {
        doc.box(bx + s * bw - (s > 0 ? 32 : 0), y0, bz - 40, bx + s * bw + (s < 0 ? 32 : 0), y1, bz + 24, girder);
      }
      // 桥墩：两端桥台 + 河中两墩
      for (const py of [y0 + 40, y1 - 40]) {
        for (const s of [-1, 1]) {
          const px = bx + s * (bw - 26);
          doc.box(px - 26, py - 36, z - 64, px + 26, py + 36, bz - 40, girder);
          doc.box(px - 40, py - 52, bz - 64, px + 40, py + 52, bz - 36, girder);
        }
      }
      // 两端桥台，填掉桥下黑缝
      for (const py of [y0, y1]) {
        doc.box(bx - bw - 16, py - 48, z - 64, bx + bw + 16, py + 48, bz - 32, girder);
      }
      // 桥面栏杆：沿桥长两侧
      for (const s of [-1, 1]) {
        const rx = bx + s * (bw - 8);
        doc.box(rx - 8, y0, bz + 24, rx + 8, y1, bz + 72, { top: "coord2map/metal_panel", side: "coord2map/metal_panel", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 });
      }
      // 桥头台阶：在河里侧，沿 Y 方向下到岸
      for (const s of [-1, 1]) {
        for (let st = 0; st < 5; st++) {
          const yy0 = s < 0 ? y0 - (st + 1) * 20 : y1 + st * 20;
          const yy1 = s < 0 ? y0 - st * 20 : y1 + (st + 1) * 20;
          doc.box(bx - bw, Math.min(yy0, yy1), z, bx + bw, Math.max(yy0, yy1), z + 8 + st * 8, matB);
        }
      }
      // 桥头路灯
      for (const py of [y0 + 24, y1 - 24]) {
        doc.entity("prop_static", { model: "models/props_urban/street_lamp01.mdl", origin: `${r2(bx - bw + 12)} ${r2(py)} ${r2(bz + 24)}`, angles: "0 0 0" });
      }
      doc.entity("light", { origin: `${r2(bx)} ${r2(cy)} ${r2(bz - 48)}`, _light: "180 200 220 180", _distance: "900", _lightHDR: "-1 -1 -1 1" });
      doc.entity("info_target", { targetname: `river_bridge_${bridges}`, origin: `${r2(bx)} ${r2(cy)} ${r2(bz + 24)}` });
      bridges++;
    }
    stats.riverBridges = bridges;
  }

  // ---------- 3) 地铁通风井/检修连通 ----------
  if (ctx.subway) {
    const { x, y, floor } = ctx.subway;
    const top = H(x, y);
    if (top - floor > 200) {
      // 地面通风井
      doc.box(x - 96, y - 96, top - 24, x + 96, y + 96, top + 24, { top: "coord2map/metal_panel", side: "coord2map/metal_panel", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 });
      doc.brushEntity("func_simpleladder", { normal: "1 0 0", team: "0" }, [x - 8, y - 64, floor, x + 8, y + 64, top], "TOOLS/TOOLSNODRAW");
      doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${r2(x)} ${r2(y)} ${r2((floor + top) / 2)}`, angles: "0 90 0", skin: "0" });
      doc.entity("info_target", { targetname: "subway_vent_1", origin: `${r2(x)} ${r2(y)} ${r2(top + 32)}` });
      stats.subwayVents = 1;
    }
  }
}

function centroid(poly) {
  let x = 0, y = 0;
  for (const p of poly) { x += p[0]; y += p[1]; }
  return [x / poly.length, y / poly.length];
}
function closestOnPoly(poly, target) {
  let best = null, bd = Infinity;
  for (const p of poly) {
    const d = Math.hypot(p[0] - target[0], p[1] - target[1]);
    if (d < bd) { bd = d; best = p; }
  }
  return best || target;
}



































