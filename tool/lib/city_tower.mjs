// tool/lib/city_tower.mjs
// 【R564 第2步】city 主题 T1 观景塔：8 层可玩 + 天台 的室内玩法主体。
//
// 设计口径对齐 reports/r564_city_design.md §3：
//   1F 大堂 0–288（挑高 2 层）/ 2F 格子间 288–432 / 3F 会议·老板 432–576 /
//   4F 服务器·档案 576–720 / 5F 茶水·餐厅 720–864 / 6F 设备·避难 864–1008 /
//   7F 空中大堂 1008–1152 / 8F 观景前厅 1152–1296 / 9F–15F 塔身 1296–2220 不开放 / 天台 2220。
//   标准层 1600×1600，核心筒 720×720，环廊 128u，外围房间 312u。
//
// 本模块只做「加性几何/实体」，不改动城市既有街面、天际线与其他合成楼。
// 所有模型名均核对过 tool/_vpkmodels.txt（清单内真实存在），材质名复用基线编译已通过的 VMT。

// —— 几何常量（单位：Source units）——
export const TOWER = {
  half: 800,            // 标准层半边长（1600×1600）
  coreHalf: 360,         // 核心筒半边长（720×720）
  ringInner: 360,        // 环廊内沿 = 核心筒边
  ringOuter: 488,        // 环廊外沿（核心筒 + 128 环廊）
  outerRoom: 312,        // 外围房间进深
  wallT: 16,             // 墙体厚度
  doorW: 56,             // 门洞净宽（与 gate doorClearWidth=56 口径一致，零穿模）
  floorH: 144,           // 标准层层高
  roofZ: 2220,           // 天台标高（塔身总高 2220u 保持不变）
  sealedZ: 1296,         // 1296 以上为不开放塔身
};

// 楼层表：z0/z1 为相对地面标高；theme 供探针 P12 判定主题互异；rooms 为房间/空间计数
const FLOORS = [
  { id: "F1", z0: 0,    z1: 288, theme: "lobby",      rooms: 3,  label: "1F 大堂（挑高）" },
  { id: "F2", z0: 288,  z1: 432, theme: "cubicle",    rooms: 8,  label: "2F 开放办公（32 工位 + 3 会议室）" },
  { id: "F3", z0: 432,  z1: 576, theme: "meeting",    rooms: 4,  label: "3F 会议/老板" },
  { id: "F4", z0: 576,  z1: 720, theme: "server",     rooms: 4,  label: "4F 服务器/档案" },
  { id: "F5", z0: 720,  z1: 864, theme: "restaurant", rooms: 3,  label: "5F 茶水/餐厅" },
  { id: "F6", z0: 864,  z1: 1008, theme: "equipment", rooms: 4, label: "6F 设备/避难" },
  { id: "F7", z0: 1008, z1: 1152, theme: "atlobby",   rooms: 3,  label: "7F 空中大堂" },
  { id: "F8", z0: 1152, z1: 1296, theme: "observation",rooms: 4, label: "8F 观景前厅" },
];

// 单向落差洞口登记：楼层 -> [hx, hy]（96×96 开口，落在外围空角，避开电梯井/坡道井）
const DROP_HOLES = {
  F2: [-640, -640],   // D2：2F → 1F（西南角空场）
  F4: [640, 640],     // D1：4F → 3F（东北角空场）
};

// 电梯停靠层（设计 §3.5）：2F/5F/7F 不停；z 取楼面标高（轿厢地板上表面与楼面齐平，零台阶）
const ELEV_STOPS = [
  { key: "stop_1", z: 0,    floor: "1F",  floorName: "f1" },
  { key: "stop_2", z: 432,  floor: "3F",  floorName: "f3" },
  { key: "stop_3", z: 576,  floor: "4F",  floorName: "f4" },
  { key: "stop_4", z: 864,  floor: "6F",  floorName: "f6" },
  { key: "stop_5", z: 1152, floor: "8F",  floorName: "f8" },
  { key: "stop_6", z: 2220, floor: "天台", floorName: "roof" },
];

// 已核对存在的模型（_vpkmodels.txt 命中），按主题分组
const MODELS = {
  lobby: ["models/props_mall/information_desk.mdl", "models/props_mall/mall_bench.mdl", "models/props_interiors/sofa01.mdl", "models/props_foliage/mall_big_plant01.mdl"],
  cubicle: ["models/props_interiors/desk_metal.mdl", "models/props_interiors/chair_office2.mdl", "models/props_interiors/file_cabinet1_group.mdl", "models/props_office/computer_monitor_01.mdl"],
  meeting: ["models/props_c17/furnituretable001a.mdl", "models/props_c17/furniturechair001a.mdl", "models/props_interiors/sofa01.mdl", "models/props_interiors/coffee_table_oval.mdl"],
  server: ["models/props/cs_office/computer_caseb.mdl", "models/props/cs_office/shelves_metal.mdl", "models/props/cs_office/shelves_metal1.mdl", "models/props/cs_office/file_cabinet1.mdl"],
  restaurant: ["models/props_interiors/table_cafeteria.mdl", "models/props_interiors/chair_cafeteria.mdl", "models/props_interiors/fridge_mini.mdl", "models/props_interiors/stove02.mdl", "models/props_office/vending_machine01.mdl"],
  equipment: ["models/props_mill/tank_medium01.mdl", "models/props_mill/tank_medium02.mdl", "models/coord2map/ac_outdoor_clean001.mdl", "models/props/de_train/lockers001a.mdl", "models/props_unique/generator_switch_01.mdl"],
  atlobby: ["models/props_mall/mall_bench.mdl", "models/props_interiors/sofa_chair01.mdl", "models/props_foliage/mall_big_plant01.mdl", "models/props_mall/information_desk.mdl"],
  // 【R601-v2】实拍确认 mall_display_06 / 06b / 06c 全部在主 VPK 中材质缺失，渲染成纯白线框架；
  //   furnituretable001a 同批实拍也出现白色线框轮廓。观景层只保留已实拍验证正常的模型。
  observation: ["models/props_interiors/sofa_chair01.mdl", "models/props_interiors/coffee_table_oval.mdl", "models/props_mall/mall_bench.mdl", "models/props_foliage/mall_big_plant01.mdl"],
  roof: ["models/props_buildings/watertower_001a.mdl", "models/props_rooftop/chimneypipe_cluster02a.mdl", "models/coord2map/ac_outdoor_clean001.mdl", "models/props_mill/tank_medium02.mdl"],
};

// 【R569 切片 A】F2 开放办公套件模型表（全部经 tool/r569_city_study4.py 核对 VPK 存在 + flags）：
//   优先选「不在 PHYSICS_ONLY 名单且 studiohdr.flags 带 STATIC_PROP」的模型走 prop_static，省 edict；
//   computer_monitor_01 是历史上被 vbsp 判为只能用 prop_physics 的模型，由 addProp 自动改判，
//   且只摆在桌面（不参与 NAV）。尺寸口径（u / 米）见 reports/r569_city_study4.md 表 2。
const OFFICE_KIT_MODELS = {
  desk: "models/props_interiors/desk_metal.mdl",            // 单人工位桌 34.0×79.2×33.3u（0.86×2.01×0.85m）
  execDesk: "models/props_office/desk_01.mdl",              // 主管大班台 44.7×108.1×36.8u（1.14×2.75×0.93m）
  chair: "models/props/cs_office/chair_office.mdl",         // 办公椅 30.7×28.7×50.7u（静态可用，非 chair_office2）
  monitor: "models/props_office/computer_monitor_01.mdl",   // 显示器 13.6×28.2×27.5u（prop_physics）
  cabinet: "models/props_office/file_cabinet_03.mdl",       // 桌下文件柜 25.7×38.7×57.0u
  groupCabinet: "models/props_interiors/file_cabinet1_group.mdl", // 三联档案柜 28.5×65.9×65.0u
  shelves: "models/props/cs_office/shelves_metal.mdl",      // 金属货架 32.2×68.0×83.3u
  printer: "models/props_interiors/printer.mdl",            // 打印机 34.8×33.2×22.2u
  paperTray: "models/props_interiors/paper_tray.mdl",       // 纸盘 22.0×16.6×9.2u
  phone: "models/props_interiors/phone.mdl",                // 座机 19.1×15.0×11.8u
  water: "models/props_interiors/water_cooler.mdl",         // 饮水机 20.0×16.8×68.2u
  coffee: "models/props_interiors/coffee_maker.mdl",        // 咖啡机 17.9×13.6×21.3u
  microwave: "models/props/cs_office/microwave.mdl",        // 微波炉 35.1×26.2×20.5u
  fridge: "models/props_interiors/fridge_mini.mdl",         // 小冰箱 22.9×26.1×34.8u
  sofa: "models/props_interiors/sofa01.mdl",                // 沙发 43.9×110.1×40.2u
  plant: "models/props_foliage/mall_big_plant01.mdl",       // 大绿植 72.6×93.3×95.1u（吊顶 112u 下可放）
  trash: "models/props/cs_office/trash_can.mdl",            // 矮垃圾桶 23.9×17.2×24.3u
  recessed: "models/props/cs_office/light_inset.mdl",       // 嵌入筒灯 15.0×15.0×5.2u
};

// 复用基线编译已通过的材质
const MAT = {
  // 【R567】室内四类自研 1024² BGR888：水磨石地面 / 内墙乳胶漆 / 矿棉板天花 / 拉丝钢板（wallAlt）
  floor: "coord2map/floor_terrazzo",
  wall: "coord2map/facade_concrete",   // 外墙立面（带对拉螺栓孔 + 板缝）
  wallAlt: "coord2map/metal_panel",
  ceil: "coord2map/ceiling_tile",
  glass: "glass/urban_glass_03",
  // 【R570】可看内外的半透明幕墙玻璃（R565 已部署，1024² DXT5 / $translucent / $nocull）：
  //   落地玻璃带、玻璃廊桥的玻璃面统一用它，uv=0.5625 时 1024 贴图铺 576u、4×4 窗格各 144u≈3.65m（与层高一致）。
  curtain: "coord2map/curtain_glass",
  trim: "coord2map/shopfront",
  // 内部隔墙/核心筒/电梯井/楼梯侧墙：无孔无板缝内墙乳胶漆
  wallInterior: "coord2map/wall_interior",
  // 【R567 第三批】门窗自研材质：喷塑钢质防火门板 / 深灰铝门窗框 / 胡桃木饰面门板
  doorSteel: "coord2map/door_steel",
  frameAlu: "coord2map/frame_alu",
  // 【R571g】深炭灰石墨铝板：幕墙层间窗槛墙 + 转角巨柱包板
  towerClad: "coord2map/tower_clad",
  doorWood: "coord2map/door_wood",
};

// 【R567】金属拉丝钢板盒（模块级，供 buildCityTower / layoutForFloor / buildStairs 跨函数共用）：
//   METAL_MATS 实心盒（塔身外壳、楼梯井断点封堵）；METAL_DETAIL 薄板（隔板/机柜/竖梃/横梁，底面 NODRAW）。
//   uv 0.075（世界单位/纹素）→ 1024 贴图铺 76.8u≈1.95m，2×2 拉丝板各 ~0.98m。
// 盒底统一 NODRAW：实心盒底面（压在楼板/墙内不可见）若贴天花/金属/铝，会被按 0.092/0.075/0.02
// 铺成 19cm/5cm 迷你格（ceiling_tile 0.075×12、0.02×12 残留来源）；不可见面直接 NODRAW，不混用不同尺度 uv。
const METAL_MATS = { top: MAT.wallAlt, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
const METAL_DETAIL = { top: MAT.wallAlt, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
// 【R567 第三批】铝框收口条（幕墙竖梃/横梁、门套）：frame_alu，uv 0.02 → 1024 贴图铺 20.5u≈0.52m（砂纹铝近景）。
const ALU_MATS = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: "TOOLS/TOOLSNODRAW", uv: 0.02 };
const ALU_DETAIL = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: "TOOLS/TOOLSNODRAW", uv: 0.02 };

// 【R570 玻璃专项】落地玻璃与玻璃廊桥的共享几何常量（局部坐标：相对塔心/塔基，单位 u）：
//   ① F8 观景前厅四面落地玻璃带 z[1152,1296]：原 16u 世界外壳墙带取消，改半透明玻璃 detail + 铝竖梃/上下横梁；
//   ② F7 西翼（空中大堂）落地玻璃带 z[1008,1144]：与 F8 西侧 1152 起连续成两层通高玻璃幕墙（1144–1152 为楼板边）；
//   ③ F3 西北会议室北侧（北墙）开 112×128u 门洞，接一座横跨塔楼与北侧合成楼（bldg0，南缘局部 y=980）
//      的玻璃廊桥：外宽 128（内净 112）、长 184（y=800→984）、净高 128（z=432→560），三面玻璃 + 玻璃顶 + 铝框。
const GLASS_UP = {
  uv: 0.5625,                   // 1024 贴图铺 576u，4×4 格 = 每格 144u（与层高同尺度）
  f7Z0: 1008, f7Z1: 1144,       // 【R571】F7 空中大堂四面整层落地玻璃（由 R570 西翼扩为四面）
  f7WestZ0: 1008, f7WestZ1: 1144, // 兼容 R570 旧函数字段（R571 新立面不再单独用西翼）
  f8Z0: 1152, f8Z1: 1296,       // F8 四面落地玻璃带（与层高 144u 完全对齐）
  // 【R571】每面 4 根竖向巨型铝肋（间距 336u≈8.5m），贯通 F2–塔身；北面 x=-504 让开 F3 廊桥门洞（-640..-528）
  finPositions: [-504, -168, 168, 504],
  finW: 24, finOut: 36,
  // 【R586】细竖梃：在巨肋之间补齐 5 根/面（最大模数 168u≈4.3m），宽 8u、外凸 12u，
  //   z 288–2220 贯通 F2–上部幕墙；北面 -672 与廊桥门洞(-640..-528)留 20u 净距，南面起于雨棚顶 288 之上。
  mullionPositions: [-672, -336, 0, 336, 672],
  mullionW: 8, mullionOut: 12,
  crownTop: 3300,               // 塔冠尖顶总高（局部 z；对齐 R564 设计 3300u≈83.8m）
  mullionY: [-672, -448, -224, 0, 224, 448, 672], // R570 旧竖梃字段（旧函数不再调用，保留避免引用报错）
  bridge: {
    x0: -648, ix0: -640, ix1: -528, x1: -520, // 外宽 128、两侧玻璃各 8、内净 112（门洞同宽）
    y0: 800, y1: 984,             // 塔楼北外墙外表面 → 合成楼南墙内 4u（咬合封缝）
    yGlass0: 976,                 // 端头玻璃前表面（y 976–984，厚 8，贴住合成楼墙面）
    z0: 432, z1: 560,             // 桥面完成面（=F3 楼面）→ 玻璃顶底面，净高 128
    zSlab0: 416, zRoof1: 568,     // 桥面板底 / 玻璃顶顶面（板厚 16、顶玻璃厚 8）
    postYs: [804, 892, 976],      // 沿桥长 3 道铝门式刚架中心（两端 + 中段）
    buildFaceY: 980,              // 北侧合成楼南墙面局部 y（世界 cy+980=-2390），仅用于统计/报告
  },
};

// 外墙立面贴图缩放（uv = 世界单位/纹素；整张 1024 贴图铺 1024*uv 世界单位）。
// 贴图 4 列×4 行板、单板 256px；目标单板宽 ≈63u（1.6m）→ 1024 铺 252u → FACADE_UV = 252/1024 ≈ 0.246，取 0.25
//   （0.25 恰好是起源默认口径：1024 贴图铺 256u≈6.5m，单板 64u=1.63m，螺栓孔 8.4px≈5.3cm，板缝 7px≈1.8cm）。
//   【R567 裁定】22:32 实拍证实此前 4.06 把方向写反：1024 贴图铺 4157u≈105m，整面糊成"米灰光板"。
const FACADE_UV = 0.25;

// 只能以 prop_physics 出现的模型：写成 prop_static 会被 vbsp 静默删除（日志原文
// "must be used on a dynamic entity (i.e. prop_physics). Deleted."）。名单来自本轮
// 实测编译日志逐条核对，新增报错模型照此补。判定为子串匹配。
const PHYSICS_ONLY_MODELS = [
  "props_interiors/chair_office2.mdl",
  "props_office/computer_monitor_01.mdl",
  "props_c17/furnituretable001a.mdl",
  "props_c17/furniturechair001a.mdl",
  "props/cs_office/computer_caseb.mdl",
  "props/cs_office/file_cabinet1.mdl",
  "props_interiors/chair_cafeteria.mdl",
  "props/de_train/lockers001a.mdl",
  "props_unique/generator_switch_01.mdl",
  // 【R569 实测】素材 flags 带 STATIC_PROP，但 vbsp 仍报 must be used on a dynamic entity 并删静态实例：
  "props_interiors/phone.mdl",
  "props/cs_office/trash_can.mdl",
  "props_interiors/coffee_maker.mdl",
  "props/cs_office/microwave.mdl",
];
const isPhysicsOnly = (mdl) => typeof mdl === "string" && PHYSICS_ONLY_MODELS.some((k) => mdl.includes(k));

// 矩形挖洞：把一张楼板矩形按每个洞口切分成不重叠的剩余矩形（模块作用域，供楼板与天台板复用）
function cutRects(rects, h) {
  const out = [];
  const [hx0, hy0, hx1, hy1] = h;
  for (const r of rects) {
    const [x0, y0, x1, y1] = r;
    if (hx1 <= x0 || hx0 >= x1 || hy1 <= y0 || hy0 >= y1) { out.push(r); continue; }
    if (x0 < hx0) out.push([x0, y0, hx0, y1]);
    if (x1 > hx1) out.push([hx1, y0, x1, y1]);
    if (y0 < hy0) out.push([Math.max(x0, hx0), y0, Math.min(x1, hx1), hy0]);
    if (y1 > hy1) out.push([Math.max(x0, hx0), hy1, Math.min(x1, hx1), y1]);
  }
  return out;
}

/**
 * 生成 T1 塔。
 * @param {import("./vmf.mjs").VmfDoc} doc
 * @param {object} ctx
 * @param {number} ctx.cx  塔心 X（世界坐标）
 * @param {number} ctx.cy  塔心 Y（世界坐标）
 * @param {number} ctx.gz  地面标高（世界坐标 Z，取地形 H）
 * @param {()=>number} ctx.rng  随机源（与主流程同种子，保证可复现）
 * @param {object} ctx.stats 主流程统计对象（回写 cityTower 元数据供探针读取）
 */
// ============================================================================
// 【R580】霓虹氛围系统：把 city 从“白天玻璃写字楼”点亮为赛博夜市级别的城市中心。
//   用户 2026-12-20 反馈：“没有霓虹灯，氛围，懂？”
//   设计（主代理裁定，质量优先）：
//     ① 全部霓虹构件用 UnlitGeneric 自发光材质薄板（func_detail，每件 1 刷），不靠烘焙；
//     ② 竖管（neon_tube_*）横截面在 u 方向，横带（neon_bar_*）横截面在 v 方向，
//        uv = 截面厚度 / 64，保证沿长度平铺无点阵/接缝；
//     ③ 入口雨棚包边品红+青、门厅两侧霓虹门柱、5 块中英双语灯箱招牌（城市中心/夜市/24H便利店/霓虹酒店/电玩城）、
//        F1 橱窗踢脚灯带、塔身 8 条通高竖向灯管、2038 腰线环与 2460 塔冠环、F3 玻璃廊桥底灯带；
//     ④ 室内霓虹灯带 9 刷：F5 吧台前脸青色灯带 + F7 空中大堂天花四边灯槽（南品红/北青/西品红/东青）
//        + F8 观景层天花四边灯槽（南青/北紫/西紫/东青），让室内四站也有可见霓虹线；
//     ⑤ 彩色点光（light 实体，0 刷）共 20 盏：门厅/餐厅/空中大堂/观景层/雨棚/招牌洗墙/广场灯柱/塔冠/廊桥，
//        强度 60–170、距离 260–700，只做局部染色，避免全屋过曝或色彩污染。
//   预算：41 个 detail 刷 + 20 盏灯（VMF 总刷 8131 → 8172，上限 8192 留 20 余量）。
// ============================================================================
function buildNeonAtmosphere({ addDetail, addEntity, wx, wy, wz, H, gz, r }) {
  const TUBE = (c) => `coord2map/neon_tube_${c}`;   // 竖向灯管
  const BAR = (c) => `coord2map/neon_bar_${c}`;     // 横向灯带
  const SIGN = (n) => `coord2map/${n}`;             // 灯箱招牌
  let brushes = 0, lights = 0;

  // 单材质自发光 detail 盒：mats 顶/侧/底同贴图，uv 由调用方精确换算
  function neonBox(x0, y0, z0, x1, y1, z1, mat, uv) {
    addDetail(x0, y0, z0, x1, y1, z1, { top: mat, side: mat, bottom: mat, uv });
    brushes++;
  }
  // 竖向灯管：截面 8×8（或 16×16），横截面在 x/y 的小边 → uv = 小边 / 64
  function vTube(c, x0, y0, z0, x1, y1, z1) {
    const th = Math.min(Math.abs(x1 - x0), Math.abs(y1 - y0));
    neonBox(x0, y0, z0, x1, y1, z1, TUBE(c), +(th / 64).toFixed(5));
  }
  // 横向灯带（贴竖墙面）：厚度在 z 向，uv = (z1-z0)/64，使亮芯居中于带高
  function hBar(c, x0, y0, z0, x1, y1, z1) {
    const th = Math.abs(z1 - z0);
    neonBox(x0, y0, z0, x1, y1, z1, BAR(c), +(th / 64).toFixed(5));
  }
  // 底面/仰视灯带（廊桥底）：亮芯在 u 的小边（x 向宽 8），v 沿桥长均匀 → 用 TUBE
  function underTube(c, x0, y0, z0, x1, y1, z1) {
    const th = Math.abs(x1 - x0);
    neonBox(x0, y0, z0, x1, y1, z1, TUBE(c), +(th / 64).toFixed(5));
  }
  // 灯箱招牌：320×80 → uv 0.625；360×90 同比例 0.703125（512×128 四比一贴图整幅铺满）
  function signBoard(mat, x0, y0, z0, x1, y1, z1, uv) {
    neonBox(x0, y0, z0, x1, y1, z1, SIGN(mat), uv);
  }
  // 彩色点光：local 坐标 → 世界坐标；lightHDR 沿用现有灯写法
  function neonLight(lx, ly, lz, color, dist) {
    addEntity("light", {
      origin: `${wx(lx)} ${wy(ly)} ${wz(lz)}`,
      _light: color, _distance: String(dist), _lightHDR: "-1 -1 -1 1",
    });
    lights++;
  }

  // ── ① 南入口雨棚：外沿品红横带 + 两翼青色侧带（沿封边梁外表面，z 200–220）──
  const CY0 = -H - 280;
  hBar("magenta", -250, CY0 - 20, 200, 250, CY0 - 10, 220);   // 雨棚正外沿
  hBar("cyan", -268, CY0 - 4, 200, -260, -H - 4, 220);        // 西翼侧边
  hBar("cyan", 260, CY0 - 4, 200, 268, -H - 4, 220);          // 东翼侧边

  // ── ② 门厅霓虹门柱：雨棚外 2 根独立发光柱（西青东品红），站立广场形成入口仪式感 ──
  vTube("cyan", -296, -1120, 0, -280, -1104, 200);
  vTube("magenta", 280, -1120, 0, 296, -1104, 200);

  // ── ③ 5 块霓虹灯箱招牌（全部中英双语，UnlitGeneric 自发光）──
  signBoard("neon_sign_city", -180, -H - 296, 218, 180, -H - 286, 308, 0.703125);      // 雨棚上方主招牌：城市中心
  signBoard("neon_sign_night", -740, -H - 18, 212, -420, -H - 6, 292, 0.625);          // 南立面左：夜市
  signBoard("neon_sign_open", 420, -H - 18, 212, 740, -H - 6, 292, 0.625);             // 南立面右：24H 便利店
  signBoard("neon_sign_hotel", -H - 18, -160, 212, -H - 6, 160, 292, 0.625);           // 西立面：霓虹酒店
  signBoard("neon_sign_arcade", H + 6, -160, 212, H + 18, 160, 292, 0.625);            // 东立面：电玩城

  // ── ④ F1 落地橱窗踢脚灯带：贴外墙外表面 z 18–26，勾出整圈首层轮廓 ──
  hBar("cyan", -748, -H - 12, 18, -300, -H - 4, 26);           // 南左
  hBar("amber", 300, -H - 12, 18, 748, -H - 4, 26);            // 南右（夜市暖调）
  hBar("cyan", -H - 12, -748, 18, -H - 4, 748, 26);            // 西
  hBar("magenta", H + 4, -748, 18, H + 12, 748, 26);           // 东

  // ── ⑤ 塔身通高竖向灯管 8 条（z 300–2000，位于竖肋 ±504 与转角巨柱 740 之间的空档 ±700）──
  const ZV0 = 300, ZV1 = 2000;
  vTube("magenta", -704, -H - 10, ZV0, -696, -H - 2, ZV1);     // 南左 品红
  vTube("cyan", 696, -H - 10, ZV0, 704, -H - 2, ZV1);          // 南右 青
  vTube("cyan", -704, H + 2, ZV0, -696, H + 10, ZV1);          // 北左 青
  vTube("magenta", 696, H + 2, ZV0, 704, H + 10, ZV1);         // 北右 品红
  vTube("magenta", -H - 10, -704, ZV0, -H - 2, -696, ZV1);     // 西前 品红
  vTube("cyan", -H - 10, 696, ZV0, -H - 2, 704, ZV1);          // 西后 青
  vTube("cyan", H + 2, -704, ZV0, H + 10, -696, ZV1);          // 东前 青
  vTube("amber", H + 2, 696, ZV0, H + 10, 704, ZV1);           // 东后 琥珀

  // ── ⑥ 2038 腰线霓虹环（四边，避开转角巨柱 740–852）──
  hBar("magenta", -730, -H - 10, 2038, 730, -H - 2, 2050);     // 南
  hBar("magenta", -730, H + 2, 2038, 730, H + 10, 2050);       // 北
  hBar("cyan", -H - 10, -730, 2038, -H - 2, 730, 2050);        // 西
  hBar("cyan", H + 2, -730, 2038, H + 10, 730, 2050);          // 东

  // ── ⑦ 2460 塔冠霓虹环：贴主连接环梁（外表面 y/x = ±736）外侧 ──
  hBar("magenta", -748, -744, 2456, 748, -736, 2470);          // 南
  hBar("cyan", -748, 736, 2456, 748, 744, 2470);               // 北
  hBar("cyan", -744, -736, 2456, -736, 736, 2470);             // 西
  hBar("magenta", 736, -736, 2456, 744, 736, 2470);            // 东

  // ── ⑧ F3 玻璃廊桥底灯带：沿桥面主梁两侧下缘（x=-652..-644 与 -524..-516，y 804–980）──
  const BZ0 = 408, BZ1 = 414;
  underTube("cyan", -652, 804, BZ0, -644, 980, BZ1);
  underTube("magenta", -524, 804, BZ0, -516, 980, BZ1);

  // ── ⑨ 室内霓虹灯带 9 刷（全为贴墙/贴梁的 Unlit 薄板，不占 NAV 行走空间）──
  // F5 餐厅：北侧吧台前脸（吧台盒 y 640..700，前脸 y=640）青色灯带一条
  hBar("cyan", -500, 632, 784, 500, 640, 792);
  // F7 空中大堂：天花内缘四边灯槽（顶板底 1144，灯槽 z 1132–1140 贴顶；距玻璃 16–24u）
  hBar("magenta", -760, -784, 1132, 760, -776, 1140);   // 南
  hBar("cyan", -760, 776, 1132, 760, 784, 1140);       // 北
  hBar("magenta", -784, -760, 1132, -776, 760, 1140);   // 西
  hBar("cyan", 776, -760, 1132, 784, 760, 1140);       // 东
  // F8 观景层：天花内缘四边灯槽（顶板底 1288，灯槽 z 1276–1284 贴顶）
  hBar("cyan", -760, -784, 1276, 760, -776, 1284);      // 南 青
  hBar("violet", -760, 776, 1276, 760, 784, 1284);     // 北 紫
  hBar("violet", -784, -760, 1276, -776, 760, 1284);    // 西 紫
  hBar("cyan", 776, -760, 1276, 784, 760, 1284);        // 东 青

  // ── ⑩ 彩色点光（0 刷）：室内 9 盏 + 室外 11 盏，共 20 盏，只做局部染色 ──
  // 室内 · F1 大堂入口两侧（品红+青）：R580 首拍 lobby_f 过曝 29%，由 135 降到 70 并外移到玻璃角
  neonLight(-300, -720, 180, "255 64 205 70", 380);
  neonLight(300, -720, 180, "64 224 255 70", 380);
  // 室内 · F4 服务器层冷蓝（机房霓虹感，低强度不冲白拉丝钢）
  neonLight(0, 520, 680, "80 130 255 105", 420);
  // 室内 · F5 餐厅（品红+青双色，吧台/餐区氛围）
  neonLight(-420, -420, 840, "255 76 196 125", 480);
  neonLight(420, 300, 840, "70 220 255 120", 480);
  // 室内 · F7 空中大堂（青+品红，两端对角）
  neonLight(-480, -480, 1110, "64 224 255 130", 520);
  neonLight(480, 480, 1110, "255 64 205 130", 520);
  // 室内 · F8 观景前厅（紫+青，配落地窗夜景）
  neonLight(0, -520, 1240, "160 96 255 130", 520);
  neonLight(520, 0, 1240, "64 224 255 120", 500);
  // 【R596】F8 观景层四向补光：R595 全量实拍里 f8_obs_右 亮度 35.3（<40 暗片门禁）、上 39.4，
  //   两盏原灯只在南侧/东侧中心，西南、北侧转角墙面偏黑；补西中心紫光 + 北中心青光各一盏
  //   （走彩色霓虹通道 ×0.45 后约 70 级，不冲亮整体曝光，只抬 F8 室内暗角）。
  // 【R601】f8_obs 暗角补 3 盏暖白功能光（核心墙两角 + 坡道吊顶下缘）：
  //   此前 F8 全部是彩色霓虹，缺办公/观景前厅的暖白功能照明，西南/北侧暗片贴门槛；
  //   同时把最暗的西/北两盏彩色补光各降约 20%，保持冷暖层次不过曝。
  neonLight(-690, -690, 1240, "255 230 200 140", 400);
  neonLight(690, -690, 1240, "255 230 200 140", 400);
  neonLight(-500, 500, 1240, "255 230 200 130", 400);
  neonLight(-520, 0, 1240, "190 110 255 130", 520);
  neonLight(0, 520, 1240, "64 224 255 120", 520);
  // 【R597】f8_obs 右向机位 (480,-480) 头顶是楼梯坡道大吊顶斜面，纯深色吸光，R596a 实拍均值 37.1<40；
  //   在东南角吊顶下加一盏琥珀色霓虹下照（高饱和走彩色通道 ×0.45≈95 级，距 460），只洗亮这个暗角。
  neonLight(430, -430, 1262, "255 186 96 210", 460);
  // 【R603-Q5】F8 后向/右向复核补光：观景层西北/东南两面仍偏暗，天花矿棉板读成一片灰黑。
  //   中心加一盏低强度冷白（不盖过紫/青霓虹），东南角补一盏暖白洗墙，拉出功能照明层次而不冲高地板曝光。
  // 【R604】F8 二轮补光：Q5 后向/右向仍约 54 级偏暗，天花与西北/东北角读成灰黑；
  //   注意本图夜景全局 night-light-scale≈0.2，灯值需按未缩放原值给（280–360→最终 56–72）；
  //   中心冷白洗亮天花，东北角/东南角补暖白，西中补中性白，仅抬高照度下限、不夺紫/青霓虹主色。
  neonLight(0, 0, 1258, "214 228 255 360", 680);
  neonLight(600, -600, 1238, "255 230 204 320", 480);
  neonLight(560, 560, 1244, "255 232 208 330", 460);
  neonLight(-640, 120, 1244, "230 236 255 290", 420);
  // 室外 · 入口雨棚正中品红顶光 + 两柱洗地
  neonLight(0, CY0 + 140, 184, "255 64 205 150", 360);
  neonLight(-288, -1112, 110, "64 224 255 140", 340);
  neonLight(288, -1112, 110, "255 64 205 140", 340);
  // 室外 · 招牌洗墙（左夜市琥珀 / 右便利店青 / 西酒店品红 / 东电玩城紫）
  neonLight(-580, -H - 60, 250, "255 170 70 110", 300);
  neonLight(580, -H - 60, 250, "70 220 255 110", 300);
  neonLight(-H - 60, 0, 250, "255 64 205 110", 300);
  neonLight(H + 60, 0, 250, "160 96 255 110", 300);
  // 室外 · 腰线圈彩色泛光（西南品红、东北青）
  neonLight(-680, -680, 1980, "255 64 205 120", 620);
  neonLight(680, 680, 1980, "64 224 255 120", 620);
  // 室外 · 廊桥底双色下照（照亮桥下入口通道）
  neonLight(-640, 892, 392, "64 224 255 115", 300);
  neonLight(-528, 892, 392, "255 64 205 115", 300);

  return { brushes, lights };
}

export function buildCityTower(doc, ctx) {
  const { cx, cy, gz, rng } = ctx;
  const stats = ctx.stats || {};
  const H = TOWER.half, C = TOWER.coreHalf, W = TOWER.wallT, DW = TOWER.doorW;
  const r = (v) => Math.round(v);

  // 局部坐标 → 世界坐标辅助
  const wx = (x) => r(cx + x);
  const wy = (y) => r(cy + y);
  const wz = (z) => r(gz + z);

  // 材质盒：底面（板底/墙底）一律可见天花材质，避免抬头被 NODRAW 剔除透视到上层/天空；
  // 埋地板在调用处单独传 bottom=NODRAW 覆盖。
  // 【R567 UV·纠偏】uv = 世界单位/纹素（整张 1024 贴图铺 1024*uv 单位；越小越细）：
  //   boxMats/slabMats 顶面水磨石/天花：uv 0.092（1024 铺 94u≈2.4m，4×4 砖各 60cm，与吊顶 600×600 对齐）；
  //   intWallMats 内墙乳胶漆：uv 0.10（1024 铺 102u≈2.6m，一层墙高内滚涂纹/细裂清晰）；
  //   METAL 拉丝钢板 0.075（1.95m 一铺，2×2 板各 ~1m）；FACADE_UV=0.25（6.5m 一铺，板 1.6m）。
  // 地面/楼板混合盒：顶面水磨石、底面天花；侧墙用内墙乳胶漆，不再挂外墙 facade（外墙立面只走 facadeMats 0.25），
  // 避免 facade 被 0.092 口径铺成 2.4m 大板（此前 facade 0.092×460 残留来源）。
  const boxMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.092 };
  const wallMats = { top: MAT.wall, side: MAT.wall, bottom: MAT.ceil };
  // 外墙专用盒：立面用 facade 贴图并按 FACADE_UV 缩放板节奏；内部隔墙仍走 intWallMats。
  const facadeMats = { top: MAT.wall, side: MAT.wall, bottom: MAT.ceil, uv: FACADE_UV };
  // 内墙专用盒：顶面地板、侧墙乳胶漆、底面天花（核心筒/电梯井/楼梯侧墙）
  const intWallMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.10 };
  const ceilMats = { top: MAT.ceil, side: MAT.wallAlt, bottom: MAT.ceil };
  // 楼板盒：顶面地板、侧面内墙、底面（=下一层天花）用可见天花材质，避免抬头被 NODRAW 剔除透视到上层/天空
  const slabMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.092 };

  const solids = { shells: 0, details: 0, props: 0, entities: 0 };

  // —— 工具：相对坐标画一块世界层实心盒 ——
  function addBox(x0, y0, z0, x1, y1, z1, mats = boxMats) {
    doc.box(wx(x0), wy(y0), wz(z0), wx(x1), wy(y1), wz(z1), mats);
    solids.shells++;
  }
  // 工具：func_detail 装饰盒（不分割 leaf、不增 portal）
  function addDetail(x0, y0, z0, x1, y1, z1, mats = boxMats) {
    doc.beginDetail();
    doc.box(wx(x0), wy(y0), wz(z0), wx(x1), wy(y1), wz(z1), mats);
    doc.endDetail();
    solids.details++;
  }
  // 工具：实体放置
  function addEntity(classname, kv, outputs) {
    doc.entity(classname, kv, outputs || null);
    solids.entities++;
  }
  // 工具：放一个已核对模型的静态道具（原点抬高 4u，避免落在楼板面被判埋进实体）；
  // 物理专用模型自动改判 prop_physics，否则 vbsp 会静默删除实体。
  function addProp(model, x, y, z, yaw, solid = 6) {
    const cls = isPhysicsOnly(model) ? "prop_physics" : "prop_static";
    addEntity(cls, {
      model, origin: `${wx(x)} ${wy(y)} ${wz(z + 4)}`,
      angles: `0 ${r(yaw || 0)} 0`, skin: "0", solid: String(solid),
    });
    solids.props++;
  }

  // 一条带 56u 门洞的隔墙：沿 x 轴方向布置在 y=wallY，x 区间 [x0,x1]，门洞居中
  // gapX 为门洞中心 x；墙分两段，门洞净宽 56（零穿模，与 gate 口径一致）
  function wallXWithDoor(y, x0, x1, gapX, z0, z1, mats = wallMats) {
    const g0 = gapX - DW / 2, g1 = gapX + DW / 2;
    if (g0 - x0 > W) addBox(x0, y - W / 2, z0, g0, y + W / 2, z1, mats);
    if (x1 - g1 > W) addBox(g1, y - W / 2, z0, x1, y + W / 2, z1, mats);
  }
  // 一条带 56u 门洞的隔墙：沿 y 轴方向布置在 x=wallX，y 区间 [y0,y1]
  function wallYWithDoor(x, y0, y1, gapY, z0, z1, mats = wallMats) {
    const g0 = gapY - DW / 2, g1 = gapY + DW / 2;
    if (g0 - y0 > W) addBox(x - W / 2, y0, z0, x + W / 2, g0, z1, mats);
    if (y1 - g1 > W) addBox(x - W / 2, g1, z0, x + W / 2, y1, z1, mats);
  }

  // ────────────────────────────────────────────────────────────────────
  // 1. 外部壳体（R571 真立面）：不再建满高实心外墙 + 烘焙窗格贴图。
  //    真实楼层窗带（F1 大堂橱窗、F2–F6 标准层窗带、F7/F8 四面落地玻璃、9F–塔冠玻璃幕墙）、
  //    巨型竖肋、竹节腰线、转角巨柱、塔冠、入口雨棚统一由 buildRealFacade 生成；
  //    玻璃/竖肋/腰线/塔冠均为 func_detail（不增世界 leaf/portal），F3 廊桥门洞仍按旧几何留洞。
  // ────────────────────────────────────────────────────────────────────
  const shellTop = TOWER.roofZ;
  const GU = GLASS_UP, SB = GU.bridge;
  // 基座厚板（埋入地形，避免悬空）
  addBox(-H, -H, -24, H, H, 0, { top: MAT.floor, side: MAT.wall, bottom: "TOOLS/TOOLSNODRAW" });
  // 【R566】墙外临街地面外扩：地形只铺路线走廊 REGION，主塔墙外易落掩码外导致脚下悬空；
  //   基座外补一圈 OUT_E=520u 的人行道薄盒，保证 6~8m 外墙实拍视点脚下连续。
  //   塔内部分被基座/楼板盖住不可见；外露边侧/底走 NODRAW，避免立一圈 24u 墙裙。
  const OUT_E = 520;
  addBox(-H - OUT_E, -H - OUT_E, -24, H + OUT_E, H + OUT_E, 0,
    // 【R572】塔基外圈铺装改用冷灰大板广场石（原 ground_sidewalk_a 红砖在暖光下呈橙褐花斑）
    { top: "coord2map/ground_plaza_city", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
  // 【R567-b9】塔基外圈坡裙：塔基标高对齐街面平台后（coord2map: gz = H+40，人行道顶 H+38 +2），
  //   基座外沿比周边地形（H）高约 40u，不接坡就是一圈 40u 直崖（nav step 上限 18u 跨不过去）。
  //   做法：基座外沿再外扩 SW=160u 铺一圈缓坡（落差 38u → 坡度 13.4°，≤25° 可走），
  //   顶面沿用基座铺装、侧面用路肩土，外沿落到地形上方 2u（世界 H+2）。
  //   四块梯形坡面：南/北通长（含四角），东/西夹在 y∈[-O,O]，彼此不重叠。
  const SW = 160;
  const O = H + OUT_E;                          // 基座外沿半宽（相对塔心）
  // 【R599】坡体侧面也由 ground_soil 改为广场石：塔基外圈不再露出一圈棕色泥地坡面，
  //   与顶面铺装和周边地形连成完整灰石广场。
  const _skMats = { top: "coord2map/ground_plaza_city", side: "coord2map/ground_plaza_city", bottom: "TOOLS/TOOLSNODRAW" };
  const _skBot = wz(-96);                       // 坡体底面压进地形/基座以下，避免悬空
  const _P4 = (x, y, z) => ({ x: wx(x), y: wy(y), z: wz(z) });
  // 南坡（内沿 y=-O z=0 → 外沿 y=-O-SW z=-38）
  doc.wedge([_P4(-O - SW, -O, 0), _P4(O + SW, -O, 0), _P4(O + SW, -O - SW, -38), _P4(-O - SW, -O - SW, -38)], _skBot, _skMats);
  // 北坡
  doc.wedge([_P4(-O - SW, O, 0), _P4(O + SW, O, 0), _P4(O + SW, O + SW, -38), _P4(-O - SW, O + SW, -38)], _skBot, _skMats);
  // 西坡
  doc.wedge([_P4(-O, -O, 0), _P4(-O, O, 0), _P4(-O - SW, O, -38), _P4(-O - SW, -O, -38)], _skBot, _skMats);
  // 东坡
  doc.wedge([_P4(O, -O, 0), _P4(O + SW, -O, -38), _P4(O + SW, O, -38), _P4(O, O, 0)], _skBot, _skMats);
  solids.shells += 4;

  // 【R571】真立面整套：真实窗带/四面落地玻璃/玻璃幕墙/竖肋腰线/转角巨柱/塔冠/入口雨棚/玻璃廊桥。
  //   注：addDetail/addBox 闭包已逐刷累计 solids.details / solids.shells，此处不再重复累加。
  const facadeStats = buildRealFacade(doc, {
    cx, cy, gz, H, W, doorGap: 112, doorH: 144, r, rng,   // 【R574】主入口门洞由 56u 放宽到 224u（5.7m 宽幅门厅），内部门洞仍 56u
    addBox, addDetail, addEntity, MAT, facadeMats, slabMats, FLOORS,
  });
  const glassStats = facadeStats.glassStats;
  const winStats = facadeStats.winStats;
  // 【R580】霓虹氛围系统：41 个自发光 detail 刷 + 20 盏彩色点光（详见函数头注释）
  const neonStats = buildNeonAtmosphere({ addDetail, addEntity, wx, wy, wz, H, gz, r });
  if (stats && typeof stats === "object") stats.neon = neonStats;

  // 不开放塔身（1296–2220）：核心筒四周填实，中央 ±120 电梯井留空贯通到天台。
  // 四块拼：左右两条 + 上下两条，把电梯井道从填实里剔除，轿厢可上到 2220。
  addBox(-C, -C, TOWER.sealedZ, -120, C, shellTop, METAL_MATS);
  addBox(120, -C, TOWER.sealedZ, C, C, shellTop, METAL_MATS);
  addBox(-120, -C, TOWER.sealedZ, 120, -120, shellTop, METAL_MATS);
  addBox(-120, 120, TOWER.sealedZ, 120, C, shellTop, METAL_MATS);

  // ────────────────────────────────────────────────────────────────────
  // 2. 标准层楼板 / 核心筒墙 / 外围房间隔墙 / 主题道具
  // ────────────────────────────────────────────────────────────────────
  const floorMeta = [];

  // 竖向井道洞口：电梯井 + 坡道梯 A（西整条）/ B（东整条）；每层楼板必须挖空，坡道/电梯才能穿出本层
  const SHAFT_HOLES = [
    [-120, -120, 120, 120],   // 电梯轿厢井道
    [-360, -360, -130, 360],  // 坡道梯 A（西侧整条）
    [130, -360, 360, 360],    // 坡道梯 B（东侧整条）
  ];

  // 按洞口切楼板：统一矩形切洞——先切落差 96×96 真开口，再切电梯井/两个坡道井；
  // 外围环廊/房间整片铺（核心筒以外），核心筒剩余楼面逐块铺。
  function emitSlab(z0, hole, mats) {
    // 外围环廊 + 房间：整片铺（核心筒以外）
    addBox(-H, -H, z0 - 8, -C, H, z0, mats);
    addBox(C, -H, z0 - 8, H, H, z0, mats);
    addBox(-C, -H, z0 - 8, C, -C, z0, mats);
    addBox(-C, C, z0 - 8, C, H, z0, mats);
    // 核心筒矩形：先切落差洞，再切电梯井/坡道井
    let rects = [[-C, -C, C, C]];
    if (hole) {
      const [hx, hy] = hole, hh = 48;
      rects = cutRects(rects, [hx - hh, hy - hh, hx + hh, hy + hh]);
    }
    for (const h of SHAFT_HOLES) rects = cutRects(rects, h);
    for (const [x0, y0, x1, y1] of rects) {
      if (x1 - x0 > 4 && y1 - y0 > 4) addBox(x0, y0, z0 - 8, x1, y1, z0, mats);
    }
  }

  FLOORS.forEach((fl, fi) => {
    const { z0, z1, theme } = fl;
    // 楼板：1F 整块地面（底面埋地，NODRAW 即可）；F2–F8 楼板底面=下一层天花，用 slabMats 可见材质
    if (fl.id === "F1") {
      addBox(-H, -H, z0 - 8, H, H, z0, boxMats);
    } else {
      emitSlab(z0, DROP_HOLES[fl.id] || null, slabMats);
    }
    // 核心筒墙：
    //   · 电梯停靠层（1F/3F/4F/6F/8F，候梯厅在位）四面各留一处 56 门洞通环廊；
    //   · 非停靠层（2F/5F/7F）没有候梯厅，其余三面封死防透出无灯井道；
    //   · 但 R569 实测发现这三层若四面全封，剪刀楼梯的到达平台被关在核心筒里，
    //     外环（2F 开放办公 / 5F 餐厅 / 7F 空中大堂）物理不可达，nav 洪水不会采样外环
    //     （NAV 里 F2/F5/F7 外环 area 全为 0）。因此在到达侧开一处 56×144 楼梯门洞：
    //     F2（A/B 两梯 F1→F2 均通）到达北平台 → 北墙 x=302（B 井）开门；
    //     F5 只能走 A 梯（B 梯 F5→F6 断点把 B 井填实，B 井 F5 平台不可站立）→ 南墙 x=-302（A 井）开门；
    //     F7 走 B 梯（F6 经电梯到达后上 B 梯）→ 南墙 x=302（B 井）开门；
    //     门洞净宽 56u，中心均落在对应井 x[130,360] 或 x[-360,-130] 到达平台内，出门即接外环走道。
    const CORE_DOOR_FLOORS = new Set(["F1", "F3", "F4", "F6", "F8"]);
    const STAIR_EXIT_FLOORS = { F2: { side: "N", gapX: 302 }, F5: { side: "S", gapX: -302 }, F7: { side: "S", gapX: 302 } };
    if (CORE_DOOR_FLOORS.has(fl.id)) {
      const coreDoorGap = 0;
      wallXWithDoor(-C, -C, C, coreDoorGap, z0, z1, intWallMats);
      wallXWithDoor(C, -C, C, coreDoorGap, z0, z1, intWallMats);
      wallYWithDoor(-C, -C, C, coreDoorGap, z0, z1, intWallMats);
      wallYWithDoor(C, -C, C, coreDoorGap, z0, z1, intWallMats);
    } else {
      // 非停靠层封墙：西/东/南/北四面 16 厚实心墙，墙厚与门洞墙对齐（±W/2）
      addBox(-C - W / 2, -C, z0, -C + W / 2, C, z1, intWallMats); // 西
      addBox(C - W / 2, -C, z0, C + W / 2, C, z1, intWallMats);    // 东
      const exit = STAIR_EXIT_FLOORS[fl.id];
      if (exit && exit.side === "N") {
        addBox(-C, -C - W / 2, z0, C, -C + W / 2, z1, intWallMats); // 南墙封死
        wallXWithDoor(C, -C, C, exit.gapX, z0, z1, intWallMats);   // 北墙留 56u 楼梯出口
      } else if (exit && exit.side === "S") {
        addBox(-C, C - W / 2, z0, C, C + W / 2, z1, intWallMats);  // 北墙封死
        wallXWithDoor(-C, -C, C, exit.gapX, z0, z1, intWallMats);  // 南墙留 56u 楼梯出口
      } else {
        addBox(-C, -C - W / 2, z0, C, -C + W / 2, z1, intWallMats); // 南
        addBox(-C, C - W / 2, z0, C, C + W / 2, z1, intWallMats);    // 北
      }
    }

    // —— 各层平面布局（主题互异，禁止同一套平面只换标签）——
    const layout = layoutForFloor(doc, {
      fl, addBox, addDetail, addProp, addEntity, wallXWithDoor, wallYWithDoor,
      wx, wy, wz, H, C, W, DW, r, rng, MAT,
      lobbyGateStyle: ctx.lobbyGateStyle, // 【R603-Q5】门厅门墙式样透传（c3 plain 兼容刷子上限）
    });

    // 层顶灯光：每层 4 盏顶灯（四象限 ±400,±400），覆盖外围房间与环廊；
    // 原 2 盏落在核心筒附近，外围 312u 房间被隔墙挡光偏暗，本轮加密提亮度。
    const floorLights = [[-400, -400], [400, -400], [-400, 400], [400, 400]];
    const officeKit = fl.id === "F2";   // 【R569】F2 吊顶降到 112u，主灯随之下移并改 4000K 中性白光
    floorLights.forEach(([lx, ly]) => {
      addEntity("light", {
        origin: `${wx(lx)} ${wy(ly)} ${wz(officeKit ? z0 + 100 : z1 - 24)}`,
        _light: officeKit ? "240 245 255 270" : "255 240 214 280",
        _distance: officeKit ? "860" : "880", _lightHDR: "-1 -1 -1 1",
      });
    });

    floorMeta.push({
      id: fl.id, theme, label: fl.label, rooms: fl.rooms,
      z0, z1, layoutSignature: layout.signature,
      coreOpen: false,   // 核心筒每层铺板，楼梯/电梯厅落点连续，供探针 X2 核对
    });
  });

  // 1F 大堂顶板由 2F 核心铺板（288）覆盖，不再单独填实核心上空，避免堵死 F2 核心筒。

  // ────────────────────────────────────────────────────────────────────
  // 3. 剪刀楼梯 A/B：1F→8F，8F→天台；两处断点堵死
  // ────────────────────────────────────────────────────────────────────
  buildStairs(doc, {
    wx, wy, wz, addBox, addDetail, r, rng,
    breakA: ["F3", "F4"],   // A 梯 3F→4F 杂物堵死
    breakB: ["F5", "F6"],   // B 梯 5F→6F 起火堵死
  });

  // ────────────────────────────────────────────────────────────────────
  // 4. 单向落差 D1（4F→3F）、D2（2F→1F）：楼板 96×96 洞口
  // ────────────────────────────────────────────────────────────────────
  buildDrops(doc, { addBox, addDetail, wallMats, r });

  // ────────────────────────────────────────────────────────────────────
  // 5. 电梯：1 部 func_elevator + 6 停靠层 + 厅内/厢内按钮 + 轿厢门/厅门 + 到层铃
  // ────────────────────────────────────────────────────────────────────
  buildElevator(doc, {
    wx, wy, wz, addBox, addEntity, addProp, wallMats, ceilMats, r, rng,
    stops: ELEV_STOPS,
  });

  // ────────────────────────────────────────────────────────────────────
  // 6. 锁钥/闸门：闸1 设备层合闸通电呼梯；闸2 监控室解锁 6F→7F 防火门
  // ────────────────────────────────────────────────────────────────────
  buildGates(doc, {
    wx, wy, wz, addEntity, addBox, r,
    stops: ELEV_STOPS,
  });

  // ────────────────────────────────────────────────────────────────────
  // 7. 天台 5 处空间：观景平台 / 电梯机房 / 水箱间 / 冷却塔平台 / 楼梯顶间
  // ────────────────────────────────────────────────────────────────────
  buildRooftop(doc, {
    wx, wy, wz, addBox, addDetail, addProp, addEntity, wallMats, ceilMats, r, rng, MAT, doc,
  });

  // 回写统计元数据（探针读 gen.stats.json）
  stats.cityTower = {
    center: [r(cx), r(cy)],
    groundZ: r(gz),
    totalHeight: TOWER.roofZ,
    floors: floorMeta,
    elevatorStops: ELEV_STOPS.map((s) => ({ key: s.key, z: s.z, floor: s.floor, floorName: s.floorName })),
    drops: [ { id: "D1", from: "F4", to: "F3", hole: 96 }, { id: "D2", from: "F2", to: "F1", hole: 96 } ],
    breaks: [ { stair: "A", between: ["F3", "F4"], reason: "实体杂物堵死" }, { stair: "B", between: ["F5", "F6"], reason: "起火实体+烟雾不放通" } ],
    gates: [ { id: "闸1", from: "6F 配电室", to: "1F 呼梯按钮通电" }, { id: "闸2", from: "4F 监控室", to: "6F→7F 防火门解锁" } ],
    // 【R569】非电梯停靠层的楼梯 B 出口：外环可达性与 NAV 采样的必要门洞（见楼层循环内注释）
    stairExits: [
      { floor: "F2", stair: "B", side: "N", gapX: 302, width: 56 },
      { floor: "F5", stair: "A", side: "S", gapX: -302, width: 56 },
      { floor: "F7", stair: "B", side: "S", gapX: 302, width: 56 },
    ],
    facadeWindows: winStats,
    // 【R570】玻璃专项元数据：落地玻璃带 + 玻璃廊桥（供门禁/报告/探针读取）
    glassUpgrades: glassStats,
    solids,
  };
  logTower(stats);
}

// —— 楼层平面布局：每层房间数量、隔断位置、道具布置都不同 ——
function layoutForFloor(doc, ctx) {
  const { fl, addBox, addDetail, addProp, addEntity, wallXWithDoor, wallYWithDoor, wx, wy, wz, H, C, W, DW, r, rng, MAT } = ctx;
  const theme = fl.theme, z0 = fl.z0, z1 = fl.z1;
  // 【R567 b8】内隔墙材质在本函数内自建（与 buildCityTower 的 intWallMats 同参：内墙漆 + uv0.10）
  const intWallMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.10 };
  const sig = [];
  const models = MODELS[theme] || MODELS.lobby;

  const propSpot = (x, y, i) => addProp(models[i % models.length], x, y, z0, r(rng() * 360));

  // 【R579】核心筒外皮精装：R578 实拍中 F5/F7/F8 核心墙是整面裸露的亮米白/浅灰乳胶漆墙，
  //   占满 f5_dine 前向、f7_at 右向、f7_lng 长条与 f8_obs 前向半屏，像未完工毛坯。
  //   这里沿核心筒外皮（±368）包 8u 厚、z0+6..z0+138 的整幅饰面板（主题色：服务器/观景用深炭灰铝板，
  //   餐厅/空中大堂用胡桃木，设备层用拉丝钢板），上下各留 6u 阴影缝；门洞/楼梯出口两侧各让 2u，绝不缩窄净宽。
  //   只加 func_detail，不改 world 墙与门洞，NAV 骨架不变；每层 5~8 刷，五层共 34 刷。
  const coreFace = C + W / 2; // 368：核心筒外皮
  const cladCoreFaces = (mats) => {
    // 计算某一面沿墙方向的板段区间：有门洞则挖掉门洞 ±(DW/2+2)，否则整面 -C..C
    const segs = (gapCenter) => {
      if (gapCenter === null) return [[-C, C]];
      const a = gapCenter - DW / 2 - 2, b = gapCenter + DW / 2 + 2;
      return [[-C, a], [b, C]].filter(([s, e]) => e - s > 8);
    };
    // 四面门洞位置（与上方 CORE_DOOR_FLOORS / STAIR_EXIT_FLOORS 对应）
    const doorFloors = ["F4", "F6", "F8"];
    let gxS = null, gyW = null, gyE = null, gxN = null;
    if (doorFloors.includes(fl.id)) { gxS = 0; gxN = 0; gyW = 0; gyE = 0; }
    if (fl.id === "F5") gxS = -302;      // F5 南墙 A 梯出口
    if (fl.id === "F7") gxS = 302;       // F7 南墙 B 梯出口
    const dz0 = z0 + 6, dz1 = z0 + 138;
    for (const [a, b] of segs(gxS)) addDetail(a, -coreFace - 8, dz0, b, -coreFace, dz1, mats); // 南面
    for (const [a, b] of segs(gxN)) addDetail(a, coreFace, dz0, b, coreFace + 8, dz1, mats);     // 北面
    for (const [a, b] of segs(gyW)) addDetail(-coreFace - 8, a, dz0, -coreFace, b, dz1, mats); // 西面
    for (const [a, b] of segs(gyE)) addDetail(coreFace, a, dz0, coreFace + 8, b, dz1, mats);     // 东面
  };
  // 饰面板材质：顶面 NODRAW、侧/底同贴面；uv 与 1F 大堂包板一致（石墨/木饰面 0.05、拉丝钢 0.075）
  const coreClad = (sideMat, uv = 0.05) => ({ top: MAT.wallAlt, side: sideMat, bottom: "TOOLS/TOOLSNODRAW", uv });

  // 核心筒 736×736（|x|,|y|≤C+8=368）内只允许：核心四面墙、电梯井构件、坡道/平台、断点填实。
  // 所有主题道具/隔断一律布置到外围环带（|x|>368 或 |y|>368），不得压进电梯井/坡道井 A(x[-360,-130])/B(x[130,360])。
  if (theme === "lobby") {
    // 大堂：开敞，不做隔墙；接待台 + 长椅 + 绿植（全部置于南/北外围环带）
    // 【R571i】1F 大堂精装：橱窗后原本是裸露核心筒灰墙 + 空荡地面，从广场看像未完工。
    //   只加 func_detail 与 prop（不改 world 墙/门洞/楼板，NAV 骨架不变）：核心筒四面深灰铝板+木格栅包板、
    //   南门厅接待背景墙（胡桃木+拉丝钢标识板）、暖光洗墙灯与更多绿植/候客座椅，提升城市中心首层质感。
    sig.push("open:reception+bench+plant+lobby-fitout");
    const cladM = { top: MAT.wallAlt, side: MAT.towerClad, bottom: "TOOLS/TOOLSNODRAW", uv: 0.05 };
    const steelM = { top: MAT.wallAlt, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
    const coreFace = C + W / 2;            // 368：核心筒外皮
    const dz = z0;                          // 相对塔基 z=0
    // ① 核心筒四面（避开 56u 门洞 x/y=0±28）：两侧包深灰铝板 z 0–264，铝条收边
    for (const [x0, x1] of [[-348, -44], [44, 348]]) {
      addDetail(x0, -coreFace - 8, dz, x1, -coreFace, dz + 264, cladM);     // 南面（迎主入口）
      addDetail(x0, coreFace, dz, x1, coreFace + 8, dz + 264, cladM);
      addDetail(-coreFace - 8, x0, dz, -coreFace, x1, dz + 264, cladM);     // 西面/东面
      addDetail(coreFace, x0, dz, coreFace + 8, x1, dz + 264, cladM);
    }
    // ①b 【R601】1F 大堂悬浮吊顶：F1 挑高 288u，原顶面是 2F 楼板底部的水泥格矿棉砖，
    //   大堂仰视（s8_lobby_u）看像地下车库顶板。现紧贴原顶下方加一圈 4u 厚深炭灰石墨铝板
    //   （towerClad，仅底面可见，覆盖核心筒外 368..720 的环形大堂顶），并嵌一圈 3u 宽暖琥珀
    //   灯带（neon_bar_amber，自发光，不参与光贴图）；不改 world 楼板/不占通行高度，
    //   让大堂仰视呈现“深色铝板 + 暖色灯槽”的现代写字楼首层顶面。
    const ceilDarkM = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: MAT.towerClad, uv: 0.05 };
    const coveM = { top: "TOOLS/TOOLSNODRAW", side: "coord2map/neon_bar_amber", bottom: "coord2map/neon_bar_amber", uv: 0.0625 };
    addDetail(-720, -720, dz + 283, 720, -368, dz + 287, ceilDarkM);   // 南环带顶板
    addDetail(-720, 368, dz + 283, 720, 720, dz + 287, ceilDarkM);     // 北环带顶板
    addDetail(-720, -368, dz + 283, -368, 368, dz + 287, ceilDarkM);   // 西环带顶板
    addDetail(368, -368, dz + 283, 720, 368, dz + 287, ceilDarkM);     // 东环带顶板
    addDetail(-660, -548, dz + 280, 660, -544, dz + 283, coveM);       // 南灯槽
    addDetail(-660, 544, dz + 280, 660, 548, dz + 283, coveM);         // 北灯槽
    addDetail(-548, -330, dz + 280, -544, 330, dz + 283, coveM);       // 西灯槽
    addDetail(544, -330, dz + 280, 548, 330, dz + 283, coveM);         // 东灯槽
    // ② 核心筒南面门洞两侧木格栅：R613 把原 16 根独立木条（16 刷）合并为 2 块整幅胡桃木格栅饰面
    //    （与南门厅门墙同材质 coord2map/walnut_fluted + 同 UV），竖棱节奏不变，省下 14 刷用于补齐
    //    电梯/闸门等真实可交互 brush 实体，避免 c3 逼近 MAX_MAP_BRUSHES。
    const gateFlutedM = { top: MAT.wallAlt, side: "coord2map/walnut_fluted", bottom: "TOOLS/TOOLSNODRAW", uv: 0.242 };
    addDetail(-300, -coreFace - 9, dz + 8, -80, -coreFace - 8, dz + 240, gateFlutedM);
    addDetail(80, -coreFace - 9, dz + 8, 300, -coreFace - 8, dz + 240, gateFlutedM);
    // ③ 门洞上方深灰门楣（z 248–288 跨门洞，不挡通行）：钢梁 + 中间拉丝钢标识板
    addDetail(-72, -coreFace - 12, dz + 248, 72, -coreFace, dz + 288, cladM);
    addDetail(-52, -coreFace - 14, dz + 256, 52, -coreFace - 12, dz + 282, steelM);
    // ④ 南门厅入口门墙（R598 修复 NAV 断流）：原 R571i 把胡桃木背景墙做成 x−220..220 整面实墙，
    //   且接待台横梁高 72–76u 横跨入口中轴，把 224u 宽主入口完全封死（nav 洪水只到门外 y−800 就停止，
    //   塔内 F1–F8 全无 NAV area）。这里改为「宽 192u × 净高 120u 的中央门洞」+ 两侧木饰面翼墙 + 门楣：
    //   净宽 192u（4.88m）> 外墙门洞 224u 内净 224u，净高 120u（3.05m）≥ 生存者船体 72u，保证玩家与
    //   NAV 都能从南入口直入大堂中轴；拉丝钢标识板移到左翼墙面，铝条收边改到门洞两侧（±102）。
    const gateHalf = 96;
    // 【R603-Q5】南门厅门墙由“整块巨幅木饰面”改成格栅语言，保留中央 192u 净宽与 120u 净高。
    // 【R605 统一样式 + 刷子瘦身】旧分支用 30 把刷子做双面格栅（2 块底板 + 24 根木条 + 门楣/钢牌 4 刷），
    //   c3 因旧基线 8187/8192 刷子逼近 vbsp MAX_MAP_BRUSHES 只能退回 plain 4 刷平板，导致三图门厅样式不统一。
    //   现改为 4 刷整板贴自建 `coord2map/walnut_fluted`（512px/32 道半圆棱 + 法线贴图，
    //   uv=0.242 时 512*0.242≈124u 刚好铺满一扇翼墙，每道棱≈3.9u）；c1/c2 各少 26 把刷子，
    //   c3 保持 8187 把不变，三图走同一条代码路径（--lobby-gate-style 仅保留兼容解析，不再分叉）。
    addDetail(-220, -752, dz, -gateHalf, -740, dz + 136, gateFlutedM);          // 左翼胡桃木格栅饰面
    addDetail(gateHalf, -752, dz, 220, -740, dz + 136, gateFlutedM);            // 右翼胡桃木格栅饰面
    addDetail(-gateHalf, -752, dz + 120, gateHalf, -740, dz + 136, gateFlutedM); // 门楣（底 120u 净高）
    addDetail(-200, -754, dz + 28, -116, -752, dz + 108, steelM);               // 左翼拉丝钢标识板（不挡通行）
    for (const x of [-216, -102, 102, 216]) addDetail(x - 6, -756, dz, x + 6, -740, dz + 140, { top: MAT.frameAlu, side: MAT.frameAlu, bottom: "TOOLS/TOOLSNODRAW" });
    // ⑤ 接待台（R598 移位并降为真实台面高度）：原 328u 宽高架横梁正好压在入口中轴 z72–76u（头部净空），
    //   现整体移到门洞东侧 x300..620，顶面 z42–46u（约 1.1m），两条 16u 钢腿落地；中轴 x±96 净空零遮挡。
    // 【R601】接待台由三段自绘钢盒刷改为 VPK 已验证的 mall_counter_entrance.mdl：
  //   原钢盒台面用 MAT.trim=shopfront 白色灯箱布，近光照成一条白板；成品前台模型比例/材质更真实。
  //   位置仍在门洞东侧（x300..620 中部），中轴 x±96 净空不变；减少 3 把 detail 刷、0 新增刷。
    addProp("models/props_mall/mall_counter_entrance.mdl", 460, -672, z0, 0);
    // ⑥ 大堂候客区与绿化：南/东/西玻璃内侧 8 盆大绿植 + 西侧候客沙发/长椅 + 东侧长椅 + 北侧两座接待台
    for (const [x, y] of [[-700, -700], [700, -700], [-700, -360], [700, -360], [-700, 360], [700, 360], [-700, 700], [700, 700]]) {
      addProp(MODELS.lobby[3], x, y, z0, (x + y) % 360);
    }
    addProp(MODELS.lobby[2], -560, -520, z0, 90);
    addProp(MODELS.lobby[2], -560, 520, z0, 270);
    addProp(MODELS.lobby[1], 560, -520, z0, 90);
    addProp(MODELS.lobby[1], 560, 520, z0, 270);
    addProp(MODELS.lobby[1], -180, 720, z0, 180);
    addProp(MODELS.lobby[1], 180, 720, z0, 180);
    // 【R601】四组候客沙发各补齐“沙发 + 椭圆茶几 + 两把单椅”完整会客组团（复用 7F 空中大堂已验证模型）：
    //   原大堂只有 4 张孤零零的沙发和 6 条长椅，缺茶几/单椅，实拍像家具仓库而非写字楼大堂。
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      const gx = sx * 460, gy = sy * 520;
      addProp("models/props_interiors/coffee_table_oval.mdl", gx, gy, z0, 0);
      addProp("models/props_interiors/sofa_chair01.mdl", gx, gy - 110, z0, 180); // 南侧单椅朝北
      addProp("models/props_interiors/sofa_chair01.mdl", gx, gy + 110, z0, 0);   // 北侧单椅朝南
    }
    // 【R601】大堂吊顶嵌入筒灯 8 个（0 刷 prop）：环带两轴各 2 对，避开南入口中轴 x±96 与四组沙发正上方；
    //   原吊顶只有 4 条琥珀灯槽，顶面缺功能光点，仰视/远景读不出“精装大堂”。
    for (const [lx, ly] of [[-590, -200], [590, -200], [-590, 200], [590, 200], [-200, 590], [200, 590], [-200, 300], [200, 300]]) {
      addProp("models/props/cs_office/light_inset.mdl", lx, ly, z0 + 279, 0, 0);
    }
    // 【R601】核心筒南侧电梯厅门洞补一盏暖白小灯（照明门槛与门内 2m，消除实拍右侧黑洞）：
    addEntity("light", {
      origin: `${wx(0)} ${wy(-coreFace - 70)} ${wz(z0 + 155)}`,
      _light: "255 226 190 70", _distance: "200", _lightHDR: "-1 -1 -1 1",
    });
    // ⑦ 暖光洗墙灯：接待背景墙 3 盏 + 四角 4 盏（R601：190/460 → 230/520，补前台区域整体照度）
    //   【R603-Q5】色温由 255/224/178 偏橙改为 255/236/210 中性暖白：旧光照把胡桃木与石材都染成土黄色，
    //   大堂整体读成“灰黄旧楼”；同时南门墙内侧补两盏 125/320 洗墙，消除近景门墙正面发灰。
    for (const [lx, ly] of [[-140, -720], [0, -720], [140, -720], [-600, -600], [600, -600], [-600, 600], [600, 600]]) {
      addEntity("light", {
        origin: `${wx(lx)} ${wy(ly)} ${wz(z0 + 232)}`,
        _light: "255 236 210 220", _distance: "520", _lightHDR: "-1 -1 -1 1",
      });
    }
    for (const lx of [-170, 170]) {
      addEntity("light", {
        origin: `${wx(lx)} ${wy(-696)} ${wz(z0 + 208)}`,
        _light: "255 232 206 125", _distance: "320", _lightHDR: "-1 -1 -1 1",
      });
    }
    propSpot(-300, 500, 0); propSpot(300, 500, 1); propSpot(-300, -500, 2); propSpot(300, -500, 3);
    addProp(models[3], -300, 420, z0, 0); addProp(models[3], 300, 420, z0, 0);
    // 【R577】1F 大堂地面青铜徽章（infodecal / DecalModulate，零刷）：贴在大堂中轴、接待台与核心筒之间，
    //   用双环+罗盘刻度+中央退台塔楼图案压住空旷水磨石地面，补“写字楼首层大堂”识别性；
    //   材质 coord2map/decals/coord2map_tower_emblem 由 tool/make_r577_emblem.py 生成并镜像到游戏材料目录。
    addEntity("infodecal", {
      texture: "decals/coord2map_tower_emblem",
      origin: `${wx(0)} ${wy(-510)} ${wz(z0 + 1)}`,
    });
    // ⑧ 【R599】入口广场两座城市中心地标（全部 func_detail，落在外广场铺装 dz 起，避开现有花箱/长椅）：
    //   R598 实拍中南广场中段只有随机花箱长椅，缺少“市中心地标广场”的识别物；此处按塔楼中轴对称补两件：
    //   西侧「城市中心」导视景墙（local x -460..-260、y -908..-858）：深灰石基座 + 石墨铝板景墙
    //     + 拉丝钢压顶 + 双面发光的城市中心灯箱牌（140×35u 等比，uv=140/512）+ 暖白灯槽线；
    //   东侧「夜城光塔」现代雕塑（local x 260..460、y -908..-858）：石基座 + 三根高低错落的
    //     拉丝钢/石墨铝板立柱（最高 213u≈5.4m），南面嵌青/琥珀/品红三条竖向霓虹发光槽，
    //     与塔楼立面霓虹同色系；夜间作为广场近景的第二个视觉焦点。
    //   两座均为实心碰撞体（func_detail），但位于入口中轴 x=0 两侧 ±260 以外，不挡玩家与 NAV 主路径。
    //   新增 14 刷 + 2 盏低强度点光，总刷数仍在 8192 上限内。
    const stoneM = { top: MAT.wallAlt, side: MAT.towerClad, bottom: "TOOLS/TOOLSNODRAW", uv: 0.12 };
    const steelCapM = { top: MAT.wallAlt, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
    // —— 西侧：城市中心导视景墙 ——
    addDetail(-460, -908, dz, -260, -858, dz + 22, stoneM);                    // 石基座 200×50×22
    addDetail(-448, -900, dz + 22, -272, -868, dz + 172, stoneM);              // 主体景墙 176×32×150
    addDetail(-454, -902, dz + 172, -266, -854, dz + 180, steelCapM);          // 拉丝钢压顶
    // 双面灯箱牌：140×35u 与 512×128 贴图同为 4:1，uv=140/512=0.2734375
    const signFaceM = { top: "TOOLS/TOOLSNODRAW", side: "coord2map/neon_sign_city", bottom: "TOOLS/TOOLSNODRAW", uv: 0.2734375 };
    addDetail(-430, -903, dz + 104, -290, -900, dz + 139, signFaceM);          // 南面主视灯箱牌（凸出 3u）
    addDetail(-430, -868, dz + 104, -290, -865, dz + 139, signFaceM);          // 北面同款灯箱牌
    // 暖白灯槽线（4u 高琥珀横带，贴南面景墙 z 92–96，作为牌下洗墙线）
    addDetail(-430, -902, dz + 92, -290, -900, dz + 96, { top: "TOOLS/TOOLSNODRAW", side: "coord2map/neon_bar_amber", bottom: "TOOLS/TOOLSNODRAW", uv: 0.0625 });
    addEntity("light", { origin: `${wx(-360)} ${wy(-934)} ${wz(dz + 76)}`, _light: "255 208 156 95", _distance: "240", _lightHDR: "-1 -1 -1 1" });
    // —— 东侧：夜城光塔雕塑 ——
    addDetail(260, -908, dz, 460, -858, dz + 22, stoneM);                      // 石基座 200×50×22
    addDetail(312, -889, dz + 22, 332, -873, dz + 150, steelCapM);             // 立柱 A（西，高 128）
    addDetail(348, -889, dz + 22, 372, -873, dz + 235, stoneM);                // 立柱 B（中，最高 213）
    addDetail(388, -889, dz + 22, 408, -873, dz + 185, steelCapM);             // 立柱 C（东，高 163）
    // 三条 6u 宽竖发光槽：贴各立柱南面（x 均落在对应柱内部、y 凸出 2u）
    const slitM = (c) => ({ top: "TOOLS/TOOLSNODRAW", side: `coord2map/neon_tube_${c}`, bottom: "TOOLS/TOOLSNODRAW", uv: 0.09375 });
    addDetail(319, -891, dz + 30, 325, -889, dz + 142, slitM("cyan"));
    addDetail(357, -891, dz + 30, 363, -889, dz + 226, slitM("amber"));
    addDetail(395, -891, dz + 30, 401, -889, dz + 177, slitM("magenta"));
    // 基座前沿一条 4u 高青色洗地灯带，勾出雕塑底座轮廓
    addDetail(300, -903, dz + 14, 420, -901, dz + 18, { top: "TOOLS/TOOLSNODRAW", side: "coord2map/neon_bar_cyan", bottom: "TOOLS/TOOLSNODRAW", uv: 0.0625 });
    addEntity("light", { origin: `${wx(360)} ${wy(-934)} ${wz(dz + 120)}`, _light: "120 205 255 90", _distance: "260", _lightHDR: "-1 -1 -1 1" });
  } else if (theme === "cubicle") {
    // 【R569 切片 A】F2 开放办公套件落地（替换旧 8 格矮隔断）：
    //   32 个开放工位（8 组 4 人岛：北 5 组 20 位 + 南 3 组 12 位）+ 2 间主管室（西侧）
    //   + 3 间玻璃会议室（东侧 8 人/6 人 + 东南角 6 人）+ 北侧核心墙打印/档案带
    //   + 南侧茶水/协作区 + 112u 矿棉板吊顶 + 28 个嵌入筒灯 + 6 盏房间局部灯。
    //   设计输入/尺寸依据见 reports/r569_city_study4.md 与 fig13；本分支只加 func_detail 与 prop，
    //   不新开 world 墙体/门洞，核心筒与 NAV 主骨架保持原样。
    sig.push("office-kit:32-desk+3-glass-meeting+2-exec+pantry+112u-ceiling");
    const M = OFFICE_KIT_MODELS;
    const zc = z0 + 112;                  // 吊顶完成面（112u=2.84m），上留 16u 管线夹层到 424 楼板底
    const glassMats = { top: "TOOLS/TOOLSNODRAW", side: MAT.glass, bottom: "TOOLS/TOOLSNODRAW" };
    const ceilKitMats = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: MAT.ceil, uv: 0.092 };
    const woodMats = { top: MAT.doorWood, side: MAT.doorWood, bottom: "TOOLS/TOOLSNODRAW", uv: 0.05 };
    const counterMats = { top: MAT.doorWood, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
    const floorZ = -3;                    // addProp 会再 +4u → 原点 z0+1，绝大多数模型底 −1~−2u 落在地面不悬空

    // —— 地面/桌面/吊顶道具落位辅助（沿用 addProp 的实体/统计口径，只统一落位高度）——
    const pFloor = (model, x, y, yaw = 0, solid = 6) => addProp(model, x, y, z0 + floorZ, yaw, solid);
    const pTop = (model, x, y, topZ, yaw = 0, dz = 0) => addProp(model, x, y, topZ + dz - 4, yaw, 6);

    // —— 112u 矿棉板吊顶：四块环带 func_detail，距外墙/核心墙各留 2~4u 阴影缝，顶/侧面 NODRAW ——
    addDetail(-780, 370, zc, 780, 780, zc + 8, ceilKitMats);      // 北环带
    addDetail(-780, -780, zc, 780, -370, zc + 8, ceilKitMats);    // 南环带
    addDetail(370, -370, zc, 780, 370, zc + 8, ceilKitMats);      // 东环带
    addDetail(-780, -370, zc, -370, 370, zc + 8, ceilKitMats);    // 西环带

    // —— 玻璃隔断：厚 12u、高 112u（到吊顶底），门洞净宽 56u、净高 112u；铝门框柱 16×16u 在门洞两侧外侧 ——
    const gX = (xc, y0, y1) => addDetail(xc - 6, y0, z0, xc + 6, y1, zc, glassMats);   // 沿 Y 的玻璃墙
    const gY = (yc, x0, x1) => addDetail(x0, yc - 6, z0, x1, yc + 6, zc, glassMats);   // 沿 X 的玻璃墙
    const jX = (xc, y0, y1) => addDetail(xc - 8, y0, z0, xc + 8, y1, zc, ALU_DETAIL); // 沿 Y 墙的门框柱
    const roomLight = (x, y, light, dist) => addEntity("light", {
      origin: `${wx(x)} ${wy(y)} ${wz(z0 + 100)}`, _light: light, _distance: String(dist), _lightHDR: "-1 -1 -1 1",
    });

    // 东侧会议室组（x 506–784）：北 8 人（y 6–362）、南 6 人（y −362–−6）；门洞均开在西侧 x=500 隔墙
    gY(368, 494, 783); gY(-368, 494, 783);                  // 房间组北/南边界玻璃
    gX(500, -362, -224); gX(500, -152, 152); gX(500, 224, 362); // 西隔墙三段（留 ±[160,216] 两个 56u 门洞）
    jX(500, -224, -216); jX(500, -160, -152); jX(500, 152, 160); jX(500, 216, 224);
    gY(0, 506, 783);                                        // 两室中间分隔
    // 西侧主管室组（x −784–−506）：北/南各 1 间；门洞同样开在 x=−500 隔墙
    gY(368, -783, -494); gY(-368, -783, -494);
    gX(-500, -362, -224); gX(-500, -152, 152); gX(-500, 224, 362);
    jX(-500, -224, -216); jX(-500, -160, -152); jX(-500, 152, 160); jX(-500, 216, 224);
    gY(0, -783, -506);
    // 东南角 6 人会议室（x 526–784, y −784–−402）：西墙 x=520 开门 y[−618,−562]，北墙 y=−396
    gX(520, -783, -626); gX(520, -554, -402);
    jX(520, -626, -618); jX(520, -562, -554);
    gY(-396, 514, 783);

    // —— 开放工位岛：每组 4 人。桌朝向 90°（长边沿 X），两排背靠背；椅在南北外侧、面朝桌 ——
    //   岛尺寸：桌体 158.4×68u（4.02×1.73m），带椅 ~158.4×128u；工位编号仅注释用。
    const addIsland = (cx, cy) => {
      for (const sy of [-1, 1]) {                 // sy=-1 南排、+1 北排
        const dy = sy * 17;                       // 单桌深 34u，两排背靠背贴齐 cy
        for (const dx of [-39.6, 39.6]) {         // 每排 2 张 79.2u 桌，端到端贴齐
          const x = cx + dx, y = cy + dy;
          pFloor(M.desk, x, y, 90, 6);
          // 桌面显示器：靠桌面外缘（远离坐人侧），屏幕朝椅；monitor 为 prop_physics，不参与 NAV
          const my = y + sy * 5;                  // 南排桌靠北缘放显示器，北排靠南缘
          pTop(M.monitor, x, my, z0 + 33.3, sy < 0 ? 270 : 90, 1.9);
          // 椅子：椅子中心距桌外缘 17u（约 2u 间隙），南排人朝北（yaw 90）、北排人朝南（yaw 270）
          pFloor(M.chair, x, cy + sy * 51, sy < 0 ? 90 : 270, 6);
        }
      }
    };
    for (const cx of [-600, -300, 0, 300, 600]) addIsland(cx, 590);   // 北环带 5 岛 = 20 工位
    for (const cx of [-380, -140, 100]) addIsland(cx, -590);          // 南环带 3 岛 = 12 工位（西南让开 D2 落差洞）

    // —— 北侧核心墙服务带（y 370–404，贴核心北墙）：档案柜 + 双货架 + 打印台 + 饮水机 + 绿植 ——
    pFloor(M.groupCabinet, -332, 386, 90);      // 三联档案柜（长边沿 X，背贴核心墙）
    pFloor(M.shelves, -250, 386, 90);
    pFloor(M.shelves, -170, 386, 90);
    addDetail(-125, 370, z0, -5, 404, z0 + 36, counterMats);          // 打印台 120×34×36u
    pTop(M.printer, -100, 386, z0 + 36, 270, 2.8);                    // 打印机：前脸朝南
    pTop(M.phone, -64, 386, z0 + 36, 270, 3.4);                      // 座机（电话点，替代 56u 封闭电话间避免 NAV 死角）
    pTop(M.paperTray, -36, 386, z0 + 36, 0, 0.8);
    pFloor(M.trash, -150, 392, 20);
    pFloor(M.water, 40, 388, 270);
    pFloor(M.plant, 128, 408, 90);              // 大绿植高 95.1u，吊顶 112u 下净空 17u

    // —— 2 间主管室（西侧）：大班台 + 主管椅 + 访客椅 + 文件柜 + 绿植 ——
    for (const sy of [1, -1]) {
      const cy = sy * 184;
      pFloor(M.execDesk, -650, cy, 0);          // 2.75m 长班台沿 Y，背靠西外墙
      pFloor(M.chair, -702, cy, 0);             // 主管椅在桌西侧，面向东（门）
      pFloor(M.chair, -592, cy, 180);           // 访客椅在桌前
      pFloor(M.cabinet, -768, sy * 300, 270);   // 文件柜贴西墙
      pFloor(M.plant, -738, sy * 58, 0);
      roomLight(-645, cy, "255 240 214 150", 300); // 主管室暖光（2700–3000K 口径）
    }

    // —— 3 间玻璃会议室：3 张木面会议桌（func_detail 台面+桌腿）+ 8/6/6 把办公椅 ——
    const meetingTable = (cx, cy, len, wid, seats) => {
      const x0 = cx - wid / 2, x1 = cx + wid / 2, y0 = cy - len / 2, y1 = cy + len / 2;
      addDetail(x0, y0, z0 + 24, x1, y1, z0 + 30, woodMats);          // 台面 6u 厚（0.09m，面高 0.76m）
      // R613 刷子瘦身：3 张会议桌原各 2 条端桌腿（共 6 刷）合并为 1 条中央金属桌脚（共 3 刷），
      // 现代会议桌常见中置底脚造型，且为电梯/闸门功能 brush 腾出 3 刷预算。
      addDetail(cx - wid / 2 + 10, cy - 4, z0, cx + wid / 2 - 10, cy + 4, z0 + 24, ALU_DETAIL);
      // 长边两侧各 len>150 ? 3 : 2 把，两端各 1 把；chair_office 面向桌内
      const side = seats >= 8 ? 3 : 2;
      const ys = side === 3 ? [cy - 58, cy, cy + 58] : [cy - 40, cy + 40];
      for (const chy of ys) {
        pFloor(M.chair, x0 - 18, chy, 0);          // 西侧椅面向东
        pFloor(M.chair, x1 + 18, chy, 180);        // 东侧椅面向西
      }
      pFloor(M.chair, cx, y0 - 20, 90);            // 南端椅面向北
      pFloor(M.chair, cx, y1 + 20, 270);           // 北端椅面向南
    };
    // 东侧北 8 人室（内空 x506–784, y6–362）
    meetingTable(645, 184, 172, 60, 8);
    pFloor(M.plant, 742, 312, 0); pFloor(M.trash, 530, 335, 0);
    roomLight(645, 184, "240 245 250 170", 340);
    // 东侧南 6 人室（内空 x506–784, y−362–−6）
    meetingTable(645, -184, 146, 58, 6);
    pFloor(M.plant, 742, -312, 0); pFloor(M.trash, 530, -335, 0);
    roomLight(645, -184, "240 245 250 170", 340);
    // 东南角 6 人室（内空 x526–784, y−784–−402）
    meetingTable(654, -590, 150, 58, 6);
    pFloor(M.plant, 745, -730, 0); pFloor(M.trash, 545, -735, 0);
    roomLight(654, -590, "240 245 250 170", 340);

    // —— 南侧茶水/协作区（x 210–500, y −784–−368）：茶水台 + 咖啡机/微波炉/小冰箱/饮水机 + 沙发 + 茶几 + 绿植 ——
    addDetail(210, -402, z0, 350, -370, z0 + 36, counterMats);        // 茶水台 140×32×36u，背贴核心南墙
    pTop(M.coffee, 232, -386, z0 + 36, 270, 1.3);
    pTop(M.microwave, 282, -387, z0 + 36, 270, 1.8);
    pFloor(M.fridge, 372, -392, 270);                                 // 0.88m 小冰箱落在台边
    pFloor(M.trash, 218, -420, 0);
    pFloor(M.water, 465, -420, 270);
    pFloor(M.sofa, 478, -570, 180);                                   // 沙发背靠东南会议室玻璃墙，面向西
    addDetail(390, -592, z0, 446, -548, z0 + 16, woodMats);           // 茶几 56×44×16u
    pFloor(M.plant, 380, -720, 0);
    roomLight(405, -600, "255 236 208 130", 280);

    // —— 吊顶嵌入筒灯 28 个（静态、无碰撞；分布：北环带 8 / 南+茶水 9 / 东侧 6 / 西侧 5）——
    const recessedAt = [
      [-600, 590], [-300, 590], [0, 590], [300, 590], [600, 590], [-400, 410], [0, 410], [400, 410],
      [-380, -590], [-140, -590], [100, -590], [-380, -430], [-140, -430], [100, -430], [280, -470], [430, -570], [430, -710],
      [440, 0], [440, 300], [440, -300], [645, 184], [645, -184], [654, -590],
      [-440, 0], [-440, 300], [-440, -300], [-645, 184], [-645, -184],
    ];
    for (const [lx, ly] of recessedAt) {
      addProp(M.recessed, lx, ly, z0 + 108, 0, 0);  // addProp 再 +4 → 原点在吊顶底 400u，灯体下凸 3.4u
    }
  } else if (theme === "meeting") {
    // 会议/老板：4 间到顶隔墙房间，只占外围四角（每间 432×432），墙不进核心筒、不横穿坡道井
    sig.push("4x-full-partition:2-meeting+2-boss");
    const M = C + 8; // 核心筒边界外 8u
    const rooms = [
      [-H,  M, -M, H],   // 西北  x[-800,-368], y[368,800]
      [ M,  M,  H, H],   // 东北  x[368,800],  y[368,800]
      [ M, -H,  H, -M],  // 东南  x[368,800],  y[-800,-368]
      [-H, -H, -M, -M],  // 西南  x[-800,-368], y[-800,-368]
    ];
    rooms.forEach(([x0, y0, x1, y1], i) => {
      // 【R567 b8】原实现在四条边都调 wallX/YWithDoor 且漏传内墙材质 → 用默认外墙 facade 贴图，
      // 外侧两面墙（±H）还凸出塔壳 8u、在幕墙外露出一排“旧装饰块”遮挡新窗格。
      // 现在：贴塔壳的外缘两面不再建（壳体本就是墙），只建朝核心/环廊的两面内隔墙，并用内墙乳胶漆材质。
      if (Math.abs(y0) < H - 1) wallXWithDoor(y0, x0, x1, (x0 + x1) / 2, z0, z1, intWallMats);
      if (Math.abs(y1) < H - 1) wallXWithDoor(y1, x0, x1, (x0 + x1) / 2, z0, z1, intWallMats);
      if (Math.abs(x0) < H - 1) wallYWithDoor(x0, y0, y1, (y0 + y1) / 2, z0, z1, intWallMats);
      if (Math.abs(x1) < H - 1) wallYWithDoor(x1, y0, y1, (y0 + y1) / 2, z0, z1, intWallMats);
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      propSpot(cx, cy, i);
      addProp(models[1], cx - 44, cy, z0, 90);
      addProp(models[1], cx + 44, cy, z0, 270);
      // 会议室为到顶封闭房，楼层四象限灯被隔墙挡住，室内另补一盏顶灯
      addEntity("light", {
        origin: `${wx(cx)} ${wy(cy)} ${wz(z1 - 24)}`,
        _light: "255 240 214 210", _distance: "300", _lightHDR: "-1 -1 -1 1",
      });
    });
  } else if (theme === "server") {
    // 【R577】4F 服务器/档案层精装（实拍 b3 f4_off 大片空场 + 旧道具埋进机柜）。
    // 【R578】实拍仍偏空、浅灰机柜像混凝土块：改为深炭灰石墨机柜（tower_clad 侧面 + frame_alu 顶），
    //   西/东环带各 9 列（y=-540..540 每 120 一列）+ 南/北环带各 3 列 = 24 列（较 R577 的 12 列翻倍），
    //   机柜体 120(X，径向)×60(Y)×128u；西南角保留 2 个 NOC 工位，端头散置主机。
    sig.push("aisle:24-rack-rows+noc-workstations");
    cladCoreFaces(coreClad(MAT.towerClad, 0.05)); // R579：核心筒包深炭灰铝板，与机柜岛同色系
    const rackMats = { top: MAT.frameAlu, side: MAT.towerClad, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
    const racks = [];
    for (const sx of [-1, 1]) for (const y of [-540, -420, -300, -180, 0, 180, 300, 420, 540]) racks.push([sx * 660, y]);
    for (const sy of [-1, 1]) for (const x of [-300, 0, 300]) racks.push([x, sy * 716]);
    for (const [x, y] of racks) addDetail(x - 60, y - 30, z0, x + 60, y + 30, z0 + 128, rackMats);
    // 机柜端头散置主机/档案柜（落在机柜列间隙，不再压进柜体）
    for (const [x, y, yw] of [[-660, -300, 90], [-660, 0, 270], [-660, 300, 90], [660, -300, 270], [660, 0, 90], [660, 300, 270]]) {
      addProp("models/props/cs_office/computer_caseb.mdl", x + (x < 0 ? 78 : -78), y, z0, yw);
    }
    // 四角端头主机（贴近幕墙内侧，补齐环带转角）
    for (const [x, y, yw] of [[-738, -770, 0], [738, -600, 90], [-738, 600, 90], [738, 600, 0]]) {
      addProp("models/props/cs_office/computer_caseb.mdl", x, y, z0, yw);
    }
    // 西南角 NOC 工位（x=-730 贴西侧，桌长沿 Y；面朝东）：2 桌 2 椅 2 显示器 2 主机 1 绿植
    for (const dy of [-560, -680]) {
      addProp("models/props_interiors/desk_metal.mdl", -722, dy, z0, 0);
      addProp("models/props/cs_office/chair_office.mdl", -660, dy, z0, 90);
      addProp("models/props_office/computer_monitor_01.mdl", -736, dy, z0 + 33.3 + 1.9 - 4, 90);
      addProp("models/props/cs_office/computer_caseb.mdl", -735, dy + 34, z0, 0);
    }
    addProp("models/props_foliage/mall_big_plant01.mdl", -740, -440, z0, 0);
    addProp("models/props/cs_office/trash_can.mdl", -670, -744, z0, 0);
    addProp("models/props/cs_office/shelves_metal1.mdl", 752, -700, z0, 90);
    // 【R577 RNG 保序】旧版 4 列机柜：每列 propSpot 1 次 + addProp 随机朝向 1 次，共 8 次 rng；补回以保持后续城市随机流不变。
    for (let i = 0; i < 8; i++) rng();
  } else if (theme === "restaurant") {
    // 【R577】5F 餐厅精装（实拍 b3 f5_dine 大片空场 + 旧版把冰箱/灶台当餐桌摆）：
    //   北侧吧台保留；南环带 5 桌 + 东/西环带各 3 桌（每桌 4 椅）；北侧 4 张吧椅；吧台摆咖啡机/微波炉；
    //   东北角灶台/小冰箱 + 东南角自动售货机 + 四角大绿植。全为 prop，不新增 brush。
    sig.push("open:big-space+bar+11-dining-tables+bar-stools");
    cladCoreFaces(coreClad(MAT.doorWood, 0.05)); // R579：核心筒包胡桃木饰面，消除 f5_dine 前向整面灰墙
    addDetail(-520, 640, z0, 520, 700, z0 + 80, { top: MAT.trim, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW" });
    const cafeSet = (x, y, yaw4 = true) => {
      addProp("models/props_interiors/table_cafeteria.mdl", x, y, z0, 0);
      addProp("models/props_interiors/chair_cafeteria.mdl", x, y - 42, z0, 180); // 南椅面向北
      addProp("models/props_interiors/chair_cafeteria.mdl", x, y + 42, z0, 0);   // 北椅面向南
      if (yaw4) {
        addProp("models/props_interiors/chair_cafeteria.mdl", x - 42, y, z0, 90);
        addProp("models/props_interiors/chair_cafeteria.mdl", x + 42, y, z0, 270);
      }
    };
    // 南环带单排 5 桌（y=-640，距核心墙 272u、距玻璃 144u，椅背最近 -682）
    for (const x of [-600, -300, 0, 300, 600]) cafeSet(x, -640);
    // 东/西环带各 3 桌（|x|=640，距核心墙 272u，椅背最近 682）
    for (const x of [-640, 640]) for (const y of [-160, 60, 280]) cafeSet(x, y);
    // 北侧吧椅 4 张（吧台南缘 y=640，椅子中心 y=596，靠背离吧台 28u）
    for (const x of [-450, -150, 150, 450]) addProp("models/props_interiors/chair_cafeteria.mdl", x, 596, z0, 0);
    // 吧台台面设备（台面 z0+80）：咖啡机 ×2 + 微波炉 ×1；东北角地面灶台/小冰箱
    addProp("models/props_interiors/coffee_maker.mdl", -430, 670, z0 + 80 - 4, 0);
    addProp("models/props_interiors/coffee_maker.mdl", -350, 670, z0 + 80 - 4, 0);
    addProp("models/props/cs_office/microwave.mdl", -250, 670, z0 + 80 - 4, 0);
    addProp("models/props_interiors/stove02.mdl", 590, 690, z0, 180);
    addProp("models/props_interiors/fridge_mini.mdl", 670, 690, z0, 180);
    addProp("models/props_office/vending_machine01.mdl", 715, 470, z0, 180);
    // 四角绿植 + 2 个垃圾桶（西南/东南角）
    for (const [x, y] of [[-735, 735], [735, 735], [-735, -735], [735, -735]]) addProp("models/props_foliage/mall_big_plant01.mdl", x, y, z0, 0);
    addProp("models/props/cs_office/trash_can.mdl", -500, 610, z0, 0);
    addProp("models/props/cs_office/trash_can.mdl", 500, 610, z0, 0);
    // 【R577 RNG 保序】旧版 5 次 propSpot 消耗 5 次 rng，补回以保持后续城市随机流不变。
    for (let i = 0; i < 5; i++) rng();
  } else if (theme === "equipment") {
    // 【R577】6F 设备/避难层精装 + 修复穿板（旧 tank_medium 高 270u 穿楼板从 F7 冒出）。
    // 【R578】实拍 b3 f6_eq 仍大片空 terrazzo、5 个浅灰大盒毫无设备感：
    //   撤掉 5 个 160³ 空白大盒，改摆真实设备模型（柴油泵 / 大型风管机组 / 落地空调机组 / 酒店屋顶设备 / 小设备箱），
    //   北墙补 2 个落地配电柜模型 + 环带顶部 4 条深灰风管；保留南墙储物柜、北/东货架、核心墙空调与开关、西侧夹层。
    //   设备均贴环带外侧（|x| 或 |y| ≥ 650u），中间留 ≥300u 主通道，不压核心筒门与楼梯口；全部零刷 prop（-5 旧盒 +4 风管）。
    sig.push("irregular:equipment-row+wall-switchgear+overhead-ducts");
    cladCoreFaces(coreClad(MAT.wallAlt, 0.075)); // R579：核心筒包拉丝钢板，消除 f6_room 空白墙
    const eq = (model, x, y, yaw = 0, dz = 0) => addProp(model, x, y, z0 + dz, yaw);
    // 西环带设备列（避开西侧 y∈[-300,300] 的可行走管廊夹层，只摆南北两段）
    eq("models/props_equipment/diesel_pump.mdl", -700, -520, 0);
    eq("models/props_equipment/diesel_pump.mdl", -700, -700, 180);
    eq("models/props_rooftop/hotel_rooftop_equip001.mdl", -700, 480, 0);
    eq("models/props_rooftop/vent_large1.mdl", -700, 700, 90);
    // 东环带设备列
    eq("models/props_rooftop/acunit01.mdl", 690, -600, 90, 64);           // 原点居中，dz=64 落地
    eq("models/props_equipment/diesel_pump.mdl", 700, -330, 0);
    eq("models/props_rooftop/vent_large1.mdl", 700, -60, 90);
    eq("models/props_rooftop/acunit01.mdl", 690, 200, 90, 64);
    eq("models/props_equipment/diesel_pump.mdl", 700, 520, 180);
    // 北环带（贴外墙，留出 y=786 配电柜前净空）
    eq("models/props_rooftop/hotel_rooftop_equip001.mdl", -200, 700, 90);
    eq("models/props_rooftop/vent_large1.mdl", 200, 710, 0);
    // 南环带（避开西段储物柜 x -600..-390）
    eq("models/props_rooftop/hotel_rooftop_equip001.mdl", -100, -715, 90);
    eq("models/props_equipment/diesel_pump.mdl", 200, -710, 0);
    // 小设备箱（hotel_rooftop_equip002 65×65×40 / 003 31×36×74）填空角与通道边
    for (const [x, y] of [[0, 740], [500, 650], [-745, 345], [745, -470]]) eq("models/props_rooftop/hotel_rooftop_equip002.mdl", x, y, 0);
    for (const [x, y] of [[-765, 760], [765, 760], [-765, -400], [650, 650]]) eq("models/props_rooftop/hotel_rooftop_equip003.mdl", x, y, 0);
    // 北墙落地配电柜（electricalbox01 13×277×128u，yaw90 贴墙展开）：2 面并排居中，高 128 < 净高 144
    eq("models/props/de_nuke/electricalbox01.mdl", -150, 786, 90);
    eq("models/props/de_nuke/electricalbox01.mdl", 150, 786, 90);
    // 环带顶部 4 条深灰风管（z0+118..132，净高余量足，不参与 NAV）
    const ductMats = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 };
    addDetail(-780, -640, z0 + 118, -740, 640, z0 + 132, ductMats);
    addDetail(740, -640, z0 + 118, 780, 640, z0 + 132, ductMats);
    addDetail(-320, 750, z0 + 118, 320, 780, z0 + 132, ductMats);
    addDetail(-320, -780, z0 + 118, 320, -750, z0 + 132, ductMats);
    // 南墙储物柜列（lockers001a 39×53×77u，原点居中 → dz=+36 落地）
    for (const x of [-600, -530, -460, -390]) addProp("models/props/de_train/lockers001a.mdl", x, -758, z0 + 36, 90);
    // 北墙备件货架（shelves_metal1 34×66×90u）
    for (const x of [-600, -500, 500, 600]) addProp("models/props/cs_office/shelves_metal1.mdl", x, 752, z0, 0);
    // 东墙货架 ×2（x=760，避开东侧设备列）
    addProp("models/props/cs_office/shelves_metal.mdl", 760, -690, z0, 90);
    addProp("models/props/cs_office/shelves_metal.mdl", 760, -760, z0, 90);
    // 核心墙挂式空调 ×4（原点居中，dz=+62 → 底离地约 22u）
    for (const [x, y, yw] of [[-210, -392, 0], [210, -392, 0], [-210, 392, 180], [210, 392, 180]]) {
      addProp("models/coord2map/ac_outdoor_clean001.mdl", x, y, z0 + 62, yw);
    }
    // 核心墙配电开关 ×4（原点居中，dz=+72）
    for (const [x, y, yw] of [[-310, -391, 0], [310, -391, 0], [-310, 391, 180], [310, 391, 180]]) {
      addProp("models/props_unique/generator_switch_01.mdl", x, y, z0 + 72, yw);
    }
    // 管廊夹层（可行走，标高 72）——西侧环带
    addBox(-720, -300, z0 + 72, -600, 300, z0 + 80, { top: MAT.floor, side: MAT.wallAlt, bottom: MAT.ceil });
    // 【R577 RNG 保序】旧版 6 台机组消耗 12 次 rng，补回以保持后续城市随机流不变。
    for (let i = 0; i < 12; i++) rng();
  } else if (theme === "atlobby") {
    // 【R577】7F 空中大堂精装（实拍 b3 f7_at 仅 6 件道具、沙发/绿植叠放）：
    //   西/东两侧候客沙发组（各 1 沙发 + 1 茶几 + 2 单椅 + 2 绿植，贴玻璃内侧但不挡西翼落地窗景）；
    //   北侧信息台长椅 + 2 绿植；南侧长椅 + 2 绿植（避开南侧楼梯口 x=302）；全部零刷 prop。
    sig.push("open:large-hall+west-east-lounge+north-south-bench");
    cladCoreFaces(coreClad(MAT.doorWood, 0.05)); // R579：核心筒包胡桃木，消除 f7_at 右向/f7_lng 亮米白大墙
    // 西侧沙发组：沙发靠西翼幕墙（x=-690），茶几居中，单椅两把在南北侧
    addProp("models/props_interiors/sofa01.mdl", -700, 0, z0, 0);
    addProp("models/props_interiors/coffee_table_oval.mdl", -610, 0, z0, 0);
    addProp("models/props_interiors/sofa_chair01.mdl", -560, -120, z0, 180);
    addProp("models/props_interiors/sofa_chair01.mdl", -560, 120, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", -710, -150, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", -710, 150, z0, 0);
    // 东侧沙发组（镜像）
    addProp("models/props_interiors/sofa01.mdl", 700, 0, z0, 180);
    addProp("models/props_interiors/coffee_table_oval.mdl", 610, 0, z0, 0);
    addProp("models/props_interiors/sofa_chair01.mdl", 560, -120, z0, 180);
    addProp("models/props_interiors/sofa_chair01.mdl", 560, 120, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", 710, -150, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", 710, 150, z0, 0);
    // 北侧：长椅 + 两侧绿植（信息台改由长椅收口，避免大件挡候梯厅）
    addProp("models/props_mall/mall_bench.mdl", 0, 620, z0, 180);
    // 【R579】原北侧绿植在 (±180,620) 正挡 f7_at (179,570) / f7_lng (-471,570) 两机位前向镜头（yaw0 朝 +x 直穿绿植）；
    //   改贴北幕墙内侧 (±320,750)，横向偏离走廊视轴约 50°，两机位前向视线全开，长椅两端仍有绿意。
    addProp("models/props_foliage/mall_big_plant01.mdl", -320, 750, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", 320, 750, z0, 0);
    // 南侧：长椅 + 绿植（x=0 长椅宽 90，距楼梯口 x=302 留足 200u）
    addProp("models/props_mall/mall_bench.mdl", 0, -640, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", -180, -680, z0, 0);
    addProp("models/props_foliage/mall_big_plant01.mdl", 180, -680, z0, 0);
    // 【R577 RNG 保序】旧版 3 次 propSpot 消耗 3 次 rng，补回以保持后续城市随机流不变。
    for (let i = 0; i < 3; i++) rng();
  } else if (theme === "observation") {
    // 观景前厅：闸机/展板蛇形动线，分列西/东/北环带，不压核心筒
    sig.push("serpentine:queue-barriers+display-boards+benches+planters");
    cladCoreFaces(coreClad(MAT.towerClad, 0.05)); // R579：核心筒包深炭灰铝板，消除 f8_obs 前向整面米白大理石墙
    const bars = [
      [-720,-220,-600,-200], [-720,120,-600,140],   // 西环带
      [-720,-700,-600,-680], [-200,-700,-120,-680], [400,-700,520,-680], // 南环带（东/北外环带让位 8F→天台维保楼梯）
    ];
    // 【R601-v2】展台顶统一摆大绿植（mall_big_plant01，已实拍验证）：原 models[(i+1)] 会落到未验证模型，
    //   且展台高 100u 放桌椅比例不对；绿植与商业观景前厅气质一致。
    bars.forEach(([x0, y0, x1, y1], i) => { addDetail(x0, y0, z0, x1, y1, z0 + 100, { top: MAT.trim, side: MAT.wallAlt, bottom: "TOOLS/TOOLSNODRAW" }); propSpot((x0+x1)/2, (y0+y1)/2, i); const _ry = r(rng() * 360); addProp("models/props_foliage/mall_big_plant01.mdl", (x0+x1)/2, (y0+y1)/2, z0 + 100, _ry); }); // rng 调用次数与旧版一致（每 bar 1 次），保随机流
    // 【R578】观景层实拍 f8_obs 大片空场：沿四面幕墙补候客长椅 7 张（面向窗外）、大绿植 5 盆（避开东北维保楼梯 P0 与南环展板）、
    //   小型展陈台 4 座 + 长展板 1 座；全部 prop，不消耗 rng、不新增 brush，不挡环廊主通道。
    const obsBench = "models/props_mall/mall_bench.mdl";
    for (const [x, y, yw] of [[-735, -440, 90], [-735, 400, 90], [735, -440, 90], [735, 400, 90], [-300, 735, 0], [250, 735, 0], [250, -745, 0]]) {
      addProp(obsBench, x, y, z0, yw);
    }
    for (const [x, y] of [[-735, 735], [400, 735], [-500, -745], [0, -745], [735, -620]]) {
      addProp("models/props_foliage/mall_big_plant01.mdl", x, y, z0, 0);
    }
    // 【R601-v2】原 4 座 mall_display_06 展陈台全部换成落地大绿植（已验证模型），消除白色线框道具；
    //   位置贴近四面幕墙内侧，不挡环廊主通道。
    for (const [x, y] of [[100, 730], [-100, 730], [-735, -300], [735, -300]]) {
      addProp("models/props_foliage/mall_big_plant01.mdl", x, y, z0, 0);
    }
    // 【R601-v2】原 mall_display_06b（白线框）→ 南幕墙内侧大绿植
    addProp("models/props_foliage/mall_big_plant01.mdl", 100, -730, z0, 0);
    // 【R601】F8 观景前厅补 2 组咖啡桌椅（复用 F5 餐厅已验证的 table_cafeteria/chair_cafeteria 组合）：
    //   原观景层只有长椅+展台，环带中部空；补两组座位增加“可停留观景”的室内人气，不挡环廊主通道。
    for (const tx2 of [-260, 260]) {
      addProp("models/props_interiors/table_cafeteria.mdl", tx2, 560, z0, 0);
      addProp("models/props_interiors/chair_cafeteria.mdl", tx2, 518, z0, 180); // 南椅面向北
      addProp("models/props_interiors/chair_cafeteria.mdl", tx2, 602, z0, 0);   // 北椅面向南
    }
  }
  return { signature: sig.join("|") };
}

// —— 剪刀坡道梯：两梯分列核心筒东西；每层单跑、半幅 115u、南北向交替（剪刀梯）——
// 坡度：标准层升 144u / 跑长 600u ≈13.5°；F1→F2 升 288u / 600u ≈25.6°。
// 两端 60u 全宽平台接核心筒楼面；坡道只用半幅，另一半留给上下层对向跑通过。
function buildStairs(doc, ctx) {
  const { wx, wy, wz, addBox, r, rng, breakA, breakB } = ctx;
  // 【R567】踏步板水磨石、侧墙内墙乳胶漆；uv 按踏步顶面取 6.5
  const stairMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.10 };
  // 坡道梯井：A 西侧整条、B 东侧整条；对角错开，避开 ±120 电梯井
  const wells = {
    A: { x0: -360, y0: -360, x1: -130, y1: 360, brk: breakA },
    B: { x0: 130,  y0: -360, x1: 360, y1: 360, brk: breakB },
  };
  const PLAT = 60;     // 两端平台进深（全宽）
  const HALF = 115;    // 坡道半幅宽（≥56u）

  const floorZ = (id) => FLOORS.find((f) => f.id === id)?.z0 ?? 0;
  const stops = FLOORS.map((f) => f.id);

  // 一条坡道楔刷：顶面从 (y0,zA) 斜升到 (y1,zB)，底面压到 baseZ（点序对齐既有屋顶坡道先例）
  function ramp(x0, y0, x1, y1, zA, zB, baseZ) {
    doc.wedge([
      { x: wx(x0), y: wy(y0), z: wz(zA) },
      { x: wx(x1), y: wy(y0), z: wz(zA) },
      { x: wx(x1), y: wy(y1), z: wz(zB) },
      { x: wx(x0), y: wy(y1), z: wz(zB) },
    ], wz(baseZ), stairMats);
  }

  for (const [, well] of Object.entries(wells)) {
    const { x0, y0, x1, y1, brk } = well;
    for (let k = 0; k + 1 < stops.length; k++) {
      const fLo = stops[k], fHi = stops[k + 1];
      const isBreak = brk[0] === fLo && brk[1] === fHi;
      const zLo = floorZ(fLo), zHi = floorZ(fHi);
      if (isBreak) {
        // 断点：实体杂物/起火封堵，井道填满到上层（不放通）
        addBox(x0, y0, zLo, x1, y1, zHi, METAL_MATS);
        continue;
      }
      // 第 k 层方向交替：偶数层南→北（用西半幅），奇数层北→南（用东半幅）
      const even = k % 2 === 0;
      const startY = even ? y0 : y1;          // 起跑边
      const endY = even ? y1 : y0;            // 到顶边
      const rampHalf = even ? [x0, x0 + HALF] : [x1 - HALF, x1];
      // 起跑平台（全宽，顶面齐 zLo）：按方向写死，不能用 min/max（奇数层会放到井外 ±420）。
      // 偶数：起跑 y[-360,-300]；奇数：起跑 y[300,360]。
      const sp0 = even ? y0 : y1 - PLAT, sp1 = even ? y0 + PLAT : y1;
      addBox(x0, sp0, zLo - 16, x1, sp1, zLo, stairMats);
      // 坡道半幅：按方向收进 PLAT。偶数南→北：y[-300,300]；奇数北→南：y[-300,300]。
      // 不能用 min/max——奇数层 startY=+360/endY=-360 会把范围拉成 ±420 冲出核心筒撞墙。
      const ry0 = even ? (startY + PLAT) : (endY + PLAT);
      const ry1 = even ? (endY - PLAT) : (startY - PLAT);
      const rampZA = even ? zLo : zHi;        // 起跑边端标高
      const rampZB = even ? zHi : zLo;
      ramp(rampHalf[0], ry0, rampHalf[1], ry1, rampZA, rampZB, zLo - 8);
      // 到顶平台（全宽，顶面齐 zHi）：偶数 y[300,360]；奇数 y[-360,-300]。
      const tp0 = even ? y1 - PLAT : y0, tp1 = even ? y1 : y0 + PLAT;
      addBox(x0, tp0, zHi - 16, x1, tp1, zHi, stairMats);
    }
    // 8F → 天台（924u）：坡道梯到 8F 为止，天台由电梯 6 停靠层直达。
    // 注意：此处不得再加盖全井收头板——板底 1152 会压住 F8 到顶平台与坡道上半段，
    // 净空只剩约 64u（<72u 生存者船体），nav 洪水在坡道 rel≈1088 断流。
    // 井道上方由核心筒四面墙（1152→1296）围护，1296 以上为实心填实塔身。
  }
}

// —— 单向落差：4F 楼板 96×96 洞口落 3F；2F 洞口落 1F ——
function buildDrops(doc, ctx) {
  const { addBox, addDetail, wallMats, r } = ctx;
  // 洞口位置放在外围空角（±640），避开电梯井/坡道井；与 DROP_HOLES 登记一致
  const drops = [
    { zSlab: 720, x: 640, y: 640 },   // D1：4F→3F（东北角）
    { zSlab: 432, x: -640, y: -640 }, // D2：2F→1F（西南角）
  ];
  // 楼板已是整块；用 NODRAW 薄板无法"挖洞"，这里在洞口下方补一块落台缓冲，
  // 洞口两侧加挡边（防止玩家走过头直接滑落），并在统计里登记洞口供探针/nav 核对。
  drops.forEach((d) => {
    addDetail(d.x - 48, d.y - 48, d.zSlab - 2, d.x + 48, d.y + 48, d.zSlab, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
  });
}

// —— 电梯：func_elevator 完整轿厢 + 6 层 info_elevator_floor + 按钮/门/铃 ——
function buildElevator(doc, ctx) {
  const { wx, wy, wz, addBox, addEntity, wallMats, r, rng, stops } = ctx;
  // 【R567】井道墙按内墙乳胶漆口径（同 intWallMats），不用外墙 facade
  const shaftWall = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.10 };
  const en = "city_tower_elevator";
  const ecx = 0, ecy = 0;
  const shaft = 120;             // 井道半宽
  const cabHalf = 96;            // 轿厢半宽 192×192
  const cabH = 128;              // 轿厢净高（≥96u 船体 + 头顶余量）
  const doorW = TOWER.doorW;     // 厅门净宽 56
  const doorH = 72;              // 厅门净高 72
  const shaftTop = 2360;         // 井道顶（机房/井道顶间，高出天台 140u）
  const z0 = stops[0].z;          // 轿厢起始楼面（1F，地板上表面 == 0）
  const zTop = stops[stops.length - 1].z;
  const zs = stops.map((s) => s.z);

  // ── 静态井道墙：西/东/南三面封到 shaftTop；北面按停靠层分段，每站留 56×72 厅门洞 ──
  addBox(-shaft, -shaft, 0, -shaft + 16, shaft, shaftTop, shaftWall);          // 西
  addBox(shaft - 16, -shaft, 0, shaft, shaft, shaftTop, shaftWall);            // 东
  addBox(-shaft, -shaft, 0, shaft, -shaft + 16, shaftTop, shaftWall);          // 南
  // 北墙分段：门洞 x∈[-28,28]、z∈[stop.z, stop.z+72]，其余全高实心
  const ny0 = shaft - 16, ny1 = shaft;
  let prevTop = 0;
  stops.forEach((s) => {
    // 门洞以下实心墙段
    if (s.z > prevTop) addBox(-shaft, ny0, prevTop, shaft, ny1, s.z, shaftWall);
    // 门洞两侧立柱（铝门套收口，frame_alu）
    addBox(-shaft, ny0, s.z, -doorW / 2, ny1, s.z + doorH, ALU_MATS);
    addBox(doorW / 2, ny0, s.z, shaft, ny1, s.z + doorH, ALU_MATS);
    prevTop = s.z + doorH;
  });
  // 最后一站门洞以上到井道顶
  addBox(-shaft, ny0, prevTop, shaft, ny1, shaftTop, shaftWall);

  // ── 轿厢：地板上表面 == 停靠楼面 z0（零台阶）；四壁 + 顶板 + 两块碰撞垫 ──
  const cabBoxes = [
    [ecx - cabHalf, ecy - cabHalf, z0 - 16, ecx + cabHalf, ecy + cabHalf, z0],            // 地板（顶面 z0）
    [ecx - cabHalf, ecy - cabHalf, z0, ecx - cabHalf + 16, ecy + cabHalf, z0 + cabH],     // 西壁
    [ecx + cabHalf - 16, ecy - cabHalf, z0, ecx + cabHalf, ecy + cabHalf, z0 + cabH],      // 东壁
    [ecx - cabHalf, ecy - cabHalf, z0, ecx + cabHalf, ecy - cabHalf + 16, z0 + cabH],     // 南壁
    // 北壁分段留门洞（x∈[-28,28]、z∈[z0,z0+72] 敞开，由轿厢门 func_door 覆盖）；
    // 只砌门洞两侧立柱 + 门洞以上横段，避免整面实心墙封死、开门后人穿不出轿厢。
    [ecx - cabHalf, ecy + cabHalf - 16, z0, ecx - doorW / 2, ecy + cabHalf, z0 + cabH],   // 北壁·门洞西侧立柱
    [ecx + doorW / 2, ecy + cabHalf - 16, z0, ecx + cabHalf, ecy + cabHalf, z0 + cabH],  // 北壁·门洞东侧立柱
    [ecx - cabHalf, ecy + cabHalf - 16, z0 + doorH, ecx + cabHalf, ecy + cabHalf, z0 + cabH], // 北壁·门洞以上横段
    [ecx - cabHalf, ecy - cabHalf, z0 + cabH, ecx + cabHalf, ecy + cabHalf, z0 + cabH + 16], // 顶板
    // R613 刷子瘦身：去掉与地板完全同足迹的「碰撞垫 1」，仅保留外扩 32u 的 256×256 碰撞垫 2（覆盖更大、防跌落仍有效）
    // 【R613 实测修复·定案】引擎会给 Brush 碰撞包围盒四周外扩 1u（见 doors.cpp 对 OBBSize 减 2 的注释），
    //   厅门与碰撞垫两侧都会外扩。实测仅压低谷门 Z 仍顶死（电梯停 3F 时 ent_fire Open 无效，开回 1F 即可），
    //   说明厅门沿 +X 滑入墙侧时始终与横跨厅门平面的垫子相碰。
    //   现把碰撞垫朝候梯厅方向的前沿从 +32u 收到 +5u（世界 y=1301），离厅门 y0=1306 留 5u 原始净空
    //   （两侧各外扩 1u 后仍有 3u），其余三边保持外扩 32u 防跌落，Z 仍保持楼面下 4u 双保险。
    [ecx - cabHalf - 32, ecy - cabHalf - 32, z0 - 7, ecx + cabHalf + 32, ecy + cabHalf + 5, z0 - 4], // 碰撞垫
    // 【R564-B1】轿厢内可辨识构件：随 func_elevator 实体一同升降，避免停在井道留下悬空件。
    // 西/东壁扶手横杆（4u 截面，位于厢内可行走高度 z0+42~46，不占门洞 x∈[-28,28]）
    [ecx - 92, ecy - 70, z0 + 42, ecx - 88, ecy + 70, z0 + 46],
    [ecx + 88, ecy - 70, z0 + 42, ecx + 92, ecy + 70, z0 + 46],
    // 厢内按钮面板（贴南壁内侧，承接厢内 func_button；面板不穿北壁门洞）
    [ecx - 32, ecy - 84, z0 + 34, ecx - 12, ecy - 80, z0 + 62],
    // 楼层显示条（北壁门洞上方窄面板，门洞顶 z0+72 以上，与厢门不冲突）
    [ecx - 22, ecy + 80, z0 + 74, ecx + 22, ecy + 84, z0 + 82],
  ];
  // 电梯本体输出：顶层 roof 与底层 f1 与电梯 top/bottom 位置重合，引擎只发 OnReachedTop/OnReachedBottom
  // （实测：该位置 info_elevator_floor.OnReachedFloor 不触发）；中间层走 info_floor 的 OnReachedFloor。
  const elevOut = [
    ["OnReachedTop", `${en}_halldoor_roof`, "Open", "", "0", "-1"],
    ["OnReachedTop", `${en}_cabdoor`, "Open", "", "0", "-1"],
    ["OnReachedTop", `${en}_bell`, "PlaySound", "", "0", "-1"],
    ["OnReachedBottom", `${en}_halldoor_f1`, "Open", "", "0", "-1"],
    ["OnReachedBottom", `${en}_cabdoor`, "Open", "", "0", "-1"],
    ["OnReachedBottom", `${en}_bell`, "PlaySound", "", "0", "-1"],
  ];
  // 【R590 关键修复】brushEntityMulti 不做坐标变换，盒子必须是世界坐标：
  //   旧代码直接把局部坐标 cabBoxes 传给 brushEntityMulti，导致整台电梯轿厢 + 6 层厅门 + 轿厢门
  //   全部堆在 VMF 世界原点 (0,110,z)，不在 T1 核心筒内：实拍里广场上那串“纯白方板”就是它们
  //   （既位置错、又因 coord2map/door_steel 未部署到游戏被渲染成 fallback 白块）。
  const cabBoxesWorld = cabBoxes.map(([x0, y0, z0b, x1, y1, z1b]) => [
    wx(x0), wy(y0), wz(z0b), wx(x1), wy(y1), wz(z1b),
  ]);
  doc.brushEntityMulti("func_elevator", {
    targetname: en,
    // origin 保持楼层地板高度：func_elevator 的 top/bottom 以该 origin 为基准插值升降
    origin: `${wx(ecx)} ${wy(ecy)} ${wz(z0)}`,
    top: `${wx(ecx)} ${wy(ecy)} ${wz(zTop)}`,
    bottom: `${wx(ecx)} ${wy(ecy)} ${wz(z0)}`,
    speed: "33", acceleration: "33",
    spawnflags: "0",
  }, cabBoxesWorld, "coord2map/metal_panel", elevOut, 0.075);

  // 6 个停靠层 info_elevator_floor：楼层标识 = 实体 targetname（MoveToFloor 参数按名匹配）。
  // 中间层到达时由本实体 OnReachedFloor 开该层厅门 + 轿厢门并响铃；roof/f1 见电梯本体输出。
  stops.forEach((s) => {
    const isEnd = s.floorName === "roof" || s.floorName === "f1";
    const floorOut = isEnd ? [] : [
      ["OnReachedFloor", `${en}_halldoor_${s.floorName}`, "Open", "", "0", "-1"],
      ["OnReachedFloor", `${en}_cabdoor`, "Open", "", "0", "-1"],
      ["OnReachedFloor", `${en}_bell`, "PlaySound", "", "0", "-1"],
    ];
    addEntity("info_elevator_floor", {
      targetname: s.floorName,
      // 【R613 实测修复】旧值 wz(s.z + 16) 会让电梯 origin 停在楼面上方 16u：
      //   ① 轿厢地板高于候梯厅楼面 16u，形成台阶；
      //   ② 轿厢底部外扩 32u 的碰撞垫（相对电梯 z-3..z-0.5）随轿厢升起后
      //      正好横穿厅门底部 3u，导致到层时 OnReachedFloor 的 halldoor Open 被顶住无法滑开
      //      （轿门因 parentname 跟随且不碰撞父实体，所以仍能打开）。
      //   改为与楼面标高一致的 wz(s.z) 后，电梯停靠零台阶，碰撞垫落在厅门门槛以下，
      //   且 f1/roof 两端的 origin 分别与 bottom/top 重合，能正确触发 OnReachedBottom/OnReachedTop。
      origin: `${wx(ecx)} ${wy(ecy)} ${wz(s.z)}`,
    }, floorOut);
  });

  // 厅外按钮（北面候梯厅 y∈[120,360]，贴门侧）+ 带 brush 的厅门 func_door
  stops.forEach((s, i) => {
    // 【R613 功能修复】旧版 addEntity 只生成点实体、没有 solid，编译后 model=None 且 origin 在 y=1350 悬空；
    //   现改为带 1 块实心刷的 brushEntityMulti：贴北墙外皮 local y=120..126（world y=1320..1326）、
    //   门洞右侧 local x=38..50、离地 z+42..62，发光琥珀按钮面朝候梯厅，确实可看可按。
    const btnX0 = doorW / 2 + 10, btnX1 = doorW / 2 + 22;
    const btnY0 = shaft, btnY1 = shaft + 6;
    const btnZ0 = s.z + 42, btnZ1 = s.z + 62;
    doc.brushEntityMulti("func_button", {
      targetname: `${en}_hallbtn_${s.floorName}`,
      origin: `${wx((btnX0 + btnX1) / 2)} ${wy((btnY0 + btnY1) / 2)} ${wz((btnZ0 + btnZ1) / 2)}`,
      wait: "1", speed: "5", lip: "0",
      // 【R613 实测修复】旧版写 StartDisabled=1 并让 relay 发 Enable，但反编译 buttons.cpp 证实
      //   func_button(CBaseButton) 既无 StartDisabled 键也无 Enable/Disable 输入（那是 momentary_rot_button）；
      //   改为使用引擎真实支持的 SF_BUTTON_LOCKED=2048 初始锁定（1025+2048=3073），闸1 relay 发 Unlock 解锁。
      spawnflags: i === 0 ? "3073" : "1025", // Don't move + Use Activates + 1F 初始 Locked
      sounds: "32",       // clickbeep，给玩家按下反馈
      locked_sound: "10", // 闸1 前按 1F 呼梯按钮播放锁定提示音
    }, [[wx(btnX0), wy(btnY0), wz(btnZ0), wx(btnX1), wy(btnY1), wz(btnZ1)]],
      "coord2map/neon_tube_amber", [
      // 呼梯/选层；到层开门与响铃由 info_floor.OnReachedFloor / 电梯 OnReachedTop·Bottom 触发
      ["OnPressed", en, "MoveToFloor", s.floorName, "0", "-1"],
    ], 0.08);
    // 厅门：单扇 56 宽 × 12 厚 × 72 高 brush，闭合正好盖住北墙门洞；到层由到达输出 Open，wait 后自动关
    // 【R590】brush 几何必须写世界坐标（wx/wy/wz），否则门会堆在世界原点 (0,110,z) 而非 T1 电梯厅。
    const doorPanel = [
      [wx(ecx - doorW / 2), wy(ny0 + 2), wz(s.z), wx(ecx + doorW / 2), wy(ny1 - 2), wz(s.z + doorH)],
    ];
    doc.brushEntityMulti("func_door", {
      targetname: `${en}_halldoor_${s.floorName}`,
      origin: `${wx(ecx)} ${wy((ny0 + ny1) / 2)} ${wz(s.z + doorH / 2)}`,
      spawnflags: "0", speed: "8", wait: "2", lip: "8",
      distance: String(doorW),
    }, doorPanel, MAT.doorSteel, null, 0.04);
    // 候梯厅顶灯（厅中心 y≈240、天花下 z+130，各层一盏；补楼层四象限灯照不到的电梯厅幽暗区）。
    // 原贴门灯 y=170、z+72 被门立柱/北墙包在井道侧，8F 厅内实测全黑（mean4.4 暗97%）；
    // 本轮移到厅中心天花下（天花 1296，灯 z+130=1282，下 14u）并提亮度 230→280、距离 360→440。
    addEntity("light", {
      origin: `${wx(ecx)} ${wy(shaft + 120)} ${wz(s.z + 130)}`,
      _light: "255 240 214 280", _distance: "440", _lightHDR: "-1 -1 -1 1",
    });
  });

  // 厢内按钮（parentname=电梯）：R613 改为 6 个带实心刷的 func_button，2 列 × 3 排贴在
    // 南壁按钮面板外表面（面板 local y[-84,-80]，按钮凸出到 y[-80,-77]），不再 6 个全叠在 (-1200,1140) 空中。
    // local 网格：x 两列 [-30,-23] / [-21,-14]；z 三排 +38..43 / +45..50 / +52..57（自下而上 f1/f3 → f4/f6 → f8/roof）。
    stops.forEach((s, i) => {
      const col = i % 2, row = Math.floor(i / 2);
      const bx0 = -30 + col * 9, bx1 = bx0 + 7;
      const bz0 = z0 + 38 + row * 7, bz1 = bz0 + 5;
      const by0 = ecy - 80, by1 = ecy - 77;
      doc.brushEntityMulti("func_button", {
        targetname: `${en}_cabbtn_${s.floorName}`,
        parentname: en,
        origin: `${wx((bx0 + bx1) / 2)} ${wy((by0 + by1) / 2)} ${wz((bz0 + bz1) / 2)}`,
        wait: "1", speed: "5", lip: "0",
        spawnflags: "1025", sounds: "32", // 静态按钮 + Use 激活 + clickbeep 反馈
      }, [[wx(bx0), wy(by0), wz(bz0), wx(bx1), wy(by1), wz(bz1)]],
        "coord2map/neon_tube_amber", [
        ["OnPressed", en, "MoveToFloor", s.floorName, "0", "-1"],
      ], 0.08);
    });

  // 轿厢门（随电梯 parent）：北壁开口处单扇 brush
  // 【R590】brush 几何同样写世界坐标，初始位置在轿厢北壁门洞处（与 parent 初始位置一致）
  doc.brushEntityMulti("func_door", {
    targetname: `${en}_cabdoor`,
    parentname: en,
    origin: `${wx(ecx)} ${wy(ecx + cabHalf - 8)} ${wz(z0 + doorH / 2)}`,
    spawnflags: "0", speed: "8", wait: "2", lip: "8", distance: String(doorW),
  }, [[wx(ecx - doorW / 2), wy(ecy + cabHalf - 14), wz(z0), wx(ecx + doorW / 2), wy(ecy + cabHalf - 2), wz(z0 + doorH)]],
    MAT.doorSteel, null, 0.04);

  // 【R701】到层提示音：原写法 message="plats/elevbell1.wav" 在游戏 left4dead2 与 dlc1/2/3 的 pak01 VPK
  //   及 sound\plats 松文件里都不存在（无音源）；且 spawnflags="1"（EVERYWHERE，缺 START_SILENT=16｜
  //   NOT_LOOPING=32）按本机 L4D2 源码 ambientgeneric.cpp 语义会开图即循环播放并置 m_fActive=true，
  //   令到达时 PlaySound 输入被 if(!m_fActive) 守卫吞掉；volume 在源码里不是 ambient_generic 的键。
  //   R701 改：官方真实存在的 buttons/bell1.wav（0.69s 单次铃响，RMS≈0.251；health=4 → 有效响度≈0.10），
  //   spawnflags=48（静默起始+单次不循环）、pitch=100、radius=600（电梯井+候梯厅），由到达输出 PlaySound 单次触发。
  addEntity("ambient_generic", {
    targetname: `${en}_bell`,
    origin: `${wx(ecx)} ${wy(ecy)} ${wz(z0 + 64)}`,
    message: "buttons/bell1.wav",
    health: "4", radius: "600", pitch: "100", spawnflags: "48",
  });

  // 轿厢顶灯（parent 电梯，随轿厢升降；厢内无固定楼层灯，否则轿厢升到高处会留悬空光）
  addEntity("light", {
    parentname: en,
    origin: `${wx(ecx)} ${wy(ecy)} ${wz(z0 + cabH - 12)}`,
    _light: "255 240 210 220", _distance: "320", _lightHDR: "-1 -1 -1 1",
  });
}

// —— 闸门：闸1 配电室合闸 → 启用 1F 呼梯；闸2 监控室 → 解锁 6F→7F 防火门 ——
// 【R613 功能修复】旧版三个 func_button 与防火门全是无 solid 的 addEntity（BSP 中 model=None），
//   按钮不可见不可按、防火门不阻挡；现全部改为带实心刷的 brushEntityMulti，并贴核心筒完成面安装。
function buildGates(doc, ctx) {
  const { wx, wy, wz, addEntity, addBox, r } = ctx;
  const en = "city_tower_elevator";

  // 闸1：6F 配电室按钮 → 中继 Enable 1F 呼梯按钮
  // 安装位置：F6 核心筒东面拉丝钢饰面（local x=368..376），按钮盒 local x=376..382 凸出 6u；
  // local y=313..327、z=904..924（离地约 50u），世界坐标朝东环带，确实可见可按。
  doc.brushEntityMulti("func_button", {
    targetname: "gate1_switch_f6",
    origin: `${wx(379)} ${wy(320)} ${wz(864 + 50)}`,
    wait: "1", speed: "5", lip: "0", spawnflags: "1025", sounds: "14", // 静态发光按钮 + 灯开关音反馈
  }, [[
    wx(376), wy(313), wz(864 + 40),
    wx(382), wy(327), wz(864 + 60),
  ]], "coord2map/neon_tube_amber", [
    ["OnPressed", "gate1_relay", "Trigger", "", "0", "-1"],
  ], 0.08);
  addEntity("logic_relay", { targetname: "gate1_relay" }, [
    // 【R613 实测修复】CBaseButton 的真实解锁输入为 Unlock（旧 Enable 被引擎忽略）
    ["OnTrigger", `${en}_hallbtn_f1`, "Unlock", "", "0", "-1"],
  ]);

  // 闸2：4F 监控室按钮 → 解锁并打开 6F→7F 防火门
  // 安装位置：F4 核心筒西面深炭灰铝板（local x=-376），按钮盒 local x=-382..-376 凸出朝西环带；
  // local y=-327..-313、z=616..636，世界坐标与 4F 监控室动线一致。
  doc.brushEntityMulti("func_button", {
    targetname: "gate2_switch_f4",
    origin: `${wx(-379)} ${wy(-320)} ${wz(576 + 50)}`,
    wait: "1", speed: "5", lip: "0", spawnflags: "1025", sounds: "14",
  }, [[
    wx(-382), wy(-327), wz(576 + 40),
    wx(-376), wy(-313), wz(576 + 60),
  ]], "coord2map/neon_tube_amber", [
    ["OnPressed", "gate2_relay", "Trigger", "", "0", "-1"],
  ], 0.08);

  // 6F→7F 防火门：挂在 F7 南墙 B 梯出口（STAIR_EXIT_FLOORS.F7: side=S, gapX=302），
  // 洞宽 56（local x 274..330）、墙厚 16（local y -368..-352），门板 56×8×144 满高嵌在洞中；
  // 初始锁定（spawnflags 2048）并支持 +use 开启（256），闸2 触发 Unlock + Open 后向 -X 滑入长西墙隐藏。
  doc.brushEntityMulti("func_door", {
    targetname: "gate2_firedoor_f6_f7",
    origin: `${wx(302)} ${wy(-360)} ${wz(1008 + 72)}`,
    spawnflags: "395520", // 2048 Starts locked + 256 Use Opens + 131072 Block Infected nav + 262144 Block Survivor nav
    speed: "8", wait: "3", lip: "0", distance: "56",
    movedir: "0 180 0", // 沿 -X 滑入西侧长墙（+X 仅 30u 墙段会露头 26u）
    locked_sound: "10", locked_sentence: "4",     // Buzz + Fire Door 锁定提示
    unlocked_sound: "3", unlocked_sentence: "4",
  }, [[
    wx(274), wy(-364), wz(1008),
    wx(330), wy(-356), wz(1008 + 144),
  ]], MAT.doorSteel, null, 0.04);
  addEntity("logic_relay", { targetname: "gate2_relay" }, [
    ["OnTrigger", "gate2_firedoor_f6_f7", "Unlock", "", "0", "-1"],
    ["OnTrigger", "gate2_firedoor_f6_f7", "Open", "", "0.2", "-1"],
  ]);

  // 备选保底：3F 老板间一份"门禁卡"（可拾取道具，实现成本高时仅作注释占位实体）
  // 【R671 实机拾取修复】补 spawnflags=2 + count=1，避免 CWeaponSpawn 默认 m_itemCount=0 被导演过滤或计数异常。
  addEntity("weapon_first_aid_kit_spawn", {
    targetname: "boss_keycard_f3",
    origin: `${wx(-560)} ${wy(-560)} ${wz(432 + 8)}`,
    angles: "0 0 0",
    spawnflags: "2",
    count: "1",
  });
}

// —— 天台 5 处空间 + 8F→天台静态维保楼梯（nav 洪泛备用通道，电梯为快捷竖井）——
function buildRooftop(doc, ctx) {
  const { wx, wy, wz, addBox, addDetail, addProp, addEntity, wallMats, ceilMats, r, rng, MAT } = ctx;
  const zR = TOWER.roofZ;
  const zStart = FLOORS.find((f) => f.id === "F8").z0;   // 1152，F8 楼面
  // 【R567】踏步板水磨石、侧墙内墙乳胶漆；uv 按踏步顶面取 6.5
  const stairMats = { top: MAT.floor, side: MAT.wallInterior, bottom: MAT.ceil, uv: 0.10 };

  // 天台楼板：先切电梯井洞（±120）；再切维保楼梯洞——
  // 顶平台 P3 足迹（x[520,784] y[-784,-270]）+ R3 坡道整条足迹（x[640,784] y[-270,500]），
  // 保证坡道上方净空 ≥72u，不被天台板压成低净空过道。
  const ELEV_HOLE = [-120, -120, 120, 120];
  const STAIR_HOLES = [[520, -784, 784, -270], [640, -270, 784, 500]];
  let rects = [[-TOWER.half, -TOWER.half, TOWER.half, TOWER.half]];
  rects = cutRects(rects, ELEV_HOLE);
  for (const h of STAIR_HOLES) rects = cutRects(rects, h);
  for (const q of rects) {
    if (q[2] - q[0] > 4 && q[3] - q[1] > 4) {
      // 【R578】天台面原用水磨石（实拍读成室内地砖/碎石感的米褐斑块）→ 改浅灰混凝土屋面板（facade_concrete，uv0.25 → 256u 板块）
      addBox(q[0], q[1], zR - 8, q[2], q[3], zR, { top: MAT.wall, side: MAT.wall, bottom: MAT.ceil, uv: 0.25 });
    }
  }

  // ── 维保楼梯 3 跑（仅占外环带，平面足迹两两不相交；每跑 baseZ=低端−8，避免上层坡道体横在可行走面上方）──
  // 外环带边界：北 y488..784、东 x488..784；F8 环廊 |x|≤488 / |y|≤488 不被楼梯占用。
  // P0 起跑(东北角落) → R1 北半幅1 西升 → P1 西平台 → R2 北半幅2 东升 → P2 东平台 → R3 东带南升 → P3 顶平台(东南角落)
  const Z0 = zStart;                       // 1152，F8 楼面
  const Z1 = 1508, Z2 = 1864, Z3 = zR;    // 每跑升 356、水平 770（≈24.8°，≤已走通 F1→F2 25.6°）
  // 四个平台（顶面齐各层标高，厚 16）；P2 与 P0 同足迹，层间净空 712u ≥200u
  addBox(520, 500, Z0 - 16, 784, 784, Z0, stairMats);   // P0 起跑（东北外角落）
  addBox(-784, 500, Z1 - 16, -250, 784, Z1, stairMats); // P1 西平台
  addBox(520, 500, Z2 - 16, 784, 784, Z2, stairMats);   // P2 东平台（叠 P0 上方）
  addBox(520, -784, Z3 - 16, 784, -270, Z3, stairMats);  // P3 顶平台（东南外角落，顶面 == 天台板 2220）

  // 楔刷坡道：rampX 沿 x 升降；rampY 沿 y 升降；baseZ 取本跑低端标高−8（与核心梯同口径）
  function rampX(xL, zL, xR, zR, y0, y1, baseZ) {
    doc.wedge([
      { x: wx(xL), y: wy(y0), z: wz(zL) },
      { x: wx(xR), y: wy(y0), z: wz(zR) },
      { x: wx(xR), y: wy(y1), z: wz(zR) },
      { x: wx(xL), y: wy(y1), z: wz(zL) },
    ], wz(baseZ), stairMats);
  }
  function rampY(x0, x1, yL, zL, yH, zH, baseZ) {
    doc.wedge([
      { x: wx(x0), y: wy(yL), z: wz(zL) },
      { x: wx(x1), y: wy(yL), z: wz(zL) },
      { x: wx(x1), y: wy(yH), z: wz(zH) },
      { x: wx(x0), y: wy(yH), z: wz(zH) },
    ], wz(baseZ), stairMats);
  }
  rampX(520, Z0, -250, Z1, 500, 640, Z0 - 8);   // R1 东低→西高，北半幅1（y500..640）
  rampX(-250, Z1, 520, Z2, 648, 784, Z1 - 8);   // R2 西低→东高，北半幅2（y648..784）
  rampY(640, 784, 500, Z2, -270, Z3, Z2 - 8);  // R3 北低→南高，东外环带（x640..784）

  // 围护薄墙：仅贴塔体外缘与西端；朝 F8 环廊的内角落起跑口敞开（≥56 宽通道）
  // 【R571f】北/东外缘原为整面实心外墙（z 1152–2220），从东侧远景看会把 R571 上部玻璃幕墙
  //   完全遮成一块米灰“广告牌”。改成与幕墙同材质的透明玻璃围护（世界刷保留密封/防坠），
  //   让维保楼梯透过玻璃可见，四面立面统一为玻璃幕墙。P1 西端仍保留实墙。
  const guardGlassMats = { top: "TOOLS/TOOLSNODRAW", side: MAT.curtain, bottom: "TOOLS/TOOLSNODRAW", uv: GLASS_UP.uv };
  addBox(-784, 776, Z0, 784, 784, Z3, guardGlassMats);  // 北外缘（玻璃围护）
  addBox(776, -784, Z0, 784, 784, Z3, guardGlassMats);  // 东外缘（玻璃围护）
  addBox(-784, 500, Z0, -768, 784, Z1, wallMats); // P1 西端

  // 五处矮围护（只为空间分区，顶面/侧面仍墙材；不再在分区中心塞随机大模型）
  const zones = [
    { x: 0, y: -480 },     // 观景平台（roof_view 机位就在此处，禁止摆高模型）
    { x: 0, y: 220 },      // 电梯机房
    { x: -480, y: 360 },   // 水箱间
    { x: 480, y: 360 },    // 冷却塔平台
    { x: 650, y: -520 },   // 楼梯顶间（P3 平台）
  ];
  zones.forEach((z) => {
    addDetail(z.x - 160, z.y - 120, zR, z.x + 160, z.y - 100, zR + 72, wallMats);
  });
  // 【R577 RNG 保序】旧版 5 个分区各随机朝向 1 次 → 保留 5 次 rng，确保后续城市随机流不变。
  for (let i = 0; i < 5; i++) rng();

  // 【R578】天台精装（R576 b4 roof_view 被原「观景平台」中心的 watertower_001a 斜撑 X 架挡死，
  //   R577 因 RNG 保序未动分区模型）：撤走中心水塔，改为真实屋顶设备群岛 + 观景座席：
  //   ① 水箱 3 只（tank_medium02 253u 高）、烟道簇 3 组、屋顶机组 4 台、柴油泵 1、落地空调 2、大风管 2、卫星天线 2；
  //   ② 观景平台（0,-480 四周 ±220 留空）：东西两侧各 2 张长椅 + 四角大绿植 4 盆，正对塔冠与城市天际线；
  //   ③ 全部 prop_static，不新增 brush（仍为原 5 道矮墙 + 天台板），不消耗 rng。
  const rp = (model, x, y, dz = 0, yaw = 0) => addProp(model, x, y, zR + dz, yaw);
  // 水箱 3 只（避开东侧 x≥520,y∈[-270,500] 的楼梯洞口与四台机位）
  for (const [x, y] of [[440, -620], [460, 400], [-660, -120]]) rp("models/props_mill/tank_medium02.mdl", x, y, 0, 0);
  // 烟道簇 3 组（模型 z 原点居中，zmin=-72 → dz=73 落地）
  for (const [x, y, yw] of [[360, -300, 90], [-600, -620, 0], [-100, 670, 90]]) rp("models/props_rooftop/chimneypipe_cluster02a.mdl", x, y, 73, yw);
  // 屋顶机组/风管/发电机/落地空调（贴边布置，中心通道与机位净空 ≥150u）
  rp("models/props_rooftop/hotel_rooftop_equip001.mdl", -250, 660, 0, 90);
  rp("models/props_rooftop/hotel_rooftop_equip001.mdl", 250, 660, 0, 0);
  rp("models/props_rooftop/hotel_rooftop_equip001.mdl", 480, 560, 0, 90);
  rp("models/props_rooftop/hotel_rooftop_equip001.mdl", -400, -660, 0, 90);
  rp("models/props_rooftop/vent_large1.mdl", 0, 680, 0, 0);
  rp("models/props_rooftop/vent_large1.mdl", 430, 660, 0, 90);
  rp("models/props_equipment/diesel_pump.mdl", -680, -420, 0, 0);
  rp("models/props_rooftop/acunit01.mdl", 300, -80, 64, 90);
  rp("models/props_rooftop/acunit01.mdl", -300, -80, 64, 90);
  rp("models/props_rooftop/satellitedish_large01.mdl", -400, 650, 0, 135);
  rp("models/props_rooftop/satellitedish_large01.mdl", 590, 600, 0, 225);
  rp("models/props_rooftop/hotel_rooftop_equip002.mdl", 520, -650, 0, 0);
  rp("models/props_rooftop/hotel_rooftop_equip003.mdl", -700, 420, 0, 0);
  rp("models/props_rooftop/hotel_rooftop_equip003.mdl", -700, 680, 0, 0);
  // 观景平台座席（东西各 2 长椅 + 四角大绿植；中央 x∈[-180,180] 机位区完全留空）
  for (const [x, y, yw] of [[-270, -540, 0], [-270, -420, 0], [270, -540, 180], [270, -420, 180]]) rp("models/props_mall/mall_bench.mdl", x, y, 0, yw);
  for (const [x, y] of [[-220, -700], [-220, -260], [220, -700], [220, -260]]) rp("models/props_foliage/mall_big_plant01.mdl", x, y, 0, 0);
  // 观景平台暖光（夜间/黄昏从座席区照出层次）
  addEntity("light", { origin: `${wx(0)} ${wy(-480)} ${wz(zR + 88)}`, _light: "255 218 168 190", _distance: "560", _lightHDR: "-1 -1 -1 1" });
  // 天台灯（沿用）
  addEntity("light", { origin: `${wx(0)} ${wy(0)} ${wz(zR + 120)}`, _light: "220 235 255 260", _distance: "1100", _lightHDR: "-1 -1 -1 1" });
}

// ────────────────────────────────────────────────────────────────────
// 【R571】真立面生成器：真实窗带 + 四面落地玻璃 + 上部玻璃幕墙 + 巨型竖肋/竹节腰线/
//   转角巨柱/塔冠/入口雨棚 + 玻璃廊桥。设计依据见 reports/r571_city_center_design.md。
//   全部为 func_detail（不增世界 leaf/portal）；窗洞处外墙不再保留实心墙，室内房间直接对街道可见。
// ────────────────────────────────────────────────────────────────────
function buildRealFacade(doc, ctx) {
  const { cx, cy, gz, H, W, doorGap, doorH, r, rng, addBox, addDetail, addEntity,
    MAT, facadeMats, slabMats, FLOORS } = ctx;
  // 【R571 RNG 保序】旧 buildFacadeWindows 逐格抽样亮窗时消耗了固定数量 rng()，
  //   新立面不再烘亮窗，但必须原样消耗同一串随机数，保证后续 layout/合成楼/周边生成完全不变。
  //   规则复刻自旧函数 L1441–1481：4 面 × 15 行 × 16 开间；南 F1-a 与门洞交叠盲板格不耗随机数；
  //   其余格先 rng() 一次，抽中亮窗（<LIT_PROB=0.14）再 rng() 一次选暖/冷。
  {
    const bay0 = -(16 * 96) / 2 + 96 / 2;          // -720
    const modp = (a, n) => ((a % n) + n) % n;
    const deltaX = modp(24 - cx - bay0, 48);       // 与旧公式一致（48u 周期差）
    const blank = [];
    for (let j = 0; j < 6; j++) {
      const uc = 24 + 96 * j;                       // bakeCMod=24
      for (let k = -8; k <= 8; k++) {
        if ((uc - 24 + 576 * k) < cx + 29 && (uc + 24 + 576 * k) > cx - 29) { blank.push(j); break; }
      }
    }
    for (const isSouth of [true, false, false, false]) {   // S,N,W,E（W/E 的 delta 不影响耗数）
      for (let row = 0; row < 15; row++) {
        for (let b = 0; b < 16; b++) {
          const c = bay0 + deltaX + 96 * b;
          if (isSouth && row === 0) {
            const j = modp(Math.round((cx + c - 24) / 96), 6);
            if (blank.includes(j)) continue;
          }
          const roll = rng();
          if (roll < 0.14) rng();                   // pickLit 再消耗 1 次
        }
      }
    }
  }
  const NODRAW = "TOOLS/TOOLSNODRAW";
  const GU = GLASS_UP, B = GU.bridge;
  const wxo = (x) => r(cx + x), wyo = (y) => r(cy + y), wzo = (z) => r(gz + z);

  // 材质盒：玻璃统一 coord2map/curtain_glass（RGBA8888 真透明，uv=0.5625 → 576u 一铺）
  const gMats = { top: MAT.curtain, side: MAT.curtain, bottom: MAT.curtain, uv: GU.uv };
  const gMatsHi = { top: MAT.curtain, side: MAT.curtain, bottom: MAT.curtain, uv: GU.uv, lightmap: 16 };
  const bridgeGlassMats = { top: MAT.curtain, side: MAT.curtain, bottom: MAT.curtain, uv: GU.uv, lightmap: 16 };
  // 竖肋/腰线/塔冠/雨棚：深灰砂纹铝 frame_alu，uv 0.05 → 1024 贴图铺 51u≈1.3m，近景拉丝可辨
  const aluMats = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: NODRAW, uv: 0.05 };
  const aluTopMats = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: MAT.frameAlu, uv: 0.05 };
  // 塔身上部内衬墙：同款深灰铝，uv 0.04，退玻璃 56u 形成真实窗进深
  const linerMats = { top: MAT.frameAlu, side: MAT.frameAlu, bottom: MAT.frameAlu, uv: 0.04 };
  // 【R571g】幕墙层间深灰钢板窗槛墙 + 转角巨柱金属包板：消除混凝土骨架感，形成现代玻璃塔楼横向分格
  const cladMats = { top: MAT.towerClad, side: MAT.towerClad, bottom: NODRAW, uv: 0.075 };

  let detailBrushes = 0, glassPanels = 0, frameBrushes = 0;
  const gD = (x0, y0, z0, x1, y1, z1, mats = gMats) => {
    addDetail(x0, y0, z0, x1, y1, z1, mats); detailBrushes++; glassPanels++;
  };
  const aD = (x0, y0, z0, x1, y1, z1, mats = aluMats) => {
    addDetail(x0, y0, z0, x1, y1, z1, mats); detailBrushes++;
    if (mats === aluMats || mats === aluTopMats) frameBrushes++;
  };
  // 世界层外墙段（密封房间/承重实墙）：只用 facadeMats（素混凝土板，无烘焙窗格）
  const wS = (x0, x1, z0, z1) => addBox(x0, -H, z0, x1, -H + W, z1, facadeMats);
  const wN = (x0, x1, z0, z1) => addBox(x0, H - W, z0, x1, H, z1, facadeMats);
  const wW = (y0, y1, z0, z1) => addBox(-H, y0, z0, -H + W, y1, z1, facadeMats);
  const wE = (y0, y1, z0, z1) => addBox(H - W, y0, z0, H, y1, z1, facadeMats);
  // 玻璃墙段（detail；S/N 通长含角、W/E 夹在角之间，避免透明面重叠）
  const glS = (x0, x1, z0, z1, m = gMats) => gD(x0, -H, z0, x1, -H + W, z1, m);
  const glN = (x0, x1, z0, z1, m = gMats) => gD(x0, H - W, z0, x1, H, z1, m);
  const glW = (y0, y1, z0, z1, m = gMats) => gD(-H, y0, z0, -H + W, y1, z1, m);
  const glE = (y0, y1, z0, z1, m = gMats) => gD(H - W, y0, z0, H, y1, z1, m);

  // ── ① F1 大堂通高橱窗（0–288）：0–24 勒脚 / 24–240 透明玻璃 / 240–288 过梁 ──
  wN(-H, H, 0, 24); glN(-H, H, 24, 240); wN(-H, H, 240, 288);
  wW(-H + W, H - W, 0, 24); glW(-H + W, H - W, 24, 240); wW(-H + W, H - W, 240, 288);
  wE(-H + W, H - W, 0, 24); glE(-H + W, H - W, 24, 240); wE(-H + W, H - W, 240, 288);
  // 南立面绕开主入口门洞 x∈[-28,28] z∈[0,144]；门顶 144–240 为玻璃亮窗（R572b 门洞抬高至 3.66m 大厅入口）
  wS(-H, -doorGap, 0, 24); wS(doorGap, H, 0, 24);
  glS(-H, -doorGap, 24, 240); glS(doorGap, H, 24, 240);
  glS(-doorGap, doorGap, doorH, 240);
  // 【R574】宽幅门厅深灰金属门套（学习批：CBD 主街门厅宽 5~10m、深色门套 + 玻璃亮窗）：
  //   门洞净宽 224u（约 5.7m）× 净高 144u（3.66m），不侵入通行净空，仅包门洞两侧与门楣。
  for (const sx of [-1, 1]) {
    const fx = sx * doorGap;
    aD(Math.min(fx, fx + sx * 28), -H - 6, 0, Math.max(fx, fx + sx * 28), -H + W, doorH + 28, aluMats);
  }
  aD(-doorGap - 28, -H - 6, doorH, doorGap + 28, -H + W, doorH + 28, aluMats);
  wS(-H, H, 240, 288);

  // ── ② F2–F6 标准层真实全高窗带（整层高玻璃，楼层水平线由楼板边+竹节腰线给出，节省笔刷）
  //    F3 北墙保留玻璃廊桥门洞（x[ix0,ix1] z[z0,z1]=432–560），北侧整层实墙带洞、不做窗带。
  for (const fl of FLOORS) {
    if (!["F2", "F3", "F4", "F5", "F6"].includes(fl.id)) continue;
    const { z0, z1 } = fl;
    if (fl.id === "F3") {
      wN(-H, B.ix0, z0, z1);
      wN(B.ix1, H, z0, z1);
      wN(B.ix0, B.ix1, B.z1, z1);
    } else {
      glN(-H, H, z0, z1);
    }
    glS(-H, H, z0, z1);
    glW(-H + W, H - W, z0, z1);
    glE(-H + W, H - W, z0, z1);
  }

  // ── ③ F7 空中大堂四面落地玻璃（1008–1144）+ F8 观景前厅四面落地玻璃（1152–1296）──
  glS(-H, H, GU.f7Z0, GU.f7Z1); glN(-H, H, GU.f7Z0, GU.f7Z1);
  glW(-H + W, H - W, GU.f7Z0, GU.f7Z1); glE(-H + W, H - W, GU.f7Z0, GU.f7Z1);
  glS(-H, H, GU.f8Z0, GU.f8Z1); glN(-H, H, GU.f8Z0, GU.f8Z1);
  glW(-H + W, H - W, GU.f8Z0, GU.f8Z1); glE(-H + W, H - W, GU.f8Z0, GU.f8Z1);

  // ── ④ 9F–塔冠底（1296–2220）真玻璃幕墙：外皮整片透明玻璃 + 7 道内部楼板 + 内退 56u 深灰内衬 ──
  const UZ0 = TOWER.sealedZ, UZ1 = TOWER.roofZ;
  glS(-H, H, UZ0, UZ1, gMatsHi); glN(-H, H, UZ0, UZ1, gMatsHi);
  glW(-H + W, H - W, UZ0, UZ1, gMatsHi); glE(-H + W, H - W, UZ0, UZ1, gMatsHi);
  const upperLevels = [1296, 1584, 1872, 2160];   // 4 道楼板（每 2 层 1 道，节省笔刷，仍形成真实进深）
  // 【R571h】维保楼梯净空修复：原 4 道装饰楼板整片满铺 + 北/东内衬整面，会横切 R1/R2/R3 坡道与 P1/P2 平台，
  //   导致 F8→天台维保楼梯在几何上被堵死、引擎 NAV 最高只到 F8（天台零 area，X3 FAIL）。
  //   现按各层坡道/平台实际穿越区在楼板切洞（留 10–20u 安全边），并去掉与楼梯冲突的北/东内衬，保留南/西内衬。
  const slabVoids = {
    1296: [[-260, 496, 400, 648]],                                  // R1 穿过 1296 板（x≈386 以东净空不足 72u）
    1584: [[-790, 496, -240, 790], [-240, 640, -70, 790]],          // P1 平台 + R2 起步穿 1584 板
    1872: [[350, 640, 514, 790], [514, 500, 790, 790], [630, -280, 790, 500]], // R2 顶段 + P2 平台 + R3 全段
    2160: [[630, -280, 790, 45]],                                   // R3 穿过 2160 板（y≈-140..45 净空不足）
  };
  for (const lv of upperLevels) {
    let rects = [[-H + W, -H + W, H - W, H - W]];
    for (const v of (slabVoids[lv] || [])) rects = cutRects(rects, v);
    for (const [x0, y0, x1, y1] of rects) {
      if (x1 - x0 > 4 && y1 - y0 > 4) aD(x0, y0, lv - 10, x1, y1, lv, cladMats); // 深灰钢板楼板，避免亮色天花像未完工骨架
    }
  }
  const L = H - W - 56;   // 728：内衬外皮；玻璃内表面 784 → 56u 窗进深
  sLiner(-L, -L, UZ0, L, -L + 16, UZ1);           // 南内衬（保留）
  sLiner(-L, -L + 16, UZ0, -L + 16, L - 16, UZ1); // 西内衬（保留）
  // 北/东内衬取消：R1/R2/P1/P0/P2 占北环带 y500–784，R3/P0/P2/P3 占东环带 x640–784，
  //   原北/东内衬会纵向切断维保楼梯；去掉后从北/东玻璃可直视楼梯与钢构，且由 guardGlass 世界刷密封。
  function sLiner(x0, y0, z0, x1, y1, z1) { aD(x0, y0, z0, x1, y1, z1, linerMats); }
  // 上部室内暖灯（玻璃与内衬之间 56u 腔体内，透过玻璃看到楼层进深与暖光）
  const upLights = [
    [-760, 320, 1368], [760, -320, 1512], [320, 760, 1656], [-320, -760, 1800], [760, 340, 1944], [-760, -340, 2088],
  ];
  // 【R601】6 盏同色同距腔灯改 4 暖 + 2 冷交错（索引 1/4 冷白）：
  //   原来 6 层清一色 255/218/170 暖光、等距排布像复制粘贴；错温后透过幕墙读成不同办公层灯光。
  upLights.forEach(([lx, ly, lz], i) => {
    const cool = (i === 1 || i === 4);
    addEntity("light", {
      origin: `${wxo(lx)} ${wyo(ly)} ${wzo(lz)}`,
      _light: cool ? "215 230 255 110" : "255 218 170 130", _distance: "460", _lightHDR: "-1 -1 -1 1",
    });
  });

  // ── ④b【R571g/R586】幕墙层间钢板窗槛墙（z 对齐楼板线，高 36u、外凸 6u）──
  //   R586：由 18u（±9）加厚到 36u（±15→±18），只改 z 高度不增刷；楼层横向分格更接近真实写字楼窗槛墙。
  //   覆盖 F2–F8 层线 432/576/720/864/1152 与上部 1584/1872/2160；北面 432 处避开 F3 廊桥门洞。
  for (const z of [432, 576, 720, 864, 1152, 1584, 1872, 2160]) {
    if (z === 432) {
      aD(-H - 6, H - 4, z - 18, B.ix0 - 16, H + 6, z + 18, cladMats);
      aD(B.ix1 + 16, H - 4, z - 18, H + 6, H + 6, z + 18, cladMats);
    } else {
      aD(-H - 6, H - 4, z - 18, H + 6, H + 6, z + 18, cladMats);   // 北
    }
    aD(-H - 6, -H - 6, z - 18, H + 6, -H + 4, z + 18, cladMats);   // 南
    aD(-H - 6, -H + 4, z - 18, -H + 4, H - 4, z + 18, cladMats);   // 西
    aD(H - 4, -H + 4, z - 18, H + 6, H - 4, z + 18, cladMats);     // 东
  }
  // ── ⑤ 每面 4 根竖向巨型铝肋（【R571g】改深石墨包板，与层间带统一深色金属网格）──
  for (const p of GU.finPositions) {
    const fw = GU.finW / 2, fo = GU.finOut;
    aD(p - fw, -H - fo, 288, p + fw, -H + 8, UZ1, cladMats);     // 南
    aD(p - fw, H - 8, 288, p + fw, H + fo, UZ1, cladMats);       // 北
    aD(-H - fo, p - fw, 288, -H + 8, p + fw, UZ1, cladMats);     // 西
    aD(H - 8, p - fw, 288, H + fo, p + fw, UZ1, cladMats);       // 东
  }
  // ── ⑤b【R586】每面 5 根细竖梃（框料铝，8u 宽、外凸 12u）：把 336u 巨肋间距打散成 168u 模数 ──
  //   4 面 × 5 = 20 个 detail 刷；不改真透明玻璃/橱窗/廊桥；与巨肋形成“粗主肋 + 细次梃”双层立面节奏。
  for (const p of GU.mullionPositions) {
    const mw = GU.mullionW / 2, mo = GU.mullionOut;
    aD(p - mw, -H - mo, 288, p + mw, -H + 4, UZ1, aluMats);     // 南
    aD(p - mw, H - 4, 288, p + mw, H + mo, UZ1, aluMats);       // 北
    aD(-H - mo, p - mw, 288, -H + 4, p + mw, UZ1, aluMats);     // 西
    aD(H - 4, p - mw, 288, H + mo, p + mw, UZ1, aluMats);       // 东
  }

  // ── ⑥ 腰线 4 道（【R571g】同改深石墨包板；288/1008/1296/2016，高 20u、凸出 24u）──
  for (const z of [288, 1008, 1296, 2016]) {
    aD(-H - 16, -H - 24, z - 10, H + 16, -H + 4, z + 10, cladMats);   // 南
    aD(-H - 16, H - 4, z - 10, H + 16, H + 24, z + 10, cladMats);     // 北
    aD(-H - 24, -H + 4, z - 10, -H + 4, H - 4, z + 10, cladMats);     // 西
    aD(H - 4, -H + 4, z - 10, H + 24, H - 4, z + 10, cladMats);       // 东
  }

  // ── ⑦ 转角巨柱（4 根 112×112，0–2220，外凸 52u）+ 三段退台塔冠 + 中心收分尖塔至 3300u ──
  const CC = H - 4, CP = 112, hp = CP / 2;   // 中心 ±796，柱身 740–852
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const x0 = sx * CC - hp, x1 = sx * CC + hp, y0 = sy * CC - hp, y1 = sy * CC + hp;
      aD(x0, y0, 0, x1, y1, 2640, cladMats);          // 转角巨柱直通塔冠第 1 段（112²，0–2640）
      aD(sx * CC - 36, sy * CC - 36, 2640, sx * CC + 36, sy * CC + 36, 2920, aluMats);   // 第 2 段 72²
      aD(sx * CC - 18, sy * CC - 18, 2920, sx * CC + 18, sy * CC + 18, 3140, aluMats);   // 第 3 段 36²
    }
  }
  // 一道主连接环梁（2460）
  for (const z of [2460]) {
    aD(-748, -736, z - 14, 748, -712, z + 14, aluMats);
    aD(-748, 712, z - 14, 748, 736, z + 14, aluMats);
    aD(-736, -712, z - 14, -712, 712, z + 14, aluMats);
    aD(712, -712, z - 14, 736, 712, z + 14, aluMats);
  }
  // 顶部十字承托梁（z 2460）+ 中央收分尖塔（2460 → 3300，分 4 段收分）
  aD(-740, -16, 2446, 740, 16, 2474, aluMats);
  aD(-16, -740, 2446, 16, 740, 2474, aluMats);
  aD(-36, -36, 2460, 36, 36, 2700, aluMats);
  aD(-24, -24, 2700, 24, 24, 2920, aluMats);
  aD(-14, -14, 2920, 14, 14, 3100, aluMats);
  aD(-7, -7, 3100, 7, 7, GU.crownTop, aluTopMats);
  // 塔冠洗墙灯 2 盏（冷白，照亮角塔与尖顶轮廓）
  for (const [lx, ly] of [[-620, -620], [620, 620]]) {
    addEntity("light", {
      origin: `${wxo(lx)} ${wyo(ly)} ${wzo(2330)}`,
      _light: "206 228 255 220", _distance: "900", _lightHDR: "-1 -1 -1 1",
    });
  }
  // 【R601】塔冠收口：>60m 超高层按航空障碍灯规则在角塔顶加 2 盏红灯 + 红色柔光晕，
  //   尖顶下再加 1 盏暖白泛光，与原有冷白洗墙形成“暖芯 + 冷轮廓 + 红色航空障碍点”三层塔冠。
  //   全部 0 刷实体，不改几何/随机流。
  for (const [lx, ly] of [[-620, -620], [620, 620]]) {
    addEntity("light", {
      origin: `${wxo(lx)} ${wyo(ly)} ${wzo(3155)}`,
      _light: "255 46 36 110", _distance: "300", _lightHDR: "-1 -1 -1 1",
    });
    addEntity("env_sprite", {
      origin: `${wxo(lx)} ${wyo(ly)} ${wzo(3158)}`,
      model: "sprites/light_glow03.vmt",
      // 【R691 修复 v2】航空障碍灯柔光晕同属 R601 遗留：rm=9(WorldGlow) 不可见且缺 alpha；
      //   实测 VBSP 把 key 按字母序重排后 renderamt 在 rendercolor 前，3 分量 rendercolor 会把 alpha 清 0，
      //   故此处 rendercolor 直接写 4 分量 "255 60 40 255"，并配 Additive(5)+renderamt=255 双保险。
      rendermode: "5", rendercolor: "255 60 40 255", renderamt: "255",
      scale: "2.5", spawnflags: "1", GlowProxySize: "10",
    });
  }
  addEntity("light", {
    origin: `${wxo(0)} ${wyo(0)} ${wzo(3160)}`,
    _light: "255 226 190 120", _distance: "600", _lightHDR: "-1 -1 -1 1",
  });

  // ── ⑧ 南入口雨棚（x±260，y -H-280..-H，z 200–216（约 5.1m 高，R572b 抬高避免压抑））+ 玻璃顶 + 2 根钢柱 + 2 盏暖筒灯 ──
  const CY0 = -H - 280, CY1 = -H;
  aD(-260, CY0, 200, 260, CY1, 216, aluMats);
  aD(-260, CY0 - 8, 196, 260, CY0 + 4, 224, aluMats);            // 外沿封边梁
  gD(-240, CY0 + 12, 216, 240, CY1 - 8, 222, gMats);           // 玻璃雨棚顶
  for (const xc of [-220, 220]) {
    aD(xc - 12, CY0 + 18, 0, xc + 12, CY0 + 42, 200, aluMats); // 2 根钢柱（24×24）
    addEntity("light", {
      origin: `${wxo(xc * 0.5)} ${wyo(CY0 + 120)} ${wzo(188)}`,
      _light: "255 216 164 170", _distance: "250", _lightHDR: "-1 -1 -1 1",
    });
  }

  // ── ⑨ F3 玻璃廊桥（沿用 R570 几何，玻璃改为 RGBA8888 真透明）：北墙门洞铝压顶 + 桥面板 + 三面/顶玻璃 + 门式刚架 + 桥灯 ──
  aD(B.ix0 - 12, H, B.z1, B.ix1 + 12, H + 12, B.z1 + 16, aluMats);
  addBox(B.x0, B.y0, B.zSlab0, B.x1, B.y1, B.z0,
    { top: MAT.floor, side: MAT.wallAlt, bottom: MAT.wallAlt, uv: 0.092 });
  gD(B.x0, B.y0, B.z0, B.ix0, B.y1, B.z1, bridgeGlassMats);
  gD(B.ix1, B.y0, B.z0, B.x1, B.y1, B.z1, bridgeGlassMats);
  gD(B.x0, B.y0, B.z1, B.x1, B.y1, B.zRoof1, bridgeGlassMats);
  gD(B.ix0, B.yGlass0, B.z0, B.ix1, B.y1, B.z1, bridgeGlassMats);
  for (const py of B.postYs) {
    aD(B.x0 - 4, py - 8, B.z0, B.ix0, py + 8, B.z1, aluMats);
    aD(B.ix1, py - 8, B.z0, B.x1 + 4, py + 8, B.z1, aluMats);
    aD(B.x0 - 4, py - 8, B.z1 - 4, B.x1 + 4, py + 8, B.zRoof1 + 4, aluMats);
  }
  aD(B.x0 - 2, B.y0, B.z0, B.ix0, B.y1, B.z0 + 16, aluMats);
  aD(B.ix1, B.y0, B.z0, B.x1 + 2, B.y1, B.z0 + 16, aluMats);
  aD(B.x0 - 4, B.y0, B.z1 - 8, B.ix0, B.y1, B.zRoof1 + 4, aluMats);
  aD(B.ix1, B.y0, B.z1 - 8, B.x1 + 4, B.y1, B.zRoof1 + 4, aluMats);
  aD(B.x0, B.yGlass0, B.z1 - 12, B.x1, B.y1, B.z1, aluMats);
  aD(B.ix0, B.yGlass0, B.z0, B.ix1, B.y1, B.z0 + 10, aluMats);
  addEntity("light", {
    origin: `${r(cx + (B.ix0 + B.ix1) / 2)} ${r(cy + 892)} ${r(gz + 504)}`,
    _light: "232 244 255 190", _distance: "280", _lightHDR: "-1 -1 -1 1",
  });

  const glassStats = {
    method: "R571-real-fenestration+translucent-glass+skybridge",
    material: MAT.curtain, uv: GU.uv,
    detailBrushes, frameBrushes, glassPanels,
    fins: GU.finPositions.slice(), finCount: GU.finPositions.length * 4,
    mullions: GU.mullionPositions.slice(), mullionCount: GU.mullionPositions.length * 4,
    floorToCeiling: {
      f7: { sides: ["S", "N", "W", "E"], z: [GU.f7Z0, GU.f7Z1], height: GU.f7Z1 - GU.f7Z0 },
      f8: { sides: ["S", "N", "W", "E"], z: [GU.f8Z0, GU.f8Z1], height: GU.f8Z1 - GU.f8Z0 },
      upperCurtain: { z: [UZ0, UZ1], levels: upperLevels.slice() },
    },
    crown: { top: GU.crownTop, cornerPylons: 4, ringBeams: 2, spire: true },
    skybridge: {
      from: "F3-NW-meeting-room", to: "north-synth-building(bldg0)",
      portal: { x: [B.ix0, B.ix1], z: [B.z0, B.z1], width: B.ix1 - B.ix0, height: B.z1 - B.z0 },
      outer: { x: [B.x0, B.x1], y: [B.y0, B.y1], z: [B.z0, B.z1] },
      length: B.y1 - B.y0, innerWidth: B.ix1 - B.ix0, innerHeight: B.z1 - B.z0,
      buildFaceY: B.buildFaceY, postYs: B.postYs.slice(),
    },
  };
  const winStats = {
    method: "R571-real-window-bands(no-bake-facade-texture)",
    brushes: detailBrushes,
    bands: { f1Storefront: 1, f2f6: 5, f7FloorToCeiling: 1, f8FloorToCeiling: 1, upperCurtainWall: 1 },
  };
  return { glassStats, winStats };
}

// ────────────────────────────────────────────────────────────────────
// 【R567 第四批·v2】塔楼外立面「整幅幕墙贴图 + 几何亮窗」两级方案（R571 起已停用，仅保留代码备查）
//
//   背景：v1 曾用 958 把独立窗盒 func_detail 刷逐窗拼立面，gen 能出但 vbsp 编译报
//         "Brush ...: nummapbrushes == MAX_MAP_BRUSHES"（L4D2 上限 8192，b6 已 7769 把，
//          只剩 423 把余量）。改两级：
//   ① 幕墙贴图（远景+中景）：4 面外墙外各贴 3u 厚大盒（共 6 把刷：西/东/北各 1 把，
//      南墙因主入口门洞拆 3 段），贴 tool/make_r567_towerfacade.py 烘的 2048² 整幅贴图
//      （周期 576u = 6 开间 × 4 层 = 24 扇窗；含预制板/板缝/螺栓孔/流挂/窗框玻璃/百叶/
//       破窗/窗洞内阴影/窗台高光）：
//         coord2map/tower_facade_e     南（u=+x）与东（u=+y）立面
//         coord2map/tower_facade_south 南立面（首层主入口两侧 2 格为盲板，避开门洞）
//         coord2map/tower_facade_w     北（u=-x）与西（u=-y）立面（e 的水平镜像）
//      uv = 576/2048 = 0.28125 世界单位/纹素；竖面 v=+z 从 0 起 → vshift 0 即对齐
//      （贴图 Z 坐标 = 世界 z 局部相位 gz mod 144 = 15，baked 时已按此相位烘好）。
//   ② 几何亮窗（近景+夜景窗灯）：在幕墙外表面叠 48×96×3u 小盒（凸出幕墙 2u、嵌入 1u），
//      UnlitGeneric 自发光 coord2map/tower_win_lit（暖）/ tower_win_lit_cool（冷），
//      每格按 rng() < LIT_PROB 抽样（约 14% ≈ 134 把，远小于 423 余量）；
//      亮窗盒网格必须与 baked 贴图窗格逐格对齐 → 相位断言（cMod=24 / fz=15），
//      若换 seed 导致相位不同，须以新 cx/cy/gz 重烘 tower_facade（生成器接受三参数）。
//   相位公式（与 make_r567_towerfacade.py 同一套）：
//     bay0=-720；deltaX=mod(24-cx-bay0,48)=20；deltaY=34→-14；cMod=mod(cx+bay0+deltaX,96)=24；
//     亮窗盒 vshift 对齐 tower_win_* 贴图（512×1024，uv=0.09375，窗顶 = 第 0 行）。
// ────────────────────────────────────────────────────────────────────
const WIN = {
  w: 48, h: 96, bay: 96, bays: 16,
  uv: 48 / 512,        // 0.09375 世界单位/纹素：512×1024 窗贴图正好铺 48u×96u
  out: 2, in: 1,       // 亮窗盒凸出幕墙外表面 2u、嵌入 1u
};
const WIN_PERIOD_U = 48;         // 亮窗贴图 u 周期（世界单位）
const WIN_PERIOD_V = 1024;       // 亮窗贴图 v 周期（纹素）
const LIT_PROB = 0.14;           // 亮窗抽样概率（≈134 把/958 格，设计 H5.3 要求 ≥10%）
const LIT_MATS = [
  { mat: "coord2map/tower_win_lit", w: 0.60 },        // 暖光窗 60%
  { mat: "coord2map/tower_win_lit_cool", w: 0.40 },   // 冷光窗 40%
];
const FACADE_CLAD = {
  periodU: 576, texPx: 2048,
  uv: 576 / 2048,      // 0.28125 世界单位/纹素
  out: 2, in: 1,       // 幕墙大盒凸出原墙面 2u、嵌入 1u（顶/底 NODRAW）
  bakeCMod: 24,        // tower_facade 贴图烘死时的开间相位（+u 立面窗心局部 U mod 96）
  bakeFz: 51,          // 【R567-b11】楼层相位（世界 z mod 144）：b9 塔基抬到 gz=483 后 483 mod 144 = 51；
                       // 旧值 15 是 b8 gz=447 时烘的，导致亮窗盒与烘焙窗格错位 36u；已按 gz=483 重烘 tower_facade 三面
  matE: "coord2map/tower_facade_e",
  matS: "coord2map/tower_facade_south",
  matW: "coord2map/tower_facade_w",
};

function buildFacadeWindows(doc, ctx) {
  const { cx, cy, gz, H, rng, stats } = ctx;
  const r = (v) => Math.round(v);
  const mod = (a, n) => ((a % n) + n) % n;
  const NODRAW = "TOOLS/TOOLSNODRAW";

  // —— 行表：窗底/窗顶局部 z（相对塔基 gz），15 行 = F1 两行 + F2–F8 + 不开放塔身 6 行 ——
  const rows = [];
  rows.push({ zb: 24, zt: 120, tag: "F1-a" });
  rows.push({ zb: 144, zt: 240, tag: "F1-b" });
  for (let fi = 1; fi < FLOORS.length; fi++) {
    const z0 = FLOORS[fi].z0;
    rows.push({ zb: z0 + 24, zt: z0 + 120, tag: FLOORS[fi].id });
  }
  for (let k = 0; k < 6; k++) {
    const z0 = TOWER.sealedZ + 144 * k;   // 1296 + k*144：最后一行窗顶 2136，留 84u 冠带
    rows.push({ zb: z0 + 24, zt: z0 + 120, tag: "T" + (k + 1) });
  }

  // —— 立面相位（与贴图烘焙同一套公式）——
  const bay0 = -(WIN.bays * WIN.bay) / 2 + WIN.bay / 2;    // -720：最左开间中心
  const deltaX = mod(24 - cx - bay0, WIN_PERIOD_U);        // 南/北面（u 沿 ±x）
  let deltaY = mod(24 - cy - bay0, WIN_PERIOD_U);          // 东/西面（u 沿 ±y）
  if (deltaY > 24) deltaY -= 48;                           // 取 -24..24 使两端角垛均衡
  const cMod = mod(cx + bay0 + deltaX, 96);
  const fz = mod(gz, 144);
  const phasesOk = (cMod === FACADE_CLAD.bakeCMod && fz === FACADE_CLAD.bakeFz);
  if (!phasesOk && stats) {
    (stats.warnings || (stats.warnings = [])).push(
      `facade phases mismatch: cMod=${cMod} fz=${fz} (baked ${FACADE_CLAD.bakeCMod}/${FACADE_CLAD.bakeFz}) → 需按新相位重烘 tower_facade`);
  }
  // 亮窗盒逐行 vshift：把窗顶世界 z 的 texel v 对齐到 1024 整数倍（窗贴图第 0 行 = 窗顶）
  const vshiftOf = (zt) => mod(-Math.round((gz + zt) / WIN.uv), WIN_PERIOD_V);

  // ── ① 幕墙大盒（func_detail）：世界坐标 x/y/z ──
  // 【R570】落地玻璃带（F8 四面 1152–1296、F7 西翼 1008–1144）与 F3 北墙廊桥门洞处不再铺烘焙幕墙贴图，
  //   按 z 带拆段绕开；各段仍用世界坐标 uv，纹理相位与整幅一致（不重烘 tower_facade）。
  const GU = GLASS_UP, SB = GU.bridge;
  const cladMat = (mat) => ({ top: NODRAW, side: mat, bottom: NODRAW, uv: FACADE_CLAD.uv });
  const zA = gz;                    // 基座顶 = 塔基 0
  const zB = gz + TOWER.roofZ;      // 2220：贴到塔冠底
  const O = FACADE_CLAD.out, I = FACADE_CLAD.in;
  const ZF7a = gz + GU.f7WestZ0, ZF7b = gz + GU.f7WestZ1, ZF8a = gz + GU.f8Z0, ZF8b = gz + GU.f8Z1;
  const ZB0 = gz + SB.z0, ZB1 = gz + SB.z1, BX0 = cx + SB.ix0, BX1 = cx + SB.ix1;
  let cladCount = 0;
  doc.beginDetail();
  // 西（x∈[-H-2,-H+1]；u=-y → 镜像版）：让开 F7 西翼 + F8 西侧连续玻璃带（1008–1296）
  doc.box(r(cx - H - O), r(cy - H), r(zA), r(cx - H + I), r(cy + H), r(ZF7a), cladMat(FACADE_CLAD.matW)); cladCount++;
  doc.box(r(cx - H - O), r(cy - H), r(ZF8b), r(cx - H + I), r(cy + H), r(zB), cladMat(FACADE_CLAD.matW)); cladCount++;
  // 东（x∈[H-1,H+2]；u=+y → e 版）：让开 F8 东侧玻璃带（1152–1296）
  doc.box(r(cx + H - I), r(cy - H), r(zA), r(cx + H + O), r(cy + H), r(ZF8a), cladMat(FACADE_CLAD.matE)); cladCount++;
  doc.box(r(cx + H - I), r(cy - H), r(ZF8b), r(cx + H + O), r(cy + H), r(zB), cladMat(FACADE_CLAD.matE)); cladCount++;
  // 北（y∈[H-1,H+2]；u=-x → 镜像版）：让开 F3 廊桥门洞（ix0–ix1 × z0–z1）与 F8 北侧玻璃带
  doc.box(r(cx - H), r(cy + H - I), r(zA), r(cx + H), r(cy + H + O), r(ZB0), cladMat(FACADE_CLAD.matW)); cladCount++;
  doc.box(r(cx - H), r(cy + H - I), r(ZB0), r(BX0), r(cy + H + O), r(ZB1), cladMat(FACADE_CLAD.matW)); cladCount++;
  doc.box(r(BX1), r(cy + H - I), r(ZB0), r(cx + H), r(cy + H + O), r(ZB1), cladMat(FACADE_CLAD.matW)); cladCount++;
  doc.box(r(cx - H), r(cy + H - I), r(ZB1), r(cx + H), r(cy + H + O), r(ZF8a), cladMat(FACADE_CLAD.matW)); cladCount++;
  doc.box(r(cx - H), r(cy + H - I), r(ZF8b), r(cx + H), r(cy + H + O), r(zB), cladMat(FACADE_CLAD.matW)); cladCount++;
  // 南（y∈[-H-2,-H+1]；u=+x → south 版；主入口门洞 x∈[-28,28] z∈[0,72]；F8 玻璃带 1152–1296 上方整跨一条）
  const dzTop = gz + 72;            // 门楣底世界 z
  doc.box(r(cx - H), r(cy - H - O), r(zA), r(cx - 29), r(cy - H + I), r(ZF8a), cladMat(FACADE_CLAD.matS)); cladCount++;
  doc.box(r(cx + 29), r(cy - H - O), r(zA), r(cx + H), r(cy - H + I), r(ZF8a), cladMat(FACADE_CLAD.matS)); cladCount++;
  doc.box(r(cx - 29), r(cy - H - O), r(dzTop), r(cx + 29), r(cy - H + I), r(ZF8a), cladMat(FACADE_CLAD.matS)); cladCount++;
  doc.box(r(cx - H), r(cy - H - O), r(ZF8b), r(cx + H), r(cy - H + I), r(zB), cladMat(FACADE_CLAD.matS)); cladCount++;

  // ── ② 几何亮窗（UnlitGeneric 自发光小盒，func_detail 同组）──
  const pickLit = () => {
    const v = rng();
    let acc = 0;
    for (const m of LIT_MATS) { acc += m.w; if (v < acc) return m.mat; }
    return LIT_MATS[LIT_MATS.length - 1].mat;
  };
  const walls = [
    { name: "S", axis: "x", delta: deltaX, face: -H, dir: -1 },
    { name: "N", axis: "x", delta: deltaX, face: H, dir: 1 },
    { name: "W", axis: "y", delta: deltaY, face: -H, dir: -1 },
    { name: "E", axis: "y", delta: deltaY, face: H, dir: 1 },
  ];
  // 南立面盲板开间（与 make_r567_towerfacade.py 同步）：baked south 贴图把「与主入口门洞
  //   世界 x∈[cx-29,cx+29] 有交叠」的南墙 F1-a 开间置为空白混凝土；贴图沿整面墙每 576u 重复，
  //   所以整面南墙首层共有 3 格盲板（每周期 1 格），这些格同样不能叠亮窗盒。
  const blankBays = [];
  for (let j = 0; j < 6; j++) {
    const uc = FACADE_CLAD.bakeCMod + 96 * j;
    for (let k = -8; k <= 8; k++) {
      if ((uc - 24 + 576 * k) < cx + 29 && (uc + 24 + 576 * k) > cx - 29) { blankBays.push(j); break; }
    }
  }
  const litByMat = {};
  let cells = 0, skippedDoor = 0, skippedGlass = 0, skippedBridge = 0, litTotal = 0;
  for (const wl of walls) {
    for (const row of rows) {
      const vshift = vshiftOf(row.zt);
      for (let b = 0; b < WIN.bays; b++) {
        const c = bay0 + wl.delta + WIN.bay * b;       // 窗中心（局部，沿轴）
        // 南墙 F1 首行：baked 贴图里是盲板的格（与门洞交叠）不叠亮窗盒
        if (wl.name === "S" && row.tag === "F1-a") {
          const j = mod(Math.round((cx + c - FACADE_CLAD.bakeCMod) / 96), 6);
          if (blankBays.includes(j)) { skippedDoor++; continue; }
        }
        // 【R570 RNG 保序】先按原顺序消耗随机数（抽样 + 命中后的 pickLit），再决定是否跳过；
        //   否则跳过 F8/F7-W 行会减少 rng() 次数，令后续 layout 道具朝向与 synth 合成楼位置漂移。
        const roll = rng();
        const chosen = roll < LIT_PROB ? pickLit() : null;
        // 跳过已改真实半透明落地玻璃的整行：F8 四面、F7 西侧
        if (row.tag === "F8" || (wl.name === "W" && row.tag === "F7")) { skippedGlass++; continue; }
        // 跳过 F3 北墙与廊桥门洞相交的亮窗盒（门洞 x∈[ix0,ix1]）
        if (wl.name === "N" && row.tag === "F3" && (c + WIN.w / 2) > SB.ix0 && (c - WIN.w / 2) < SB.ix1) { skippedBridge++; continue; }
        cells++;
        if (!chosen) continue;                          // 未抽中：保留 baked 贴图窗型（暗/百叶/破窗）
        const mat = chosen;
        const lo = c - WIN.w / 2, hi = c + WIN.w / 2;
        // 幕墙外表面在局部 face∓O 处；亮窗盒自此外表面再凸出 WIN.out、并向内嵌入幕墙 WIN.in
        let x0, y0, x1, y1;
        if (wl.axis === "x") {
          const yA = wl.dir < 0 ? wl.face - O - WIN.out : wl.face + O - WIN.in;
          const yB = wl.dir < 0 ? wl.face - O + WIN.in : wl.face + O + WIN.out;
          x0 = cx + lo; x1 = cx + hi; y0 = cy + yA; y1 = cy + yB;
        } else {
          const xA = wl.dir < 0 ? wl.face - O - WIN.out : wl.face + O - WIN.in;
          const xB = wl.dir < 0 ? wl.face - O + WIN.in : wl.face + O + WIN.out;
          y0 = cy + lo; y1 = cy + hi; x0 = cx + xA; x1 = cx + xB;
        }
        // 注：prism 顶/底不可见 → NODRAW；四周侧面用窗贴图；vshift 对齐窗顶
        doc.box(r(x0), r(y0), r(gz + row.zb), r(x1), r(y1), r(gz + row.zt),
          { top: NODRAW, side: mat, bottom: NODRAW, uv: WIN.uv, lightmap: 16, vshift });
        litByMat[mat] = (litByMat[mat] || 0) + 1;
        litTotal++;
      }
    }
  }
  doc.endDetail();

  const warm = litByMat["coord2map/tower_win_lit"] || 0;
  const cool = litByMat["coord2map/tower_win_lit_cool"] || 0;
  return {
    method: "cladding+baked-tex+lit-brushes",
    brushes: cladCount + litTotal,
    cladding: { pieces: cladCount, matE: FACADE_CLAD.matE, matS: FACADE_CLAD.matS, matW: FACADE_CLAD.matW, uv: FACADE_CLAD.uv, periodU: FACADE_CLAD.periodU },
    lit: { total: litTotal, warm, cool, ratio: +(litTotal / Math.max(1, cells)).toFixed(4), prob: LIT_PROB, byMat: litByMat },
    cells, skippedDoor, skippedGlass, skippedBridge, bays: WIN.bays, rows: rows.length,
    grid: { bay0, deltaX, deltaY, cMod, fz, phasesOk, bakeCMod: FACADE_CLAD.bakeCMod, bakeFz: FACADE_CLAD.bakeFz, uvWin: WIN.uv, blankBays },
  };
}
// ────────────────────────────────────────────────────────────────────
// 【R570 玻璃专项】把“画在墙上的窗”升级为真实可看内外的落地玻璃与可进入的玻璃廊桥。
//   设计依据（用户要求 2026-12-19）：“更多的使用玻璃材质，比如玻璃廊桥之类的，落地玻璃窗”。
//   ① F8 观景前厅四面落地玻璃：z 1152–1296 整层高，四面墙体带改为 coord2map/curtain_glass
//      半透明玻璃 detail（1024² DXT5，$translucent/$nocull），内外两侧各 7 根深灰铝竖梃 + 上下横梁；
//      玻璃前不再有世界外墙遮挡，8F 可真正对外看城市；幕墙亮窗盒与烘焙贴图在该带已让开。
//   ② F7 西翼落地玻璃：z 1008–1144（西墙 y∈[-784,784]），与 F8 西侧 1152–1296 连续两层通高；
//      旧“室内玻璃盒”已删除，避免双层透明片叠加重影。
//   ③ F3 西北会议室 → 北侧合成楼 bldg0 的玻璃廊桥：北墙开 112×128 门洞（x[-640,-528], z[432,560]），
//      桥面 x[-648,-520]、y[800,984]、z[432,560]，两侧/顶/端头均为半透明玻璃 + 深灰铝门式刚架；
//      桥面世界实心（顶水磨石、侧底拉丝钢板），与 F3 楼面齐平零台阶；桥内 1 盏冷白灯。
//   预算：世界壳拆段 +6 刷、幕墙盒 +7 刷、玻璃 6 刷、铝框约 90 刷、廊桥约 19 刷；删除旧 F7 玻璃盒 15 刷、
//      减少亮窗约 10 刷，净增约 +103 刷（7978 → 约 8080，仍低于 MAX_MAP_BRUSHES 8192）。
// ────────────────────────────────────────────────────────────────────
function buildGlassUpgrades(doc, ctx) {
  const { cx, cy, gz, H, W, r, addBox, addDetail, addEntity, MAT } = ctx;
  const GU = GLASS_UP, B = GU.bridge;
  const glassMats = { top: MAT.curtain, side: MAT.curtain, bottom: MAT.curtain, uv: GU.uv };
  // 廊桥玻璃：lightmap 16 保近景明暗层次（与亮窗盒同口径），并保留 uv 分格
  const bridgeGlassMats = { top: MAT.curtain, side: MAT.curtain, bottom: MAT.curtain, uv: GU.uv, lightmap: 16 };
  let detailBrushes = 0, glassPanels = 0, frameBrushes = 0;
  const gDetail = (x0, y0, z0, x1, y1, z1, mats = glassMats) => {
    addDetail(x0, y0, z0, x1, y1, z1, mats); detailBrushes++; glassPanels++;
  };
  const aDetail = (x0, y0, z0, x1, y1, z1) => {
    addDetail(x0, y0, z0, x1, y1, z1, ALU_DETAIL); detailBrushes++; frameBrushes++;
  };

  // ── ① F8 观景前厅四面落地玻璃（整层高 144u；南/北通长含角，东/西夹在角之间避免透明面重叠）──
  gDetail(-H, -H, GU.f8Z0, H, -H + W, GU.f8Z1);            // 南
  gDetail(-H, H - W, GU.f8Z0, H, H, GU.f8Z1);              // 北
  gDetail(-H, -H + W, GU.f8Z0, -H + W, H - W, GU.f8Z1);    // 西（上段 F8）
  gDetail(H - W, -H + W, GU.f8Z0, H, H - W, GU.f8Z1);      // 东
  // ── ② F7 西翼落地玻璃（1008–1144，顶到 F8 楼板底；y 夹在南北实墙角之间）──
  gDetail(-H, -H + W, GU.f7WestZ0, -H + W, H - W, GU.f7WestZ1);

  // ── ③ 玻璃幕墙铝框：每面 7 根竖梃（内外双侧，截面 16×16u，贴玻璃内外表面不穿玻璃）──
  //   西面：内 x[-784,-768]、外 x[-810,-800]；东/北/南同理。西面竖梃贯通 F7+F8 两段，其它三面仅 F8。
  for (const py of GU.mullionY) {
    // 西（F7 下段 1008–1144）
    aDetail(-H + W, py - 8, GU.f7WestZ0, -H + W + 16, py + 8, GU.f7WestZ1);
    aDetail(-H - 10, py - 8, GU.f7WestZ0, -H, py + 8, GU.f7WestZ1);
    // 西（F8 上段 1152–1296）
    aDetail(-H + W, py - 8, GU.f8Z0, -H + W + 16, py + 8, GU.f8Z1);
    aDetail(-H - 10, py - 8, GU.f8Z0, -H, py + 8, GU.f8Z1);
    // 东（F8）
    aDetail(H - W - 16, py - 8, GU.f8Z0, H - W, py + 8, GU.f8Z1);
    aDetail(H, py - 8, GU.f8Z0, H + 10, py + 8, GU.f8Z1);
    // 北（F8，沿 x 排布）
    aDetail(py - 8, H - W - 16, GU.f8Z0, py + 8, H - W, GU.f8Z1);
    aDetail(py - 8, H, GU.f8Z0, py + 8, H + 10, GU.f8Z1);
    // 南（F8，沿 x 排布）
    aDetail(py - 8, -H + W, GU.f8Z0, py + 8, -H + W + 16, GU.f8Z1);
    aDetail(py - 8, -H - 10, GU.f8Z0, py + 8, -H, GU.f8Z1);
  }

  // ── ④ 上下横梁/窗台（内侧 16u 高铝梁 + 外侧 10u 高压顶/滴水）：压住玻璃上下边并收口 ──
  // 西 F7 下段
  aDetail(-H + W, -H + W, GU.f7WestZ0, -H + W + 16, H - W, GU.f7WestZ0 + 16);
  aDetail(-H + W, -H + W, GU.f7WestZ1 - 16, -H + W + 16, H - W, GU.f7WestZ1);
  aDetail(-H - 10, -H + W, GU.f7WestZ0, -H, H - W, GU.f7WestZ0 + 14);
  aDetail(-H - 10, -H + W, GU.f7WestZ1 - 14, -H, H - W, GU.f7WestZ1);
  // F8 四面内侧上下横梁
  aDetail(-H + W, -H + W, GU.f8Z0, -H + W + 16, H - W, GU.f8Z0 + 16);
  aDetail(-H + W, -H + W, GU.f8Z1 - 16, -H + W + 16, H - W, GU.f8Z1);
  aDetail(H - W - 16, -H + W, GU.f8Z0, H - W, H - W, GU.f8Z0 + 16);
  aDetail(H - W - 16, -H + W, GU.f8Z1 - 16, H - W, H - W, GU.f8Z1);
  aDetail(-H + W, H - W - 16, GU.f8Z0, H - W, H - W, GU.f8Z0 + 16);
  aDetail(-H + W, H - W - 16, GU.f8Z1 - 16, H - W, H - W, GU.f8Z1);
  aDetail(-H + W, -H + W, GU.f8Z0, H - W, -H + W + 16, GU.f8Z0 + 16);
  aDetail(-H + W, -H + W, GU.f8Z1 - 16, H - W, -H + W + 16, GU.f8Z1);
  // F8 四面外侧压顶/窗台（10u 厚，沿整边，形成清晰的玻璃带上下边框）
  aDetail(-H - 10, -H + W, GU.f8Z0, -H, H - W, GU.f8Z0 + 14);
  aDetail(-H - 10, -H + W, GU.f8Z1 - 14, -H, H - W, GU.f8Z1);
  aDetail(H, -H + W, GU.f8Z0, H + 10, H - W, GU.f8Z0 + 14);
  aDetail(H, -H + W, GU.f8Z1 - 14, H + 10, H - W, GU.f8Z1);
  aDetail(-H, H, GU.f8Z0, H, H + 10, GU.f8Z0 + 14);
  aDetail(-H, H, GU.f8Z1 - 14, H, H + 10, GU.f8Z1);
  aDetail(-H, -H - 10, GU.f8Z0, H, -H, GU.f8Z0 + 14);
  aDetail(-H, -H - 10, GU.f8Z1 - 14, H, -H, GU.f8Z1);

  // ── ⑤ F3 西北会议室北侧门洞铝框（北墙外表面 y[H,H+12] 的过梁压顶）──
  aDetail(B.ix0 - 12, H, B.z1, B.ix1 + 12, H + 12, B.z1 + 16);

  // ── ⑥ 玻璃廊桥（F3 NW 会议室外 → 北侧合成楼）──
  //   桥面板：世界实心，顶面水磨石（与 F3 楼面同材质同标高 432）、侧/底拉丝钢板；厚 16u（416–432）。
  addBox(B.x0, B.y0, B.zSlab0, B.x1, B.y1, B.z0,
    { top: MAT.floor, side: MAT.wallAlt, bottom: MAT.wallAlt, uv: 0.092 });
  //   两侧玻璃（8u 厚，内净 x[-640,-528] = 112u）
  gDetail(B.x0, B.y0, B.z0, B.ix0, B.y1, B.z1, bridgeGlassMats);
  gDetail(B.ix1, B.y0, B.z0, B.x1, B.y1, B.z1, bridgeGlassMats);
  //   玻璃顶（z 560–568，覆盖全宽全长）
  gDetail(B.x0, B.y0, B.z1, B.x1, B.y1, B.zRoof1, bridgeGlassMats);
  //   端头玻璃封口（y 976–984，贴合成楼南墙；上半段高出屋顶线 36u，靠它封住桥端）
  gDetail(B.ix0, B.yGlass0, B.z0, B.ix1, B.y1, B.z1, bridgeGlassMats);
  //   沿桥长 3 道门式刚架：两侧立柱（包住玻璃厚，外扩 4u；柱宽 16u）
  for (const py of B.postYs) {
    aDetail(B.x0 - 4, py - 8, B.z0, B.ix0, py + 8, B.z1);
    aDetail(B.ix1, py - 8, B.z0, B.x1 + 4, py + 8, B.z1);
    // 顶横梁（压在玻璃顶上方，z 556–572，包住顶玻璃 560–568）
    aDetail(B.x0 - 4, py - 8, B.z1 - 4, B.x1 + 4, py + 8, B.zRoof1 + 4);
  }
  //   两侧踢脚/顶边梁（通长）
  aDetail(B.x0 - 2, B.y0, B.z0, B.ix0, B.y1, B.z0 + 16);
  aDetail(B.ix1, B.y0, B.z0, B.x1 + 2, B.y1, B.z0 + 16);
  aDetail(B.x0 - 4, B.y0, B.z1 - 8, B.ix0, B.y1, B.zRoof1 + 4);
  aDetail(B.ix1, B.y0, B.z1 - 8, B.x1 + 4, B.y1, B.zRoof1 + 4);
  //   端头门楣 + 底槛（压住端头玻璃上下边）
  aDetail(B.x0, B.yGlass0, B.z1 - 12, B.x1, B.y1, B.z1);
  aDetail(B.ix0, B.yGlass0, B.z0, B.ix1, B.y1, B.z0 + 10);

  // ── ⑦ 桥内照明：1 盏冷白灯（局部 x=-584, y=892, z=504），保证玻璃反射/桥面可见 ──
  addEntity("light", {
    origin: `${r(cx + (B.ix0 + B.ix1) / 2)} ${r(cy + 892)} ${r(gz + 504)}`,
    _light: "232 244 255 190", _distance: "280", _lightHDR: "-1 -1 -1 1",
  });

  return {
    method: "curtain-glass+aluminum-mullions+glass-skybridge",
    material: MAT.curtain, uv: GU.uv,
    detailBrushes, frameBrushes, glassPanels,
    floorToCeiling: {
      f8: { sides: ["S", "N", "W", "E"], z: [GU.f8Z0, GU.f8Z1], height: GU.f8Z1 - GU.f8Z0 },
      f7West: { side: "W", z: [GU.f7WestZ0, GU.f7WestZ1], height: GU.f7WestZ1 - GU.f7WestZ0, connectsF8: true },
    },
    skybridge: {
      from: "F3-NW-meeting-room", to: "north-synth-building(bldg0)",
      portal: { x: [B.ix0, B.ix1], z: [B.z0, B.z1], width: B.ix1 - B.ix0, height: B.z1 - B.z0 },
      outer: { x: [B.x0, B.x1], y: [B.y0, B.y1], z: [B.z0, B.z1] },
      length: B.y1 - B.y0, innerWidth: B.ix1 - B.ix0, innerHeight: B.z1 - B.z0,
      buildFaceY: B.buildFaceY, postYs: B.postYs.slice(),
    },
    mullionsPerSide: GU.mullionY.length,
  };
}

// 日志回写
function logTower(stats) {
  const ct = stats.cityTower;
  if (!ct) return;
  stats.cityTowerSummary = {
    floors: ct.floors.length,
    rooms: ct.floors.reduce((s, f) => s + f.rooms, 0),
    stops: ct.elevatorStops.length,
    props: ct.solids.props,
    shells: ct.solids.shells,
  };
}







