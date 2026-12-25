// tool/lib/terrain-proc.mjs —— 程序化地形（MC 式随机起伏，不依赖真实 DEM）
//
// 用带种子的 value noise + 多倍频叠加，生成和 buildHeights() 完全相同接口的对象，
// 这样 coord2map 里所有"按地形落地"的逻辑（建筑/道路/树/道具/安全屋）都不用改。
import { UNITS_PER_METER } from "./geo.mjs";
// 【R623】海岛有机轮廓：地形海岸带直接吃轮廓场 s<=1 为陆，和生成器裁剪/统计共用同一函数。
import { islandOutlineFieldAt, islandOutlineCape } from "./island_outline.mjs";

const hash2 = (x, y, seed) => {
  let h = x * 374761393 + y * 668265263 + seed * 2147483647;
  h = (h ^ (h >>> 13)) * 1274126177;
  h = h ^ (h >>> 16);
  return (h >>> 0) / 4294967295;   // 0..1
};
const smooth = (t) => t * t * (3 - 2 * t);
const lerp = (a, b, t) => a + (b - a) * t;

/** 2D value noise（返回 -1..1） */
function noise2(x, y, seed) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = x - xi, yf = y - yi;
  const v00 = hash2(xi, yi, seed), v10 = hash2(xi + 1, yi, seed);
  const v01 = hash2(xi, yi + 1, seed), v11 = hash2(xi + 1, yi + 1, seed);
  const u = smooth(xf), v = smooth(yf);
  return lerp(lerp(v00, v10, u), lerp(v01, v11, u), v) * 2 - 1;
}

/** 多倍频 fbm */
function fbm(x, y, seed, octaves = 4) {
  let sum = 0, amp = 1, freq = 1, norm = 0;
  for (let i = 0; i < octaves; i++) {
    sum += noise2(x * freq, y * freq, seed + i * 1013) * amp;
    norm += amp;
    amp *= 0.5;
    freq *= 2;
  }
  return sum / norm;
}

/**
 * 生成程序化地形（接口与 buildHeights 一致）
 *   rect       [x0,y0,x1,y1]（units）
 *   cellUnits  网格边长（units）
 *   seed       主种子
 *   amplitude  起伏幅度（米）
 *   featureM   地貌尺度（米，越大越平缓）
 */
export const TERRAIN_STYLES = ["mountain", "basin", "valley", "plain", "island"];

export function buildProceduralHeights({ rect, cellUnits = 512, seed = 1, amplitude = 25, featureM = 220, tilt = null, style = "mountain", valleyAngle = 0, islandOutline = null, outlineRect = null }) {
  const [x0, y0, x1, y1] = rect;
  const spanX = x1 - x0, spanY = y1 - y0;
  const nx = Math.max(2, Math.ceil(spanX / cellUnits) + 1);
  const ny = Math.max(2, Math.ceil(spanY / cellUnits) + 1);
  const gx = (i) => x0 + (spanX * i) / (nx - 1);
  const gy = (j) => y0 + (spanY * j) / (ny - 1);

  const ampU = amplitude * UNITS_PER_METER;
  const scale = 1 / (featureM * UNITS_PER_METER);
  // 【R623】轮廓海岛的归一化坐标系与岬角参数：rect 仍是 TRECT（铺海床），
  // 轮廓场按生成器 RECT 归一化，保证地形海岸与内容裁剪、统计完全对齐。
  const _ol = !!(islandOutline && Array.isArray(outlineRect) && outlineRect.length === 4);
  const _olCx = _ol ? (outlineRect[0] + outlineRect[2]) / 2 : 0;
  const _olCy = _ol ? (outlineRect[1] + outlineRect[3]) / 2 : 0;
  const _olHx = _ol ? Math.max(1, (outlineRect[2] - outlineRect[0]) / 2) : 1;
  const _olHy = _ol ? Math.max(1, (outlineRect[3] - outlineRect[1]) / 2) : 1;
  const _olCape = _ol ? islandOutlineCape(islandOutline) : null;
  const _capeA = _olCape ? (_olCape.angleDeg * Math.PI) / 180 : 0;
  const _capeU = _olCape ? Math.cos(_capeA) * _olCape.peakRho : 0;
  const _capeV = _olCape ? Math.sin(_capeA) * _olCape.peakRho : 0;

  const heights = new Float32Array(nx * ny);
  let min = Infinity, max = -Infinity;
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      let n = fbm(gx(i) * scale, gy(j) * scale, seed, 4);   // -1..1
      if (style === "mountain") {
        // 山脊：把噪声折起来，形成尖锐山脊 + 低洼谷地。
        // 【2026-11-24】旧版 n*n 把山脊压成一圈圆馒头；改为 1.45 次幂 + 更深的谷，
        // 保留山脊的尖点，也把山脚压得更低，山体剪影才有“石山”而不是“草坡”的感觉。
        n = Math.max(0, 1 - Math.abs(n) * 1.55);
        n = Math.pow(n, 1.45) * 1.55 - 0.42;
      } else if (style === "basin") {
        // 盆地：中间低、四周高
        n = -Math.abs(n) * 1.1 + 0.45;
      } else if (style === "valley") {
        // 河谷：沿某一方向切一条槽
        const ca = Math.cos(valleyAngle), sa = Math.sin(valleyAngle);
        const px = gx(i), py = gy(j);
        const across = Math.abs(-sa * px + ca * py);
        const trough = Math.exp(-Math.pow(across / (featureM * 0.9 * 39.37), 2));
        n = n * 0.55 - trough * 0.85;
      } else if (style === "island") {
        // 【R623】有机轮廓分支：海岸线由 island_outline 轮廓场决定（双瓣/月牙湾/三岬双湾），
        // 不再用径向椭圆 + 角向噪声。旧的径向分支完整保留在下面，供不带 --island-outline 的旧图复现。
        if (_ol) {
          const px = gx(i), py = gy(j);
          const uR = (px - _olCx) / _olHx, vR = (py - _olCy) / _olHy;
          const s = islandOutlineFieldAt(islandOutline, px, py, outlineRect);
          // 海岸带：s<=0.982 内陆满高度，0.982~1.008 平滑落到海床；s>=1.008 完全在海底。
          // 过渡压缩到约 1 个地形格（110u），海岸形成 8~12m 海蚀崖；同时保证旧路线广场 3×3 采样
          // 落在 s=0.97~0.993 的边角仍有 60%+ mask，建筑不会被海平面淹到。
          const sF = Math.max(0, Math.min(1, (1.008 - s) / 0.026));
          const mask = sF * sF * (3 - 2 * sF);
          // 岛内山脊与双峰：复用原噪声骨架，位置按 RECT 归一化，避免不同形态山体跑偏。
          const ridge = Math.max(0, 1 - Math.abs(n) * 1.45);
          const peakN = fbm(px * scale * 0.62 + 31.8, py * scale * 0.62 - 24.4, seed + 401, 3);
          const peakA = Math.exp(-(((uR - 0.16) ** 2 + (vR + 0.02) ** 2) / (0.145 ** 2)));
          const peakB = Math.exp(-(((uR + 0.20) ** 2 + (vR - 0.15) ** 2) / (0.105 ** 2)));
          const peak = Math.max(peakA, peakB) * (0.60 + peakN * 0.18) + Math.min(peakA, peakB) * 0.22;
          const crag = fbm(px * scale * 3.2 - 7.7, py * scale * 3.2 + 4.9, seed + 909, 2);
          const crag2 = fbm(px * scale * 6.4 + 2.1, py * scale * 6.4 - 3.3, seed + 913, 2);
          // 灯塔岬角肩台：在岬角内端做高斯抬升，给灯塔底座/环向 140u 平台提供足够干燥高度；
          // 强度 0.44 相当于 32m 幅度下约 14m 的岩台，和旧岛灯塔台地高度接近。
          const capeD = Math.hypot(uR - _capeU, vR - _capeV);
          const cape = _olCape ? Math.exp(-((capeD / 0.23) ** 2)) : 0;
          const beach = 0.09;
          let body = beach + ridge * 0.38 + peak * 0.60 + crag * 0.17 + crag2 * 0.08 + cape * 0.44;
          // 【R623-c3】cove 东南湾「登陆滩」缺口：c3 路线 12m 高差叠加陡岸后，全岛主 NAV 最低 z≈237，
          // 与海床 z≈0 的环岛浅滩完全断开（NAV 主连通仅 89.4%）。在东南湾（归一化方向 -60°）沿一条
          // 约 500u 宽的弧形滩槽把岸线缓降到海面：s=1→0.78 每 0.21 只抬 0.20 体量（约 22°），
          // 再于 s=0.78→0.60 平滑接回原山体；只削低这一条滩槽，其余海蚀崖/双湾轮廓与岬角不动。
          let landingNotch = 0;
          if (islandOutline === "cove") {
            const ang = Math.atan2(vR, uR);
            let da = ang - (-Math.PI / 3);            // 东南湾口方向 -60°
            da = Math.atan2(Math.sin(da), Math.cos(da)); // 归一到 [-π,π]
            const lateral = Math.exp(-((da / 0.32) ** 2)); // 约 ±20° 高斯滩谷（岸线处约 1500u 宽，覆盖 6~7 个地形格，避免被 5.6m 网格插值抬回陡崖）
            // 只在岸边到内陆的缓谷内削弱；0.48 以内完全回归原山体，保证村庄/路线地貌不变。
            const tShore = Math.max(0, Math.min(1, (0.99 - s) / 0.21));
            const radial = Math.max(0, Math.min(1, (s - 0.48) / 0.30));
            const radialW = radial * radial * (3 - 2 * radial); // 0.48→0.78 平滑渐入滩谷
            const notch = lateral * radialW;
            landingNotch = notch;
            if (notch > 0.001) {
              // 岸线到 s=0.78 只抬到约 55u（1.6m）的沙滩台，再由 0.78→0.48 约 900u 缓坡接回原山体（约 21°）。
              const rampBody = 0.02 + 0.06 * tShore;
              body = body * (1 - notch) + Math.min(body, rampBody) * notch;
            }
          }
          // 海岸陡坎：仅在最外圈 s=0.94~0.99 生效，幅度 0.12（岬角加 0.06）；
          // 不再整圈重扣，避免靠近海岸的路线广场边角被削成海平面以下。
          const cb = Math.max(0, Math.min(1, (s - 0.94) / 0.05));
          // 登陆滩槽内取消/大幅减弱海岸陡坎下切，否则会把刚削平的滩肩再挖成水下急坎，NAV 仍接不上。
          body -= cb * (0.12 + cape * 0.06) * (1 - landingNotch * 0.90);
          const strata = Math.floor(body / 0.065) * 0.065;
          body = body * 0.78 + strata * 0.22;
          body = Math.max(0.015, Math.min(1.80, body));
          const v = (body * ampU * mask) - 0.035 * ampU;
          heights[j * nx + i] = v;
          if (v < min) min = v;
          if (v > max) max = v;
          continue;
        }
        // 海岛：径向岛体 + 角向海岸噪声 + 几个半岛/海岬。
        // 【2026-11-24】旧版只按正圆半径衰减，海岸线是一圈平滑的椭圆，海上看起来像
        // “草地圆盘”。新版把岛缘半径按角向做低频起伏，并叠 3 个海岬：
        //   · 海岬处岛体向海伸出，形成突出的岩石岬角；
        //   · 两个海岬之间自然成为海湾，海岸线不再圆；
        //   · 岛心抬成 2~3 组山脊，近海再切一道陡坡，形成石山/悬崖的落差。
        // 路线端点半径约 0.59，岛缘基准约 0.72，保证出生点/终点落在海岸台地上，
        // 外侧仍留出 30m 以上的可见海面。
        const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        const nx0 = (gx(i) - cx) / Math.max(1, spanX / 2);
        const ny0 = (gy(j) - cy) / Math.max(1, spanY / 2);
        const r = Math.hypot(nx0, ny0);
        const ang = Math.atan2(ny0, nx0);
        // 角向海岸噪声：用低频 fbm 采样，比单纯正弦更自然，避免“齿轮状”海岸。
        const coastN = fbm(
          gx(i) * scale * 1.45 + 17.3,
          gy(j) * scale * 1.45 - 11.7,
          seed + 611, 3
        );
        // 3 个海岬，角度由种子决定；每个海岬用高斯角度窗，不会把整圈都抬出去。
        const headland = [0.35, 2.55, 4.55].reduce((sum, a0) => {
          const da = Math.atan2(Math.sin(ang - a0), Math.cos(ang - a0));
          return sum + Math.exp(-Math.pow(da / 0.30, 2));
        }, 0);
        const lobe = Math.min(1.0, headland * 0.58);
        // 海岬处 edge 向外扩，海湾处略收；coastN 再给一点不规则抖动。
        // 基准半径从 0.935 收到 0.72：241m 的海岛图外面要留出 30~40m 可见海面，
        // 否则地形一直铺到边界墙，海面只剩一条蓝边。0.72 仍大于路线端点半径 ~0.59，
        // 出生点/终点会在海岸台地上，不会掉进海里。
        const edge = 0.72 + lobe * 0.045 + coastN * 0.020;
        const inner = 0.44 + (1 - lobe) * 0.030;       // 海湾处沙滩更宽，海岬处更窄
        // 把半径也轻微扭曲，避免所有等高线都是同心圆。
        const rr = r * (1 + 0.045 * fbm(
          gx(i) * scale * 0.75 + 5.1,
          gy(j) * scale * 0.75 - 2.6,
          seed + 733, 2
        ));
        const t = Math.max(0, Math.min(1, (edge - rr) / Math.max(0.12, edge - inner)));
        const mask = t * t * (3 - 2 * t);             // 0=海，1=陆地
        const ridge = Math.max(0, 1 - Math.abs(n) * 1.45);
        // 峰群：两个偏置的窄高斯峰 + 低频起伏，形成“一主一副”的双峰和中间马鞍。
        // 旧版是一个以 r=0.30 为圆心的宽环，远看像圆馒头；现在峰体更窄、更偏，
        // 南岸视角能看到两个不同的山头轮廓，山脊线不再是一条平滑弧线。
        const peakN = fbm(
          gx(i) * scale * 0.62 + 31.8,
          gy(j) * scale * 0.62 - 24.4,
          seed + 401, 3
        );
        const peakA = Math.exp(-(((nx0 - 0.16) ** 2 + (ny0 + 0.02) ** 2) / (0.145 ** 2)));
        const peakB = Math.exp(-(((nx0 + 0.20) ** 2 + (ny0 - 0.15) ** 2) / (0.105 ** 2)));
        const peak = Math.max(peakA, peakB) * (0.60 + peakN * 0.18)
          + Math.min(peakA, peakB) * 0.22;
        // 高频碎岩噪声：只给山体加毛边，不让海岸变成锯齿。
        const crag = fbm(
          gx(i) * scale * 3.2 - 7.7,
          gy(j) * scale * 3.2 + 4.9,
          seed + 909, 2
        );
        // 【2026-11-24】再加一层 6.4 倍频碎岩，只给山脊/坡面加 1~2m 的小断崖，
        // 不改变海岸和路线走廊；远看才有“石山”的毛边，而不是一整块光滑馒头。
        const crag2 = fbm(
          gx(i) * scale * 6.4 + 2.1,
          gy(j) * scale * 6.4 - 3.3,
          seed + 913, 2
        );
        const beach = 0.055;
        // 【2026-11-24 石山】主峰权重 0.60、脊线 0.38、碎岩 0.17：
        // 山体不再靠一圈宽环撑高，而是两座尖峰 + 窄脊，峰间自然落下马鞍。
        let body = beach + ridge * 0.38 + peak * 0.60 + crag * 0.17 + crag2 * 0.08;
        // 海岸陡坎：不只在海岬（lobe）生效，整圈海岸都给 0.28 基础落差 + 海岬额外 0.32。
        // 这样南岸这类“海湾”也会出现一条灰色岩壁断面，岛缘不再全是缓草坡。
        const cliffBand = Math.max(0, Math.min(1, (r - 0.69) / 0.115));
        body -= cliffBand * (0.28 + lobe * 0.32);
        // 岩层台阶：把高度按 0.065 层厚做 22% 量化，形成 2m 左右的水平岩阶。
        // 只做轻微混合，保留整体坡面连续；远看山体有横向节理，不是塑料光滑面。
        const strata = Math.floor(body / 0.065) * 0.065;
        body = body * 0.78 + strata * 0.22;
        // 【2026-11-24】旧版把 body 卡在 1.22，主峰一超标就被削平成“桌面山”。
        // 放开到 1.80，让双峰真正拱起来；台阶只改变表面节理，不再压平峰顶。
        body = Math.max(0.015, Math.min(1.80, body));
        // 0.035*ampU 把岛外压到海面以下，避免水面和地形共面闪烁。
        const v = (body * ampU * mask) - 0.035 * ampU;
        heights[j * nx + i] = v;
        if (v < min) min = v;
        if (v > max) max = v;
        continue;
      } else {
        n = n * 0.25;                        // 平原：几乎平
      }
      const v = n * ampU;
      heights[j * nx + i] = v;
      if (v < min) min = v;
      if (v > max) max = v;
    }
  }

  // 归一化到 0..（与 DEM 版一致：最低点 = 0）
  const norm = (h) => h - min;

  let tiltAt = () => 0;
  if (tilt) {
    const proj = (x, y) => x * tilt.dx + y * tilt.dy;
    const corners = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([px, py]) => proj(px, py));
    const pmin = Math.min(...corners), pmax = Math.max(...corners);
    const span = pmax - pmin || 1;
    tiltAt = (x, y) => tilt.rise * Math.max(0, Math.min(1, (proj(x, y) - pmin) / span));
  }

  const cellX = spanX / (nx - 1), cellY = spanY / (ny - 1);

  return {
    nx, ny, cellX, cellY,
    minElev: min / UNITS_PER_METER, maxElev: max / UNITS_PER_METER,
    maxHeightUnits: norm(max) + (tilt ? tilt.rise : 0),
    heightAt(x, y) {
      const fx = Math.max(0, Math.min(nx - 1, (x - x0) / cellX));
      const fy = Math.max(0, Math.min(ny - 1, (y - y0) / cellY));
      const i0 = Math.floor(fx), j0 = Math.floor(fy);
      const i1 = Math.min(nx - 1, i0 + 1), j1 = Math.min(ny - 1, j0 + 1);
      const tx = fx - i0, ty = fy - j0;
      const h00 = heights[j0 * nx + i0], h10 = heights[j0 * nx + i1];
      const h01 = heights[j1 * nx + i0], h11 = heights[j1 * nx + i1];
      const base = norm((h00 * (1 - tx) + h10 * tx) * (1 - ty) + (h01 * (1 - tx) + h11 * tx) * ty);
      // 【2026-11-24】海岛/山地：整体倾斜只抬陆地，不抬海床。
      // 旧写法把 tilt 直接加在所有格子上，连岛外海床也抬高，结果整圈海面变成
      // “露出水面的泥滩”，海蚀柱和 cubemap 都判定不到水。
      // 这里用 64u 的渐变权重：海床（base=0）保持 0，海岸线附近逐步吃到完整 tilt。
      const landW = Math.min(1, Math.max(0, base / 64));
      return base + tiltAt(x, y) * landW;
    },
    surfaceHeightAt(x, y) {
      const fx = Math.max(0, Math.min(nx - 1.000001, (x - x0) / cellX));
      const fy = Math.max(0, Math.min(ny - 1.000001, (y - y0) / cellY));
      const i = Math.floor(fx), j = Math.floor(fy);
      const u2 = fx - i, v2 = fy - j;
      const ha = this.heightAt(gx(i), gy(j));
      const hb = this.heightAt(gx(i + 1), gy(j));
      const hc = this.heightAt(gx(i + 1), gy(j + 1));
      const hd = this.heightAt(gx(i), gy(j + 1));
      return u2 >= v2 ? ha + u2 * (hb - ha) + v2 * (hc - hb) : ha + u2 * (hc - hd) + v2 * (hd - ha);
    },
    build(doc, mats, opts = {}) {
      const baseZ = -256;
      const maskCell = typeof opts.maskCell === "function" ? opts.maskCell : null;
      const mTop = { top: mats.top, side: mats.side || mats.top, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap };
      // 【2026-11-24】按坡度/海拔换材质：陡坡露岩，极高/极陡处用石壁，低海拔海岸铺沙。
      // 这一步不增加笔刷数量，只让同一块地形在“草坡—岩坡—石壁—沙滩”之间自然过渡。
      const mRock = mats.rock ? { top: mats.rock, side: mats.rock, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap } : null;
      const mCliff = mats.cliff ? { top: mats.cliff, side: mats.cliff, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap } : null;
      const mSand = mats.sand ? { top: mats.sand, side: mats.sand, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap } : null;
      const rockSlope = Number.isFinite(mats.rockSlope) ? mats.rockSlope : 0.55;
      const cliffSlope = Number.isFinite(mats.cliffSlope) ? mats.cliffSlope : 1.05;
      const beachHeight = Number.isFinite(mats.beachHeight) ? mats.beachHeight : -Infinity;
      let brushes = 0;
      for (let j = 0; j < ny - 1; j++) {
        for (let i = 0; i < nx - 1; i++) {
          const xa = gx(i), xb = gx(i + 1), ya = gy(j), yb = gy(j + 1);
          if (maskCell && !maskCell(xa, ya, xb, yb)) continue;
          const ha = this.heightAt(xa, ya), hb = this.heightAt(xb, ya);
          const hc = this.heightAt(xb, yb), hd = this.heightAt(xa, yb);
          // 取四角最大高差/格宽做坡度；比中心差分稳，不会被单点噪声带偏。
          const cellW = Math.max(1, Math.min(cellX, cellY));
          const slope = Math.max(Math.abs(hb - ha), Math.abs(hc - hd), Math.abs(hd - ha), Math.abs(hc - hb)) / cellW;
          const hMin = Math.min(ha, hb, hc, hd);
          const mat = (mSand && hMin <= beachHeight) ? mSand
            : (mCliff && slope >= cliffSlope) ? mCliff
            : (mRock && slope >= rockSlope) ? mRock
            : mTop;
          // 【R528 裁定2】512u 一格只算一次材质 → 分区哈希被抹平（实测 dirt 恒 56.7%）。
          // 有 topFor 时把每格切成 ≤256u 子格，逐子格取材质；高度仍用四角插值，拼起来不留台阶。
          const topFor = typeof opts.topFor === "function" ? opts.topFor : null;
          if (topFor) {
            // 【R528 裁定3】均分 256u 会把"同尺寸面"刷成海量重复块（实测 repeat 96.6%），
            // 所以切线位置按格哈希抖动 40%~60%，让子格尺寸天然不相等，几何等价类被打散。
            const SPLIT = Math.max(1, Math.min(2, Math.floor(cellW / 256)));
            let hh = (Math.floor(xa / 512) * 73856093) ^ (Math.floor(ya / 512) * 19349663);
            hh = (hh >>> 0) || 12345;
            const jx = SPLIT > 1 ? 0.3 + 0.4 * (((hh >>> 3) & 255) / 255) : 0.5;
            const jy = SPLIT > 1 ? 0.3 + 0.4 * (((hh >>> 11) & 255) / 255) : 0.5;
            const xm = xa + (xb - xa) * jx, ym = ya + (yb - ya) * jy;
            const xs2 = SPLIT > 1 ? [xa, xm, xb] : [xa, xb];
            const ys2 = SPLIT > 1 ? [ya, ym, yb] : [ya, yb];
            for (let sj = 0; sj < xs2.length - 1; sj++) {
              for (let si = 0; si < ys2.length - 1; si++) {
                const sx0 = xs2[si], sx1 = xs2[si + 1], sy0 = ys2[sj], sy1 = ys2[sj + 1];
                const t = topFor(sx0, sy0, sx1, sy1) || mats.top;
                const sm = { top: t, side: t, bottom: "TOOLS/TOOLSNODRAW", lightmap: mats.lightmap };
                const q00 = this.heightAt(sx0, sy0), q10 = this.heightAt(sx1, sy0);
                const q11 = this.heightAt(sx1, sy1), q01 = this.heightAt(sx0, sy1);
                doc.wedge([{ x: sx0, y: sy0, z: q00 }, { x: sx1, y: sy0, z: q10 }, { x: sx1, y: sy1, z: q11 }], baseZ, sm, 1);
                doc.wedge([{ x: sx0, y: sy0, z: q00 }, { x: sx1, y: sy1, z: q11 }, { x: sx0, y: sy1, z: q01 }], baseZ, sm, 1);
                brushes += 2;
              }
            }
            continue;
          }
          doc.wedge([{ x: xa, y: ya, z: ha }, { x: xb, y: ya, z: hb }, { x: xb, y: yb, z: hc }], baseZ, mat, 1);
          doc.wedge([{ x: xa, y: ya, z: ha }, { x: xb, y: yb, z: hc }, { x: xa, y: yb, z: hd }], baseZ, mat, 1);
          brushes += 2;
        }
      }
      return brushes;
    },
    /**
     * 用 Source 位移面铺地形：一格一笔刷，顶面 8×8 细分，彻底消除楔形体的
     * “梯田横纹”。与 terrain.mjs 的 DEM 版保持同一套 dispinfo 写法。
     */
    buildDisp(doc, mats, opts = {}) {
      if (typeof doc.dispSolid !== "function") return 0;
      const baseZ = -256;
      const N = 9;
      const maskCell = typeof opts.maskCell === "function" ? opts.maskCell : null;
      let brushes = 0;
      for (let j = 0; j < ny - 1; j++) {
        for (let i = 0; i < nx - 1; i++) {
          const xa = gx(i), xb = gx(i + 1), ya = gy(j), yb = gy(j + 1);
          if (maskCell && !maskCell(xa, ya, xb, yb)) continue;
          const rows = [];
          // 【2026-11-24】用“格子最低点”当位移基准，位移只朝上。
          // 旧写法取 maxH 当 zTop、位移全为负，四周侧壁会高出邻格表面，
          // 在游戏里表现为一格一格的黑色网格线；改成 minH 后侧壁全部藏在表面下。
          let minH = Infinity;
          let maxH = -Infinity;
          let sumH = 0;
          for (let r = 0; r < N; r++) {
            const row = [];
            const y = ya + ((yb - ya) * r) / (N - 1);
            for (let c = 0; c < N; c++) {
              const x = xa + ((xb - xa) * c) / (N - 1);
              const h = this.heightAt(x, y);
              row.push(h);
              if (h < minH) minH = h;
              if (h > maxH) maxH = h;
              sumH += h;
            }
            rows.push(row);
          }
          const rel = rows.map((row) => row.map((h) => h - minH));
          const cellW = Math.max(1, xb - xa);
          const slope = (maxH - minH) / cellW;
          const topMat = (typeof opts.materialAt === "function")
            ? (opts.materialAt({
                minH, maxH, avgH: sumH / (N * N), slope,
                x: (xa + xb) / 2, y: (ya + yb) / 2,
              }) || mats.top)
            : mats.top;
          // 【2026-11-24】顶点 alpha：让 blend 地形材质在草/砾石之间平滑过渡，
          // 不再按 5.6m 格子一刀切换材质，避免山坡出现“横条纹”。
          let alphas = null;
          // 只有草/岩混合材质才写顶点 alpha；断崖格换成 blendrockcavewall 后
          // 再叠 alpha 会出现一块块棋盘格，所以这里按材质名跳过。
          const alphaMat = opts.alphaMaterial || "coord2map/island_terrain";
          if (typeof opts.alphaAt === "function" && topMat === alphaMat) {
            const stepX = (xb - xa) / (N - 1), stepY = (yb - ya) / (N - 1);
            alphas = rows.map((row, r) => row.map((h, c) => {
              const x = xa + stepX * c, y = ya + stepY * r;
              const left = row[Math.max(0, c - 1)], right = row[Math.min(N - 1, c + 1)];
              const up = rows[Math.max(0, r - 1)][c], down = rows[Math.min(N - 1, r + 1)][c];
              const dx = (right - left) / Math.max(1, stepX * 2);
              const dy = (down - up) / Math.max(1, stepY * 2);
              const localSlope = Math.hypot(dx, dy);
              return Math.max(0, Math.min(255, Math.round(opts.alphaAt({ h, slope: localSlope, x, y }))));
            }));
          }
          if (doc.dispSolid(xa, ya, xb, yb, baseZ, minH, rel, topMat, mats.side || "TOOLS/TOOLSNODRAW", alphas, opts.texScale || 0.25)) brushes++;
        }
      }
      return brushes;
    },
  };
}

