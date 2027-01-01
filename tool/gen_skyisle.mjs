// tool/gen_skyisle.mjs —— 天空岛生成器（M2-01，2026-12-03 立卡）
//
// 用户原话要点：在天上的花园、景色足够好、能看见云朵、参考古巴比伦神话。
//
// 设计落点（为什么这么建）：
//   1) 岛体：一座悬空的「倒锥岩体」，顶面是可行走的花园台地，往下逐层收窄成岩柱。
//      用多层八角棱柱堆叠（每层半径递减），不做布尔切割，笔刷全部合法。
//   2) 巴比伦语汇：三层阶梯台地（ziggurat）+ 台地边缘的水渠 + 柱廊 + 顶层神殿。
//      空中花园的「悬」用台地边缘成排的灌木/蕨/棕榈表现，水渠用 ocean_flat 水面。
//   3) 云：岛体下方铺 1,300 / 800 两层加法云板（工具 lib/clouds.mjs 的 clouds_drift），
//      高空再铺一层薄云；玩家站在台地边缘向下看就是云海。
//   4) 远景：四周放 5 座小浮岛（同样的倒锥做法，尺寸 1/3），撑住「天空群岛」的空间感。
//
// 三关分工：
//   c1 外环台地（南侧登岛 → 第一层台地 → 北侧换关）
//   c2 阶梯花园（第一层 → 第二层柱廊与水渠 → 北侧换关）
//   c3 顶层神殿（第二层 → 第三层 → 神殿终局）
//
// 用法：
//   node tool/gen_skyisle.mjs --level 1 --name all15_skyisle_r354full_c1 \
//        --out D:\L4D2_Work\ALL15_gen\skyisle --next all15_skyisle_r354full_c2 --compile

import { mkdirSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { VmfDoc } from "./lib/vmf.mjs";
import { ensureCloudMaterials } from "./lib/clouds.mjs";
// R357：与其它五类共用同一份 VScript 随机事件层（门锁 / 灯光 / 刷尸 / 天气状态机）
import { urbanRandomNut } from "./lib/vscript.mjs";
// R656：新增可玩法机关层（顶层神殿「三印朝圣」顺序触发 + 守点奖励）
import { skyisleMechanismNut } from "./lib/mechanisms.mjs";
// R358：程序化日间天空盒（官方 8 套天空盒全是夜/黄昏/黎明，没有白天可用）
import { ensureSkyMaterials, DAY_SKY_NAME } from "./lib/skybox.mjs";

const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes(k);
// 【R640】游戏根支持 --game / L4D2_GAME 覆盖，默认仍是真实安装路径；便于隔离 fake game 冷生成回归。
const GAME = resolve(arg("--game", process.env.L4D2_GAME || "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2"));

const LEVEL = Math.max(1, Math.min(3, Number(arg("--level", "1")) | 0));
const NAME = arg("--name", `all15_skyisle_r354full_c${LEVEL}`);
const NEXT = arg("--next", "");
const OUTDIR = resolve(arg("--out", join("D:\\L4D2_Work\\ALL15_gen", "skyisle")));
const OUT = join(OUTDIR, NAME + ".vmf");

// 【R471 M2-18】三关「同图同光」是 R471 评分器实测出来的问题：c1/c2/c3 刷体 162、面 990、
// 道具 107、光源 27 全部相等，只有出生点与出口触发体不同。本批先把「不碰几何」的三件事
// 按关差异化：天光/环境光/雾色、云海三层高度、远景浮岛环布（旋转 + 缩放）。
// 主台地拓扑不动 —— 因为它和 NAV、楼梯、拾取点强耦合，改它必须重新编译+走图，留给下一批。
const VARIANT = {
  1: { sun: "255 244 222 1050", amb: "164 184 208 360", fog: "162 196 230", cloudDz: [0, 0, 0], ringDeg: 0, ringScale: 1.0 },
  2: { sun: "255 226 178 980", amb: "188 168 152 340", fog: "206 180 146", cloudDz: [160, 260, 120], ringDeg: 14, ringScale: 1.10 },
  3: { sun: "214 232 255 1020", amb: "140 162 190 340", fog: "150 176 214", cloudDz: [-120, -220, -160], ringDeg: -11, ringScale: 0.90 },
}[LEVEL];

const G = 16;
const snap = (v) => Math.round(v / G) * G;
const Z_TOP = 0;                 // 花园台地地面
const SKY_HALF = 5200, SKY_TOP = 3400, SKY_BOT = -3200;
const R0 = 2400;                 // 岛体顶面半径（八角形外接圆）
const DEPTH = 1900;              // 岛体向下收窄的总深度

const MAT = {
  grass: "nature/ground_grass02",
  grassTop: "nature/ground_grass02",   // 【R355 视觉】台地面改草地：水泥地读不出「空中花园」
  dirt: "nature/dirt_ext_02",
  rock: "coord2map/rock_cliff",
  cave: "nature/blendrockcavewall",
  stone: "concrete/concretewall007a",
  stoneTop: "concrete/concrete_floor_01",
  white: "plaster/plaster_ext_03",
  // 【R517】水面改用官方流动水材质（原来 coord2map/ocean_flat 只有 vmt 没有 vtf，进游戏是粉黑格）
  water: "liquids/water_milltown_m2",
  sky: "TOOLS/TOOLSSKYBOX",
  nodraw: "TOOLS/TOOLSNODRAW",
  trigger: "TOOLS/TOOLSTRIGGER",
  cloud: "coord2map/clouds_drift",
  cloud2: "coord2map/clouds_drift2",
};

// 【R653】云贴图是生成物，只落到本关 .assets 固定目录（与天空盒同口径），
// 由构建器编译前部署、打包时收进 VPK。禁止生成阶段直接写 GAME：真实游戏目录保持只读，
// 否则绕过 -DeployAssets 权限开关，还会把旧 loose 留在游戏里掩盖包体缺件。
ensureCloudMaterials(join(OUTDIR, NAME + ".assets", "materials", "coord2map"));

// 【R480】自制天空盒在 HDR 下解码失真（详见 gen_cruise.mjs 同处注释）：贴图 BGR888、
// sky 着色器按 HDR 取样 → 实拍整片灰白、地平线纯白。天空岛同样换回官方等长天空名
// （sky_l4d_c1_1_hdr 与 DAY_SKY_NAME 同为 16 字符，BSP 实体块长度不变、NAV 头 offset12 仍成立）。
const SKY_NAME = "sky_l4d_c1_1_hdr";
const doc = new VmfDoc({ skyname: SKY_NAME, mapName: NAME });
const box = (x0, y0, z0, x1, y1, z1, mats) => doc.box(snap(x0), snap(y0), snap(z0), snap(x1), snap(y1), snap(z1), mats);
const WALL = (m) => ({ top: m, side: m, bottom: m });

// =====================================================================
// 0) 天空盒房间：四壁 + 天花 + 底（底用云材质，往下看就是云海）
// =====================================================================
box(-SKY_HALF - 16, -SKY_HALF - 16, SKY_TOP, SKY_HALF + 16, SKY_HALF + 16, SKY_TOP + 16, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - 16, -SKY_HALF - 16, SKY_BOT - 16, SKY_HALF + 16, -SKY_HALF, SKY_TOP + 16, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - 16, SKY_HALF, SKY_BOT - 16, SKY_HALF + 16, SKY_HALF + 16, SKY_TOP + 16, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - 16, -SKY_HALF, SKY_BOT - 16, -SKY_HALF, SKY_HALF, SKY_TOP + 16, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(SKY_HALF, -SKY_HALF, SKY_BOT - 16, SKY_HALF + 16, SKY_HALF, SKY_TOP + 16, { top: MAT.sky, side: MAT.sky, bottom: MAT.sky });
box(-SKY_HALF - 16, -SKY_HALF - 16, SKY_BOT - 16, SKY_HALF + 16, SKY_HALF + 16, SKY_BOT, { top: MAT.nodraw, side: MAT.nodraw, bottom: MAT.nodraw });

// =====================================================================
// 1) 岛体：多层八角棱柱向下收窄（每层一个棱柱，合法笔刷）
// =====================================================================
// 带一点起伏的八角形：每层顶点半径按固定种子摆动，避免「千层饼」太规整
function octagon(cx, cy, r, _seed, phase = 0) {
  // 【R354 实测】顶点半径带 ±6% 摆动会让 12 边形变成非凸多边形，
  // prism 生成的侧平面互相不闭合，vbsp 报 "bounds out of range / duplicate plane"
  // 并直接判 leak。台地这种大尺寸棱柱必须用严格正多边形（摆动幅度改为 0）。
  const poly = [];
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 + phase;
    poly.push([snap(cx + Math.cos(a) * r), snap(cy + Math.sin(a) * r)]);
  }
  return poly;
}

function islandBody(cx, cy, rTop, depth, bands = 22) {
  // 【R354 实测】用 prism 堆倒锥时 vbsp 报 "duplicate plane" 并整图 leak，
  // 换成**逐层递减的方盒**：方形层叠反而更像巴比伦的阶梯土台，而且笔刷绝对合法。
  // 层高先取整再乘层号，避免相邻层算出同一个 Z（层厚 0 会被 vbsp 判成坏笔刷）。
  const step = Math.max(16, snap(depth / bands));
  for (let i = 0; i < bands; i++) {
    const z1 = -i * step;
    const z0 = -(i + 1) * step;
    const t = (i + 0.5) / bands;
    const r = Math.max(rTop * Math.pow(1 - t, 0.72), 96);
    // 每层半边长隔层收放 6%，边缘因此是锯齿状的岩层，不是光滑的方锥
    const rr = i % 2 === 0 ? r : r * 0.94;
    const top = i === 0 ? MAT.grass : MAT.rock;
    box(cx - rr, cy - rr, z0, cx + rr, cy + rr, z1, { top, side: MAT.rock, bottom: MAT.rock });
  }
  // 岛底收一根细岩柱，避免底部像被刀切平
  const tipZ = -bands * step;
  box(cx - 96, cy - 96, tipZ - 320, cx + 96, cy + 96, tipZ, { top: MAT.rock, side: MAT.rock, bottom: MAT.rock });
}

islandBody(0, 0, R0, DEPTH);

// =====================================================================
// 2) 远景浮岛（5 座，尺寸 1/3，撑出天空群岛的空间感）
// =====================================================================
// 【R471 M2-18】远景浮岛按关旋转 + 缩放：不碰主台地、不产生新笔刷，
// 只让三关的远景构图不同（原三关这段坐标完全一致）。
const _ringA = (VARIANT.ringDeg * Math.PI) / 180;
const _ringS = VARIANT.ringScale;
const FAR = [
  [-3600, -2600, 760, 900, 0],
  [3600, -2200, 620, 760, 1],
  [-3300, 2800, 700, 820, 2],
  [3400, 3000, 540, 700, 3],
  [0, 4200, 820, 980, 4],
].map(([x, y, r, d, seed]) => {
  const rr = Math.round(r * _ringS);
  let xx = (x * Math.cos(_ringA) - y * Math.sin(_ringA)) * _ringS;
  let yy = (x * Math.sin(_ringA) + y * Math.cos(_ringA)) * _ringS;
  // 天空盒半宽 5200：远景岛必须整体留在盒内，否则 vbsp 判 void / LEAK。
  // 顶点外接圆半径按 1.05*rr 估，留 150u 余量。
  const lim = 5200 - 150 - Math.round(rr * 1.05);
  const maxAbs = Math.max(Math.abs(xx), Math.abs(yy));
  if (maxAbs > lim && maxAbs > 0) { const k = lim / maxAbs; xx *= k; yy *= k; }
  return [snap(xx), snap(yy), rr, d, seed];
});
for (const [x, y, r, d, seed] of FAR) islandBody(x, y, r, d, 14);
// 每座远景岛顶面放两棵树/三丛灌木，远看有「花园」的读感
// 【R370 修 LEAK】远景岛这批 prop_static 原来写 Z_TOP + 8，vbsp 会把它们判进 void：
//   日志逐关打 `**** leaked ****` + `Entity prop_static (-3346.67 -2536.00 8.00) leaked!`。
//   对照实验（D:\L4D2_Work\R370_exp\）：删掉这 15 个实体 → leaked=0；原坐标抬高 +16/+32/+64 → 全部清零；
//   向心收 50% → 也清零。说明不是世界壳破洞（.prt 头是 PRT1、portalflow 正常），是这批落点贴着岛顶平面被判在实体外。
// 【R474 审美批】原来靠「抬高 40u」绕开判定，代价是树悬在岛顶上方 40 单位——远看像浮空立牌。
//   现在改成「给每棵树配一块 40u 高的实心花台」：抬高的原因还在（仍然 +40 避开 void 判定），
//   但下面有可见支撑，世界各地的小浮岛读起来是「岛上种树」而不是「树悬在海上」。
for (const [x, y, r] of FAR) {
  // 主树花台 + 两丛灌木花台：40 高、80 见方，材质用石台面，和台地石栏同一族
  for (const [px, py] of [[x, y], [x - r / 3, y + 64], [x + r / 3, y + 64]]) {
    box(px - 40, py - 40, Z_TOP, px + 40, py + 40, Z_TOP + 40, WALL(MAT.stone));
  }
  doc.entity("prop_static", {
    origin: `${x} ${y} ${Z_TOP + 40}`, angles: `0 ${(x + y) % 360} 0`,
    model: "models/props_foliage/mall_tree_large01.mdl", solid: "6",
  });
  for (const dx of [-r / 3, r / 3]) {
    doc.entity("prop_static", {
      origin: `${x + dx} ${y + 64} ${Z_TOP + 40}`, angles: `0 ${(dx * 7) % 360} 0`,
      model: "models/props_foliage/mall_bush01.mdl", solid: "6",
    });
  }
}

// =====================================================================
// 3) 阶梯台地（巴比伦 ziggurat）：三层同心台
// =====================================================================
const TIER = [
  { r: 1800, z: 96 },
  { r: 1300, z: 192 },
  { r: 800, z: 288 },
];
for (const t of TIER) {
  doc.prism(octagon(0, 0, t.r, 3, 0.2), 0, t.z, { top: MAT.grassTop, side: MAT.stone, bottom: MAT.nodraw });
  // 台地边缘的白色石栏（一圈 32 高的矮墙，用 12 段棱柱拼不出环，改成每边一段方盒）
  doc.beginDetail();
  // 【R355 实测】第一层南墙正堵在南侧楼梯口（顶步 y=-1808 与墙 -1800..-1768 重叠），
  // 北墙又整圈封死，玩家上不了台也看不到墙外的云海。第一层南北墙各开一个 320 宽门洞：
  // 南洞对楼梯，北洞当「观景口」，站到外圈草坡边缘就能俯看云海。
  const GAP = [-224, 96];   // 【R373】三层石栏都要开南门洞：原先只有第一层开，二/三层整圈封死，NAV 只能跳下不能走上
  for (const s of [-1, 1]) {
    if (GAP) {
      box(-t.r + 64, s * t.r - 32, t.z, GAP[0], s * t.r, t.z + 32, WALL(MAT.white));
      box(GAP[1], s * t.r - 32, t.z, t.r - 64, s * t.r, t.z + 32, WALL(MAT.white));
    } else {
      box(-t.r + 64, s * t.r - 32, t.z, t.r - 64, s * t.r, t.z + 32, WALL(MAT.white));
    }
    box(s * t.r - 32, -t.r + 64, t.z, s * t.r, t.r - 64, t.z + 32, WALL(MAT.white));
  }
  doc.endDetail();
}

// 每层台地的登顶阶梯（南侧，逐层向内退）
// 【R373 实验·临时】三段登顶全部改「连续斜坡 + 落台」：
// R372 实测台阶顶与 12 边形台地斜边之间有 17~52u 悬空缝；第一段用斜坡后 spawn→exit 已通（21 面）。
// 二、三段再在坡顶接一块顶面与坡顶齐平（z1+1）、向台地内部延伸的落台，避免坡顶被台地实心体埋住。
doc.beginDetail();
doc.wedgeQuad([
  { x: -128, y: -2016, z: 0 }, { x: 128, y: -2016, z: 0 },
  { x: 128, y: -1720, z: 97 }, { x: -128, y: -1720, z: 97 },
], -64, WALL(MAT.stone));
doc.wedgeQuad([
  { x: -128, y: -1560, z: 96 }, { x: 128, y: -1560, z: 96 },
  { x: 128, y: -1320, z: 193 }, { x: -128, y: -1320, z: 193 },
], 32, WALL(MAT.stone));
doc.box(-128, -1320, 96, 128, -1080, 193, { top: MAT.stoneTop, side: MAT.stone, bottom: MAT.nodraw });
doc.wedgeQuad([
  { x: -128, y: -1260, z: 192 }, { x: 128, y: -1260, z: 192 },
  { x: 128, y: -790, z: 289 }, { x: -128, y: -790, z: 289 },
], 128, WALL(MAT.stone));
// 【R474 修点】第三段坡顶原来没有落台：坡顶 y=-790 直接顶进第三层台地的实心体，
//   玩家爬上来会撞在台面边界上，NAV 在这里断成「只能掉下去」。补一块顶面与坡顶齐平
//   （z 288..289）、向台地内部延伸 260 的落台，和第一、二段做法一致。
doc.box(-128, -790, 192, 128, -530, 289, { top: MAT.stoneTop, side: MAT.stone, bottom: MAT.nodraw });
doc.endDetail();

// 【R355 视觉】台面铺草以后，用浅色石板压出「朝圣步道」：从南侧台阶口一路铺到上一层台阶脚。
// 4 单位厚、略微高出草地，避免和台面共面 Z-fighting。
doc.beginDetail();
for (const [z, y0, y1] of [[TIER[0].z, -1808, -1500], [TIER[1].z, -1308, -1000], [TIER[2].z, -808, -260]]) {
  box(-128, y0, z, 128, y1, z + 4, { top: MAT.stoneTop, side: MAT.stone, bottom: MAT.nodraw });
}
doc.endDetail();

// 【R474 修点】原来的 stairs(x,yStart,z0,z1,width,dir) 台阶生成函数在这里，自 R373
//   把三段登顶全改成「连续斜坡 + 落台」之后就没再被调用过（死代码）。留着它会让后来者
//   误以为台上还有台阶、去改一个不影响任何几何的函数，所以直接删除：
//   要恢复台阶就得同时解决 R372 的 17~52u 顶步悬空与 NAV 断口问题，那是另一套改法。

// =====================================================================
// 4) 水渠 + 柱廊 + 神殿（巴比伦的「空中花园」语汇）
// =====================================================================
// 【R517 根因修复】水渠原先一直没出现在图上，不是材质名写错，而是笔刷被静默丢弃：
//   旧写法 z 从 t.z-8 到 t.z+4，经 16u 栅格吸附后两端都落到 t.z（96/192/288 全是 16 的整数倍），
//   笔刷高度变成 0 → prism 的侧面三点共面、判不出平面 → 面数 <4 → 整个笔刷 return null。
//   于是三关 VMF 里 coord2map/ocean_flat 的引用数都是 0（实测），水渠只剩石栏，看着"没有水"。
//   另外 coord2map/ocean_flat 只有 vmt 没有 vtf（loose 查证），就算写进去也是粉黑格。
// 现在改成「台面上抬起的引水槽」：槽壁 48 高、净宽 96，水体用官方 liquids 水材质 + func_water_analog。
//   所有 z 都取 16 的整数倍（t.z+0/+16/+32/+48），吸附后高度不为 0；不做台地开槽，避免把
//   十二边形台地切成非凸多边形（R354 已踩过 leak）。
const CANAL_HALF = 48;   // 槽净宽的一半
const CANAL_T = 16;      // 槽壁厚度
const CANAL_H = 48;      // 槽壁高度（水面上方留 16 挡脚，玩家跨得过去）

for (const t of [TIER[1], TIER[2]]) {
  const rr = t.r - 160;   // 槽中心线半径，留在台面内侧、护栏以内
  doc.beginDetail();
  for (const s of [-1, 1]) {
    for (const [ax, ay, bx, by] of [
      // 沿 X 方向延伸的两条槽：内壁 / 外壁
      [-rr, s * rr - CANAL_HALF - CANAL_T, rr, s * rr - CANAL_HALF],
      [-rr, s * rr + CANAL_HALF, rr, s * rr + CANAL_HALF + CANAL_T],
      // 沿 Y 方向延伸的两条槽：内壁 / 外壁
      [s * rr - CANAL_HALF - CANAL_T, -rr, s * rr - CANAL_HALF, rr],
      [s * rr + CANAL_HALF, -rr, s * rr + CANAL_HALF + CANAL_T, rr],
    ]) {
      box(ax, ay, t.z, bx, by, t.z + CANAL_H, WALL(MAT.stone));
    }
  }
  doc.endDetail();

  // 水体：单独走 func_water_analog（Source 里水面必须是有 Water 着色器的笔刷实体，
  // 直接用世界笔刷贴水材质只会得到一块不透明贴图）
  for (const s of [-1, 1]) {
    doc.brushEntity(
      "func_water_analog",
      { WaveHeight: "3.0", "StartDisabled": "0", origin: `0 ${s * rr} ${t.z + 24}` },
      [-rr, s * rr - CANAL_HALF, t.z + 16, rr, s * rr + CANAL_HALF, t.z + 32],
      MAT.water,
    );
    doc.brushEntity(
      "func_water_analog",
      { WaveHeight: "3.0", "StartDisabled": "0", origin: `${s * rr} 0 ${t.z + 24}` },
      [s * rr - CANAL_HALF, -rr, t.z + 16, s * rr + CANAL_HALF, rr, t.z + 32],
      MAT.water,
    );
  }
}

// 柱廊：第二层台地一圈 12 根方柱（高 160），顶上压一圈横梁
doc.beginDetail();
for (let i = 0; i < 12; i++) {
  const a = (i / 12) * Math.PI * 2;
  const cx = snap(Math.cos(a) * (TIER[1].r - 260));
  const cy = snap(Math.sin(a) * (TIER[1].r - 260));
  box(cx - 24, cy - 24, TIER[1].z, cx + 24, cy + 24, TIER[1].z + 160, WALL(MAT.white));
}
for (const s of [-1, 1]) {
  box(-TIER[1].r + 220, s * (TIER[1].r - 260) - 32, TIER[1].z + 160, TIER[1].r - 220, s * (TIER[1].r - 260) + 32, TIER[1].z + 192, WALL(MAT.white));
  box(s * (TIER[1].r - 260) - 32, -TIER[1].r + 220, TIER[1].z + 160, s * (TIER[1].r - 260) + 32, TIER[1].r - 220, TIER[1].z + 192, WALL(MAT.white));
}
doc.endDetail();

// 顶层神殿：不做封闭盒子，改成「四角柱 + 门楣 + 平顶」的开放神殿。
// 为什么不做封闭房间：终局要让人站在殿心被围住的感觉，但四面必须是通的，
// 否则玩家进不去、NAV 也过不了门（R354 设计时先写错过一次封闭版，已改掉）。
doc.beginDetail();
for (const sx of [-1, 1]) {
  for (const sy of [-1, 1]) {
    box(sx * 260 - 32, sy * 260 - 32, TIER[2].z, sx * 260 + 32, sy * 260 + 32, 600, WALL(MAT.white));
  }
}
// 四条门楣（把四根柱子在 560~600 之间连成一圈）
box(-292, -292, 560, 292, -260, 600, WALL(MAT.white));
box(-292, 260, 560, 292, 292, 600, WALL(MAT.white));
box(-292, -260, 560, -260, 260, 600, WALL(MAT.white));
box(260, -260, 560, 292, 260, 600, WALL(MAT.white));
// 平顶（一块 640×640 的板，压住四根柱子）
box(-320, -320, 600, 320, 320, 632, { top: MAT.stoneTop, side: MAT.white, bottom: MAT.white });
// 殿心祭坛
box(-96, -96, TIER[2].z, 96, 96, TIER[2].z + 64, WALL(MAT.stone));
doc.endDetail();

// =====================================================================
// 5) 空中花园的植被（台地边缘一圈灌木/蕨/棕榈，全部用已验证存在的模型）
// =====================================================================
const prop = (model, x, y, z, yaw = 0) => doc.entity("prop_static", {
  // +4：模型 origin 若正好落在地面/台面平面上，vbsp 会把它判成在 void 里并报 leak
  origin: `${snap(x)} ${snap(y)} ${snap(z) + 4}`, angles: `0 ${yaw} 0`, model, solid: "6",
});
const BUSH = [
  "models/props_foliage/mall_bush01.mdl",
  "models/props_foliage/mall_bush02.mdl",
  "models/props_foliage/mall_fern01.mdl",
  "models/props_foliage/mall_grass_bush01.mdl",
  "models/props_foliage/urban_bush01.mdl",
];
let seed = 7;
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };

// 每层台地沿边缘撒植被（12 边形一圈，每圈 18 株）
for (const t of TIER) {
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * Math.PI * 2 + 0.17;
    const rr = t.r - 120 - rnd() * 80;
    prop(BUSH[Math.floor(rnd() * BUSH.length)], Math.cos(a) * rr, Math.sin(a) * rr, t.z, rnd() * 360);
  }
}
// 棕榈与大树点缀（每层 4 棵，错开角度）
for (const t of TIER) {
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2 + 0.6;
    const rr = t.r - 220;
    prop(i % 2 === 0 ? "models/props_foliage/mall_palm01_medium.mdl" : "models/props_foliage/mall_tree_medium01.mdl",
      Math.cos(a) * rr, Math.sin(a) * rr, t.z, rnd() * 360);
  }
}
// 外环台地（第一层）外围再撒一圈草坪灌木，把「岛缘」软化
for (let i = 0; i < 26; i++) {
  const a = (i / 26) * Math.PI * 2;
  const rr = R0 - 200 - rnd() * 160;
  prop(BUSH[Math.floor(rnd() * BUSH.length)], Math.cos(a) * rr, Math.sin(a) * rr, 0, rnd() * 360);
}

// =====================================================================
// 6) 云层（加法云板，站在台地边缘向下看就是云海）
// =====================================================================
function cloudPlane(z, radius, mat, speed) {
  // 【R690】原地水平旋转的云海圆盘：原先 4800/5000 半宽正方形旋转后角半径 6788/7071，会穿出
  // 半宽 5200 的天空盒（按 0.3°/s 约 8 秒即出界）。改为 24 边形圆盘，外接圆半径≤5150，
  // 任意旋转角度都留在天空盒内；面积与视野覆盖接近原方形且不会出现缺角。
  const poly = [];
  for (let i = 0; i < 24; i++) {
    const ang = -Math.PI + (i + 0.5) * (Math.PI * 2 / 24);
    poly.push([Math.cos(ang) * radius, Math.sin(ang) * radius]);
  }
  // 【R690】func_rotating 实机定案：只设 1(Start ON) 时默认轴走 yaw，正好绕竖直轴水平旋转；
  // 不能加 4/8（源码里 Z_AXIS=4 对应 QAngle(0,0,1)=roll，实机会绕水平轴翻滚把云板立起来）。
  // 速度负号会被 Spawn/SetTargetSpeed 的 fabs 吞掉，反向必须用 2(Reverse Direction) 位；
  // 64(Not Solid)：云层是纯视觉笔刷，不能让坠落玩家/投掷物落在云板上。故 65=1|64，反向层 67=1|2|64。
  const reverseFlag = speed < 0 ? 2 : 0;
  doc.prismEntity("func_rotating", {
    origin: `0 0 ${z}`, maxspeed: String(Math.abs(speed)), spawnflags: String(65 + reverseFlag),
  }, poly, z, z + 4, { top: mat, side: MAT.nodraw, bottom: mat });
}
// 【R355 视觉】云海抬高：原第一层在 -1600，从台地边缘看下去只剩一条灰带。
// 现在云海抬到台地之下：三关第一层分别 -480/-320/-600（仍在岛体之下、绝不参与密封）。
// 【R690】为满足旋转包络不越出 ±5200 天空盒，三层圆盘外接半径改为 5050/5150/5150（原方形半宽 4800/5000/5000）。
cloudPlane(-480 + VARIANT.cloudDz[0], 5050, MAT.cloud2, -0.22);   // 云海第一层：贴着岛体边缘的云顶（反向）
cloudPlane(-1400 + VARIANT.cloudDz[1], 5150, MAT.cloud, 0.30);    // 云海第二层（正向）
cloudPlane(-2300 + VARIANT.cloudDz[2], 5150, MAT.cloud2, 0.18);   // 云海第三层（最远，正向）

// =====================================================================
// 7) 光线与氛围
// =====================================================================
doc.entity("light_environment", {
  origin: `0 0 ${SKY_TOP - 96}`,
  angles: "0 0 0", pitch: "-38",
  _light: VARIANT.sun, _ambient: VARIANT.amb,
  _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1",
});
doc.entity("env_fog_controller", {
  origin: `0 0 2000`,
  fogcolor: VARIANT.fog, fogcolor2: VARIANT.fog, fogdir: "1 0 0",
  // 【R474 审美批】原 3400/22000/0.82 太浓，远景浮岛与云海被雾压成一片灰（用户反馈「天空偏灰」）。
  //   改成 6000/26000/0.62：近处台地完全不吃雾，35 m 外才开始起雾，远景仍保留空气透视。
  fogstart: "6000", fogend: "26000", fogmaxdensity: "0.62",
  // 【R438】nearz/fogenable2 引擎不解析，删除；fogstart 已在上方写好。
  farz: "22000", fogenable: "1",
});

// 每层台地四个方向的补光（暖白，压出石台的层次）
const lamp = (x, y, z, dist = 480) => doc.entity("light", {
  origin: `${snap(x)} ${snap(y)} ${snap(z)}`,
  _light: "255 232 196 320", _distance: String(dist), _lightHDR: "-1 -1 -1 1",
});
for (const t of TIER) {
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2 + 0.3;
    lamp(Math.cos(a) * (t.r - 200), Math.sin(a) * (t.r - 200), t.z + 128);
  }
}
lamp(0, 0, 560, 640);   // 神殿内

// =====================================================================
// 8) 出生点 / 物资 / 换关（按关卡取不同的入口高度与终点）
// =====================================================================
const SPAWN = LEVEL === 1 ? [-900, -2140, 32]
  : LEVEL === 2 ? [-900, -1640, TIER[0].z + 32]
    : [-620, -1060, TIER[1].z + 32];
const TRIG = LEVEL === 1 ? { box: [-320, 1500, TIER[0].z, 320, 1740, TIER[0].z + 192], yaw: 62 }
  : LEVEL === 2 ? { box: [-320, 1080, TIER[1].z, 320, 1260, TIER[1].z + 192], yaw: 64 }
    // 【R374 触发体落位修正】原触发体 [-160,-160]~[160,160] 正好把殿心祭坛
    // （box -96..96，z TIER[2].z..+64）整个罩在体积里，触发体中心 (0,0,296) 落在实心祭坛内部，
    // 引擎 NAV 探针吸不到同层面（最近面是祭坛顶 area 107，中心 0,0,352），
    // 实测 c3 spawn→exit 与 t1→exit 全断。改放到神殿南门前平台（y -520..-360），
    // 中心 (0,-440,296) 稳稳落在 z=288 的第三层台地面上，玩家登顶进殿必经此处。
    : { box: [-200, -520, TIER[2].z, 200, -360, TIER[2].z + 192], yaw: 70 };

doc.entity("info_player_start", {
  origin: `${snap(SPAWN[0])} ${snap(SPAWN[1])} ${snap(SPAWN[2])}`, angles: `0 ${TRIG.yaw} 0`,
});
// 【R379 M3-04】换关地标（本地一份）：trigger_changelevel 的 landmark 必须在当前图里有同名
// info_landmark，否则引擎报 "info_changelevel ... doesn't have a landmark" 并拒绝换关（R378）。
// 命名沿用老五类惯例：<战役前缀>_c<关卡>_start；目标图同名实体定落点（wheat 同款）。
const LM_BASE = NAME.replace(/_c\d+$/, "");
const LM_SELF = `${LM_BASE}_c${LEVEL}_start`;
doc.entity("info_landmark", {
  targetname: LM_SELF,
  origin: `${snap(SPAWN[0])} ${snap(SPAWN[1])} ${snap(SPAWN[2] + 64)}`,
});
for (const dx of [-64, 0, 64]) {
  doc.entity("info_survivor_position", {
    origin: `${snap(SPAWN[0] + dx)} ${snap(SPAWN[1] + 64)} ${snap(SPAWN[2])}`, angles: `0 ${TRIG.yaw} 0`,
  });
}
// 【R721】补齐 targetname="director"：gameplay_mech.nut 通过 EntFire("director","ForcePanicEvent") 放两波，
// 之前 info_director 无 targetname 会导致导演实体点不到名，两波 panic 永远不生效。
doc.entity("info_director", { targetname: "director", origin: `0 0 ${TIER[2].z + 320}`, angles: "0 0 0" });

// 【R474 修点】补播怪点：原来只有 Director 的默认刷怪，全图没有一个 info_zombie_spawn，
//   导致感染者只能在玩家附近的「可走面」上凭空出现，岛屿外环与台阶两侧这些
//   「有遮挡、有高差」的位置永远刷不出怪，战斗节奏全靠系统随机。
//   这里在三层台地各布 4 个、外环草坡 4 个，共 16 个；z 抬 8 避开与台面共面被判 void。
const ZSPAWN = [
  [1560, 0, TIER[0].z], [-1560, 0, TIER[0].z], [0, 1560, TIER[0].z], [0, -1560, TIER[0].z],
  [1080, 0, TIER[1].z], [-1080, 0, TIER[1].z], [0, 1080, TIER[1].z], [0, -1080, TIER[1].z],
  [560, 0, TIER[2].z], [-560, 0, TIER[2].z], [0, 560, TIER[2].z], [0, -560, TIER[2].z],
  [2000, -900, 0], [-2000, 900, 0], [900, 2000, 0], [-900, -2000, 0],
];
for (const [zx, zy, zz] of ZSPAWN) {
  doc.entity("info_zombie_spawn", {
    origin: `${snap(zx)} ${snap(zy)} ${snap(zz + 8)}`, angles: "0 0 0",
  });
}

// 【R364 M1-09b】出生点这箱弹药保留作起步补给（原通用 weapon_item_spawn 见 R655 修正）。
doc.entity("weapon_ammo_spawn", { origin: `${snap(SPAWN[0] - 128)} ${snap(SPAWN[1])} ${snap(SPAWN[2])}`, angles: "0 0 0", spawnflags: "2" });

// 【R655】补给审计修正 —— 与 cruise 同口径：旧版出生点 + 12 个拾取点全塞 15 项通用
// weapon_item_spawn，旧 mask 打开 item6=氧气瓶、item8=汽油罐与 FGD 无定义的 item9/10/14/15，
// 非战斗杂物稀释补给；GUN_POINTS 只重复 SMG/泵动/步枪，还在同一点双写 spawn+实体。
// 新方案：12 个已验证空地按三层台地各 4 件确定性补给；急救包 2 个（二层/顶层各 1），
// 弹药 4 个（加出生点 1 = 5，与旧版持平），管雷/燃烧瓶/药片/肾上腺素各司其职；
// 不再出现氧气瓶、汽油罐等无关任务物品。
const PICKUP_POINTS = [
  // 第一层台地外环（半径 1300–1800 的露台面）0..3
  [1500, -420, TIER[0].z], [-1500, 420, TIER[0].z], [420, 1500, TIER[0].z], [-420, -1500, TIER[0].z],
  // 第二层台地环带（半径 800–1300）4..7
  [1150, -320, TIER[1].z], [-1150, 320, TIER[1].z], [320, 1150, TIER[1].z], [-320, -1150, TIER[1].z],
  // 顶层台地（神殿外围；半径收到 420，避开 r≈600–680 的灌木环）8..11
  [420, 0, TIER[2].z], [-420, 0, TIER[2].z], [0, 420, TIER[2].z], [0, -420, TIER[2].z],
];
const SUPPLY_CLASS = {
  ammo: "weapon_ammo_spawn",
  pills: "weapon_pain_pills_spawn",
  molotov: "weapon_molotov_spawn",
  pipe_bomb: "weapon_pipe_bomb_spawn",   // 官方 FGD 类名带下划线
  first_aid: "weapon_first_aid_kit_spawn",
  adrenaline: "weapon_adrenaline_spawn",
};
const SUPPLY_PLAN = [
  // 第一层 0..3：弹药 / 药片 / 燃烧瓶 / 管雷
  "ammo", "pills", "molotov", "pipe_bomb",
  // 第二层 4..7：首个急救包 / 弹药 / 药片 / 肾上腺素
  "first_aid", "ammo", "pills", "adrenaline",
  // 顶层 8..11：弹药 / 第二个急救包 / 燃烧瓶 / 弹药
  "ammo", "first_aid", "molotov", "ammo",
];
PICKUP_POINTS.forEach(([px, py, pz], i) => {
  const kind = SUPPLY_PLAN[i % SUPPLY_PLAN.length];
  doc.entity(SUPPLY_CLASS[kind], {
    origin: `${snap(px)} ${snap(py)} ${snap(pz + 8)}`,
    angles: "0 0 0",
    // 【R655 实拍回修】Must Exist(2)：保证每件补给必生成，不被导演随机池过滤
    spawnflags: "2",
    // 【R656 实机修正】CWeaponSpawn::Spawn（itemweaponspawn.cpp:145-151）对 m_itemCount<=0
    // 的投掷物槽（管雷/燃烧瓶）加 EF_NODRAW，实体存在但模型完全隐身；显式 count=1 才可见。
    count: "1",
  });
});

// 【R655】策展枪械梯度：8 把全部用官方 wiki 明确固定刷出的 weapon_*_spawn 直生类，
// 由低到高：一层 SMG/泵动 → 二层铬霰/MP5 → 二层末 M16 → 顶层自动霰/猎枪/军用狙击。
// 【R655 实拍回修】旧 +32u 横移会让枪埋进补给堆模型里；改为显式 [dx,dy] 偏移：
// 默认 +x 104u；二层点4 因外环收边改为 -x 120u 向岛心收，点5 为 +x 120u，均经三关
// VMF 刷体碰撞 + 本层台地支撑核验，枪身与补给堆完整分离、不悬空、不越层。
const GUN_PLAN = [
  // [补给点编号, 刷枪类, 相对补给点 x 偏移, y 偏移]
  [0, "weapon_smg_spawn", 104, 0],
  [2, "weapon_pumpshotgun_spawn", 104, 0],
  [4, "weapon_shotgun_chrome_spawn", -120, 0],
  [5, "weapon_smg_mp5_spawn", 120, 0],
  [7, "weapon_rifle_spawn", 104, 0],
  [8, "weapon_autoshotgun_spawn", 104, 0],
  [10, "weapon_hunting_rifle_spawn", 104, 0],
  [11, "weapon_sniper_military_spawn", 104, 0],
];
// 【R655 实拍二次回修】weapon_*_spawn 枪械在开图无人靠近时不落地，改用真实武器实体 +
// point_template + env_entity_maker.ForceSpawn 开图强制实例化（与迷宫同链路）。
const SKYISLE_TEMPLATE_GUNS = [];
GUN_PLAN.forEach(([idx, cls, dx, dy], gi) => {
  const [px, py, pz] = PICKUP_POINTS[idx];
  const realCls = cls.replace(/_spawn$/, "");
  const nm = `skyisle_arm_${String(gi + 1).padStart(2, "0")}`;
  doc.entity(realCls, { targetname: nm, origin: `${snap(px + dx)} ${snap(py + dy)} ${snap(pz + 8)}`, angles: "0 0 0" });
  SKYISLE_TEMPLATE_GUNS.push(nm);
});
{
  const tplOrigin = `0 0 ${TIER[2].z + 32}`;
  const tplKv = { targetname: "skyisle_arm_tpl", origin: tplOrigin };
  SKYISLE_TEMPLATE_GUNS.forEach((nm, i) => { tplKv[`Template${String(i + 1).padStart(2, "0")}`] = nm; });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", { targetname: "skyisle_arm_maker", origin: tplOrigin, EntityTemplate: "skyisle_arm_tpl" });
  doc.entity("logic_auto", { origin: tplOrigin }, [
    ["OnMapSpawn", "skyisle_arm_maker", "ForceSpawn", "", "0", "-1"],
  ]);
}

const trigMap = LEVEL === 3 ? "credits" : (NEXT || "credits");
// 【R379 M3-04】出口地标：名字 = 目标图出生地标；当前图也放一份在触发体中心，
// 供引擎换算「玩家相对本地地标的偏移」（wheat_c2 的 wheat_c3_start 同款做法）。
const LM_NEXT = LEVEL === 3 ? "credits_start" : `${LM_BASE}_c${LEVEL + 1}_start`;
doc.entity("info_landmark", {
  targetname: LM_NEXT,
  origin: `${snap((TRIG.box[0] + TRIG.box[3]) / 2)} ${snap((TRIG.box[1] + TRIG.box[4]) / 2)} ${snap((TRIG.box[2] + TRIG.box[5]) / 2)}`,
});
// 【R379 关键纠错】L4D2 的换关体积实体是笔刷实体 info_changelevel，不是 trigger_changelevel；
// 后者在 L4D2 里不会被当换关体积处理（stock c1m1_hotel 全图 0 个 trigger_changelevel）。
doc.brushEntity("info_changelevel", { map: trigMap, landmark: LM_NEXT },
  [TRIG.box[0], TRIG.box[1], TRIG.box[2], TRIG.box[3], TRIG.box[4], TRIG.box[5]], MAT.trigger);

// 【R380 M3-04 关键修复】与 cruise 同因同解：Valve 官方 wiki 明确 info_changelevel 需要
// prop_door_rotating_checkpoint 在实体 spawn 时就存在（且 NAV 标 CHECKPOINT）才可能换关；
// 没有实体门框的开放平台，用官方替代法「先放一扇 checkpoint 门，OnMapSpawn 立刻 Kill」。
// 门放在触发体中心、离地即触发体底面，活不过一帧，玩家看不到；R380 样板已实测 c2→c3 真换图。
// 【R381 实机教训】与 cruise 同因：门名必须是 stock 保留名 checkpoint_entrance / checkpoint_exit，
// 自定义名会让引擎在装载阶段找不到 checkpoint、卡在 Host_NewGame 之后（90 s 仍不进图）。
// 本图的门在出口触发体内，按语义取 checkpoint_exit。
const CP_DOOR = "checkpoint_exit";
doc.entity("prop_door_rotating_checkpoint", {
  targetname: CP_DOOR,
  model: "models/props_doors/checkpoint_door_-02.mdl",
  origin: `${snap((TRIG.box[0] + TRIG.box[3]) / 2)} ${snap((TRIG.box[1] + TRIG.box[4]) / 2)} ${snap(TRIG.box[2])}`,
  angles: "0 90 0",
  spawnpos: "2",
  speed: "200",
  distance: "90",
  spawnflags: "8192",
});
doc.entity("logic_auto", { origin: "0 0 0" }, [
  ["OnMapSpawn", CP_DOOR, "Kill", "", "0", "-1"],
]);
doc.entity("light", {
  origin: `${snap((TRIG.box[0] + TRIG.box[3]) / 2)} ${snap((TRIG.box[1] + TRIG.box[4]) / 2)} ${snap(TRIG.box[5] + 96)}`,
  _light: "210 236 255 420", _distance: "560", _lightHDR: "-1 -1 -1 1",
});

// ---------------------------------------------------------------------
// VScript 随机事件层（R357 补）：logic_script 挂在顶层神殿上方，不产生几何。
// 三关共用同一份 nut，打包脚本会校验逐字节一致。
// ---------------------------------------------------------------------
doc.entity("logic_script", {
  origin: `${snap(0)} ${snap(0)} ${snap(TIER[2].z + 96)}`,
  vscripts: "urban_random",
});

// ---------------------------------------------------------------------
// R656 可玩法机关层：顶层神殿「三印朝圣」
// 设计依据（详见 reports/r656_gameplay_mechanisms.md）：
//   - 官方救援关的「阶段推进 + 明确提示 + 有限波次 + 事件后奖励」节奏；
//   - 东(420,0) -> 北(0,420) -> 西(-420,0) 三枚信标按序触发（均为已验证空地），
//     北印触发第一波 ForcePanicEvent，西印触发第二波并需原地守 5 秒；
//   - 总时限 30 秒，超时全部信标复位可重开；完成只发一次奖励且不生成阻挡几何；
//   - 三关共用同一坐标与同一份脚本字节，不改变台地/神殿/NAV 结构。
// ---------------------------------------------------------------------
const MECH_FLOOR = TIER[2].z;                 // 第三层台地顶面 288
const MECH_Z0 = MECH_FLOOR + 36;              // 玩家原点参考高度
const MECH_SEALS = [[420, 0], [0, 420], [-420, 0]];
// 音效与状态机点实体：全部悬在神殿上方，不占刷体、不影响光照曝光
// 【R700 音效同源缺陷修复】spawnflags 由 0 改 48（16 START_SILENT + 32 NOT_LOOPING 单次不循环）：
// 源码 CAmbientGeneric::ToggleSound 对非循环声音不置 m_fActive=true，因此三枚信标各触发一次 PlaySound
// 以及完成再触发都可正常逐次单播（旧 spawnflags=0 开图即循环且 m_fActive=true 反而让全部 PlaySound 失效）；
// health 才是音量（0~10），删除无效 volume 键。主题：天空岛神殿三印——激活用 level/bell_normal.wav（3.32s 神殿铜钟一击，
// 官方 Strongman.Bell 同源；RMS≈0.073 偏轻取 health=7，有效≈0.051）；三印全亮用 level/bell_impact.wav（3.32s 撞钟收束，
// 官方 Strongman.BellImpact 同源；RMS≈0.089 取 health=6，有效≈0.053；两文件 MD5/SHA 不同）；半径沿用 1100/900。
doc.entity("ambient_generic", {
  targetname: "sky_mech_alarm",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  message: "level/bell_normal.wav",
  health: "7", radius: "1100", spawnflags: "48", pitch: "100",
});
doc.entity("ambient_generic", {
  targetname: "sky_mech_bell",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  message: "level/bell_impact.wav",
  health: "6", radius: "900", spawnflags: "48", pitch: "100",
});
doc.entity("env_shake", {
  targetname: "sky_mech_shake",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0)}`,
  amplitude: "8", frequency: "75", duration: "1.4", radius: "1300", spawnflags: "1",
});
doc.entity("point_servercommand", {
  targetname: "sky_mech_cmd",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0)}`,
});
// 三枚信标灯：东印初始蓝色（当前目标），北/西印琥珀（未激活）；
// 颜色由机关 VScript 通过 NetProps 直写 m_clrRender + m_nBrightness 切换
// （不能走 Color*Value 输入：会清零 alpha 导致精灵不可见）；完成时全部变绿。
MECH_SEALS.forEach(([sx, sy], i) => {
  doc.entity("env_sprite", {
    targetname: `sky_mech_seal_${i}`,
    origin: `${snap(sx)} ${snap(sy)} ${snap(MECH_FLOOR + 104)}`,
    model: "sprites/light_glow03.vmt",
    // 【R656 修正】必须显式写 renderamt 255；rendermode 用 5(Additive) 而不是 9(WorldGlow)：
// 实机诊断证实 rm=9 时精灵实体 fx=80、无 EF_NODRAW 且颜色正确，但 PixelVisibility 路径在
// 本图开阔天空下始终不出图；Additive 直接绘制精灵面片，可见性确定。
    // 【R692 修复】rendercolor 必须写 4 分量带 alpha=255：VBSP 按字母序重排后 3 分量颜色
    //   会被 V_StringToColor32 清 alpha=0，导致信标初始不可见（VScript 改色只能作运行时双保险）。
    rendermode: "5",
    rendercolor: i === 0 ? "64 196 255 255" : "255 160 48 255",
    renderamt: "255",
    scale: "1.2", spawnflags: "1",
  });
});
// 奖励箱模板：4 件物品排在神殿南侧石板步道上（y=-300，三关均无刷体碰撞），
// 落地高度 floor+8；只有 VScript 调 sky_mech_maker.ForceSpawn 才实例化。
{
  const rewardItems = [
    // [类名, 沿 x 偏移]；AK47 + 弹药/急救/管雷（与现有 8 把枪梯度错开，作为试炼奖励）
    ["weapon_rifle_ak47", -72],
    ["weapon_ammo_spawn", -24],
    ["weapon_first_aid_kit_spawn", 24],
    ["weapon_pipe_bomb_spawn", 72],
  ];
  const tplKv = { targetname: "sky_mech_tpl", origin: `${snap(0)} ${snap(-300)} ${snap(MECH_FLOOR + 32)}` };
  rewardItems.forEach(([cls, dx], i) => {
    const nm = `sky_mech_reward_${i + 1}`;
    const kv = {
      targetname: nm,
      origin: `${snap(dx)} ${snap(-300)} ${snap(MECH_FLOOR + 8)}`,
      angles: "0 0 0",
    };
    // 补给生成器必须带 Must Exist(2)，避免被导演随机池过滤；
    // 【R656 实机修正】管雷等投掷物必须写 count=1，否则 CWeaponSpawn 加 EF_NODRAW 隐身。
    if (cls.endsWith("_spawn")) { kv.spawnflags = "2"; kv.count = "1"; }
    doc.entity(cls, kv);
    tplKv[`Template${String(i + 1).padStart(2, "0")}`] = nm;
  });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", {
    targetname: "sky_mech_maker",
    origin: `${snap(0)} ${snap(-300)} ${snap(MECH_FLOOR + 32)}`,
    EntityTemplate: "sky_mech_tpl",
  });
}
// 机关状态机挂载点；与 urban_random.nut 分属两个独立 logic_script
doc.entity("logic_script", {
  targetname: "sky_mech_script",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  vscripts: "gameplay_mech",
});

// =====================================================================
// 8b) 【R712】出口急救站 prop_health_cabinet（官方 models/props_interiors/medicalcabinet02.mdl）
// ---------------------------------------------------------------------
// 依据 R702 学习 + R712 静态/精确几何复核：三关出口触发体（info_changelevel 刷体）附近的 NAV 区带
//   CHECKPOINT(0x800)，柜子 WorldSpaceCenter 的最近 NAV 区必须落在 CK 区才会开急救包。
// 【R712 二次修正·精确棱柱】草地台地是三块 12 边形棱柱（octagon(r, phase=0.2) 后逐顶点 snap 到 16 栅格，
//   真实多边形边界比 AABB 内缩很多）；按精确多边形复核，原方案「贴北石栏」c1 在棱柱外悬空、c2 贴栏处
//   草地盒也只有极少支撑，已否决。三关最终柜位全部落在真实刷体面上：
//   c1（第一层台地 z=96）：第二层台座（r=1300）的 12 边形北侧斜面 face2：
//        顶点 (416,1232) → (-256,1280)，外法线 n=(48,672)/|…| ≈ (0.07125,0.99746)，门面朝向 yaw≈85.91°；
//        沿边取 t=0.75（面上点 (-88,1268)），origin = 面上点 + n×1u ≈ (-87.93,1269,96)；
//        柜脚站台一层草地（z=96），最近 NAV 区 CK（id21），实测 150u 内 CK 区 3 个、柜前 38u 站位同区。
//   c2（第二层台地 z=192）：第二层北水渠外壁（方盒刷体 y[1184,1200]、高 48）的南立面 y=1184：
//        origin = 面 - 1u → y=1183，x=-352（换关触发体 x[-320,320] 之外，柜 AABB x[-371,-333] 相距 13u），
//        门朝南 yaw=270，站位在渠内 CK 区 id3436（x[-400,-175]×y[1100,1175]），与静态药片点相距 670u+。
//        （c2 北侧干区 CK 小格 x[-300,150] 全在换关触发体 y[1080,1260] 内，柜/站位都会误触换图，已否决。）
//   c3（顶层神殿 z=288）：神殿东南角柱（真实刷体 x[224,288] y[-288,-224]）南面，x=256、y=-289；
//        柱宽 64、高 320 正好当背板，站位在触发体 y[-520,-360] 北侧约 60u 外，最近 NAV 区带 CK（id122）。
// 命名：c1/c2 <战役>_health_cabinet_end，c3 <战役>_health_cabinet_finale；
//   R712 裁定 HealthCount=2（天空岛三关路程短，已有 2 个静态急救包 + 守点奖励 1 包，给 2 包平衡不膨胀）。
{
  const cabHC = 2;       // 柜内急救包个数（1..4）
  const cabName = `${LM_BASE}_health_cabinet_${LEVEL === 3 ? "finale" : "end"}`;
  let cabOrg, cabYaw;
  if (LEVEL === 3) {
    // 顶层神殿东南角柱南面：刷体 y 下界 = snap(-260-32) = -288，背面贴柱 → origin = 面 + 内法线×1u = -289
    cabOrg = [snap(260), snap(-260 - 32) - 1, TIER[2].z];
    cabYaw = 270; // 门朝南（面向登顶来的玩家）
  } else if (LEVEL === 1) {
    // 第一层：贴第二层 12 边形台座北侧斜面 face2 (416,1232)→(-256,1280)
    //   沿边 0.75 处：面上点 = (416-672*0.75, 1232+48*0.75) = (-88, 1268)
    //   外法线（CCW 边右法线）= (48,672)/|(-672,48)|，origin = 面上点 + n*1u，门沿外法线朝外
    const fdx = -672, fdy = 48;                 // face2 边向量（与多边形顶点表一致）
    const flen = Math.hypot(fdx, fdy);
    const fnx = fdy / flen, fny = -fdx / flen;  // 右法线朝外
    const tt = 0.75;
    cabOrg = [
      Number((416 + fdx * tt + fnx).toFixed(2)), // -87.93
      Number((1232 + fdy * tt + fny).toFixed(2)), // 1269
      TIER[0].z,
    ];
    cabYaw = Number((Math.atan2(fny, fnx) * 180 / Math.PI).toFixed(2)); // 85.91
  } else {
    // 第二层：贴北水渠外壁南面 y=1184（= snap(rr + CANAL_HALF)，rr = r-160），origin y = 面 - 1 = 1183；
    //   x=-352 位于换关触发体 x[-320,320] 之外（柜体 AABB 与触发体保持 13u 间隙），门朝南 yaw=270
    const rr = TIER[1].r - 160;
    cabOrg = [-352, snap(rr + CANAL_HALF) - 1, TIER[1].z];
    cabYaw = 270;
  }
  doc.entity("prop_health_cabinet", {
    targetname: cabName,
    model: "models/props_interiors/medicalcabinet02.mdl",
    origin: `${cabOrg[0]} ${cabOrg[1]} ${cabOrg[2]}`,
    angles: `0 ${cabYaw} 0`,
    HealthCount: String(cabHC),
  });
  console.log(`[skyisle] 急救站：${cabName} @ (${cabOrg.join(", ")}) yaw=${cabYaw} HealthCount=${cabHC}`);
}

// =====================================================================
// 9) 写出 + 可选编译
// =====================================================================
mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(OUT, doc.toString(), "utf8");
// R357：脚本落到 <地图名>.assets，构建器会把整个 assets 目录复制进 VPK staging
{
  const nutPath = join(OUTDIR, NAME + ".assets", "scripts", "vscripts", "urban_random.nut");
  mkdirSync(dirname(nutPath), { recursive: true });
  writeFileSync(nutPath, urbanRandomNut({ seed: 407 }), "utf8");
  console.log(`[skyisle] VScript：${nutPath}`);
  // R656：三关写入逐字节一致的机关脚本；打包 staging 的同名冲突校验依赖这一点
  const mechPath = join(OUTDIR, NAME + ".assets", "scripts", "vscripts", "gameplay_mech.nut");
  writeFileSync(mechPath, skyisleMechanismNut(), "utf8");
  console.log(`[skyisle] 机关 VScript：${mechPath}`);
}
// R358：日间天空盒。R653 起只写 <NAME>.assets/materials/skybox，由构建器统一部署/打包，
// 不在生成阶段直接写真实游戏 materials 目录（真实游戏保持只读）。
// 注意：DAY_SKY_NAME 特意取 16 字符，与原来的 sky_l4d_c1_1_hdr 等长，
// 这样 BSP 实体块长度不变、BSP 体积不变，已生成的 NAV 头 offset12 仍然成立。
{
  const skyAssets = join(OUTDIR, NAME + ".assets", "materials", "skybox");
  const written = ensureSkyMaterials(skyAssets, DAY_SKY_NAME);
  console.log(`[skyisle] 天空盒：${DAY_SKY_NAME}（${written.length} 个文件）`);
}
console.log(`[skyisle] 已生成 ${OUT}（level=${LEVEL}，换关=${trigMap}）`);

if (has("--compile")) {
  const gameDir = join(GAME, "left4dead2");
  const bsp = OUT.replace(/\.vmf$/i, ".bsp");
  const run = (exe, argv, label) => {
    console.log(`[skyisle] ${label} ...`);
    const out = execFileSync(exe, argv, { encoding: "utf8", timeout: 600000, cwd: dirname(OUT) });
    console.log(String(out).split(/\r?\n/).filter((l) => l.trim()).slice(-6).join("\n"));
  };
  run(join(GAME, "bin", "vbsp.exe"), ["-game", gameDir, OUT], "vbsp");
  // 【R507b 实验】可选 VVIS++；默认仍用 Valve vvis -fast。只有显式 --vvispp 且文件存在才切换。
  const vvispp = arg("--vvispp", "");
  const vvisStock = join(GAME, "bin", "vvis.exe");
  const vvisExe = vvispp && existsSync(vvispp) ? vvispp : vvisStock;
  if (vvispp && !existsSync(vvispp)) console.log(`[skyisle] 找不到 VVIS++（${vvispp}），回退原版 vvis`);
  run(vvisExe, ["-fast", "-game", gameDir, bsp], vvisExe === vvisStock ? "vvis" : "vvis++");
  // 【R507 提速】vrad 先单跑 LDR，再用补齐器复制 HDR 块；若这张图 HDR 真有独立数据，
  // 补齐器返回非 0，回退 -both 重算，质量优先。
  run(join(GAME, "bin", "vrad.exe"), ["-fast", "-LDR", "-game", GAME, bsp], "vrad -LDR");
  try {
    execFileSync(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), "bsp_ldr_to_hdr.mjs"), "--ensure", bsp], { stdio: "pipe", timeout: 120000 });
    console.log("[skyisle] HDR 块已用 LDR 补齐（与 -both 等价）");
  } catch (e) {
    console.log("[skyisle] HDR 块与 LDR 不同，回退 vrad -both");
    run(join(GAME, "bin", "vrad.exe"), ["-fast", "-both", "-game", GAME, bsp], "vrad -both");
  }
  console.log("[skyisle] 编译完成：" + bsp);
}
