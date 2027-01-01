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
// R656：新增可玩法机关层（中央走廊应急信标守点，VScript + 官方导演 ForcePanicEvent）
import { cruiseMechanismNut } from "./lib/mechanisms.mjs";
// R358：自制海面白昼天空盒（游戏自带的 10 套天空盒全是夜/黄昏/黎明，没有白天）
import { ensureSkyMaterials, SEA_SKY_NAME } from "./lib/skybox.mjs";

const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes(k);
// 【R640】游戏根支持 --game / L4D2_GAME 覆盖，默认仍是真实安装路径；便于隔离 fake game 冷生成回归。
const GAME = resolve(arg("--game", process.env.L4D2_GAME || "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2"));

const LEVEL = Math.max(1, Math.min(3, Number(arg("--level", "1")) | 0));
const NAME = arg("--name", `all15_cruise_r354full_c${LEVEL}`);
const NEXT = arg("--next", "");
const OUTDIR = resolve(arg("--out", join("D:\\L4D2_Work\\ALL15_gen", "cruise")));
// R494：vrad 质量档（fast | final）。默认 fast，保持历史对比基线不变。
const LIGHTQ = (arg("--lightq", "fast") || "fast").toLowerCase();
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
// 【R491 试验】SKY_HALF 4000 → 9000：把天空盒墙推远，同时让海面铺到 9000，
//   使「水的几何边缘」在高机位下接近视平线，从根上消掉那条「远岸」横带。
//   注：天空盒纹理的投影尺度会随之变化，必须实拍确认天空没变形，不 OK 就退回 4000。
const SKY_TOP = 3000, SKY_HALF = 9000, SEA_Z = -96;

// 材质（全部在现有 15 图里实际用过，确定存在）
// 【R474 审美批】原来只有 8 个可见族，hullDark 一个人扛了楼梯侧帮/甲板侧面/舱壁/烟囱/
//   舷墙/管路——材质种 11–12、Top5 占比 96.2–97.6%，观感维度被这一条拖死。
//   这里按「船体 / 甲板 / 舱壁 / 天花 / 点缀」五族拆开，每族 2–3 个变体；
//   新族名全部来自 reports\r412_material_vocab.json（15 图已编译验证过的 stock 材质），
//   不引入任何新 VMT，因此不需要新增材质包，只需重新编译。
const MAT = {
  // —— 船体族（按高度分带：下层波纹板压暗、上层平板金属提亮）——
  // 【R489 A/B 结论】hull 换成 metalwall074a 后，上层建筑（同一材质）在逆光面读成褐灰色，
  //   白船变脏船，撤回 metalwall003a；hullBelly 换 metal_corrugated04a（更亮的细波纹白板），
  //   让水线以下的船壳从「脏灰」变回「白船底」。
  // 【R490】换成自造 coord2map/hull_plate（1024×512 白漆钢板：8 条水平钢板缝 + 2 道对接焊缝
  //   + 水线锈污），见 tool/r490_mats.mjs。stock 金属是竖向条纹墙板，铺 6,640 单位长必读成水泥/木板。
  hull: "coord2map/hull_plate",            // 上层船体（Z_D2 以上）
  hullBelly: "coord2map/hull_plate",       // 下层船体（Z_D2 以下）
  hullDark: "metal/metal_corrugated03a",   // 楼梯侧帮 / 舷墙 / 烟囱 / 管路
  // —— 甲板族（三层各不同，避免「整船一个地面」）——
  // 【R475】露天木甲板换自绘「湿甲板」：贴图是本工程程序化生成的 coord2map/deck_wet，
  //   自带 $phong 高光 + $envmap env_cubemap 反射（见 tool/gen-textures.mjs 的 VMT_EXTRA），
  //   站着不动也能看到水膜反光的横向亮带，而不是一张干燥木纹。
  deck: "coord2map/deck_wet",              // 露天甲板木铺板（湿面，带反射）
  deckWalk: "metal/metalfloor001a",        // 露天甲板中段服务走道（金属防滑板）
  floorCabin: "concrete/blend_sidewalk_01",// 二层客舱层地面
  floorPromenade: "concrete/concrete_floor_01", // 三层散步层地面
  floor: "concrete/blacktop_ext_02",       // 保留：备用沥青面
  holdFloor: "concrete/concrete_floor_01", // 货舱主地面
  floorPatch: "concrete/concrete_ext_08",  // 货舱地面补丁带（打破一大片同色）
  // —— 舱壁族（货舱湿区 / 走廊 / 客舱 / 大楼梯厅 四级）——
  wall: "coord2map/fabric_cloth",          // 【R475】客舱隔墙改织物软包（原粉刷白），舱内不再是「白盒子」
  wallCorridor: "concrete/cinderwall02",   // 走廊与公共区（煤渣砖墙，粗粝）
  wallHold: "coord2map/rust_metal",         // 【R475】货舱舱壁改自绘锈蚀金属（灰钢底 + 橙锈斑），原湿污混凝土
  wallAlt: "metal/metal_corrugated04a",    // 餐厅侧金属板
  wallHall: "metal/metalwall074a",         // 大楼梯厅围壁（竖纹金属，反光更强）
  // —— 天花族 ——
  ceil: "metal/ceiling_white01",           // 客舱/餐厅白顶
  ceilHold: "metal/ceiling_grey01",        // 货舱天花（灰顶，压暗）
  // —— 点缀族（只做小面积焦点，不参与大面积铺装）——
  accentRed: "coord2map/barn_red",         // 烟囱红环带 / 视觉焦点
  hazard: "coord2map/hazard_stripe",        // 【R475】舱口围沿/舷梯端头改自绘黄黑警示条（45° 斜条带磨损）
  glass: "glass/urban_glass_03",           // 舰桥窗带
  // —— 工具材质 ——
  sky: "TOOLS/TOOLSSKYBOX",
  nodraw: "TOOLS/TOOLSNODRAW",
  trigger: "TOOLS/TOOLSTRIGGER",
  water: "coord2map/ocean_deep",
  seaHaze: "coord2map/sea_haze",   // 【R487】已停用（材质已撤，USE_SEA_HAZE=false）
  seaGrad: "coord2map/sea_gradient", // 【R490】海天地平渐变墙（Unlit，4×256 竖版渐变）

};

// R358：换成自制海面白昼天空盒。SEA_SKY_NAME 特意取 16 字符，
// 与原来的 sky_l4d_c1_2_hdr 等长 → BSP 实体块长度不变 → 已生成的 NAV 头 offset12 仍成立。
// 【R480 结论】自制天空盒在 HDR 下解码失真：贴图是 BGR888，但 sky 着色器按 HDR 方式取样，
// 实拍是「整片灰白 + 地平线纯白」，与色标（198/212/224）完全对不上。官方天空盒有现成的
// HDR 六面（含云、霞光、太阳光晕），直接把 skyname 换回官方白天天空即可，且 16 字符等长，
// BSP 实体块长度不变（NAV 头 offset12 记录的 BSP 长度仍成立）。
const SKY_NAME = "sky_l4d_c1_2_hdr";
const doc = new VmfDoc({ skyname: SKY_NAME, mapName: NAME });
const box = (x0, y0, z0, x1, y1, z1, mats) => doc.box(snap(x0), snap(y0), snap(z0), snap(x1), snap(y1), snap(z1), mats);
const WALL = (m = MAT.wall) => ({ top: m, side: m, bottom: m });
// 【R489】船壳专用：把贴图 U/V 对调 90°。金属墙板的条纹默认沿竖直方向，铺到船壳这种
//   6000 单位长的水平大面上就成了「一根根竖条」，实拍被读成水泥墙/木板。对调后条纹水平，
//   正面读作钢板列（strake），是现实中船壳最显眼的特征。只改贴图方向，笔刷数不变。
const WALLH = (m = MAT.hull) => ({ top: m, side: m, bottom: m, uv: 0.75 });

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
// 【R487 海天线】原来只铺到 ±3600，而天空盒墙内表面在 ±4000：S2 机位（y=−1500 朝 −y）
//   看到的是「水的几何边缘」在 2100 单位处硬切，后面还露着一条 400 单位的天空盒墙，
//   所以海天线不是一条地平线，而是一条板子边缘的剪影，像素采样亮度差达 120 级。
//   铺到 ±4000（与墙内表面齐平、不穿墙）后，水面直接接到天空盒墙脚，边缘被推到 2500 单位，
//   且不再有「墙底漏出」的那一段。
const SEA_HALF = 9000;   // 【R491 试验】4000 → 9000，与 SKY_HALF 同步推远
const USE_SEA_HAZE = false;   // 【R489】雾带面片停用（材质已撤，见下方注释）
box(-SEA_HALF, -SEA_HALF, SEA_Z - 16, SEA_HALF, SEA_HALF, SEA_Z, { top: MAT.water, side: MAT.water, bottom: MAT.nodraw });

// 【R490 M1 海天线·几何法】R489 已证明两条材质/雾的路都不通：
//   env_fog_controller 不作用 Water（跳变 61→72）、Water 自带 $fogenable 是整片洗色（近水也变 165 灰）。
//   这里换几何：在水缘内侧 3904~3920 立一圈 370 单位高的 UnlitGeneric 渐变墙，
//   贴图 coord2map/sea_gradient 的下沿取「贴着地平线的水色 (61,104,108)」、上沿取「贴着地平线的
//   天色 (176,165,140)」，中间按实拍曲线插值 → 原来 61 级的刀切被摊成 370 单位（约 40~50 px）的过渡。
//   为什么放 3904 而不是 4000：不能穿进天空盒墙内表面（±4000），留 80 单位余量防 z-fighting。
//   uv：贴图 256 px 高、墙高 370 → 比例 370/256=1.445，正好把整条渐变铺满一次，不重复。
const USE_SEA_GRAD = false;  // 【R491e 试验】关掉渐变墙，让水直接接天空盒
if (USE_SEA_GRAD) {
  const GRAD_Z0 = SEA_Z - 14, GRAD_Z1 = SEA_Z + 356;       // 下沿比水面低 14，防缝隙露天空盒（r490f 试过 140：远岸淡了但跳变 13.2→25.4，退回 356）
  // uv 语义实测：scale = 每 texel 多少单位 → 一张 256px 贴图铺 256*uv 单位。
  // 可见带高 452（水线 -96 到墙顶 356），所以 uv=452/256=1.766，一张贴图正好铺满一次。
  const GRAD_UV = (GRAD_Z1 - GRAD_Z0 + 14) / 256;
  // v 偏移：让「贴图第 0 行（水色）」落在水线 SEA_Z=−96 上 → 偏移 = 96/uv ≈ 54.4 texel。
  //   正负号在 VMF 里的约定不确定，所以南/北两墙一次用 +/− 两个值做判别试验（S2 看南、S6 看北）。
  const GRAD_VSH = (0 - GRAD_Z0) / GRAD_UV;
  const GRS = { top: MAT.nodraw, side: MAT.seaGrad, bottom: MAT.nodraw, uv: GRAD_UV, vshift: +GRAD_VSH };  // 四面统一（实测 + 号对齐水线）  // 四面统一（实测 + 号对齐水线）
  
  const R0 = SEA_HALF - 96, R1 = SEA_HALF - 80;
  box(-R1, -R1, GRAD_Z0, R1, -R0, GRAD_Z1, GRS);             // 南（+
  box(-R1, R0, GRAD_Z0, R1, R1, GRAD_Z1, GRS);                // 北（+（r490c 实测：− 号会露一条硬边，+ 号才是对齐的）
  box(-R1, -R0, GRAD_Z0, -R0, R0, GRAD_Z1, GRS);              // 西（+
  box(R0, -R0, GRAD_Z0, R1, R0, GRAD_Z1, GRS);                // 东（+
}

// 【R487 海天雾带 → R489 停用】
//   4 面渐变半透明面片挡在 3600~4000 那圈，R487 三次实拍（particle_noisesphere / effects/blood）
//   都没形成想要过渡带；R488 又把探针材质清掉，留下的一圈 func_brush 直接变成粉紫棋盘。
//   这里整段停用，等真正有可用的半透明载体再恢复（保留常量，便于回滚）。
const HAZE_Z0 = SEA_Z - 60, HAZE_Z1 = SEA_Z + 280;
const HAZE_UV = 1 / (HAZE_Z1 - HAZE_Z0);
if (USE_SEA_HAZE) {
  doc.brushEntityMulti("func_brush", {}, [
    [-3608, -3608, HAZE_Z0, -3600, 3600, HAZE_Z1],
    [3600, -3608, HAZE_Z0, 3608, 3600, HAZE_Z1],
    [-3608, -3608, HAZE_Z0, 3600, -3600, HAZE_Z1],
    [-3608, 3600, HAZE_Z0, 3600, 3608, HAZE_Z1],
  ], MAT.seaHaze, null, HAZE_UV);
}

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
// 【R474 审美批】两舷与首尾端壁按 z = Z_D2 分上下两带：下带（货舱段）用波纹板
//   吃更多阴影把舱内压暗，上带（客舱以上）用平板金属接天光。同一船壳出现两种金属，
//   是「材质语言」最省事的一步——不新增几何体积，只是把整块墙拆成上下两块。
box(L0, -W, ZBOT, L1, -W + 24, Z_D2, WALLH(MAT.hullBelly));
box(L0, W - 24, ZBOT, L1, W, Z_D2, WALLH(MAT.hullBelly));
box(L0, -W, Z_D2, L1, -W + 24, Z_D3, WALLH(MAT.hull));
box(L0, W - 24, Z_D2, L1, W, Z_D3, WALLH(MAT.hull));
box(L0, -W, ZBOT, L0 + 24, W, Z_D2, WALLH(MAT.hullBelly));
box(L1 - 24, -W, ZBOT, L1, W, Z_D2, WALLH(MAT.hullBelly));
box(L0, -W, Z_D2, L0 + 24, W, Z_D3, WALLH(MAT.hull));
box(L1 - 24, -W, Z_D2, L1, W, Z_D3, WALLH(MAT.hull));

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
// c2：餐厅→二层(x≈−900)、二层→三层(x≈100)、三层→露天(x≈1330)
// c3：二层? →三层(x≈400)、三层→露天(x≈1100)  （c3 从露天甲板起，向上到舰桥）
// 【R715】c2 的三层→露天洞口从 [1180,1660] 前移到 [1080,1560]：原洞口顶边到 1660，
//   而上层建筑（x=1700 起）前只剩 36u 甲板条，NAV 无落点，候选 B 出口墙/急救柜站位（x=1647）
//   无法成立；前移 100u 后洞顶到 1560，三关在 x=1560..1696 都有同宽 140u 的出口前厅甲板。
const HOLES = {
  d1: LEVEL === 1 ? [-640, -160, -320, 320] : LEVEL === 2 ? [-960, -440, -320, 320] : [-960, -440, -320, 320],
  d2: LEVEL === 1 ? [320, 800, -320, 320] : LEVEL === 2 ? [60, 560, -320, 320] : [368, 800, -320, 320],
  d3: LEVEL === 1 ? [680, 1160, -600, -240] : LEVEL === 2 ? [1080, 1560, -600, -240] : [1080, 1560, -600, -240],
};
// 【R362 修正】三层甲板的底面原本是 MAT.nodraw —— 从下层舱室抬头能直接看穿整条船、
//   看到天空，等于舱室没有天花板（c2 餐厅实拍里头顶是一片蓝）。底面是「下层房间的天花」，
//   必须给可见材质；`ceil`（金属白顶）与舰桥顶底面已在用的材质一致。
// 【R474 审美批】三层甲板各给不同地面与天花：二层客舱走浅色人行道砖、三层散步层用
//   混凝土、货舱天花从白顶换成灰顶（原先三块板共用 floor/ceil 两个材质，是 Top5 偏高的主因）。
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D1, [HOLES.d1], { top: MAT.floorCabin, side: MAT.hullDark, bottom: MAT.ceilHold });
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D2, [HOLES.d2], { top: MAT.floorPromenade, side: MAT.hullDark, bottom: MAT.ceil });
// 露天甲板：顶面木铺板；船尾另开一个下行口（出生点在甲板上，先下到二层，再向前推进）
const D3_HOLES = [HOLES.d3];
const STERN_HATCH = [-2320, -1860, -320, 320];
if (LEVEL === 1) D3_HOLES.push(STERN_HATCH);
slabHoles(L0 + 24, L1 - 24, -W + 24, W - 24, Z_D3, D3_HOLES, { top: MAT.deck, side: MAT.hullDark, bottom: MAT.ceil });
// 船尾舱口围沿：爬下楼梯前先看到一圈 32 高的护边
if (LEVEL === 1) {
  doc.beginDetail();
  const [hx0, hx1, hy0, hy1] = STERN_HATCH;
  box(hx0 - 16, hy0 - 16, Z_D3, hx1 + 16, hy0, Z_D3 + 32, WALL(MAT.hazard));
  box(hx0 - 16, hy1, Z_D3, hx1 + 16, hy1 + 16, Z_D3 + 32, WALL(MAT.hazard));
  box(hx0 - 16, hy0, Z_D3, hx0, hy1, Z_D3 + 32, WALL(MAT.hazard));
  box(hx1, hy0, Z_D3, hx1 + 16, hy1, Z_D3 + 32, WALL(MAT.hazard));
  doc.endDetail();
}

// 舷墙（装饰，不承担密封）
// 【R493】舷墙扶手系统重做：R492 人眼机位实拍暴露「一排白细杆 = 一堆白棍子」。
//   三个改动：
//   ① 立柱间距 128 → 96（密一倍半），柱身收窄到 12u，材质统一深钢（rust_metal）——
//      白柱是「白棍感」的主因，深柱反而把白舷墙衬出层次；
//   ② 扶手由 8×12 的扁条改成 12×16 的方管，换深色，并在下方 88 高处补一道细中横杆；
//   ③ 舷墙顶面压一条外挑 8u 的深色压顶，给出横向的暗缝——原来舷墙顶是纯白一条线。
doc.beginDetail();
box(L0 + 24, -W + 24, Z_D3, L1 - 24, -W + 88, Z_D3 + 48, WALL(MAT.wallAlt));
box(L0 + 24, W - 88, Z_D3, L1 - 24, W - 24, Z_D3 + 48, WALL(MAT.wallAlt));
box(L0 + 24, -W + 88, Z_D3, L0 + 88, W - 88, Z_D3 + 48, WALL(MAT.wallAlt));
box(L1 - 88, -W + 88, Z_D3, L1 - 24, W - 88, Z_D3 + 48, WALL(MAT.wallAlt));
for (let x = L0 + 96; x < L1 - 96; x += 96) {
  // 立柱统一深钢：不再按三档轮换，避免与扶手、压顶抢同一处颜色
  box(x - 6, -W + 56, Z_D3 + 48, x + 6, -W + 72, Z_D3 + 128, WALL(MAT.wallHold));
  box(x - 6, W - 72, Z_D3 + 48, x + 6, W - 56, Z_D3 + 128, WALL(MAT.wallHold));
}
// 扶手方管（12×16）+ 中横杆（8×8）：两道横线让栏杆有「上密下疏」的真实比例
box(L0 + 96, -W + 58, Z_D3 + 128, L1 - 96, -W + 70, Z_D3 + 144, WALL(MAT.wallHold));
box(L0 + 96, W - 70, Z_D3 + 128, L1 - 96, W - 58, Z_D3 + 144, WALL(MAT.wallHold));
box(L0 + 96, -W + 60, Z_D3 + 84, L1 - 96, -W + 68, Z_D3 + 92, WALL(MAT.wallHold));
box(L0 + 96, W - 68, Z_D3 + 84, L1 - 96, W - 60, Z_D3 + 92, WALL(MAT.wallHold));
// 舷墙压顶：沿两侧长边，外挑到 -W+16..-W+96，给出横向暗缝
box(L0 + 24, -W + 16, Z_D3 + 48, L1 - 24, -W + 96, Z_D3 + 58, WALL(MAT.wallHold));
box(L0 + 24, W - 96, Z_D3 + 48, L1 - 24, W - 16, Z_D3 + 58, WALL(MAT.wallHold));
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
    // 【R474 审美批】踏板换金属防滑板（metalfloor001a）：既写实（船舱楼梯就是钢板），
    //   也把原来吃在 hullDark 上的 ~300 个面分散出去，Top5 占比随之下降。
    //   逐级与波纹板交替，读起来像「钢板+花纹板」混铺，不是一段纯色梯。
    box(xa, y - width / 2, z0, xb, y + width / 2, z0 + (i + 1) * 16, WALL(i % 2 ? MAT.deckWalk : MAT.hullBelly));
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
  stairsToHole(HOLES.d3, -420, Z_D2, Z_D3, 288);    // 三层 → 露天甲板（R715 洞口前移为 1080..1560）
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
    // 【R715 修 wallY 门楣 Bug】旧版把门楣写成 z0..z0+128（反而封住地面 128u），
    //   与 wallX 的 z0+128..z1 相反，导致 c3 舰桥两舷门在 VMF 里被实心封死；此处按 wallX 口径修正。
    box(xA, y, z0 + 128, xB, y + T, z1, WALL(m));
  }
  for (const [a, b] of segs) box(a, y, z0, b, y + T, z1, WALL(m));
}

// ---- c1：船尾（货舱 + 客舱 + 散步甲板） ----
if (LEVEL === 1) {
  // 货舱横隔舱（留两处通行口）—— R474：货舱段换湿污混凝土，和走廊的煤渣砖墙分开
  wallX(-1600, -W + 24, W - 24, Z_HOLD, Z_D1, [[-480, -320], [320, 480]], MAT.wallHold);
  // 客舱区纵舱壁（中央走廊 128 宽，door 开间按纵深给）—— R474：走廊两道换煤渣砖
  wallY(-64, -160, 2400, Z_D1, Z_D2, [[-120, 0], [320, 440], [900, 1020]], MAT.wallCorridor);
  wallY(64, -160, 2400, Z_D1, Z_D2, [[160, 280], [600, 720], [1400, 1520]], MAT.wallCorridor);
  // 客舱横舱壁：两侧各若干间（R474：左舷客舱保留粉刷白，右舷换煤渣砖，一间间读得出边界）
  for (const x of [-160, 240, 640, 1040, 1440, 1840]) {
    wallX(x, -W + 24, -64, Z_D1, Z_D2, [[-592, -464]], MAT.wall);
    wallX(x, 80, W - 24, Z_D1, Z_D2, [[464, 592]], MAT.wallCorridor);
  }
}

// ---- c2：中段（餐厅 + 头等舱走廊 + 大楼梯厅） ----
if (LEVEL === 2) {
  // 餐厅后壁（留中央大门洞）—— R474：餐厅后壁也是货舱隔舱，同用湿污混凝土
  wallX(-900, -W + 24, W - 24, Z_HOLD, Z_D1, [[-240, 240]], MAT.wallHold);
  // 餐厅两侧纵向隔断（把大厅收成 2/3 宽，剩下一段走道）
  wallY(-560, -2400, -900, Z_HOLD, Z_D1, [[-2200, -2080], [-1500, -1380]], MAT.wallAlt);
  wallY(560, -2400, -900, Z_HOLD, Z_D1, [[-2000, -1880]], MAT.wallAlt);
  // 头等舱走廊纵舱壁 —— R474：换煤渣砖，和餐厅金属板拉开对比
  wallY(-96, -1200, 700, Z_D1, Z_D2, [[-800, -680], [-200, -80], [300, 420]], MAT.wallCorridor);
  wallY(96, -1200, 700, Z_D1, Z_D2, [[-500, -380], [0, 120]], MAT.wallCorridor);
  // 大楼梯厅围壁（三层）—— R474：换竖纹金属，楼梯口成为这一关的高光面
  wallX(-200, -W + 24, W - 24, Z_D2, Z_D3, [[-96, 96]], MAT.wallHall);
  wallX(700, -W + 24, W - 24, Z_D2, Z_D3, [[-96, 96], [400, 520]], MAT.wallHall);
}

// ---- c3：船首（货舱通道 + 舰桥） ----
if (LEVEL === 3) {
  wallX(-900, -W + 24, W - 24, Z_HOLD, Z_D1, [[-320, 320]], MAT.wallHold);
  // 二层到三层的通道隔墙 —— R474：一舷煤渣砖、一舷粉刷白，走廊两侧不再是一整片同色
  wallY(-64, -160, 2400, Z_D1, Z_D2, [[200, 320], [800, 920]], MAT.wallCorridor);
  wallY(64, -160, 2400, Z_D1, Z_D2, [[400, 520], [1200, 1320]], MAT.wall);
}

// =====================================================================
// 5) 舰桥（只有 c3：露天甲板上再抬一层 640..880）
// =====================================================================
if (LEVEL === 3) {
  // 【R474 审美批】舰桥是整条船的「远景剪影锚点」（weenie）：
  //   ① 顶从 880 抬到 920，四壁同步长高（不抬壁只抬顶会留 40u 缝、直接漏天空盒）；
  //   ② 两侧围壁外加一条 720–800 的玻璃窗带（8u 薄板贴外墙，进 func_detail，不影响 NAV）；
  //   ③ 屋顶向两舷外挑 80u 做「驾驶台两翼」，远看能读出扁平的桥楼轮廓，不是一根方柱。
  const ZBR = Z_ROOF + 40;                      // 920 舰桥顶
  // 舰桥四壁（前壁留两扇窗洞，实际用门洞形式做乘员通道）
  // R474：前后两壁一深一亮（前壁仍是 hullDark，后壁换 wallAlt），桥楼不只是个灰盒子
  wallX(0, -W + 24, W - 24, Z_D3, ZBR, [[-96, 96]], MAT.hullDark);
  wallX(640, -W + 24, W - 24, Z_D3, ZBR, [[-96, 96]], MAT.wallAlt);
  wallY(-320, 0, 640, Z_D3, ZBR, [[200, 400]], MAT.hullDark);
  wallY(320, 0, 640, Z_D3, ZBR, [[200, 400]], MAT.hullDark);
  doc.beginDetail();
  // 玻璃窗带：左舷贴在 −320 墙的外侧（墙占 −320..−304），右舷贴在 336 之外
  box(0, -328, Z_D3 + 80, 640, -320, Z_D3 + 160, { top: MAT.glass, side: MAT.glass, bottom: MAT.glass });
  box(0, 336, Z_D3 + 80, 640, 344, Z_D3 + 160, { top: MAT.glass, side: MAT.glass, bottom: MAT.glass });
  doc.endDetail();
  // 屋顶整体外挑：x −96..736、y ±400，形成桥楼两翼的扁平剪影
  box(-96, -400, ZBR, 736, 400, ZBR + T, { top: MAT.hull, side: MAT.hullDark, bottom: MAT.ceil });
}

// =====================================================================
// 6) 烟囱（4 座八角柱，露天甲板之上的视觉锚点）
// =====================================================================
// 【R474 审美批】烟囱群是全图最远的剪影（露天甲板到海平线约 16,000u 可见）：
//   半径 96 → 120、顶 1200 → 1280，并在 900–960 套一圈红漆环带。
//   尺寸判定用的是「可见距离 ≤ 10×高度」这条经验：烟囱高度 640u，16000u 视距下靠
//   不是靠细节而是靠**轮廓比例**被认出，所以做粗 24u、做高 80u、加一条高饱和色带。
doc.beginDetail();
const STACK_R = 120;                 // 烟囱半径（原 96）
const STACK_TOP = Z_ROOF + 400;      // 烟囱顶 1280（原 Z_ROOF+320=1200）
// 【R491】烟囱 x 位置收成一处常量。R489/R490 时这里、7g 天窗跳过、8) 道具跳过各写了一份，
//   c3 用 [-1800,-1040] 两根全落在船尾一侧，上层建筑读成「一边重」。
//   本轮 c3 改成三根 [-1600,-800,800]，跨过中线分布；c1/c2 仍四根。
const STACK_X_ALL = LEVEL === 3 ? [-1600, -800, 800] : [-1600, -800, 0, 800];
for (const x of STACK_X_ALL) {
  const poly = [];
  const band = [];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    poly.push([Math.round((x + Math.cos(a) * STACK_R) / 8) * 8, Math.round((Math.sin(a) * STACK_R) / 8) * 8]);
    // 红环带比烟囱宽 4u，避免和烟囱侧面共面造成 z-fighting
    band.push([Math.round((x + Math.cos(a) * (STACK_R + 4)) / 8) * 8, Math.round((Math.sin(a) * (STACK_R + 4)) / 8) * 8]);
  }
  doc.prism(poly, Z_D3, STACK_TOP, { top: MAT.hullDark, side: MAT.hullDark, bottom: MAT.hullDark });
  // 红漆环带：只承担「一条横向色带」的视觉功能，整船的高饱和暖色控制在这一处
  doc.prism(band, 900, 960, { top: MAT.accentRed, side: MAT.accentRed, bottom: MAT.accentRed });
  // 【R493】顶部黑环 + 罩沿：R492 的人眼机位实拍暴露「四根等径亮白圆柱 = 四个大铁罐」。
  //   真邮轮的烟囱顶部一定是深色（积碳 + 排气口），所以：
  //   ① 最上 64u 套一段深钢（rust_metal，暗且带锈，正好是烟熏火燎的样子）；
  //   ② 再压一圈外扩 16u、厚 20u 的罩沿，轮廓上多一个台阶，远看不再是四根光柱；
  //   ③ 罩顶面是深色圆盘，俯视时读作「封口」，不再露亮白顶。
  const capA = [];   // 黑环（比烟囱粗 8u）
  const capB = [];   // 罩沿（比烟囱粗 16u）
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    capA.push([Math.round((x + Math.cos(a) * (STACK_R + 8)) / 8) * 8, Math.round((Math.sin(a) * (STACK_R + 8)) / 8) * 8]);
    capB.push([Math.round((x + Math.cos(a) * (STACK_R + 16)) / 8) * 8, Math.round((Math.sin(a) * (STACK_R + 16)) / 8) * 8]);
  }
  doc.prism(capA, STACK_TOP - 64, STACK_TOP + 4, { top: MAT.wallHold, side: MAT.wallHold, bottom: MAT.wallHold });
  doc.prism(capB, STACK_TOP - 8, STACK_TOP + 20, { top: MAT.wallHold, side: MAT.wallHold, bottom: MAT.wallHold });
  // 【R491】烟囱顶汽笛组 + 侧挂蒸汽管：剪影多三根细竖线和一根折管，
  //   远看不改比例、近看有机械感；白色汽笛是深色烟囱顶上唯一的亮点。
  for (const dx of [-56, -28, 0]) {
    box(x + dx - 6, -14, STACK_TOP, x + dx + 6, 14, STACK_TOP + 72, WALL(MAT.ceil));
  }
  // 【R493】罩顶两根深色排气短管：把「一整块深色圆盘」打散，俯视也有结构
  box(x + 30, -22, STACK_TOP + 20, x + 62, 10, STACK_TOP + 56, WALL(MAT.hullDark));
  box(x - 62, -10, STACK_TOP + 20, x - 30, 22, STACK_TOP + 48, WALL(MAT.hullDark));
  box(x + 62, -10, 980, x + 78, 10, STACK_TOP - 40, WALL(MAT.hullDark));
  box(x + 62, -10, STACK_TOP - 56, x + 104, 10, STACK_TOP - 40, WALL(MAT.hullDark));
}
doc.endDetail();

// =====================================================================
// 7) R488 外部补强：加长首尾 + 分层上层建筑 + 舷侧窗带 + 救生艇
// =====================================================================
// 【R488 用户诉求】「船太过简陋了。可以更大，更有细节，结构更复杂一点」。
//   实拍（D:\L4D2_Work\shots\r487_final\frames\S3_aerial.png）暴露三处问题：
//   ① 首尾都是直角切断的方块，远看像驳船不像邮轮；
//   ② 舷侧从水线到甲板是一整片带横纹的白墙，一个窗都没有，读不出「客船」；
//   ③ 露天甲板以上只有 4 根烟囱，没有上层建筑层次，剪影单薄。
//   本节只加「外部可见体量」，全部 world 刷体、不进 func_detail：
//   内部 5,120 长的舱室、楼梯洞、楼梯走线、NAV 全部不动，避免再破一次 NAV offset。
//   首尾各外扩约 600~800u（总长 5,120 → 6,640），排水体不加深，吃水线仍是 −96。
const BOW_TIP = 3400;      // 船首尖端 x（原 2560，外扩 840）
const STERN_TIP = -3240;   // 船尾横梁 x（原 −2560，外扩 680）

/**
 * 把多边形点序统一成「逆时针」。
 * R488b 踩过的坑：手写 prism 多边形时 +y 舷那条写成了顺时针，
 * 面法线全部朝内，VBSP 报 `Brush 1733: no visible sides on brush`，
 * 游戏端表现为 `Host_EndGame: Map coordinate extents are too large!!`（不是坐标真超界）。
 * 所以本节所有 prism 一律过一遍 ccw()，从根上断掉这个复发路径。
 */
function ccw(pts) {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return a > 0 ? pts : pts.slice().reverse();
}

doc.beginDetail();

// ---- 7a) 船首：锥形艏部 + 艏楼舷墙 + 锚 + 艏旗杆 ----
// 用 prism 做平面收窄：底宽 ±768，收到 3400 处一个点，避免一节节的台阶感。
const BOW_PLAN = ccw([
  [L1, -W], [3300, -470], [BOW_TIP, 0], [3300, 470], [L1, W],
]);
doc.prism(BOW_PLAN, ZBOT, Z_D2, { top: MAT.hullBelly, side: MAT.hullBelly, bottom: MAT.hullDark });
doc.prism(BOW_PLAN, Z_D2, Z_D3, { top: MAT.deck, side: MAT.hull, bottom: MAT.hullBelly });
// 艏楼舷墙：沿两条斜边各贴一条 64 高的薄板（薄板用 prism，才能跟着斜边走）
doc.prism(ccw([[L1, -W - 6], [3300, -476], [3300, -460], [L1, -W + 6]]), Z_D3, Z_D3 + 64, { top: MAT.hullDark, side: MAT.hullDark, bottom: MAT.hullDark });
doc.prism(ccw([[L1, W - 6], [3300, 460], [3300, 476], [L1, W + 6]]), Z_D3, Z_D3 + 64, { top: MAT.hullDark, side: MAT.hullDark, bottom: MAT.hullDark });
// 锚：两舷各一块深色「锚舱板」+ 一个外凸锚体（远看是船头那两个黑点，剪影不再是一条光板）
for (const s of [-1, 1]) {
  box(2760, s * (W + 6), 320, 2960, s * W, 480, WALL(MAT.hullDark));
  box(2800, s * (W + 14), 352, 2864, s * (W + 30), 440, WALL(MAT.accentRed));
}
// 艏旗杆：细柱 + 一根横杆（船头多一根竖线，俯视图里能读出「船首」）
box(3180, -16, Z_D3, 3212, 16, Z_D3 + 260, WALL(MAT.ceil));
box(3180, -110, Z_D3 + 210, 3212, 110, Z_D3 + 224, WALL(MAT.ceil));

// ---- 7b) 船尾：方形横梁 + 外挑平台 + 尾泳池 ----
box(STERN_TIP, -640, ZBOT, L0, 640, Z_D2, { top: MAT.hullBelly, side: MAT.hullBelly, bottom: MAT.hullDark });
box(STERN_TIP, -640, Z_D2, L0, 640, Z_D3, { top: MAT.deck, side: MAT.hull, bottom: MAT.hullBelly });
// 尾封板（比船体再凸 16，远看能读出一条竖向收口线，不是一块平贴的墙）
box(STERN_TIP - 16, -640, -128, STERN_TIP, 640, Z_D3, { top: MAT.hullDark, side: MAT.accentRed, bottom: MAT.hullDark });
// 尾泳池：一圈 48 高的池沿 + 池底水面（水面用海面同款 Water 材质，反光一致）
const POOL = [-3120, -2700, -300, 300];
box(POOL[0] - 24, POOL[2] - 24, Z_D3, POOL[1] + 24, POOL[2], Z_D3 + 48, WALL(MAT.deckWalk));
box(POOL[0] - 24, POOL[3], Z_D3, POOL[1] + 24, POOL[3] + 24, Z_D3 + 48, WALL(MAT.deckWalk));
box(POOL[0] - 24, POOL[2], Z_D3, POOL[0], POOL[3], Z_D3 + 48, WALL(MAT.deckWalk));
box(POOL[1], POOL[2], Z_D3, POOL[1] + 24, POOL[3], Z_D3 + 48, WALL(MAT.deckWalk));
box(POOL[0], POOL[2], Z_D3 - 8, POOL[1], POOL[3], Z_D3 - 4, { top: MAT.water, side: MAT.water, bottom: MAT.nodraw });
// 尾泳池栏杆：沿池沿外缘一根根立柱 + 一条白色横杆，远看是一圈细线，近看有结构
for (let x = POOL[0] - 24; x <= POOL[1] + 24; x += 96) {
  box(x - 4, POOL[2] - 28, Z_D3 + 48, x + 4, POOL[2] - 20, Z_D3 + 112, WALL(MAT.ceil));
  box(x - 4, POOL[3] + 20, Z_D3 + 48, x + 4, POOL[3] + 28, Z_D3 + 112, WALL(MAT.ceil));
}
box(POOL[0] - 28, POOL[2] - 28, Z_D3 + 104, POOL[1] + 28, POOL[2] - 20, Z_D3 + 114, WALL(MAT.ceil));
box(POOL[0] - 28, POOL[3] + 20, Z_D3 + 104, POOL[1] + 28, POOL[3] + 28, Z_D3 + 114, WALL(MAT.ceil));
// 尾跳板（swim platform）+ 船名牌：船尾不再是光板一块
box(STERN_TIP - 72, -360, 528, STERN_TIP, 360, 560, { top: MAT.deckWalk, side: MAT.hullDark, bottom: MAT.hullDark });
box(STERN_TIP - 16, -220, 470, STERN_TIP - 8, 220, 510, WALL(MAT.ceil));

// ---- 7c) 艏部直升机甲板：深色圆角方台 + 白色 H ----
box(2680, -280, Z_D3, 3160, 280, Z_D3 + 12, { top: MAT.deckWalk, side: MAT.hullDark, bottom: MAT.hullDark });
box(2860, -200, Z_D3 + 12, 2980, -160, Z_D3 + 16, WALL(MAT.ceil));
box(2860, 160, Z_D3 + 12, 2980, 200, Z_D3 + 16, WALL(MAT.ceil));
box(2888, -160, Z_D3 + 12, 2952, 160, Z_D3 + 16, WALL(MAT.ceil));

// ---- 7d) 舷侧细节：水线漆带 + 两排真舷窗 + 上层长窗带 + 甲板阴影线 ----
// 要点（R488c 的教训）：玻璃带原来用 glass/urban_glass_03，这类 5u 薄板上一片透明，
//   实拍完全看不出窗，等于白加。本轮全部改成「白色窗框 + 深色金属窗芯」，
//   靠明暗对比在几十米外也能读出舷窗节奏。
for (const s of [-1, 1]) {
  // ① 水线漆带（红）：−104..−56，水线 −96 正好从中穿过，远看有吃水线可读
  box(L0, s * (W + 6), -104, L1, s * W, -56, WALL(MAT.accentRed));
  // ② 主舷窗排：白框 72×56、窗芯 48×40，间距 192（全长 5,120 → 每舷 26 个）
  //    外凸量压到 4~5u：R488d 那版凸 6~9u，掠角实拍读成「一排白色铆钉」而不是窗子
  for (let x = L0 + 96; x <= L1 - 96; x += 192) {
    box(x - 36, s * (W + 4), 164, x + 36, s * W, 220, WALL(MAT.ceil));
    box(x - 24, s * (W + 5), 172, x + 24, s * W, 212, WALL(MAT.hullDark));
  }
  // ③ 第二排舷窗（错位 96、抬高 128）：侧面不再是一串平行横线，而有交错节奏
  for (let x = L0 + 192; x <= L1 - 96; x += 192) {
    box(x - 36, s * (W + 4), 292, x + 36, s * W, 348, WALL(MAT.ceil));
    box(x - 24, s * (W + 5), 300, x + 24, s * W, 340, WALL(MAT.hullDark));
  }
  // ④ 上层散步长窗带：白底 464..568 + 深色窗芯 472..560 + 每 160 一根白梃
  box(L0, s * (W + 6), 464, L1, s * W, 568, WALL(MAT.ceil));
  box(L0, s * (W + 9), 472, L1, s * W, 560, WALL(MAT.hullDark));
  for (let x = L0 + 80; x <= L1 - 80; x += 160) {
    box(x - 8, s * (W + 11), 468, x + 8, s * W, 564, WALL(MAT.ceil));
  }
  // ⑤ 甲板边阴影带：把甲板线压硬，甲板与船壳之间不再糊成一片
  box(L0, s * (W + 4), 616, L1, s * W, 640, WALL(MAT.hullDark));
}

// ---- 7e) 上层建筑：三级退台 + 三面窗带 + 桥翼 + 桅杆/雷达（剪影复杂度主力）----
// 放在船首半段 x 1700..2500：这段在 c1/c2/c3 都是空甲板（三关楼梯洞最远到 1660），
// 不压任何楼梯口。三级退台每级收 180，远看是标准邮轮阶梯轮廓。
const DECKHOUSE = [1700, 2500];
box(DECKHOUSE[0], -560, Z_D3, DECKHOUSE[1], 560, Z_D3 + 220, { top: MAT.deck, side: MAT.hull, bottom: MAT.hullDark });
box(DECKHOUSE[0] + 140, -380, Z_D3 + 220, DECKHOUSE[1] - 140, 380, Z_D3 + 380, { top: MAT.deck, side: MAT.hull, bottom: MAT.hullDark });
box(DECKHOUSE[0] + 260, -240, Z_D3 + 380, DECKHOUSE[1] - 260, 240, Z_D3 + 500, { top: MAT.deckWalk, side: MAT.hull, bottom: MAT.hullDark });

/**
 * 给某一级上层建筑「贴一圈窗带」：前脸（+x）+ 两舷，共三面。
 * xa/xb = 该级 x 跨度，halfY = 该级半宽（正数），z0/z1 = 窗芯上下沿，step = 竖梃间距。
 * 全部贴在外表面之外（不切墙体），因此不动 BSP 内部结构，也不影响 NAV。
 */
function bandWindows(xa, xb, halfY, z0, z1, step) {
  const zb = z0 - 4, zt = z1 + 4;                       // 白框比窗芯上下各多 4
  // 前脸
  box(xb, -halfY + 24, zb, xb + 6, halfY - 24, zt, WALL(MAT.ceil));
  box(xb + 6, -halfY + 40, z0, xb + 9, halfY - 40, z1, WALL(MAT.hullDark));
  for (let y = -halfY + 64; y <= halfY - 64; y += step) {
    box(xb + 6, y - 8, zb, xb + 11, y + 8, zt, WALL(MAT.ceil));
  }
  // 两舷
  for (const s of [-1, 1]) {
    box(xa + 24, s * halfY, zb, xb - 24, s * (halfY + 6), zt, WALL(MAT.ceil));
    box(xa + 40, s * (halfY + 6), z0, xb - 40, s * (halfY + 9), z1, WALL(MAT.hullDark));
    for (let x = xa + 64; x <= xb - 64; x += step) {
      box(x - 8, s * (halfY + 6), zb, x + 8, s * (halfY + 11), zt, WALL(MAT.ceil));
    }
  }
}
bandWindows(DECKHOUSE[0], DECKHOUSE[1], 560, Z_D3 + 90, Z_D3 + 170, 128);   // 一级：长窗带
bandWindows(DECKHOUSE[0] + 140, DECKHOUSE[1] - 140, 380, Z_D3 + 270, Z_D3 + 340, 96);
bandWindows(DECKHOUSE[0] + 260, DECKHOUSE[1] - 260, 240, Z_D3 + 410, Z_D3 + 470, 80);

// 桥翼：二级两舷外挑平台 + 外侧栏杆柱，把「一堵墙」的横平线打断
for (const s of [-1, 1]) {
  box(2280, s * 380, Z_D3 + 380, 2400, s * 560, Z_D3 + 392, { top: MAT.deckWalk, side: MAT.hullDark, bottom: MAT.hullDark });
  for (let y = 400; y <= 552; y += 48) {
    box(2392, s * y, Z_D3 + 392, 2400, s * (y + 8), Z_D3 + 452, WALL(MAT.ceil));
  }
}
// 桅杆 + 横杆 + 两个雷达鼓 + 白色圆顶：剪影不再止于方盒子
box(2060, -16, Z_D3 + 500, 2092, 16, Z_D3 + 720, WALL(MAT.hullDark));
box(2040, -180, Z_D3 + 620, 2112, 180, Z_D3 + 632, WALL(MAT.hullDark));
box(2040, -150, Z_D3 + 640, 2104, -110, Z_D3 + 664, WALL(MAT.ceil));
box(2040, 110, Z_D3 + 640, 2104, 150, Z_D3 + 664, WALL(MAT.ceil));
box(2016, -40, Z_D3 + 500, 2072, 40, Z_D3 + 540, WALL(MAT.ceil));

// ---- 7f) 救生艇：两舷各两条（加大到 720×208，含白顶篷与吊架）----
// 位置避开烟囱（−1600/−800/0/800），放在 −2160 与 −1200，落在「客舱段」外舷。
for (const bx of [-2160, -1200]) {
  for (const s of [-1, 1]) {
    const yc = s * 900;                    // 艇中线挂在外舷 132u（舷 768 + 艇半宽 104 + 28 缝）
    // 艇壳：白壳 + 红罩（R488f 实拍里整艇是深红方块，远看像甲板上的集装箱，本轮换色）
    // 两端收窄更强：艏端收到 ±24 的半宽，才读得出「船形」而不是长方形
    doc.prism(ccw([
      [bx, yc - 96], [bx + 88, yc - 104], [bx + 600, yc - 104], [bx + 672, yc - 60],
      [bx + 720, yc - 24], [bx + 720, yc + 24], [bx + 672, yc + 60], [bx + 600, yc + 104],
      [bx + 88, yc + 104], [bx, yc + 96],
    ]), 600, 696, { top: MAT.ceil, side: MAT.ceil, bottom: MAT.hullDark });
    // 红顶篷：两端各收 40，盖在艇壳上，靠颜色在舷边打一串橙红色点
    doc.prism(ccw([
      [bx + 40, yc - 72], [bx + 120, yc - 80], [bx + 592, yc - 80], [bx + 648, yc - 36],
      [bx + 664, yc], [bx + 648, yc + 36], [bx + 592, yc + 80], [bx + 120, yc + 80],
      [bx + 40, yc + 72],
    ]), 696, 752, { top: MAT.accentRed, side: MAT.accentRed, bottom: MAT.hullDark });
    // 吊架（每艇两根）：立柱在甲板上 → 外挑横臂 → 一条短拉索垂到艇顶
    for (const dx of [96, 624]) {
      box(bx + dx - 12, s * W, Z_D3, bx + dx + 12, s * (W + 40), Z_D3 + 150, WALL(MAT.hullDark));
      box(bx + dx - 12, s * (W + 40), Z_D3 + 138, bx + dx + 12, s * (W + 190), Z_D3 + 150, WALL(MAT.hullDark));
      box(bx + dx - 4, s * (W + 150), Z_D3 + 112, bx + dx + 4, s * (W + 158), Z_D3 + 138, WALL(MAT.hullDark));
    }
  }
}

// ---- 7g) 露天甲板杂物带：天窗组 + 通风筒 + 缆桩 ----
// 目的：把空甲板从「停车场」变成「船上」。全部落在舷侧两条带
// （y 470..600 / y −600..−470）与外侧档（y 620..700），中线留给走位，
// 也不压任何楼梯洞（三关楼梯洞都在 y ±320 内、x 680..1660）。
for (let x = -2300; x <= 1500; x += 320) {
  for (const s of [-1, 1]) {
    box(x, s * 470, Z_D3, x + 136, s * 600, Z_D3 + 40, WALL(MAT.hullDark));        // 天窗基座
    box(x + 12, s * 482, Z_D3 + 40, x + 124, s * 588, Z_D3 + 52, WALL(MAT.ceil));   // 天窗亮顶
  }
}
// 通风筒：两舷外侧档各 4 个（弯头用「筒身 + 顶帽」两段近似）
for (const s of [-1, 1]) {
  for (const x of [-2280, -1700, -560, 20]) {
    box(x, s * 620, Z_D3, x + 56, s * 700, Z_D3 + 120, WALL(MAT.hull));
    box(x - 8, s * 604, Z_D3 + 120, x + 64, s * 716, Z_D3 + 140, WALL(MAT.hullDark));
  }
}
// 缆桩：沿甲板内缘每 256 一个，给甲板边一条细密的「钉」状节奏
for (let x = -2300; x <= 1500; x += 256) {
  for (const s of [-1, 1]) {
    box(x - 10, s * 728, Z_D3, x + 10, s * 752, Z_D3 + 28, WALL(MAT.hullDark));
  }
}

// ---- 7h) 舷侧阳台挑檐 + 球鼻艏 ----
// 挑檐：两道水平薄板 + 每 192 一块竖隔板。远看不改轮廓，近看能在船壳上切出两道深影，
// 是「客船」和「货船」的分界线；全部贴在外表面外 24u，不动船壳本体。
for (const s of [-1, 1]) {
  for (const z of [240, 404]) {
    box(L0 + 64, s * (W + 24), z, L1 - 64, s * W, z + 8, WALL(MAT.ceil));
    for (let x = L0 + 128; x <= L1 - 128; x += 192) {
      box(x - 4, s * (W + 24), z + 8, x + 4, s * W, z + 56, WALL(MAT.hullDark));
    }
  }
}
// 球鼻艏：水线下向前鼓出一小段，俯拍时船头不再是刀切一样的尖角
doc.prism(ccw([[3400, -48], [3520, -28], [3560, 0], [3520, 28], [3400, 48]]), ZBOT + 64, SEA_Z + 24,
  { top: MAT.hullBelly, side: MAT.hullBelly, bottom: MAT.hullDark });

// ---- 7i)【R491】舷梯 + 锚链 + 尾旗杆：把「像船」推到「像邮轮」的三处硬细节 ----
// 全部贴在外表面之外或立在甲板上，不切船壳本体，不压走位与楼梯洞，不影响 NAV。
// ① 左舷舷梯（accommodation ladder）：甲板外挑平台 → 斜梯 → 水线上方登乘平台。
//    这是邮轮最容易被识别的一件「非对称」细节：一侧挂下来一条通到水面的梯子。
{
  const sx = -2440;                       // 舷梯站位（船尾客舱段，避开救生艇 -2160/-1200）
  const yIn = -(W + 6), yOut = -(W + 56);
  // 甲板外挑平台
  box(sx - 96, yOut, Z_D3 - 12, sx + 96, yIn, Z_D3 + 4, { top: MAT.deckWalk, side: MAT.hullDark, bottom: MAT.hullDark });
  // 平台栏杆：三根立柱 + 上/中两道横杆
  for (const px of [sx - 92, sx, sx + 92]) {
    box(px - 5, yOut, Z_D3 + 4, px + 5, yOut + 12, Z_D3 + 112, WALL(MAT.ceil));
  }
  box(sx - 97, yOut, Z_D3 + 104, sx + 97, yOut + 12, Z_D3 + 112, WALL(MAT.ceil));
  box(sx - 97, yOut, Z_D3 + 48, sx + 97, yOut + 12, Z_D3 + 54, WALL(MAT.ceil));
  // 斜梯：12 级，每级降 32、前进 28；踏板 + 踢面
  for (let i = 0; i < 12; i++) {
    const z = Z_D3 - 20 - i * 32;
    const x = sx - 40 + i * 28;
    box(x, yOut + 4, z, x + 28, yOut + 52, z + 8, WALL(MAT.deckWalk));
    box(x, yOut + 4, z - 34, x + 6, yOut + 52, z, WALL(MAT.hullDark));
  }
  // 梯身外侧扶手立柱（每两级一根，读成一条斜向的栏杆）
  for (let i = 0; i < 12; i += 2) {
    const z = Z_D3 - 20 - i * 32;
    const x = sx - 36 + i * 28;
    box(x, yOut + 52, z, x + 6, yOut + 60, z + 96, WALL(MAT.ceil));
  }
  // 下端登乘平台（水线上方，外挑一块 + 外侧挡板）
  box(sx + 292, yOut, 212, sx + 412, yIn, 224, { top: MAT.deckWalk, side: MAT.hullDark, bottom: MAT.hullDark });
  box(sx + 296, yOut - 12, 224, sx + 408, yOut, 388, WALL(MAT.hullDark));
}
// ② 锚链筒口 + 外露锚链：船头两侧各一块筒口 + 贴着舷面的几节链环
for (const s of [-1, 1]) {
  box(2848, s * (W + 6), 486, 2912, s * W, 524, WALL(MAT.hullDark));           // 筒口（黑方块）
  // 【R491 实拍修正】第一版是一串 12×20 的方块，r491a 的 S5 里整根读成「白色浮桶」
  //   （像素差异区 x 882–906 / y 470–666）。这里改成 6 宽、紧贴舷面 2~10 的细链节，
  //   只留 5 节、左右交错 4u，远看是一条深色链痕，不会再变成柱子。
  for (let i = 0; i < 5; i++) {
    const z = 500 + i * 24;
    const ya = s * (W + 2 + (i % 2) * 4), yb = s * (W + 10);
    box(2872, Math.min(ya, yb), z, 2878, Math.max(ya, yb), z + 12, WALL(MAT.hullDark));
  }
}
// ③ 船尾旗杆：一根竖杆 + 一根斜桁，俯拍时船尾多一条竖线（与艏旗杆对称收两头）
box(-3208, -12, Z_D3, -3184, 12, Z_D3 + 300, WALL(MAT.ceil));
box(-3240, -9, Z_D3 + 236, -3184, 9, Z_D3 + 250, WALL(MAT.ceil));

doc.endDetail();

// =====================================================================
// 8) 道具（模型全部在现有 15 图里验证过存在）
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
}

// 【R474 审美批】救生艇排：三关都挂两舷（c3 原来只有一组），间距 800 统一。
//   y 压到 ±600（舷墙内壁在 ±744，艇身横放约 ±100，不会插进船壳）；
//   z = Z_D3+48 与舷墙同高，远看是一排连续的白色艇体，读到「邮轮」这件事。
//   烟囱与舰桥占地段自动跳过（规则与 7b 一致，只是这里先行定义局部判定）。
const nearStackLite = (x, list) => list.some((sx) => Math.abs(x - sx) < 200);
for (let x = L0 + 640; x <= L1 - 640; x += 640) {
  if (nearStackLite(x, STACK_X_ALL)) continue;
  if (LEVEL === 3 && x > -160 && x < 800) continue;   // 舰桥段留空，别挂在桥楼窗下
  prop("models/props_urban/boat002.mdl", x, -600, Z_D3 + 48, 90);
  prop("models/props_urban/boat002.mdl", x, 600, Z_D3 + 48, 270);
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
const STACK_X = STACK_X_ALL;   // 【R491】与 6) 烟囱共用同一份位置表，避免再出现「两处数组不一致」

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
// 【R493】给每台空调机组压一圈深色基座（10u 高的围沿）：R492 人眼机位里
//   这些机组是一排纯白方块，像纸盒；围沿一压，底部有暗缝、顶上有明暗分层，
//   读起来才是「装在甲板上的设备」而不是「摆在那里的白盒子」。
doc.beginDetail();
for (let x = L0 + 400; x <= L1 - 400; x += 480) {
  if (nearStack(x, STACK_X)) continue;
  if (LEVEL === 3 && x > -260 && x < 900) continue;   // 舰桥 x∈[0,640]，前后各留余量
  box(x - 64, -724, Z_D3, x + 64, -596, Z_D3 + 10, WALL(MAT.wallHold));
  box(x - 64, 596, Z_D3, x + 64, 724, Z_D3 + 10, WALL(MAT.wallHold));
  prop("models/props_urban/air_conditioner001.mdl", x, -660, Z_D3, 0);
  prop("models/props_urban/air_conditioner001.mdl", x, 660, Z_D3, 180);
  // 绿植走 520 一线，与舷侧机组错开，避免两排挤在一起
  prop("models/props_foliage/mall_bigleaves_plant01.mdl", x + 160, -520, Z_D3, (x * 3) % 360);
  prop("models/props_foliage/mall_bigleaves_plant02.mdl", x + 160, 520, Z_D3, (x * 5) % 360);
}
doc.endDetail();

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
// 【R474 审美批】光照与氛围重排——三件事：
//   ① 主光压到低角度（pitch −38 → −24）：同样的亮度，阴影更长、甲板有斜向光带，
//      这是「亮处吸引、暗处劝退」最便宜的做法（不增光源、只改一道角度）。
//   ② 冷暖分区：货舱/走廊冷灰（150 158 166）、客舱暖白（255 226 190）、餐厅钨丝
//      （255 214 170）、楼梯厅冷青（190 210 225）、舰桥冷白（230 238 245）。
//      冷=远离/危险/底层，暖=安全/人多/前进方向，玩家不用看 UI 也能读。
//   ③ 亮部/暗部拉开：货舱灯压到 180（暗），楼梯口与出口维持 300（亮），主辅比约 3:1。
doc.entity("light_environment", {
  origin: `0 0 ${SKY_TOP - 96}`,
  angles: "0 0 0", pitch: "-24",
  // 【R475 亮度定标】基尺子实测（D:\L4D2_Work\shots\r475_before，1280×720）：
  //   c1 出生点平均亮度 122.9、c2 只有 57.3、c3 112.0，全部低于目标带 140–170。
  //   提亮只动「环境光 + 太阳亮度」两个数，不加灯、不加几何：
  //   环境光 138 146 156/240 → 176 184 192/320（阴影面整体抬 50 个单位亮度）
  //   太阳 620 → 760（直接照到的面提亮一档，暗部不受影响，对比度不被抹平）
  // 【R495 对比度】R494 已证明 vrad 质量档不是瓶颈（-final -bounce 2 与 -fast 的甲板读数只差
  //   2.6 级，见 reports\r494_lightq_final.md）。真正把画面压平的是「环境光 : 太阳」配比——
  //   320 : 760 ≈ 2.4:1，阴影面被环境光抬到和受光面差不多，船体所有朝向看起来一样亮。
  //   这里只动配比（320 → 210，≈3.8:1），色相不动；阴影会先暗下去，形状才立起来。
  // 【R497 定版候选】R496 只压环境光（320→210）确实把体积感做出来了，但整体跟着变暗：
  //   S3 甲板 57.6→52.3、S1 甲板 91.1→78.0。用户抱怨的是「甲板偏黑」，所以不能只压暗部，
  //   必须同时把太阳抬上去：环境 210→250（仍比原来 320 低，阴影保持住），
  //   太阳 800→1050（受光面回到甚至超过原亮度）。配比 1050:250 ≈ 4.2:1。
  _light: "255 242 216 1050", _ambient: "176 184 192 250",
  _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1",
});
// 【R495 可见太阳：失败，已停用】按源码 game\server\sun.cpp 的键名写了 env_sun
//   （use_angles/pitch/angle/size/overlaysize/overlaycolor），连续两次 navgen 都卡在
//   「等不到 Map:」102 秒超时——env_sun 默认 precache 的 sprites/light_glow02_add_noz
//   在本机是已知坏件（R48x 已记过「sprites/light_glow02 做不通」）。要太阳盘得先确认
//   一个真实存在的 sprite 材质，属于下一轮独立实验，不跟本轮光照配比混在一起。

doc.entity("env_fog_controller", {
  origin: `0 0 1200`,
  // 【R480】fogcolor 186/205/220 在 HDR 里被提亮到接近纯白，地平线一整条白幕，
  // 这正是「曝光糟糕」的另一半原因。改成中性偏冷的灰蓝，并让雾起得更早、最大浓度更低：
  // 远处海面被一层薄雾收住，反而比「纯色蓝布一直铺到天边」更像海。
  // 【R489 M3 结论：这条路不通，参数已回滚】把 fogend 收到 5200、density 提到 0.85 后实拍（r489b/d）：
  //   海天线跳变 61→72 级，完全没变——env_fog_controller 的雾根本不作用于 Water 着色器；
  //   反而把 4 km 外的船尾糊成一片白（S4 机位），会直接伤害船体细节这条主线。
  //   同理 Water 材质自带的 $fogenable 也试了：它是「整片水一起洗成雾色」而不是距离渐变
  //   （fogstart 2600 时连 400 单位处的近水也变成 165 级灰），关掉。两者都记进 r489 报告。
  fogcolor: "148 158 170", fogcolor2: "148 158 170", fogdir: "1 0 0",
  fogstart: "1500", fogend: "14000", fogmaxdensity: "0.7",
  // 【R438】nearz/fogenable2 引擎不解析，删除；fogstart 已在上方写好。
  farz: "16000", fogenable: "1",
});

// ---------------------------------------------------------------- 后期链（R475）
// 三件事，全部是「实体 + 参数」，不加任何几何体量（笔刷数不变，玩法/性能分不受影响）：
//   ① 曝光区间用 env_tonemap_controller 钉死：auto exposure 不再随镜头扫过亮面而上下漂，
//      暗舱里走进甲板不会「先黑后白」。区间按关卡给（c1 暗舱窄、c3 舰桥宽）。
//   ② color_correction 用官方 32³ .raw LUT 做分关卡色彩脚本（暖→冷）：
//      c1 货舱 cc_c1_main（偏暖琥珀）→ c2 cc_c2_main（中性夜景）→ c3 cc_c3_morning（偏冷晨光）。
//      LUT 是引擎自带资产（98,304 B / 32³ RGB），不是自造格式；缺文件时引擎只告警不崩。
//   ③ env_cubemap：甲板与舰桥各放一个，给 deck_wet 的 $envmap 提供反射球。
//      注意：反射要跑 buildcubemaps 才写进 BSP，没跑时退回天空盒（亮一点，不会全黑）。
const EXPOSURE = LEVEL === 1 ? ["0.55", "1.40", "0.90"]   // c1：天空占画面 1/3，上限再收到 1.40 压过曝
  : LEVEL === 2 ? ["0.75", "2.90", "0.85"]                  // c2：实测曝光几乎没生效，这回给到 2.9 试一次
    : ["0.55", "1.55", "0.85"];                              // c3：139.0/9.90% 已达标，保持不动
// 【R480 修正】原来只写 "correction/cc_c1_main"，引擎日志一直报
// CColorCorrectionSystem: Missing 'correction/cc_c1_main'——因为它按
// "materials/<filename>" 去找，而 .raw 后缀也要自带。改成完整相对路径后
// 才能命中 materials\correction\cc_c1_main.raw（本机实测 98,304 B / 32³ RGB）。
const LUT = LEVEL === 1 ? "materials/correction/cc_c1_main.raw"
  : LEVEL === 2 ? "materials/correction/cc_c2_main.raw"
    : "materials/correction/cc_c3_morning.raw";

doc.entity("env_tonemap_controller", {
  targetname: "map_tonemap", origin: `0 0 ${Z_D3 + 160}`, spawnflags: "1",
});
// 输出连线用 VmfDoc 的第三参数（数组形式 [输出名, 目标, 输入, 参数, 延迟, 次数]），
// 不能塞进 kv —— 那样只会写出一条 "connections" "[object Object]"。
doc.entity("logic_auto", {
  origin: `0 0 ${Z_D3 + 160}`,
}, [
  ["OnMapSpawn", "map_tonemap", "SetAutoExposureMin", EXPOSURE[0], "0", "-1"],
  ["OnMapSpawn", "map_tonemap", "SetAutoExposureMax", EXPOSURE[1], "0", "-1"],
  ["OnMapSpawn", "map_tonemap", "SetTonemapRate", EXPOSURE[2], "0", "-1"],
  // 高光裁剪比例：0.5% 的像素允许打到纯白，避免整片天空被算成过曝
  ["OnMapSpawn", "map_tonemap", "SetTonemapPercentBrightPixels", "0.5", "0", "-1"],
]);
doc.entity("color_correction", {
  origin: `-2200 0 ${Z_D3 + 160}`,
  filename: LUT, minfalloff: "0", maxfalloff: "0", fadein: "0", fadeout: "0",
  spawnflags: "1",
});
// 反射球：甲板中部与舰桥前各一个，半径覆盖玩家常走区域
doc.entity("env_cubemap", { origin: `-2200 0 ${Z_D3 + 96}`, cubemapsize: "128" });
doc.entity("env_cubemap", { origin: `${LEVEL === 3 ? 240 : 1400} 0 ${Z_D3 + 96}`, cubemapsize: "128" });
// 【R479】海面平色定性的关键：vbsp 在没有 water_lod_control 时会自建默认值，
// 默认 cheap water 起始距离很短（约 1000–1500 单位），于是 1.2km 以外的海面全部退化成'廉价水'纯色面，
// 波浪/反射都不再计算——这正是「海面像一块蓝布」的直接原因。这里把廉价水推到海面尺寸之外。
doc.entity("water_lod_control", {
  origin: "0 0 ",
  cheapwaterstartdistance: "12000",
  cheapwaterenddistance: "20000",
});

// 灯带：xs 灯位、y/z 所处标高、color/bright 决定色温与亮度、step 是灯间距（默认 256）
function lampline(xs, y = 0, z = Z_HOLD + 64, color = "255 226 190", bright = 260, step = 256) {
  for (const x of xs) {
    doc.entity("light", {
      origin: `${snap(x)} ${snap(y)} ${snap(z)}`,
      _light: `${color} ${bright}`,
      _distance: step === 256 ? "480" : "600",
      // 【R475】非线性衰减：_fifty_percent_distance 一旦非零就覆盖 CLQ 三项，
      // 亮度在 260u 处降到 50%、620u 处落到 1/256 基本消失 → 地面上形成一个个光池，
      // 舱内因此有「亮-暗-亮」的节奏，比单纯加灯更能出层次（且不加任何几何）。
      _fifty_percent_distance: "260",
      _zero_percent_distance: "620",
      _lightHDR: "-1 -1 -1 1", style: "0",
    });
  }
}
// 货舱段（c1 货舱 / c2 餐厅）：c2 餐厅用钨丝暖光，c1 货舱保持冷灰但不再压到看不见
// 【R475 第二轮定标】c2 出生点实测只有 57.3/60.8（基尺子），主因是货舱灯太暗：
//   180→240、280→380，只改亮度数值，灯位数与位置不动。
lampline([-2300, -1800, -1300, -900, -500], 0, Z_HOLD + 64,
  LEVEL === 2 ? "255 214 170" : "150 158 166",
  LEVEL === 2 ? 380 : 240);
// 二层客舱/头等舱：c1 暖白、c2 奶白、c3 冷灰（c3 这段是通往舰桥的通道，压低视线预期）
lampline([-200, 200, 600, 1000, 1400, 1800, 2200], 0, Z_D1 + 64,
  LEVEL === 1 ? "255 226 190" : LEVEL === 2 ? "250 232 200" : "150 158 166",
  LEVEL === 3 ? 260 : 320);
// 三层散步层：冷青，和上层的暖光分层
lampline([400, 900, 1400, 1900, 2400], -200, Z_D2 + 64, "190 210 225", 240, 300);
// 露天甲板：冷天光补光（不是主光，主光来自 light_environment）
lampline([-2100, -1300, -500, 300, 1100, 1900], 0, Z_D3 + 96, "200 220 245", 220, 300);
// c3 舰桥：冷白高亮，作为「出口段」的亮度峰值
if (LEVEL === 3) lampline([120, 360, 560], 0, Z_D3 + 120, "230 238 245", 300);
// 【R655 实拍回修】后部甲板的两处配给点远离中线灯带：实测 deck1_chrome 仅 25.5 贴线通过、
// deck2_rifle 亮度 20.4 判黑片；在配给点上方各补一盏同色温弱光，照清补给/枪身且不改变空间结构。
lampline([-1200], -460, Z_D1 + 96, "190 210 225", 200, 300);
lampline([-1000], 460, Z_D2 + 96, "190 210 225", 220, 300);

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
for (const [i, dy] of [-64, 0, 64].entries()) {
  // 【R715 终局实机修正】c3 的 OnForceSurvivorPositions 会把地图上所有 info_survivor_position 按 Order
  // 升序分配给幸存者：这 3 个出生点占位默认 Order=0，会排在 9c 登机位（Order 1..4）前面，导致过关时
  // 3 个 BOT 被拉回出生点、只有主机进登机位（BOARD_POS active_saved=1，结算流程拖到 80s 才走完）。
  // 仅 c3 把它们排到 10..12，让 1..4 号登机位真正给 4 名幸存者使用；c1/c2 不生成 ForceSurvivorPositions，不改动。
  const startPosKv = { origin: `${snap(spawn[0] + 64)} ${snap(spawn[1] + dy)} ${snap(spawn[2])}`, angles: "0 90 0" };
  if (LEVEL === 3) startPosKv.Order = String(10 + i);
  doc.entity("info_survivor_position", startPosKv);
}
// 【R475 声音/节奏】info_director 必须带 targetname "director"：
//   Director 的 PanicEvent 是「对 director 实体打输入」，没有 targetname 时
//   EntFire("director",...) 与 relay 的输出都会打空（R475 声音层学习的原话：
//   工程里 vscript.mjs 已经按 "director" 这个名字发，但实体没起名）。
doc.entity("info_director", { targetname: "director", origin: `0 0 ${Z_D3 + 96}`, angles: "0 0 0" });

// 【R716 裁定】原 R475 的 director_panic 中继 + panic_t1(100s)/panic_t2(220s) 两个 logic_timer 已删除：
//   ① 旧配置 logic_timer 同时写 spawnflags=1（Start Disabled）与 StartDisabled=0，实机裸开图 226s 两轮观察
//      均未出现自动阶段打印（STAGE_INITIAL_DELAY），即两波“强制 Panic”历史上从未真正生效；
//   ② R715 起 c3 的 SPAWN_FINALE(0x40) 区覆盖 x∈[600,1720] 全层；终局前只要任一幸存者在该区，
//      director,PanicEvent / ForcePanicEvent 就会被 StartPanicEvent 判成 crescendo→battlefield panic，
//      而本图没有 SPAWN_BATTLEFIELD 区，m_battlefieldSpawnSet 为空，实测 30s 刷出 928 条
//      “Empty spawn area set” 且 pending 卡 50 永远不生成（_r716_work/logs/prefinale_mixed_console_r716.log）。
//   因此不再恢复这两枚定时器；邮轮的压力波由二层中央走廊应急信标机关（x=0 非 FINALE 区）承担。

// 【R364 M1-09b】原先这把步枪放在出生点 +128/−128，实测正好压在餐厅椅子堆里
// （noclip 贴脸拍图确认：枪点位置只有椅子，看不到枪）。改由下方 GUN_PLAN 统一放枪。
// 【R655】保留出生点 1 箱弹药作起步补给（旧版这里是通用 weapon_item_spawn）。
const PICKUP_POINTS = [
  // 货舱层（z=0）
  [-1000, 200, Z_HOLD], [-1000, -200, Z_HOLD], [0, 200, Z_HOLD], [0, -200, Z_HOLD],
  // 二层甲板（z=208）
  [-2200, 520, Z_D1], [-1200, -520, Z_D1], [-200, 520, Z_D1], [800, -520, Z_D1], [1800, 520, Z_D1],
  // 三层甲板（z=416）
  [-2000, -520, Z_D2], [-1000, 520, Z_D2], [0, -520, Z_D2], [1000, 520, Z_D2], [2000, -520, Z_D2],
  // 露天甲板（z=640）
  // 【R655 修正】旧露天 5 点沿 y=±480 落在杂物带（y=470..600），实测 4 点刚体穿进
  // 箱/通风筒/上层建筑（x=1800,y=480 更直接埋进 1700..2500 的实体上层建筑），
  // 且 c1 的 [900,-480] 落在三层洞口 680..1160,-600..-240 上方悬空。
  // 现改为内侧净空带（全部经三关 VMF 刷体支撑 + 32u 余量净空核验）并拉开纵向间距。
  [-1800, 480, Z_D3], [-896, -304, Z_D3], [-80, 320, Z_D3], [896, -176, Z_D3], [1456, 320, Z_D3],
];

// 【R655】补给审计修正 —— 用确定性单件补给替代 15 项通用随机池：
//   旧版问题（审计基线 cruise 每关）：2 个 weapon_item_spawn 的旧 mask 同时打开
//   item6=氧气瓶、item8=汽油罐，以及 FGD 中没有定义的 item9/10/14/15；19 个拾取点
//   全部塞通用池再由 director 抽，导致 20 个通用点里混入非战斗杂物、每关总物资 37 件却
//   只有 3 把真枪；GUN_POINTS 还把低阶 SMG/泵动重复放，并在同一点双写 spawn+实体叠模型。
//   新方案：19 个既定空地按关卡推进顺序各放 1 件明确补给；急救包仅 2 个（二层、三层各 1），
//   弹药/药片/燃烧瓶/管雷/肾上腺素按层推进递增压力，不给氧气瓶/汽油罐等任务无关杂物。
const SUPPLY_CLASS = {
  ammo: "weapon_ammo_spawn",
  pills: "weapon_pain_pills_spawn",
  molotov: "weapon_molotov_spawn",
  pipe_bomb: "weapon_pipe_bomb_spawn",   // 官方 FGD 类名带下划线，不是 pipebomb
  first_aid: "weapon_first_aid_kit_spawn",
  adrenaline: "weapon_adrenaline_spawn",
};
const SUPPLY_PLAN = [
  // 货舱 0..3：起步弹药 + 药片 + 燃烧瓶 + 弹药
  "ammo", "pills", "molotov", "ammo",
  // 二层甲板 4..8：首个急救包 + 弹药 + 管雷 + 药片 + 燃烧瓶
  "first_aid", "ammo", "pipe_bomb", "pills", "molotov",
  // 三层甲板 9..13：弹药 + 肾上腺素 + 第二个急救包 + 弹药 + 管雷
  "ammo", "adrenaline", "first_aid", "ammo", "pipe_bomb",
  // 露天甲板 14..18：弹药 + 药片 + 燃烧瓶 + 肾上腺素 + 弹药
  "ammo", "pills", "molotov", "adrenaline", "ammo",
];
PICKUP_POINTS.forEach(([px, py, pz], i) => {
  const kind = SUPPLY_PLAN[i % SUPPLY_PLAN.length];
  doc.entity(SUPPLY_CLASS[kind], {
    origin: `${snap(px)} ${snap(py)} ${snap(pz + 8)}`,
    angles: "0 0 0",
    // 【R655 实拍回修】Must Exist(2)：不勾选时 L4D2 导演会让补给/枪械被随机池过滤或抽掉，
    // 实拍出现过只有补给堆没有枪；显式勾选确保每个点必定生成。
    spawnflags: "2",
    // 【R656 实机修正】CWeaponSpawn::Spawn（itemweaponspawn.cpp:145-151）对 m_itemCount<=0
    // 的投掷物槽（管雷/燃烧瓶）加 EF_NODRAW，实体存在但模型完全隐身；显式 count=1 才可见。
    count: "1",
  });
});

// 【R655】策展枪械梯度：8 把全部用官方 wiki 明确“always spawn in the same spot”的
// weapon_*_spawn 直生类（不再双写真实实体叠模型）；从货舱 SMG/泵动起步，
// 二层给铬霰/MP5，三层给 M16/自动霰，露天甲板给猎枪/军用狙击完成终局火力升级。
// 【R655 实拍回修】旧 +32u 横向错开会让枪埋进补给堆模型里（实机镜头只见弹药堆、不见 SMG），
// 现改为每个枪点显式偏移 [dx,dy]：默认沿甲板走廊 +x 104u，全部经三关 VMF 刷体碰撞 + 地面支撑核验；
// 偏移量都能让枪身与补给堆完整分离、且不跌进楼梯洞/不穿墙。
doc.entity("weapon_ammo_spawn", { origin: `${snap(spawn[0] + 128)} ${snap(spawn[1] + 128)} ${snap(spawn[2])}`, angles: "0 0 0", spawnflags: "2" });
const GUN_PLAN = [
  // [补给点编号, 刷枪类, 相对补给点 x 偏移, y 偏移]
  [0, "weapon_smg_spawn", 104, 0],
  [2, "weapon_pumpshotgun_spawn", 104, 0],
  [5, "weapon_shotgun_chrome_spawn", 104, 0],
  [7, "weapon_smg_mp5_spawn", 104, 0],
  [10, "weapon_rifle_spawn", 104, 0],
  [13, "weapon_autoshotgun_spawn", 104, 0],
  [15, "weapon_hunting_rifle_spawn", 104, 0],
  [17, "weapon_sniper_military_spawn", 104, 0],
];
// 【R655 实拍二次回修】即使 spawnflags=2，weapon_*_spawn 类枪械在开图且无人靠近时仍不落地
// （r4 实拍 shot0 只有弹药堆、枪位为空；BSP 实体lump已确认28个spawner全部带2）。
// 改为迷宫已验证的确定性链路：真实武器实体（去 _spawn 后缀）+ point_template，
// 开图 logic_auto → env_entity_maker.ForceSpawn 立即实例化，不依赖导演延迟刷新。
const CRUISE_TEMPLATE_GUNS = [];
GUN_PLAN.forEach(([idx, cls, dx, dy], gi) => {
  const [px, py, pz] = PICKUP_POINTS[idx];
  const realCls = cls.replace(/_spawn$/, "");
  const nm = `cruise_arm_${String(gi + 1).padStart(2, "0")}`;
  doc.entity(realCls, { targetname: nm, origin: `${snap(px + dx)} ${snap(py + dy)} ${snap(pz + 8)}`, angles: "0 0 0" });
  CRUISE_TEMPLATE_GUNS.push(nm);
});
{
  const tplOrigin = `0 0 ${Z_D3 + 32}`;
  const tplKv = { targetname: "cruise_arm_tpl", origin: tplOrigin };
  CRUISE_TEMPLATE_GUNS.forEach((nm, i) => { tplKv[`Template${String(i + 1).padStart(2, "0")}`] = nm; });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", { targetname: "cruise_arm_maker", origin: tplOrigin, EntityTemplate: "cruise_arm_tpl" });
  doc.entity("logic_auto", { origin: tplOrigin }, [
    ["OnMapSpawn", "cruise_arm_maker", "ForceSpawn", "", "0", "-1"],
  ]);
}

// =====================================================================
// 9c) 【R715】出口前厅（c1/c2）与官方终局（c3）
// ---------------------------------------------------------------------
// 旧布局的三处 P0 缺陷（R714 学习线审计）：
//   ① 旧换关触发体 [2160,-320,640,2360,320,832] 与 checkpoint_exit 门原点 (2260,-96,640)
//      整个埋在上层建筑 func_detail 实心盒 [1696,-560,640,2496,560,864] 内（BSP 采样 1815/1815 实心、
//      0 个 NAV 区相交），玩家永远走不到，换关不可能触发；
//   ② c3 没有 trigger_finale、也没有 SPAWN_FINALE(0x40) 区，所谓终局只是同一个被埋的 info_changelevel→credits；
//   ③ c2 洞口原本到 1660，上层建筑前仅剩 36u 甲板条，三关里唯独 c2 在出口墙前没有落点。
// R715 裁定：
//   - 三关共用的“出口前厅”改到露天甲板、上层建筑前墙（x=1696 的 -X 向空面）正前方：
//     EXIT_BOX=[1472,-240,640,1696,240,832]（200×480×192u，地面 z=640），三关在 x1560..1696
//     都有连续木甲板；c1/c2 在此放 info_changelevel + checkpoint_exit（保留 OnMapSpawn Kill 门），
//     引擎 PostCustomAnalysis 会按 info_changelevel 刷体给叠合 NAV 区打 SPAWN_CHECKPOINT(0x800)；
//   - c3 改为官方 trigger_finale 官方链（电台 → FinaleRelay → 直升机撤离区 TruckCheck →
//     ForceSurvivorPositions → FinaleEscapeFinished → OuttroStats.RollStatsCrawl），彻底移除
//     info_changelevel→credits；c3 的 SPAWN_FINALE(0x40) 覆盖露天甲板主甲板区，0x8000 救援区与
//     TruckCheck 登机环带收在右舷空闲区（x≈672..1168,y≈240..460），避开电台/急救柜站位及舰桥。
// =====================================================================
const EXIT_BOX = [1472, -240, Z_D3, 1696, 240, Z_D3 + 192];
const EXIT_CX = snap((EXIT_BOX[0] + EXIT_BOX[3]) / 2);   // 1584
const EXIT_CY = snap((EXIT_BOX[1] + EXIT_BOX[4]) / 2);   // 0
const EXIT_CZ = snap(Z_D3);

if (LEVEL < 3) {
  // 换关：c1 → c2、c2 → c3；地标名 = 目标图出生点的 info_landmark（LM_SELF）
  const trigMap = NEXT || "credits";
  // 【R379 M3-04】出口地标：名字 = 目标图的出生地标；当前图也要放一份在触发体中心，
  // 让引擎能用「玩家相对本地地标的偏移」换算到目标图（wheat_c2 的 wheat_c3_start 同款口径）。
  const LM_NEXT = `${LM_BASE}_c${LEVEL + 1}_start`;
  doc.entity("info_landmark", {
    targetname: LM_NEXT,
    origin: `${EXIT_CX} ${EXIT_CY} ${snap((EXIT_BOX[2] + EXIT_BOX[5]) / 2)}`,
  });
  // 【R379 关键纠错】L4D2 的换关体积实体叫 info_changelevel（笔刷实体），不是 Source 的
  // trigger_changelevel；引擎按它的世界 AABB 刷 SPAWN_CHECKPOINT(0x800) 给重叠 NAV 区。
  doc.brushEntity("info_changelevel", { map: trigMap, landmark: LM_NEXT }, EXIT_BOX, MAT.trigger);

  // 【R380/R381】checkpoint 门必须是 stock 保留名 checkpoint_exit；放在触发体中心偏后 96u（仍在体积内），
  // 只活到 OnMapSpawn，由 logic_auto 立即 Kill，这样安全区表现为“全员进入前厅即换关”。
  // 与 skyisle/其它图同样的替代法；门名/模型/按键都要保持现役实机验证过的值。
  const CP_DOOR = "checkpoint_exit";
  doc.entity("prop_door_rotating_checkpoint", {
    targetname: CP_DOOR,
    model: "models/props_doors/checkpoint_door_-02.mdl",
    origin: `${EXIT_CX} ${snap(EXIT_CY - 96)} ${EXIT_CZ}`,
    angles: "0 90 0",
    spawnpos: "2",
    speed: "200",
    distance: "90",
    spawnflags: "8192",
  });
  doc.entity("logic_auto", { origin: "0 0 0" }, [
    ["OnMapSpawn", CP_DOOR, "Kill", "", "0", "-1"],
  ]);

  // 出口指示灯：从前厅正上方照亮甲板与急救柜，给玩家“这里就是出口”的冷白高亮（旧灯在实心盒内不可见）。
  doc.entity("light", {
    origin: `${EXIT_CX} ${EXIT_CY} ${snap(Z_D3 + 160)}`,
    _light: "210 230 255 320", _distance: "520", _lightHDR: "-1 -1 -1 1",
  });
}

if (LEVEL === 3) {
  // ---------- c3 官方终局：露天甲板无线电 → 撤离直升机 ----------
  // 电台锚点取露天甲板主分量中心 (1160,0,640)，周边 200u 内无天窗基座/楼梯洞/舰桥墙；
  // 触发链参数逐条对齐 coord2map 城市/地铁已实机收口的官方 trigger_finale 链（R677/R679/R684）。
  const FIN_X = 1160, FIN_Y = 0, FIN_FLOOR = Z_D3;
  doc.entity("trigger_finale", {
    targetname: "FinaleTrigger",
    model: "models/props/terror/hamradio.mdl",
    origin: `${FIN_X} ${FIN_Y} ${FIN_FLOOR}`,
    angles: "0 0 0",
    FirstUseDelay: "0",
    UseDelay: "0",
    type: "0",
    VersusTravelCompletion: "0.2",
    spawnflags: "0",
    StartDisabled: "0",
    disableshadows: "1",
  }, [
    ["FinaleEscapeStarted", "FinaleRelay", "Trigger"],
  ]);
  // 电台高亮：与 R693 实机标准一致（Additive + 4 分量颜色，避免 alpha 被清零）。
  doc.entity("env_sprite", {
    targetname: "FinaleRadioGlow",
    model: "sprites/light_glow03.vmt",
    origin: `${FIN_X} ${FIN_Y} ${FIN_FLOOR + 36}`,
    rendermode: "5", rendercolor: "255 220 120 200", renderamt: "200",
    scale: "2.5", spawnflags: "1", GlowProxySize: "8",
  });
  // SPAWN_FINALE(0x40) 区域：不只压在露天甲板 z=640（x=660..1680,y=-660..660），
  // 还要覆盖前部船体下层舱室（x=600..1720,y=-700..700,z=0..648）。
  // 【R715 实机修正】露天甲板空间小且无遮挡：只标甲板层时，幸存者在甲板中央会完全看见全部 78 个
  // FINALE 区，Director 的可见性过滤把它们全部剔除，四波尸潮刷出 0 只并反复报
  // 「MOB SPAWN ERROR: ANYWHERE = Empty spawn area set」，终局波次永远不结束。
  // 覆盖下层主分量舱室后，被甲板/舱壁遮挡的室内区可正常刷尸潮并沿主分量楼梯回到甲板；
  // 同时仍是主分量区域，急救柜在 FINALE 区出急救包、导演推进逻辑不受影响。
  doc.brushEntity("func_nav_attribute_region", {
    targetname: "attr_finale_room",
    spawnflags: "64",
  }, [600, -700, 0, 1720, 700, 648], "TOOLS/TOOLSNODRAW");
  // SPAWN_RESCUE_VEHICLE(0x8000) 区域：右舷登机环带内的单块平地 NAV 区（navgen 后实测该甲板被合并为
  // 两个特大区：id55=x[675,925]y[175,450] 靠右舷、id11=x[925,1600]y[-225,450] 含电台/柜前；
  // 本框 [680,180,632,920,448,648] 只与 id55 相交、与 id11 留 5u 间隙，保证 RESCUE 区仅落在右舷环带，
  // 不会把电台锚点/柜台前厅/整片主甲板都涂成 0x8000；环带整体在 BOARD_BOX 内，BOT 进入即算登机）。
  const BOARD_BOX = [668, 168, Z_D3, 932, 460, Z_D3 + 128];
  doc.brushEntity("func_nav_attribute_region", {
    targetname: "attr_rescue_vehicle",
    spawnflags: "32768",
  }, [680, 180, 632, 920, 448, 648], "TOOLS/TOOLSNODRAW");
  // 撤离开始继电器：主任清完终局波次后给 trigger_finale 发 FinaleEscapeStarted，由它触发本继电器；
  // 延迟 1s 向官方声明载具就绪并启用登机触发。c3 没有 survivor_start_* 命名站位，无需 Kill 项。
  doc.entity("logic_relay", {
    targetname: "FinaleRelay",
  }, [
    ["OnTrigger", "FinaleTrigger", "FinaleEscapeVehicleReadyForSurvivors", "", "1.0", "-1"],
    ["OnTrigger", "TruckCheck", "Enable", "", "1.0", "-1"],
  ]);
  // 运行期补刷 SPAWN_FINALE：部分旧 NAV 载入时序下 PostLoad 可能漏刷，延迟 1s 幂等 ApplyNavAttributes。
  doc.entity("logic_auto", {}, [
    ["OnMapSpawn", "attr_finale_room", "ApplyNavAttributes", "", "1.0", "-1"],
  ]);
  // 登机触发：整个右舷空闲甲板环带，全员同时进入才触发；StartDisabled=1，由 FinaleRelay 1s 后 Enable。
  doc.brushEntity("trigger_multiple", {
    targetname: "TruckCheck", StartDisabled: "1", spawnflags: "1", wait: "1",
    entireteam: "2", allowincap: "0", allowghost: "0",
  }, BOARD_BOX, MAT.trigger, [
    // ForceSurvivorPositions 由 TruckCheck 直接发，pCaller 是触发体，只收集真实在环带内的存活幸存者。
    ["OnEntireTeamStartTouch", "FinaleTrigger", "FinaleEscapeForceSurvivorPositions", "", "0", "-1"],
    ["OnEntireTeamStartTouch", "FinaleBoardRelay", "Trigger"],
  ]);
  // 结算继电器：2.5s 后 FinaleEscapeFinished 置胜；12.5s 后让 OuttroStats 滚统计（coop 必须走它才回大厅）。
  doc.entity("env_outtro_stats", {
    targetname: "OuttroStats",
    origin: `${FIN_X} ${FIN_Y} ${FIN_FLOOR}`,
  });
  doc.entity("logic_relay", {
    targetname: "FinaleBoardRelay",
  }, [
    ["OnTrigger", "FinaleTrigger", "FinaleEscapeFinished", "", "2.5", "-1"],
    ["OnTrigger", "OuttroStats", "RollStatsCrawl", "", "12.5", "-1"],
  ]);
  // 官方上车锁定位 ×4：放在右舷登机环带（id55）内的平整甲板，避开 AC/天窗/救生艇/楼梯洞；
  // 面向悬停在外舷的撤离直升机 (896,1024,~800)，Order 1-4 供 OnForceSurvivorPositions 按登机顺序分配。
  const heliCX = 896, heliCY = 1024;
  const boardSpots = [
    [712, 240, Z_D3 + 4], [712, 408, Z_D3 + 4],
    [880, 240, Z_D3 + 4], [880, 408, Z_D3 + 4],
  ];
  boardSpots.forEach(([sx, sy, sz], i) => {
    const yaw = Math.round((Math.atan2(heliCY - sy, heliCX - sx) * 180) / Math.PI + 360) % 360;
    doc.entity("info_survivor_position", {
      origin: `${snap(sx)} ${snap(sy)} ${snap(sz)}`,
      angles: `0 ${yaw} 0`,
      Order: String(i + 1),
    });
  });

  // 撤离直升机视觉体：世界笔刷拼成（不引用外部 model，避免缺失模型隐形；参考 coord2map 已实机验证的
  // 新闻直升机笔刷构造），悬停在右舷外侧 (896,1024,768) 海面上空，机身不入甲板/NAV。
  // 全部放进 func_detail，纯装饰不参与 BSP 切分，也不改可玩区碰撞与 NAV。
  doc.beginDetail();
  {
    const hx = heliCX, hy = heliCY, hz = 768;
    // 机舱主体（深钢）+ 前风挡（亮色）
    box(hx - 96, hy - 48, hz + 64, hx + 96, hy + 48, hz + 144, WALL(MAT.hullDark));
    box(hx + 96, hy - 32, hz + 80, hx + 144, hy + 32, hz + 128, WALL(MAT.hullDark));
    box(hx + 100, hy - 28, hz + 92, hx + 104, hy - 12, hz + 120, WALL(MAT.ceil));
    box(hx + 100, hy + 12, hz + 92, hx + 104, hy + 28, hz + 120, WALL(MAT.ceil));
    // 救援涂装：机身两侧红带 + 机腹深色裙板（甲板上远远就能认出是救援机）
    box(hx - 80, hy - 52, hz + 96, hx + 80, hy - 48, hz + 116, WALL(MAT.accentRed));
    box(hx - 80, hy + 48, hz + 96, hx + 80, hy + 52, hz + 116, WALL(MAT.accentRed));
    box(hx - 88, hy - 44, hz + 56, hx + 88, hy + 44, hz + 64, WALL(MAT.hullDark));
    // 尾梁 + 垂尾 + 尾桨（十字）
    box(hx - 320, hy - 16, hz + 96, hx - 96, hy + 16, hz + 120, WALL(MAT.hullDark));
    box(hx - 352, hy - 8, hz + 120, hx - 320, hy + 8, hz + 192, WALL(MAT.hullDark));
    box(hx - 360, hy - 40, hz + 144, hx - 352, hy + 40, hz + 160, WALL(MAT.hullDark));
    // 主旋翼：桅杆 + 十字桨叶（z 顶 968，距甲板 328u，悬停时明显可见）
    box(hx - 16, hy - 16, hz + 144, hx + 16, hy + 16, hz + 168, WALL(MAT.hullDark));
    box(hx - 288, hy - 16, hz + 168, hx + 288, hy + 16, hz + 184, WALL(MAT.hullDark));
    box(hx - 16, hy - 288, hz + 168, hx + 16, hy + 288, hz + 184, WALL(MAT.hullDark));
    // 起落橇：两根纵向滑橇 + 四根支柱
    for (const s of [-1, 1]) {
      box(hx - 112, hy + s * 56 - 8, hz + 24, hx + 112, hy + s * 56 + 8, hz + 40, WALL(MAT.hullDark));
      for (const dx of [-64, 64]) {
        box(hx + dx - 8, hy + s * 48, hz + 40, hx + dx + 8, hy + s * 56, hz + 72, WALL(MAT.hullDark));
      }
    }
  }
  doc.endDetail();

  // 电台/终局区顶灯：让 c3 甲板终局点有明确的冷白高亮，不改变进入终局前的常规曝光。
  doc.entity("light", {
    origin: `${FIN_X} ${FIN_Y} ${snap(Z_D3 + 190)}`,
    _light: "210 230 255 300", _distance: "560", _lightHDR: "-1 -1 -1 1",
  });
}

// ---------------------------------------------------------------------
// VScript 随机事件层（R357 补，补齐与其它五类同规格的脚本层）
// logic_script 只是个「脚本挂载点」，本身不产生几何，放货舱中线即可。
// 三关必须用同一份 nut（打包脚本会做三关逐字节一致性校验）。
// ---------------------------------------------------------------------
doc.entity("logic_script", {
  origin: `${snap(0)} ${snap(0)} ${snap(Z_D2 + 96)}`,
  vscripts: "urban_random",
});

// ---------------------------------------------------------------------
// R656 可玩法机关层：二层中央走廊「应急信标守点」
// 设计依据（详见 reports/r656_gameplay_mechanisms.md）：
//   - 官方导演 info_director 的 ForcePanicEvent 输入才是一定放行的强制波次，
//     旧脚本里的 director_force_panic 是无效 console 命令，本轮起不再使用；
//   - 入口进入信标区 -> 16 秒守点 + 第 1/8 秒两波 -> 奖励箱（只能拿一次）；
//   - 不新增任何阻挡刷体，只用点实体 + VScript，NAV 与主路径零改动；
//   - 三关共用同一坐标（二层中央走廊 0,0,Z_D1=208）与同一份脚本字节。
// ---------------------------------------------------------------------
const MECH_FLOOR = Z_D1;
const MECH_Z0 = MECH_FLOOR + 36;            // 玩家原点参考高度
// 信标与音效点实体：全部贴走廊中线（x=0..2400 之间中央走廊无家具/货箱）
// 【R700 音效同源缺陷修复】spawnflags 由 0 改 48（16 START_SILENT + 32 NOT_LOOPING 单次不循环），
// 修复开图即循环且 m_fActive=true 使 PlaySound 失效；health 才是音量（0~10），删除无效 volume 键。
// 主题：邮轮——激活用 vehicles/boat/boat_horn_1.wav（1.79s 船笛一记，官方 Boat.Horn 同源；RMS≈0.486 很响取 health=2，有效≈0.097）；
// 守满解锁用 doors/sugarcane_lift_gate_open_01.wav（4.09s 升降货闸开启，官方 Doors.ConstructionLift.Open 同源，对应脚本
// “Airdrop secured! Supply cache deployed.” 空投补给箱货闸打开；RMS≈0.243 取 health=4，有效≈0.097）。半径沿用 900/700。
doc.entity("ambient_generic", {
  targetname: "cruise_mech_alarm",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  message: "vehicles/boat/boat_horn_1.wav",
  health: "2", radius: "900", spawnflags: "48", pitch: "100",
});
doc.entity("ambient_generic", {
  targetname: "cruise_mech_bell",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  message: "doors/sugarcane_lift_gate_open_01.wav",
  health: "4", radius: "700", spawnflags: "48", pitch: "100",
});
// 震屏与提示命令：point_servercommand 发 say，玩家能明确看到倒计时/波次提示
doc.entity("env_shake", {
  targetname: "cruise_mech_shake",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0)}`,
  amplitude: "7", frequency: "85", duration: "1.4", radius: "900", spawnflags: "1",
});
doc.entity("point_servercommand", {
  targetname: "cruise_mech_cmd",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0)}`,
});
// 信标灯：琥珀=待机，红=守点中，绿=完成；只作引导不提供额外照明（不改变成像曝光）
doc.entity("env_sprite", {
  targetname: "cruise_mech_beacon",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_FLOOR + 96)}`,
  model: "sprites/light_glow03.vmt",
  // 【R656 修正】必须显式写 renderamt 255，并改用 rendermode 5(Additive)：
// 实机实测 rm=9(WorldGlow) 在开阔场景下精灵不绘出；Additive 直接绘制精灵面片，
// 颜色由机关 VScript 通过 NetProps 直写 m_clrRender + m_nBrightness 切换：
// 待机琥珀/守点红/完成绿（不能走 Color*Value 输入，会清零 alpha 导致不可见）。
  // 【R692 修复】rendercolor 补第 4 分量 alpha=255，避免 VBSP 字母序重排把 3 分量颜色清 alpha 为 0；
  //   这样首帧/脚本接管前信标初始态也可见，VScript 运行时改色仍是双保险。
  rendermode: "5", rendercolor: "255 160 48 255", renderamt: "255", scale: "1.4", spawnflags: "1",
});
// 奖励箱模板：4 件物品横向排在走廊中线，落地高度 floor+8；
// 只有 VScript 调 cruise_mech_maker.ForceSpawn 时才实例化，开图不会提前出现。
{
  const rewardItems = [
    // [类名, 沿走廊 x 偏移]；真实武器 + 弹药/急救/管雷
    ["weapon_rifle", -72],
    ["weapon_ammo_spawn", -24],
    ["weapon_first_aid_kit_spawn", 24],
    ["weapon_pipe_bomb_spawn", 72],
  ];
  const tplKv = { targetname: "cruise_mech_tpl", origin: `${snap(0)} ${snap(0)} ${snap(MECH_FLOOR + 32)}` };
  rewardItems.forEach(([cls, dx], i) => {
    const nm = `cruise_mech_reward_${i + 1}`;
    const kv = {
      targetname: nm,
      origin: `${snap(dx)} ${snap(0)} ${snap(MECH_FLOOR + 8)}`,
      angles: "0 0 0",
    };
    // 补给生成器必须带 Must Exist(2)，否则可能被导演随机池过滤；
    // 【R656 实机修正】管雷等投掷物必须写 count=1，否则 CWeaponSpawn 加 EF_NODRAW 隐身。
    if (cls.endsWith("_spawn")) { kv.spawnflags = "2"; kv.count = "1"; }
    doc.entity(cls, kv);
    tplKv[`Template${String(i + 1).padStart(2, "0")}`] = nm;
  });
  doc.entity("point_template", tplKv);
  doc.entity("env_entity_maker", {
    targetname: "cruise_mech_maker",
    origin: `${snap(0)} ${snap(0)} ${snap(MECH_FLOOR + 32)}`,
    EntityTemplate: "cruise_mech_tpl",
  });
}
// 机关状态机挂载点；gameplay_mech.nut 与 urban_random.nut 分属两个独立 logic_script
doc.entity("logic_script", {
  targetname: "cruise_mech_script",
  origin: `${snap(0)} ${snap(0)} ${snap(MECH_Z0 + 32)}`,
  vscripts: "gameplay_mech",
});

// =====================================================================
// 9b) 【R714 落地 / R715 迁位】出口前厅（c1/c2）与终局甲板（c3）急救站 prop_health_cabinet
// ---------------------------------------------------------------------
// R715 按 R714 学习线候选 B 把柜子从二层中段左舷（-288,-735,208）迁到真正的出口/终局位置：
//   - 贴上层建筑前墙（墙实心盒 x=1696 起，朝 -X 的立面），origin=(1695,0,640)、yaw=180：
//     旋转后柜体占 x≈1683.4..1696、y±?，背板贴墙 1u、柜门朝 -X（迎向来路与出口前厅）；
//   - 站姿点 (1647,0,640) 在三关均为连续木甲板 NAV 区（c2 靠 R715 洞口前移 100u 才成立），
//     并且位于 9c 的出口前厅 EXIT_BOX 内，玩家开柜时自然站在换关区/终局区；
//   - c1/c2 前厅由 info_changelevel 刷 SPAWN_CHECKPOINT(0x800)（有效 info_changelevel 的
//     checkpoint IsOutwardFacing=true，过渡进场不会把柜子置空，源码 prophealthcabinet.cpp L116-129）；
//     c3 由 attr_finale_room 刷 SPAWN_FINALE(0x40)，开柜同样出急救包；
//   - HealthCount：R716 裁定三关统一为 2（原 c1/c2=3、c3=2）。依据 R716 正式包实体盘点：
//     三图常驻急救包模板共 3 个 spawner（2 常驻 + 机关 reward_3），柜子若 HC=3 则总供给 6 包（+100%，
//     治疗品 8→11 +37.5%）破坏平衡；统一 HC=2 后三图总供给 5 包、常驻 kit 仍 2、急救品总量 +25%，
//     且与 metro / R717 bridge、maze 的 HC=2 口径一致（数据见 _r716_work/logs/final_entities_nav_r716.json）。
// =====================================================================
const CRUISE_CABINET = {
  origin: "1695 0 640",    // 上层建筑前墙内面 +1u，z=Z_D3 甲板面
  yaw: 180,                // 柜门朝 -X（出口前厅/来路方向）
  targetname: LEVEL === 3 ? "cruise_health_cabinet_finale" : "cruise_health_cabinet_end",
  hc: 2,
};
doc.entity("prop_health_cabinet", {
  targetname: CRUISE_CABINET.targetname,
  model: "models/props_interiors/medicalcabinet02.mdl",
  origin: CRUISE_CABINET.origin,
  angles: `0 ${CRUISE_CABINET.yaw} 0`,
  HealthCount: String(CRUISE_CABINET.hc),
  spawnflags: "0",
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
  // 【R716 裁定】邮轮三关关闭 urban_random 的随机尸潮增强（hordeChance: 0）：
  // 该层默认 30% 概率在开局 25/55/85s 发 director,PanicEvent；R715 后 c3 的 0x40 FINALE 区扩到 199 个
  // （x∈[600,1720] 含下层舱室），终局前任何一人走进该区时 PanicEvent 会变成空 battlefield 刷怪集
  // （实测见 _r716_work/logs/prefinale_mixed_r716.json），故邮轮不再使用这条随机额外尸潮；
  // 门锁/灯光闪烁等其它 urban_random 随机层不受影响。三关写同一份脚本，保证同名条目逐字节一致。
  writeFileSync(nutPath, urbanRandomNut({ seed: 407, hordeChance: 0 }), "utf8");
  console.log(`[cruise] VScript：${nutPath}`);
  // R656：三关写入逐字节一致的机关脚本；打包 staging 的同名冲突校验依赖这一点
  const mechPath = join(OUTDIR, NAME + ".assets", "scripts", "vscripts", "gameplay_mech.nut");
  writeFileSync(mechPath, cruiseMechanismNut(), "utf8");
  console.log(`[cruise] 机关 VScript：${mechPath}`);
}
// R358：自制海面白昼天空盒。只落到 <NAME>.assets/materials/skybox，由构建器在编译前
// 统一部署、打包时收进 VPK。R653：生成阶段禁止直接写 GAME——正式游戏目录只读，
// 所有写入必须走 build_type_campaign.ps1 的部署链，避免跳过权限开关污染真实游戏。
// 邮轮用 'ocean' 色标：地平线暖白、低空云堤、天顶深海蓝。
{
  const skyAssets = join(OUTDIR, NAME + ".assets", "materials", "skybox");
  const written = ensureSkyMaterials(skyAssets, SEA_SKY_NAME, "ocean");
  console.log(`[cruise] 天空盒：${SEA_SKY_NAME}（${written.length} 个文件）`);
}
console.log(`[cruise] 已生成 ${OUT}（level=${LEVEL}，${LEVEL === 3 ? "终局=官方 trigger_finale 直升机撤离" : "换关=" + (NEXT || "credits")}）`);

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
  // 【R494 光影主线】vrad 质量档改成可选：
  //   fast（默认，沿用历史）：`-fast` 会关掉光线反弹（bounce）与超采样，等于只算
  //     直接光 + 环境光，暗部全靠 _ambient 硬抬 → 画面平、材质没体积感、甲板永远灰。
  //   final（本轮实验）：`-final -bounce 2` 打开二次反弹与高质量采样——暗部亮度来自
  //     真实间接光（周围墙面/甲板的反射），而不是把环境光调亮，所以「亮」和「平」能分开。
  //   代价：单关编译时间会从 ~46s 涨到数分钟，BSP 里 lightmap 数据也会变大（属预期）。
  const radArgs = LIGHTQ === "final"
    ? ["-final", "-bounce", "2", "-both", "-game", GAME, bsp]
    : ["-fast", "-both", "-game", GAME, bsp];
  console.log(`[cruise] vrad 质量档=${LIGHTQ}`);
  run(join(GAME, "bin", "vrad.exe"), radArgs, "vrad");
  console.log("[cruise] 编译完成：" + bsp);
}
