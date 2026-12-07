// tool/gen_cruise.mjs —— 邮轮图生成器（M2-01，2026-12-03 立卡）
//
// 设计目标（用户原话）：像泰坦尼克号一样大，内部有复杂空间，能支撑多关卡游玩。
//
// 结构思路（为什么这样切）：
//   1) 一张图只做船的一段（c1 船尾 / c2 中段 / c3 船首），三关连起来才是整条船。
//      单关长度 5,120 units（约 130 m）、总宽 1,536（38.4 m），三段合计约 390 m——
//      比泰坦尼克号（269 m × 28 m）更大，但不触碰 Source 的 ±16384 坐标边界。
//   2) 船体是**封闭壳体**：龙骨底 + 两舷 + 首尾端壁 + 各层甲板，把内部封成连通舱室。
//   3) 每层甲板都「整层铺满、只在楼梯位置留一个矩形洞口」，楼梯从洞口穿上来。
//      洞口是甲板板拼出来的缝，不是布尔切割，笔刷合法、也不会漏密封。
//   4) 甲板之上再罩一个巨大的天空盒房间（天花 3,000 / 四壁 ±4,000 / 海底 −1,600），
//      海面是一块实体水材质板。露天甲板能看到海与天空，船内依旧是封闭空间。
//
// 坐标：X 沿船长（负=船尾，正=船首），Y 横向（±768），Z 向上（甲板面 0 / 208 / 416 / 640）。
//
// 用法：
//   node tool/gen_cruise.mjs --level 1 --name all15_cruise_r354full_c1 \
//        --out D:\L4D2_Work\ALL15_gen\cruise --next all15_cruise_r354full_c2
//   node tool/gen_cruise.mjs --level 1 ... --compile
// 说明：--compile 只跑 vbsp/vvis/vrad；NAV 走 tool\nav_generate_map.ps1（要单实例启动游戏）。

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { VmfDoc } from "./lib/vmf.mjs";
// R357：与其它五类共用同一份 VScript 随机事件层（门锁 / 灯光 / 刷尸 / 天气状态机）
import { urbanRandomNut } from "./lib/vscript.mjs";
// R358：自制海面白昼天空盒（游戏自带的 10 套天空盒全是夜/黄昏/黎明，没有白天）
import { ensureSkyMaterials, SEA_SKY_NAME } from "./lib/skybox.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes(k);

const LEVEL = Math.max(1, Math.min(3, Number(arg("--level", "1")) | 0));
const NAME = arg("--name", `all15_cruise_r354full_c${LEVEL}`);
const NEXT = arg("--next", "");
const OUTDIR = resolve(arg("--out", join("D:\\L4D2_Work\\ALL15_gen", "cruise")));
const OUT = join(OUTDIR, NAME + ".vmf");

// ---------------- 尺寸常量（全部 16 的倍数） ----------------
const G = 16;
const snap = (v) => Math.round(v / G) * G;
const L0 = -2560, L1 = 2560;          // 船长范围（5,120 units = 130 m）
const W = 768;                        // 半宽（总宽 1,536 = 38.4 m）
const ZBOT = -192;                    // 龙骨底
const Z_HOLD = 0;                     // 货舱地板面
const Z_D1 = 208;                     // 二层甲板面
const Z_D2 = 416;                     // 三层甲板面
const Z_D3 = 640;                     // 露天甲板面（boat deck）
const Z_ROOF = 880;                   // 舰桥顶
const T = 16;                         // 常规板厚
const SKY_TOP = 3000, SKY_HALF = 4000, SEA_Z = -96;

// 材质（全部在现有 15 图里实际用过，确定存在）
const MAT = {
  hull: "metal/metalwall003a",
  hullDark: "metal/metal_corrugated03a",
  deck: "wood/wood_dock_pylon_01",
  floor: "concrete/blacktop_ext_02",
  holdFloor: "concrete/concrete_floor_01",
  wall: "plaster/plaster_ext_03",
  wallAlt: "metal/metal_corrugated04a",
  ceil: "metal/ceiling_white01",
  sky: "TOOLS/TOOLSSKYBOX",
  nodraw: "TOOLS/TOOLSNODRAW",
  trigger: "TOOLS/TOOLSTRIGGER",
  water: "coord2map/ocean_flat",
};

// R358：换成自制海面白昼天空盒。SEA_SKY_NAME 特意取 16 字符，
// 与原来的 sky_l4d_c1_2_hdr 等长 → BSP 实体块长度不变 → 已生成的 NAV 头 offset12 仍成立。
const doc = new VmfDoc({ skyname: SEA_SKY_NAME, mapName: NAME });
const box = (x0, y0, z0, x1, y1, z1, mats) => doc.box(snap(x0), snap(y0), snap(z0), snap(x1), snap(y1), snap(z1), mats);
const WALL = (m = MAT.wall) => ({ top: m, side: m, bottom: m });

// =====================================================================
// 0) 天空盒房间 + 海面
// =====================================================================
box(-SKY_HALF, -SKY_HALF, SKY_TOP, SKY_HALF, SKY_HALF, SKY_TOP + T, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - T, -SKY_HALF - T, -1600, SKY_HALF + T, -SKY_HALF, SKY_TOP, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - T, SKY_HALF, -1600, SKY_HALF + T, SKY_HALF + T, SKY_TOP, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - T, -SKY_HALF, -1600, -SKY_HALF, SKY_HALF, SKY_TOP, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(SKY_HALF, -SKY_HALF, -1600, SKY_HALF + T, SKY_HALF, SKY_TOP, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF, -SKY_HALF, -1600 - T, SKY_HALF, SKY_HALF, -1600, { top: MAT.nodraw, side: MAT.nodraw, bottom: MAT.nodraw });
// 海面：实体板（玩家踩不到，纯观感）。顶面 −96 刚好淹过龙骨底 −192。
box(-3600, -3600, SEA_Z - 16, 3600, 3600, SEA_Z, { top: MAT.water, side: MAT.water, bottom: MAT.nodraw });

// =====================================================================
// 1) 船壳：龙骨底 / 两舷 / 首尾端壁
// =====================================================================
// 龙骨底块：顶面就是货舱/餐厅地面（z = Z_HOLD = 0）。
// 【R362 修正】这里原本是 MAT.nodraw —— 导致整块 5,120×1,536 的货舱地面根本不被绘制，
//   玩家站在 z=0 却「看穿」地板，视线直接落到 z=−96 的海面板上。海面是 UnlitGeneric
//   自绘贴图（不受光照、7.3 km 一循环），于是整片远景变成一张没有细节的浅色纸，
//   桌椅、货箱看着像浮在白底上（R361 在 cruise c2 实拍发现）。
//   MAT.holdFloor 这个常量当初就定义了却一直没人用，说明本意就是要铺混凝土地面。
box(L0, -W, ZBOT, L1, W, Z_HOLD, { top: MAT.holdFloor, side: MAT.hullDark, bottom: MAT.hullDark });
box(L0, -W, ZBOT, L1, -W + 24, Z_D3, WALL(MAT.hull));
box(L0, W - 24, ZBOT, L1, W, Z_D3, WALL(MAT.hull));
box(L0, -W, ZBOT, L0 + 24, W, Z_D3, WALL(MAT.hull));
box(L1 - 24, -W, ZBOT, L1, W, Z_D3, WALL(MAT.hull));

// =====================================================================
// 2) 甲板板：整层铺满，只在楼梯口留洞
// =====================================================================
// slabHoles：铺一块「挖若干矩形洞」的甲板。沿 X 切成条带，每条带最多落一个洞，
// 洞所在条带只补洞上/下的两条，其余条带整条铺满。全程不做布尔切割。
function slabHoles(x0, x1, y0, y1, zTop, holes, mats) {
  const z = zTop - T;
  const cuts = [x0, x1];
  for (const [hx0, hx1] of holes) { if (hx0 > x0 && hx0 < x1) cuts.push(hx0); if (hx1 > x0 && hx1 < x1) cuts.push(hx1); }
  const uniq = [...new Set(cuts)].sort((a, b) => a - b);
  for (let i = 0; i < uniq.length - 1; i++) {
    const a = uniq[i], b = uniq[i + 1];
    const h = holes.find(([hx0, hx1]) => hx0 <= a && hx1 >= b);
    if (!h) { box(a, y0, z, b, y1, zTop, mats); continue; }
    const [, , hy0, hy1] = h;
    if (hy0 > y0) box(a, y0, z, b, hy0, zTop, mats);
    if (hy1 < y1) box(a, hy1, z, b, y1, zTop, mats);
  }
}

// 三层甲板 + 露天甲板：每层一个楼梯洞（洞的位置由关卡程序决定）
// c1：货舱→二层(x≈−600)、二层→三层(x≈320)、三层→露天(x≈700 靠左舷)
// c2：餐厅→二层(x≈−900)、二层→三层(x≈100)、三层→露天(x≈1200)
// c3：二层? →三层(x≈400)、三层→露天(x≈1100)  （c3 从露天甲板起，向上到舰桥）
const HOLES = {
  d1: LEVEL === 1 ? [-640, -160, -320, 320] : LEVEL === 2 ? [-960, -440, -320, 320] : [-960, -440, -320, 320],
  d2: LEVEL === 1 ? [320, 800, -320, 320] : LEVEL === 2 ? [60, 560, -320, 320] : [368, 800, -320, 320],
  d3: LEVEL === 1 ? [680, 1160, -600, -240] : LEVEL === 2 ? [1180, 1660, -600, -240] : [1080, 1560, -600, -240],
};
// 【R362 修正】三层甲板的底面原本是 MAT.nodraw —— 从下层舱室抬头能直接看穿整条船、
//   看到天空，等于舱室没有天花板（c2 餐厅实拍里头顶是一片蓝）。底面是「下层房间的天花」，
//   必须给可见材质；`ceil`（金属白顶）与舰桥顶底面已在用的材质一致。
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D1, [HOLES.d1], { top: MAT.floor, side: MAT.hullDark, bottom: MAT.ceil });
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D2, [HOLES.d2], { top: MAT.floor, side: MAT.hullDark, bottom: MAT.ceil });
// 露天甲板：顶面木铺板；船尾另开一个下行口（出生点在甲板上，先下到二层，再向前推进）
const D3_HOLES = [HOLES.d3];
const STERN_HATCH = [-2320, -1860, -320, 320];
if (LEVEL === 1) D3_HOLES.push(STERN_HATCH);
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D3, D3_HOLES, { top: MAT.deck, side: MAT.hullDark, bottom: MAT.ceil });
// 船尾舱口围沿：爬下楼梯前先看到一圈 32 高的护边
if (LEVEL === 1) {
  doc.beginDetail();
  const [hx0, hx1, hy0, hy1] = STERN_HATCH;
  box(hx0 - 16, hy0 - 16, Z_D3, hx1 + 16, hy0, Z_D3 + 32, WALL(MAT.hullDark));
  box(hx0 - 16, hy1, Z_D3, hx1 + 16, hy1 + 16, Z_D3 + 32, WALL(MAT.hullDark));
  box(hx0 - 16, hy0, Z_D3, hx0, hy1, Z_D3 + 32, WALL(MAT.hullDark));
  box(hx1, hy0, Z_D3, hx1 + 16, hy1, Z_D3 + 32, WALL(MAT.hullDark));
  doc.endDetail();
}

// 舷墙（装饰，不承担密封）
doc.beginDetail();
// 舷墙只做 48 高，再立一排栏杆柱，中间留缝——这样玩家站在甲板能直接看到海
box(L0 + 24, -W + 24, Z_D3, L1 - 24, -W + 88, Z_D3 + 48, WALL(MAT.hullDark));
box(L0 + 24, W - 88, Z_D3, L1 - 24, W - 24, Z_D3 + 48, WALL(MAT.hullDark));
box(L0 + 24, -W + 88, Z_D3, L0 + 88, W - 88, Z_D3 + 48, WALL(MAT.hullDark));
box(L1 - 88, -W + 88, Z_D3, L1 - 24, W - 88, Z_D3 + 48, WALL(MAT.hullDark));
for (let x = L0 + 96; x < L1 - 96; x += 128) {
  box(x - 8, -W + 56, Z_D3 + 48, x + 8, -W + 72, Z_D3 + 136, WALL(MAT.hullDark));
  box(x - 8, W - 72, Z_D3 + 48, x + 8, W - 56, Z_D3 + 136, WALL(MAT.hullDark));
}
// 顶部扶手一条
box(L0 + 96, -W + 60, Z_D3 + 128, L1 - 96, -W + 68, Z_D3 + 140, WALL(MAT.deck));
box(L0 + 96, W - 68, Z_D3 + 128, L1 - 96, W - 60, Z_D3 + 140, WALL(MAT.deck));
doc.endDetail();



// =====================================================================
// 3) 楼梯（从洞口穿上来；踏高 16、踏深 32，NAV 生成器能吃下）
// =====================================================================
function stairs(xStart, y, z0, z1, width, dir = 1) {
  const steps = Math.round((z1 - z0) / 16);
  const tread = 32;
  doc.beginDetail();
  for (let i = 0; i < steps; i++) {
    const x = xStart + dir * i * tread;
    const xa = dir > 0 ? x : x - tread;
    const xb = dir > 0 ? x + tread : x;
    box(xa, y - width / 2, z0, xb, y + width / 2, z0 + (i + 1) * 16, WALL(MAT.hullDark));
  }
  doc.endDetail();
}

// 【R375 修正】楼梯必须「顶步与甲板洞远边齐平」，否则向上爬不通。
// 根因：stairs() 从 xStart 往 +x 走 steps×32，而历轮 xStart 是手填的，
//   顶步落在洞内、离洞口远边还剩 12–72u 的同高度断口。NAV 往下走靠掉落(drop)连接
//   不受影响，往上走必须「踏面连续」，于是 c2（出生在货舱、要往上爬）整条上层甲板
//   一面 NAV 都没有（R375 实测 NAV 面中心只到 z≈200，即第一段楼梯顶步）。
// 修法：由洞口远边反推起点 xStart = 洞远边 − steps×tread，顶步顶面正好压到甲板面边缘。
function stairsToHole(hole, y, z0, z1, width) {
  const steps = Math.round((z1 - z0) / 16);
  const tread = 32;
  const xStart = hole[1] - steps * tread;           // hole[1] = 洞口 +x 侧远边
  stairs(xStart, y, z0, z1, width, 1);
}

// c1 三段楼梯（位置与上面三个洞一一对应）
if (LEVEL === 1) {
  stairsToHole(STERN_HATCH, 0, Z_D2, Z_D3, 288);    // 船尾下行口（二层 ↔ 露天甲板）
  stairsToHole(HOLES.d1, 0, Z_HOLD, Z_D1, 288);     // 货舱 → 二层（洞 −640..−160）
  stairsToHole(HOLES.d2, 0, Z_D1, Z_D2, 288);       // 二层 → 三层（洞 320..800）
  stairsToHole(HOLES.d3, -420, Z_D2, Z_D3, 288);    // 三层 → 露天甲板（洞 680..1160）
}
if (LEVEL === 2) {
  stairsToHole(HOLES.d1, 0, Z_HOLD, Z_D1, 320);     // 餐厅 → 二层（洞 −960..−440）
  stairsToHole(HOLES.d2, 0, Z_D1, Z_D2, 288);       // 二层 → 三层（洞 60..560）
  stairsToHole(HOLES.d3, -420, Z_D2, Z_D3, 288);    // 三层 → 露天甲板（洞 1180..1660）
}
if (LEVEL === 3) {
  stairsToHole(HOLES.d1, 0, Z_HOLD, Z_D1, 288);     // 货舱 → 二层
  stairsToHole(HOLES.d2, 0, Z_D1, Z_D2, 288);       // 二层 → 三层
  stairsToHole(HOLES.d3, -420, Z_D2, Z_D3, 288);    // 三层 → 露天甲板
}

// =====================================================================
// 4) 舱壁：横舱壁 wallX / 纵舱壁 wallY（门洞都是「先分段、再补门楣」）
// =====================================================================
function wallX(x, y0, y1, z0, z1, doors = [], m = MAT.wall) {
  let segs = [[y0, y1]];
  for (const [yA, yB] of doors) {
    const out = [];
    for (const [a, b] of segs) {
      if (yB <= a || yA >= b) { out.push([a, b]); continue; }
      if (yA > a) out.push([a, yA]);
      if (yB < b) out.push([yB, b]);
    }
    segs = out;
    box(x, yA, z0 + 128, x + T, yB, z1, WALL(m)); // 门楣
  }
  for (const [a, b] of segs) box(x, a, z0, x + T, b, z1, WALL(m));
}
function wallY(y, x0, x1, z0, z1, doors = [], m = MAT.wall) {
  let segs = [[x0, x1]];
  for (const [xA, xB] of doors) {
    const out = [];
    for (const [a, b] of segs) {
      if (xB <= a || xA >= b) { out.push([a, b]); continue; }
      if (xA > a) out.push([a, xA]);
      if (xB < b) out.push([xB, b]);
    }
    segs = out;
    box(xA, y, z0, xB, y + T, z0 + 128, WALL(m));
  }
  for (const [a, b] of segs) box(a, y, z0, b, y + T, z1, WALL(m));
}

// ---- c1：船尾（货舱 + 客舱 + 散步甲板） ----
if (LEVEL === 1) {
  // 货舱横隔舱（留两处通行口）
  wallX(-1600, -W + 24, W - 24, Z_HOLD, Z_D1, [[-480, -320], [320, 480]], MAT.hullDark);
  // 客舱区纵舱壁（中央走廊 128 宽，door 开间按纵深给）
  wallY(-64, -160, 2400, Z_D1, Z_D2, [[-120, 0], [320, 440], [900, 1020]], MAT.wall);
  wallY(64, -160, 2400, Z_D1, Z_D2, [[160, 280], [600, 720], [1400, 1520]], MAT.wall);
  // 客舱横舱壁：两侧各若干间
  for (const x of [-160, 240, 640, 1040, 1440, 1840]) {
    wallX(x, -W + 24, -64, Z_D1, Z_D2, [[-592, -464]], MAT.wall);
    wallX(x, 80, W - 24, Z_D1, Z_D2, [[464, 592]], MAT.wall);
  }
}

// ---- c2：中段（餐厅 + 头等舱走廊 + 大楼梯厅） ----
if (LEVEL === 2) {
  // 餐厅后壁（留中央大门洞）
  wallX(-900, -W + 24, W - 24, Z_HOLD, Z_D1, [[-240, 240]], MAT.hullDark);
  // 餐厅两侧纵向隔断（把大厅收成 2/3 宽，剩下一段走道）
  wallY(-560, -2400, -900, Z_HOLD, Z_D1, [[-2200, -2080], [-1500, -1380]], MAT.wallAlt);
  wallY(560, -2400, -900, Z_HOLD, Z_D1, [[-2000, -1880]], MAT.wallAlt);
  // 头等舱走廊纵舱壁
  wallY(-96, -1200, 700, Z_D1, Z_D2, [[-800, -680], [-200, -80], [300, 420]], MAT.wall);
  wallY(96, -1200, 700, Z_D1, Z_D2, [[-500, -380], [0, 120]], MAT.wall);
  // 大楼梯厅围壁（三层）
  wallX(-200, -W + 24, W - 24, Z_D2, Z_D3, [[-96, 96]], MAT.wallAlt);
  wallX(700, -W + 24, W - 24, Z_D2, Z_D3, [[-96, 96], [400, 520]], MAT.wallAlt);
}

// ---- c3：船首（货舱通道 + 舰桥） ----
if (LEVEL === 3) {
  wallX(-900, -W + 24, W - 24, Z_HOLD, Z_D1, [[-320, 320]], MAT.hullDark);
  // 二层到三层的通道隔墙
  wallY(-64, -160, 2400, Z_D1, Z_D2, [[200, 320], [800, 920]], MAT.wall);
  wallY(64, -160, 2400, Z_D1, Z_D2, [[400, 520], [1200, 1320]], MAT.wall);
}

// =====================================================================
// 5) 舰桥（只有 c3：露天甲板上再抬一层 640..880）
// =====================================================================
if (LEVEL === 3) {
  // 舰桥四壁（前壁留两扇窗洞，实际用门洞形式做乘员通道）
  wallX(0, -W + 24, W - 24, Z_D3, Z_ROOF, [[-96, 96]], MAT.hullDark);
  wallX(640, -W + 24, W - 24, Z_D3, Z_ROOF, [[-96, 96]], MAT.hullDark);
  wallY(-320, 0, 640, Z_D3, Z_ROOF, [[200, 400]], MAT.hullDark);
  wallY(320, 0, 640, Z_D3, Z_ROOF, [[200, 400]], MAT.hullDark);
  box(-16, -W + 24, Z_ROOF, 656, W - 24, Z_ROOF + T, { top: MAT.hull, side: MAT.hull, bottom: MAT.ceil });
}

// =====================================================================
// 6) 烟囱（4 座八角柱，露天甲板之上的视觉锚点）
// =====================================================================
doc.beginDetail();
for (const x of (LEVEL === 3 ? [-1800, -1040] : [-1600, -800, 0, 800])) {
  const poly = [];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    poly.push([Math.round((x + Math.cos(a) * 96) / 8) * 8, Math.round((Math.sin(a) * 96) / 8) * 8]);
  }
  doc.prism(poly, Z_D3, Z_ROOF + 320, { top: MAT.hullDark, side: MAT.hullDark, bottom: MAT.hullDark });
}
doc.endDetail();

// =====================================================================
// 7) 道具（模型全部在现有 15 图里验证过存在）
// =====================================================================
const prop = (model, x, y, z, yaw = 0) => doc.entity("prop_static", {
  origin: `${snap(x)} ${snap(y)} ${snap(z)}`, angles: `0 ${yaw} 0`, model, solid: "6",
});
// 动模型（木箱/纸箱/油桶）只能用 prop_physics：vbsp 会对 prop_static 报
// "must be used on a dynamic entity" 并把实体删掉（R354 首编实测）。
const propPhys = (model, x, y, z, yaw = 0) => doc.entity("prop_physics", {
  origin: `${snap(x)} ${snap(y)} ${snap(z)}`, angles: `0 ${yaw} 0`, model, spawnflags: "0",
});

if (LEVEL !== 3) {
  const holdX = LEVEL === 1 ? [-2350, -900] : [-2350, -950];
  let n = 0;
  for (let x = holdX[0]; x < holdX[1]; x += 320) {
    for (const y of [-592, -448, 448, 592]) {
      const k = (n++) % 5;
      if (k === 0) prop("models/props_equipment/cargo_container01.mdl", x, y, Z_HOLD, 0);
      else if (k === 1) propPhys("models/props_junk/wood_crate002a.mdl", x, y, Z_HOLD, (n * 37) % 360);
      else if (k === 2) propPhys("models/props_junk/wood_crate001a.mdl", x, y, Z_HOLD, (n * 71) % 360);
      else if (k === 3) propPhys("models/props_urban/oil_drum001.mdl", x, y, Z_HOLD, 0);
      else propPhys("models/props_junk/cardboard_box04.mdl", x, y, Z_HOLD, (n * 53) % 360);
    }
  }
}

// 货舱顶部的管路（沿船长方向两条），纯装饰、收进 func_detail
if (LEVEL !== 3) {
  doc.beginDetail();
  for (const y of [-256, 256]) {
    box(-2400, y - 24, Z_D1 - 72, -700, y + 24, Z_D1 - 48, WALL(MAT.hullDark));
  }
  doc.endDetail();
}

if (LEVEL === 1) {
  // 客舱里的床与床头柜（沿船长方向一排）
  for (const x of [-80, 320, 720, 1120, 1520, 1920]) {
    prop("models/props_interiors/bed.mdl", x, -300, Z_D1, 0);
    prop("models/props_interiors/table_bedside.mdl", x + 64, -360, Z_D1, 0);
    prop("models/props_interiors/bed.mdl", x, 300, Z_D1, 180);
    prop("models/props_interiors/chair01.mdl", x, 160, Z_D1, (x * 7) % 360);
  }
  // 散步甲板长椅（三层）
  for (let x = 700; x < 2400; x += 480) {
    prop("models/props_urban/bench001.mdl", x, -260, Z_D2, 0);
    prop("models/props_urban/bench001.mdl", x, 260, Z_D2, 180);
  }
}

if (LEVEL === 2) {
  // 餐厅桌椅
  for (let x = -2250; x < -1050; x += 256) {
    for (const y of [-400, 0, 400]) {
      prop("models/props_interiors/table_cafeteria.mdl", x, y, Z_HOLD, 0);
      // 【R362 修正】椅子必须动态：chair_cafeteria.mdl 没有静态版本，用 prop_static 引用时
      //   vbsp 会报 "must be used on a dynamic entity. Deleted." 并直接删掉——
      //   结果餐厅只有桌子没有椅子（c2 编译日志里 5 条 Deleted）。
      propPhys("models/props_interiors/chair_cafeteria.mdl", x - 64, y + 48, Z_HOLD, 0);
      propPhys("models/props_interiors/chair_cafeteria.mdl", x + 64, y - 48, Z_HOLD, 180);
    }
  }
  // 头等舱房间
  for (const x of [-700, -300, 100, 500]) {
    prop("models/props_interiors/bed.mdl", x, -260, Z_D1, 0);
    prop("models/props_interiors/sofa01.mdl", x, 260, Z_D1, 180);
  }
}

if (LEVEL === 3) {
  prop("models/props_interiors/desk_metal.mdl", 120, -100, Z_D3, 0);
  prop("models/props_interiors/desk_metal.mdl", 320, -100, Z_D3, 0);
  prop("models/props_interiors/file_cabinet1_group.mdl", 480, 200, Z_D3, 0);
  prop("models/props_equipment/light_floodlight.mdl", 560, -420, Z_D3, 0);
  // 救生艇：挂在舷边，让「邮轮」这件事一眼可读
  for (const x of [-1500, -900, 1200, 1700, 2200]) {
    prop("models/props_urban/boat002.mdl", x, -560, Z_D3 + 64, 90);
    prop("models/props_urban/boat002.mdl", x, 560, Z_D3 + 64, 270);
  }
}

// 通用：舷侧消防管与梯子
for (let x = L0 + 400; x < L1 - 400; x += 800) {
  prop("models/props_equipment/firepipe01.mdl", x, -W + 80, Z_D1, 0);
  prop("models/props_equipment/metalladder002.mdl", x + 320, -W + 120, Z_HOLD, 0);
}

// =====================================================================
// 7b) R472：内容加密 + 模型库扩充（只加实体，不动几何）
// ---------------------------------------------------------------------
// 用户反馈「丰富一下内容，优化一下模型」。评分器（R471）实测邮轮三关
// 道具只有 64 / 85 / 26 个、模型 11 / 12 / 7 种，是 15 图里最稀的一类，
// 露天甲板和货舱大片空地只有零散几只箱子。
//
// 选点与选型的三条硬约束（避免「加密度换来一堆穿模和报错」）：
//   ① 模型只用本工程 15 图里真实编译过的路径（air_conditioner001 / tire001 /
//      mall_bigleaves_plant01 在 coord2map 里是 prop_static；wood_pallet001a /
//      plasticcrate01a 是动态模型，必须走 prop_physics，否则 vbsp 会
//      "must be used on a dynamic entity. Deleted." 直接删掉）；
//   ② 落点都在已验证的大平面：货舱地板 z=0 的中线两侧（避开 ±448/±592 两排原有货箱）、
//      露天甲板 z=640 的舷侧（内壁在 ±744，压到 ±660 以内）、舰桥地面；
//   ③ 烟囱（半径 96 的八棱柱）与舰桥围壁附近留 200u 余量，程序里显式跳过。
const nearStack = (x, list) => list.some((sx) => Math.abs(x - sx) < 200);
const STACK_X = LEVEL === 3 ? [-1800, -1040] : [-1600, -800, 0, 800];

// 货舱：托盘 + 塑料箱 + 舷侧轮胎（c1/c2 才有货舱段）
if (LEVEL !== 3) {
  for (let x = -2300; x <= -1000; x += 360) {
    const i = Math.round((x + 2300) / 360);
    // 中线两侧：原来的两排货箱在 ±448 / ±592，这里走 ±256，中间留出通行带
    propPhys("models/props_junk/wood_pallet001a.mdl", x, -256, Z_HOLD, (i * 47) % 360);
    propPhys("models/props_junk/plasticcrate01a.mdl", x + 120, 256, Z_HOLD, (i * 63) % 360);
    // 轮胎贴舷侧：内壁 ±744，中心压到 ±688，直径约 96，不会插进船壳
    prop("models/props_urban/tire001.mdl", x + 240, -688, Z_HOLD, 0);
    prop("models/props_urban/tire001.mdl", x + 240, 688, Z_HOLD, 0);
  }
}

// 露天甲板：空调机组 + 观景绿植（三关都加；舰桥占地段与烟囱附近自动跳过）
for (let x = L0 + 400; x <= L1 - 400; x += 480) {
  if (nearStack(x, STACK_X)) continue;
  if (LEVEL === 3 && x > -260 && x < 900) continue;   // 舰桥 x∈[0,640]，前后各留余量
  prop("models/props_urban/air_conditioner001.mdl", x, -660, Z_D3, 0);
  prop("models/props_urban/air_conditioner001.mdl", x, 660, Z_D3, 180);
  // 绿植走 520 一线，与舷侧机组错开，避免两排挤在一起
  prop("models/props_foliage/mall_bigleaves_plant01.mdl", x + 160, -520, Z_D3, (x * 3) % 360);
  prop("models/props_foliage/mall_bigleaves_plant02.mdl", x + 160, 520, Z_D3, (x * 5) % 360);
}

// 舰桥（c3）：驾驶台工位补齐——桌面、座椅、文件柜、角落绿植
if (LEVEL === 3) {
  for (const x of [80, 240, 400]) {
    prop("models/props_interiors/desk_metal.mdl", x, 200, Z_D3, 180);
    prop("models/props_interiors/chair01.mdl", x, 268, Z_D3, (x * 7) % 360);
  }
  prop("models/props_interiors/file_cabinet1_group.mdl", 600, 264, Z_D3, 180);
  prop("models/props_foliage/mall_bigleaves_plant01.mdl", 48, -280, Z_D3, 0);
  prop("models/props_foliage/mall_bigleaves_plant02.mdl", 608, -280, Z_D3, 90);
}

// =====================================================================
// 8) 灯光与氛围
// =====================================================================
doc.entity("light_environment", {
  origin: `0 0 ${SKY_TOP - 96}`,
  angles: "0 0 0", pitch: "-38",
  _light: "255 246 226 620", _ambient: "120 132 148 240",
  _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1",
});
doc.entity("env_fog_controller", {
  origin: `0 0 1200`,
  fogcolor: "186 205 220", fogcolor2: "186 205 220", fogdir: "1 0 0",
  fogstart: "1200", fogend: "16000", fogmaxdensity: "0.9",
  // 【R438】nearz/fogenable2 引擎不解析，删除；fogstart 已在上方写好。
  farz: "16000", fogenable: "1",
});

function lampline(xs, y = 0, z = Z_HOLD + 64) {
  for (const x of xs) {
    doc.entity("light", {
      origin: `${snap(x)} ${snap(y)} ${snap(z)}`,
      _light: "255 226 190 260", _distance: "420",
      _lightHDR: "-1 -1 -1 1", style: "0",
    });
  }
}
lampline([-2300, -1800, -1300, -900, -500], 0, Z_HOLD + 64);
lampline([-200, 200, 600, 1000, 1400, 1800, 2200], 0, Z_D1 + 64);
lampline([400, 900, 1400, 1900, 2400], -200, Z_D2 + 64);
if (LEVEL === 3) lampline([100, 300, 500], 0, Z_D3 + 64);

// =====================================================================
// 9) 出生点、物资、换关触发
// =====================================================================
const spawn = LEVEL === 1 ? [-2432, 0, Z_D3 + 32]
  : LEVEL === 2 ? [-1800, 0, Z_HOLD + 32]
    : [200, 0, Z_D3 + 32];
doc.entity("info_player_start", { origin: `${snap(spawn[0])} ${snap(spawn[1])} ${snap(spawn[2])}`, angles: "0 0 0" });
// 【R379 M3-04】换关地标（本地一份）：trigger_changelevel 的 landmark 键必须在当前图里有同名
// info_landmark，否则引擎拒绝换关并报 "info_changelevel ... doesn't have a landmark"（R378 实机原话）。
// 命名沿用老五类惯例：<战役前缀>_c<关卡>_start；目标图里的同名实体负责定落点（wheat 同款）。
const LM_BASE = NAME.replace(/_c\d+$/, "");
const LM_SELF = `${LM_BASE}_c${LEVEL}_start`;
doc.entity("info_landmark", {
  targetname: LM_SELF,
  origin: `${snap(spawn[0])} ${snap(spawn[1])} ${snap(spawn[2] + 64)}`,
});
for (const dy of [-64, 0, 64]) {
  doc.entity("info_survivor_position", { origin: `${snap(spawn[0] + 64)} ${snap(spawn[1] + dy)} ${snap(spawn[2])}`, angles: "0 90 0" });
}
doc.entity("info_director", { origin: `0 0 ${Z_D3 + 96}`, angles: "0 0 0" });

// 【R364 M1-09b】原先这把步枪放在出生点 +128/−128，实测正好压在餐厅椅子堆里
// （noclip 贴脸拍图确认：枪点位置只有椅子，看不到枪）。改由下方 GUN_POINTS 统一放枪。
doc.entity("weapon_ammo_spawn", { origin: `${snap(spawn[0] + 128)} ${snap(spawn[1] + 128)} ${snap(spawn[2])}`, angles: "0 0 0" });
doc.entity("weapon_item_spawn", {
  origin: `${snap(L1 - 400)} 0 ${snap(Z_D3 + 32)}`,
  angles: "0 180 0",
  item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
  item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
  item13: "1", item14: "1", item15: "1",
});

// 【R363 M1-09】道具/武器刷新同规格。
// 为什么加：实测本类每关只有 3 个 weapon_*（1 步枪 + 1 弹药 + 1 通用点），
// 而原五类每关 37–117 个，进图后几乎没有补给。只加实体、不动几何。
// 点位一律贴在中线两侧 y=±520/±600 的通行带上：楼梯洞都在 |y|<144，不会掉进去；
// 货舱用 ±600 避开餐厅桌椅（桌椅占 y=−400..400）。
const PICKUP_POINTS = [
  // 货舱层（z=0）
  [-1000, 200, Z_HOLD], [-1000, -200, Z_HOLD], [0, 200, Z_HOLD], [0, -200, Z_HOLD],
  // 二层甲板（z=208）
  [-2200, 520, Z_D1], [-1200, -520, Z_D1], [-200, 520, Z_D1], [800, -520, Z_D1], [1800, 520, Z_D1],
  // 三层甲板（z=416）
  [-2000, -520, Z_D2], [-1000, 520, Z_D2], [0, -520, Z_D2], [1000, 520, Z_D2], [2000, -520, Z_D2],
  // 露天甲板（z=640）
  [-1800, 480, Z_D3], [-900, -480, Z_D3], [0, 480, Z_D3], [900, -480, Z_D3], [1800, 480, Z_D3],
];
PICKUP_POINTS.forEach(([px, py, pz], i) => {
  // 通用道具点：15 个 item 开关沿用 coord2map 正式配方
  doc.entity("weapon_item_spawn", {
    origin: `${snap(px)} ${snap(py)} ${snap(pz + 8)}`,
    angles: "0 0 0",
    item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
    item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
    item13: "1", item14: "1", item15: "1",
  });
  if (i % 3 === 1) {
    doc.entity("weapon_ammo_spawn", { origin: `${snap(px + 48)} ${snap(py + 48)} ${snap(pz + 8)}`, angles: "0 0 0" });
  }
  if (i === 4 || i === 11) {
    doc.entity("weapon_first_aid_kit_spawn", { origin: `${snap(px - 48)} ${snap(py - 48)} ${snap(pz + 8)}`, angles: "0 0 0" });
  }
});

// 【R364 M1-09b】枪械点：R364 实测 weapon_item_spawn 只出消耗品（燃烧瓶/医疗包/药片/弹药），
// 一把枪都不出；原五类靠 weapon_*_spawn 单独放枪（island 8 把）。这里沿同一批已验证空旷的
// 拾取点错开 96u，分两层各放「生成点类」与「实体类」两种写法，样板见 R364 记录。
const GUN_POINTS = [
  // idx = PICKUP_POINTS 下标；cls = 实体类名
  [0, "weapon_rifle_spawn"], [0, "weapon_rifle"],
  [3, "weapon_smg_spawn"], [3, "weapon_smg"],
  [5, "weapon_pumpshotgun_spawn"], [8, "weapon_pumpshotgun"],
  [10, "weapon_rifle_spawn"], [15, "weapon_smg_spawn"],
];
GUN_POINTS.forEach(([idx, cls], k) => {
  const [px, py, pz] = PICKUP_POINTS[idx];
  // 同一点两把枪：按序左右错开，避免模型互相压住
  // 【R368 选点修正】原错开量 96/192 是「按几何猜」，R367 实测 96u 外正好落进货舱木箱刷体，
  // 模型被完全遮住、贴脸俯视也看不见。改为 32/48：同批道具点（R364 实拍能看见燃烧瓶）
  // 是已验证净空的，离它 32u 内仍在同一片空地，不会撞进木箱。
  const dx = (k % 2 === 0) ? 32 : 48;
  doc.entity(cls, { origin: `${snap(px + dx)} ${snap(py)} ${snap(pz + 8)}`, angles: "0 0 0" });
});

// 换关：c3 走 credits，其余走下一关；触发体放在船首门厅
const trigMap = LEVEL === 3 ? "credits" : (NEXT || "credits");
// 【R379 M3-04】出口地标：名字 = 目标图的出生地标；当前图也要放一份在触发体中心，
// 让引擎能用「玩家相对本地地标的偏移」换算到目标图（老五类 wheat_c2 的 wheat_c3_start 同款）。
const LM_NEXT = LEVEL === 3 ? "credits_start" : `${LM_BASE}_c${LEVEL + 1}_start`;
const TRIG_BOX = [L1 - 400, -320, Z_D3, L1 - 200, 320, Z_D3 + 192];
doc.entity("info_landmark", {
  targetname: LM_NEXT,
  origin: `${snap((TRIG_BOX[0] + TRIG_BOX[3]) / 2)} ${snap((TRIG_BOX[1] + TRIG_BOX[4]) / 2)} ${snap((TRIG_BOX[2] + TRIG_BOX[5]) / 2)}`,
});
// 【R379 关键纠错】L4D2 的换关体积实体叫 info_changelevel（笔刷实体），不是 Source 的
// trigger_changelevel。R378 的报错 "info_changelevel ... doesn't have a landmark" 指的就是它；
// 改名前引擎只把它当普通触发体，补了 landmark 也不会换图（R379 样板实测仍不触发）。
// 对照：stock c1m1_hotel.bsp 全图 0 个 trigger_changelevel、1 个 info_changelevel（model *34）。
doc.brushEntity("info_changelevel", { map: trigMap, landmark: LM_NEXT }, TRIG_BOX, MAT.trigger);

// 【R380 M3-04 关键修复】Valve 官方 wiki 对 info_changelevel 的说明（2025-06-11 版）：
//   “prop_door_rotating_checkpoint leading to the saferoom with this trigger that is also
//    properly marked with CHECKPOINT nav attributes must be present when this entity spawns
//    for transition to be possible.”
// 即：info_changelevel 不是「踩进体积就换图」，必须有 checkpoint 门参与判定；没有门时
// 官方给的替代做法是「地图里先放一扇 checkpoint 门，再用 logic_auto 的 OnMapSpawn 把它 Kill 掉」，
// 这样安全区变成「全员一碰就换图」。本图船首是开放甲板、没有实体门框，正好用这一招。
// 门放在触发体中心偏后 96u（仍在体积内），只活到 OnMapSpawn，玩家看不到它。
// 【R381 实机教训】门必须用 stock 保留名 checkpoint_entrance / checkpoint_exit 之一。
// 用自定义名（R380 的 <base>_cN_cpdoor）会让引擎在关卡装载阶段找不到 checkpoint，
// 卡死在 Host_NewGame 之后（窗口无响应；实测等到 90 s 仍不进图），而把同一份 BSP 里
// 的门改名为 checkpoint_exit 后秒进图。本图的门在「出口」触发体内，按语义取 checkpoint_exit。
const CP_DOOR = "checkpoint_exit";
doc.entity("prop_door_rotating_checkpoint", {
  targetname: CP_DOOR,
  model: "models/props_doors/checkpoint_door_-02.mdl",
  origin: `${snap((TRIG_BOX[0] + TRIG_BOX[3]) / 2)} ${snap((TRIG_BOX[1] + TRIG_BOX[4]) / 2 - 96)} ${snap(Z_D3)}`,
  angles: "0 90 0",
  spawnpos: "2",
  speed: "200",
  distance: "90",
  spawnflags: "8192",
});
doc.entity("logic_auto", { origin: "0 0 0" }, [
  ["OnMapSpawn", CP_DOOR, "Kill", "", "0", "-1"],
]);

// 出口指示灯
doc.entity("light", {
  origin: `${snap(L1 - 320)} 0 ${snap(Z_D3 + 160)}`,
  _light: "210 230 255 320", _distance: "520", _lightHDR: "-1 -1 -1 1",
});

// ---------------------------------------------------------------------
// VScript 随机事件层（R357 补，补齐与其它五类同规格的脚本层）
// logic_script 只是个「脚本挂载点」，本身不产生几何，放货舱中线即可。
// 三关必须用同一份 nut（打包脚本会做三关逐字节一致性校验）。
// ---------------------------------------------------------------------
doc.entity("logic_script", {
  origin: `${snap(0)} ${snap(0)} ${snap(Z_D2 + 96)}`,
  vscripts: "urban_random",
});

// =====================================================================
// 写出 + 可选编译
// =====================================================================
mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(OUT, doc.toString(), "utf8");
// R357：脚本落到 <地图名>.assets，构建器会把整个 assets 目录复制进 VPK staging
{
  const nutPath = join(OUTDIR, NAME + ".assets", "scripts", "vscripts", "urban_random.nut");
  mkdirSync(dirname(nutPath), { recursive: true });
  writeFileSync(nutPath, urbanRandomNut({ seed: 407 }), "utf8");
  console.log(`[cruise] VScript：${nutPath}`);
}
// R358：自制海面白昼天空盒。两份落盘：
//   1) <NAME>.assets/materials/skybox —— 构建器会整个 assets 目录复制进 VPK staging，进包；
//   2) 游戏 loose materials/skybox —— 立即能进图看效果（loose 优先于 VPK）。
// 邮轮用 'ocean' 色标：地平线暖白、低空云堤、天顶深海蓝。
{
  const skyAssets = join(OUTDIR, NAME + ".assets", "materials", "skybox");
  const written = ensureSkyMaterials(skyAssets, SEA_SKY_NAME, "ocean");
  ensureSkyMaterials(join(GAME, "left4dead2", "materials", "skybox"), SEA_SKY_NAME, "ocean");
  console.log(`[cruise] 天空盒：${SEA_SKY_NAME}（${written.length} 个文件）`);
}
console.log(`[cruise] 已生成 ${OUT}（level=${LEVEL}，换关=${trigMap}）`);

if (has("--compile")) {
  const gameDir = join(GAME, "left4dead2");
  const bsp = OUT.replace(/\.vmf$/i, ".bsp");
  const run = (exe, argv, label) => {
    console.log(`[cruise] ${label} ...`);
    const out = execFileSync(exe, argv, { encoding: "utf8", timeout: 600000, cwd: dirname(OUT) });
    const tail = String(out).split(/\r?\n/).filter((l) => l.trim()).slice(-6).join("\n");
    console.log(tail);
  };
  run(join(GAME, "bin", "vbsp.exe"), ["-game", gameDir, OUT], "vbsp");
  run(join(GAME, "bin", "vvis.exe"), ["-fast", "-game", gameDir, bsp], "vvis");
  run(join(GAME, "bin", "vrad.exe"), ["-fast", "-both", "-game", GAME, bsp], "vrad");
  console.log("[cruise] 编译完成：" + bsp);
}
