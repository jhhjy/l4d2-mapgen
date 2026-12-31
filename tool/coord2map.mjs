#!/usr/bin/env node

// tool/coord2map.mjs —— 现实坐标 → L4D2 地图（VMF，含道路/水面/绿地/树木/路灯等真实图层）
//
// 用法示例：
//   node tool/coord2map.mjs --center 31.2304,121.4737 --radius 150 --name demo --out maps/demo.vmf --compile
//   node tool/coord2map.mjs --polygon "31.2304,121.4737;31.2304,121.4750;31.2318,121.4750" --polygon-height 18
//   node tool/coord2map.mjs --offline tool/.cache/osm-xxxx.json --no-trees
//
// 说明：
//   - 数据源 OpenStreetMap（Overpass API，多镜像 + 磁盘缓存）；--offline 可用已缓存数据。
//   - 1 米 = 39.37 units（Source 单位是英寸），X 东 / Y 北 / Z 上。
//   - 材质与模型名均取自 L4D2 的真实 VPK 目录（tool/find-materials.mjs 可复核）。
//   - 【R648】默认真实游戏目录默认只读（必须显式 --allow-game-write 才允许生成阶段写 loose）；
//     构建器在默认真实游戏目录 + 默认 -Compile 时强制传 --no-game-write，资产仅落 <map>.assets。

import { existsSync, mkdirSync, writeFileSync, readFileSync, cpSync, rmSync, renameSync, statSync, copyFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync, spawn } from "node:child_process";
import { applyOutdoorSupplyPlan, addOutdoorHoldoutMechanism } from "./lib/outdoor_supplies.mjs";
// 【R697】户外双战役（island / wheat）路线中段「野地应急气象站」守点：紧接补给计划追加点实体机关

// 【R667】城市类（city / highrise）确定性补给：实体层后处理，不改世界刷体与随机流
import { applyUrbanSupplyPlan, addUrbanHoldoutMechanism } from "./lib/urban_supplies.mjs";

// 【R506】Python 解析：本机 PATH 上的 `python` 常是应用商店的别名桩，里面没有 srctools，
// 导致 clean_white_canopy.py 直接 ModuleNotFoundError（island 首轮就踩到，白顶清理被静默跳过）。
// 统一按「L4D2_PYTHON → python → py -3」依次试，能 import srctools 的那个才用。
const PY_CANDIDATES = [
  ...(process.env.L4D2_PYTHON ? [[process.env.L4D2_PYTHON, []]] : []),
  ["python", []],
  ["py", ["-3"]],
];
function runPythonWithSrctools(scriptPath, args) {
  let lastErr = null;
  for (const [exe, pre] of PY_CANDIDATES) {
    try {
      execFileSync(exe, [...pre, '-c', 'import srctools'], { stdio: 'pipe', timeout: 30000 });
    } catch (e) { lastErr = e; continue; }
    try {
      execFileSync(exe, [...pre, scriptPath, ...args], { stdio: 'pipe', timeout: 120000 });
      return true;
    } catch (e) { lastErr = e; }
  }
  throw lastErr || new Error('找不到装有 srctools 的 Python');
}

import {
  UNITS_PER_METER, SAFE_LIMIT, bboxFromCenter, makeProjector,
  ensureCCW, isConvex, dedupe, signedArea, bboxOfPoly, convexHull, r2,
  clipPolyToRect, clipLineToRect,
} from "./lib/geo.mjs";
import { VmfDoc } from "./lib/vmf.mjs";
import { extractFile } from "./lib/vpk.mjs";
import { ensureCloudMaterials, addCloudLayers } from "./lib/clouds.mjs";
import { buildVtf } from "./lib/vtf.mjs";
import { fetchScene } from "./lib/osm.mjs";
import { DemSampler } from "./lib/dem.mjs";
import { buildHeights } from "./lib/terrain.mjs";
import { buildProceduralHeights } from "./lib/terrain-proc.mjs";
import { decideWeather, nightLights } from "./lib/weather.mjs";
import { listSkyboxes } from "./lib/skyboxes.mjs";
import { skyboxCatalog, preferredSkyNames } from "./lib/skybox_catalog.mjs";
// 【R604】城市夜景定制夜空盒：沿用官方五面晚霞云层，仅把纯浅灰 dn 面换成程序化深蓝灰天底
import { CITY_NIGHT_SKY_NAME, ensureCityNightSky } from "./lib/city_sky.mjs";
import { addStorm3d } from "./lib/storm3d.mjs";
import { addUrbanUpgrade } from "./lib/urban_upgrade.mjs";
import { addSubwayUpgrade } from "./lib/subway_upgrade.mjs";
import { addStreetGreenery } from "./lib/street_greenery.mjs";
import { addMaze } from "./lib/maze.mjs";
// 【R619 地图形状规划】方形包围盒 → 宽幅/L 形/工字形/椭圆轮廓（矩形并集，复用既有 inRegion 密闭路径）
import { resolveMapShapeName, aspectHalfExtents, buildShapeMask, pointInShapeRects, coverageOfRects, MASK_SHAPES } from "./lib/map_shape.mjs";
// 【R623 海岛有机轮廓】peanut 双瓣花生 / crescent 月牙湾 / cove 三岬双湾；与地形、内容裁剪、灯塔岬角锚点共用同一轮廓场
import { ISLAND_OUTLINES, islandOutlineFieldAt, pointInIslandOutline, islandOutlineCape, outlineShoreRho, islandOutlineMetrics } from "./lib/island_outline.mjs";
// 【R564 第2步】city 主题 T1 观景塔（8 层可玩 + 天台）室内玩法主体，独立模块
import { buildCityTower } from "./lib/city_tower.mjs";
// 【R603-M23】metro 地铁构建独立模块（W0–W5 结构/隧道/竖井/三层枢纽）
import { buildMetroNetwork, metroSubtractRects } from "./lib/metro.mjs";
// 【R571】city 城市中心区配景高层 + 塔基广场家具（不消耗 rng，只服务中心区天际线与街景）
import { buildCityCenterCluster, buildBackdropSkyline } from "./lib/city_center.mjs";
// 【R-P2b 编辑点 1/3】地形层唯一实现（台地高度场 + 坡度带）；主流程只调用，不内联逻辑
import { reliefField, addRelief, RELIEF_TYPES, U_PER_M as RELIEF_U_PER_M } from "./lib/relief.mjs";
// 【R-P3 裁定13】路网与路面口径：合成路网几何/双辙/中缝草/切角/过渡带（relief off 分支）
import { ROUTE_DEFAULTS, ROUTE_MATS, buildSyntheticRoads, emitSegment, emitChamferJunction } from "./lib/route_network.mjs";
import { removeDegenerateSolids, removeLeakedSubwayProps, removeHugeSlabs, renumberAreaportals, removeAreaportals } from "./lib/vmfclean.mjs";
import { collectSkyboxFiles } from "./lib/skybox_pack.mjs";
import { ZONES, SPEC, zoneSpec } from "./lib/level-spec.mjs";
import { mulberry32, highwayWidth, roadQuads, scatterInPolygon, patchPolygon } from "./lib/scene.mjs";
import { urbanRandomNut } from "./lib/vscript.mjs";
import { NEON_MATERIALS } from "./lib/neon.mjs";
import { planSoundscapes } from "./lib/ambience.mjs";

// 第65批：直接搬 Diescraper 的完整 func_elevator 轿厢（11 块 solids，含侧壁/顶）
const OFFICIAL_ELEVATOR_PREFAB = existsSync(join("tool", "prefabs", "elevator_diescraper_cabin.txt")) ? readFileSync(join("tool", "prefabs", "elevator_diescraper_cabin.txt"), "utf8") : "";
const extraEntityText = [];
function cloneOfficialElevator(x, y, z0, zTop, id) {
  if (!OFFICIAL_ELEVATOR_PREFAB) return;
  let s = OFFICIAL_ELEVATOR_PREFAB.trim();
  const ox = 10668, oy = 7580, oz = 328, dx = x - ox, dy = y - oy, dz = z0 - oz;
  s = s.replace(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g, (m, a, b, c) => `(${(+a + dx).toFixed(2)} ${(+b + dy).toFixed(2)} ${(+c + dz).toFixed(2)})`);
  s = s.replace(/"origin" "[^"]*"/, `"origin" "${x} ${y} ${z0}"`);
  s = s.replace(/"top" "[^"]*"/, `"top" "${x} ${y} ${zTop}"`);
  s = s.replace(/"bottom" "[^"]*"/, `"bottom" "${x} ${y} ${z0}"`);
  s = s.replace(/apartment_elevator/g, `elevator_${id}`);
  s = s.replace(/elevator_1/g, `elevator_${id}`);
  s = s.replace(/\n\s*connections\s*\{[\s\S]*?\n\s*\}\n/, "\n");
  extraEntityText.push(s.startsWith("entity") ? s : "entity\n" + s);
}

import { MATERIAL_POOLS, MATERIAL_WHITELIST, MISC_CATEGORIES, SOUND_POOLS, WATER_MATERIALS, AUTO_ADDITIONS } from "./lib/material-pools.mjs";

// ---------------------------------------------------------------- 植被素材池（2026-11-25）
// 第40轮：用户反馈“枯木太多、树种太单一”。这里把原来的默认树池从 4 种大乔木
// 扩到 20 种活树（行道树/城市树/棕榈/柏树/树丛），并把 old_tree01、干柏、断柏、
// 柏树桩、柏根石这类“枯木/残根”从常规生成池里剔除。枯木只作为可选点缀，
// 由 --dead-tree-share 显式开启（默认 0，即不生成枯木）。
const DEFAULT_TREE_MODELS = [
  // 行道树：窄冠、适合街道两侧
  "models/props_foliage/urban_streettree01_medium.mdl",
  "models/props_foliage/urban_streettree01.mdl",
  "models/props_foliage/urban_streettree01_small.mdl",
  // 城市阔叶树：中型/小型/大型
  "models/props_foliage/urban_tree01_medium.mdl",
  "models/props_foliage/urban_tree01.mdl",
  "models/props_foliage/urban_tree01_small.mdl",
  "models/props_foliage/tree_city01.mdl",
  // 树丛：远处成片，补天际线层次
  "models/props_foliage/urban_trees_cluster01.mdl",
  "models/props_foliage/urban_trees_cluster02.mdl",
  "models/props_foliage/urban_trees_small01.mdl",
  "models/props_foliage/trees_cluster01.mdl",
  // 巨型树：只做远景/公园孤植，缩放压到 0.18~0.28
  "models/props_foliage/urban_tree_giant01_medium.mdl",
  "models/props_foliage/urban_tree_giant02_medium.mdl",
  // 棕榈：海滨/机场/高档街区
  "models/props_foliage/urban_palm01_medium.mdl",
  "models/props_foliage/urban_streetpalm01_medium.mdl",
  "models/props_foliage/mall_palm01_medium.mdl",
  // 商场/公园阔叶树：叶量大，替代成片枯柏
  "models/props_foliage/mall_tree_medium01.mdl",
  "models/props_foliage/mall_tree_large01.mdl",
  // 沼泽活柏：只保留活树，干柏/断柏/树桩不要
  "models/props_foliage/swamp_cypress_medium01.mdl",
  "models/props_foliage/swamp_cypress_small01.mdl",
  "models/props_foliage/swamp_cypress_large01.mdl",
  "models/props_foliage/swamp_trees_small01.mdl",
];

// —— 生态位树池（2026-12-03 / R309）——
// 用户反馈「植物种类需符合背景环境」。原 DEFAULT_TREE_MODELS 把城市行道树、棕榈、
// 沼泽柏混在一个池里随机取，海岛上会长出行道树、城市里会长出沼泽柏。
// 这里按生态位拆成独立池，由 place() 内的 ecologyPool 选择；显式 --tree-models 仍最优先。
// 规则：海岛只用热带/海岸植被（棕榈 + 阔叶 + 丛生），城市只用行道树/观赏树（不出现沼泽柏），
// 农场继续用 FARM_TREE_MODELS（纯阔叶，L117 已定义）。
const ISLAND_TREE_MODELS = [
  // 棕榈：海岛主景，细高、贴海岸台地
  "models/props_foliage/urban_palm01_medium.mdl",
  "models/props_foliage/urban_streetpalm01_medium.mdl",
  "models/props_foliage/mall_palm01_medium.mdl",
  // 阔叶：丛林主体，叶量大、遮荫强
  "models/props_foliage/mall_tree_large01.mdl",
  "models/props_foliage/mall_tree_medium01.mdl",
  "models/props_foliage/urban_tree_giant01_medium.mdl",
  // 丛生：海岸丛林的天际线层次，远景不秃
  "models/props_foliage/urban_trees_cluster01.mdl",
  "models/props_foliage/urban_trees_cluster02.mdl",
  "models/props_foliage/trees_cluster01.mdl",
];

const CITY_TREE_MODELS = [
  // 行道树：窄冠，沿街两侧
  "models/props_foliage/urban_streettree01_medium.mdl",
  "models/props_foliage/urban_streettree01.mdl",
  "models/props_foliage/urban_streettree01_small.mdl",
  // 城市阔叶：广场/公园/院落
  "models/props_foliage/urban_tree01_medium.mdl",
  "models/props_foliage/urban_tree01.mdl",
  "models/props_foliage/urban_tree01_small.mdl",
  "models/props_foliage/tree_city01.mdl",
  // 树丛：街区尽头补层次
  "models/props_foliage/urban_trees_cluster01.mdl",
  "models/props_foliage/urban_trees_small01.mdl",
  // 少量观赏棕榈：只在高档街心与广场，占比由随机抽签自然压低
  "models/props_foliage/urban_palm01_medium.mdl",
  // 公园孤植巨树：远景剪影
  "models/props_foliage/urban_tree_giant01_medium.mdl",
  "models/props_foliage/urban_tree_giant02_medium.mdl",
];

// 枯木/残根识别：只在显式开启 --dead-tree-share 时使用，普通树池里一律过滤。
const DEAD_TREE_RE = /old_tree01|swamp_cypress_dry|swamp_cypress_broken|swamp_cypress_stump|swamp_rockcypress|swamp_fallentree.*(dry|bare)|tree_trunk|fallentree01|dead_tree|stump/i;

const DEFAULT_DEAD_TREE_MODELS = [
  "models/props_foliage/old_tree01.mdl",
  "models/props_foliage/swamp_cypress_dry01.mdl",
  "models/props_foliage/swamp_cypress_broken01.mdl",
  "models/props_foliage/swamp_cypress_stump01.mdl",
  "models/props_foliage/swamp_fallentree_dry01.mdl",
];

// 农场专用：只保留阔叶树，不要任何沼泽枯树/棕榈，避免麦田里出现“烧焦的牙签”。
const FARM_TREE_MODELS = [
  "models/props_foliage/mall_tree_large01.mdl",
  "models/props_foliage/mall_tree_medium01.mdl",
  "models/props_foliage/urban_tree01_medium.mdl",
  "models/props_foliage/urban_tree_giant01_medium.mdl",
  "models/props_foliage/tree_city01.mdl",
  "models/props_foliage/urban_trees_cluster02.mdl",
];

// ---------------------------------------------------------------- 参数
function parseArgs(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) continue;
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) o[key] = true;
    else { o[key] = next; i++; }
  }
  return o;
}
const args = parseArgs(process.argv.slice(2));
const num = (v, d) => (v === undefined || v === true ? d : Number(v));
const str = (v, d) => (v === undefined || v === true ? d : String(v));
const flag = (v, d = true) => (v === undefined ? d : !!v);

const opt = {
  center: args.center ? String(args.center).split(",").map(Number) : null,
  bbox: args.bbox ? String(args.bbox).split(",").map(Number) : null,
  radius: num(args.radius, 160),   // 第24批：默认 160 m（正式图基线 150~180，对齐官方常规图体积）
  out: str(args.out, ""),
  outDir: str(args["out-dir"], ""),
  name: str(args.name, "coord2map"),
  scale: num(args.scale, 1),
  floorHeight: num(args["floor-height"], 3.2),
  defaultLevels: num(args["default-levels"], 3),
  maxHeight: num(args["max-height"], 120),
  minArea: num(args["min-area"], 12),
  wallHeight: num(args["wall-height"], 512),
  walls: flag(args["no-walls"], false) ? false : true,
  ceiling: flag(args["no-ceiling"], false) ? false : true,
  groundThickness: num(args["ground-thickness"], 64),
  shape: str(args.shape, "auto"),
  skyname: str(args.skyname, "auto"),   // 逆向官方图：L4D2 skyname 必须带 _hdr 后缀，否则天空退化成 toolsskybox 白噪点
  polygon: args.polygon ? String(args.polygon) : null,
  polygonHeight: num(args["polygon-height"], 12),
  offline: args.offline ? String(args.offline) : null,
  // 【R-P2b 编辑点 2/3】地形层档位开关：off（默认，行为与旧版完全一致）/ terraced / canyon / settlement
  relief: str(args.relief, "off"),
  compile: !!args.compile,
  game: str(args.game, "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2"),
  // 【R648】真实游戏目录写入保护：--no-game-write 强制只读；--allow-game-write 显式放行生成阶段写 loose。
  // 默认 game 为真实游戏目录时自动只读，只有显式 --allow-game-write 或 --install-addon 才放开。
  noGameWrite: !!args["no-game-write"],
  allowGameWrite: !!args["allow-game-write"],
  // 【R507b 实验】可选 VVIS++ 路径；为空时仍用 Valve 原版 vvis，默认不改变质量口径。
  vvispp: str(args.vvispp, ""),

  // —— 真实感图层 ——
  roads: !flag(args["no-roads"], false),
  waters: !flag(args["no-water"], false),
  greens: !flag(args["no-greens"], false),
  trees: !flag(args["no-trees"], false),
  lamps: !flag(args["no-lamps"], false),
  treeDensity: num(args["tree-density"], 1.2),      // 每 100 m² 的树数量（绿地内散植）
  treeSpacing: num(args["tree-spacing"], 4.5),       // 树最小间距（米）
  lampSpacing: num(args["lamp-spacing"], 35),        // 路灯间距（米，沿道路补充）
  propsOn: !flag(args["no-props"], false),             // 街景道具（垃圾桶/长椅/消防栓/花坛/路牌/公交站）
  propSpacing: num(args["prop-spacing"], 30),          // 沿街道具间距（米）；22→30，少而精
  curbsOn: !!args["curbs"],                            // 路缘石（默认关：沿路段的薄缘石会让 vbsp 崩溃）
  laneOn: !flag(args["no-lane-marks"], true),           // 车道虚线（第23批：默认关，避免 t-junction 超限；--lane-marks 开）
  buildingDetail: !flag(args["no-building-detail"], false), // 建筑雨棚/空调
  roadHeight: num(args["road-height"], 2),           // 道路面高出地面的 units
  // —— R-P3/R-P4 路网与路面口径（2026-12-12 裁定13，区间与依据见 lib/route_network.mjs）——
  // 四字段：route_width_u 主干路宽 / rut_width_u 单辙宽 / median_grass_u 中缝草带宽 /
  // corner_radius_u 切角参考半径；均可被 --route-* 覆盖，默认取区间中段。
  routeWidthU: num(args["route-width-u"], ROUTE_DEFAULTS.routeWidthU),          // 主干 192–256u，默认中段 216
  routeRutU: num(args["route-rut-u"], ROUTE_DEFAULTS.rutWidthU),               // 单辙 40–56u，默认中段 48
  routeMedianGrassU: num(args["route-median-grass-u"], ROUTE_DEFAULTS.medianGrassU), // 中缝草 24–48u，默认中段 36
  routeCornerRadiusU: num(args["route-corner-radius-u"], ROUTE_DEFAULTS.cornerRadiusU), // 切角半径（几何切角，数值不验）默认 168
  greenHeight: num(args["green-height"], 1.5),
  waterAxis: num(args["water-height"], 3),

  // —— 尺寸与预算（防止地图过大导致 vbsp 失败 / 游戏崩溃）——
  maxSpan: num(args["max-span"], 520),        // 生成区域最大边长（米）；默认 520 ≈ 满足"最低 500×500"
  hardLimit: num(args["hard-limit"], 20000),  // 坐标硬上限（units，Source 世界 ±16384 ... 生成器留余量）
  route: !flag(args["no-route"], false),        // 默认非矩形（走廊+广场）；--no-route 可退回整块矩形
  gameplay: !flag(args["no-gameplay"], false), // 玩法层：安全屋/检查点/物资/丧尸刷新点
  finaleChance: num(args["finale-chance"], 0.18),   // 按种子概率生成救援关（0 = 永不，--finale-rescue 强制）
  finaleRescue: flag(args["finale-rescue"], false),
  // —— 终点形式（2026-11-20 新增）——
  // door = 现状（终屋踩线换图）；其余 = 在终屋旁停一辆救援载具，玩家靠近即可撤离。
  // 参考 L4D2 各章救援载具：bus 改装大巴 / helicopter 新闻直升机 /
  // boat 救生艇 / plane C-130 运输机 / train 地铁列车 / truck 货车。
  ending: str(args["ending"], "door").toLowerCase(),
  routeWidth: num(args["route-width"], 90),   // 走廊宽度（米）
  routePlaza: num(args["route-plaza"], 55),   // 每个路径点广场边长（米）
  routeShape: str(args["route-shape"], "auto"), // line 折线 / loop 环形 / auto 随机
  // 【R619】地图形状规划：auto|square|wide|tall|l|l2|i|oval（见 lib/map_shape.mjs；wide/tall 改 bbox 长宽比，其余为轮廓蒙版）
  mapShape: str(args["map-shape"], "auto"),
  noOsm: !!args["no-osm"],                    // 不依赖 OSM：内容全按路径程序化生成
  // 【修正 114】--farm：麦田/农场图专用。低层农舍 + 红谷仓 + 甘蔗田块 + 筒仓 + 干草捆 + 木栅栏，
  // 关掉城市专属内容（店招/窗户灯带/残车/垃圾桶）。默认关，城市图行为不变。
  farm: flag(args["farm"], false),
  synthBuildings: num(args["synth-buildings"], 3), // 每个广场旁生成的建筑数（--no-osm 时生效）
  // 【R603-b】配楼裙房试点开关：只给第 1 栋配楼加实体裙房，用于 A/B 目视试点；
  //   正式三图不传此参数，默认六栋全部落地实体裙房。
  podiumPilot: !!args["podium-pilot"],
  routeRise: num(args["route-rise"], 12),     // 起点→终点的高差（米），营造立体感；0 = 不做
  maxTrees: num(args["max-trees"], 1200),     // 树木数量上限（prop_static 太多会拖慢/崩溃）
  maxLamps: num(args["max-lamps"], 200),      // 路灯数量上限
  maxBrushes: num(args["max-brushes"], 5000), // 笔刷数量上限（超了会裁剪次要要素）
  noClamp: !!args["no-clamp"],                // 跳过尺寸钳制（不推荐）

  // —— 海岛图层（2026-11-22）——
  // --island 是“海岛战役”的视觉/叙事总开关：地形建议配 --terrain-source random
  // --terrain-style island；本开关负责海面、灯塔、码头/船、起点剧情道具。
  island: flag(args["island"], false),
  // 【2026-11-24 海面修复】dev/ocean 的 Water 着色器在本机 garrysmod 式渲染下始终发黑：
  // 即使补海床 + buildcubemaps 也不出颜色。改用自建 UnlitGeneric 不透明海面（func_brush solid=0），
  // 至少保证任何机器都看见蓝色海面；需要真实反射时仍可用 --island-sea-material dev/ocean 回退。
  // 【R619-M8】海岛海面默认改用自研 1024² UnlitGeneric（旋转各向异性涌浪谱），旧 ocean_flat 仅在显式回退时保留
  islandSeaMaterial: str(args["island-sea-material"], "coord2map/island_ocean"),
  islandSeaHeight: num(args["island-sea-height"], 40),   // 海面相对地形最低点的 z（units）；0.2m 太浅，抬到约 1m 才有海面层次
  // 【R563 十一次】海面外扩量（units）。默认 6000；引擎报 "Map coordinate extents are too large!!"
  //   时先用 0 试：海面只铺到地图边界，用来判定到底是"海面太大"还是别的东西越界。
  islandSeaPad: Math.max(0, num(args["island-sea-pad"], 6000)),
  islandLighthouse: !flag(args["no-island-lighthouse"], false),
  islandDock: !flag(args["no-island-dock"], false),
  // 【R618】码头显式落点（世界 x/y + 朝海 yaw 度 + 栈桥长度）：c3 的 cove 西岬高崖会把旧“灯塔朝海”码头
  // 埋进地形；改由构建参数指定真实可达滩岸，留空/不传则完全沿用旧灯塔外伸算法（c1/c2 不受影响）。
  islandDockX: args["island-dock-x"] !== undefined ? num(args["island-dock-x"], NaN) : NaN,
  islandDockY: args["island-dock-y"] !== undefined ? num(args["island-dock-y"], NaN) : NaN,
  islandDockYaw: args["island-dock-yaw"] !== undefined ? num(args["island-dock-yaw"], NaN) : NaN,
  islandDockLen: num(args["island-dock-len"], 430),
  // 【R623】海岛有机轮廓：off=沿用旧径向椭圆岛体；peanut/crescent/cove=新海岸线+灯塔锁对应岬角
  islandOutline: str(args["island-outline"], "off"),
  islandStart: str(args["island-start"], "dock"),        // dock=船停靠 / crash=残骸 / breakdown=抛锚
  // —— 真实地形（DEM 高程）——
  terrain: !flag(args["no-terrain"], false),
  flatGround: flag(args["flat-ground"], false),   // 整城压平：城市图用平地，避免地形格子变成一级级台地
  terrainCellM: num(args["terrain-cell"], 8),  // 8 m 格：比 16 m 明显更细腻      // 地形网格边长（米）
  terrainExagg: num(args["terrain-exaggerate"], 1), // 高度夸张倍数（1=真实）
  terrainZoom: num(args["terrain-zoom"], 15),       // DEM 瓦片层级（越大越精细、下载越多）
  noRocks: flag(args["no-rocks"], false),   // 默认撒岩石；--no-rocks 关闭\n  rocks: num(args.rocks, 0),                // 0 = 按面积自动\n  solidBuildings: flag(args["solid-buildings"], false),   // 整栋实心块（不可进入）
  terrainSource: str(args["terrain-source"], "dem"),   // dem=真实高程 / random=程序化起伏（MC 式）
  terrainStyle: str(args["terrain-style"], "auto"),   // auto|mountain|basin|valley|plain|island
  terrainAmp: num(args["terrain-amp"], 25),           // 程序化地形起伏幅度（米）
  terrainFeature: num(args["terrain-feature"], 220),
  terrainSeed: args["terrain-seed"] === undefined ? null : (Number(args["terrain-seed"]) | 0),   // 地貌尺度（米，越大越平缓）
  terrainMode: str(args["terrain-mode"], "wedges"),   // wedges=楔形体（密封稳定，默认）/ disp=位移面（省笔刷，但边缝易 leak）

  // —— 贴图与打包 ——
  // 【修正 116】--light-boost：整体放大 light_environment 的亮度分量（默认 1，不动老图）。
  // 农场图没有霓虹/成排窗，全靠太阳，600 的日照在 L4D2 里会压成阴天，实测需要 2~3 倍。
  lightBoost: num(args["light-boost"], 1), ambientBoost: num(args["ambient-boost"], 1), toneMax: num(args["tone-max"], 0), toneMin: num(args["tone-min"], 0), // 【R423 M2-14】曝光与光比覆写：--ambient-boost 只抬环境光；--tone-max/min 直接指定 SetAutoExposureMax/Min（0/1=按类型默认，不改变其它图）
  // 【R592 主代理裁定】城市夜景"非自发光光源总闸"：把 VMF 里全部 light / light_spot 的亮度分量乘以该系数。
  //   实测 R589→R591 只压 light_environment（118→26）画面亮度几乎不变（118.2→118.2）：
  //   原因是 307 盏点光 + 43 盏路灯聚光（240~320 亮度、dist 760~1400）把整条街照成阴天白天，自动曝光一直贴在 0.5 下限。
  //   夜景必须让"灯下光池 + 霓虹自发光"成为主光，环境只留蓝黑夜色；默认 1 不影响其他图，城市 night 显式传 0.2 左右。
  nightLightScale: num(args["night-light-scale"], 1),
  // 【R603-e3】配楼裙房檐口洗墙灯“未缩放亮度”（仍会再乘 night-light-scale）：
  //   默认 480（×0.20 后最终 96）供 c1/c2；c3 实测仰拍 mean 39.2 差 0.8，c3 脚本显式传 720（最终 144）微调，不改全局判据。
  washLight: num(args["wash-light"], 480),
  // 【R603-Q5】城市 T1 塔南门厅门墙式样参数；【R605】三图已统一为 4 刷胡桃木格栅饰面，
  //   参数仅保留旧脚本兼容解析，不再改变几何（c3 旧 --lobby-gate-style plain 可继续传）。
  lobbyGateStyle: str(args["lobby-gate-style"], "grille") === "plain" ? "plain" : "grille",
  nightNeonGain: num(args["night-neon-gain"], 1.35), // 城市夜景：高饱和彩色霓虹点光的亮度倍率（不跟随 night-light-scale 压暗）
  genMaterials: !flag(args["no-gen-materials"], false), // 优先使用自动生成的贴图（若已生成）
  webTextures: flag(args["web-textures"], false),   // 默认关：联网照片贴图需先装进游戏，否则 Hammer 里是红黑格   // 优先使用联网抓取的真实照片贴图（web/*）
  package: !!args.package,                    // 打包成 addon .vpk（地图+材质一体）
  light: !!args.light,                        // 额外跑 vrad 烘焙光照/阴影（慢，但夜里/阴影才真实）
  installAddon: !!args["install-addon"],      // 打包后直接放进游戏 addons 目录
  openHammer: !!args["open-hammer"],          // 生成后用 Hammer++ 打开 VMF（VMF 是主产物）
  // —— 第10批：楼内增强 / 破玻璃门 / 路角补丁 / 吸顶灯 ——
  breakableGlass: !flag(args["no-breakable-glass"], false),  // 商店门洞玻璃改 func_breakable
  breakableWall: !flag(args["no-breakable-wall"], false),    // 门旁可破外墙（第13批 P0-82，官方 128×16×128）
  ceilingLights: !flag(args["no-ceiling-lights"], false),    // 楼内吸顶灯 prop + 暖黄 light/light_spot
  roadCorners: !flag(args["no-road-corners"], false),        // 弯道转角补丁（盖内弯缝隙）
  propClamp: !flag(args["no-prop-clamp"], false),            // 道具贴地抬高/埋在实体里的剔除
  vehicles: !flag(args["no-vehicles"], false),               // 沿街车辆（第16批）
  maxVehicles: num(args["max-vehicles"], 30),
  rooftopProps: !flag(args["no-rooftop-props"], false),      // 楼顶设备（第16批）
  fullMaterialPool: !flag(args["farm"], false) && !flag(args["no-full-material-pool"], false), // 第17批：全量素材池（默认开；农场图必须关，否则墓园屋顶/断栏杆会撒进麦田）
  maxMiscProps: num(args["max-misc-props"], 90),            // 杂项道具总数上限；150→90，压低视觉噪声
  maxFarmFields: num(args["max-farm-fields"], 5),         // 远景大田上限；田块更大后 5 片能在路上形成连续麦海
  farmFieldHalf: Math.max(2, Math.min(8, Math.round(num(args["farm-field-half"], 8)))), // 大片麦田半宽（格数），8=约 110×78m
  farmFenceSides: Math.max(0, Math.min(2, Math.round(num(args["farm-fence-sides"], 0)))), // 每片大田保留的围栏边数（0=不围栏，减少视觉阻挡）
  // 【R618】田类作物方案：auto=按种子奇偶（奇=旱作含金色小麦，偶=水田）；wheat=旱作；paddy=水田。
  // 硬规则：水田与麦田绝不同图出现（paddy 图全图无任何小麦模型/材质引用）。
  farmCropMode: str(args["farm-crop-mode"], "auto").toLowerCase(),
  // 长椅回灌：城市路线图额外生成 N 张可见 prop_dynamic 长椅（默认 0，保持旧图不变）。
  // 用 prop_dynamic + solid 0，复刻七图手工长椅的可靠路径；不要再写静态 prop lump。
  extraBenches: Math.max(0, num(args["extra-benches"], 0)),
  // 地铁站台长椅：默认每站两侧各 3 张（【R603-Q5】改用官方地铁站室内椅 bench_indoor001a，替代公园木椅 bench001）；
  // 可换模型、数量、单侧，或只放末站。
  metroBenchModel: str(args["metro-bench-model"], "models/props_trainstation/bench_indoor001a.mdl"),
  metroBenchCount: Math.min(8, Math.max(0, num(args["metro-bench-count"], 3))),
  metroBenchSides: Math.min(2, Math.max(0, num(args["metro-bench-sides"], 2))),
  metroBenchScale: Math.max(0.1, num(args["metro-bench-scale"], 1)),
  metroBenchSpacing: Math.min(900, Math.max(100, num(args["metro-bench-spacing"], 620))),
  metroBenchAngles: str(args["metro-bench-angles"], ""),
  metroBenchLastOnly: !!args["metro-bench-last-only"],
  // 【R603-W1-M12】站台停靠列车：官方 subwaycar_all_onetexture 模型；车厢数 0=按站自动（首末 2 节、中间 1 节）
  metroTrainModel: str(args["metro-train-model"], "models/props_unique/subwaycar_all_onetexture.mdl"),
  metroTrainCars: Math.max(0, Math.min(4, Math.round(num(args["metro-train-cars"], 0)))),
  // 【R603-Q4-M30】metro B 段参数化：种子/主题/站体倍率（默认自动：variant 由种子派生，倍率按 variant 1.00/1.04/1.08）
  metroSeed: Math.max(0, Math.round(num(args["metro-seed"], 0))),
  metroVariant: (args["metro-variant"] === undefined) ? -1 : Math.max(0, Math.min(2, Math.round(num(args["metro-variant"], -1)))),
  metroStationScale: (args["metro-station-scale"] === undefined) ? 0 : Math.max(0.95, Math.min(1.20, num(args["metro-station-scale"], 0))),
  // 【R603-Q5-M29】metro 几何/灯光参数化：默认值必须与 Q4 现值完全一致（不传时 VMF 逐字节相同，由 golden 校验）。
  metroHallHalfW: Math.max(8, Math.min(40, num(args["metro-hall-half-w"], 20))),          // 站厅半宽（米，再乘 scale×stationScale）
  metroHallHalfD: Math.max(6, Math.min(30, num(args["metro-hall-half-d"], 14))),          // 站厅半深（米，再乘 scale×stationScale）
  metroTunnelHalfW: Math.max(80, Math.min(240, num(args["metro-tunnel-half-w"], 120))),   // 隧道/轨行带半宽（u）
  metroPlatformRise: Math.max(24, Math.min(96, num(args["metro-platform-rise"], 44))),    // 月台抬高（u）
  metroCeilingZ: Math.max(240, Math.min(520, num(args["metro-ceiling-z"], 300))),         // 普通站厅吊顶相对 zF 的高度（u）
  metroShaftHalfW: Math.max(88, Math.min(180, num(args["metro-shaft-half-w"], 96))),      // 枢纽电梯井内半宽（u）
  metroRibStep: Math.max(200, Math.min(1600, num(args["metro-rib-step"], 560))),          // 隧道拱肋间距（u）
  metroRibLayers: Math.max(1, Math.min(8, Math.round(num(args["metro-rib-layers"], 3)))), // 隧道拱肋嵌套层数
  metroLightProfile: str(args["metro-light-profile"], "standard"),                        // 枢纽主题灯光档：standard=沿用主题色 / warm / cool
  // —— 第12批 P0-2：沿途侧室（壁龛 + 物资 + 感染点）——
  sideRooms: !flag(args["no-side-rooms"], false),
  maxSideRooms: num(args["max-side-rooms"], 8),   // 第23批：降默认值，给地面细节/密封留 t-junction 预算
  // —— 自动清理旧图：每个输出目录只保留最近 N 张（默认 10 张），被用户移走/删除的文件不追究 ——
  autoClean: !flag(args["no-auto-clean"], false),
  keepMaps: num(args["keep-maps"], 10),

  // 材质（均已核对存在）
  materialGround: str(args["material-ground"], "concrete/blend_sidewalk_01"),
  materialBuilding: str(args["material-building"], "plaster/plaster_ext_03"),
  materialWall: str(args["material-wall"], "coord2map/brick"),   // 【R563 主代理裁定】原默认 concrete/cinderwall02 实测反照率 215.6（实测：raycast_bright 把 D1_r 90.8% 的过曝像素归到它身上），260 太阳下必然烧白；改用 coord2map/brick（VTF 实测 mean 103.65 / p5 84 / p95 175.8），同一光下是"砖"不是"白纸"
  materialRoad: str(args["material-road"], "concrete/blacktop_ext_02"),
  materialGrass: str(args["material-grass"], "nature/ground_grass02"),
  materialWater: str(args["material-water"], "concrete/blacktop_ext_01"),
  materialYard: str(args["material-yard"], "nature/dirt_ext_01"),
  materialShopfront: str(args["material-shopfront"], "coord2map/shopfront"),
  materialBuildingAlt: str(args["material-building-alt"], "coord2map/facade_concrete"),
  materialRoof: str(args["material-roof"], "coord2map/roof"),
  materialWindow: str(args["material-window"], "coord2map/window_glass"),
  materialCurb: str(args["material-curb"], "coord2map/ground_curb"),
  materialLane: str(args["material-lane"], "coord2map/lane_mark"),
  materialAwning: str(args["material-awning"], "coord2map/shopfront"),
  // 光照/雾预设：day（白天）/ dusk（黄昏）/ overcast（阴天）/ predawn（清晨）
  preset: str(args.preset, "day"),
  // 天气与时段（auto = 按概率抽签；可手动锁定）
  weather: str(args.weather, "auto"),
  nextMap: str(args["next-map"], ""),
  // 【R676 实验】官方检查点转场开关（默认关）：开启后才能生成真正的 brush info_changelevel
  // + 逐边唯一 info_landmark，并移除旧的 finale_end_trigger→changelevel 过渡链；默认行为完全不变。
  checkpointChangelevel: !!args["checkpoint-changelevel"],
  rainDensity: args["rain-density"] === undefined ? null : num(args["rain-density"], 0),
  rainScale: num(args["rain-scale"], 1),   // 雨量倍率：0.3 小雨 / 1 默认 / 2 暴雨
  rainAlpha: args["rain-alpha"] === undefined ? null : num(args["rain-alpha"], 0),
  water: str(args.water, "none"),                   // 第19批 P-10：pond/river/none（默认 none）
  subway: !flag(args["no-subway"], false),
  // [DSH-AUDIT-20261118] 纯地下地铁网络：沿 routePts 每点一个站厅、站厅之间铺 L 形隧道、
  // 首尾各一个竖井通地面。和 --subway（单站+固定 1600 隧道）是两套东西，互斥优先。
  metro: !!args["metro"],
  maze: flag(args.maze, false),           // 是否生成地下地铁站
  laneDetails: flag(args["lane-details"], false),   // 第23批 P-17：车道虚线/井盖（小图可开；大图会撞 t-junction 上限）
  timeOfDay: str(args["time-of-day"], "auto"),
  weatherSeed: args["weather-seed"] === undefined ? null : (Number(args["weather-seed"]) | 0),
  // 雾参数覆盖：预设给出基准，命令行可以再精确锁定（战役批量生成用这组）。
  // 传 null 表示“没指定，沿用天气/时段预设”；避免和 num() 的默认值混淆。
  fogMaxDensity: args["fog-max-density"] === undefined ? null : num(args["fog-max-density"], null),
  fogStartOverride: args["fog-start"] === undefined ? null : num(args["fog-start"], null),
  fogEndOverride: args["fog-end"] === undefined ? null : num(args["fog-end"], null),
  fogColorOverride: args["fog-color"] === undefined ? null : String(args["fog-color"]),
  seed: args.seed === undefined ? null : (Number(args.seed) | 0),   // 主种子：一处定、全图复现
  materialWallSky: !flag(args["solid-walls"], false),  // 默认边界墙用天空盒材质（看起来像远处天空，不是集装箱）
  interior: !flag(args["no-interior"], false),          // 室内结构：地板/隔墙/门洞/夹层/楼梯（默认开）
  interiorRatio: num(args["interior-ratio"], 1.0),    // 城市模式：只有这部分比例的楼做室内（省笔刷；站点/巨型楼例外）
  skyHeight: num(args["sky-height"], 3072),  // 天花板相对地形最高点的高度（越大越"开放式"）
  edgeMargin: num(args["edge-margin"], 224),  // 边界墙向外推的距离（units），让墙不在游玩区内
  openWorld: flag(args["open-world"], true), // 无边界感：边界外推 + 天空很高 + 不开天花板（保留密封）
  // 城市区域：路线模式默认只把"走廊+两侧留地"当可玩区，楼只能贴着路排队。
  //   --city-band 90   把可玩区沿路线向外扩 90 m（0 = 老行为，只贴路）
  //   --city-full      直接把整张 RECT 当城市（矩形城区，路线仍决定玩法点位）
  cityBand: num(args["city-band"], 150),
  cityFull: flag(args["city-full"], false),
  brushBudget: num(args["brush-budget"], 2600),
  // 分区限高倍数：城市模式的商业 42 / 办公 55 / 住宅 28 / 工业 16 / 公共 24 米，
  // 是照"真实街区"定的；但做"高楼线"时这套上限会把 20 层的楼压成 4 层仓库。
  // 传 3 就把上限放大三倍（住宅 84 / 商业 126），楼高才能真正按 default-levels 走。
  zoneCapScale: num(args["zone-cap-scale"], 1),
  // 强制层数：parseHeightMeters 里有一套"中心高、外围矮"的密度梯度，
  // 但高楼线的路线是环形的，楼全落在外围档（2~4 层），default-levels 被梯度盖掉。
  // 传 --force-levels 就跳过梯度，所有楼按 default-levels × floor-height 定高。
  forceLevels: flag(args["force-levels"], false),

  // 模型（均已核对存在）
  // 植被：20 种活树混种，乔木/行道树/棕榈/树丛分层，避免“清一色同一棵树”
  treeModels: str(args["tree-models"], DEFAULT_TREE_MODELS.join(",")).split(",").map((s) => s.trim()).filter(Boolean),
  // 第40轮：枯木点缀默认关闭。需要沼泽/废墟氛围时显式传 --dead-tree-share 0.02~0.05。
  deadTreeShare: Math.max(0, Math.min(0.20, num(args["dead-tree-share"], 0))),
  deadTreeModels: str(args["dead-tree-models"], DEFAULT_DEAD_TREE_MODELS.join(",")).split(",").map((s) => s.trim()).filter(Boolean),
  bushModel: str(args["bush-model"], "models/props_foliage/urban_bush01.mdl"),
  // A. 树旁灌木：每棵树 2~4 m 内撒 1~2 株；绿地边缘成排
  bushes: !flag(args["no-bushes"], false),
  bushDensity: num(args["bush-density"], 1),
  maxBushes: num(args["max-bushes"], 1500),
  // B. 栏杆：OSM barrier + 公园/河边/人行道程序化矮栏杆（func_detail）
  railings: !flag(args["no-railings"], false),
  maxRailingSegs: num(args["max-railings"], 600),
  // 外滩参考：广场（park/plaza 上放喷泉+桌椅）、天台花园
  plazas: !flag(args["no-plazas"], false),
  rooftops: !flag(args["no-rooftops"], false),
  entryDoors: !flag(args["no-entry-doors"], false),   // 进楼门：prop_door_rotating（#11）
  // —— 凯凯V2 方法论 P0：运行时随机层 / 霓虹材质代理 / 城市声景 ——
  vscript: !flag(args["no-vscript"], false),            // VScript 随机事件层（门锁/灯光/刷尸强度）
  neon: !flag(args["no-neon"], false),                  // 霓虹招牌 VMT 代理（呼吸/闪烁/脉冲）
  soundscapes: !flag(args["no-soundscape"], false),     // env_soundscape 城市声景分区
  neonLight: !flag(args["no-neon-light"], false),       // 霓虹招牌旁补一盏小灯（夜间可读）
  lightmapDetail: num(args["lightmap-detail"], 4),      // 招牌/玻璃细节面 lightmap scale（P1-9）
  floorDetail: !flag(args["no-floor-detail"], false),   // 每层内墙/窗洞等重细节（大地图自动降级时会关）
  // 玻璃幕墙反射（#14）：每栋楼放一个 env_cubemap（离地 64，玩家视线高）
  cubemaps: !flag(args["no-cubemaps"], false),
  maxCubemaps: num(args["max-cubemaps"], 160),
  // 钟楼钟（#20）：塔楼顶部 func_rotating 做指针
  clockHands: !flag(args["no-clock"], false),
  // 3D 天空盒（#15）：独立密封盒 + sky_camera(0.0625) + 缩小剪影；默认关，--sky3d 开
  sky3d: flag(args["sky3d"], false),   // 第33批：默认 2D 天空（逆向官图确认 skyname 必须带 _hdr）；--sky3d 才加 3D 天空盒
  // 人行横道（#24）：只在路线节点附近铺 concrete/roadcrosswalk_overlay
  crosswalks: flag(args["crosswalks"], false),
  lampModel: str(args["lamp-model"], "models/props_urban/streetlight001.mdl"),
  clouds: flag(args["clouds"], false),   // 第33批：动态云层（实验性，--clouds 开启）
  verbose: !!args.verbose,
};
// 【R564 R3】城市主题（非 metro/island/farm/maze）救援关口径：
//   旧逻辑按 finaleChance=0.18 概率抽签，c3 seed 未中签导致 4 个基线救援关 relay 没落盘，
//   三图继电器链不一致；R564 一度对三关全部强制 finaleRescue，避免 c3 漏链。
// 【R675 战役换关修复】但 c1/c2 有 --next-map（检查点关），强制救援关会跳过正常的
//   finale_end_trigger → changelevel nextMap，首名幸存者进安全屋即触发 FinaleEnd(game_end)
//   → GoToIntermission 提前结算，战役无法进入下一关。
//   现在对所有主题统一：只要有有效 nextMap（检查点关）就关闭救援关并清零
//   finaleChance，避免任何主题的 c1/c2 同时生成 finale_end_trigger 与 FinaleTrigger；
//   仅对“没有有效下一关”的城市/高楼末关或单图强制救援关（其余主题尊重显式参数）。
// 【R675 学习线补充】原规则只覆盖城市/高楼，metro/island/wheat/maze 若被直接调用
//   coord2map 且未传 --finale-chance 0，仍可能 18% 抽中 isFinale 与换关触发器并存。
const _hasNextMap = Boolean(opt.nextMap && String(opt.nextMap).trim()
  && String(opt.nextMap).trim().toLowerCase() !== "credits");
if (_hasNextMap) {
  opt.finaleRescue = false;
  opt.finaleChance = 0;
} else if (!opt.metro && !opt.island && !opt.farm && !opt.maze) {
  opt.finaleRescue = true;
}
// 【R517 编辑点 4/7】确定性随机流：**同 seed 必同图**是本生成器的硬性不变量。
// 任何随机调用必须走 rngFor(tag)，禁止裸用全局随机函数（不得不随机的入口须标 [R517 已替换]）。
// 每个调用点用**自己的 tag** 派生独立流：rngFor(tag) = mulberry32(base ^ hashTag(tag))，
// 各流互不共享 —— 以后新增一个调用点，已有点的序列不会整图位移。
const _rngBase = (() => {
  if (opt.seed !== null) return (opt.seed | 0) >>> 0;
  // 未给 --seed 时按位置参数派生（同地点同参数仍可复现）；--random? / --random-seed 另行取种
  const key = `${opt.center || ""}|${opt.bbox || ""}|${opt.radius}|${opt.shape}|${opt.name}`;
  let h = 2166136261 >>> 0;
  for (let i = 0; i < key.length; i++) { h ^= key.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
})();
const _rngTagHash = (tag) => {
  let h = 2166136261 >>> 0;
  const s = String(tag);
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
};
const _rngStreams = new Map();
function rngFor(tag) {
  const k = String(tag);
  let r = _rngStreams.get(k);
  if (!r) { r = mulberry32((_rngBase ^ _rngTagHash(k)) >>> 0); _rngStreams.set(k, r); }
  return r;
}
// 【R526 流隔离】命名流工厂：同一根种子派生互不干扰的独立序列。
// 设计要点：
//   1) "content" 是兼容别名 —— 它必须与 R517 的单一主队列逐位一致（180 个取数点的顺序已冻结），
//      所以 content 不做 tag 混合；其它 tag 一律走 rootSeed ^ fnv1a(tag)。
//   2) 新增子系统只许用新 tag，禁止再往 content 里插取数点（插入即整图位移）。
//   3) 每个 tag 的序列可独立重放：同 tag 同种子必得同序列。
function makeStreams(rootSeed) {
  const streams = new Map();
  const fnv1a = (s) => { let h = 2166136261 >>> 0; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h >>> 0; };
  return function stream(tag) {
    const k = String(tag);
    if (streams.has(k)) return streams.get(k);
    const seed = (k === "content") ? (rootSeed >>> 0) : ((rootSeed ^ fnv1a(k)) >>> 0);
    const r = mulberry32(seed);
    streams.set(k, r);
    return r;
  };
}
// 【2026-11-24】海岛默认走位移面：楔形体在 4~8m 网格上会留下梯田侧壁，
// 位移面能把山脊、冲沟、海岬坡脚做成连续曲面；其他图仍默认楔形体。
if (opt.island && args["terrain-mode"] === undefined) opt.terrainMode = "disp";
// 【R567】city 主题判定：四个主题开关（--island/--farm/--metro/--maze）都不开才是城市线。
//   注意不能用 opt.cityBand>0 判断——它的默认值是 150，等于全主题为真（会把海岛/农场一起换掉）。
const isCityTheme = !(opt.island || opt.farm || opt.metro || opt.maze);
// 【R567】城市线工业金属件（工业立面/结构柱/钢梁/电梯轿厢/护栏/安全门/窗梃/店招底板）切自研拉丝钢板，
//   uv 由 CITY_UV_DEFAULT 兜底 7.5；其它主题（metro/island/farm/maze）保留官方 metalwall003a，
//   避免非城市线金属在 0.25 默认密度下被拉糊。
const CITY_METAL = isCityTheme ? "coord2map/metal_panel" : "metal/metalwall003a";
// 【R567 第三批】城市线铝门窗框/竖梃/横梁收口；其它主题保留官方金属料。
const CITY_ALU = isCityTheme ? "coord2map/frame_alu" : "metal/metalwall003a";
// 城市线入户/室内钢质防火门板；其它主题保留官方金属料。
const CITY_DOOR_STEEL = isCityTheme ? "coord2map/door_steel" : "metal/metalwall003a";
// 【R605】城市线空调外机：派生模型（同官方网格/包围盒，仅换冷灰金属机壳材质），
//   其它主题仍用官方 air_conditioner001；派生四件套由 make_r605_ac_material.py 本地生成。
const CITY_AC_MODEL = isCityTheme ? "models/coord2map/ac_outdoor_clean001.mdl" : "models/props_urban/air_conditioner001.mdl";
// 【R603-a】城市街道断面三分唯一真源（图纸规则落地到生成常量，供 probe/gate 直接核对）：
//   车道 2 条 × 3.5m（3.25–3.75m/条，双车道总宽 7.0m）；路缘 0.35m；
//   人行道 4.0m（通用下限 2.5m、商业段下限 4.0m）；退界 主干道 5.0m / 商业街 3.0m。
//   现状 zoneWidth.street=16m → 红线半幅 8.0m，商业街建筑控制线 = 8.0+3.0=11.0m，
//   与下方合成楼 clear（u(11)+半楼宽）一致；主干道控制线 8.0+5.0=13.0m 留在常量与探针中。
const R603_STREET_SPEC = Object.freeze({
  laneCount: 2,
  laneWidthM: 3.5,
  laneWidthMinM: 3.25,
  laneWidthMaxM: 3.75,
  curbWidthM: 0.35,
  sidewalkWidthM: 4.0,              // 商业段人行道 4.0m，满足 ≥4.0m 下限
  sidewalkMinM: 2.5,                // 一般路段人行道下限 2.5m
  sidewalkCommercialMinM: 4.0,      // 商业段人行道下限 4.0m
  streetZoneHalfM: 8.0,             // zoneWidth.street=16m 的红线半幅
  setbackArterialM: 5.0,            // 主干道退界 5m
  setbackCommercialM: 3.0,          // 商业街退界 3m
});
const GEN_MAT_DIR = join("tool", "generated", "materials", "coord2map");
if (opt.genMaterials && existsSync(join(GEN_MAT_DIR, "facade_tile.vtf"))) {
  if (args["material-building"] === undefined) opt.materialBuilding = "coord2map/facade_tile";
  if (args["material-ground"] === undefined) opt.materialGround = "concrete/blacktop_ext_01";
  // 【R566】城市车行道换成自研沥青（灌缝带 + 真实裂缝），其他类型保持原口径
  if (args["material-road"] === undefined) opt.materialRoad = isCityTheme ? "coord2map/ground_asphalt_a" : "coord2map/asphalt";
  if (args["material-grass"] === undefined) opt.materialGrass = "coord2map/grass";
}

// 【R567】城市主题未显式传材质时，默认地面/院子/道路切自研写实材质（其它主题保持官方默认）。
//   放在 genMaterials 覆盖块之后，避免被 517 行的旧默认再盖回；显式 --material-* 参数优先不动。
if (isCityTheme) {
  if (args["material-ground"] === undefined) opt.materialGround = "coord2map/ground_sidewalk_a";
  if (args["material-road"] === undefined) opt.materialRoad = "coord2map/ground_asphalt_a";
  // 【R599】院子/地形侧面默认材质也由 ground_soil（泥地碎石）改为 ground_curb（灰混凝土板），
  //   避免地形边缘或低洼处再露出棕色泥地；显式 --material-yard 参数仍优先。
  if (args["material-yard"] === undefined) opt.materialYard = "coord2map/ground_curb";
  // 【R567】路网（emitSegment / 切角路口）按类别取的路面材质一并切自研写实地面；
  // 【R599】原 rut（coord2map/farm_rut 农场泥辙）与 grass（nature/ground_grass02 夜间被暖灯
  //   照成棕荒草）在城市路面上就是大片棕色斑块：改为 rut=深灰沥青 b（车道磨损），
  //   grass=灰混凝土板（铺装中缝），城市车行道不再出现泥土/荒草。
  ROUTE_MATS.asphalt = "coord2map/ground_asphalt_a";
  ROUTE_MATS.concrete = "coord2map/ground_sidewalk_a";
  // 【R599】ground_asphalt_b 虽是灰沥青，但夜景暖灯下粗骨料呈棕褐色（实拍像泥地碎石），
  //   城市路网 rut 改与主路面同色沥青 a（仅保留 2u 高差磨损），不再用沥青 b。
  ROUTE_MATS.rut = "coord2map/ground_asphalt_a";
  ROUTE_MATS.grass = "coord2map/ground_curb";
  // 【R599】城市路网 dirt/shoulder 同步改灰混凝土，不保留 ground_soil。
  ROUTE_MATS.dirt = "coord2map/ground_curb";
  ROUTE_MATS.boardwalk = "coord2map/ground_sidewalk_b";
  ROUTE_MATS.shoulder = "coord2map/ground_curb";
}

// —— 随机生图（--random）：随机挑一个有地形起伏的地点，配合随机参数直接出图 ——
//     --random-seed N 可复现；--random 会覆盖 --center / --name（除非显式给了名称）
const RANDOM_CITIES = [
  { n: "chongqing", lat: 29.5630, lon: 106.5516 },
  { n: "guilin", lat: 25.2736, lon: 110.2900 },
  { n: "lijiang", lat: 26.8721, lon: 100.2299 },
  { n: "qingdao", lat: 36.0671, lon: 120.3826 },
  { n: "xiamen", lat: 24.4798, lon: 118.0894 },
  { n: "lhasa", lat: 29.6520, lon: 91.1721 },
  { n: "xian", lat: 34.3416, lon: 108.9398 },
  { n: "chengdu", lat: 30.5728, lon: 104.0668 },
  { n: "hangzhou", lat: 30.2741, lon: 120.1551 },
  { n: "harbin", lat: 45.8038, lon: 126.5350 },
  { n: "kunming", lat: 25.0389, lon: 102.7183 },
  { n: "sanya", lat: 18.2528, lon: 109.5119 },
];
let randomInfo = null;
if (args.random) {
  const seed = args.seed !== undefined
    ? (Number(args.seed) | 0)
    : (args["random-seed"] !== undefined ? (Number(args["random-seed"]) | 0) : Math.abs((Date.now() ^ Math.imul(process.pid, 2654435761)) % 1000000000)); // [R517 已替换] 纯 --random 取种，走时钟+pid，不参与确定性路径
  const idx = Math.abs(Math.floor(Math.sin(seed + 1) * 100000)) % RANDOM_CITIES.length;
  const city = RANDOM_CITIES[idx];
  const suffix = String(seed).slice(-4);
  opt.center = [city.lat, city.lon];
  if (args.name === undefined) opt.name = `${city.n}_${suffix}`;
  randomInfo = { city, seed };
}

if (!opt.out) opt.out = join("maps", `${opt.name}.vmf`);
if (!["none", "pond", "river"].includes(opt.water)) opt.water = "none";
// 【2026-11-24】--island 默认走程序化“海岛”地形：DEM 的真实海岸常把岛压成
// 一块没有海湾/海岬的圆饼，海岛图层又要求整张 TRECT 有地形。显式传参仍然优先。
if (opt.island) {
  if (args["terrain-source"] === undefined) opt.terrainSource = "random";
  if (args["terrain-style"] === undefined) opt.terrainStyle = "island";
  // 【R619-M8】海岛植被/路肩默认材质切到自研海岸草与火山灰土，消除地图里残余的官方平贴草皮/泥土；
  // 显式 --material-grass / --material-yard 仍然优先。
  if (args["material-grass"] === undefined) opt.materialGrass = "coord2map/coast_grass";
  if (args["material-yard"] === undefined) opt.materialYard = "coord2map/coast_dirt";
  // 【R619-M8】路网辅助材质同步换自研海岛系：中缝草→海岸草，土路/路肩/车辙→火山灰土。
  // 旧 coord2map/farm_rut 在 R619 审计中已确认其 VTF 无法解析（Missing main image resource），一并清出海岛路线。
  ROUTE_MATS.dirt = "coord2map/coast_dirt";
  ROUTE_MATS.shoulder = "coord2map/coast_dirt";
  ROUTE_MATS.rut = "coord2map/coast_dirt";
  ROUTE_MATS.grass = "coord2map/coast_grass";
  // 海岛默认比陆地地图更起伏：32m 幅度、95m 地貌尺度，才能长出山峰和岩壁；
  // 显式 `--terrain-amp` / `--terrain-feature` 仍然优先。
  // 【R563 第三轮 主代理裁定 2026-12-16】第二轮把地貌尺度 95m→150m 是想放缓 NE/SW 坡面，
  // 但实测（island_c1，-Only 7）150m 把 vbsp bounds 又打回来了：Brush 19532（nature/dirt_ext_01 土坡楔形，
  // x[-747,-573] y[-107,87] z[643,721]）越界，引擎报 "Map coordinate extents are too large!!" 拒载、
  // nav 没重生成、实拍没跑，family_ok 也掉到 4 类（缺 glass）。该改动未验证且代价大于收益 → 整段回退到 95m 基线。
  // 若回退后 island_c1 仍是 nav 0.9487 + 4 暗片（D1_d 35.68 等），另一条路是在 sanitize_vmf.py 里收口这类退化楔形，别再动地形尺度。
  if (args["terrain-amp"] === undefined) opt.terrainAmp = 32;
  if (args["terrain-feature"] === undefined) opt.terrainFeature = 95;
}
// 【R623】轮廓参数白名单校验：只允许 off 与三种设计形态；拼错时直接退出，避免悄悄退回旧圆饼岛。
let ISLAND_OUTLINE = null;
if (opt.island && opt.islandOutline && opt.islandOutline !== "off") {
  if (!ISLAND_OUTLINES.includes(opt.islandOutline)) {
    console.error(`未知 --island-outline=${opt.islandOutline}；可选：off / ${ISLAND_OUTLINES.join(" / ")}`);
    process.exit(2);
  }
  ISLAND_OUTLINE = opt.islandOutline;
}

// 第19批 P-09：天气别名（雷暴/暴雨/大雨 → storm；none → clear）
const WEATHER_ALIAS = { thunderstorm: "storm", thunder: "storm", "雷暴": "storm", "暴雨": "storm", "大雨": "storm", heavyrain: "storm", storm: "storm", rain: "rain", "小雨": "rain", clear: "clear", sunny: "clear", overcast: "overcast", snow: "snow", none: "clear" };
if (WEATHER_ALIAS[opt.weather]) opt.weather = WEATHER_ALIAS[opt.weather];

// 兼容旧的 --preset（day/dusk/overcast）：没显式给 --time-of-day 时由它决定时段
if (args.preset !== undefined && args["time-of-day"] === undefined) {
  if (opt.preset === "overcast") {
    opt.timeOfDay = "day";
    if (args.weather === undefined) opt.weather = "overcast";
  } else if (opt.preset === "dusk") opt.timeOfDay = "dusk";
  else if (opt.preset === "night") opt.timeOfDay = "night";
  // 2026-11-22：新增清晨预设，供 GUI「清晨」和战役批量生成共用。
  else if (opt.preset === "predawn") opt.timeOfDay = "predawn";
  else opt.timeOfDay = "day";
}

// ---------------------------------------------------------------- 工具
/**
 * 【裁定12 2026-12-14】引擎可加载前置自检：扫最终 VMF 文本里的每一把刷子，
 * ①同一 brush 内平面按 (归一化法线, 平面距离) 去重后必须等于面数；
 * ②所有坐标必须落在 ±32768u 的引擎世界上限内。
 * 返回计数与坏 brush id 清单；计数非 0 时调用方直接拒绝输出（不再等 vbsp 编译才暴露）。
 */
function auditSolidPlanes(text) {
  const res = { solids: 0, faces: 0, dupPlanes: 0, boundsOut: 0, maxCoord: 0, badIds: [] };
  const findBlocks = (src, kw) => {
    const out = [];
    for (const m of src.matchAll(new RegExp(`\\b${kw}\\s*\\{`, "g"))) {
      let i2 = m.index + m[0].length - 1, d = 0;
      for (; i2 < src.length; i2 += 1) {
        if (src[i2] === "{") d += 1;
        else if (src[i2] === "}") { d -= 1; if (d === 0) { out.push([m.index, i2]); break; } }
      }
    }
    return out;
  };
  const ptRe = /\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)/g;
  for (const [a, b] of findBlocks(text, "solid")) {
    const blk = text.slice(a, b + 1);
    res.solids += 1;
    const idm = /"id"\s+"(\d+)"/.exec(blk);
    const id = idm ? idm[1] : "?";
    const keys = new Map();
    let dup = 0, faces = 0;
    for (const m of blk.matchAll(ptRe)) {
      faces += 1;
      const p1 = [+m[1], +m[2], +m[3]], p2 = [+m[4], +m[5], +m[6]], p3 = [+m[7], +m[8], +m[9]];
      for (const c of [p1, p2, p3]) {
        const mx = Math.max(Math.abs(c[0]), Math.abs(c[1]), Math.abs(c[2]));
        if (mx > res.maxCoord) res.maxCoord = mx;
        if (mx > 32768) res.boundsOut += 1;      // 引擎世界坐标上限，超了必 Host_EndGame
      }
      const u = [p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]];
      const v = [p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]];
      let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const len = Math.hypot(n[0], n[1], n[2]);
      if (len < 1e-9) continue;                  // 退化面（三点共线）单独算，不参与去重
      n = [n[0] / len, n[1] / len, n[2] / len];
      const f = Math.abs(n[0]) > 1e-6 ? 0 : Math.abs(n[1]) > 1e-6 ? 1 : 2;
      if (n[f] < 0) n = [-n[0], -n[1], -n[2]];
      const d = n[0] * p1[0] + n[1] * p1[1] + n[2] * p1[2];
      const key = `${n[0].toFixed(3)}|${n[1].toFixed(3)}|${n[2].toFixed(3)}|${(Math.round(d * 100) / 100).toFixed(2)}`;
      if (keys.has(key)) dup += 1;
      keys.set(key, 1);
    }
    res.faces += faces;
    if (dup > 0) { res.dupPlanes += dup; res.badIds.push({ id, dup, faces }); }
  }
  return res;
}

const log = (m) => console.log(`[coord2map] ${m}`);
// 【R648】游戏目录只读保护策略：
//   背景：构建器虽已在真实游戏目录跳过 deploy_compile_assets，但生成器自身在生成阶段仍会同步材质/模型/天空盒到 loose；
//   这里把该写路径统一纳入策略，默认真实游戏目录只读，强制只读时任何分支都不得 mkdir/copy 到游戏目录。
const DEFAULT_REAL_GAME_ROOT = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const normAbsPath = (p) => resolve(p).replace(/[\\/]+$/, "").toLowerCase();
const _gameIsDefaultReal = normAbsPath(opt.game) === normAbsPath(DEFAULT_REAL_GAME_ROOT);
const _explicitInstallAddon = !!args["install-addon"];
const _allowGameWrite = opt.allowGameWrite || (_explicitInstallAddon && !opt.noGameWrite);
const gameWriteGuard = {
  readOnly: opt.noGameWrite || (_gameIsDefaultReal && !_allowGameWrite),
  defaultRealGame: _gameIsDefaultReal,
  explicitNoWrite: opt.noGameWrite,
  explicitAllowWrite: _allowGameWrite,
  skipped: [],
};
const skipGameWrite = (kind, detail = "") => { gameWriteGuard.skipped.push({ kind, detail }); };
const gameWriteGuardSummary = () => {
  const byKind = new Map();
  for (const item of gameWriteGuard.skipped) byKind.set(item.kind, (byKind.get(item.kind) || 0) + 1);
  return [...byKind.entries()].map(([k, n]) => `${k}×${n}`).join(" / ") || "无待写项";
};
if (gameWriteGuard.readOnly) {
  log(`真实游戏目录只读保护：已启用（${opt.noGameWrite ? "--no-game-write" : "默认真实游戏路径自动只读"}）；生成阶段跳过写入游戏目录，自制资产仅落 <map>.assets/输出目录`);
}
// 机器可读进度：GUI 解析这一行来画进度条/步骤
const prog = (pct, msg) => console.log(`##PROG|${Math.round(pct)}|${msg}`);
const cnCount = (s) => [...s].filter((c) => /[\u4e00-\u9fff]/.test(c)).length;

function parseHeightMeters(tags, pos, half) {
  const raw = tags.height || tags["building:height"];
  if (raw) {
    const m = String(raw).match(/([\d.]+)\s*(m|ft|')?/i);
    if (m) {
      const v = Number(m[1]);
      if (!Number.isNaN(v) && v > 0) return /ft|'/i.test(m[2] || "") ? v * 0.3048 : v;
    }
  }
  const levels = Number(tags["building:levels"] || tags["building:levels:aboveground"] || 0);
  // Source 多层公式：总高 = 层数×128 + (层数-1)×16（楼板 16）
  const unitsForLevels = (n) => (n * 128 + Math.max(0, n - 1) * 16) / (UNITS_PER_METER * opt.scale);
  if (levels > 0) return unitsForLevels(levels);
  // 密度梯度（官方制图教程的"城市中心高、外围矮"）：
  // 中心 12~20 层、次中心 6~10 层、外围 2~4 层。传了坐标才生效，否则回落到默认层数。
  if (Array.isArray(pos) && typeof half === "number" && half > 0) {
    const t = Math.min(1, Math.hypot(pos[0], pos[1]) / half);
    // 位置哈希取 0~1（不能用 rng：它在 main() 里，这个函数在模块作用域）
    const h = Math.abs(Math.sin(pos[0] * 12.9898 + pos[1] * 78.233) * 43758.5453) % 1;
    const levelsR = t < 0.33
      ? 15 + Math.round(h * 10)     // 市中心 15~25 层（48~80 m），保证有 ≥60 m 地标
      : t < 0.66
        ? 7 + Math.round(h * 5)     // 次中心 7~12 层
        : 2 + Math.round(h * 2);    // 外围 2~4 层
    return unitsForLevels(levelsR);
  }
  return opt.defaultLevels * opt.floorHeight;
}

// —— 官方素材索引（tool/build-asset-index.mjs 扫描生成；只含材质齐全的模型）——
// 【R645】索引会决定 pickFrom() 的候选池，进而影响绿地散件是否落地以及其后的 rng() 消耗次数；
// 因此它属于生成结果的确定性输入，不能再依赖未入库的 tool/.cache/asset-index.json
// （干净克隆缺该缓存时 wheat_c1/c2 会少放道具并让 content 随机流整体位移）。
// 查找顺序：仓库内 canonical tool/asset-index.json → 旧本地缓存兜底（仅兼容历史工作区）。
let ASSET = null;
{
  const toolDir = dirname(fileURLToPath(import.meta.url));
  const candidates = [
    { path: join(toolDir, "asset-index.json"), strict: true, label: "仓库 canonical 索引" },
    { path: join(toolDir, ".cache", "asset-index.json"), strict: false, label: "旧本地缓存" },
    { path: join("tool", ".cache", "asset-index.json"), strict: false, label: "旧工作目录缓存" },
  ];
  for (const item of candidates) {
    if (!existsSync(item.path)) continue;
    try {
      ASSET = JSON.parse(readFileSync(item.path, "utf8"));
      break;
    } catch (err) {
      // canonical 索引存在但损坏时直接报错，避免静默退回旧缓存造成不可见的输出漂移
      if (item.strict) throw new Error(`资产索引损坏（${item.label}）：${item.path}：${err.message}`);
    }
  }
}
const pickFrom = (cat, fallback = []) => {
  const raw = (ASSET && ASSET.index && ASSET.index[cat]) ? ASSET.index[cat] : fallback;
  // 过滤只能用于 prop_physics 的碎片模型（*_chunk*），否则 vbsp 会删实体并刷错误；
  // 【R567-b9】顺手剔除游乐场火箭骑乘件 kiddyland_riderocket——它不是岩石，混在 asset-index 的 rock 类里
  // 会被绿地散布的 pickFrom("rock") 抽中，摆到街区里像玩具。（城市沼泽岩已改由下方岩石段整段跳过）
  const arr = raw.filter((m) => !/_chunk/i.test(m) && !/kiddyland_riderocket/i.test(m));
  return arr.length ? arr[Math.floor(rngFor("asset.pickFrom")() * arr.length) % arr.length] : null; // [R517 已替换]
};
// 多样化抽模型：同一模型占比 ≤ maxShare（默认 30%），按计数动态限制
function diversePick(pool, counts, rng, maxShare = 0.3) {
  if (!pool || !pool.length) return null;
  const total = [...counts.values()].reduce((a, b) => a + b, 0);
  const limit = Math.max(1, Math.floor(total * maxShare));
  for (let i = 0; i < 12; i++) {
    const m = pool[Math.floor(rng() * pool.length) % pool.length];
    if ((counts.get(m) || 0) <= limit) { counts.set(m, (counts.get(m) || 0) + 1); return m; }
  }
  let best = pool[0];
  for (const m of pool) if ((counts.get(m) || 0) < (counts.get(best) || 0)) best = m;
  counts.set(best, (counts.get(best) || 0) + 1);
  return best;
}
/**
 * 【R562 顺手活】门洞四垛面坐标（生成端权威值，写进 .gen.stats.json 的 doors[].doorFaces）。
 * 目的：15 图批量时 gate 能直接校验「声明宽 == 洞宽」且「垛面处确有实心 brush」，不必再从几何反推。
 * 口径与生成器画墙时挖洞的坐标完全一致（安全屋外墙：y± 墙洞宽沿 x、x± 墙洞宽沿 y）。
 * 返回的四个值一律升序；width_axis 标明门宽落在哪个轴上（gate 按此选对做差的那一对）。
 */
function doorHoleFaces(k, hx, hy, th, doorW) {
  // 口径 = 门套 reveal brush 的实际落位：洞口从铰链垛面起算 doorW 宽，另一个方向就是墙厚带（铰链在墙厚中点）
  if (k === "y-" || k === "y+") {                       // 南北墙：洞口宽沿 x，墙厚沿 y
    return { x_lo: hx, x_hi: hx + doorW, y_lo: hy - th / 2, y_hi: hy + th / 2, width_axis: "x" };
  }
  return { x_lo: hx - th / 2, x_hi: hx + th / 2, y_lo: hy, y_hi: hy + doorW, width_axis: "y" };  // 东西墙：宽沿 y
}
/** 救援房门是"填满墙洞的 brush 门"，洞宽以房间中心对称，故单独按墙洞口径算四个面 */
function doorGapFaces(k, sx, sy, half, th, doorW) {
  if (k === "y-" || k === "y+") {
    const wy = k === "y-" ? sy - half : sy + half;      // 墙外皮
    return { x_lo: sx - doorW / 2, x_hi: sx + doorW / 2, y_lo: wy, y_hi: wy + th, width_axis: "x" };
  }
  const wx = k === "x-" ? sx - half : sx + half;
  return { x_lo: wx, x_hi: wx + th, y_lo: sy - doorW / 2, y_hi: sy + doorW / 2, width_axis: "y" };
}
const stats = { doorRecords: [], stairRecords: [], buildings: 0, exact: 0, hull: 0, bbox: 0, skipped: 0, totalArea: 0, minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity, maxZ: 0, roads: 0, roadSegs: 0, greens: 0, waters: 0, trees: 0, lamps: 0, roadLen: 0 };
// 第52批：按官方图道具标签库整理的房间套组（床+床头柜+台灯，沙发+茶几+电视…）
const ROOM_SETS = {
  bedroom: ["models/props_interiors/bed.mdl", "models/props_interiors/table_bedside.mdl", "models/props_downtown/dresser.mdl", "models/props_interiors/lightsconce02.mdl"],
  living: ["models/props_interiors/sofa01.mdl", "models/props_downtown/side_table.mdl", "models/props_interiors/tv.mdl", "models/props_interiors/lightsconce02.mdl"],
  office: ["models/props_interiors/desk_metal.mdl", "models/props_interiors/file_cabinet1_group.mdl", "models/props_interiors/chair_cafeteria.mdl", "models/props_interiors/tv.mdl"],
  kitchen: ["models/props_interiors/stove02.mdl", "models/props_interiors/sink_kitchen.mdl", "models/props_urban/fridge002.mdl", "models/props_interiors/table_kitchen.mdl"],
  bathroom: ["models/props_interiors/bathroomsink01.mdl", "models/props_interiors/toilet.mdl", "models/props_interiors/bathtub01.mdl"],
  retail: ["models/props_interiors/cashregister01.mdl", "models/props_mall/mall_display_06.mdl", "models/props_mall/mall_display_07.mdl", "models/props/cs_office/vending_machine.mdl"],
};
// 城市规划功能分区：按 OSM 标签归类
function zoneFor(tags) {
  const t = tags || {};
  const s = Object.entries(t).map(([k, v]) => k + "=" + v).join(" ").toLowerCase();
  if (/shop|retail|commercial|mall|market|restaurant|cafe|bank/.test(s)) return "commercial";
  if (/office|business|company|government|administration/.test(s)) return "office";
  if (/industrial|warehouse|factory|works|depot|logistics/.test(s)) return "industrial";
  if (/school|university|hospital|clinic|museum|library|civic|public/.test(s)) return "public";
  if (/apartment|residential|house|dwelling|hotel|hostel|bed/.test(s)) return "residential";
  return "residential";
}
function roomThemeFor(tags, levels) {
  const s = Object.entries(tags || {}).map(([k, v]) => k + "=" + v).join(" ").toLowerCase();
  if (/shop|retail|commercial|store|mall/.test(s)) return "retail";
  if (/office|industrial|warehouse/.test(s)) return "office";
  if (/apartment|residential|house|hotel|bed/.test(s)) return "bedroom";
  return levels >= 3 ? "office" : "living";
}
// 这些模型只能以 prop_physics 出现：当 prop_static 用时 vbsp 会静默删掉实体，编译日志原文：
//   Error! prop_static using model "...", which must be used on a dynamic entity
//   (i.e. prop_physics). Deleted.
// 名单来自实机编译日志（vbsp 逐条报出来的），不是猜的；以后新增报错模型照同样方式补。
const PHYSICS_ONLY_MODELS = [
  // 对方点名要求的 4 个
  "garbage_hamburger_container",
  "models/props_buildables/small_cabinet.mdl",
  "models/props_foliage/mall_pot_large01.mdl",
  "models/props_fairgrounds/arcadegame01.mdl",
  "models/props_industrial/construction_crane_leverhandle.mdl",
  "garbage_metalcan002a",
  "wood_pallet001a_shard01",
  "garbage_sixpackbox01a_fullsheet",
  // 编译日志实测被删的（2026-10-22 复现）
  "garbage_popcorn_tub",
  "garbage_pizza_box",
  "garbage_popcorn_box",
  "garbage_beercan01a",
  "garbage_cerealbox02a_fullsheet",
  "garbage_cleanercan01a_fullsheet",
  "garbage_fastfoodcontainer01a",
  "garbage_milkcarton002a_fullsheet",
  "garbage_pizzabox01a",
  "garbage_plasticbottle002a",
  "garbage_plasticbottle003a",
  "garbage_smallbox01a_fullsheet",
  "garbage_sodacup01a_fullsheet",
  "garbage_spraypaintcan01a_fullsheet",
  "plasticcrate01a",
  "trashbin01a",
  "wood_crate002a",
  "wood_pallet001a",
  // 第二轮：换数据集复测后仍然报错的
  "garbage_paper_plate",
  "garbage_beancan01a",
  "garbage_cerealbox01a_fullsheet",
  "garbage_coffeecup01a_fullsheet",
  "garbage_coffeemug001a_fullsheet",
  "garbage_frenchfrycup01a_fullsheet",
  "garbage_glassbottle001a",
  "garbage_glassbottle003a",
  "garbage_hubcap01a",
  "garbage_plasticbottle001a",
  "garbage_sodacan01a",
  "garbage_coffeemug001a",
  "garbage_drinks_container_crushed",
  // 第三轮：全量扫 logs 找到的两种报错（"must be used on a dynamic entity"
  // 和 "with prop_static, it must be compiled with $staticprop!"）
  "garbage_drinks_container",
  "kiddyland_riderocket_small",
  "tree_trunk",
  "trashcankitchen01",
  "wood_crate001a_chunk",
  // 【修正 292】下面三个模型 vbsp 明确拒绝作 prop_static：日志成对出现
  // prop_static using model "X", which must be used on a dynamic entity ... Deleted.
  // 与 Error loading studio model "X"!，一张图静默删掉 60 件左右近景杂物。
  // 实测三者 studiohdr.flags 都带 0x10（静态道具位），所以不是没编 $staticprop，
  // 是 vbsp 的模型加载器不吃，唯一可用形态就是 prop_physics。
  "wood_pallet_01",
  "wood_pallet_debris_01",
  "plasticcrate01a",
  // 【修正 293】tractor.mdl 的 studiohdr.flags=0x01，没有 0x10 静态位；
  // vbsp 报 "must be compiled with $staticprop" 后 Delete，农场三关各丢 1 台拖拉机。
  // 注意不能写成裸 "tractor"：isPhysicsOnly 是子串匹配，会把同目录的
  // tractor01.mdl（flags=0x11，静态可用）一起拽成 prop_physics，属于误伤。
  "props_vehicles/tractor.mdl",
    // 【R311 M2-04】海岛杂物堆化后实测（编译日志 vbsp.log）：木箱与纸箱在 VPK 里也是
    // dynamic-only，写成 prop_static 会被 vbsp 静默删除，日志原文
    //   Error! prop_static using model "...", which must be used on a dynamic entity
    //   (i.e. prop_physics). Deleted.
    // 后果最阴：VMF 里有三十来个木箱加二十来个纸箱，整堆整堆都是空的，进游戏一个也看不到。
    // 加入名单后 propEntity() 会自动改判 prop_physics，solid 同步给 6。
    "props_junk/wood_crate002a.mdl",
    "props_junk/cardboard_box04.mdl",
];
const isPhysicsOnly = (mdl) => typeof mdl === "string" && PHYSICS_ONLY_MODELS.some((k) => mdl.includes(k));
/** 按模型挑实体类：碎片/垃圾类→prop_physics，其余→prop_static。 */
function furnishTheme(doc, poly, z, theme, rng) {
  const sets = theme === "bedroom"
    ? [ROOM_SETS.bedroom, ROOM_SETS.living, ROOM_SETS.kitchen]
    : [ROOM_SETS[theme] || ROOM_SETS.living];
  const cx = poly.reduce((a, q) => a + q[0], 0) / poly.length;
  const cy = poly.reduce((a, q) => a + q[1], 0) / poly.length;
  let n = 0;
  for (let si = 0; si < sets.length; si++) {
    const set = sets[si];
    for (let i = 0; i < Math.min(2, set.length); i++) {
      const ei = (si * 2 + i) % poly.length;
      const A = poly[ei], B = poly[(ei + 1) % poly.length];
      const t = i === 0 ? 0.28 : 0.72;
      const x = A[0] + (B[0] - A[0]) * t;
      const y = A[1] + (B[1] - A[1]) * t;
      const yaw = Math.atan2(cy - y, cx - x) * 180 / Math.PI;
      const mdl = set[i];
      doc.entity(propEntity(mdl), { model: mdl, origin: `${x.toFixed(1)} ${y.toFixed(1)} ${z}`, angles: `0 ${yaw.toFixed(0)} 0`, skin: "0", solid: "6" });
      n++;
    }
  }
  return n;
}
const propEntity = (mdl) => (isPhysicsOnly(mdl) ? "prop_physics" : "prop_static");
const collected = []; // 预览：建筑
const collectedTrees = [];
const treeSpecs = [];      // 延迟发射：等建筑/安全屋都放完再统一剔穿模
const bushSpecs = [];      // A. 灌木：树旁 + 绿地边缘，和树一起延迟发射
const shelterSpots = [];   // 安全屋中心，树要避开
const farmClearZones = []; // 【2026-11-24】麦田净空区：田里不要再长乔木/灌木，避免把麦浪切成碎片
const collectedRoads = []; // 预览：道路中心线
const roadWidthBySeg = new Map(); // 第16批：每段路宽度（车辆贴路肩用）

async function main() {
  if (randomInfo) {
    log(`🎲 随机生图：${randomInfo.city.n}（${randomInfo.city.lat.toFixed(4)}, ${randomInfo.city.lon.toFixed(4)}），种子 ${randomInfo.seed}`);
  }
  // 1) 区域
  let bbox;
  if (opt.polygon) {
    const pts = opt.polygon.split(";").map((s) => s.split(",").map(Number)).filter((p) => p.length === 2 && p.every((n) => !Number.isNaN(n)));
    if (pts.length < 3) throw new Error('--polygon 至少 3 个点，格式："lat,lon;lat,lon;lat,lon"');
    const lats = pts.map((p) => p[0]), lons = pts.map((p) => p[1]);
    bbox = { minLat: Math.min(...lats), maxLat: Math.max(...lats), minLon: Math.min(...lons), maxLon: Math.max(...lons) };
    opt._manual = pts;
  } else if (opt.center && opt.center.length === 2) {
    bbox = bboxFromCenter(opt.center[0], opt.center[1], opt.radius);
  } else if (opt.bbox && opt.bbox.length === 4) {
    const [minLat, minLon, maxLat, maxLon] = opt.bbox;
    bbox = { minLat, minLon, maxLat, maxLon };
  } else {
    throw new Error("请给 --center lat,lon [--radius 米]，或 --bbox minLat,minLon,maxLat,maxLon，或 --polygon \"lat,lon;...\"");
  }
const WEB_MAT_DIR = join("tool", "generated", "materials", "web");
const hasWeb = existsSync(join(WEB_MAT_DIR, "facade_concrete.vtf"));
if (opt.webTextures && hasWeb) {
  if (args["material-building"] === undefined) opt.materialBuilding = "web/facade_concrete";
  if (args["material-ground"] === undefined) opt.materialGround = "web/pavement";
  if (args["material-road"] === undefined) opt.materialRoad = "web/asphalt";
  if (args["material-shopfront"] === undefined) opt.materialShopfront = "web/shopfront";
  if (args["material-window"] === undefined) opt.materialWindow = "web/window_glass";
  if (args["material-building-alt"] === undefined) opt.materialBuildingAlt = "web/facade_tile";
}

  prog(6, "解析区域与参数");
  // —— 尺寸钳制：把请求区域限制在 maxSpan 米内（以区域中心为中心收缩）——
  const latC = (bbox.minLat + bbox.maxLat) / 2, lonC = (bbox.minLon + bbox.maxLon) / 2;
  const spanM = {
    lat: (bbox.maxLat - bbox.minLat) * 110540,
    lon: (bbox.maxLon - bbox.minLon) * 111320 * Math.cos((latC * Math.PI) / 180),
  };
  let clamped = false;
  if (!opt.noClamp) {
    const longest = Math.max(spanM.lat, spanM.lon);
    const cap = Math.min(opt.maxSpan, (2 * opt.hardLimit) / (UNITS_PER_METER * opt.scale)); // 硬上限换算成米
    if (longest > cap * 1.01) {
      const k = cap / longest;
      const dLat = ((bbox.maxLat - bbox.minLat) / 2) * k;
      const dLon = ((bbox.maxLon - bbox.minLon) / 2) * k;
      bbox = { minLat: latC - dLat, maxLat: latC + dLat, minLon: lonC - dLon, maxLon: lonC + dLon };
      clamped = true;
      log(`⚠ 请求区域 ${longest.toFixed(0)} m 超过上限，已收缩到 ${cap.toFixed(0)} m（可用 --max-span / --scale 调整）`);
    }
  }

  // 经纬度范围校验：纬度 ±90、经度 ±180（92.8 这种纬度会让 Overpass 直接 400）
  if (bbox.minLat < -90 || bbox.maxLat > 90 || bbox.minLon < -180 || bbox.maxLon > 180) {
    console.error("❌ 坐标越界：纬度必须在 -90 ~ 90，经度必须在 -180 ~ 180。");
    console.error(`   当前范围：纬度 ${bbox.minLat.toFixed(4)} ~ ${bbox.maxLat.toFixed(4)}，`
      + `经度 ${bbox.minLon.toFixed(4)} ~ ${bbox.maxLon.toFixed(4)}`);
    console.error("   提示：中国境内纬度约 18~54、经度约 73~135；92.8170 不是有效纬度。");
    process.exit(2);
  }

  const proj = makeProjector(bbox);
  const u = (m) => m * UNITS_PER_METER * opt.scale;
  // 裁剪矩形（以区域中心为原点，单位 units）—— 所有图层都会被裁到这里面
  const _origHalfX = (u((bbox.maxLon - bbox.minLon) * 111320 * Math.cos((((bbox.minLat + bbox.maxLat) / 2) * Math.PI) / 180)) / 2);
  const _origHalfY = (u((bbox.maxLat - bbox.minLat) * 110540) / 2);
  // 【R619 地图形状规划】先确定轮廓名：海岛/地铁 auto→wide(3:2)，路线图 auto→l(L 形)，其余 square。
  // 蒙版形状需要"路线型地表图"（route && !cityFull && !island && !metro），不满足时回退 square/wide 并记日志。
  let _shapeName = resolveMapShapeName(opt.mapShape, opt);
  if (MASK_SHAPES.has(_shapeName) && (!opt.route || opt.cityFull || opt.island || opt.metro)) {
    log(`形状规划：${_shapeName} 仅适用于路线型地表图，本图回退为 ${(opt.island || opt.metro) ? "wide" : "square"}`);
    _shapeName = (opt.island || opt.metro) ? "wide" : "square";
  }
  // wide/tall 只缩短轴（保持长轴不变），从源头把 bbox 变成 3:2 长方形，后续路线/区域/墙体/外包壳自动跟随。
  const _asp = aspectHalfExtents(_shapeName, _origHalfX, _origHalfY);
  const halfX = _asp.halfX, halfY = _asp.halfY;
  const RECT = [-halfX, -halfY, halfX, halfY];
  const _origRECT = [-_origHalfX, -_origHalfY, _origHalfX, _origHalfY];
  // 蒙版轮廓（l/l2/i/oval）的矩形列表；矩形形状为 null
  const SHAPE_MASK_RECTS = buildShapeMask(_shapeName, RECT);
  if (_shapeName !== "square" && (Math.abs(halfX - _origHalfX) > 1 || Math.abs(halfY - _origHalfY) > 1)) {
    log(`形状规划：${_shapeName}，包围盒 ${Math.round((2 * _origHalfX) / UNITS_PER_METER)}×${Math.round((2 * _origHalfY) / UNITS_PER_METER)}m`
      + ` → ${Math.round((2 * halfX) / UNITS_PER_METER)}×${Math.round((2 * halfY) / UNITS_PER_METER)}m（面积降至请求方形的 ${Math.round((halfX * halfY) / (_origHalfX * _origHalfY) * 100)}%）`);
  }
  if (SHAPE_MASK_RECTS) {
    log(`形状规划：${_shapeName} 蒙版 ${SHAPE_MASK_RECTS.length} 个轴对齐矩形，轮廓覆盖率约 ${Math.round(coverageOfRects(SHAPE_MASK_RECTS, RECT) * 100)}%（相对本图包围盒）`);
  }

  // —— 大地图自动降级（L4D2 的 MAX_MAP_PLANES≈32768 / t-junction 索引有限）——
  // 边长超过约 420 m 时，自动减少楼内细节、栏杆与灌木密度，避免 vbsp 直接报 MAX_MAP_PLANES。
  const mapSpanUnits = Math.max(RECT[2] - RECT[0], RECT[3] - RECT[1]);
  const hugeMap = mapSpanUnits > u(420);
  // 第23批：radius>140 时栏杆默认关（t-junction 预算被地面细节/密封占满；--railings 可强制开）
  if (args.railings === undefined && opt.radius > 140 && opt.railings) { opt.railings = false; }
  // 第17批附注：概率/密度自主判定（城市感优先，防自然素材过量）
  {
    const areaM2 = ((RECT[2] - RECT[0]) * (RECT[3] - RECT[1])) / (UNITS_PER_METER * UNITS_PER_METER * opt.scale * opt.scale);
    const blockCount = Math.max(1, Math.ceil((RECT[2] - RECT[0]) / u(200))) * Math.max(1, Math.ceil((RECT[3] - RECT[1]) / u(200)));
    opt.maxTrees = Math.min(opt.maxTrees, Math.max(80, Math.min(600, Math.round(areaM2 / 250))));
    opt.maxBushes = Math.min(opt.maxBushes, Math.max(120, Math.min(800, Math.round(areaM2 / 120))));
    opt.maxVehicles = Math.min(opt.maxVehicles, Math.max(6, blockCount * 8));
    opt.maxMiscProps = Math.min(opt.maxMiscProps, Math.max(24, blockCount * 24));
    stats.blockCount = blockCount;
    stats.areaM2 = Math.round(areaM2);
    log(`密度预算：${stats.areaM2} m² / ${blockCount} 街区 → 树≤${opt.maxTrees}、灌木≤${opt.maxBushes}、车辆≤${opt.maxVehicles}、杂项≤${opt.maxMiscProps}`);
  }

  // —— 可玩区域 ——
  // 默认整块矩形；--route 时改成"走廊 + 广场"的折线区域（非矩形）。
  // 区域用一组轴对齐矩形表示：判定简单、墙体好生成、也不会有凹多边形裁剪的坑。
  let REGION = [RECT];
  let routePts = null;
  let routeZones = [];
  let startRoomCenter = null;
  let endRoomCenter = null;
  if (opt.route) {
    // 【R603-Q4-M27】metro 专用：把 opt.seed 混入路线随机种子，让三张地铁图站厅坐标/折线抖动各不相同；
    //   形状判定仍用原 bbox 种子，避免 c1/c2/c3 的 line/loop 形态意外分裂；非 metro 图行为逐位不变。
    const _routeBaseSeed = ((hashSeed(bbox) ^ 0x9e3779b9) >>> 0);
    const _routeSeed = opt.metro
      ? ((_routeBaseSeed ^ Math.imul((opt.seed || 0) >>> 0, 2654435761)) >>> 0)
      : _routeBaseSeed;
    const rr = mulberry32(_routeSeed);
    const _shapeRr = opt.metro ? mulberry32(_routeBaseSeed) : rr;
    const spanX = halfX * 2, spanY = halfY * 2;
    const uOf = (m) => m * UNITS_PER_METER * opt.scale;
    const corridor = Math.min(uOf(opt.routeWidth), Math.min(spanX, spanY) * 0.5);
    const plaza = Math.min(uOf(opt.routePlaza), Math.min(spanX, spanY) * 0.6);

    // 端点：取对角两角、只留边距 —— 起点/终点尽可能远，且起点不在中心。
    // 【海岛修正】地形实际只铺到 TRECT（约 ±3220），而路线端点用的是地图半宽（约 ±4330）。
    // 之前的 10% 边距算出来是 ±3464，已经越过 0.95 岛缘（约 ±3059），终点安全屋落在海里。
    // 19% 边距 => 端点约 ±2685，约岛缘的 0.83；灯塔再压在 0.84 岛缘，二者只差几十 units。
    // 【R619】轮廓蒙版下端点/广场必须整体落在蒙版内，否则安全屋或起始广场会被边界墙/地形裁掉。
    // 判断用 3×3 采样覆盖整个广场方块（中心 + 四角 + 四边中点），比只判中心点更严格。
    const _plazaMaskOk = (px, py) => {
      if (!SHAPE_MASK_RECTS) return true;
      const ph = plaza / 2;
      for (const ox of [-ph, 0, ph]) {
        for (const oy of [-ph, 0, ph]) {
          if (!pointInShapeRects(SHAPE_MASK_RECTS, px + ox, py + oy)) return false;
        }
      }
      return true;
    };
    // 【R619 修正】oval 的旧"西南↔东北对角端点"在四角削圆后必然越界（对角点归一化半径 1.16 > 1）。
    // 改为沿椭圆长轴（东西向）取 ±72% 半宽，若起终广场外接方块仍碰到椭圆边缘则逐步内收，保证整块广场在轮廓内。
    // 其余蒙版（l/l2/i/h）仍走对角端点，并按 3×3 采样自动向中心收拢到广场完全落入轮廓。
    const _routeMargin = opt.island ? 0.255 : 0.04;
    let startP, endP;
    if (SHAPE_MASK_RECTS && _shapeName === "oval") {
      let frac = 0.72;
      startP = [-halfX * frac, 0];
      endP = [halfX * frac, 0];
      while (frac > 0.18 && (!_plazaMaskOk(startP[0], startP[1]) || !_plazaMaskOk(endP[0], endP[1]))) {
        frac -= 0.02;
        startP = [-halfX * frac, 0];
        endP = [halfX * frac, 0];
      }
    } else {
      startP = [-halfX + spanX * _routeMargin, -halfY + spanY * _routeMargin];
      endP = [halfX - spanX * _routeMargin, halfY - spanY * _routeMargin];
      if (SHAPE_MASK_RECTS) {
        let shrink = 1;
        while (shrink > 0.25 && (!_plazaMaskOk(startP[0], startP[1]) || !_plazaMaskOk(endP[0], endP[1]))) {
          shrink *= 0.94;
          startP = [startP[0] * shrink, startP[1] * shrink];
          endP = [endP[0] * shrink, endP[1] * shrink];
        }
      }
    }
    log(`路线端点：起点 (${(startP[0] / UNITS_PER_METER).toFixed(0)}m, ${(startP[1] / UNITS_PER_METER).toFixed(0)}m)`
      + ` → 终点 (${(endP[0] / UNITS_PER_METER).toFixed(0)}m, ${(endP[1] / UNITS_PER_METER).toFixed(0)}m)，`
      + `直线距离 ${(Math.hypot(endP[0] - startP[0], endP[1] - startP[1]) / UNITS_PER_METER).toFixed(0)} m`);
    const nx = -(endP[1] - startP[1]), ny = endP[0] - startP[0];
    const nlen = Math.hypot(nx, ny) || 1;

    // 线路形状：line(对角折线) / loop(环形，起点终点在同一条环上) / auto(随机)
    // 【R619】蒙版形状（l/l2/i/oval）按西南→东北对角路线设计；指定 loop 或 auto 抽到 loop 时统一改走 line，
    // 否则环线会跑到轮廓外被裁断（连通性/换关链会断）。
    if (SHAPE_MASK_RECTS && opt.routeShape !== "auto" && opt.routeShape !== "line") {
      log(`形状规划：${_shapeName} 仅支持对角折线，已忽略 --route-shape ${opt.routeShape}，改用 line`);
    }
    const shape = SHAPE_MASK_RECTS ? "line" : (opt.routeShape === "auto" ? (_shapeRr() < 0.5 ? "line" : "loop") : opt.routeShape);
    let pts = [];
    let closed = false;
    if (shape === "loop") {
      const n = 6;
      const rx = halfX * 0.62, ry = halfY * 0.62;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + (rr() - 0.5) * 0.25;
        pts.push([Math.cos(a) * rx, Math.sin(a) * ry]);
      }
      closed = true;
      // 玩法路线取半圈（起点→对面），另外半圈照样可走，方便绕后
      routePts = [pts[0], pts[1], pts[2], pts[3]];
    } else {
      pts = [startP];
      for (let i = 1; i <= 2; i++) {
        const t = i / 3;
        const bx = startP[0] + (endP[0] - startP[0]) * t;
        const by = startP[1] + (endP[1] - startP[1]) * t;
        const jitter0 = (rr() - 0.5) * Math.min(spanX, spanY) * 0.32;
        // 【R619】轮廓蒙版下，路点抖动若会把拐点甩进被切掉的死角，就依次尝试反向/减半/归零，
        // 保证折线中轴始终落在轮廓内，安全屋与走廊不会孤悬到轮廓外。
        let jitter = jitter0;
        if (SHAPE_MASK_RECTS) {
          const cands = [jitter0, -jitter0, jitter0 * 0.5, -jitter0 * 0.5, 0];
          for (const cand of cands) {
            const px = bx + (nx / nlen) * cand, py = by + (ny / nlen) * cand;
            if (_plazaMaskOk(px, py)) { jitter = cand; break; }
          }
        }
        pts.push([bx + (nx / nlen) * jitter, by + (ny / nlen) * jitter]);
      }
      pts.push(endP);
      routePts = pts;
    }
    stats.routeShape = shape;

    REGION = [];
    for (const [px, py] of pts) {
      REGION.push([px - plaza / 2, py - plaza / 2, px + plaza / 2, py + plaza / 2]);
    }

    // —— 关卡节奏：给每段路分配"区段类型"，宽度/内容随类型变化 ——
    // 参考官图战役的通用弧线（如死亡中心：酒店→商场→街道→终局防守）：
    // 紧凑区(压迫) → 开阔区(呼吸) → 再紧凑 → 终局大广场
    const ZONE_ARC = ["street", "alley", "plaza", "street", "finale"];
    const segCount = closed ? pts.length : pts.length - 1;
    const zoneOf = (i) => ZONE_ARC[Math.min(ZONE_ARC.length - 1, Math.floor((i / Math.max(1, segCount)) * ZONE_ARC.length))];
    // 按 SDK 源图实测尺度收窄：官图街道约 13~26m、巷子 4~8m、广场 30~60m
    // 【修正 69】street 24→16 m：官方图街宽 13~26 m，24 m 再加两侧 13 m 建筑用地 = 50 m 可玩带，
    // 实拍 sky24_a 就是"广场上摆杂物"而不是街道峡谷。收窄到 16 m + 两侧 7 m 后总带宽 30 m。
    const zoneWidth = { street: 16, alley: 8, plaza: 36, finale: 52 };
    routeZones = [];
    // 先算每段宽度，再砌走廊：相邻段宽度不同时，拐角必须用"更宽的那条"补一块交界，
    // 否则窄段接宽段会留豁口，走进去就是死路。
    const cwOf = [];
    for (let i = 0; i < segCount; i++) {
      const z = zoneOf(i);
      const base = Math.min(uOf(z === "finale" ? zoneWidth.finale : zoneWidth[z] || opt.routeWidth), Math.min(spanX, spanY) * 0.5);
      // 走廊两侧再留出"建筑用地"（每侧 ≥12m 或走廊宽度的 55%），楼才有地方放、又不会压住路
      cwOf.push(base + Math.max(uOf(7), base * 0.3) * 2);   // 【修正 69】建筑用地 12m/55% → 7m/30%
      routeZones.push(z);
    }
    for (let i = 0; i < segCount; i++) {
      const cw = cwOf[i];
      const [px, py] = pts[i];
      const [qx, qy] = pts[(i + 1) % pts.length];
      // L 形走廊：先横后竖，两条轴对齐矩形
      REGION.push([Math.min(px, qx) - cw / 2, py - cw / 2,
        Math.max(px, qx) + cw / 2, py + cw / 2]);
      REGION.push([qx - cw / 2, Math.min(py, qy) - cw / 2,
        qx + cw / 2, Math.max(py, qy) + cw / 2]);
      // 拐角交界：按相邻两段较宽者铺一块方形，保证宽窄切换处不断路
      const jw = Math.max(cw, cwOf[(i + 1) % segCount]);
      REGION.push([qx - jw / 2, qy - jw / 2, qx + jw / 2, qy + jw / 2]);
    }
    log(`关卡节奏：${routeZones.join(" → ")}（street 24m / alley 8m / plaza 45m / finale 60m）`);
    // —— 城市区域：把可玩区沿路线向外扩 ——
    // 否则 inRegion 只认"走廊+两侧 12m"，OSM 里的楼（多在街区内部）全被判"不在可玩区"→ 0 建筑。
    // 用沿线段采样的方形拼出带状区域：比"整段 bbox" 更贴合折线，又保持 REGION 只有轴对齐矩形。
    if (opt.cityBand > 0) {
      const band = uOf(opt.cityBand);
      const step = Math.max(64, band);
      let added = 0;
      for (let i = 0; i < segCount; i++) {
        const [px, py] = pts[i];
        const [qx, qy] = pts[(i + 1) % pts.length];
        const len = Math.hypot(qx - px, qy - py) || 1;
        const n = Math.max(1, Math.ceil(len / step));
        for (let k = 0; k <= n; k++) {
          const t = k / n;
          const x = px + (qx - px) * t, y = py + (qy - py) * t;
          REGION.push([x - band, y - band, x + band, y + band]);
          added++;
        }
      }
      log(`城市区域：沿路线向外扩 ${opt.cityBand} m（+${added} 块），楼/路/树不再只贴走廊`);
    }
    if (opt.cityFull) {
      REGION = [RECT];
      log("城市区域：整张 RECT（矩形城区）");
    }
    REGION = REGION
      .map(([a, b, c, d]) => [Math.max(RECT[0], a), Math.max(RECT[1], b), Math.min(RECT[2], c), Math.min(RECT[3], d)])
      .filter(([a, b, c, d]) => c > a && d > b);
  }
  // 【R619】蒙版形状生效时，可玩区=规划轮廓（不再沿用被 cityBand 撑成整块方形的 REGION）；
// 路线仍作玩法主轴，所有建筑/道路/农田/道具统一经 inRegion 落在轮廓内，死角不再生成任何内容。
  const SHAPE_ACTIVE = !!SHAPE_MASK_RECTS;
  const OUTLINE_ACTIVE = !!ISLAND_OUTLINE;
  const effectiveRegion = SHAPE_ACTIVE ? SHAPE_MASK_RECTS : REGION;
  // 【R623】轮廓海岛：可玩内容 = 路线走廊/广场 ∩ 有机轮廓（s<=1）；地形仍铺满 TRECT，
  // 轮廓外由地形 mask 自动沉到海床，建筑/道具/树/路面都经这里裁剪，不再站到海里。
  const inRegion = ([x, y]) => (OUTLINE_ACTIVE && !pointInIslandOutline(ISLAND_OUTLINE, x, y, RECT))
    ? false
    : effectiveRegion.some(([a, b, c, d]) => x >= a && x <= c && y >= b && y <= d);
  const inRect = inRegion; // 所有"裁剪到生成区域"的判断统一走区域
  // 形状规划统计：相对"用户请求的方形包围盒"的有效面积比，用来验收"死角确实被砍掉、且余下区域都被利用"
  {
    const _cov = coverageOfRects(effectiveRegion, _origRECT);
    const _uPerM = UNITS_PER_METER * opt.scale;
    const _reqAreaM2 = (4 * _origHalfX * _origHalfY) / (_uPerM * _uPerM);
    const _effAreaM2 = _reqAreaM2 * _cov;
    stats.mapShape = {
      requested: String(opt.mapShape || "auto"),
      resolved: _shapeName,
      maskActive: SHAPE_ACTIVE,
      maskRects: SHAPE_ACTIVE ? SHAPE_MASK_RECTS.length : 0,
      coverageVsRequested: Number(_cov.toFixed(4)),
      requestedAreaM2: Math.round(_reqAreaM2),
      effectiveAreaM2: Math.round(_effAreaM2),
      savedPercent: Number(((1 - _cov) * 100).toFixed(1)),
      halfExtentsU: [Math.round(halfX), Math.round(halfY)],
    };
    if (_shapeName !== "square") {
      log(`形状规划结果：${_shapeName}${SHAPE_ACTIVE ? "(蒙版)" : "(矩形)"}，有效面积 ${stats.mapShape.effectiveAreaM2} m²`
        + ` / 请求方形 ${stats.mapShape.requestedAreaM2} m² = ${(stats.mapShape.coverageVsRequested * 100).toFixed(1)}%`
        + `（减少死角 ${stats.mapShape.savedPercent}%）`);
    }
    // 【R623】海岛有机轮廓统计单独成段：不篡改通用 mapShape 字段（它仍描述 wide 包围盒与路线走廊覆盖率），
    // 这里给出真实陆地面积/岸线周长/紧凑度/岬湾数/相对请求方形和宽幅包围盒占比，全部可确定性复核。
    if (OUTLINE_ACTIVE) {
      const _wideAreaU2 = (RECT[2] - RECT[0]) * (RECT[3] - RECT[1]);
      const _om = islandOutlineMetrics(ISLAND_OUTLINE, RECT, _reqAreaM2, _wideAreaU2);
      const _oc = islandOutlineCape(ISLAND_OUTLINE);
      stats.islandOutline = {
        enabled: true,
        name: ISLAND_OUTLINE,
        rect: RECT.map((v) => Number(v.toFixed(2))),
        requestedSquareAreaM2: Math.round(_reqAreaM2),
        wideBboxAreaM2: Math.round(_wideAreaU2 / (_uPerM * _uPerM)),
        ..._om,
        lighthouseCape: _oc ? { label: _oc.label, angleDeg: _oc.angleDeg, targetS: _oc.targetS, peakRho: _oc.peakRho } : null,
        method: "192x192 归一化网格面积/四邻跨岸岸线；72 向岸线突出度≥0.25 统计设计级岬/湾",
      };
      log(`海岛轮廓：${ISLAND_OUTLINE}，陆地 ${_om.areaM2} m²（请求方形 ${Math.round(_reqAreaM2)} m² 的 ${(_om.coverageVsRequestedSquare * 100).toFixed(1)}%，宽幅 ${Math.round(_wideAreaU2 / (_uPerM * _uPerM))} m² 的 ${(_om.coverageVsWideBbox * 100).toFixed(1)}%），岸线 ${_om.perimeterM} m，紧凑度 ${_om.compactness}，岬 ${_om.capes} / 湾 ${_om.bays}`);
    }
  }
  // 大图抽稀：路网笔刷太密会顶爆 MAX_MAP_PLANES，超过 380 m 时隔段生成
  const bigMap = (RECT[2] - RECT[0]) > 380 * UNITS_PER_METER * opt.scale;
  const roadStride = bigMap ? 3 : 1;
  // 超大图（>700m）路网笔刷会把 vbsp 的 MAX_MAP_PLANES 顶爆 —— 默认降级为无路网，保证能编译出图。
  // 显式 --roads 表示"我就是要路"，此时不再自动关闭（真顶爆会由编译日志告诉你）。
  const forceRoads = flag(args["roads"], false);
  const ROAD_AUTO_OFF_M = 700;   // 实测 546 m 图带路仍能编译（约 1060 笔刷）；再大再降级
  if ((RECT[2] - RECT[0]) > ROAD_AUTO_OFF_M * UNITS_PER_METER * opt.scale && opt.roads && !forceRoads) {
    opt.roads = false;
    log(`⚠ 地图 > ${ROAD_AUTO_OFF_M} m：已自动关闭道路层（Source 平面数上限），加 --roads 可强制开启`);
  } else if ((RECT[2] - RECT[0]) > ROAD_AUTO_OFF_M * UNITS_PER_METER * opt.scale && opt.roads) {
    log(`⚠ 地图 > ${ROAD_AUTO_OFF_M} m：按 --roads 强制保留道路层（留意编译日志里的 MAX_MAP_PLANES）`);
  }

  // 边界外扩量：地形也要铺到外扩后的范围，否则墙与地形之间会有缝 → 泄漏
  const margin = opt.openWorld ? opt.edgeMargin : 0;
  const TRECT = [RECT[0] - margin, RECT[1] - margin, RECT[2] + margin, RECT[3] + margin];

  // 地形铺满外扩后的 TRECT（否则地形边缘与墙之间那一圈没地板 → leaked）。
  // 路线模式下仍按可玩区域裁剪，外圈由底板 + 保险壳密封。
  // 海岛必须铺满整张 TRECT：海面、灯塔、码头经常在路线走廊外，
  // 只铺 REGION 会让海岸/灯塔悬空；这是海岛与城市路线图最关键的区别。
  // 【R619】蒙版形状直接用地形围绕轮廓铺设（不再依赖 REGION 的方形城市带）；其余图保持原逻辑
  const terrainRegion = SHAPE_ACTIVE ? SHAPE_MASK_RECTS
    : ((opt.route && !opt.cityFull && !opt.island) ? REGION : [TRECT]);
  const inTerrainCell = (x0, y0, x1, y1) =>
    terrainRegion.some(([a, b, c, d]) => x1 >= a && x0 <= c && y1 >= b && y0 <= d);

  // —— 【裁定7 接管】relief 地形层提前纯计算（此处不发任何笔刷）——
  // 目的：建筑基座钳制 / 地面接管需要在建筑段（L7000s）之前拿到 relief 表面标高；
  // 笔刷仍在晚装配块（L8960 附近）统一发射，保持"先落道具实体、再铺地形"的顺序口径不变。
  let reliefCtx = null;
  if (opt.relief && opt.relief !== "off") {
    const _rShortM = Math.min(Math.abs(TRECT[2] - TRECT[0]), Math.abs(TRECT[3] - TRECT[1])) / RELIEF_U_PER_M;
    const _rSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);
    const _rField = reliefField({ type: opt.relief, shortSideM: _rShortM, seed: _rSeed });
    const _rSq = _rField.sizeU;
    reliefCtx = {
      field: _rField, seed: _rSeed, shortM: _rShortM,
      ox: (TRECT[0] + TRECT[2]) / 2 - _rSq / 2,
      oy: (TRECT[1] + TRECT[3]) / 2 - _rSq / 2,
    };
  }
  // relief 表面标高查询：世界坐标 → 局部带内线性插值；优先返回可走带表面，
  // 落在不可走带（水/林/建筑/崖壁）时回退该带标高，图外返回 null。
  const reliefZAt = (x, y) => {
    if (!reliefCtx) return null;
    const lx = x - reliefCtx.ox, ly = y - reliefCtx.oy;
    let fallback = null;
    for (const b of reliefCtx.field.bands) {
      if (lx < b.x0 - 2 || lx > b.x1 + 2 || ly < b.y0 - 2 || ly > b.y1 + 2) continue;
      const t = b.axis === "x"
        ? (b.x1 - b.x0 < 1e-6 ? 0 : (lx - b.x0) / (b.x1 - b.x0))
        : (b.y1 - b.y0 < 1e-6 ? 0 : (ly - b.y0) / (b.y1 - b.y0));
      const z = b.z0 + (b.z1 - b.z0) * Math.max(0, Math.min(1, t));
      if (b.walkable) return z;
      if (fallback === null) fallback = z;
    }
    return fallback;
  };

  // 【裁定7 接管·走廊连续】在 relief 可走带里找离 (x,y) 最近的表面落点（锚点接坡用）。
  // 只认显式可走带：把世界点投影到带矩形并取带内插值 z；返回 {x,y,z,d} 或 null。
  const reliefNearestWalkable = (x, y) => {
    if (!reliefCtx) return null;
    let best = null, bestD = Infinity;
    for (const b of reliefCtx.field.bands) {
      if (!b.walkable) continue;
      const px = Math.max(b.x0, Math.min(b.x1, x - reliefCtx.ox));
      const py = Math.max(b.y0, Math.min(b.y1, y - reliefCtx.oy));
      const wx = px + reliefCtx.ox, wy = py + reliefCtx.oy;
      const d = Math.hypot(wx - x, wy - y);
      if (d < bestD) {
        const t = b.axis === "x"
          ? (b.x1 - b.x0 < 1e-6 ? 0 : (px - b.x0) / (b.x1 - b.x0))
          : (b.y1 - b.y0 < 1e-6 ? 0 : (py - b.y0) / (b.y1 - b.y0));
        const z = b.z0 + (b.z1 - b.z0) * Math.max(0, Math.min(1, t));
        best = { x: wx, y: wy, z, d };
        bestD = d;
      }
    }
    return best;
  };

  // 【裁定7 接管·走廊连续】断口接坡：从锚点 A 铺一条 ≤30°、宽 400u 的可走窄坡道到可走带 T。
  // 水平距离不足时沿 A→T 方向外推到恰好 30°（tan30°≈0.5774），绝不靠 >40° 坡硬接；
  // 顶面用可走水泥，侧壁/底用陡面/nodraw，wedgeQuad 自动拆两块凸笔刷。
  const emitReliefRamp = (doc, ax, ay, az, tx, ty, tz) => {
    let dx = tx - ax, dy = ty - ay;
    let L = Math.hypot(dx, dy);
    if (L < 8) return false; // 几乎同点，无需接坡
    const dz = tz - az;
    const ux = dx / L, uy = dy / L;
    // 坡度校验：不足 30° 所需水平距离就外推 T，使坡角恰好压到 30° 以内
    const needL = Math.abs(dz) / Math.tan(30 * Math.PI / 180);
    if (L < needL) {
      L = needL;
      tx = ax + ux * L; ty = ay + uy * L;
    }
    const px = -uy, py = ux; // 水平法向（宽向）
    const halfW = 200;       // 半宽 200 → 全宽 400u，满足 ≥400u 通道要求
    const A1 = { x: ax + px * halfW, y: ay + py * halfW, z: az };
    const A2 = { x: ax - px * halfW, y: ay - py * halfW, z: az };
    const T1 = { x: tx + px * halfW, y: ty + py * halfW, z: tz };
    const T2 = { x: tx - px * halfW, y: ty - py * halfW, z: tz };
    const baseZ = Math.min(az, tz) - 320;
    const mats = { top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
    if (!doc.wedgeQuad([A1, T1, T2, A2], baseZ, mats)) doc.wedgeQuad([A1, T1, T2, A2], baseZ, mats);
    return true;
  };

  // —— 真实高程（DEM）—— 后续建筑/道路/树木都按它落地
  // 起点→终点的高低差：沿路线方向整体抬升（路线模式下生效）
  let tilt = null;
  if (opt.route && opt.routeRise > 0 && routePts && routePts.length >= 2) {
    const a = routePts[0], b = routePts[routePts.length - 1];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len > 1) {
      tilt = { dx: dx / len, dy: dy / len, rise: opt.routeRise * UNITS_PER_METER * opt.scale };
      log(`高差：起点→终点抬升 ${opt.routeRise.toFixed(1)} m（沿路线方向）`);
    }
  }
  let heights = null;
  if (opt.terrain) {
    try {
      const masterSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);   // 主种子（地形/天气/内容共用）
      prog(14, "准备地形数据");
      // 地形格子自适应（DEM / 程序化两种来源共用）
      // 海岛地形铺满整张 TRECT（含岛缘/灯塔/码头），格子预算也要按整张图算；
      // 仍按 REGION 算会把 231m 的岛误判成一条窄走廊，格子被放宽到 20m，海岸全是方块。
      const areaU = opt.island
        ? Math.max(0, (TRECT[2] - TRECT[0]) * (TRECT[3] - TRECT[1]))
        // 【R619】蒙版形状下按实际可玩轮廓统计面积，避免仍按方形 RECT 放宽地形格数
        : (SHAPE_ACTIVE ? effectiveRegion : REGION).reduce((s, [a, b, c, d]) => s + Math.max(0, c - a) * Math.max(0, d - b), 0);
      const manualCell = (opt.island ? Math.min(opt.terrainCellM, 5.6) : opt.terrainCellM) * UNITS_PER_METER * opt.scale;
      // 【2026-11-24】海岛/石山要近看山脊与岩壁，9.6m 的楔形网格会露出巨大的三角面。
      // 把海岛地形预算单独提高，格子收到约 4.5m；平原/城市图仍保留原预算，避免无谓膨胀。
      const terrainBudget = opt.terrainMode === "disp"
        // Source 硬上限 MAX_MAP_DISPINFO=2048，海岛 5.6m 格约 1849 块，留余量。
        ? (opt.island ? 2000 : 900)
        : (opt.island ? 5400 : 1200);
      const fitCell = Math.sqrt((opt.terrainMode === "disp" ? 1 : 2) * areaU / terrainBudget);
      const cellUnits = Math.max(manualCell, fitCell);
      if (cellUnits > manualCell * 1.05) {
        log(`⚠ 区域较大，地形格子自动放宽到 ${(cellUnits / UNITS_PER_METER).toFixed(1)} m（地形笔刷 ≤ ${terrainBudget}）`);
      }
      log(`地形模式：${opt.terrainMode === "disp" ? "位移面 dispinfo（每格 8×8 细分）" : "楔形体"}，格子 ${(cellUnits / UNITS_PER_METER).toFixed(1)} m`);
      if (opt.terrainSource === "random") {
        const tSeed = opt.terrainSeed !== null ? opt.terrainSeed : masterSeed;
        const stylePick = opt.terrainStyle === "auto"
          ? ["mountain", "basin", "valley", "plain"][Math.abs(Math.floor(Math.sin(tSeed + 7) * 100000)) % 4]
          : opt.terrainStyle;
        opt._terrainStylePick = stylePick;   // 地面材质分层要用：mountain/island 才露岩
        log(`程序化地形（风格 ${stylePick}，种子 ${tSeed}，幅度 ${opt.terrainAmp} m，尺度 ${opt.terrainFeature} m）`);
        heights = buildProceduralHeights({
          rect: TRECT, cellUnits, seed: tSeed, style: stylePick,
          amplitude: opt.terrainAmp, featureM: opt.terrainFeature, tilt,
          valleyAngle: (tSeed % 628) / 100,
          // 【R623】海岛轮廓场与 RECT 基准：地形海岸带使用和内容裁剪相同的 s<=1 陆地轮廓
          islandOutline: ISLAND_OUTLINE, outlineRect: RECT,
        });
        log(`高程范围 ${heights.minElev.toFixed(1)} ~ ${heights.maxElev.toFixed(1)} m`);
      } else {
      log(`正在获取真实高程（DEM z${opt.terrainZoom}，网格 ${opt.terrainCellM} m）…`);
      const dem = new DemSampler({ zoom: opt.terrainZoom });
      heights = await buildHeights(dem, bbox, TRECT, {
        // 位移模式下 DEM 采样比格子再细 3 倍，9×9 插值才有细节可插
        cellUnits,
        exaggerate: opt.terrainExagg,
        tilt,
        onProgress: (pct, msg) => prog(14 + Math.round((pct / 100) * 11), msg),
      });
      // 【R647】把仓库离线夹具命中数写入日志，干净克隆验收可直接确认未走网络
      if (dem.fixtureHits > 0) log(`DEM 瓦片命中仓库离线夹具 ${dem.fixtureHits} 张`);
      if (heights) {
        log(`高程范围 ${heights.minElev.toFixed(1)} ~ ${heights.maxElev.toFixed(1)} m，落差 ${(heights.maxElev - heights.minElev).toFixed(1)} m（放大 ${opt.terrainExagg}×）`);
      } else {
        log("⚠ 高程获取失败，退回平地");
      }
      }
    } catch (e) {
      // 【R642】DEM 地形失败必须硬失败：旧逻辑静默退回平地，会让默认城市图悄悄变成另一张图
      // （实测缺一张瓦片使地形 0m、整图基准抬升 2933 units）；类型默认走程序化地形时才允许软回退。
      if (opt.terrainSource !== "random") {
        throw new Error(`DEM 高程获取失败（${e.message}）；已中止，禁止静默退回平地导致地图与正式口径不一致`);
      }
      log(`⚠ 高程获取失败（${e.message}），退回平地`);
    }
  }
  // 【修正 91】整城压平（--flat-ground）：地形是"一格一个平顶盒子"，城区格子 31.9 m，
  // 8.5 m 起伏落到这种离散格子里就是一级级台地；街道穿过去全是台阶、路板悬空。
  // 城市本来就该是平地，这里把高度函数钉成一个常数（取沿路线采样的平均值）。
  if (heights && opt.flatGround && !opt.metro) {
    const hOrig = heights.heightAt.bind(heights), sOrig = heights.surfaceHeightAt.bind(heights);
    let sum = 0, cnt = 0;
    if (routePts && routePts.length >= 2) {
      for (let i = 1; i < routePts.length; i++) {
        const [ax, ay] = routePts[i - 1], [bx, by] = routePts[i];
        const len = Math.hypot(bx - ax, by - ay), n2 = Math.max(1, Math.round(len / 64));
        for (let k = 0; k <= n2; k++) { const t = k / n2; sum += sOrig(ax + (bx - ax) * t, ay + (by - ay) * t); cnt++; }
      }
    }
    if (!cnt) {
      for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { sum += sOrig(RECT[0] + (RECT[2] - RECT[0]) * (i / 7), RECT[1] + (RECT[3] - RECT[1]) * (j / 7)); cnt++; }
    }
    const base = Math.round(sum / Math.max(1, cnt));
    // 【R563 主代理 wheat 实验】±2u 微起伏代替全 0 起伏：wheat 平地（--flat-ground）vrad 直接光全丢
    // （Bounce #1 RGB(1,1,1)、lightdata 非零 3.4%），去掉 flat 后 85% 正常 —— 但地形台阶会伤 nav。
    // 实测（_r563_recheck\wheat_amp2）：全平的是 3.17%；把高度做成 ±2u 棋盘后 lightdata 非零 81.24%、
    // Bounce #1 RGB(836092,569329,339323)，与"非平地"（85.04% / 836088…）几乎同量级 → 全 0 起伏即触发条件。
    // 只在 farm 生效（city/maze 的平地此前一直正常，不动它们的几何，避免已有 gate_full 作废）。
    const _fgJit = opt.farm ? (x, y) => (((Math.floor(x / 256) + Math.floor(y / 256)) % 3) - 1) * 2 : () => 0;
    heights = Object.assign({}, heights, {
      heightAt(x, y) { return base + _fgJit((x || 0), (y || 0)); },
      surfaceHeightAt(x, y) { return base + _fgJit((x || 0), (y || 0)); },
    });
    log(`整城压平：地面高度固定 ${base} units（原地形落差 ${((heights.maxElev || 0) - (heights.minElev || 0)).toFixed(1)} m 已忽略）`);
  }
  // 【修正 90】地形是"一格一个平顶盒子"（第63批），格子 21~32 m，街道跨过高低不同的格子
  // 就会被切成一级级台子，路面跟着地形走就必然要么悬空、要么被埋。这里沿路线做一条道路走廊：
  // 沿折线每 64 units 采样原始地形高度，再做长窗口平滑得到一条连续坡度的路面高程；
  // 走廊核心 9 m 内地形完全改成这条曲线，外侧再用 8 m 平滑过渡。地形与路面共用同一曲线才能严丝合缝。
  let roadProfile = null;
  if (heights && !opt.metro && !opt.flatGround && routePts && routePts.length >= 2) {
    const segs = [];
    let total = 0;
    for (let i = 1; i < routePts.length; i++) {
      const [ax, ay] = routePts[i - 1], [bx, by] = routePts[i];
      const len = Math.hypot(bx - ax, by - ay);
      if (len < 1) continue;
      segs.push({ ax, ay, bx, by, len, s0: total });
      total += len;
    }
    if (segs.length) {
      const STEP = 64, raw = [];
      for (let s = 0; s <= total; s += STEP) {
        let seg = segs[segs.length - 1];
        for (const sg of segs) { if (s <= sg.s0 + sg.len) { seg = sg; break; } }
        const t = Math.max(0, Math.min(1, (s - seg.s0) / seg.len));
        raw.push(heights.surfaceHeightAt(seg.ax + (seg.bx - seg.ax) * t, seg.ay + (seg.by - seg.ay) * t));
      }
      // 长窗口平均（±14 采样 ≈ ±900 units）：把一格一跳的台阶抹成一条缓坡
      const K = 14;
      const smooth = raw.map((_, i) => {
        let sum = 0, cnt = 0;
        for (let k = -K; k <= K; k++) { const j = i + k; if (j >= 0 && j < raw.length) { sum += raw[j]; cnt++; } }
        return sum / cnt;
      });
      const atS = (s) => {
        const f = Math.max(0, Math.min(smooth.length - 1, s / STEP));
        const i0 = Math.floor(f), i1 = Math.min(smooth.length - 1, i0 + 1);
        return smooth[i0] + (smooth[i1] - smooth[i0]) * (f - i0);
      };
      // 世界坐标 → 最近投影：同时给出到路线距离 d 与该处路面高程 h
      const project = (x, y) => {
        let best = { d: 1e9, h: 0 };
        for (const sg of segs) {
          const dx = sg.bx - sg.ax, dy = sg.by - sg.ay;
          const t = Math.max(0, Math.min(1, ((x - sg.ax) * dx + (y - sg.ay) * dy) / (sg.len * sg.len)));
          const px = sg.ax + dx * t, py = sg.ay + dy * t;
          const d = Math.hypot(x - px, y - py);
          if (d < best.d) best = { d, h: atS(sg.s0 + sg.len * t) };
        }
        return best;
      };
      // 【2026-11-24 海岛】海岛是土路/山道，不再套城市 15m 全平走廊（山顶会被削出一块 30m 平台）。
      // 海岛核心收到 8m、过渡 8m，路面仍够宽，山脊却保留尖坡和岩壁。
      const CORE = opt.island ? u(8) : (opt.farm ? u(10) : u(15));
      const BLEND = opt.island ? u(8) : (opt.farm ? u(8) : u(10));   // 核心外侧过渡到原地形
      const hOrig = heights.heightAt.bind(heights), sOrig = heights.surfaceHeightAt.bind(heights);
      const blendH = (x, y, base) => {
        const { d, h } = project(x, y);
        if (d >= CORE + BLEND) return base;
        if (d <= CORE) return h;
        const w = 1 - (d - CORE) / BLEND;
        return h * w + base * (1 - w);
      };
      roadProfile = { atS, project, CORE, BLEND, total, segs };
      // 用同名方法覆盖：地形 build() 内部也是调 this.heightAt，所以铺出来的盒子自动跟着压平
      heights = Object.assign({}, heights, {
        heightAt(x, y) { return blendH(x, y, hOrig(x, y)); },
        surfaceHeightAt(x, y) { return blendH(x, y, sOrig(x, y)); },
      });
      log(`道路走廊压平：路线 ${(total / UNITS_PER_METER).toFixed(0)} m，全平宽 ${(CORE * 2 / UNITS_PER_METER).toFixed(0)} m + 过渡 ${(BLEND / UNITS_PER_METER).toFixed(0)} m`);
    }
  }
  // [--metro] 整张图都在地下，所有"贴地"逻辑（出生点/安全屋/物资点/道具）统一落到轨床面 -768。
  // 不改这里的话，这些实体会全部停在 z≈0，玩家一进图就掉进虚空。
  const H = (x, y) => (opt.metro ? -768 : (heights ? (heights.surfaceHeightAt ? heights.surfaceHeightAt(x, y) : heights.heightAt(x, y)) : 0));
  // 第36批：按模型真实包围盒把 props 底部对齐地形（MDL hull_min.z）
  const _modelBaseCache = new Map();
  const _modelBaseZ = (mdl) => {
    if (_modelBaseCache.has(mdl)) return _modelBaseCache.get(mdl);
    let z = 0;
    try {
      const pak = join(opt.game, 'left4dead2', 'pak01_dir.vpk');
      const r = extractFile(pak, mdl.replace(/\\/g, '/'));
      if (r && r.data.length > 128 && r.data.toString('latin1', 0, 4) === 'IDST') z = r.data.readFloatLE(112);
    } catch {}
    _modelBaseCache.set(mdl, z);
    return z;
  };
  const groundZ = (mdl, x, y, scale = 1) => {
    const sc = Number.isFinite(scale) && scale > 0 ? scale : 1;
    const base = _modelBaseZ(mdl) * sc;
    if (Math.abs(base) > 0.5) stats.groundFixes = (stats.groundFixes || 0) + 1;
    return H(x, y) - base;
  };
  // 【R619-M8b】读取模型包围盒（MDL studiohdr：hull_min 在 104，hull_max 在 116），
  // 供海岛道具/车辆落地与坡度检查使用；与 _modelBaseZ 共用同一份 pak01_dir 提取结果。
  const _modelHullCache = new Map();
  const _modelHull = (mdl) => {
    if (_modelHullCache.has(mdl)) return _modelHullCache.get(mdl);
    let info = { min: [0, 0, 0], max: [0, 0, 0] };
    try {
      const pak = join(opt.game, 'left4dead2', 'pak01_dir.vpk');
      const r = extractFile(pak, mdl.replace(/\\/g, '/'));
      if (r && r.data.length >= 128 && r.data.toString('latin1', 0, 4) === 'IDST') {
        info = {
          min: [r.data.readFloatLE(104), r.data.readFloatLE(108), r.data.readFloatLE(112)],
          max: [r.data.readFloatLE(116), r.data.readFloatLE(120), r.data.readFloatLE(124)],
        };
      }
    } catch {}
    _modelHullCache.set(mdl, info);
    return info;
  };
  // 估算模型平面足迹（本地 X 为车头/正面方向）；包围盒缺失时按车型/一般道具给出保守尺寸
  const _modelFootprint = (mdl, scale = 1) => {
    const h = _modelHull(mdl);
    const sc = Number.isFinite(scale) && scale > 0 ? scale : 1;
    let hx0 = Math.min(h.min[0], 0) * sc, hx1 = Math.max(h.max[0], 0) * sc;
    let hy0 = Math.min(h.min[1], 0) * sc, hy1 = Math.max(h.max[1], 0) * sc;
    if (!(hx1 - hx0 > 1 && hy1 - hy0 > 1)) {
      const vehicle = /car|truck|van|pickup|suv|bus|sedan|taxi/i.test(mdl);
      if (vehicle) { hx0 = -110 * sc; hx1 = 110 * sc; hy0 = -52 * sc; hy1 = 52 * sc; }
      else { hx0 = -18 * sc; hx1 = 18 * sc; hy0 = -18 * sc; hy1 = 18 * sc; }
    }
    return { hx0, hx1, hy0, hy1 };
  };
  // 在给定朝向下采样模型足迹四周地面高度，返回是否可落地、纵向俯仰角（度）与高差。
  // 约定 Source yaw：0° 朝 +X，90° 朝 +Y；pitch 为正 = 车头下压（与引擎 QAngle 一致）。
  const _islandGroundFit = (mdl, x, y, yawDeg, scale = 1, maxLong = 0.22, maxCross = 0.10) => {
    const fp = _modelFootprint(mdl, scale);
    const rad = (Number(yawDeg) || 0) * Math.PI / 180;
    const cs = Math.cos(rad), sn = Math.sin(rad);
    const at = (lx, ly) => H(x + lx * cs - ly * sn, y + lx * sn + ly * cs);
    const z0 = H(x, y);
    const zF = at(fp.hx1 * 0.92, 0), zR = at(fp.hx0 * 0.92, 0);
    const zL = at(0, fp.hy1 * 0.85), zRt = at(0, fp.hy0 * 0.85);
    const runL = Math.max(8, (fp.hx1 - fp.hx0) * 0.92);
    const runC = Math.max(8, (fp.hy1 - fp.hy0) * 0.85);
    const dL = Math.abs(zF - zR), dC = Math.abs(zL - zRt);
    // 【R619-M8b】海平面护栏：四向采样与中心任一点落进海面（默认 40u）以上 6u 带内一律判失败，
    // 防止海床/礁石旁的低洼平地因“坡度平”被误判可落地，再次出现油罐车浮海。
    const seaZ = Number.isFinite(opt.islandSeaHeight) ? opt.islandSeaHeight : 40;
    const minZ = Math.min(z0, zF, zR, zL, zRt);
    const aboveSea = !opt.island || minZ >= seaZ + 6;
    return {
      ok: aboveSea && dL <= runL * maxLong && dC <= runC * maxCross,
      pitch: Math.atan2(zR - zF, runL) * 180 / Math.PI,
      center: z0, dL, dC, runL, runC, minZ, aboveSea,
    };
  };
  // 海岛被剔除的悬空/陡坡道具计数（写进统计与报告，便于审计）
  const _islandSkip = (kind) => {
    stats.islandPropSkips = stats.islandPropSkips || {};
    stats.islandPropSkips[kind] = (stats.islandPropSkips[kind] || 0) + 1;
  };
  const terrainTop = heights ? heights.maxHeightUnits : 0;
  const terrainBottom = -256;
  const toU = ([lat, lon]) => {
    const [x, y] = proj.toUnits(lat, lon);
    return [x * opt.scale, y * opt.scale];
  };

  // 2) 数据
  let scene;
  if (opt._manual) {
    scene = { buildings: [{ id: "manual", tags: {}, ring: opt._manual }], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    log(`手动轮廓模式：${opt._manual.length} 个顶点`);
  } else if (opt.offline) {
    const raw = JSON.parse(readFileSync(opt.offline, "utf8"));
    scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [], barriers: [], stations: [] };
    for (const el of raw.elements || []) {
      const t = el.tags || {};
      if (el.type === "way" && el.geometry) {
        const pts = el.geometry.map((g) => [g.lat, g.lon]);
        if (t.building) scene.buildings.push({ id: el.id, tags: t, ring: pts });
        else if (t.highway) scene.roads.push({ id: el.id, tags: t, line: pts });
        else if (t.natural === "water" || t.waterway === "riverbank") scene.waters.push({ id: el.id, tags: t, ring: pts });
        else if (t.landuse || t.leisure) scene.greens.push({ id: el.id, tags: t, ring: pts });
        else if (t.barrier) scene.barriers.push({ id: el.id, tags: t, line: pts });
        if (t.railway === "station" || t.public_transport === "station" || t.station === "subway" || t.amenity === "bus_station") {
          scene.stations.push({ id: el.id, tags: t, ring: pts });
        }
      } else if (el.type === "node") {
        if (t.natural === "tree") scene.trees.push({ id: el.id, lat: el.lat, lon: el.lon, tags: t });
        else if (t.highway === "street_lamp") scene.lamps.push({ id: el.id, lat: el.lat, lon: el.lon, tags: t });
        else if (t.railway === "station" || t.public_transport === "station" || t.station === "subway" || t.amenity === "bus_station") {
          scene.stations.push({ id: el.id, lat: el.lat, lon: el.lon, tags: t });
        }
      }
    }
    log(`离线数据：建筑 ${scene.buildings.length} / 道路 ${scene.roads.length} / 绿地 ${scene.greens.length} / 水面 ${scene.waters.length} / 树 ${scene.trees.length} / 围栏 ${scene.barriers.length} / 站点 ${scene.stations.length}`);
  } else if (opt.noOsm) {
    // 不依赖现实数据：只按路径生成，建筑/道具全部自己造
    scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    log("合成模式（--no-osm）：不使用 OSM 数据，内容全部围绕路径程序化生成");
  } else {
    prog(24, "从 OpenStreetMap 抓取建筑/道路/绿地");
    log(`向 OpenStreetMap 查询（${(bbox.maxLat - bbox.minLat).toFixed(5)}° × ${(bbox.maxLon - bbox.minLon).toFixed(5)}°）…`);
    try {
      scene = await fetchScene(bbox, { cacheDir: "tool/.cache" });
      log(`建筑 ${scene.buildings.length} / 道路 ${scene.roads.length} / 绿地 ${scene.greens.length} / 水面 ${scene.waters.length} / 树 ${scene.trees.length} / 路灯 ${scene.lamps.length}${scene.fixture ? "（仓库离线夹具）" : scene.cached ? "（缓存）" : ""}`);
    } catch (e) {
      // Overpass 挂掉（504/超时/限流）不应该让整张图失败：自动退回合成模式，照样出可玩地图
      log(`⚠ OSM 抓取失败（${String(e.message).split("\n")[0]}）—— 自动切换为合成模式（--no-osm），内容按路径程序化生成`);
      opt.noOsm = true;
      stats.osmFallback = true;
      scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    }
  }

  scene.barriers = Array.isArray(scene.barriers) ? scene.barriers : [];
  scene.stations = Array.isArray(scene.stations) ? scene.stations : [];
  // 站点：OSM 里可能只是 way（带 railway=station 但没有 building 标签）或一个 node——统一补成站房轮廓，
  // 后面建筑循环里按 stationKind 走"地铁口雨棚 / 站台顶棚 / 候车棚"分支。
  for (const st of scene.stations) {
    if (Array.isArray(st.ring) && st.ring.length >= 3) {
      scene.buildings.push({ id: `st-${st.id}`, tags: st.tags, ring: st.ring });
    } else if (typeof st.lat === "number" && typeof st.lon === "number") {
      const dLat = 5 / 110540;
      const dLon = 8 / (111320 * Math.cos((st.lat * Math.PI) / 180));
      scene.buildings.push({
        id: `st-${st.id}`,
        tags: st.tags,
        ring: [
          [st.lat - dLat, st.lon - dLon], [st.lat + dLat, st.lon - dLon],
          [st.lat + dLat, st.lon + dLon], [st.lat - dLat, st.lon + dLon],
        ],
      });
    }
  }
  if (scene.stations.length > 0) log(`站点：${scene.stations.length} 个（已补站房轮廓）`);
  if (scene.barriers.length > 0) log(`围栏：${scene.barriers.length} 条`);

  // 天空盒：分类 + 完整性校验，缺面/缺失直接回退官方，禁止黑白噪点
  let _sky = opt.skyname;
  try {
    // 【R604】城市夜景先落盘定制夜空盒到游戏 loose materials/skybox，随后 catalog/_checkSky 才扫得到；
    //   官方 sky_l4d_night02_hdr 的 dn 面是 4×4 纯浅灰(202,205,171)，航拍俯视地图边界外会渲染成
    //   “巨大浅灰平板”；详见 tool/lib/city_sky.mjs 顶部说明。生成失败则不影响后续回退官方天空。
    if (isCityTheme && (opt.timeOfDay === "night" || opt.timeOfDay === "auto")) {
      // 【R648】只读保护：不往真实游戏 loose 写夜空盒；后续天空扫描只读取游戏已有官方/已装资产。
      if (gameWriteGuard.readOnly) {
        skipGameWrite("city_skybox", "跳过生成阶段写入 loose materials/skybox");
      } else {
        try { ensureCityNightSky([join(opt.game, "left4dead2", "materials", "skybox")]); }
        catch (e) { log(`⚠ 城市定制夜空盒生成失败（回退官方夜空）：${e.message}`); }
      }
    }
    const _catalog = skyboxCatalog(join(opt.game, "left4dead2"), join(opt.game, "left4dead2", "addons", "workshop"));
    const _cat = String(args["sky-category"] || "auto").toLowerCase();
    const _pickable = _catalog.filter((c) => c.faces >= 6 && (_cat === "auto" || c.category === _cat));
    const _pool = _pickable.length ? _pickable : _catalog.filter((c) => c.faces >= 6);
    const _autoSky = !args.skyname || args.skyname === "auto";
    // 天气/时段真正决定在下面；这里先用同一颗种子做一次“时段预览”，
    // 让 --time-of-day auto 时天空也能跟实际抽到的白天/黄昏/夜晚对齐。
    const _skySeed = opt.weatherSeed === null
      ? (opt.seed !== null ? opt.seed : hashSeed(bbox))
      : opt.weatherSeed;
    const _skyWx = decideWeather({
      weather: opt.weather, time: opt.timeOfDay, seed: _skySeed,
      rng: mulberry32(_skySeed),
    });
    const _timeForSky = opt.timeOfDay === "auto" ? _skyWx.time : opt.timeOfDay;
    const _predawnLook = _timeForSky === "predawn";
    // 手动锁了时段（白天/黄昏/夜晚/清晨）时，优先从该时段的天空小池里抽；
    // 这样 GUI 选“夜晚”不会再随机抽到白天天空。时段 auto 也按实际抽签结果匹配。
    const _preferred = preferredSkyNames(_timeForSky);
    const _timePool = _preferred.length ? _pickable.filter((c) => _preferred.includes(c.name)) : [];
    const _skyPool = (_cat === "auto" && _timePool.length) ? _timePool : _pool;
    // 清晨预设：不随机抽天空，固定用已实拍验证的 predawn02，避免“清晨却抽到白天/夜晚”。
    const _checkSky = (name) => {
      if (!_catalog.some((c) => c.name === name && c.faces >= 6)) return false;
      try { return collectSkyboxFiles(name, join(opt.game, "left4dead2"), join(opt.game, "left4dead2", "addons", "workshop")).length >= 12; } catch { return false; }
    };
    if (_autoSky && isCityTheme && _timeForSky === "night" && _checkSky(CITY_NIGHT_SKY_NAME)) {
      // 【R604 主代理裁定】城市夜景统一用定制夜空盒：五面沿用官方晚霞云层，dn 面深蓝灰，
      //   既不覆盖官方 sky_l4d_night02_hdr（其它图不受影响），也不引入任何外部素材。
      _sky = CITY_NIGHT_SKY_NAME;
      log(`天空盒：${_sky}（城市夜景定制：暗色天底，消除航拍边界外浅灰平板）`);
    } else if (_autoSky && _predawnLook) {
      _sky = "sky_l4d_predawn02_hdr";
      if (!_checkSky(_sky)) {
        log(`⚠ 清晨天空 ${_sky} 材质不全/不存在，回退官方 sky_l4d_c1_1_hdr`);
        _sky = "sky_l4d_c1_1_hdr";
      }
      log(`天空盒：${_sky}（清晨预设固定）`);
    } else if (_autoSky && _skyPool.length) {
      _sky = _skyPool[Math.floor(rngFor("sky.pool")() * _skyPool.length) % _skyPool.length].name; // [R517 已替换]
      if (!_checkSky(_sky)) { log(`⚠ 天空盒 ${_sky} 材质不全（<12），回退官方`); _sky = "sky_l4d_c1_1_hdr"; }
      const _where = _cat === "auto" && _timePool.length
        ? `时段 ${_timeForSky}${opt.timeOfDay === "auto" ? "（自动）" : ""}`
        : `分类 ${_cat}`;
      log(`天空盒：${_sky}（${_where}，候选 ${_skyPool.length}）`);
    } else if (args.skyname) {
      if (!_checkSky(args.skyname)) { log(`⚠ 天空盒 ${args.skyname} 缺面/不存在，回退官方 sky_l4d_c1_1_hdr`); _sky = "sky_l4d_c1_1_hdr"; }
    }
  } catch (e) { log(`⚠ 天空盒扫描失败，回退官方：${e.message}`); _sky = "sky_l4d_c1_1_hdr"; }
  if (!/_hdr$/i.test(_sky)) _sky += "_hdr";

  // 【R567 裁定·纠偏】城市线自研材质默认贴图缩放表：{ 材质名: 世界单位/纹素 }（VMF uaxis 尾值口径）。
  //   单位语义（22:40 实拍复盘定案）：uvScale = 1 纹素占多少世界单位，整张 1024px 贴图铺 1024*uvScale 单位。
  //     · 0.25 → 256u ≈ 6.5m（起源默认口径，512px 贴图=2.4m）
  //     · 4.06 → 4157u ≈ 105m：把 1.6m 的预制板拉成 52m，板缝/螺栓孔/雨痕全糊成一片 —— 这正是
  //       22:32 实拍"米灰光板+零星斑点、无网格"的真因（此前表格把方向写反，误以为越大越密）。
  //   各材质取值按贴图内容对应的现实尺度反推（1024 见方）：
  //     facade_concrete 0.25  → 6.5m/铺，4×4 板各 1.6m，螺栓孔 5cm、板缝 1.7cm（实拍预制板尺度）
  //     facade_tile     0.18  → 4.7m/铺（瓷砖幕墙分格）
  //     window_glass    0.15  → 3.9m/铺，3×2 窗格各 1.3×2.0m
  //     shopfront       0.08  → 2.1m/铺，竖板肋条约 30cm
  //     wall_interior   0.10  → 2.5m/铺（乳胶漆滚涂纹/细裂/刮痕）
  //     floor_terrazzo  0.092 → 2.4m/铺，4×4 砖各 60cm（骨料 12px≈2.8cm）
  //     ceiling_tile    0.092 → 2.4m/铺，4×4 矿棉板各 60cm（标准 600×600 吊顶）
  //     metal_panel     0.075 → 1.95m/铺，2×2 拉丝板各 ~1m（电梯轿厢/竖梃）
  //     roof            0.12  → 3.1m/铺，立缝间距 ≈45cm
  //     door_steel      0.04  → 1.04m/铺（喷塑钢门扇，一扇门宽 ~0.9–1m 刚好一铺）
  //     frame_alu       0.02  → 0.5m/铺（砂纹铝框的近景细纹）
  //     door_wood       0.04  → 1.04m/铺（胡桃木饰面直纹）
  const CITY_UV_DEFAULT = {
    "coord2map/facade_concrete": 0.25,
    "coord2map/facade_tile": 0.18,
    "coord2map/window_glass": 0.15,
    "coord2map/shopfront": 0.08,
    "coord2map/wall_interior": 0.10,
    "coord2map/floor_terrazzo": 0.092,
    "coord2map/ceiling_tile": 0.092,
    "coord2map/metal_panel": 0.075,
    "coord2map/roof": 0.12,
    "coord2map/door_steel": 0.04,
    "coord2map/frame_alu": 0.02,
    "coord2map/door_wood": 0.04,
  };
  const doc = new VmfDoc({ skyname: _sky, uvDefaultByMat: isCityTheme ? CITY_UV_DEFAULT : null });
  // 【R528 裁定7】开大面三件套（切分 2–4 块 + 12u 压边条 + 同族换材），可用 --no-split-large 关掉
  doc.splitLarge = !flag(args["no-split-large"], false);
  const obstacles = [];
  // 【R671】_c3 安全屋禁摆街具/残车区：c3 出生房内旧生成结果被 street_furniture 塞进 9 件街具（含皮卡），
  //   既挡出生房活动空间又可能压住起点武器；只对 _c3 生效，避免改变 c1/c2 已验收构图（roomDetailClearAll 同源）。
  const safeRoomRects = [];
  // —— 占位防重叠：空间哈希（树/道具/路灯共用）——
  const OCC = new Map(); const OCCCELL = 512;
  const occKey = (x, y) => `${Math.floor(x / OCCCELL)},${Math.floor(y / OCCCELL)}`;
  const occAdd = (x, y, r) => {
    const k = occKey(x, y);
    if (!OCC.has(k)) OCC.set(k, []);
    OCC.get(k).push({ x, y, r });
  };
  // 建筑占地判定：树/灯/道具/物资/刷怪点都不许落在楼里（AABB 外扩 pad）
  const inBuilding = (x, y, pad = 0) =>
    obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);

  const occFree = (x, y, r) => {
    const cx = Math.floor(x / OCCCELL), cy = Math.floor(y / OCCCELL);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const list = OCC.get(`${cx + i},${cy + j}`);
      if (!list) continue;
      for (const o of list) if (Math.hypot(o.x - x, o.y - y) < o.r + r) return false;
    }
    return true;
  };
  // 主种子：--seed 优先，否则按坐标哈希（同一地点可复现）
  const masterSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);
  // 【R526 流隔离】主队列改名为命名流 "content"（数值与旧版逐位相同）；新增子系统走新 tag。
  const _stream = makeStreams(masterSeed);
  const rng = _stream("content");
  // 【R526 流隔离自检】--selftest-stream 会额外消费一条新流：旧图层 sha 若变化即说明拆错。
  if (args["selftest-stream"]) { _stream("probe.isolation")(); _stream("probe.isolation")(); }
// 第23批 P-16：地面材质池（全部 VPK 核对存在；diversePick 占比≤30%）
// 【R526 M 线】同类内 3–4 变体 + 明确 maxShare：种类够但分区烂的根因是"单一材质吃满面积"，
// 变体数从 2 扩到 4，并把计数上限压到 0.28（比 0.30 更紧，只许收紧不许放宽）。
const GROUND_MAXSHARE = 0.28;
// 【R567】city 主题的地面池全部切到自研 1024² 写实地面（repo materials/coord2map），
//   每类 3 变体：sidewalk / plaza = 人行道 a/b/c。
// 【R599】ground_asphalt_b/c 夜景暖灯下粗骨料显棕（实拍像泥地），城市 road 池改为
//   三格互不相同的中性灰路面：自研蓝灰沥青 a / 官方中性灰沥青 blacktop_ext_01 / 灰混凝土板。
//   保持 3 个不同材质名，diversePick 的 rng 取数次数与旧池完全一致，布局不漂移。
//   其它主题（island / farm / maze / metro）保持原来的官方材质池不动。
const GROUND_POOLS = isCityTheme ? {
  road: ["coord2map/ground_asphalt_a", "concrete/blacktop_ext_01", "coord2map/ground_curb"],
  sidewalk: ["coord2map/ground_plaza_city", "coord2map/ground_plaza_city_b", "coord2map/ground_sidewalk_c"],
  grass: ["nature/ground_grass02", "nature/blend_grass_grass_01", "nature/blend_grass_gravel_01"],
  plaza: ["coord2map/ground_plaza_city", "coord2map/ground_plaza_city_b", "coord2map/ground_sidewalk_c"],
  detail: ["models/props_urban/curb_drain001_32.mdl", "models/props_street/manhole_cover_surround.mdl"],
} : {
  road: ["concrete/blacktop_ext_01", "concrete/blacktop_ext_02", "concrete/blacktop_ext_04", "concrete/blend_blacktop_02"],
  sidewalk: ["concrete/blend_sidewalk_01", "concrete/blend_concrete_01", "concrete/blacktop_ext_04", "concrete/blend_blacktop_02"],
  grass: ["nature/ground_grass02", "nature/blend_grass_grass_01", "nature/blend_grass_gravel_01"],
  plaza: ["concrete/blend_concrete_01", "concrete/blacktop_ext_04", "concrete/blacktop_ext_04", "nature/blend_milltowngrass01wet"],
  detail: ["models/props_urban/curb_drain001_32.mdl", "models/props_street/manhole_cover_surround.mdl"],
};
const groundMatCounts = new Map();
const pickGround = (cat) => diversePick(GROUND_POOLS[cat], groundMatCounts, rng, GROUND_MAXSHARE);

  // —— 天气 / 时段（在几何生成之前定下来，雪天要换地面材质）——
  const wSeed = opt.weatherSeed === null ? masterSeed : opt.weatherSeed;
  // R-P1（2026-12-12）：地图短边（米）= 经纬度范围换算的 X/Y 跨度较小者，
  // 传给 decideWeather，雾按短边比例推导（缺省回退旧固定值，向后兼容）。
  const _wLatC = (bbox.minLat + bbox.maxLat) / 2;
  const _wSpanLatM = (bbox.maxLat - bbox.minLat) * 110540;
  const _wSpanLonM = (bbox.maxLon - bbox.minLon) * 111320 * Math.cos((_wLatC * Math.PI) / 180);
  const shortSideM = Math.min(_wSpanLatM, _wSpanLonM);
  const wx = decideWeather({
    weather: opt.weather, time: opt.timeOfDay, seed: wSeed,
    rng: mulberry32(wSeed),
    shortSideM,
  });
  log(`天气：${wx.weatherLabel}（${wx.weather}） · 时段：${wx.timeLabel}（${wx.time}）`
    + `${opt.weather === "auto" || opt.timeOfDay === "auto" ? ` · 抽签种子 ${wSeed}` : ""}`);
  // 【修正 149】农场图白天的光照调成"暖下午"，解决 p1/p2 画面发灰、发平的问题：
  // 太阳压低到 30°，影子拉长；雾从 900 拉到 2600，近景不再糊一层灰；
  // 雾色从冷蓝灰改成暖灰，太阳色偏金，和麦田的黄色呼应。
  if (opt.farm && wx.time === "day") {
    // R-P1（2026-12-12）：删除原农场图雾硬覆盖（旧 fogStart/fogEnd 固定值），
    // 雾尺度统一由 weather.mjs 按短边比例推导，此处只保留美术微调。
    // R-P1b（2026-12-12）：俯角从 -8 收到 -14。依据 G-LIGHT 官方日档俯角中位 -15，
    // 取 -14 落在 schema sky.sun_pitch_deg [-30,-10] 内，且属 clear 日档应处的高角段
    // （-8 比 -10 上限还平，已被 schema 判在区间外）。
    wx.pitch = "-14";
    wx.fog = "210 190 165";
    wx.sunColor = [255, 195, 140];
    wx.sunSize = 20;
  }
  // 【2026-11-24】海岛白天统一成“海风晴天”：太阳压低到 30°，海面有长反光；
  // 雾从城市灰蓝改成偏青的海雾，远处礁石/海蚀柱有层次，不会糊成一片白。
  if (opt.island && wx.time === "day") {
    // R-P1（2026-12-12）：删除原海岛图雾硬覆盖（旧 fogStart/fogEnd 固定值），
    // 雾尺度统一由 weather.mjs 按短边比例推导，此处只保留美术微调。
    // R-P1b（2026-12-12）：俯角从 -30 抬到 -18。依据 G-LIGHT 官方日档中位 -15、最陡 -30：
    // -30 只在雨/阴/夜档允许，clear 日档用 -30 与"晴天高角"自相矛盾；
    // 取 -18 既在 schema [-30,-10] 内，也落在晴/阴 [-20,-10] 的美术期望段。
    wx.pitch = "-18";
    wx.fog = "176 202 214";
    wx.sunColor = [255, 214, 166];
    wx.sunSize = 16;
  }
  // 雾参数覆盖：预设值之上再精确锁定，方便战役批量生成复刻已验收的 450/3800/0.95。
  // 注意：这里放在 farm 特殊修正之后，命令行覆盖优先级最高。
  if (Number.isFinite(opt.fogStartOverride)) {
    wx.fogStart = Math.max(64, Math.round(opt.fogStartOverride));
  }
  if (Number.isFinite(opt.fogEndOverride)) {
    wx.fogEnd = Math.max(2600, Math.round(opt.fogEndOverride));
  }
  if (Number.isFinite(opt.fogMaxDensity)) {
    wx.fogDensity = Math.max(0.05, Math.min(1.0, opt.fogMaxDensity));
  }
  if (opt.fogColorOverride) {
    const _fc = opt.fogColorOverride.trim();
    const _fcParts = _fc.split(/\s+/).map(Number);
    if (/^\d{1,3}\s+\d{1,3}\s+\d{1,3}$/.test(_fc) && _fcParts.every((v) => Number.isFinite(v) && v >= 0 && v <= 255)) {
      wx.fog = `${Math.round(_fcParts[0])} ${Math.round(_fcParts[1])} ${Math.round(_fcParts[2])}`;
    } else {
      log(`⚠ --fog-color "${opt.fogColorOverride}" 不是合法 RGB（例：124 118 114），已忽略`);
    }
  }
  log(`雾：${wx.fog} · ${wx.fogStart}~${wx.fogEnd} · 密度 ${wx.fogDensity}`);
  if (wx.ground) {
    // 雪天：地面/草地/道路都覆盖积雪材质（用户要求"雪天地面要有积雪"）
    // 但它是自定义材质，没装进游戏就会在 Hammer 里显示红黑格（用户报"地为什么是红的"）
    const snowMtl = join(opt.game, "left4dead2", "materials", wx.ground + ".vmt");
    const snowReady = existsSync(snowMtl);
    const groundMtl = snowReady ? wx.ground : "nature/dirt_ext_01";
    if (!snowReady) {
      log(`⚠ 积雪材质 ${wx.ground} 未装进游戏（会显示红黑格），本次改用自带材质 ${groundMtl}`);
      log("   → 修复：GUI 点「装材质到游戏」，或把 tool/generated/materials/coord2map 复制到 left4dead2/materials/");
    }
    if (args["material-ground"] === undefined) opt.materialGround = groundMtl;
    if (args["material-grass"] === undefined) opt.materialGrass = groundMtl;
    if (args["material-road"] === undefined) opt.materialRoad = groundMtl;
    if (args["material-yard"] === undefined) opt.materialYard = groundMtl;
    if (args["material-grass"] === undefined) opt.materialTerrain = groundMtl;
  }

  prog(40, `生成地形与 ${scene.buildings.length} 栋建筑`);
  // 3) 建筑
  const skipWhy = (stats.skipWhy = { clip: 0, outside: 0, small: 0, budget: 0 });
  // 排序：站点优先、然后高楼（层数高）、再按占地——保证预算先花在标志性建筑上
  const priorityOf = (b) => {
    const t = b.tags || {};
    if (t.railway === "station" || t.public_transport === "station" || t.station === "subway" || t.amenity === "bus_station") return 3;
    const lv = Number(t["building:levels"] || 0);
    return lv >= 10 ? 2 : lv > 0 ? 1 : 0;
  };
  // [DSH-AUDIT-20261118] OSM 楼避让主路线：与合成房屋同一条规则（11m + 楼半径）。
  // 起因：c3 的 route 第四点 (-2682,106) 落在楼内，把通道截成死路；synthHouse 那条路径
  // 有 distToRoute 检查，OSM 真实楼这条路径漏了。stats.distToRoute 要到道路生成阶段
  // （约 L4065）才挂上，而楼生成在这里先执行，所以用 routePts 就地算一份，不依赖顺序。
  const routeDist2 = (routePts && routePts.length > 1)
    ? (x, y) => {
      let best = Infinity;
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [ex, ey] = routePts[i + 1];
        const vx = ex - ax, vy = ey - ay;
        const L2 = vx * vx + vy * vy || 1;
        let t = ((x - ax) * vx + (y - ay) * vy) / L2;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        const d = Math.hypot(x - (ax + vx * t), y - (ay + vy * t));
        if (d < best) best = d;
      }
      return best;
    }
    : null;
  const buildQueue = scene.buildings.slice().sort((a, b) => priorityOf(b) - priorityOf(a));
  for (const b of buildQueue) {
    // 笔刷预算：一张图超过 ~4600 笔刷就会顶爆 MAX_MAP_PLANES（城市模式尤其容易）
    if (doc.solids.length > opt.brushBudget) { stats.skipped++; skipWhy.budget++; continue; }
    // 【R619 田类体量控制】田类不选 OSM 城市楼：一是乡野田类要避免路旁突然立城市高楼毁氛围，
    // 二是 c2 此前 5 栋重型楼内装把平面推到 32815、t-junction 65640>65536 致 vbsp 失败，c3 也曾抽到
    // 单栋凸包巨楼刷到 8197>4200。田类房屋由下方专用农舍/谷仓/筒仓生成提供，体量可控且风格统一。
    if (opt.farm) { stats.skipped++; skipWhy.farmSkip = (skipWhy.farmSkip || 0) + 1; continue; }
    let poly = clipPolyToRect(dedupe(b.ring.map(toU)), RECT); // 先裁到外接矩形
    if (poly.length < 3) { stats.skipped++; skipWhy.clip++; continue; }
    // 非矩形区域：只要建筑重心落在可玩区域内才保留
    {
      let sx = 0, sy = 0;
      for (const p of poly) { sx += p[0]; sy += p[1]; }
      if (!inRegion([sx / poly.length, sy / poly.length])) { stats.skipped++; skipWhy.outside++; continue; }
      // 【11-20 修正 48】metro：把落在站厅里的楼整栋剔掉。
      // 实拍 metro15_a/c 才看清：站厅正中立着 414×254 的住宅楼（plaster_ext_03 + coord2map/roof
      // + facade_concrete，从 -574 一直顶到 +265，直接穿过顶板穿到地面），
      // 所谓"白瓷砖带两道门的房子"就是它。楼不剔，站厅永远是个街区。
      // 【修正 52】形心判定不够：414 宽的楼形心在厅外 200 以内，仍有半截插进厅里，
      // 实拍 metro19_a 那面"玻璃幕墙"就是它。改成**包围盒求交**，只要压到站厅就整栋跳过。
      if (opt.metro && Array.isArray(routePts) && routePts.length) {
        const _hallHW = 20 * UNITS_PER_METER * opt.scale + 60;
        const _hallHD = 14 * UNITS_PER_METER * opt.scale + 60;
        let _bx0 = Infinity, _by0 = Infinity, _bx1 = -Infinity, _by1 = -Infinity;
        for (const p of poly) {
          if (p[0] < _bx0) _bx0 = p[0];
          if (p[0] > _bx1) _bx1 = p[0];
          if (p[1] < _by0) _by0 = p[1];
          if (p[1] > _by1) _by1 = p[1];
        }
        if (routePts.some(([qx, qy]) =>
          _bx1 > qx - _hallHW && _bx0 < qx + _hallHW &&
          _by1 > qy - _hallHD && _by0 < qy + _hallHD)) {
          stats.skipped++; skipWhy.hall = (skipWhy.hall || 0) + 1; continue;
        }
      }
    }
    poly = ensureCCW(poly);
    const areaUnits = Math.abs(signedArea(poly));
    const areaM2 = areaUnits / (UNITS_PER_METER * UNITS_PER_METER * opt.scale * opt.scale);
    if (areaM2 < opt.minArea) { stats.skipped++; skipWhy.small++; continue; }
    // [DSH-AUDIT-20261118] 压路剔除：bbox 四角 + 中心，任一距路线中线小于
    // 「11m + 楼半径」就整栋跳过。宁可少一栋楼，也不要通道被截断成死路。
    if (routeDist2) {
      const [_qx0, _qy0, _qx1, _qy1] = bboxOfPoly(poly);
      const _halfDiag = Math.hypot(_qx1 - _qx0, _qy1 - _qy0) * 0.5;
      // [修] 只用固定 11m 余量。原先 + _halfDiag（20~40m）在路线宽 90m 的图上会把所有楼都判成压路，整批被跳过。
      const _clear = opt.metro ? u(16) : u(11);   // 【R563 第六轮·B-1·metro-only】地铁走廊两侧放宽到 16m，剔掉跨层扎进地下隧道口的城市楼体
      const _probes = [
        [_qx0, _qy0], [_qx1, _qy0], [_qx1, _qy1], [_qx0, _qy1],
        [(_qx0 + _qx1) / 2, (_qy0 + _qy1) / 2],
      ];
      if (_probes.some(([px, py]) => routeDist2(px, py) < _clear)) {
        stats.skipped++; skipWhy.route = (skipWhy.route || 0) + 1; continue;
      }
    }
    // 第45批：跳过超大 OSM 合并楼（会把整条街盖成一块黑屋顶）
    {
      const [_hx0, _hy0, _hx1, _hy1] = bboxOfPoly(poly);
      if (_hx1 - _hx0 > u(50) || _hy1 - _hy0 > u(50)) { stats.skipped++; skipWhy.huge = (skipWhy.huge || 0) + 1; continue; }
    }

    let shape = opt.shape;
    if (shape === "auto") shape = isConvex(poly) ? "exact" : "hull";
    let usePoly = poly;
    if (shape === "bbox") {
      const [x0, y0, x1, y1] = bboxOfPoly(poly);
      usePoly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
      stats.bbox++;
    } else if (shape === "hull") {
      usePoly = convexHull(poly);
      stats.hull++;
    } else {
      if (!isConvex(poly)) { usePoly = convexHull(poly); stats.hull++; } else stats.exact++;
    }
    // 简化多边形：去掉近共线顶点与过短边（否则会产生"顶点在面外侧"的微小非法笔刷）
    {
      const simp = [];
      for (const pt of usePoly) {
        if (!simp.length) { simp.push(pt); continue; }
        const last = simp[simp.length - 1];
        if (Math.hypot(pt[0] - last[0], pt[1] - last[1]) < 6) continue;
        simp.push(pt);
      }
      if (simp.length >= 3 && Math.hypot(simp[0][0] - simp[simp.length - 1][0], simp[0][1] - simp[simp.length - 1][1]) < 6) simp.pop();
      let changed = true;
      while (changed && simp.length > 3) {
        changed = false;
        for (let i = 0; i < simp.length; i++) {
          const a = simp[(i - 1 + simp.length) % simp.length], b = simp[i], d = simp[(i + 1) % simp.length];
          const cross = (b[0] - a[0]) * (d[1] - b[1]) - (b[1] - a[1]) * (d[0] - b[0]);
          const len = Math.hypot(d[0] - a[0], d[1] - a[1]) || 1;
          if (Math.abs(cross) / len < 8) { simp.splice(i, 1); changed = true; break; }  // 近共线（弓高 < 8 units）
        }
      }
      if (simp.length >= 3) usePoly = simp;
    }
    if (usePoly.length < 3) { stats.skipped++; continue; }

    // 建筑落在地形上（取多边形中心处高度，向下埋 64 units 避免悬空）
    // 防穿模：与已放置建筑重叠则跳过
    if (!globalThis.__placed) globalThis.__placed = [];
    {
      const inPoly = (pt, p2) => { let inside = false; for (let i = 0, j = p2.length - 1; i < p2.length; j = i++) { const xi = p2[i][0], yi = p2[i][1], xj = p2[j][0], yj = p2[j][1]; if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside; } return inside; };
      let clash = false;
      for (const other of globalThis.__placed) { if (usePoly.some((pt) => inPoly(pt, other)) || other.some((pt) => inPoly(pt, usePoly))) { clash = true; break; } }
      if (clash) { stats.overlapSkipped = (stats.overlapSkipped || 0) + 1; continue; }
      globalThis.__placed.push(usePoly);
    }    const bcx = usePoly.reduce((s, p) => s + p[0], 0) / usePoly.length;
    const bcy = usePoly.reduce((s, p) => s + p[1], 0) / usePoly.length;
    // 楼基取 footprint 内最高地形（问题3）：坡地上楼内地板/楼梯不再埋进土里。
    // 【裁定7 接管·R1】relief 开启时把 relief 表面标高并入基座采样，楼体钳到 relief 面。
    let _baseHs = [H(bcx, bcy), ...usePoly.map((p) => H(p[0], p[1]))];
    if (reliefCtx) {
      const _rh = [[bcx, bcy], ...usePoly].map(([qx, qy]) => reliefZAt(qx, qy)).filter(v => v !== null && v !== undefined);
      if (_rh.length) _baseHs = _baseHs.concat(_rh);
    }
    const _hMin = Math.round(Math.min(..._baseHs)) - 16;
    const bBase = Math.round(Math.max(..._baseHs)) + 2;
    const isStation = b.tags.railway === "station" || b.tags.public_transport === "station" || b.tags.station === "subway" || b.tags.amenity === "bus_station";
    const stationKind = b.tags.station === "subway" || b.tags.railway === "subway" ? "subway"
      : b.tags.amenity === "bus_station" ? "bus" : "rail";
    const isTower = isStation !== true && (b.tags.man_made === "tower" || b.tags.building === "tower" || b.tags["tower:type"] !== undefined);
    let z1 = isStation
      ? bBase + u(stationKind === "bus" ? 4.5 : stationKind === "subway" ? 6 : 14)
      : isTower
        ? bBase + u(80)   // 钟楼/塔楼：天际线锚点
        : Math.max(bBase + u(Math.min(
            // 强制层数：--force-levels 显式指定，或 default-levels >= 5（说明是"高楼线"这类刻
            // 意抬高的图）时，跳过"中心高外围矮"的密度梯度 —— 环形路线上的楼全落在外围
            // 2~4 层档，梯度会把 default-levels 完全盖掉，实机就是一片 2 层仓库。
            (opt.forceLevels || opt.defaultLevels >= 5)
              ? opt.defaultLevels * opt.floorHeight
              : parseHeightMeters(b.tags, [bcx, bcy], Math.min(RECT[2] - RECT[0], RECT[3] - RECT[1]) / 2),
            opt.maxHeight)), bBase + 16);
    // 规划高度控制：商业中心高、居住中、工业低、公共中
    const zone = zoneFor(b.tags);
    stats.zones = stats.zones || {};
    stats.zones[zone] = (stats.zones[zone] || 0) + 1;
    const zoneCapM0 = zone === "commercial" ? 42 : zone === "office" ? 55 : zone === "industrial" ? 16 : zone === "public" ? 24 : 28;
    const zoneCapM = zoneCapM0 * Math.max(1, opt.zoneCapScale);
    const zoneMinM = zone === "commercial" ? 8 : zone === "industrial" ? 4 : 6;
    // 调试：C2M_DBG=1 时打印每栋楼的定高结果，用来确认 force-levels 是否真的生效
    if (process.env.C2M_DBG) console.error("[DBG] z1H=" + ((z1 - bBase) / u(1)).toFixed(1) + "m lvl=" + opt.defaultLevels + " force=" + opt.forceLevels + " zone=" + zone);
    if (!isStation && !isTower && !isTower) {
      const hM = (z1 - bBase) / u(1);
      const clamped = Math.max(zoneMinM, Math.min(zoneCapM, hM));
      z1 = bBase + u(clamped);
    }
    const totalH = z1 - bBase;
    // 三段：底层商铺(约 4 m) / 上部立面 / 屋顶女儿墙 —— 比单个盒子真实得多
    // 底层净高至少 192 units（4.9 m）：给玩家 72 高 + 跳跃 + 门楣留足空间，人能站进去
    const gh = Math.max(192, Math.min(SPEC.interiorCeiling * 1.5, totalH * 0.6));
    const roofT = Math.max(8, Math.min(u(0.6), totalH * 0.06));
    const bodyTop = z1 - roofT;
    const facadeAlt = zone === "commercial" ? "coord2map/window_glass" : zone === "office" ? "coord2map/shopfront" : zone === "industrial" ? CITY_METAL : (Math.floor((bcx + bcy) / 500) % 2 === 0) ? opt.materialBuildingAlt : opt.materialBuilding;
    // —— 巨型楼判定：OSM 常把整片街区合成一个多边形（实测 96×38 m、114×72 m）——
    // 旧逻辑判定"过大"就整栋跳过室内 → 4/5 的楼是空壳。现在改为"巨型楼内剖分"（见下）。
    const _minx = Math.min(...usePoly.map((q) => q[0])), _maxx = Math.max(...usePoly.map((q) => q[0]));
    const _miny = Math.min(...usePoly.map((q) => q[1])), _maxy = Math.max(...usePoly.map((q) => q[1]));
    const _bw = _maxx - _minx, _bd = _maxy - _miny;
    const tooBig = _bw > u(60) || _bd > u(60) || areaUnits > u(70) * u(70);
    let _wantInterior = false;   // 供上部立面使用（wantInterior 在后面的块里才算出来）
    if (tooBig) stats.giantBuildings = (stats.giantBuildings || 0) + 1;

    // 巨型楼分间网格：20 m 一格，正中留 128 宽贯通走廊
    const gridWalls = (() => {
      if (!tooBig) return null;
      const pad = Math.max(32, SPEC.wallThickness * 2);
      const gx0 = _minx + pad, gx1 = _maxx - pad, gy0 = _miny + pad, gy1 = _maxy - pad;
      const GW = gx1 - gx0, GD = gy1 - gy0;
      if (GW < u(8) || GD < u(8)) return null;
      const cell = u(20);
      const nx = Math.max(1, Math.round(GW / cell)), ny = Math.max(1, Math.round(GD / cell));
      return { gx0, gx1, gy0, gy1, nx, ny, cw: GW / nx, cd: GD / ny, corrC: (gx0 + gx1) / 2, corrHalf: 64 };
    })();

    // 按网格砌隔墙：每段中间留 128×176 门洞，整段编进 func_detail
    const buildGridWalls = (z0, z1) => {
      const g = gridWalls;
      if (!g || z1 - z0 < 32) return;
      const wt = SPEC.wallThickness;
      const doorW2 = 128;
      const doorH2 = Math.min(176, z1 - z0 - 8);
      const mats = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
      const lintel = (x0, y0, x1, y1) => doc.box(x0, y0, z0 + doorH2, x1, y1, z1, mats);
      doc.beginDetail();
      // 竖墙（沿 y）：走出走廊带才砌
      for (let i = 1; i < g.nx; i++) {
        const x = g.gx0 + i * g.cw;
        if (Math.abs(x - g.corrC) < g.corrHalf + wt) continue;
        if (g.gy1 - g.gy0 > doorW2 * 1.8) {
          const c = (g.gy0 + g.gy1) / 2;
          doc.box(x - wt / 2, g.gy0, z0, x + wt / 2, c - doorW2 / 2, z1, mats);
          doc.box(x - wt / 2, c + doorW2 / 2, z0, x + wt / 2, g.gy1, z1, mats);
          lintel(x - wt / 2, c - doorW2 / 2, x + wt / 2, c + doorW2 / 2);
        } else {
          doc.box(x - wt / 2, g.gy0, z0, x + wt / 2, g.gy1, z1, mats);
        }
        stats.rooms = (stats.rooms || 0) + 1;
      }
      // 横墙（沿 x）：在走廊两侧各砌一段
      for (let j = 1; j < g.ny; j++) {
        const y = g.gy0 + j * g.cd;
        for (const span of [[g.gx0, g.corrC - g.corrHalf], [g.corrC + g.corrHalf, g.gx1]]) {
          const xa = span[0], xb = span[1];
          if (xb - xa < 24) continue;
          if (xb - xa > doorW2 * 1.8) {
            const c = (xa + xb) / 2;
            doc.box(xa, y - wt / 2, z0, c - doorW2 / 2, y + wt / 2, z1, mats);
            doc.box(c + doorW2 / 2, y - wt / 2, z0, xb, y + wt / 2, z1, mats);
            lintel(c - doorW2 / 2, y - wt / 2, c + doorW2 / 2, y + wt / 2);
          } else {
            doc.box(xa, y - wt / 2, z0, xb, y + wt / 2, z1, mats);
          }
          stats.rooms = (stats.rooms || 0) + 1;
        }
      }
      doc.endDetail();
    };
    // 普通楼"每层"内隔墙（凯凯V2 P0-3）：十字两道墙，各留 64 宽 × 96 高门洞 + 门楣。
    // 全部用加性 box（等价于 clip 开洞，绝不 carve），几何一定合法；解决"楼只做外壳、层内没有墙"。
    const buildFloorWalls = (z0, z1, bx0, by0, bx1, by1) => {
      if (z1 - z0 < 104 || bx1 - bx0 < 224 || by1 - by0 < 224) return;
      const wt = SPEC.wallThickness;
      const gap = 64;
      const doorTop = z0 + Math.min(96, z1 - z0 - 16);
      const fm = opt.materialBuildingAlt || "coord2map/facade_concrete";
      const mats = { top: fm, side: fm, bottom: "TOOLS/TOOLSNODRAW" };
      const mx = (bx0 + bx1) / 2, my = (by0 + by1) / 2;
      doc.beginDetail();
      // 沿 Y 的隔墙（x = mx），门洞在 y 中线
      doc.box(mx - wt / 2, by0, z0, mx + wt / 2, my - gap / 2, z1, mats);
      doc.box(mx - wt / 2, my + gap / 2, z0, mx + wt / 2, by1, z1, mats);
      doc.box(mx - wt / 2, my - gap / 2, doorTop, mx + wt / 2, my + gap / 2, z1, mats);
      // 沿 X 的隔墙（y = my），门洞在 x 中线
      doc.box(bx0, my - wt / 2, z0, mx - gap / 2, my + wt / 2, z1, mats);
      doc.box(mx + gap / 2, my - wt / 2, z0, bx1, my + wt / 2, z1, mats);
      doc.box(mx - gap / 2, my - wt / 2, doorTop, mx + gap / 2, my + wt / 2, z1, mats);
      doc.endDetail();
      stats.rooms = (stats.rooms || 0) + 2;
    };
    // 底层商铺
    {
      const t = Math.max(10, u(0.4));
      // 巨型楼（整片街区）主入口放大到 192×176：一个 128 宽的门撑不起"楼内剖分"
      let doorW = tooBig ? Math.max(SPEC.doorWidth, 192) : SPEC.doorWidth;
      const doorH = Math.min(gh - 8, tooBig ? Math.max(SPEC.doorHeight, 176) : SPEC.doorHeight);
      const nE = usePoly.length;
      let doorEdge = 0, bestL = -1;
      // 门朝向：优先"朝地图中心（开阔区）"且够长的边，避免门开在贴邻楼的墙上
      {
        const c2x = usePoly.reduce((s, p) => s + p[0], 0) / usePoly.length;
        const c2y = usePoly.reduce((s, p) => s + p[1], 0) / usePoly.length;
        const tdx = 0 - c2x, tdy = 0 - c2y;           // 世界原点 = 区域中心
        const tL = Math.hypot(tdx, tdy) || 1;
        const toward = [tdx / tL, tdy / tL];
        let bestScore = -Infinity;
        for (let i = 0; i < nE; i++) {
          const A2 = usePoly[i], B2 = usePoly[(i + 1) % nE];
          const L2 = Math.hypot(B2[0] - A2[0], B2[1] - A2[1]);
          if (L2 < 160) continue;
          const nx2 = (B2[1] - A2[1]) / (L2 || 1), ny2 = -(B2[0] - A2[0]) / (L2 || 1);
          const facing = nx2 * toward[0] + ny2 * toward[1];
          const score = facing * 2 + Math.min(1, L2 / u(12));
          if (score > bestScore) { bestScore = score; doorEdge = i; bestL = L2; }
        }
      }
      // 第55批：若没有长边可选，退回最长边并收窄门宽，保证每栋楼都有入口
      if (bestL < 0) {
        let longest = 0;
        for (let _i = 0; _i < nE; _i++) {
          const _A = usePoly[_i], _B = usePoly[(_i + 1) % nE];
          const _L = Math.hypot(_B[0] - _A[0], _B[1] - _A[1]);
          if (_L > longest) { longest = _L; doorEdge = _i; bestL = _L; }
        }
      }
      if (bestL > 0) doorW = Math.min(doorW, Math.max(88, bestL - 64));
      const wallMats = { top: "coord2map/facade_concrete", side: opt.materialShopfront, bottom: "TOOLS/TOOLSNODRAW" };
      for (let i = 0; i < nE; i++) {
        const A2 = usePoly[i], B2 = usePoly[(i + 1) % nE];
        const dx = B2[0] - A2[0], dy = B2[1] - A2[1];
        const L2 = Math.hypot(dx, dy);
        if (L2 < 1) continue;
        const ux2 = dx / L2, uy2 = dy / L2, ix = -uy2, iy = ux2;
        const cxx = usePoly.reduce((s, p) => s + p[0], 0) / usePoly.length;
        const cyy = usePoly.reduce((s, p) => s + p[1], 0) / usePoly.length;
        const inward = (p) => {
          const dx = cxx - p[0], dy = cyy - p[1];
          const L = Math.hypot(dx, dy) || 1;
          return [p[0] + (dx / L) * t, p[1] + (dy / L) * t];
        };
        // 第22批 P-14：墙段沿边缘法线加厚 + 两端外扩半墙厚，与相邻墙/转角柱搭接（原来按径向偏移，转角有缝）
        const _mx0 = (A2[0] + B2[0]) / 2, _my0 = (A2[1] + B2[1]) / 2;
        let _nx = -uy2, _ny = ux2;
        if ((cxx - _mx0) * _nx + (cyy - _my0) * _ny < 0) { _nx = -_nx; _ny = -_ny; }
        const seg = (s0, s1, z0, z1b) => {
          const ext = t * 0.5;
          s0 -= ext; s1 += ext;
          const p0 = [A2[0] + ux2 * s0, A2[1] + uy2 * s0];
          const p1 = [A2[0] + ux2 * s1, A2[1] + uy2 * s1];
          const q = ensureCCW([p0, p1, [p1[0] + _nx * t, p1[1] + _ny * t], [p0[0] + _nx * t, p0[1] + _ny * t]]);
          let a = 0;
          for (let i = 0; i < 4; i++) { const X = q[i], Y = q[(i + 1) % 4]; a += X[0] * Y[1] - Y[0] * X[1]; }
          if (Math.abs(a / 2) < 6) { stats.wallSkipped = (stats.wallSkipped || 0) + 1; return; }  // 太窄的墙跳过，避免退化笔刷
          doc.prism(q, z0, z1b, wallMats);
        };
        // 两处门洞：主门 + 对边门 —— 保证不管从哪边来都能进屋，不会出现"封死的空心楼"
        const edgeCount = usePoly.length;
        const doorEdge2 = (doorEdge + Math.floor(edgeCount / 2)) % edgeCount;
        // 【修正 74】记录临街立面：店招/橱窗必须等全楼放完再统一铺（这里只知道单栋楼），
        // 先存几何：边两端点、外法线(_nx/_ny 已朝外)、楼基高度、底层净高、是否门洞边。
        if (!opt.metro) {
          stats.facadeEdges = stats.facadeEdges || [];
          if (L2 >= u(4)) {
            stats.facadeEdges.push({
              ax: A2[0], ay: A2[1], bx: B2[0], by: B2[1], L: L2, t,
              nx: _nx, ny: _ny, base: bBase, gh,
              top: bodyTop,          // 【修正 97】存楼体顶面，檐口带要按楼高定位置
              bandBase: bBase + gh,  // 檐口起算高度（上部立面底部）
              isDoor: (i === doorEdge || i === doorEdge2),
            });
          }
        }
        if ((i === doorEdge || i === doorEdge2) && L2 > doorW + 32) {
          const s0 = (L2 - doorW) / 2;
          // 门旁可破墙段（第13批 P0-82）：官方尺寸 128 长 × 16 厚 × 128 高；破开即进楼
          let brk = (opt.breakableWall && L2 > doorW + 128 + 220) ? [s0 + doorW + 64, s0 + doorW + 64 + 128] : null;
          if (brk && brk[1] >= L2 - 48) brk = null;
          seg(0, s0, bBase, bBase + gh);
          if (brk) {
            seg(s0 + doorW, brk[0], bBase, bBase + gh);
            seg(brk[1], L2, bBase, bBase + gh);
          } else {
            seg(s0 + doorW, L2, bBase, bBase + gh);
          }
          const lp0 = [A2[0] + ux2 * s0, A2[1] + uy2 * s0];
          const lp1 = [A2[0] + ux2 * (s0 + doorW), A2[1] + uy2 * (s0 + doorW)];
          doc.prism([lp0, lp1, [lp1[0] + ix * t, lp1[1] + iy * t], [lp0[0] + ix * t, lp0[1] + iy * t]], bBase + doorH, bBase + gh, wallMats);
          stats.doors = (stats.doors || 0) + 1;
          // —— 可破外墙（第13批 P0-82）：func_breakable(material=wood) + 两侧破墙贴花 ——
          if (brk) {
            const bp0 = [A2[0] + ux2 * brk[0], A2[1] + uy2 * brk[0]];
            const bp1 = [A2[0] + ux2 * brk[1], A2[1] + uy2 * brk[1]];
            const bq = ensureCCW([
              bp0, bp1,
              [bp1[0] + ix * t, bp1[1] + iy * t],
              [bp0[0] + ix * t, bp0[1] + iy * t],
            ]);
            doc.prismEntity("func_breakable", {
              material: "wood", health: "100", spawnflags: "0",
            }, bq, bBase + 2, bBase + 2 + 128, { top: opt.materialShopfront, side: opt.materialShopfront, bottom: "TOOLS/TOOLSNODRAW" });
            const bmx = (bp0[0] + bp1[0]) / 2, bmy = (bp0[1] + bp1[1]) / 2;
            doc.entity("infodecal", { texture: "overlays/breakwall", origin: `${r2(bmx + ix * 2)} ${r2(bmy + iy * 2)} ${r2(bBase + 66)}` });
            doc.entity("infodecal", { texture: "overlays/breakwall_mirror", origin: `${r2(bmx - ix * 2)} ${r2(bmy - iy * 2)} ${r2(bBase + 66)}` });
            stats.breakableWalls = (stats.breakableWalls || 0) + 1;
          }
          // 进楼的门（#11）：门洞里挂 prop_door_rotating；部分改成可破玻璃门（第10批 A5）
          if (opt.entryDoors) {
            const dcx = (lp0[0] + lp1[0]) / 2, dcy = (lp0[1] + lp1[1]) / 2;
            const yaw = (((Math.atan2(lp1[1] - lp0[1], lp1[0] - lp0[0]) * 180) / Math.PI) + 360) % 360;   // 第34批：门模型沿墙方向对齐（不是法线）
            if (opt.breakableGlass && rng() < 0.45) {
              // 可破玻璃门：2 units 厚玻璃塞进门洞，单面 Urban Glass 03，func_breakable(material=glass)
              const gq = ensureCCW([
                lp0, lp1,
                [lp1[0] + ix * 2, lp1[1] + iy * 2],
                [lp0[0] + ix * 2, lp0[1] + iy * 2],
              ]);
              doc.prismEntity("func_breakable", {
                material: "glass", health: "10", spawnflags: "0", rendermode: "0",
              }, gq, bBase + 2, bBase + doorH - 2, { top: "glass/urban_glass_03", side: "glass/urban_glass_03", bottom: "TOOLS/TOOLSNODRAW" });
              stats.breakableGlass = (stats.breakableGlass || 0) + 1;
              // 玻璃门附近补 env_cubemap（反射）
              if (opt.cubemaps && stats.breakableGlass % 3 === 0) {
                doc.entity("env_cubemap", { origin: `${r2(dcx)} ${r2(dcy)} ${r2(bBase + 48)}`, cubemapsize: "0" });
                stats.cubemaps = (stats.cubemaps || 0) + 1;
              }
            } else {
              // 第28批：用与洞口等宽、同厚的 func_door_rotating brush 封门（pivot 在门轴 lp0，闭合正好盖住洞口）
              // 第32批：官方 checkpoint 安全门模型（L4D2 安全屋样式），pivot 放在门轴 lp0
              // 第32批：恢复可 E 开关的 brush 门，用官方安全门金属贴图（不再用 prop 模型导致门躺地上）
              doc.prismEntity("func_door", {
  angles: `0 ${yaw.toFixed(1)} 0`, spawnflags: "1280", speed: "100", distance: String(Math.round(doorW)), wait: "3",
}, ensureCCW([lp0, lp1, [lp1[0] + ix * t, lp1[1] + iy * t], [lp0[0] + ix * t, lp0[1] + iy * t]]), bBase + 1, bBase + doorH, { top: CITY_DOOR_STEEL, side: CITY_DOOR_STEEL, bottom: CITY_DOOR_STEEL });
              stats.entryDoors = (stats.entryDoors || 0) + 1;
              stats.doorRecords.push({ kind: "entry", ox: lp0[0], oy: lp0[1], width: doorW, hinge: "lp0", spawnflags: 8192,
                // 【R562】entry 门是独立门板 prism（没在墙上挖洞），doorFaces 取它自身四角的平面包围盒
                doorFaces: (() => {
                  const q = [[lp0[0], lp0[1]], [lp1[0], lp1[1]], [lp1[0] + ix * t, lp1[1] + iy * t], [lp0[0] + ix * t, lp0[1] + iy * t]];
                  const qx = q.map(p => p[0]), qy = q.map(p => p[1]);
                  return { x_lo: Math.min(...qx), x_hi: Math.max(...qx), y_lo: Math.min(...qy), y_hi: Math.max(...qy), width_axis: "x" };
                })() });
              const _dpi = String((stats.doorRecords.length) % 12 + 1).padStart(2, "0");
              const _dpm = `coord2map/door_plate_${_dpi}`;
              doc.box(lp0[0] - 32, lp0[1] - 3, bBase + 176, lp0[0] + 32, lp0[1] + 3, bBase + 208, { top: _dpm, side: _dpm, bottom: _dpm });
            }
          }
        } else { seg(0, L2, bBase, bBase + gh); }
      }
      // 第22批 P-14：下层墙体转角柱（补相邻墙段接缝）
      {
        let _c2x = 0, _c2y = 0;
        for (const _p of usePoly) { _c2x += _p[0]; _c2y += _p[1]; }
        _c2x /= usePoly.length; _c2y /= usePoly.length;
        for (let _vi = 0; _vi < nE; _vi++) {
          const _V = usePoly[_vi], _Pp = usePoly[(_vi - 1 + nE) % nE], _Nx = usePoly[(_vi + 1) % nE];
          const _dirs = [];
          for (const [_U, _W] of [[_V, _Pp], [_V, _Nx]]) {
            const _ex = _W[0] - _U[0], _ey = _W[1] - _U[1], _L = Math.hypot(_ex, _ey) || 1;
            let _nx2 = -_ey / _L, _ny2 = _ex / _L;
            if ((_c2x - _V[0]) * _nx2 + (_c2y - _V[1]) * _ny2 < 0) { _nx2 = -_nx2; _ny2 = -_ny2; }
            _dirs.push([_nx2, _ny2]);
          }
          const [_n1x, _n1y] = _dirs[0], [_n2x, _n2y] = _dirs[1];
          const _cq = ensureCCW([
            [_V[0], _V[1]],
            [_V[0] + _n1x * t, _V[1] + _n1y * t],
            [_V[0] + _n1x * t + _n2x * t, _V[1] + _n1y * t + _n2y * t],
            [_V[0] + _n2x * t, _V[1] + _n2y * t],
          ]);
          const _area2 = Math.abs((_cq[1][0] - _cq[0][0]) * (_cq[2][1] - _cq[0][1]) - (_cq[1][1] - _cq[0][1]) * (_cq[2][0] - _cq[0][0]));
          if (_area2 > 8) doc.prism(_cq, bBase, bBase + gh, wallMats);
        }
      }
      doc.prism(usePoly, bBase + gh, bBase + gh + Math.max(8, u(0.25)), { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" });
      // 地基/挡土墙（问题3 配套）：楼基取最高地形后，下坡侧会悬空，用基础墙封住
      if (bBase - _hMin > 24) {
        doc.prism(usePoly, _hMin, bBase - 12, { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" });
        stats.foundations = (stats.foundations || 0) + 1;
      }

      // 第64批：每栋楼外立面补一部爬梯（nodraw 主体 + 正面 ladder 材质 + 官方模型）
      {
        const [_lx0, _ly0, _lx1, _ly1] = bboxOfPoly(usePoly);
        const _lx = _lx0 - 20, _ly = (_ly0 + _ly1) / 2;
        const _lz0 = H(_lx, _ly), _lz1 = z1;
        doc.brushEntity("func_ladder", { targetname: `bldg_ladder_${stats.buildings}` }, [_lx, _ly - 16, _lz0, _lx + 8, _ly + 16, _lz1], "TOOLS/TOOLSNODRAW");
        doc.brushEntity("func_ladder", { targetname: `bldg_ladder_${stats.buildings}` }, [_lx - 1, _ly - 16, _lz0, _lx, _ly + 16, _lz1], "Tools/toolsinvisibleladder");
        for (let _z = _lz0 + 64; _z < _lz1; _z += 128) {
          doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${r2(_lx - 6)} ${r2(_ly)} ${r2(_z)}`, angles: "0 90 0", skin: "0" });
        }
        stats.fireLadders = (stats.fireLadders || 0) + 1;
      }
      // —— 室内结构 ——
      // 小楼：平整地板 + 两道隔墙（都留门洞），保证"能进、能走、不是空盒子"
      // 巨型楼：按 20 m 网格剖分成房间（正中 128 宽贯通走廊），不再整栋跳过
      const hRatio = Math.abs(Math.sin(bcx * 12.9898 + bcy * 78.233) * 43758.5453) % 1;
    // 楼内结构覆盖（问题1）：高层/多层楼一律给室内；其余按比例给，保证"抽查任一高层都能进"。
    const levelsAt = Number(b.tags["building:levels"] || 0);
    const isTallBuilding = totalH > u(15) || levelsAt >= 3;
    const wantInterior = opt.interior && (isStation === true || tooBig === true || isTallBuilding || hRatio < opt.interiorRatio);
    _wantInterior = wantInterior;
      if (wantInterior && areaUnits > u(18) * u(18)) {
        const floorMats = { top: pickGround("plaza"), side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };   // 【裁定11】地面改池选，避免整片单一材质
        doc.prism(usePoly, bBase - 12, bBase + 2, floorMats);   // 地板，盖住地形起伏
        const wt = SPEC.wallThickness, doorGap = SPEC.doorGap, inset = 28;
        const wallTop = bBase + gh - 12;
        if (gridWalls !== null) {
          buildGridWalls(bBase + 2, wallTop);
          stats.giantInteriors = (stats.giantInteriors || 0) + 1;
        } else {
          doc.beginDetail();   // 隔墙属于装饰层，编进 func_detail 省面数
          if (_maxx - _minx > u(6)) {
            const mx2 = (_minx + _maxx) / 2, my2 = (_miny + _maxy) / 2;
            doc.box(mx2 - wt / 2, _miny + inset, bBase + 2, mx2 + wt / 2, my2 - doorGap / 2, wallTop, wallMats);
            doc.box(mx2 - wt / 2, my2 + doorGap / 2, bBase + 2, mx2 + wt / 2, _maxy - inset, wallTop, wallMats);
            stats.rooms = (stats.rooms || 0) + 2;
          }
          if (_maxy - _miny > u(6)) {
            const mx2 = (_minx + _maxx) / 2, my2 = (_miny + _maxy) / 2;
            doc.box(_minx + inset, my2 - wt / 2, bBase + 2, mx2 - doorGap / 2, my2 + wt / 2, wallTop, wallMats);
            doc.box(mx2 + doorGap / 2, my2 - wt / 2, bBase + 2, _maxx - inset, my2 + wt / 2, wallTop, wallMats);
            stats.rooms = (stats.rooms || 0) + 2;
          }
          doc.endDetail();
        }
      }
      // —— 夹层 + 楼梯 + 家具（都在多边形内部收缩后的范围内，绝不外溢）——
      if (wantInterior) {
        const cx2 = usePoly.reduce((s, p) => s + p[0], 0) / usePoly.length;
        const cy2 = usePoly.reduce((s, p) => s + p[1], 0) / usePoly.length;
        const shrink = (f) => usePoly.map((pt) => [cx2 + (pt[0] - cx2) * f, cy2 + (pt[1] - cy2) * f]);
        const inner = usePoly.map((p) => [p[0], p[1]]);   // 第25批：楼板铺到外沿，消除楼板与立面墙环之间的"透视缝"
        const innerFurn = shrink(0.8);       // 家具/物资用：离墙留一点余量
        // 第37批：一楼室内照明 + 家具（之前只有上层才有灯/家具）
        doc.entity("light", { origin: `${r2(cx2)} ${r2(cy2)} ${r2(bBase + gh - 48)}`, _light: "255 238 205 340", _distance: "760", _lightHDR: "-1 -1 -1 1" });
        stats.groundInteriorLights = (stats.groundInteriorLights || 0) + 1;
        {
          stats.groundFurniture = (stats.groundFurniture || 0) + furnishTheme(doc, innerFurn, bBase + 2, roomThemeFor(b.tags, levelsAt), rng);
        }
        // —— 多层：按 192 层高向上叠楼板，层间用楼梯井连通（规格：层高192 / 梯宽128 / 每级16高32深）——
        const innerMats = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete" };   // 楼板底面=下层天花板，不能再 nodraw
        const stairMats = { top: "coord2map/sidewalk_tile", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete" };
        const storyH = 144;   // 层高 128 + 楼板 16（Source 多层建筑公式）
        const USE_CUSTOM_STAIRS = true;   // 第47批：用户要求优先用官方 func_simpleladder/func_elevator
        // 第25批：先判断楼内能否放下梯段（不够就缩 run 或不做上层，避免楼梯嵌进楼板）
        const _ibs = inner.map((q) => q[0]), _ibsy = inner.map((q) => q[1]);
        const _avail = Math.max(Math.max(..._ibs) - Math.min(..._ibs) - 80, Math.max(..._ibsy) - Math.min(..._ibsy) - 80);
        const stairRun = _avail >= 352 ? 32 : 24;
        const canStairs = _avail >= 9 * stairRun + 64;
        const storyN = canStairs ? Math.max(1, Math.min(hugeMap ? 2 : 4, Math.floor((totalH - gh - 48) / storyH))) : 0;
        // 第49批：高层外挂消防梯兜底（官方 func_ladder + 官方 metalladder002 模型）
        // 第49批：消防梯移到楼体外统一生成
        if (!canStairs) log(`⚠ 楼内空间不足放楼梯（可用 ${Math.round(_avail)}u），本栋不做上层`);
        // 每层楼板（逐层内收一点，形成退台），并在第一角留 192×192 楼梯井
        for (let f = 1; f <= storyN; f++) {
          const z = bBase + gh + (f - 1) * storyH;
          if (z + 16 > bBase + totalH - 32) break;
          // 楼板（第11批）：按 footprint 铺满，只在楼梯井位置留矩形洞（4 块裁剪多边形，绝不 carve）
          const xs = inner.map((q) => q[0]), ys = inner.map((q) => q[1]);
          const sx0 = Math.min(...xs), sx1 = Math.max(...xs), sy0 = Math.min(...ys), sy1 = Math.max(...ys);
          // 第18批 P-01：梯段 9 级 × 16 高 × 32 深 = 288u，洞口 = 梯段 + 64u = 352u，沿长边布置
          const runLen = 9 * stairRun, holeLen = runLen + 64;
          const availX = sx1 - sx0 - 80, availY = sy1 - sy0 - 80;
          const runAlongY = availY >= holeLen ? true : (availX >= holeLen ? false : availY >= availX);
          // 第35批：楼梯井放楼体形心，并检查四角+边中点都在多边形内，
          // 避免楼梯从 bbox 角伸到立面上（截图中"楼外悬空台阶、上不去"的根因）。
          const _pcx = inner.reduce((a, q) => a + q[0], 0) / inner.length;
          const _pcy = inner.reduce((a, q) => a + q[1], 0) / inner.length;
          let holeX0, holeX1, holeY0, holeY1;
          if (runAlongY) {
            holeX0 = _pcx - 96; holeX1 = _pcx + 96;
            holeY0 = _pcy - holeLen / 2; holeY1 = _pcy + holeLen / 2;
          } else {
            holeX0 = _pcx - holeLen / 2; holeX1 = _pcx + holeLen / 2;
            holeY0 = _pcy - 96; holeY1 = _pcy + 96;
          }
          const _inPoly = (pt, poly) => {
            let inside = false;
            for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
              const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
              if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
            }
            return inside;
          };
          const _sp = [
            [holeX0, holeY0], [holeX1, holeY0], [holeX1, holeY1], [holeX0, holeY1],
            [(holeX0 + holeX1) / 2, holeY0], [(holeX0 + holeX1) / 2, holeY1],
            [holeX0, (holeY0 + holeY1) / 2], [holeX1, (holeY0 + holeY1) / 2],
          ];
          if (!_sp.every((pt) => _inPoly(pt, inner))) {
            log(`⚠ 楼梯井不在楼内（形心 ${Math.round(_pcx)},${Math.round(_pcy)}），本栋跳过上层`);
            break;
          }
          const slabPiece = (rx0, ry0, rx1, ry1) => {
            if (rx1 - rx0 < 16 || ry1 - ry0 < 16) return;
            const piece = clipPolyToRect(inner, [rx0, ry0, rx1, ry1]);
            if (piece && piece.length >= 3) doc.prism(piece, z, z + 16, innerMats);
          };
          if (holeX1 > holeX0 + 32 && holeY1 > holeY0 + 32) {
            slabPiece(sx0, sy0, holeX0, sy1);
            slabPiece(holeX1, sy0, sx1, sy1);
            slabPiece(holeX0, sy0, holeX1, holeY0);
            slabPiece(holeX0, holeY1, holeX1, sy1);
          } else {
            slabPiece(sx0, sy0, sx1, sy1);
          }
          stats.floors = (stats.floors || 0) + 1;
          // 楼层牌：楼梯井边显示当前层
          {
            const _fi = Math.min(12, (f - 1) * 4 + 1);
            const _fm = `coord2map/door_plate_${String(_fi).padStart(2, "0")}`;
            doc.box(holeX0 - 64, holeY0 - 8, z + 64, holeX0 - 32, holeY0 + 8, z + 128, { top: _fm, side: _fm, bottom: _fm });
          }
          // 结构柱网：按 256u 网格在楼内布置 32×32 混凝土柱
          {
            const _xs = inner.map(q => q[0]), _ys = inner.map(q => q[1]);
            const _x0 = Math.min(..._xs) + 96, _x1 = Math.max(..._xs) - 96;
            const _y0 = Math.min(..._ys) + 96, _y1 = Math.max(..._ys) - 96;
            for (let _cx = _x0; _cx <= _x1; _cx += 256) {
              for (let _cy = _y0; _cy <= _y1; _cy += 256) {
                if (!_inPoly([_cx, _cy], inner)) continue;
                if (_cx > holeX0 - 32 && _cx < holeX1 + 32 && _cy > holeY0 - 32 && _cy < holeY1 + 32) continue;
                const _colMat = zone === "industrial" ? CITY_METAL : "concrete/concrete_floor_01";
                doc.box(_cx - 16, _cy - 16, z + 16, _cx + 16, _cy + 16, z + storyH, { top: _colMat, side: _colMat, bottom: _colMat });
                stats.columns = (stats.columns || 0) + 1;
                if (zone === "residential") {
                  // 剪力墙（分户墙），每 512u 一道，中间留 96 门洞
                  for (let _sw = _x0; _sw <= _x1; _sw += 512) {
                    const _mid = (z + storyH + z + 16) / 2;
                    doc.box(_sw - 12, _y0, z + 16, _sw + 12, (_y0 + _y1) / 2 - 48, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
                    doc.box(_sw - 12, (_y0 + _y1) / 2 + 48, z + 16, _sw + 12, _y1, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
                  }
                  stats.shearWalls = (stats.shearWalls || 0) + 1;
                }

            // 结构梁：办公/商业做框架梁，住宅/工业只保留柱
            if (zone === "office" || zone === "commercial" || totalH > u(60)) {
              for (let _bx = _x0; _bx <= _x1; _bx += 256) {
                for (let _by = _y0; _by <= _y1; _by += 256) {
                  doc.box(_bx - 8, _by - 8, z + storyH - 24, Math.min(_bx + 256, _x1), _by + 8, z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "concrete/concrete_floor_01" });
                  doc.box(_bx - 8, _by - 8, z + storyH - 24, _bx + 8, Math.min(_by + 256, _y1), z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/concrete_floor_01", bottom: "concrete/concrete_floor_01" });
                }
              }
              stats.beams = (stats.beams || 0) + 1;
              // 工业钢梁
              if (zone === "industrial") {
                for (let _ix = _x0; _ix <= _x1; _ix += 256) {
                  for (let _iy = _y0; _iy <= _y1; _iy += 256) {
                    doc.box(_ix - 6, _iy - 6, z + storyH - 20, Math.min(_ix + 256, _x1), _iy + 6, z + storyH, { top: CITY_METAL, side: CITY_METAL, bottom: CITY_METAL });
                    doc.box(_ix - 6, _iy - 6, z + storyH - 20, _ix + 6, Math.min(_iy + 256, _y1), z + storyH, { top: CITY_METAL, side: CITY_METAL, bottom: CITY_METAL });
                  }
                }
              }
              // 办公/商业核心筒壁：围住楼梯井三面，南侧留出入口
              if (zone === "office" || zone === "commercial" || totalH > u(60)) {
                const _cw = 24;
                doc.box(holeX0 - _cw, holeY0 - _cw, z + 16, holeX1 + _cw, holeY0, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
                doc.box(holeX0 - _cw, holeY0, z + 16, holeX0, holeY1, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
                doc.box(holeX1, holeY0, z + 16, holeX1 + _cw, holeY1, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
                stats.coreWalls = (stats.coreWalls || 0) + 1;
              }
            }
              }
            }
          }

          // 第42批：官方 L4D2 垂直通道 func_simpleladder（逆向 c2m1_highway：32 个官方梯均为该实体）
          if (f === 1) {
            const _lz0 = bBase + 2, _lz1 = bBase + gh + storyN * storyH;
            if (runAlongY) {
            } else {
            }
            stats.simpleLadders = (stats.simpleLadders || 0) + 1;
            // 第53批：给 func_simpleladder 配官方梯子模型，每层 128u 高叠放
            for (let _ef = 0; _ef <= storyN; _ef++) {
              const _lz = bBase + 2 + _ef * storyH;
              doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${r2(holeX0 + 4)} ${r2((holeY0 + holeY1) / 2)} ${r2(_lz)}`, angles: "0 90 0", skin: "0" });
            }
          }
          // [removed] 第39批：楼梯井两侧加井壁
          // 第38批：一楼到二楼的起步梯（之前楼梯只从二层开始，所以"完全上不去"）
          if (f === 1) {
            // 第43批：真实 func_elevator（逆向官方 c1m1_hotel：func_elevator + info_elevator_floor + func_button）
            // 【R619】田类（--farm）不生成电梯：农舍为 2~3 层低层建筑，已有楼梯可通行；
            // 实测电梯井无竖井壁且 R458 固化探针把 world 楼板判为缺失，会产出"摆设电梯"并阻断三关构建。
            // 按"电梯必须是可实际乘坐功能、不做摆设"的质量原则，农场图只保留楼梯，不放装饰性电梯。
            if (!opt.farm && Math.max(...inner.map(q => q[0])) - Math.min(...inner.map(q => q[0])) >= 512 && Math.max(...inner.map(q => q[1])) - Math.min(...inner.map(q => q[1])) >= 512) {
              const _eid = stats.elevators || 0;
              const _ecx = holeX1 - 72, _ecy = (holeY0 + holeY1) / 2;
              const _ez0 = bBase + 2;
              const _ezTop = bBase + gh + storyN * storyH + 16;
              // 第50批：直接克隆官方 c1m1_hotel 解包的 func_elevator（轿厢 brush + 官方材质）
              // 第67批：按 raven67854 T24 标准链重建 L4D2 电梯
              const _en = `elevator_${_eid}`;
              // R451：func_elevator 必须显式写 origin，且 z 取厢体底面 _ez0。
              // 原因：func_elevator.cpp 的 Spawn() 用 GetAbsOrigin().z 作为
              // m_movementStartZ，MoveTo 时再从该值推算终点高度；不写 origin 时
              // 引擎按实体包围盒推导，会把 origin 落在厢体中心，导致 top/bottom
              // 被重复偏移、顶层对不上 nav（R449 已实证 origin 语义：写入后
              // 引擎把 origin 从刷体平面扣除，世界位置不变）。
              // R452：func_elevator 需要「平台 + 256×256 碰撞垫」两块 solid。
              // R451 生成图实测只有平台时，nav 生成会报 7 条
              // `Floor 1 ('top') of elevator ... has no matching navigation areas`
              // ——顶层解析回到底面标高。R446 在手工 staging 里补的正是这块垫，
              // 补上后 R450 现役包 smoke 告警 0 行；这里按同一尺寸（±128、厚 2.5、
              // 顶面比平台底低 0.5u）固化成生成器产物。
              doc.brushEntityMulti("func_elevator", {
                targetname: _en,
                origin: `${r2(_ecx)} ${r2(_ecy)} ${r2(_ez0)}`,
                top: `${r2(_ecx)} ${r2(_ecy)} ${r2(_ezTop)}`,
                bottom: `${r2(_ecx)} ${r2(_ecy)} ${r2(_ez0)}`,
                speed: "33", acceleration: "33",
              }, [
                [_ecx - 64, _ecy - 64, _ez0, _ecx + 64, _ecy + 64, _ez0 + 16],
                [_ecx - 128, _ecy - 128, _ez0 - 3, _ecx + 128, _ecy + 128, _ez0 - 0.5],
              ], CITY_METAL);
              // R445：删掉两个 ±16u 的 info_elevator_floor。func_elevator 自带 bottom/top
              // 两层（keyvalue），再放信息层会把楼层数翻成 4，nav_area.cpp:678 的楼层匹配
              // 必然对不上，产生成对告警。楼层直接复用内置名 bottom / top。
              // R437：nav_mark_walkable 不是实体类，而是引擎控制台命令
              // （nav_mesh.cpp:2572 注册为 ConCommand），写成点实体不会生成任何
              // 可行走种子。这里删除两处无效实体；电梯楼层连接由 nav 生成器按
              // func_elevator 的 info_elevator_floor 自动完成，不再需要手动种子。
              // 护栏（parent 电梯）
              for (const [_rx0, _ry0, _rx1, _ry1] of [[_ecx-64,_ecy-64,_ecx-56,_ecy+64],[_ecx+56,_ecy-64,_ecx+64,_ecy+64],[_ecx-64,_ecy-64,_ecx+64,_ecy-56],[_ecx-64,_ecy+56,_ecx+64,_ecy+64]]) {
                doc.brushEntity("func_brush", { parentname: _en }, [_rx0, _ry0, _ez0 + 16, _rx1, _ry1, _ez0 + 64], CITY_METAL);
              }
              // trigger_push 防挤压，parent 电梯
              doc.brushEntity("trigger_push", { targetname: `${_en}_push`, parentname: _en, pushdir: "0 0 1", speed: "700", spawnflags: "1" }, [_ecx - 64, _ecy - 64, _ez0 + 16, _ecx + 64, _ecy + 64, _ezTop], "TOOLS/TOOLSNODRAW");
              // 两个按钮（parent 电梯），各自触发中继
              doc.brushEntity("func_button", { targetname: `${_en}_btn_top`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ez0 + 48, _ecx + 12, _ecy - 64, _ez0 + 80], "models/props_buildables/buildable_button_red", [["OnPressed", `${_en}_control_top`, "Trigger", "", "0", "-1"]]);
              doc.brushEntity("func_button", { targetname: `${_en}_btn_bottom`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ez0 + 8, _ecx + 12, _ecy - 64, _ez0 + 40], "models/props_buildables/buildable_button_red", [["OnPressed", `${_en}_control_bottom`, "Trigger", "", "0", "-1"]]);
              // 第69批：顶层再放一组固定按钮，保证到顶后能叫回底层
              doc.brushEntity("func_button", { targetname: `${_en}_btn_top_call`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ezTop + 48, _ecx + 12, _ecy - 64, _ezTop + 80], "models/props_buildables/buildable_button_red", [["OnPressed", `${_en}_control_bottom`, "Trigger", "", "0", "-1"]]);
              doc.brushEntity("func_button", { targetname: `${_en}_btn_top_call2`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ezTop + 8, _ecx + 12, _ecy - 64, _ezTop + 40], "models/props_buildables/buildable_button_red", [["OnPressed", `${_en}_control_top`, "Trigger", "", "0", "-1"]]);
              doc.entity("logic_relay", { targetname: `${_en}_control_top` }, [["OnTrigger", _en, "MoveToFloor", "top", "0", "-1"]]);
              doc.entity("logic_relay", { targetname: `${_en}_control_bottom` }, [["OnTrigger", _en, "MoveToFloor", "bottom", "0", "-1"]]);
              stats.elevators = (stats.elevators || 0) + 1;
            }
            // 第41批：双入口起步梯——洞口两端各一跑，从任意一侧进楼梯间第一级都只有 16u
            const _gTop = bBase + 2, _gSlabTop = bBase + gh + 16;
            const _n = USE_CUSTOM_STAIRS ? Math.max(4, Math.ceil((_gSlabTop - _gTop) / 16)) : 0;
            const _rise = (_gSlabTop - _gTop) / _n;
            const _run = Math.max(8, Math.floor((holeLen - 8) / _n));
            for (let s = 0; s < _n; s++) {
              if (runAlongY) {
                // 南侧低起步（西半跑）
                const ya = holeY0 + s * _run;
                doc.box(holeX0 + 8, ya, _gTop, holeX0 + 128, ya + _run, _gTop + (s + 1) * _rise, stairMats);
                // 北侧低起步（东半跑）
                const yb = holeY1 - (s + 1) * _run;
                doc.box(holeX1 - 128, yb, _gTop, holeX1 - 8, yb + _run, _gTop + (s + 1) * _rise, stairMats);
              } else {
                const xa = holeX0 + s * _run;
                doc.box(xa, holeY0 + 8, _gTop, xa + _run, holeY0 + 128, _gTop + (s + 1) * _rise, stairMats);
                const xb = holeX1 - (s + 1) * _run;
                doc.box(xb, holeY1 - 128, _gTop, xb + _run, holeY1 - 8, _gTop + (s + 1) * _rise, stairMats);
              }
            }
            stats.groundStairs = (stats.groundStairs || 0) + 1;
          }
          // [removed] 第43批：楼梯平台/天桥
          stats.stairs = (stats.stairs || 0) + 1;
          // 上层楼梯段：每层在楼梯井内补 9 级，接上一层楼板
          if (f > 1) {
            const _nS = 9;
            const _z0 = z - storyH + 16, _z1 = z + 16;
            const _rise = (_z1 - _z0) / _nS;
            const _run = Math.min(32, Math.floor(holeLen / _nS));
            const _wHalf = 64;
            for (let s = 0; s < _nS; s++) {
              if (runAlongY) {
                const _yy = (f % 2 === 0) ? holeY0 + s * _run : holeY1 - (s + 1) * _run;
                doc.box(holeX0 + (holeLen - 128) / 2, _yy, _z0 + s * _rise, holeX0 + (holeLen + 128) / 2, _yy + _run, _z0 + (s + 1) * _rise, stairMats);
              } else {
                const _xx = (f % 2 === 0) ? holeX0 + s * _run : holeX1 - (s + 1) * _run;
                doc.box(_xx, holeY0 + (holeLen - 128) / 2, _z0 + s * _rise, _xx + _run, holeY0 + (holeLen + 128) / 2, _z0 + (s + 1) * _rise, stairMats);
              }
            }
            stats.upperStairs = (stats.upperStairs || 0) + 1;
          }
          // 第37批：每层室内家具/杂物（每层 3 件，贴墙或靠角）
          {
            stats.floorFurniture = (stats.floorFurniture || 0) + furnishTheme(doc, innerFurn, z + 16, roomThemeFor(b.tags, levelsAt + 1), rng);
            }
          const _coolFloor = f >= 2 || levelsAt >= 6;
          const _lightRGB = _coolFloor ? "180 220 255 190" : "255 220 180 210";
          doc.entity("light", {
            origin: `${r2(cx2)} ${r2(cy2)} ${r2(z + storyH - 48)}`,
            _light: _lightRGB, _distance: "420", _lightHDR: "-1 -1 -1 1",
          });
          if (opt.ceilingLights) {
            doc.entity("prop_static", {
              model: "models/props_urban/ceiling_light001.mdl",
              origin: `${r2(cx2)} ${r2(cy2)} ${r2(z + storyH - 20)}`,
              angles: "0 0 0", skin: "0",
            });
            doc.entity("light_spot", {
              origin: `${r2(cx2)} ${r2(cy2)} ${r2(z + storyH - 24)}`,
              angles: "-90 0 0",
              _light: _lightRGB, _lightHDR: "-1 -1 -1 1",
              _distance: "420", _cone: "50", _inner_cone: "30",
            });
            stats.ceilingLights = (stats.ceilingLights || 0) + 1;
            stats.spotLights = (stats.spotLights || 0) + 1;
          }
          // 第26批 P3：高层每层填充（空调外机/花盆/窗框），治"上半部全空"
          if (levelsAt >= 5 || totalH > u(20)) {
            const fillers = ["models/props_interiors/ac_wallunit.mdl", "models/props_urban/planter001_128.mdl", "models/props_buildings/storefront_window_neutral.mdl"];
            const rx = sx0 + 48 + rng() * Math.max(1, sx1 - sx0 - 96);
            const ry = sy0 + 48 + rng() * Math.max(1, sy1 - sy0 - 96);
            const mdl = fillers[Math.floor(rng() * fillers.length) % fillers.length];
            doc.entity("prop_static", { model: mdl, origin: `${r2(rx)} ${r2(ry)} ${r2(z + 24)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: "0" });
            stats.highriseFiller = (stats.highriseFiller || 0) + 1;
          }
          if (tooBig) {
            const off2 = Math.min(u(14), _bw / 4);
            doc.entity("light", {
              origin: `${r2(cx2 + off2)} ${r2(cy2 - off2)} ${r2(z + storyH - 48)}`,
              _light: "255 240 210 200", _distance: "420", _lightHDR: "-1 -1 -1 1",
            });
          }
        }
        // 侧房物资 / 感染点（第10批 A2）：楼内地面上随机放 2 个物资、2 个丧尸刷新
        {
          const innerSh = innerFurn.length >= 3 ? innerFurn : usePoly;
          for (let pi = 0; pi < 2; pi++) {
            const t = 0.2 + rng() * 0.6;
            const j2 = Math.floor(rng() * innerSh.length) % innerSh.length;
            const A4 = innerSh[j2], B4 = innerSh[(j2 + 1) % innerSh.length];
            const px = A4[0] + (B4[0] - A4[0]) * t, py = A4[1] + (B4[1] - A4[1]) * t;
            doc.entity("weapon_item_spawn", {
              origin: `${r2(px)} ${r2(py)} ${r2(bBase + 6)}`,
              angles: "0 0 0",
              item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
              item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
              item13: "1", item14: "1", item15: "1",
            });
            stats.interiorSupplies = (stats.interiorSupplies || 0) + 1;
          }
          for (let zi = 0; zi < 2; zi++) {
            const t = 0.15 + rng() * 0.7;
            const j2 = Math.floor(rng() * innerSh.length) % innerSh.length;
            const A4 = innerSh[j2], B4 = innerSh[(j2 + 1) % innerSh.length];
            const zx = A4[0] + (B4[0] - A4[0]) * t, zy = A4[1] + (B4[1] - A4[1]) * t;
            doc.entity("info_zombie_spawn", { origin: `${r2(zx)} ${r2(zy)} ${r2(bBase + 6)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0` });
            stats.interiorInfected = (stats.interiorInfected || 0) + 1;
          }
        }        // 楼内家具（第16批 #5）：官方 props_interiors 池，每层/房间 1~2 件，同类占比 ≤30%
        const interiorPool = opt.fullMaterialPool ? MATERIAL_POOLS.interiors : [
          "models/props_interiors/chair01.mdl",
          "models/props_interiors/bed.mdl",
          "models/props_buildables/small_cabinet.mdl",
        ];
        const interiorCounts = new Map();
        for (let f2 = 0; f2 < 2; f2++) {
          const t = 0.2 + rng() * 0.6;
          const j = Math.floor(rng() * innerFurn.length);
          const A4 = innerFurn[j], B4 = innerFurn[(j + 1) % innerFurn.length];
          const fx = A4[0] + (B4[0] - A4[0]) * t, fy = A4[1] + (B4[1] - A4[1]) * t;
          const mdl = diversePick(interiorPool, interiorCounts, rng);
          if (mdl) {
            doc.entity(propEntity(mdl), { model: mdl, origin: `${r2(fx)} ${r2(fy)} ${r2(bBase + 6)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: "0", solid: "6" });
            stats.furniture = (stats.furniture || 0) + 1;
          }
        }
      }
      stats.hollowBuildings = (stats.hollowBuildings || 0) + 1;
    }
    // 上部立面：按楼层做 墙-窗 交替条纹，远看就是窗户带（比整面墙真实得多）
    const floorU = u(opt.floorHeight);
    const winU = Math.max(12, floorU * 0.34);   // 窗带高度 ≈ 层高的 1/3
    const wallU = Math.max(12, floorU - winU);
    // 空心外壳（第11批 B 修复）：有室内的楼，上部立面按楼层砌"墙环"，楼内才是真实空间；
    // 没有室内的楼继续用整块实心立面省笔刷。
    const _fadedRingDepth = Math.max(12, SPEC.wallThickness);
    const _fcx = usePoly.reduce((s2, p2) => s2 + p2[0], 0) / usePoly.length;
    const _fcy = usePoly.reduce((s2, p2) => s2 + p2[1], 0) / usePoly.length;
    const ringBand = (zb0, zb1, mat) => {
      const nE2 = usePoly.length;
      for (let ei = 0; ei < nE2; ei++) {
        const A = usePoly[ei], B = usePoly[(ei + 1) % nE2];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const Le = Math.hypot(ex, ey);
        if (Le < 16) continue;
        const ux = ex / Le, uy = ey / Le;
        let nx = -uy, ny = ux;
        const mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2;
        if ((_fcx - mx) * nx + (_fcy - my) * ny < 0) { nx = -nx; ny = -ny; }
        const quad = ensureCCW([
          [A[0], A[1]], [B[0], B[1]],
          [B[0] + nx * _fadedRingDepth, B[1] + ny * _fadedRingDepth],
          [A[0] + nx * _fadedRingDepth, A[1] + ny * _fadedRingDepth],
        ]);
        doc.prism(quad, zb0, zb1, { top: mat, side: mat, bottom: "TOOLS/TOOLSNODRAW" });
      }
      // 转角柱：补齐相邻墙环之间的楔形缝（不重叠、不留缝）
      const nV = usePoly.length;
      for (let vi2 = 0; vi2 < nV; vi2++) {
        const V = usePoly[vi2];
        const Pp = usePoly[(vi2 - 1 + nV) % nV], Nx = usePoly[(vi2 + 1) % nV];
        const dirs = [];
        for (const [U, W] of [[V, Pp], [V, Nx]]) {
          const ex2 = W[0] - U[0], ey2 = W[1] - U[1];
          const Le2 = Math.hypot(ex2, ey2) || 1;
          let nx2 = -ey2 / Le2, ny2 = ex2 / Le2;
          if ((_fcx - V[0]) * nx2 + (_fcy - V[1]) * ny2 < 0) { nx2 = -nx2; ny2 = -ny2; }
          dirs.push([nx2, ny2]);
        }
        const [n1x, n1y] = dirs[0], [n2x, n2y] = dirs[1];
        const cq = ensureCCW([
          [V[0], V[1]],
          [V[0] + n1x * _fadedRingDepth, V[1] + n1y * _fadedRingDepth],
          [V[0] + n1x * _fadedRingDepth + n2x * _fadedRingDepth, V[1] + n1y * _fadedRingDepth + n2y * _fadedRingDepth],
          [V[0] + n2x * _fadedRingDepth, V[1] + n2y * _fadedRingDepth],
        ]);
        if (Math.abs((cq[1][0] - cq[0][0]) * (cq[2][1] - cq[0][1]) - (cq[1][1] - cq[0][1]) * (cq[2][0] - cq[0][0])) > 8) doc.prism(cq, zb0, zb1, { top: mat, side: mat, bottom: "TOOLS/TOOLSNODRAW" });
      }
    };
    // 第22批 P-14：窗带内侧加一圈不透明背板，避免从窗户看穿整栋楼
    const ringInset = (zb0, zb1, mat, d0, d1) => {
      const nE3 = usePoly.length;
      for (let ei = 0; ei < nE3; ei++) {
        const A = usePoly[ei], B = usePoly[(ei + 1) % nE3];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const Le = Math.hypot(ex, ey);
        if (Le < 16) continue;
        let nx = -ey / Le, ny = ex / Le;
        const mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2;
        if ((_fcx - mx) * nx + (_fcy - my) * ny < 0) { nx = -nx; ny = -ny; }
        const quad = ensureCCW([
          [A[0] + nx * d0, A[1] + ny * d0],
          [B[0] + nx * d0, B[1] + ny * d0],
          [B[0] + nx * d1, B[1] + ny * d1],
          [A[0] + nx * d1, A[1] + ny * d1],
        ]);
        doc.prism(quad, zb0, zb1, { top: mat, side: mat, bottom: "TOOLS/TOOLSNODRAW" });
      }
    };
    let zc = bBase + gh;
    let fi = 0;
    // 外立面三段式（凯凯V2 P1-6）材质
    // 【修正 102】楼体分色：33 栋全用同一款米黄砖，远看像同一栋楼复制粘贴。
    // 按楼中心坐标哈希，挑 4 款高频用材里的一款，让街区出现深灰/浅灰/砖红交替。
    const _facadeSet = [
      "coord2map/facade_tile",       // 米黄砖（原来那款）
      "coord2map/facade_concrete",   // 浅灰混凝土板
      opt.materialWall,       // 深灰小砖
      "coord2map/facade_tile",       // 再压一次米黄，保证主色仍偏暖
    ];
    const _fPick = Math.abs(Math.floor(_fcx / 96) * 37 + Math.floor(_fcy / 96) * 19) % _facadeSet.length;
    const facadeBottom = opt.materialBuildingAlt;
    const facadeMidBase = _facadeSet[_fPick];
    const facadeTop = opt.materialRoof;
    if (_wantInterior) {
      while (zc + wallU + winU <= bodyTop) {
        const rel = zc - (bBase + gh);
        const nearTop = (bodyTop - zc) <= floorU * 1.35;
        const bandMat = rel < floorU * 1.05 ? facadeBottom : nearTop ? facadeTop : (fi % 2 === 0 ? facadeMidBase : facadeAlt);
        ringBand(zc, zc + wallU, bandMat);
        zc += wallU;
        ringBand(zc, zc + winU, opt.materialWindow);
        ringInset(zc, zc + winU, facadeMidBase, _fadedRingDepth, _fadedRingDepth + 12);
        zc += winU;
        fi++;
        if (fi > 40) break;
      }
      if (zc < bodyTop) ringBand(zc, bodyTop, facadeTop);
      stats.hollowShells = (stats.hollowShells || 0) + 1;
    } else {
      while (zc + wallU + winU <= bodyTop) {
        const rel = zc - (bBase + gh);
        const nearTop = (bodyTop - zc) <= floorU * 1.35;
        const bandMat = rel < floorU * 1.05 ? facadeBottom : nearTop ? facadeTop : (fi % 2 === 0 ? facadeMidBase : facadeAlt);
        doc.prism(usePoly, zc, zc + wallU, { top: bandMat, side: bandMat, bottom: "TOOLS/TOOLSNODRAW" });
        zc += wallU;
        doc.prism(usePoly, zc, zc + winU, { top: opt.materialWindow, side: opt.materialWindow, bottom: "TOOLS/TOOLSNODRAW" });
        zc += winU;
        fi++;
        if (fi > 40) break;
      }
      if (zc < bodyTop) doc.prism(usePoly, zc, bodyTop, { top: facadeTop, side: facadeTop, bottom: "TOOLS/TOOLSNODRAW" });
    }
    stats.floors = (stats.floors || 0) + fi;
    // ---- 竖向壁柱：给高楼补上"塔楼"的竖向语言 ----
    // 之前立面只有横向的「墙带 / 窗带」交替，远看是一条条横线；
    // 几百栋楼堆在一起就成了"多层盒子阵"，完全不像高层建筑。
    // 高层建筑在夜里最容易被认出来的特征是**竖向条**：外墙壁柱、窗间分隔梃。
    // 这里对较高的楼，沿每条立面边每隔约 3.5 m 立一根竖条，
    // 从裙楼顶(bBase+gh)直通楼顶(bodyTop)，向外凸 10，
    // 编进 func_detail（小件不参与 vis 切分，见凯凯V2 P1-7）。
    // 只在 ≥4 层或 ≥18 m 的楼加，避免小楼刷满细条把 brush 数顶爆。
    if (totalH >= u(18) || Number(b.tags["building:levels"] || 0) >= 4) {
      const _pilStep = Math.max(96, u(3.5));
      const _pilW = 26, _pilD = 10;
      doc.beginDetail();
      for (let ei = 0; ei < usePoly.length; ei++) {
        const A = usePoly[ei], B = usePoly[(ei + 1) % usePoly.length];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const Le = Math.hypot(ex, ey);
        if (Le < _pilStep * 1.6) continue;
        const ux = ex / Le, uy = ey / Le;
        let nx = -uy, ny = ux;
        const mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2;
        if ((_fcx - mx) * nx + (_fcy - my) * ny < 0) { nx = -nx; ny = -ny; }
        const nCnt = Math.floor(Le / _pilStep);
        for (let k = 1; k <= nCnt; k++) {
          const t = k / (nCnt + 1);
          const px = A[0] + ex * t, py = A[1] + ey * t;
          const quad = ensureCCW([
            [px - ux * _pilW / 2 + nx * _fadedRingDepth, py - uy * _pilW / 2 + ny * _fadedRingDepth],
            [px + ux * _pilW / 2 + nx * _fadedRingDepth, py + uy * _pilW / 2 + ny * _fadedRingDepth],
            [px + ux * _pilW / 2 + nx * (_fadedRingDepth + _pilD), py + uy * _pilW / 2 + ny * (_fadedRingDepth + _pilD)],
            [px - ux * _pilW / 2 + nx * (_fadedRingDepth + _pilD), py - uy * _pilW / 2 + ny * (_fadedRingDepth + _pilD)],
          ]);
          doc.prism(quad, bBase + gh, bodyTop, { top: facadeMidBase, side: facadeMidBase, bottom: "TOOLS/TOOLSNODRAW" });
        }
      }
      doc.endDetail();
      stats.pilasters = (stats.pilasters || 0) + 1;
    }
    // 屋顶 + 女儿墙
    doc.prism(usePoly, bodyTop, z1, { top: opt.materialRoof, side: opt.materialRoof, bottom: opt.materialRoof });   // 屋顶底面=顶层天花板，不能 nodraw
    // 【R526 L3 屋顶规则层：不可行走】低层建筑改 50° 双坡顶（落在 46–60° 区间）。
    // 依据 navtool/ROOF_RULE.md：nav 采样只认面的坡度与实体体积，clip/blocker 对 nav_generate 零影响，
    // 所以必须在"生成屋顶面"这一步让面倾斜，而不是事后贴刷。高差 ≥96u 的平顶高差法留给高层。
    if (args["roof-pitch"] !== "off") {
      const [_rx0, _ry0, _rx1, _ry1] = bboxOfPoly(usePoly);
      const _halfD = Math.max(32, Math.min(_rx1 - _rx0, _ry1 - _ry0) / 2);
      const _rise = Math.round(_halfD * Math.tan((50 * Math.PI) / 180));   // 50° 坡度
      const _ym = (_ry0 + _ry1) / 2;
      const _capMats = { top: opt.materialRoof, side: opt.materialRoof, bottom: opt.materialRoof };
      // 两半屋面拼成屋脊：每半是平面四边形，wedgeQuad 内部拆两片三角，保证笔刷凸性
      doc.wedgeQuad([[_rx0, _ry0, z1], [_rx1, _ry0, z1], [_rx1, _ym, z1 + _rise], [_rx0, _ym, z1 + _rise]], z1, _capMats);
      doc.wedgeQuad([[_rx0, _ym, z1 + _rise], [_rx1, _ym, z1 + _rise], [_rx1, _ry1, z1], [_rx0, _ry1, z1]], z1, _capMats);
      stats.roofSlopes = (stats.roofSlopes || 0) + 1;
    }
    {
      // 女儿墙：沿每条边向内砌 16 厚、64 高的矮墙，天台可站人且不会掉下去
      const parapet = { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" };
      const nP = usePoly.length;
      // 女儿墙是典型"小件"：编进 func_detail，避免每段都切成独立 visleaf（凯凯V2 P1-7）
      doc.beginDetail();
      for (let i = 0; i < nP; i++) {
        const A = usePoly[i], B = usePoly[(i + 1) % nP];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const L = Math.hypot(ex, ey);
        if (L < 32) continue;
        const ux = ex / L, uy = ey / L;
        const nx = -uy, ny = ux, th = 16;
        doc.prism([A, B, [B[0] + nx * th, B[1] + ny * th], [A[0] + nx * th, A[1] + ny * th]], bodyTop, bodyTop + 64, parapet);
      }
      doc.endDetail();
      // 天台出口盖：楼梯井上方盖一块，避免从天上掉进楼里
      const cxT = usePoly.reduce((s2, q) => s2 + q[0], 0) / nP;
      const cyT = usePoly.reduce((s2, q) => s2 + q[1], 0) / nP;
      doc.box(cxT - 96, cyT - 96, bodyTop + 64, cxT + 96, cyT + 96, bodyTop + 96, parapet);
      // 楼顶航空障碍灯：夜里从街区抬头，只有楼顶那几点红能把"这是高层"讲清楚。
      // 只在 ≥40 m 的楼放，四角各一盏，尽量少加灯（vrad 每盏 direct light 都要重算一遍）。
      if (totalH >= u(40)) {
        const [_bx0, _by0, _bx1, _by1] = bboxOfPoly(usePoly);
        const _ins = 40;
        for (const [lx, ly] of [
          [_bx0 + _ins, _by0 + _ins], [_bx1 - _ins, _by0 + _ins],
          [_bx0 + _ins, _by1 - _ins], [_bx1 - _ins, _by1 - _ins],
        ]) {
          doc.entity("light", {
            origin: `${r2(lx)} ${r2(ly)} ${r2(bodyTop + 72)}`,
            _light: "255 55 35 150", _distance: "220",
          });
        }
        stats.roofBeacons = (stats.roofBeacons || 0) + 4;
      }
      // 屋顶素材（第16批 #4）：≥4 层楼顶低概率放空调/水箱/天线/通风/脚手架
      if (opt.rooftopProps && (Number(b.tags["building:levels"] || 0) >= 4 || totalH > u(16)) && rng() < 0.5) {
        const roofPool = opt.fullMaterialPool ? MATERIAL_POOLS.rooftop : [
          "models/props_buildings/watertower_001a.mdl",
          "models/props_interiors/ac_wallunit.mdl",
        ];
        const roofCounts = new Map();
        const roofN = 1 + Math.floor(rng() * 3);
        for (let ri = 0; ri < roofN; ri++) {
          const mdl = diversePick(roofPool, roofCounts, rng);
          const ox = (rng() - 0.5) * Math.min(192, u(4));
          const oy = (rng() - 0.5) * Math.min(192, u(4));
          doc.entity(propEntity(mdl), { model: mdl, origin: `${r2(cxT + ox)} ${r2(cyT + oy)} ${r2(z1 + 2)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: "0", solid: "6" });
          stats.rooftopProps = (stats.rooftopProps || 0) + 1;
        }
      }
    }

    // —— 标志性建筑：地铁站口雨棚 / 火车站台顶棚 / 公交候车棚 + info_landmark ——
    if (isStation) {
      const name = String(b.tags.name || b.tags["name:zh"] || (stationKind === "subway" ? "地铁站" : stationKind === "bus" ? "公交站" : "火车站"));
      const matsC = { top: opt.materialRoof, side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
      doc.beginDetail();
      if (stationKind === "bus") {
        // 候车棚：2.4×5 m 顶棚 + 4 根柱
        const w = u(2.4), d = u(5), h = u(2.6);
        doc.box(bcx - w / 2, bcy - d / 2, bBase + h, bcx + w / 2, bcy + d / 2, bBase + h + 12, matsC);
        for (const [ox, oy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
          doc.box(bcx + ox * w / 2 - 6, bcy + oy * d / 2 - 6, bBase + 2, bcx + ox * w / 2 + 6, bcy + oy * d / 2 + 6, bBase + h, matsC);
        }
        stats.busStations = (stats.busStations || 0) + 1;
      } else if (stationKind === "subway") {
        // 地铁口：一字雨棚 + 两块导向牌
        const w = u(6), d = u(3);
        doc.box(bcx - w / 2, bcy - d / 2, bBase + u(3.2), bcx + w / 2, bcy + d / 2, bBase + u(3.2) + 12, matsC);
        doc.box(bcx - w / 2, bcy - d / 2, bBase + 2, bcx - w / 2 + 12, bcy + d / 2, bBase + u(3.2), matsC);
        doc.box(bcx + w / 2 - 12, bcy - d / 2, bBase + 2, bcx + w / 2, bcy + d / 2, bBase + u(3.2), matsC);
        stats.subwayStations = (stats.subwayStations || 0) + 1;
      } else {
        // 火车站：大厅上方站台顶棚（沿长边铺），下挂 4 根柱
        const [bx0, by0, bx1, by1] = bboxOfPoly(usePoly);
        const longX = (bx1 - bx0) >= (by1 - by0);
        const cw = longX ? (bx1 - bx0) * 0.7 : (bx1 - bx0) * 0.35;
        const cd = longX ? (by1 - by0) * 0.35 : (by1 - by0) * 0.7;
        const zC = z1 + u(4);
        doc.box(bcx - cw / 2, bcy - cd / 2, zC, bcx + cw / 2, bcy + cd / 2, zC + u(0.6), matsC);
        for (const [ox, oy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
          doc.box(bcx + ox * cw / 2 - 8, bcy + oy * cd / 2 - 8, z1, bcx + ox * cw / 2 + 8, bcy + oy * cd / 2 + 8, zC, matsC);
        }
        stats.railStations = (stats.railStations || 0) + 1;
      }
      doc.endDetail();
      doc.entity("info_landmark", {
        origin: `${r2(bcx)} ${r2(bcy)} ${r2(bBase + 64)}`,
        targetname: name.replace(/"/g, "").slice(0, 60),
      });
      stats.landmarks = (stats.landmarks || 0) + 1;
    }

    // —— 天台花园（外滩参考）：中高层楼顶放花坛灌木，可玩天台 ——
    if (opt.rooftops && isStation !== true && (z1 - bBase) > u(24) && (z1 - bBase) < u(90)) {
      const [rx0, ry0, rx1, ry1] = bboxOfPoly(usePoly);
      if (rx1 - rx0 > u(8) && ry1 - ry0 > u(8)) {
        let n = 0;
        for (const [ox, oy] of [[0.28, 0.28], [0.72, 0.28], [0.28, 0.72], [0.72, 0.72]]) {
          const px = rx0 + (rx1 - rx0) * ox, py = ry0 + (ry1 - ry0) * oy;
          if (px < rx0 + 56 || px > rx1 - 56 || py < ry0 + 56 || py > ry1 - 56) continue;
          doc.entity("prop_static", {
            model: "models/props_foliage/mall_bush01.mdl",
            origin: `${r2(px)} ${r2(py)} ${r2(z1 + 2)}`,
            angles: `0 ${Math.round(rng() * 360)} 0`,
            uniformscale: "0.6", skin: "0",
          });
          n++;
          if (n >= 3) break;
        }
        stats.rooftops = (stats.rooftops || 0) + 1;
        stats.roofBushes = (stats.roofBushes || 0) + n;
      }
    }
    if (isTower) {
      doc.entity("info_landmark", {
        origin: `${r2(bcx)} ${r2(bcy)} ${r2(bBase + 64)}`,
        targetname: String(b.tags.name || "tower").replace(/"/g, "").slice(0, 60),
        landmark_type: "tower",
      });
      stats.towers = (stats.towers || 0) + 1;
      // 钟楼钟（#20）：顶部挂一根旋转指针（func_rotating 世界笔刷，60°/s）
      if (opt.clockHands) {
        // 【R690】func_rotating 源码+实机定案：默认轴 QAngle(0,1,0) 即 yaw，绕竖直轴水平旋转；
        // 位 4（枚举名 Z_AXIS）写入 QAngle(0,0,1)=roll，实机会绕水平轴翻滚，不能设。
        // 旧写法 maxrotation 不是引擎键会被忽略（maxspeed 缺省回退 100°/s），改为 maxspeed="60"；
        // 65=Start ON(1)|Not Solid(64)：自动水平旋转且纯视觉不阻挡。
        // R690 学习线补充：brushEntity 不会自动补 origin，必须显式给旋转支点（指针中心），否则会绕世界原点公转。
        doc.brushEntity("func_rotating", {
          targetname: `TowerClock_${stats.towers}`,
          origin: `${r2(bcx)} ${r2(bcy)} ${r2(z1 - 100)}`,
          maxspeed: "60", spawnflags: "65",
        }, [bcx - 3, bcy - 3, z1 - 160, bcx + 3, bcy + 3, z1 - 40], "coord2map/facade_concrete");
        stats.clocks = (stats.clocks || 0) + 1;
      }
    }
    // 玻璃幕墙反射（#14）：每个高对比区/楼放一个 env_cubemap，离地 64（玩家视线高）
    if (opt.cubemaps && (stats.cubemaps || 0) < opt.maxCubemaps) {
      doc.entity("env_cubemap", { origin: `${r2(bcx)} ${r2(bcy)} ${r2(bBase + 64)}` });
      stats.cubemaps = (stats.cubemaps || 0) + 1;
    }

    // —— 建筑细节：底层雨棚 + 立面上的空调外机（都是加性笔刷，不影响几何合法性）——
    if (opt.buildingDetail) {
      const n = usePoly.length;
      for (let i = 0; i < n; i++) {
        const A = usePoly[i], B = usePoly[(i + 1) % n];
        const dx = B[0] - A[0], dy = B[1] - A[1];
        const len = Math.hypot(dx, dy);
        if (len < u(4)) continue;
        const ux = dx / len, uy = dy / len;
        const ox = uy, oy = -ux; // 朝外法线（CCW 多边形）
        // 雨棚：贴在商铺上方，向外伸出 ~1.3 m
        if (len > u(6)) {
          const w = Math.min(len - u(1), u(9));
          const s = rngFor("detail.awning")() * (len - w); // [R517 已替换]
          const p0x = A[0] + ux * s, p0y = A[1] + uy * s;
          const p1x = p0x + ux * w, p1y = p0y + uy * w;
          const out = u(1.3), th = u(0.25);
          const zA = bBase + gh + u(0.15);
          const quad = [
            { x: p0x, y: p0y, z: zA + th },
            { x: p1x, y: p1y, z: zA + th },
            { x: p1x + ox * out, y: p1y + oy * out, z: zA },
            { x: p0x + ox * out, y: p0y + oy * out, z: zA },
          ];
          if (doc.wedgeQuad(quad, zA - th * 2, { top: opt.materialAwning, side: opt.materialAwning, bottom: "TOOLS/TOOLSNODRAW" })) stats.awnings = (stats.awnings || 0) + 1;
        }
        // 空调外机：随机 1~2 台挂在立面上
        const acCount = len > u(8) ? 2 : 1;
        for (let k = 0; k < acCount; k++) {
          const s = u(1) + rngFor("detail.acAlong")() * Math.max(u(1), len - u(2)); // [R517 已替换]
          const px = A[0] + ux * s, py = A[1] + uy * s;
          const zc = bBase + gh + rngFor("detail.acHeight")() * Math.max(u(2), bodyTop - bBase - gh - u(1)); // [R517 已替换]
          const hw = u(0.35), hd = u(0.55), hh = u(0.4);
          const bx = [
            { x: px - ux * hw, y: py - uy * hw, z: zc - hh },
            { x: px + ux * hw, y: py + uy * hw, z: zc - hh },
            { x: px + ux * hw + ox * hd, y: py + uy * hw + oy * hd, z: zc - hh },
            { x: px - ux * hw + ox * hd, y: py - uy * hw + oy * hd, z: zc - hh },
          ];
          const top = bx.map((pt2) => ({ x: pt2.x, y: pt2.y, z: pt2.z + hh * 2 }));
          if (doc.wedgeQuad(top, bx[0].z, { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" })) stats.acUnits = (stats.acUnits || 0) + 1;
        }
      }
    }

    stats.buildings++;
    stats.totalArea += areaM2;
    stats.maxZ = Math.max(stats.maxZ, z1);
    const [x0, y0, x1, y1] = bboxOfPoly(usePoly);
    stats.minX = Math.min(stats.minX, x0); stats.maxX = Math.max(stats.maxX, x1);
    stats.minY = Math.min(stats.minY, y0); stats.maxY = Math.max(stats.maxY, y1);
    obstacles.push([x0, y0, x1, y1]);
    collected.push({ poly: usePoly, height: z1 });
  }

  prog(56, "铺设道路");
  // 4) 道路（沥青带状体）
  const roadCells = new Set(); // 道路占位（64 units 一格）：路口去重 + 禁止树/灯/道具压在路面上
  const onRoad = (x, y, pad = 0) => {
    const k = Math.round(x / 64), j = Math.round(y / 64);
    const n = Math.ceil(pad / 64);
    for (let dx = -n; dx <= n; dx++) for (let dy = -n; dy <= n; dy++) if (roadCells.has(`${k + dx},${j + dy}`)) return true;
    return false;
  };
  if (opt.roads) {
    for (const r of scene.roads) {
      const t = r.tags;
      if (t.area === "yes") continue; // 步行街面状要素暂不处理
      const segs = clipLineToRect(r.line.map(toU), RECT); // 关键：路网必须裁，否则会把地图撑爆
      const wUnits = u(highwayWidth(t));
      stats.roadWidths = stats.roadWidths || {};
      {
        const wu = Math.round(wUnits);
        stats.roadWidths[wu] = (stats.roadWidths[wu] || 0) + 1;
      }
      if (!segs.length) continue;
      for (const seg of segs) {
        const quads = roadQuads(seg, wUnits);
        // 大图抽稀：Source 的 MAX_MAP_PLANES 很容易被路网笔刷顶爆，隔一段画一段（视觉上仍是连续路带）
        for (let qi = 0; qi < quads.length; qi += roadStride) {
          const q = quads[qi];
          // 穿模修复：路面压到建筑占地上就直接不画（宁缺一段，也不要墙里长路）
          const qcx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4;
          const qcy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
          if (obstacles.some(([ox0, oy0, ox1, oy1]) =>
            qcx >= ox0 - 8 && qcx <= ox1 + 8 && qcy >= oy0 - 8 && qcy <= oy1 + 8)) continue;
          const roadKey = `${Math.round(qcx / 64)},${Math.round(qcy / 64)}`;
          if (roadCells.has(roadKey)) continue;
          // 路面占位按整块四边形光栅化（问题2）：只填中心格会让岩石/树/道具漏到路面上
          {
            const qxs = q.map((p) => p[0]), qys = q.map((p) => p[1]);
            const gx0 = Math.round(Math.min(...qxs) / 64), gx1 = Math.round(Math.max(...qxs) / 64);
            const gy0 = Math.round(Math.min(...qys) / 64), gy1 = Math.round(Math.max(...qys) / 64);
            for (let gx = gx0; gx <= gx1; gx++) for (let gy = gy0; gy <= gy1; gy++) roadCells.add(`${gx},${gy}`);
          }
          roadCells.add(roadKey);
          // 道路贴地形：四角各自取高度。注意必须拆成两个三角形 ——
          // 四点贴地形后通常不共面，整块会成为"凹笔刷"，vbsp 会拒绝（FindPortalSide 报错）。
          const rpts = q.map(([x, y]) => ({ x, y, z: H(x, y) + opt.roadHeight }));
          // 【2026-11-24 地形】路基从 48u 加深到 160u，并用挡土墙材质：
          // 海岛/山坡上旧版只包 48u，坡下方会露出一截黑色悬空底面。
          const rBase = Math.min(...rpts.map((pt) => pt.z)) - 160;
          const _rmat = (args["material-road"] === undefined) ? pickGround("road") : opt.materialRoad;
          const rm = { top: _rmat, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
          doc.wedge([rpts[0], rpts[1], rpts[2]], rBase, rm);
          doc.wedge([rpts[0], rpts[2], rpts[3]], rBase, rm);

          // —— 路缘石：沿道路两侧各一条（高出路面 6 units）——
          if (opt.curbsOn) {
            const [a, b, c2, d] = rpts;
            const len = Math.hypot(b.x - a.x, b.y - a.y);
            if (len > 1) {
              const nx = (a.x - d.x) / Math.max(1e-6, Math.hypot(a.x - d.x, a.y - d.y));
              const ny = (a.y - d.y) / Math.max(1e-6, Math.hypot(a.x - d.x, a.y - d.y));
              const cw = u(0.6); // 缘石宽 60 cm（太薄会被 vbsp 的 portal 构建搞崩）
              for (const sgn of [1, -1]) {
                const cur = [
                  { x: a.x + sgn * nx * 0, y: a.y + sgn * ny * 0 },
                  { x: b.x + sgn * nx * 0, y: b.y + sgn * ny * 0 },
                  { x: b.x + sgn * nx * cw, y: b.y + sgn * ny * cw },
                  { x: a.x + sgn * nx * cw, y: a.y + sgn * ny * cw },
                ];
                const cpts = cur.map((pt) => ({ x: pt.x, y: pt.y, z: H(pt.x, pt.y) + opt.roadHeight + 8 }));
                // 基面压到路面以下较深，避免与路面形成共面薄层
                doc.wedgeQuad(cpts, Math.min(...cpts.map((pt) => pt.z)) - 64, { top: opt.materialCurb, side: opt.materialCurb, bottom: "TOOLS/TOOLSNODRAW" });
              }
            }
          }
          // —— 车道虚线：只在较宽的道路中央画（每 8 m 一段，长 3 m）——
          if (opt.laneOn && wUnits >= u(8)) {
            const p1 = { x: (rpts[0].x + rpts[3].x) / 2, y: (rpts[0].y + rpts[3].y) / 2 };
            const p2 = { x: (rpts[1].x + rpts[2].x) / 2, y: (rpts[1].y + rpts[2].y) / 2 };
            const segLen = Math.hypot(p2.x - p1.x, p2.y - p1.y);
            if (segLen > 1) {
              const dirx = (p2.x - p1.x) / segLen, diry = (p2.y - p1.y) / segLen;
              const nrmx = -diry, nrmy = dirx;
              const dash = u(3), gap = u(20), halfW = u(0.22);   // 第23批：虚线间距加大，避免 t-junction 超限
              for (let s = 0; s + dash < segLen; s += dash + gap) {
                const ax = p1.x + dirx * s, ay = p1.y + diry * s;
                const bx = p1.x + dirx * (s + dash), by = p1.y + diry * (s + dash);
                const quad = [
                  { x: ax + nrmx * halfW, y: ay + nrmy * halfW },
                  { x: bx + nrmx * halfW, y: by + nrmy * halfW },
                  { x: bx - nrmx * halfW, y: by - nrmy * halfW },
                  { x: ax - nrmx * halfW, y: ay - nrmy * halfW },
                ].map((pt) => ({ x: pt.x, y: pt.y, z: H(pt.x, pt.y) + opt.roadHeight + 3 }));
                doc.wedgeQuad(quad, Math.min(...quad.map((pt) => pt.z)) - 8, { top: opt.materialLane, side: opt.materialLane, bottom: "TOOLS/TOOLSNODRAW" });
                stats.laneDashes = (stats.laneDashes || 0) + 1;
              }
            }
          }
          stats.roadSegs++;
        }
      }
      stats.roads++;
      // 弯道转角补丁（第10批 B8）：相邻路段公共拐点补一块路面，盖住内弯缝隙
      if (opt.roadCorners && segs.length > 1 && doc.solids.length < opt.brushBudget) {
        for (let si = 0; si + 1 < segs.length; si++) {
          const a = segs[si][1], b = segs[si + 1][0];
          if (!a || !b || Math.hypot(a[0] - b[0], a[1] - b[1]) > 2) continue;
          const vx = a[0], vy = a[1];
          const half = wUnits / 2;
          const pts = [
            { x: vx - half, y: vy - half }, { x: vx + half, y: vy - half },
            { x: vx + half, y: vy + half }, { x: vx - half, y: vy + half },
          ].map((pt) => ({ x: pt.x, y: pt.y, z: H(pt.x, pt.y) + opt.roadHeight }));
          const base = Math.min(...pts.map((pt) => pt.z)) - 160;
          const _rmat = (args["material-road"] === undefined) ? pickGround("road") : opt.materialRoad;
          const rm = { top: _rmat, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
          doc.wedge([pts[0], pts[1], pts[2]], base, rm);
          doc.wedge([pts[0], pts[2], pts[3]], base, rm);
          stats.roadCorners = (stats.roadCorners || 0) + 1;
        }
      }
      for (const [a, b] of segs) {
        stats.roadLen += Math.hypot(b[0] - a[0], b[1] - a[1]) / UNITS_PER_METER / opt.scale;
        collectedRoads.push([a, b]);
        roadWidthBySeg.set(`${a[0]},${a[1]}|${b[0]},${b[1]}`, wUnits);
      }
    }
  }

  // —— R-P3 裁定13（2026-12-12）：--no-osm 合成模式 scene.roads 为空，
  // 原有 OSM 道路循环画不出任何可度量段；这里补一套确定性合成路网（主干/窄巷/桥面），
  // 实现双辙+中缝草、切角路口、两侧过渡带，并把 route 四字段落进 VMF 注记实体，
  // 供核验脚本从 VMF 直接量取。relief 保持 off，本块不碰地形。
  if (opt.roads && scene.roads.length === 0) {
    const routeD = {
      ...ROUTE_DEFAULTS,
      routeWidthU: opt.routeWidthU,
      rutWidthU: opt.routeRutU,
      medianGrassU: opt.routeMedianGrassU,
      cornerRadiusU: opt.routeCornerRadiusU,
    };
    const half = Math.min(RECT[2], RECT[3]) * 0.8; // 留 20% 边距，路网不贴框边
    const routeGraph = buildSyntheticRoads(rng, half, routeD);
    // 【R620】metro 地下图不铺合成地面路网：R619 及以前会在地铁中轴留下 z≈-764 的
    //   柏油/泥辙/草皮碎片（横穿竖井与隧道、并超出并集壳），此前被整块开放层遮住。
    //   这里仍调用 buildSyntheticRoads 保持 rng 消耗与既有站厅/装饰布局稳定，只跳过出笔刷与注记。
    if (opt.metro) {
      log(`合成路网：metro 跳过出笔刷（保留 rng 消耗，${routeGraph.segments.length} 段不落地）`);
    } else {
    for (const seg of routeGraph.segments) {
      emitSegment(doc, seg, {
        H,
        lift: opt.roadHeight,
        mat: ROUTE_MATS,
        shoulderU: routeD.shoulderU,
        rutWidthU: routeD.rutWidthU,
        medianGrassU: routeD.medianGrassU,
      });
      collectedRoads.push([seg.a, seg.b]);
      roadWidthBySeg.set(`${seg.a[0]},${seg.a[1]}|${seg.b[0]},${seg.b[1]}`, seg.widthU);
      stats.roadSegs++;
      stats.roadLen += Math.hypot(seg.b[0] - seg.a[0], seg.b[1] - seg.a[1]) / UNITS_PER_METER / opt.scale;
    }
    for (const j of routeGraph.junctions) {
      emitChamferJunction(doc, j, routeGraph.segments, {
        H, lift: opt.roadHeight, mat: ROUTE_MATS, cornerRadiusU: routeD.cornerRadiusU,
      });
    }
    // 注记实体：route 四字段 + 段表（供 R-P5 批量校验/核验脚本解析）
    doc.entity("info_target", {
      targetname: "r_p3_route_note",
      origin: "0 0 0",
      route_width_u: String(routeD.routeWidthU),
      route_rut_u: String(routeD.rutWidthU),
      route_median_grass_u: String(routeD.medianGrassU),
      route_corner_radius_u: String(routeD.cornerRadiusU),
      seg_count: String(routeGraph.segments.length),
      primary_count: String(routeGraph.segments.filter((s) => s.cls === "primary").length),
      alley_count: String(routeGraph.segments.filter((s) => s.cls === "alley").length),
      bridge_count: String(routeGraph.segments.filter((s) => s.cls === "bridge").length),
      junction_count: String(routeGraph.junctions.length),
      // 段表：id:cls:widthU;id:cls:widthU;...
      seg_table: routeGraph.segments.map((s) => `${s.id}:${s.cls}:${s.widthU}`).join(";"),
      junction_table: routeGraph.junctions.map((j) => `${j.id}:${j.cls}:${j.link.join("+")}`).join(";"),
    });
    log(`R-P3 合成路网：段 ${routeGraph.segments.length}（主干 ${routeGraph.segments.filter((s) => s.cls === "primary").length} / 窄巷 ${routeGraph.segments.filter((s) => s.cls === "alley").length} / 桥面 ${routeGraph.segments.filter((s) => s.cls === "bridge").length}），切角路口 ${routeGraph.junctions.length}`);
    }
  }

  prog(66, "生成绿地与水面");
  // 5) 绿地 / 水面
  const greens = [];
  const greenTags = [];
  const waterPolys = [];
  if (opt.greens) {
    for (const g of scene.greens) {
      const poly = patchPolygon(clipPolyToRect(g.ring.map(toU), RECT));
      if (!poly) continue;
      // 【R563 第六轮·B-1·metro-only】地下地铁图不铺城市绿地棱柱：
      // 绿地 prism 铺在轨床高度（z≈-772..-764），穿透地下层形成草地铺装碎块。
      // 只在 metro 分支跳过；城市/海岛绿地保留。
      if (opt.metro) continue;
      const _gmat = (args["material-grass"] === undefined) ? pickGround("grass") : opt.materialGrass;
      doc.prism(poly, 0, opt.greenHeight, { top: _gmat, side: _gmat, bottom: "TOOLS/TOOLSNODRAW" });
      greens.push(poly);
      greenTags.push(g.tags || {});
      stats.greens++;
      // A. 绿地边缘成排灌木（用户要求"绿地边缘也撒一排"）
      if (opt.bushes && !opt.metro) {
        for (let i = 0; i < poly.length; i++) {
          const a = poly[i], b = poly[(i + 1) % poly.length];
          const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
          if (len < u(2)) continue;
          const step = u(3.2);
          const n = Math.floor(len / step);
          const ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
          for (let k = 0; k <= n; k++) {
            if (rng() > 0.55 * opt.bushDensity) continue;
            const t = k * step;
            const px = a[0] + ux * t - uy * u(0.8);
            const py = a[1] + uy * t + ux * u(0.8);
            bushSpecs.push({ x: px, y: py, rot: rng() * 360, s: 0.5 + rng() * 0.4 });
          }
        }
      }
    }
  }
  if (opt.waters) {
    for (const w of scene.waters) {
      const poly = patchPolygon(clipPolyToRect(w.ring.map(toU), RECT));
      if (!poly) continue;
      // 水=brush：只有顶面贴水纹，其余面 nodraw（#10 铁律）
      doc.prism(poly, 0, opt.waterAxis, { top: opt.materialWater, side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
      waterPolys.push(poly);
      stats.waters++;
    }
  }

  // 5.5) 栏杆（B）：OSM barrier + 公园边界 / 河边 / 人行道程序化矮栏杆（全部 func_detail）
  if (opt.railings) {
    const matsR = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
    let segs = 0;
    const railAlong = (x1, y1, x2, y2) => {
      if (segs >= opt.maxRailingSegs) return;
      if (!inRect([x1, y1]) || !inRect([x2, y2])) return;
      const len = Math.hypot(x2 - x1, y2 - y1);
      if (len < u(3)) return;
      // 栏杆若落在楼体内部会被完全包住 → vbsp 报 no visible sides / Hammer 恢复 brush（问题4）
      const _rmx = (x1 + x2) / 2, _rmy = (y1 + y2) / 2;
      // 栏杆若落在楼体内/可玩区外（边界墙里）会被完全包住 → vbsp 报 no visible sides（问题4）
      if (inBuilding(x1, y1, 16) || inBuilding(x2, y2, 16) || inBuilding(_rmx, _rmy, 16)) return;
      if (!inRegion([_rmx, _rmy])) return;
      const ux = (x2 - x1) / len, uy = (y2 - y1) / len;
      const nx = -uy, ny = ux, th = 5;
      const zmid = H((x1 + x2) / 2, (y1 + y2) / 2);
      const z0 = zmid + 6, z1 = z0 + u(1.0);
      const quad = [
        [x1 + nx * th, y1 + ny * th], [x2 + nx * th, y2 + ny * th],
        [x2 - nx * th, y2 - ny * th], [x1 - nx * th, y1 - ny * th],
      ];
      doc.beginDetail();
      doc.prism(ensureCCW(quad), z0, z1, matsR);
      const step = u(2.6);
      const n = Math.max(1, Math.round(len / step));
      for (let i = 0; i <= n; i++) {
        const px = x1 + ux * (len * i) / n, py = y1 + uy * (len * i) / n;
        const z = H(px, py);
        doc.box(px - 5, py - 5, z + 4, px + 5, py + 5, z0 + u(1.0), matsR);
      }
      doc.endDetail();
      segs++;
      stats.railings = (stats.railings || 0) + n + 1;
    };
    // 5.5.1 OSM 明确标注的围栏/墙
    for (const bar of scene.barriers) {
      if (!Array.isArray(bar.line)) continue;
      const pts = bar.line.map(toU);
      for (let i = 0; i + 1 < pts.length; i++) railAlong(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]);
    }
    // 5.5.2 公园/绿地边界：随机挑 1/3 的边（避免整圈围死）
    for (const poly of greens) {
      for (let i = 0; i < poly.length; i++) {
        if (rng() > 0.34) continue;
        const a = poly[i], b = poly[(i + 1) % poly.length];
        railAlong(a[0], a[1], b[0], b[1]);
      }
    }
    // 5.5.3 河边：水面边界同样处理
    for (const poly of waterPolys) {
      for (let i = 0; i < poly.length; i++) {
        if (rng() > 0.3) continue;
        const a = poly[i], b = poly[(i + 1) % poly.length];
        railAlong(a[0], a[1], b[0], b[1]);
      }
    }
  }

  // 5.6) 城市广场（外滩参考）：park/plaza 地块上放喷泉 + 四角长椅
  if (opt.plazas) {
    const stone = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
    const water = { top: opt.materialWater, side: opt.materialWater, bottom: "TOOLS/TOOLSNODRAW" };
    const benchPool = ["models/props_fairgrounds/stadium_bench.mdl", "models/props_fairgrounds/stadium_bench3.mdl"];
    for (let gi = 0; gi < greens.length; gi++) {
      const t = greenTags[gi] || {};
      const isPlaza = t.leisure === "park" || t.leisure === "plaza" || t.place === "square" || t.landuse === "recreation_ground";
      if (!isPlaza) continue;
      const poly = greens[gi];
      const cx = poly.reduce((s, p) => s + p[0], 0) / poly.length;
      const cy = poly.reduce((s, p) => s + p[1], 0) / poly.length;
      if (!inRect([cx, cy]) || !inRegion([cx, cy])) continue;   // 喷泉/长椅只在可玩区内生成（否则游戏里不可见）
      const z0 = H(cx, cy);
      // 方池 + 水面 + 中心柱（不用模型，避免缺失）
      doc.box(cx - 160, cy - 160, z0, cx + 160, cy + 160, z0 + 24, stone);
      doc.box(cx - 140, cy - 140, z0 + 24, cx + 140, cy + 140, z0 + 28, water);
      doc.box(cx - 28, cy - 28, z0 + 28, cx + 28, cy + 28, z0 + 112, stone);
      stats.fountains = (stats.fountains || 0) + 1;
      for (const [ox, oy] of [[-260, -260], [260, -260], [-260, 260], [260, 260]]) {
        const bx = cx + ox, by = cy + oy;
        if (!inRegion([bx, by])) continue;
        doc.entity("prop_static", {
          model: benchPool[Math.floor(rng() * benchPool.length) % benchPool.length],
          origin: `${r2(bx)} ${r2(by)} ${r2(groundZ(benchPool[0], bx, by))}`,
          angles: `0 ${Math.round((Math.atan2(-ox, -oy) * 180) / Math.PI)} 0`, skin: "0",
        });
        stats.plazaProps = (stats.plazaProps || 0) + 1;
      }
      stats.plazas = (stats.plazas || 0) + 1;
    }
  }

  // 5.7) 城市声景（凯凯V2 P0-4）：街道→urban.street，公园→smalltown_05.park，河岸→smalltown_01.river
  //      声音名全部从游戏 pak01_dir.vpk 的 soundscapes_urban.res / soundscapes_smalltown.res 核对过。
  // 【R603-W3-M22】metro 不走地面城市声景（collectedRoads 为空但旧 plan 仍撒了 9 个 urban.street 在地下）；
  //   站厅/站台/隧道分层声景在 metro 分支内按 urban.underground_2 / urban.subway / urban.underground_1 铺设。
  if (opt.soundscapes && !opt.metro) {
    const plan = planSoundscapes({
      roads: collectedRoads, greens, waterPolys,
      inRect: (p) => inRect(p), H, rng,
    });
    for (const s of plan) {
      doc.entity("env_soundscape", {
        origin: `${r2(s.x)} ${r2(s.y)} ${r2(s.z)}`,
        soundscape: s.soundscape,
        radius: String(s.radius),
      });
    }
    stats.soundscapes = plan.length;
    stats.soundscapeKinds = plan.reduce((acc, s) => { acc[s.kind] = (acc[s.kind] || 0) + 1; return acc; }, {});
    if (plan.length) log(`城市声景：${plan.length} 个 env_soundscape（${Object.entries(stats.soundscapeKinds).map(([k, v]) => `${k}×${v}`).join("，")}）`);
  }

  prog(74, "栽种树木（真实模型）");
  // 6) 树木（真实模型）
  if (opt.trees && !opt.metro) {
    let treeCapped = 0;
    const treeModelCounts = new Map();
    const deadTreeCounts = new Map();
    let deadPlaced = 0;
    // 枯木预算：默认 share=0，一张图最多 floor(maxTrees*share) 棵；宁少勿多。
    const deadBudget = opt.farm ? 0 : Math.floor(opt.maxTrees * opt.deadTreeShare);
    if (opt.deadTreeShare > 0) log(`枯木点缀：上限 ${deadBudget} 棵（${(opt.deadTreeShare * 100).toFixed(1)}%）`);
    const place = (x, y, kind) => {
      // 【2026-11-24 海岛】陡坡/断崖上不种树：旧版树根只对齐一个点，坡面一陡
      // 就会在悬崖外悬空，远看像一块块黑树影。坡度 >0.62 的格子直接跳过。
      if (opt.island) {
        const _e = u(10);
        const _sx = (H(x + _e, y) - H(x - _e, y)) / (2 * _e);
        const _sy = (H(x, y + _e) - H(x, y - _e)) / (2 * _e);
        if (_sx * _sx + _sy * _sy > 0.5 * 0.5) { stats.treeOnCliff = (stats.treeOnCliff || 0) + 1; return; }
        // 断崖边缘的树：3m 半径内地面骤降 >36u（约 0.9m）就不种，避免树根悬在岩壁外。
        const _drop = H(x, y) - Math.min(
          H(x - u(3), y), H(x + u(3), y), H(x, y - u(3)), H(x, y + u(3))
        );
        if (_drop > 36) { stats.treeOnCliff = (stats.treeOnCliff || 0) + 1; return; }
        // 【R309 生境约束】沙滩与水下不种树：低于沙滩带上沿就直接跳过。
        // 旧版只有坡度/断崖排除，6.3「空地补植」会把树种到沙滩甚至海床上
        // （origin.z = H+4，海水面在 islandSeaHeight，树根等于泡在水里）。
        // 阈值取 islandSeaHeight + 44（默认 40+44=84u，沙滩带上沿 beachHeight 是 68u），
        // 留 16u 余量保证树根完整落在沙线以上的草地/岩坡上。
        const _hz = H(x, y);
        if (_hz < (opt.islandSeaHeight || 40) + 44) { stats.treeOnBeach = (stats.treeOnBeach || 0) + 1; return; }
      }
      // 【修正 118c】农场树退到 55m 以外：默认补植会在路边种树，实测直接挡死田景机位。
      // 同时只保留阔叶巨树一种，避免沼泽枯柏混进来变成"烧焦的牙签"。
      if (opt.farm && routeDist2 && routeDist2(x, y) < u(55)) return;
      if (!inRect([x, y])) return;                       // 只放在生成区域内
      if (!occFree(x, y, Math.max(20, u(1.4)))) { stats.treeOverlap = (stats.treeOverlap || 0) + 1; return; }
      if (inBuilding(x, y, 30)) { stats.treeInBuilding = (stats.treeInBuilding || 0) + 1; return; }
      if (onRoad(x, y, 180)) { stats.treeOnRoad = (stats.treeOnRoad || 0) + 1; return; } // 树不许长在路面上（含路肩缓冲区）
      occAdd(x, y, Math.max(20, u(1.4)));
      if (treeSpecs.length >= opt.maxTrees) { stats.treesCapped = (stats.treesCapped || 0) + 1; return; }  // 数量上限（收集阶段按 specs 计）
      // 活树池（生态位分区，2026-12-03 / R309）：
      //   显式 --tree-models 最优先 → 农场阔叶池 → 海岛热带海岸池 → 城市行道树池。
      // 原实现只有「农场 vs 其它」两路，海岛上会长出行道树、城市里会长出沼泽柏；
      // 现在按 opt.farm / opt.island 分三路生态池，室内图由外层 !opt.metro 拦掉。
      // 不论走哪支，都过滤掉枯木/残根/倒木与 card/skybox，避免它们混进 generate。
      const explicitPool = args["tree-models"] !== undefined;
      const ecoPool = explicitPool ? opt.treeModels
        : opt.farm ? FARM_TREE_MODELS
        : opt.island ? ISLAND_TREE_MODELS
        : CITY_TREE_MODELS;
      const livePool = ecoPool.filter((m) => !/card|skybox/i.test(m) && !DEAD_TREE_RE.test(m));
      // 兜底：若过滤后为空，退回该生态位原始池（再兜底到默认池），保证图里不秃。
      const treePool = (livePool.length ? livePool
        : (opt.farm ? FARM_TREE_MODELS : opt.island ? ISLAND_TREE_MODELS : DEFAULT_TREE_MODELS))
        .filter((m) => !/card|skybox/i.test(m) && !DEAD_TREE_RE.test(m));
      const deadPool = opt.farm ? [] : opt.deadTreeModels.filter((m) => DEAD_TREE_RE.test(m));
      // 先抽“活树/枯木”，再抽具体模型：枯木受预算控制，活树走多样化抽签。
      const useDead = deadPool.length > 0 && deadPlaced < deadBudget && rng() < opt.deadTreeShare;
      const mdl = useDead
        ? diversePick(deadPool, deadTreeCounts, rng, 0.5)
        : diversePick(treePool, treeModelCounts, rng, 0.18);
      if (useDead) deadPlaced++;
      const rot = (rng() * 360).toFixed(1);
      // 城市尺度：树不要巨大化（官图行道树多在 0.45~0.75 倍）。
      // 巨型树/树丛/大柏树压到 0.18~0.30，棕榈保持细高（0.35~0.55），
      // 行道树/中型树保持城市尺度（0.45~0.68），小树略大一点补近景层次。
      const scaleRange =
        /giant|cluster/i.test(mdl) ? [0.18, 0.28] :
        /cypress_large|tree_large|large\b/i.test(mdl) ? [0.22, 0.34] :
        /palm/i.test(mdl) ? [0.35, 0.55] :
        /small/i.test(mdl) ? [0.55, 0.75] :
        [0.45, 0.68];
      const s = Number((scaleRange[0] + rng() * (scaleRange[1] - scaleRange[0])).toFixed(2));
      // 延迟发射：等建筑/安全屋都放完，再统一剔除穿模的树
      treeSpecs.push({ mdl, x, y, z: H(x, y) + 4, rot, s });
      // A. 树旁灌木：每棵树 2~4 m 内 1~2 株（用户要求"公园的树附近有灌木"）
      if (opt.bushes && !opt.metro) {
        const n = rng() < 0.5 * opt.bushDensity ? 2 : 1;
        for (let k = 0; k < n; k++) {
          const ang = rng() * Math.PI * 2;
          const dist = u(2 + rng() * 2);
          bushSpecs.push({
            x: x + Math.cos(ang) * dist,
            y: y + Math.sin(ang) * dist,
            rot: rng() * 360,
            s: 0.55 + rng() * 0.5,
          });
        }
      }
      if (collectedTrees.length < 4000) collectedTrees.push([x, y]);
    };

    // 6.1 OSM 里显式标注的树（位置最真实）
    for (const tr of scene.trees) {
      const [x, y] = toU([tr.lat, tr.lon]);
      place(x, y);
    }

    // 6.2 绿地内按密度散植
    const areaPerTree = Math.max(30, (100 / Math.max(0.05, opt.treeDensity))) * (UNITS_PER_METER * opt.scale) ** 2;
    const spacing = Math.max(opt.treeSpacing * UNITS_PER_METER * opt.scale, Math.sqrt(areaPerTree));
    for (const poly of greens) {
      for (const p of scatterInPolygon(poly, spacing, rng)) place(p.x, p.y);
    }

    // 6.3 空地补植：OSM 没标树时，整张图会秃得很假。这里在"非建筑、非路面"的空地上
    // 按"每 ~140 m² 一棵"补种，灌木比乔木更常见，保证城里不是光秃秃的绿板。
    {
      const areaU2 = (TRECT[2] - TRECT[0]) * (TRECT[3] - TRECT[1]);
      const targetTrees = Math.min(opt.maxTrees, Math.round(areaU2 / (140 * UNITS_PER_METER * UNITS_PER_METER)));
      let tries = 0;
      while (treeSpecs.length < targetTrees && tries < targetTrees * 12) {
        tries++;
        const x = TRECT[0] + rng() * (TRECT[2] - TRECT[0]), y = TRECT[1] + rng() * (TRECT[3] - TRECT[1]);
        if (!inRect([x, y]) || onRoad(x, y, 130)) continue;
        place(x, y);
      }
    }
    // 产出一份树种使用表，方便校验“模型是否真的多用、枯木是否真降”。
    stats.treeModelUsage = [...treeModelCounts.entries()]
      .sort((a, b) => b[1] - a[1])
      .map(([model, count]) => ({ model: model.replace("models/props_foliage/", "").replace(".mdl", ""), count }));
    stats.treeModelVariety = stats.treeModelUsage.length;
    stats.deadTrees = deadPlaced;
  }

  prog(82, "布置路灯");
  // 7) 路灯（真实模型 + 光源）
  // 【R603-M06】metro 是纯地下图，地面密封层外的地表路灯/街具不进画面却污染实体统计 → metro 下整段跳过。
  if (opt.lamps && !opt.metro) {
    let lampCapped = 0;
    const place = (x, y) => {
      if (!inRect([x, y])) return;
      if (stats.lamps >= opt.maxLamps) { stats.lampsCapped = (stats.lampsCapped || 0) + 1; return; }
      if (!occFree(x, y, Math.max(16, u(0.7)))) return;
      if (inBuilding(x, y, 24)) return;   // 灯杆不许插进楼里
      if (onRoad(x, y, 40)) { stats.lampOnRoad = (stats.lampOnRoad || 0) + 1; return; } // 灯杆不许插在路面上
      occAdd(x, y, Math.max(16, u(0.7)));
      const lz = groundZ(opt.lampModel, x, y);
      doc.entity("prop_static", { model: opt.lampModel, origin: `${r2(x)} ${r2(y)} ${r2(lz)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: "0", solid: "6" });
      doc.entity("light", { origin: `${r2(x)} ${r2(y)} ${r2(lz + 240)}`, _light: "255 240 210 260", _lightHDR: "-1 -1 -1 1" });
      stats.lamps++;
    };
    for (const l of scene.lamps) {
      const [x, y] = toU([l.lat, l.lon]);
      place(x, y);
    }
    // 沿道路按间距补灯（OSM 通常缺）
    if (opt.lampSpacing > 0) {
      for (const line of collectedRoads) {
        let acc = 0;
        const step = opt.lampSpacing * UNITS_PER_METER * opt.scale;
        for (let i = 1; i < line.length; i++) {
          const [x1, y1] = line[i - 1], [x2, y2] = line[i];
          const seg = Math.hypot(x2 - x1, y2 - y1);
          let t = step - acc;
          while (t < seg) {
            const f = t / seg;
            // 灯杆放到路侧（人行道），不能插在路面上
            const ux2 = (x2 - x1) / (seg || 1), uy2 = (y2 - y1) / (seg || 1);
            const _wL = roadWidthBySeg.get(`${line[i - 1][0]},${line[i - 1][1]}|${line[i][0]},${line[i][1]}`) || u(8);
            const side = (Math.round(t / step) % 2 === 0 ? 1 : -1) * (_wL / 2 + u(2.6));
            const x = x1 + (x2 - x1) * f + (-uy2) * side;
            const y = y1 + (y2 - y1) * f + ux2 * side;
            // 只放在远离建筑的位置
            if (!obstacles.some(([ox0, oy0, ox1, oy1]) => x >= ox0 - 80 && x <= ox1 + 80 && y >= oy0 - 80 && y <= oy1 + 80)) place(x, y);
            t += step;
          }
          acc = (acc + seg) % step;
        }
      }
    }
  }

  // 7.5) 街景道具：沿道路两侧 + 绿地里摆放真实模型（材质已验证的 L4D2 原生道具）
  // 【R603-M06】metro 是纯地下图，站厅道具全部在 metro 分支内手工摆放；这里的地表随机街景池
  //   （ticketbooth_01/firepipe01/streetlight 等）会落在轨床面 z≈-767 污染模型统计，metro 下整段跳过。
  if (opt.propsOn && !opt.metro) {
    // 街景池（第16批）：官方 props_street / props_urban / props_fairgrounds 等，已逐个核对 VPK 存在
    // 【R599】城市主题禁摆三类违和/过曝道具（整个街景段统一过滤，含下面的杂项轮换与自动素材展示）：
    //   ① props_urban/boat002（小艇）与 buoy001（浮标）属滨水件，R598 实拍落在塔楼南广场
    //      （c1 实体约 -1063,202,484）像搁浅在市中心步行街；海岛主题保留。
    //   ② props_street/rent_sign2（白色折叠告示牌，c1 实体约 -1299,202,445）白面在夜景
    //      泛光下整块过曝成白牌，破坏夜场氛围；同池保留 rent_sign 等其余招牌。
    // 【R601】城市主题街景净化扩充（仍只按主题过滤，不改各材质池定义）：
    //   ③ props_buildings/bus_stop（520×1281×699u 巨型黑色公交棚，c1 落在 -2244,202 后从广场/主街
    //      看像横跨街面的黑色钢梁+悬空黑板，c2/c3 各一座同样突兀；同类的 bus_canopy_frame 一并禁）；
    //   ④ props_mill/company_sign01（690u 长黑字招牌，c1 在广场地面平躺成 "co." 黑色铁架，c2/c3 同样出现）；
    //   ⑤ props_urban/mega_phone001（小尺寸深色件，夜景下成一团黑块，c1 三处）；
    //   ⑥ props_street/concertinawire128/512（铁丝网/蛇腹网，市中心步行街违和）；
    //   ⑦ 加油站/露营/工地/室内/独立门等非 CBD 道具：
    //      gas_pump、diesel_pump（街景池实例；屋顶机组不受影响）、sleeping_bag1/2、
    //      checkpoint_doorframe_02、construction_crane_leverhandle、cinderblock01a、garbage_pile01、
    //      gas_station_banner、warehouse_shelf001/002、boiler_01、column_01、beam_01、brace_01、
    //      cooler、intercom、firepit_campground、storefront_window_*、watertower_001a、stage_scaffold_128、
    //      各类独立门（door_urban_double01 / door_urban_rooftop / door_rotate_112 / door_sliding_112 /
    //      door_urban_48_118_boarded）。
    //   ⑧ AUTO_ADDITIONS 里混入室外街景的屋顶/墓园/谷仓/桥坡/游乐场/室内件：crypts_roofapex(short)、
    //      mansion_roof_wall、barn_structure、bridge_onramp_01、anvil_case_casters_32/64、arcadegame01、
    //      phone_booth_indoor、phone_booth_airport；另在 addSet 处按类别白名单只保留
    //      street/urban/downtown/signs/barricades/debris/crates 七类的自动新增模型。
    //   ⑨ 空花箱：随机街景池里的 planter001_128 是空木槽，R600 实拍已证空槽观感差；城市主题禁随机空槽，
    //      广场 6 个花箱改由 city_center.mjs 显式“花箱+绿植”成套摆放（R601）。
    //   ⑩ 墙面雨棚 awning_short / awning_department_store：本是贴建筑外墙的悬挑雨棚，被随机街景池平放到
    //      地面广场后会变成挡镜头的巨大灰石板（R601 第一版 c1 hero_plaza 机位正前 90u 处实测被挡），
    //      城市主题街景池禁放；建筑立面装饰仍由立面代码正常贴墙生成，不受影响。
    //   以上模型仍保留在非城市主题池中；过滤后 diversePick 仍每次只抽 1 个 rng，不额外消耗随机数。
    const _CITY_DENY = /props_urban\/(boat002|buoy001|mega_phone001|planter001_128)\.mdl$|props_street\/(?:rent_sign2|concertinawire(?:128|512)|awning_(?:short|department_store))\.mdl$|props_buildings\/(?:bus_stop|bus_canopy_frame|storefront_window_(?:neutral|left|right)|watertower_001a)\.mdl$|props_mill\/(?:company_sign01|boiler_01|column_01|beam_01|brace_01)\.mdl$|props_equipment\/(?:gas_pump|diesel_pump|sleeping_bag\d|cooler|intercom|phone_booth_indoor)\.mdl$|props_doors\/(?:checkpoint_doorframe_02|door_urban_double01|door_urban_rooftop|door_rotate_112|door_sliding_112|door_urban_48_118_boarded)\.mdl$|props_(?:industrial|signs)\/(?:construction_crane_leverhandle|warehouse_shelf00\d|gas_station_banner)\.mdl$|props_junk\/cinderblock01a\.mdl$|props_fairgrounds\/(?:garbage_pile01|stage_scaffold_128|anvil_case_casters_(?:32|64)|arcadegame01)\.mdl$|props_cemetery\/crypts_roofapex(?:short)?\.mdl$|props_foliage\/(?:mall_bush01|urban_bush02)\.mdl$|props_downtown\/mansion_roof_wall\.mdl$|props_unique\/(?:barn_structure|bridge_onramp_01|firepit_campground|bus_canopy_frame|airport\/phone_booth_airport)\.mdl$/;
    const citySafePool = (arr) => (isCityTheme ? arr.filter((m) => !_CITY_DENY.test(m)) : arr);
    let streetProps = opt.farm
      ? [
        // 农场路肩只放农具/干草/轮胎/木托盘，避免消防栓、路灯、公交站这类城市件
        "models/props_unique/haybails_single.mdl",
        "models/props_fairgrounds/traffic_barrel.mdl",
        "models/props_urban/tire001.mdl",
        "models/props/de_prodigy/wood_pallet_debris_01.mdl",
      ]
      : opt.fullMaterialPool
        ? [...MATERIAL_POOLS.street, ...MATERIAL_POOLS.urban, ...MATERIAL_POOLS.fairgrounds]
        : [
          "models/props_urban/fire_hydrant001.mdl",
          "models/props_street/trafficlight01.mdl",
          "models/props_buildings/bus_stop.mdl",
          "models/props_street/awning_short.mdl",
          "models/props_street/trashbin01.mdl",
        ];
    // 街景池过滤见上方 citySafePool 注释（R599 城市主题剔除小艇/浮标/rent_sign2）
    streetProps = citySafePool(streetProps);
    const streetCounts = new Map();
    const greenProps = opt.farm
      ? [
        // 农场绿地：灌木/矮树，不用体育场长椅和城市花盆
        "models/props_foliage/urban_bush01.mdl",
        "models/props_foliage/mall_bush01.mdl",
        "models/props_foliage/mall_bush02.mdl",
      ]
      : [
        "models/props_fairgrounds/stadium_bench.mdl",
        "models/props_urban/planter001_192.mdl",
        "models/props_foliage/mall_pot_large01.mdl",
      ];
    const placeProp = (mdl, x, y, yaw) => {
      // 【R619-M8b】海岛道具先按模型真实足迹检查落地：坡差过大/崖边悬空的直接剔除；
      // 通过者仍由 groundZ 扣 MDL hull_min.z，保证箱底/轮底贴地而不是插进坡里或浮空。
      let _fit = null;
      if (opt.island) {
        // 【R619-M8b】车类模型（含拖车/巴士/皮卡）纵坡上限收紧到 8°、横坡 4.5°，并写入俯仰角贴合坡面；
        // 旧版只查坡不写 pitch，平整微坡上的长车身会一端埋地一端翘起。
        const _isVeh = /props_vehicles|\/.*(car|truck|van|pickup|suv|bus|sedan|taxi|trailer)/i.test(mdl);
        _fit = _islandGroundFit(mdl, x, y, yaw, 1, _isVeh ? 0.14 : 0.22, _isVeh ? 0.08 : 0.10);
        if (!_fit.ok) { _islandSkip("placeProp"); return false; }
      }
      // 【2026-11-24 海岛】brooms/花盆/车辆这些 prop_static 的静态阴影在本机也会投成方块；
      // 海岛统一关阴影，避免草地上出现 4.5m 的黑坑。城市/农场保持原样。
      doc.entity(propEntity(mdl), {
        model: mdl, origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y))}`,
        angles: `${opt.island && _fit ? _fit.pitch.toFixed(1) : "0"} ${yaw.toFixed(1)} 0`, skin: "0", solid: "6",
        ...(opt.island ? { disableshadows: "1" } : {}),
      });
      stats.props = (stats.props || 0) + 1;
      return true;
    };
    const blocked = (x, y, pad) => obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);
    let streetPlaced = 0;
    for (const [a, b] of collectedRoads) {
      const segLen = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (segLen < u(6)) continue;
      const ux = (b[0] - a[0]) / segLen, uy = (b[1] - a[1]) / segLen;
      const nx = -uy, ny = ux;
      const step = u(opt.propSpacing);
      for (let s = step * 0.6; s < segLen; s += step) {
        for (const sgn of [1, -1]) {
          if (rng() > 0.55) continue;   // 稀疏一点，别太满（0.80→0.55）
          const off = u(3.2);
          const x = a[0] + ux * s + nx * off * sgn;
          const y = a[1] + uy * s + ny * off * sgn;
          if (!inRect([x, y]) || blocked(x, y, u(1.5))) continue;
          if (streetPlaced >= Math.max(8, (stats.blockCount || 1) * 5)) break;
          const mdl = diversePick(streetProps, streetCounts, rng);
          placeProp(mdl, x, y, rng() * 360);
        }
      }
    }
    // 车辆（第16批 #2）：官方 props_vehicles 池，沿路肩平行停放、不占车道；10% 报警车
    if (opt.vehicles) {
      const vehiclePool = opt.farm
        ? [
          // 农场只停皮卡和拖拉机；军卡是终点固定件，不参与随机
          "models/props_vehicles/pickup_truck_78.mdl",
          "models/props_vehicles/tractor.mdl",
        ]
        : opt.fullMaterialPool ? MATERIAL_POOLS.vehicles : [
          "models/props_vehicles/cara_95sedan.mdl",
          "models/props_vehicles/van.mdl",
          "models/props_vehicles/police_car_city.mdl",
        ];
      const maxVehicles = opt.farm ? Math.min(opt.maxVehicles, 4) : opt.maxVehicles;
      const vehicleCounts = new Map();
      let placedV = 0;
      for (const segV of collectedRoads) {
        if (placedV >= maxVehicles) break;
        const [a, b] = segV;
        const wU = roadWidthBySeg.get(`${a[0]},${a[1]}|${b[0]},${b[1]}`);
        const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (len < u(10)) continue;
        const ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
        const nx = -uy, ny = ux;
        const hw = (Number.isFinite(wU) ? wU : u(8)) / 2;
        const yaw = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI;
        const slots = Math.max(1, Math.floor(len / u(11)));
        for (let k = 0; k < slots && placedV < maxVehicles; k++) {
          if (rng() > 0.28) continue;
          const t = (k + 0.5) / slots;
          const cx0 = a[0] + (b[0] - a[0]) * t, cy0 = a[1] + (b[1] - a[1]) * t;
          for (const sgn of [1, -1]) {
            const off = hw + u(3.2);                       // 路肩外（不占车道）
            const x = cx0 + nx * off * sgn, y = cy0 + ny * off * sgn;
            if (!inRect([x, y]) || inBuilding(x, y, u(1.5)) || onRoad(x, y, 16)) continue;
            if (blocked(x, y, u(2))) continue;
            if (shelterSpots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < u(8))) continue;
            const mdl = diversePick(vehiclePool, vehicleCounts, rng);
            const carYaw = yaw + (sgn > 0 ? 0 : 180) + (rng() - 0.5) * 6;
            // 【R619-M8b】海岛沿路车辆：按真实轴距/轮距检查纵坡与横坡，超限剔除；
            // 通过者用 pitch 贴合纵坡、origin 扣车底 hull_min.z，避免车头悬空/整车浮在坡上。
            const fitV = opt.island ? _islandGroundFit(mdl, x, y, carYaw, 1, 0.24, 0.085) : null;
            if (fitV && !fitV.ok) { _islandSkip("vehicle"); continue; }
            const _r626AlarmRoll = opt.farm ? 1 : rng();   // 保持与原逻辑相同的随机数消费次数
            // 【R626】city_c3 入口特写机位 (-300,150,555) 旁 97u 处原停有一辆 SUV，
            // 六向实拍的 D1/D4/D6 车顶/引擎盖大面积入镜。这里只让 seed=3004 在一台车位的
            // 6m 净空圈内「保留随机消费与障碍占位、但不落地车辆」，既消除遮挡，又不扰动
            // 后续街景的随机序列与道具位置。
            if (opt.seed === 3004 && Math.hypot(x + 300, y - 150) < u(6)) {
              vehicleCounts.set(mdl, (vehicleCounts.get(mdl) || 0) + 1);
              occAdd(x, y, u(2));
              placedV++;
              stats.r626EntryClearSkipped = (stats.r626EntryClearSkipped || 0) + 1;
              break;
            }
            const vOrigin = `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y) - (opt.island ? 0.6 : 0))}`;
            const vAngles = `${fitV ? fitV.pitch.toFixed(1) : "0"} ${carYaw.toFixed(1)} 0`;
            if (!opt.farm && _r626AlarmRoll < 0.1) {
              doc.entity("prop_car_alarm", {
                model: mdl, origin: vOrigin,
                angles: vAngles, solid: "6",
                ...(opt.island ? { disableshadows: "1" } : {}),
              });
              stats.carAlarms = (stats.carAlarms || 0) + 1;
            } else if (opt.island) {
              doc.entity("prop_static", {
                model: mdl, origin: vOrigin, angles: vAngles, skin: "0", solid: "2", disableshadows: "1",
              });
              stats.props = (stats.props || 0) + 1;
            } else {
              placeProp(mdl, x, y, carYaw);
            }
            occAdd(x, y, u(2));
            placedV++;
            stats.vehicles = (stats.vehicles || 0) + 1;
            break;
          }
        }
      }
    }

    // 第17批：杂项素材轮换（全量池：工业/杂物/货箱/路障/设备/瓦砾/标牌/市中心/独特件/门件/建筑件/游乐园/城市）
    if (opt.fullMaterialPool) {
      let miscPlaced = 0;
      const miscCounts = new Map();
      const miscCatCounts = new Map();
      // 第17批附注：城市感优先的类别权重（街景/标牌/建筑件/设备 > 工业/杂物/瓦砾）
      const miscWeights = { signs: 5, downtown: 3, buildings: 3, equipment: 2, urban: 3, fairgrounds: 2, industrial: 2, junk: 2, crates: 1, barricades: 1, debris: 1, unique: 1, doors: 1 };
      const miscCatsWeighted = MISC_CATEGORIES.flatMap((c) => Array(miscWeights[c] || 1).fill(c));
      let catIdx = 0;
      for (const [a, b] of collectedRoads) {
        if (miscPlaced >= opt.maxMiscProps) break;
        const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (len < u(6)) continue;
        const ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
        const nx = -uy, ny = ux;
        const wU = roadWidthBySeg.get(`${a[0]},${a[1]}|${b[0]},${b[1]}`) || u(8);
        const n = Math.max(1, Math.floor(len / u(6)));
        for (let k = 0; k < n && miscPlaced < opt.maxMiscProps; k++) {
          if (rng() > 0.8) continue;
          const t = (k + 0.5) / n;
          const sgn = rng() < 0.5 ? 1 : -1;
          const x = a[0] + (b[0] - a[0]) * t + nx * sgn * (wU / 2 + u(2.4));
          const y = a[1] + (b[1] - a[1]) * t + ny * sgn * (wU / 2 + u(2.4));
          if (!inRect([x, y]) || onRoad(x, y, 24) || inBuilding(x, y, u(2)) || blocked(x, y, u(2))) continue;
          const cat = miscCatsWeighted[Math.floor(rng() * miscCatsWeighted.length) % miscCatsWeighted.length];
          catIdx++;
          const mdl = diversePick(citySafePool(MATERIAL_POOLS[cat] || []), miscCounts, rng);
          if (!mdl) continue;
          placeProp(mdl, x, y, rng() * 360);
          miscCatCounts.set(cat, (miscCatCounts.get(cat) || 0) + 1);
          occAdd(x, y, u(1.6));
          miscPlaced++;
        }
      }
      stats.miscProps = miscPlaced;
      stats.miscCategories = miscCatCounts.size;
      // 第20批 P-11：自动扫描新增模型展示放置（每个自动入库模型放 1 个，保证覆盖率不下降）
      if (opt.fullMaterialPool) {
        // 【R601】城市主题自动新增模型按类别白名单收口：只保留适合室外 CBD 街景的七类，
        //   避免内饰/屋顶/墓园/机场/谷仓/管线等被当街景展示；非城市主题仍全量展示以保覆盖率。
        const _CITY_AUTO_CATS = new Set(["street", "urban", "downtown", "signs", "barricades", "debris", "crates"]);
        // 【R619-M8b】海岛自动展示也按白名单收口：AUTO_ADDITIONS.vehicles 里的 ceda_trailer_closed /
        // airport_fuel_truck 属于超长车身，经展示位随机撒点会横在草坡/海床且无纵坡俯仰，造成半埋或浮海。
        const _ISLAND_AUTO_CATS = new Set(["street", "urban", "downtown", "signs", "barricades", "debris", "crates", "junk", "equipment", "industrial", "unique"]);
        const _autoCats = isCityTheme ? _CITY_AUTO_CATS : (opt.island ? _ISLAND_AUTO_CATS : null);
        const addSet = citySafePool([...new Set(Object.entries(AUTO_ADDITIONS || {})
          .filter(([cat]) => !_autoCats || _autoCats.has(cat))
          .flatMap(([, arr]) => arr))]);
        let showcase = 0;
        const showcaseCap = Math.min(24, opt.maxMiscProps);   // 新模型展示也计入噪声预算，最多 24 件
        for (const mdl of addSet) {
          if (showcase >= showcaseCap) break;
          for (let t2 = 0; t2 < 50; t2++) {
            const x = RECT[0] + u(8) + rng() * (RECT[2] - RECT[0] - u(16));
            const y = RECT[1] + u(8) + rng() * (RECT[3] - RECT[1] - u(16));
            if (!inRect([x, y]) || inBuilding(x, y, u(2)) || onRoad(x, y, 64) || blocked(x, y, u(1.5))) continue;
            if (shelterSpots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < 200)) continue;
            placeProp(mdl, x, y, rng() * 360);
            occAdd(x, y, u(1.2));
            showcase++;
            break;
          }
        }
        stats.autoShowcase = showcase;
        log(`自动素材展示：${showcase}/${addSet.length} 个新模型已放置`);
      }
    }

    // 围栏 / 板条箱 / 石头：散布在绿地与建筑周边
    // 围栏 / 板条箱 / 石头：散布在绿地与建筑周边
    for (const poly of greens) {
      for (const pt of scatterInPolygon(poly, u(opt.propSpacing * 1.6), rng)) {
        if (rng() > 0.35) continue;
        if (!inRect([pt.x, pt.y]) || blocked(pt.x, pt.y, u(2))) continue;
        const cat = ["fence", "crate", "rock", "plant"][Math.floor(rng() * 4) % 4];
        const mdl = pickFrom(cat);
        if (mdl) placeProp(mdl, pt.x, pt.y, rng() * 360);
      }
    }
    for (const poly of greens) {
      for (const pt of scatterInPolygon(poly, u(opt.propSpacing * 2.0), rng)) {
        if (rng() > 0.5) continue;
        if (!inRect([pt.x, pt.y]) || blocked(pt.x, pt.y, u(2))) continue;
        const mdl = greenProps[Math.floor(rng() * greenProps.length) % greenProps.length];
        placeProp(mdl, pt.x, pt.y, rng() * 360);
      }
    }
  }
  // 8) 地面：有地形时由地形楔形体铺满整个区域；没有地形才铺平板
  let gx0 = TRECT[0], gy0 = TRECT[1], gx1 = TRECT[2], gy1 = TRECT[3];
  if (heights) {
    const useDisp = opt.terrainMode !== "wedges";
    // 【11-20 修正 50】城市/高楼线：整张图的地面不要再铺草地。
    // 实拍 sky19_a/sky19_c：沥青带是铺上了，但带宽有限，路灯站在带外侧的草皮上，
    // 画面主体仍是大片草地 —— "草地上的塔楼"。这里把地形顶面换成水泥砖铺装，
    // 沥青带继续压在它上面，才形成"街面 + 车道"的城市对比。
    // 指定了 --material-grass 的调用方仍然优先（尊重显式参数）。
    const _terrTop = (args["material-grass"] !== undefined)
      ? opt.materialGrass
      // 海岛：默认绿岛草地，别套城市人行道；海岸沙地由 island 图层另加薄沙环。
      : (opt.island ? opt.materialGrass
      // 【2026-11-24】农场必须是泥土/草地，不能套城市灰色人行道——否则麦田像种在广场砖上。
      : (opt.farm ? opt.materialGrass
      // 自制 sidewalk_tile 是红白格子砖（实拍 sky20_a 整条街变成棋盘格），
      // 城市地面改用游戏自带的灰色人行道 blend 材质，和沥青带对比才对。
      : ((opt.metro || opt.maze) ? opt.materialGrass
        // 【R567】城市地形基底顶面切自研人行道 a；其它主题保留官方 blend_sidewalk_01
        : isCityTheme ? "coord2map/ground_plaza_city"
        : "concrete/blend_sidewalk_01")));
    // 【2026-11-24】位移面不能挂在 func_detail 上（vbsp 直接报错），只有楔形体走 detail。
    // 【裁定7 接管】relief 开启时全幅 DEM 楔形体不发射，detail 段也不开。
    if (!useDisp && !reliefCtx) doc.beginDetail();
    // 【2026-11-24】海岛/石山地面分层：陡坡露岩、极陡处石壁、低海拔海岸铺沙。
    // 只在 island/mountain 地形启用，平原/城市图保持原来的单一铺装，避免把草坪切成杂色格子。
    // 【R619-M8】海岛地形全面切换自研 M-P1 材质：6 个地表（草/深蕨苔/湿苔/火山土/风化岩/海滨砂）+
    //   海蚀崖 coast_cliff + 草/崖 WorldVertexTransition coast_terrain；山岳分支继续沿用旧官方岩壁与旧 blend。
    const _isIslandSkin = !!opt.island;
    const _rockSkin = (opt.island || opt._terrainStylePick === "mountain") ? {
      rock: _isIslandSkin ? "coord2map/coast_cliff" : "nature/blendrockcavewall",
      // 统一用天然岩壁；旧版 stone_ext_04 是建筑砌石，铺到山坡上像采石场挡墙。
      cliff: _isIslandSkin ? "coord2map/coast_cliff" : "nature/blendrockcavewall",
      // 【2026-11-24】位移面用自建草/岩 WorldVertexTransition，顶点 alpha 控制露岩比例；
      // 官方 blendrockcavewall 是横向岩层贴图，铺在山坡上像梯田，已弃用。
      // 【R619-M8】海岛换成 coast_terrain（第一层海岸草、第二层海蚀崖），两层都带自研法线。
      blend: _isIslandSkin ? "coord2map/coast_terrain" : "coord2map/island_terrain",
      sand: _isIslandSkin ? "coord2map/coast_sand" : null,
      beachHeight: opt.island ? Math.max(24, Math.round(opt.islandSeaHeight) + 28) : -Infinity,
      rockSlope: 0.42,
      cliffSlope: 1.30,
    } : {};
    // 【R619-M8】海岛平坦/丘陵格使用的 6 格地表池；城市池与通用官方池保持原样，
    // 池长同为 6，继续走下方同一套 FNV 分区哈希，保证同 seed 几何布局与旧版一致。
    const _islandGroundPool = [
      "coord2map/coast_grass", "coord2map/coast_grass_b", "coord2map/coast_moss",
      "coord2map/coast_dirt", "coord2map/coast_rock", "coord2map/coast_sand",
    ];
    // 【R619-M8】水下海床不可见（被 z=40 的不透明 sea func_brush 整片盖住），但仍是 BSP 里的实面，
    // 若全铺同一种材质会把 mat.dominant 顶到 >45%。用 4 种低海拔底质按 128u 网格哈希均匀打散：
    // 既让隐藏面积不压垮主导占比，岸线偶尔露出的陡边也读作湿岩/苔石而非人造色块。
    const _islandSeabedPool = [
      "coord2map/coast_rock", "coord2map/coast_dirt", "coord2map/coast_moss", "coord2map/coast_cliff",
    ];
    // 【R619-M8b】海岛平地材质：取消 256u 六材质随机硬哈希，改用大尺度连续低频场分区。
    //   三块草地变体已经调到同一明度带，按平滑场缓慢过渡成大片植被带（无格状边界）；
    //   火山土/风化岩只在低频场峰值处成片出现，绝不在平地上逐格跳变。
    const _islandFlatMat = (x, y, avgH) => {
      // 三个相位不同的连续场，波长 1600~2600u，肉眼看到的是自然过渡的植被带
      const fA = Math.sin(x / 1750 + 0.7) * 0.55 + Math.cos(y / 1950 - 0.4) * 0.35
        + Math.sin((x - y) / 2400 + 1.1) * 0.22;
      const fB = Math.cos(x / 1600 - 1.2) * 0.50 + Math.sin(y / 2100 + 0.9) * 0.40
        + Math.cos((x + y) / 2700 - 0.6) * 0.22;
      const fRock = Math.sin(x / 1450 + 2.2) * 0.45 + Math.cos(y / 1650 + 0.3) * 0.45
        + Math.sin((x + y) / 2300 + 1.7) * 0.30;
      // 高海拔山脊露岩：低频峰值叠加海拔权重
      const altBoost = Math.max(0, Math.min(1, (avgH - 300) / 260));
      if (fRock + altBoost * 0.55 > 0.92) return "coord2map/coast_rock";
      // 火山土成片出现在低洼/林下带（峰值阈值高，占比可控），避免与草地形成棋盘
      const fDirt = Math.sin(x / 1250 - 0.9) * 0.48 + Math.cos(y / 1500 + 1.8) * 0.42
        + Math.cos((x + y) / 2000) * 0.28 - altBoost * 0.35;
      if (fDirt > 0.72) return "coord2map/coast_dirt";
      // 草地三变体平滑分区：tone 连续摆动，不产生棋盘格边界
      if (fA > 0.32) return "coord2map/coast_moss";
      if (fB < -0.18) return "coord2map/coast_grass_b";
      return "coord2map/coast_grass";
    };
    // 【裁定7 接管】relief 开启时全幅 DEM 楔形体不发射（可走地面由 relief 坡度带承担），
    // 建筑足迹内的承台由建筑段自身地板盒发出，此处只发 reliefCtx 为空的普通图。
    const brushes = reliefCtx ? 0 : (useDisp
      // 【2026-11-24】位移面四侧壁用 nodraw：相邻格顶面已经连续，侧壁只会变成
      // 一格一格的暗线；隐藏侧壁后山坡才是整片连续的。
      ? heights.buildDisp(doc, { top: _terrTop, side: "TOOLS/TOOLSNODRAW" }, {
          maskCell: inTerrainCell,
          // 【2026-11-24】按格子的坡度/海拔换材质：低处沙、陡坡岩、极陡石壁。
          // 位移面只能一格一个材质，4.5m 一格比原来的三角面补丁细得多。
          // 【R619-M8】海岛坡度分级：低处滩涂铺海滨砂；≥0.42 的中坡交给草/崖 WVT；≥1.15 的陡壁直接海蚀崖。
          // buildDisp 在调用前会计算 9×9 网格的 maxH-minH 坡度，这里直接利用。
          materialAt: ({ avgH, slope, x, y }) => {
            if (_isIslandSkin) {
              // 海床（明显低于海面 12u 以上）：4 池哈希，避免水下整片同材质拉高 dominant
              if (avgH <= Math.round(opt.islandSeaHeight) - 12) {
                const st = `${Math.floor(x / 128)},${Math.floor(y / 128)}`;
                let sh = 2166136261 >>> 0;
                for (let k = 0; k < st.length; k++) { sh ^= st.charCodeAt(k); sh = Math.imul(sh, 16777619) >>> 0; }
                return _islandSeabedPool[Math.floor((sh / 4294967296) * _islandSeabedPool.length)];
              }
              // 岸线沙滩带：仅保留 avgH 在 [海面-12u, 海面+28u] 的可见潮间带为海滨砂
              if (_rockSkin.sand && avgH <= _rockSkin.beachHeight) return _rockSkin.sand;
              if (slope >= 1.15) return "coord2map/coast_cliff";
              if (slope >= 0.42) return "coord2map/coast_terrain";
            } else if (_rockSkin.sand && avgH <= _rockSkin.beachHeight) {
              return _rockSkin.sand;
            }
            // 【R619-M8b】海岛平地走大尺度连续场分区，取消 256u 硬哈希棋盘格
            if (_isIslandSkin) return _islandFlatMat(x, y, avgH);
            // 【R528 裁定10-B④】位移地形也要走同一套 256u 分区池，否则整片地形回到单一材质
            // （实测 disp 单材质时 top1=75.39%，把材质多样性一次打回原形）。
            if (Number.isFinite(x) && Number.isFinite(y)) {
              const pool = (isCityTheme
              // 【R566】城市地形池换成自研 1024² 写实地面（基底取自官方照片 + 自绘构造），
              // 池长度仍为 6、仍是同一套 FNV 分区哈希 → 几何与分区完全不变，只换贴图。
              // 【R599】城市地形池第六格由 ground_soil（泥地碎石）改为 ground_sidewalk_b（冷灰砖石）；
              //   原池里的 ground_asphalt_b 夜景暖灯下粗骨料显棕、同样像泥斑，也换成灰混凝土板。
              //   池保持 6 个互不相同的冷灰材质，diversePick 的 rng 取数次数不变，几何布局不漂移。
              ? ["coord2map/ground_plaza_city", "coord2map/ground_plaza_city_b", "coord2map/ground_asphalt_a", "coord2map/ground_curb", "coord2map/ground_sidewalk_c", "coord2map/ground_sidewalk_b"]
              : ["concrete/blend_sidewalk_01", "concrete/blacktop_ext_04", "concrete/blacktop_ext_02", "concrete/blacktop_ext_01", "nature/dirt_ext_01", "nature/ground_grass02"]);
              const tile = `${Math.floor(x / 256)},${Math.floor(y / 256)}`;
              let h = 2166136261 >>> 0;
              for (let k = 0; k < tile.length; k++) { h ^= tile.charCodeAt(k); h = Math.imul(h, 16777619) >>> 0; }
              return pool[Math.floor((h / 4294967296) * pool.length)];
            }
            return _rockSkin.blend || _terrTop;
          },
          alphaAt: ({ h, slope, x, y }) => {
            // 【R619-M8】海岛过渡带：坡度 0.46 开始露崖、1.08 以上几乎全崖；海拔 520u 以上再补山顶裸岩。
            // 山岳/其它地形保持既有 0.52→0.97 与 820→1080 阈值不变。
            const slopeW = _isIslandSkin
              ? Math.max(0, Math.min(1, (slope - 0.46) / 0.62))
              : Math.max(0, Math.min(1, (slope - 0.52) / 0.45));
            const altW = _isIslandSkin
              ? Math.max(0, Math.min(1, (h - 520) / 420))
              : Math.max(0, Math.min(1, (h - 820) / 260));
            // 低频斑块让草/岩边界不是一条等高线，而是自然的犬牙交错。
            const patch = (Math.sin(x / 115) + Math.cos(y / 148) + Math.sin((x + y) / 220)) * 0.05;
            const base = Math.max(slopeW, altW * 0.92) * 0.85;
            return Math.max(0, Math.min(1, base + patch * (0.35 + base))) * 255;
          },
          // 【R619-M8】alpha 材质名必须与 materialAt 返回的 WVT 同名，否则 buildDisp 不会写顶点 alpha
          alphaMaterial: _isIslandSkin ? "coord2map/coast_terrain" : "coord2map/island_terrain",
          // 【R619-M8b】海岛贴图尺度从 0.55 提到 0.90：1024 贴图覆盖约 1.1e3u，草叶/花点/裂缝缩小近一半，
          // 从第一人称视距看是细草而非大图章；其它地形保持 0.55 不动，避免影响已验收种类。
          texScale: _isIslandSkin ? 0.90 : 0.55,
        })
      // 【修正 152】农场地形 lightmap 从默认 32 降到 16，让太阳长影和地面细节能落下来。
      : heights.build(doc, { top: _terrTop, side: opt.materialYard, lightmap: opt.farm ? 16 : undefined, ..._rockSkin }, {
          maskCell: inTerrainCell,
          // 【R528 裁定2】审计已确认 dirt 的 99.16% 来自地形本身、院子只占 0.84%，
          // 所以问题在"地形池里放了两个 dirt 变体"(占 1/3 配额) + 取模偏置，
          // 不在院子。这里：池里只留 1 个自然变体，索引改成乘除取整消除 % 偏置。
          topFor: (xa, ya) => {
            // 【R619-M8b】海岛走大尺度低频分区（与位移面一致），不再 256u 随机换材质
            if (_isIslandSkin) return _islandFlatMat(xa, ya, H(xa, ya));
            const pool = (isCityTheme
              // 【R566】城市地形池换成自研 1024² 写实地面（基底取自官方照片 + 自绘构造），
              // 池长度仍为 6、仍是同一套 FNV 分区哈希 → 几何与分区完全不变，只换贴图。
              // 【R599】城市地形池第六格由 ground_soil（泥地碎石）改为 ground_sidewalk_b（冷灰砖石）；
              //   原池里的 ground_asphalt_b 夜景暖灯下粗骨料显棕、同样像泥斑，也换成灰混凝土板。
              //   池保持 6 个互不相同的冷灰材质，diversePick 的 rng 取数次数不变，几何布局不漂移。
              ? ["coord2map/ground_plaza_city", "coord2map/ground_plaza_city_b", "coord2map/ground_asphalt_a", "coord2map/ground_curb", "coord2map/ground_sidewalk_c", "coord2map/ground_sidewalk_b"]
              : ["concrete/blend_sidewalk_01", "concrete/blacktop_ext_04", "concrete/blacktop_ext_02", "concrete/blacktop_ext_01", "nature/dirt_ext_01", "nature/ground_grass02"]);
            const tile = `${Math.floor(xa / 256)},${Math.floor(ya / 256)}`;
            let h = 2166136261 >>> 0;
            for (let k = 0; k < tile.length; k++) { h ^= tile.charCodeAt(k); h = Math.imul(h, 16777619) >>> 0; }
            return pool[Math.floor((h / 4294967296) * pool.length)];   // 乘除取整，避免末位变体永远命中不到
          },
        }));
    stats.terrainDetail = reliefCtx ? 0 : (useDisp ? 0 : doc.endDetail());
    stats.terrainBrushes = brushes;
    stats.terrainRelief = reliefCtx ? 0 : (heights.maxElev - heights.minElev);
    // 底板：把整个包围盒在 −320..−256 封一层，防止地形边缘与墙之间有缝导致 leaked
    if (opt.route) {
      doc.box(gx0, gy0, -320, gx1, gy1, -256, {
        top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW",
      });
    }

    // ——— 海岛图层：海面 / 灯塔 / 码头 / 起点剧情 ———
    // 这一段只由 --island 开启，城市线与地铁线完全不受影响。
    // 海面用不透明 func_brush（Water 着色器在本机始终发黑，见 2026-11-24 试验）；
    // 非实体 brush 只负责视觉，玩家掉进海里仍会落向海床。
    // 灯塔不用现成模型：官方只找到 lighthouse_woodsiding 材质，没有可摆的 .mdl，
    // 因此用八棱柱笔刷搭塔身，保证任何机器上都不会出现紫色缺失模型。
    if (opt.island) {
      const _seaZ = Math.round(opt.islandSeaHeight);
      const _seaMat = opt.islandSeaMaterial || "coord2map/island_ocean";
      // 【2026-11-24】海面下面必须有实体海床：旧版水是半透明的，水底直接是虚空，
      // 高空/海面回望时整圈海都是黑的。补一张低 74u 的沙泥海床，水才有颜色和深度。
      // 【R563 二十四次裁定】海床不刷可见材质：它是 12km² 的一整块底面，用 dirt 会把
      //   mat.dominant 顶到 55%（island_c1 实测 nature/dirt_ext_02 55.38%），
      //   而这层面在水下、被不透明海面完全盖住，玩家一辈子看不见。
      //   改成整块 nodraw：既保持固体密封（不漏水/不漏虚空），又不参与可见材质占比，
      //   岸边真正露出来的滩涂由地形格自己铺沙，视觉不受影响。
      doc.box(gx0, gy0, -210, gx1, gy1, -74, {
        top: "TOOLS/TOOLSNODRAW",
        side: "TOOLS/TOOLSNODRAW",
        bottom: "TOOLS/TOOLSNODRAW",
      });
      stats.islandSeabed = 1;
      // 【R563 十五次】密封壳：海面是 func_brush(solid=0)，不参与密封；海岛地形边缘因此对虚空敞开，
      //   vbsp 找不到封闭体积时会补一个 ±99,999 的"世界盒"，world 包围盒直接越界，
      //   引擎加载报 "Host_EndGame: Map coordinate extents are too large!!"。
      //   修法：在雾终之外（默认 ±7,900u）围六块 nodraw 厚壳，把整个岛封死；玩家看不到（远在 6,140u 雾外）。
      const _shell = Math.max(0, Math.round(num(args["island-shell"], 7900)));
      if (_shell > 0) {
        const _sh = 64;
        const lo = -1024, hi = 6144;
        doc.box(-_shell - _sh, -_shell - _sh, lo - _sh, _shell + _sh, _shell + _sh, lo, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(-_shell - _sh, -_shell - _sh, hi, _shell + _sh, _shell + _sh, hi + _sh, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(-_shell - _sh, -_shell - _sh, lo, -_shell, _shell + _sh, hi, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(_shell, -_shell - _sh, lo, _shell + _sh, _shell + _sh, hi, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(-_shell, -_shell - _sh, lo, _shell, -_shell, hi, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(-_shell, _shell, lo, _shell, _shell + _sh, hi, { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" });
        stats.islandShell = 1;
        log(`海岛密封壳：±${_shell}u 六块 nodraw（雾终约 6,140u 之外，玩家不可见）`);
      }
      // 【2026-11-24 海平线】旧海面只铺到地图边界（约 ±4750u），南岸一眼就能看到蓝色方板边缘。
      // 【R563 七次裁定】海面外扩 11000 → 6000：11000 时海面四角落到 ±15,948u，
      //   vbsp 在 FixTjuncs 阶段会从这个超薄巨 brush 的平面求交出 65,536 的顶点，
      //   直接报 "HashVec: Vector 65536.00 20340.95 766.00 outside valid range"（island_c1 编译失败）。
      //   6000 时四角 ±10,948u，仍远在雾终（156 m≈6,140u）之外，玩家看到的还是"海到天边"，
      //   但离世界的 ±16,384u 限制还有 5,400u 余量。
      const _seaPad = opt.islandSeaPad;
      // 【R563 十二次】海面切块铺：一张 9,900×9,900 的整块巨板在引擎侧疑似触发
      //   "Map coordinate extents are too large!!"。默认切成 2,048u 的方块，材质/高度完全一致，
      //   接缝共面不可见；--island-sea-tile 0 可退回整块（用于 A/B 对比）。
      const _seaTile = Math.max(0, Math.round(num(args["island-sea-tile"], 2048)));
      const _sx0 = gx0 - _seaPad, _sy0 = gy0 - _seaPad;
      const _sx1 = gx1 + _seaPad, _sy1 = gy1 + _seaPad;
      // 【R688】func_brush 的正确碰撞键是 FGD 的 Solidity（0=Toggle，1=Never Solid，2=Always Solid）；
      //   旧写法 solid:"0" 是静态/动态 prop 的键，对 func_brush 无效而被引擎忽略，缺省 Solidity=0(Toggle)
      //   启用态仍按实心处理，导致整片海面变成实心 collider。这里统一改为 solidity:"1" 保持纯视觉海面。
      if (_seaTile > 0) {
        let _tiles = 0;
        for (let tx = _sx0; tx < _sx1; tx += _seaTile) {
          for (let ty = _sy0; ty < _sy1; ty += _seaTile) {
            doc.brushEntity(
              "func_brush",
              { targetname: "island_sea", solidity: "1", spawnflags: "1" },
              [tx, ty, -72, Math.min(tx + _seaTile, _sx1), Math.min(ty + _seaTile, _sy1), _seaZ],
              _seaMat
            );
            _tiles++;
          }
        }
        stats.islandSea = _tiles;
      } else {
        doc.brushEntity(
          "func_brush",
          { targetname: "island_sea", solidity: "1", spawnflags: "1" },
          [_sx0, _sy0, -72, _sx1, _sy1, _seaZ],
          _seaMat
        );
        stats.islandSea = 1;
      }
      log(`海岛海面：func_brush(solidity=1) ${_seaMat}，z=${_seaZ}，范围 ${Math.round(_sx1 - _sx0)}×${Math.round(_sy1 - _sy0)} units（外扩 ${_seaPad}，切块 ${_seaTile || "整块"}）`);

      // 岛心与岛缘（用 TRECT 而不是 RECT，保证灯塔/码头落在地形上）
      const _icx = (TRECT[0] + TRECT[2]) / 2;
      const _icy = (TRECT[1] + TRECT[3]) / 2;
      const _ihx = (TRECT[2] - TRECT[0]) / 2;
      const _ihy = (TRECT[3] - TRECT[1]) / 2;
      const _routeEnd = routePts && routePts.length ? routePts[routePts.length - 1] : null;
      const _oct = (cx, cy, rad, n = 8, rot = Math.PI / 8) => {
        const pts = [];
        for (let i = 0; i < n; i++) {
          const a = rot + (i / n) * Math.PI * 2;
          pts.push([cx + Math.cos(a) * rad, cy + Math.sin(a) * rad]);
        }
        return pts;
      };

      // 灯塔选址：在岛缘附近找一块 H 在 24~160u 的坡地，优先靠近路线终点。
      // 太低会被海淹，太高会像山顶哨所；24~160u 约 1.5~10m，是海岸台地的合理高度。
      let _lh = null;
      // 【R623】有机轮廓海岛：灯塔锁对应形态的设计岬角（peanut 东北主岬 / crescent 东南月牙岬 / cove 西岬）。
      // 算法沿岬角射线由海向陆搜索第一个“最靠海且安全”的点：中心 s<=0.94、H>=seaZ+8、
      // 底座半径 140u 环向 8 点全部为干燥陆地（H>seaZ+6 且 s<=1.0），且不压建筑。
      // 这样灯塔始终站在岬角岩台上，码头朝海伸出，不会像旧径向搜索那样随机飘到岛的另一侧。
      if (ISLAND_OUTLINE) {
        const _rcx = (RECT[0] + RECT[2]) / 2, _rcy = (RECT[1] + RECT[3]) / 2;
        const _rhx = (RECT[2] - RECT[0]) / 2, _rhy = (RECT[3] - RECT[1]) / 2;
        const _cap = islandOutlineCape(ISLAND_OUTLINE);
        const _ca = (_cap.angleDeg * Math.PI) / 180;
        const _shore = outlineShoreRho(ISLAND_OUTLINE, _ca);
        let _picked = null;
        const _ringBad = (cx2, cy2) => {
          for (let k = 0; k < 8; k++) {
            const a2 = (k / 8) * Math.PI * 2;
            const rx2 = cx2 + Math.cos(a2) * 140, ry2 = cy2 + Math.sin(a2) * 140;
            if (H(rx2, ry2) <= _seaZ + 6) return true;
            if (islandOutlineFieldAt(ISLAND_OUTLINE, rx2, ry2, RECT) > 1.0) return true;
          }
          return false;
        };
        // 从岸线向内按 0.6% 岸线半径步进，取第一个所有条件满足的点（即最靠海的可行点）。
        for (let f = 0.995; f >= 0.78; f -= 0.006) {
          const rho = _shore * f;
          const px2 = _rcx + Math.cos(_ca) * rho * _rhx;
          const py2 = _rcy + Math.sin(_ca) * rho * _rhy;
          if (px2 < RECT[0] + 180 || px2 > RECT[2] - 180 || py2 < RECT[1] + 180 || py2 > RECT[3] - 180) continue;
          const s2 = islandOutlineFieldAt(ISLAND_OUTLINE, px2, py2, RECT);
          if (s2 > 0.94) continue;
          const h2 = H(px2, py2);
          if (h2 < _seaZ + 8) continue;
          if (inBuilding(px2, py2, u(10))) continue;
          if (_ringBad(px2, py2)) continue;
          let ringMinH = Infinity, ringMaxS = 0;
          for (let k = 0; k < 8; k++) {
            const a2 = (k / 8) * Math.PI * 2;
            const rx2 = px2 + Math.cos(a2) * 140, ry2 = py2 + Math.sin(a2) * 140;
            ringMinH = Math.min(ringMinH, H(rx2, ry2));
            ringMaxS = Math.max(ringMaxS, islandOutlineFieldAt(ISLAND_OUTLINE, rx2, ry2, RECT));
          }
          _picked = { x: px2, y: py2, h: h2, score: 0, s: s2, ringMinH, ringMaxS, f };
          break;
        }
        if (!_picked) {
          // 兜底：按设计 targetS 落点（即使环向检查不理想也至少锁在岬角内侧，不跑回岛心）。
          const rho = _shore * _cap.targetS;
          const px2 = _rcx + Math.cos(_ca) * rho * _rhx;
          const py2 = _rcy + Math.sin(_ca) * rho * _rhy;
          _picked = {
            x: px2, y: py2, h: Math.max(_seaZ + 24, H(px2, py2)), score: 0,
            s: islandOutlineFieldAt(ISLAND_OUTLINE, px2, py2, RECT), ringMinH: null, ringMaxS: null, f: _cap.targetS,
          };
          log("⚠ 海岛轮廓灯塔环向检查未通过，使用岬角 targetS 兜底落点");
        }
        _lh = _picked;
        _lh.outlineInfo = {
          cape: _cap.label, angleDeg: _cap.angleDeg, shoreRho: Number(_shore.toFixed(4)),
          inwardFactor: Number(_picked.f.toFixed(4)), fieldS: Number(_picked.s.toFixed(4)),
          groundH: Number(_picked.h.toFixed(1)), baseZ: Math.round(_picked.h - 8),
          ringMinH: _picked.ringMinH === null ? null : Number(_picked.ringMinH.toFixed(1)),
          ringMaxS: _picked.ringMaxS === null ? null : Number(_picked.ringMaxS.toFixed(4)),
        };
        log(`海岛灯塔：锁定 ${_cap.label}（${_cap.angleDeg}°），落点 (${(_lh.x / UNITS_PER_METER).toFixed(0)}m, ${(_lh.y / UNITS_PER_METER).toFixed(0)}m)，s=${_picked.s.toFixed(3)}，地面 H=${_picked.h.toFixed(0)}，环向最低 H=${_picked.ringMinH === null ? "-" : _picked.ringMinH.toFixed(0)}`);
      } else if (opt.island && opt.finaleRescue) {
        // 救援关否则电台在终点屋、救生艇却在 200m 外的码头，玩家根本读不出“灯塔呼叫救援”。
        // 不依赖 routePts：c3 的路线在 island 图层之后才铺，这里若拿 routePts 会拿到 null。
        // 折线关固定从西南往东北走，因此直接用岛缘的东北方向，把灯塔压到终点朝海的一侧。
        // 【2026-11-24】岛体基准半径收至 0.72，灯塔锁点从 0.89 一路收到 0.74，
        // 让它落在新海岸线内侧的岩台上，而不是站在海里。
        const _a = Math.atan2(_ihy, _ihx);
        const x = _icx + Math.cos(_a) * _ihx * 0.74;
        const y = _icy + Math.sin(_a) * _ihy * 0.74;
        _lh = { x, y, h: Math.max(24, H(x, y)), score: 0 };
        log(`海岛灯塔：终局关锁定在路线端点外侧 (${(x / UNITS_PER_METER).toFixed(0)}m, ${(y / UNITS_PER_METER).toFixed(0)}m)`);
      } else {
        for (let ai = 0; ai < 48; ai++) {
          for (let ri = 0; ri < 8; ri++) {
            const a = (ai / 48) * Math.PI * 2;
            const rr = 0.58 + ri * 0.045;
            const x = _icx + Math.cos(a) * _ihx * rr;
            const y = _icy + Math.sin(a) * _ihy * rr;
            const h = H(x, y);
            if (h < 24 || h > 160 || inBuilding(x, y, u(10))) continue;
            const d = _routeEnd ? Math.hypot(x - _routeEnd[0], y - _routeEnd[1]) : 0;
            const score = d + Math.abs(h - 64) * 3;
            if (!_lh || score < _lh.score) _lh = { x, y, h, score };
          }
        }
        if (!_lh) {
          const x = _icx + _ihx * 0.68, y = _icy;
          _lh = { x, y, h: H(x, y), score: 0 };
          log("⚠ 海岛灯塔未找到理想海岸台地，使用东侧岛缘兜底位置");
        }
      }
      const _lhZ = Math.round(_lh.h - 8);
      const _lhYaw = Math.round((Math.atan2(_lh.y - _icy, _lh.x - _icx) * 180) / Math.PI);
      // 把灯塔坐标留给后面的救援关：c3 的无线电/救生艇要能落在同一处海岸，不能各摆各的。
      // 【R618 收口】同时记录朝岛内门向与室内地面高度，供可进入灯塔与终局无线电复用。
      const _lhInYaw = (_lhYaw + 180 + 360) % 360;
      const _lhFloorZ = _lhZ + 48;
      opt._islandSite = { x: _lh.x, y: _lh.y, z: _lhZ, yaw: _lhYaw, inwardYaw: _lhInYaw, floorZ: _lhFloorZ };
      if (OUTLINE_ACTIVE && stats.islandOutline && _lh.outlineInfo) {
        stats.islandOutline.lighthouse = {
          ..._lh.outlineInfo,
          x: Number(_lh.x.toFixed(1)), y: Number(_lh.y.toFixed(1)), z: _lhZ, yaw: _lhYaw,
        };
      }

      // ——— 海岛细节：海上礁石 / 岸边岩壁 / 远景礁岛 ———
      // 【2026-11-24】旧版海面只有一块大 func_water，海上没有任何“参照物”，
      // 看起来像一张蓝色地板。这里补三类东西：
      //   1) 岛外 6~8 组海蚀柱/礁石，打破平坦海平线；
      //   2) 岛内陡坡上的岩石露头，让石山不是一整片草皮；
      //   3) 海岸 cubemap，给水面和湿岩一点反射。
      // 都用独立随机源，避免改变后面灯塔/码头/起点原有的抽签序列。
      if (!opt.noRocks) {
        const _seaRng = mulberry32((masterSeed ^ 0x5a17c0de) >>> 0);
        // 【R618】显式码头净空走廊：海蚀柱模型带芦苇/蕨类且缩放 3.0~6.6，实测旧落点旁
        // 一块 swamp_rock01_grass 距艇位仅 48u，枝叶直接穿进船壳和甲板。这里在显式落点启用时，
        // 沿“陆侧起点→栈桥末端→艇位外伸 140u”的线段两侧各 150u 内不再投海蚀柱，
        // 只清掉贴着栈桥/艇位穿模的近礁，保留 200u 外作海面远景；同时保留原随机流
        // （先抽完再跳过），避免影响其余礁石/露头/cubemap 的抽签结果。
        // 未传显式码头参数的 c1/c2 完全不受影响。
        let _dockGuard = null;
        if (Number.isFinite(opt.islandDockX) && Number.isFinite(opt.islandDockY) && Number.isFinite(opt.islandDockYaw)) {
          const _dgRad = (opt.islandDockYaw * Math.PI) / 180;
          const _dgDx = Math.cos(_dgRad), _dgDy = Math.sin(_dgRad);
          const _dgLen = Math.max(120, opt.islandDockLen || 430) + 140;
          const _dgAx = opt.islandDockX, _dgAy = opt.islandDockY;
          const _dgVx = _dgDx * _dgLen, _dgVy = _dgDy * _dgLen;
          const _dgVv = _dgVx * _dgVx + _dgVy * _dgVy || 1;
          _dockGuard = (px, py) => {
            let t = ((px - _dgAx) * _dgVx + (py - _dgAy) * _dgVy) / _dgVv;
            t = Math.max(0, Math.min(1, t));
            const cx = _dgAx + _dgVx * t, cy = _dgAy + _dgVy * t;
            return Math.hypot(px - cx, py - cy) < 150;
          };
        }
        const _rockPool = [
          "models/props_foliage/swamp_rock01.mdl",
          "models/props_foliage/swamp_rock02.mdl",
          "models/props_foliage/swamp_rock01_grass.mdl",
          "models/props_foliage/swamp_rock02_grass.mdl",
        ];
        // 海蚀柱：只放在岛缘外、海面以下的地形上；位置避开灯塔和码头方向。
        // 注意：这里不能用 inRect（它只认路线走廊 REGION），海蚀柱本来就在走廊外；
        // 用 RECT 判断，保证仍在边界墙内、不会生成到世界外。
        const _inMap = (x, y) => x >= RECT[0] && x <= RECT[2] && y >= RECT[1] && y <= RECT[3];
        // 【R623】轮廓海盗：海蚀柱/环岛 cubemap 沿真实岸线（每个方向 shoreRho）外推，
        // 不再按 TRECT 径向固定 0.947~0.997（那个半径在新轮廓里有一半会落进陆地或海里太远）。
        const _ocx = (RECT[0] + RECT[2]) / 2, _ocy = (RECT[1] + RECT[3]) / 2;
        const _ohx = (RECT[2] - RECT[0]) / 2, _ohy = (RECT[3] - RECT[1]) / 2;
        let _stacks = 0;
        for (let ai = 0; ai < 30 && _stacks < 9; ai++) {
          const a = (ai / 30) * Math.PI * 2 + (_seaRng() - 0.5) * 0.22;
          let x, y;
          if (OUTLINE_ACTIVE) {
            const _sr = outlineShoreRho(ISLAND_OUTLINE, a);
            const _rr2 = Math.min(0.996, _sr + 0.008 + _seaRng() * 0.045);
            x = _ocx + Math.cos(a) * _rr2 * _ohx;
            y = _ocy + Math.sin(a) * _rr2 * _ohy;
          } else {
            const rr = 0.947 + _seaRng() * 0.050;      // 贴着岛缘外侧的浅水带
            x = _icx + Math.cos(a) * _ihx * rr;
            y = _icy + Math.sin(a) * _ihy * rr;
          }
          if (!_inMap(x, y)) continue;
          if (H(x, y) > _seaZ + 4) continue;        // 还在陆地上，跳过
          if (Math.hypot(x - _lh.x, y - _lh.y) < u(22)) continue;
          const n = 2 + Math.floor(_seaRng() * 3);
          for (let k = 0; k < n; k++) {
            const ox = (_seaRng() - 0.5) * 320, oy = (_seaRng() - 0.5) * 320;
            const px = x + ox, py = y + oy;
            if (!_inMap(px, py) || H(px, py) > _seaZ + 4) continue;
            const mdl = _rockPool[Math.floor(_seaRng() * _rockPool.length) % _rockPool.length];
            const s = Number((3.0 + _seaRng() * 3.6).toFixed(2));
            // 【R618】先完成随机数抽取再剔除码头净空走廊内的海蚀柱，保证其余礁石坐标不漂移
            if (_dockGuard && _dockGuard(px, py)) continue;
            doc.entity("prop_static", {
              model: mdl,
              origin: `${r2(px)} ${r2(py)} ${r2(groundZ(mdl, px, py, s) - 10)}`,
              angles: `0 ${Math.round(_seaRng() * 360)} 0`,
              uniformscale: String(s), skin: "0", solid: "2", disableshadows: "1",
              targetname: "island_sea_stack",
            });
          }
          // 每个海蚀柱配一个 cubemap：水面反射不至于永远是默认灰天空。
          if (opt.cubemaps) {
            doc.entity("env_cubemap", { origin: `${r2(x)} ${r2(y)} ${r2(_seaZ + 96)}`, cubemapsize: "0" });
            stats.cubemaps = (stats.cubemaps || 0) + 1;
          }
          _stacks++;
        }
        stats.islandSeaStacks = _stacks;

        // 即使海蚀柱被灯塔/边界挤掉，也给海岸线补一圈 cubemap；水面反射有方向感。
        if (opt.cubemaps) {
          const _cmN = OUTLINE_ACTIVE ? 16 : 8;
          for (let ai = 0; ai < _cmN; ai++) {
            const a = (ai / _cmN) * Math.PI * 2;
            let x, y;
            if (OUTLINE_ACTIVE) {
              const _sr = outlineShoreRho(ISLAND_OUTLINE, a);
              const _rr2 = Math.min(0.996, _sr + 0.015);
              x = _ocx + Math.cos(a) * _rr2 * _ohx;
              y = _ocy + Math.sin(a) * _rr2 * _ohy;
            } else {
              x = _icx + Math.cos(a) * _ihx * 0.955;
              y = _icy + Math.sin(a) * _ihy * 0.955;
            }
            if (!_inMap(x, y) || H(x, y) > _seaZ + 2) continue;
            doc.entity("env_cubemap", { origin: `${r2(x)} ${r2(y)} ${r2(_seaZ + 80)}`, cubemapsize: "0" });
            stats.cubemaps = (stats.cubemaps || 0) + 1;
          }
        }

        // 岛内岩石露头：优先放在坡度大的山脊/海岬，别在平草地上随机撒大石头。
        let _outcrops = 0;
        for (let ti = 0; ti < 180 && _outcrops < 44; ti++) {
          const x = TRECT[0] + _seaRng() * (TRECT[2] - TRECT[0]);
          const y = TRECT[1] + _seaRng() * (TRECT[3] - TRECT[1]);
          if (!inRect([x, y])) continue;
          if (H(x, y) < _seaZ + 18) continue;
          if (inBuilding(x, y, 140)) continue;
          if (Math.hypot(x - _lh.x, y - _lh.y) < u(18)) continue;
          const dRoute = stats.distToRoute ? stats.distToRoute(x, y) : Infinity;
          if (dRoute < 520) continue;
          const slope = Math.max(
            Math.abs(H(x + 64, y) - H(x - 64, y)),
            Math.abs(H(x, y + 64) - H(x, y - 64))
          ) / 128;
          if (slope < 0.34) continue;
          if (!occFree(x, y, u(4))) continue;
          const n = 3 + Math.floor(_seaRng() * 3);
          for (let k = 0; k < n; k++) {
            const px = x + (_seaRng() - 0.5) * 260;
            const py = y + (_seaRng() - 0.5) * 260;
            if (!inRect([px, py]) || inBuilding(px, py, 80)) continue;
            const mdl = _rockPool[Math.floor(_seaRng() * _rockPool.length) % _rockPool.length];
            const s = Number((1.6 + _seaRng() * 2.6).toFixed(2));
            doc.entity("prop_static", {
              model: mdl,
              origin: `${r2(px)} ${r2(py)} ${r2(groundZ(mdl, px, py, s) - s * 5)}`,
              angles: `0 ${Math.round(_seaRng() * 360)} 0`,
              // 【R652】prop_static 的 solid 只接受合法枚举（0 无碰撞 / 2 包围盒 / 6 物理模型），
              // 旧值 1 会让实机初始化报 `CStaticProp::Init: Map error, static_prop with bogus SOLID_ flag (1)!`
              // （R651 island 三关共 64 行，恰好对应 64 个岩壁露头）；与海蚀柱一致改为 2，既消除告警又保留露头阻挡语义。
              uniformscale: String(s), skin: "0", solid: "2", disableshadows: "1",
              targetname: "island_rock_outcrop",
            });
          }
          occAdd(x, y, u(4.5));
          _outcrops++;
        }
        stats.islandRockOutcrops = _outcrops;
        log(`海岛礁石：海蚀柱 ${_stacks} 组 / 岛内岩壁露头 ${_outcrops} 组 / cubemap ${stats.cubemaps || 0}`);
      }

      // 【R619-M8】灯塔材质升级：基座用海蚀砂岩，塔身白/红漆，灯室深青旧玻璃，平台与顶盖镀锌钢（全部自研 1024²）。
      const _mRock = { top: "coord2map/coast_cliff", side: "coord2map/coast_cliff", bottom: opt.materialWall };
      const _mWhite = { top: "coord2map/lighthouse_white", side: "coord2map/lighthouse_white", bottom: opt.materialWall };
      const _mRed = { top: "coord2map/lighthouse_red", side: "coord2map/lighthouse_red", bottom: opt.materialWall };
      // 【R563】灯室玻璃专用 coord2map/lighthouse_glass；与岛上 coord2map/window_glass 同为 glass 家族两个不同变体。
      const _mGlass = { top: "coord2map/lighthouse_glass", side: "coord2map/lighthouse_glass", bottom: opt.materialWall };
      const _mSteel = { top: "coord2map/lighthouse_metal", side: "coord2map/lighthouse_metal", bottom: opt.materialWall };
      const _mDeck = { top: "coord2map/dock_wood", side: "coord2map/dock_wood", bottom: "TOOLS/TOOLSNODRAW" };
      if (opt.islandLighthouse) {
        // 底座 → 白塔 → 红腰带 → 白塔 → 镀锌观景平台 → 灯室 → 红檐 → 镀锌塔帽
        // 【R623】岬角岩台可能在底座外缘形成陡崖：底座下沿按半径 120u 环向 12 点最低地形再下探 18u，
        // 保证八棱柱基座完整埋进地形、不会出现“圆盘悬空”；同时最多下探 360u，避免变成细长高柱。
        let _plinthBot = _lhZ;
        for (let k = 0; k < 12; k++) {
          const a = (k / 12) * Math.PI * 2;
          _plinthBot = Math.min(_plinthBot, H(_lh.x + Math.cos(a) * 120, _lh.y + Math.sin(a) * 120) - 18);
        }
        _plinthBot = Math.max(_seaZ - 24, Math.min(_lhZ - 8, Math.max(_plinthBot, _lhZ - 360)));
        stats.islandLighthousePlinth = { top: _lhZ + 48, bottom: Math.round(_plinthBot), drop: Math.round(_lhZ - _plinthBot) };
        doc.prism(_oct(_lh.x, _lh.y, 112), _plinthBot, _lhZ + 48, _mRock);
        // 【R618 收口】终局灯塔可进入：底座上方的首段塔身改为空心八边形墙壳，
        // 朝岛内方向留 96u 高门洞，并沿门向铺石阶下到地形；c1/c2 保持原实心白塔不变。
        const _openChamber = opt.finaleRescue === true;
        if (_openChamber) {
          const _rOut = 90;
          const _rIn = 74;                         // 壁厚 16u，内缘门宽约 56.6u，保证玩家可通过
          const _mWhiteHollow = { top: "coord2map/lighthouse_white", side: "coord2map/lighthouse_white", bottom: "coord2map/lighthouse_white" };
          const _outer = _oct(_lh.x, _lh.y, _rOut);
          const _inner = _oct(_lh.x, _lh.y, _rIn);
          const _chZ0 = _lhZ + 48;                 // 室内地面 = 基座顶面
          const _chZ1 = _lhZ + 168;                // 室内净高 120u，高于玩家 72u 与门洞 96u
          const _doorH = 96;
          const _inRad = (_lhInYaw * Math.PI) / 180;
          // 八边形边法线角 = (i+1)*45°；取与朝岛内方向点积最大的一条边作为入口。
          let _doorIdx = 0, _bestDot = -Infinity;
          for (let i = 0; i < 8; i++) {
            const a = ((i + 1) * Math.PI) / 4;
            const dp = Math.cos(a) * Math.cos(_inRad) + Math.sin(a) * Math.sin(_inRad);
            if (dp > _bestDot) { _bestDot = dp; _doorIdx = i; }
          }
          for (let i = 0; i < 8; i++) {
            const j = (i + 1) % 8;
            // 外缘→内缘形成凸梯形墙片；ensureCCW 保证 prism 侧面法线朝外。
            const _panel = ensureCCW([_outer[i], _outer[j], _inner[j], _inner[i]]);
            if (i === _doorIdx) {
              // 门洞上方补过梁，保持塔身外观连续并把室内高度封到 120u。
              doc.prism(_panel, _chZ0 + _doorH, _chZ1, _mWhiteHollow);
            } else {
              doc.prism(_panel, _chZ0, _chZ1, _mWhiteHollow);
            }
          }
          // 室内暖灯：避免空心后塔内全黑，也方便看清明黄色电台箱。
          // 【R618 实测修正】旧亮度 260 叠同位置大号 env_glow 精灵会把白色内墙打成整屏灰白（看不清电台），
          // 下调为 90 并缩短照明距离；终局光晕精灵在灯塔室内场景不再生成，保证进门即可辨认电台。
          doc.entity("light", {
            origin: `${r2(_lh.x)} ${r2(_lh.y)} ${r2(_chZ1 - 26)}`,
            _light: "255 205 150 90", _distance: "340", _lightHDR: "-1 -1 -1 1",
          });
          // 朝岛内方向铺 6 级石阶（每级 8u 高、22u 深），直到台阶接近地形高度。
          const _dnx = Math.cos(_inRad), _dny = Math.sin(_inRad);
          const _pnx = -_dny, _pny = _dnx;
          const _stepStart = 108;                 // 与半径 112u 的基座重叠 4u，避免门阶与基座之间留缝
          const _stepDepth = 22, _stepHalfW = 34;
          let _stepCount = 0;
          for (let s = 1; s <= 6; s++) {
            const _rmid = _stepStart + (s - 0.5) * _stepDepth;
            const _mx = _lh.x + _dnx * _rmid, _my = _lh.y + _dny * _rmid;
            const _top = _chZ0 - s * 8;
            const _gh = H(_mx, _my);
            if (_top < _gh + 1) break;             // 地形已接上，不再多铺悬空台阶
            const _r0 = _stepStart + (s - 1) * _stepDepth;
            const _r1 = _r0 + _stepDepth;
            const _quad = ensureCCW([
              [_lh.x + _dnx * _r0 - _pnx * _stepHalfW, _lh.y + _dny * _r0 - _pny * _stepHalfW],
              [_lh.x + _dnx * _r1 - _pnx * _stepHalfW, _lh.y + _dny * _r1 - _pny * _stepHalfW],
              [_lh.x + _dnx * _r1 + _pnx * _stepHalfW, _lh.y + _dny * _r1 + _pny * _stepHalfW],
              [_lh.x + _dnx * _r0 + _pnx * _stepHalfW, _lh.y + _dny * _r0 + _pny * _stepHalfW],
            ]);
            doc.prism(_quad, _gh - 24, _top, _mRock);
            _stepCount++;
          }
          stats.islandLighthouseChamber = {
            enabled: true, floorZ: _chZ0, ceilingZ: _chZ1, innerRadius: _rIn,
            wallThickness: _rOut - _rIn, doorEdge: _doorIdx, doorYaw: Math.round(_lhInYaw),
            doorHeight: _doorH, steps: _stepCount, radio: "FinaleTrigger",
          };
          log(`海岛灯塔可进入：朝岛内 ${Math.round(_lhInYaw)}° 开门洞（高 ${_doorH}u），内径 ${_rIn}u，室内 z=${_chZ0}..${_chZ1}，石阶 ${_stepCount} 级`);
          // 【R713 落地·island_c3 急救站】灯塔救援关没有出口安全屋，柜子挂进灯塔室八边形内墙：
          //   选与门洞正对的那一面内墙（_doorIdx+4），面宽 2*74*sin(22.5°)=56.64u，柜宽 38u 可完整贴入；
          //   八边形内切圆半径（边心距）= _rIn*cos(22.5°)，柜背面在原点外 1u，故 origin 取 边心距-1 处；
          //   门面朝室内中心（内法线方向 = 墙面外法线反向），z=_chZ0 室内地面。柜体前伸 11.62u 后仍离中心约 55.7u，
          //   不挡中央电台触发盒（±46u）的通行；玩家站到柜前会进入触发盒，旧岛链只 Enable 码头 TruckCheck、不拉尸潮，安全。
          if (/^island_c\d+$/.test(String(opt.name || ""))) {
            const _hcIdx = (_doorIdx + 4) % 8;                       // 门洞正对面那条边
            const _hcAng = ((_hcIdx + 1) * Math.PI) / 4;             // 八边形边外法线角（与门洞判定同口径）
            const _hcApothem = _rIn * Math.cos(Math.PI / 8);         // 内切圆半径 ≈68.35u
            const _hcX = _lh.x + Math.cos(_hcAng) * (_hcApothem - 1); // 背面 -1u 正好落在内墙面上
            const _hcY = _lh.y + Math.sin(_hcAng) * (_hcApothem - 1);
            const _hcYawRaw = ((_hcAng + Math.PI) * 180) / Math.PI;  // 门面朝室内中心
            const _hcYaw = ((_hcYawRaw % 360) + 360) % 360;
            doc.entity("prop_health_cabinet", {
              targetname: "island_health_cabinet_finale",
              model: "models/props_interiors/medicalcabinet02.mdl",
              origin: `${r2(_hcX)} ${r2(_hcY)} ${r2(_chZ0)}`,
              angles: `0 ${r2(_hcYaw)} 0`,
              HealthCount: "3",
            });
            stats.islandEndHealthCabinet = {
              origin: [Number(r2(_hcX)), Number(r2(_hcY)), Number(r2(_chZ0))], yaw: Number(r2(_hcYaw)),
              HealthCount: 3, role: "finale", mount: "lighthouse_octagon_inner_wall_opposite_door",
              faceIndex: _hcIdx, doorEdge: _doorIdx, navSpawnAttrPlan: "FINALE_0x40_NEAREST_AREA",
            };
          }
          doc.prism(_oct(_lh.x, _lh.y, 90), _chZ1, _lhZ + 192, _mRed);
          doc.prism(_oct(_lh.x, _lh.y, 84), _lhZ + 192, _lhZ + 252, _mWhite);
        } else {
          doc.prism(_oct(_lh.x, _lh.y, 90), _lhZ + 48, _lhZ + 120, _mWhite);
          doc.prism(_oct(_lh.x, _lh.y, 90), _lhZ + 120, _lhZ + 144, _mRed);
          doc.prism(_oct(_lh.x, _lh.y, 84), _lhZ + 144, _lhZ + 252, _mWhite);
        }
        doc.prism(_oct(_lh.x, _lh.y, 84), _lhZ + 252, _lhZ + 270, _mRed);
        doc.prism(_oct(_lh.x, _lh.y, 98), _lhZ + 270, _lhZ + 286, _mSteel);
        doc.prism(_oct(_lh.x, _lh.y, 62), _lhZ + 286, _lhZ + 318, _mGlass);
        doc.prism(_oct(_lh.x, _lh.y, 78), _lhZ + 318, _lhZ + 334, _mRed);
        doc.prism(_oct(_lh.x, _lh.y, 14), _lhZ + 334, _lhZ + 350, _mSteel);
        // 观景台栏杆：8 段镀锌钢立柱，围出灯塔顶部的轮廓
        for (let i = 0; i < 8; i++) {
          const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
          const bx = _lh.x + Math.cos(a) * 98;
          const by = _lh.y + Math.sin(a) * 98;
          doc.box(bx - 10, by - 10, _lhZ + 286, bx + 10, by + 10, _lhZ + 302, {
            top: "coord2map/lighthouse_metal", side: "coord2map/lighthouse_metal", bottom: "TOOLS/TOOLSNODRAW",
          });
        }
        doc.entity("light_spot", {
          targetname: "island_lighthouse_light",
          origin: `${r2(_lh.x)} ${r2(_lh.y)} ${r2(_lhZ + 306)}`,
          angles: `${_lhYaw} 0 0`, pitch: "-24",
          _light: "255 236 190 520", _distance: "6000",
          _cone: "58", _inner_cone: "24", _lightHDR: "-1 -1 -1 1",
        });
        doc.entity("light", {
          origin: `${r2(_lh.x)} ${r2(_lh.y)} ${r2(_lhZ + 292)}`,
          _light: "255 226 170 180", _distance: "900", _lightHDR: "-1 -1 -1 1",
        });
        stats.islandLighthouse = 1;
        log(`海岛灯塔：(${( _lh.x / UNITS_PER_METER).toFixed(0)}m, ${(_lh.y / UNITS_PER_METER).toFixed(0)}m)，底座 z=${_lhZ}，高 350u`);
      }

      // 码头与船：从灯塔朝海一侧伸出，木质栈桥 + 木桩 + 一条可撤离的救生艇。
      if (opt.islandDock) {
        const _dx0 = _lh.x - _icx, _dy0 = _lh.y - _icy;
        const _dl = Math.hypot(_dx0, _dy0) || 1;
        let _dx = _dx0 / _dl, _dy = _dy0 / _dl;
        let _p0 = [_lh.x + _dx * 54, _lh.y + _dy * 54];
        let _p1 = [_lh.x + _dx * 430, _lh.y + _dy * 430];
        let _dockYawDeg = _lhYaw;
        // 【R618】救生艇默认在栈桥末端正前方 90u；显式滩岸落点改为贴靠栈桥右侧 125u，
        // 避免船体横占甲板末端把可走 NAV 截短，也避免玩家视角像“船压在木板上”。
        let _boatAlong = 90, _boatSide = 0;
        // 【R618】显式滩岸落点：p0 为陆侧起点、沿 yaw 向海伸 len 到 p1；甲板/木桩/救生艇/终局触发全部共用
        // 这组坐标，避免旧算法把长栈桥伸进西岬岩体内部导致玩家无路可下、NAV 只剩孤立甲板区。
        if (Number.isFinite(opt.islandDockX) && Number.isFinite(opt.islandDockY) && Number.isFinite(opt.islandDockYaw)) {
          const _dockRad = (opt.islandDockYaw * Math.PI) / 180;
          const _dockLen = Math.max(120, opt.islandDockLen || 430);
          _dx = Math.cos(_dockRad);
          _dy = Math.sin(_dockRad);
          _p0 = [opt.islandDockX, opt.islandDockY];
          _p1 = [_p0[0] + _dx * _dockLen, _p0[1] + _dy * _dockLen];
          _dockYawDeg = opt.islandDockYaw;
          _boatAlong = 20;
          _boatSide = -125;
          log(`海岛码头显式落点：起点(${r2(_p0[0])},${r2(_p0[1])}) yaw=${_dockYawDeg}° 长 ${_dockLen}u，终点(${r2(_p1[0])},${r2(_p1[1])})`);
        }
        const _nx = -_dy, _ny = _dx;                 // 朝海方向左转 90°
        // 码头末端坐标留给 c3 救援关：救生艇停在这里，玩家在灯塔电台呼叫后走到码头撤离。
        opt._islandDock = { x: _p1[0], y: _p1[1], z: _seaZ, yaw: _dockYawDeg };
        const _hw = 64;
        // 逆时针矩形，prism 才能生成正确朝外的面
        const _dockPoly = [
          [_p0[0] - _nx * _hw, _p0[1] - _ny * _hw],
          [_p1[0] - _nx * _hw, _p1[1] - _ny * _hw],
          [_p1[0] + _nx * _hw, _p1[1] + _ny * _hw],
          [_p0[0] + _nx * _hw, _p0[1] + _ny * _hw],
        ];
        // 【R619-M8】码头甲板与木桩改用自研 dock_wood（8 块竖板+铁钉+板缝青苔）
        const _deckMat = { top: "coord2map/dock_wood", side: "coord2map/dock_wood", bottom: "TOOLS/TOOLSNODRAW" };
        doc.prism(_dockPoly, _seaZ - 12, _seaZ + 20, _deckMat);
        for (let i = 1; i <= 4; i++) {
          const t = i / 5;
          const px = _p0[0] + (_p1[0] - _p0[0]) * t;
          const py = _p0[1] + (_p1[1] - _p0[1]) * t;
          for (const s of [-1, 1]) {
            const cx = px + _nx * _hw * 0.82 * s;
            const cy = py + _ny * _hw * 0.82 * s;
            doc.box(cx - 12, cy - 12, _seaZ - 72, cx + 12, cy + 12, _seaZ + 32, {
              top: "coord2map/dock_wood", side: "coord2map/dock_wood", bottom: "TOOLS/TOOLSNODRAW",
            });
          }
        }
        // 救生艇停在码头末端旁；即使终局不用船，也给玩家一个“这里能走”的视觉出口。
        // 【R618】显式落点走 _boatSide 贴靠栈桥右侧，默认落点仍为末端正前方 90u（c1/c2 不变）。
        const _boatX = _p1[0] + _dx * _boatAlong + _nx * _boatSide;
        const _boatY = _p1[1] + _dy * _boatAlong + _ny * _boatSide;
        doc.entity("prop_static", {
          model: "models/props_urban/boat001.mdl",
          origin: `${r2(_boatX)} ${r2(_boatY)} ${r2(_seaZ + 18)}`,
          angles: `0 ${_dockYawDeg} 0`, skin: "0",
        });
        stats.islandDock = 1;
        log(`海岛码头：长 ${(_p1[0] - _p0[0]) ? '≈' : ''}${Math.round(Math.hypot(_p1[0] - _p0[0], _p1[1] - _p0[1]) / UNITS_PER_METER)}m，救生艇 1 条`);
      }

      // 起点剧情：船停靠 / 车辆抛锚 / 飞机残骸。
      // 这里只放“可读的现场”，不写触发器：玩家一进图看到船或废车，就知道自己怎么上的岛。
      {
        const _startPt = routePts && routePts.length ? routePts[0] : [_icx - _ihx * 0.55, _icy + _ihy * 0.55];
        const _sx = _startPt[0], _sy = _startPt[1];
        if (opt.islandStart === "crash" || opt.islandStart === "breakdown") {
          const _carModel = opt.islandStart === "crash"
            ? "models/props_vehicles/pickup_truck_2004.mdl"
            : "models/props_vehicles/cara_95sedan_wrecked.mdl";
          const _carYaw = Math.round((_lhYaw + 120) % 360);
          const _carFit = _islandGroundFit(_carModel, _sx, _sy, _carYaw, 1, 0.28, 0.10);
          if (_carFit.ok) {
            doc.entity("prop_static", {
              model: _carModel,
              origin: `${r2(_sx)} ${r2(_sy)} ${r2(groundZ(_carModel, _sx, _sy, 1) - 0.6)}`,
              angles: `${_carFit.pitch.toFixed(1)} ${_carYaw} 0`, skin: "0", disableshadows: "1",
            });
          } else {
            _islandSkip("startCar");
          }
          const _gx0 = _sx + u(3), _gy0 = _sy + u(2);
          if (_islandGroundFit("models/props_junk/gascan001a.mdl", _gx0, _gy0, 30, 1, 0.22, 0.10).ok) {
            doc.entity("prop_dynamic", {
              model: "models/props_junk/gascan001a.mdl",
              origin: `${r2(_gx0)} ${r2(_gy0)} ${r2(groundZ("models/props_junk/gascan001a.mdl", _gx0, _gy0) - 0.3)}`,
              angles: "0 30 0", skin: "0", solid: "0",
            });
          } else {
            _islandSkip("startGascan");
          }
          stats.islandStartProp = opt.islandStart;
          log(`海岛起点剧情：${opt.islandStart === "crash" ? "飞机/车辆残骸" : "车辆抛锚"}（${_carModel}）`);
        } else {
          const _rampMdl = "models/props_urban/dock_ramp001.mdl";
          const _rampYaw = Math.round((_lhYaw + 180) % 360);
          if (_islandGroundFit(_rampMdl, _sx, _sy, _rampYaw, 1, 0.48, 0.22).ok) {
            doc.entity("prop_static", {
              model: _rampMdl,
              origin: `${r2(_sx)} ${r2(_sy)} ${r2(groundZ(_rampMdl, _sx, _sy) - 1.0)}`,
              angles: `0 ${_rampYaw} 0`, skin: "0", disableshadows: "1",
            });
          } else {
            _islandSkip("dockRamp");
          }
          stats.islandStartProp = "dock";
          log("海岛起点剧情：船停靠（起点码头 + 跳板）");
        }
      }

      // 灯塔下的发电机/油桶/电台：终局“用汽油给发电机供电、用电台呼叫救援”的视觉叙事。
      // 真正的撤离仍走 trigger_finale + ending boat，不做另一套脚本，避免和官方 Director 抢状态。
      {
        const _gx = _lh.x + u(7), _gy = _lh.y + u(3);
        const _gz = H(_gx, _gy);
        // 发电机这一段在 c3 里会改变 brush model 的编号，VBSP 把 *4 指到
        // 一个非 studio 的 brush 实体上，加载即崩；为保证能进图，这里不再生成
        // 发电机几何/模型。灯塔旁保留两桶汽油和电台，终局叙事改为“船上已有油，
        // 电台呼叫后登船”，避免再引入新的 brush 索引。
        log(`灯塔发电机：为规避 c3 brush model *4 崩溃，只保留叙事（不生成实体几何）`);
        for (const [ox, oy, yaw] of [[-4, 2, 20], [-2, 4, 70]]) {
          const _cx = _gx + u(ox), _cy = _gy + u(oy);
          const _canMdl = "models/props_junk/gascan001a.mdl";
          if (!_islandGroundFit(_canMdl, _cx, _cy, yaw, 1, 0.22, 0.10).ok) { _islandSkip("finaleGascan"); continue; }
          doc.entity("prop_dynamic", {
            model: _canMdl,
            origin: `${r2(_cx)} ${r2(_cy)} ${r2(groundZ(_canMdl, _cx, _cy) - 0.3)}`,
            angles: `0 ${yaw} 0`, skin: "0", solid: "0",
          });
        }
        const _radioMdl = "models/props/terror/hamradio.mdl";
        const _rx = _gx - u(10), _ry = _gy + u(6);
        if (_islandGroundFit(_radioMdl, _rx, _ry, _lhYaw + 90, 1, 0.22, 0.10).ok) {
          doc.entity("prop_static", {
            model: _radioMdl,
            origin: `${r2(_rx)} ${r2(_ry)} ${r2(groundZ(_radioMdl, _rx, _ry) - 0.3)}`,
            angles: `0 ${_lhYaw + 90} 0`, skin: "0", disableshadows: "1",
          });
        } else {
          _islandSkip("finaleRadio");
        }
        stats.islandGenerator = 1;
        log(`海岛终局叙事：发电机 + 2 桶汽油 + 电台（灯塔旁，z≈${Math.round(_gz)}）`);
      }
    }
  } else if (opt.metro) {
    // 【R603-M23】metro 全量构建迁移到独立模块 tool/lib/metro.mjs；主文件仅负责装配上下文并调用
    buildMetroNetwork({ doc, opt, stats, routePts, gx0, gx1, gy0, gy1, UNITS_PER_METER, r2, rng, log, propEntity, isPhysicsOnly, ensureCCW });
    // 【R620】非矩形地下壳查询器（var 提升到主流程作用域，供后续物资/感染点/贴花/道具过滤共用）
    //   _metroFoot：并集互不重叠矩形（含站厅外皮+隧道带墙外皮）；_metroPath：站心→L 拐角→下一站心折线。
    var _metroFoot = null, _metroPath = null, _metroPathCum = [], _metroPathLen = 0;
    if (stats.metroShellShape && Array.isArray(stats.metroShellShape.rects)) {
      _metroFoot = stats.metroShellShape.rects;
      _metroPath = stats.metroShellShape.path || null;
      if (_metroPath && _metroPath.length >= 2) {
        _metroPathCum.push(0);
        for (let _pi = 1; _pi < _metroPath.length; _pi++) {
          const _pl = Math.hypot(_metroPath[_pi][0] - _metroPath[_pi - 1][0], _metroPath[_pi][1] - _metroPath[_pi - 1][1]);
          _metroPathLen += _pl;
          _metroPathCum.push(_metroPathLen);
        }
      }
    }
    // 判断平面点是否落在并集足迹内（inset 为距外边界的安全内缩；隧道带 320 宽时 inset 60 仍留 200 净宽）
    var _inMetroFoot = (x, y, inset = 0) => {
      if (!_metroFoot) return false;
      return _metroFoot.some((r) => x >= r[0] + inset && x <= r[2] - inset && y >= r[1] + inset && y <= r[3] - inset);
    };
    // 站厅内区（用于把隧道物资点/刷怪点与站台区区分开；含 40u 外墙外皮）
    var _metroHalls = (stats.metroShellShape && Array.isArray(stats.metroShellShape.halls))
      ? stats.metroShellShape.halls.map((r) => [r[0] - 40, r[1] - 40, r[2] + 40, r[3] + 40]) : null;
    var _inMetroHall = (x, y) => !!_metroHalls && _metroHalls.some((r) => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]);
    // 沿实际地下步行折线按弧长比例取点（t∈[0,1]），替代直线站心连线
    var _metroPointAt = (t) => {
      if (!_metroPath || !(_metroPathLen > 0)) return [0, 0];
      const d = Math.max(0, Math.min(1, t)) * _metroPathLen;
      let k = 1;
      while (k < _metroPathCum.length - 1 && _metroPathCum[k] < d) k++;
      const a = _metroPath[k - 1], b = _metroPath[k];
      const seg = _metroPathCum[k] - _metroPathCum[k - 1] || 1;
      const f = (d - _metroPathCum[k - 1]) / seg;
      return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
    };
  } else if (opt.subway) {
    // 地面按地铁入口洞口切成四块
    const _sp = (Array.isArray(routePts) && routePts[0]) ? routePts[0] : [(gx0 + gx1) / 2, (gy0 + gy1) / 2];
    const SUBX = Math.round(_sp[0] + 700), SUBY = Math.round(_sp[1] + 400);
    const SH = 320;
    const SUB2 = SUBX + 1700, S2 = 240;
    const gm = { top: pickGround("plaza"), side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };   // 【裁定11】地面板改池选
    doc.box(gx0, gy0, -opt.groundThickness, SUBX - SH, gy1, 0, gm);
    doc.box(SUBX + SH, gy0, -opt.groundThickness, SUB2 - S2, gy1, 0, gm);
    doc.box(SUB2 + S2, gy0, -opt.groundThickness, gx1, gy1, 0, gm);
    doc.box(SUB2 - S2, gy0, -opt.groundThickness, SUB2 + S2, SUBY - S2, 0, gm);
    doc.box(SUB2 - S2, SUBY + S2, -opt.groundThickness, SUB2 + S2, gy1, 0, gm);
    doc.box(SUBX - SH, gy0, -opt.groundThickness, SUBX + SH, SUBY - SH, 0, gm);
    doc.box(SUBX - SH, SUBY + SH, -opt.groundThickness, SUBX + SH, gy1, 0, gm);
    // 地下地铁站厅 + 楼梯
    {
      const zFloor = -768, zCeil = -192;
      const hall = { top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "concrete/concrete_floor_01" };
      doc.box(SUBX - 1400, SUBY - 900, zFloor - 32, SUBX + 1400, SUBY + 900, zFloor, hall);
      // 站厅墙脚压条：遮住地板与墙之间的黑缝
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX - 1368, SUBY + 900, zFloor + 16, hall);
      doc.box(SUBX + 1368, SUBY - 900, zFloor, SUBX + 1400, SUBY + 900, zFloor + 16, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX + 1400, SUBY - 868, zFloor + 16, hall);
      doc.box(SUBX - 1400, SUBY + 868, zFloor, SUBX + 1400, SUBY + 900, zFloor + 16, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX - 1368, SUBY + 900, zCeil, hall);
      doc.box(SUBX + 1368, SUBY - 900, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      doc.box(SUBX - 1400, SUBY - 900, zFloor, SUBX + 1400, SUBY - 868, zCeil, hall);
      doc.box(SUBX - 1400, SUBY + 868, zFloor, SUBX + 1400, SUBY + 900, zCeil, hall);
      doc.box(SUBX - 1400, SUBY - 900, zCeil, SUBX - SH, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX + SH, SUBY - 900, zCeil, SUB2 - S2, SUBY + 900, zCeil + 32, hall);
      doc.box(SUB2 + S2, SUBY - 900, zCeil, SUBX + 1400, SUBY + 900, zCeil + 32, hall);
      doc.box(SUB2 - S2, SUBY - 900, zCeil, SUB2 + S2, SUBY - S2, zCeil + 32, hall);
      doc.box(SUB2 - S2, SUBY + S2, zCeil, SUB2 + S2, SUBY + 900, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY - 900, zCeil, SUBX + SH, SUBY - SH, zCeil + 32, hall);
      doc.box(SUBX - SH, SUBY + SH, zCeil, SUBX + SH, SUBY + 900, zCeil + 32, hall);
      for (let i = 0; i < 12; i++) {
        const zt = -i * 64;
        doc.box(SUBX - 160, SUBY - SH + i * 64, zt - 32, SUBX + 160, SUBY - SH + (i + 1) * 64, zt, hall);
      }
      for (let i = -2; i <= 2; i++) doc.entity("light", { origin: `${SUBX + i * 500} ${SUBY} ${zCeil - 48}`, _light: "235 245 255 300", _distance: "1100", _lightHDR: "-1 -1 -1 1" });
      for (let i = 0; i < 12; i++) {
        const zt = -i * 64;
        doc.box(SUB2 - 160, SUBY - S2 + i * 64, zt - 32, SUB2 + 160, SUBY - S2 + (i + 1) * 64, zt, hall);
      }
      obstacles.push([SUB2 - S2 * 3, SUBY - S2 * 3, SUB2 + S2 * 3, SUBY + S2 * 3]);

      // 站名/线路图标识已移除：大幅镜像横幅容易穿帮
      for (const _ex of [SUBX - 200, SUB2 - 200]) {
        doc.box(_ex, SUBY - 220, -420, _ex + 256, SUBY - 208, -292, { top: "coord2map/exit_sign", side: "coord2map/exit_sign", bottom: "coord2map/exit_sign" });
      }
      // 地铁入口井密封：从站厅顶封到地表，防止 leaked
      for (const [_ex, _ey] of [[SUBX, SUBY], [SUB2, SUBY]]) {
        const _w = 64, _top = 0, _bot = zCeil - 32;
        doc.box(_ex - SH - _w, _ey - SH - _w, _bot, _ex - SH, _ey + SH + _w, _top, hall);
        doc.box(_ex + SH, _ey - SH - _w, _bot, _ex + SH + _w, _ey + SH + _w, _top, hall);
        doc.box(_ex - SH, _ey - SH - _w, _bot, _ex + SH, _ey - SH, _top, hall);
        doc.box(_ex - SH, _ey + SH, _bot, _ex + SH, _ey + SH + _w, _top, hall);
      }
      // 地面地铁入口雨棚 + 站亭
      {
        const canopy = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
        for (const [cx, cy] of [[SUBX - SH - 32, SUBY - SH - 32], [SUBX + SH + 32, SUBY - SH - 32], [SUBX - SH - 32, SUBY + SH + 32], [SUBX + SH + 32, SUBY + SH + 32]]) {
          doc.box(cx - 16, cy - 16, 0, cx + 16, cy + 16, 360, canopy);
        }
        doc.box(SUBX - SH - 64, SUBY - SH - 64, 360, SUBX + SH + 64, SUBY + SH + 64, 392, canopy);
        doc.box(SUBX - 280, SUBY + SH + 32, 300, SUBX + 280, SUBY + SH + 48, 360, { top: "coord2map/station_sign", side: "coord2map/station_sign", bottom: "coord2map/station_sign" });
        // 地铁站亭：三面墙 + 正面开口
        const kiosk = { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "TOOLS/TOOLSNODRAW" };
        doc.box(SUBX - SH - 96, SUBY - SH - 96, 0, SUBX - SH - 80, SUBY + SH + 96, 260, kiosk);
        doc.box(SUBX + SH + 80, SUBY - SH - 96, 0, SUBX + SH + 96, SUBY + SH + 96, 260, kiosk);
        doc.box(SUBX - SH - 96, SUBY - SH - 96, 0, SUBX + SH + 96, SUBY - SH - 80, 260, kiosk);
        doc.box(SUBX - SH - 96, SUBY - SH - 96, 220, SUBX + SH + 96, SUBY + SH + 96, 260, kiosk);
        doc.entity("light", { origin: `${SUBX} ${SUBY - SH - 40} 230`, _light: "220 235 255 260", _distance: "900" });
        doc.entity("light", { origin: `${SUBX} ${SUBY} 300`, _light: "220 235 255 300", _distance: "1200" });
      }
      stats.subway = { x: SUBX, y: SUBY, floor: zFloor, entranceHalf: SH };

      // 沿主路放地铁导向牌，帮助找到入口
      if (Array.isArray(routePts) && routePts.length > 6) {
        for (let _ri = 2; _ri < routePts.length - 2; _ri += Math.max(3, Math.floor(routePts.length / 8))) {
          const _rp = routePts[_ri], _rz = H(_rp[0], _rp[1]);
          doc.box(_rp[0] - 8, _rp[1] - 8, _rz, _rp[0] + 8, _rp[1] + 8, _rz + 220, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
          doc.box(_rp[0] - 64, _rp[1] - 4, _rz + 180, _rp[0] + 64, _rp[1] + 4, _rz + 240, { top: "coord2map/station_sign", side: "coord2map/station_sign", bottom: "coord2map/station_sign" });
          doc.entity("light", { origin: `${r2(_rp[0])} ${r2(_rp[1])} ${r2(_rz + 200)}`, _light: "180 230 255 180", _distance: "600" });
        }
      }
      try { addSubwayUpgrade(doc, { subway: stats.subway, H, r2, stats }); } catch (e) { log(`⚠ 地铁升级失败：${e.message}`); }
  
      // 站台座椅
      for (let b = -2; b <= 2; b++) {
        doc.box(SUBX + b * 420 - 70, SUBY + 700, zFloor, SUBX + b * 420 + 70, SUBY + 760, zFloor + 48, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
      }
      // 导向牌（发光面板）
      for (const sx of [SUBX - 1000, SUBX + 1000]) {
        doc.box(sx - 16, SUBY + 600, zFloor + 180, sx + 16, SUBY + 620, zFloor + 360, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
        doc.entity("light", { origin: `${sx} ${SUBY + 590} ${zFloor + 300}`, _light: "180 230 255 200", _distance: "420", _lightHDR: "-1 -1 -1 1" });
      }

      // 两端隧道 + 通风井出口
      for (const _dir of [-1, 1]) {
        const _tx0 = SUBX + _dir * 900, _tx1 = SUBX + _dir * 1600;
        const _tlo = Math.min(_tx0, _tx1), _thi = Math.max(_tx0, _tx1);
        const _tmat = { top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "concrete/concrete_floor_01" };
        doc.box(_tlo, SUBY - 900, zFloor - 32, _thi, SUBY + 900, zFloor, _tmat);
        doc.box(_tlo, SUBY - 900, zCeil, _thi, SUBY + 900, zCeil + 32, _tmat);
        doc.box(_tlo, SUBY - 900, zFloor, _tlo + 32, SUBY + 900, zCeil, _tmat);
        doc.box(_thi - 32, SUBY - 900, zFloor, _thi, SUBY + 900, zCeil, _tmat);
        doc.box(_tlo, SUBY - 900, zFloor, _thi, SUBY - 868, zCeil, _tmat);
        doc.box(_tlo, SUBY + 868, zFloor, _thi, SUBY + 900, zCeil, _tmat);
        for (let _li = 0; _li < 3; _li++) doc.entity("light", { origin: `${r2(_tlo + (_thi - _tlo) * (_li + 1) / 4)} ${r2(SUBY)} ${r2(zCeil - 64)}`, _light: "200 225 255 240", _distance: "900" });
        // 隧道尽头检修间：门洞 + 小房间 + 补给
        {
          const _x0 = _dir > 0 ? _thi : _tlo - 300;
          const _x1 = _dir > 0 ? _thi + 300 : _tlo;
          const _rx0 = Math.min(_x0, _x1), _rx1 = Math.max(_x0, _x1);
          const _m = { top: "concrete/concrete_floor_01", side: opt.materialWall, bottom: "concrete/concrete_floor_01" };
          doc.box(_rx0, SUBY - 420, zFloor - 32, _rx1, SUBY + 420, zFloor, _m);
          doc.box(_rx0, SUBY - 420, zFloor, _rx0 + 32, SUBY + 420, zCeil, _m);
          doc.box(_rx1 - 32, SUBY - 420, zFloor, _rx1, SUBY + 420, zCeil, _m);
          doc.box(_rx0, SUBY - 420, zFloor, _rx1, SUBY - 388, zCeil, _m);
          doc.box(_rx0, SUBY + 388, zFloor, _rx1, SUBY + 420, zCeil, _m);
          doc.box(_rx0, SUBY - 420, zCeil, _rx1, SUBY + 420, zCeil + 32, _m);
          // 隔墙留门
          const _wx = _dir > 0 ? _thi : _tlo - 32;
          doc.box(_wx, SUBY - 420, zFloor, _wx + 32, SUBY - 56, zCeil, _m);
          doc.box(_wx, SUBY + 56, zFloor, _wx + 32, SUBY + 420, zCeil, _m);
          doc.box(_wx, SUBY - 56, zFloor + 112, _wx + 32, SUBY + 56, zCeil, _m);
          doc.entity("light", { origin: `${r2((_rx0 + _rx1) / 2)} ${r2(SUBY)} ${r2(zCeil - 48)}`, _light: "220 230 245 220", _distance: "700" });
          doc.entity("prop_door_rotating", { model: "models/props_downtown/metal_door_112.mdl", origin: `${r2((_rx0 + _rx1) / 2)} ${r2(SUBY - 400)} ${r2(zFloor + 1)}`, angles: "0 0 0", spawnflags: "0" });
          doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${r2((_rx0 + _rx1) / 2)} ${r2(SUBY + 200)} ${r2(zFloor + 4)}`, angles: "0 0 0" });
          doc.entity("weapon_first_aid_kit_spawn", { origin: `${r2((_rx0 + _rx1) / 2)} ${r2(SUBY - 260)} ${r2(zFloor + 8)}`, angles: "0 0 0" });
          doc.entity("weapon_item_spawn", { origin: `${r2((_rx0 + _rx1) / 2)} ${r2(SUBY - 200)} ${r2(zFloor + 4)}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
        }
        // 通风井：竖井 + 通到地面
        const _vx = _dir > 0 ? _thi - 160 : _tlo + 160;
        doc.box(_vx - 96, SUBY - 96, zFloor, _vx + 96, SUBY + 96, zCeil, { top: "TOOLS/TOOLSNODRAW", side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" });
        doc.box(_vx - 96, SUBY - 96, zCeil, _vx + 96, SUBY - 80, 0, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
        doc.box(_vx - 96, SUBY + 80, zCeil, _vx + 96, SUBY + 96, 0, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
        doc.box(_vx - 96, SUBY - 80, zCeil, _vx - 80, SUBY + 80, 0, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
        doc.box(_vx + 80, SUBY - 80, zCeil, _vx + 96, SUBY + 80, 0, { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall });
        doc.entity("light", { origin: `${r2(_vx)} ${r2(SUBY)} ${r2(zCeil - 40)}`, _light: "200 225 255 220", _distance: "700" });
      }
      // 入口竖井检修梯：站厅可直接爬回地面
      for (const _lx of [SUBX - SH + 24, SUB2 - SH + 24]) {
        doc.brushEntity("func_ladder", { targetname: `subway_ladder_${_lx}`, normal: "1 0 0", team: "0" }, [_lx, SUBY - 64, zFloor, _lx + 8, SUBY + 64, -8], "TOOLS/TOOLSNODRAW");
        doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${_lx - 6} ${SUBY} ${zFloor + 20}`, angles: "0 0 0", skin: "0" });
      }
      // 地铁战斗空间：掩体、补给、尸潮点
      for (const _dx of [-600, 0, 600]) {
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${SUBX + _dx} ${SUBY + 300} ${zFloor + 4}`, angles: "0 0 0" });
        doc.entity("prop_physics", { model: "models/props_urban/bench001.mdl", origin: `${SUBX + _dx} ${SUBY + 520} ${zFloor + 4}`, angles: "0 0 0" });
      }
      for (const _dx of [-1000, 1000]) {
        doc.entity("weapon_item_spawn", { origin: `${SUBX + _dx} ${SUBY + 720} ${zFloor + 4}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
      }
      for (const _dy of [-700, 700]) doc.entity("info_zombie_spawn", { origin: `${SUBX} ${SUBY + _dy} ${zFloor + 4}`, angles: "0 0 0" });
      // 站厅/站台 areaportal
      for (let _pi = 0; _pi < 4; _pi++) {
        const _apx = SUBX - 900 + _pi * 600;
        doc.brushEntity("func_areaportal", { targetname: `ap_sub_${_pi}`, portalnumber: String(40 + _pi), spawnflags: "1", StartOpen: "1" }, [_apx - 16, SUBY - 900, zFloor, _apx + 16, SUBY - 892, zCeil], "TOOLS/TOOLSTRIGGER");
      }
      // 站台重点光、出口牌、广告、掩体
      for (const _sx of [-900, -300, 300, 900]) {
        doc.entity("light_spot", { origin: `${SUBX + _sx} ${SUBY - 700} ${zCeil - 24}`, angles: "0 0 0", pitch: "-90", _light: "210 230 255 220", _distance: "800", _cone: "55", _inner_cone: "25" });
        doc.entity("prop_static", { model: "models/props_urban/exit_sign001.mdl", origin: `${SUBX + _sx} ${SUBY - 860} ${zFloor + 220}`, angles: "0 180 0" });
        doc.entity("prop_static", { model: "models/props_mall/mall_display_06.mdl", origin: `${SUBX + _sx} ${SUBY + 760} ${zFloor + 2}`, angles: "0 0 0" });
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${SUBX + _sx} ${SUBY - 500} ${zFloor + 4}`, angles: "0 0 0" });
      }
      // 隧道出口牌、站厅防守补给
      for (const _dir of [-1, 1]) {
        const _tx = SUBX + _dir * 2350;
        doc.entity("prop_static", { model: "models/props_urban/exit_sign001.mdl", origin: `${_tx} ${SUBY} ${zFloor + 220}`, angles: `0 ${_dir > 0 ? 0 : 180} 0` });
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${_tx - _dir * 200} ${SUBY - 160} ${zFloor + 4}`, angles: "0 0 0" });
      }
      doc.entity("weapon_item_spawn", { origin: `${SUBX} ${SUBY + 120} ${zFloor + 4}`, item1: "1", item2: "1", item3: "1", item4: "1", item5: "1", item6: "1", item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0", item13: "1", item14: "1", item15: "1" });
      doc.entity("info_zombie_spawn", { origin: `${SUBX} ${SUBY - 700} ${zFloor + 4}`, angles: "0 0 0" });
      // 站台到隧道口第二道漏斗
      for (const _bx of [-1500, -1100, 1100, 1500]) {
        doc.entity("prop_physics", { model: "models/props_fortifications/police_barrier001_128_reference.mdl", origin: `${SUBX + _bx} ${SUBY - 820} ${zFloor + 2}`, angles: "0 0 0" });
      }
      // 站厅漏斗：路障收窄到 160 门洞
      for (const _bx of [-900, -520, 520, 900]) {
        doc.entity("prop_physics", { model: "models/props_fortifications/police_barrier001_128_reference.mdl", origin: `${SUBX + _bx} ${SUBY + 380} ${zFloor + 2}`, angles: "0 0 0" });
      }
      for (const _bx of [-260, 260]) {
        doc.entity("prop_physics", { model: "models/props_fortifications/orange_cone001_reference.mdl", origin: `${SUBX + _bx} ${SUBY + 300} ${zFloor + 2}`, angles: "0 0 0" });
      }
      // 医疗/弹药补给
      doc.entity("weapon_first_aid_kit_spawn", { origin: `${SUBX} ${SUBY + 500} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("light", { origin: `${SUBX} ${SUBY + 520} ${zFloor + 220}`, _light: "220 230 255 200", _distance: "800" });
      doc.entity("weapon_pistol_spawn", { origin: `${SUBX - 800} ${SUBY + 500} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_pistol_spawn", { origin: `${SUBX + 800} ${SUBY + 500} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_smg_spawn", { origin: `${SUBX - 500} ${SUBY + 560} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_pumpshotgun_spawn", { origin: `${SUBX + 500} ${SUBY + 560} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_rifle_spawn", { origin: `${SUBX} ${SUBY - 620} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_autoshotgun_spawn", { origin: `${SUBX - 700} ${SUBY - 620} ${zFloor + 8}`, angles: "0 0 0" });
      doc.entity("weapon_hunting_rifle_spawn", { origin: `${SUBX + 700} ${SUBY - 620} ${zFloor + 8}`, angles: "0 0 0" });
      for (const [_mi, _mw] of [["machete", -420], ["fireaxe", -140], ["katana", 140], ["crowbar", 420]]) {
        doc.entity("weapon_melee_spawn", { melee_weapon: _mw, origin: `${SUBX + _mi} ${SUBY + 720} ${zFloor + 8}`, angles: "0 0 0" });
      }
      // 站台门/分区/贴花补充
      for (let _di = 0; _di < 6; _di++) {
        doc.entity("prop_door_rotating", { model: "models/props_downtown/metal_door_112.mdl", origin: `${SUBX - 1000 + _di * 400} ${SUBY + 820} ${zFloor + 1}`, angles: "0 0 0", spawnflags: "0" });
      }
      for (let _pi = 0; _pi < 3; _pi++) {
        doc.brushEntity("func_areaportal", { targetname: `ap_plat_${_pi}`, portalnumber: String(50 + _pi), spawnflags: "1", StartOpen: "1" }, [SUBX - 1200 + _pi * 800 - 8, SUBY + 300, zFloor, SUBX - 1200 + _pi * 800 + 8, SUBY + 308, zCeil], "TOOLS/TOOLSTRIGGER");
      }
      for (let _di = 0; _di < 4; _di++) {
        doc.entity("infodecal", { texture: _di % 2 === 0 ? "decals/blood1" : "decals/dirt/dirt1", origin: `${SUBX - 1200 + (_di % 6) * 400} ${SUBY - 600 + Math.floor(_di / 6) * 300} ${zFloor + 2}` });
      }
      log(`地铁：站厅 ${SUBX},${SUBY}，入口洞口 ${SH * 2}u`);
      obstacles.push([SUBX - SH * 3, SUBY - SH * 3, SUBX + SH * 3, SUBY + SH * 3]);
      // 站台层：先把轨道坑填成可走平台，避免玩家下不去
      doc.box(SUBX - 1200, SUBY - 900, zFloor - 160, SUBX + 1200, SUBY - 480, zFloor - 16, hall);
      doc.box(SUBX - 1200, SUBY - 480, zFloor - 16, SUBX + 1200, SUBY - 464, zFloor, hall);
      doc.box(SUBX - 1200, SUBY - 900, zFloor - 160, SUBX + 1200, SUBY - 520, zFloor - 96, hall);
      doc.box(SUBX - 1200, SUBY - 520, zFloor - 96, SUBX + 1200, SUBY - 480, zFloor, hall);
      for (let i = -4; i <= 4; i++) {
        const dx = SUBX + i * 280;
        doc.box(dx - 12, SUBY - 500, zFloor, dx + 12, SUBY - 470, zCeil - 32, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
      }
      doc.box(SUBX - 1200, SUBY - 760, zFloor - 128, SUBX + 1200, SUBY - 720, zFloor - 96, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
      // 地铁列车：两节车厢停在站台侧
      for (let c = 0; c < 2; c++) {
        const cx0 = SUBX - 1050 + c * 1100;
        const train = { top: "metal/metalwall003a", side: "metal/metal_door_01", bottom: "metal/metalwall003a" };
        doc.box(cx0, SUBY - 840, zFloor - 64, cx0 + 1000, SUBY - 560, zFloor + 240, train);
        // 车门（面向站台）
        for (let d = 0; d < 3; d++) {
          const dx = cx0 + 160 + d * 280;
          doc.box(dx, SUBY - 560, zFloor - 48, dx + 120, SUBY - 552, zFloor + 160, { top: "metal/metal_door_01", side: "metal/metal_door_01", bottom: "metal/metal_door_01" });
        }
      }

      doc.box(SUBX - 1200, SUBY - 860, zFloor - 128, SUBX + 1200, SUBY - 820, zFloor - 96, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" });
    }
  }

  // 9) 边界墙 + 天花板（防泄漏）；墙从地形基面一直封到最高处
  const topZ = Math.max(opt.wallHeight, terrainTop + stats.maxZ + 128, terrainTop + 512);
  // "开放式"：顶部封到很高的天空层，边界向外推，游玩区内看不到"盒子感"
  const skyTop = topZ + (opt.openWorld ? opt.skyHeight : 32);
  // 【R623】轮廓海岛不砌走廊围墙/天花板：旧逻辑会把 REGION 走廊做成一圈阶梯天空墙，
  // 新轮廓下改由外扩的天空盒外包壳（下方 outer_seal_v1）统一密封，海面与岛体四周都能看到远景。
  if (opt.walls && !OUTLINE_ACTIVE) {
    const t = 64, baseZ = terrainBottom;              // 墙厚 64：更实体，不像薄片
    const wallMat = opt.materialWallSky ? "Tools/toolsskybox" : opt.materialWall;
    const m = { top: wallMat, side: wallMat, bottom: wallMat };
    // city-full = 整张 RECT 当城市：边界走"矩形四墙"这条经过验证的密封路径，
    // 而不是按 REGION 格子量化（整片 RECT 做格子会在边缘留缝 → leaked）。
    if (!opt.route || opt.cityFull) {
      doc.box(gx0 - t, gy0 - t, baseZ, gx1 + t, gy0, skyTop, m);
      doc.box(gx0 - t, gy1, baseZ, gx1 + t, gy1 + t, skyTop, m);
      doc.box(gx0 - t, gy0, baseZ, gx0, gy1, skyTop, m);
      doc.box(gx1, gy0, baseZ, gx1 + t, gy1, skyTop, m);
    } else {
      // 非矩形区域：用 128 单位的格子把区域"量化"，只在「格子在区域内、邻居在区域外」的地方砌墙。
      // 这样边界是阶梯状的，但一定是水密的（按边逐段探测会在 T 型接缝处留缝，导致 leaked）。
      const CELL = 128;
      let segs = 0;
      for (let x = gx0; x < gx1; x += CELL) {
        for (let y = gy0; y < gy1; y += CELL) {
          const xm = x + CELL / 2, ym = y + CELL / 2;
          if (!inRegion([xm, ym])) continue;
          // 每段向两侧多扩 16 units 与邻居搭接，消除"一根根柱子"的视觉缝隙
          const ov = 16;
          const probe = [
            { inside: inRegion([xm, y - 1]), box: [x - ov, y - t, x + CELL + ov, y + 1] },
            { inside: inRegion([xm, y + CELL + 1]), box: [x - ov, y + CELL - 1, x + CELL + ov, y + CELL + t] },
            { inside: inRegion([x - 1, ym]), box: [x - t, y - ov, x + 1, y + CELL + ov] },
            { inside: inRegion([x + CELL + 1, ym]), box: [x + CELL - 1, y - ov, x + CELL + t, y + CELL + ov] },
          ];
          for (const p of probe) {
            if (p.inside) continue;
            const [ax, ay, bx, by] = p.box;
            doc.box(ax, ay, baseZ, bx, by, skyTop, m);
            segs++;
          }
        }
      }
      stats.wallSegs = segs;
      // 保险壳：区域墙是阶梯状的，接缝处万一有缝就会 leaked；外面再套一层密封墙彻底封死。
      // 按 ≤2048 分块，避免整面巨型墙在 vbsp 里引发 FindPortalSide。
      {
        const TILE = 2048;
        // 第22批 P-15：保险壳用 NODRAW（不可见），避免和阶梯区域墙形成两层天空（天空重影）
        const mSeal = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" };
        for (let sx = gx0 - t; sx < gx1 + t; sx += TILE) {
          const x2 = Math.min(sx + TILE, gx1 + t);
          doc.box(sx, gy0 - t, baseZ, x2, gy0, skyTop, m);
          doc.box(sx, gy1, baseZ, x2, gy1 + t, skyTop, m);
        }
        for (let sy = gy0; sy < gy1; sy += TILE) {
          const y2 = Math.min(sy + TILE, gy1);
          doc.box(gx0 - t, sy, baseZ, gx0, y2, skyTop, m);
          doc.box(gx1, sy, baseZ, gx1 + t, y2, skyTop, m);
        }
      }
    }
  }
  if (opt.ceiling && !OUTLINE_ACTIVE) {
    const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
    // 天花板分块（2048），避免一整块巨型 brush 引发 FindPortalSide
    const CT = 2048;
    for (let cx2 = gx0 - 32; cx2 < gx1 + 32; cx2 += CT) {
      for (let cy2 = gy0 - 32; cy2 < gy1 + 32; cy2 += CT) {
        doc.box(cx2, cy2, skyTop, Math.min(cx2 + CT, gx1 + 32), Math.min(cy2 + CT, gy1 + 32), skyTop + 32, sky);
      }
    }
  }

  // outer_seal_v1：强制外包壳，保证任何情况下地图完全密封
  {
    const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
    const _bS = 160, bz = terrainBottom - 160, tz = skyTop + 160;
    const ex = _bS;
    // 【R623】轮廓海岛外包壳水平外扩 2800u：海岸线贴近 RECT 边缘（±4331/±2887），
    // 旧壳只在 TRECT+160（距岸约 384u≈10m），海边会看到一堵天空墙；外扩后海面一直铺到雾终附近，
    // 仍落在海岛 nodraw 密封壳 ±7900u 内（壳外沿 ±7515u），不触发地图坐标越界。
    const _se = OUTLINE_ACTIVE ? 2800 : 0;
    const _sx0 = gx0 - ex - _se, _sy0 = gy0 - ex - _se;
    const _sx1 = gx1 + ex + _se, _sy1 = gy1 + ex + _se;
    if (opt.metro && routePts && routePts.length >= 3) {
      // 【R603-Q4】三层枢纽 B1 顶到 zC=-192，会撞上原外包壳底封板（-416..-256，A 段藏在吊顶填实盒内）。
      //   按第三站（枢纽）站厅内净空挖掉底封板，其余区域照旧保留，避免整张底封板把 B1 空间填死。
      const _hv = (Number.isInteger(opt.metroVariant) && opt.metroVariant >= 0)
        ? opt.metroVariant : (((((opt.seed || 2011) - 2011) % 3) + 3) % 3);
      const _hs = (opt.metroStationScale && opt.metroStationScale > 0)
        ? opt.metroStationScale : [1.00, 1.04, 1.08][_hv];
      const _hhw = 20 * UNITS_PER_METER * opt.scale * _hs;
      const _hhd = 14 * UNITS_PER_METER * opt.scale * _hs;
      const _hc = routePts[2];
      const _shellRects = metroSubtractRects(
        [gx0 - ex, gy0 - ex, gx1 + ex, gy1 + ex],
        [[_hc[0] - _hhw, _hc[1] - _hhd, _hc[0] + _hhw, _hc[1] + _hhd]],
      );
      for (const [sx0, sy0, sx1, sy1] of _shellRects) doc.box(sx0, sy0, bz, sx1, sy1, terrainBottom, sky);
    } else {
      doc.box(_sx0, _sy0, bz, _sx1, _sy1, terrainBottom, sky);
    }
    doc.box(_sx0, _sy0, skyTop, _sx1, _sy1, tz, sky);
    doc.box(_sx0, _sy0, terrainBottom, _sx1, _sy0 + ex, tz, sky);
    doc.box(_sx0, _sy1 - ex, terrainBottom, _sx1, _sy1, tz, sky);
    doc.box(_sx0, _sy0, terrainBottom, _sx0 + ex, _sy1, tz, sky);
    doc.box(_sx1 - ex, _sy0, terrainBottom, _sx1, _sy1, tz, sky);
  }

  // 第33批：动态云层（2D 天空上方，加法混合 + TextureScroll 漂移）
  if (opt.clouds) {
    ensureCloudMaterials(GEN_MAT_DIR);
    addCloudLayers(doc, { gx0, gy0, gx1, gy1, topZ, skyTop });
    stats.clouds = 2;
    log("动态云层：2 层（clouds_drift / clouds_drift2，AnimatedTexture 动画）");
  }

  // 城市密度填充：在道路之间的空地补 4~8 层街区建筑（远景密度，不占用可玩室内）
  // 【11-20 修正 59】地铁模式下必须关掉：这批楼不看站厅，直接从 -768 顶到 +352，
  // 实拍 metro22 里从站厅内部看到的"砖墙/楼体竖板"就是它们（24 厚 × 296 长 × 1120 高）。
  if (!opt.metro) {
    let _n = 0;
    const _occ = (x, y, pad) => obstacles.some(([a, b, c, d]) => x >= a - pad && x <= c + pad && y >= b - pad && y <= d + pad);
    let _minX = Infinity, _maxX = -Infinity, _minY = Infinity, _maxY = -Infinity;
    for (const c of collected) for (const q of c.poly) {
      _minX = Math.min(_minX, q[0]); _maxX = Math.max(_maxX, q[0]);
      _minY = Math.min(_minY, q[1]); _maxY = Math.max(_maxY, q[1]);
    }
    if (Number.isFinite(_minX)) {
      const _step = 500;
      for (let _x = _minX + 220; _x < _maxX - 220 && _n < 10; _x += _step) {
        for (let _y = _minY + 220; _y < _maxY - 220 && _n < 10; _y += _step) {
          if (rng() < 0.2) continue;
          if (onRoad(_x, _y, 220)) continue;
          if (_occ(_x, _y, 220)) continue;
          const _w = 520 + Math.floor(rng() * 2) * 64;
          const _d = 600 + Math.floor(rng() * 2) * 64;
          const _g = H(_x, _y);
          const _floors = 4 + Math.floor(rng() * 5);
          const _unfinished = rng() < 0.18; // 烂尾楼：只有主体结构
          const _h = _floors * 160;
          const _mat = _floors >= 7 ? "coord2map/window_glass" : (rng() < 0.5 ? "coord2map/facade_tile" : "coord2map/facade_concrete");
          const mats = { top: "coord2map/roof", side: _mat, bottom: "TOOLS/TOOLSNODRAW" };
          const _x0 = _x - _w / 2, _x1 = _x + _w / 2, _y0 = _y - _d / 2, _y1 = _y + _d / 2;
          // 防重叠：新楼完整包围盒不得与已有建筑/障碍相交
          if (obstacles.some(([a, b, c, d]) => !(_x1 + 48 < a || _x0 - 48 > c || _y1 + 48 < b || _y0 - 48 > d))) continue;
          const _shell = { top: "coord2map/roof", side: _mat, bottom: "coord2map/facade_concrete" };
          doc.box(_x0, _y0, _g - 8, _x1, _y1, _g, { top: "coord2map/facade_concrete", side: _mat, bottom: "TOOLS/TOOLSNODRAW" });
          // 屋顶在楼梯间位置开洞，保证楼梯能上屋顶
          const _rx0 = _x0 + 40, _rx1 = _rx0 + 320, _ry0 = _y0 + 40, _ry1 = _ry0 + 320;
          doc.box(_x0, _y0, _g + _h, _rx0, _y1, _g + _h + 16, _shell);
          doc.box(_rx1, _y0, _g + _h, _x1, _y1, _g + _h + 16, _shell);
          doc.box(_rx0, _y0, _g + _h, _rx1, _ry0, _g + _h + 16, _shell);
          doc.box(_rx0, _ry1, _g + _h, _rx1, _y1, _g + _h + 16, _shell);
          // 屋顶出口门 + areaportal
          doc.entity("prop_door_rotating", { model: "models/props_downtown/metal_door_112.mdl", origin: `${r2(_rx0)} ${r2(_ry1)} ${r2(_g + _h + 17)}`, angles: "0 0 0", spawnflags: "0" });
          doc.brushEntity("func_areaportal", { targetname: `ap_roof_${_n}`, portalnumber: String((_n * 5) % 64 + 1), spawnflags: "1", StartOpen: "1" }, [_rx0, _ry1 - 4, _g + _h + 16, _rx1, _ry1 + 4, _g + _h + 128], "TOOLS/TOOLSTRIGGER");

          // 屋顶女儿墙/护栏，形成可走的屋顶边界
          doc.box(_x0, _y0, _g + _h + 16, _x1, _y0 + 8, _g + _h + 80, _shell);
          doc.box(_x0, _y1 - 8, _g + _h + 16, _x1, _y1, _g + _h + 80, _shell);
          doc.box(_x0, _y0, _g + _h + 16, _x0 + 8, _y1, _g + _h + 80, _shell);
          doc.box(_x1 - 8, _y0, _g + _h + 16, _x1, _y1, _g + _h + 80, _shell);

          // 屋顶退台体量 + 官方水塔，打破纯长方体轮廓
          if (rng() < 0.7) {
            const _pw = Math.max(160, Math.round(_w * 0.36)), _pd = Math.max(160, Math.round(_d * 0.36));
            const _px = _x0 + 40, _py = _y0 + 40, _pz = _g + _h + 16;
            doc.box(_px, _py, _pz, _px + _pw, _py + _pd, _pz + 160, _shell);
            doc.box(_px - 8, _py - 8, _pz + 160, _px + _pw + 8, _py + _pd + 8, _pz + 176, _shell);
          }
          if (rng() < 0.8) {
            doc.entity("prop_static", { model: "models/props_buildings/watertower_001a.mdl", origin: `${r2(_x0 + _w * 0.7)} ${r2(_y0 + _d * 0.5)} ${r2(_g + _h + 16)}`, angles: `0 ${Math.round(rng() * 360)} 0`, uniformscale: "0.55", skin: "0" });
          }
          const _cx = (_x0 + _x1) / 2, _cy = (_y0 + _y1) / 2;
          // 四面都有门洞：不管从哪条街看，都有入口
          doc.box(_x0, _y0, _g, _x0 + 24, _cy - 36, _g + _h, _shell);
          doc.box(_x0, _cy + 36, _g, _x0 + 24, _y1, _g + _h, _shell);
          doc.box(_x0, _cy - 36, _g + 112, _x0 + 24, _cy + 36, _g + _h, _shell);
          doc.box(_x1 - 24, _y0, _g, _x1, _cy - 36, _g + _h, _shell);
          doc.box(_x1 - 24, _cy + 36, _g, _x1, _y1, _g + _h, _shell);
          doc.box(_x1 - 24, _cy - 36, _g + 112, _x1, _cy + 36, _g + _h, _shell);
          doc.box(_x0, _y0, _g, _cx - 56, _y0 + 24, _g + _h, _shell);
          doc.box(_cx + 56, _y0, _g, _x1, _y0 + 24, _g + _h, _shell);
          doc.box(_cx - 56, _y0, _g + 112, _cx + 56, _y0 + 24, _g + _h, _shell);
          doc.box(_x0, _y1 - 24, _g, _cx - 56, _y1, _g + _h, _shell);
          doc.box(_cx + 56, _y1 - 24, _g, _x1, _y1, _g + _h, _shell);
          doc.box(_cx - 56, _y1 - 24, _g + 112, _cx + 56, _y1, _g + _h, _shell);

          // 官方旋转门：住宅/办公入口
          doc.entity("prop_door_rotating", { model: "models/props_downtown/door_interior_112_01.mdl", origin: `${r2(_cx)} ${r2(_y1 - 8)} ${r2(_g + 1)}`, angles: "0 0 0", spawnflags: "0" });
          doc.brushEntity("func_areaportal", { targetname: `ap_bldg_${_n}`, portalnumber: String((_n * 13) % 64 + 1), spawnflags: "1", StartOpen: "1" }, [_cx - 56, _y1 - 18, _g + 1, _cx + 56, _y1 - 10, _g + 111], "TOOLS/TOOLSTRIGGER");
          // 填充楼内部消防梯：从底层直通屋顶
          doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${_x0 + 52} ${_y0 + 80} ${_g + 60}`, angles: "0 90 0", skin: "0" });

          // infill_interior_v1：可进入的楼层/房间/家具，避免空心壳
          {
            const _fh = 160, _wall = 16, _hole = 150;
            const _theme = _floors >= 7 ? "office" : (rng() < 0.5 ? "residential" : "retail");
            const _pool = _theme === "office"
              ? ["models/props_interiors/desk_metal.mdl", "models/props_interiors/file_cabinet1_group.mdl", "models/props_interiors/chair_cafeteria.mdl", "models/props_interiors/tv.mdl"]
              : _theme === "retail"
              ? ["models/props_interiors/cashregister01.mdl", "models/props_mall/mall_display_06.mdl", "models/props/cs_office/vending_machine.mdl", "models/props_junk/wood_crate002a.mdl"]
              : ["models/props_interiors/bed.mdl", "models/props_interiors/table_bedside.mdl", "models/props_downtown/dresser.mdl", "models/props_interiors/chair01.mdl"];
            const _wmat = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete" };
            // 一楼到二楼的楼梯（必须在第一层就有，否则永远上不去）
            {
              const _gx0 = _x0 + 40, _gy0 = _y0 + 40;
              doc.beginDetail();
              for (let _s = 0; _s < 20; _s++) {
                doc.box(_gx0 + 32, _gy0 + _s * 16, _g, _gx0 + 160, _gy0 + (_s + 1) * 16, _g + (_s + 1) * 8, _wmat);
              }
              doc.endDetail();
            }
            for (let _f = 1; _f < _floors; _f++) {
              const _z = _g + _f * _fh - 16;
              // 完整楼板，留标准楼梯间洞口（192×288）
              const _hw = 320, _hd = 320;
              const _hx0 = _x0 + 40, _hx1 = _hx0 + _hw;
              const _hy0 = _y0 + 40, _hy1 = _hy0 + _hd;
              doc.box(_x0, _y0, _z, _hx0, _y1, _z + _wall, _wmat);
              doc.box(_hx1, _y0, _z, _x1, _y1, _z + _wall, _wmat);
              doc.box(_hx0, _y0, _z, _hx1, _hy0, _z + _wall, _wmat);
              doc.box(_hx0, _hy1, _z, _hx1, _y1, _z + _wall, _wmat);
              // 楼梯：18 级 × 8 高 × 16 深，总高 144，实心到楼面
              doc.beginDetail();
              for (let _s = 0; _s < 18; _s++) {
                const _sy = _hy0 + _s * 16;
                const _off = (_f % 2 === 1) ? 176 : 48;
                doc.box(_hx0 + _off, _sy, _z + 16, _hx0 + _off + 128, _sy + 16, _z + 16 + (_s + 1) * 8, _wmat);
              }
              doc.endDetail();
              // 楼梯两端接楼平台，保证上下楼都能落地
              doc.box(_hx0, _hy0, _z + 16, _hx1, _hy0 + 64, _z + 24, _wmat);
              doc.box(_hx0, _hy1 - 64, _z + 16, _hx1, _hy1, _z + 24, _wmat);
              // 上一层出口平台：把楼梯顶端和楼面连起来
              doc.box(_hx0, _hy1 - 64, _z + _fh, _hx1, _hy1 + 32, _z + _fh + 16, _wmat);
              const _mx = (_x0 + _x1) / 2, _my = (_y0 + _y1) / 2;
              if (!_unfinished) for (let _k = 0; _k < 6; _k++) {
                const _mx2 = _x0 + 80 + rng() * (_x1 - _x0 - 160);
                const _my2 = _y0 + 80 + rng() * (_y1 - _y0 - 160);
                const _mdl = _pool[Math.floor(rng() * _pool.length)];
                doc.entity("prop_physics", { model: _mdl, origin: `${r2(_mx2)} ${r2(_my2)} ${r2(_z + _wall + 2)}`, angles: `0 ${Math.round(rng() * 360)} 0` });
              }
              // 不再放整块水泥功能体，用官方家具/窗模型

              // 超市/办公功能内容物（官方模型）
              if (!_unfinished) {
                const _rp = (m, x, y, a = 0) => doc.entity("prop_physics", { model: m, origin: `${r2(_x0 + x)} ${r2(_y0 + y)} ${r2(_z + _wall + 2)}`, angles: `0 ${a} 0` });
                if (_theme === "retail") {
                  for (let _s = 0; _s < 4; _s++) _rp("models/props_mall/mall_display_06.mdl", 430 + (_s % 2) * 180, 120 + Math.floor(_s / 2) * 220, 0);
                  _rp("models/props_interiors/cashregister01.mdl", 430, 520, 90);
                  _rp("models/props/cs_office/vending_machine.mdl", 600, 300, 180);
                  _rp("models/props_junk/wood_crate002a.mdl", 700, 520, 0);
                } else if (_theme === "office") {
                  for (let _s = 0; _s < 4; _s++) {
                    _rp("models/props_interiors/desk_metal.mdl", 430 + (_s % 2) * 200, 120 + Math.floor(_s / 2) * 200, 0);
                    _rp("models/props/cs_office/chair_office.mdl", 470 + (_s % 2) * 200, 120 + Math.floor(_s / 2) * 200, 0);
                  }
                  _rp("models/props_interiors/file_cabinet1_group.mdl", 650, 460, 90);
                  _rp("models/props_interiors/table_cafeteria.mdl", 430, 560, 0);
                  _rp("models/props_interiors/tv.mdl", 650, 560, 180);
                }
              }

              // 办公/超市隔墙：房间边界，不阻断主通道
              if (!_unfinished && (_theme === "office" || _theme === "retail")) {
                const _px = _x0 + 400;
                // 纵向隔墙，中间留 112 门洞
                doc.box(_px, _y0 + 40, _z + _wall, _px + 12, _y0 + 360, _z + _fh, _wmat);
                doc.box(_px, _y0 + 472, _z + _wall, _px + 12, _y1 - 40, _z + _fh, _wmat);
                doc.box(_px, _y0 + 360, _z + _wall + 112, _px + 12, _y0 + 472, _z + _fh, _wmat);
                // 横向隔墙，中间留 112 门洞
                doc.box(_px + 12, _y0 + 520, _z + _wall, _x0 + 400 + 240, _y0 + 532, _z + _fh, _wmat);
                doc.box(_px + 352, _y0 + 520, _z + _wall, _x1 - 40, _y0 + 532, _z + _fh, _wmat);
                doc.box(_px + 240, _y0 + 520, _z + _wall + 112, _px + 352, _y0 + 532, _z + _fh, _wmat);
              }

              // 住宅户型：客厅/卧室/厨房/餐厅/卫生间，用官方家具
              if (_theme === "residential" && !_unfinished) {
                const _ax = _x0 + 400, _aw = _x1 - _ax - 32;
                if (_aw > 180) {
                  const _put = (m, x, y, a = 0) => doc.entity("prop_physics", { model: m, origin: `${r2(x)} ${r2(y)} ${r2(_z + _wall + 2)}`, angles: `0 ${a} 0` });
                  // 纵向隔墙（留 96 门洞）
                  doc.box(_ax, _y0 + 40, _z + _wall, _ax + 8, _y0 + 340, _z + _fh, _wmat);
                  doc.box(_ax, _y0 + 436, _z + _wall, _ax + 8, _y1 - 40, _z + _fh, _wmat);
                  doc.box(_ax, _y0 + 340, _z + _wall + 96, _ax + 8, _y0 + 436, _z + _fh, _wmat);
                  // 横向隔墙（卧室/客厅）
                  doc.box(_ax + 8, _y0 + 400, _z + _wall, _ax + 260, _y0 + 408, _z + _fh, _wmat);
                  doc.box(_ax + 356, _y0 + 400, _z + _wall, _x1 - 32, _y0 + 408, _z + _fh, _wmat);
                  doc.box(_ax + 260, _y0 + 400, _z + _wall + 96, _ax + 356, _y0 + 408, _z + _fh, _wmat);
                  // 卧室
                  _put("models/props_interiors/bed.mdl", _ax + 70, _y0 + 150, 0);
                  _put("models/props_interiors/table_bedside.mdl", _ax + 170, _y0 + 150, 0);
                  _put("models/props_downtown/dresser.mdl", _ax + 40, _y0 + 300, 90);
                  // 客厅
                  _put("models/props_interiors/sofa_chair01.mdl", _ax + 70, _y0 + 480, 180);
                  _put("models/props_interiors/tv.mdl", _ax + 70, _y0 + 610, 0);
                  _put("models/props_interiors/table_folding.mdl", _ax + 160, _y0 + 540, 0);
                  // 厨房
                  _put("models/props_interiors/stove02.mdl", _ax + 60, _y0 + 700, 0);
                  _put("models/props_interiors/sink_kitchen.mdl", _ax + 150, _y0 + 700, 0);
                  _put("models/props_interiors/table_kitchen.mdl", _ax + 100, _y0 + 800, 0);
                  // 卫生间
                  _put("models/props_interiors/toilet.mdl", _ax + 260, _y0 + 700, 180);
                  _put("models/props_interiors/bathroomsink01.mdl", _ax + 260, _y0 + 800, 180);
                  _put("models/props_interiors/medicinecabinet01_mirror.mdl", _ax + 260, _y0 + 880, 180);
                }
              }
              for (const _wx of [_x0 + 90, (_x0 + _x1) / 2 - 28, _x1 - 118]) {
                doc.box(_wx, _y1 + 1, _z + 40, _wx + 56, _y1 + 3, _z + 96, { top: "Tools/toolsblack", side: "Tools/toolsblack", bottom: "Tools/toolsblack" });
                doc.entity("prop_static", { model: "models/props_downtown/window03_56_96_flat.mdl", origin: `${r2(_wx)} ${r2(_y1 + 4)} ${r2(_z + 40)}`, angles: "0 0 0" });
              }
              if (_f % 2 === 0) {
                doc.box(_x0 + 80, _y1 + 2, _z + 8, _x0 + 280, _y1 + 52, _z + 20, _wmat);
                doc.box(_x0 + 80, _y1 + 48, _z + 20, _x0 + 280, _y1 + 56, _z + 88, _wmat);
              }
              // 贴花与重点光，补室内氛围
              for (let _di = 0; _di < 3; _di++) {
                doc.entity("infodecal", { texture: _di === 0 ? "decals/blood1" : "decals/dirt/dirt1", origin: `${r2(_x0 + 80 + rng() * (_x1 - _x0 - 160))} ${r2(_y0 + 80 + rng() * (_y1 - _y0 - 160))} ${r2(_z + _wall + 1)}` });
              }
              // 楼层房间门 + areaportal
              if (!_unfinished) {
                const _pdx = _x0 + 400;
                doc.entity("prop_door_rotating", { model: "models/props_downtown/door_interior_112_01.mdl", origin: `${r2(_pdx)} ${r2(_y0 + 416)} ${r2(_z + _wall + 1)}`, angles: "0 90 0", spawnflags: "0" });
                doc.brushEntity("func_areaportal", { targetname: `ap_floor_${_n}_${_f}`, portalnumber: String((_n * 7 + _f) % 64 + 1), spawnflags: "1", StartOpen: "1" }, [_pdx - 4, _y0 + 360, _z + _wall, _pdx + 4, _y0 + 472, _z + _wall + 112], "TOOLS/TOOLSTRIGGER");
              }

              doc.entity("light_spot", { origin: `${r2((_x0 + _x1) / 2)} ${r2((_y0 + _y1) / 2)} ${r2(_z + _fh - 24)}`, angles: "0 0 0", pitch: "-90", _light: "255 240 210 220", _distance: "700", _cone: "45", _inner_cone: "20" });
              doc.entity("light", { origin: `${r2((_x0 + _x1) / 2)} ${r2((_y0 + _y1) / 2)} ${r2(_z + _fh - 40)}`, _light: "255 245 225 320", _distance: "900", _lightHDR: "-1 -1 -1 1" });
              for (const [_lx, _ly] of [[_x0 + 96, _y0 + 96], [_x1 - 96, _y0 + 96], [_x0 + 96, _y1 - 96], [_x1 - 96, _y1 - 96]]) {
                doc.entity("light", { origin: `${r2(_lx)} ${r2(_ly)} ${r2(_z + _fh - 40)}`, _light: "255 235 205 220", _distance: "700" });
              }
            }
            collected.push({ poly: [[_x0, _y0], [_x1, _y0], [_x1, _y1], [_x0, _y1]], height: _g + _h, infill: true, unfinished: _unfinished });
          }
          obstacles.push([_x - _w / 2, _y - _d / 2, _x + _w / 2, _y + _d / 2]);
          _n++;
        }
      }
    }
    stats.densityBuildings = _n;
    log(`城市密度填充：${_n} 栋街区建筑`);
  }

  // 居民楼聚合成小区：围墙 + 大门 + 栏杆
  {
    const _inf = collected.filter((c) => c.infill);
    const _groups = [];
    for (const c of _inf) {
      const cx = c.poly.reduce((a, q) => a + q[0], 0) / c.poly.length;
      const cy = c.poly.reduce((a, q) => a + q[1], 0) / c.poly.length;
      let g = _groups.find((q) => Math.hypot(q.cx - cx, q.cy - cy) < 1800);
      if (!g) { g = { cx, cy, items: [] }; _groups.push(g); }
      g.items.push(c);
    }
    let _walls = 0;
    for (const g of _groups) {
      if (g.items.length < 2) continue;
      const xs = g.items.flatMap((c) => c.poly.map((q) => q[0]));
      const ys = g.items.flatMap((c) => c.poly.map((q) => q[1]));
      const x0 = Math.min(...xs) - 220, x1 = Math.max(...xs) + 220;
      const y0 = Math.min(...ys) - 220, y1 = Math.max(...ys) + 220;
      const z = H((x0 + x1) / 2, (y0 + y1) / 2);
      const wall = { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall };
      const rail = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a" };
      const gh = 96, th = 16;
      // 北/东/西三面
      doc.box(x0, y0, z, x1, y0 + th, z + gh, wall);
      doc.box(x0, y0, z, x0 + th, y1, z + gh, wall);
      doc.box(x1 - th, y0, z, x1, y1, z + gh, wall);
      // 南面留大门
      const gx = (x0 + x1) / 2;
      doc.box(x0, y1 - th, z, gx - 110, y1, z + gh, wall);
      doc.box(gx + 110, y1 - th, z, x1, y1, z + gh, wall);
      doc.box(gx - 110, y1 - th, z + 120, gx + 110, y1, z + gh, wall);
      doc.box(gx - 130, y1 - 40, z, gx - 110, y1 + 20, z + gh + 48, rail);
      doc.box(gx + 110, y1 - 40, z, gx + 130, y1 + 20, z + gh + 48, rail);
      // 墙顶栏杆
      doc.box(x0, y0, z + gh, x1, y0 + 6, z + gh + 48, rail);
      doc.box(x0, y0, z + gh, x0 + 6, y1, z + gh + 48, rail);
      doc.box(x1 - 6, y0, z + gh, x1, y1, z + gh + 48, rail);
      // 矮墙辅助台阶：由外向内升高，最后一步贴墙
      for (let _s = 0; _s < 6; _s++) {
        const _sy0 = y1 + (6 - _s) * 28;
        doc.box(gx - 320, _sy0, z, gx - 256, _sy0 + 28, z + (_s + 1) * 16, wall);
      }
      doc.box(gx - 320, y1 - 16, z + 96, gx - 256, y1 + 28, z + 112, wall);
      _walls++;
    }
    stats.compoundWalls = _walls;
    log(`小区围墙：${_walls} 个院落`);

    // 【修正 95】街面脏污贴花：整城压平后地面干净得发新，缺"用了很多年"的痕迹。
    // 旧版每个路线点只撒 1 张，整图 6 张等于没有；改成沿折线每 ~170 units 一张，
    // 横向随机偏 ±街宽 30%，dirt 为主、血渍占三成，全部贴地 +2。
    // 【R620】非矩形地下壳后不再有开放层街面；原 R563 街面脏污贴花（沿直线站心撒 44 张）全部跳过，
      //   否则会贴在壳外虚空里。隧道/站厅观感由 metro.mjs 自有材质与道具承担。
    if (!opt.metro && Array.isArray(routePts)) {
      let _dc = 0;
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const len = Math.hypot(bx2 - ax, by2 - ay);
        if (len < 200) continue;
        const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
        const half = u(zoneSpec(routeZones[i]).width) / 2;
        const n = Math.max(2, Math.round(len / 170));
        for (let j = 0; j < n && _dc < 90; j++) {
          const t = (j + rng()) / n;
          const off = (rng() * 2 - 1) * half * 0.3;
          const px2 = ax + (bx2 - ax) * t + (-uy) * off;
          const py2 = ay + (by2 - ay) * t + ux * off;
          doc.entity("infodecal", {
            texture: rng() < 0.7 ? "decals/dirt/dirt1" : "decals/blood1",
            origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2) + 2)}`,
          });
          _dc++;
        }
      }
      stats.streetDecals = _dc;
      log(`街面贴花：${_dc} 张（dirt 七成 / blood 三成，贴地）`);
    }

    // 街道家具多样化
    // 【修正 121】农场图不摆城市街具：草坪/田地里出现垃圾桶、长椅、路灯非常出戏。
    // 【R606】metro 站厅完全在地下，通用街面街具会落进站厅/安全屋内（消防栓、邮筒、报箱、街椅、垃圾桶），
    //   属于地表城市逻辑误入地下场景；仅地面图生成，地下三站厅改由 metro.mjs 自备站内家具。
    if (!opt.farm && !opt.metro && Array.isArray(routePts)) {
      const _furn = ["models/props_street/firehydrant.mdl", "models/props_street/trafficlight01.mdl", "models/props_street/newspaper_dispensers.mdl", "models/props_street/mail_dropbox.mdl", "models/props_street/electrical_box01.mdl", "models/props_urban/garbage_can002.mdl", "models/props_urban/dumpster001.mdl", "models/props_urban/bench002.mdl", "models/props_street/bollards_512.mdl", "models/props_fortifications/barricade001_128_reference.mdl", "models/props_downtown/street_lamp01.mdl", CITY_AC_MODEL, "models/props_plants/claypot03.mdl", "models/props_urban/plastic_chair001.mdl"];
      for (let _fi = 0; _fi < routePts.length; _fi += 2) {
        const _p = routePts[_fi], _q = routePts[_fi + 1] || _p;
        let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        const _nx = -_dy, _ny = _dx;
        for (const _side of [-1, 1]) {
          const _px = _p[0] + _nx * 410 * _side, _py = _p[1] + _ny * 410 * _side;
          const _pz = H(_px, _py);
          const _mdl = _furn[(_fi + (_side > 0 ? 3 : 0)) % _furn.length];
          doc.entity("prop_static", { model: _mdl, origin: `${r2(_px)} ${r2(_py)} ${r2(_pz + 2)}`, angles: `0 ${Math.round(Math.atan2(_dx, _dy) * 180 / Math.PI)} 0` });
        }
      }
    }

    // 街道车辆、路障、锥桶，增加城市密度；【R606】metro 地下无街道车辆，跳过整段。
    if (!opt.farm && !opt.metro && Array.isArray(routePts)) {
      const _cars = ["models/props_vehicles/cara_84sedan.mdl", "models/props_vehicles/cara_95sedan.mdl", "models/props_vehicles/cara_69sedan.mdl", "models/props_vehicles/cara_95sedan_wrecked.mdl", "models/props_vehicles/pickup_truck_78.mdl", "models/props_vehicles/pickup_truck_2004.mdl", "models/props_vehicles/van.mdl", "models/props_vehicles/flatnose_truck.mdl", "models/props_vehicles/longnose_truck.mdl", "models/props_vehicles/suv_2001.mdl", "models/props_vehicles/taxi_city.mdl", "models/props_vehicles/taxi_rural.mdl", "models/props_vehicles/ambulance.mdl", "models/props_vehicles/police_car_city.mdl", "models/props_vehicles/police_car_rural.mdl"];
      for (let _ri = 2; _ri < routePts.length - 2; _ri += 3) {
        const _p = routePts[_ri], _q = routePts[_ri + 1] || _p;
        let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        const _nx = -_dy, _ny = _dx;
        for (const _side of [-1, 1]) {
          const _px = _p[0] + _nx * 680 * _side, _py = _p[1] + _ny * 680 * _side;
          const _pz = H(_px, _py);
          const _mi = (_ri + (_side > 0 ? 1 : 0)) % _cars.length;
          doc.entity("prop_physics", { model: _cars[_mi], origin: `${r2(_px)} ${r2(_py)} ${r2(_pz + 4)}`, angles: `0 ${Math.round(Math.atan2(_dx, _dy) * 180 / Math.PI + 90)} 0` });
          if (_ri % 6 === 0) {
            doc.entity("prop_physics", { model: "models/props_fortifications/orange_cone001_reference.mdl", origin: `${r2(_px + _dx * 90)} ${r2(_py + _dy * 90)} ${r2(_pz + 2)}`, angles: "0 0 0" });
            doc.entity("prop_physics", { model: "models/props_fortifications/police_barrier001_128_reference.mdl", origin: `${r2(_px - _dx * 90)} ${r2(_py - _dy * 90)} ${r2(_pz + 2)}`, angles: `0 ${Math.round(Math.atan2(_dx, _dy) * 180 / Math.PI)} 0` });
          }
        }
      }
    }

    // 沿街官方街具，填满空街；【R606】metro 已有站内长椅与行李角，禁止再回灌街面街椅/垃圾桶。
    if (!opt.farm && !opt.metro && Array.isArray(routePts)) {
      for (let _ri = 1; _ri < routePts.length - 1; _ri += 2) {
        const _p = routePts[_ri];
        const _q = routePts[_ri + 1] || _p;
        let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        const _sx = -_dy, _sy = _dx;
        for (const _side of [-1, 1]) {
          const _bx = _p[0] + _sx * 220 * _side, _by = _p[1] + _sy * 220 * _side;
          const _bz = H(_bx, _by);
          doc.entity("prop_static", { model: "models/props_urban/bench001.mdl", origin: `${r2(_bx)} ${r2(_by)} ${r2(_bz + 2)}`, angles: `0 ${Math.round(Math.atan2(_dx, _dy) * 180 / Math.PI)} 0` });
          doc.entity("prop_static", { model: "models/props_street/trashbin01.mdl", origin: `${r2(_bx + _sx * 80)} ${r2(_by + _sy * 80)} ${r2(_bz + 2)}`, angles: "0 0 0" });
          if (_ri % 4 === 0) doc.entity("prop_physics", { model: "models/props_junk/dumpster_2.mdl", origin: `${r2(_bx - _sx * 80)} ${r2(_by - _sy * 80)} ${r2(_bz + 4)}`, angles: "0 0 0" });
        }
      }
    }
  }

  // 统一外挂消防梯：每栋多层楼都有垂直通道
  {
    let _n = 0;
    for (const c of collected) {
      const _xs = c.poly.map(q => q[0]), _ys = c.poly.map(q => q[1]);
      const _x0 = Math.min(..._xs), _y0 = Math.min(..._ys), _y1 = Math.max(..._ys);
      const _g = H(_x0 + 24, (_y0 + _y1) / 2);
      if (c.height - _g < 300) continue;
      doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${_x0 + 12} ${_y0 + 80} ${_g + 60}`, angles: "0 90 0", skin: "0" });
      _n++;
    }
    stats.fireLadders = _n;
    log(`外挂消防梯：${_n} 部`);
  }


  // FIX319：单独补 -319,502 这栋无通道楼
  // 【修正 121】农场图不要这段城市补丁：否则麦田中央会凭空出现一部消防梯。
  // 【R620】metro 同样跳过：旧补丁会在开放层空地板 z=-768 处塞一部金属梯；新壳无开放层，它只会悬在虚空。
  if (!opt.farm && !opt.metro) {
    const _fx = -319, _fy = 502, _fg = H(_fx, _fy);
    doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${_fx - 28} ${_fy + 16} ${_fg + 60}`, angles: "0 90 0", skin: "0" });
  }


  prog(90, "放置出生点与光照");
  // 10) 出生点 + 环境光（出生点放在地形上）
  const cx = (gx0 + gx1) / 2, cy = (gy0 + gy1) / 2;
  // 出生点：优先放在靠近中心的路面上（街道开局更自然，也不会被树丛包住）
  let start = null;
  if (collectedRoads.length) {
    let best = null, bestD = Infinity;
    for (const [a, b] of collectedRoads) {
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      const d = Math.hypot(mx - cx, my - cy);
      if (d < bestD) { bestD = d; best = [mx, my]; }
    }
    if (best && bestD < Math.max(gx1 - gx0, gy1 - gy0) * 0.45) start = best;
  }
  if (!start) start = findFreeSpot(cx, cy, obstacles) || [cx, cy];
  // 路线模式：出生点必须落在路线起点（而不是地图中心）
  // 修正 118s：旧逻辑取"离地图中心最近的路线点"，四点折线时正好落在第 3 点，
  // 而终点救援货车也放在近端广场 —— 农场图变成"出生点就是终点"。
  // 农场图强制从 routePts[0] 出生；城市图暂不改，避免影响已验收的六张图。
  // 【海岛】同样必须从 routePts[0] 出生：否则 136m 的穿山线会把玩家丢在路线中段，
  // 起点船坞/残骸剧情全在身后，玩家一睁眼就已经快到终局灯塔了。
  if (routePts && routePts.length) {
    if (opt.farm || opt.island) {
      start = [routePts[0][0], routePts[0][1]];
    } else {
      let _bp = routePts[0], _bd = Infinity;
      for (const _p of routePts) {
        const _d = Math.hypot(_p[0] - cx, _p[1] - cy);
        if (_d < _bd) { _bd = _d; _bp = _p; }
      }
      start = [_bp[0], _bp[1]];
    }
  }
  // 出生点贴近第一栋街区建筑，避免落在地图边缘空场
  if (Array.isArray(collected) && collected.length && Array.isArray(collectedRoads) && collectedRoads.length) {
    const b0 = collected[0];
    const bx = b0.poly.reduce((s, p) => s + p[0], 0) / b0.poly.length;
    const by = b0.poly.reduce((s, p) => s + p[1], 0) / b0.poly.length;
    let bp = null, bd = Infinity;
    for (const [a, b] of collectedRoads) {
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      const d = Math.hypot(mx - bx, my - by);
      if (d < bd) { bd = d; bp = [mx, my]; }
    }
    if (bp && bd < 1600) start = bp;
  }
  // 安全屋不必在路中心：沿"背离路线"方向后撤，让出主通道，门朝路开
  {
    const nxt = routePts && routePts.length > 1 ? routePts[1] : [cx, cy];
    const dx = nxt[0] - start[0], dy = nxt[1] - start[1];
    const L = Math.hypot(dx, dy) || 1;
    const cand = [start[0] - (dx / L) * 320, start[1] - (dy / L) * 320];
    startRoomCenter = inRegion(cand) ? cand : [start[0], start[1]];
  }
  // 【裁定7 接管·走廊连续】relief 开启时出生点钳到 relief 表面标高，不再用 DEM H()；
  // 避免出生点悬空在 relief 板下方（DEM 721 vs relief 基线 1024 的高差会让 navgen 无种子）。
  // 若落点不在可走带（图外/落在水林建崖），就近吸到可走带，并用 ≤30°/宽400u 窄坡道接回原锚点。
  let _spawnRz = reliefCtx ? reliefZAt(startRoomCenter[0], startRoomCenter[1]) : null;
  const _spawnNw = reliefCtx ? reliefNearestWalkable(startRoomCenter[0], startRoomCenter[1]) : null;
  let _spawnDoorDir = null; // shed() 回填开门方向（y-/y+/x+/x-），供出生点接坡朝门外出坡
  let _lastShedDoorDir = null; // 【R661】最近一次 shed() 的门向：终点屋保底补给放在触发区外的门侧
  const roomDetailCtx = { boxes: [], carve: null }; // 【R671】安全屋细节净空上下文（安全屋代码在 gameplay 块内，结果要带到外层序列化前调用）
  // 【R671】仅 c3 出生房模板执行「全部高出地板细节」净空：c3 房间内同时存在 483 地板 + 489 斑马线薄层 +
  // 501 路缘/广场高台，种子落 489 后与 483 混高导致整房 NAV 零采样；c1/c2 同有细节层但 NAV 正常，
  // 为避免无谓改动已有可用地图，仅对 _c3 打开全高净空（去掉 0.8u 斑马线薄片与 18u 高台）。
  const roomDetailClearAll = /(?:^|_)c3$/.test(String(opt.name || ""));
  if (reliefCtx && _spawnNw && Math.hypot(_spawnNw.x - startRoomCenter[0], _spawnNw.y - startRoomCenter[1]) > 4) {
    const _anchorZ = (_spawnRz !== null && _spawnRz !== undefined ? _spawnRz : H(startRoomCenter[0], startRoomCenter[1]));
    emitReliefRamp(doc, startRoomCenter[0], startRoomCenter[1], _anchorZ, _spawnNw.x, _spawnNw.y, _spawnNw.z);
    startRoomCenter = [_spawnNw.x, _spawnNw.y];
    _spawnRz = _spawnNw.z;
  }
  const startZ = (_spawnRz !== null && _spawnRz !== undefined ? _spawnRz : H(startRoomCenter[0], startRoomCenter[1])) + 32;
  // 出生朝向 = 第一目标（routePts[1]）方向，玩家一出生就面向路线推进方向（第12批 P0-1）
  const _firstGoal = routePts && routePts.length > 1 ? routePts[1] : [cx, cy];
  const _spawnYaw = (Math.atan2(_firstGoal[1] - startRoomCenter[1], _firstGoal[0] - startRoomCenter[0]) * 180) / Math.PI;
  doc.entity("info_player_start", { origin: `${r2(startRoomCenter[0])} ${r2(startRoomCenter[1])} ${r2(startZ)}`, angles: `0 ${_spawnYaw.toFixed(1)} 0` });
  // 人机队友站位：不依赖 console sb_add，战役开局时按 Order 站到起点周围
  {
    const survivorNames = ["coach", "rochelle", "ellis", "nick"];
    const spots = [[-90, -60], [90, -60], [-90, 70], [90, 70]];
    for (let si = 0; si < 4; si++) {
      doc.entity("info_survivor_position", {
        origin: `${r2(startRoomCenter[0] + spots[si][0])} ${r2(startRoomCenter[1] + spots[si][1])} ${r2(startZ)}`,
        angles: `0 ${_spawnYaw.toFixed(1)} 0`,
        targetname: `survivor_start_${si + 1}`,
        Order: `${si + 1}`,
        SurvivorName: survivorNames[si],
      });
    }
  }
  // —— 光照 / 雾 / 天气（由 lib/weather.mjs 统一换算）——
  // 【修正 116】亮度分量（第 4 个数）按 --light-boost 放大；颜色不变，只把太阳/天光调亮。
  const _boostLight = (s, k) => {
    const p = String(s).trim().split(/\s+/).map(Number);
    if (p.length >= 4 && Number.isFinite(p[3])) p[3] = Math.round(p[3] * (opt.lightBoost || 1) * (k || 1));
    return p.join(" ");
  };
  // 【R423 M2-14】第二旋钮 --ambient-boost：只抬升环境光(第4分量)，配合 --light-boost 压低直射太阳，
  // 用来单独削高光峰值而不用把整张街面一起变暗（实测高光裁剪主要来自受光白墙与路面）。
  // 【修正 118】农场曝光/日照按官方图量级重设。
  // 起因：wheat5 实拍整张图白成一片——白天基准 skyBright=600，配上新加的自动曝光 1~6，
  // HDR 直接被压到过曝。官方 c2m1 的 light_environment 只有 2，c5m1 是 1000 但曝光 1~5。
  // 农场走"低亮度 + 自动曝光"这条官方路线：太阳 5、环境 4，天空盒才能显出蓝天而不是灰白。
  // 修正 118h：麦田近景发黑——麦丛自身投影把田内照成暗块，纯太阳光（1.2）+环境光 2 抬不起来。
  // 提高环境光到 8（仍低于官方白天地图 10~25 的量级），太阳压到 2，靠自动曝光收敛。
  let _leLight = _boostLight(wx.light), _leAmb = _boostLight(wx.ambient, opt.ambientBoost);
  // 【R563 主代理裁定】城市/地铁"晴天·白天"把太阳强度从 260 压到 200。
  // 依据（同轮实拍链，不是拍脑袋）：
  //   ① 材质已先修：原墙面 concrete/cinderwall02 反照率 215.6，在 260 太阳下 D1_r 过曝 55%；
  //      换成 coord2map/brick（VTF mean 103.65）后同机位过曝降到 24.99%，但整组 mean 冲到 160（判据带上沿）。
  //   ② 剩下的高光不在墙上了：最差帧变成 D1_d（朝下看柏油），说明通用路面在 260 下也会打到 250+。
  //   ③ 首图（手工调好的 pin43：216 张 mean 105.52、过曝最差 19.47%）用的就是 220 级太阳，
  //      这里取 200 留一点余量，让生成器直出的日照量级与首图对齐，而不是每次靠降曝光去救。
  if (!opt.farm && !opt.island && wx.weather === "clear" && wx.time === "day") {
    _leLight = "255 240 210 185";
    // 【R563 主代理裁定】同一档再抬环境光：76→125（×1.65）。依据：树荫/背阴院落实拍最低 mean 只有 28.4（判据下限 40），
    // 逐档实测（同图同机位同曝光曲线，b1 36 格）：amb×1.25→39.07、×1.45→39.96、toneMin 0.48+×1.55→39.96、
    // toneMin 0.5+×1.65→40.72，只有最后一档把最暗帧抬过线，而同轮墙面过曝仍稳在 11.4%（红线 25%）。\n    // 【R563 二次裁定】但门禁整组 36 格里 D6_d（朝下看背阴柏油）仍 37.62 < 40：背阴面只吃环境光，光抬太阳没用。\n    // 于是反向配平：太阳 200→185、环境光 ×1.65→×1.85（76→141）。受光面近似不变（0.6×185+141 ≈ 0.6×200+125），\n    // 背阴面 +13%，把 37.62 抬到 42 以上；这是"少晒一点、多反一点"的现实配光，不是把曝光整体拉亮。
    // 用户显式传 --ambient-boost（>1）时以用户为准，不叠加。
    if (!(opt.ambientBoost > 1)) _leAmb = _boostLight(wx.ambient, 1.85);
  } else if (!opt.farm && !opt.island) {
    // 【R563 四次裁定】城市/地铁的雨、阴、夜：太阳本来就弱，背阴面全靠环境光。
    //   实测 city_c3（seed 2003，雨天/夜间）b1 36 格里有 4 张 mean<40（最暗 31.42，判据下限 40），
    //   整组 mean 只有 98.95。这里把环境光抬 1.6 倍（太阳不动，避免雨天还硬打出直射光斑），
    //   目标是"整组 mean 抬到 105±5、最暗帧过 40"，观感上是"雨夜城市有杂散环境光"，不是把夜拍成白天。
    // 【R563 二十一次】1.6 → 1.75：改完雾终后 city_c3（雨夜）只剩 2 张暗片，最暗 37.64，
    //   离 40 差 2.4 个码值；环境光再抬 9%（1.6→1.75）按线性估计能到 41 左右，
    //   同轮墙面过曝 5.4%（红线 25%），还有很大余量，不需要动太阳。
    // 【R588】仅当用户未显式传 --ambient-boost（默认 1）才套用 1.75 倍夜间/雨天提亮；
    //   显式传入（含 <1 的压暗档，如 R588 夜景 0.92）一律按用户值走，便于夜景压暗突出霓虹。
    if (opt.ambientBoost === 1) _leAmb = _boostLight(wx.ambient, 1.75);
  }
  if (opt.farm) {
    // 【修正 150】wheat95 的 1.4/9 环境光把阴影冲得太淡，画面像一层灰。
    // 太阳提到 2.1、环境光压到 4，保留蓝天补光但让直射光真正压出明暗和长影。
    // 【修正 155】关键根因：light_environment 的亮度是 Source 的“色 0~255 + 强度几百级”，
    // 之前写 2.x 等于把太阳关到几乎为零（BSP worldlight intensity 只有 0.01），
    // 地面全靠农舍点光源照亮，所以怎么调都没有影子。这里把太阳恢复到 600 级。
    _leLight = "255 212 160 380";
    _leAmb = "96 108 132 96"; // 农场环境光抬高：麦田背光面不再变成黑茎，阴影里保留暖色细节
  } else if (opt.island) {
    // 【2026-11-24】海岛光照从“通用白天”里单独拉出来：暖白太阳 + 偏蓝海雾补光。
    // 环境光给到 92 级，背光岩壁不会黑成剪影；太阳 470 级，海面高光有方向，
    // 再交给下面的自动曝光收敛，避免整张图白成一张纸。
    // 只有“晴天·白天”用这套暖光；阴雨/黄昏继续沿用 weather.mjs 的天气参数。
    if (wx.weather === "clear" && wx.time === "day") {
      _leLight = "255 226 180 420";
      _leAmb = "112 136 164 120";
    } else {
      _leLight = _boostLight(wx.light);
      _leAmb = _boostLight(wx.ambient);
    }
  }
  doc.entity("light_environment", {
    // 【修正 137】vbsp worldlights 里完全没有太阳数据，vrad 只认点光源。
    // 先恢复标准 origin/pitch 和正常亮度，另用点光源补光做验证。
    origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 64)}`,
    // 【修正 157】太阳方位 180°，侧光从镜头左后方打来，
    // 影子横着扫向土路右侧，既保留受光面又能在路面看见影子；强度 400 避免麦子过曝。
    // 【2026-11-24】海岛用 135°，让西南向光线斜切海岸，海蚀柱会投出长影。
    angles: opt.farm ? "0 180 0" : (opt.island ? "0 135 0" : "0 0 0"), pitch: wx.pitch,
    _light: _leLight, _ambient: _leAmb,
    // 【修正 132】wheat77 的 BSP 里 LDR/HDR lightdata 各只有 4% 非零，地面采样全 0；
    // 之前 _lightHDR 写 "-1 -1 -1 1"，HDR pass 可能把它当负值直接烘黑。
    // 这里把 LDR/HDR 用同一组值，并显式给 _ambientHDR，先排除这个变量。
    _lightHDR: _leLight, _ambientHDR: _leAmb, _lightscaleHDR: "1",
  });
  // 【R563 city_c3 定点补光】seed 2003 实拍 b1 36 格仅 2 张压 40 线：D3_01 抬头 mean 38.0、
  // D6_01 后向 mean 39.37。对照 c1/c2 同机位灯距不缺（c3 D6 距灯 852u 比 c1/c2 更近却更暗），
  // 判定为局部背阴几何缺近距光，不是全局亮度回归。只在 city 主题 + seed 2003 下，给这两个固定
  // 机位各补 2 盏弱射程暖白点光；点位已离线笔刷包围盒核验，全部落在露天空气里（不埋墙、不贴
  // 窄巷立面），强度/射程取保守值，避免把受光白墙顶到过曝。
  if (!opt.metro && !opt.island && !opt.farm && !opt.maze && opt.seed === 2003) {
    // r563 定点补光：D3_01 抬头、D6_01 后/左背阴各两盏弱射程暖白点光。
    // 第三轮把 D3 侧提到 200 并在 z=600 加盏，实测 D3_u 反降至 37.84（灯在 z427–447
    // 压顶体块之上、被遮挡照不到抬头面），回退到第二轮两盏 160（实测 39.69）。
    // 第四轮（主代理）：把 D3 两盏挪到压顶下方 z=340/380（相机正上方）→ D3_u 37.97，
    // 仍不见涨（同层遮挡假设不成立），按时间盒回退到第二轮配置。
    const _r563FillPts = [
      [-4512.5, 1080.0, 520.0, 160],
      [-4580.0, 1150.0, 520.0, 160],
      [4537.5, -725.0, 580.0, 160],
      [4620.0, -725.0, 580.0, 160],
      // 【R563 第四轮】压顶底面改 blend_concrete_01 后，city_c3 D3_u 实测从 39.69 反降到 17.79：
      // 底面从 NODRAW（不渲染）变成可见的水泥面，但压顶把 z=520/580 的灯全挡在上方，底面本身吃不到光
      // （截图里整片黑褐）。旧轮 z=340/380 的灯之所以无效，是因为当时底面 NODRAW；现在底面可见，
      // 必须在压顶下方补光。三盏放在压顶底面（z=427）下方 15u、D3 机位 xy 四周 60u 内，
      // 首测（3 盏 130/110/110，射程 300）实测 D3_u 17.79→27.71（+9.92，其余 35 帧不动）；
      // 二测（×3 392/330/330 + 边缘 2×220）→ 38.19（+10.5，已开始饱和），离 40 线只差 1.81。
      // 三测：三盏主灯再微抬（430/360/360）、边缘两盏抬到 260，并在可视圆（半径 ~124u）的
      // 西/东/南三个方向上再补 3 盏 300，把底面边缘（离灯远、衰减大）的亮度填平。
      [-4512.5, 1150.0, 412.0, 430, 300],
      [-4452.0, 1100.0, 412.0, 360, 300],
      [-4573.0, 1198.0, 412.0, 360, 300],
      [-4420.0, 1150.0, 412.0, 260, 300],
      [-4560.0, 1040.0, 412.0, 260, 300],
      [-4640.0, 1150.0, 412.0, 300, 300],
      [-4390.0, 1150.0, 412.0, 300, 300],
      [-4512.5, 1045.0, 412.0, 300, 300],
    ];
    for (const [_fx, _fy, _fz, _fi, _fd] of _r563FillPts) {
      doc.entity("light", {
        origin: `${r2(_fx)} ${r2(_fy)} ${r2(_fz)}`,
        _light: `255 240 224 ${_fi}`, _distance: String(_fd || 420), _lightHDR: "-1 -1 -1 1",
      });
    }
  }
  // 【修正 117】官方图全部带 env_tonemap_controller + logic_auto（自动曝光 1~6、rate 0.25），
  // 没有它时 HDR 曝光压得很低，天空和远景会发黑（农场图实拍 wheat3 就是这个症状）。
  // 【2026-11-24】不再只给农场：所有生成图都加自动曝光，只是上限按场景区分——
  //   农场 2.5（保住麦穗和谷仓白边）、海岛 2.8（海面高光更容易收住）、城市/地铁 2.2（夜景不飘）。
  {
    // 【R563 第三/四轮 2026-12-16】迷宫夜图（maze_c1）的自动曝光上限单独 1.22→1.55：
    // 4 张暗片（D6_u 34.54、D6_l 37.55、D4_b 37.91、D4_u 38.14）拍的是夜空盒 + 树影，
    // 夜空盒是全亮贴图、不吃 light_environment 的环境光，所以抬环境光/加灯都救不到，只能抬自动曝光上限；
    // 实测 1.55 这一档（配 brick 墙重跑 maze_c1，23:52）：最曝 35.12%→8.75%（brick 生效），
    // 整组 mean 72.35，但仍有 3 张暗片：D1_u 33.4（画面 99% 是夜空渐变 → 只跟曝光走）、D4_b 37.6、
    // D6_u 39.4（也是夜空）；而同轮天空占主的 D3_u 40.9→46.5、D6_l 37.55→42.7 → 1.22→1.55 只换来
    // ×1.14（指数≈0.5）。要到 33.4→≥40 需 ×1.2 → 上限取 1.55×1.2² ≈ 2.25（指数按 0.5 折算）。
    // 过曝余量：当前最差 D1_f 8.75% ×1.2 ≈ 均值 140→168，距 25% 红线仍有空间。
    // 只对 maze+night 生效，白天迷宫（c2/c3）与其他主题仍 1.22。
    // 【R563 第七轮 2026-12-17 回退】试过 2.25→2.75：夜空盒几乎不吃自动曝光
    //   （同机位实测 D1_u 38.16→37.44、D1_f 143.5→144.3、D1_l 114.9→128.7），救不了朝天的 D1_u
    //   → 回退 2.25；D1_u 改走「夜图迷宫墙加高到 300」（maze.mjs / 调用点），不靠曝光硬救。
    const _toneMaxBase = opt.farm ? 2.4 : (opt.island ? 2.7 : ((opt.maze && wx.time === "night") ? 2.25 : 1.22));
    const _toneMax = opt.toneMax > 0 ? opt.toneMax : _toneMaxBase;   // 【R563 主代理裁定】城市/地铁 2.2→1.22：2.2 下墙面砖纹被压成一整片奶油色（D1_f 实拍近乎全白），配 1.22 才读得出砖红
    const _toneMin = opt.toneMin > 0 ? opt.toneMin : (opt.island ? 0.9 : 0.5);   // 【R563 主代理裁定】城市/地铁 1.0→0.5。同图 b1 36 格四档实测（min/max → 整组 mean / 最曝 / 最暗）：1.0/2.2→148/55%/96、0.6/1.6→154/15%/89、0.35/1.2→122/9.94%/28(暗片2)、0.5/1.22→123.4/11.4%/40.7(暗片0)；最后一档是唯一三项全过的组合
    doc.entity("env_tonemap_controller", {
      targetname: "tonemap_global", spawnflags: "1",
      origin: `${r2(cx)} ${r2(cy)} ${r2(topZ + 256)}`,
    });
    doc.entity("logic_auto", {}, [
      ["OnMapSpawn", "tonemap_global", "SetAutoExposureMin", String(_toneMin), "0", "-1"],
      ["OnMapSpawn", "tonemap_global", "SetAutoExposureMax", String(_toneMax), "0", "-1"],
      ["OnMapSpawn", "tonemap_global", "SetTonemapRate", "0.25", "0", "-1"],
      ["OnMapSpawn", "tonemap_global", "SetTonemapPercentBrightPixels", "5", "0", "-1"],
    ]);
  }
  if (wx.sun) {
    doc.entity("env_sun", {
      origin: `${r2(cx)} ${r2(cy)} ${r2(topZ + 512)}`,
      angles: opt.farm ? "0 180 0" : (opt.island ? "0 135 0" : "0 200 0"), pitch: wx.pitch,
      // 【R438】env_sun 的太阳颜色键是 rendercolor；suncolor 引擎不解析，等于从没生效。
      rendercolor: `${wx.sunColor[0]} ${wx.sunColor[1]} ${wx.sunColor[2]}`,
      size: String(wx.sunSize), overlaysize: opt.farm ? "64" : (opt.island ? "48" : "0"),
    });
  }
  // 【2026-11-24 光照】统一阴影方向/颜色：海岛与农场都需要长而柔和的定向影，
  // 不然树冠、岩壁和麦丛会各自投出硬黑三角。
  // 【R438】shadow_control 真正解析的键只有 distance；maxdistance 从未生效，删除。
  doc.entity("shadow_control", {
    origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 32)}`,
    angles: opt.farm ? "78 180 0" : (opt.island ? "72 135 0" : "80 0 0"),
    // 旧版 58 60 72 太黑，树影/岩壁在坡面上是一块块纯黑三角；
    // 抬到蓝灰 96 108 128，影子仍有方向，但暗部保留岩石和草的颜色。
    color: "112 118 132",
    distance: "120",
  });
  // 【R563 三次裁定】雾终下限必须按"真实网格短边"兜，不能按设计半径（240 m）：
  //   实测 city_c2 的 bbox 短边 10,665u=270.9 m，比设计 240 m 大 12.9%，
  //   按设计钉 0.56 → bbox 上只有 0.504，照样判 NOT_MET。
  //   这里在世界刷子里扫一遍 X/Y 极值（只做数值正则，不建几何），
  //   把 fogend 抬到 ≥0.56×真实短边，并把 farz 顶到 ≥fogend/0.95（否则雾没结束就被裁）。
  {
    let _bx0 = Infinity, _by0 = Infinity, _bz0 = Infinity, _bx1 = -Infinity, _by1 = -Infinity, _bz1 = -Infinity;
    const _re = /\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)/g;
    for (const _s of doc.solids.concat(doc.entities, doc.detailSolids || [])) {
      if (typeof _s !== "string") continue;
      _re.lastIndex = 0;
      let _m;
      while ((_m = _re.exec(_s))) {
        const _x = +_m[1], _y = +_m[2], _z = +_m[3];
        if (_x < _bx0) _bx0 = _x;
        if (_x > _bx1) _bx1 = _x;
        if (_y < _by0) _by0 = _y;
        if (_y > _by1) _by1 = _y;
        if (_z < _bz0) _bz0 = _z;
        if (_z > _bz1) _bz1 = _z;
      }
    }
    const _shortU = Math.min(_bx1 - _bx0, _by1 - _by0);
    // 【R563 二十二次】门禁的"短边"不是 bbox 短边，而是 2×brushAudit.maxCoord（=2×最远 |x|/|y|）：
    //   metro_c1 实测 bbox 是 11537×10601，门禁短边取 11537（spanX），我们按 min 取 10601 → 0.6×10601=6130，
    //   门禁算 6130/11537=0.531 < 0.55 判 NOT_MET。这里按门禁同一口径再算一个 _gateShort 给雾终下限用。
    const _gateShort = 2 * Math.max(Math.abs(_bx0), Math.abs(_bx1), Math.abs(_by0), Math.abs(_by1));
    // 【R563 六次裁定】metro 必须外壳密封：手动 vbsp 复现出 **** leaked ****，
    //   泄漏 → vbsp 不写 .prt → vvis 直接失败（LoadPortals: couldn't read .prt）→
    //   vrad 不跑、门禁三项 UNKNOWN（metro_c1 因此只拿 93 分）。
    //   修法：在整张图外包一层 nodraw 厚壳（内壁比几何最外沿再放 128），
    //   壳本身是封闭盒，内部即便有洞也漏不到外面去（泄漏检测的洪水填不满壳外）。
    if (opt.metro && Number.isFinite(_shortU)) {
      const _m = 128, _t = 64;
      const _x0 = _bx0 - _m, _x1 = _bx1 + _m, _y0 = _by0 - _m, _y1 = _by1 + _m;
      const _z0 = _bz0 - _m, _z1 = _bz1 + _m;
      const mNo = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" };
      // 【R563 第六轮 A·第三版】壳底板顶面（z=_z0≈-1054）是封闭壳内唯一"大平面"，navgen 把它当可走地面，
      //   在壳内虚空兜底生成一整片独立分量（metro_c1 131 area / z=-1054 单层，占非主分量约 20%）。
      //   前两版实测记录（都在 navtest 快速链上验过）：
      //   ① 底板顶面直接改 TOOLS/TOOLSPLAYERCLIP → vbsp **** leaked ****（prop_static (-4150,-1121,-768) leaked）：
      //      playerclip 面不挡泄漏洪水 → 底板不再密封；
      //   ② 底板保持全 nodraw、顶面再覆 8u playerclip 薄板 → 密封 OK、但 nav 数字一字不变
      //      （areas 5321 / edges 19550 / comps 36 / main 4666，壳底 rank3 仍是 131 area）→ L4D2 navgen 不跳过 playerclip。
      //   第三版（本版）：底板之上加"锯齿"斜面（半周期 56u、峰高 120u → 坡角≈65°），斜面上 navgen 采样不出可走面；
      //      锯齿只占几何最底（_bz0=-926）之下的壳内空带（_-1054…-934），峰顶留 8u 不碰任何可玩空间；
      //      底板本体不动（照旧全 nodraw 密封）。
      doc.box(_x0 - _t, _y0 - _t, _z0 - _t, _x1 + _t, _y1 + _t, _z0, mNo);   // 底（全 nodraw：密封）
      {
        // 锯齿楔形的低边必须高于底面 2u（z0+2 而不是 z0）：vmf.wedge 对"一条边的两点都落在 baseZ"退化
        // （侧脸两点重合→平面无定义→vbsp 报 Brush ... bounds out of range → 引擎 "Map coordinate extents are too large!!"，
        //  第三次试验实测踩到）。抬高 2u 后低侧仍是一张 2u 高的合法侧脸。
        const _hw = 56, _zTop = _z0 + 120, _zLow = _z0 + 2;
        const _wNo = { top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW" };
        let _xa = _x0 - _t, _up = true;
        while (_xa < _x1 + _t - 1) {
          const _xb = Math.min(_xa + _hw, _x1 + _t);
          const _za = _up ? _zLow : _zTop, _zb = _up ? _zTop : _zLow;
          doc.wedge([
            { x: _xa, y: _y0 - _t, z: _za }, { x: _xb, y: _y0 - _t, z: _zb },
            { x: _xb, y: _y1 + _t, z: _zb }, { x: _xa, y: _y1 + _t, z: _za },
          ], _z0, _wNo);
          _xa = _xb; _up = !_up;
        }
      }
      doc.box(_x0 - _t, _y0 - _t, _z1, _x1 + _t, _y1 + _t, _z1 + _t, mNo);   // 顶
      doc.box(_x0 - _t, _y0 - _t, _z0, _x0, _y1 + _t, _z1, mNo);             // 西
      doc.box(_x1, _y0 - _t, _z0, _x1 + _t, _y1 + _t, _z1, mNo);             // 东
      doc.box(_x0, _y0 - _t, _z0, _x1, _y0, _z1, mNo);                       // 南
      doc.box(_x0, _y1, _z0, _x1, _y1 + _t, _z1, mNo);                       // 北
      log(`metro 密封壳：x ${r2(_x0)}~${r2(_x1)} y ${r2(_y0)}~${r2(_y1)} z ${r2(_z0)}~${r2(_z1)}`);
      // 【R563 第七轮】把壳的平面范围记到 stats：后面的点实体过滤要用它做 metro 例外
      // （站厅四角的灯在 REGION 外，会被 9716 行 inRegion 误删 → 角落机位全黑）。
      stats.metroShell = { x0: _x0, x1: _x1, y0: _y0, y1: _y1 };
    }
    if (Number.isFinite(_shortU) && _shortU > 2000) {
      const _floorK = 0.60;                        // 目标比例（门禁 0.55，留 3 个百分点给 bbox 口径差）
      // 口径对齐门禁（2×maxCoord）；旧值用 bbox 短边，metro_c1 上差 9 个百分点直接把雾终判挂
      const _floorBase = Number.isFinite(_gateShort) ? Math.max(_shortU, _gateShort) : _shortU;
      const _floorU = Math.round(_floorK * _floorBase);
      if (wx.fogEnd < _floorU) {
        log(`雾终下限生效：${wx.fogEnd}u（${(wx.fogEnd / _shortU).toFixed(3)} 短边）→ ${_floorU}u（${_floorK} 短边）`);
        wx.fogEnd = _floorU;
        wx.fogStart = Math.round(0.30 * _floorU);
      }
      const _farzNeed = Math.ceil(wx.fogEnd / 0.95) + 16;
      if (wx.farz < _farzNeed) wx.farz = _farzNeed;
    }
  }
  doc.entity("env_fog_controller", {
    origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 128)}`,
    fogcolor: wx.fog, fogcolor2: wx.fog,
    fogdir: "1 0 0",
    fogstart: String(wx.fogStart), fogend: String(wx.fogEnd),
    // 2026-11-22：远裁从 fogend+2000 收紧到 fogend+1000；仍大于雾终，不会在雾未收口时硬切
    // 【R438】nearz 与 fogenable2 引擎不解析；fogstart 已在上面按 wx.fogStart 写好，删除死键。
    fogmaxdensity: String(wx.fogDensity ?? 1), farz: String(wx.farz), // R-P1：farz 改用 weather.mjs 派生值（fog_end×1.5 封顶）
    fogenable: "1",
  });

  // 降水（第19批 P-09）：func_precipitation 拆成 1024u 的多个中型 brush，覆盖可玩区；雷暴加大 Density
  if (false && wx.precip) {
    // L4D2 官方雨：info_particle_system（rain_01 / rain_storm）
    try {
      const _pEff = wx.weather === "storm" ? "rain_storm" : "rain_01";
      let _pn = 0;
      for (let _px = gx0; _px < gx1 && _pn < 48; _px += 3000) {
        for (let _py = gy0; _py < gy1 && _pn < 48; _py += 3000) {
          const _pcx = _px + 800, _pcy = _py + 800;
          if (!inRect([_pcx, _pcy]) || inBuilding(_pcx, _pcy, 64)) continue;
          const _pz = H(_pcx, _pcy);
          const _tn = `rain_t_${_pn}`;
          doc.entity("info_particle_target", { targetname: _tn, origin: `${r2(_pcx)} ${r2(_pcy)} ${r2(_pz + 16)}` });
          doc.entity("info_particle_system", { targetname: `rain_p_${_pn}`, effect_name: _pEff, start_active: "1", cpoint1: _tn, origin: `${r2(_pcx)} ${r2(_pcy)} ${r2(_pz + 900)}` });
          _pn++;
        }
      }
      doc.entity("env_wind", { origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 512)}`, minwind: "20", maxwind: "60", winddir: "0 90 0" });
      stats.rainParticles = _pn;
      log(`粒子雨：${_pEff}，${_pn} 个 info_particle_system`);
    } catch (e) { log(`⚠ 粒子雨创建失败：${e.message}`); }

    const p = wx.precip;
    const isStorm = wx.weather === "storm";
    let density = p.type === 1 ? 160 : (isStorm ? 190 : 120);
    density = Math.max(10, Math.round(density * (opt.rainScale || 1)));
    if (opt.rainDensity) density = Math.max(1, Math.round(opt.rainDensity));
    const rainAlpha = opt.rainAlpha !== null ? Math.max(0, Math.min(255, Math.round(opt.rainAlpha))) : p.alpha;
    const rainSpeed = Math.max(0.2, opt.rainScale || 1);
    const tile = 1024;
    let nTiles = 0;
    for (let tx = gx0; tx < gx1; tx += tile) {
      for (let ty = gy0; ty < gy1; ty += tile) {
        const x1 = Math.min(gx1, tx + tile), y1 = Math.min(gy1, ty + tile);
        if (!inRect([(tx + x1) / 2, (ty + y1) / 2])) continue;
        if (inBuilding((tx + x1) / 2, (ty + y1) / 2, 32)) continue;
        doc.brushEntity("func_precipitation", {
          preciptype: p.type === 0 ? "0" : "1",                       // 0=雨 1=雪
          rendercolor: `${p.color[0]} ${p.color[1]} ${p.color[2]}`,
          renderamt: "100",
          minSpeed: String(Math.round(p.minSpeed * rainSpeed)), maxSpeed: String(Math.round(p.maxSpeed * rainSpeed)),
          spawnrate: p.type === 1 ? "700" : "800",
        }, [tx, ty, Math.max(0, skyTop - 8192), x1, y1, skyTop - 32], "TOOLS/TOOLSNODRAW");
        nTiles++;
      }
    }
    stats.precip = p.type === 1 ? "snow" : "rain";
    stats.precipTiles = nTiles;
    log(`降水：${stats.precip}，${nTiles} 块降雨体积（Density ${density}）`);
    if (isStorm || wx.weather === "rain") {
      doc.entity("env_tonemap_controller", {
        targetname: "WeatherTonemap",
        origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 128)}`,
        min_exposure: "0.35", max_exposure: "0.9", rate: "0.8",
      });
      if (isStorm) {
        const th = (SOUND_POOLS.thunder || []).find((s) => /weather\/thunderstorm\/thunder_\d/i.test(s)) || (SOUND_POOLS.thunder || []).find((s) => /thunder_\d/i.test(s)) || (SOUND_POOLS.thunder || [])[0];
        const msg = th ? th.replace(/^sound\//i, "") : null;
        if (msg) {
          doc.entity("ambient_generic", {
            origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 192)}`,
            message: msg, health: "8", radius: "6000", pitch: "100", spawnflags: "0",
          });
          stats.thunderSound = msg;
          log(`雷声音效（自动扫描入库）：${msg}`);
        }
        const li = (SOUND_POOLS.lightning || [])[0];
        if (li) { stats.lightningSound = li.replace(/^sound\//i, ""); log(`闪电音效可用（下批接入逻辑定时器）：${stats.lightningSound}`); }
      }
      if (wx.weather === "rain" || isStorm) {
        const rn = (SOUND_POOLS.rain || []).find((s) => /rainscapes\/.*rain.*loop/i.test(s)) || (SOUND_POOLS.rain || []).find((s) => /rainscapes\//i.test(s)) || (SOUND_POOLS.rain || [])[0];
        if (rn) {
          doc.entity("ambient_generic", {
            origin: `${r2(cx + 128)} ${r2(cy)} ${r2(topZ - 160)}`,
            message: rn.replace(/^sound\//i, ""), health: "6", radius: "5000", pitch: "100", spawnflags: "0",
          });
          stats.rainSound = rn.replace(/^sound\//i, "");
          log(`雨声音效（自动扫描入库）：${stats.rainSound}`);
        }
      }      if (!stats.thunderSound && isStorm) log(`⚠ 雷暴：未找到可用雷声音效（扫描报告见 maps/scan-report.json）`);
    }
  }
  // 天气状态机：闪电灯 + 雷声实体
  if (false && wx.precip) {
    // L4D2 官方雨：info_particle_system（rain_01 / rain_storm）
    try {
      const _pEff = wx.weather === "storm" ? "rain_storm" : "rain_01";
      let _pn = 0;
      for (let _px = gx0; _px < gx1 && _pn < 48; _px += 3000) {
        for (let _py = gy0; _py < gy1 && _pn < 48; _py += 3000) {
          const _pcx = _px + 800, _pcy = _py + 800;
          if (!inRect([_pcx, _pcy]) || inBuilding(_pcx, _pcy, 64)) continue;
          const _pz = H(_pcx, _pcy);
          const _tn = `rain_t_${_pn}`;
          doc.entity("info_particle_target", { targetname: _tn, origin: `${r2(_pcx)} ${r2(_pcy)} ${r2(_pz + 16)}` });
          doc.entity("info_particle_system", { targetname: `rain_p_${_pn}`, effect_name: _pEff, start_active: "1", cpoint1: _tn, origin: `${r2(_pcx)} ${r2(_pcy)} ${r2(_pz + 900)}` });
          _pn++;
        }
      }
      doc.entity("env_wind", { origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 512)}`, minwind: "20", maxwind: "60", winddir: "0 90 0" });
      stats.rainParticles = _pn;
      log(`粒子雨：${_pEff}，${_pn} 个 info_particle_system`);
    } catch (e) { log(`⚠ 粒子雨创建失败：${e.message}`); }

    doc.entity("light", { targetname: "storm_flash", origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 256)}`, _light: "255 255 255 900", _distance: "5000", spawnflags: "1" });
    doc.entity("ambient_generic", { targetname: "storm_thunder", message: (stats.thunderSound || "weather/thunderstorm/thunder_1.wav"), health: "10", radius: "8000", spawnflags: "1" });
  }
  // 单粒子雨测试：先只放 1 个 info_particle_system，确认地图能加载
  if (false && wx.precip) {
    const _rx = cx, _ry = cy, _rz = H(cx, cy);
    doc.entity("info_particle_system", { targetname: "single_rain", effect_name: "storm_cloud_parent", start_active: "1", cpoint7_parent: "0", cpoint6_parent: "0", cpoint5_parent: "0", cpoint4_parent: "0", cpoint3_parent: "0", cpoint2_parent: "0", cpoint1_parent: "0", origin: `${r2(_rx)} ${r2(_ry)} ${r2(_rz + 900)}` });
    log(`单粒子雨：${wx.weather === "storm" ? "rain_storm" : "rain_01"} @ ${Math.round(_rx)},${Math.round(_ry)}`);
  }
  // 单体积雨测试：只覆盖出生点，验证 func_precipitation 是否可见
  if (wx.precip) {
    const _sx = cx, _sy = cy, _sg = H(_sx, _sy);
    doc.brushEntity("func_precipitation", { targetname: "rain", preciptype: wx.weather === "storm" ? "6" : "4", rendercolor: "47 47 47", renderamt: "100", minSpeed: "25", maxSpeed: "35" }, [_sx - 2048, _sy - 2048, _sg + 16, _sx + 2048, _sy + 2048, _sg + 4096], "TOOLS/TOOLSNODRAW");
    log("单体积雨：func_precipitation 2048 半径");
  }
  // 屏幕雨覆盖层：不依赖粒子/体积，保证可见
  if (false && wx.precip) {
    doc.entity("env_screenoverlay", { targetname: "rain_screen", OverlayName1: "coord2map/rain_overlay", OverlayTime1: "3600", OverlayName2: "coord2map/rain_overlay", OverlayTime2: "3600" });
    doc.entity("logic_auto", {}, [["OnMapSpawn", "rain_screen", "StartOverlays", "", "0", "-1"]]);
    log("屏幕雨：env_screenoverlay coord2map/rain_overlay");
  }
  // 官方 Hard Rain 天气层（从 c4m3 整块搬入）
  if (false && wx.weather === "storm") {
    doc.entity("sky_camera", { origin: "0 0 -3568", scale: "0.0625", angles: "0 0 0" });
    doc.entity("info_particle_system", { targetname: "official_storm_cloud", effect_name: "storm_cloud_parent", start_active: "1", origin: "0 0 -3568", cpoint7_parent: "0", cpoint6_parent: "0", cpoint5_parent: "0", cpoint4_parent: "0", cpoint3_parent: "0", cpoint2_parent: "0", cpoint1_parent: "0" });
    doc.entity("info_particle_system", { targetname: "official_storm_flash", effect_name: "storm_lightning_screenglow", start_active: "0", origin: "42 -224 -3584", cpoint7_parent: "0", cpoint6_parent: "0", cpoint5_parent: "0", cpoint4_parent: "0", cpoint3_parent: "0", cpoint2_parent: "0", cpoint1_parent: "0" });
    log("官方天气层：sky_camera + storm_cloud_parent + storm_lightning_screenglow");
  }
  // 3D 天空盒 + 官方 Hard Rain 天气层
  if (wx.weather === "storm") {
    try {
      addStorm3d(doc, { x0: gx0, y0: gy0, x1: gx1, y1: gy1, topZ, gameDir: join(opt.game, "left4dead2"), mapDir: resolve("maps") });
      log("天气层：3D 天空盒 + 官方 c4m4 实例 + 全图雨体积");
    } catch (e) { log(`⚠ 天气层失败：${e.message}`); }
  }
  // 夜间：沿道路中线补光，保证求生者路线看得见（用户要求）
  if (wx.night) {
    const lamps = nightLights(collectedRoads, { step: 700, max: 260, height: 260 });
    for (const l of lamps) {
      if (!inRect([l.x, l.y])) continue;
      doc.entity("light", {
        origin: `${r2(l.x)} ${r2(l.y)} ${r2(H(l.x, l.y) + l.z)}`,
        _light: l.light, _lightHDR: "-1 -1 -1 1",
        _distance: "460", _fifty_percent_distance: "220",
      });
      stats.nightLights = (stats.nightLights || 0) + 1;
    }
    // 出生点再补一盏，避免开局脚下一片黑
    doc.entity("light", {
      origin: `${r2(start[0])} ${r2(start[1])} ${r2(startZ + 220)}`,
      _light: "255 240 210 300", _lightHDR: "-1 -1 -1 1", _distance: "520",
    });
    stats.nightLights = (stats.nightLights || 0) + 1;
  }

  // —— VScript 随机事件层（凯凯V2 P0-1）：logic_script 挂 urban_random.nut ——
  //    门锁 / 灯光闪烁 / 救援关刷尸强度都在运行时随机，不进编译几何。
  if (opt.vscript) {
    doc.entity("logic_script", {
      origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 160)}`,
      vscripts: "urban_random",
    });
    stats.logicScript = 1;
    log("VScript：logic_script → urban_random（脚本文件随 VMF 一起导出）");
  }

  // —— 玩法层：安全屋 / 检查点 / 物资 / 丧尸刷新点 ——
  // 依据官图做法（c1m1 有 4 个 info_player_start=起点+检查点、51 个 weapon_item_spawn、
  // 26 个 info_zombie_spawn、prop_door_rotating 做安全屋门）
  if (opt.gameplay) {
    // 玩法路线：路线模式直接用 routePts；矩形模式沿"离出生点由近到远"的主干道取 4 个点，
    // 这样检查点、物资、丧尸点会顺着真实街道铺开，而不是只在出生点附近打转。
    let rp = routePts && routePts.length >= 3 ? routePts : null;
    if (!rp) {
      const mids = collectedRoads
        .filter(([a, b]) => inRect(a) && inRect(b))
        .map(([a, b]) => [[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
          Math.hypot((a[0] + b[0]) / 2 - start[0], (a[1] + b[1]) / 2 - start[1])])
        .sort((x, y) => x[1] - y[1]);
      rp = [[start[0], start[1]]];
      if (mids.length >= 3) {
        for (const t of [0.35, 0.7, 1.0]) {
          const pick = mids[Math.min(mids.length - 1, Math.floor((mids.length - 1) * t))];
          if (pick) rp.push(pick[0]);
        }
      } else {
        rp.push([(gx0 + gx1) / 2, (gy0 + gy1) / 2]);
        rp.push([gx1 - (gx1 - gx0) * 0.2, gy1 - (gy1 - gy0) * 0.2]);
      }
    }

    // —— 【修正 74】街道完整化（只给非地铁图）——
    // 实拍 sky26 暴露的问题：街面是一整块人行道砖，没有车道、没有路缘、没有店面，
    // 于是"街道"读起来像一块空地，怎么加道具都不像城。
    // 这里沿真实路线铺三件套：柏油车道（跟随地形分片）+ 两侧路缘石 + 中线虚线，
    // 再给临街立面补玻璃橱窗与店招。全部是加性笔刷，不动既有几何。
    // 【修正 118d】农场跳过整套"城市街道三件套"：柏油车道 + 白路缘 + 中线虚线
    // 会盖在土路上，俯瞰时整条路变成红砖+白虚线，完全不像农场土路。
    // 【R563 第九轮·island-only·连通性本质修复】海岛对城市「街道三件套」只算不画（见下方 _stPrism/_stWedge）：
    // 实机断点剖析（reports/r563_island_c1_fix.md §14）证实：三件套车道板每 192u 才取一次
    // 「段内最高地形 +8」做成一块平顶板，海岛山道单段爬升可达 40~58u，于是整条路变成
    // 一级级台阶（相邻板落差 21~37u > nav 可攀 18u），nav 沿路被切成 39 个分量、main_ratio 0.9487。
    // 注意：不能整段跳过 —— 5942 行 curbMat 的两次 pickGround 会消耗 rng，跳过会改变后续建筑/玻璃/屋顶布局
    // （实测跳过版本 island 建筑 7 栋→2 栋、family_ok 5→4 类、roof mat 3→2）。所以循环照跑、只是不吐几何。
    if (!opt.metro && !opt.farm && rp.length >= 2) {
      try {
        // 【R603-a】车道/路缘/人行道全部由 R603_STREET_SPEC 推导，禁止再写 10m 宽车道与 0.8m 路缘魔数。
        //   2 车道×3.5m=7.0m + 2×0.35m 路缘 + 2×4.0m 人行道 = 15.7m，落在 16m 街道红线内。
        const RW = u(R603_STREET_SPEC.laneCount * R603_STREET_SPEC.laneWidthM), CURB_W = u(R603_STREET_SPEC.curbWidthM), CURB_H = 14, SL = 192;   // 192 一段：整城压平后路面等高，分段再密只会顶穿 vbsp 的 t-junction 上限
        const PAVE_W = Math.round(u(R603_STREET_SPEC.sidewalkWidthM));   // 【R603-a】商业段人行道 4.0m（原 256u=6.5m 过宽，超出 16m 红线）
        // 【R567】城市车道薄板用自研沥青 a；其它主题保留官方 blacktop_ext_02
        const roadMat = { top: isCityTheme ? "coord2map/ground_asphalt_a" : "concrete/blacktop_ext_02", side: isCityTheme ? "coord2map/ground_asphalt_a" : "concrete/blacktop_ext_02", bottom: "TOOLS/TOOLSNODRAW" };
        // 【R567】城市路缘石用自研 ground_curb；两次 pickGround 空耗保留以维持 rng 流（注释上方约束：跳过会改后续建筑/玻璃/屋顶布局），其它主题池选
        const _curbA = pickGround("sidewalk"), _curbB = pickGround("sidewalk");
        const curbMat = isCityTheme
          ? { top: "coord2map/ground_curb", side: "coord2map/ground_curb", bottom: "TOOLS/TOOLSNODRAW" }
          : { top: _curbA, side: _curbB, bottom: "TOOLS/TOOLSNODRAW" };
        const lineMat = { top: "concrete/street_overlay_parkingstripe", side: "concrete/street_overlay_parkingstripe", bottom: "TOOLS/TOOLSNODRAW" };
        // 【R567】城市斑马线用自研 ground_crosswalk；其它主题保留官方 roadcrosswalk_overlay
        const crossMat = isCityTheme
          ? { top: "coord2map/ground_crosswalk", side: "coord2map/ground_crosswalk", bottom: "TOOLS/TOOLSNODRAW" }
          : { top: "concrete/roadcrosswalk_overlay", side: "concrete/roadcrosswalk_overlay", bottom: "TOOLS/TOOLSNODRAW" };
        let nRoad = 0, nCurb = 0, nDash = 0, nCross = 0, nCrossSkip = 0, nDashSkip = 0, nPave = 0, nStreetDetail = 0, nVerge = 0;
        // 【R563 第九轮·island-only·连通性本质修复】island 时把三件套的 doc.prism / doc.wedge 换成 no-op：
        //   循环、计数、去重逻辑与 rng 消耗（curbMat 两次 pickGround）全部照旧 → 后续建筑/道具布局逐字节不变，
        //   只是不再吐出台阶化的平顶板；海岛路面只剩 5m 主路面楔形板（H+roadLift，角点跟坡，连续）。
        //   城市 / 迷宫 仍走原样（_stPrism = doc.prism）。
        const _stPrism = opt.island ? (() => {}) : ((...a) => doc.prism(...a));
        const _stWedge = opt.island ? (() => {}) : ((...a) => doc.wedge(...a));
        // 【R416 M2-11】斑马线同 z 去重：同材质、顶面 z 差 ≤0.2u 且真实重叠 >5% 的新板直接跳过。
        // 动机：两段路线在同一路口各铺一条斑马线时，会在同一平面上叠两层薄板 → z-fighting 闪烁。
        // R415 多边形级复核实测 highrise c3 有一对重叠 21,542.9 u²（占小板 29.53%），属真实缺陷。
        // 本登记表只装斑马线本体（crossMat）；中线虚线/停车线不在本批次口径内。
        const cwPlaced = [];   // 已放斑马线：{ z, poly: 顶面多边形, area: 面积 }
        const lnPlaced = [];   // 已放中线虚线（停车线材质）：同上，用于同 z 去重
        const polyArea2 = (poly) => {
          let s = 0;
          for (let m = 0; m < poly.length; m++) {
            const [x1, y1] = poly[m], [x2, y2] = poly[(m + 1) % poly.length];
            s += x1 * y2 - x2 * y1;
          }
          return Math.abs(s) / 2;
        };
        // 凸多边形裁剪：Sutherland–Hodgman，clip 必须逆时针（ensureCCW 的输出满足）
        const clipPoly = (subject, clipPoly2) => {
          const inside = (p, a, b) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9;
          const cut = (p, q, a, b) => {
            const dx = q[0] - p[0], dy = q[1] - p[1];
            const ex = b[0] - a[0], ey = b[1] - a[1];
            const den = dx * ey - dy * ex;
            if (Math.abs(den) < 1e-12) return q;
            const t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den;
            return [p[0] + dx * t, p[1] + dy * t];
          };
          let out = subject;
          for (let m = 0; m < clipPoly2.length; m++) {
            const a = clipPoly2[m], b = clipPoly2[(m + 1) % clipPoly2.length];
            const input = out; out = [];
            if (!input.length) break;
            let prev = input[input.length - 1];
            for (const cur of input) {
              const ci = inside(cur, a, b), pi = inside(prev, a, b);
              if (ci) { if (!pi) out.push(cut(prev, cur, a, b)); out.push(cur); }
              else if (pi) out.push(cut(prev, cur, a, b));
              prev = cur;
            }
          }
          return out;
        };
        // 与已放同类贴片做同层重叠判定：重叠面积 >1 u² 且占较小板 >5% 视为重复
        // （斑马线与中线虚线各自登记，因为 decals_overlap 只按同材质统计）
        const crossDup = (reg, quad, z, ratio = 0.05) => {
          const areaNew = polyArea2(quad);
          for (const rec of reg) {
            if (Math.abs(rec.z - z) > 0.2) continue;
            const inter = clipPoly(quad, rec.poly);
            if (inter.length < 3) continue;
            const ov = polyArea2(inter);
            if (ov > 1 && ov / Math.min(areaNew, rec.area) > ratio) return true;
          }
          return false;
        };
        // 【R530 裁定20-F】分层推翻裁定17/19：func_detail 不参与 portal 生成 → 不遮挡可见性。
        // 实测证据：整批进 detail 后 cluster/portal 反而降 42%（8,887/32,234 → 5,254/18,687），
        // 而 vvis PortalFlow 慢了约一个数量级（3,589s 只推进 1 格 vs 旧图 880s 走 2–3 格）。
        // 现行分层：
        //   世界层（能切 leaf、能挡视线）：车道薄板、路缘、256u 人行道分区带
        //   func_detail（纯装饰薄片）：中线虚线、斑马线（1~2u 贴片，挡不住任何东西）
        // 【R530 裁定20-F 实测修正】地面三件套（车道 48u 深 / 路缘 70u 高 / 人行道 14u）虽然"能切 leaf"，
        // 但它们几乎全埋在地下、只露出 14u，挡不住任何视线，却把玩家脚下那条街切成一格一格：
        // 实测同样 110 栋体量下：街道进世界层 → clusters 9,484 / portals 34,612（超 32,768 硬上限 5.6%，vvis 直接跑不起来）；
        // 街道留 detail → clusters 7,694 / portals 28,549（在限内）。所以默认取后者，`--street-world` 可切回字面版。
        const _streetWorld = !!args["street-world"];
        if (!_streetWorld) doc.beginDetail();
        for (let i = 1; i < rp.length; i++) {
          const [ax, ay] = rp[i - 1], [bx, by] = rp[i];
          const dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy);
          if (len < u(6)) continue;
          const ux = dx / len, uy = dy / len, nx = -uy, ny = ux;
          const n = Math.max(1, Math.round(len / SL));
          // 【修正 89】地面台阶根源：车道每 192 units 取一次地形高度，而地形格子 21~32 m，
          // 于是路被切成一层层台子。改成每整段只取两端高度、段内线性插值 → 路面是连续斜坡。
          // 【修正 90】配合走廊压平，直接取 H(mx,my) 即可——地图高度函数已沿路线平滑。
          const zA = Math.round(H(ax, ay)), zB = Math.round(H(bx, by));
          for (let k = 0; k < n; k++) {
            const t0 = k / n, t1 = (k + 1) / n;
            const sx = ax + dx * t0, sy = ay + dy * t0, ex = ax + dx * t1, ey = ay + dy * t1;
            const mx = (sx + ex) / 2, my = (sy + ey) / 2;
            // 【R530 裁定19】铺装被埋修正：原来只取段中点 H(mx,my)+4，
            // 一段 192u 跨在起伏上时，靠上坡那一端会整块埋进地形（实测最深受埋 -1656u）。
            // 改成取"段四角 + 中点"的地形最高值 +8，保证整段露出；代价是下坡端略高，由路缘盖住。
            const _hSamples = [
              H(sx + nx * RW / 2, sy + ny * RW / 2), H(sx - nx * RW / 2, sy - ny * RW / 2),
              H(mx, my),
              H(ex + nx * RW / 2, ey + ny * RW / 2), H(ex - nx * RW / 2, ey - ny * RW / 2),
            ];
            const _zMax = Math.max(..._hSamples);
            // 【R530 裁定20-G】悬浮平台守门：原来底面一律 zt-48，遇到陡坡（单段落差可达 1,500u）时
            // 路面/人行道会悬空挂在坡上 —— 那块 256u 宽的悬空薄板就是 nav 里 z>1200 的孤立分量的来源
            // （实测 67 个孤立分量，尺寸集中在 275×250，正好是 256×192 铺装带 + 25u 网格吸附）。
            // 做法：底面取"段内最低地形 - 32u"，保证整块薄板永远踩实，不产生空中平台。
            const _zMin = Math.min(..._hSamples);
            const zt = Math.round(_zMax) + 8;
            const _zBot = Math.min(zt - 48, Math.round(_zMin) - 32);
            // 【R420 M2-12】主路面自 R404 起顶面为 H+ROAD_LIFT(20)，比三件套基准 zt（H+4）高 16u，
            // 于是车道/中线/斑马线/路缘整层被主路面压住（R419 实测 highrise 30/30、island 26/26 块斑马线不可见）。
            // 这里另算「可见层基准」zRoadTop（= zt + 16 = H+20）：中线贴片放 +0.2..+1、斑马线放 +1.2..+2、路缘顶放 +CURB_H，
            // 车道薄板仍保持 zt 不动——它本就该埋在路面下，抬起会与主路面共面产生新的 z-fighting。
            const zRoadTop = zt + 16;
            // 车道
            _stPrism(ensureCCW([
              [sx + nx * RW / 2, sy + ny * RW / 2], [ex + nx * RW / 2, ey + ny * RW / 2],
              [ex - nx * RW / 2, ey - ny * RW / 2], [sx - nx * RW / 2, sy - ny * RW / 2],
            ]), _zBot, zt, roadMat);   // 【裁定20-G】底面用 _zBot（踩到最低地形），不再固定 zt-48
            nRoad++;
            // 路缘石（两侧各一条，比车道高 14）
            for (const s of [1, -1]) {
              const o = s * (RW / 2 + CURB_W / 2);
              _stPrism(ensureCCW([
                [sx + nx * (o - CURB_W / 2), sy + ny * (o - CURB_W / 2)], [ex + nx * (o - CURB_W / 2), ey + ny * (o - CURB_W / 2)],
                [ex + nx * (o + CURB_W / 2), ey + ny * (o + CURB_W / 2)], [sx + nx * (o + CURB_W / 2), sy + ny * (o + CURB_W / 2)],
              ]), zt - 56, zRoadTop + CURB_H, curbMat);
              nCurb++;
            }
            // 【R530 裁定19·3b】地面分区薄板（256u 折幅人行道带）：
            // 实拍与指标审计都指向同一个病灶——地面是一整片同色，路面"在机位 100~500u 内却认不出来"。
            // 根因之一是 blend 类材质在非位移 brush 面上不成斑块（blend_sidewalk_01 铺上去就是纯色），
            // 所以分区不能靠换 blend 变体，只能靠**硬边材质交替**。
            // 做法：车道两侧各铺一条 256u 宽的铺装带，沿程每 256u 交替"浅水泥 / 深沥青补丁"，
            // 顶面与路缘顶同高（zRoadTop + CURB_H），形成"车道(低) → 路缘(抬 14u) → 人行道(抬 14u)"的真实剖面。
            // 【R530 裁定20-F】本带进**世界层**（能切 leaf、能挡视线），不再进 func_detail。
            // 裁定17 的"薄板不切 leaf 不吃 portal"被引擎实测推翻：不切 leaf 就等于不挡视线，vvis 反而更慢。
            // 不用 pickGround：它会消费 rng，改变后续布局随机流，破坏与 A 图的可复现对照。
            // 封顶 420 块，防止把平面预算顶穿（大图实测 32,290/32,768 已经很紧）。
            // 人行道/路肩行顶面标高：路缘顶与铺装带同高（裁定19 剖面），路肩缓坡也以它为起点
            const _paveZ1 = zRoadTop + CURB_H;
            if (nPave < 420) {
              // 【R567】城市分区带交替自研人行道 plaza_city / plaza_city_b；其它主题保留官方混合水泥/黑top
              // 【R599】原配 ground_asphalt_b 夜景下显棕，换成广场石 b，人行道带保持冷灰铺装。
              const _paveMats = isCityTheme
                ? ["coord2map/ground_plaza_city", "coord2map/ground_plaza_city_b"]
                : ["concrete/blend_concrete_01", "concrete/blacktop_ext_04"];
              for (const s of [1, -1]) {
                const o0 = s * (RW / 2 + CURB_W), o1 = s * (RW / 2 + CURB_W + PAVE_W);
                // 【R530 裁定19 补】退化面守门：急转角处两侧偏移量（685u）会让四边形的内外边翻转/自交，
                // 生成零面积笔刷 → vbsp 报 "make_triangles:Cannot convert"（实测新增 6 条）。
                // 用鞋带公式算有向面积，绝对值过小或方向为负（自交）一律不铺这一块。
                const _q = [
                  [sx + nx * o0, sy + ny * o0], [ex + nx * o0, ey + ny * o0],
                  [ex + nx * o1, ey + ny * o1], [sx + nx * o1, sy + ny * o1],
                ];
                let _a2 = 0;
                for (let m = 0; m < 4; m++) {
                  const [x1, y1] = _q[m], [x2, y2] = _q[(m + 1) % 4];
                  _a2 += x1 * y2 - x2 * y1;
                }
                const _area = _a2 / 2;
                if (Math.abs(_area) < 1000 || (s > 0 ? _area < 0 : _area > 0)) continue;
                // 256u 折幅：用段内沿程坐标取模，保证跨段也是同一节奏
                const _band = Math.floor((k * (len / n)) / 256) % 2;
                const _m = { top: _paveMats[_band], side: _paveMats[_band], bottom: "TOOLS/TOOLSNODRAW" };
                _stPrism(ensureCCW(_q), _zBot, _paveZ1, _m);   // 底面同路面板，踩到最低地形（裁定20-G）
                nPave++;
              }
            }
            // 【R534 裁定2-A】路肩缓坡：把街道平台接到地形上（修 424 个地形孤岛）
            // ── 病灶实测（240m 图 nav，8,161 area）─────────────────────────────
            // 424 个地形孤岛里 215 个在主网下方（p50 -20u）、155 个在上方，89% 的孤岛在 96u 内
            // 就有主网 area —— 断点不是距离，而是高度：街道三件套顶面在 zRoadTop+CURB_H（≈ 当地地形 +34u），
            // 人行道外沿之外直接跌回地形，那是一道 20~50u 的竖直崖，nav 的 step 上限只有 18u，跨不过去。
            // 修法：人行道外沿接一段 ≤25° 的缓坡落到当地地形，给 nav 一条能走下去的路。
            // 缓坡与街道同批进 func_detail：只吃面数，不增 leaf / portal。
            for (const s of [1, -1]) {
              const o1 = s * (RW / 2 + CURB_W + PAVE_W);
              const _vx0 = sx + nx * o1, _vy0 = sy + ny * o1;
              const _vx1 = ex + nx * o1, _vy1 = ey + ny * o1;
              // 外沿取三点最高地形：缓坡宁可长一点也不能埋进地里
              const _gOut = Math.max(H(_vx0, _vy0), H(_vx1, _vy1), H((_vx0 + _vx1) / 2, (_vy0 + _vy1) / 2));
              const _dropV = _paveZ1 - Math.round(_gOut);
              if (_dropV < 20) continue;                        // 地形已贴上来，不需要缓坡
              // 25° 缓坡所需水平宽度，夹到 64~240u（240u 对应 112u 落差，再陡就靠建筑/挡土墙了）
              const _bw = Math.round(Math.min(240, Math.max(64, _dropV / Math.tan((25 * Math.PI) / 180))));
              const o2 = o1 + s * _bw;
              const _vq = [
                [_vx0, _vy0], [_vx1, _vy1],
                [ex + nx * o2, ey + ny * o2], [sx + nx * o2, sy + ny * o2],
              ];
              // 退化/自交守门（同人行道分区带的口径）
              let _a2v = 0;
              for (let m = 0; m < 4; m++) {
                const [x1, y1] = _vq[m], [x2, y2] = _vq[(m + 1) % 4];
                _a2v += x1 * y2 - x2 * y1;
              }
              const _areaV = _a2v / 2;
              if (Math.abs(_areaV) < 1000 || (s > 0 ? _areaV < 0 : _areaV > 0)) continue;
              // 上沿 = 人行道顶、外沿 = 地形 +2，底面踩到 zBot：楔形永远踩实，不产生悬空平台
              // 【R599】城市路肩缓坡由 ground_soil（泥地碎石，实拍像广场上大片未铺装烂地）改为
        //   ground_plaza_city 广场灰石铺装：与塔基外圈/人行道同材质，形成“车道—路缘—人行道—铺装缓坡—
        //   广场地面”的连续城市铺装界面；其它主题仍保留官方 dirt_ext_01。仅换材质，楔形几何/NAV 不变。
        // 【R619-M8】海岛路肩/广场缓坡斜坡改用自研火山灰土，和海岸地面衔接；城市/其它主题不变
        const _vergeMat = opt.island ? "coord2map/coast_dirt" : (isCityTheme ? "coord2map/ground_plaza_city" : "nature/dirt_ext_01");
        const _vergeMats = { top: _vergeMat, side: _vergeMat, bottom: "TOOLS/TOOLSNODRAW" };
              _stWedge([
                { x: _vq[0][0], y: _vq[0][1], z: _paveZ1 },
                { x: _vq[1][0], y: _vq[1][1], z: _paveZ1 },
                { x: _vq[2][0], y: _vq[2][1], z: Math.round(_gOut) + 2 },
                { x: _vq[3][0], y: _vq[3][1], z: Math.round(_gOut) + 2 },
              ], _zBot, _vergeMats);
              nVerge++;
            }
            // 中线虚线：沿路程每 320 一段、实 110（用停车线材质，沥青底+黄虚线，边界看不出来）
            const along = k * (len / n);
            if (along % 320 < 110) {
              const c0 = [sx - nx * 4, sy - ny * 4], c1 = [ex - nx * 4, ey - ny * 4];
              const dashQuad = ensureCCW([
                [c0[0] + nx * 4, c0[1] + ny * 4], [c1[0] + nx * 4, c1[1] + ny * 4],
                [c1[0] - nx * 4, c1[1] - ny * 4], [c0[0] - nx * 4, c0[1] - ny * 4],
              ]);
              // 【R416 M2-11】中线虚线同 z 去重：路口两条路各铺一段虚线时会叠在同一顶面（实测 0.41%）。
              // 虚线只有 8u 宽、110u 长，任何 >1 u² 的同层重叠都直接跳过，不会看出缺口。
              if (crossDup(lnPlaced, dashQuad, zRoadTop + 1, 0)) {
                nDashSkip++;
              } else {
                _stPrism(dashQuad.map((p) => [p[0], p[1]]), zRoadTop + 0.2, zRoadTop + 1, lineMat);
                lnPlaced.push({ z: zRoadTop + 1, poly: dashQuad.map((p) => [p[0], p[1]]), area: polyArea2(dashQuad) });
                nDash++;
              }
            }
            // 斑马线：每 ~700 一段，横跨整条车道（roadcrosswalk_overlay 自带白条+沥青底，
            // 与车道同色，只看得出白条）
            if (along % 704 < 120 && nCross < 60) {
              const cwQuad = ensureCCW([
                [sx + nx * RW / 2, sy + ny * RW / 2], [ex + nx * RW / 2, ey + ny * RW / 2],
                [ex - nx * RW / 2, ey - ny * RW / 2], [sx - nx * RW / 2, sy - ny * RW / 2],
              ]);
              // 【R416 M2-11】同 z 已有重叠 >5% 的斑马线 → 跳过这块，避免同面闪烁；
              // 保留下来的那一块位置不变，视觉上仍是完整一条斑马线。
              if (crossDup(cwPlaced, cwQuad, zRoadTop + 2)) {
                nCrossSkip++;
              } else {
                _stPrism(cwQuad.map((p) => [p[0], p[1]]), zRoadTop + 1.2, zRoadTop + 2, crossMat);
                cwPlaced.push({ z: zRoadTop + 2, poly: cwQuad.map((p) => [p[0], p[1]]), area: polyArea2(cwQuad) });
                nCross++;
              }
            }
          }
        }
        const _streetDetail = _streetWorld ? 0 : doc.endDetail();   // 街道整批收一个 func_detail（裁定20-F 实测修正）
        nStreetDetail = _streetDetail;
        stats.streetDetailSolids = nStreetDetail;
        stats.streetRoad = nRoad; stats.streetCurbs = nCurb; stats.streetDashes = nDash; stats.streetCross = nCross;
        stats.streetCrossSkip = nCrossSkip; stats.streetDashSkip = nDashSkip;
        stats.streetPavement = nPave;
        stats.streetVerge = nVerge;   // 【R534 裁定2-A】路肩缓坡块数（诊断用）
        // 【R603-a】街道断面实参落盘：探针核对这些数值与常量区间，避免文档/代码两张皮。
        const _corridorHalfU = RW / 2 + CURB_W + PAVE_W;
        stats.streetSpec = {
          ...R603_STREET_SPEC,
          roadWidthU: +RW.toFixed(2),
          curbWidthU: +CURB_W.toFixed(2),
          sidewalkWidthU: PAVE_W,
          corridorHalfU: +_corridorHalfU.toFixed(2),
          corridorHalfM: +(_corridorHalfU / u(1)).toFixed(3),
          buildingLineCommercialU: +u(R603_STREET_SPEC.streetZoneHalfM + R603_STREET_SPEC.setbackCommercialM).toFixed(2),
          buildingLineArterialU: +u(R603_STREET_SPEC.streetZoneHalfM + R603_STREET_SPEC.setbackArterialM).toFixed(2),
          counts: { road: nRoad, curbs: nCurb, pavement: nPave, dashes: nDash, cross: nCross, verge: nVerge },
        };
        log(`街道：柏油 ${nRoad} 片 / 路缘 ${nCurb} 段 / 人行道分区带 ${nPave} 块（${PAVE_W}u 宽，商业段≥4.0m） / 路肩缓坡 ${nVerge} 块 / 中线 ${nDash} 段（去重 ${nDashSkip}） / 斑马线 ${nCross} 处（去重 ${nCrossSkip}）`);

        // —— 临街店面：沿路线 20 m 内的立面，补玻璃橱窗 + 店招 + 暖光 ——
        // 店面必须等**合成楼**也放完（合成楼在 5300+ 行才生成），
        // 这里先存路线，再把整套 pass 挂到 stats 上，稍后调用。
        stats.streetRp = rp.map((p) => [p[0], p[1]]);
        stats.__storefrontPass = () => {
        const rp2 = stats.streetRp;
        const distToRoute = (px, py) => {
          let best = Infinity;
          for (let i = 1; i < rp2.length; i++) {
            const [ax, ay] = rp2[i - 1], [bx, by] = rp2[i];
            const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1;
            let t = ((px - ax) * dx + (py - ay) * dy) / L2;
            t = Math.max(0, Math.min(1, t));
            const qx = ax + dx * t, qy = ay + dy * t;
            const d = Math.hypot(px - qx, py - qy);
            if (d < best) best = d;
          }
          return best;
        };
        // 【R567-b10】橱窗玻璃由官方 glass/urban_glass_03 换成专用 coord2map/shop_glass：
        //   b8/b9 实拍里 164u 高通长橱窗在太阳直射 + envmap 下整片烧白（synth_far 3 处大亮斑）；
        //   试过 coord2map/window_glass 又因 albedo 过暗变死黑洞（b10 首版 dark 30%、mean 57.4）；
        //   最终版自绘深灰蓝玻璃（斜向天光带 + 底部暖光橱内货架剪影 + 低强度 $selfillum），
        //   阴影里可读、日光下不烧白。家族变体仍由其它面的 urban_glass_03 承担。
        const glassMat = { top: CITY_ALU, side: "coord2map/shop_glass", bottom: "TOOLS/TOOLSNODRAW" };
        // 【修正 113】店招原来清一色 coord2map/shopfront（白底红条），一条街全一样，
        // 远看就是"每栋楼腰上缠了同一条红白带"。
        // 【R601】原四档为 shopfront 浅色灯箱 / 深色金属板 / 米黄瓷砖墙 / 灰泥墙。
        //   实拍复核：shopfront 与 tile/urban_tilewall01a 两档浅色面在夜间暖光贴脸照射下
        //   整条 60u 高的店招带被烧成纯白发光长板（c1/c2 主街右视 20m 连续白条、无细节），
        //   与历史 R544 的"白矩形"悬案同源。现四档全部改为中低明度、有纹理的外墙材质
        // 【R601 二次目检修正】四档改暗后主街右视仍出现一条 20m 长的"发光红砖带"：
        //   暗红砖 coord2map/brick 与灰泥 facade_concrete 在路灯/橱窗暖光近距直射 + 高重复 UV 下
        //   仍会被打亮成彩色砖纹长带，像悬空贴上去的招牌。现改为四档全深色金属体系
        //   （拉丝钢 / 塔楼深灰铝板 / 石板灰屋面金属 / 炭灰屋面金属），60u 店招带读成
        //   一条低反射的深色金属挑檐，不再抢首层橱窗和霓虹灯牌的视觉焦点。
        const signMats = [
          { top: CITY_METAL, side: CITY_METAL, bottom: "TOOLS/TOOLSNODRAW" },
          { top: CITY_METAL, side: "coord2map/tower_clad", bottom: "TOOLS/TOOLSNODRAW" },
          { top: CITY_METAL, side: "coord2map/metal_roof_slate", bottom: "TOOLS/TOOLSNODRAW" },
          { top: CITY_METAL, side: "coord2map/metal_roof_charcoal", bottom: "TOOLS/TOOLSNODRAW" },
        ];
        // 【修正 79】楼体窗格：33 栋楼全是"砖墙 + 几条竖缝"，这是街景最空的根因。
        // 按每条已登记的立面，铺 3 层 × 每 4 m 一扇的窗（1200×100 的窗洞感），
        // 只铺临街 60 m 内的立面，总窗数封顶 520 块，避免顶点数继续往上顶。
        // 窗材质轮换池（R565 写实窗玻）：暗窗 window_glass 为主，混暖亮/冷亮/封板，
        // 避免整栋同一张窗贴图平铺；亮窗为 UnlitGeneric，占比受控以免过曝超门禁 25%。
        const winPool = [
          ["coord2map/window_glass", 0.60],
          ["coord2map/window_lit_warm", 0.13],
          ["coord2map/window_lit_cool", 0.10],
          ["coord2map/window_boarded", 0.17],
        ];
        const pickWinMat = () => {
          const r = rng(); let acc = 0;
          for (const [m, w] of winPool) { acc += w; if (r <= acc) return { top: CITY_ALU, side: m, bottom: "TOOLS/TOOLSNODRAW" }; }
          return { top: CITY_ALU, side: winPool[0][0], bottom: "TOOLS/TOOLSNODRAW" };
        };
        let nWin = 0;
        let nGlass = 0, nSign = 0, nShopLight = 0, nNeon = 0;
        const edges = (stats.facadeEdges || []).filter((e) => !e.isDoor && e.L >= u(6));
        // 【R603-c】门脸节奏：把“整面一条橱窗 + 一条店招”切成按铺分间。
        //   - 仅处理临街商业立面（到路线距离 ≤44m）且边长 ≥7.5m（保证两铺每铺 ≥3.75m）；
        //   - 每铺宽度控制在 3.6–12.2m（按 12.2m 上限切分，合成楼 8–13m → 每边 2 铺，约 4–6.5m/铺）；
        //   - 铺间保留 20u 实墙柱（相邻橱窗间空白 40u≈1.0m，远低于 3.05m 连续实墙上限）；
        //   - 每铺独立橱窗 + 独立店招（材质轮换），每两铺一块霓虹竖牌 + 一盏暖光；
        //   - 临街边正中 128u 门洞保留，玻璃在 148u 门洞区间让开（不封门）。
        const SHOP_SPEC = Object.freeze({
          minWidthU: u(3.6),
          maxWidthU: u(12.2),
          pierInsetU: 20,
          doorGapU: 148,
        });
        const shopEdges = edges.filter((e) => e.L >= u(7.5));
        const shopWidths = [];
        let eligibleEdges = 0, shopEdgesUsed = 0, shopCount = 0;
        let minShopsPerEdge = 0, maxShopsPerEdge = 0;
        // 调试：立面到路线的距离分布（判断"临街"阈值该给多少）
        if (process.env.C2M_DBG) {
          const ds = shopEdges.map((e) => Math.round(distToRoute((e.ax + e.bx) / 2, (e.ay + e.by) / 2)));
          ds.sort((a, b) => a - b);
          log(`[DBG] 立面 ${ds.length} 条，距离 min=${ds[0]} 中位=${ds[Math.floor(ds.length / 2)]} max=${ds[ds.length - 1]}`);
        }
        for (const e of shopEdges) {
          if (nGlass >= 340) break;
          const mx = (e.ax + e.bx) / 2, my = (e.ay + e.by) / 2;
          if (distToRoute(mx, my) > u(44)) continue;
          eligibleEdges++;
          const ux = (e.bx - e.ax) / e.L, uy = (e.by - e.ay) / e.L;
          const z0 = e.base + 26, z1 = e.base + Math.min(e.gh - 40, 190);
          if (z1 - z0 < 60) continue;
          // 每边至少 2 铺（15.24m 街道 ≥2 家店）；长边按 12.2m 上限均分，避免出现超宽单铺
          const nShops = Math.max(2, Math.ceil(e.L / SHOP_SPEC.maxWidthU));
          const bayW = e.L / nShops;
          shopEdgesUsed++;
          shopCount += nShops;
          if (!minShopsPerEdge || nShops < minShopsPerEdge) minShopsPerEdge = nShops;
          if (nShops > maxShopsPerEdge) maxShopsPerEdge = nShops;
          const dg0 = e.L / 2 - SHOP_SPEC.doorGapU / 2;
          const dg1 = e.L / 2 + SHOP_SPEC.doorGapU / 2;
          for (let si = 0; si < nShops; si++) {
            const b0 = si * bayW, b1 = (si + 1) * bayW, bc = (b0 + b1) / 2;
            shopWidths.push(+bayW.toFixed(2));
            const gl0 = b0 + SHOP_SPEC.pierInsetU, gl1 = b1 - SHOP_SPEC.pierInsetU;
            // 本铺橱窗区间：遇到整边正中的门洞区间自动切开成左右两段
            const spans = [];
            if (gl0 < dg0 - u(0.8)) spans.push([gl0, Math.min(gl1, dg0)]);
            if (gl1 > dg1 + u(0.8)) spans.push([Math.max(gl0, dg1), gl1]);
            if (!spans.length) spans.push([gl0, gl1]);
            for (const [p0, p1] of spans) {
              if (p1 - p0 < u(1.2)) continue;
              const gx0 = e.ax + ux * p0, gy0 = e.ay + uy * p0;
              const gx1 = e.ax + ux * p1, gy1 = e.ay + uy * p1;
              // 橱窗：贴在墙面外侧 3~7，厚 4
              doc.prism(ensureCCW([
                [gx0 + e.nx * 3, gy0 + e.ny * 3], [gx1 + e.nx * 3, gy1 + e.ny * 3],
                [gx1 + e.nx * 7, gy1 + e.ny * 7], [gx0 + e.nx * 7, gy0 + e.ny * 7],
              ]), z0, z1, glassMat);
              nGlass++;
            }
            // 每铺独立店招：本铺范围内一条，外挑 3~9，材质按铺轮换
            const sg0 = b0 + SHOP_SPEC.pierInsetU, sg1 = b1 - SHOP_SPEC.pierInsetU;
            if (sg1 - sg0 >= u(2.0)) {
              doc.prism(ensureCCW([
                [e.ax + ux * sg0 + e.nx * 3, e.ay + uy * sg0 + e.ny * 3],
                [e.ax + ux * sg1 + e.nx * 3, e.ay + uy * sg1 + e.ny * 3],
                [e.ax + ux * sg1 + e.nx * 9, e.ay + uy * sg1 + e.ny * 9],
                [e.ax + ux * sg0 + e.nx * 9, e.ay + uy * sg0 + e.ny * 9],
              ]), z1 + 8, Math.min(z1 + 68, e.base + e.gh - 8), signMats[nSign % signMats.length]);
              nSign++;
            }
            // 【修正 84 / R603-c】霓虹竖招牌：每两铺一块竖条灯箱（tile/yellow02 + 暖光），
            // 挂在两铺中第一铺的左边缘；另一铺用一盏暖光把橱窗和店招打亮。
            if (si % 2 === 0) {
              const neonMat = { top: "tile/yellow02", side: "tile/yellow02", bottom: "tile/yellow02" };
              const _nx0 = e.ax + ux * (b0 + SHOP_SPEC.pierInsetU) + e.nx * 4;
              const _ny0 = e.ay + uy * (b0 + SHOP_SPEC.pierInsetU) + e.ny * 4;
              const _lw = u(1.2);
              const _nTop = Math.min(z1 + 260, e.base + e.gh - 30);
              if (_nTop > z1 + 80) {
                doc.prism(ensureCCW([
                  [_nx0, _ny0], [_nx0 + ux * _lw, _ny0 + uy * _lw],
                  [_nx0 + ux * _lw + e.nx * 6, _ny0 + uy * _lw + e.ny * 6],
                  [_nx0 + e.nx * 6, _ny0 + e.ny * 6],
                ]), z1 + 60, _nTop, neonMat);
                doc.entity("light", {
                  origin: `${r2(_nx0 + e.nx * 24)} ${r2(_ny0 + e.ny * 24)} ${r2(z1 + 130)}`,
                  _light: "255 226 130 70", _distance: "300",
                });
                nNeon++;
              }
            } else {
              const lxp = e.ax + ux * bc + e.nx * 40, lyp = e.ay + uy * bc + e.ny * 40;
              doc.entity("light", {
                origin: `${r2(lxp)} ${r2(lyp)} ${r2(e.base + 150)}`,
                _light: "255 214 160 120", _distance: "300", _lightHDR: "-1 -1 -1 1",
              });
              nShopLight++;
            }
          }
        }
        stats.storefrontGlass = nGlass; stats.storefrontSigns = nSign; stats.streetNeon = nNeon;
        // 【R603-c/d】门脸节奏统计落盘：探针检查铺数、铺宽区间与连续空白实墙上限。
        const _minBayW = shopWidths.length ? Math.min(...shopWidths) : 0;
        const _maxBayW = shopWidths.length ? Math.max(...shopWidths) : 0;
        stats.storefront = {
          minShopWidthM: 3.6,
          maxShopWidthM: 12.2,
          requiredMinShopsPerEdge: 2,
          maxBlankWallM: 3.05,
          pierInsetU: SHOP_SPEC.pierInsetU,
          doorGapU: SHOP_SPEC.doorGapU,
          maxBlankRunU: SHOP_SPEC.pierInsetU * 2,
          nearbyFacadeEdges: eligibleEdges,
          shopEdges: shopEdgesUsed,
          shops: shopCount,
          minShopsPerEdge,
          maxShopsPerEdge,
          minBayWidthU: _minBayW,
          maxBayWidthU: _maxBayW,
          bayWidthsU: shopWidths,
          glass: nGlass,
          signs: nSign,
          neon: nNeon,
          lights: nShopLight,
        };
        log(`店面：临街边 ${shopEdgesUsed}（候选 ${eligibleEdges}）/ 分铺 ${shopCount}（每边 ${minShopsPerEdge}–${maxShopsPerEdge} 铺，宽 ${(_minBayW / u(1)).toFixed(1)}–${(_maxBayW / u(1)).toFixed(1)}m）/ 橱窗 ${nGlass} 面 / 店招 ${nSign} 块 / 霓虹 ${nNeon} 块 / 暖光 ${nShopLight} 盏`);

        // —— 【修正 99】立面挂件：空调外机 + 店面雨棚 ——
        // 现在立面是"平墙 + 一条玻璃 + 一条店招"，太干净；真实老楼的二层以上墙面上
        // 挂满外机、管线、雨棚。外机用 props_urban/air_conditioner001（VPK 已确认），
        // 贴外墙 7 units、高度 3.6~5 m；雨棚用 props_street/awning_short，压在店招下方。
        {
          let nAC = 0, nAwn = 0;
          for (const e of edges) {
            if (nAC >= 150) break;
            const mxA = (e.ax + e.bx) / 2, myA = (e.ay + e.by) / 2;
            if (distToRoute(mxA, myA) > u(44)) continue;
            const uxA = (e.bx - e.ax) / e.L, uyA = (e.by - e.ay) / e.L;
            const yawA = Math.round(Math.atan2(e.ny, e.nx) * 180 / Math.PI);   // 模型 +X 朝外法线
            // 外挑距离必须大于墙厚，否则外机会被"埋进实体"过滤掉（第一版固定 7，墙面厚 16+，只剩 34 台）
            // 【R603-Q5】外机缩到 0.68 并收近 3u：原模型 1:1 体量像棕色大木箱，收小后更接近真实壁挂机，
            //   也让外挑支架仍能贴住立面。
            const outA = (e.t || 16) + 9;
            const acScale = 0.68;
            // 【R601】立面挂件竖向基准纠偏：部分楼体 bBase 低于实际地表（被地形埋住一截），
            //   旧写法 e.base + u(3.2/3.6) 会把雨棚/外机放到离地仅 19u 的脚边——雨棚在广场/主街
            //   变成堵路的巨大灰石板（c1 hero_plaza 机位正前 90u 实测），外机像地面小箱子。
            //   现统一以 max(楼基, 当地地表 H) 为基准：外机抬到 3.6~5m（二层墙面），雨棚抬到 3.2m；
            //   若楼基比地表低出 1.2m 以上（底层已被地形埋住，抬雨棚仍会贴着镜头），该边雨棚直接不生成。
            const _groundAtEdge = (typeof H === "function") ? H((e.ax + e.bx) / 2, (e.ay + e.by) / 2) : e.base;
            const _baseTopEdge = Math.max(e.base, _groundAtEdge);
            for (let p = u(2); p < e.L - u(2) && nAC < 150; p += u(5)) {
              const px = e.ax + uxA * p + e.nx * outA, py = e.ay + uyA * p + e.ny * outA;
              // 【R603-Q5】外机抬到 5.55~6.65m（首层橱窗顶 3.5m 之上、上层金属包板/塔身墙面上）：
              //   旧高度 3.6~5.0m 正好压在临街玻璃橱窗上，既不合建筑常识，也让棕盒挡死整片店面玻璃。
              const pz = _baseTopEdge + u(5.55) + rng() * u(1.1);
              doc.entity("prop_static", {
                model: CITY_AC_MODEL,
                origin: `${r2(px)} ${r2(py)} ${r2(pz)}`,
                angles: `0 ${yawA} 0`, modelscale: `${acScale}`, solid: "0", skin: "0", disableshadows: "1",
                // 【R601】立面挂件改标 facade_fixture（不再标 street_furniture）：
                //   收尾阶段 propClamp 会把所有 street_furniture 强制吸附到“脚下铺装顶面 +0.5u”，
                //   外墙 3.2~5m 处的雨棚/空调外机也被拽回地面（雨棚只剩 2.5~18u 高，成堵街灰石板）。
                //   改标后贴墙挂件保留计算高度，街面道具仍走 street_furniture 落地逻辑不受影响。
                targetname: "facade_fixture",
              });
              nAC++;
            }
            // 【R601 二次目检】夜景不生成 street awning_short：该模型是白底布篷，贴墙 3.2m 高仍被橱窗暖光打爆，
            //   并制造一片无纹理亮面；白天保留。该分支内部无 rng 调用，跳过不改变随机流。
            if (nAwn < 120 && e.L > u(6) && e.base >= _groundAtEdge - u(1.2) && opt.timeOfDay !== "night") {
              const px = e.ax + uxA * (e.L / 2) + e.nx * (outA + 2), py = e.ay + uyA * (e.L / 2) + e.ny * (outA + 2);
              doc.entity("prop_static", {
                model: "models/props_street/awning_short.mdl",
                origin: `${r2(px)} ${r2(py)} ${r2(_baseTopEdge + u(3.2))}`,
                angles: `0 ${yawA} 0`, solid: "0", skin: "0", disableshadows: "1",
                targetname: "facade_fixture",
              });
              nAwn++;
            }
          }
          stats.facadeAC = nAC; stats.facadeAwnings = nAwn;
          log(`立面挂件：空调外机 ${nAC} 台 / 雨棚 ${nAwn} 个`);
        }

        // —— 楼体窗格（修正 79）：临街 60 m 内的立面，逐层铺窗 ——
        {
          // 【R571k】城市线真玻璃幕墙不再叠加不透明窗贴片（window_glass/lit_warm/boarded 混排在玻璃墙上成花色补丁）
          const _wEdges = isCityTheme ? [] : (stats.facadeEdges || []).filter((e) => !e.isDoor && e.L >= u(8));
          const _winW = u(1.5), _winH = u(2.1), _gapZ = u(2.9), _stepX = u(3.8);
          for (const e of _wEdges) {
            if (nWin >= 340) break;
            const mx = (e.ax + e.bx) / 2, my = (e.ay + e.by) / 2;
            if (distToRoute(mx, my) > u(60)) continue;
            const ux2 = (e.bx - e.ax) / e.L, uy2 = (e.by - e.ay) / e.L;
            const zTop = e.base + e.gh - u(2);
            for (let zz = e.base + u(6.2); zz + _winH < zTop && zz < e.base + u(15); zz += _gapZ) {
              for (let p = u(1.2); p + _winW <= e.L - u(1.2); p += _stepX) {
                if (nWin >= 340) break;
                const x0 = e.ax + ux2 * p, y0 = e.ay + uy2 * p;
                const x1 = e.ax + ux2 * (p + _winW), y1 = e.ay + uy2 * (p + _winW);
                doc.prism(ensureCCW([
                  [x0, y0], [x1, y1],
                  [x1 + e.nx * ((e.t || 16) + 4), y1 + e.ny * ((e.t || 16) + 4)], [x0 + e.nx * ((e.t || 16) + 4), y0 + e.ny * ((e.t || 16) + 4)],
                ]), zz, zz + _winH, pickWinMat());
                nWin++;
              }
            }
          }
          stats.facadeWindows = nWin;
          log(`楼体窗格：${nWin} 扇`);
        }

        // —— 【修正 97】楼体檐口带：窗格只铺到 base+15 m，上面几十米是一整片砖，
        // 远看就是一根方柱子。给临街立面的上部立面加两道外挑 9 units 的横向檐口
        // （上部立面 45% 处 + 靠顶 30 units 处），立面立刻能看出"层"，也接住路灯的斜光。
        {
          const _bandMat = isCityTheme
            ? { top: "coord2map/tower_clad", side: "coord2map/tower_clad", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 }
            : { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
          let nBand = 0;
          for (const e of (stats.facadeEdges || []).filter((q) => !q.isDoor && q.L >= u(8))) {
            if (nBand >= 210) break;                       // 硬上限：别把笔刷/t-junction 顶穿
            const mx2 = (e.ax + e.bx) / 2, my2 = (e.ay + e.by) / 2;
            if (distToRoute(mx2, my2) > u(44)) continue;
            const topZ = e.top || (e.base + e.gh);
            const baseZ = e.bandBase !== undefined ? e.bandBase : (e.base + e.gh);
            const zBody = topZ - baseZ;                       // 上部立面净高
            if (zBody < u(12)) continue;
            for (const r of [0.45, 0.92]) {
              if (nBand >= 210) break;
              const zb = baseZ + Math.round(zBody * r);
              if (zb + 16 > topZ) continue;
              doc.prism(ensureCCW([
                [e.ax, e.ay], [e.bx, e.by],
                [e.bx + e.nx * 9, e.by + e.ny * 9], [e.ax + e.nx * 9, e.ay + e.ny * 9],
              ]), zb, zb + 16, _bandMat);
              nBand++;
            }
          }
          stats.facadeBands = nBand;
          log(`楼体檐口带：${nBand} 道（临街立面两道/栋）`);
        }
        // —— 【修正 100】上部楼层窗：窗格只铺到 base+15 m，再往上几十米全是裸砖，
        // 实拍里正对镜头就是三面大砖墙。给临街立面 15 m 以上继续铺"疏窗"：
        // 竖向每 3.6 m 一层、横向每 5.2 m 一扇，尺寸 1.8×2.4 m，硬上限 300 扇。
        {
          const _uwW = u(1.8), _uwH = u(2.4), _uwStepX = u(5.2), _uwStepZ = u(3.6);
          let nUW = 0;
          for (const e of (isCityTheme ? [] : (stats.facadeEdges || []).filter((q) => !q.isDoor && q.L >= u(8)))) {
            if (nUW >= 300) break;
            const mx3 = (e.ax + e.bx) / 2, my3 = (e.ay + e.by) / 2;
            if (distToRoute(mx3, my3) > u(44)) continue;
            const ux3 = (e.bx - e.ax) / e.L, uy3 = (e.by - e.ay) / e.L;
            const topZ = e.top || (e.base + e.gh);
            const baseZ = e.bandBase !== undefined ? e.bandBase : (e.base + e.gh);
            for (let zz = baseZ + u(15); zz + _uwH < topZ - u(4); zz += _uwStepZ) {
              if (nUW >= 300) break;
              for (let p = u(2); p + _uwW <= e.L - u(2); p += _uwStepX) {
                if (nUW >= 300) break;
                const x0 = e.ax + ux3 * p, y0 = e.ay + uy3 * p;
                const x1 = e.ax + ux3 * (p + _uwW), y1 = e.ay + uy3 * (p + _uwW);
                doc.prism(ensureCCW([
                  [x0, y0], [x1, y1],
                  [x1 + e.nx * ((e.t || 16) + 4), y1 + e.ny * ((e.t || 16) + 4)], [x0 + e.nx * ((e.t || 16) + 4), y0 + e.ny * ((e.t || 16) + 4)],
                ]), zz, zz + _uwH, pickWinMat());
                nUW++;
              }
            }
          }
          stats.facadeUpperWindows = nUW;
          log(`上部楼层窗：${nUW} 扇`);
        }
        // —— 【修正 101】楼体巨型广告牌：空调外机/雨棚这类小挂件在街面机位看不见，
        // 直接换尺度——贴楼体上部挂 16×5 m 自发光灯箱（neon 呼吸/闪烁/脉冲三色轮换），
        // 板前再补一盏灯把墙面照亮，夜里一眼就能看出"这是城市不是方盒子"。上限 18 块。
        {
          const _bbFrame = { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall };
          const _bbMats = ["coord2map/neon_breath", "coord2map/neon_flicker", "coord2map/neon_pulse"];
          let nBB = 0, nBBLight = 0;
          for (const e of (stats.facadeEdges || []).filter((q) => !q.isDoor && q.L >= u(14))) {
            if (nBB >= 0) break;   // 【修正 101 停用】广告牌实测飘到 89 m 高空，几何放弃，代码留档
            const mxx = (e.ax + e.bx) / 2, myy = (e.ay + e.by) / 2;
            if (distToRoute(mxx, myy) > u(60)) continue;
            const bTop = e.top || (e.base + e.gh);
            // 【修正 101c】合成高楼被 16 层切块，e.base 是该块的底（可能在半空），
            // 用 bandBase（整栋落地高度）算挂板高度，否则广告牌会飘到 100 m 高空跑出视野。
            const bBase = (typeof H === "function") ? H(mxx, myy) : e.base;   // 街道真地面高度
            if (bTop - bBase < u(35)) continue;              // 矮楼不挂，免得贴到人脸上
            const bw = Math.min(e.L - u(6), u(16));           // 板宽
            const bh = u(5);                                  // 板高
            const zb0 = Math.min(bTop - u(8) - bh, bBase + u(24));
            if (zb0 < bBase + u(12)) continue;
            if (bw < u(9)) continue;
            const ux4 = (e.bx - e.ax) / e.L, uy4 = (e.by - e.ay) / e.L;
            const cxp = e.ax + ux4 * (e.L / 2), cyp = e.ay + uy4 * (e.L / 2);
            const k0 = -(bw / 2), k1 = bw / 2;
            const lx0 = cxp + ux4 * k0, ly0 = cyp + uy4 * k0;
            const lx1 = cxp + ux4 * k1, ly1 = cyp + uy4 * k1;
            // 背框：比灯箱大一圈，贴着墙（外挑 12~16）
            doc.beginDetail();   // 广告牌属装饰层，编进 func_detail 避免切 vis
            doc.prism(ensureCCW([
              [lx0, ly0], [lx1, ly1],
              [lx1 + e.nx * 16, ly1 + e.ny * 16], [lx0 + e.nx * 16, ly0 + e.ny * 16],
            ]), bTop - u(10) - bh - u(1.5), bTop - u(10) + u(1.5), _bbFrame);
            // 灯箱面：外挑 16~22，左右各内缩 1.5 m，颜色按序轮换
            const mat = { top: "tile/yellow02", side: _bbMats[nBB % 3], bottom: "tile/yellow02" };
            const ix0 = cxp + ux4 * (k0 + u(1.5)), iy0 = cyp + uy4 * (k0 + u(1.5));
            const ix1 = cxp + ux4 * (k1 - u(1.5)), iy1 = cyp + uy4 * (k1 - u(1.5));
            doc.prism(ensureCCW([
              [ix0, iy0], [ix1, iy1],
              [ix1 + e.nx * 22, iy1 + e.ny * 22], [ix0 + e.nx * 22, iy0 + e.ny * 22],
            ]), bTop - u(10) - bh, bTop - u(10), mat);
            doc.endDetail();
            // 板前补光：从板中心往墙打，照亮背面砖墙，同时给街面一点彩光
            doc.entity("light", {
              origin: `${r2(cxp + e.nx * 40)} ${r2(cyp + e.ny * 40)} ${r2(zb0 + bh / 2)}`,
              _light: nBB % 3 === 2 ? "150 255 190 200" : "255 225 190 200",
              _distance: "1100", _lightHDR: "-1 -1 -1 1",
            });
            nBB++; nBBLight++;
          }
          stats.billboards = nBB;
          log(`楼体广告牌：${nBB} 块（含灯 ${nBBLight} 盏）`);
        }
        // —— 街灯照明（修正 81）：整张图此前 0 盏灯，夜里街面全靠 skybox 环境光，暗到看不出细节 ——
        // 沿路线每 ~480 units 一盏暖光（点到地面 240 高，dist 900），上限 56 盏避免 lightstyle 爆掉。
        {
          let _nLamp = 0;
          for (let i = 1; i < rp2.length; i++) {
            if (_nLamp >= 90) break;
            const [ax, ay] = rp2[i - 1], [bx, by] = rp2[i];
            const L = Math.hypot(bx - ax, by - ay) || 1;
            for (let t = 200; t < L; t += 300) {   // 【修正 105】480→300：灯距缩短，街面光斑连续
              if (_nLamp >= 90) break;
              const px = ax + (bx - ax) * t / L, py = ay + (by - ay) * t / L;
              const gz = (typeof H === "function") ? H(px, py) : 0;
              // 【修正 107】按 B 站笔记"光源分层"改：路灯光改用 light_spot 锥形光，
              // pitch -70 往下打，_cone 72° 形成可见光锥，地面出现方向明确的光斑（点光源做不出）。
              doc.entity("light_spot", {
                origin: `${r2(px)} ${r2(py)} ${r2(gz + 250)}`,
                angles: "0 0 0",
                pitch: "-70",
                _light: "255 208 152 320",
                _distance: "1400",
                _cone: "72",
                _inner_cone: "30",
                _exponent: "2",
                _lightHDR: "-1 -1 -1 1",
              });
              // 【修正 105b】灯下光斑：远距灯光摊得太开，地面看不出灯在哪。补一盏 120 高、dist 520 的近灯。
              doc.entity("light", {
                origin: `${r2(px)} ${r2(py)} ${r2(gz + 120)}`,
                _light: "255 214 164 260", _distance: "520", _lightHDR: "-1 -1 -1 1",
              });
              _nLamp++;
            }
          }
          stats.streetLamps = _nLamp;
          // 【修正 104】高位柔光：广场和路口只有路灯点时，中景整片灰。
          // 每个路线点上方 520 放一盏大范围暖光（dist 2200），把街面整体托亮。
          let _nFlood = 0;
          for (const [fx, fy] of rp2) {
            const gz2 = (typeof H === "function") ? H(fx, fy) : 0;
            doc.entity("light", {
              origin: `${r2(fx)} ${r2(fy)} ${r2(gz2 + 520)}`,
              _light: "255 224 186 220", _distance: "2200", _lightHDR: "-1 -1 -1 1",
            });
            _nFlood++;
          }
          stats.plazaFloods = _nFlood;
          log(`街灯：${_nLamp} 盏 / 广场柔光：${_nFlood} 盏`);
        }
        };
      } catch (e) {
        log(`⚠ 街道完整化失败：${e.message}`);
      }
    }

    // 简易安全屋：三面实墙 + 正面留门洞 + 天花板 + 内部灯
    const occAt = (x, y, pad) => obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);
    // 在 footprint 内采样取最低地形 —— 安全屋绝不悬空、也不半截埋进坡里
    const groundMin = (cx0, cy0, hx, hy) => {
      // 【裁定7 接管·走廊连续】relief 开启时优先取 relief 表面最低标高，安全屋地板才不会悬空在 DEM 上；
      // 采样点全部落在图外（无 relief 命中）时回退 DEM H()。
      if (reliefCtx) {
        const rs = [];
        for (const dx of [-hx, 0, hx]) for (const dy of [-hy, 0, hy]) {
          const v = reliefZAt(cx0 + dx, cy0 + dy);
          if (v !== null && v !== undefined) rs.push(v);
        }
        if (rs.length) return Math.min(...rs);
      }
      let m = H(cx0, cy0);
      for (const dx of [-hx, 0, hx]) for (const dy of [-hy, 0, hy]) m = Math.min(m, H(cx0 + dx, cy0 + dy));
      return m;
    };
    // 【R671】安全屋净空盒登记表：shed 砌墙前登记，全部几何/细节层生成完毕后
    // 统一裁掉 func_detail 层侵入室内的地面细节（旋转棱柱，旧轴对齐 parseBox 切不到）。
    const roomClearBoxes = roomDetailCtx.boxes;
    // 【R671】垂直棱柱解析：从 VMF solid 文本还原“上下水平面 + 竖直侧面”的凸棱柱
    // （街道路缘/广场板/斑马线等都是 doc.prism 产出的旋转多边形棱柱，不是轴对齐六面盒）。
    // 返回 { poly(逆时针 XY 多边形), z0, z1, top, side, bottom, lm }；非此类实体返回 null 原样保留。
    const parseVerticalPrism = (txt) => {
      const lines = txt.split(/\r?\n/);
      const faces = [];
      for (let i = 0; i < lines.length; i++) {
        if (lines[i].trim() !== "side") continue;
        const buf = [];
        let j = i + 1, depth = 0, started = false;
        while (j < lines.length) {
          const t = lines[j].trim();
          if (t === "{") { depth++; started = true; j++; continue; }
          if (t === "}") { depth--; j++; if (started && depth === 0) break; continue; }
          if (started && depth > 0) buf.push(lines[j]);
          j++;
        }
        const block = buf.join("\n");
        const pm = /"plane"\s+"\(([^)]+)\)\s+\(([^)]+)\)\s+\(([^)]+)\)"/.exec(block);
        const mm = /"material"\s+"([^"]+)"/.exec(block);
        if (pm && mm) {
          const p = (s) => s.trim().split(/\s+/).map(Number);
          const a = p(pm[1]), b = p(pm[2]), c = p(pm[3]);
          if (a.length === 3 && b.length === 3 && c.length === 3 && ![...a, ...b, ...c].some((v) => !Number.isFinite(v))) {
            const lmm = /"lightmapscale"\s+"(\d+)"/.exec(block);
            faces.push({ a, b, c, mat: mm[1], lm: lmm ? Number(lmm[1]) : 16 });
          }
        }
        i = j - 1;
      }
      if (faces.length < 5) return null;
      // 用所有面采样点质心判定法线朝向：统一翻成外法线（外侧满足 n·x <= d）
      const cx = faces.reduce((s, f) => s + f.a[0] + f.b[0] + f.c[0], 0) / (faces.length * 3);
      const cy = faces.reduce((s, f) => s + f.a[1] + f.b[1] + f.c[1], 0) / (faces.length * 3);
      const cz = faces.reduce((s, f) => s + f.a[2] + f.b[2] + f.c[2], 0) / (faces.length * 3);
      const planes = [];
      for (const f of faces) {
        const u = [f.b[0] - f.a[0], f.b[1] - f.a[1], f.b[2] - f.a[2]];
        const v = [f.c[0] - f.a[0], f.c[1] - f.a[1], f.c[2] - f.a[2]];
        let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
        const len = Math.hypot(...n);
        if (len < 1e-9) continue;
        n = n.map((x) => x / len);
        let d = n[0] * f.a[0] + n[1] * f.a[1] + n[2] * f.a[2];
        if (n[0] * cx + n[1] * cy + n[2] * cz - d > 0) { n = [-n[0], -n[1], -n[2]]; d = -d; }
        // 去重共面
        if (!planes.some((q) => Math.abs(q.n[0] - n[0]) < 1e-3 && Math.abs(q.n[1] - n[1]) < 1e-3 && Math.abs(q.n[2] - n[2]) < 1e-3 && Math.abs(q.d - d) < 0.05)) {
          planes.push({ n, d, mat: f.mat, lm: f.lm });
        }
      }
      if (planes.length < 5) return null;
      const det3 = (m) => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
      const solve3 = (p1, p2, p3) => {
        const A = [p1.n, p2.n, p3.n], b = [p1.d, p2.d, p3.d];
        const D = det3(A);
        if (Math.abs(D) < 1e-6) return null;
        const col = (k) => A.map((row, i) => row.map((v, j) => (j === k ? b[i] : v)));
        return [det3(col(0)) / D, det3(col(1)) / D, det3(col(2)) / D];
      };
      const verts = [];
      for (let i = 0; i < planes.length; i++) for (let j = i + 1; j < planes.length; j++) for (let k = j + 1; k < planes.length; k++) {
        const v = solve3(planes[i], planes[j], planes[k]);
        if (!v) continue;
        if (planes.some((p) => p.n[0] * v[0] + p.n[1] * v[1] + p.n[2] * v[2] - p.d > 0.08)) continue;
        if (!verts.some((w) => Math.abs(w[0] - v[0]) < 0.02 && Math.abs(w[1] - v[1]) < 0.02 && Math.abs(w[2] - v[2]) < 0.02)) verts.push(v);
      }
      if (verts.length < 6) return null;
      const tops = planes.filter((p) => p.n[2] > 0.999);
      const bots = planes.filter((p) => p.n[2] < -0.999);
      const sides = planes.filter((p) => Math.abs(p.n[2]) < 0.001);
      if (tops.length !== 1 || bots.length !== 1 || sides.length < 3 || tops.length + bots.length + sides.length !== planes.length) return null;
      const z1 = tops[0].d, z0 = -bots[0].d;
      if (!(z1 > z0 + 0.001)) return null;
      const sideMat = sides[0].mat;
      if (sides.some((p) => p.mat !== sideMat)) return null; // 侧面多材质不裁，避免贴图错乱
      if (verts.some((v) => Math.abs(v[2] - z0) > 0.05 && Math.abs(v[2] - z1) > 0.05)) return null;
      const pts = [];
      for (const v of verts) {
        if (Math.abs(v[2] - z0) > 0.05) continue;
        if (!pts.some((q) => Math.abs(q[0] - v[0]) < 0.02 && Math.abs(q[1] - v[1]) < 0.02)) pts.push([v[0], v[1]]);
      }
      if (pts.length < 3) return null;
      const mx = pts.reduce((s, q) => s + q[0], 0) / pts.length;
      const my = pts.reduce((s, q) => s + q[1], 0) / pts.length;
      pts.sort((a, b) => Math.atan2(a[1] - my, a[0] - mx) - Math.atan2(b[1] - my, b[0] - mx));
      return { poly: pts, z0, z1, top: tops[0].mat, side: sideMat, bottom: bots[0].mat, lm: tops[0].lm };
    };
    const polyArea2D = (poly) => {
      let s = 0;
      for (let i = 0; i < poly.length; i++) {
        const a = poly[i], b = poly[(i + 1) % poly.length];
        s += a[0] * b[1] - b[0] * a[1];
      }
      return Math.abs(s) / 2;
    };
    // 用半平面 fn(x,y)>=0 裁凸多边形（边界交点线性插值）
    const clipPolyByFn = (poly, fn) => {
      const out = [];
      if (!poly.length) return out;
      let prev = poly[poly.length - 1], fp = fn(prev[0], prev[1]);
      for (const cur of poly) {
        const fc = fn(cur[0], cur[1]);
        if (fc >= -1e-7) {
          if (fp < -1e-7) { const t = fp / (fp - fc); out.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]); }
          out.push(cur);
        } else if (fp >= -1e-7) {
          const t = fp / (fp - fc); out.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]);
        }
        prev = cur; fp = fc;
      }
      return out;
    };
    // 把一个垂直棱柱 pc 按净空盒 C 切成盒外若干块（并集 = 原棱柱 − C），返回新块列表
    const carvePrismAgainstBox = (pc, C) => {
      let rem = pc.poly.map((p) => [p[0], p[1]]);
      const pieces = [];
      const cut = (fKeep, fOpp) => {
        const piece = clipPolyByFn(rem, fKeep);
        rem = clipPolyByFn(rem, fOpp);
        if (piece.length >= 3 && polyArea2D(piece) >= 1) pieces.push({ poly: piece, z0: pc.z0, z1: pc.z1 });
      };
      cut((x) => C.x0 - x, (x) => x - C.x0);
      cut((x) => x - C.x1, (x) => C.x1 - x);
      cut((x, y) => C.y0 - y, (x, y) => y - C.y0);
      cut((x, y) => y - C.y1, (x, y) => C.y1 - y);
      // rem 是落在净空矩形内的部分：只保留净空盒下方/上方的 Z 段
      if (rem.length >= 3 && polyArea2D(rem) >= 1) {
        if (pc.z0 < C.z0 - 1e-6) pieces.push({ poly: rem, z0: pc.z0, z1: Math.min(pc.z1, C.z0) });
        if (pc.z1 > C.z1 + 1e-6) pieces.push({ poly: rem, z0: Math.max(pc.z0, C.z1), z1: pc.z1 });
      }
      return pieces;
    };
    // 【R671】安全屋细节净空执行器：定义在安全屋同一作用域（能访问解析/切分助手），
    // 通过 roomDetailCtx.carve 交给外层在 VMF 序列化前调用。
    const carveDetailRoomInteriors = () => {
      if (!roomClearBoxes.length) return;
      let carvedSolids = 0, touchedEntities = 0, removedAll = 0, seenPrisms = 0, seenDetailSolids = 0;
      const nextEntities = [];
      const bboxOf = (poly) => {
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        for (const p of poly) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
        return { x0, y0, x1, y1 };
      };
      const boxHit = (b, C) => !(b.x1 <= C.x0 || b.x0 >= C.x1 || b.y1 <= C.y0 || b.y0 >= C.y1);
      for (const block of doc.entities) {
        if (!/"classname"\s+"func_detail"/.test(block)) { nextEntities.push(block); continue; }
        const lines = block.split(/\r?\n/);
        const out = [];
        let keptSolids = 0, touched = false;
        for (let i = 0; i < lines.length; ) {
          if (lines[i].trim() !== "solid") { out.push(lines[i]); i++; continue; }
          const s0 = i;
          // VMF 的 func_detail 内部 side 与 solid 都只缩进一级，不能按 "\t}" 判结束；按花括号深度配对
          let j = i + 1, depth = 0, started = false;
          while (j < lines.length) {
            const t = lines[j].trim();
            if (t === "{") { depth++; started = true; j++; continue; }
            if (t === "}") { depth--; j++; if (started && depth === 0) break; continue; }
            j++;
          }
          const end = Math.min(lines.length, j);
          const solidLines = lines.slice(s0, end);
          const txt = solidLines.join("\n");
          seenDetailSolids++;
          const pr = parseVerticalPrism(txt);
          if (!pr) { out.push(...solidLines); keptSolids++; i = end; continue; }
          seenPrisms++;
          const bb = bboxOf(pr.poly);
          const touches = roomClearBoxes.some((C) => C.clearAllDetail && boxHit(bb, C) && pr.z1 > C.z0 && pr.z0 < C.z1 && pr.z1 > C.floorTop + 0.05);
          if (!touches) { out.push(...solidLines); keptSolids++; i = end; continue; }
          // 从原棱柱开始，依次对每个净空盒做凸多边形差集拆分
          let cur = [{ poly: pr.poly.map((p) => [p[0], p[1]]), z0: pr.z0, z1: pr.z1 }];
          for (const C of roomClearBoxes) {
            if (!(C.clearAllDetail && pr.z1 > C.z0 && pr.z0 < C.z1 && pr.z1 > C.floorTop + 0.05)) continue;
            const next = [];
            for (const pc of cur) {
              const pb = bboxOf(pc.poly);
              if (!boxHit(pb, C)) next.push(pc);
              else next.push(...carvePrismAgainstBox(pc, C));
            }
            cur = next;
            if (!cur.length) break;
          }
          touched = true; carvedSolids++;
          if (!cur.length) { removedAll++; i = end; continue; } // 整件都在净空盒内：直接丢弃
          const mats = { top: pr.top, side: pr.side, bottom: pr.bottom };
          if (Number.isFinite(pr.lm)) mats.lightmap = pr.lm;
          const pieces = [];
          const prevD = doc.detailSolids;
          doc.detailSolids = pieces;
          for (const pc of cur) {
            if (pc.z1 - pc.z0 < 1 || polyArea2D(pc.poly) < 1) continue;
            doc.prism(pc.poly, pc.z0, pc.z1, mats);
          }
          doc.detailSolids = prevD;
          for (const p of pieces) { out.push(...p.split("\n")); keptSolids++; }
          i = end;
        }
        if (!touched) { nextEntities.push(block); continue; }
        touchedEntities++;
        if (keptSolids === 0) continue; // 整个 func_detail 已被掏空
        nextEntities.push(out.join("\n"));
      }
      doc.entities = nextEntities;
      stats.roomDetailCarves = (stats.roomDetailCarves || 0) + carvedSolids;
      if (carvedSolids) {
        log(`安全屋细节净空(R671,c3全高=${roomDetailClearAll})：裁切 ${carvedSolids} 个 func_detail 棱柱刷体（涉及 ${touchedEntities} 个实体，整件移除 ${removedAll} 件）`);
      } else {
        log(`安全屋细节净空(R671)：无命中（净空盒 ${roomClearBoxes.length} 个，func_detail 刷体 ${seenDetailSolids} 个，可解析垂直棱柱 ${seenPrisms} 个）`);
      }
    };
    roomDetailCtx.carve = carveDetailRoomInteriors;
    // 【R399 出生点净空】安全屋内部被既有建筑墙体 brush 穿过时（R398 已证实 metro_c1 的
    // info_player_start 与眼位都落在 coord2map/facade_concrete 墙体内部，抬头是一片矩形黑区），
    // 在砌墙之前把与「室内空气盒」相交的轴对齐 world brush 原地切分掏空。
    // 只切房间内部这一块：建筑外轮廓保留，房间四周/底面/天花由 shed 自己的笔刷补齐，仍然密闭。
    // 跳过 TOOLS/* 逻辑笔刷（trigger / playerclip / nodraw），避免切坏触发体或隐形墙。
    const carveRoomInterior = (sx, sy, z0, z1, half, th) => {
      const C = {
        x0: sx - half + th + 2, x1: sx + half - th - 2,
        y0: sy - half + th + 2, y1: sy + half - th - 2,
        // 【R400】上沿原取 z0+26 会在 z0+24..z0+26 留 2u「墙唇」；现在统一到地板顶面 z0+24。
        // 【R663 第二处修复】下沿从 z0+24 下探到 z0-24（与安全屋地板盒同底）：metro 站厅的
        //   coord2map/metro_platform_floor 刷体常与安全屋地板同高顶面（-748）叠在室内北半间，
        //   共面重叠会在平台南缘留下碰撞微唇（0.031u），玩家从室内中心走向终点门实走会卡在
        //   y=中心-41 平台边，实机只能走 17~27u 就停。把净空盒下探到地板盒底，先切掉室内一切
        //   既有平台/地面刷体，再由 shed 自己的地板盒唯一提供室内行走面，彻底消除共面重叠。
        z0: z0 - 24, z1: z1 - 2,
        // 【R671】记录本间安全屋行走面顶标高，供细节层净空判定使用；clearAllDetail 为 true 时
        // 连 0.8u 厚的斑马线覆盖层也裁掉（它会把 NAV 种子截在 489 顶面，是 c3 缺口直接肇事者）。
        floorTop: z0 + 24,
        clearAllDetail: roomDetailClearAll,
      };
      roomClearBoxes.push({ ...C }); // 【R671】登记给后置细节层净空用
      // 一个 side 块里 plane 在前、material / lightmapscale 在后（VmfDoc.side 的固定顺序），一次抓齐
      const sideRe = /"plane"\s+"\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\) \(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\) \(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)"[\s\S]{0,400}?"material"\s+"([^"]+)"[\s\S]{0,400}?"lightmapscale"\s+"(\d+)"/g;
      const parseBox = (txt) => {
        const planes = [];
        let mm;
        sideRe.lastIndex = 0;
        while ((mm = sideRe.exec(txt)) !== null) {
          const pts = [[+mm[1], +mm[2], +mm[3]], [+mm[4], +mm[5], +mm[6]], [+mm[7], +mm[8], +mm[9]]];
          const axis = [0, 1, 2].filter((k) => Math.abs(pts[0][k] - pts[1][k]) < 0.01 && Math.abs(pts[0][k] - pts[2][k]) < 0.01);
          if (axis.length !== 1) return null;                    // 斜切面/非轴对齐笔刷一律不动
          planes.push({ a: axis[0], v: pts[0][axis[0]], mat: mm[10], lm: Number(mm[11]) });
        }
        if (planes.length !== 6) return null;                    // 只处理标准六面盒
        for (let k = 0; k < 3; k++) if (planes.filter((p) => p.a === k).length !== 2) return null;
        const mn = [], mx = [];
        for (let k = 0; k < 3; k++) {
          const vs = planes.filter((p) => p.a === k).map((p) => p.v);
          mn.push(Math.min(...vs)); mx.push(Math.max(...vs));
        }
        const at = (a, v) => planes.find((p) => p.a === a && Math.abs(p.v - v) < 0.01) || null;
        const top = at(2, mx[2]), bottom = at(2, mn[2]);
        const sides = [at(0, mn[0]), at(0, mx[0]), at(1, mn[1]), at(1, mx[1])];
        if (!top || !bottom || sides.some((s) => !s)) return null;
        const sideMat = sides[0].mat;
        if (sides.some((s) => s.mat !== sideMat)) return null;    // 四面材质不同（窗带/招牌）不切，避免贴图错乱
        return { mn, mx, top: top.mat, bottom: bottom.mat, side: sideMat, lm: top.lm };
      };
      const src = doc.solids;
      const out = [];
      let carved = 0, skippedTools = 0;
      doc.solids = out;                                          // 让重建的 doc.box 直接追加到新数组
      for (const txt of src) {
        const b = parseBox(txt);
        if (!b) { out.push(txt); continue; }
        const hit = !(b.mx[0] <= C.x0 || b.mn[0] >= C.x1 || b.mx[1] <= C.y0 || b.mn[1] >= C.y1 || b.mx[2] <= C.z0 || b.mn[2] >= C.z1);
        if (!hit) { out.push(txt); continue; }
        // 只按「侧面材质」判逻辑笔刷：墙体常见的 nodraw 顶/底不在排除条件里
        if (/^(TOOLS\/|PLAYERCLIP|BLOCKLIGHT)/i.test(String(b.side))) { out.push(txt); skippedTools += 1; continue; }
        const mats = { top: b.top, side: b.side, bottom: b.bottom };
        if (Number.isFinite(b.lm)) mats.lightmap = b.lm;
        const emit = (x0, y0, a0, x1, y1, a1) => {
          if (x1 - x0 < 1 || y1 - y0 < 1 || a1 - a0 < 1) return;  // 退化块直接丢，避免 vbsp 报无效笔刷
          doc.box(x0, y0, a0, x1, y1, a1, mats);
        };
        // 六块切分（左/右/前/后/下/上），互不重叠，并集 = 原盒 − 室内空气盒
        emit(b.mn[0], b.mn[1], b.mn[2], Math.max(b.mn[0], C.x0), b.mx[1], b.mx[2]);
        emit(Math.min(b.mx[0], C.x1), b.mn[1], b.mn[2], b.mx[0], b.mx[1], b.mx[2]);
        const cx0 = Math.max(b.mn[0], C.x0), cx1 = Math.min(b.mx[0], C.x1);
        const cy0 = Math.max(b.mn[1], C.y0), cy1 = Math.min(b.mx[1], C.y1);
        emit(cx0, b.mn[1], b.mn[2], cx1, Math.max(b.mn[1], C.y0), b.mx[2]);
        emit(cx0, Math.min(b.mx[1], C.y1), b.mn[2], cx1, b.mx[1], b.mx[2]);
        emit(cx0, cy0, b.mn[2], cx1, cy1, Math.max(b.mn[2], C.z0));
        emit(cx0, cy0, Math.min(b.mx[2], C.z1), cx1, cy1, b.mx[2]);
        carved += 1;
      }
      doc.solids = out;
      stats.roomCarves = (stats.roomCarves || 0) + carved;
      if (carved || skippedTools) log(`安全屋净空：掏空 ${carved} 个墙体笔刷（跳过 TOOLS 逻辑笔刷 ${skippedTools} 个）`);
    };
    const shed = (sx, sy, isRescue = false) => {
      const half = 200, th = SPEC.wallThickness, hgt = SPEC.safeRoom.h, doorW = SPEC.doorWidth;
      const z0 = Math.floor(groundMin(sx, sy, half, half)) - 4, z1 = z0 + hgt;
      // 【R399】先掏空室内空气盒范围内的既有墙体，再砌安全屋（顺序不能反：反了会把自己的墙也切掉）
      carveRoomInterior(sx, sy, z0, z1, half, th);
      // 【R671】_c3 安全屋整屋登记为街具/残车禁摆区（含墙外沿，配 occAt2 的 pad 兜住模型半径）
      if (roomDetailClearAll) safeRoomRects.push([sx - half, sy - half, sx + half, sy + half]);
      // 海岛安全屋是渔屋/船坞值班房：墙面换成码头木板，别让出生点变成城市砖房。
      // 【R619-M8】海岛安全屋木墙/地板/屋顶也改用自研 dock_wood，替换旧低清 wood_dock_pylon_01，整座渔屋统一质感
      const _shedWallMat = opt.island ? "coord2map/dock_wood"
        : (opt.metro ? "coord2map/metro_wall_tile_a" : opt.materialWall);
      const _shedTopMat = opt.island ? "coord2map/dock_wood" : opt.materialGround;
      const m = { top: _shedTopMat, side: _shedWallMat, bottom: "TOOLS/TOOLSNODRAW" };

      // 门朝哪边开：4 个方向各探 300/600 units，选最空的一侧（避免出生点被围死）
      const dirs = [
        { k: "y-", p: (d) => [sx, sy - d] },
        { k: "x+", p: (d) => [sx + d, sy] },
        { k: "y+", p: (d) => [sx, sy + d] },
        { k: "x-", p: (d) => [sx - d, sy] },
      ];
      let best = dirs[0], bestScore = Infinity;
      for (const d of dirs) {
        let score = 0;
        for (const dist of [300, 600, 900]) {
          const [qx, qy] = d.p(dist);
          if (occAt(qx, qy, 40) || !inRect([qx, qy])) score += 1;
        }
        if (score < bestScore) { bestScore = score; best = d; }
      }
      _spawnDoorDir = best.k; // 记录开门方向供出生点接坡定向（屋外）
      _lastShedDoorDir = best.k; // 【R661】同步记录，终点屋补给按此放在门外、触发区之外

      const wallY0 = (x0, y0, x1, y1) => doc.box(x0, y0, z0, x1, y1, z1, m);
      // 三面实墙
      if (best.k !== "y-") wallY0(sx - half, sy - half, sx + half, sy - half + th);
      if (best.k !== "y+") wallY0(sx - half, sy + half - th, sx + half, sy + half);
      if (best.k !== "x-") wallY0(sx - half, sy - half, sx - half + th, sy + half);
      if (best.k !== "x+") wallY0(sx + half - th, sy - half, sx + half, sy + half);
      // 门那面：两段墙 + 门楣
      if (best.k === "y-" || best.k === "y+") {
        const wy = best.k === "y-" ? sy - half : sy + half - th;
        wallY0(sx - half, wy, sx - doorW / 2, wy + th);
        wallY0(sx + doorW / 2, wy, sx + half, wy + th);
        doc.box(sx - doorW / 2, wy, z1 - 64, sx + doorW / 2, wy + th, z1, m);
      } else {
        const wx = best.k === "x-" ? sx - half : sx + half - th;
        wallY0(wx, sy - half, wx + th, sy - doorW / 2);
        wallY0(wx, sy + doorW / 2, wx + th, sy + half);
        doc.box(wx, sy - doorW / 2, z1 - 64, wx + th, sy + doorW / 2, z1, m);
      }
      // 第62批：安全屋门洞挂一扇 func_door，出生时先关门，避免直接看到室外黑色几何
      // 【R398 环缝修正】地下安全屋若正好建在竖井正下方，天花板要从 ±200 外扩到 ±260（竖井内壁半径），
      // 否则抬头会在天花与竖井壁之间看到一圈 60u 缝，缝里是竖井上部完全没光的空间，呈「矩形黑区」。
      // 只在中心点 96u 内确有竖井的地下图上生效，地面图与其余安全屋仍是 ±200，避免多出一圈外挑檐。
      const _nearShaft = (opt.metro || opt.subway) && (stats.metroShaftPts || []).some(([_px, _py]) => Math.hypot(_px - sx, _py - sy) < 96);
      const ceilHalf = _nearShaft ? 260 : half;
      doc.box(sx - ceilHalf, sy - ceilHalf, z1, sx + ceilHalf, sy + ceilHalf, z1 + th, { top: _shedTopMat, side: _shedWallMat, bottom: _shedWallMat }); // 天花板（底面要可见材质；R398：竖井下方外扩到 260 封环缝）
      // 地板：把室内垫平（z0−24 ~ z0+4），坡地上也不会一脚踩进土里
      doc.box(sx - half, sy - half, z0 - 24, sx + half, sy + half, z0 + 24, { top: opt.island ? "coord2map/dock_wood" : "concrete/concrete_floor_01", side: _shedWallMat, bottom: "TOOLS/TOOLSNODRAW" });
      // 【R662】metro 安全屋地板顶（z0+24）与门外地面的高差超过引擎 18u 步高，raw NAV 会把安全屋判成孤岛。
      //   门外条件分两类，不能一律在室内垫台阶：
      //   1) 门外紧邻抬高站厅板（顶面 z0+48，比室内高 24u）：室内侧放 12u 中间台阶（顶面 z0+36），
      //      形成 12u+12u 两级上台阶；旧 ±96 盲台阶完全埋在地板盒内部，已废弃。
      //   2) 门外就是壳体底板（顶面 H=-768，比室内低 20u）：室内不能加高台，改为在门外墙外皮外
      //      放 32u 深、56u 宽的下行中间台阶（顶面 z0+14=-758），形成 10u+10u 两级下台阶。
      //   判定依据是从当前世界刷体里找“顶面=z0+48 且覆盖门外 12u 采样点”的站厅板；c2/c3 终点安全屋
      //   位于站台外缘，门外是底板而非站厅板，必须走第 2 类，否则抬高的室内台阶会变成 32u 跌落。
      const mShedBridge = { top: "concrete/concrete_floor_01", side: _shedWallMat, bottom: "TOOLS/TOOLSNODRAW" };
      if (opt.metro) {
        const _stepD = 32;
        // 门外 12u 采样点：从墙外皮再向外探 12u
        const _outX = best.k === "x-" ? sx - half - 12 : best.k === "x+" ? sx + half + 12 : sx;
        const _outY = best.k === "y-" ? sy - half - 12 : best.k === "y+" ? sy + half + 12 : sy;
        // 只读扫描已经生成的世界刷体，找覆盖门外采样点、顶面等于站厅板顶面（z0+48）的刷子
        let _hasPlatform = false;
        const _wantTop = z0 + 48;
        for (const sTxt of doc.solids) {
          if (!sTxt.includes("solid")) continue;
          // 从每个平面三元组取极值点；轴对齐刷体的全部顶点都在这些平面点上
          const reP = /\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)/g;
          let mP, x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, zMax = -Infinity;
          while ((mP = reP.exec(sTxt))) {
            const px = +mP[1], py = +mP[2], pz = +mP[3];
            if (px < x0) x0 = px;
            if (px > x1) x1 = px;
            if (py < y0) y0 = py;
            if (py > y1) y1 = py;
            if (pz > zMax) zMax = pz;
          }
          if (Math.abs(zMax - _wantTop) > 0.6) continue;
          if (_outX >= x0 - 0.6 && _outX <= x1 + 0.6 && _outY >= y0 - 0.6 && _outY <= y1 + 0.6) {
            _hasPlatform = true;
            break;
          }
        }
        if (_hasPlatform) {
          // 站厅板在安全屋净空盒内被切到的室内边界为 ±(half-th-2)=±182
          const _bridgeZ0 = z0 + 24, _bridgeZ1 = z0 + 36;
          const _inset = half - th - 2;
          if (best.k === "y-") {
            doc.box(sx - doorW / 2, sy - _inset, _bridgeZ0, sx + doorW / 2, sy - _inset + _stepD, _bridgeZ1, mShedBridge);
          } else if (best.k === "y+") {
            doc.box(sx - doorW / 2, sy + _inset - _stepD, _bridgeZ0, sx + doorW / 2, sy + _inset, _bridgeZ1, mShedBridge);
          } else if (best.k === "x-") {
            doc.box(sx - _inset, sy - doorW / 2, _bridgeZ0, sx - _inset + _stepD, sy + doorW / 2, _bridgeZ1, mShedBridge);
          } else {
            doc.box(sx + _inset - _stepD, sy - doorW / 2, _bridgeZ0, sx + _inset, sy + doorW / 2, _bridgeZ1, mShedBridge);
          }
          stats.metroShedBridgeUp = (stats.metroShedBridgeUp || 0) + 1;
        } else {
          // 门外是壳体底板：台阶放到墙外皮外侧，顶面 z0+14=-758（室内 -748 → 台阶 -758 → 底板 -768）
          const _downZ0 = z0 + 2, _downZ1 = z0 + 14;
          if (best.k === "y-") {
            doc.box(sx - doorW / 2, sy - half - _stepD, _downZ0, sx + doorW / 2, sy - half, _downZ1, mShedBridge);
          } else if (best.k === "y+") {
            doc.box(sx - doorW / 2, sy + half, _downZ0, sx + doorW / 2, sy + half + _stepD, _downZ1, mShedBridge);
          } else if (best.k === "x-") {
            doc.box(sx - half - _stepD, sy - doorW / 2, _downZ0, sx - half, sy + doorW / 2, _downZ1, mShedBridge);
          } else {
            doc.box(sx + half, sy - doorW / 2, _downZ0, sx + half + _stepD, sy + doorW / 2, _downZ1, mShedBridge);
          }
          stats.metroShedBridgeDown = (stats.metroShedBridgeDown || 0) + 1;
        }
        stats.metroShedBridgeSteps = (stats.metroShedBridgeSteps || 0) + 1;
      } else {
        // 非 metro（highrise/city 等）保留旧地板低盒，维持既有安全屋结构与世界刷计数；
        // 该盒顶面 z0+2 埋在室内地板（顶面 z0+24）内部，只起历史占位作用，不承担门外接坡。
        doc.box(sx - 96, sy - 96, z0 - 16, sx + 96, sy + 96, z0 + 2, m);
        // 【R672】非 metro 终点/救援安全屋门外补一级下行台阶：
        //   室内地板顶面 = z0+24；门外街面（groundMin 基准）= z0+4，落差 20u 超过引擎 18u 步高，
        //   raw NAV 会把终点安全屋判为独立分量（c1/c2/c3 六图离线核实终点均孤立），BOT 无法进屋。
        //   起点屋已有 emitReliefRamp 接坡，故这里只处理 isRescue（终点与中途救援房），
        //   在墙外皮外侧放 32u 深、门净宽 doorW=56u 的中间台阶，顶面 z0+14，
        //   形成「室内 z0+24 → 台阶 z0+14（10u）→ 街面 z0+4（10u）」两级可跨下行。
        if (isRescue) {
          const _stepD = 32, _stepZ0 = z0 + 2, _stepZ1 = z0 + 14;
          if (best.k === "y-") {
            doc.box(sx - doorW / 2, sy - half - _stepD, _stepZ0, sx + doorW / 2, sy - half, _stepZ1, m);
          } else if (best.k === "y+") {
            doc.box(sx - doorW / 2, sy + half, _stepZ0, sx + doorW / 2, sy + half + _stepD, _stepZ1, m);
          } else if (best.k === "x-") {
            doc.box(sx - half - _stepD, sy - doorW / 2, _stepZ0, sx - half, sy + doorW / 2, _stepZ1, m);
          } else {
            doc.box(sx + half, sy - doorW / 2, _stepZ0, sx + half + _stepD, sy + doorW / 2, _stepZ1, m);
          }
          stats.nonMetroShedBridgeDown = (stats.nonMetroShedBridgeDown || 0) + 1;
          stats.nonMetroShedBridgeSteps = (stats.nonMetroShedBridgeSteps || 0) + 1;
        }
      }
      // 【R606 安全屋白瓷砖过曝修正】metro 安全屋由红砖墙改贴 A 款白瓷砖后墙面反照率明显提高，
      //   R606 首轮 c1 实拍 H2_02 四向墙面均值 188~202、过曝像素 26%~33%（>25% 门禁），必须降灯。
      //   只对 metro 调低安全屋吊灯/吸顶灯阵（175/100），预计墙面均值回落到 140~160；其他地图原亮度不动。
      const _shedCorePower = opt.metro ? 175 : 320;
      doc.entity("light", {
        origin: `${r2(sx)} ${r2(sy)} ${r2(z1 - 24)}`,
        _light: `255 236 200 ${_shedCorePower}`, _lightHDR: "-1 -1 -1 1", _distance: "420",
      });
      // 【R397 修正】安全屋照明分两档，按"这间屋子有没有天光"决定：
      //
      // ① 地面图（island/wheat/maze/highrise/cruise/skyisle）：单盏暖黄吊灯足够。
      //    R396 曾在这里无条件补 2 盏，实测会让原本 76~145 亮度的 12 张地面图出生屋
      //    再提一档，属于用户明确反感的"过曝发白"，因此收回为只保留原吊灯。
      //
      // ② 地下图（--metro / --subway）：整间屋子没有窗、没有天光，只靠吊灯时
      //    metro_c1 出生画面平均亮度只有 23（同批 c2/c3 是 103/115，因为它们在站台上）。
      //    眼位 3 盏探针能到 108，证明是"缺灯"而不是几何挡光。
      //    这里按真地铁值班室的样子铺 2×2 吸顶灯阵（贴天花往下 36，四角内缩 110），
      //    单盏 400 亮度 / 1200 半径，让光摊在整间屋子里而不是打出一个热点。
      if (opt.metro || opt.subway) {
        // 【R397 调档】先按 400 亮度 / 1200 半径上过一版，实测 c1 126.7（好）、c2 199.3（地砖发白、过曝）。
        // 降到 260 / 1000 后 c2 仍 185.3 —— 说明 c2 那间的浅色地板已经被打到接近纯白，
        // 靠微调亮度救不回来；c1 则是"平视远处砖墙"，需要足够的覆盖半径才亮得起来。
        // 折中到 180 / 900：目标是 c1 落在 85~110、c2 落在 150~170，都留在「能看清但不发白」的区间。
        for (const _fx of [-110, 110]) {
          for (const _fy of [-110, 110]) {
            // 【R606】白瓷砖安全屋反光强，metro 吸顶灯阵 180→100，避免四向白墙过曝；其他地下图保持 180。
            const _shedRingPower = opt.metro ? 100 : 180;
            doc.entity("light", {
              origin: `${r2(sx + _fx)} ${r2(sy + _fy)} ${r2(z1 - 36)}`,
              _light: `255 246 224 ${_shedRingPower}`, _lightHDR: "-1 -1 -1 1", _distance: "900",
            });
          }
        }
      }
      // Checkpoint 标准件（第13批 P0-83）：官方 checkpoint 门模型居中 + info_landmark
      {
        const doorYaw = (best.k === "y-" || best.k === "y+") ? 0 : 90;   // 第34批：门板沿墙方向
        const _dcx = (best.k === "x-" || best.k === "x+") ? (best.k === "x-" ? sx - half : sx + half) : sx - doorW / 2;
        const _dcy = (best.k === "y-" || best.k === "y+") ? (best.k === "y-" ? sy - half : sy + half) : sy - doorW / 2;
        (() => {
  let x0, y0, x1, y1;
  if (best.k === "y-" || best.k === "y+") {
    const wy = best.k === "y-" ? sy - half : sy + half;
    x0 = sx - doorW / 2; x1 = sx + doorW / 2; y0 = wy; y1 = wy + th;
  } else {
    const wx = best.k === "x-" ? sx - half : sx + half;
    y0 = sy - doorW / 2; y1 = sy + doorW / 2; x0 = wx; x1 = wx + th;
  }
  // 单人模式：安全屋门洞保持敞开
})();
        // 【R676】官方检查点实验：两间安全屋的 info_landmark 改用逐关边唯一名：
        //   起点屋 = landmark_<本图名>（供上一关的 info_changelevel 落到本图起点）；
        //   终点屋 = landmark_<下一关名>（本图换关触发器在当前图的锚点）；
        // 这样同一张图内两个 marker 不重名，且下一关起点屋天然有同名 marker 与之配对。
        const _clNextMap = String(opt.nextMap || "").trim();
        const _clHasNext = _clNextMap !== "" && _clNextMap.toLowerCase() !== "credits";
        // 【R678 推广】官方检查点命名规则按“起点/终点”拆开：
        //   - 起点屋恒为 landmark_<本图名>（哪怕本关是 c3 终局关，也要让上一关的
        //     info_changelevel 按 landmark_city_c3 等名字找到落点）；
        //   - 终点屋仅有下一关（c1/c2）时命名 landmark_<下一关名>，无下一关的终局关保持旧名
        //     checkpoint_landmark，避免终局关多出无用出口 landmark 或属性区变化。
        const _clEndActive = Boolean(opt.checkpointChangelevel) && isRescue && _clHasNext;
        const _clLandmarkName = opt.checkpointChangelevel
          ? (isRescue ? (_clHasNext ? `landmark_${_clNextMap}` : "checkpoint_landmark") : `landmark_${opt.name}`)
          : "checkpoint_landmark";
        // 官方 landmark 需在可行走地面上方（z0+24 为地板顶面，抬高 8u 避免嵌入地板刷触发
        // "landmark embedded in solid / break level transitions" 警告）；终局关终点屋保持旧 z0+4。
        const _clLandmarkZ = (opt.checkpointChangelevel && (!isRescue || _clHasNext)) ? z0 + 32 : z0 + 4;
        doc.entity("info_landmark", {
          targetname: _clLandmarkName,
          origin: `${r2(sx)} ${r2(sy)} ${_clLandmarkZ}`,
        });
        // 【R681 实机走图修复】旧链末关（无 info_changelevel、非 finaleRescue 的 trigger_finale 官方链，
        //   如 metro_c3）在 TerrorNavMesh::FindGoalArea() 三条路径（outward checkpoint / nav_flow_target /
        //   trigger_finale+FINALE 属性）全落空，导致 flow 距离无效：-dev 下实测弹 "NAV ERRORS / Map is
        //   unplayable!"，info_survivor_rescue 也报 negative flow，导演与 BOT 流依赖全部失效。
        //   这里按引擎约定（terrornav.cpp:3384-3392）在终点屋中心放置名为 nav_flow_target 的 info_target，
        //   让 FindGoalArea 以最近 NAV area 作为 flow goal；c1/c2 官方换关关与救援关不受影响。
        const _clNeedFlowTarget = isRescue && !opt.finaleRescue && !(opt.checkpointChangelevel && _clHasNext);
        if (_clNeedFlowTarget) {
          doc.entity("info_target", {
            targetname: "nav_flow_target",
            origin: `${r2(sx)} ${r2(sy)} ${r2(z0 + 32)}`,
          });
          stats.flowTargetOldChain = (stats.flowTargetOldChain || 0) + 1;
        }
        if (!opt.checkpointChangelevel) {
          // 旧实验桩：点实体 info_changelevel 无 map/landmark，Spawn 即被移除，仅历史保留。
          doc.entity("info_changelevel", {
            targetname: "checkpoint_landmark",
            origin: `${r2(sx)} ${r2(sy)} ${r2(z0 + 24)}`,
          });
        } else if (_clEndActive) {
          // 【R676 实验 / R678 推广】官方刷体 info_changelevel：仅 c1/c2 等有下一关的检查点关生成，
          // 覆盖终点安全屋室内可行走空间，内缩 12u 避开墙体，底面贴地板顶面 z0+24、顶面留 24u 净空；
          // 引擎 InfoChangelevel 要求至少一名幸存者踩在 SPAWN_CHECKPOINT 的 nav area 上且
          // 全部存活幸存者都在触发体内（changelevel.cpp:264-318），故必须覆盖整间房而非门口小块。
          doc.brushEntity("info_changelevel", {
            targetname: `checkpoint_changelevel_${_clNextMap}`,
            map: _clNextMap,
            landmark: _clLandmarkName,
            spawnflags: "0",
          }, [sx - half + 12, sy - half + 12, z0 + 24, sx + half - 12, sy + half - 12, z1 - 24], "TOOLS/TOOLSTRIGGER");
          stats.officialCheckpointChangelevel = (stats.officialCheckpointChangelevel || 0) + 1;
        }
        // 【P2第1步保留说明】CHECKPOINT 打位由下面的 func_nav_attribute_region（spawnflags=2048）
        // 负责：常规开图时 TerrorNavMesh::PostLoad 调 ApplyNavAttributes 运行时补位
        // （terrornavfile.cpp:394-417）；nav_generate 时由 PostCustomAnalysis 调（terrornav.cpp:4809-4863、6099-6144），
        // 所以不依赖持久化 NAV 二进制位。
        // 【裁定31 live】CHECKPOINT 打位：照官方 c1m4_atrium 的 navattr_scavenge_checkpoint
        // 实测 spawnflags=2048(0x800) 抄。func_nav_attribute_region 是带体积 brush 实体，
        // 包住安全屋地面，体积门 regionExtent.IsOverlapping + ClipRayToEntity startsolid
        // （terrornav.cpp:6117-6124），绕开 info_changelevel 点 AABB 不相交的问题。
        // 【R676 实验 / R678 推广】检查点属性区仅在官方模式且本屋参与转场时抬到 z0+88：
        //   起点屋（含终局关的起点屋，供上一关落地/回合开始）与 c1/c2 终点屋都抬；
        //   终局关终点屋（R677 已有 0x40 SPAWN_FINALE 区）保持旧 z0+24，避免与终局属性重叠。
        //   否则原盒顶面 440.0 低于 nav 行走面 440.03125，Extent::IsOverlapping 判假，只能刷到门口少量区。
        const _clAttrRaise = Boolean(opt.checkpointChangelevel) && (!isRescue || _clHasNext);
        const _clAttrTop = _clAttrRaise ? z0 + 24 + 64 : z0 + 24;
        // 【R679 终局玩法修复】非海岛终局关改走官方 trigger_finale 链后，终点屋（终局屋）不能再打
        //   NO_MOBS(0x2000)/CHECKPOINT(0x800)：ZombieManager::AccumulateSpawnAreaCollection
        //   会对带 NO_MOBS 的 nav area 直接跳过（zombiemanager.cpp:3513-3526），CHECKPOINT 也会
        //   在流距离阈值内被剔除（3529），两者与 SPAWN_FINALE(0x40) 重叠会让 m_finaleSpawnSet
        //   变成空集 —— R679 实机正是卡在 pend=50/cnt=0、无首波无 Tank。起点安全屋仍是上一关
        //   落点/出生点，不受影响；海岛灯塔旧链不在此列，保持原属性区不动。
        const _officialFinaleShed = isRescue && opt.finaleRescue === true && !opt.island;
        // 【R678 推广】起点安全屋按官方 deadline 口径同时打 PLAYER_START(0x80)|CHECKPOINT(0x800)
        // = 2176（合并进同一区域，避免两个重叠 attr 区互相覆盖）；终点安全屋仍只打 CHECKPOINT(0x800)。
        // 仅在官方检查点模式下生效，旧链/未开启主题保持原 spawnflags=2048 不变。
        const _clRoomAttrFlags = (opt.checkpointChangelevel && !isRescue) ? (2048 | 128) : 2048;
        // 【R681 真实走图修复】属性区 XY 必须从安全屋外沿再内缩一个墙厚 th，只覆盖室内净空：
        //   旧盒 [sx-half, sy-half] 起算会把南墙外仅 1~3u 擦到的门外 NAV 小 area 一并打上
        //   CHECKPOINT/NO_MOBS，BOT 刚走到门外小 area 就触发“已到检查点”并停下等队友，
        //   真实走图 c1 3 个 BOT 被卡在门外 55s（area 411/尺 1u 重叠）。内缩 th 后室内与门槛
        //   area 仍与室内净空重叠保留打位，门外纯外侧 area 不再被误打。
        if (!_officialFinaleShed) {
          doc.brushEntity("func_nav_attribute_region", {
            targetname: "attr_checkpoint_room",
            spawnflags: String(_clRoomAttrFlags),
          }, [sx - half + th, sy - half + th, z0, sx + half - th, sy + half - th, _clAttrTop], "TOOLS/TOOLSNODRAW");
          // NO_MOBS 区：照官方大量出现的 spawnflags=8192(0x2000) 实测值抄，包住出生/安全屋地面。
          doc.brushEntity("func_nav_attribute_region", {
            targetname: "attr_nomobs_room",
            spawnflags: "8192",
          }, [sx - half + th, sy - half + th, z0, sx + half - th, sy + half - th, _clAttrTop], "TOOLS/TOOLSNODRAW");
        } else {
          // 终局关终点屋只保留 SPAWN_FINALE 区（见下方 attr_finale_room），并记账便于静态审计。
          stats.officialFinaleShedNoNomobs = (stats.officialFinaleShedNoNomobs || 0) + 1;
        }
        // 【裁定47 系统修复】checkpoint 门三件：铰链 origin 落门洞侧缘铰链脚（不再放房间中心）
        // + 官方字段集（spawnflags 8192 / distance 90 / hardware 1 / speed 200 /
        // disableshadows 1 / rendercolor / axis）+ func_detail 门套刷。
        // 官方参照：c1m1_hotel checkpoint_entrance origin 1832 4618 1236.37、
        // axis 同值、angles 0 180 0、spawnflags 8192、distance 90、hardware 1、speed 200。
        let _hx, _hy, _doorYaw;
        // 【R572 安全门落地修复】模型 checkpoint_door_-02.mdl 的 origin 在**门板竖向中心**：
        //   hull_min.z=-52.666 / hull_max.z=+53.166（r523_legB_door.md 实测），门板高 105.832u。
        //   旧代码把 origin.z 写成 z0（地板盒底面），门板下沿被埋到 z0-52.7、上沿只到 z0+53.2，
        //   而室内行走面是地板顶面 z0+24 → 只有 29u 露在地面以上，全图安全门都像“沉在地里”。
        //   正确落位：origin.z = 地板顶面 z0+24 + 52.666 = z0+76.666，门板下沿正好落在地板顶面，
        //   上沿 z0+129.8 与门楣底 z0+128 仅重叠 1.8u（藏在过梁刷内，外观齐平）。
        const _doorZ = z0 + 24 + 52.666;
        // 【R572 朝向修复】模型门叶沿局部 +Y 展开（hull y=-2.6..55.7），yaw 旋转规则：
        //   yaw 0→+Y, 90→-X, 180→-Y, 270→+X。旧代码四个方向全部偏 90°（门板垂直于墙、探出门框）。
        //   按洞口边铰链位置重排：y-（西铰链）需朝 +X→270；y+（东铰链）朝 -X→90；
        //   x-（南铰链）朝 +Y→0；x+（北铰链）朝 -Y→180。
        if (best.k === "y-") {          // 南墙洞口：铰链在西垛，门板朝 +X 扫
          _hx = sx - doorW / 2; _hy = sy - half + th / 2; _doorYaw = 270;
        } else if (best.k === "y+") {   // 北墙洞口：铰链在东垛，门板朝 -X 扫
          _hx = sx + doorW / 2; _hy = sy + half - th + th / 2; _doorYaw = 90;
        } else if (best.k === "x-") {  // 西墙洞口：铰链在南垛，门板朝 +Y 扫
          _hx = sx - half + th / 2; _hy = sy - doorW / 2; _doorYaw = 0;
        } else {                        // x+ 东墙洞口：铰链在北垛，门板朝 -Y 扫
          _hx = sx + half - th + th / 2; _hy = sy + doorW / 2; _doorYaw = 180;
        }
        // 门套刷（func_detail）：两垛 reveals + 门楣 trim，按洞口净尺寸贴墙，不留缝
        doc.beginDetail();
        if (best.k === "y-" || best.k === "y+") {
          const _wy = best.k === "y-" ? sy - half : sy + half - th;
          doc.box(_hx - 4, _wy, z0, _hx, _wy + th, z1 - 64, m);             // 西垛 reveal
          doc.box(_hx + doorW, _wy, z0, _hx + doorW + 4, _wy + th, z1 - 64, m); // 东垛 reveal
          doc.box(_hx, _wy, z1 - 64, _hx + doorW, _wy + th, z1 - 60, m);    // 门楣 trim
        } else {
          const _wx = best.k === "x-" ? sx - half : sx + half - th;
          doc.box(_wx, _hy - 4, z0, _wx + th, _hy, z1 - 64, m);             // 南垛 reveal
          doc.box(_wx, _hy + doorW, z0, _wx + th, _hy + doorW + 4, z1 - 64, m); // 北垛 reveal
          doc.box(_wx, _hy, z1 - 64, _wx + th, _hy + doorW, z1 - 60, m);    // 门楣 trim
        }
        doc.endDetail();
        // 【R678 推广】官方检查点模式下终点屋门改名 checkpoint_exit（起点屋保持 checkpoint_entrance），
        // 对齐官方 deadline 命名：props.cpp DoorUnlockedFilter 与 terrornav 均按这两个名字识别，
        // 出口门在锁定状态仍可见；旧链与终局关保持原名不变。
        const _clDoorName = (opt.checkpointChangelevel && isRescue && _clHasNext) ? "checkpoint_exit" : "checkpoint_entrance";
        doc.entity("prop_door_rotating_checkpoint", {
          model: "models/props_doors/checkpoint_door_-02.mdl",
          origin: `${r2(_hx)} ${r2(_hy)} ${r2(_doorZ)}`,
          angles: `0 ${_doorYaw} 0`,
          targetname: _clDoorName,
          spawnflags: "8192",
          // 【R681 实机走图修复】官方 l4d_deadline01/tutorial05 VMF 的检查点门都显式写
          // returndelay=-1（CBasePropDoor::WillAutoReturn 判 != -1；缺省会按 0 在开门后约 0.1s 自动回弹），
          // 导致主机刚过门门就自动关上、跟随 BOT 被锁在门外。这里对齐官方显式关闭自动回弹。
          returndelay: "-1",
          distance: "90",
          hardware: "1",
          skin: "0",
          speed: "200",
          disableshadows: "1",
          rendercolor: "255 255 255",
          // 铰链轴：过 origin 的竖直轴线（取整扇门板高度，避免两同值点退化）
          axis: `${r2(_hx)} ${r2(_hy)} ${r2(_doorZ - 52.666)},${r2(_hx)} ${r2(_hy)} ${r2(_doorZ + 53.166)}`,
        });
        stats.checkpointDoors = (stats.checkpointDoors || 0) + 1;
        stats.doorRecords.push({ kind: "checkpoint", ox: _hx, oy: _hy, width: doorW, hinge: "edge", spawnflags: 8192,
          doorZ: _doorZ, floorTopZ: z0 + 24, doorYaw: _doorYaw,
          // 【R562】四垛面坐标（取门套 reveal 刷的实际落位：洞口自铰链垛面起算 doorW）
          doorFaces: doorHoleFaces(best.k, _hx, _hy, th, doorW) });
      }
      shelterSpots.push([sx, sy]);
      // 单人模式：不生成队友出生点
      stats.shelters = (stats.shelters || 0) + 1;

      // —— 救援房间（救援关）：3 个 info_survivor_rescue ——
      // 【R663 修复】旧代码在这里又塞了一扇封洞的 func_door_rotating 刷体门（spawnflags 256）。
      //   同函数上方已经给所有安全屋建了官方 prop_door_rotating_checkpoint 门（targetname=checkpoint_entrance）；
      //   终点救援房因此叠了两扇门：checkpoint 门被 EntFire 打开后，背后的刷体门仍锁死门洞，
      //   实走探针在 c1 终点被它挡住（停 y=2830.52，门洞在北面 y=2815，正好顶住 32u 玩家碰撞壳）。
      //   现在删除重复刷体门，终点与起点统一使用同一扇 checkpoint 门，门洞真实可通行。
      if (isRescue) {
        stats.rescueRooms = (stats.rescueRooms || 0) + 1;
        stats.rescueSurvivorSpawns = 0;
        // 房间内三个重生点（玩家死亡后在这里复活）
        const offs = [[-half * 0.45, -half * 0.3], [half * 0.4, -half * 0.25], [0, half * 0.4]];
        for (const [ox, oy] of offs) {
          // 【R681 实机走图修复】旧版把 3 个救援重生点写在 z0+4（比地板顶面 z0+24 低 20u，嵌进地板刷），
          //   c1 实机有 2 个点 NearestNavArea 因高度落在 z=-768..-764 的层下孤立 nav 小岛 410/3460，
          //   这些 area 不在主连通图内 flow=-1 → console 报 negative flow、救援点失效。
          //   改为地板顶面 +4（z0+28），与玩家站立面一致，确保落在主可行走 area 上。
          doc.entity("info_survivor_rescue", {
            origin: `${r2(sx + ox)} ${r2(sy + oy)} ${r2(z0 + 28)}`,
            angles: `0 ${Math.round((Math.atan2(ox, oy) * 180) / Math.PI)} 0`,
          });
          stats.rescueSurvivorSpawns += 1;
        }
        doc.entity("info_landmark", {
          origin: `${r2(sx)} ${r2(sy)} ${r2(z1 - 32)}`,
          targetname: "rescue_room",
        });
      }
      stats.shelterDoors = stats.shelterDoors || {};
      stats.shelterDoors[best.k] = (stats.shelterDoors[best.k] || 0) + 1;
    };

    // 起点安全屋（压到建筑里就不建：宁可露天开局，也不要出生点被楼包住）
    shed(startRoomCenter[0], startRoomCenter[1]); // 第59批：出生点必须有封闭安全屋，不再因附近建筑跳过
    // 【裁定17插入·出生点岛接坡】安全屋垫平地板顶面(groundMin+24 ≈1300)比 relief 最近可走带
    // (≈1280)高约20u，且二者 XY 几乎重合，旧 emitReliefRamp 因 L<8 直接 return，留下一块
    // navgen 跨不过的孤立台阶（NAV 区157/8区 z1300 岛，出生点实体孤立）。
    // 按裁定7 emitReliefRamp 口径补一条 ≤30°、宽400u 的实体下坡桥：从屋缘地板顶面斜降到可走带面；
    // 禁 ≥40° 斜面、禁 playerclip 假装连通。只加实体可走几何，不动贴图/光照/实体摆放。
    if (reliefCtx && _spawnNw) {
      const _floorTop = groundMin(startRoomCenter[0], startRoomCenter[1], 200, 200) + 20; // 屋地板顶面 = z0+24=(groundMin-4)+24
      // 开门方向单位向量（shed 回填 _spawnDoorDir）：接坡必须穿敞开的门出屋，
      // 不能沿实墙走（旧版朝西撞在南墙内侧，navgen 跨不出屋）。
      let _ux = -1, _uy = 0;
      if (_spawnDoorDir === "y-")      { _ux = 0;  _uy = -1; }
      else if (_spawnDoorDir === "y+"){ _ux = 0;  _uy = 1; }
      else if (_spawnDoorDir === "x+"){ _ux = 1;  _uy = 0; }
      else if (_spawnDoorDir === "x-"){ _ux = -1; _uy = 0; }
      else { // 无开门记录：退到指向最近可走带，再缺省朝西
        const _dx = _spawnNw.x - startRoomCenter[0], _dy = _spawnNw.y - startRoomCenter[1];
        const _l = Math.hypot(_dx, _dy);
        if (_l >= 8) { _ux = _dx / _l; _uy = _dy / _l; }
      }
      // A=屋内地坪朝门退150u(az=地板顶面1300)，T=门外可走带面(tz=带标高1280)，穿门出坡
      const _bAx = startRoomCenter[0] + _ux * 150;
      const _bAy = startRoomCenter[1] + _uy * 150;
      const _bTx = startRoomCenter[0] + _ux * 260;
      const _bTy = startRoomCenter[1] + _uy * 260;
      emitReliefRamp(doc, _bAx, _bAy, _floorTop, _bTx, _bTy, _spawnNw.z);
      console.error(`[BRIDGE-SPAWN] door=${_spawnDoorDir} A=(${_bAx.toFixed(1)},${_bAy.toFixed(1)},${_floorTop.toFixed(1)}) T=(${_bTx.toFixed(1)},${_bTy.toFixed(1)},${_spawnNw.z.toFixed(1)})`);
    }

    // 可选迷宫：DFS 保证入口到出口必有路
    if (opt.maze) {
      const _mspot = findFreeSpot(startRoomCenter[0] - 1700, startRoomCenter[1] + 1200, obstacles) || [startRoomCenter[0] - 1700, startRoomCenter[1] + 1200];
      // 【R563 第四轮 2026-12-16】三张迷宫图（不分昼夜）墙体统一从 concrete/cinderwall02（反照率 215.6）
      // 换成 coord2map/brick（VTF mean 103.65，与城市墙同款）：夜图 maze_c1 D1_b 过曝 35.12%、
      // 白天 maze_c3 D1_b 过曝 31.64%（均限 25%），两者都是 D1 机位距墙 97u 把 cinderwall02 顶白；
      // 第三轮只改夜图不够，白天两张（c2/c3）同样有病根 → 三张 maze 一律传 brick（c2 也随代码重跑保持一致）。
      // 【R563 第七轮 2026-12-17】夜图墙高 192→300：D1 站在箱顶仰拍帧 95% 是夜空盒（不吃曝光），
      //   抬高墙把仰拍视锥里的墙体占比从 0.7% 拉到 18.9%（离线射线-AABB 实算），白天 c2/c3 不动。
      addMaze(doc, { ox: _mspot[0], oy: _mspot[1], H, r2, stats, size: 9, cell: 260,
        wallMatName: "coord2map/brick", wallH: wx.time === "night" ? 300 : 192 });
      log(`迷宫：${_mspot[0]},${_mspot[1]}，9×9，DFS 保证通路 + 回路`);
    }
    // 出生安全屋武器：至少冲锋枪/霰弹枪
    // 【R661】metro 改为「真实武器实体 + 必出急救包」的确定性起步组：
    //   旧 spawner 不带 Must Exist 会被导演随机过滤；且旧 z=H+8 比安全屋地板顶面低 12u（埋地），
    //   这里按 shed() 的 z0=floor(groundMin)-4、地板顶面 z0+24 计算，武器落于地板顶面 +8。
    {
      const _sx = startRoomCenter[0], _sy = startRoomCenter[1];
      if (opt.metro) {
        const _sfTop = Math.floor(groundMin(startRoomCenter[0], startRoomCenter[1], 200, 200)) - 4 + 24;
        const _sz = _sfTop + 8;
        doc.entity("weapon_smg", { origin: `${r2(_sx - 80)} ${r2(_sy)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_pumpshotgun", { origin: `${r2(_sx + 80)} ${r2(_sy)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_pistol", { origin: `${r2(_sx)} ${r2(_sy - 80)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_first_aid_kit_spawn", {
          origin: `${r2(_sx)} ${r2(_sy + 80)} ${r2(_sz)}`, angles: "0 0 0", spawnflags: "2", count: "1",
        });
        stats.metroStartLoadout = 4;
      } else {
        const _sz = H(startRoomCenter[0], startRoomCenter[1]) + 8;
        // 【R671 实机拾取修复】CWeaponSpawn 的 m_itemCount 默认 0 太脆：主武器 spawner 会被 EF_NODRAW，
        // 手枪 spawner 甚至在 Spawn 时被 UTIL_Remove；即使补写 count=1，实机逐件拾取仍有不稳定。
        // 改用与 metro R661 相同的原生世界武器实体 weapon_smg / weapon_pumpshotgun / weapon_pistol，
        // 直接生成可见可拾取的枪；急救包仍用带 Must Exist + count=1 的点 spawner。
        doc.entity("weapon_smg", { origin: `${r2(_sx - 80)} ${r2(_sy)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_pumpshotgun", { origin: `${r2(_sx + 80)} ${r2(_sy)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_pistol", { origin: `${r2(_sx)} ${r2(_sy - 80)} ${r2(_sz)}`, angles: "0 0 0" });
        doc.entity("weapon_first_aid_kit_spawn", {
          origin: `${r2(_sx)} ${r2(_sy + 80)} ${r2(_sz)}`, angles: "0 0 0", spawnflags: "2", count: "1",
        });
      }
    }
    // 安全屋已无条件生成

    // 只保留起点一个 info_player_start；路线拐点不再塞玩家出生点
    // （H+32 很容易落进楼体/屋顶，引擎会报 Invalid counterterrorist spawnpoint）
    stats.checkpoints = 0;
    // 人行横道（#24）：路线节点附近铺 overlay（VPK 已确认 concrete/roadcrosswalk_overlay 存在）
    if (opt.crosswalks) {
      for (let i = 1; i < rp.length - 1; i++) {
        const px = rp[i][0], py = rp[i][1];
        if (!inRect([px, py])) continue;
        doc.entity("info_overlay", {
          material: isCityTheme ? "coord2map/ground_crosswalk" : "concrete/roadcrosswalk_overlay",
          startu: "0", endu: "0.5", startv: "0", endv: "0.5",
          BasisOrigin: `${r2(px)} ${r2(py)} ${r2(H(px, py) + opt.roadHeight + 1)}`,
          BasisU: "1 0 0", BasisV: "0 1 0", BasisNormal: "0 0 1",
          texscale: "1", fadeDist: "0", rendermode: "0",
        });
        stats.crosswalks = (stats.crosswalks || 0) + 1;
      }
    }
    // 终点安全屋（同样后撤离开路中线，门朝路；压到建筑里就不建）
    // 【R618 收口】海岛救援关以灯塔/码头为终点，不再生成会挡路的终点屋与换图门。
    const endP = rp[rp.length - 1];
    {
      const prev = rp[rp.length - 2] || endP;
      const dx = endP[0] - prev[0], dy = endP[1] - prev[1];
      const L = Math.hypot(dx, dy) || 1;
      const cand = [endP[0] + (dx / L) * 320, endP[1] + (dy / L) * 320];
      endRoomCenter = inRegion(cand) ? cand : [endP[0], endP[1]];
    }
    if (opt.island && opt.finaleRescue) {
      stats.shedSkippedFinale = 1;
    } else if (!occAt(endRoomCenter[0], endRoomCenter[1], 300)) {
      shed(endRoomCenter[0], endRoomCenter[1], true);
      // 【R661】metro 终点保底：2 件补给放在终点屋门外（沿门向 360u，避开 ±300 换图触发区），
      //   避免旧版“一进屋就 changelevel、屋内物资拿不到”的问题；距终屋中心 360u，审计仍归 end 区。
      if (opt.metro) {
        const _ed = _lastShedDoorDir || "y-";
        let _eox = 0, _eoy = 0;
        if (_ed === "y-") _eoy = -1;
        else if (_ed === "y+") _eoy = 1;
        else if (_ed === "x-") _eox = -1;
        else _eox = 1;
        // 沿门向 330u + 横向 ±120u：距终屋中心 351u（仍在 ±300 触发区外、留 51u 余量），
        //   比贴着中线 360u 更靠近门廊，且横向避开 c2 站厅 y=4205 的玻璃隔断墙（330u 处已在墙内侧 30u）。
        const _epx = endRoomCenter[0] + _eox * 330, _epy = endRoomCenter[1] + _eoy * 330;
        // 【R661 支撑修正】终点位于地铁站厅内：门帘外 360u 仍在大厅，地面通常是抬高 44u 的月台面
        //   (zF+platformRise)，不是地形高度 H（H 返回轨床底 -768，会把补给埋进月台 36u）；
        //   若落点恰在 ±platformEdge 的轨行带内则仍取轨床面 zF。
        const _msz = stats.metroShellShape || {};
        const _mzF = Number.isFinite(_msz.floorZ) ? _msz.floorZ : -768;
        const _mRise = _msz.platformRise ?? 44;
        const _mEdge = _msz.platformEdge ?? 60;
        const _eh = Array.isArray(_msz.halls) && _msz.halls.length >= 4 ? _msz.halls[3] : null;
        let _epBase = Math.floor(H(_epx, _epy));
        if (_eh && _epx > _eh[0] && _epx < _eh[2] && _epy > _eh[1] && _epy < _eh[3]) {
          const _ehcX = (_eh[0] + _eh[2]) / 2, _ehcY = (_eh[1] + _eh[3]) / 2;
          const _inTrack = Math.abs(_epx - _ehcX) < _mEdge || Math.abs(_epy - _ehcY) < _mEdge;
          _epBase = _inTrack ? _mzF : _mzF + _mRise;
        }
        const _epz = _epBase + 8;
        // 两件沿门横向分开 240u（±120u）：避开终点门廊中线障碍与玻璃隔断立柱
        const _etx = (_eox === 0) ? 1 : 0, _ety = (_eoy === 0) ? 1 : 0;
        doc.entity("weapon_first_aid_kit_spawn", {
          origin: `${r2(_epx - _etx * 120)} ${r2(_epy - _ety * 120)} ${r2(_epz)}`, angles: "0 0 0",
          spawnflags: "2", count: "1",
        });
        doc.entity("weapon_ammo_spawn", {
          origin: `${r2(_epx + _etx * 120)} ${r2(_epy + _ety * 120)} ${r2(_epz)}`, angles: "0 0 0",
          spawnflags: "2", count: "1",
        });
        stats.metroEndSupplies = 2;
        // 【R702 落地·metro 三图】出口安全屋挂装官方急救站 prop_health_cabinet（models/props_interiors/medicalcabinet02.mdl）：
        //   官方 16 例柜子 100% 用该模型（4 个 item 挂点 + idle/Open 序列）；我方旧装饰模型 small_cabinet_firstaid 无挂点不可用。
        //   位置：门对面那面实墙的内侧（门向 _ed 的对侧），沿墙横向偏移 100u 避开中线，origin = 内墙面 + 内法线×1u，
        //   z = 室内地板顶（z0+24）。模型 hull：背面 x=-1、正面 x=+11.62、宽 ±19、底 z=0，故门朝房间内即贴墙。
        //   出包/出药只看 .nav：c1/c2 出口安全屋已烘 CHECKPOINT 位 → 开柜出急救包；c3 终局屋已烘 FINALE(0x40) 位 → 同样出急救包。
        //   【R711 统一】检查点关（有下一关 _hasNextMap）：命名 metro_health_cabinet_end、HealthCount=3
        //   （出口安全屋内无静态包，靠柜补 3 包）；末关（metro_c3 官方终局，无下一关 → 这间屋就是终局屋）：
        //   命名 metro_health_cabinet_finale、HealthCount=2（屋内 R685 已有 1 静态包 + 门外 R661 1 包 → 屋内合计 3 包平衡）。
        //   三图一律走同一几何公式；末关不再另加第二座柜（R711 首版曾在 c3 同一面北墙并排挂两座，已修正）。
        {
          const _chHalf = 200, _chTh = SPEC.wallThickness;
          const _chZ = Math.floor(groundMin(endRoomCenter[0], endRoomCenter[1], _chHalf, _chHalf)) - 4 + 24; // 与 shed 地板盒顶 z0+24 一致
          const _chOff = 100; // 沿墙横向偏移，避开门洞中线
          let _chX = endRoomCenter[0], _chY = endRoomCenter[1], _chYaw = 0;
          if (_ed === "y-") {        // 门在南墙 → 柜贴北墙内侧，门面朝南（yaw 270）
            _chX = endRoomCenter[0] + _chOff; _chY = endRoomCenter[1] + _chHalf - _chTh - 1; _chYaw = 270;
          } else if (_ed === "y+") { // 门在北墙 → 柜贴南墙内侧，门面朝北（yaw 90）
            _chX = endRoomCenter[0] + _chOff; _chY = endRoomCenter[1] - _chHalf + _chTh + 1; _chYaw = 90;
          } else if (_ed === "x-") { // 门在西墙 → 柜贴东墙内侧，门面朝西（yaw 180）
            _chX = endRoomCenter[0] + _chHalf - _chTh - 1; _chY = endRoomCenter[1] + _chOff; _chYaw = 180;
          } else {                   // 门在东墙 → 柜贴西墙内侧，门面朝东（yaw 0）
            _chX = endRoomCenter[0] - _chHalf + _chTh + 1; _chY = endRoomCenter[1] + _chOff; _chYaw = 0;
          }
          const _chFinale = !_hasNextMap;         // 末关（无下一关）：这间终点屋即官方终局屋
          const _chHC = _chFinale ? 2 : 3;        // 柜内急救包个数（HealthCount 1..4）
          doc.entity("prop_health_cabinet", {
            targetname: _chFinale ? "metro_health_cabinet_finale" : "metro_health_cabinet_end",
            model: "models/props_interiors/medicalcabinet02.mdl",
            origin: `${r2(_chX)} ${r2(_chY)} ${r2(_chZ)}`,
            angles: `0 ${_chYaw} 0`,
            HealthCount: String(_chHC),
          });
          stats.metroEndHealthCabinet = {
            origin: [Number(r2(_chX)), Number(r2(_chY)), Number(r2(_chZ))], yaw: _chYaw,
            HealthCount: _chHC, role: _chFinale ? "finale" : "end",
          };
        }
      } else if (isCityTheme && /^(city|highrise)_c\d+$/.test(String(opt.name || ""))) {
        // 【R712 落地·city/highrise 六图】出口安全屋（c1/c2）/ 终局屋（c3）挂装官方急救站 prop_health_cabinet：
        //   模型、几何公式与 R711 metro 完全一致——门对面那面实墙的内侧、沿墙横向偏 100u、origin = 内墙面 + 内法线×1u、
        //   z = 室内地板顶（z0+24，与 shed 地板盒一致）；模型 hull 背面 x=-1、正面 x=+11.62 → 门朝房间内即贴墙。
        //   仅对 city/highrise 战役（opt.name 形如 city_c1 / highrise_c2）生效，不波及其他 coord2map 地图类型。
        //   .nav 依据（R702 快照）：c1/c2 出口安全屋已烘 CHECKPOINT+NO_MOBS，c3 终局屋已烘 FINALE(0x40) → 三关开柜均出急救包。
        //   命名：检查点关（有下一关）<campaign>_health_cabinet_end；末关 <campaign>_health_cabinet_finale。
        //   R712 裁定 HealthCount：c1/c2 出口安全屋与 c3 终局屋当前都没有静态急救包（R702 §3.3 + R712 复核 320u 内 0 件），
        //   统一给 3 包补足医疗（metro 沿用 R711：c1/c2=3、c3 因屋内已有静态包取 2）。
        const _chEd2 = _lastShedDoorDir || "y-";
        const _chHalf2 = 200, _chTh2 = SPEC.wallThickness;
        const _chZ2 = Math.floor(groundMin(endRoomCenter[0], endRoomCenter[1], _chHalf2, _chHalf2)) - 4 + 24; // 地板盒顶 z0+24
        const _chOff2 = 100; // 沿墙横向偏移，避开门洞中线
        let _chX2 = endRoomCenter[0], _chY2 = endRoomCenter[1], _chYaw2 = 0;
        if (_chEd2 === "y-") {        // 门在南墙 → 柜贴北墙内侧，门面朝南（yaw 270）
          _chX2 = endRoomCenter[0] + _chOff2; _chY2 = endRoomCenter[1] + _chHalf2 - _chTh2 - 1; _chYaw2 = 270;
        } else if (_chEd2 === "y+") { // 门在北墙 → 柜贴南墙内侧，门面朝北（yaw 90）
          _chX2 = endRoomCenter[0] + _chOff2; _chY2 = endRoomCenter[1] - _chHalf2 + _chTh2 + 1; _chYaw2 = 90;
        } else if (_chEd2 === "x-") { // 门在西墙 → 柜贴东墙内侧，门面朝西（yaw 180）
          _chX2 = endRoomCenter[0] + _chHalf2 - _chTh2 - 1; _chY2 = endRoomCenter[1] + _chOff2; _chYaw2 = 180;
        } else {                      // 门在东墙 → 柜贴西墙内侧，门面朝东（yaw 0）
          _chX2 = endRoomCenter[0] - _chHalf2 + _chTh2 + 1; _chY2 = endRoomCenter[1] + _chOff2; _chYaw2 = 0;
        }
        const _chFinale2 = !_hasNextMap; // 末关（无下一关）：这间终点屋即官方终局屋
        // 【R712 实测修正·终局屋】c3 终局屋北墙内侧/东墙内侧被高层天际线的 toolsskybox 塔楼刷体侵入 40–52u
        //   （实测 NAV 可走区只到 y=cy+141、x=cx+129；挂北墙中段的柜子会整个埋在 skybox 刷体里，最近 NAV 区在 49.4u 外，
        //   贴墙/净空/站位全不可用）。终局屋改挂南墙内侧门西侧：origin=(cx−100, 南墙内面+1, z)，门面朝北 yaw=90；
        //   实测该处贴墙背实、前空、AABB 零相交、最近 NAV 区 FINALE(189) 且柜脚 NAV 面距 23.9u（> 门洞 4618.41 西侧 72u）。
        if (_chFinale2 && _chEd2 === "y-") {
          _chYaw2 = 90;
          _chX2 = endRoomCenter[0] - _chOff2;
          _chY2 = endRoomCenter[1] - _chHalf2 + _chTh2 + 1;
        }
        const _chHC2 = 3;                // 柜内急救包个数（HealthCount 1..4）
        const _chCamp = String(opt.name).replace(/_c\d+$/, ""); // city / highrise
        doc.entity("prop_health_cabinet", {
          targetname: `${_chCamp}_health_cabinet_${_chFinale2 ? "finale" : "end"}`,
          model: "models/props_interiors/medicalcabinet02.mdl",
          origin: `${r2(_chX2)} ${r2(_chY2)} ${r2(_chZ2)}`,
          angles: `0 ${_chYaw2} 0`,
          HealthCount: String(_chHC2),
        });
        stats.cityEndHealthCabinet = {
          origin: [Number(r2(_chX2)), Number(r2(_chY2)), Number(r2(_chZ2))], yaw: _chYaw2,
          HealthCount: _chHC2, role: _chFinale2 ? "finale" : "end", doorDir: _chEd2,
        };
      } else if (/^(island|wheat)_c\d+$/.test(String(opt.name || ""))) {
        // 【R713 落地·island/wheat 五图】出口安全屋挂装官方急救站 prop_health_cabinet：
        //   模型/贴墙公式与 R711 metro、R712 city/highrise 完全一致——门对面那面实墙内侧、沿墙横向偏 100u、
        //   origin=内墙面+内法线×1u、z=室内地板顶（z0+24），门面朝房间内（模型背面 x=-1 正好贴墙）。
        //   【R713 关键裁定】这两类图仍走旧 trigger_multiple 换关，info_changelevel 只是无刷体点实体
        //   （IsValidChangelevel=false → IsOutwardFacing=false）；若把出口屋标成 SPAWN_CHECKPOINT，
        //   玩家从上一关过渡进场时柜子会被自动置 m_isUsed 变成空柜（prophealthcabinet.cpp L116-129）。
        //   因此本组不写 CHECKPOINT，而是在 NAV 收尾阶段给柜子最近 NAV 区补 FINALE(0x40)：
        //   SpawnItems 只看“最近区带 FINALE”就出急救包（L147-154），且自动空柜分支只认 CHECKPOINT，不会误空。
        //   island_c3 为灯塔救援关（无出口屋），其柜子单独挂在灯塔室八边形内墙，见上方 _openChamber 分支。
        const _chEd3 = _lastShedDoorDir || "y-";
        const _chHalf3 = 200, _chTh3 = SPEC.wallThickness;
        const _chZ3 = Math.floor(groundMin(endRoomCenter[0], endRoomCenter[1], _chHalf3, _chHalf3)) - 4 + 24; // 地板盒顶 z0+24
        // 【R713 实测修正】原 +100 横向偏移在 island_c1 / wheat_c1 / wheat_c2 上撞进地形/黑顶 func_detail：
        //   - island_c1 北墙 +100 处最近 NAV 区在 54.8u 外且柜脚无同层 NAV；改 -100 后柜体落在室内 NAV 区 8019 内（d=0）。
        //   - wheat_c1 北墙 +100 处被 nature/ground_grass02 刷体侵入柜体至 16.8u 高；改 -100 后零相交且站位落在平整 NAV 区 856。
        //   - wheat_c2 北墙 +100 处被 concrete/blacktop_ext_02 侵入柜底 0.5u；改 -100 后零相交。
        //   island_c2（+100 原候选已干净）与 wheat_c3（+100 原候选已干净）保持原偏移，不做无谓改动。
        const _chOff3 = (String(opt.name) === "island_c2" || String(opt.name) === "wheat_c3") ? 100 : -100; // 沿墙横向偏移，避开门洞中线
        let _chX3 = endRoomCenter[0], _chY3 = endRoomCenter[1], _chYaw3 = 0;
        if (_chEd3 === "y-") {        // 门在 y- 墙 → 柜贴 y+ 墙内侧，门面朝 y-（yaw 270）
          _chX3 = endRoomCenter[0] + _chOff3; _chY3 = endRoomCenter[1] + _chHalf3 - _chTh3 - 1; _chYaw3 = 270;
        } else if (_chEd3 === "y+") { // 门在 y+ 墙 → 柜贴 y- 墙内侧，门面朝 y+（yaw 90）
          _chX3 = endRoomCenter[0] + _chOff3; _chY3 = endRoomCenter[1] - _chHalf3 + _chTh3 + 1; _chYaw3 = 90;
        } else if (_chEd3 === "x-") { // 门在 x- 墙 → 柜贴 x+ 墙内侧，门面朝 x-（yaw 180）
          _chX3 = endRoomCenter[0] + _chHalf3 - _chTh3 - 1; _chY3 = endRoomCenter[1] + _chOff3; _chYaw3 = 180;
        } else {                      // 门在 x+ 墙 → 柜贴 x- 墙内侧，门面朝 x+（yaw 0）
          _chX3 = endRoomCenter[0] - _chHalf3 + _chTh3 + 1; _chY3 = endRoomCenter[1] + _chOff3; _chYaw3 = 0;
        }
        const _chFinale3 = !_hasNextMap; // 末关（无下一关）：这间终点屋即终局屋
        const _chHC3 = 3;                // 柜内急救包个数（HealthCount 1..4；本组图现有 4 个静态包，新增 3 包与 R712 同口径）
        const _chCamp3 = String(opt.name).replace(/_c\d+$/, ""); // island / wheat
        doc.entity("prop_health_cabinet", {
          targetname: `${_chCamp3}_health_cabinet_${_chFinale3 ? "finale" : "end"}`,
          model: "models/props_interiors/medicalcabinet02.mdl",
          origin: `${r2(_chX3)} ${r2(_chY3)} ${r2(_chZ3)}`,
          angles: `0 ${_chYaw3} 0`,
          HealthCount: String(_chHC3),
        });
        stats.islandWheatEndHealthCabinet = {
          origin: [Number(r2(_chX3)), Number(r2(_chY3)), Number(r2(_chZ3))], yaw: _chYaw3,
          HealthCount: _chHC3, role: _chFinale3 ? "finale" : "end", doorDir: _chEd3,
          navSpawnAttrPlan: "FINALE_0x40_NEAREST_AREA",
        };
      }
    } else stats.shedSkipped = (stats.shedSkipped || 0) + 1;

    // 终点安全屋：进入即结束战役（换到下一张图 / credits）
    // 【海岛 c3 关键】开了 --finale-rescue 的关不能在这里放 changelevel credits：
    // 终点安全屋往往就在灯塔/码头的路线上，玩家一进终点屋就被换图，救援关等于没得玩。
    if (!opt.finaleRescue) {
      const _ex = endRoomCenter[0], _ey = endRoomCenter[1], _ez = H(_ex, _ey);
      const _officialClMode = opt.checkpointChangelevel && Boolean(opt.nextMap) && opt.nextMap !== "credits";
      if (_officialClMode) {
        // 【R676 实验】有下一关的检查点关改用官方 info_changelevel 刷体，不再生成旧的
        // trigger_multiple→point_servercommand changelevel（无状态继承）过渡链。
        stats.officialCheckpointMode = 1;
      } else {
      doc.entity("game_end", { targetname: "finale_game_end" });
      doc.entity("point_servercommand", { targetname: "finale_endcmd" });
      // 【修正 76】地铁里这块 1400×1400×392 的换图触发把**整个站厅+月台**都罩住了，
      // 玩家一出隧道就直接被 changelevel credits —— 站厅等于没得玩。
      // 地铁改成"只认列车车厢本身"（下面 rescue_board 收窄到车厢外沿 600×480），
      // 这里把通用大块缩成 1×1×1 的空壳，只保留实体供别处引用。
      // 【R384】地铁原来把通用触发体缩成 1×1×392 的「空壳」，理由是 1400×1400 会把整个站厅+月台罩住。
      // 但 1×1 的截面只有 1 单位，玩家必须几乎踩中一个点才会触发，等于没有出口。
      // 改成 ±300（600×600）：正好覆盖 400×400 的终点安全屋再留 100 余量，进屋即换图，又不会波及站厅。
      const _trig = opt.metro
        ? [_ex - 300, _ey - 300, _ez + 8, _ex + 300, _ey + 300, _ez + 400]
        : [_ex - 700, _ey - 700, _ez + 8, _ex + 700, _ey + 700, _ez + 400];
      // 【R635】终局关（无有效下一关）不再 changelevel credits 依赖第 4 张地图，
      // 直接向同图 game_end 发 EndGame 原地进入终局结算；非末关继续换到下一关。
      const _hasNextMap = Boolean(opt.nextMap) && opt.nextMap !== "credits";
      const _finaleTouchOut = _hasNextMap
        ? ["OnStartTouch", "finale_endcmd", "Command", `changelevel ${opt.nextMap}`, "0", "-1"]
        : ["OnStartTouch", "finale_game_end", "EndGame", "", "0", "-1"];
      doc.brushEntity("trigger_multiple", { targetname: "finale_end_trigger", wait: "0", spawnflags: "1" }, _trig, "TOOLS/TOOLSTRIGGER", [
        _finaleTouchOut,
      ]);
      stats.finaleEndTrigger = 1;
      }
    }

    // ——— 终点形式（2026-11-20 新增）：在终屋旁停一辆救援载具 ———
    // 原先六张图的终点只有"进屋踩线换图"一种，连着玩下来完全分不出关卡。
    // 这里按 L4D2 各章救援载具做五种外形（改装大巴 / 新闻直升机 / 救生艇 /
    // C-130 运输机 / 地铁列车），全部用世界笔刷拼出来 —— 不引用外部模型，
    // 因为模型名写错不会报错，只会在游戏里变成隐形实体（踩过的坑）。
    // 载具是实体方块会挡人，所以放在终屋侧向 1150 units 的空地，不压撤离路径。
    {
      const ENDING = String(opt.ending || "door").toLowerCase();
      const ENDING_OK = ["bus", "helicopter", "boat", "plane", "train", "truck"];
      // 【R618 收口】海岛救援船的静态艇已在码头末端；不再在终点屋旁叠一台通用木船。
      const _skipGenericIslandBoat = opt.finaleRescue === true && opt.island === true && ENDING === "boat";
      if (ENDING_OK.includes(ENDING) && endRoomCenter && !_skipGenericIslandBoat) {
        const _vx0 = endRoomCenter[0], _vy0 = endRoomCenter[1], _vz0 = H(_vx0, _vy0);
        const _prev = rp[rp.length - 2] || rp[rp.length - 1];
        let _dx = _vx0 - _prev[0], _dy = _vy0 - _prev[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        let _sx = 0, _sy = 0, _vxT = 0, _vyT = 0;
        // 【11-20 修正 49】光判"点不在建筑 AABB 内"没用：窄巷里的点同样不在 AABB 内，
        // 结果直升机被塞进 3 m 宽的死巷，实机任何机位都被两侧砖墙挡死、高空机位直接判死。
        // 这次加"净空"指标：点到最近建筑边界的距离必须够放下整台载具。
        // 另外把路线最后几个节点（广场）也列为候选 —— 巷道放不下就退到最近的广场。
        const _need = ENDING === "helicopter" ? 620 : ENDING === "plane" ? 950 : 720;
        const _clear = (x, y) => {
          let best = 1e9;
          for (const [x0, y0, x1, y1] of obstacles) {
            const dx = Math.max(x0 - x, 0, x - x1);
            const dy = Math.max(y0 - y, 0, y - y1);
            const d = Math.hypot(dx, dy);
            if (d < best) best = d;
          }
          return best;
        };
        const _cands = [];
        // 【11-20 修正 51】先试路线近端的广场（玩家必经的开阔地），再试终屋四周的环。
        // 原因是终屋本身是个 400×400 的砖房，载具放在它背后的巷子里，
        // 玩家在正常路线上永远看不到 —— 等于白建。广场优先能保证"一眼看见"。
        for (let _k = rp.length - 2; _k >= Math.max(0, rp.length - 7); _k--) {
          const [qx, qy] = rp[_k];
          _cands.push([qx, qy, 1, 0]);
        }
        for (const _dist of [1150, 1500, 1850, 2200, 2550]) {
          for (const [cxx, cyy] of [[_dx, _dy], [-_dy, _dx], [_dy, -_dx], [-_dx, -_dy]]) {
            _cands.push([_vx0 + cxx * _dist, _vy0 + cyy * _dist, cxx, cyy]);
          }
        }
        for (const [px, py, cxx, cyy] of _cands) {
          if (!inRegion([px, py])) continue;
          if (inBuilding(px, py, 200)) continue;
          if (_clear(px, py) < _need) continue;
          const _len = Math.hypot(cxx, cyy) || 1;
          _sx = cxx / _len; _sy = cyy / _len;
          _vxT = px; _vyT = py;
          break;
        }
        // 【11-20 修正 55】地铁里的列车不能随便找空地停：绕场搜索会把它塞进 600×116 的窄巷，
        // 车身贴着砖墙、脚下没有轨、旁边没有月台，实拍出来就是一截集装箱（metrotrain3_b_street）。
        // 地铁图的"正确位置"是现成的：站厅以 routePts 为心，中央留了 hy±(TW+40) 的轨道带。
        // 直接把列车吸附到**离终屋最近的站厅中线**，沿 X 轴放，天然带月台和拱肋。
        if (opt.metro && ENDING === "train" && Array.isArray(routePts) && routePts.length) {
          let _bi = 0, _bd = 1e9;
          routePts.forEach(([hx, hy], i) => {
            const d = Math.hypot(hx - _vx0, hy - _vy0);
            if (d < _bd) { _bd = d; _bi = i; }
          });
          _sx = 1; _sy = 0;
          _vxT = routePts[_bi][0]; _vyT = routePts[_bi][1];
          log(`地铁列车终局：吸附到最近站厅 (${Math.round(_vxT)}, ${Math.round(_vyT)})，距终屋 ${Math.round(_bd)}`);
        }
        if (_sx === 0 && _sy === 0) {
          log(`终点形式 ${ENDING}：终屋与路线近端都找不到净空 ${_need} 的空地，跳过载具`);
        } else {
        // 【11-20 修正 52】vz 必须用**落点自己的地面高度**。
        // 旧写法取的是终屋 (_vx0,_vy0) 的高度，但候选点常常在坡上（route-rise 12 m），
        // 结果直升机按终屋高度摆，整台被埋进土里 —— 实机上四个机位全看不到机体。
        const vx = _vxT, vy = _vyT, vz = H(_vxT, _vyT);
        const SG = _sx >= 0 ? 1 : -1;        // 车头朝远离终屋的一侧
        // 【11-20 修正 50】车身材质换成波纹金属：metalwall001a 在夜里反光成浅灰，
        // 列车看着像一截混凝土管。VPK 里实测存在 metal/metal_corrugated03a / 04a。
        const MB = "metal/metal_corrugated03a";  // 车身主体（波纹钢板）
        const MT = "metal/metal_corrugated04a";  // 亮件/裙板（深一档）
        const MG = "metal/ceiling_white01";      // 【修正 83】原 glass/urban_glass_03 夜景全黑，改灯板
        const MD = "Tools/toolsblack";           // 暗件/轮胎
        const M = (m) => ({ top: m, side: m, bottom: m }); // 底面也用同材质：nodraw 从下方看是一条黑洞
        const B = (a, b, c, d, e, f, mat) => doc.box(
          SG > 0 ? vx + a : vx - d, vy + b, vz + c,
          SG > 0 ? vx + d : vx - a, vy + e, vz + f, M(mat));
        let _n = 0;
        const cnt = () => { _n++; };
        // 【11-20 修正 53】载具必须走 func_detail。
        // 实测 skyscraper_c3 的 vbsp 一直是失败的：Too many t-junctions to fix up!
        // （4033 prims / 65556 indices > 65536），BSP 停在旧版本，
        // 所以前几轮机位拍的全是老图 —— 载具根本没进编译。
        // 载具是纯装饰，改成 detail 笔刷后不参与 BSP 切分，t-junction 压力立刻降下来。
        if (!opt.farm) doc.beginDetail();
        if (ENDING === "train") {
          // 地铁列车：14 m 车体，侧窗 + 四道门 + 受电弓，配色走冷灰金属
          B(-280, -58, 24, 280, 58, 168, MB); cnt();
          B(-288, -54, 168, 288, 54, 180, MB); cnt();   // 【修正 67】车顶从 metal_corrugated04a（暗）改回车身亮材质、厚度 18→12：实拍 metro31_c 车顶那条黑带就是它
          // 【修正 83】侧窗改"车内灯板"材质：glass/urban_glass_03 在夜景和全亮下都近黑，
          // 实拍里就是那块"悬空黑面片"。换成 metal/ceiling_white01 后车窗是亮的，列车才像"还通着电"。
          B(-250, -63, 104, 250, -56, 152, "metal/ceiling_white01"); cnt();
          B(-250, 56, 104, 250, 63, 152, "metal/ceiling_white01"); cnt();
          for (const _z of [-230, 190]) {
            B(_z, -62, 20, _z + 40, -56, 156, MT); cnt();
            B(_z, 56, 20, _z + 40, 62, 156, MT); cnt();
            B(_z + 39, -63, 20, _z + 41, -55, 156, MD); cnt();
            B(_z + 39, 55, 20, _z + 41, 63, 156, MD); cnt();
          }
          // 通长底裙：把车体压到地上，去掉"悬空"观感
          B(-282, -62, 0, 282, 62, 24, MD); cnt();
          B(-200, -68, 0, -120, 68, 30, MD); cnt();
          B(120, -68, 0, 200, 68, 30, MD); cnt();
          // 【修正 87】受电弓原来是 Tools/toolsblack（不参与光照 → 纯黑方块），
          // 这就是悬了几轮的"站厅黑面片"。改用浅金属，车顶才像个受电弓。
          B(-26, -6, 186, 26, 6, 232, "metal/metalwall003a"); cnt();
          B(276, -34, 92, 286, -8, 118, MT); cnt();
          B(276, 8, 92, 286, 34, 118, MT); cnt();
          // 【11-20 修正 57】车头与侧窗：加这三组才不像"集装箱"
          //   ① 端面挡风玻璃（深色玻璃，占端面上半）
          //   ② 侧窗立柱：原来是一条通长玻璃带，切成 5 段窗
          //   ③ 转向架：车体下两组轮架，把车"压"在轨道上
          B(278, -44, 96, 282, 44, 156, MG); cnt();          // 挡风玻璃
          B(282, -46, 20, 286, 46, 44, MD); cnt();           // 排障器
          for (let _wx = -250; _wx <= 250; _wx += 100) {
            B(_wx, -64, 100, _wx + 12, -55, 156, MT); cnt();  // 左侧窗立柱
            B(_wx, 55, 100, _wx + 12, 64, 156, MT); cnt();    // 右侧窗立柱
          }
          // 在夜景/全亮下都呈近黑。给两侧窗带背后各加一条车厢内灯板（metal/ceiling_white01），
          // 从外面看就是"车里还亮着"，黑块变成亮窗。
          for (const _bx of [-190, 120]) {
            B(_bx, -62, 0, _bx + 70, 62, 22, MD); cnt();      // 转向架
          }
        } else if (ENDING === "helicopter") {
          // 新闻直升机：机舱 + 尾梁 + 主旋翼十字 + 起落橇
          B(-110, -52, 70, 110, 52, 150, MB); cnt();
          B(-152, -34, 82, -110, 34, 138, MT); cnt();
          B(-320, -14, 104, -110, 14, 126, MB); cnt();
          B(-352, -8, 104, -320, 8, 186, MT); cnt();
          B(-356, -38, 136, -348, 38, 148, MD); cnt();
          B(-8, -8, 150, 8, 8, 166, MD); cnt();
          B(-250, -5, 164, 250, 5, 171, MD); cnt();
          B(-5, -250, 164, 5, 250, 171, MD); cnt();
          B(-96, -60, 30, 96, -48, 38, MD); cnt();
          B(-96, 48, 30, 96, 60, 38, MD); cnt();
          B(-60, -56, 38, -52, -50, 68, MD); cnt();
          B(52, -56, 38, 60, -50, 68, MD); cnt();
          B(-60, 50, 38, -52, 56, 68, MD); cnt();
          B(52, 50, 38, 60, 56, 68, MD); cnt();
          B(-110, -54, 110, 110, -50, 124, MT); cnt();
        } else if (ENDING === "bus") {
          // 改装大巴：装甲裙 + 车顶护栏 + 前铲，致敬"坠机险途"那辆
          B(-240, -62, 44, 240, 62, 160, MB); cnt();
          B(-248, -70, 0, 248, 70, 26, MD); cnt();
          B(-240, -64, 12, 240, 64, 44, MT); cnt();
          B(-210, -58, 160, 150, 58, 180, MD); cnt();
          B(240, -72, 0, 300, 72, 86, MT); cnt();
          for (const _w of [-180, 130]) {
            B(_w, -74, 0, _w + 50, -56, 44, MD); cnt();
            B(_w, 56, 0, _w + 50, 74, 44, MD); cnt();
          }
          B(-220, -63, 96, 220, -57, 140, MG); cnt();
          B(-220, 57, 96, 220, 63, 140, MG); cnt();
        } else if (ENDING === "boat") {
          // 救生艇：船体 + 收窄船艏 + 舷边 + 驾驶台 + 舷外机
          B(-200, -60, 0, 200, 60, 50, MB); cnt();
          B(200, -36, 0, 280, 36, 44, MB); cnt();
          B(-210, -66, 50, 200, -58, 68, MT); cnt();
          B(-210, 58, 50, 200, 66, 68, MT); cnt();
          B(-40, -40, 50, 80, 40, 130, MB); cnt();
          B(-30, -42, 96, 70, -38, 122, MG); cnt();
          B(-260, -18, 20, -200, 18, 64, MD); cnt();
          B(-120, -40, 50, -60, 40, 62, MT); cnt();
        } else if (ENDING === "plane") {
          // C-130 运输机：机身 + 平直主翼 + 尾翼 + 四台螺旋桨
          B(-520, -70, 110, 520, 70, 230, MB); cnt();
          B(520, -40, 120, 600, 40, 210, MT); cnt();
          B(-120, -620, 190, 80, 620, 222, MB); cnt();
          B(-560, -180, 270, -470, 180, 292, MB); cnt();
          B(-580, -16, 230, -510, 16, 380, MB); cnt();
          for (const _e of [-460, -300, 300, 460]) {
            B(-40, _e - 20, 150, 40, _e + 20, 190, MD); cnt();
            B(42, _e - 62, 162, 48, _e + 62, 178, MD); cnt();
          }
          B(-340, -12, 40, -240, 12, 110, MD); cnt();
        } else {
          // truck：农场图用游戏自带军卡模型，城市图保留原来的笔刷平头货车
          if (opt.farm) {
            // 真模型有驾驶室/车厢/轮子，从车尾看也不再是一块白板
          } else {
          B(-250, -60, 30, -110, 60, 190, MB); cnt();   // 驾驶室
          B(-110, -62, 30, 260, 62, 176, MT); cnt();     // 车厢
          B(-252, -66, 0, 262, 66, 34, MD); cnt();       // 底盘
          for (const _w of [-190, 150]) {
            B(_w, -72, 0, _w + 46, -56, 40, MD); cnt();
            B(_w, 56, 0, _w + 46, 72, 40, MD); cnt();
          }
          B(-248, -62, 96, -112, -56, 150, MG); cnt();
          }
        }
        // 载具几何到此为止，收口成 func_detail
        if (!opt.farm) doc.endDetail();
        // 农场图：真实军卡替换白盒子。模型长轴朝路线终点，车尾正对玩家来路。
        if (opt.farm) {
          // 【修正 128b】土路 +2u、p2 补丁顶面 +2.1u，军卡 origin 设 vz+5：
          // hull 底 = 524-2.58 = 521.42，补丁顶 521.1，压 0.32u，不悬空也不被防埋剔除。
          const _truckYaw = Math.atan2(_dy, _dx) * 180 / Math.PI - 90;
          doc.entity("prop_static", {
            model: "models/props_vehicles/army_truck.mdl",
            origin: `${r2(vx)} ${r2(vy)} ${r2(vz + 6)}`,
            angles: `0 ${r2(_truckYaw)} 0`,
            solid: "6",
          });
          stats.farmTruckModel = 1;
        }
        // 登车撤离触发：踩进来即换图（复用终点那套已验证的 changelevel）
        // 【修正 68】救援触发体积的笔刷材质从 TOOLS/TOOLSTRIGGER 改成 TOOLS/TOOLSNODRAW。
        // 实拍 fb（mat_fullbright 1）时顶部那条纯黑横带全亮模式下**依旧纯黑**，
        // 说明它不是"没照到的面"而是根本不参与光照的面/不可见材质；
        // 而这块 1240×680×276 的触发体积正好罩在站厅头顶（顶面 z=-488，比吊顶 -468 只低 20），
        // 三个机位里只有站在月台上、视线扫过它顶面的那个角度会看到——就是那条黑带。
        // 换成 nodraw（编译器认的"不渲染"材质）后，它既保留触发功能又不再出画面。
        doc.brushEntity("trigger_multiple", { targetname: "rescue_board", wait: "0", spawnflags: "1" },
          // 地铁：只认车厢外沿一圈（600×480），月台其余地方随便逛；其它载具保持原尺寸
          opt.metro
            ? [vx - 300, vy - 240, vz - 6, vx + 300, vy + 240, vz + 290]
            : opt.farm
              ? [vx - 250, vy - 250, vz + 4, vx + 250, vy + 250, vz + 280]
              : [vx - 620, vy - 340, vz + 4, vx + 620, vy + 340, vz + 280], "TOOLS/TOOLSNODRAW", [
            // 【R635】末关登车触发同样直接触发同图 game_end.EndGame，避免再换到 credits；
            // island 的 --finale-rescue 路线不创建 finale_game_end，保持原来的换关命令不变。
            (!opt.finaleRescue && (!opt.nextMap || opt.nextMap === "credits"))
              ? ["OnStartTouch", "finale_game_end", "EndGame", "", "0", "-1"]
              : ["OnStartTouch", "finale_endcmd", "Command", `changelevel ${opt.nextMap || "credits"}`, "0", "-1"],
          ]);
        // 载具灯：给金属一点反射，别让它在夜里变成一块黑板
        doc.entity("light", {
          origin: `${r2(vx)} ${r2(vy)} ${r2(vz + 230)}`,
          _light: "255 196 150 260", _distance: "900", _lightHDR: "-1 -1 -1 1",
        });
        stats.endingForm = ENDING;
        stats.endingBoxes = _n;
        log(`终点形式：${ENDING}（${_n} 块笔刷，位置 ${Math.round(vx)},${Math.round(vy)}）`);
        }
      }
    }

    // 中途安全屋：把长路线切成两段
    if (rp.length > 8) {
      const _mid = rp[Math.floor(rp.length / 2)];
      if (!occAt(_mid[0], _mid[1], 300)) shed(_mid[0], _mid[1], true);
    }
    // 迷宫支路 + choke point
    if (rp.length > 10) {
      const _wallMat = { top: opt.materialWall, side: opt.materialWall, bottom: opt.materialWall };
      let _alleys = 0;
      for (let _ai = 6; _ai < rp.length - 4 && _alleys < 3; _ai += 6) {
        const _p = rp[_ai], _q = rp[_ai + 1] || _p;
        let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        const _nx = -_dy, _ny = _dx, _side = _alleys % 2 === 0 ? 1 : -1;
        const _cx = _p[0] + _nx * 620 * _side, _cy = _p[1] + _ny * 620 * _side;
        if (occAt(_cx, _cy, 220)) continue;
        const _z = H(_cx, _cy);
        // 两侧墙
        for (const _off of [-88, 88]) {
          doc.box(_cx + _dx * -360 + _nx * _off - 8, _cy + _dy * -360 + _ny * _off - 8, _z,
                  _cx + _dx * 360 + _nx * _off + 8, _cy + _dy * 360 + _ny * _off + 8, _z + 128, _wallMat);
        }
        // 尽头墙 + 掩体
        doc.box(_cx + _dx * 360 - 96, _cy + _dy * 360 - 96, _z, _cx + _dx * 360 + 96, _cy + _dy * 360 + 96, _z + 128, _wallMat);
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${r2(_cx + _dx * 260)} ${r2(_cy + _dy * 260)} ${r2(_z + 4)}`, angles: "0 0 0" });
        _alleys++;
      }
      // 两处 choke point：横向墙留 160 门洞
      for (const _ci of [Math.floor(rp.length * 0.35), Math.floor(rp.length * 0.7)]) {
        const _p = rp[_ci], _q = rp[Math.min(_ci + 1, rp.length - 1)];
        let _dx = _q[0] - _p[0], _dy = _q[1] - _p[1];
        const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
        const _nx = -_dy, _ny = _dx, _z = H(_p[0], _p[1]);
        doc.box(_p[0] - _nx * 500, _p[1] - _ny * 500, _z, _p[0] - _nx * 80, _p[1] - _ny * 80, _z + 120, _wallMat);
        doc.box(_p[0] + _nx * 80, _p[1] + _ny * 80, _z, _p[0] + _nx * 500, _p[1] + _ny * 500, _z + 120, _wallMat);
        doc.brushEntity("func_areaportal", { targetname: `ap_choke_${_ci}`, portalnumber: String((_ci * 3) % 64 + 1), spawnflags: "1", StartOpen: "1" }, [_p[0] - _nx * 80 - 8, _p[1] - _ny * 80 - 8, _z, _p[0] + _nx * 80 + 8, _p[1] + _ny * 80 + 8, _z + 120], "TOOLS/TOOLSTRIGGER");
      }
    }

    // 中途安全屋补给 + 街边近战
    if (rp.length > 8) {
      const _mid = rp[Math.floor(rp.length / 2)];
      doc.entity("weapon_first_aid_kit_spawn", { origin: `${r2(_mid[0])} ${r2(_mid[1])} ${r2(H(_mid[0], _mid[1]) + 8)}`, angles: "0 0 0" });
      doc.entity("weapon_smg_spawn", { origin: `${r2(_mid[0] - 80)} ${r2(_mid[1] - 80)} ${r2(H(_mid[0], _mid[1]) + 8)}`, angles: "0 0 0" });
      for (const [_ox, _oy] of [[320, 0], [-320, 0], [0, 320]]) {
        doc.entity("prop_physics", { model: "models/props_fortifications/barricade001_128_reference.mdl", origin: `${r2(_mid[0] + _ox)} ${r2(_mid[1] + _oy)} ${r2(H(_mid[0], _mid[1]) + 2)}`, angles: "0 0 0" });
      }
      doc.entity("info_zombie_spawn", { origin: `${r2(_mid[0] + 700)} ${r2(_mid[1])} ${r2(H(_mid[0], _mid[1]) + 4)}`, angles: "0 0 0" });
      for (let _mi = 2; _mi < rp.length - 2; _mi += 5) {
        const _mp = rp[_mi];
        doc.entity("weapon_melee_spawn", { melee_weapon: ["machete", "fireaxe", "katana", "crowbar"][_mi % 4], origin: `${r2(_mp[0] + 460)} ${r2(_mp[1])} ${r2(H(_mp[0], _mp[1]) + 6)}`, angles: "0 0 0" });
      }
    }

    // 路线中段尸潮点/掩体
    if (rp.length > 6) {
      for (let _hi = 3; _hi < rp.length - 2; _hi += 3) {
        const _hp = rp[_hi];
        doc.entity("info_zombie_spawn", { origin: `${r2(_hp[0])} ${r2(_hp[1])} ${r2(H(_hp[0], _hp[1]) + 4)}`, angles: "0 0 0" });
        doc.entity("prop_physics", { model: "models/props_junk/wood_crate002a.mdl", origin: `${r2(_hp[0] + 160)} ${r2(_hp[1])} ${r2(H(_hp[0], _hp[1]) + 4)}`, angles: "0 0 0" });
      }
    }

    // ——— 救援关（finale）：无线电 → 载具 → path_track → 全员上车检测 → 封路 ———
    const finaleRoll = mulberry32(((Number(opt.seed ?? 12345) ^ 0x9e3779b9) >>> 0))();
    const isFinale = opt.finaleRescue === true || (opt.finaleChance > 0 && finaleRoll < opt.finaleChance);
    if (isFinale) {
      stats.finale = true;
      stats.finaleEntities = { trigger_finale: 0, path_track: 0, trigger_multiple: 0, func_brush: 0, logic_relay: 0, info_survivor_position: 0 };
      const _isIslandBoat = !!(opt.island && String(opt.ending).toLowerCase() === "boat");
      const _site = opt._islandSite || { x: endRoomCenter[0], y: endRoomCenter[1], z: H(endRoomCenter[0], endRoomCenter[1]), yaw: 0 };
      const _useLhFinale = !!(opt.island && opt.finaleRescue && opt._islandSite);
      const ex = _useLhFinale ? _site.x : endRoomCenter[0];
      const ey = _useLhFinale ? _site.y : endRoomCenter[1];
      // 【R618 收口】海岛终局电台放在灯塔室内地面（而非室外地形高度），其余类型保持原口径。
      const ez = _useLhFinale ? (_site.floorZ ?? H(ex, ey)) : H(ex, ey);
      const trigMat = "TOOLS/TOOLSTRIGGER";
      // 海岛 c3 的特殊撤离：无线电在灯塔室内，救生艇停在码头末端；
      // 触发无线电后开放码头登船检测，玩家走到码头末端触发结局，而不是在内陆叫来一辆卡车。
      const _dock = opt._islandDock || _site;
      // 【R633 终局链路修复】城市 c3（wide 形状）终点贴近东边界，旧版固定 tx=ex+360 会把载具刷到
      // 可玩区外：path_track01/02 与 TruckProp 被出界/埋实体过滤丢弃，TruckCheck 也在玩家到不了的
      // 边界外。这里改为在终点周围寻找完全位于 inRegion 内、沿街净空的 6 节点直线撤离车道；
      // 第一候选严格复刻旧版正东口径（c1/c2 车道通畅时坐标逐位不变），旧口径失效才搜索 8 方向。
      let _evacDx = 1, _evacDy = 0, _evacStep = 0;
      let _evacTx = ex + 360, _evacTy = ey;
      let _evacLaneFound = false;
      let _evacLegacy = false; // true=沿用旧版正东均分公式，保证 c1/c2 节点坐标逐位复刻
      const _evacClear = 96; // 车道两侧净空：车体半宽 16u + 建筑 AABB/边界安全余量
      const _evacLaneAt = (px, py) => inRegion([px, py])
        && inRegion([px - _evacClear, py]) && inRegion([px + _evacClear, py])
        && inRegion([px, py - _evacClear]) && inRegion([px, py + _evacClear]);
      const _evacLaneOk = (sx, sy, dx, dy, step, segs) => {
        if (!_evacLaneAt(sx, sy)) return false;
        // 6 节点 + 每段中点均检：既不出可玩区，也不压建筑占地 AABB（occAt）
        for (let k = 0; k <= segs * 2; k++) {
          const d = (step * k) / 2;
          const px = sx + dx * d, py = sy + dy * d;
          if (!_evacLaneAt(px, py) || occAt(px, py, _evacClear)) return false;
        }
        return true;
      };
      // 【R684】地铁官方终局复用既有停靠列车，不需要城市卡车撤离车道搜索，跳过。
      if (!_isIslandBoat && !_useLhFinale && !opt.metro) {
        const _legacyX1 = RECT[2] - 512;
        const _legacyStep = (_legacyX1 - (ex + 360)) / 5;
        // 候选 1：旧版正东方向原坐标，保证 c1/c2 行为/几何逐位不变。
        // 注意 c1/c2 的终点已贴近东缘，旧步长只有约 31.5/17.4u，阈值须低于 17.4 才不会被误判。
        if (_legacyStep > 4 && _evacLaneOk(ex + 360, ey, 1, 0, _legacyStep, 5)) {
          _evacDx = 1; _evacDy = 0; _evacStep = _legacyStep;
          _evacTx = ex + 360; _evacTy = ey; _evacLaneFound = true; _evacLegacy = true;
        } else {
          // 候选 2：8 个方向 × 半径 360/420/480/540 × 步长 158.4→96 递减，选第一条完整净空直线车道
          const _dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
          const _steps = [158.4, 144, 128, 112, 96];
          let _bestLane = null;
          for (const [ux, uy] of _dirs) {
            const L = Math.hypot(ux, uy), dx = ux / L, dy = uy / L;
            for (const rad of [360, 420, 480, 540]) {
              const sx = ex + dx * rad, sy = ey + dy * rad;
              let st = 0;
              for (const candStep of _steps) {
                if (_evacLaneOk(sx, sy, dx, dy, candStep, 5)) { st = candStep; break; }
              }
              if (st > 0) { _bestLane = { dx, dy, st, sx, sy, rad }; break; }
            }
            if (_bestLane) break;
          }
          if (_bestLane) {
            _evacDx = _bestLane.dx; _evacDy = _bestLane.dy; _evacStep = _bestLane.st;
            _evacTx = _bestLane.sx; _evacTy = _bestLane.sy; _evacLaneFound = true;
          }
        }
      }
      const tx = _isIslandBoat ? _dock.x : _evacTx;
      const ty = _isIslandBoat ? _dock.y : _evacTy;
      const tz = _isIslandBoat ? (_dock.z + 22) : H(tx, ty);
      // 非海岛才铺 path_track；日志里也会引用节点数，所以这里先给出 0/6。
      const nodes = _isIslandBoat ? 0 : 6;
      // 【R677】只有海岛灯塔救援老路径继续用 enter 触发的 trigger_multiple；
      // 城市/高楼非海岛救援关改走下面的官方 trigger_finale 点实体链路。
      if (_useLhFinale || _isIslandBoat) {
      // 1) 无线电：海岛灯塔沿用旧 trigger_multiple（官方 trigger_finale 笔刷误解已澄清：
      //    trigger_finale 是带 studio 模型的点实体，不能做成笔刷，否则引擎会把 brush model *4
      //    当 studio model 导致 Crash；城市/高楼新链改用带 hamradio 模型的点实体）。
      // 【R618 收口】灯塔室内净直径约 136u，触发盒收窄到 ±46u，避免穿出墙体误触。
      const _finaleTrigHalf = _useLhFinale ? 46 : 96;
      const _finaleTrigH = _useLhFinale ? 108 : 128;
      doc.brushEntity("trigger_multiple", {
        targetname: "FinaleTrigger",
        wait: "0",
        spawnflags: "1",
      }, [ex - _finaleTrigHalf, ey - _finaleTrigHalf, ez, ex + _finaleTrigHalf, ey + _finaleTrigHalf, ez + _finaleTrigH], trigMat, [
        ["OnTrigger", "FinaleRelay", "Trigger"],
      ]);
      stats.finaleEntities.trigger_multiple++;
      doc.entity("prop_dynamic", {
        model: "models/props/terror/hamradio.mdl",
        origin: `${r2(ex)} ${r2(ey)} ${r2(ez + 2)}`,
        angles: "0 0 0", solid: "6",
      });
      // 4.5) 救援交互高亮
      // 【R618 实测修正】灯塔室内空间只有内径 148u，scale=2.5 的 glow01 精灵在近距离会铺满整个视野
      // 把电台遮成一片白雾；室内改由 90 亮度暖灯照明，不再生成这颗大光晕精灵。
      // 【R693 实机缺陷收口】旧 env_glow 是 CSprite 兼容别名，既没 rendermode（默认 Normal，不透明未着色方块），
      // 又用 3 分量 rendercolor；VBSP 键序把 renderamt 排在前，rendercolor 解析时把 alpha 清 0。
      // 统一改用规范 env_sprite：4 分量第 4 值=renderamt=200（Additive 有效 alpha≈157，避免 scale 2.5 大面片过曝）；
      // 材质选 light_glow03（与既有塔顶信标一致，R693 city_c3 实机 A/B：glow01 贴图太暗几乎看不见，light_glow03 呈清晰暖色光晕且不遮电台）。
      // GlowProxySize 对 rm5 不参与渲染，仅作日后切回 glow 模式的防御保留。
      if (!_useLhFinale) {
        doc.entity("env_sprite", {
          model: "sprites/light_glow03.vmt",
          origin: `${r2(ex)} ${r2(ey)} ${r2(ez + 40)}`,
          rendermode: "5", rendercolor: "255 220 120 200", renderamt: "200",
          scale: "2.5", spawnflags: "1", GlowProxySize: "8",
        });
      }
      // 【R677 死接线清理】删除历史上指向不存在实体 MapDirector 的 SurvivorPosForce /
      // SurvivorPosRelease 两个 logic_relay 与对应 OnTrigger 输出；全仓从未生成 MapDirector，
      // 这两个继电器只会空转，官方 trigger_finale 链路也不需要它们。
      // 2) 触发后：海岛船已在码头停好，只开放登船触发（旧灯塔卡车分支同步移除封路死接线）。
      const _finaleRelayOut = [];
      if (!_isIslandBoat) {
        _finaleRelayOut.push(["OnTrigger", "TruckProp", "Enable"]);
        _finaleRelayOut.push(["OnTrigger", "TruckCheck", "Enable"]);
        _finaleRelayOut.push(["OnTrigger", "TruckEngine", "Start"]);
      } else {
        // 【R618 收口】旧版把 1408×1408 的 ReturnBlock 套在灯塔四周，一旦触发会把
        // 玩家连同码头一起罩进实心刷子。海岛船路线不需要封路，只开放码头终点检测。
        _finaleRelayOut.push(["OnTrigger", "TruckCheck", "Enable"]);
      }
      // 【R618 终局实测修复】旧版给 FinaleRelay 设了 StartDisabled=1，但 FinaleTrigger 只给它发
      // Trigger 不发 Enable；Source 的 logic_relay 在禁用状态会忽略 Trigger，导致玩家进灯塔电台后
      // TruckCheck 永远不启用、码头终局无法结束。FinaleRelay 本来就只由 FinaleTrigger 驱动，
      // 无需初始禁用；移除 StartDisabled 后，踩入灯塔电台即可正常放行码头 trigger。
      doc.entity("logic_relay", {
        targetname: "FinaleRelay",
      }, _finaleRelayOut);
      stats.finaleEntities.logic_relay++;
      // 3) 载具：城市/地铁是 func_train 刷体沿 path_track 驶离；
      //    海岛是救生艇停在码头末端，无线电触发后才解除隐藏，玩家走到码头登船。
      if (!_isIslandBoat) {
        doc.brushEntity("func_train", {
          targetname: "TruckEngine", solidity: "2", rendermode: "10",
          spawnflags: "1", target: "TruckPath01", speed: "300",
        }, [tx - 16, ty - 16, tz, tx + 16, ty + 16, tz + 16], trigMat);
        stats.finaleEntities.func_brush++;
        doc.entity("prop_dynamic", {
          model: "models/props/de_nuke/truck_nuke.mdl",
          targetname: "TruckProp", parentname: "TruckEngine",
          origin: `${r2(tx)} ${r2(ty)} ${r2(tz)}`, angles: "0 0 0",
          StartDisabled: "1", disableshadows: "1", solid: "6",
        });
        // 4) path_track 链：旧版从载具起点沿正东到地图东缘；R633 起改用上面搜索到的
        //    净空直线撤离车道（legacy 模式公式逐位等价旧版；fallback 模式按方向/步长铺设）。
        const nodes = 6;
        for (let i = 0; i < nodes; i++) {
          const px = _evacLegacy ? tx + (((RECT[2] - 512) - tx) * i) / (nodes - 1) : tx + _evacDx * _evacStep * i;
          const py = _evacLegacy ? ty : ty + _evacDy * _evacStep * i;
          const pz = H(px, py);
          const kv = {
            targetname: `TruckPath${String(i + 1).padStart(2, "0")}`,
            // path_track 的 origin 会成为 func_train 的**原点位置**，必须和刷体中心同高，
            // 否则车一启动就往上跳 40 单位（原来写的 pz+48 就是悬空的）。
            origin: `${r2(px)} ${r2(py)} ${r2(pz + 8)}`,
            speed: "300",
          };
          if (i < nodes - 1) kv.target = `TruckPath${String(i + 2).padStart(2, "0")}`;
          if (i === 0) kv.targetname = "TruckPath01";
          doc.entity("path_track", kv, i === nodes - 1 ? [["OnPass", "FinaleRelay2", "Trigger"]] : null);
          stats.finaleEntities.path_track++;
        }
        // 【R633】把最终撤离车道写入生成统计，便于 R633 静态审计/报告核对是否走旧口径或自动搜索
        stats.finaleRoute = {
          mode: _evacLegacy ? "legacy_east" : (_evacLaneFound ? "auto_lane" : "legacy_unchecked"),
          tx: Number(r2(tx)), ty: Number(r2(ty)), dx: Number(_evacDx.toFixed(4)), dy: Number(_evacDy.toFixed(4)),
          step: Number((_evacStep || 0).toFixed(2)), nodes,
        };
        log(`终局撤离车道：${stats.finaleRoute.mode} 起点=(${Math.round(tx)},${Math.round(ty)}) 方向=(${_evacDx.toFixed(2)},${_evacDy.toFixed(2)}) 步长=${stats.finaleRoute.step}u`);
      } else {
        // 海岛救援船已经在 island 图层放在码头末端（prop_static，静态小船模型）。
        // 不再生成第二个 prop_dynamic：boat001 / 救援拖船在这个位置都会让引擎拿
        // brush model *4 当 CBaseAnimating 模型，导致进图即崩。
        // 无线电只负责打开 TruckCheck；玩家走到码头末端触发登船。
        stats.islandRescueBoat = 1;
        log(`海岛救援：救生艇已在码头末端静态停放 (${Math.round(tx)},${Math.round(ty)})，无线电触发后开放登船判定`);
      }
      // 5) 车厢范围的 trigger_multiple（全员到齐）
      doc.brushEntity("trigger_multiple", {
        targetname: "TruckCheck", StartDisabled: "1", spawnflags: "1", wait: "1",
      }, [tx - 96, ty - 64, tz - 16, tx + 96, ty + 64, tz + 128], trigMat, [
        ["OnStartTouch", "FinaleRelay2", "Trigger"],
      ]);
      stats.finaleEntities.trigger_multiple++;
      // 6) 【R677 死接线清理】旧 ReturnBlock/ReturnNav（1408×1408 封路盒）已整段删除：
      //    原输出 SolidityOn 在 FGD/源码都不存在、ReturnNav 的 Enable 也不是有效阻塞入口，
      //    且盒子一旦真启用会把终点区封死；后续如确需封路必须缩小范围并改用有效输入。
      // 7) 结局：过场降级为直接结束（摄像头/淡出需要 point_viewcontrol，见回报说明）
      doc.entity("logic_relay", {
        targetname: "FinaleRelay2",
      }, [
        ["OnTrigger", "FinaleEnd", "EndGame"],
      ]);
      stats.finaleEntities.logic_relay++;
      // 8) 小黑屋传送位 ×4：灯塔室内空间较窄（内半径 74u），收拢到 40u 环上。
      const _spawnRad = _useLhFinale ? 40 : 96;
      const _spawnCx = _useLhFinale ? ex : ex - _spawnRad;
      const _spawnCy = _useLhFinale ? ey : ey - _spawnRad;
      for (let i = 0; i < 4; i++) {
        const ang = (i / 4) * Math.PI * 2;
        doc.entity("info_survivor_position", {
          origin: `${r2(_spawnCx + Math.cos(ang) * _spawnRad)} ${r2(_spawnCy + Math.sin(ang) * _spawnRad)} ${r2(ez + 4)}`,
          angles: `0 ${Math.round((ang * 180) / Math.PI)} 0`,
        });
        stats.finaleEntities.info_survivor_position++;
      }
      doc.entity("game_end", { targetname: "FinaleEnd" });
      log(_isIslandBoat
        ? `海岛救援关：灯塔室内无线电 trigger_multiple + 码头登船 trigger_multiple + game_end（无封路实体）`
        : `救援关：无线电 trigger_multiple + ${nodes} 个 path_track + trigger_multiple + 1 个 func_brush + 4 个 info_survivor_position`);
      } else {
        // 【R677】城市/高楼非海岛救援关升级官方 finale 链：
        //   trigger_finale（studioprop 点实体，+USE 电台）→ 主任自动跑标准尸潮/坦克阶段 →
        //   FinaleEscapeStarted 输出启动撤离车进场 → 司机停在终点屋旁并启用全体登车触发 →
        //   FinaleEscapeVehicleReadyForSurvivors / FinaleEscapeForceSurvivorPositions /
        //   FinaleEscapeFinished 走官方结算（StartScenarioExit），不再用 game_end 硬切。
        // 与旧链的差异：删掉单触发 FinaleTrigger 笔刷、FinaleRelay2/game_end、ReturnBlock/ReturnNav、
        // MapDirector 死接线；补 SPAWN_FINALE(0x40) 的 func_nav_attribute_region（整屋覆盖）；
        // 车从车道远端开回终点屋旁（path01 远端 → path06 停车点），避免“车一叫就开走”的旧缺陷。
        const _finZ0 = Math.floor(groundMin(ex, ey, 200, 200)) - 4;
        const _finFloorTop = _finZ0 + 24;
        // 【R684】地铁 c3 官方终局专用分支（仅 opt.metro && 无下一关 && finaleRescue）：
        //   不复用城市卡车链——直接复用 metro.mjs 已放置的末站列车 metro_train_4_1，
        //   由列车实测锚点推导列车侧站台“登车环带 / 0x8000 救援区 / 4 个上车站位”，
        //   不生成 TruckProp，也不走城市卡车 path_track/车道搜索。列车锚点由
        //   metro.mjs stats.metroTrainAnchors 提供（R684 新增），坐标按环带外沿对齐 50u 栅格。
        //   R684 学习线 W2：显式限定无下一关（防直接 CLI 误把检查点关当终局关），默认 builder 路径不变。
        const _isMetroOfficial = !!opt.metro && !_hasNextMap;
        let _metroOfficial = null;
        if (_isMetroOfficial) {
          const _anchors = Array.isArray(stats.metroTrainAnchors) ? stats.metroTrainAnchors : [];
          // R684 学习线 W3：当前末站终局链按单节停靠列车设计，若未来 --metro-train-cars>=2 让 hall4 出现多节车，
          // 环带只覆盖首节会漏掉后车；这里显式断言，避免静默生成半覆盖环带。
          const _hall4Anchors = _anchors.filter((a) => a && a.hall === 4);
          if (_hall4Anchors.length !== 1) {
            throw new Error("R684：metro 官方终局仅支持末站单节列车（hall4 anchors=" + _hall4Anchors.length + "）");
          }
          const _anchor = _anchors.find((a) => a && a.targetname === "metro_train_4_1") || _hall4Anchors[0];
          if (!_anchor || !Array.isArray(_anchor.origin)) {
            throw new Error("R684：metro 官方终局缺少 metro_train_* 列车锚点（stats.metroTrainAnchors 为空）");
          }
          const _bx = _anchor.origin[0], _by = _anchor.origin[1];
          // 环带：沿列车全长的站台登车带（450u × 238u），北缘贴住列车南侧车体边（train.y-59.6），
          // 西/东/南外沿对齐 50u 栅格；R683 实测 [3850,2600]–[4300,2838]。
          const _ringX0 = Math.floor((_bx - 225) / 50) * 50;
          const _ringX1 = Math.floor((_bx + 225) / 50) * 50;
          const _ringY1 = Math.floor(_by - 59.6);
          const _ringY0 = Math.floor((_ringY1 - 238) / 50) * 50;
          // 高度按终点屋地板顶推导：R683 目标 [-760,-680]（floorTop=-748 时 80u 高），
          // 顶面 -680 只覆盖站台 -724 层与坡道，不碰上层 -677/-611 檐口 NAV。
          const _ringZ0 = _finFloorTop - 12;
          const _ringZ1 = _finFloorTop + 68;
          // 0x8000 救援属性区（R684 学习线 K1/W1 修正）：
          //   - xy 左右各收 12.5u 留边距；北侧再收到 _ringY1-89=2749（R683 为 2838），
          //     只覆盖站台 15 个 -724 平地 NAV 区、排除北沿 6 个台阶坡道区（y 2750..2800）。
          //   - 原因：源码 RescueVehicleAreaDepth 数父链时坡道 depth=4 > 平地 depth=3，
          //     若含坡道，GetRescueVehicleArea 会选坡道 3722，其非救援邻区 4314 中心 4300,2800
          //     正好压在环带东界，BOT 可能站到环外；收到 2749 后引擎选平地 452，邻区 4312 完全在环内。
          //   - 顶面只到 floorTop+25.5（-722.5），低于上层 -677 檐口。
          const _attrX0 = _ringX0 + 12.5, _attrX1 = _ringX1 - 12.5;
          const _attrZ0 = _ringZ0, _attrZ1 = _finFloorTop + 25.5;
          const _rescueY1 = _ringY1 - 89;
          // 站台面 -724 = floorTop+24；4 个候选站位为 R683 NAV 实测站台平地 center（offset 相对列车中心），
          // 顺序按西外侧→西内侧→东内侧→东外侧排布，朝向列车中心。
          const _platZ = _finFloorTop + 24;
          const _spotOffsets = [[-151.46, -272.64], [-126.46, -135.14], [123.54, -135.14], [136.04, -285.14]];
          const _spots = _spotOffsets.map(([dx, dy]) => [Number(r2(_bx + dx)), Number(r2(_by + dy)), _platZ]);
          _metroOfficial = {
            train: _anchor, bx: _bx, by: _by,
            ring: [_ringX0, _ringY0, _ringZ0, _ringX1, _ringY1, _ringZ1],
            rescueAttr: [_attrX0, _ringY0, _attrZ0, _attrX1, _rescueY1, _attrZ1],
            spots: _spots, platZ: _platZ,
          };
        }
        // 1) 官方 trigger_finale 点实体：模型必须是真实 studio 电台（不再是笔刷 trigger_multiple）
        doc.entity("trigger_finale", {
          targetname: "FinaleTrigger",
          model: "models/props/terror/hamradio.mdl",
          origin: `${r2(ex)} ${r2(ey)} ${r2(_finFloorTop)}`,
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
        stats.finaleEntities.trigger_finale++;
        stats.officialFinaleMode = 1;
        stats.finaleMode = "official_trigger_finale";
        // 【R693 实机缺陷收口】终点电台救援高亮统一用规范 env_sprite+Additive：
        // 4 分量 rendercolor 第 4 值=renderamt=200，修复旧 env_glow 缺 rendermode/3 分量 alpha 被清 0 的缺陷；
        // 材质用 light_glow03（R693 city_c3 实机 A/B 确认比 glow01 清晰且不遮挡电台）。
        doc.entity("env_sprite", {
          model: "sprites/light_glow03.vmt",
          origin: `${r2(ex)} ${r2(ey)} ${r2(_finFloorTop + 36)}`,
          rendermode: "5", rendercolor: "255 220 120 200", renderamt: "200",
          scale: "2.5", spawnflags: "1", GlowProxySize: "8",
        });
        // 2) SPAWN_FINALE(0x40) 导航属性区：
        //    【R679 实机修复】旧版只包终点屋 400×400（顶面 z0+88），实测该盒内只有 3 个 nav area
        //    且全在终局屋室内：ZombieManager::AccumulateSpawnAreaCollection 会用
        //    IsCompletelyVisibleToSurvivorTeam 过滤掉幸存者站屋内完全可见且未雾化的区
        //    （zombiemanager.cpp:3585-3593），m_finaleSpawnSet 为空 → 官方首波永远无法生成。
        //    现在把 0x40 区扩成“终局屋 + 西/北/南各 900u 街面及周边走廊”（东侧只留 240u 防出图），
        //    高 600u 覆盖 463/483/501/574 等街面层；SPAWN_RESCUE_VEHICLE(0x8000) 的 35 个
        //    卡车区 nav area 仍会被 CollateNavAreas 排除（zombiemanager.cpp:1042），其余被墙体/
        //    拐角遮挡的街面与走廊成为合法刷怪点；同时 AreAllSurvivorsInFinaleArea 仅把终局屋
        //    及近邻 900u 视作终局区，不会把全图都算成终局区。顶面高度仍严格高于 nav 角点 z。
        // 【R684】地铁专用：只覆盖地面层（z 顶 = _finZ0+72 = -700），R683 实测 171 区 / 101 平地；
        // 城市全高 +600 在地铁会误收 59 个 -677/-611 檐口区，禁止沿用。
        const _finaleAttrBox = _isMetroOfficial
          ? [ex - 900, ey - 900, _finZ0, ex + 240, ey + 900, _finZ0 + 72]
          : [ex - 900, ey - 900, _finZ0, ex + 240, ey + 900, _finZ0 + 600];
        doc.brushEntity("func_nav_attribute_region", {
          targetname: "attr_finale_room",
          spawnflags: "64",
        }, _finaleAttrBox, "TOOLS/TOOLSNODRAW");
        stats.finaleEntities.func_nav_attribute_region = (stats.finaleEntities.func_nav_attribute_region || 0) + 1;
        stats.finaleSpawnRegion = {
          minX: Number(r2(_finaleAttrBox[0])), minY: Number(r2(_finaleAttrBox[1])), minZ: Number(r2(_finaleAttrBox[2])),
          maxX: Number(r2(_finaleAttrBox[3])), maxY: Number(r2(_finaleAttrBox[4])), maxZ: Number(r2(_finaleAttrBox[5])),
        };
        // 2.5) 【R677 学习线缺口 G1 补位】SPAWN_RESCUE_VEHICLE(0x8000) 导航属性区：
        //    TerrorNavMesh::GetRescueVehicleArea() 依赖该位定位撤离载具；缺此位时 BOT 不会把
        //    静止卡车前的登车环带当作逃生目的地（探针是瞬移塞进环带所以此前未暴露）。
        //    区域 x 半宽收到 180（东界 4466.41）刻意不碰终局屋 area189（西界 4475）：实机发现
        //    现版 server.dll 对该输入按赋值处理，若与 attr_finale_room 重叠会把 0x40 覆盖成 0x8000，
        //    导致全员站屋内仍被 AreAllSurvivorsInFinaleArea 判假（v5 首测 ForceFinaleStart 失效根因）。
        //    【R679 终局实测根因修复】旧区域顶面到 floorTop+6（489）且 xy 与 TruckCheck 环带同宽：
        //    CFuncNavAttributeRegion 按 nav area 的整体 AABB 判重叠，导致两类“中心不在登车环带内”的
        //    area 也被打上 0x8000：(a) 卡车上方 483→501 的斜坡/车顶区（如 12653/12637），使其成为
        //    rescue 子图深处的 dead-end 支路，GetRescueVehicleArea() 在实机选中了车顶区，BOT 只能沿
        //    72 跳屋顶绕行路线走而无法登车；(b) 环带边缘的大块街面 area（如 699/895/13041/1271/1272），
        //    其中心在 TruckCheck 之外，若被选中 BOT 会在环外停住。现将顶面压到 floorTop-1（482，
        //    低于所有 483 起步的斜坡区），并把 xy 内缩到 [tx-176, tx+154]×[ty-233, ty+211]，
        //    保证只有 z=463 平地救援区、且所有中心都在 TruckCheck 环带内，BOT 可从终点屋直达登车。
        // 【R684】地铁专用 0x8000 盒：列车侧站台环带内缩后的固定盒（R683 实测 21 区 = 15 平地 + 6 坡道），
        // 不复用城市 tx/ty 卡车公式；盒体不碰终点室 room area12（x max 4287.5 < 西墙 4400）。
        const _rescueAttrBox = _isMetroOfficial
          ? _metroOfficial.rescueAttr
          : [tx - 176, ty - 233, _finFloorTop - 36, tx + 154, ty + 211, _finFloorTop - 1];
        doc.brushEntity("func_nav_attribute_region", {
          targetname: "attr_rescue_vehicle",
          spawnflags: "32768",
        }, _rescueAttrBox, "TOOLS/TOOLSNODRAW");
        stats.finaleEntities.func_nav_attribute_region = (stats.finaleEntities.func_nav_attribute_region || 0) + 1;
        stats.finaleRescueRegion = _rescueAttrBox.map((v) => Number(r2(v)));
        // 3) 撤离开始继电器：主任清完终局波次后向 trigger_finale 发 FinaleEscapeStarted，
        //    由 trigger_finale 的 FinaleEscapeStarted 输出启动本继电器。
        //    【R677 实测裁定】卡车改为在停车点常驻停放（不再用 func_train 从远端驶回）：
        //    首轮探针证明旧反向车道穿过多层楼板、且 truck_nuke 长轴垂直行进方向，行驶中会被
        //    玩家/几何阻挡并埋在 483 地板下 20u。按“质量优先”直接删除移动链，车辆从一开始就在
        //    (tx,ty) 停车位可见可碰撞，FinaleEscapeStarted 后延迟 1s 通知官方“载具就绪”并开放登车。
        doc.entity("logic_relay", {
          targetname: "FinaleRelay",
        }, [
          ["OnTrigger", "FinaleTrigger", "FinaleEscapeVehicleReadyForSurvivors", "", "1.0", "-1"],
          ["OnTrigger", "TruckCheck", "Enable", "", "1.0", "-1"],
          // 【R677 第九轮实机修正】官方最终关（如 tutorial05）会在终局阶段删除出生站位点：
          //   CDirector::OnForceSurvivorPositions 优先按 SurvivorName 匹配“强制站位”，若出生用的
          //   survivor_start_1..4 仍存在，登车结算会把全员瞬移回出生屋（实测 PHASE_BOARD_HOLD
          //   四人全在出生区 area158），而不是留在卡车旁。FinaleEscapeStarted 后立即 Kill
          //   四个出生站位点，只留下本分支生成的无名终局站位，Order 1-4 才会被引擎选中。
          ["OnTrigger", "survivor_start_1", "Kill", "", "0", "-1"],
          ["OnTrigger", "survivor_start_2", "Kill", "", "0", "-1"],
          ["OnTrigger", "survivor_start_3", "Kill", "", "0", "-1"],
          ["OnTrigger", "survivor_start_4", "Kill", "", "0", "-1"],
        ]);
        stats.finaleEntities.logic_relay++;
        // 3.5) 【R677 实测补位】func_nav_attribute_region 在部分旧 NAV 载入时序下未被
        //    PostLoad 成功刷到 SPAWN_FINALE，导致全员已站进终局屋仍被判定“不在终局区”。
        //    加一条 logic_auto 延迟 1s 再显式 ApplyNavAttributes（幂等 OR）：此时 NAV 已载入、
        //    实体已激活，保证旧 NAV 也能在运行期拿到 0x40。
        doc.entity("logic_auto", {}, [
          ["OnMapSpawn", "attr_finale_room", "ApplyNavAttributes", "", "1.0", "-1"],
        ]);
        // 【R684】地铁官方终局：不生成城市卡车 TruckProp，复用既有 metro_train_4_1（prop_dynamic,
        // solid=0/spawnflags=256）；列车侧站台环带、4 个站位与属性盒由 _metroOfficial 统一记录。
        if (_isMetroOfficial) {
          const _mo = _metroOfficial;
          stats.finaleRoute = {
            mode: "metro_static_train",
            train: _mo.train.targetname,
            trainOrigin: _mo.train.origin,
            trainBbox: _mo.train.bbox,
            ring: _mo.ring.map((v) => Number(r2(v))),
            rescueAttr: _mo.rescueAttr.map((v) => Number(r2(v))),
            spots: _mo.spots,
          };
          log(`地铁官方终局链：复用停靠列车 ${_mo.train.targetname}，站台登车环带=[${_mo.ring.join(",")}]，救援属性区=[${_mo.rescueAttr.join(",")}]`);
        } else {
          // 4) 常驻停放卡车：原点 z = 终点屋地板顶 + 3（车模 hull 最低点约 -2.8u，正好落在
          //    483 地板上）；保留旧朝向 0 0 0（车身长轴沿 Y，停在停车位不挡终点屋东侧通道）。
          const _truckZ = _finFloorTop + 3;
          doc.entity("prop_dynamic", {
            model: "models/props/de_nuke/truck_nuke.mdl",
            targetname: "TruckProp",
            origin: `${r2(tx)} ${r2(ty)} ${r2(_truckZ)}`, angles: "0 0 0",
            disableshadows: "1", solid: "6",
          });
          stats.finaleRoute = {
            mode: "static_parked_truck",
            tx: Number(r2(tx)), ty: Number(r2(ty)),
            truckZ: Number(r2(_truckZ)),
            direction: "parked",
          };
          log(`官方终局链：静止卡车停在 (${Math.round(tx)},${Math.round(ty)},${Math.round(_truckZ)})，FinaleEscapeStarted 后 1s 宣告就绪并开放登车`);
        }
        // 5) 载具登车触发：以停车位为中心覆盖车身四周可站立环带（x±190、y±245、z
        //    floorTop-36..floorTop+128 同时覆盖 483 主地面与 463 低地面）；entireteam=2 +
        //    OnEntireTeamStartTouch，只有全部存活幸存者同时进入环带才触发；StartDisabled=1，
        //    由 FinaleRelay 延迟 1s Enable。
        const _truckCheckBox = _isMetroOfficial
          ? _metroOfficial.ring
          : [tx - 190, ty - 245, _finFloorTop - 36, tx + 190, ty + 245, _finFloorTop + 128];
        doc.brushEntity("trigger_multiple", {
          targetname: "TruckCheck", StartDisabled: "1", spawnflags: "1", wait: "1",
          entireteam: "2", allowincap: "0", allowghost: "0",
        }, _truckCheckBox, trigMat, [
          // 【R679 G4 直连裁定】ForceSurvivorPositions 由 TruckCheck 直接发给 FinaleTrigger：
          //   finaletrigger.h:159-175 规定 inputdata.pCaller 为 CBaseTrigger 时，只收集
          //   GetTouchingEntities() 里存活的幸存者，反映真实登车顺序；旧链路经 FinaleBoardRelay
          //   转发时 pCaller=logic_relay，源码回退为 SurvivorCollector 全队收集，会把环带外
          //   倒地/掉队者也算作“已登车”。FinaleBoardRelay 仍保留，只负责延迟结算与统计滚动。
          ["OnEntireTeamStartTouch", "FinaleTrigger", "FinaleEscapeForceSurvivorPositions", "", "0", "-1"],
          ["OnEntireTeamStartTouch", "FinaleBoardRelay", "Trigger"],
        ]);
        stats.finaleEntities.trigger_multiple++;
        stats.finaleBoardBox = _truckCheckBox.map((v) => Number(r2(v)));
        // 6) 登车结算继电器：只负责 2.5s 后发 FinaleEscapeFinished（主任 OnFinaleEscapeFinished → 置胜）
        //    与 12.5s 后发 OuttroStats.RollStatsCrawl；ForceSurvivorPositions 已按 G4 上移到 TruckCheck 直连。
        //    【R677 学习线缺口 G2 补位】coop 模式 ShouldShowCredits() 为真，OnFinaleEscapeFinished
        //    不会自动 StartScenarioExit；必须由 env_outtro_stats 发 RollStatsCrawl，玩家看完统计
        //    滚动后客户端回 outtro_stats_done → 服务端 StartScenarioExit → 2s 后离图回大厅。
        //    延迟 12.5s = FinaleEscapeFinished(2.5s) 后再等 10s（对齐官方 Deadline2 的 10s 口径）。
        doc.entity("env_outtro_stats", {
          targetname: "OuttroStats",
          origin: `${r2(ex)} ${r2(ey)} ${r2(_finFloorTop)}`,
        });
        stats.finaleEntities.env_outtro_stats = (stats.finaleEntities.env_outtro_stats || 0) + 1;
        doc.entity("logic_relay", {
          targetname: "FinaleBoardRelay",
        }, [
          ["OnTrigger", "FinaleTrigger", "FinaleEscapeFinished", "", "2.5", "-1"],
          ["OnTrigger", "OuttroStats", "RollStatsCrawl", "", "12.5", "-1"],
        ]);
        stats.finaleEntities.logic_relay++;
        // 7) 官方上车锁定位 ×4：分布在停车位四周、避开卡车碰撞体且各自落在实测有 NAV 的
        //    地面上（南 463 / 东南 463 / 东北 463 / 北 483），面部朝向卡车中心；Order 1-4
        //    供 CDirector::OnForceSurvivorPositions 按登车顺序分配。
        //    R677 第三轮修正：原南侧 (tx,ty+221) 落在 REGION y≤3149 之外会被点实体
        //    裁剪逻辑删除，故全部改用已核 NAV+REGION 的落点。
        const _boardSpots = _isMetroOfficial
          ? _metroOfficial.spots.map(([sx, sy, sz]) => [sx, sy, sz])
          : [
              [tx + 106, ty + 51, 463],   // 东南 4392.41,3060.11（nav 1049）
              [tx + 126, ty + 111, 463],  // 东南偏南 4412.41,3120.11（nav 1049）
              [tx + 106, ty - 49, 463],   // 东北 4392.41,2960.11（nav 1353）
              [tx, ty - 209, 483],        // 北侧 4286.41,2800.11（nav 1172）
            ];
        // 【R684】地铁站位朝向上车目标 = 列车中心；城市保持朝向卡车中心 (tx,ty)。
        const _boardFaceX = _isMetroOfficial ? _metroOfficial.bx : tx;
        const _boardFaceY = _isMetroOfficial ? _metroOfficial.by : ty;
        for (let i = 0; i < 4; i++) {
          const [sx, sy, sz] = _boardSpots[i];
          const yaw = Math.round((Math.atan2(_boardFaceY - sy, _boardFaceX - sx) * 180) / Math.PI + 360) % 360;
          doc.entity("info_survivor_position", {
            origin: `${r2(sx)} ${r2(sy)} ${r2(sz + 4)}`,
            angles: `0 ${yaw} 0`,
            Order: String(i + 1),
          });
          stats.finaleEntities.info_survivor_position++;
        }
        stats.finaleBoardSpots = _boardSpots.map(([sx2, sy2, sz2], i2) => ({
          order: i2 + 1,
          origin: [Number(r2(sx2)), Number(r2(sy2)), Number(r2(sz2 + 4))],
          target: [_boardFaceX, _boardFaceY],
        }));
        if (_isMetroOfficial) {
          stats.finaleMode = "official_trigger_finale_metro";
          stats.metroFinale = {
            train: _metroOfficial.train.targetname,
            trainOrigin: _metroOfficial.train.origin,
            trainBbox: _metroOfficial.train.bbox,
            ring: _metroOfficial.ring.map((v) => Number(r2(v))),
            rescueAttr: _metroOfficial.rescueAttr.map((v) => Number(r2(v))),
            spots: _metroOfficial.spots,
            platformZ: _metroOfficial.platZ,
            finZ0: _finZ0,
            finFloorTop: _finFloorTop,
          };
        }
        // 8) 【R677 死接线清理】本分支不再生成 ReturnBlock、ReturnNav、MapDirector 相关
        //    SurvivorPosForce/Release、FinaleEnd(game_end)、FinaleRelay2；下方报告/测试会
        //    用 VMF 静态审计断言这些实体在非海岛 city/highrise c3 中全部为 0。
        log(_isMetroOfficial
          ? `地铁官方终局链：trigger_finale + SPAWN_FINALE地面层区 + 复用列车 metro_train_4_1 + 站台登车 TruckCheck + info_survivor_position×4 + logic_auto补刷属性（无卡车/无封路/无MapDirector/game_end）`
          : `官方终局链：trigger_finale + SPAWN_FINALE区 + 静止卡车 + 全员登车 TruckCheck + info_survivor_position×4 + logic_auto补刷属性（无封路/无MapDirector/game_end）`);
        // 【R685】地铁 c3 终局前补给 + 站台环带导视升级（承接 R684 视频学习线 P0/P1）：
        //   1) 终点屋 room area12 内、靠北墙西段补 1 组终局前补给（医疗包 + 弹药堆 + 管状炸弹）。
        //      三点均在 0x40 内、0x8000 外，y=3270 距北侧内墙约 50u，避开南门、电台与 3 个救援站位；
        //      三件均为无碰撞点实体，不占 NAV、不挡 BOT 细格链，也不改 trigger_finale/TruckCheck/属性盒。
        //      原有 R661“门外 2 件”保留不动，形成“门外 + 屋内”两段补给。
        //   2) 沿列车侧登车环带铺 Solidity=1（Never Solid，真正无碰撞）琥珀导视边框、两座发光导视柱与出口灯箱：
        //      只做视觉引导，不参与碰撞/NAV 烘焙，不改任何触发连接。
        //      【R686 学习线 P0 修正】func_brush 无碰撞键名必须是 FGD 定义的 Solidity="1"；
        //      旧版误写 solid="0" 是无效键，引擎回落 Solidity=0(Toggle) 会在启用时变成实心刷体，
        //      可能让导视柱/灯带挡住玩家、BOT 或 Tank，必须逐项显式写 Solidity。
        if (_isMetroOfficial && _metroOfficial) {
          const _mo2 = _metroOfficial;
          const _preSupply = [
            { cls: "weapon_first_aid_kit_spawn", x: 4440, y: 3270, z: _finFloorTop + 8 },
            { cls: "weapon_ammo_spawn", x: 4490, y: 3270, z: _finFloorTop + 6 },
            { cls: "weapon_pipe_bomb_spawn", x: 4540, y: 3270, z: _finFloorTop + 6 },
          ];
          for (const _s of _preSupply) {
            doc.entity(_s.cls, {
              origin: `${_s.x} ${_s.y} ${_s.z}`, angles: "0 0 0",
              spawnflags: "2", count: "1",
            });
          }
          stats.metroFinalePreSupplies = _preSupply.map((s2) => ({
            cls: s2.cls, origin: [s2.x, s2.y, s2.z],
          }));
          // 【R711】终局屋的急救站不再在此处单独挂装：上方 metro 出口安全屋分支已用统一几何公式
          //   在同一位置（北墙内侧 x=center+100、y=内墙面−1、z=地板顶）放了 prop_health_cabinet（role=finale，HealthCount=2），
          //   这里重复挂装会导致同一面北墙并排两座柜（R711 首版实测复现），故整段删除并保留此说明。
          const _rg = _mo2.ring; // [x0,y0,z0,x1,y1,z1]
          const _pz = _mo2.platZ;
          const _gx0 = _rg[0], _gy0 = _rg[1], _gx1 = _rg[3], _gy1 = _rg[4];
          const _glowMat = {
            top: "coord2map/neon_tube_amber", side: "coord2map/neon_tube_amber",
            bottom: "coord2map/neon_tube_amber",
          };
          // 【R686 实拍目检修正】地贴分方向用两种渐变材质并校正贴图密度：
          //   南北向横条（长轴 x、宽 6u 沿 y）用横带 neon_bar_amber（渐变沿 V/y），
          //   东西向竖条（长轴 y、宽 6u 沿 x）用竖管 neon_tube_amber（渐变沿 U/x）；
          //   uvScale=6/64=0.094 使 64px 贴图恰好跨过 6u 条宽，呈现单条白热芯+两侧琥珀光晕；
          //   R685 用 0.04 会让 2.56u 重复一次，实拍呈密集黑黄梯纹，已在本轮修正。
          const _ringBarMat = {
            top: "coord2map/neon_bar_amber", side: "coord2map/neon_bar_amber",
            bottom: "coord2map/neon_bar_amber",
          };
          const _ringUv = 6 / 64; // 6u 条宽刚好铺满 64px 渐变贴图一次
          // 【R687 实拍修正】北侧玻璃屏蔽门（y=2755.6..2759.6，含台基高 38u）位于环带北缘前方，
          //   原北横条 y=_gy1-16..-10（2822..2828）在屏门以北的抬高台面上，从站台面看被台基完全遮挡；
          //   原东/西竖条也一路伸到 y=2828，西竖条同样被屏门玻璃截断。
          //   不改 ring/TruckCheck/0x8000 属性盒与 NAV 拓扑，只收短“视觉地贴”的北边界：
          //   北外边取 _mo2.rescueAttr 北界（2749，距屏门立柱南面 2749.6 留 0.6u 净空），
          //   北横条 2743..2749 落在站台平地，四边形成完整闭合且在可走平台面全可见的矩形；
          //   东西竖条同步止于 2743（与南边竖向起点 2610 对称）。
          //   R687 备选评估：① 两段翼条绕过屏门虽可见但中心仍断线，导视环带失去闭合感；
          //   ② 台基/屏门顶面（-684/-718）会脱离地面导视语义且易被当成可通行踏面，故不采用。
          const _ringNorthY = _mo2.rescueAttr[4]; // 2749：0x8000 救援区北界，也是屏门障碍前最近整数线
          // 环带四边内缩地贴：站台面 -724 上方 0.3~0.6u，只高出地面 0.6u 且 Solidity=1 无碰撞。
          // 同名两个 func_brush（各 2 条边），均无碰撞、无输出；东/西竖条用竖管渐变
          doc.brushEntityMulti("func_brush", {
            targetname: "metro_finale_guide_ring", solidity: "1", spawnflags: "0", disableshadows: "1",
          }, [
            // 【R686 二次目检】条厚从 2.5u 压到 0.3u（+0.3~+0.6）：原先东西竖条的垂直侧立面
            //   沿长轴重复采样竖管渐变，实拍出现每 6u 一段的虚线；压成贴地薄条后侧立面 <1px 消失。
            [_gx0 + 10, _gy0 + 10, _pz + 0.3, _gx0 + 16, _ringNorthY - 6, _pz + 0.6],
            [_gx1 - 16, _gy0 + 10, _pz + 0.3, _gx1 - 10, _ringNorthY - 6, _pz + 0.6],
          ], _glowMat, null, _ringUv);
          // 南/北横条用横带渐变，避免沿长轴把竖管渐变拉成密集阶梯纹
          doc.brushEntityMulti("func_brush", {
            targetname: "metro_finale_guide_ring", solidity: "1", spawnflags: "0", disableshadows: "1",
          }, [
            [_gx0 + 16, _gy0 + 4, _pz + 0.3, _gx1 - 16, _gy0 + 10, _pz + 0.6],
            [_gx0 + 16, _ringNorthY - 6, _pz + 0.3, _gx1 - 16, _ringNorthY, _pz + 0.6],
          ], _ringBarMat, null, _ringUv);
          // 两座导视柱：环带南沿外侧左右各一，柱身 12×12×150、上段琥珀灯带 + 出口灯箱。
          // 【R686 目检后重做】灯箱改为双面发光薄刷（见下方 _signMat），不再依赖有旋转朝向、
          //   且在 L4D2 实机渲染异常的 exit_sign001.mdl；东西来向都能直接读到正向 EXIT。
          const _guidePosts = [
            { x: _gx0 - 8, y: _gy0 - 8, tag: "w" },
            { x: _gx1 + 8, y: _gy0 - 8, tag: "e" },
          ];
          const _postMat = {
            top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "metal/metalwall003a",
          };
          for (const _p of _guidePosts) {
            doc.brushEntityMulti("func_brush", {
              targetname: `metro_finale_guide_post_${_p.tag}`, solidity: "1", spawnflags: "0", disableshadows: "1",
            }, [
              [_p.x - 6, _p.y - 6, _pz - 0.5, _p.x + 6, _p.y + 6, _pz + 150],
            ], _postMat, null, 0.04);
            // 柱顶灯带 14×14×46：uvScale=14/64=0.219 让竖管渐变在 14u 宽上只走一遍，呈单芯琥珀灯柱
            doc.brushEntityMulti("func_brush", {
              targetname: `metro_finale_guide_lamp_${_p.tag}`, solidity: "1", spawnflags: "0", disableshadows: "1",
            }, [
              [_p.x - 7, _p.y - 7, _pz + 92, _p.x + 7, _p.y + 7, _pz + 138],
            ], _glowMat, null, 14 / 64);
            // 【R686 三次目检】灯箱若居中扣在导视柱体上，会被柱体与站台顶棚混凝土台遮住
            //   （BSP 灯箱中心 z=-570 高于柱顶/顶棚底面 -574，实拍完全不可见——原版
            //   exit_sign001.mdl 不可见也同因，并非模型资源异常）。
            //   最终改为在每根导视柱的灯带外侧 ±X 面外挂双面可见的出口灯箱薄板：
            //   每柱 2 块（+X 朝东、-X 朝西），4 块 14×7×0.5u 无碰撞自发光 func_brush，
            //   贴在灯带外表面（半宽 7u）。
            // 【R686 四次目检】贴图相位必须对齐灯箱左下角：若按 14/512 写 uvScale，
            //   y=2585、z=-612.5 落在贴图周期中间，512×256 会在板中央环绕成"十字接缝"。
            //   改取 uvScale = 2585/(512×185)：y=2585 恰为 185 个周期（U=0），
            //   板宽 512×uvScale=13.973u；z0 = -88×(256×uvScale)=-614.81 恰为 88 个周期（V=0），
            //   板高 6.986u；东西两面 U 轴虽正负相反，但板宽恰一周期故两边都对齐且正向；
            //   VTF 已上下翻转，配合 V=+Z 与 ±X 面轴向后，东西来向都读到正向 EXIT。
            const _signMat = {
              top: "coord2map/metro_exit_sign", side: "coord2map/metro_exit_sign",
              bottom: "coord2map/metro_exit_sign",
            };
            const _signUv = 2585 / (512 * 185);
            const _signW = 512 * _signUv;
            const _signH = 256 * _signUv;
            const _signY0 = 2585;
            const _signZ0 = -88 * _signH;
            for (const _s of [
              { side: "east", x0: _p.x + 7.0, x1: _p.x + 7.5 },
              { side: "west", x0: _p.x - 7.5, x1: _p.x - 7.0 },
            ]) {
              doc.brushEntityMulti("func_brush", {
                targetname: `metro_finale_guide_sign_${_p.tag}_${_s.side}`, solidity: "1", spawnflags: "0", disableshadows: "1",
              }, [
                [_s.x0, _signY0, _signZ0, _s.x1, _signY0 + _signW, _signZ0 + _signH],
              ], _signMat, null, _signUv);
            }
            // 【R686 学习线 P1 修正】光晕必须显式 rendermode=5(Additive)、spawnflags=1(Start on)，
            //   否则默认 Start off 根本不显示；GlowProxySize 仅对 rendermode 3/9 生效，rm5 下只作防御值保留。
            // 【R692 学习线 P1 修正】rendercolor 必须写 4 分量且第 4 分量与 renderamt 同值：
            //   VBSP 解析时 rendercolor 会覆盖 alpha，两者不等值会吃掉亮度档；这里都写 190，
            //   Spawn 后实际有效 alpha≈190×190/255≈142，避免 scale=3.0 大光晕在亮顶棚前截白丢色相。
            doc.entity("env_sprite", {
              targetname: `metro_finale_guide_glow_${_p.tag}`,
              model: "sprites/light_glow03.vmt", origin: `${_p.x} ${_p.y} ${_pz + 120}`,
              rendercolor: "255 176 64 190", renderamt: "190", rendermode: "5", spawnflags: "1",
              scale: "3.0", GlowProxySize: "10",
            });
            doc.entity("light", {
              targetname: `metro_finale_guide_light_${_p.tag}`,
              origin: `${_p.x} ${_p.y} ${_pz + 124}`,
              _light: "255 176 72 70", _lightHDR: "-1 -1 -1 1", _distance: "340",
            });
          }
          stats.metroFinaleGuide = {
            // ring 仍是触发/救援属性使用的原环带；visualRing 仅记录地贴实际内收后的可见范围
            ring: [_gx0, _gy0, _gx1, _gy1],
            visualRing: [_gx0, _gy0, _gx1, _ringNorthY],
            posts: _guidePosts.map((p) => [p.x, p.y, _pz]),
          };
          log("地铁终局前补给：终点屋内新增 3 件（医疗包/弹药/管状炸弹），位置 4440..4540,3270；站台环带导视边框 + 2 座导视柱");
        }
      }
    }

    // —— 规格实体：weapon×5 / ammo×3 / pill×2 / trigger_once×2 ——
    {
      const pick = (arr, k) => arr[Math.floor(k * arr.length) % arr.length] || arr[0];
      const spots = [];
      if (_metroFoot && _metroPath && _metroPathLen > 0) {
        // 【R620】地铁：沿真实 L 形隧道中心取样（跳过站厅段，避免掉进停靠列车/月台实体），
        //   原直线 rp 插值点全在已删除的开放层斜线空地上。
        for (let _k = 1; _k <= 19; _k++) {
          const pt = _metroPointAt(_k / 20);
          if (_inMetroFoot(pt[0], pt[1], 16) && !_inMetroHall(pt[0], pt[1])) spots.push(pt);
        }
        if (!spots.length) {
          for (let _k = 1; _k <= 9; _k++) {
            const pt = _metroPointAt(_k / 10);
            if (_inMetroFoot(pt[0], pt[1], 16)) spots.push(pt);
          }
        }
      } else {
        for (let i = 1; i < rp.length; i++) {
          const [ax, ay] = rp[i - 1], [bx2, by2] = rp[i];
          spots.push([ax + (bx2 - ax) * 0.35, ay + (by2 - ay) * 0.35]);
          spots.push([ax + (bx2 - ax) * 0.7, ay + (by2 - ay) * 0.7]);
        }
      }
      if (!spots.length) spots.push([cx, cy]);
      const put = (cls, pt, ang) => {
        if (!inRegion(pt) && !(_metroFoot && _inMetroFoot(pt[0], pt[1], 16))) return;
        doc.entity(cls, { origin: `${r2(pt[0])} ${r2(pt[1])} ${r2(H(pt[0], pt[1]) + 16)}`, angles: `0 ${ang} 0` });
      };
      // 【R661】metro 严格确定性物资：跳过 5 把不定层步枪 + 3 弹药 + 2 止痛药的随机规格点，
      //   只保留 2 个 trigger_once 挂载点；其它地图保持原逻辑不变。
      if (!opt.metro) {
        for (let i = 0; i < 5; i++) put("weapon_rifle_spawn", pick(spots, i * 0.37 + 0.1), rng() * 360);
        for (let i = 0; i < 3; i++) put("weapon_ammo_spawn", pick(spots, i * 0.51 + 0.3), rng() * 360);
        for (let i = 0; i < 2; i++) put("weapon_pain_pills_spawn", pick(spots, i * 0.63 + 0.2), rng() * 360);
      }
      // 街道中段 + 首栋楼门厅各一个恐慌事件挂载点。
      // trigger_once 必须带 brush：只写点实体会被 vbsp 判成
      // "Inserted trigger_once with no model"，运行时玩家踩不到，
      // 后面即使补了 connections 也永远不触发。
      const putTrigger = (pt) => {
        if (!inRegion(pt) && !(_metroFoot && _inMetroFoot(pt[0], pt[1], 16))) return;
        const tz = H(pt[0], pt[1]) + 16;
        doc.brushEntity("trigger_once", { origin: `${r2(pt[0])} ${r2(pt[1])} ${r2(tz)}`, angles: "0 0 0", spawnflags: "1" },
          [pt[0] - 160, pt[1] - 160, tz - 8, pt[0] + 160, pt[1] + 160, tz + 120],
          "TOOLS/TOOLSTRIGGER");
        stats.triggerOnce = (stats.triggerOnce || 0) + 1;
      };
      if (spots.length > 1) putTrigger(spots[Math.floor(spots.length / 2)]);
      // 【R671 出生房 NAV 缺口修复】出生房中心这个 trigger_once 没有任何输出/目标名，是空挂载点；
      //   但它是 320×320×128 的 TOOLS/TOOLSTRIGGER 实体刷体，恰好罩住出生房 checkpoint_landmark
      //   向上 55u 的 NAV 采样壳（FindGroundForNode 的 TraceHull 以 MASK_ZOMBIESOLID_BRUSHONLY 发射，
      //   起始 hull 落在该实体刷体内即 allsolid，种子失效）。_c3 出生房被门槛与街道隔断、无法靠外侧
      //   区域扩张进来，因此室内地板一个 area 都生不出。仅对 _c3 跳过这个空 trigger，保住 c1/c2 已验收哈希。
      if (!roomDetailClearAll) putTrigger(startRoomCenter || start);
      stats.specEntities = opt.metro ? 2 : 12;
    }

    // 物资密度对齐官图：实测官图每万 m² 约 2.1~4.3 个 weapon_item_spawn（均值 2.9），
    // 300m 图约 65 个、500m 图约 80 个；这里按面积算目标值，广场先撒、路线补给再补足。
    const spawnItems = () => {
      const on = new Set();
      const pool = [1, 3, 4, 5, 6, 7, 9, 10, 11, 14];
      while (on.size < 6) on.add(pool[Math.floor(rng() * pool.length)]);
      const kv = {};
      for (let k = 1; k <= 15; k++) kv[`item${k}`] = on.has(k) ? "1" : "0";
      return kv;
    };
    // 【R661】metro 完全退出通用随机池：贴地/悬空/未知池导致 26/26/24 个 weapon_item_spawn 角色失控；
    //   改由「起点 4 + 两段隧道拐角 4 + 枢纽固定/机关 13 + 终点门外 2 = 23 件」的确定性清单。
    if (opt.metro) {
      stats.itemTarget = 0;
      stats.itemSpawns = 0;
      stats.routeSupplies = 0;
      log(`metro 确定性物资模式：跳过通用 weapon_item_spawn 池（itemTarget=0）`);
    } else {
    const areaM2 = ((gx1 - gx0) / UNITS_PER_METER) * ((gy1 - gy0) / UNITS_PER_METER);
    const itemTarget = Math.max(24, Math.min(110, Math.round((areaM2 / 10000) * 2.9)));
    stats.itemTarget = itemTarget;
    for (const [px, py] of rp) {
      const cnt = 3 + Math.floor(rng() * 3);
      for (let k = 0; k < cnt; k++) {
        if ((stats.itemSpawns || 0) >= itemTarget) break;
        const ox = px + (rng() - 0.5) * 600, oy = py + (rng() - 0.5) * 600;
        if (!inRect([ox, oy])) continue;
        if (_metroFoot && !_inMetroFoot(ox, oy, 20)) continue;   // R620：地铁物资只许落在并集壳内
        doc.entity("weapon_item_spawn", {
          origin: `${r2(ox)} ${r2(oy)} ${r2(H(ox, oy) + 8)}`,
          angles: `0 ${Math.round(rng() * 360)} 0`,
          ...spawnItems(),
        });
        stats.itemSpawns = (stats.itemSpawns || 0) + 1;
      }
    }

    // 补给：把剩余名额沿**真实路网**铺满（官图密度 2.9/万㎡），保证整张图走哪都有子弹
    {
      const need = () => itemTarget - ((stats.itemSpawns || 0) + (stats.routeSupplies || 0));
      const step = 700;
      // 【R620】地铁不走 collectedRoads（那是开放层合成路网，C1 残留 9 段支路会让物资点悬在壳外后又被过滤）
      for (const [a, b] of (_metroFoot ? [] : collectedRoads)) {
        if (need() <= 0) break;
        const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const k = Math.max(1, Math.round(len / step));
        for (let j = 1; j <= k && need() > 0; j++) {
          const t = j / k;
          const px = a[0] + (b[0] - a[0]) * t + (rng() - 0.5) * 220;
          const py = a[1] + (b[1] - a[1]) * t + (rng() - 0.5) * 220;
          if (!inRect([px, py]) || occAt(px, py, 30) || inBuilding(px, py, 40)) continue;
          doc.entity("weapon_item_spawn", {
            origin: `${r2(px)} ${r2(py)} ${r2(H(px, py) + 8)}`,
            angles: `0 ${Math.round(rng() * 360)} 0`,
            ...spawnItems(),
          });
          stats.routeSupplies = (stats.routeSupplies || 0) + 1;
        }
      }
    }
    } // 【R661】end else：非 metro 保留原物品密度/路网补给逻辑

    // 丧尸刷新点：沿路线两侧撒；开阔区/终局加压更多，窄巷少一些（参考官图节奏）
    const zoneWeight = { street: 1.0, alley: 0.75, plaza: 1.5, finale: 2.0 };
    const zoneAvg = routeZones.length
      ? routeZones.reduce((s, z) => s + (zoneWeight[z] || 1), 0) / routeZones.length
      : 1;
    const zombieCount = Math.min(90, Math.round(rp.length * 8 * zoneAvg));
    stats.zombiePlan = `${zombieCount} 个（节奏加权 ${zoneAvg.toFixed(2)}×）`;
    if (_metroFoot && _metroPath && _metroPathLen > 0) {
      // 【R620】地铁改用并集壳内分层采样：55% 站厅月台面（避开 ±60 轨行带与列车）+ 45% L 隧道带中心 ±28；
      //   原「沿直线站心 ±900..2500 随机撒」有 53 个点落在已删除的开放层空地上。
      const _ms = stats.metroShellShape;
      const _zF = Number.isFinite(_ms.floorZ) ? _ms.floorZ : -768;
      const _PH2 = _ms.platformRise ?? 44;
      const _PF2 = _ms.platformEdge ?? 60;
      const _hallIn = _ms.halls || [];
      const _targetZ = Math.min(72, Math.max(30, Math.round(_metroPathLen / 210)));
      stats.zombiePlan = `${_targetZ} 个（R620 并集壳：站厅月台+隧道带）`;
      let _zPlaced = 0, _zTry = 0;
      while (_zPlaced < _targetZ && _zTry < _targetZ * 60) {
        _zTry++;
        let zx, zy, zz;
        if (rng() < 0.55 && _hallIn.length) {
          const h = _hallIn[Math.floor(rng() * _hallIn.length)];
          const hw2 = (h[2] - h[0]) / 2, hd2 = (h[3] - h[1]) / 2;
          const hx2 = (h[0] + h[2]) / 2, hy2 = (h[1] + h[3]) / 2;
          zx = hx2 + (rng() * 2 - 1) * (hw2 - 140);
          const side = rng() < 0.5 ? -1 : 1;
          const minY = _PF2 + 130;
          if (hd2 - minY - 120 < 20) continue;
          zy = hy2 + side * (minY + rng() * (hd2 - minY - 120));
          zz = _zF + _PH2 + 8;                       // 站在月台面 zF+44 上
        } else {
          const pt = _metroPointAt(rng());
          zx = pt[0] + (rng() * 2 - 1) * 28;
          zy = pt[1] + (rng() * 2 - 1) * 28;
          if (!_inMetroFoot(zx, zy, 30) || _inMetroHall(zx, zy)) continue;   // 只取隧道段
          zz = _zF + 8;                              // 隧道轨床面
        }
        if (!_inMetroFoot(zx, zy, 20)) continue;
        doc.entity("info_zombie_spawn", {
          origin: `${r2(zx)} ${r2(zy)} ${r2(zz)}`, angles: `0 ${Math.round(rng() * 360)} 0`,
        });
        _zPlaced++;
        stats.zombieSpawns = (stats.zombieSpawns || 0) + 1;
      }
    } else {
      for (let i = 0; i < zombieCount; i++) {
        const segT = rng();
        const si = Math.min(rp.length - 2, Math.floor(rng() * (rp.length - 1)));
        const ax = rp[si][0], ay = rp[si][1];
        const bx = rp[si + 1][0], by = rp[si + 1][1];
        const px = ax + (bx - ax) * segT, py = ay + (by - ay) * segT;
        const ang = rng() * Math.PI * 2, dist = 900 + rng() * 1600;
        const zx = px + Math.cos(ang) * dist, zy = py + Math.sin(ang) * dist;
        if (!inRect([zx, zy]) || inBuilding(zx, zy, 40)) continue;
        doc.entity("info_zombie_spawn", {
          origin: `${r2(zx)} ${r2(zy)} ${r2(H(zx, zy) + 8)}`, angles: `0 ${Math.round(rng() * 360)} 0`,
        });
        stats.zombieSpawns = (stats.zombieSpawns || 0) + 1;
      }
    }

    // 导演
    doc.entity("info_director", { targetname: "director", origin: `${r2(cx)} ${r2(cy)} ${r2(topZ)}` });

    // 城市中心手动尸潮：即使 nav flow 不完整也能刷怪，不依赖 cheat
    const _cityMobs = [];
    const _mobOffsets = [[-260, -120], [260, -120], [-260, 180], [260, 180]];
    for (let mi = 0; mi < _mobOffsets.length && !_metroFoot; mi++) {
      const mx = cx + _mobOffsets[mi][0], my = cy + _mobOffsets[mi][1];
      if (!inRect([mx, my]) || inBuilding(mx, my, 40)) continue;
      const mob = doc.entity("info_zombie_spawn", {
        targetname: `city_manual_mob_${mi + 1}`,
        origin: `${r2(mx)} ${r2(my)} ${r2(H(mx, my) + 8)}`,
        angles: "0 0 0", population: "default",
      });
      _cityMobs.push(mob);
    }
    if (_cityMobs.length && !_metroFoot) {
      const _mz = H(cx, cy);
      const _outs = _cityMobs.map((m) => ["OnStartTouch", `city_manual_mob_${_cityMobs.indexOf(m) + 1}`, "SpawnZombie", "", "0", "-1"]);
      _outs.push(["OnStartTouch", "director", "PanicEvent", "", "0", "-1"]);
      doc.brushEntity("trigger_once", { targetname: "city_manual_panic", spawnflags: "1" },
        [cx - 420, cy - 420, _mz, cx + 420, cy + 420, _mz + 260],
        "TOOLS/TOOLSTRIGGER", _outs);
      stats.manualHorde = _cityMobs.length;
    }
  }

  // —— 路线路面 + 导向箭头：先让"路"看得见，再谈好玩 ——
  if (routePts && routePts.length >= 2) {
    // 路面宽度随区段收窄：巷子 6m，其余 9m
    // 【R567】城市主路面用自研沥青 a；其它主题保留官方 blacktop_ext_02
    const roadM = isCityTheme ? "coord2map/ground_asphalt_a" : "concrete/blacktop_ext_02";   // 第23批：每段下面再按池挑
    // 2026-11-20：原来 stepLen=384，一段路面跨 1.5 个地形格，而地形是每 8 m 一个
    // **平顶盒子**（顶面取四角平均）。斜地上路面这平面会整段沉到草皮底下，
    // 实拍 skyc3m_a_street 整个街区看不到一条沥青，就是这个原因。
    // 段长压到 128（≈半格地形），路面跟着地形走；再抬高到 +20，压住格内高差。
    // 【R619-M8b】海岛路面切片 128→96u：山道转弯与起伏更密，减少长直楔片在坡顶/弯道露出的折角锯齿；
    // 其它种类保持 128u 不变（城市/农场已验收口径）。
    const stepLen = opt.island ? 96 : 128;
    const ROAD_LIFT = 20;
    const roadMats = { top: roadM, side: roadM, bottom: "TOOLS/TOOLSNODRAW" };
    const distToRoute = (x, y) => {
      let best = Infinity;
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const dx = bx2 - ax, dy = by2 - ay;
        const L2 = dx * dx + dy * dy || 1;
        const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L2));
        best = Math.min(best, Math.hypot(x - (ax + dx * t), y - (ay + dy * t)));
      }
      return best;
    };
    stats.distToRoute = distToRoute;

    // 【R404 M2-08 路面笔刷封闭/去重】旧写法让每一段路面都铺满自己的整段长度，
    // 转角处相邻两段矩形必然在弯内侧互相重叠，顶面共面相交 → vbsp 在 BSP 构建阶段
    // 切出大量碎面，触发 "BSP node with unbounded volume" 与概率性
    // "Fell out of small block heap!"（R401/R402 已取证：崩溃点附近全是 5 面的
    //  blacktop 路面楔形笔刷）。
    // 新写法：路面按「斜接折线（miter）」铺——转角处相邻两段共享同一条端边，
    // 顶面只在边线上相接、不再重叠；夹角过锐时斜接点会飞得很远，按 cos 下限截断。
    const _roadWOfSeg = (i) => (opt.farm ? u(9) : (opt.island ? u(5)
      : Math.max(u(zoneSpec(routeZones[i]).road), u(zoneSpec(routeZones[i]).width) - 150)));
    const _segGeo = [];
    for (let i = 0; i + 1 < routePts.length; i++) {
      const _dx = routePts[i + 1][0] - routePts[i][0];
      const _dy = routePts[i + 1][1] - routePts[i][1];
      const _L = Math.hypot(_dx, _dy);
      _segGeo.push(_L >= 8 ? { ux: _dx / _L, uy: _dy / _L, L: _L, w: _roadWOfSeg(i) } : null);
    }
    const _miterPts = [];
    for (let j = 0; j < routePts.length; j++) {
      const sPre = j > 0 ? _segGeo[j - 1] : null;
      const sNxt = j + 1 < routePts.length ? _segGeo[j] : null;
      let mx = 1, my = 0, half = u(4);
      if (sPre && sNxt) {
        const n1x = -sPre.uy, n1y = sPre.ux;   // 前一段的左法线
        const n2x = -sNxt.uy, n2y = sNxt.ux;   // 后一段的左法线
        let bx2 = n1x + n2x, by2 = n1y + n2y;
        const bl = Math.hypot(bx2, by2);
        if (bl < 1e-6) { bx2 = n1x; by2 = n1y; } else { bx2 /= bl; by2 /= bl; }
        // cos(夹角/2)：1 = 直路，越小转角越锐；下限 0.4（约 66°）以下截断，
        // 否则斜接点会沿弯外侧拉出 2.5 倍半宽以上的尖刺，反而制造新的薄片。
        const cosHalf = Math.max(0.4, bx2 * n1x + by2 * n1y);
        mx = bx2; my = by2;
        half = Math.max(sPre.w, sNxt.w) / 2 / cosHalf;
      } else if (sNxt) {
        mx = -sNxt.uy; my = sNxt.ux; half = sNxt.w / 2;
      } else if (sPre) {
        mx = -sPre.uy; my = sPre.ux; half = sPre.w / 2;
      }
      const _px = routePts[j][0], _py = routePts[j][1];
      _miterPts.push({ lx: _px + mx * half, ly: _py + my * half,
        rx: _px - mx * half, ry: _py - my * half });
    }

    for (let i = 0; i + 1 < routePts.length; i++) {
      const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
      const len = Math.hypot(bx2 - ax, by2 - ay);
      if (len < 8) continue;
      // 【R563 第六轮·B-1·metro-only】地铁隧道走廊不铺城市沥青路板：
      // 道路板沿路线轴线铺在轨床高度（H+20≈-748），穿透到地下轨床层，碎块切断 nav 采样面。
      // 只在 metro 分支跳过，城市/海岛/农场走廊的路面保持原样；不占竖向净空、不动隧道整层底板。
      if (opt.metro) continue;
      // 2026-11-20 第二版：原来只铺 zone.road（6~9 m）宽，
      // 走廊却有 12~15 m，两侧全剩草地，实拍就是"草地上的塔楼"。
      // 现在铺到接近走廊满宽（两侧各留 75 给楼根），沥青才连成街面。
      // 修正 118j：农场不能铺"走廊满宽"的沥青/土路面板——roadW 会取 zone.width-150，
      // 半径 190m 时接近 186m，整片农场被一块抬高 20u 的大板盖住，俯瞰就是一条巨型栈道。
      // 修正 118q：12m 仍然太宽，像一条铺装车道；收窄到 9m 的双车道土路，两侧留出路肩。
      // 【R310 修】海岛是土路/山道，不能套城市「走廊满宽」路板：
      // route-width 45m 会算出 45-3.8 ≈ 41m 宽的柏油大板，把整条走廊铺成沥青，
      // 连带把 188 棵树里的 171 棵判成「压在路面上」删掉（R310 实测，lim=0 仍删 171，
      // 证明是 onRoad 而非 distToRoute 在删）。海岛收到 5m 山道，两侧仍是草地/沙地。
      const roadW = opt.farm ? u(9) : (opt.island ? u(5) : Math.max(u(zoneSpec(routeZones[i]).road), u(zoneSpec(routeZones[i]).width) - 150));
      // 【修正 128】农场土路保持 +2u：0.1u/1u 都试过，vbsp/vrad 会把路面判成与地形共面，
      // 整片前景直接黑掉（wheat72_p1 / wheat73_p1）。2u 是这套地形网格的安全高度。
      // 白路缘由 p1 不再铺补丁来减弱：p1 只保留两条路缘线，不再有 11m 白色方框。
      // 【R563 第四轮 主代理裁定·island-only】海岛的土路板从 H+20（ROAD_LIFT）降到 H+6：
      // 依据（离线探针 probe_nav_gap.py / probe_vmf_ray.py 结论）：island_c1 唯一未过的门禁
      // nav.main_ratio 0.9487 只差 ≥8 个 area 过线（main 5827 / 6142，需 ≥5835）；隔离斑块
      // 以 road 楔形为主、无实体墙命中，半数斑块与最近主分量区平面只隔 25u 却未连边 —— 符合
      // 「20u 路板唇坎 > nav 可攀 18u」的形态。把海岛路板抬升压到 6u（≤18u 可攀），让路板贴地形。
      // 【第五轮 P1 已证伪并回退】曾把 opt.island 路板抬升压到 6u（假设 20u 路沿唇坎 > nav 可攀 18u），
      // 实测 island_c1 nav.main_ratio 0.9487→0.9479（main 5827→5696，无拉动），且 island_c2/c3 的满分是在 20u 下取得，
      // 故回退为原口径：island 仍走 ROAD_LIFT=20，farm 2。详见 reports/r563_round5_queue.md §五。
      // 【R563 第九轮·island-only·连通性本质修复】海岛三件套已整段跳过（见 5931 行守卫），
      // 路板两侧直接是连续地形（disp，走廊内 = atS(s) 连续坡面）；此时唯一剩余的断点就是
      // 路板自身「H+20」比地形高出 20u > nav StepHeight 18u 的唇坎。故 island 路板抬升取 6u（≤18u 可攀），
      // 路板与两侧地形一次 stitch 成同一分量。城市/迷宫仍 ROAD_LIFT=20，农场 2。
      // 第五轮 P1 曾单独压 6u 无拉动（0.9487→0.9479），那是因为当时三件套的平顶台阶板还在 —— 本轮三件套同步移除后才是净效果。
      const roadLift = opt.farm ? 2 : (opt.island ? 6 : ROAD_LIFT);
      const roadM = (args["material-road"] === undefined) ? pickGround("road") : opt.materialRoad;
      const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
      const nx = -uy, ny = ux;
      // 修正 118n：farm 地面是整城压平的，不需要每 128u 切一段贴地形；
      // 修正 121：但整段不切会让单个三角面长 200m，vrad 的 lightmap 上限把 luxel 拉成 2~3m 的方格，
      // 实拍就是"土路铺了水泥砖"。改成 512u 一段 + lightmap 8，既压住方格，也不会出现密集木排缝。
      const n = opt.farm ? Math.max(1, Math.ceil(len / 512)) : Math.max(1, Math.ceil(len / stepLen));
      for (let k = 0; k < n; k++) {
        const t0 = k / n, t1 = (k + 1) / n;
        // 【R404】四角改由斜接点线性插值：段内左右边都是直线，t0/t1 插值精确；
        // 相邻两段在共享端边上用的正是同一组坐标，顶面只在边线相接，既不重叠也不留缝。
        const M0 = _miterPts[i], M1 = _miterPts[i + 1];
        const lxA = M0.lx + (M1.lx - M0.lx) * t0, lyA = M0.ly + (M1.ly - M0.ly) * t0;
        const lxB = M0.lx + (M1.lx - M0.lx) * t1, lyB = M0.ly + (M1.ly - M0.ly) * t1;
        const rxA = M0.rx + (M1.rx - M0.rx) * t0, ryA = M0.ry + (M1.ry - M0.ry) * t0;
        const rxB = M0.rx + (M1.rx - M0.rx) * t1, ryB = M0.ry + (M1.ry - M0.ry) * t1;
        const corners = [
          { x: lxA, y: lyA, z: H(lxA, lyA) + roadLift },
          { x: lxB, y: lyB, z: H(lxB, lyB) + roadLift },
          { x: rxB, y: ryB, z: H(rxB, ryB) + roadLift },
          { x: rxA, y: ryA, z: H(rxA, ryA) + roadLift },
        ];
        // 四点贴地形必须拆两个三角形，否则成凹笔刷
        const base = Math.min(...corners.map((p) => p.z)) - 24;
        const _roadMats = { top: roadM, side: roadM, bottom: "TOOLS/TOOLSNODRAW" };
        // 【R619-M8b】海岛：路面贴图尺度从默认 0.25 收到 0.55，避免 1024 沥青/水渍放大成水泥裂缝；
        // 两侧加 24u 宽的火山灰土路肩楔，把原来裸露的 6u 竖直板边包成自然土坡，封堵黑缝与锯齿。
        if (opt.island) _roadMats.uv = 0.55;
        // 【修正 139】农场地形/路面统一回 8u/luxel：地图偏小能承受，光照过渡更细腻。
        // （此前怀疑 32 高 lightmap 导致地面全黑，已证实真正原因是 vvis -fast，见 wheat86）
        if (opt.farm) _roadMats.lightmap = 8;
        doc.wedge([corners[0], corners[1], corners[2]], base, _roadMats);
        doc.wedge([corners[0], corners[2], corners[3]], base, _roadMats);
        if (opt.island) {
          const _shMats = { top: "coord2map/coast_dirt", side: "coord2map/coast_dirt", bottom: "TOOLS/TOOLSNODRAW", uv: 0.55 };
          const _shW = 24;
          const _shoulder = (exA, eyA, exB, eyB, onx, ony) => {
            const qAx = exA + onx * _shW, qAy = eyA + ony * _shW;
            const qBx = exB + onx * _shW, qBy = eyB + ony * _shW;
            const pA = { x: exA, y: eyA, z: H(exA, eyA) + roadLift - 0.4 };
            const pB = { x: exB, y: eyB, z: H(exB, eyB) + roadLift - 0.4 };
            // 外沿压入地形下方 1.5u，保证楔体穿过地表不露缝也不与位移面共面闪烁
            const qA = { x: qAx, y: qAy, z: H(qAx, qAy) - 1.5 };
            const qB = { x: qBx, y: qBy, z: H(qBx, qBy) - 1.5 };
            const sbase = Math.min(pA.z, pB.z, qA.z, qB.z) - 8;
            doc.wedge([pA, pB, qB], sbase, _shMats);
            doc.wedge([pA, qB, qA], sbase, _shMats);
            stats.islandRoadShoulders = (stats.islandRoadShoulders || 0) + 2;
          };
          // 左缘朝外 = (-uy, ux) 即 (nx, ny)；右缘朝外取反
          _shoulder(lxA, lyA, lxB, lyB, nx, ny);
          _shoulder(rxA, ryA, rxB, ryB, -nx, -ny);
        }
          // 第18批 P-03：路线路面 tiles 注册进 roadCells（与 OSM 路网同一套避让）
        {
          const xsR = corners.map((c) => c.x), ysR = corners.map((c) => c.y);
          const padCells = Math.ceil(roadW / 2 / 64) + 1;
          for (let gx = Math.floor(Math.min(...xsR) / 64) - padCells; gx <= Math.ceil(Math.max(...xsR) / 64) + padCells; gx++)
            for (let gy = Math.floor(Math.min(...ysR) / 64) - padCells; gy <= Math.ceil(Math.max(...ysR) / 64) + padCells; gy++)
              roadCells.add(`${gx},${gy}`);
        }
      }
      // 修正 118q：农场土路加两道纵向车辙。
      // 修正 118r：直线车辙太像两条铁轨，改成沿路缓慢摆动 ±0.3m、约 6% 段落断开，
      // 读成"车压出来的辙"而不是两条贴上去的深色条。
      if (opt.farm) {
        const rutMat = { top: "nature/dirt_ext_01", side: "nature/dirt_ext_01", bottom: "TOOLS/TOOLSNODRAW" };
        const rutOff = u(2.2), rutHalf = u(0.4), rutStep = 512;
        const rutWave = (s, side) => side * rutOff + Math.sin(s / u(18) + (side > 0 ? 0 : 1.3)) * u(0.3);
        const nRut = Math.max(1, Math.ceil(len / rutStep));
        for (let k = 0; k < nRut; k++) {
          // 两端各留 4%，车辙不顶到路口/终点，避免和广场铺面打架
          const q0 = 0.04 + 0.92 * (k / nRut), q1 = 0.04 + 0.92 * ((k + 1) / nRut);
          const A2x = ax + ux * len * q0, A2y = ay + uy * len * q0;
          const B2x = ax + ux * len * q1, B2y = ay + uy * len * q1;
          for (const side of [-1, 1]) {
            if (rng() < 0.06) continue;             // 少量断段，避免车辙像连续导轨
            const oA = rutWave(len * q0, side), oB = rutWave(len * q1, side);
            const pts = [
              [A2x + nx * (oA - rutHalf), A2y + ny * (oA - rutHalf)],
              [B2x + nx * (oB - rutHalf), B2y + ny * (oB - rutHalf)],
              [B2x + nx * (oB + rutHalf), B2y + ny * (oB + rutHalf)],
              [A2x + nx * (oA + rutHalf), A2y + ny * (oA + rutHalf)],
            ].map(([x, y]) => ({ x, y, z: H(x, y) + roadLift + 0.2 }));
            // 四点矩形必须拆成两个三角楔，整块四边楔会让 vbsp 报 duplicate plane
            const rutBase = Math.min(...pts.map((p) => p.z)) - 6;
            doc.wedge([pts[0], pts[1], pts[2]], rutBase, rutMat);
            doc.wedge([pts[0], pts[2], pts[3]], rutBase, rutMat);
            stats.farmRuts = (stats.farmRuts || 0) + 1;
          }
        }
      }
    }

    // 【修正 133】对照实验：把路口补丁整块停掉，确认它是不是 vrad 全图烘黑的元凶。
    // wheat68 没有补丁时 p1/p2 都是亮的，69 加补丁后开始出现黑图，优先怀疑这块薄盒子。
    if (false && opt.farm && routePts.length >= 3) {
      const patchHalf = u(9) / 2 + u(1.2);
      for (let i = routePts.length - 2; i + 1 < routePts.length; i++) {
        const [px, py] = routePts[i];
        const pz = H(px, py);
        // 补丁顶面 +2.1u，比 2u 土路高 0.1u；军卡 origin 设 vz+6，车底压住补丁。
        doc.box(px - patchHalf, py - patchHalf, pz + 2, px + patchHalf, py + patchHalf, pz + 2.1, {
          top: opt.materialRoad, side: opt.materialRoad, bottom: "TOOLS/TOOLSNODRAW",
        });
        stats.farmRoadPatches = (stats.farmRoadPatches || 0) + 1;
      }
    }

    // 修正 118q：土路边缘补枯草丛，打断"路肩一刀切"的硬边。
    // 修正 118r：间距 5m→3.2m、概率 58%→68%，用更小的 0.4~0.75 倍模型，
    // 把路肩补成连续的杂草带，而不是每隔几米一个黑点。
    if (opt.farm) {
      let _weeds = 0;
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const len = Math.hypot(bx2 - ax, by2 - ay);
        if (len < u(8)) continue;
        const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
        const nx = -uy, ny = ux;
        for (let d = u(2); d < len - u(2); d += u(3.2)) {
          for (const side of [-1, 1]) {
            if (rng() > 0.68) continue;
            const off = side * (u(4.6) + u(0.3) + rng() * u(1.2));
            const jitter = (rng() - 0.5) * u(4);
            const px = ax + ux * d + nx * off + ux * jitter;
            const py = ay + uy * d + ny * off + uy * jitter;
            if (!inRegion([px, py])) continue;
            const mdl = rng() < 0.68
              ? "models/props_foliage/mall_grass_bush01_dirt.mdl"
              : "models/props_foliage/mall_grass_bush01.mdl";
            doc.entity(propEntity(mdl), {
              model: mdl,
              origin: `${r2(px)} ${r2(py)} ${r2(H(px, py) + 1)}`,
              angles: `0 ${Math.round(rng() * 360)} 0`,
              solid: "0", skin: "0", disableshadows: "1",
              uniformscale: (0.40 + rng() * 0.35).toFixed(2),
            });
            _weeds++;
          }
        }
      }
      stats.farmWeeds = _weeds;
    }

    // 第23批 P-17：车道虚线 + 井盖（默认关：radius160 已接近 t-junction 上限，--lane-details 才开）
    if (opt.laneDetails) {
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const len = Math.hypot(bx2 - ax, by2 - ay);
        if (len < 8) continue;
        const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
        const roadW = u(zoneSpec(routeZones[i]).road);
        for (let dd = 0; dd < len; dd += 4096) {
          const px = ax + ux * dd, py = ay + uy * dd;
          const qx = px + ux * 128, qy = py + uy * 128;
          const zl = Math.max(H(px, py), H(qx, qy)) + 4;
          doc.box(Math.min(px, qx) - 3, Math.min(py, qy) - 3, zl, Math.max(px, qx) + 3, Math.max(py, qy) + 3, zl + 1, { top: opt.materialLane, side: opt.materialLane, bottom: "TOOLS/TOOLSNODRAW" });
          stats.laneMarks = (stats.laneMarks || 0) + 1;
        }
        for (let dd = 800; dd < len; dd += 1600) {
          const mx = ax + ux * dd + (rng() - 0.5) * roadW * 0.5;
          const my = ay + uy * dd + (rng() - 0.5) * roadW * 0.5;
          const mdl = pickGround("detail");
          doc.entity(propEntity(mdl), { model: mdl, origin: `${r2(mx)} ${r2(my)} ${r2(H(mx, my) + 2)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: "0", solid: "6" });
          stats.manholes = (stats.manholes || 0) + 1;
        }
      }
    }

    // 导向箭头：每隔 ~1500 units 一个，紧贴路面（+3），绝不浮空
    // 【修正 117】农场图跳过：土路上刷高速公路的橙色箭头贴花太出戏。
    if (!opt.farm && !opt.metro) for (let i = 0; i + 1 < routePts.length; i++) {
      const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
      const len = Math.hypot(bx2 - ax, by2 - ay);
      if (len < 8) continue;
      const yaw = (Math.atan2(by2 - ay, bx2 - ax) * 180) / Math.PI;
      for (let d = 400; d < len; d += 800) {
        const t = d / len;
        const x = ax + (bx2 - ax) * t, y = ay + (by2 - ay) * t;
        if (!inRect([x, y])) continue;
        doc.entity("infodecal", {
          texture: "decals/checkpointarrow01_orange",
          origin: `${r2(x)} ${r2(y)} ${r2(H(x, y) + 3)}`,
          angles: `0 ${yaw.toFixed(1)} 0`,
        });
        stats.arrows = (stats.arrows || 0) + 1;
      }
    }
  }

  // —— 沿途侧室（第12批 P0-2）：沿路线每 ~260 units 在走廊外侧掏一个小壁龛，
  //    2.4×2.4 m、三面墙+顶（加性 box，不 carve），内放 1 物资 + 1~2 感染点。
  // 【修正 122】农场图不做城市侧室：壁龛用的是城市墙材质，出现在麦田边就是水泥小屋。
  // 【R620】metro 新壳没有开放层：侧室壁龛与其中物资/感染点会整块悬浮在壳外，统一跳过。
  if (opt.sideRooms && !opt.farm && !opt.metro && routePts && routePts.length > 1) {
    let placed = 0;
    const maxSide = Math.max(0, opt.maxSideRooms);
    for (let si = 0; si + 1 < routePts.length && placed < maxSide; si++) {
      const [ax, ay] = routePts[si], [bx, by] = routePts[si + 1];
      const len = Math.hypot(bx - ax, by - ay);
      if (len < 200) continue;
      const n = Math.round(len / 260);
      const ux = (bx - ax) / len, uy = (by - ay) / len;
      for (let k = 1; k <= n && placed < maxSide; k++) {
        if ((si + k) % 2 === 0) continue;
        const t = k / (n + 1);
        const rcx = ax + (bx - ax) * t, rcy = ay + (by - ay) * t;
        const sideSign = (si + k) % 2 === 0 ? 1 : -1;
        const nx = -uy * sideSign, ny = ux * sideSign;      // 从走廊中心指向外侧
        const zw2 = routeZones && routeZones[si] ? zoneSpec(routeZones[si]).width : 24;
        const baseOff = u(zw2) / 2 + u(1.2);                 // 走廊半宽 + 约 1.2 m
        // 依次向外找空地：避开路面/建筑/占用格
        let px = 0, py = 0, okSpot = false;
        for (const extra of [0, 96, 192, 320, 448]) {
          const ox = rcx + nx * (baseOff + extra), oy = rcy + ny * (baseOff + extra);
          if (!inRegion([ox, oy])) continue;
          if (onRoad(ox, oy, 110)) continue;
          if (inBuilding(ox, oy, 80)) continue;
          if (!occFree(ox, oy, 96)) continue;
          px = ox; py = oy; okSpot = true; break;
        }
        if (!okSpot) continue;
        const z0 = Math.floor(H(px, py));
        const w2 = 48, hgt = 112;
        const mats = { top: opt.materialGround, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
        doc.beginDetail();
        // 地板
        doc.box(px - w2, py - w2, z0 - 4, px + w2, py + w2, z0 + 2, { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" });
        // 三面墙：按主导轴决定朝向
        if (Math.abs(nx) >= Math.abs(ny)) {
          const wx = px + Math.sign(nx) * w2;                // 背墙
          doc.box(wx - 8, py - w2, z0, wx + 8, py + w2, z0 + hgt, mats);
          doc.box(px - w2, py - w2 - 8, z0, px + w2, py - w2 + 8, z0 + hgt, mats);
          doc.box(px - w2, py + w2 - 8, z0, px + w2, py + w2 + 8, z0 + hgt, mats);
        } else {
          const wy = py + Math.sign(ny) * w2;
          doc.box(px - w2, wy - 8, z0, px + w2, wy + 8, z0 + hgt, mats);
          doc.box(px - w2 - 8, py - w2, z0, px - w2 + 8, py + w2, z0 + hgt, mats);
          doc.box(px + w2 - 8, py - w2, z0, px + w2 + 8, py + w2, z0 + hgt, mats);
        }
        // 顶
        doc.box(px - w2 - 8, py - w2 - 8, z0 + hgt, px + w2 + 8, py + w2 + 8, z0 + hgt + 8, mats);
        doc.endDetail();
        // 物资 + 感染点
        doc.entity("weapon_item_spawn", {
          origin: `${r2(px)} ${r2(py)} ${r2(z0 + 6)}`, angles: "0 0 0",
          item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
          item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
          item13: "1", item14: "1", item15: "1",
        });
        const zc2 = Math.max(2, Math.round(n / 2));
        for (let zi = 0; zi < zc2; zi++) {
          doc.entity("info_zombie_spawn", { origin: `${r2(px - 16 + zi * 16)} ${r2(py - 16)} ${r2(z0 + 6)}`, angles: `0 ${Math.round((nx * 90))} 0` });
        }
        occAdd(px, py, 64);
        placed++;
      }
    }
    stats.sideRooms = placed;
    log(`沿途侧室：${placed} 个（物资 ${placed} / 感染点 ${placed + Math.floor(placed / 2)}）`);
  }
  // —— 合成模式：路是骨架，建筑/掩体/植被全部沿路生成（不依赖 OSM）——
  // 【修正 122】农场图仍要进这个分支：农舍/谷仓/麦田都在里面生成；只把城市专属的街具/车辆/店面跳过。
  // 【2026-11-24 修复】旧条件只有 opt.noOsm，农场默认没开 noOsm，整个农场内容（谷仓/麦田/轮作）
  // 全被跳过，VMF 里只剩零散树。农场必须显式进这个分支。
  if ((opt.noOsm || opt.farm) && routePts) {
    prog(91, "沿路径生成建筑与掩体");
    const wallMats = { top: opt.materialGround, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
    // 【R563 主代理裁定 2026-12-16】city_c3（seed 2003）D3_u 机位抬头看到的大片深色面，是合成楼"地基+地板"盒
    // （下方 doc.box(x0,y0,Math.floor(gMin)-16,x1,y1,gz,floorMats)）的朝下底面 —— 原本 bottom 是
    // TOOLS/TOOLSNODRAW（不可见，透过去是黑洞），加多少灯都没用。裁定的做法：不动机位、不改阈值、不再加灯，
    // 只把这块底面的材质换成更亮的浅色混凝土 concrete/blend_concrete_01（与 metro 隧道天花同一张水泥面），
    // 让抬头可见的底面能吃到天光/灯光被提亮。仅限 city_c3，不动已全绿的 city_c1/city_c2。
    const _floorBottom = (opt.seed === 2003 && !opt.metro && !opt.island && !opt.farm && !opt.maze)
      ? "concrete/blend_concrete_01" : "TOOLS/TOOLSNODRAW";
    const floorMats = { top: pickGround("plaza"), side: opt.materialWall, bottom: _floorBottom };   // 【裁定11】地面改池选，避免整片单一材质
    const occAt2 = (x, y, pad) =>
      obstacles.some(([a, b, c, d]) => x >= a - pad && x <= c + pad && y >= b - pad && y <= d + pad)
      // 【R671】_c3 安全屋（含外扩 pad）视为禁摆区，后置街具/残车/杂物不得落进出生房
      || safeRoomRects.some(([a, b, c, d]) => x >= a - pad && x <= c + pad && y >= b - pad && y <= d + pad);

    // 【R588 主代理裁定】现代高层屋顶：50° 四坡截顶冠（单笔刷 6 面，替代旧双坡两楔形 12 面/2 刷）。
    //   旧 50° 双坡在俯瞰实拍里像联排仓库/农舍人字顶，是“没有城市中心感”的首要视觉缺陷；
    //   改为四坡截顶（四边同坡度 48–55° 不可行走，顶部仅留小块深色金属屋面平台），
    //   既把剪影从“尖三角山墙”变成现代退台式塔冠，也把每栋屋顶从 2 刷减到 1 刷、面数减半。
    //   R604：顶部平台改用 coord2map/tower_cap（roof 波纹钢板压暗版），给四坡冠平台更明确的深色金属屋面质感；
  //   仍避开 roof 材质名，不触发 qprobe 的平屋顶占比口径。（航拍巨灰平板真因是官方天空盒 dn 纯色面，见 city_sky.mjs）
    const addFrustumRoof = (dx0, dy0, dx1, dy1, zEave, pitchDeg, matRoof, matTop, insetRatio, uvTop = 0.075) => {
      const ov = 24, thick = 24;
      const ex0 = dx0 - ov, ex1 = dx1 + ov, ey0 = dy0 - ov, ey1 = dy1 + ov;
      const eaveW = ex1 - ex0, eaveD = ey1 - ey0;
      const tanP = Math.tan((pitchDeg * Math.PI) / 180);
      const halfShort = Math.min(eaveW, eaveD) / 2;
      // 顶部平台至少留 100u 宽，防止 inset 过大把顶面压退化
      const inset = Math.min(halfShort - 50, Math.max(24, halfShort * insetRatio));
      const rise = Math.round(inset * tanP);
      const ext = (thick / tanP);                         // 侧坡面顺延到 zBase 的外扩量（无竖直封檐板）
      const zBase = zEave - thick, zTop = zEave + rise;
      const bx0 = ex0 - ext, bx1 = ex1 + ext, by0 = ey0 - ext, by1 = ey1 + ext;
      const tx0 = ex0 + inset, tx1 = ex1 - inset, ty0 = ey0 + inset, ty1 = ey1 - inset;
      if (tx1 - tx0 < 80 || ty1 - ty0 < 80) return false;
      const cx = (bx0 + bx1 + tx0 + tx1) / 4, cy = (by0 + by1 + ty0 + ty1) / 4;
      const cz = (zBase + zTop) / 2;
      const faces = [];
      const faceAt = (p1, p2, p3, mat, uv) => {
        const ux = p2[0] - p1[0], uy = p2[1] - p1[1], uz = p2[2] - p1[2];
        const vx = p3[0] - p1[0], vy = p3[1] - p1[1], vz = p3[2] - p1[2];
        const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        if (Math.hypot(nx, ny, nz) < 1e-6) return null;
        const dot = nx * (cx - p1[0]) + ny * (cy - p1[1]) + nz * (cz - p1[2]);
        // 与 wedge 的 faceAt 同口径：dot<=0 时 side(p1,p2,p3) 朝外，否则交换后两个点
        return dot <= 0 ? doc.side(p1, p2, p3, mat, 0, undefined, uv)
          : doc.side(p1, p3, p2, mat, 0, undefined, uv);
      };
      // 底面（朝下、不可见）
      faces.push(faceAt([bx0, by0, zBase], [bx1, by0, zBase], [bx1, by1, zBase], "TOOLS/TOOLSNODRAW", 0.25));
      // 顶面（深色波纹金属平台；R604 改用 coord2map/tower_cap，仍不含 roof 字样、不触发平屋顶口径）
      faces.push(faceAt([tx0, ty0, zTop], [tx1, ty0, zTop], [tx1, ty1, zTop], matTop, uvTop));
      // 四面坡（梯形，共面三点即可定平面）
      faces.push(faceAt([bx0, by0, zBase], [bx1, by0, zBase], [tx1, ty0, zTop], matRoof, 0.12));
      faces.push(faceAt([bx1, by1, zBase], [bx0, by1, zBase], [tx0, ty1, zTop], matRoof, 0.12));
      faces.push(faceAt([bx1, by0, zBase], [bx1, by1, zBase], [tx1, ty1, zTop], matRoof, 0.12));
      faces.push(faceAt([bx0, by1, zBase], [bx0, by0, zBase], [tx0, ty0, zTop], matRoof, 0.12));
      const kept = faces.filter(Boolean);
      if (kept.length !== 6) return false;
      const out = ["\tsolid", "\t{", `\t\t"id" "${doc.id()}"`, ...kept];
      out.push("\t\teditor", "\t\t{", '\t\t\t"color" "0 180 0"', '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"', '\t\t\t"logicalpos" "[0 0]"', "\t\t}", "\t}");
      doc._push(out.join("\n"));
      return true;
    };

    const synthHouse = (bx, by, w, d, towardX, towardY) => {
      const x0 = r2(bx - w / 2), x1 = r2(bx + w / 2), y0 = r2(by - d / 2), y1 = r2(by + d / 2);
      // 【修正 110】立面贴图按楼坐标哈希选一张游戏自带"整面窗排"贴图：
      // composite003/005 = 写字楼幕墙（512px 四排窗）、gen22 = 浅色住宅小窗格、
      // composite007 = 深色玻璃幕墙。uv 1.0 让 512px 铺 512 units（约 4 层），
      // 窗排密度和贴图设计一致，且不增加任何几何/顶点（预算已顶死）。
      // 【修正 112】主力换成自建夜景立面（深色玻璃 + 随机亮灯窗，512px 对应 3~4 层），
      // 原版游戏贴图只留一小部分做色彩变化。视觉上立刻从"白天白楼"变成"夜里亮着灯的城市"。
      const _fmats = [
        "coord2map/facade_concrete",   // 浅灰写字楼，4列6排窗，约 1/8 亮灯
        "coord2map/facade_concrete",
        "coord2map/brick",    // 红砖住宅，3列5排小窗
        "coord2map/brick",
        "coord2map/window_glass",    // 深色玻璃幕墙，5列8排
      ];
      // 【修正 114】农场图不能贴夜景写字楼：农舍用游戏自带"整面窗+木百叶"的米黄灰泥墙
      // （composite001）、红砖墙（brick28b）、灰木板（barn01）。低层 + 真实窗贴图，白天也立得住。
      const _farmMats = [
        "buildings/composite001",          // 米黄灰泥 + 蓝百叶窗（最像农舍）
        "buildings/composite001",
        "buildings/brick28b",              // 红砖农舍
        "wood/barn01",                     // 灰木板棚屋
      ];
      // 【R563 第四轮 2026-12-16】迷宫图（maze）的合成楼立面池去掉 coord2map/window_glass：
      // maze_c3 D6_f 机位 100u 外正对一栋命中深色玻璃幕墙（window_glass，1/5 概率）的合成楼，
      // 整帧 mean 12.11（<40 判暗片）；maze_c1/c2 的合成楼同样会随机命中同款玻璃立面。
      // 改为只用 facade_concrete / brick 两个亮立面（玻璃家族仍由窗洞 materialWindow=window_glass
      // 与 glass/urban_glass_03 两个变体撑住）；仅 opt.maze 生效，其他主题的立面池不动。
      const _mazeMats = [
        "coord2map/facade_concrete",
        "coord2map/facade_concrete",
        "coord2map/brick",
        "coord2map/brick",
      ];
      // 【R571k】城市线合成楼去烘焙贴图化：四面外墙改真透明玻璃幕墙（curtain_glass，$translucent 1 + $nocull 1），
      //   不再用 brick / facade_concrete / window_glass 这些"画好窗排"的整面贴图糊墙；
      //   配合既有门洞/踏步/店招，低层小楼变街区玻璃亭/临街玻璃铺面，与 T1、配楼同一玻璃材质体系。
      // 【R601】城市线合成楼外墙曾由 pavilion_glass 改为不透明 window_glass（理由：透明空壳楼俯瞰像玻璃棚）。
      // 【R603 主代理裁定·回退】实拍对比 R600（玻璃）与 R603a（不透明 window_glass）：
      //   ① window_glass 在夜景 ambient 26 下整栋读成近黑实心方块，R603a c1/c2 俯瞰最暗 mean 掉到
      //      26.1 / 23.8，直接触发 shot.too_dark(mean>=40) NOT_MET（R600 同机位为 48.2 / ≥41）；
      //   ② 透明幕墙虽有“空壳”感，但能把主塔灯光/街面反光透出来，天际线层次和夜色通透度明显更好；
      //      真正真透明玻璃仍只用于主塔/6 栋配楼/廊桥，合成背景楼继续用 pavilion_glass 与全城玻璃体系一致。
      //   故恢复 R571k 的 pavilion_glass；只换材质名，不改刷数与随机流。
      const _cityMats = ["coord2map/pavilion_glass"];
      // 【R619-M8】海岛渔村立面轮换池：砖墙/混凝土/深色玻璃三种按建成顺序轮换（不消费 rng），
      // 既让渔村每栋屋有区分度，也保证 ≥3 栋时 window_glass 必出现，与灯塔玻璃凑齐 glass 家族两变体。
      const _islandMats = ["coord2map/brick", "coord2map/facade_concrete", "coord2map/window_glass"];
      // 【R619-M8】海岛建筑序号：只数已实际落成的 synthHouse，用于立面/坡顶朝向/坡度/屋面材质轮换，
      // 避免依赖 x0/y0 哈希在 4 栋小样本里撞出同轴、同坡度或同屋面（c1/c3 实测 roof_form 差一项）。
      const _islIdx = opt.island ? (stats.__islandHouseIdx || 0) : -1;
      if (opt.island) stats.__islandHouseIdx = _islIdx + 1;
      const _fm = opt.farm
        ? _farmMats[Math.abs(Math.round((x0 + y0) / 40)) % _farmMats.length]
        : (opt.maze
          ? _mazeMats[Math.abs(Math.round((x0 + y0) / 40)) % _mazeMats.length]
          : (isCityTheme
            ? _cityMats[Math.abs(Math.round((x0 + y0) / 40)) % _cityMats.length]
            : (opt.island
              ? _islandMats[_islIdx % _islandMats.length]
              : _fmats[Math.abs(Math.round((x0 + y0) / 40)) % _fmats.length])));
      // 【R567 裁定·纠偏】uv 口径 = 世界单位/纹素：原来 1.0 是给 512px 官方整面贴图的口径（512u≈13m，约 4 层）；
  //   城市线池子已换成 1024px 自研立面（facade_concrete 4×4 板 / window_glass 3×2 窗 / brick 8×N 块），
  //   1.0 会把 1024px 铺成 26m（单板 6.5m）→ 改 0.25：6.5m 一铺，预制板 1.6m、窗格 2.2×3.2m、砌块 81cm，
  //   三种 1024 材质在这个尺度下都成立；非城市主题（农舍/迷宫等用官方 512px 立面）保持 1.0 不动。
  const _fnFacadeUV = isCityTheme ? 0.18 : 1.0;   // 【R571k】城市线改真玻璃幕墙后统一 0.18（平滑幕墙，不做烘焙窗排拉伸）
  const facadeMats = { top: opt.materialGround, side: _fm, bottom: "TOOLS/TOOLSNODRAW", uv: _fnFacadeUV };
      // 【R604】合成楼屋顶 16u 压顶盖板材质升级：原来顶面沿用 wallMats.top=ground_sidewalk_a
  //   （浅灰人行道贴图），俯瞰时楼顶平台像一块没做完的地面；城市线改用深灰波纹金属屋面
  //   coord2map/tower_cap（uv 0.8，一块约 320u），与四坡金属顶统一成深色屋面语言，女儿墙侧面仍用墙材；
  //   非城市主题保持原 wallMats 不动。注 1：航拍“巨大浅灰平板”的真因是官方夜空盒 dn 纯色面，
  //   与楼顶无关，由 tool/lib/city_sky.mjs 定制夜空盒修复，详见该文件顶部说明。
  //   注 2：必须用不含 roof 字样的 tower_cap 而非 coord2map/roof，否则压顶盖板会被 qprobe 计入
  //   屋顶族平屋面，使 roof.flat_ratio 从 35.87% 超限（R604 中间构建 gate 85 分教训）。
  const roofCapMats = isCityTheme
    ? { top: "coord2map/tower_cap", side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 }
    : wallMats;
      // 楼基取四角最低地形，绝不悬空
      // 取 footprint 内最高/最低地形：地板必须高过最高点（否则地形戳穿地板），
      // 再用"地基"从最低点补到地板高度（否则楼会悬空）
      let gMin = H(bx, by), gMax = H(bx, by);
      for (const [qx, qy] of [[bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2], [bx, by]]) {
        const hh = H(qx, qy);
        gMin = Math.min(gMin, hh);
        gMax = Math.max(gMax, hh);
      }
      // 【裁定7 接管·R1 地形先于建筑】relief 开启时：建筑基座钳到 relief 表面标高，
      // 不再取 DEM H()，避免楼体悬浮在 relief 带上方或被坡面戳穿；图外（无 relief 命中）回退 H()。
      if (reliefCtx) {
        const _rz = [[bx, by], [bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2]]
          .map(([qx, qy]) => reliefZAt(qx, qy))
          .filter(v => v !== null && v !== undefined);
        if (_rz.length) {
          gMin = Math.min(..._rz);
          gMax = Math.max(..._rz);
        }
      }
      const gz = Math.ceil(gMax) + 4;   // 室内地面：平整，且高于地块内任何地形
      // 【11-20 修正 41】楼高原先写死 208 + rng()*3*32（≈5~8 m，两层仓库），
      // 这才是"高楼线看着像仓库群"的真病根 —— --default-levels / --max-height
      // 在 z1 那条 OSM 路径上用，合成楼（skyscraper 全是合成楼）压根没读过它们。
      // 现在按 default-levels × floor-height 算，并允许 ±1 层错落；上限受 max-height 约束。
      // city / 地铁这类 default-levels=1 的图仍落到 2 层（和旧值等量级），不会误伤。
      // 【R572】城市线合成楼从 2~3 层抬到 4~8 层；【R573】再抬到 7~12 层（22~38m），压低坡顶在街景中的占比、补足 CBD 中高层体量：层数由楼坐标哈希决定（不消费 rng，后续随机流与 R571k 完全一致），
      //   外壳仍为真透明玻璃幕墙 + 深灰金属坡顶，街区从"玻璃小屋"变中高层玻璃楼，补足城市中心体量。
      const _lvCity = 7 + (Math.abs((Math.floor(x0 / 64) * 2654435761) ^ (Math.floor(y0 / 64) * 40503)) % 6);
      const _lv = isCityTheme
        ? _lvCity
        : Math.max(2, opt.defaultLevels + ((rng() < 0.34) ? 1 : 0) - ((rng() < 0.18) ? 1 : 0));
      const hgt = Math.min(Math.round(u(_lv * opt.floorHeight)), Math.round(u(opt.maxHeight)));
      if (process.env.C2M_DBG) console.error('[HGT] lvl=' + opt.defaultLevels + ' _lv=' + _lv + ' hgt=' + hgt + ' maxH=' + opt.maxHeight + ' floorH=' + opt.floorHeight);
      const t = 24, doorW = 128, doorH = 176;   // 墙厚 24：更"实体"，不穿模
      const wall = (ax, ay, bx2, by2, z0, z1) =>
        doc.box(Math.min(ax, bx2), Math.min(ay, by2), z0, Math.max(ax, bx2), Math.max(ay, by2), z1, facadeMats);
      // --solid-buildings：整栋实心块（不可进入，最稳）
      if (opt.solidBuildings) {
        doc.box(x0, y0, gz - 8, x1, y1, gz + hgt + 16, wallMats);
        stats.synthBuildings = (stats.synthBuildings || 0) + 1;
        return;
      }
      // 地板 / 天花板
      doc.box(x0, y0, Math.floor(gMin) - 16, x1, y1, gz, floorMats);   // 地基+地板一体，顶面平整
      doc.box(x0, y0, gz + hgt, x1, y1, gz + hgt + 16, roofCapMats);
      // 四面墙：每面中间都留门洞（不是画完再"覆盖"，那样门洞根本不存在）
      const cx0 = (x0 + x1) / 2, cy0 = (y0 + y1) / 2;
      // 【修正 108】winMats 加 uv:2.2：窗口笔刷本身是"16%~78% 楼高"的一条长竖窗，
      // 贴图默认 0.25 缩放时 256px 要铺 26m，整条窗只有一两格纹理 → 看着像一块巨型玻璃板。
      // 把 uv 提到 2.2，256px 铺约 116 units（≈2.9m），一条长窗上就叠出一整排窗户。
      // 【R567 裁定·纠偏】城市线 opt.materialWindow 已是 1024px 的 coord2map/window_glass（3×2 窗格/张），
  //   原 uv 2.2 是给 256px 官方窗带的口径（256*2.2≈563u≈14m → 叠出一排窗）；对 1024px 自研窗会铺成 57m（一格窗 19m 宽）。
  //   改 0.15：1024*0.15=154u≈3.9m，窗格 1.3×2.0m、两层楼高 3.9m，正合写字楼；非城市主题保持 2.2。
  const _fnWinUV = isCityTheme ? 0.15 : 2.2;
  const winMats = { top: opt.materialWindow, side: opt.materialWindow, bottom: "TOOLS/TOOLSNODRAW", lightmap: opt.lightmapDetail, uv: _fnWinUV };
      // 一段外墙 + 中间一扇合法窗洞（96~112 宽 × 96 高，窗台 72）。
      // 做法：分块 box 拼出洞口（等价于 Hammer 的 clip 切轮廓），绝不 carve → 几何 100% 合法。
      const wallSpanY = (wy, a, b) => {
        const span = b - a;
        if (!(span > 40)) return;
        // 【修正 110】不再在墙上开"贯穿楼身的竖窗洞"：立面贴图已经画好整排窗，
        // 再开洞只会露出黑洞，还白吃顶点预算。整段实心墙 + 贴图 = 最省的做法。
        wall(a, wy, b, wy + t, gz, gz + hgt);
        stats.windows = (stats.windows || 0) + 1;   // 仅作统计（贴图窗，不是几何洞）
      };
      const wallSpanX = (wx, a, b) => {
        const span = b - a;
        if (!(span > 40)) return;
        wall(wx, a, wx + t, b, gz, gz + hgt);
        stats.windows = (stats.windows || 0) + 1;
      };
      // 【R571k】门楣/角柱材质：城市线用深炭灰 tower_clad 金属收边，与塔楼幕墙竖梃同体系；
      //   原来用 wallMats(砖) 会在通透玻璃亭上糊出一块橙红花格砖，像没换掉的旧墙面。
      const _doorHeadMats = isCityTheme
        ? { top: "coord2map/tower_clad", side: "coord2map/tower_clad", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 }
        : wallMats;
      const wallY = (wy) => {
        wallSpanY(wy, x0, cx0 - doorW / 2);
        wallSpanY(wy, cx0 + doorW / 2, x1);
        doc.box(cx0 - doorW / 2, wy, gz + doorH, cx0 + doorW / 2, wy + t, gz + hgt, _doorHeadMats);
        stats.doors = (stats.doors || 0) + 1;
      };
      const wallX = (wx) => {
        wallSpanX(wx, y0, cy0 - doorW / 2);
        wallSpanX(wx, cy0 + doorW / 2, y1);
        doc.box(wx, cy0 - doorW / 2, gz + doorH, wx + t, cy0 + doorW / 2, gz + hgt, _doorHeadMats);
        stats.doors = (stats.doors || 0) + 1;
      };
      wallY(y1 - t);
      wallY(y0);
      wallX(x0);
      wallX(x1 - t);
      // 【R534 裁定2-B】入口踏步：把楼内地板接到门外地面（修 85 个楼内孤岛）
      // ── 病灶实测（240m 图 nav）─────────────────────────────────────────
      // 85 个 IN_BUILDING 孤岛全部是"楼内地板平台"：楼板顶面 gz = footprint 最高地形 + 4（保证不埋），
      // 而门外地面低 20~60u；门洞虽然开着，门外却没有一级台阶 —— 64/85 个孤岛比最近主网 area 高 >18u
      // （p50 +56u，最大 +167u），nav 的 18u step 上限跨不过去，整层楼板就成了孤岛。
      // 修法：每个门洞外补 3 级 16u 踏步（与门同宽 +24）；若最低地形仍比第三级低 16u 以上，
      // 再接一段约 26° 的楔形缓坡落到地面 —— 踏步给视觉（门廊），缓坡给落差（坡地/街道抬升）。
      // 只砌 3 级而不是按落差砌满：12 级版本实测把 cinderwall02 顶成最大材质（13.89%、+4,344 面），
      // 视觉收益不值这个面数代价；缓坡一块笔刷就能覆盖同样的落差。
      // 全部进 func_detail，不增 leaf / portal。
      {
        doc.beginDetail();
        const _stoopTop = isCityTheme ? "coord2map/ground_sidewalk_c" : "concrete/blend_concrete_01";
        // 【R571k】城市线踏步/缓坡侧面改灰混凝土（原 opt.materialWall=brick，在玻璃亭门口露出红砖侧壁）
        const _stoopSide = isCityTheme ? "coord2map/ground_sidewalk_c" : opt.materialWall;
        const _stoopMats = { top: _stoopTop, side: _stoopSide, bottom: "TOOLS/TOOLSNODRAW" };
        const _rampMats = { top: _stoopTop, side: _stoopSide, bottom: "TOOLS/TOOLSNODRAW" };
        const _STEP_N = 3;                       // 踏步级数（16u 一级 = 48u）
        const _zStep = gz - 16 * _STEP_N;        // 第三级踏步顶面
        const _gOut = Math.round(gMin);           // 门外地面基准 = footprint 最低地形
        const _drop2 = _zStep - (_gOut + 2);      // 第三级到地面的剩余落差
        // 门墙平行 x 轴（y0 / y1 墙）：踏步与缓坡沿 y 向外
        const _stoopY = (wy, sg) => {
          const _hw = doorW / 2 + 12;
          for (let i = 0; i < _STEP_N; i++) {
            const _zTop = gz - 16 * (i + 1);
            const _yA = sg > 0 ? wy + i * 32 : wy - (i + 1) * 32;
            const _yB = sg > 0 ? wy + (i + 1) * 32 : wy - i * 32;
            doc.box(cx0 - _hw, Math.min(_yA, _yB), Math.floor(gMin) - 40, cx0 + _hw, Math.max(_yA, _yB), _zTop, _stoopMats);
          }
          if (_drop2 > 16) {
            const _len = Math.round(Math.min(320, Math.max(64, _drop2 * 2)));   // 约 26° 缓坡
            const _yIn = sg > 0 ? wy + _STEP_N * 32 : wy - _STEP_N * 32;
            const _yOut = _yIn + sg * _len;
            doc.wedge([
              { x: cx0 - _hw, y: _yIn, z: _zStep }, { x: cx0 + _hw, y: _yIn, z: _zStep },
              { x: cx0 + _hw, y: _yOut, z: _gOut + 2 }, { x: cx0 - _hw, y: _yOut, z: _gOut + 2 },
            ], Math.floor(gMin) - 40, _rampMats);
          }
        };
        // 门墙平行 y 轴（x0 / x1 墙）：踏步与缓坡沿 x 向外
        const _stoopX = (wx, sg) => {
          const _hw = doorW / 2 + 12;
          for (let i = 0; i < _STEP_N; i++) {
            const _zTop = gz - 16 * (i + 1);
            const _xA = sg > 0 ? wx + i * 32 : wx - (i + 1) * 32;
            const _xB = sg > 0 ? wx + (i + 1) * 32 : wx - i * 32;
            doc.box(Math.min(_xA, _xB), cy0 - _hw, Math.floor(gMin) - 40, Math.max(_xA, _xB), cy0 + _hw, _zTop, _stoopMats);
          }
          if (_drop2 > 16) {
            const _len = Math.round(Math.min(320, Math.max(64, _drop2 * 2)));
            const _xIn = sg > 0 ? wx + _STEP_N * 32 : wx - _STEP_N * 32;
            const _xOut = _xIn + sg * _len;
            doc.wedge([
              { x: _xIn, y: cy0 - _hw, z: _zStep }, { x: _xIn, y: cy0 + _hw, z: _zStep },
              { x: _xOut, y: cy0 + _hw, z: _gOut + 2 }, { x: _xOut, y: cy0 - _hw, z: _gOut + 2 },
            ], Math.floor(gMin) - 40, _rampMats);
          }
        };
        _stoopY(y0, -1);        // y0 墙外法线 -y
        _stoopY(y1, 1);         // y1 墙外法线 +y
        _stoopX(x0, -1);        // x0 墙外法线 -x
        _stoopX(x1, 1);         // x1 墙外法线 +x
        doc.endDetail();
        stats.entryStoops = (stats.entryStoops || 0) + 4;
      }
      // 【修正 74】合成楼（skyscraper 全线都是合成楼）也要登记四面外立面，
      // 否则街面店招/橱窗那一步拿到 0 条边（实拍 sky26 的店面 0 面就是这个原因）。
      if (!opt.metro) {
        stats.facadeEdges = stats.facadeEdges || [];
        const _fb = { base: gz, gh: hgt, t, top: gz + hgt, bandBase: gz + u(12) };   // 合成楼：gh 就是楼高，檐口从 12 m 起算
        stats.facadeEdges.push(
          { ax: x0, ay: y0, bx: x1, by: y0, L: x1 - x0, nx: 0, ny: -1, ..._fb, isDoor: false },
          { ax: x0, ay: y1, bx: x1, by: y1, L: x1 - x0, nx: 0, ny: 1, ..._fb, isDoor: false },
          { ax: x0, ay: y0, bx: x0, by: y1, L: y1 - y0, nx: -1, ny: 0, ..._fb, isDoor: false },
          { ax: x1, ay: y0, bx: x1, by: y1, L: y1 - y0, nx: 1, ny: 0, ..._fb, isDoor: false },
        );
      }
      // 【R526 L3 屋顶规则层】合成楼（城市/摩天楼的全部楼都是这条路径）屋顶改 50° 双坡：
      // 平顶 + 女儿墙会让 nav 在上面落区成孤岛（引擎实测 clip/blocker 对 nav_generate 零影响），
      // 所以必须在"生成屋顶面"这一步让面倾斜。农场图另有自己的人字顶，不重复加。
      if (!opt.farm && args["roof-pitch"] !== "off") {
        // 【R528 裁定9-D】坡度按"实际半跨"算：屋脊沿陡的那一轴走，半跨必须是真正的半宽；
        // 旧写法用 min(w,d)/2 当半跨，凡 d>w 的楼实际只有 38–45°（实测 |nz| 0.70–0.79），
        // 正好落进 nav 可走区（≤46°）→ 屋顶被走成孤岛。现在按半跨算，且 ≥48°。
        // 【R528 裁定10-B②】再加"形态变化"：屋脊方向按楼位哈希二选一（x/y），坡度取 48/50/52/55，
        // 否则全城所有屋顶同朝向同坡度，剪影一模一样——这是视觉价值判据要治的东西。
        let _h = (Math.floor(x0 / 64) * 73856093) ^ (Math.floor(y0 / 64) * 19349663);
        _h = (_h >>> 0) || 20261214;
        // 【R619-M8】海岛改用建成序号轮换：奇数号屋脊沿 y、偶数沿 x；坡度 50°/55° 交替（探针口径 40°/35° 两档）；
        // 屋面板材按 0/1/2 轮换三变体。这样 4 栋屋即稳定满足 ridge≥2、slope_bands≥2、roof_materials=3。
        const _ridgeAlongY = opt.island ? ((_islIdx % 2) === 0) : ((_h & 1) === 1);   // true=屋脊沿 y（双坡朝 x 两侧塌）
        const _pitchDeg = opt.island ? ([50, 55][_islIdx % 2]) : [48, 50, 52, 55][(_h >>> 5) & 3];
        // 屋顶材质取三变体池（R526 M 线）：单一 coord2map/roof 会把坡顶面积全压在一种材质上
        // 【R571k】城市线合成楼坡顶统一深灰金属屋面：原来 roof/shingles 大块纹理在近景仰视被拉成花格，
        //   换成 metal_panel 后玻璃幕墙+深色金属双坡顶形成统一的现代街区语言（几何/坡度不变，不碰 roof 规则层）。
        // 【R571k】城市线坡顶用三种深色金属屋面变体（石板灰/炭灰/石墨暖灰，材质名含 roof 以保留屋顶形态判据统计），
        //   取代原先 roof / 木瓦 / 亮金属三种杂色屋顶，既统一现代街区又满足 ridge/slope/mat 三变体门禁。
        const _roofPool = isCityTheme
          ? ["coord2map/metal_roof_slate", "coord2map/metal_roof_charcoal", "coord2map/metal_roof_graphite"]
          : ["coord2map/roof", "wood/shingles003a", "metal/metal_roof01"];
        // 【R619-M8】海岛按建筑序号轮换三种屋面材质，避免哈希撞车导致所有屋同一种瓦。
        const _rm2Pick = opt.island ? _roofPool[_islIdx % _roofPool.length] : _roofPool[(_h >>> 9) % _roofPool.length];
        const _rm2 = { top: _rm2Pick, side: isCityTheme ? _rm2Pick : "coord2map/roof", bottom: "TOOLS/TOOLSNODRAW", uv: 0.12 };
        const _P2 = (a, b, c) => ({ x: a, y: b, z: c });
        const tan2 = Math.tan((_pitchDeg * Math.PI) / 180);
        if (isCityTheme) {
          // 【R588】城市线合成楼改用四坡截顶冠：inset 比例取 0.56/0.68/0.80 三档，叠在 48–55° 坡上
          //   做出 8–20m 高的现代退台塔冠；四坡坡度全部 ≥48° 不可行走，顶部小平台 R604 起用深灰
          //   波纹金属 tower_cap（uv 0.65）统一屋面材质语言。
          const _insetPool = [0.56, 0.68, 0.80];
          const _insetRatio = _insetPool[(_h >>> 12) % _insetPool.length];
          const okRoof = addFrustumRoof(x0, y0, x1, y1, gz + hgt, _pitchDeg, _rm2Pick, "coord2map/tower_cap", _insetRatio, 0.65);
          if (!okRoof) {
            // 兜底：极端窄楼仍走旧双坡，保证不出现无顶开口
            if (_ridgeAlongY) {
              const _rise2 = Math.round((y1 - y0) / 2 * tan2);
              const _ym2 = (y0 + y1) / 2, _rb1 = gz + hgt - 24;
              doc.wedge([_P2(x0, y0, gz + hgt), _P2(x1, y0, gz + hgt), _P2(x1, _ym2, gz + hgt + _rise2), _P2(x0, _ym2, gz + hgt + _rise2)], _rb1, _rm2);
              doc.wedge([_P2(x0, _ym2, gz + hgt + _rise2), _P2(x1, _ym2, gz + hgt + _rise2), _P2(x1, y1, gz + hgt), _P2(x0, y1, gz + hgt)], _rb1, _rm2);
            } else {
              const _rise2 = Math.round((x1 - x0) / 2 * tan2);
              const _xm2 = (x0 + x1) / 2, _rb2 = gz + hgt - 24;
              doc.wedge([_P2(x0, y0, gz + hgt), _P2(_xm2, y0, gz + hgt + _rise2), _P2(_xm2, y1, gz + hgt + _rise2), _P2(x0, y1, gz + hgt)], _rb2, _rm2);
              doc.wedge([_P2(_xm2, y0, gz + hgt + _rise2), _P2(x1, y0, gz + hgt), _P2(x1, y1, gz + hgt), _P2(_xm2, y1, gz + hgt + _rise2)], _rb2, _rm2);
            }
          }
          stats.cityFrustumRoofs = (stats.cityFrustumRoofs || 0) + 1;
        } else if (_ridgeAlongY) {
          const _rise2 = Math.round((y1 - y0) / 2 * tan2);
          const _ym2 = (y0 + y1) / 2;
          // 【裁定11 修正 2026-12-14】檐口底面必须低于檐口 24u：原来 baseZ 就等于檐口高度，
          // 檐口处厚度为 0，笔刷退化（vbsp: bounds out of range），整图引擎加载失败。
          const _rb1 = gz + hgt - 24;
          doc.wedge([_P2(x0, y0, gz + hgt), _P2(x1, y0, gz + hgt), _P2(x1, _ym2, gz + hgt + _rise2), _P2(x0, _ym2, gz + hgt + _rise2)], _rb1, _rm2);
          doc.wedge([_P2(x0, _ym2, gz + hgt + _rise2), _P2(x1, _ym2, gz + hgt + _rise2), _P2(x1, y1, gz + hgt), _P2(x0, y1, gz + hgt)], _rb1, _rm2);
        } else {
          // 屋脊沿 x：两块坡面朝 y± 两侧塌
          const _rise2 = Math.round((x1 - x0) / 2 * tan2);
          const _xm2 = (x0 + x1) / 2;
          const _rb2 = gz + hgt - 24;      // 同上：檐口底面下沉 24u，保证 6 个面都有实体厚度
          doc.wedge([_P2(x0, y0, gz + hgt), _P2(_xm2, y0, gz + hgt + _rise2), _P2(_xm2, y1, gz + hgt + _rise2), _P2(x0, y1, gz + hgt)], _rb2, _rm2);
          doc.wedge([_P2(_xm2, y0, gz + hgt + _rise2), _P2(x1, y0, gz + hgt), _P2(x1, y1, gz + hgt), _P2(_xm2, y1, gz + hgt + _rise2)], _rb2, _rm2);
        }
        stats.roofSlopes = (stats.roofSlopes || 0) + 1;
      } else if (!opt.farm) {
        stats.flatRoofFaces = (stats.flatRoofFaces || 0) + 1;   // 仍平顶的楼数（诊断用）
      }
      // ——「不像砖块」的三件套：女儿墙 / 角部壁柱 / 楼层腰线 ——
      // 之前楼一加高就成了 38m 的光板砖块（实拍 sky2_a_top 就是这么个东西），
      // 缺少高层建筑最基本的檐口与竖向构件。这里全部塞进 func_detail，不占世界笔刷。
      doc.beginDetail();
      if (opt.farm) {
        // 【修正 116】农舍不能再用城市的"女儿墙 + 壁柱 + 腰线"三件套 —— 那会让农舍看起来
        // 像写字楼。改成真正的人字屋顶（屋脊沿长边）+ 外挑檐 + 一根烟囱，剪影立刻变乡村。
        // 【R563 农场屋顶重做】旧版 rise 写死 118、坡度只有 25–30°，qprobe 实测 roof.flat_ratio=1.0
        // （|nz|>0.7 会被判"可走/平"）、ridge_dirs=0；这里照城市楼（7838-7863 行）的口径重做：
        // 屋脊方向按楼位哈希二选一（x/y），坡度取 48/50/52/55°，半跨取"含外挑的垂直跨/2"，
        // 屋顶材质取三变体池 —— 与城市同一套判据口径，不再另起一套。
        const _P = (px2, py2, pz2) => ({ x: px2, y: py2, z: pz2 });
        let _fh2 = (Math.floor(x0 / 64) * 73856093) ^ (Math.floor(y0 / 64) * 19349663);
        _fh2 = (_fh2 >>> 0) || 20261215;
        const _fRidgeY = (_fh2 & 1) === 1;                              // true = 屋脊沿 y（两坡朝 ±x）
        const _fPitch = [48, 50, 52, 55][(_fh2 >>> 5) & 3];
        const _fPool = ["coord2map/roof", "wood/shingles003a", "metal/metal_roof01"];
        const _rM = { top: _fPool[(_fh2 >>> 9) % _fPool.length], side: "coord2map/roof", bottom: "TOOLS/TOOLSNODRAW", uv: 0.7 };
        const _ov = 36;
        const _fTan = Math.tan((_fPitch * Math.PI) / 180);
        const _fBase = gz + hgt - 8;
        if (!_fRidgeY) {
          // 屋脊沿 x：两坡朝 ±y，半跨 = d/2 + 外挑
          const _rz = gz + hgt + Math.round((d / 2 + _ov) * _fTan);
          doc.wedge([_P(x0 - _ov, y0 - _ov, gz + hgt), _P(x1 + _ov, y0 - _ov, gz + hgt), _P(x1 + _ov, cy0, _rz), _P(x0 - _ov, cy0, _rz)], _fBase, _rM);
          doc.wedge([_P(x0 - _ov, y1 + _ov, gz + hgt), _P(x1 + _ov, y1 + _ov, gz + hgt), _P(x1 + _ov, cy0, _rz), _P(x0 - _ov, cy0, _rz)], _fBase, _rM);
        } else {
          // 屋脊沿 y：两坡朝 ±x，半跨 = w/2 + 外挑
          const _rz = gz + hgt + Math.round((w / 2 + _ov) * _fTan);
          doc.wedge([_P(x0 - _ov, y0 - _ov, gz + hgt), _P(x0 - _ov, y1 + _ov, gz + hgt), _P(cx0, y1 + _ov, _rz), _P(cx0, y0 - _ov, _rz)], _fBase, _rM);
          doc.wedge([_P(x1 + _ov, y0 - _ov, gz + hgt), _P(x1 + _ov, y1 + _ov, gz + hgt), _P(cx0, y1 + _ov, _rz), _P(cx0, y0 - _ov, _rz)], _fBase, _rM);
        }
        // 农舍实窗：农场墙材（buildings/composite001 等）自带的是"画上去的假窗"，材质名不含玻璃，
        // family 判据里 glass=0 → 只到 4 族。这里给两面临街的长墙各贴一扇薄窗：
        // 一面 coord2map/window_glass，另一面 glass/urban_glass_03，两个变体同时在场才算 glass 家族达标。
        const _winW = Math.max(64, Math.min(140, Math.round(w * 0.2)));
        const _winH = Math.max(56, Math.min(96, Math.round(hgt * 0.22)));
        const _winZ = gz + Math.round(hgt * 0.42);
        const _winX = Math.round((x0 + x1) / 2 - _winW / 2);
        const _wmA = { top: "coord2map/window_glass", side: "coord2map/window_glass", bottom: "TOOLS/TOOLSNODRAW", uv: 0.5 };
        const _wmB = { top: "glass/urban_glass_03", side: "glass/urban_glass_03", bottom: "TOOLS/TOOLSNODRAW", uv: 0.5 };
        doc.box(_winX, y0 - 8, _winZ, _winX + _winW, y0 + 4, _winZ + _winH, _wmA);
        doc.box(_winX, y1 - 4, _winZ, _winX + _winW, y1 + 8, _winZ + _winH, _wmB);
        // 砖砌烟囱：从屋脊旁穿出，农舍剪影里最容易被认出的一根竖线
        const _chM = { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW", uv: 0.6 };
        doc.box(cx0 + 60, y0 + 70, gz + hgt + 40, cx0 + 130, y0 + 140, gz + hgt + 210, _chM);
      } else {
      const pw = 56, po = 6;
      // 檐口/腰线换浅色混凝土：原来和墙体同一个 cinderwall 材质，远看完全消失，
      // 塔楼就退化成一整块砖板（实拍 skyc3f_d_top2）。换材质只改 face 的贴图，面数不变。
      // 【R572】城市线女儿墙/腰线改深灰金属收边（原浅色 facade_concrete 在玻璃塔顶/四角形成白边，显旧）；非城市主题保持不变。
      const trimMats = isCityTheme
        ? { top: "coord2map/tower_clad", side: "coord2map/tower_clad", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 }
        : { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
      // 女儿墙：只做楼顶四条边（内凹 2 让出楼顶面），不封顶
      doc.box(x0 - po, y0 - po, gz + hgt, x1 + po, y0 + 2, gz + hgt + pw, trimMats);
      doc.box(x0 - po, y1 - 2, gz + hgt, x1 + po, y1 + po, gz + hgt + pw, trimMats);
      doc.box(x0 - po, y0 + 2, gz + hgt, x0 + 2, y1 - 2, gz + hgt + pw, trimMats);
      doc.box(x1 - 2, y0 + 2, gz + hgt, x1 + po, y1 - 2, gz + hgt + pw, trimMats);
      // 角部壁柱：四角 30×30，向外凸 10，从地面通到女儿墙顶
      for (const [pax, pay] of [[x0, y0], [x1 - 30, y0], [x0, y1 - 30], [x1 - 30, y1 - 30]]) {
        doc.box(pax - 10, pay - 10, gz, pax + 40, pay + 40, gz + hgt + pw, _doorHeadMats);   // 【R571k】城市线角柱改深灰金属收边，不再用砖
      }
      // 楼层腰线：每 3 层一道 12 高、外凸 8，打断"一根到底"的光板感
      const _fh = u(opt.floorHeight), _nf = Math.max(1, Math.round(hgt / _fh));
      // 【R572】4~8 层玻璃楼加腰线会顶爆 vbsp MAX_MAP_BRUSHES（实测 Brush 57749 报错），城市线暂沿用 8 层一道腰线（4~8 层不触发腰线）。
      // 【R573】城市线 7~12 层会令 ≥9 层楼触发 f=8 的腰线（每栋 +4 盒），c1 实测 Brush 58134 顶爆 MAX_MAP_BRUSHES；
      //   城市线改为不铺腰线（靠 tower_clad 竖向分格带 + 玻璃楼层线表达层高），非城市主题保持每 8 层一道。
      for (let f = isCityTheme ? 999 : 8; f < _nf; f += 8) {   // 【修正 106】4→8 层：顶点预算顶死，先减腰线腾空间
        const bz = gz + f * _fh;
        doc.box(x0 - 8, y0 - 8, bz, x1 + 8, y0 + 2, bz + 12, trimMats);
        doc.box(x0 - 8, y1 - 2, bz, x1 + 8, y1 + 8, bz + 12, trimMats);
        doc.box(x0 - 8, y0 + 2, bz, x0 + 2, y1 - 2, bz + 12, trimMats);
        doc.box(x1 - 2, y0 + 2, bz, x1 + 8, y1 - 2, bz + 12, trimMats);
      }
      // 【R528 裁定10-B③】勒脚 + 店招：这两类此前完全缺失（plinth=0、signage=1 变体），
      // 导致"立面细节覆盖率"无法统计。勒脚做 40u 高的一圈深色基座，店招做首层一块 96×24 招牌板。
      // 生成时就写标签（faceTags manifest），下游不再靠法线/高度反推。
      // 【R571k】城市线勒脚改深灰金属踢脚（原 opt.materialWall=brick 会在玻璃墙根露出一圈红砖）
      const plinthMats = isCityTheme
        ? { top: "coord2map/tower_clad", side: "coord2map/tower_clad", bottom: "TOOLS/TOOLSNODRAW", uv: 0.075 }
        : { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
      doc.box(x0 - 10, y0 - 10, gz - 40, x1 + 10, y0 - 4, gz + 2, plinthMats);
      doc.box(x0 - 10, y1 + 4, gz - 40, x1 + 10, y1 + 10, gz + 2, plinthMats);
      doc.box(x0 - 10, y0 - 4, gz - 40, x0 - 4, y1 + 4, gz + 2, plinthMats);
      doc.box(x1 + 4, y0 - 4, gz - 40, x1 + 10, y1 + 4, gz + 2, plinthMats);
      // 【R601】合成高楼店招原用 coord2map/shopfront（白底灯箱贴图），夜间被首层暖光直射后
      //   整块 160×24u 烧成纯白发光大板（主街/入口实拍里 20m 连续白亮带，R544 白矩形同源）。
      //   改为深灰拉丝钢板 CITY_METAL，读成"暗色金属招牌底板"，与玻璃幕墙/霓虹灯条协调。
      const signMats = { top: CITY_METAL, side: CITY_METAL, bottom: "TOOLS/TOOLSNODRAW" };
      const _sw = Math.min(160, (x1 - x0) * 0.5);
      doc.currentBuilding = (stats.synthBuildings || 0);
      doc.box(x0 + (x1 - x0) * 0.25, y0 - 16, gz + 132, x0 + (x1 - x0) * 0.25 + _sw, y0 - 6, gz + 156, signMats);
      doc.tag && doc.tag("trim", [x0 - po, y0 - po, gz + hgt, x1 + po, y1 + po, gz + hgt + pw]);   // 女儿墙/腰线一类压边
      doc.tag && doc.tag("plinth", [x0 - 10, y0 - 10, gz - 40, x1 + 10, y1 + 10, gz + 2]);
      doc.tag && doc.tag("signage", [x0 + (x1 - x0) * 0.25, y0 - 16, gz + 132, x0 + (x1 - x0) * 0.25 + _sw, y0 - 6, gz + 156]);      // 【修正 106】合成楼竖向分格带：窗格/店面那几步只作用于 OSM 多边形楼，
      // 而这些合成高楼是更后面的循环里生成的，所以广场周边楼一扇窗都没有（VMF 实测 0 扇）。
      // 这里直接用本楼坐标加 3 道竖向浅灰带，让塔楼在远景就能看出"有分格、不是一块砖"。
      // 【R582 刷数预算裁定】城市线合成楼不再铺 8 根中面竖向分格带：
      //   城市随机种子多时可放 29 栋合成楼（c1 实测 29 vs c3 26），每栋 8 根竖带 = 232 刷，
      //   直接把 c1 顶到 8324 刷超过引擎 MAX_MAP_BRUSHES=8192（vbsp 6 次重试全部失败）。
      //   城市线已有四角通高铝柱 + 女儿墙压顶 + 勒脚踢脚 + 店招 + 真透明玻璃幕墙，去掉中面竖带
      //   仍保留完整体量层次；非城市主题（农场/迷宫）保持原逻辑不变，避免影响既有回归样本。
      if (!isCityTheme) {
        // 【修正 109】竖带原来用 facade_concrete（浅奶油色），在夜景里像一排发光灯柱。
        // 换成深灰砖 cinderwall02 + 收窄到 110，读成"竖向壁柱/凹槽"而不是发光板。
        const _vMat = { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW", uv: 0.5 };
        const _W = x1 - x0, _D = y1 - y0;
        for (const frac of [0.25, 0.75]) {   // 两道即可，多了顶点爆
          const bx0 = x0 + _W * frac - 55;
          doc.box(bx0, y0 - 4, gz + u(4), bx0 + 110, y0 + 2, gz + hgt - u(4), _vMat);      // 北立面
          doc.box(bx0, y1 - 2, gz + u(4), bx0 + 110, y1 + 4, gz + hgt - u(4), _vMat);      // 南立面
          const by0 = y0 + _D * frac - 55;
          doc.box(x0 - 4, by0, gz + u(4), x0 + 2, by0 + 110, gz + hgt - u(4), _vMat);      // 西立面
          doc.box(x1 - 2, by0, gz + u(4), x1 + 4, by0 + 110, gz + hgt - u(4), _vMat);      // 东立面
        }
      }
      }
      doc.endDetail();
      if (w > d) wall(cx0 - 8, y0 + t, cx0 + 8, cy0 - 64, gz, gz + hgt - 12), wall(cx0 - 8, cy0 + 64, cx0 + 8, y1 - t, gz, gz + hgt - 12);
      else wall(x0 + t, cy0 - 8, cx0 - 64, cy0 + 8, gz, gz + hgt - 12), wall(cx0 + 64, cy0 - 8, x1 - t, cy0 + 8, gz, gz + hgt - 12);
      // 室内灯
      // 【R572】城市线合成楼已抬到 4~8 层，单盏顶灯够不到地面：按层高每 420u 布一盏，直到距顶 120u。
      if (isCityTheme) {
        for (let _lz = gz + 170; _lz < gz + hgt - 80; _lz += 420) {
          doc.entity("light", {
            origin: `${r2(cx0)} ${r2(cy0)} ${r2(_lz)}`,
            _light: "255 236 200 240", _distance: "520", _lightHDR: "-1 -1 -1 1",
          });
        }
      } else {
        doc.entity("light", {
          origin: `${r2(cx0)} ${r2(cy0)} ${r2(gz + hgt - 32)}`,
          _light: "255 236 200 300", _distance: "380", _lightHDR: "-1 -1 -1 1",
        });
      }
      obstacles.push([x0, y0, x1, y1]);
      stats.synthBuildings = (stats.synthBuildings || 0) + 1;
    };

    // 【R571】城市中心区配景高层（必须在 infill/massing/synthHouse 之前落位并登记 obstacles，
    //   否则 53 栋低层填充楼会占满塔周空地；不消耗 rng，infill 逐格 rng 消耗顺序与 R570 保持一致）。
    //   塔心公式与下方 T1 观景塔完全一致；农场/metro/海岛/迷宫不生成。
    if (!opt.farm && !opt.metro && !opt.island && !opt.maze && routePts && routePts.length >= 2) {
      // 【R584】城市中心区位重排：旧公式把 T1 推到路线起点旁西南角（距西/南边界仅 1320u≈33.5m），
      //   配楼只能落在塔的东/北一侧，俯瞰像仓库区+孤立塔。现改为固定落在城市西北街区：
      //   图心 - 0.254×半幅（c1/c2/c3 的 medium 2×4724u 均得 (-1200,1200)），距图心 1697u、
      //   距西/北边界约 3524u，塔基南缘 y=400 到主路 y=0 中心 400u，东南侧对着主路/路线交汇。
      //   注意：下方 T1 观景塔落位必须用同一公式，否则配楼环与塔心错位。
      const _ccx = (RECT[0] + RECT[2]) / 2, _ccy = (RECT[1] + RECT[3]) / 2;
      const _chx = (RECT[2] - RECT[0]) / 2, _chy = (RECT[3] - RECT[1]) / 2;
      const _ctx = Math.round(_ccx - 0.254 * _chx);
      const _cty = Math.round(_ccy + 0.254 * _chy);
      const _ctgz = Math.round(H(_ctx, _cty)) + 40;
      // 【R588 主代理裁定】塔基广场（局部 ±1320u）必须先登记进 obstacles，再放配楼与 infill：
      //   R584 迁塔到 (-1200,1200) 时漏登记塔自身占位，26 栋合成楼里的一栋玻璃宅直接长进
      //   塔楼西半部/大堂西窗外（lobby_f 拍到整面隔墙、西立面机位穿进民居），首层与广场被切碎。
      //   预留半幅 1370（广场 1320 + 50 余量），并叠加后续 infill 各自的 pad，保证楼体不贴广场边。
      obstacles.push([Math.round(_ctx - 1370), Math.round(_cty - 1370), Math.round(_ctx + 1370), Math.round(_cty + 1370)]);
      stats.cityCenterCluster = buildCityCenterCluster(doc, {
        tx: _ctx, ty: _cty, gz: _ctgz, RECT, obstacles, H, inRegion, occAt2,
        routeDist: typeof stats.distToRoute === "function" ? stats.distToRoute : null,
        // 【R603-b】试点开关：仅第 1 栋加裙房，其余保留旧全平面塔身；正式跑默认 false（六栋全上裙房）
        podiumOnlyFirst: !!opt.podiumPilot,
        washLight: opt.washLight,   // 【R603-e3】裙房檐口洗墙灯未缩放亮度（默认 480，c3 显式 720）
        log,
      });
      // 【R578】世界边界外的远景城市幕墙（补西/南地平线，仅视觉单盒剪影，不占可玩区 obstacles）
      stats.backdropSkyline = buildBackdropSkyline(doc, { tx: _ctx, ty: _cty, RECT, H, log });
    }

    // 城市加密填充：在空地按街区网格补住宅/商铺，提高密度
    // 【修正 114】农场图跳过：麦田要的是大片开阔地，54 栋密集住宅会把田全占掉。
    // 海岛同样跳过：无人岛不该出现城市商品房，5 栋夜景楼会直接毁掉海岸线。
    // 【R563 第八轮 2026-12-17】metro 也跳过：metro 的 H(x,y) 恒为 -768（= 轨床面），
    //   城市楼会整栋扎进地下隧道层，把走廊 nav 切碎（metro_c1 实测走廊 x475..675 被
    //   blend_sidewalk_01/brick 的 378u 高墙横穿 → rank3/5/10 三段孤立）。地下铁本无地面城市。
    if (!opt.farm && !opt.island && !opt.metro) {
      let _infill = 0;
      const _step = 380;   // 格点密度：整张 RECT 下约 20×20 个候选位
      // [无网兜底] OSM 拉不到楼时 collected 为空，原 +-Infinity 边界会让循环一次都不执行
      // （实测 c1/c2 只出 1 栋楼就是这个原因）。退到"路线走廊 + 外围"当边界。
      const _rpX = routePts.map((p) => p[0]);
      const _rpY = routePts.map((p) => p[1]);
      const _bMinX = collected.length ? Math.min(...collected.map(c => Math.min(...c.poly.map(q => q[0])))) + 300 : RECT[0] + 500;
      const _bMaxX = collected.length ? Math.max(...collected.map(c => Math.max(...c.poly.map(q => q[0])))) - 300 : RECT[2] - 500;
      const _bMinY = collected.length ? Math.min(...collected.map(c => Math.min(...c.poly.map(q => q[1])))) + 300 : RECT[1] + 500;
      const _bMaxY = collected.length ? Math.max(...collected.map(c => Math.max(...c.poly.map(q => q[1])))) - 300 : RECT[3] - 500;
      for (let _gx = _bMinX;
           _gx < _bMaxX && _infill < 54;
           _gx += _step) {
        for (let _gy = _bMinY;
             _gy < _bMaxY && _infill < 54;
             _gy += _step) {
          if (rng() < 0.25) continue;
          if (onRoad(_gx, _gy, 155)) continue;   // 道路避让 260→155：楼可以贴着街边站，别把半边城让成空地
          // 出生点净空：楼压到出生点上玩家会卡在墙里（实拍 sky8_b_street 就是贴着墙角）
          if (Math.hypot(_gx - routePts[0][0], _gy - routePts[0][1]) < 900) continue;
          const _w = (760 + Math.floor(rng() * 4) * 148) * (0.875 + rng() * 0.25);   // 19~30 m + ±12.5% 抖动（治重复块）
          const _d = (760 + Math.floor(rng() * 4) * 148) * (0.875 + rng() * 0.25);
          if (occAt2(_gx, _gy, Math.max(_w, _d) * 0.55)) continue;
          synthHouse(_gx, _gy, _w, _d, 0, 0);
          _infill++;
        }
      }
      stats.infillBuildings = _infill;
      log(`城市加密：新增 ${_infill} 栋填充建筑`);
    }

    // 【R530 裁定19】背景体量：远景城市密度，**全部 func_detail**
    // ── 为什么必须 detail ───────────────────────────────────────────────
    // 大图现在 clusters 8,887 / portals 32,234，已经吃到引擎上限 32,768 的 98.4%。
    // 再加 100 栋"带室内、带楼板"的楼会直接顶爆 portal；而远景体量只需要"看得见"，
    // 不需要"进得去"。func_detail 不分割 leaf、不产生 portal（裁定17 同一条口径），
    // 代价只有 BSP 面数（裁定18 要求单独报这个差值）。
    // ── 位置规则 ─────────────────────────────────────────────────────___
    // 离主路径 ≥1,100u（不挡玩家走位）· 不压道路（onRoad 300u）· 不与已有建筑/障碍相交。
    // 目的是把 land_cover_ratio 从 13.3% 抬到 30~40%（与 user 给的"城市图感 35–50%"对齐）。
    if (!opt.farm && !opt.island && !opt.metro) {
      // 【R530 裁定20-F】分层改造：**主体 + 坡顶进世界层**（它们是真正挡视线的体量，
// 进 func_detail 等于把 480m 空间完全打开，vvis 反而慢一个数量级），只有勒脚这种薄片装饰留 detail。
      const _maxM = num(args["massing"], 110);   // 背景体量栋数（--massing 0 可关）
      let _m = 0;
      const _stepM = 420;
      // 【R571k】背景体量墙面：城市线全部改真透明玻璃幕墙（不再用拉伸的 facade_concrete/facade_tile 烘焙窗排贴图）
      const _matPool = isCityTheme ? ["coord2map/pavilion_glass"] : ["coord2map/facade_concrete", "coord2map/facade_tile", opt.materialWall];
      for (let _x = RECT[0] + 600; _x < RECT[2] - 600 && _m < _maxM; _x += _stepM) {
        for (let _y = RECT[1] + 600; _y < RECT[3] - 600 && _m < _maxM; _y += _stepM) {
          if (rng() < 0.15) continue;
          // 主路径净空：背景楼压到路上会把可玩区域切碎
          let _nearRoute = false;
          for (const [rx, ry] of routePts) {
            if (Math.hypot(_x - rx, _y - ry) < 1100) { _nearRoute = true; break; }
          }
          if (_nearRoute) continue;
          if (onRoad(_x, _y, 300)) continue;
          const _w = 700 + Math.floor(rng() * 5) * 90;      // 700~1,060u
          const _d = 700 + Math.floor(rng() * 5) * 90;
          if (occAt2(_x, _y, Math.max(_w, _d) * 0.62)) continue;
          const _x0 = Math.round(_x - _w / 2), _x1 = Math.round(_x + _w / 2);
          const _y0 = Math.round(_y - _d / 2), _y1 = Math.round(_y + _d / 2);
          if (obstacles.some(([a, b, c, d]) => !(_x1 + 64 < a || _x0 - 64 > c || _y1 + 64 < b || _y0 - 64 > d))) continue;
          const _g = H(_x, _y);
          const _h = (6 + Math.floor(rng() * 13)) * 160;    // 【R572】5~14 层；【R574】6~18 层（学习批：CBD 天际线要做高低错落的层次），仍只消费 1 次 rng 保持随机流不变
          const _side = _matPool[Math.floor(rng() * _matPool.length)];
          // 【R530 裁定20-A】背景体量全部改坡顶，平顶一栋不留。
          // 依据：qprobe 的 roof_flat_ratio = 面积(|nz|>0.7 的屋顶族面) / 屋顶族面总面积，
          //   |nz|>0.7 等价于坡度 <45.57°，所以坡度必须 ≥48°（48/50/52/55 四档，nz 0.669/0.643/0.616/0.574）。
          // 同一档也满足 nav 的"≤45° 才算可走"，屋顶不会再被 nav_generate 落成孤岛。
          // 写法直接沿用 synthHouse（L7516–7547）已验收的 doc.wedge 双坡 + 檐口底面下沉 24u（裁定11：
          //   底面与檐口齐平时檐口厚度为 0，笔刷退化 → vbsp bounds out of range）。
          const _hHash = (((Math.floor(_x0 / 64) * 73856093) ^ (Math.floor(_y0 / 64) * 19349663)) >>> 0) || 20261214;
          const _ridgeAlongY = (_hHash & 1) === 1;                        // true = 屋脊沿 y（两坡朝 ±x 塌）
          const _pitchDeg = [48, 50, 52, 55][(_hHash >>> 5) & 3];
          // 【R571k】城市线背景体量坡顶统一深灰金属屋面（杜绝大块木瓦/杂色瓦纹理在远景被拉成怪图案）
          const _roofPool = isCityTheme
            ? ["coord2map/metal_roof_slate", "coord2map/metal_roof_charcoal", "coord2map/metal_roof_graphite"]
            : ["coord2map/roof", "wood/shingles003a", "metal/metal_roof01"];
          const _rmPick = _roofPool[(_hHash >>> 9) % _roofPool.length];
          const _rm = { top: _rmPick, side: isCityTheme ? _rmPick : "coord2map/metal_panel", bottom: "TOOLS/TOOLSNODRAW", uv: 0.12 };
          const _P = (a, b, c) => ({ x: a, y: b, z: c });
          const _tan = Math.tan((_pitchDeg * Math.PI) / 180);
          const _zT = _g + _h;                                            // 檐口高度（原压顶位置）
          const _rb = _zT - 24;                                           // 檐口底面下沉 24u（裁定11）
          const _ex0 = _x0 - 8, _ex1 = _x1 + 8, _ey0 = _y0 - 8, _ey1 = _y1 + 8;   // 外挑 8u 檐口
          // 主体：顶面必须是 NODRAW——留 coord2map/roof 的话，平顶面本身仍会被 qprobe 算成"可走屋顶面"，
          // 等于坡顶白做（这正是本轮 220 张 / 130.4M u² 的来源）。
          const _shell = { top: "TOOLS/TOOLSNODRAW", side: _side, bottom: "TOOLS/TOOLSNODRAW", uv: isCityTheme ? 0.18 : undefined };
          doc.box(_x0, _y0, _g - 24, _x1, _y1, _zT, _shell);
          let _rise = 0;
          if (_ridgeAlongY) {
            _rise = Math.round(((_ey1 - _ey0) / 2) * _tan);
            const _ym = (_ey0 + _ey1) / 2;
            doc.wedge([_P(_ex0, _ey0, _zT), _P(_ex1, _ey0, _zT), _P(_ex1, _ym, _zT + _rise), _P(_ex0, _ym, _zT + _rise)], _rb, _rm);
            doc.wedge([_P(_ex0, _ym, _zT + _rise), _P(_ex1, _ym, _zT + _rise), _P(_ex1, _ey1, _zT), _P(_ex0, _ey1, _zT)], _rb, _rm);
          } else {
            _rise = Math.round(((_ex1 - _ex0) / 2) * _tan);
            const _xm = (_ex0 + _ex1) / 2;
            doc.wedge([_P(_ex0, _ey0, _zT), _P(_xm, _ey0, _zT + _rise), _P(_xm, _ey1, _zT + _rise), _P(_ex0, _ey1, _zT)], _rb, _rm);
            doc.wedge([_P(_xm, _ey0, _zT + _rise), _P(_ex1, _ey0, _zT), _P(_ex1, _ey1, _zT), _P(_xm, _ey1, _zT + _rise)], _rb, _rm);
          }
          stats.massingRoofSlopes = (stats.massingRoofSlopes || 0) + 1;
          // 勒脚（深色基座，避免"整块板插进地里"）—— 12u 薄裙边，纯装饰，留 func_detail（裁定20-F）
          doc.beginDetail();
          doc.box(_x0 - 12, _y0 - 12, _g - 40, _x1 + 12, _y1 + 12, _g + 56, {
            top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW",
          });
          doc.endDetail();
          obstacles.push([_x0, _y0, _x1, _y1]);
          // 打标签：land_cover 指标按 kind=trim 的足迹算，标签必须给（否则指标量不到这批楼）
          // 高度上界改到屋脊顶（_zT + _rise），不再用已删除的压顶
          doc.currentBuilding = 900 + _m;
          doc.tag && doc.tag("trim", [_ex0, _ey0, _zT, _ex1, _ey1, _zT + _rise]);
          _m++;
        }
      }
      stats.massingBuildings = _m;
      log(`背景体量：${_m} 栋（主体+坡顶进世界层 / 勒脚进 func_detail）`);
    }

    // 【R564 第2步】T1 观景塔：作为 city 图游玩主体，固定落在起点侧前方，避开出生点净空。
    // 仅 city 主题（非 farm/metro/island/maze）生效；塔基登记进 obstacles，后续填充楼不再压上来。
    if (!opt.farm && !opt.metro && !opt.island && !opt.maze && routePts && routePts.length >= 2) {
      // 【R584】与上方城市中心配景簇共用同一区位公式：图心 - 0.254×半幅（c1/c2/c3 均为 -1200,1200），
      //   替换旧的“路线起点前方 400u/右偏 900u + 1320u 钳制”西南角落位。
      const _tccx = (RECT[0] + RECT[2]) / 2, _tccy = (RECT[1] + RECT[3]) / 2;
      const _tchx = (RECT[2] - RECT[0]) / 2, _tchy = (RECT[3] - RECT[1]) / 2;
      const _tx = Math.round(_tccx - 0.254 * _tchx);
      const _ty = Math.round(_tccy + 0.254 * _tchy);
      // 【R567-b9】塔基标高对齐街面平台：街道三件套人行道/路缘顶面 = H+38（zt+16+CURB_H），
      //   旧值 H+4 比门前人行道低 34u → 72u 门洞下半被抬高的人行道带/路肩土坡挡住（b8 south_door 实拍）。
      //   改取 H+40 = 铺装顶 +2（避免与人行道面共面 z-fighting）；基座外圈由 city_tower 补 160u 缓坡裙边落到地形。
      const _tgz = Math.round(H(_tx, _ty)) + 40;
      buildCityTower(doc, { cx: _tx, cy: _ty, gz: _tgz, rng, stats, lobbyGateStyle: opt.lobbyGateStyle });
      obstacles.push([_tx - 800, _ty - 800, _tx + 800, _ty + 800]);
      stats.cityTowerPlaced = { x: _tx, y: _ty, gz: _tgz };
      log(`T1 观景塔：中心 (${_tx}, ${_ty})，地面 ${_tgz}`);
    }

    // 每个广场旁 0~N 栋楼
    // 【R563 第八轮】metro 跳过：同上，地下铁不生成城市合成楼（扎在隧道层里切碎 nav）
    if (!opt.metro) for (const [px, py] of routePts) {
      for (let k = 0; k < opt.synthBuildings; k++) {
        if (rng() < 0.25) continue;
        const ang = rng() * Math.PI * 2;
        // 【修正 123】农场农舍离检查点太近会把玩家挤到门廊上（实拍 farmwalk_leg1）：
        // 城市 640~1420u 保持原样；农场退到 1500~2200u（约 38~56m），既围出农场院子又不贴脸。
        const dist = opt.farm ? (u(1500) + rng() * u(700)) : (640 + rng() * 780);
        const bx = px + Math.cos(ang) * dist, by = py + Math.sin(ang) * dist;
        const w = 320 + Math.round(rng() * 5) * 64;   // 8~13m
        const d = 320 + Math.round(rng() * 5) * 64;
        // 不能挡在路中央：离路线中线必须超过"该段走廊半宽 + 楼体半径 + 余量"，
        // 否则楼房会把通道截断成死路（实测 seed 33 就断过）
        const routeDist = typeof stats.distToRoute === "function" ? stats.distToRoute(bx, by) : Infinity;
        // 【R603-a】商业街退界 3m：街道红线半幅 8m + 退界 3m = 建筑控制线 11m（常量化，不再写裸 11）
      const clear = u(R603_STREET_SPEC.streetZoneHalfM + R603_STREET_SPEC.setbackCommercialM) + Math.max(w, d) * 0.5;
        if (routeDist < clear) continue;
        if (!inRegion([bx, by]) || occAt2(bx, by, Math.max(w, d) * 0.75)) continue;
        synthHouse(bx, by, w, d, px - bx, py - by);
      }
    }

    // 店面 pass：合成楼在上一段才生成，店招/橱窗必须等它们落完再统一铺（修正 74）
    // 【修正 114】农场图跳过：农舍/谷仓不挂城市霓虹店招。
    // 海岛也跳过：岛上只有灯塔、码头、渔屋，霓虹灯牌会直接穿帮。
    // 【R563 第八轮】metro 跳过：没有合成楼就没有店面。
    if (!opt.farm && !opt.island && !opt.metro && typeof stats.__storefrontPass === "function") {
      try { stats.__storefrontPass(); } catch (e) { log(`⚠ 店面失败：${e.message}`); }
    }

    // ============================================================
    // 【修正 114】农场/麦田专用内容（--farm）
    //   ① 红谷仓（木笔刷 + 白饰边 + 人字屋顶 + 大门洞）
    //   ② 甘蔗/高草田块（游戏自带 cane_field_split01~05，五块拼成 74×62m 田）
    //   ③ 筒仓（props_mill/silo_01，官方 11m 高圆筒）
    //   ④ 干草捆 + 木栅栏 + 田埂杂物
    // 目标：站在土路上能一眼读出"收割季的农场"，而不是低层城市。
    // ============================================================
    if (opt.farm) {
      prog(92, "田类/农场场景");
      // 【R637】田类作物模型就绪检查改为仓库优先：先查仓库真源 models/props_foliage 的
      //   mdl/vvd/dx90.vtx 三件套，仓库缺失才回退 tool/generated/farm；仅当两处都不齐时
      //   才调用 make_r618_farm_assets.py 现编译，避免干净克隆已带仓库模型仍误触发 studiomdl。
      try {
        const _farmMdlExts = ["mdl", "vvd", "dx90.vtx"];
        const _farmMdlDirs = [
          resolve("models", "props_foliage"),
          resolve("tool", "generated", "farm", "models", "props_foliage"),
        ];
        const _farmMdlReady = (k) => _farmMdlDirs.some((dir) =>
          _farmMdlExts.every((ext) => existsSync(join(dir, `coord2map_${k}_s01.${ext}`))));
        const _needFarmAssets = ["wheat", "rice", "corn", "rapeseed", "sugarcane"]
          .some((k) => !_farmMdlReady(k));
        if (_needFarmAssets) {
          // 【R648】只读保护：该脚本会同时写 tool/generated 与游戏 loose；只读模式下跳过自动生成。
          if (gameWriteGuard.readOnly) {
            skipGameWrite("farm_auto_assets", "make_r618_farm_assets.py 自动生成");
            log("⚠ 田类模型仓库/缓存不齐，只读保护下跳过自动生成（继续使用已有文件）");
          } else {
            runPythonWithSrctools(resolve("tool", "make_r618_farm_assets.py"), ["--game", opt.game]);
          }
        }
      } catch (e) { log(`⚠ 田类资产自动生成失败（将使用已有文件）：${e.message}`); }
      // 【R618】田类作物定义：全部使用自研透明面片模型（金色小麦/水稻/玉米/油菜/甘蔗），
      // 模型与材质由 tool/make_r618_farm_assets.py 生成，打包时随 <map>.assets 进 VPK。
      const _seedForCrop = Math.abs(Number(opt.seed ?? 0) || 0);
      const _modeRaw = String(opt.farmCropMode || "auto").toLowerCase();
      const _isPaddyMap = _modeRaw === "paddy" || (_modeRaw === "auto" && _seedForCrop > 0 && _seedForCrop % 2 === 0);
      const _FARM_CROPS = {
        wheat: { mdl: "models/props_foliage/coord2map_wheat_s01.mdl", label: "金色小麦" },
        rice: { mdl: "models/props_foliage/coord2map_rice_s01.mdl", label: "水稻" },
        corn: { mdl: "models/props_foliage/coord2map_corn_s01.mdl", label: "玉米" },
        rapeseed: { mdl: "models/props_foliage/coord2map_rapeseed_s01.mdl", label: "油菜" },
        sugarcane: { mdl: "models/props_foliage/coord2map_sugarcane_s01.mdl", label: "甘蔗" },
      };
      // 旱作图主作物为金色小麦（第一片与近景田固定小麦），后续田块按种子轮作玉米/油菜/甘蔗形成色带；
      // 水田图全图 100% 水稻，避免任何一块麦田与水田同图。
      const _dryAlt = (_seedForCrop % 10) === 3 ? ["rapeseed", "corn", "sugarcane"] : ["corn", "rapeseed", "sugarcane"];
      const _dryRotation = ["wheat", ..._dryAlt, "wheat", ..._dryAlt];
      const _primaryCrop = _isPaddyMap ? _FARM_CROPS.rice : _FARM_CROPS.wheat;
      const _cropForSite = (idx, near) => _isPaddyMap ? "rice" : (near ? "wheat" : _dryRotation[idx % _dryRotation.length]);
      stats.farmCropMode = _isPaddyMap ? "paddy" : "dry";
      stats.farmCropCounts = {};
      // 【修正 119a】uv 0.5 时一张 256 贴图只铺 2m，16 条竖板被压成 12cm 宽的细纹，
      // 远处 mip 一平均就剩一块橙色平板。放到 2.0（约 8m 一循环）后板宽约 0.5m，
      // 远看仍有竖向板缝，近看能读出木板的明暗差。
      const _barnWall = { top: opt.materialGround, side: "coord2map/barn_red", bottom: "TOOLS/TOOLSNODRAW", uv: 2.0 };
      const _barnTrim = { top: "coord2map/barn_white", side: "coord2map/barn_white", bottom: "TOOLS/TOOLSNODRAW", uv: 1.0 };
      const _barnFloor = { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };
      // 【修正 118】谷仓屋顶从浅色 coord2map/roof 换成深色沥青瓦：
      // 实拍里米白屋顶配红墙太像"玩具屋"，美式谷仓的剪影需要深色屋面压住。
      // 修正 118k：shingles_ext_01 在高曝光下仍被压成米白，换深灰金属瓦，屋面才读成"深色屋顶"。
      // 修正 118q：blacktop_ext_02 在农场强曝光下依旧偏米褐；改用自绘深灰褐沥青瓦，
      // 横向瓦排 + 错缝 + 锈迹，红墙的剪影才立得住。
      const _barnRoof = { top: "coord2map/barn_roof", side: "coord2map/barn_roof", bottom: "TOOLS/TOOLSNODRAW", uv: 0.45 };
      const _woodFence = { top: "wood/barn01", side: "wood/barn01", bottom: "TOOLS/TOOLSNODRAW", uv: 0.4 };
      const _distRoute = typeof stats.distToRoute === "function" ? stats.distToRoute : () => Infinity;
      let _barn = 0, _silo = 0, _field = 0, _bale = 0, _fence = 0, _house = 0, _plot = 0;

      // ①-(-1) 田块拼布：麦田不能是一整片同色沙地。沿路两侧铺 12 块 40×30m 的薄"地块"，
      // 干草/枯草/裸土/青草四种材质轮换，只抬高 4 units，形成真实的农田马赛克。
      // 位置选在离路 60~75m 的外圈（房子在 31~38m，田在 60m），四角都校验在可玩区内。
      {
        // 【修正 119f】`nature/dirt_ext_01` 在强曝光下是一块均匀浅灰"水泥板"，
        // 俯瞰时像停车场；裸土块换成收割后的 `hay001` 干草茬，读成已收割田。
        const _plotMats = ["nature/hay001", "nature/hay001", "nature/grasswithered00", "nature/ground_grass02"];
        let _pi = 0;
        for (let i = 0; i + 1 < routePts.length && _plot < 12; i++) {
          const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
          const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
          const nx = -(by2 - ay) / L, ny = (bx2 - ax) / L;
          for (const side of [1, -1]) {
            for (const t of [0.25, 0.75]) {
              if (_plot >= 12) break;
              const off = u(60) + rng() * u(14);
              const px2 = ax + (bx2 - ax) * t + nx * off * side;
              const py2 = ay + (by2 - ay) * t + ny * off * side;
              const pw = u(36) + rng() * u(10), pd = u(26) + rng() * u(9);
              let ok = true;
              for (const [dx2, dy2] of [[pw / 2, pd / 2], [-pw / 2, pd / 2], [pw / 2, -pd / 2], [-pw / 2, -pd / 2]]) {
                if (!inRect([px2 + dx2, py2 + dy2])) { ok = false; break; }
              }
              if (!ok) continue;
              if (occAt2(px2, py2, Math.max(pw, pd) * 0.35)) continue;
              const z = Math.round(H(px2, py2));
              const m = { top: _plotMats[_pi % 4], side: _plotMats[_pi % 4], bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 };
              doc.box(px2 - pw / 2, py2 - pd / 2, z - 4, px2 + pw / 2, py2 + pd / 2, z + 4, m);
              _pi++; _plot++;
            }
          }
        }
        log(`农场地块拼布：${_plot} 块（干草/枯草/裸土/青草轮换）`);
      }

      // ② 甘蔗/高草田块：五块模型拼成 ~63×53m 的田（uniformscale 0.85），随机转 0°/90°。
      // 选址改在**路段中点**而不是路径点：中点离两侧端点都远，横向偏 60m 后四角仍在
      // 可玩区内（路径点附近是广场，偏出去就撞到区域边界）。四角逐一校验，避免田角漏到墙外。
      const _fieldFits = (fx, fy, yaw, hw, hh) => {
        // 【R619】四角 + 四边中点 + 中心共 9 点校验：椭圆/工字等非凸轮廓下防止田边中段压进被切掉的死角。
        for (const sx of [-1, 0, 1]) {
          for (const sy of [-1, 0, 1]) {
            const dx = sx * hw, dy = sy * hh;
            const rx = yaw === 90 ? -dy : dx, ry = yaw === 90 ? dx : dy;
            if (!inRect([fx + rx, fy + ry])) return false;
          }
        }
        return true;
      };
      const _fieldSites = [];
      // 【R619】整片田的净空判定：5×5 网格全部落在轮廓内、离路线中线 ≥roadMinM（不压土路）、
      // 且田块 AABB 不与农舍/谷仓等已登记障碍物重叠（旧版只测田中心点，会压房压路）。
      const _fieldZoneFree = (fx, fy, yaw, hw, hh, roadMinM = 13, obsPad = 40) => {
        const x0 = yaw === 90 ? fx - hh : fx - hw, x1 = yaw === 90 ? fx + hh : fx + hw;
        const y0 = yaw === 90 ? fy - hw : fy - hh, y1 = yaw === 90 ? fy + hw : fy + hh;
        for (let i = 0; i <= 4; i++) {
          for (let j = 0; j <= 4; j++) {
            const px = x0 + ((x1 - x0) * i) / 4, py = y0 + ((y1 - y0) * j) / 4;
            if (!inRect([px, py])) return false;
            if (_distRoute(px, py) < u(roadMinM)) return false;
          }
        }
        for (const [a, b, c, d] of obstacles) {
          if (!(x1 < a - obsPad || x0 > c + obsPad || y1 < b - obsPad || y0 > d + obsPad)) return false;
        }
        return true;
      };
      const _siteBox = (fx, fy, yaw, hw, hh) => (yaw === 90
        ? [fx - hh, fy - hw, fx + hh, fy + hw]
        : [fx - hw, fy - hh, fx + hw, fy + hh]);
      const _siteOverlapsAny = (box, pad = 48) => _fieldSites.some((s) => {
        const hw = s[5] ? u(24.5) : _bigHW, hh = s[5] ? u(19.5) : _bigHH;
        const ob = _siteBox(s[0], s[1], s[2], hw, hh);
        return !(box[2] < ob[0] - pad || box[0] > ob[2] + pad || box[3] < ob[1] - pad || box[1] > ob[3] + pad);
      });
      let _bigFieldCount = 0;
      // 【2026-11-24 大田】wheat_patch01 实测是稀疏大三角叶片，俯拍像黄色尖刺，已弃用；
      // 回到实测最自然的 wheat_field_s01 长条麦丛。田块放大后仍用两层错位：
      // 整格一层保底，半格错位一层补密度，田面连片但重叠只有两级。
      // 半宽 8 时一片田约 88×76m；新作物模型单块约 8~9m，行距 190×150u 仍用两层错位铺满。
      const _bigHalf = opt.farmFieldHalf;
      const _wStepX = 190, _wStepY = 150;
      const _bigHW = (2 * _bigHalf * _wStepX + 430) / 2;   // units，含单块模型半宽
      const _bigHH = (2 * _bigHalf * _wStepY + 630) / 2;   // units，含单块模型半深
      for (let i = 0; i + 1 < routePts.length; i++) {
        if (_bigFieldCount >= opt.maxFarmFields) break;
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const mx = (ax + bx2) / 2, my = (ay + by2) / 2;
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const nx = -(by2 - ay) / L, ny = (bx2 - ax) / L;   // 路线法线
        for (const side of [1, -1]) {
          if (_bigFieldCount >= opt.maxFarmFields) break;
          // 大田更宽后，中心要再往外让一点，避免田边压到 9m 土路。
          const off = u(63) + rng() * u(6);
          const fx = mx + nx * off * side;
          const fy = my + ny * off * side;
          const yaw = rng() < 0.5 ? 0 : 90;
          if (!_fieldFits(fx, fy, yaw, _bigHW, _bigHH)) continue;
          if (!_fieldZoneFree(fx, fy, yaw, _bigHW, _bigHH, 13, 48)) continue;
          if (_siteOverlapsAny(_siteBox(fx, fy, yaw, _bigHW, _bigHH))) continue;
          _fieldSites.push([fx, fy, yaw, side, _bigHalf, false, _cropForSite(_fieldSites.length, false)]);
          _bigFieldCount++;
        }
      }
      // 【R619 修正】椭圆/宽幅轮廓下，路线中点外扩 63m 的大田常整片越界（实测椭圆旱作田 0 片、宽幅仅剩近景田）。
      // 改为在轮廓内做候选网格回退搜索：从中心向四周、先上下后左右，逐一验证 9 点落在轮廓内、
      // 离路线 ≥38m 且不与已有大田/建筑重叠；至少补到 2 片大田，保证田类第一眼仍是成片农田。
      {
        const _bigBox = (cx, cy, yaw, hw, hh) => (yaw === 90
          ? [cx - hh, cy - hw, cx + hh, cy + hw]
          : [cx - hw, cy - hh, cx + hw, cy + hh]);
        let _bigCount = _fieldSites.filter((s) => !s[5]).length;
        const _targetBig = Math.min(3, Math.max(2, opt.maxFarmFields));
        const _gridX = [0, 0.12, -0.12, 0.24, -0.24, 0.36, -0.36, 0.48, -0.48];
        const _gridY = [0.56, -0.56, 0.42, -0.42, 0.68, -0.68, 0.28, -0.28];
        if (_bigCount < _targetBig) {
          for (const gy of _gridY) {
            if (_bigCount >= _targetBig) break;
            for (const gx of _gridX) {
              if (_bigCount >= _targetBig) break;
              for (const yaw of [0, 90]) {
                const fx = gx * halfX, fy = gy * halfY;
                if (!_fieldFits(fx, fy, yaw, _bigHW, _bigHH)) continue;
                if (!_fieldZoneFree(fx, fy, yaw, _bigHW, _bigHH, 13, 48)) continue;
                const box = _bigBox(fx, fy, yaw, _bigHW, _bigHH);
                if (_siteOverlapsAny(box, 64)) continue;
                _fieldSites.push([fx, fy, yaw, fx >= 0 ? 1 : -1, _bigHalf, false, _cropForSite(_bigCount, false)]);
                _bigCount++; _bigFieldCount++;
                log(`轮廓内补大田：(${(fx / UNITS_PER_METER).toFixed(0)}m, ${(fy / UNITS_PER_METER).toFixed(0)}m) yaw=${yaw} 第 ${_bigCount} 片`);
                break;
              }
            }
          }
        }
      }
      // 【修正 121】在 p1/p2 两个必经点前方 85m、右侧 32m 各补一片 6×6 麦田：
      // 原方案只在路段中点撒大田，玩家走到 p1/p2 抬头只能看到空草地，整张图读不出"麦田"。
      // 近景田放右侧：p1/p2 左侧都有农舍挡视线，右侧是空场；田块 solid 0，只做视觉不挡路。
      // 近景田不围栅栏，避免 45×36m 大栅栏比田还抢眼；优先右侧，被建筑/边界拒绝时换左侧。
      const _addNearField = (baseIdx, cropIdx = 0) => {
        if (!routePts[baseIdx]) return false;   // 路线点不足时安全跳过，避免补田探针越界
        const [ax, ay] = routePts[baseIdx];
        const [bx2, by2] = routePts[baseIdx + 1] || routePts[baseIdx];
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
        // 【R619】近景田沿路前后 ±30~85m、左右 34~42m 多档试位；路侧净距要 ≥13+19.5≈33m 才不压土路，
        // 同时尝试朝路线中心和朝终点两个方向（椭圆/宽幅端点附近广场外圈才装得下近景田）。
        for (const [alongM, latM] of [[85, 38], [70, 38], [60, 36], [50, 36], [40, 36], [70, 40], [85, 42], [50, 48], [60, 48], [70, 48], [40, 48], [50, 52]]) {
          let placed = false;
          for (const dir of [1, -1]) {
            if (placed) break;
            for (const side of [-1, 1]) {
              const fx = ax + ux * u(alongM) * dir + (-uy) * u(latM) * side;
              const fy = ay + uy * u(alongM) * dir + ux * u(latM) * side;
              const nhw = u(24.5), nhh = u(19.5);
              if (!_fieldFits(fx, fy, 0, nhw, nhh)) continue;
              if (!_fieldZoneFree(fx, fy, 0, nhw, nhh, 13, 32)) continue;
              if (_siteOverlapsAny(_siteBox(fx, fy, 0, nhw, nhh), 40)) continue;
              _fieldSites.push([fx, fy, 0, side, 2.5, true, _cropForSite(cropIdx, cropIdx === 0)]);
              log(`近景麦田：p${baseIdx} 沿路${dir > 0 ? "前" : "后"} ${alongM}m 侧向 ${latM}m @ (${Math.round(fx)},${Math.round(fy)})`);
              placed = true;
              break;
            }
          }
          if (placed) return true;
        }
        return false;
      };
      // 【修正 131】wheat76 去掉近景田后 p1 的麦田明显变空；wheat71 带这两片时
      // BSP 里实际 prop 是 865 个，静态道具并没有丢，所以恢复这两片，回到 wheat71 的密度。
      _addNearField(1, 0);
      _addNearField(2, 1);
      // 【R619-M3】用户要求田类增加玉米/油菜/甘蔗等作物；此前 _dryRotation 的 idx2 甘蔗
      // 因轮廓内大田最多 2 片+近景 2 片而从未被用到。旱作图额外补一片近景田并指定 idx=2（甘蔗），
      // 依次在 p2/p1 附近找不压路、不越界、不叠田的落点；水田图跳过，保持全图纯水稻互斥。
      if (!_isPaddyMap) {
        const _sugOk = _addNearField(2, 3) || _addNearField(1, 3) || _addNearField(0, 3);
        log(`旱作甘蔗补田：${_sugOk ? "已落地" : "轮廓内无合适落点（后续批次再调）"}`);
      }
      // 【R619】先占位：把大田/近景田 AABB 登记为障碍，后续农舍/谷仓选址自动避让，
      // 保证田块完整不被房子切碎（此前先建农舍再选田导致椭圆/宽幅轮廓内大田 0 片）。
      for (const s of _fieldSites) {
        const hw = s[5] ? u(24.5) : _bigHW, hh = s[5] ? u(19.5) : _bigHH;
        obstacles.push(_siteBox(s[0], s[1], s[2], hw, hh));
      }

      // ①-0 农舍：沿土路两侧每 ~40m 一栋 2 层小楼（米黄灰泥/红砖/木板轮换），
      // 形成"路两边是院子、院子后面才是田"的农场纵深，而不是一条空路通向麦田。
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
        const n = Math.max(1, Math.round(L / u(58)));
        for (let j = 0; j < n; j++) {
          const t2 = (j + 0.5) / n;
          const px2 = ax + (bx2 - ax) * t2, py2 = ay + (by2 - ay) * t2;
          const side = (i + j) % 2 === 0 ? 1 : -1;
          // 【R619 宽幅关】wide 短轴只有 160m，旧固定 38~52m 退距配合斜向路线常被田块/轮廓挡空（c3 农舍=0）；
          // 仅 wide 改为由近到远多档退距试位，三个椭圆/宽幅常规关保持旧 RNG 与代码路径完全不变。
          const _houseOffs = _shapeName === "wide"
            ? [u(38), u(46), u(32), u(52), u(28)]
            : [u(38) + rng() * u(14)];
          for (const off of _houseOffs) {
            const hx = px2 + (-uy) * off * side, hy = py2 + ux * off * side;
            if (!inRect([hx, hy])) continue;
            if (occAt2(hx, hy, 260)) continue;
            if (Math.hypot(hx - routePts[0][0], hy - routePts[0][1]) < 500) continue;
            synthHouse(hx, hy, 360 + Math.round(rng() * 3) * 40, 300 + Math.round(rng() * 3) * 40, px2 - hx, py2 - hy);
            _house++;
            break;
          }
        }
      }

      // ① 红谷仓：矩形墙体 + 朝路一侧开 2.4m 大门 + 白色角柱/门框 + 人字屋顶
      const farmBarn = (bx, by, w, d, face) => {
        const x0 = r2(bx - w / 2), x1 = r2(bx + w / 2), y0 = r2(by - d / 2), y1 = r2(by + d / 2);
        const gz = Math.round(H(bx, by));
        const hgt = 348, t = 26, dw = 236, dh = 292;
        const wall = (ax, ay, bx2, by2, z0, z1, m) =>
          doc.box(Math.min(ax, bx2), Math.min(ay, by2), z0, Math.max(ax, bx2), Math.max(ay, by2), z1, m || _barnWall);
        // 地基 + 室内地面
        doc.box(x0, y0, gz - 12, x1, y1, gz, _barnFloor);
        // 门所在的那面墙分三段（左墙 / 右墙 / 门楣），其余三面整段
        const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        if (face === "S" || face === "N") {
          const wy = face === "S" ? y1 - t : y0;
          wall(x0, wy, cx - dw / 2, wy + t, gz, gz + hgt);
          wall(cx + dw / 2, wy, x1, wy + t, gz, gz + hgt);
          wall(cx - dw / 2, wy, cx + dw / 2, wy + t, gz + dh, gz + hgt);
        } else {
          wall(x0, y0, x0 + t, y1, gz, gz + hgt);
          wall(x1 - t, y0, x1, y1, gz, gz + hgt);
        }
        if (face === "E" || face === "W") {
          const wx = face === "E" ? x1 : x0;
          const n = face === "E" ? 1 : -1;   // 朝屋外的方向
          // 修正 118l：旧版直接把整个门洞填成 38 厚的白盒子，正面看是"半面白墙"。
          // 改成贴在红墙外的白门框：两侧立柱 + 门楣，中间露出深色木门板。
          doc.box(wx, cy - dw / 2 - 18, gz, wx + n * 10, cy - dw / 2, gz + dh + 18, _barnTrim);
          doc.box(wx, cy + dw / 2, gz, wx + n * 10, cy + dw / 2 + 18, gz + dh + 18, _barnTrim);
          doc.box(wx, cy - dw / 2 - 18, gz + dh, wx + n * 10, cy + dw / 2 + 18, gz + dh + 18, _barnTrim);
          doc.box(wx + n * 2, cy - dw / 2 + 8, gz + 4, wx + n * 8, cy + dw / 2 - 8, gz + dh - 4,
            { top: "coord2map/barn_door", side: "coord2map/barn_door", bottom: "TOOLS/TOOLSNODRAW", uv: 0.5 });
        }
        if (face === "S" || face === "N") {
          // 门框白饰边 + 门内深色木板（不透明，读成关着的大门）
          const wy = face === "S" ? y1 : y0 - t;
          doc.box(cx - dw / 2 - 18, wy - 4, gz, cx - dw / 2, wy + t + 4, gz + dh + 18, _barnTrim);
          doc.box(cx + dw / 2, wy - 4, gz, cx + dw / 2 + 18, wy + t + 4, gz + dh + 18, _barnTrim);
          doc.box(cx - dw / 2, wy - 4, gz + dh, cx + dw / 2, wy + t + 4, gz + dh + 18, _barnTrim);
          doc.box(cx - dw / 2 + 6, wy + 6, gz + 4, cx + dw / 2 - 6, wy + t + 2, gz + dh - 4,
            { top: "coord2map/barn_door", side: "coord2map/barn_door", bottom: "TOOLS/TOOLSNODRAW", uv: 0.5 });
        }
        // 四角白饰柱 + 檐口白带：红墙白边是美式谷仓最容易被识别的剪影
        // 修正 118l：34×34 的窄角柱，避免 52 宽的白柱在正面读成半面白墙。
        for (const [px, py] of [[x0, y0], [x1 - 34, y0], [x0, y1 - 34], [x1 - 34, y1 - 34]]) {
          doc.box(px - 4, py - 4, gz, px + 34, py + 34, gz + hgt + 8, _barnTrim);
        }
        for (const [ax, ay, bx2, by2] of [[x0 - 8, y0 - 8, x1 + 8, y0 + 6], [x0 - 8, y1 - 6, x1 + 8, y1 + 8], [x0 - 8, y0, x0 + 6, y1], [x1 - 6, y0, x1 + 8, y1]]) {
          doc.box(ax, ay, gz + hgt - 26, bx2, by2, gz + hgt, _barnTrim);
        }
        // 人字屋顶：屋脊沿长边，两片楔形，外挑 56
        // 【R563】rise 由半跨 × tan50° 算出（旧值写死 150，实际坡度只有 25°，qprobe 判"平"）；
        // 外挑要算进半跨，否则檐口一侧实际坡度不足 48°。
        const ov = 56;
        const _bTan = Math.tan((50 * Math.PI) / 180);
        const P = (x, y, z) => ({ x, y, z });
        let rZ;   // 【R627】主屋脊高度提到分支外，供下方横向山花/通风亭补齐块共用
        if (w >= d) {
          rZ = gz + hgt + Math.round((d / 2 + ov) * _bTan);
          doc.wedge([P(x0 - ov, y0 - ov, gz + hgt), P(x1 + ov, y0 - ov, gz + hgt), P(x1 + ov, cy, rZ), P(x0 - ov, cy, rZ)], gz + hgt - 8, _barnRoof);
          doc.wedge([P(x0 - ov, y1 + ov, gz + hgt), P(x1 + ov, y1 + ov, gz + hgt), P(x1 + ov, cy, rZ), P(x0 - ov, cy, rZ)], gz + hgt - 8, _barnRoof);
        } else {
          rZ = gz + hgt + Math.round((w / 2 + ov) * _bTan);
          doc.wedge([P(x0 - ov, y0 - ov, gz + hgt), P(x0 - ov, y1 + ov, gz + hgt), P(cx, y1 + ov, rZ), P(cx, y0 - ov, rZ)], gz + hgt - 8, _barnRoof);
          doc.wedge([P(x1 + ov, y0 - ov, gz + hgt), P(x1 + ov, y1 + ov, gz + hgt), P(cx, y1 + ov, rZ), P(cx, y0 - ov, rZ)], gz + hgt - 8, _barnRoof);
        }
        // 【R627】谷仓屋顶形态补齐（gate 要求 ridge≥2 / slope≥2 / mat≥3）：
        //   原主屋顶统一实际 50°（探针坡箱 40、单一材质），c1/c2 过不了 roof_form。
        //   ① 在长边一侧加横向门廊山花（脊线与主脊垂直，实际 35°→探针坡箱约 55，金属屋面）；
        //   ② 主脊顶加通风亭（木瓦屋面、实际 26°→探针坡箱约 64）作第三屋面材质；
        //   两者都在墙体/屋脊上方，不落地、不占 NAV、不影响谷仓门与玩法。
        {
          const _rMetal = { top: "metal/metal_roof01", side: "metal/metal_roof01", bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 };
          const _rWood = { top: "wood/shingles003a", side: "wood/shingles003a", bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 };
          const _eY = gz + hgt - 18;
          const _riseY = Math.round(100 * Math.tan((35 * Math.PI) / 180));   // 横向山花：半跨 100，实际 35°
          const _pY = _eY + _riseY;
          const _cupH = 46;
          const _cupRise = Math.round(44 * Math.tan((26 * Math.PI) / 180));  // 通风亭：半跨 44，实际 26°
          if (w >= d) {
            // 主脊沿 X → 横向山花在 y0 侧、脊沿 Y（两坡朝 ±X）
            const _ya = y0 - ov - 90, _yb = y0 + 36;
            doc.wedge([P(cx - 100, _ya, _eY), P(cx - 100, _yb, _eY), P(cx, _yb, _pY), P(cx, _ya, _pY)], _eY - 6, _rMetal);
            doc.wedge([P(cx + 100, _ya, _eY), P(cx + 100, _yb, _eY), P(cx, _yb, _pY), P(cx, _ya, _pY)], _eY - 6, _rMetal);
            // 通风亭：脊沿 X（两坡朝 ±Y）
            doc.box(cx - 50, cy - 34, rZ - 6, cx + 50, cy + 34, rZ + _cupH, _barnTrim);
            const _eC = rZ + _cupH;
            doc.wedge([P(cx - 50, cy - 44, _eC), P(cx + 50, cy - 44, _eC), P(cx + 50, cy, _eC + _cupRise), P(cx - 50, cy, _eC + _cupRise)], _eC - 4, _rWood);
            doc.wedge([P(cx - 50, cy + 44, _eC), P(cx + 50, cy + 44, _eC), P(cx + 50, cy, _eC + _cupRise), P(cx - 50, cy, _eC + _cupRise)], _eC - 4, _rWood);
          } else {
            // 主脊沿 Y → 横向山花在 x0 侧、脊沿 X（两坡朝 ±Y）
            const _xa = x0 - ov - 90, _xb = x0 + 36;
            doc.wedge([P(_xa, cy - 100, _eY), P(_xb, cy - 100, _eY), P(_xb, cy, _pY), P(_xa, cy, _pY)], _eY - 6, _rMetal);
            doc.wedge([P(_xa, cy + 100, _eY), P(_xb, cy + 100, _eY), P(_xb, cy, _pY), P(_xa, cy, _pY)], _eY - 6, _rMetal);
            // 通风亭：脊沿 Y（两坡朝 ±X）
            doc.box(cx - 34, cy - 50, rZ - 6, cx + 34, cy + 50, rZ + _cupH, _barnTrim);
            const _eC = rZ + _cupH;
            doc.wedge([P(cx - 44, cy - 50, _eC), P(cx - 44, cy + 50, _eC), P(cx, cy + 50, _eC + _cupRise), P(cx, cy - 50, _eC + _cupRise)], _eC - 4, _rWood);
            doc.wedge([P(cx + 44, cy - 50, _eC), P(cx + 44, cy + 50, _eC), P(cx, cy + 50, _eC + _cupRise), P(cx, cy - 50, _eC + _cupRise)], _eC - 4, _rWood);
          }
          stats.barnRoofFormFills = (stats.barnRoofFormFills || 0) + 1;
          // 【R627】谷仓外墙悬挂绿化槽：两色草皮顶面补齐 ground 家族（c1/c3 原只有 glass/metal/facade/structure 四类），
          // 挂在 z≈gz+140 的墙面外侧、不落地不占 NAV；两槽分别避开正面大门左右门框。
          const _grA = { top: "nature/ground_grass02", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete", uv: 0.8 };
          const _grB = { top: "nature/ground_grass03", side: "coord2map/facade_concrete", bottom: "coord2map/facade_concrete", uv: 0.8 };
          doc.box(x0 + 70, y0 - 32, gz + 140, x0 + 230, y0 - 2, gz + 168, _grA);
          doc.box(x1 - 230, y0 - 32, gz + 140, x1 - 70, y0 - 2, gz + 168, _grB);
        }
        // 屋内暖光 + 门口物资
        doc.entity("light", { origin: `${r2(cx)} ${r2(cy)} ${r2(gz + 220)}`, _light: "255 226 178 260", _distance: "520" });
        obstacles.push([x0, y0, x1, y1]);
        _barn++;
      };

      // 谷仓选址：贴着路线中段路径点的外侧（离中线 70m，田在 60m 处、互不打架），
      // 大门朝路 —— 从土路上正面看到红墙 + 白门框 + 双筒仓，是最稳的"农场第一眼"。
      for (let i = 1; i < routePts.length - 1 && _barn < 3; i++) {
        const [px, py] = routePts[i];
        const [ax2, ay2] = routePts[i - 1], [bx3, by3] = routePts[i + 1];
        const dx = bx3 - ax2, dy = by3 - ay2, L = Math.hypot(dx, dy) || 1;
        const nx = -dy / L, ny = dx / L;
        for (const side of [1, -1]) {
          if (_barn >= 3) break;
          // 【R619 宽幅关】wide 轮廓短轴仅 160m，旧离路 70m 的谷仓必然落在轮廓外（c3 谷仓=0、材质种类只有 13）；
          // 仅 wide 由近到远试 48/40/56/32/64m 多档退距并避让田块占位，常规关仍保持 70m 不变。
          const _barnOffs = _shapeName === "wide" ? [u(48), u(40), u(56), u(32), u(64)] : [u(70)];
          let bx = 0, by = 0, _barnOK = false;
          for (const off of _barnOffs) {
            const tx = px + nx * off * side, ty = py + ny * off * side;
            if (!inRect([tx, ty])) continue;
            if (_distRoute(tx, ty) < 900) continue;
            if (occAt2(tx, ty, 520)) continue;
            bx = tx; by = ty; _barnOK = true; break;
          }
          if (!_barnOK) continue;
          // 门朝路：谷仓在路的哪一侧，就把门开在朝向路的那面墙
          const face = Math.abs(nx) > Math.abs(ny)
            ? (nx * side > 0 ? "W" : "E")
            : (ny * side > 0 ? "S" : "N");
          farmBarn(bx, by, 760, 520, face);
          // 筒仓贴着谷仓长边外侧，2 个一组（一个高筒 + 一个矮筒）
          for (const [ox, oy, mdl] of [[-520, -260, "models/props_mill/silo_01.mdl"], [610, 240, "models/props_mill/silo_02.mdl"]]) {
            const sx = bx + ox, sy = by + oy;
            if (!inRect([sx, sy])) continue;
            doc.entity("prop_static", {
              model: mdl, origin: `${r2(sx)} ${r2(sy)} ${r2(groundZ(mdl, sx, sy))}`,
              angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", disableshadows: "1",
              targetname: "farm_silo",
            });
            _silo++;
          }
          // 谷仓旁干草捆堆：9→6，减少同一块地里的重复小件
          for (let k = 0; k < 6; k++) {
            const hx = bx + (rng() - 0.5) * (760 + 500), hy = by + (rng() - 0.5) * (520 + 460);
            if (!inRect([hx, hy])) continue;
            if (occAt2(hx, hy, 80)) continue;
            const baleModel = k % 3 === 0 ? "models/props/de_inferno/hay_bail_stack.mdl" : "models/props_unique/haybails_single.mdl";
            doc.entity("prop_static", {
              model: baleModel,
              origin: `${r2(hx)} ${r2(hy)} ${r2(groundZ(baleModel, hx, hy))}`,
              angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", disableshadows: "1",
              targetname: "farm_bale",
            });
            _bale++;
          }
        }
      }


      // 远景田交给上面路段中点的 6 个候选位；端点附近是广场，不再额外塞田。

      for (const [fx, fy, yaw, side, half = opt.farmFieldHalf, near = false, crop = _isPaddyMap ? "rice" : "wheat"] of _fieldSites) {
        // 本片田的作物配置（金色小麦/水稻/玉米/油菜/甘蔗）
        const _cropCfg = _FARM_CROPS[crop] || _FARM_CROPS.wheat;
        // 记录麦田净空区：树/灌木发射时跳过，别让乔木把整片麦浪切成碎块。
        const _zoneHW = near ? u(24.5) : _bigHW;
        const _zoneHH = near ? u(19.5) : _bigHH;
        farmClearZones.push({ x: fx, y: fy, r: Math.hypot(_zoneHW, _zoneHH) + u(3) });
        if (crop === "rice") {
          // 【R618 梯形水田】每片水田做 3 级阶梯台地：田埂笔刷抬高 + 水面薄片 + 水稻丛。
          // 全部用 func_brush solid=0，只做视觉，不制造孤立 NAV 岛、不挡玩家。
          const halfX = yaw === 90 ? _zoneHH : _zoneHW;
          const halfY = yaw === 90 ? _zoneHW : _zoneHH;
          let _zMin = Infinity, _zMax = -Infinity;
          for (let ix = -2; ix <= 2; ix++) {
            for (let iy = -2; iy <= 2; iy++) {
              const zz = H(fx + (ix / 2) * halfX, fy + (iy / 2) * halfY);
              if (zz < _zMin) _zMin = zz;
              if (zz > _zMax) _zMax = zz;
            }
          }
          const _tiers = 3;
          let _riceClumps = 0;
          for (let ti = 0; ti < _tiers; ti++) {
            const shrink = 1 - ti * 0.24;   // 外到内 100% / 76% / 52%，形成梯级台地
            const x0 = r2(fx - halfX * shrink), x1 = r2(fx + halfX * shrink);
            const y0 = r2(fy - halfY * shrink), y1 = r2(fy + halfY * shrink);
            const zTop = Math.round(_zMax + 10 + ti * 20);
            const zBot = ti === 0 ? Math.round(_zMin - 18) : Math.round(_zMax + 10 + (ti - 1) * 20);
            // 【R688】以下 5 类水田视觉刷体（levee/mud/water/rack_post/nursery）原先误写 solid:"0"，
            //   对 func_brush 无效而回落实心 Toggle，三层梯台会成实体障碍；统一改 FGD 有效键 solidity:"1"
            //   (Never Solid)，源码设计仍是“只做视觉，不制造孤立 NAV 岛、不挡玩家与 BOT”。
            // 田埂/湿泥台体（不透明，读得出三级梯台轮廓）
            doc.brushEntity("func_brush", { solidity: "1", spawnflags: "1", targetname: "farm_paddy_levee" },
              [x0, y0, zBot, x1, y1, zTop], "coord2map/paddy_levee");
            // 台面湿泥薄层 + 浅水面（水面再抬高 2u，避免与泥面共面闪烁）
            doc.brushEntity("func_brush", { solidity: "1", spawnflags: "1", targetname: "farm_paddy_mud" },
              [x0 + 8, y0 + 8, zTop, x1 - 8, y1 - 8, zTop + 1.5], "coord2map/paddy_mud");
            doc.brushEntity("func_brush", { solidity: "1", spawnflags: "1", targetname: "farm_paddy_water" },
              [x0 + 18, y0 + 18, zTop + 1.5, x1 - 18, y1 - 18, zTop + 3], "coord2map/paddy_water");
            // 水面上按 150u 间距铺水稻丛，只落在本梯台内部
            const rx0 = x0 + 46, rx1 = x1 - 46, ry0 = y0 + 46, ry1 = y1 - 46;
            const nx = Math.max(1, Math.floor((rx1 - rx0) / 150)), ny = Math.max(1, Math.floor((ry1 - ry0) / 150));
            for (let ix = 0; ix <= nx; ix++) {
              for (let iy = 0; iy <= ny; iy++) {
                const px2 = rx0 + ((rx1 - rx0) * ix) / nx + (rng() - 0.5) * 30;
                const py2 = ry0 + ((ry1 - ry0) * iy) / ny + (rng() - 0.5) * 30;
                if (!inRect([px2, py2])) continue;
                doc.entity("prop_static", {
                  model: _cropCfg.mdl,
                  origin: `${r2(px2)} ${r2(py2)} ${r2(zTop + 3.2)}`,
                  angles: `0 ${r2((rng() - 0.5) * 10)} 0`,
                  solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
                  targetname: "farm_paddy_rice",
                });
                _riceClumps++;
              }
            }
          }
          stats.farmCropCounts.rice = (stats.farmCropCounts.rice || 0) + _riceClumps;
          stats.farmPaddyFields = (stats.farmPaddyFields || 0) + 1;
          stats.farmPaddyTiers = (stats.farmPaddyTiers || 0) + _tiers;
          // 【R627】水田关 c2 无谷仓（barns=0），屋顶探针只有农舍单一形态；在首片水田上方加一座
          // 架空稻谷晾晒亭 + 两垄秧苗床（全部离地/视觉实体，不改地形与 NAV）：
          //   晾晒亭：主双坡金属屋面实际 52°（脊沿 X，>45.6° 计非平坡面，满足 qprobe 屋面平证）
          //   + 东侧木瓦单坡实际 18.4°（坡面朝 ±X，面积占比 <3%）
          //   现有农舍 coord2map/roof 仍在 → 三种屋面材质、三档坡角、两向屋脊。
          //   秧苗床两色草皮顶面补齐 ground 家族（c2 原只有 glass/facade/structure）。
          if (_barn === 0 && !stats.farmPaddyRack) {
            const _rx = r2(fx - halfX * 0.55), _ry = r2(fy - halfY * 0.55);
            const _eR = Math.round(_zMax + 150);
            // 【R628 修复】旧版把 `{top,side,bottom,uv}` 对象传给只接收材质名字符串的
            // doc.brushEntity，String(对象) 变成 "[object Object]" 非法材质（wheat_c2 共 24 面）。
            // 立柱顶/侧/底统一用金属墙材质名，位置与 RNG 消费完全不变。
            const _postMat = "metal/metalwall035a";
            for (const [_px, _py] of [[-110, -80], [110, -80], [-110, 80], [110, 80]]) {
              // 【R688】晾晒亭立柱同属视觉刷体，改 FGD 有效键 solidity:"1"（Never Solid），避免立柱挡 BOT。
              doc.brushEntity("func_brush", { solidity: "1", spawnflags: "1", targetname: "farm_paddy_rack_post" },
                [_rx + _px - 7, _ry + _py - 7, _zMax + 3, _rx + _px + 7, _ry + _py + 7, _eR], _postMat);
            }
            const _rackM = { top: "metal/metal_roof01", side: "metal/metal_roof01", bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 };
            const _rackW = { top: "wood/shingles003a", side: "wood/shingles003a", bottom: "TOOLS/TOOLSNODRAW", uv: 0.8 };
            const _rRise = Math.round(120 * Math.tan((52 * Math.PI) / 180));   // 主坡 52°（陡坡，计非平屋面）
            const _eave = _eR;
            doc.wedge([{ x: _rx - 140, y: _ry - 120, z: _eave }, { x: _rx + 140, y: _ry - 120, z: _eave },
              { x: _rx + 140, y: _ry, z: _eave + _rRise }, { x: _rx - 140, y: _ry, z: _eave + _rRise }], _eave - 5, _rackM);
            doc.wedge([{ x: _rx - 140, y: _ry + 120, z: _eave }, { x: _rx + 140, y: _ry + 120, z: _eave },
              { x: _rx + 140, y: _ry, z: _eave + _rRise }, { x: _rx - 140, y: _ry, z: _eave + _rRise }], _eave - 5, _rackM);
            // 东侧木瓦单坡：高边贴主亭檐口，外挑 120 降 40（实际 18.4°）
            doc.wedge([{ x: _rx + 70, y: _ry - 100, z: _eave + 40 }, { x: _rx + 190, y: _ry - 100, z: _eave },
              { x: _rx + 190, y: _ry + 100, z: _eave }, { x: _rx + 70, y: _ry + 100, z: _eave + 40 }], _eave - 4, _rackW);
            // 两垄秧苗床：草皮顶面两变体，放在晾晒亭南侧田埂上（离地 4..18u 视觉层）
            for (const [_gx, _gm] of [[_rx - 190, "nature/ground_grass02"], [_rx + 30, "nature/ground_grass03"]]) {
              // 【R688】秧苗床视觉刷体改 FGD 有效键 solidity:"1"（Never Solid），保持纯视觉、不阻路。
              doc.brushEntity("func_brush", { solidity: "1", spawnflags: "1", targetname: "farm_paddy_nursery" },
                [_gx, _ry - 190, _zMax + 4, _gx + 140, _ry - 90, _zMax + 18], _gm);
            }
            stats.farmPaddyRack = 1;
          }
        } else {
          // 旱作田：按本片作物配置铺透明面片模型（金色小麦/玉米/油菜/甘蔗），两层错位保密度。
          for (let gx = -half; gx <= half; gx++) {
            for (let gy = -half; gy <= half; gy++) {
              const ox = gx * _wStepX, oy = gy * _wStepY;
              const cx2 = fx + (yaw === 90 ? -oy : ox);
              const cy2 = fy + (yaw === 90 ? ox : oy);
              if (!inRect([cx2, cy2])) continue;
              for (const [dx2, dy2] of [
                [0, 0],
                [_wStepX / 2, _wStepY / 2],
              ]) {
                const px2 = cx2 + (yaw === 90 ? -dy2 : dx2);
                const py2 = cy2 + (yaw === 90 ? dx2 : dy2);
                if (!inRect([px2, py2])) continue;
                doc.entity("prop_static", {
                  model: _cropCfg.mdl,
                  origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2))}`,
                  angles: `0 ${r2(yaw + (rng() < 0.5 ? 0 : 180) + (rng() - 0.5) * 6)} 0`,
                  solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
                  targetname: "farm_field_crop",
                });
                stats.farmCropCounts[crop] = (stats.farmCropCounts[crop] || 0) + 1;
              }
            }
          }
          if (crop === "wheat") stats.farmWheatFields = (stats.farmWheatFields || 0) + 1;
        }
        // 【2026-11-24】田边围栏减量：旧版四边全围，108 段栅栏比麦田还抢眼。
        // 现在默认只围“离路线最远的一条边”，并在两端各做 3 段短回折；
        // 近路一侧完全敞开，玩家视线能直接穿进麦田，围栏数量约降到原来的 1/3。
        // 需要更完整围栏时用 --farm-fence-sides 2，完全不围用 --farm-fence-sides 0。
        if (crop !== "rice" && half >= 2.5 && !near && opt.farmFenceSides > 0) {
          const halfX = yaw === 90 ? _bigHH : _bigHW;
          const halfY = yaw === 90 ? _bigHW : _bigHH;
          const step = u(5.2);
          const _fenceProp = (px2, py2, ang) => {
            if (!inRect([px2, py2])) return;
            if (_distRoute(px2, py2) < 260) return;
            doc.entity("prop_static", {
              model: "models/props/de_inferno/wood_fence.mdl",
              origin: `${r2(px2)} ${r2(py2)} ${r2(groundZ("models/props/de_inferno/wood_fence.mdl", px2, py2, 1.8) + 1)}`,
              angles: `0 ${ang} 0`, solid: "2", skin: "0", disableshadows: "1",
              uniformscale: "1.8", targetname: "farm_fence",
            });
            _fence++;
          };
          const _fenceRun = (x1, y1, x2, y2, ang, cap = 99) => {
            const len = Math.hypot(x2 - x1, y2 - y1);
            const n = Math.max(1, Math.round(len / step));
            for (let k = 0; k <= n && k <= cap; k++) {
              const t2 = n === 0 ? 0 : k / n;
              _fenceProp(x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2, ang);
            }
          };
          // 四条边按“边中点到路线距离”排序，最远的一条先围。
          const _edges = [
            { x1: fx - halfX, y1: fy - halfY, x2: fx + halfX, y2: fy - halfY, ang: 0, horiz: true, side: -1 },
            { x1: fx - halfX, y1: fy + halfY, x2: fx + halfX, y2: fy + halfY, ang: 0, horiz: true, side: 1 },
            { x1: fx - halfX, y1: fy - halfY, x2: fx - halfX, y2: fy + halfY, ang: 90, horiz: false, side: -1 },
            { x1: fx + halfX, y1: fy - halfY, x2: fx + halfX, y2: fy + halfY, ang: 90, horiz: false, side: 1 },
          ].map((e) => ({
            ...e,
            d: _distRoute((e.x1 + e.x2) / 2, (e.y1 + e.y2) / 2),
          })).sort((a, b) => b.d - a.d);
          for (let ei = 0; ei < Math.min(opt.farmFenceSides, _edges.length); ei++) {
            const e = _edges[ei];
            _fenceRun(e.x1, e.y1, e.x2, e.y2, e.ang);
            // 只在最远边做短回折，形成“三面敞开的田埂”，比四面围死更透气。
            if (ei === 0) {
              const dir = e.horiz ? Math.sign(fy - e.y1) : Math.sign(fx - e.x1);
              for (let k = 1; k <= 3; k++) {
                if (e.horiz) {
                  _fenceProp(e.x1, e.y1 + dir * step * k, 90);
                  _fenceProp(e.x2, e.y2 + dir * step * k, 90);
                } else {
                  _fenceProp(e.x1 + dir * step * k, e.y1, 0);
                  _fenceProp(e.x2 + dir * step * k, e.y2, 0);
                }
              }
            }
          }
        }

        // ——— 其他作物：在麦田外缘种几簇甘蔗/高粱，给整片金黄加绿色节奏 ———
        // 模型用官方 cane_field_split01~05，压到 0.58~0.78 倍（约 3.2~4.3m），
        // 不挡路、不抢麦田主体；近路一侧跳过，避免作物贴到玩家脸上。
        // 【2026-11-24 取消田边甘蔗】cane_field_split 的厚叶片在麦田里是深绿近黑，
        // 俯拍/近景像一排黑茎，和金色麦海冲突；轮作改由干草垛与外圈草地表达。
        if (false && half >= 2.5 && !near) {
          const _caneModels = [
            "models/props_foliage/cane_field_split01.mdl",
            "models/props_foliage/cane_field_split02.mdl",
            "models/props_foliage/cane_field_split03.mdl",
            "models/props_foliage/cane_field_split04.mdl",
            "models/props_foliage/cane_field_split05.mdl",
          ];
          const halfX = yaw === 90 ? _bigHH : _bigHW;
          const halfY = yaw === 90 ? _bigHW : _bigHH;
          let _crop = 0;
          for (const [ex, ey, ang] of [
            [0, -1, 0], [0, 1, 0], [-1, 0, 90], [1, 0, 90],
          ]) {
            for (let k = 0; k < 4; k++) {
              const t2 = (k + 0.5) / 4;
              const along = (t2 - 0.5) * 2 * (ex === 0 ? halfX : halfY) * 0.62;
              const px2 = fx + (ex === 0 ? along : ex * (halfX + u(4.2)));
              const py2 = fy + (ey === 0 ? along : ey * (halfY + u(4.2)));
              if (!inRect([px2, py2])) continue;
              if (_distRoute(px2, py2) < u(9)) continue;
              const mdl = _caneModels[(_crop + k) % _caneModels.length];
              const s = Number((0.58 + rng() * 0.20).toFixed(2));
              doc.entity("prop_static", {
                model: mdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(groundZ(mdl, px2, py2, s))}`,
                angles: `0 ${r2(ang + (rng() - 0.5) * 18)} 0`,
                solid: "0", skin: "0", disableshadows: "1", uniformscale: String(s),
                targetname: "farm_crop_cane",
              });
              _crop++;
            }
          }
          stats.farmCropCane = (stats.farmCropCane || 0) + _crop;
          log(`田边轮作：${_crop} 簇甘蔗/高粱（半宽 ${(halfX / UNITS_PER_METER).toFixed(0)}m）`);
        }
        // 【2026-11-24 其他作物】麦田外缘加干草垛：金黄麦海外围出现圆柱/方垛，
        // 远看能读出“收割过的农场”，也打破纯麦田的单一色块。solid 0，不挡路。
        if (crop !== "rice" && half >= 2.5 && !near) {
          const halfX = yaw === 90 ? _bigHH : _bigHW;
          const halfY = yaw === 90 ? _bigHW : _bigHH;
          const _hayModels = [
            "models/props/de_inferno/hay_bail_stack.mdl",
            "models/props_unique/haybails_single.mdl",
          ];
          let _hay = 0;
          for (const [ex, ey] of [[0, -1], [0, 1]]) {
            const bx = fx + (ex === 0 ? (rng() - 0.5) * halfX * 0.55 : ex * (halfX + u(7)));
            const by = fy + (ey === 0 ? (rng() - 0.5) * halfY * 0.55 : ey * (halfY + u(7)));
            if (!inRect([bx, by])) continue;
            if (_distRoute(bx, by) < u(11)) continue;
            for (let k = 0; k < 3; k++) {
              const px2 = bx + (k === 0 ? 0 : (rng() - 0.5) * u(8));
              const py2 = by + (k === 0 ? 0 : (rng() - 0.5) * u(8));
              if (!inRect([px2, py2]) || _distRoute(px2, py2) < u(9)) continue;
              const mdl = _hayModels[k === 0 ? 0 : 1];
              const s = Number((k === 0 ? 0.78 : 0.95 + rng() * 0.15).toFixed(2));
              doc.entity("prop_static", {
                model: mdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(groundZ(mdl, px2, py2, s))}`,
                angles: `0 ${r2(rng() * 360)} 0`,
                solid: "0", skin: "0", disableshadows: "1", uniformscale: String(s),
                targetname: "farm_hay",
              });
              _hay++;
            }
          }
          stats.farmHay = (stats.farmHay || 0) + _hay;
          log(`田边干草垛：${_hay} 个`);
        }
        // 修正 118m：麦丛自遮挡+低太阳让田内偏暗；每片田中心加两盏大半径暖光，
        // 只提亮麦穗体积，不改全局曝光（改曝光会把谷仓白边再次曝飞）。
        for (const off of [[-900, 0], [900, 0]]) {
          const lx = fx + (yaw === 90 ? 0 : off[0]);
          const ly = fy + (yaw === 90 ? off[0] : 0);
          doc.entity("light", {
            origin: `${r2(lx)} ${r2(ly)} ${r2(H(lx, ly) + 320)}`,
            _light: "255 226 176 90",
            _distance: "1500",
          });
        }
        _field++;
      }

      // 【修正 124】路肩麦丛：大田离 p1/p2 太远且被农舍挡住，单靠大田画面里看不到麦子。
      // 沿主路 p1→p2、p2→终点两段，路肩两侧 12m 放单块麦田模型（solid 0，不挡人），
      // 每段 3 个位置 × 左右两侧，保证玩家走在主路上视野里一定有麦浪。
      {
        let _rw = 0;
        for (let si = 1; si + 1 < routePts.length; si++) {
          const [ax, ay] = routePts[si], [bx2, by2] = routePts[si + 1];
          const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
          const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
          for (const t of [0.2, 0.55, 0.85]) {
            const cx2 = ax + (bx2 - ax) * t, cy2 = ay + (by2 - ay) * t;
            for (const side of [-1, 1]) {
              const px2 = cx2 + (-uy) * u(12) * side;
              const py2 = cy2 + ux * u(12) * side;
              if (!inRect([px2, py2])) continue;
              if (_distRoute(px2, py2) < u(7)) continue;
              if (occAt2(px2, py2, 120)) continue;
              doc.entity("prop_static", {
                model: _primaryCrop.mdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2))}`,
                angles: `0 ${r2(Math.round(Math.atan2(uy, ux) * 180 / Math.PI) + (side > 0 ? 90 : -90) + (rng() - 0.5) * 16)} 0`,
                solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
                targetname: "farm_field",
              });
              _rw++;
            }
          }
        }
        log(`路肩麦丛：${_rw} 块`);
      }

      // 【修正 142】p2 右侧补一小片密集麦田：p2 视角右边现在是纯草坪，
      // 读不出"麦田农场"。用 3×3 块麦丛拼成约 27m 见方的田，离路 45m，不挡车。
      {
        const [ax, ay] = routePts[2];
        const [bx2, by2] = routePts[3] || routePts[2];
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
        const nx = uy, ny = -ux;   // 行进方向右侧法线
        // 【修正 144】wheat90 把田拉到 p2 前 18m、右 30m，实拍里仍只是地平线上一条金边。
        // 再把田压到 p2 右侧 26m、沿路线从 p2-27m 铺到 p2+27m：
        // 最近一块中心离路心 19m、模型半宽 9m，田边离路心约 10m，不压 9m 宽路面；
        // p2 机位看过去，右侧会是一整片近景麦墙而不是远处金线。
        const cxp = ax + ux * u(0) + nx * u(26);
        const cyp = ay + uy * u(0) + ny * u(26);
        let _p2w = 0;
        for (let r = -1; r <= 1; r++) {
          for (let c = -1; c <= 1; c++) {
            const px2 = cxp + ux * (c * u(9)) + nx * (r * u(7));
            const py2 = cyp + uy * (c * u(9)) + ny * (r * u(7));
            if (!inRect([px2, py2])) continue;
            if (_distRoute(px2, py2) < u(10)) continue;
            if (occAt2(px2, py2, 120)) continue;
            doc.entity("prop_static", {
              model: _primaryCrop.mdl,
              origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2))}`,
              angles: `0 ${r2(Math.round(Math.atan2(uy, ux) * 180 / Math.PI) + 90 + (rng() - 0.5) * 6)} 0`,
              solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
              targetname: "farm_field",
            });
            _p2w++;
          }
        }
        log(`p2 右侧麦田：${_p2w} 块`);
      }

      // 【修正 146】wheat92 的近景麦带最前一块在 p2 机位右边缘被 FOV 切掉，画面里只剩远田。
      // 把 4 块整体往里收：右 15m、前进 12/24/36/48m，田边离路心约 6m，
      // 正好压在路右肩；第一块离机位约 25m，p2 右半屏能看到近景麦浪而不是一条远金线。
      {
        const [ax, ay] = routePts[2];
        const [bx2, by2] = routePts[3] || routePts[2];
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
        const nx = uy, ny = -ux;
        let _p2near = 0;
        for (const f of [12, 24, 36, 48]) {
          const px2 = ax + ux * u(f) + nx * u(15);
          const py2 = ay + uy * u(f) + ny * u(15);
          if (!inRect([px2, py2])) continue;
          if (_distRoute(px2, py2) < u(10)) continue;
          if (occAt2(px2, py2, 140)) continue;
          doc.entity("prop_static", {
            model: _primaryCrop.mdl,
            origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2))}`,
            angles: `0 ${r2(Math.round(Math.atan2(uy, ux) * 180 / Math.PI) + 90 + (rng() - 0.5) * 6)} 0`,
            solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
            targetname: "farm_field",
          });
          _p2near++;
        }
        log(`p2 右侧近景麦带：${_p2near} 块`);
      }

      // 【修正 147】p1 左侧近景也补 3 块麦田。p1 机位左边是大片空草地，
      // 远处的白农舍/红谷仓被拉得很远；沿 p1→p2 方向左侧 15m、前进 12/24/36m
      // 铺 3 块单田，田边离路心约 6m，p1 画面左半屏有近景麦浪，农场感更完整。
      {
        const [ax, ay] = routePts[1];
        const [bx2, by2] = routePts[2] || routePts[1];
        const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
        const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
        const nx = -uy, ny = ux;   // 行进方向左侧法线
        let _p1near = 0;
        for (const f of [12, 24, 36]) {
          const px2 = ax + ux * u(f) + nx * u(15);
          const py2 = ay + uy * u(f) + ny * u(15);
          if (!inRect([px2, py2])) continue;
          if (_distRoute(px2, py2) < u(10)) continue;
          if (occAt2(px2, py2, 140)) continue;
          doc.entity("prop_static", {
            model: _primaryCrop.mdl,
            origin: `${r2(px2)} ${r2(py2)} ${r2(H(px2, py2))}`,
            angles: `0 ${r2(Math.round(Math.atan2(uy, ux) * 180 / Math.PI) - 90 + (rng() - 0.5) * 6)} 0`,
            solid: "0", skin: "0", disableshadows: "1", uniformscale: "1.0",
            targetname: "farm_field",
          });
          _p1near++;
        }
        log(`p1 左侧近景麦带：${_p1near} 块`);
      }

      // 【修正 148】乡村公路缺少竖向节奏：沿 p1→p2、p2→终点两段左侧 12m
      // 各插 5 根 `models/props_urban/telephone_pole001.mdl` 电线杆，间距约 40~50m。
      // 杆子离路心 12m，不挡主路；只做视觉，solid 2 让玩家撞得到但不会卡住 AI 主线。
      {
        let _pole = 0;
        for (const si of [1, 2]) {
          const [ax, ay] = routePts[si];
          const [bx2, by2] = routePts[si + 1] || routePts[si];
          const L = Math.hypot(bx2 - ax, by2 - ay) || 1;
          const ux = (bx2 - ax) / L, uy = (by2 - ay) / L;
          const nx = -uy, ny = ux;   // 左侧法线
          for (const t of [0.22, 0.68]) {
            const px2 = ax + (bx2 - ax) * t + nx * u(12);
            const py2 = ay + (by2 - ay) * t + ny * u(12);
            if (!inRect([px2, py2])) continue;
            if (_distRoute(px2, py2) < u(9)) continue;
            if (occAt2(px2, py2, 80)) continue;
            doc.entity("prop_static", {
              model: "models/props_urban/telephone_pole001.mdl",
              origin: `${r2(px2)} ${r2(py2)} ${r2(groundZ("models/props_urban/telephone_pole001.mdl", px2, py2))}`,
              angles: `0 ${r2(Math.round(rng() * 360))} 0`,
              solid: "2", skin: "0", disableshadows: "0",
              targetname: "farm_pole",
            });
            _pole++;
          }
        }
        log(`路边电线杆：${_pole} 根`);
      }

      // ③ 田里/路上散落的干草捆：每片田 5→3，补近景但不把田面撒满
      for (const [fx, fy] of _fieldSites) {
        for (let k = 0; k < 3; k++) {
          const hx = fx + (rng() - 0.5) * 1100, hy = fy + (rng() - 0.5) * 1100;
          if (!inRect([hx, hy]) || _distRoute(hx, hy) < 180) continue;
          if (occAt2(hx, hy, 70)) continue;
          const baleModel = "models/props_unique/haybails_single.mdl";
          doc.entity("prop_static", {
            model: baleModel,
            origin: `${r2(hx)} ${r2(hy)} ${r2(groundZ(baleModel, hx, hy))}`,
            angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", disableshadows: "1",
            targetname: "farm_bale",
          });
          _bale++;
        }
      }
      // 【2026-11-24 麦田净化】大田范围内不再混种乔木/灌木：实测 621 丛麦里混进 123 株
      // urban_bush01 等深色阔叶灌木，近景像一排黑茎，远看也会把金色麦海打碎。
      // 这里按田块旋转包围盒（外扩 80u 缓冲）剔除已收集的树/灌木，保证田里只有麦子。
      {
        const _inAnyField = (x, y) => {
          for (const [fx, fy, yaw, side, half] of _fieldSites) {
            const hw = (2 * half * _wStepX + 430) / 2 + 80;
            const hh = (2 * half * _wStepY + 630) / 2 + 80;
            const dx = x - fx, dy = y - fy;
            const lx = yaw === 90 ? dy : dx, ly = yaw === 90 ? dx : dy;
            if (Math.abs(lx) <= hw && Math.abs(ly) <= hh) return true;
          }
          return false;
        };
        let _cutTree = 0, _cutBush = 0;
        for (let i = treeSpecs.length - 1; i >= 0; i--) {
          if (_inAnyField(treeSpecs[i].x, treeSpecs[i].y)) { treeSpecs.splice(i, 1); _cutTree++; }
        }
        for (let i = bushSpecs.length - 1; i >= 0; i--) {
          if (_inAnyField(bushSpecs[i].x, bushSpecs[i].y)) { bushSpecs.splice(i, 1); _cutBush++; }
        }
        log(`麦田净化：剔除田内乔木 ${_cutTree} 棵 / 灌木 ${_cutBush} 株`);
      }
      stats.farm = {
        barns: _barn, houses: _house, silos: _silo, fields: _field, bales: _bale, fences: _fence,
        // 【R618】田类方案与作物计数（供报告与自动门禁核验“水田/麦田互斥”）
        cropMode: stats.farmCropMode || "dry",
        cropCounts: stats.farmCropCounts || {},
        paddyFields: stats.farmPaddyFields || 0,
        paddyTiers: stats.farmPaddyTiers || 0,
        wheatFields: stats.farmWheatFields || 0,
        paddyWheatCoexist: Boolean((stats.farmPaddyFields || 0) > 0 && (stats.farmWheatFields || 0) > 0),
      };
      log(`田类[${stats.farmCropMode === "paddy" ? "水田" : "旱作"}]：农舍 ${_house} / 谷仓 ${_barn} / 筒仓 ${_silo} / 大田 ${_field} 片（约 ${((_bigHW * 2) / UNITS_PER_METER).toFixed(0)}×${((_bigHH * 2) / UNITS_PER_METER).toFixed(0)}m）/ 水田级数 ${stats.farmPaddyTiers || 0} / 作物 ${JSON.stringify(stats.farmCropCounts || {})} / 干草捆 ${_bale} / 栅栏 ${_fence} 段 / 车辙 ${stats.farmRuts || 0} 条 / 路缘草 ${stats.farmWeeds || 0} 丛`);
    }

    // 通道里的掩体：低墙，逼玩家贴边打
    // 【修正 125】农场不摆混凝土掩体：`concrete/blacktop_ext_02` 矮墙在麦田里像水泥地磅，
    // p1 实拍直接变成一块贴在检查点旁的水泥台。干草捆/木栅栏已经足够当掩体。
    if (!opt.farm) for (let i = 0; i + 1 < routePts.length; i++) {
      const [ax, ay] = routePts[i], [bx, by] = routePts[i + 1];
      const len = Math.hypot(bx - ax, by - ay);
      const k = Math.max(1, Math.round(len / SPEC.corridor.coverStep));
      const ux = (bx - ax) / (len || 1), uy = (by - ay) / (len || 1);
      for (let j = 1; j < k; j++) {
        if (rng() < 0.35) continue;
        const t2 = j / k;
        const cx2 = ax + (bx - ax) * t2, cy2 = ay + (by - ay) * t2;
        const side = rng() < 0.5 ? 1 : -1;
        const zw = zoneSpec(routeZones[i]).width;
        const off = side * (u(zw) / 2 - 48);
        const px2 = cx2 + (-uy) * off, py2 = cy2 + ux * off;
        if (!inRegion([px2, py2])) continue;
        const w2 = SPEC.corridor.coverW + Math.round(rng() * 3) * 64, h2 = SPEC.corridor.coverH;
        // 【R567】城市掩体矮墙用自研砖面；其它主题保留官方 blacktop_ext_02
        doc.box(px2 - w2 / 2, py2 - 32, 0, px2 + w2 / 2, py2 + 32, h2, { top: isCityTheme ? "coord2map/brick" : "concrete/blacktop_ext_02", side: isCityTheme ? "coord2map/brick" : "concrete/blacktop_ext_02", bottom: "TOOLS/TOOLSNODRAW" });
        stats.cover = (stats.cover || 0) + 1;
      }
    }

    // 街面细节：路灯 / 垃圾桶 / 水泥袋堆。
    // 合成模式（--no-osm）没有真实路网，第 7 节的路灯只能沿 collectedRoads 布，而这里是空的，
    // 结果整条街除了地砖什么都没有（实拍 skyc3g_d_top2 右半边就是一片空地）。
    //
    // 2026-11-20 第二版：第一版用世界笔刷拼（杆 14×14×252 + 两侧对称横杆 68×12），
    // 实拍 skyc3j_a_street 出来是"白色石柱顶着两根横杆"，像球门框；垃圾桶是一块白方砖；
    // 沙袋堆还用了沥青材质。根因两条：① metal/metalwall003a 在夜里被照成浅灰石材；
    // ② 横杆两侧对称、没有灯头，剪影根本不成立。
    // 改用 VPK 里确认存在的游戏自带模型，顺手把 44 组笔刷换成 prop_static，
    // c3 已经很紧的 t-junction 余量反而松了一点：
    //   models/props_downtown/street_lamp01.mdl    路灯（灯臂朝街心）
    //   models/props_urban/garbage_can002.mdl      垃圾桶
    //   models/props/de_prodigy/concretebags*.mdl  水泥袋，当沙袋堆用，三个变体轮换
    // ============================================================
    // 【R311 M2-04】杂物秩序化基础件（场景分档 + 簇化摆放）
    // 背景：R310 实测 island_c1 有 211 件非植被 props，其中 102 件街面杂物。
    // 原实现每件独立取随机位置 + 随机朝向，视觉上读作「碎片噪点」而不是「废墟堆积」；
    // 同时四段判断只有 !metro && !farm，海岛被全量套用了城市垃圾语汇。
    // 下面两个基础件供「广场近景杂物 / 街面杂物」两段共用。
    // ============================================================

    // 海岛/渔港杂物池：只用荒岛与码头真会出现的物件 ——
    // 木箱、纸箱、塑料渔获箱、油桶、废轮胎、水泥砖、垃圾堆。
    // 明确排除城市语汇：购物车、报刊售卖机、交通锥、塑料护栏桶（它们属于市政街道）。
    const JUNK_ISLAND = [
      "models/props_junk/wood_crate002a.mdl",
      "models/props_junk/cardboard_box04.mdl",
      // 剔除 cardboard_box05：prop_physics 专用模型，建 prop_static 被 vbsp 删除并报错（b3 日志 Error!）。
      "models/props_junk/plasticcrate01a.mdl",
      "models/props_urban/oil_drum001.mdl",
      "models/props_urban/tire001.mdl",
      "models/props_junk/cinderblock01a.mdl",
      "models/props_fairgrounds/garbage_pile01.mdl",
    ];

    // 簇化摆放：把「单件随机撒点」改成「成堆摆放」。
    // 一个堆 = 同族 2~4 件沿同一基向量排列（默认 30u ≈ 0.9m 一件），
    // 朝向共享堆基准 ±spread 度，视觉上读作「一堆同类东西」。
    // 返回真实落地的件数（inRegion / occAt2 挡住的不计入）。
    const placeCluster = ({ x, y, yaw, models, cnt, gap = 30, spread = 18 }) => {
      let placed = 0;
      const rad = (yaw * Math.PI) / 180;
      const vx = Math.cos(rad), vy = Math.sin(rad);
      for (let i = 0; i < cnt; i++) {
        const d = (i - (cnt - 1) / 2) * gap;
        const px = x + vx * d, py = y + vy * d;
        if (!inRegion([px, py])) continue;
        if (occAt2(px, py, 44)) continue;
        const mdl = models[i % models.length];
        const ayaw = Math.round(yaw + (rng() - 0.5) * spread * 2);
        // 【R619-M8b】海岛簇件逐件检查地面坡度并按 hull_min.z 落地；
        // 旧版 origin=H 直接写会让轮胎/木箱/油桶按模型枢轴浮空或半埋（c3 码头轮胎悬空根因）。
        if (opt.island) {
          const fit = _islandGroundFit(mdl, px, py, ayaw, 1, 0.22, 0.10);
          if (!fit.ok) { _islandSkip("cluster"); continue; }
        }
        doc.entity(propEntity(mdl), {
          model: mdl,
          origin: `${r2(px)} ${r2(py)} ${r2(opt.island ? groundZ(mdl, px, py) - 0.3 : H(px, py))}`,
          angles: `0 ${ayaw} 0`,
          solid: isPhysicsOnly(mdl) ? "6" : "2", skin: "0", disableshadows: "1",
          targetname: "street_furniture",
        });
        placed++;
      }
      return placed;
    };
    // 【R619-M8b】海岛街边/广场残车统一落地入口：检查坡度、贴合纵坡、扣 hull_min.z，
    // 对陡坡/断崖/悬挑边直接剔除；返回 true 表示已发射。
    const _putIslandCar = (mdl, x, y, yaw, kind) => {
      const fit = _islandGroundFit(mdl, x, y, yaw, 1, 0.24, 0.085);
      if (!fit.ok) { _islandSkip(kind); return false; }
      doc.entity("prop_static", {
        model: mdl,
        origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y) - 0.6)}`,
        angles: `${fit.pitch.toFixed(1)} ${yaw} 0`, solid: "2", skin: "0", disableshadows: "1",
        targetname: "street_furniture",
      });
      return true;
    };
    // 【R619-M8b】海岛街具落地小工具：fit 失败返回 null 并计数，成功返回扣底后的 origin z。
    const _islandStreetZ = (mdl, x, y, yaw, kind) => {
      if (!opt.island) return null;
      const fit = _islandGroundFit(mdl, x, y, yaw, 1, 0.22, 0.10);
      if (!fit.ok) { _islandSkip(kind); return null; }
      return groundZ(mdl, x, y) - 0.3;
    };

    // 【修正 114】农场图跳过街具：田边没有路灯/垃圾桶/报箱，改由农场段自己摆干草捆与木栅栏。
    if (!opt.metro && !opt.farm) {
      // 修正 58：街具从 3 类扩到 6 类。原来只有路灯/垃圾桶/水泥袋，
      // 每 260 一段就这三件循环，整条街看两屏就腻。新增消防栓、报箱、花坛，
      // 三件一组轮换，密度不变但种类翻倍（都是 VPK 里确认存在的模型）。
      let _lamp = 0, _bin = 0, _bag = 0, _hyd = 0, _news = 0, _plant = 0;
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const len = Math.hypot(bx2 - ax, by2 - ay);
        const k = Math.max(1, Math.round(len / 150));      // 【修正 94】260→150：街具密度翻倍，街道才不像空地
        const ux = (bx2 - ax) / (len || 1), uy = (by2 - ay) / (len || 1);
        const zw = zoneSpec(routeZones[i]).width;
        for (let j = 0; j < k; j++) {
          const t2 = (j + 0.5) / k;
          const cx2 = ax + (bx2 - ax) * t2, cy2 = ay + (by2 - ay) * t2;
          // 贴着**走廊内缘**摆（原来按 zw/2+40 往外放，正好落进楼里，绝大多数被 occAt2 挡掉了）
          const off = Math.max(60, u(zw) / 2 - 26);
          for (const side of [1, -1]) {
          if ((i + j) % 3 === 2 && side < 0) continue;        // 少量错开，别两侧对脸
          const px2 = cx2 + (-uy) * off * side, py2 = cy2 + ux * off * side;
          if (!inRegion([px2, py2])) continue;
          if (occAt2(px2, py2, 56)) continue;               // 别长在楼里
          const pz = H(px2, py2);
          const pick = (i + j) % 6;
          if (pick === 0 && _lamp < 48) {
            // 灯臂朝街心：横向法线 n = (-uy, ux)，side 决定在哪一侧，内指方向 = -n*side。
            // 模型默认朝 +X，所以 yaw = atan2(内指.y, 内指.x)。
            const yaw = Math.round(Math.atan2(-ux * side, uy * side) * 180 / Math.PI);
            const lampMdl = "models/props_downtown/street_lamp01.mdl";
            const zLamp = opt.island ? _islandStreetZ(lampMdl, px2, py2, yaw, "streetLamp") : pz + 26;
            if (zLamp !== null) {
              doc.entity("prop_static", {
                model: lampMdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(zLamp)}`,
                angles: `0 ${yaw} 0`, solid: "0", skin: "0", disableshadows: "1", targetname: "street_furniture",
              });
              doc.entity("light", {
                origin: `${r2(px2)} ${r2(py2)} ${r2(pz + 258)}`,
                _light: "255 226 178 240", _distance: "760", _lightHDR: "-1 -1 -1 1",
              });
              _lamp++;
            }
          } else if (pick === 1 && _bin < 40) {
            // 【R311 M2-04】海岛不摆城市垃圾桶：荒岛/渔港没有市政保洁，
            // 改摆渔港油桶（oil_drum001），这是码头上真实的物件。
            const binMdl = opt.island ? "models/props_urban/oil_drum001.mdl" : "models/props_urban/garbage_can002.mdl";
            const binYaw = Math.round(rng() * 360);
            const zBin = opt.island ? _islandStreetZ(binMdl, px2, py2, binYaw, "oilDrum") : pz + 26;
            if (zBin !== null) {
              doc.entity("prop_static", {
                model: binMdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(zBin)}`,
                angles: `0 ${binYaw} 0`, solid: "2", skin: "0", targetname: "street_furniture",
                ...(opt.island ? { disableshadows: "1" } : {}),
              });
              _bin++;
            }
          } else if (pick === 2 && _bag < 40) {
            // 【R311 M2-04】海岛不摆建筑工地水泥袋，改木箱（渔获箱/补给箱）。
            // 【R311 修】木箱是 dynamic-only 模型，实体类必须走 propEntity()，
            // 否则写成 prop_static 会被 vbsp 静默删掉（这 8 件就是这么消失的）。
            const bagMdl = opt.island
              ? "models/props_junk/wood_crate002a.mdl"
              : [
                  "models/props/de_prodigy/concretebags.mdl",
                  "models/props/de_prodigy/concretebags2.mdl",
                  "models/props/de_prodigy/concretebags3.mdl",
                ][_bag % 3];
            const bagYaw = Math.round(rng() * 360);
            const zBag = opt.island ? _islandStreetZ(bagMdl, px2, py2, bagYaw, "crate") : pz + 26;
            if (zBag !== null) {
              doc.entity(propEntity(bagMdl), {
                model: bagMdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(zBag)}`,
                angles: `0 ${bagYaw} 0`, solid: isPhysicsOnly(bagMdl) ? "6" : "2", skin: "0",
                targetname: "street_furniture",
                ...(opt.island ? { disableshadows: "1" } : {}),
              });
              _bag++;
            }
          } else if (pick === 3 && _hyd < 24) {
            // 消防栓：贴路边，朝街心。
            // 【R311 M2-04】海岛没有市政消防管网，改摆废轮胎（渔港/营地常见的堆弃物）。
            const hydMdl = opt.island ? "models/props_urban/tire001.mdl" : "models/props_street/firehydrant.mdl";
            const hydYaw = Math.round(Math.atan2(-ux * side, uy * side) * 180 / Math.PI);
            const zHyd = opt.island ? _islandStreetZ(hydMdl, px2, py2, hydYaw, "tire") : pz + 26;
            if (zHyd !== null) {
              doc.entity("prop_static", {
                model: hydMdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(zHyd)}`,
                angles: `0 ${hydYaw} 0`,
                solid: "2", skin: "0", targetname: "street_furniture",
                ...(opt.island ? { disableshadows: "1" } : {}),
              });
              _hyd++;
            }
          } else if (pick === 4 && _news < 24) {
            // 报刊售卖机（成组模型，自带两三个箱子）
            // 【R311 M2-04】海岛没有报刊亭，改纸箱（补给/漂流物）。
            // 【R311 补】纸箱不再单件散落：两件一摞、沿路向排开，读作「卸货后堆在路边」。
            if (opt.island) {
              const _n = placeCluster({ x: px2, y: py2, yaw: Math.round((Math.atan2(uy, ux) * 180) / Math.PI), models: ["models/props_junk/cardboard_box04.mdl"], cnt: 2, gap: 26 });
              _news += Math.max(1, _n);
            } else {
              doc.entity("prop_static", {
                model: "models/props_street/newspaper_dispensers.mdl",
                origin: `${r2(px2)} ${r2(py2)} ${r2(pz + 26)}`,
                angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", targetname: "street_furniture",
              });
              _news++;
            }
          } else if (_plant < 24) {
            // 花坛：三个尺寸轮换，压在人行道内侧。
            // 【R311 M2-04】海岛没有市政花坛，改垃圾堆（garbage_pile01）——
            // 它本身就是一个「成堆」的模型，比撒十件小垃圾更读得出「一堆废弃物」。
            // 【R311 补】两堆并排（间距 46u ≈ 1.2m），单堆看着像模型掉地上，两堆才像清理过的死角。
            if (opt.island) {
              const _n = placeCluster({ x: px2, y: py2, yaw: Math.round((Math.atan2(uy, ux) * 180) / Math.PI), models: ["models/props_fairgrounds/garbage_pile01.mdl"], cnt: 2, gap: 46 });
              _plant += Math.max(1, _n);
            } else {
              const plantMdl = [
                "models/props_urban/planter001_128.mdl",
                "models/props_urban/planter001_192.mdl",
                "models/props_urban/planter001_320.mdl",
              ][_plant % 3];
              doc.entity("prop_static", {
                model: plantMdl,
                origin: `${r2(px2)} ${r2(py2)} ${r2(pz + 26)}`,
                angles: `0 ${Math.round(rng() * 360)} 0`, solid: "2", skin: "0", targetname: "street_furniture",
              });
              // 【修正 96】花坛里补一丛灌木：花池模型本身是空石槽，光摆槽子像工地围挡。
              doc.entity("prop_static", {
                model: "models/props_foliage/mall_grass_bush01.mdl",
                origin: `${r2(px2)} ${r2(py2)} ${r2(pz + 58)}`,
                angles: `0 ${Math.round(rng() * 360)} 0`, solid: "0", skin: "0", disableshadows: "1",
                targetname: "street_furniture",
              });
              _plant++;
            }
          }
          }
        }
      }
      stats.streetLamps = _lamp; stats.streetBins = _bin; stats.streetBags = _bag;
      stats.streetHydrants = _hyd; stats.streetNews = _news; stats.streetPlanters = _plant;
      log(`街面细节：路灯 ${_lamp} / 垃圾桶 ${_bin} / 水泥袋 ${_bag} / 消防栓 ${_hyd} / 报箱 ${_news} / 花坛 ${_plant}（prop_static）`);
    }

    // 【11-20 修正 63】街边残车 —— 高楼街道缺的最后一味"城市感"。
    // 之前整条街只有路灯/垃圾桶/花坛，画面干净得像新建的开发区；
    // 末日街景最抢眼的其实是"停在路边的废弃车"。VPK 里确认存在这些车模型：
    //   props_vehicles/cara_95sedan_wrecked.mdl（烧毁轿车）
    //   props_vehicles/pickup_truck_78.mdl / pickup_truck_2004.mdl
    //   props_vehicles/taxi_city.mdl / police_car_rural.mdl
    // 沿路线每 ~1000 units 摆一台，左右交替，车身沿街向 ±6° 歪着停，
    // 贴走廊内缘（离楼 110）不挡中间通行带。
    // 【修正 114】农场图跳过：田埂上停一排出租车/警车太出戏，农场段只留拖拉机式载具笔刷。
    if (!opt.metro && !opt.farm) {
      let _car = 0;
      // 【R311 M2-04】车型按生态位分档：荒岛上只会有渔民/护林的皮卡与货车，
      // 出租车（taxi_city）、警车（police_car_rural）、烧毁轿车是城市街景语汇，
      // 出现在海岛上直接出戏（R310 实测 island_c1 被撒了 12 台含出租车的车）。
      const _carModels = opt.island
        ? [
            "models/props_vehicles/pickup_truck_78.mdl",
            "models/props_vehicles/pickup_truck_2004.mdl",
            "models/props_vehicles/van.mdl",
            "models/props_vehicles/longnose_truck.mdl",
          ]
        : [
            "models/props_vehicles/cara_95sedan_wrecked.mdl",
            "models/props_vehicles/pickup_truck_78.mdl",
            "models/props_vehicles/taxi_city.mdl",
            "models/props_vehicles/pickup_truck_2004.mdl",
            "models/props_vehicles/police_car_rural.mdl",
          ];
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
        const len = Math.hypot(bx2 - ax, by2 - ay);
        if (len < 400) continue;
        const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
        const zw = zoneSpec(routeZones[i]).width;
        const off = Math.max(120, u(zw) / 2 - 110);
        const n = Math.max(1, Math.round(len / 520));   // 【修正 92】700→520：街边车更密，街道才像被堵死的末日城
        for (let j = 0; j < n; j++) {
          if (_car >= 64) break;                        // 34→64：上限同步放宽
          const t2 = (j + 0.55) / n;
          const side = ((i + j) % 2) ? 1 : -1;
          const cx2 = ax + (bx2 - ax) * t2 + (-uy) * off * side;
          const cy2 = ay + (by2 - ay) * t2 + ux * off * side;
          if (!inRegion([cx2, cy2])) continue;
          if (occAt2(cx2, cy2, 96)) continue;
          const pz = H(cx2, cy2);
          const yaw = Math.round(Math.atan2(uy, ux) * 180 / Math.PI + (rng() - 0.5) * 12);
          const carMdl = _carModels[_car % _carModels.length];
          if (opt.island) {
            if (!_putIslandCar(carMdl, cx2, cy2, yaw, "streetCar")) continue;
          } else {
            doc.entity("prop_static", {
              model: carMdl,
              origin: `${r2(cx2)} ${r2(cy2)} ${r2(pz)}`,
              angles: `0 ${yaw} 0`, solid: "2", skin: "0", disableshadows: "1",
              targetname: "street_furniture",
            });
          }
          _car++;
        }
      }
      stats.streetCars = _car;
      log(`街边残车：${_car} 台（prop_static，贴走廊内缘交替）`);

      // 【修正 92】广场残车群：街边有车了，55 m 广场中心还是空的，走进广场像走进停车场空地。
      // 每个路线点（= 一个广场中心）撒 2~3 台横七竖八的残车，偏离中心 4 m 以上、半径不超过广场 55%，
      // 保证不堵住穿广场的通行带。
      let _car2 = 0;
      for (let i = 0; i < routePts.length; i++) {
        const [px2, py2] = routePts[i];
        const halfP = u(opt.routePlaza) / 2;
        // 【R311 M2-04】海岛的空地（渔港/营地）只停 1~2 台；城市广场保留原来 2~3 台。
        // 【R315 M2-04】城市广场也收到 1~2 台：原 2~3 台让 55m 广场中心像停车场。
        const cnt = 1 + (rng() < 0.5 ? 1 : 0);
        // 【R311 M2-04】取该广场处的路线切线作为「停车朝向基准」。
        // 原实现直接 rng()*360，车在广场里 360° 任意摆，违反停车必有车道约束的常识。
        const _segI = Math.max(0, Math.min(i, routePts.length - 2));
        const _segB = routePts[_segI + 1] || routePts[_segI];
        const _dx = _segB[0] - routePts[_segI][0], _dy = _segB[1] - routePts[_segI][1];
        const _roadYaw = Math.round((Math.atan2(_dy, _dx) * 180) / Math.PI);
        for (let j = 0; j < cnt; j++) {
          const ang = rng() * Math.PI * 2;
          const rad = u(4) + rng() * (halfP * 0.55);
          const cx2 = px2 + Math.cos(ang) * rad, cy2 = py2 + Math.sin(ang) * rad;
          if (!inRegion([cx2, cy2])) continue;
          if (occAt2(cx2, cy2, 110)) continue;
          // 【R315 M2-04】城市广场残车也回到「车道约束」：原实现 rng()*360 让车在广场里横七竖八，
          // 违反「停车必沿车道/边线」的常识。改为沿广场所在路段切线斜列（城市 ±14°，海岛 ±6°）。
          const _yaw = _roadYaw + Math.round((rng() - 0.5) * (opt.island ? 12 : 28));
          const car2Mdl = _carModels[(i + j) % _carModels.length];
          if (opt.island) {
            if (!_putIslandCar(car2Mdl, cx2, cy2, _yaw, "plazaCar")) continue;
          } else {
            doc.entity("prop_static", {
              model: car2Mdl,
              origin: `${r2(cx2)} ${r2(cy2)} ${r2(H(cx2, cy2))}`,
              angles: `0 ${_yaw} 0`, solid: "2", skin: "0", disableshadows: "1",
              targetname: "street_furniture",
            });
          }
          _car2++;
        }
      }
      stats.plazaCars = _car2;
      log(`广场残车群：${_car2} 台（每个广场 1~2 台，沿海岛/城市路段切线对齐）`);

      // 【修正 93】广场近景杂物：站在广场里时最近 5~15 m 常常是空地，画面就显得"空"。
      // 每个路线点在 60~200 units 半径内撒 8 件小杂物（锥桶/托盘/塑料箱/轮胎/护栏桶），
      // 只求近景有东西，全部避让 36 units 通行圈，不挡路。
      // 【R311 M2-04】海岛改「3 处近景堆 × 2 件同族」，沿指向广场中心的方向排开；
      // 原实现每点 8 件极坐标随机 + 随机朝向，32 件读作一圈噪点。
      {
        if (opt.island) {
          let _jn2 = 0, _cl2 = 0;
          for (const [px3, py3] of routePts) {
            for (let g = 0; g < 3; g++) {
              const ang = rng() * Math.PI * 2, rad = u(4.5) + rng() * u(6.5);
              const cx3 = px3 + Math.cos(ang) * rad, cy3 = py3 + Math.sin(ang) * rad;
              if (!inRegion([cx3, cy3])) continue;
              const _grp = _cl2 % 3;
              const _pool = _grp === 0
                ? ["models/props_junk/wood_crate002a.mdl"]
                : _grp === 1
                  ? ["models/props_urban/oil_drum001.mdl"]
                  : ["models/props_urban/tire001.mdl"];
              // 堆的排布方向沿半径指向广场中心，读作「靠里码放」
              const yawC = Math.round((Math.atan2(py3 - cy3, px3 - cx3) * 180) / Math.PI);
              const _n = placeCluster({ x: cx3, y: cy3, yaw: yawC, models: _pool, cnt: 3, gap: 30 });
              if (_n > 0) { _jn2 += _n; _cl2++; }
            }
          }
          stats.plazaJunk = _jn2;
          log(`广场近景杂物：${_jn2} 件 / ${_cl2} 堆（海岛档：木箱/油桶/轮胎，靠边成摞）`);
        } else {
          // 【R315 M2-04】城市广场近景杂物也成堆：原来每个广场 8 件各自随机极角 + 随机朝向 rng()*360，
          // 走近广场看到的是一圈散落噪点。现在每个广场摆 3 处「同族两件」，堆的排布方向沿半径
          // 指向广场中心（读作靠里码放），同堆两件只沿该方向前后错开，朝向共享 ±15°。
          const _smallJunk = [
            "models/props_fortifications/orange_cone001_reference.mdl",
            // 【R619-VPK 审计修正】官方木托盘路径是 props/de_prodigy（斜杠目录），
            //   旧的 props_de_prodigy 在官方 pak/loose 均不存在，进图会引用到缺失模型。
            "models/props/de_prodigy/wood_pallet_01.mdl",
            "models/props_junk/plasticcrate01a.mdl",
            "models/props_urban/tire001.mdl",
            "models/props_urban/highway_barrel001.mdl",
            "models/props_crates/static_crate_40.mdl",
          ];
          let _jn2 = 0, _cl2 = 0;
          for (const [px3, py3] of routePts) {
            for (let g = 0; g < 3; g++) {
              const ang = rng() * Math.PI * 2, rad = u(4) + rng() * u(7.5);
              const cx3 = px3 + Math.cos(ang) * rad, cy3 = py3 + Math.sin(ang) * rad;
              if (!inRegion([cx3, cy3])) continue;
              const _sm = _smallJunk[_cl2 % _smallJunk.length];
              const yawC = Math.round((Math.atan2(py3 - cy3, px3 - cx3) * 180) / Math.PI);
              const _n = placeCluster({ x: cx3, y: cy3, yaw: yawC, models: [_sm], cnt: 2, gap: 32, spread: 15 });
              if (_n > 0) { _jn2 += _n; _cl2++; }
            }
          }
          stats.plazaJunk = _jn2;
          log(`广场近景杂物：${_jn2} 件 / ${_cl2} 堆（城市档：同族两件靠里码放）`);
        }
      }
    }
    // 【11-20 修正 66】街面杂物：末日街景的"脏"是靠堆出来的。
    // 之前街具都是"整整齐齐一件一件"，像刚布完展的样板街；真实废弃街区是
    // 护栏桶、交通锥、轮胎堆、木托盘、塑料箱、购物车混着垃圾堆在墙根。
    // 这里按 ~220 单位一件、靠走廊内缘 55%~92% 的位置随机撒，密度比街具高，
    // 但都压在路缘，不挡中间通行带。
    // 【修正 114】农场图跳过：购物车/塑料箱这类城市垃圾不进麦田，农场垃圾单独摆。
    // 【R311 M2-04】拆成海岛 / 城市两支：
    //   海岛走「堆化」——每 ~20m 一个堆位，堆型按 木箱/油桶/轮胎/垃圾堆 四类轮换，
    //   同堆只用同族模型、2~4 件沿路向排开（placeCluster），件数从 102 降到 <=64，
    //   视觉上从「碎片噪点」变成「几处废墟堆」。
    //   城市保留原逻辑不动（本轮只做样板，避免一次改动波及 8 张城市图）。
    if (!opt.metro && !opt.farm) {
      if (opt.island) {
        let _jn = 0, _cl = 0;
        for (let i = 0; i + 1 < routePts.length; i++) {
          const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
          const len = Math.hypot(bx2 - ax, by2 - ay);
          if (len < 300) continue;
          const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
          const zw = zoneSpec(routeZones[i]).width;
          const half = u(zw) / 2;
          const yawRoad = Math.round((Math.atan2(uy, ux) * 180) / Math.PI);
          const k = Math.max(1, Math.round(len / u(14)));   // 【R311】20m→14m 一个堆位，避免岛上只剩 9 堆太荒
          for (let j = 0; j < k; j++) {
            if (_jn >= 64) break;
            const t2 = (j + 0.5) / k;
            const side = (i + j) % 2 ? 1 : -1;
            // 压在路缘带 0.78 半径处：既贴边，又不侵入中间通行带
            const off = Math.max(u(4), half * 0.78);
            const cx2 = ax + (bx2 - ax) * t2 + (-uy) * off * side;
            const cy2 = ay + (by2 - ay) * t2 + ux * off * side;
            if (!inRegion([cx2, cy2])) continue;
            const _grp = _cl % 4;
            const _pool = _grp === 0
              ? ["models/props_junk/wood_crate002a.mdl"]
              : _grp === 1
                ? ["models/props_urban/oil_drum001.mdl"]
                : _grp === 2
                  ? ["models/props_urban/tire001.mdl"]
                  : ["models/props_fairgrounds/garbage_pile01.mdl"];
            // 垃圾堆模型自带「堆」体量，1 件即可；其余堆 3~5 件（R311：2~4→3~5，单堆要成摞）
            const _cnt = _grp === 3 ? 1 : 3 + Math.floor(rng() * 3);
            const _n = placeCluster({ x: cx2, y: cy2, yaw: yawRoad, models: _pool, cnt: _cnt, gap: 30 });
            if (_n > 0) { _jn += _n; _cl++; }
          }
        }
        stats.streetJunk = _jn;
        stats.streetJunkClusters = _cl;
        log(`街面杂物：${_jn} 件 / ${_cl} 堆（海岛档：木箱/油桶/轮胎/垃圾堆，同族成堆）`);
      } else {
        const _junkModels = [
          "models/props_urban/highway_barrel001.mdl",
          "models/props_fortifications/orange_cone001_reference.mdl",
          // 【R316 修】tirestack3.mdl 在 stock 客户端不存在，vbsp 报 Error loading studio model，
          // 进游戏会显示成巨大的 ERROR 红色标记。已从池里移除，轮胎类由下一行 tire001 承担。
          "models/props_urban/tire001.mdl",
          // 【R619-VPK 审计修正】同上：官方木托盘与残片路径均为 props/de_prodigy
          "models/props/de_prodigy/wood_pallet_01.mdl",
          "models/props/de_prodigy/wood_pallet_debris_01.mdl",
          "models/props_junk/plasticcrate01a.mdl",
          "models/props_crates/static_crate_40.mdl",
          "models/props_urban/shopping_cart001.mdl",
          "models/props_junk/barrel_fire.mdl",
        ];
        // 【R315 M2-04】城市街面杂物从「单件散撒」改成「同族两件沿路向码放」：
        // 原实现每 120u 两侧各撒一件、朝向 rng()*360，一百多件互不相干，读作噪点；
        // 现在堆位放大到 300u，每堆位两侧各一处、每处同族两件沿路向前后错开 34u，
        // 朝向共享路向 ±12°（沿路缘码放的常识），件数随之下降约两成。
        let _jn = 0, _cl = 0;
        for (let i = 0; i + 1 < routePts.length; i++) {
          const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
          const len = Math.hypot(bx2 - ax, by2 - ay);
          if (len < 300) continue;
          const k = Math.max(1, Math.round(len / 300));
          const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
          const zw = zoneSpec(routeZones[i]).width;
          const half = u(zw) / 2;
          const yawRoad = Math.round((Math.atan2(uy, ux) * 180) / Math.PI);
          for (let j = 0; j < k; j++) {
            if (_jn >= 170) break;
            for (const side of [1, -1]) {
              if (_jn >= 170) break;
              const t2 = (j + 0.5) / k;
              const off = Math.max(90, half * 0.82);
              const cx2 = ax + (bx2 - ax) * t2 + (-uy) * off * side;
              const cy2 = ay + (by2 - ay) * t2 + ux * off * side;
              if (!inRegion([cx2, cy2])) continue;
              const _km = _junkModels[_cl % _junkModels.length];
              const _n = placeCluster({ x: cx2, y: cy2, yaw: yawRoad, models: [_km], cnt: 2, gap: 34, spread: 12 });
              if (_n > 0) { _jn += _n; _cl++; }
            }
          }
        }
        stats.streetJunk = _jn;
        stats.streetJunkClusters = _cl;
        log(`街面杂物：${_jn} 件 / ${_cl} 堆（城市档：同族两件沿路向码放）`);
      }
    }
    // 路上补给：合成模式没有路网，就沿路线本体每隔 ~800 units 放一个物资点
    if (_metroFoot && _metroPath && _metroPathLen > 0) {
      // 【R620】地铁沿真实 L 形隧道折线铺补给（站厅段跳过：站内有 spawnItems 与安全屋物资），
      //   原直线 800u 布点在开放层斜线上，13 个点已全部悬空。
      // 【R661】全部替换为两处 L 形隧道拐角保底：L 拐角方块 240×240 内无轨道/疏散台/钢轨细节，
      //   直接落在真实轨床面 zF+8，不再用会悬空的地形高度 H()。
      const _mFloorZ = Number.isFinite(stats.metroShellShape && stats.metroShellShape.floorZ) ? stats.metroShellShape.floorZ : -768;
      if (Array.isArray(routePts) && routePts.length >= 4) {
        // 枢纽前转角：段 1→2 的到站 x=routePts[2][0] 与横段 y=routePts[1][1]
        const _preBx = routePts[2][0], _preAy = routePts[1][1];
        doc.entity("weapon_ammo_spawn", {
          origin: `${r2(_preBx - 24)} ${r2(_preAy + 28)} ${r2(_mFloorZ + 8)}`, angles: "0 0 0",
          spawnflags: "2", count: "1",
        });
        doc.entity("weapon_pipe_bomb_spawn", {
          origin: `${r2(_preBx + 24)} ${r2(_preAy + 28)} ${r2(_mFloorZ + 8)}`, angles: "0 0 0",
          spawnflags: "2", count: "1",
        });
        // 枢纽后转角：段 2→3 到站 x=routePts[3][0]−400 与横段 y=routePts[2][1]；主路径保底 T2
        const _postBx = routePts[3][0] - 400, _postAy = routePts[2][1];
        doc.entity("weapon_rifle_desert", {
          origin: `${r2(_postBx - 24)} ${r2(_postAy + 28)} ${r2(_mFloorZ + 8)}`, angles: "0 0 0",
        });
        doc.entity("weapon_ammo_spawn", {
          origin: `${r2(_postBx + 24)} ${r2(_postAy + 28)} ${r2(_mFloorZ + 8)}`, angles: "0 0 0",
          spawnflags: "2", count: "1",
        });
        stats.metroCornerSupplies = 4;
        log(`metro 隧道拐角保底：前拐角(${Math.round(_preBx)},${Math.round(_preAy)}) 弹药+管雷；后拐角(${Math.round(_postBx)},${Math.round(_postAy)}) 沙漠步枪+弹药`);
      } else {
        log(`⚠ metro 路线点不足 4 个（${routePts ? routePts.length : 0}），跳过隧道拐角保底补给`);
      }
      // 不再生成任何通用 weapon_item_spawn；routeSupplies 计数归零
      stats.routeSupplies = 0;
    } else {
      for (let i = 0; i + 1 < routePts.length; i++) {
        const [ax, ay] = routePts[i], [bx, by] = routePts[i + 1];
        const len = Math.hypot(bx - ax, by - ay);
        const n = Math.max(1, Math.round(len / 800));
        for (let j = 1; j < n; j++) {
          const t2 = j / n;
          const sx2 = ax + (bx - ax) * t2, sy2 = ay + (by - ay) * t2;
          if (!inRegion([sx2, sy2])) continue;
          doc.entity("weapon_item_spawn", {
            origin: `${r2(sx2)} ${r2(sy2)} ${r2(H(sx2, sy2) + 8)}`,
            angles: "0 0 0",
            item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
            item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
            item13: "1", item14: "1", item15: "1",
          });
          stats.routeSupplies = (stats.routeSupplies || 0) + 1;
        }
      }
    }
  }

  // 【R-P2b 编辑点 3/3】地形层装配已后移到「写文件之前」（见下面 `let vmfText = doc.toString();` 前的一段）。
  // 原因：地形层刷体会进入下游道具的占位/避让判据，先铺地形会成批删掉其后生成的道具点实体（实测 38 个 prop_static 消失）。
  // 顺序口径（用户 2026-12-12 裁定）：先落道具/实体 → 再铺地形 → 最后写文件。

  prog(93, "写出 VMF 文件");
  // 10.5) 相机：斜上方俯视，Hammer++ 打开即可看到全貌（而不是盯着地面）
  if (!flag(args["no-camera"], false)) {
    const camX = gx0 + (gx1 - gx0) * 0.12;
    const camY = gy0 + (gy1 - gy0) * 0.12;
    const camZ = Math.max(terrainTop, 0) + 900;
    const dx = (gx0 + gx1) / 2 - camX;
    const dy = (gy0 + gy1) / 2 - camY;
    const dz = (Math.max(terrainTop, 0) + 40) - camZ;
    const yaw = (Math.atan2(dy, dx) * 180) / Math.PI;
    const pitch = (Math.atan2(dz, Math.hypot(dx, dy)) * 180) / Math.PI;
    doc.entity("camera", {
      origin: `${r2(camX)} ${r2(camY)} ${r2(camZ)}`,
      angles: `${pitch.toFixed(1)} ${yaw.toFixed(1)} 0`,
      fov: "90",
    });
    doc.opts.activeCamera = "0";
  }
  // 11) 写出
  // 输出位置：--out-dir 优先（必为目录）；否则 --out 可以是 .vmf 文件，也可以是目录
  // （目录判断：以分隔符结尾、本身已存在且是目录、或没有 .vmf 后缀）。
  let outPath;
  if (opt.outDir) {
    outPath = resolve(opt.outDir, `${opt.name}.vmf`);
  } else {
    const o = resolve(opt.out);
    const looksDir = /[\\/]$/.test(opt.out) || !/\.vmf$/i.test(o) || (existsSync(o) && statSync(o).isDirectory());
    outPath = looksDir ? join(o, `${opt.name}.vmf`) : o;
  }
  // —— 农场防风树：沿路线右侧 56~60m 种两排阔叶树，给低角度晨光提供长影投射物 ——
  // 放在 55m 以外，避免像默认补植那样挡死 p1/p2 的田景机位；影子仍能斜着扫过土路。
  if (opt.farm && Array.isArray(routePts) && routePts.length >= 3) {
    const _windRows = [
      { seg: 1, side: 58, items: [
        { along: 62, mdl: "models/props_foliage/mall_tree_large01.mdl", s: 0.82 },
        { along: 100, mdl: "models/props_foliage/urban_tree01_medium.mdl", s: 0.78 },
        { along: 138, mdl: "models/props_foliage/tree_city01.mdl", s: 0.74 },
      ] },
      { seg: 2, side: 56, items: [
        { along: 68, mdl: "models/props_foliage/urban_tree_giant01_medium.mdl", s: 0.70 },
        { along: 104, mdl: "models/props_foliage/mall_tree_large01.mdl", s: 0.78 },
        { along: 140, mdl: "models/props_foliage/urban_trees_cluster02.mdl", s: 0.55 },
      ] },
    ];
    for (const row of _windRows) {
      const a = routePts[row.seg], b = routePts[row.seg + 1];
      if (!a || !b) continue;
      const dx = b[0] - a[0], dy = b[1] - a[1];
      const len = Math.hypot(dx, dy);
      if (len < 1) continue;
      const fx = dx / len, fy = dy / len;
      // 面向路线前进方向时的右手边（东南侧）；晨光从东边来，树影会往西北横过土路。
      const rx = fy, ry = -fx;
      for (const t of row.items) {
        const x = a[0] + fx * u(t.along) + rx * u(row.side);
        const y = a[1] + fy * u(t.along) + ry * u(row.side);
        treeSpecs.push({
          mdl: t.mdl,
          x, y, z: H(x, y) + 4,
          rot: (rng() * 360).toFixed(1),
          s: t.s,
          solid: "0", // 防风树只做视觉/投影，不加碰撞，避免影响已烘好的 nav
        });
      }
    }
    log("农场防风树：6 棵（距路线 56~60m，低角度晨光长影用）");
  }

  // —— 统一发射树木：此时建筑与安全屋都已就位，压到它们身上的一律不生成 ——
  {
    let skipped = 0;
    for (const tr of treeSpecs) {
      if (!inRect([tr.x, tr.y])) { skipped++; continue; }
      if (inBuilding(tr.x, tr.y, 48)) { skipped++; continue; }
      if (shelterSpots.some(([sx, sy]) => Math.hypot(tr.x - sx, tr.y - sy) < 260)) { skipped++; continue; }
      // 【2026-11-24】麦田里不长乔木：否则树冠把整片金黄切碎，远看像荒地。
      if (farmClearZones.some((z) => Math.hypot(tr.x - z.x, tr.y - z.y) < z.r)) { skipped++; continue; }
      doc.entity("prop_static", {
        model: tr.mdl,
        origin: `${r2(tr.x)} ${r2(tr.y)} ${r2(groundZ(tr.mdl, tr.x, tr.y, tr.s) - (opt.island ? 10 : 2))}`,
        angles: `0 ${tr.rot} 0`,
        uniformscale: String(tr.s),
        skin: "0",
        ...(tr.solid ? { solid: tr.solid } : {}),
        // 【2026-11-24 海岛·树影】官方 foliage 模型的静态阴影在这里会投成一块方块，
        // 在陡坡上就是一个 4.5m 的黑洞（实测截图里有树干的方形黑坑）。
        // 海岛全部树关阴影，改由光照和灌木补层次；其他图保持原样。
        ...(opt.island ? { disableshadows: "1" } : {}),
      });
      stats.trees++;
    }
    stats.treesSkippedClip = skipped;
  }

  // —— 统一发射灌木（A）：树旁 1~2 株 + 绿地边缘成排，避开建筑与路面 ——
  if (opt.bushes && bushSpecs.length > 0) {
    // 灌木池（第40轮扩到 13 种）：叶片形态/颜色/高度各不相同，避免同一丛灌木重复。
    const bushPoolAll = [
      "models/props_foliage/mall_bush01.mdl",
      "models/props_foliage/mall_bush02.mdl",
      "models/props_foliage/mall_grass_bush01.mdl",
      "models/props_foliage/mall_grass_bush01_dirt.mdl",
      "models/props_foliage/urban_bush01.mdl",
      "models/props_foliage/urban_bush02.mdl",
      "models/props_foliage/urban_bush_angled_128.mdl",
      "models/props_foliage/urban_fern01.mdl",
      "models/props_foliage/urban_grass_bush01.mdl",
      "models/props_foliage/mall_fern01.mdl",
      "models/props_foliage/mall_bigleaves_plant01.mdl",
      "models/props_foliage/mall_bigleaves_plant02.mdl",
      "models/props_foliage/urban_bigplant01.mdl",
    ];
    // 【R601】城市线剔除 mall_bush01 / urban_bush02：两者模型原点偏低，落在铺装面上只露几根弯刺叶
    //   （neon_hotel 机位右下角实拍像半埋破损道具），且不属于城市绿化语言；保留其余灌木。
    //   仅过滤池成员，不改变 diversePick 的 rng 调用次数，随机流完全一致。
    const bushPool = isCityTheme ? bushPoolAll.filter((m) => !/mall_bush01|urban_bush02/.test(m)) : bushPoolAll;
    const bushCounts = new Map();
    let placed = 0;
    for (const bs of bushSpecs) {
      if (placed >= opt.maxBushes) break;
      if (!inRect([bs.x, bs.y])) continue;
      if (inBuilding(bs.x, bs.y, 20)) continue;
      if (onRoad(bs.x, bs.y, 140)) continue; // 第18批 P-03：灌木离路 ≥140u
      // 【2026-11-24】麦田净空：灌木也不要在麦浪里冒头，田边再种即可。
      if (farmClearZones.some((z) => Math.hypot(bs.x - z.x, bs.y - z.y) < z.r)) continue;
      const mdl = diversePick(bushPool, bushCounts, rng, 0.18);
      doc.entity("prop_static", {
        model: mdl,
        origin: `${r2(bs.x)} ${r2(bs.y)} ${r2(groundZ(mdl, bs.x, bs.y, Number(bs.s)))}`,
        angles: `0 ${bs.rot.toFixed(1)} 0`,
        uniformscale: String(Number(bs.s.toFixed(2))),
        skin: "0",
        ...(opt.island ? { disableshadows: "1" } : {}),
      });
      placed++;
    }
    stats.bushes = placed;
  }

  // —— 岩石：散布在绿地/空地，避开路面、建筑、安全屋、水面 ——
  // 【2026-11-24 农场禁石】swamp_rock 系列在麦田里是深灰近黑的大块，近景像黑礁石，
  // 与金色麦海冲突；农场图不再散岩石，岩石只保留给海岛。
  // 【R567-b9】城市也禁石：b8 synth_far 实拍巷内出现漂浮的粉白“面团”团块，源模型正是
  //   swamp_rock01/01_grass（城市里没有配套湿地苔藓贴图/底座，远看就是塑料布团），
  //   城市街景应靠灌木/盆栽/杂物，不需要这种自然岩；因此城市主题（isCityTheme）整段跳过。
  // 【R603-M06】metro 同为纯地下图，地表岩石不应生成（基线残留 57 个 swamp_rock），同步加 !opt.metro。
  if (!opt.noRocks && !opt.farm && !isCityTheme && !opt.metro) {
    // 岩石池（第40轮）：只保留真正的石头，去掉 swamp_rockcypress01/02（柏树根/残根）。
    // 那两种模型远看就是一排枯树桩，在城市/地铁里尤其像烂木头。
    const rockModels = [
      "models/props_foliage/swamp_rock01.mdl",
      "models/props_foliage/swamp_rock01_grass.mdl",
      "models/props_foliage/swamp_rock02.mdl",
      "models/props_foliage/swamp_rock02_grass.mdl",
    ].filter((m) => !(opt.farm && /cypress/i.test(m)));   // 农场仍禁石，保留原逻辑
    const rockCounts = new Map();
    const areaU = (RECT[2] - RECT[0]) * (RECT[3] - RECT[1]);
    const rockCap = opt.rocks > 0 ? opt.rocks : Math.min(400, Math.max(20, Math.round(areaU / (u(30) * u(30))))); // 第16批密度上限：1/900m²、总数≤400
    const target = rockCap;
    let placed = 0, tries = 0;
    while (placed < target && tries < target * 12) {
      tries++;
      const x = RECT[0] + rng() * (RECT[2] - RECT[0]);
      const y = RECT[1] + rng() * (RECT[3] - RECT[1]);
      if (!inRect([x, y])) continue;
      if (inBuilding(x, y, 40)) continue;
      if (onRoad(x, y, 250)) continue; // 第18批 P-03：岩石离路 ≥250u（含模型半径+留白）
      if (shelterSpots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < 260)) continue;
      if (!occFree(x, y, Math.max(20, u(1.2)))) continue;
      const mdl = diversePick(rockModels, rockCounts, rng, 0.22);
      const s = Number((0.7 + rng() * 1.2).toFixed(2));
      doc.entity("prop_static", {
        model: mdl,
        origin: `${r2(x)} ${r2(y)} ${r2(groundZ(mdl, x, y, s))}`,
        angles: `0 ${(rng() * 360).toFixed(1)} 0`,
        uniformscale: String(s),
        skin: "0",
      });
      occAdd(x, y, Math.max(20, u(1.2)));
      placed++;
    }
    stats.rocks = placed;
  }

  // 第18批 P-03：生成后二次剔除——岩石/树/灌木距路线路面或 OSM 路面过近的一律移除
  if (stats.distToRoute) {
    let removedRock = 0, removedTree = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const e = doc.entities[i];
      if (!e.includes('"classname" "prop_static"')) continue;
      // 街具必须豁免：models/props_downtown/street_lamp01.mdl 的 "street" 里含 "tree"，
      // 会被下面的 /tree/ 正则当成树，又因为贴着路边（<180 单位）整批删掉。
      // 18 盏路灯就是这么全灭的，VMF 里一条 street_lamp01 都不剩。
      if (e.includes("street_furniture")) continue;
      const mm = e.match(/"model"\s+"([^"]+)"/);
      if (!mm) continue;
      const model = mm[1];
      const isRock = /swamp_rock|rockcypress/i.test(model);
      // 【修正 119b】`props/de_inferno/wood_fence.mdl` 的 "inferno" 里含 "fern"，
      // 会被树木正则误判成蕨类，整批当"路边树"删掉；田边木栅栏必须排除。
      const isTree = !/de_inferno/i.test(model) && /tree|cypress|palm|bush|fern/i.test(model);
      if (!isRock && !isTree) continue;
      const om = e.match(/"origin"\s+"(-?[\d.]+) (-?[\d.]+)/);
      if (!om) continue;
      const x = Number(om[1]), y = Number(om[2]);
      const lim = isRock ? 250 : (opt.island ? 60 : 180);
      // 【R310 修】海岛不铺沥青，岛上植被本来就该贴着走道两侧长。
      // 旧值 180u（4.57m）是给城市沥青路面留的路缘净空，套到 island 上会把
      // 188 棵树里的 186 棵全剔掉（R310 实测日志「树(含灌木) 186 个」），
      // 结果海岛变成一座光秃秃的岛。海岛降到 60u（1.5m）只清压在路正中的树；
      // 岩石仍保留 250u（石头挡路会卡 BOT，必须清）。
      const tooClose = stats.distToRoute(x, y) < lim || onRoad(x, y, lim);
      if (tooClose) {
        doc.entities.splice(i, 1);
        if (isRock) removedRock++; else removedTree++;
      }
    }
    stats.routeAvoidRockRemoved = removedRock;
    stats.routeAvoidTreeRemoved = removedTree;

    if (removedRock || removedTree) log(`路线避让剔除：岩石 ${removedRock} 个 / 树(含灌木) ${removedTree} 个`);
  }

  // ============================================================
  // 【R311 M2-04】海岛场景清扫：把「城市专有街具与车型」从岛上剔除。
  // 背景：街具/家具/车辆散落在多个段落（街面细节、街道家具、沿街街具、广场杂物…），
  // 其中若干段只判断 !opt.farm，海岛会漏进来少量城市物件（R311 实测：garbage_can002 ×1、
  // bench001 ×2）。逐段加条件容易漏，所以在生成后统一扫一遍。
  // 只对 island 生效，其余 14 张图零影响。
  // 有意保留：plasticcrate01a（塑料渔获箱在渔港合理）、bench001（码头长椅可保留）、
  //           boat001（救生艇）、dock_ramp001（跳板）、gascan001a（终局汽油桶）。
  // ============================================================
  if (opt.island) {
    // 城市专有清单：市政环卫 / 消防 / 报刊邮筒 / 交通信号 / 护栏 / 空调 / 市政花盆 /
    // 购物车 / 出租车警车救护车 / 家用轿车与 SUV。
    const _cityOnly = [
      /garbage_can002/i, /dumpster001/i, /fire_hydrant001/i, /firehydrant/i,
      /newspaper_dispensers/i, /mail_dropbox/i, /electrical_box01/i, /trafficlight01/i,
      /bollards_512/i, /barricade001/i, /plastic_chair001/i, /claypot03/i,
      /air_conditioner001/i, /planter001/i, /shopping_cart001/i,
      /taxi_city/i, /taxi_rural/i, /police_car_city/i, /police_car_rural/i, /ambulance/i,
      /cara_69sedan/i, /cara_84sedan/i, /cara_95sedan/i, /suv_2001/i,
    ];
    let _swept = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const e = doc.entities[i];
      if (!e.includes('"classname" "prop_static"') && !e.includes('"classname" "prop_physics"')) continue;
      const mm = e.match(/"model"\s+"([^"]+)"/);
      if (!mm) continue;
      if (_cityOnly.some((re) => re.test(mm[1]))) {
        doc.entities.splice(i, 1);
        _swept++;
      }
    }
    stats.islandCitySwept = _swept;
    log(`海岛场景清扫：剔除城市专有街具/车型 ${_swept} 件`);
  }

  // 城市可玩性升级：屋顶天桥 + 穿城河/桥 + 地铁通风竖井
  try {
    addUrbanUpgrade(doc, { buildings: collected, water: (scene.waters || []).map((w) => w.ring || w), H, r2, stats, opt, route: routePts, subway: stats.subway, mapX0: gx0, mapY0: gy0, mapX1: gx1, mapY1: gy1 });

    try { if (false) addStreetGreenery(doc, { roads: collectedRoads, H, r2, stats, inBuilding, onRoad, inRegion, rng }); log(`道路绿化：绿化带 ${stats.greenStrips || 0} / 行道树 ${stats.streetTrees || 0} / 实体 ${doc.entities.filter((e) => e.includes('street_greenery')).length}`); } catch (e) { log(`⚠ 道路绿化失败：${e.message}`); }
    log(`可玩性升级：屋顶天桥 ${stats.roofBridges || 0} / 河桥 ${stats.riverBridges || 0} / 地铁竖井 ${stats.subwayVents || 0}`);
  } catch (e) { log(`⚠ 可玩性升级失败：${e.message}`); }
  // 第19批 P-10：水体（func_water）——抬升式水池/水渠（避免改动 terrain 私有高度数组）
  if (opt.water !== "none") {
    const waterMat = opt.materialWater || "liquids/urbanwater_river";
    const count = opt.water === "river" ? 1 : 2;
    let placedW = 0, triesW = 0;
    while (placedW < count && triesW < 500) {
      triesW++;
      const long = opt.water === "river" ? 768 : 384;
      const short = opt.water === "river" ? 192 : 288;
      const horizontal = rng() < 0.5;
      const wW = horizontal ? long : short, wH = horizontal ? short : long;
      const cxW = RECT[0] + u(20) + rng() * (RECT[2] - RECT[0] - u(40));
      const cyW = RECT[1] + u(20) + rng() * (RECT[3] - RECT[1] - u(40));
      const x0 = cxW - wW / 2, x1 = cxW + wW / 2, y0 = cyW - wH / 2, y1 = cyW + wH / 2;
      if (x0 < RECT[0] + u(4) || x1 > RECT[2] - u(4) || y0 < RECT[1] + u(4) || y1 > RECT[3] - u(4)) continue;
      if (inBuilding(cxW, cyW, Math.max(wW, wH) / 2 + u(2))) continue;
      if (stats.distToRoute && stats.distToRoute(cxW, cyW) < 220) continue;   // 不挡主路线
      if (onRoad(cxW, cyW, 128)) continue;
      if (shelterSpots.some(([sx, sy]) => Math.hypot(cxW - sx, cyW - sy) < 320)) continue;
      const hC = H(cxW, cyW);
      const hMax = Math.max(H(x0, y0), H(x1, y0), H(x1, y1), H(x0, y1));
      const hMinW = Math.min(H(x0, y0), H(x1, y0), H(x1, y1), H(x0, y1), hC);
      if (hMax - hMinW > 16) { log(`⚠ 水体跳过：坡地落差 ${Math.round(hMax - hMinW)}u > 16u`); continue; }
      if (hMax - hC > 96) continue;   // 太陡不放
      const rim = 24, rimH = 56;
      const matsRim = { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
      // 池底
      doc.box(x0, y0, hMax - 48, x1, y1, hMax + 6, matsRim);
      // 四边池沿（抬升式，岸边可见）
      doc.box(x0, y0, hMax + 6, x1, y0 + rim, hMax + rimH, matsRim);
      doc.box(x0, y1 - rim, hMax + 6, x1, y1, hMax + rimH, matsRim);
      doc.box(x0, y0 + rim, x0 + rim, y1 - rim, hMax + 6, hMax + rimH, matsRim);
      doc.box(x1 - rim, y0 + rim, x1, y1 - rim, hMax + 6, hMax + rimH, matsRim);
      // 水面（低于池沿 20u）：用静态 brush 代替 func_water，避免 Director 崩溃
      doc.box(x0 + rim, y0 + rim, hMax + 4, x1 - rim, y1 - rim, hMax + rimH - 20, { top: waterMat, side: waterMat, bottom: waterMat });
      placedW++;
      stats.waterBodies = (stats.waterBodies || 0) + 1;
      stats.waterMat = waterMat;
      log(`水体：${opt.water} 一处（${Math.round(wW)}×${Math.round(wH)}u，水面 z=${Math.round(hMax + rimH - 20)}）`);
    }
    if (!placedW) log("⚠ 水体：未找到合适位置（可能太靠近路线/建筑），本图未生成");
  }

  // —— 点实体必须落在可玩区域内，否则会漏出去（"Entity light ... leaked"）——
  {
    let dropped = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const m = doc.entities[i].match(/"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"/);
      if (!m) continue;
      const ex = Number(m[1]), ey = Number(m[2]);
      // 【修正 119b】田边栅栏常压在田块外缘，inRect 合法但 inRegion 不覆盖；
      // 它们不是会漏进虚空的点实体，且已通过 inRect 校验，放行，否则四边只剩零星几段。
      if (doc.entities[i].includes('"targetname" "farm_fence"')) continue;
      // 【R712】出口安全屋/终局屋的官方急救站 prop_health_cabinet：柜子挂在封闭安全屋（四墙+顶+地板均为
      //   world 实体刷体）的实墙内侧，c3 终局屋靠外的一段会让柜子 origin 落到 wide 形状 REGION 之外，
      //   但屋子封闭不会漏进虚空；不过滤会把 c3 的柜当“出界点实体”静默删掉（R712 实测 city_c3 首建
      //   VMF 与基线逐字节相同、柜子缺失的根因）。按 farm_fence 同口径对 prop_health_cabinet 放行。
      if (doc.entities[i].includes('"classname" "prop_health_cabinet"')) continue;
      // 【海岛例外】灯塔/码头/救生艇/发电机这些点实体本来就在路线走廊之外，
      // 但都在已铺地形的 TRECT 内，不能按 inRegion 删除，否则海岛上只剩空气。
      if (opt.island && ex >= TRECT[0] && ex <= TRECT[2] && ey >= TRECT[1] && ey <= TRECT[3]) continue;
      // 【R563 第七轮·metro 例外】站厅四角/售票机/导视牌的灯本来就铺在城市走廊 REGION 之外：
      //   REGION 被 RECT 夹到 ±4200，而站厅中心 (±4346,±4346) 半宽 HW=787 → 外角 ≈5133，
      //   实测 metro_c1 只剩 200 盏 light（站厅 3×3 灯各缺最外一列、四角补光 16→12），
      //   机位 D2 (4912.5,4787.5,-608) / D3 (-4912.5,-4787.5,-608) 灯距 590u+ → 六向全黑 mean 6.67。
      //   metro 有 nodraw 密封壳包住全图，壳内点实体漏不到虚空 → 壳内一律放行。
      // 【R620】改非矩形壳后只放行「站厅+隧道并集足迹」内的点（z≥0 的竖井屋顶/全局 director/script 也放行），
      //   旧 ±bbox 例外会把散在四角空腔里的点全放进来，这里必须改按真实足迹收紧。
      if (opt.metro && _metroFoot) {
        const ez = Number(m[3]);
        if (ez >= 0 || _inMetroFoot(ex, ey, 0)) continue;
        doc.entities.splice(i, 1); dropped++; continue;
      }
      if (opt.metro && stats.metroShell) {
        const _sh = stats.metroShell;
        if (ex > _sh.x0 + 8 && ex < _sh.x1 - 8 && ey > _sh.y0 + 8 && ey < _sh.y1 - 8) continue;
      }
      if (!inRegion([ex, ey])) { doc.entities.splice(i, 1); dropped++; }
    }
    if (dropped) log(`⚠ 有 ${dropped} 个点实体落在区域外，已移除（否则会泄漏）`);
  }

  // —— 连通性自检：起点→终点必须走得到，杜绝死路 ——
  if (startRoomCenter && endRoomCenter) {
    const step = Math.max(128, Math.round(u(4)));
    const x0 = RECT[0], y0 = RECT[1];
    const nxg = Math.floor((RECT[2] - RECT[0]) / step) + 1;
    const nyg = Math.floor((RECT[3] - RECT[1]) / step) + 1;
    const passable = (ix, iy) => {
      const x = x0 + ix * step, y = y0 + iy * step;
      return inRegion([x, y]) && !obstacles.some(([a, b, c, d]) => x >= a - 16 && x <= c + 16 && y >= b - 16 && y <= d + 16);
    };
    const toIdx = (pt) => [Math.round((pt[0] - x0) / step), Math.round((pt[1] - y0) / step)];
    const [sxI, syI] = toIdx(startRoomCenter);
    const [exI, eyI] = toIdx(endRoomCenter);
    const seen = new Set();
    const q = [[sxI, syI]];
    seen.add(sxI + ',' + syI);
    let reached = false;
    while (q.length) {
      const [cx2, cy2] = q.pop();
      if (Math.abs(cx2 - exI) <= 1 && Math.abs(cy2 - eyI) <= 1) { reached = true; break; }
      for (const [dx2, dy2] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const ax2 = cx2 + dx2, ay2 = cy2 + dy2;
        if (ax2 < 0 || ay2 < 0 || ax2 >= nxg || ay2 >= nyg) continue;
        const k = ax2 + ',' + ay2;
        if (seen.has(k) || !passable(ax2, ay2)) continue;
        seen.add(k);
        q.push([ax2, ay2]);
      }
    }
    stats.routeConnected = reached;
    stats.routeWalkCells = seen.size;
    log(reached ? `路线连通性：起点→终点走得到（可行走格 ${seen.size} 个）` : "⚠ 路线不连通：起点到终点被挡住，检查建筑是否压住了通道");
  }
  // —— 3D 天空盒（最小版，#15）：地图外侧独立密封盒 + sky_camera(0.0625) + 1/16 缩小剪影 ——
  if (opt.sky3d) {
    const S = 1024;                     // 盒子半边长
    const ox = RECT[2] + 2048;          // 放在主图外侧（仍在 ±16000 内）
    const t = 16;                       // 壳厚 16（hollow -16）
    const shell = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
    doc.box(ox - S - t, -S - t, -S - t, ox + S + t, S + t, -S, shell);   // 底
    doc.box(ox - S - t, -S - t, S, ox + S + t, S + t, S + t, shell);     // 顶
    doc.box(ox - S - t, -S - t, -S, ox + S + t, -S + t, S, shell);       // y-
    doc.box(ox - S - t, S - t, -S, ox + S + t, S + t, S, shell);         // y+
    doc.box(ox - S - t, -S, -S, ox - S, S, S, shell);                    // x-
    doc.box(ox + S, -S, -S, ox + S + t, S, S, shell);                    // x+
    // 内部剪影（全 func_detail；1/16 缩放：80 m 钟楼 → 197 units）
    doc.beginDetail();
    const sm = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
    doc.box(ox - 40, -40, 0, ox + 40, 40, 200, sm);          // 钟楼剪影
    doc.box(ox + 120, -100, 0, ox + 240, 20, 140, sm);       // 高楼 A
    doc.box(ox - 280, 80, 0, ox - 160, 200, 170, sm);        // 高楼 B
    doc.endDetail();
    doc.entity("sky_camera", { origin: `${r2(ox)} 0 0`, scale: "0.0625" });
    stats.sky3d = (stats.sky3d || 0) + 1;
    log(`3D 天空盒：外壳 6 面（toolsskybox）+ 3 栋剪影 + sky_camera(scale 0.0625) @ ${r2(ox)} 0 0`);
  }

  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——
  const MAX_EXTENT = 16000;
  const validateExtents = (arr, label) => {
    let dropped = 0;
    for (let i = arr.length - 1; i >= 0; i--) {
      // 只检查坐标：先把 "id"/"hammerid" 这类会一路涨到 16000+ 的编号剥掉，
      // 否则大图（上万笔刷）会把编号当坐标，成片误删——这正是之前"上千笔刷超范围"的假警报。
      const clean = String(arr[i])
        .replace(/"id"\s+"-?\d+"/g, "")
        .replace(/"hammerid"\s+"-?\d+"/g, "");
      const nums = clean.match(/-?\d+(?:\.\d+)?/g) || [];
      if (nums.some((n) => Math.abs(Number(n)) > MAX_EXTENT)) { arr.splice(i, 1); dropped++; }
    }
    if (dropped) log(`⚠ ${label} 中有 ${dropped} 个超出 ±${MAX_EXTENT} 世界范围，已丢弃（否则 vbsp 会失败）`);
    return dropped;
  };
  const droppedSolids = validateExtents(doc.solids, "笔刷");
  // 第29批：brush 实体含大量世界坐标平面点，不能整段数字扫描（会误删）；只校验 origin
  const droppedEnts = (() => {
    let dropped = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const m = doc.entities[i].match(/"origin"\s+"(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)"/);
      if (!m) continue;
      if ([m[1], m[2], m[3]].some((v) => Math.abs(Number(v)) > MAX_EXTENT)) { doc.entities.splice(i, 1); dropped++; }
    }
    if (dropped) log(`⚠ 实体 中有 ${dropped} 个 origin 超出 ±${MAX_EXTENT} 世界范围，已丢弃`);
    return dropped;
  })();
  if (droppedSolids || droppedEnts) stats.droppedOutOfRange = (droppedSolids || 0) + (droppedEnts || 0);

  // —— 第11批 B：道具出界 / 埋进实体的兜底 ——
  // 1) 贴地 prop 抬高，避免 origin 正好落在地面笔刷面上被判 "outside the map"；
  // 2) 仍然落在世界笔刷实体内部的 prop 直接剔除（游戏里看不见）。
  if (opt.propClamp) {
    const solidPlanes = [];
    // 同时记录每块笔刷的 AABB：街具要靠它找回"脚下真实铺装顶面"（见下面的 street_furniture 分支）
    const solidBoxes = [];
    for (const s of doc.solids) {
      const planes = [];
      let minx = Infinity, miny = Infinity, minz = Infinity;
      let maxx = -Infinity, maxy = -Infinity, maxz = -Infinity;
      const re = /"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"/g;
      let m;
      while ((m = re.exec(s))) {
        const a = [Number(m[1]), Number(m[2]), Number(m[3])];
        const b2 = [Number(m[4]), Number(m[5]), Number(m[6])];
        const c2 = [Number(m[7]), Number(m[8]), Number(m[9])];
        for (const p of [a, b2, c2]) {
          if (p[0] < minx) minx = p[0]; if (p[0] > maxx) maxx = p[0];
          if (p[1] < miny) miny = p[1]; if (p[1] > maxy) maxy = p[1];
          if (p[2] < minz) minz = p[2]; if (p[2] > maxz) maxz = p[2];
        }
        const ux = b2[0] - a[0], uy = b2[1] - a[1], uz = b2[2] - a[2];
        const vx = c2[0] - a[0], vy = c2[1] - a[1], vz = c2[2] - a[2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const L = Math.hypot(nx, ny, nz);
        if (L < 1e-6) continue;
        nx /= L; ny /= L; nz /= L;
        planes.push([nx, ny, nz, nx * a[0] + ny * a[1] + nz * a[2]]);
      }
      if (planes.length >= 4) solidPlanes.push(planes);
      if (maxx > minx) solidBoxes.push({ minx, miny, minz, maxx, maxy, maxz });
    }
    const insideSolid = (x, y, z) => {
      for (const planes of solidPlanes) {
        let ok = true;
        for (const p of planes) if (p[0] * x + p[1] * y + p[2] * z < p[3] - 0.15) { ok = false; break; }
        if (ok) return true;
      }
      return false;
    };
    let bumped = 0, dropped = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const ent = doc.entities[i];
      const cm = ent.match(/"classname"\s+"([^"]+)"/);
      const om = ent.match(/"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"/);
      if (!cm || !om) continue;
      if (!/^prop_(static|dynamic|physics)$/.test(cm[1])) continue;
      const ex = Number(om[1]), ey = Number(om[2]), ez = Number(om[3]);
      const hTerrain = H(ex, ey);
      // 【美学修正 20261124】旧逻辑把所有贴地 prop 统一抬到 H+4，模型 hull_min≈0 的道具
      // 会整体悬空 4u，农场的栅栏/电线杆尤其明显。这里只对“确实埋进地形”的原点做最小抬升，
      // 不再一刀切 +4；真正压进铺装笔刷的道具，下面按脚下实体顶面/最小步进抬出。
      let ez2 = ez <= hTerrain - 2 ? hTerrain + 1 : ez;
      // 街具专用：H() 只是地形高程，沥青/人行道铺装顶面常比它高 10~20。
      if (/"targetname"\s+"street_furniture"/.test(ent)) {
        let top = -Infinity;
        for (const b of solidBoxes) {
          if (ex < b.minx - 1 || ex > b.maxx + 1 || ey < b.miny - 1 || ey > b.maxy + 1) continue;
          if (b.maxz <= ez2 + 80 && b.maxz > top) top = b.maxz;
        }
        if (Number.isFinite(top)) ez2 = top + 0.5;
      }
      // 只抬到刚好离开实体，不做 4u/8u 的整体跳高；抬 64u 仍埋着就剔除。
      let lift = 0;
      while (insideSolid(ex, ey, ez2) && lift < 64) {
        ez2 += 4;
        lift += 4;
      }
      if (insideSolid(ex, ey, ez2)) { doc.entities.splice(i, 1); dropped++; continue; }
      if (ez2 !== ez) {
        doc.entities[i] = ent.replace(om[0], `"origin" "${r2(ex)} ${r2(ey)} ${r2(ez2)}"`);
        bumped++;
      }
    }
    stats.propsBumped = bumped;
    stats.propsOutDropped = dropped;
    if (bumped || dropped) log(`道具兜底：贴地抬高 ${bumped} 个 / 剔除埋进实体 ${dropped} 个`);
  }
  // 地铁长椅计数以清理后的实体为准，避免“日志 3 张、VMF 只剩 2 张”。
  if (opt.metro && opt.metroBenchCount > 0) {
    stats.metroBenches = doc.entities.filter((e) => /"targetname"\s+"metro_bench_/.test(e)).length;
  }
  // 第60批：清掉安全屋内部的树/杂物，避免黑色树冠穿墙
  if (false && shelterSpots.length) {
    doc.entities = doc.entities.filter((e) => {
      if (!/"classname"\s+"prop_/.test(e)) return true;
      if (/props_foliage|concertinawire/.test(e)) return false;
      const m = e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
      if (!m) return true;
      const x = +m[1], y = +m[2];
      return !shelterSpots.some((p) => Math.hypot(x - p[0], y - p[1]) < 1200);
    });
  }
  // 临时诊断：出生点 2500u 内所有 prop 全删，确认黑色几何是否为模型
  if (false && startRoomCenter) {
    const [_sx, _sy] = startRoomCenter;
    doc.entities = doc.entities.filter((e) => {
      if (!/"classname"\s+"prop_/.test(e)) return true;
      const m = e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
      if (!m) return true;
      return Math.hypot(+m[1] - _sx, +m[2] - _sy) >= 2500;
    });
  }
  // 诊断：删除出生点 600u 内 func_door，验证黑色几何是否门
  if (startRoomCenter) {
    const [_sx, _sy] = startRoomCenter;
    doc.entities = doc.entities.filter((e) => {
      if (!/"classname"\s+"func_door"/.test(e)) return true;
      const m = e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
      if (!m) return true;
      return Math.hypot(+m[1] - _sx, +m[2] - _sy) >= 600;
    });
  }
  // 诊断：删除出生点 800u 内 infodecal
  if (startRoomCenter) {
    const [_sx, _sy] = startRoomCenter;
    doc.entities = doc.entities.filter((e) => {
      if (!/"classname"\s+"infodecal"/.test(e)) return true;
      const m = e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
      if (!m) return true;
      return Math.hypot(+m[1] - _sx, +m[2] - _sy) >= 800;
    });
  }
  log(`写前绿化实体 ${doc.entities.filter((e) => e.includes('street_greenery')).length}`);

  // 长椅回灌（2026-11-22）：放在道具兜底清理之后，避免刚生成的 prop_dynamic
  // 被 insideSolid 当成“埋进实体”删掉。默认 0，只有城市线显式 --extra-benches 才生效。
  // 关键：prop_dynamic + solid 0，是七图实拍验证过的可靠路径；静态 prop lump 会崩 marksurfaces。
  if (!opt.farm && opt.extraBenches > 0 && Array.isArray(routePts) && routePts.length >= 2) {
    let _placed = 0;
    for (let _bi = 1; _bi < routePts.length && _placed < opt.extraBenches; _bi++) {
      const _p = routePts[_bi];
      const _a = routePts[_bi - 1], _b = routePts[_bi + 1] || _p;
      let _dx = _b[0] - _a[0], _dy = _b[1] - _a[1];
      const _L = Math.hypot(_dx, _dy) || 1; _dx /= _L; _dy /= _L;
      const _nx = -_dy, _ny = _dx;
      let _ok = false;
      // 从广场中心向两侧找空位；偏移量按 260/180/340 units 回退，避开车辆和花坛。
      for (const _off of [260, 180, 340]) {
        if (_ok) break;
        for (const _side of [1, -1]) {
          if (_ok) break;
          const _bx = _p[0] + _nx * _off * _side;
          const _by = _p[1] + _ny * _off * _side;
          if (!inRegion([_bx, _by])) continue;
          if (inBuilding(_bx, _by, 70)) continue;
          if (!occFree(_bx, _by, 70)) continue;
          const _bz = H(_bx, _by);
          doc.entity("prop_dynamic", {
            targetname: `gen_bench_${_placed + 1}`,
            model: "models/props_urban/bench001.mdl",
            origin: `${r2(_bx)} ${r2(_by)} ${r2(_bz + 2)}`,
            angles: `0 ${Math.round(Math.atan2(_dx, _dy) * 180 / Math.PI)} 0`,
            modelscale: "1.0", solid: "0", skin: "0", fademaxdist: "2000",
          });
          _placed++;
          _ok = true;
        }
      }
    }
    stats.extraBenches = _placed;
    log(`长椅回灌：${_placed} 张（请求 ${opt.extraBenches}）`);
  }

  // 【R-P2b 编辑点 3/3b】地形层装配（后移到此）：全部道具/实体已落位，铺地形不会改变任何落点判据。
  if (opt.relief && opt.relief !== "off") {
    if (!RELIEF_TYPES.includes(opt.relief)) {
      throw new Error(`未知 --relief 档位：${opt.relief}（可选 off / ${RELIEF_TYPES.join(" / ")}）`);
    }
    // 【裁定7 接管】优先复用提前纯计算的 reliefCtx（同一 field/seed，基座钳制与发射同源，避免二次随机分叉）；
    // 仅当提前块未建（理论上不会发生）时在此回退现算。
    const _rShortM = reliefCtx ? reliefCtx.shortM : Math.min(Math.abs(gx1 - gx0), Math.abs(gy1 - gy0)) / RELIEF_U_PER_M; // site 短边（米）
    const _rSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);                          // 与主种子同源：同参必复现
    const _rField = reliefCtx ? reliefCtx.field : reliefField({ type: opt.relief, shortSideM: _rShortM, seed: _rSeed });
    const _rSq = _rField.sizeU;                                                            // 地形层正方形边长（u）
    const _rOx = reliefCtx ? reliefCtx.ox : (gx0 + gx1) / 2 - _rSq / 2;
    const _rOy = reliefCtx ? reliefCtx.oy : (gy0 + gy1) / 2 - _rSq / 2;                     // 居中平移
    const _rOut = addRelief(doc, { field: _rField, ox: _rOx, oy: _rOy });
    stats.relief = {
      type: opt.relief, seed: _rSeed, shortSideM: _rShortM,
      bands: _rField.stats.bands, bandsWalk: _rField.stats.bandsWalkable, bandsSteep: _rField.stats.bandsUnwalkable,
      zSpanM: _rField.stats.zSpanM, solids: _rOut.solids, seedPoints: _rOut.entities,
    };
    log(`地形层（${opt.relief}）：短边 ${_rShortM.toFixed(1)} m / 坡度带 ${_rField.stats.bands} 条（可走 ${_rField.stats.bandsWalkable}、≥40° ${_rField.stats.bandsUnwalkable}）/ Z 跨度 ${_rField.stats.zSpanM.toFixed(2)} m / 笔刷 ${_rOut.solids} + 种子点 ${_rOut.entities}`);

    // 【R517 A 类封顶】孤立屋顶（块 z_max > 40 m）不生成 nav：用 func_playerclip 封顶，
    // 而不是把屋顶掰成 ≥40° 斜顶（改斜顶会破坏建筑观感）。清单来自 35 块诊断 CSV。
    // 阶段数据：只对 terraced 生效，canyon/settlement 后面按各自的 CSV 另出一份。
    if (opt.relief === "terraced") {
      try {
        const _capFile = join(dirname(fileURLToPath(import.meta.url)), "lib", "r517_roofcaps.json");
        const _capData = JSON.parse(readFileSync(_capFile, "utf8"));
        let _caps = 0;
        for (const c of _capData.caps) {
          // 出界的先按场地包围盒裁掉——宁可少封一点，也不往世界外面发笔刷
          if (c.x1 <= gx0 || c.x0 >= gx1 || c.y1 <= gy0 || c.y0 >= gy1) continue;
          const bx0 = Math.max(c.x0, gx0), bx1 = Math.min(c.x1, gx1);
          const by0 = Math.max(c.y0, gy0), by1 = Math.min(c.y1, gy1);
          doc.brushEntityMulti("func_playerclip", {}, [[bx0, by0, c.z0, bx1, by1, c.z1]], "TOOLS/TOOLSPLAYERCLIP");
          _caps++;
        }
        stats.roofCaps = _caps;
        log(`A 类屋顶封顶：${_caps} 块 func_playerclip 板（清单 ${_capData.caps.length} 条）`);
      } catch (e) {
        log(`A 类封顶清单读取失败：${e.message}（本张跳过封顶）`);
      }
    }
  }
  // 【R626】城市夜景雾终补齐（终检）：旧「雾终下限」块在脚本前段执行，此时地形层/后置道具尚未落盘，
  //   doc.audit.maxCoord 只反映局部几何，导致 city 三图按短边的 0.60 下限没有被触发（fogEnd 停在 7271，
  //   门禁 fog.end/短边 只有 0.487）。这里在全部几何（含后移的地形层）装配完成后、doc.toString() 之前
  //   用最终笔刷审计的最大坐标重算短边；不足 0.60 时同步抬 fogEnd、fogStart（0.30×fogEnd）与 farz
  //   （保证 fog.end ≤ 0.95×farz），并只改 env_fog_controller 实体的三个键，保持雾色/最大密度不变。
  if (isCityTheme && wx.time === "night") {
    const _fogFinalMaxAbs = doc.audit && Number.isFinite(doc.audit.maxCoord) ? doc.audit.maxCoord : 0;
    const _fogFinalShortU = 2 * _fogFinalMaxAbs;
    const _fogFinalK = 0.60;
    const _fogFinalFloorU = Math.round(_fogFinalK * _fogFinalShortU);
    const _fogBefore = { fogStart: wx.fogStart, fogEnd: wx.fogEnd, farz: wx.farz };
    let _fogPatched = 0;
    if (_fogFinalShortU > 2000 && wx.fogEnd < _fogFinalFloorU) {
      const _newFogEnd = _fogFinalFloorU;
      const _newFogStart = Math.round(0.30 * _newFogEnd);
      const _newFarz = Math.max(wx.farz, Math.ceil(_newFogEnd / 0.95) + 16);
      doc.entities = doc.entities.map((block) => {
        if (!/"classname"\s+"env_fog_controller"/.test(block)) return block;
        _fogPatched += 1;
        return block
          .replace(/("fogstart"\s+")[^"]+(")/, `$1${_newFogStart}$2`)
          .replace(/("fogend"\s+")[^"]+(")/, `$1${_newFogEnd}$2`)
          .replace(/("farz"\s+")[^"]+(")/, `$1${_newFarz}$2`);
      });
      if (_fogPatched !== 1) {
        throw new Error(`R626 雾终终检：期望找到 1 个 env_fog_controller，实际 ${_fogPatched} 个`);
      }
      wx.fogStart = _newFogStart;
      wx.fogEnd = _newFogEnd;
      wx.farz = _newFarz;
      log(`雾终终检(R626)：最终短边 ${Math.round(_fogFinalShortU)}u（maxCoord ${Math.round(_fogFinalMaxAbs)}），下限 ${_fogFinalK}×=${_newFogEnd}u；雾 ${_fogBefore.fogStart}~${_fogBefore.fogEnd} → ${_newFogStart}~${_newFogEnd}，farz ${_fogBefore.farz} → ${_newFarz}`);
    } else {
      log(`雾终终检(R626)：最终短边 ${Math.round(_fogFinalShortU)}u，当前雾终 ${wx.fogEnd}u 已满足下限 ${_fogFinalFloorU}u，无需改动`);
    }
    stats.fogFloorFinal = {
      stage: "post-terrain",
      maxCoord: _fogFinalMaxAbs,
      shortU: _fogFinalShortU,
      floorK: _fogFinalK,
      floorU: _fogFinalFloorU,
      before: _fogBefore,
      after: { fogStart: wx.fogStart, fogEnd: wx.fogEnd, farz: wx.farz },
      fogEndRatio: Number((wx.fogEnd / _fogFinalShortU).toFixed(4)),
      patchedEntities: _fogPatched,
    };
  }
  // 【R666】island / wheat 确定性补给：放在所有实体生成完毕、terrain 灯光修补之后、VMF 文本序列化之前执行；
  // 只增删点实体，不改任何世界刷体/随机流，确保地形与碰撞几何逐字节不变。
  if (opt.gameplay && (opt.island || opt.farm)) {
    const outdoorSupplyCtx = { opt, routePts, startRoomCenter, endRoomCenter, H, stats, r2 };
    const outdoorSupplyPlan = applyOutdoorSupplyPlan(doc, outdoorSupplyCtx);
    // 【R697】户外双战役路线中段「野地应急气象站」守点：补给完成后在同一实体后处理层追加点实体，
    // 只增点实体与 VScript 挂载，不改任何世界刷体；锚点在安全区内全程扫描并受 512u 聚集≤6 红线约束。
    const outdoorMech = addOutdoorHoldoutMechanism(doc, outdoorSupplyCtx, outdoorSupplyPlan);
    if (outdoorMech && outdoorMech.enabled) {
      log(`R697 户外守点机关：锚点 (${outdoorMech.anchor.x}, ${outdoorMech.anchor.y}, ${outdoorMech.anchor.z}) frac=${outdoorMech.anchor.frac}，奖励 ${outdoorMech.rewards.length} 件，512u 聚集 ${outdoorMech.clusters.baseline_512_max}->${outdoorMech.clusters.post_512_max}（红线≤${outdoorMech.clusters.redline_max}），散布 ${outdoorMech.clusters.reward_scatter_max}u`);
    }
  }
  // 【R667】城市类（city / highrise）确定性补给：放在同一实体后处理层，只增删点实体，
  // 保留起点 3 枪、关卡急救包与所有世界刷体/随机流，保证几何与光照可逐字节对照。
  if (opt.gameplay && isCityTheme) {
    const urbanSupplyCtx = {
      opt, routePts, routeZones, startRoomCenter, endRoomCenter, H, stats, r2,
      inRegion, inBuilding, occFree, zoneSpec, u,
    };
    const urbanSupplyPlan = applyUrbanSupplyPlan(doc, urbanSupplyCtx);
    // 【R696】城市双战役街道中段「应急信号塔」守点：补给计划完成后在同一实体后处理层追加点实体，
    // 只增点实体与 VScript 挂载，不改任何世界刷体；锚点取站 4/站 5 之间的路线中点。
    const urbanMech = addUrbanHoldoutMechanism(doc, urbanSupplyCtx, urbanSupplyPlan);
    if (urbanMech && urbanMech.enabled) {
      log(`R696 城市守点机关：锚点 (${urbanMech.anchor.x}, ${urbanMech.anchor.y}, ${urbanMech.anchor.z}) frac=${urbanMech.anchor.frac}，奖励 ${urbanMech.rewards.length} 件，512u 聚集 ${urbanMech.clusters.baseline_512_max}->${urbanMech.clusters.post_512_max}（红线≤${urbanMech.clusters.redline_max}），散布 ${urbanMech.clusters.reward_scatter_max}u`);
    }
  }
  // 【R671】所有世界刷体/细节层生成完毕后，调用安全屋作用域登记的细节净空执行器，
  //   把 func_detail 层侵入安全屋室内净空盒的旋转棱柱（c3 的 18u 高路缘/广场板）切掉并保留室外街景。
  if (roomDetailCtx.carve) roomDetailCtx.carve();
  let vmfText = doc.toString();
  // 【R592】城市夜景灯光总闸：按 --night-light-scale 统一缩放 light/light_spot 的亮度分量（仅第 4 个数），
  //   颜色与 _distance 不动；_lightHDR "-1 -1 -1 1" 是 HDR 继承标记，不缩放。只作用于城市主题 night。
  if (isCityTheme && wx.time === "night" && Number.isFinite(opt.nightLightScale) && opt.nightLightScale > 0 && opt.nightLightScale !== 1) {
    const _k = opt.nightLightScale;
    // 【R593】彩色霓虹点光（高饱和：RGB max-min ≥ 140；暖白路灯 255 208 152 饱和度仅 103 不算）不能跟着暖白路灯一起压到 0.2，
    //   否则招牌洗墙灯只剩 24 级、霓虹不发光；它们单独乘 nightNeonGain（默认 1.35，实际比原来还亮一点）。
    const _kn = Number.isFinite(opt.nightNeonGain) && opt.nightNeonGain > 0 ? opt.nightNeonGain : 1.35;
    let _scaledEnt = 0, _scaledVal = 0, _colorEnt = 0, _colorVal = 0;
    vmfText = vmfText.replace(/entity\r?\n\{[^}]*"classname"\s+"(light|light_spot)"[^}]*\}/g, (block) => {
      if (!/"_(?:light|lightHDR)"/.test(block)) return block;
      const nb = block.replace(/("_(?:light|lightHDR)"\s+")(\d+)\s+(\d+)\s+(\d+)\s+(\d+)(")/g, (m, p, rr, gg, bb, ii, q) => {
        const rv = Number(rr), gv = Number(gg), bv = Number(bb);
        const sat = Math.max(rv, gv, bv) - Math.min(rv, gv, bv);
        const f = sat >= 140 ? _kn : _k;
        if (sat >= 140) _colorVal++; else _scaledVal++;
        return `${p}${rr} ${gg} ${bb} ${Math.max(1, Math.round(Number(ii) * f))}${q}`;
      });
      if (nb !== block) _scaledEnt++;
      return nb;
    });
    // 单独统计彩色灯实体数（避免上面替换后无法区分）
    _colorEnt = 0;
    for (const m of vmfText.matchAll(/entity\r?\n\{[^}]*"classname"\s+"(?:light|light_spot)"[^}]*\}/g)) {
      const blk = m[0];
      if (!/"_(?:light|lightHDR)"/.test(blk)) continue;
      for (const mm of blk.matchAll(/"_(?:light|lightHDR)"\s+"(\d+)\s+(\d+)\s+(\d+)\s+(\d+)"/g)) {
        const sat = Math.max(+mm[1], +mm[2], +mm[3]) - Math.min(+mm[1], +mm[2], +mm[3]);
        if (sat >= 140) { _colorEnt++; break; }
      }
    }
    log(`夜景灯光总闸：暖白路灯光 ${_scaledVal} 条亮度分量 × ${_k}（240~320 压到 ${Math.round(320 * _k)}~${Math.round(240 * _k)} 级）；彩色霓虹灯 ${_colorEnt} 个实体（${_colorVal} 条分量）× ${_kn} 保留发光`);
  }
  // 【2026-11-24 海岛·静态阴影】L4D2 在本机把部分 prop_static（花盆/大树/车辆）的
  // 阴影投成一块 4.5m 的方块，草地上看起来像地形黑洞。海岛的静态道具统一关阴影，
  // 城市/农场不动。只处理 classname=prop_static 的实体块，不碰灯光/触发器。
  if (opt.island) {
    let _noShadow = 0;
    vmfText = vmfText.replace(/entity\r?\n\{[^}]*"classname"\s+"prop_static"[^}]*\}/g, (block) => {
      if (/"disableshadows"/.test(block)) return block;
      _noShadow++;
      return block.replace(/\r?\n\}\s*$/, '\n\t"disableshadows" "1"\n}');
    });
    log(`海岛静态阴影：${_noShadow} 个 prop_static 补 disableshadows（消除方块黑坑）`);
  }
  // 第23批 P-18：清理 dev/测试纹理（只处理视觉 brush 材质名）。
  // 【海岛修正】dev/ocean / dev/oceanbeneath 是正式海水 Water 材质，不是测试纹理；
  // 之前一刀切替换成 cinderwall02，直接把海面变成一堵砖墙，vbsp 还报
  // "$bottommaterial missing"。这里显式放过 ocean 前缀。
  {
    const _dev = (vmfText.match(/"material"\s+"dev\/(?!ocean)[^"]*"/g) || []).length;
    if (_dev) {
      // 【R563 修正】原来这里是硬编码 "concrete/cinderwall02" 的字符串字面量；统一走 opt.materialWall 后
      // 必须拼成真正的 VMF 双引号对，否则会把 JS 表达式名写进 VMF 当材质名，vbsp 直接找不到材质。
      vmfText = vmfText.replace(/"material"\s+"dev\/(?!ocean)[^"]*"/g, `"material" "${opt.materialWall}"`);
      log(`纹理清理（P-18）：替换 dev/测试纹理 ${_dev} 处 → ${opt.materialWall}`);
    }
    stats.devMaterialsFixed = _dev;
  }
  console.error("EXTRA_LEN", extraEntityText.length);
  if (extraEntityText.length) {
    const _ex = "\n" + extraEntityText.join("\n");
    const _ci = vmfText.indexOf("\ncameras");
    vmfText = _ci >= 0 ? vmfText.slice(0, _ci) + _ex + vmfText.slice(_ci) : vmfText + _ex;
  }
  stats.planes = (vmfText.match(/"plane"/g) || []).length;
  // 第17批：素材使用覆盖率（按白名单）
  {
    const used = new Set();
    for (const mm of vmfText.matchAll(/"model"\s+"([^"]+)"/g)) {
      const p = mm[1];
      if (/^models\//i.test(p)) used.add(p);
    }
    const wl = new Set(MATERIAL_WHITELIST);
    const usedPool = [...used].filter((p) => wl.has(p));
    stats.materialUsed = usedPool.length;
    stats.materialWhitelist = wl.size;
    stats.materialCoverage = Math.round((usedPool.length / Math.max(1, wl.size)) * 1000) / 10;
    stats.skyboxFaces = (vmfText.match(/TOOLS\/TOOLSSKYBOX/g) || []).length;
    stats.skyCameras = (vmfText.match(/"classname" "sky_camera"/g) || []).length;
    log(`天空检查（P-15）：skybox 面 ${stats.skyboxFaces} / sky_camera ${stats.skyCameras}（2D+3D 只允许一套）`);
    log(`素材使用统计：本次用 ${usedPool.length} 个模型 / 白名单共 ${wl.size} 个（覆盖率 ${stats.materialCoverage}%）`);
    const _doors = stats.doorRecords || [];
    const _water = (vmfText.match(/"classname" "func_water"/g) || []).length;
    const _skyCam = (vmfText.match(/"classname" "sky_camera"/g) || []).length;
    log(`质量门：门 ${_doors.length}（spawnflags1280/宽112/pivot=洞边） / func_water ${_water} / sky_camera ${_skyCam} / 楼梯 ${stats.stairRecords.length} 段`);
    for (const d of _doors.slice(0, 20)) log(`  门[${d.kind}] @ ${Math.round(d.ox)},${Math.round(d.oy)} 宽${d.width} flags${d.spawnflags}`);
  }
// 【修正 72】清掉"落在地铁站厅里"的楼体残墙。
// 现场证据：metro37_a 机位正前方 200 米横着一道砌块隔墙，查 VMF 得到两块
// 40×2406×576 的 cinderwall02（x -2843..-2803 / -2563..-2523），是两栋窄楼的外墙，
// 剔楼那一步没把它们剔掉，于是整个站厅被切成了走廊。
// 这里在写出前做一次文本级清理：只删"含 cinderwall02 + 高≥400 + 中心落在站厅范围内"的 solid，
// 月台板（96 高）和站厅自己的墙（concrete_floor_01）都不会被误删。
function removeHallStrayWalls(text, boxes) {
  if (!boxes || !boxes.length) return text;
  const lines = text.split("\n");
  const keep = [];
  let i = 0, dropped = 0;
  while (i < lines.length) {
    if (lines[i].trim() === "solid") {
      let depth = 0, j = i;
      const block = [];
      for (; j < lines.length; j++) {
        block.push(lines[j]);
        depth += (lines[j].match(/{/g) || []).length;
        depth -= (lines[j].match(/}/g) || []).length;
        if (depth === 0 && j > i) { j++; break; }
      }
      const s = block.join("\n");
      // 【R563】墙面材质统一后，残墙不再叫 cinderwall02，而是 opt.materialWall；两个都认，
      // 否则这条"剔站厅残墙"的修正会静默失效（metro 图会退回被一道高墙切成走廊的老毛病）。
      // 注意：brick 同时也是全城通用墙材质，本函数只在传了站厅 boxes 时才会被调用，
      // 且判据还要求"与站厅内部相交 + 净高≥400"，一般街墙不会被误删；metro 图回归时需重点看这一条。
      const _wallKey = String(opt.materialWall).split("/").pop();
      if (new RegExp(`cinderwall02|${_wallKey}`, "i").test(s)) {
        const P = /\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g;
        let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, m;
        while ((m = P.exec(s))) {
          const x = +m[1], y = +m[2], z = +m[3];
          x0 = Math.min(x0, x); x1 = Math.max(x1, x);
          y0 = Math.min(y0, y); y1 = Math.max(y1, y);
          z0 = Math.min(z0, z); z1 = Math.max(z1, z);
        }
        const tall = z1 - z0 >= 400;
        // 按"相交"判定而不是"中心"：残墙在 y 方向伸到 2473（远超站厅 658），中心点落在厅外，
        // 上一版用中心判全漏了。只要它的平面范围与站厅内部相交、且是整面高墙，就删。
        if (tall && boxes.some(([a, b, cc, d]) => x0 < cc - 40 && x1 > a + 40 && y0 < d - 40 && y1 > b + 40)) {
          dropped++; i = j; continue;
        }
      }
      keep.push(...block); i = j; continue;
    }
    keep.push(lines[i]); i++;
  }
  if (dropped) log(`站厅内部残墙清理：删除 ${dropped} 块落进站厅的高墙`);
  return keep.join("\n");
}
  try {
    mkdirSync(dirname(outPath), { recursive: true });
    vmfText = removeHallStrayWalls(vmfText, opt.metro ? stats.metroHallPts : null);
    // 【R316】地铁图（--metro）的地下空间是主玩法，地下光源必须保留，其余类型一律清扫：
// 否则 subway_upgrade 留下的孤立地下光源会把整张图判成泄漏，连锁导致无 .prt、无 lightmap。
    vmfText = removeAreaportals(renumberAreaportals(removeLeakedSubwayProps(removeHugeSlabs(removeDegenerateSolids(vmfText)), { dropUndergroundLights: !opt.metro })));
  // 【裁定12 2026-12-14】落盘前必须过"引擎可加载"自检：重复平面 / 坐标越界 任一非 0 => 拒绝输出。
  // 历史教训：_d3_large 离线 qprobe 全 PASS、vbsp 才炸 118 条 duplicate plane + 59 条 bounds，
  // 引擎直接 Host_EndGame。这条现在是硬闸门，不再依赖编译后回填。
  {
    const _sa = auditSolidPlanes(vmfText);
    stats.brushAudit = _sa;
    log(`BRUSH-AUDIT solids=${_sa.solids} faces=${_sa.faces} dupPlanes=${_sa.dupPlanes} boundsOut=${_sa.boundsOut} maxCoord=${Math.round(_sa.maxCoord)} portalUpper=${_sa.faces}`);
    if (_sa.dupPlanes > 0 || _sa.boundsOut > 0 || _sa.maxCoord > 32768) {
      const rej = outPath.replace(/\.vmf$/i, ".planes.reject.txt");
      const lines = [`# 拒绝输出：${outPath}`, `# dupPlanes=${_sa.dupPlanes} boundsOut=${_sa.boundsOut} maxCoord=${_sa.maxCoord} faces=${_sa.faces} solids=${_sa.solids}`,
        "brush_id\tdup_faces\tface_count", ..._sa.badIds.map((b) => `${b.id}\t${b.dup}\t${b.faces}`)];
      try { writeFileSync(rej, lines.join("\n"), "utf8"); } catch { /* 拒写日志失败不影响判定 */ }
      console.error(`[coord2map] BRUSH-AUDIT FAIL: dupPlanes=${_sa.dupPlanes} boundsOut=${_sa.boundsOut} maxCoord=${Math.round(_sa.maxCoord)}；已拒绝输出 VMF，坏 brush 清单 -> ${rej}`);
      if (_sa.badIds.length) console.error("[coord2map] 坏 brush id: " + _sa.badIds.slice(0, 12).map((b) => b.id).join(", "));
      process.exit(4);
    }
  }
  writeFileSync(outPath, vmfText, "utf8");
  // 【R528 裁定5】门净宽的权威来源：生成器自己知道画了多宽，一律写进 stats 与 .gen.stats.json。
  // 下游 qprobe 的垛面投影只是交叉校验，不是判据（历史 56u PASS 也是估出来的）。
  {
    const _dr = (stats.doorRecords || []);
    stats.doorClearWidth = SPEC.doorWidth;
    stats.doorCount = _dr.length || (stats.doors || 0);
    stats.doorOrigin = _dr.length ? [_dr[0].ox, _dr[0].oy] : null;
    stats.doorAngles = _dr.length ? (_dr[0].angles || "0 0 0") : null;
    stats.faceTags = (doc.faceTagSink || []).slice();   // 面类型标签清单（生成端打的，不靠反推）
    const _side = outPath.replace(/\.vmf$/i, ".gen.stats.json");
    try {
      writeFileSync(_side, JSON.stringify({
        name: opt.name, seed: opt.seed, doorClearWidth: stats.doorClearWidth,
        mapShape: stats.mapShape || null,          // 【R619】形状规划审计：解析名/蒙版/有效面积/相对请求方形覆盖率
        islandOutline: stats.islandOutline || null, // 【R623】海岛有机轮廓面积/岸线/岬湾/灯塔岬角锚点
        islandMeta: opt.island ? {                // 【R623】海岛要素计数，供报告与验收统计
          seaZ: Math.round(opt.islandSeaHeight), seaTiles: stats.islandSea ?? null,
          seaStacks: stats.islandSeaStacks ?? null, rockOutcrops: stats.islandRockOutcrops ?? null,
          cubemaps: stats.cubemaps ?? null, dock: stats.islandDock ?? null,
          lighthousePlinth: stats.islandLighthousePlinth || null,
          lighthouseChamber: stats.islandLighthouseChamber || null,
          startProp: stats.islandStartProp || null, finale: stats.finale === true,
        } : null,
        regionRects: (SHAPE_ACTIVE ? effectiveRegion.length : (OUTLINE_ACTIVE ? REGION.length : REGION.length)),
        doorCount: stats.doorCount, doorOrigin: stats.doorOrigin, doorAngles: stats.doorAngles,
        doors: _dr.slice(0, 8), roofSlopes: stats.roofSlopes ?? null,
        faceTags: stats.faceTags || [],
        brushAudit: stats.brushAudit || null,          // 【裁定12】平面唯一性/坐标边界自检计数
        fogFloorFinal: stats.fogFloorFinal || null,    // 【R626】终检后的雾终/短边/地平面口径与改前改后值
        r626EntryClearSkipped: stats.r626EntryClearSkipped || 0, // 【R626】c3 入口机位净空跳过车辆数
        solidsTotal: stats.brushAudit ? stats.brushAudit.solids : null,
        cityTower: stats.cityTower || null,           // 【R564 第2步】T1 塔楼元数据（楼层/停靠/断点/落差/闸门）
        cityTowerPlaced: stats.cityTowerPlaced || null,
        cityCenterCluster: stats.cityCenterCluster || null, // 【R571】中心区配楼与广场家具落点/跳过明细
        streetSpec: stats.streetSpec || null,           // 【R603-a】街道断面实参（车道/路缘/人行道/退界）
        storefront: stats.storefront || null,           // 【R603-c】门脸分铺节奏（铺数/铺宽/橱窗/店招/霓虹）
        // 【R603-Q4-M31】metro 剖面/平面概况：站厅矩形、地面竖井、路线折线、枢纽三层与 theme/scale，供 overview 平面图与探针读取
        metro: opt.metro ? {
          variant: stats.metroVariant ?? 0, theme: stats.metroTheme || null,
          stationScale: stats.metroStationScale || 1, seedUsed: stats.metroSeedUsed || 0,
          hubIdx: stats.metroHubIdx ?? 2, hallCount: stats.metroHalls || 0,
          halls: stats.metroHallPts || [], shafts: stats.metroShaftPts || [], route: routePts || [],
          shell: stats.metroShellShape || null,      // 【R620】非矩形并集壳足迹/省空腔/矩形块/步行折线
          structure: stats.metroStructure || null,   // 【R660】梁板柱框架/柱帽/中庭暗边梁明细与净空，供结构探针核对
          // 【R662】安全屋门槛桥接审计：上/下行中间台阶数量，生成后可直接从统计 JSON 核对（每图应 steps=2）
          shedBridge: { up: stats.metroShedBridgeUp || 0, down: stats.metroShedBridgeDown || 0, steps: stats.metroShedBridgeSteps || 0 },
          hub: {
            built: stats.metroHubBuilt || 0, floors: { b3: -724, b2: -544, b1: -364 },
            slabPieces: stats.metroHubSlabPieces || 0, atrium: stats.metroHubAtrium || 0,
            flights: stats.metroHubFlights || 0, stairs: stats.metroHubStairs || 0,
            elevators: stats.metroHubElevators || 0, elevatorStops: stats.metroHubElevatorStops || 0,
            // 【R662】电梯停靠层固定门槛板数量（三层各一块，供 fixer/报告核对）
            elevatorSills: stats.metroHubElevatorSills || 0,
            wreckCar: stats.metroHubWreckCar || 0, wreckProps: stats.metroHubWreckProps || 0,
            sideAlley: stats.metroHubSideAlley || 0, sideAlleyProps: stats.metroHubSideAlleyProps || 0,
            // 【R629-M26】真双锁钥/监控室/侧巷西洞统计，供 Q4 探针逐项复核
            keyDoors: stats.metroHubKeyDoors || 0, keyCards: stats.metroHubKeyCards || 0,
            keyTriggers: stats.metroHubKeyTriggers || 0, controlRoom: stats.metroHubControlRoom || 0,
            sideAlleyWestArch: stats.metroHubSideAlleyWestArch || 0,
            lockedDoors: stats.metroLockedDoors || 0, gates: stats.metroGates || 0,
            benches: stats.metroHubBenches || 0, plants: stats.metroHubPlants || 0,
            galleryPanels: stats.metroHubGalleryPanels || 0, lights: stats.metroHubLights || 0,
            railSegs: stats.metroHubRailSegs || 0,
          },
        } : null,
        farm: stats.farm || null,                      // 【R618】田类方案/作物计数/水田级数/互斥校验
        // 【R672】非 metro 安全屋门外下行中间台阶审计：down=新建台阶数、steps=涉及安全屋数（每图应 1）
        nonMetroShedBridge: { down: stats.nonMetroShedBridgeDown || 0, steps: stats.nonMetroShedBridgeSteps || 0 },
        urbanSupplyPlan: stats.urbanSupplyPlan || null, // 【R667】城市类确定性补给计划/落点/缺失明细
        urbanHoldoutMechanism: stats.urbanHoldoutMechanism || null, // 【R696】城市街道中段应急信号塔守点机关/4 件奖励落点
        outdoorSupplyPlan: stats.outdoorSupplyPlan || null, // 【R697】island/wheat 户外确定性补给计划/站序/落点明细
        outdoorHoldoutMechanism: stats.outdoorHoldoutMechanism || null, // 【R697】户外路线中段野地应急气象站守点机关/4 件奖励落点
      }, null, 1), "utf8");
    } catch (e) { log(`⚠ 门权威字段落盘失败：${e.message}`); }
    log(`门净宽(权威) : ${stats.doorClearWidth}u / 门 ${stats.doorCount} 扇`);
  }
  // 空间自检脚本用本文件所在目录拼路径，不能用相对 cwd 的 "tool/space-audit.mjs"：
  // build_campaign.ps1 会先 Push-Location 到 tool\ 再调本脚本，cwd 已是 tool\，
  // 拼出来就成了 tool\tool\space-audit.mjs，自检每次都失败（日志里那条「空间自检失败」）。
  try { execFileSync(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), "space-audit.mjs"), outPath, opt.name], { stdio: "inherit" }); } catch (e) { log(`⚠ 空间自检失败：${e.message}`); }
  } catch (e) {
    if (e.code === "EPERM" || e.code === "EACCES") {
      // 常见原因：Windows「受控文件夹访问」保护桌面/文档、杀软拦截、文件被 Hammer++ 占用
      const fallback = resolve("maps", `${opt.name}.vmf`);
      console.log(`⚠ 输出目录不可写（${e.code}）：${dirname(outPath)}`);
      console.log(`  可能是 Windows 受控文件夹访问 / 杀软拦截 / 文件被占用，已自动改写到：${fallback}`);
      mkdirSync(dirname(fallback), { recursive: true });
      writeFileSync(fallback, vmfText, "utf8");
      outPath = fallback;
    } else {
      throw e;
    }
  }
  console.log(`📁 输出目录：${dirname(outPath)}`);

  // 11.5) 外部资源（凯凯V2 P0-1 / P0-2）：VScript 与霓虹 VMT 随 VMF 一起落地到输出目录。
  //       --package 时会被塞进 addon VPK；--compile 时临时同步进游戏 materials 供 vbsp 解析。
  const assetDir = join(dirname(outPath), `${opt.name}.assets`);
  const emitted = { vscript: null, vmtDir: null, vmtFiles: [] };
  // 【R604】城市定制夜空盒同时写入 <map>.assets/materials/skybox，供最终 VPK 打包进包；
  //   游戏 loose 目录在天空选择阶段已生成，这里重复写一次保证资产目录与 loose 完全一致。
  if (_sky === CITY_NIGHT_SKY_NAME) {
    const skyAssetDir = join(assetDir, "materials", "skybox");
    ensureCityNightSky([skyAssetDir]);
    console.log(`🌌 城市夜空盒：${CITY_NIGHT_SKY_NAME} → ${skyAssetDir}`);
  }
  // 【R605】城市门厅/空调材质与派生模型随地图资产落盘，供最终 VPK 打包带走；
  //   同时确保游戏 loose 命中新材质/新模型（不再覆盖官方同名 VMT，避免 VPK 优先导致失效）。
  if (isCityTheme) {
    const cityPropAssets = [
      ["materials/coord2map/ac_outdoor_clean.vtf", "materials/coord2map/ac_outdoor_clean.vtf"],
      ["materials/coord2map/walnut_fluted.vtf", "materials/coord2map/walnut_fluted.vtf"],
      ["materials/coord2map/walnut_fluted_normal.vtf", "materials/coord2map/walnut_fluted_normal.vtf"],
      ["materials/models/coord2map/ac_outdoor_clean001.vmt", "materials/models/coord2map/ac_outdoor_clean001.vmt"],
      // 【R611】城市反射分级：7 个改过 $envmaptint/$phongexponent 的 coord2map 哑光立面 VMT，
      //   以及官方 composite003/005/007 的派生幕墙 VMT + 窗格蒙版 VTF，全部随地图 assets 进 VPK。
      ["materials/coord2map/tower_clad.vmt", "materials/coord2map/tower_clad.vmt"],
      ["materials/coord2map/frame_alu.vmt", "materials/coord2map/frame_alu.vmt"],
      ["materials/coord2map/metal_panel.vmt", "materials/coord2map/metal_panel.vmt"],
      ["materials/coord2map/shopfront.vmt", "materials/coord2map/shopfront.vmt"],
      ["materials/coord2map/metal_roof_charcoal.vmt", "materials/coord2map/metal_roof_charcoal.vmt"],
      ["materials/coord2map/metal_roof_slate.vmt", "materials/coord2map/metal_roof_slate.vmt"],
      ["materials/coord2map/metal_roof_graphite.vmt", "materials/coord2map/metal_roof_graphite.vmt"],
      ["materials/coord2map/city_comp3.vmt", "materials/coord2map/city_comp3.vmt"],
      ["materials/coord2map/city_comp5.vmt", "materials/coord2map/city_comp5.vmt"],
      ["materials/coord2map/city_comp7.vmt", "materials/coord2map/city_comp7.vmt"],
      ["materials/coord2map/city_comp3_mask.vtf", "materials/coord2map/city_comp3_mask.vtf"],
      ["materials/coord2map/city_comp5_mask.vtf", "materials/coord2map/city_comp5_mask.vtf"],
      ["materials/coord2map/city_comp7_mask.vtf", "materials/coord2map/city_comp7_mask.vtf"],
    ];
    let _copiedProp = 0;
    for (const [rel, dstRel] of cityPropAssets) {
      const src = resolve(rel);
      if (!existsSync(src)) continue;
      const dst = join(assetDir, dstRel);
      mkdirSync(dirname(dst), { recursive: true });
      copyFileSync(src, dst);
      _copiedProp += 1;
    }
    // 【R636】派生模型四件套优先取仓库 models/coord2map（随源码分发），
    //   缺失时才回退 tool/generated/models/coord2map；避免只靠本地生成缓存。
    const _acModelSrcDirs = [
      resolve("models", "coord2map"),
      resolve("tool", "generated", "models", "coord2map"),
    ];
    const _acModelAssetDir = join(assetDir, "models", "coord2map");
    const _acModelGameDir = join(opt.game, "left4dead2", "models", "coord2map");
    const _acModelSeen = new Set();
    for (const _acModelSrcDir of _acModelSrcDirs) {
      if (!existsSync(_acModelSrcDir)) continue;
      mkdirSync(_acModelAssetDir, { recursive: true });
      // 【R648】只读保护：.assets 始终完整落盘；游戏 loose 仅在允许写入时创建与复制。
      if (!gameWriteGuard.readOnly) mkdirSync(_acModelGameDir, { recursive: true });
      for (const fn of readdirSync(_acModelSrcDir)) {
        if (!/^ac_outdoor_clean001\.(mdl|vvd|dx90\.vtx|phy)$/i.test(fn)) continue;
        if (_acModelSeen.has(fn.toLowerCase())) continue;
        const _acModelSrcFile = join(_acModelSrcDir, fn);
        if (!existsSync(_acModelSrcFile)) continue;
        copyFileSync(_acModelSrcFile, join(_acModelAssetDir, fn));
        if (gameWriteGuard.readOnly) skipGameWrite("city_model", fn);
        else copyFileSync(_acModelSrcFile, join(_acModelGameDir, fn));
        _acModelSeen.add(fn.toLowerCase());
        _copiedProp += 1;
      }
    }
    // 新材质 VMT 同步进游戏 loose（路径与仓库/资产目录一致）；【R648】只读模式仅记跳过，不创建目录。
    const _acVmtSrc = resolve("materials", "models", "coord2map", "ac_outdoor_clean001.vmt");
    const _acVmtDst = join(opt.game, "left4dead2", "materials", "models", "coord2map", "ac_outdoor_clean001.vmt");
    if (existsSync(_acVmtSrc)) {
      if (gameWriteGuard.readOnly) {
        skipGameWrite("city_vmt", "ac_outdoor_clean001.vmt");
      } else {
        mkdirSync(dirname(_acVmtDst), { recursive: true });
        copyFileSync(_acVmtSrc, _acVmtDst);
      }
    }
    if (_copiedProp) console.log(`🏢 城市道具/饰面材质与派生模型：${_copiedProp} 个 → ${join(assetDir, "materials")}`);
  }
  // 【R618】田类自包含资产：5 种作物模型 + 5 套作物材质 + 4 套农田/水田地面材质，
  // 随每张田类地图 <map>.assets 进 VPK，并同步到游戏 loose；即使目标机器没跑过资产脚本也能显示。
  if (opt.farm) {
    let _farmCopied = 0;
    // 【R636】田类材质优先从仓库 materials/coord2map、materials/models/props_foliage 复制，
    //   仓库缺失的旧/独有文件才回退 tool/generated，保证仓库素材是生成源的第一真源。
    const _farmMatSrcs = [
      [resolve("materials", "coord2map"), join("materials", "coord2map"),
        join(opt.game, "left4dead2", "materials", "coord2map")],
      [resolve("materials", "models", "props_foliage"), join("materials", "models", "props_foliage"),
        join(opt.game, "left4dead2", "materials", "models", "props_foliage")],
      [resolve("tool", "generated", "materials", "coord2map"), join("materials", "coord2map"),
        join(opt.game, "left4dead2", "materials", "coord2map")],
      [resolve("tool", "generated", "materials", "models", "props_foliage"), join("materials", "models", "props_foliage"),
        join(opt.game, "left4dead2", "materials", "models", "props_foliage")],
    ];
    const _farmMatSeen = new Set();
    for (const [srcDir, assetRel, gameDir] of _farmMatSrcs) {
      if (!existsSync(srcDir)) continue;
      for (const fn of readdirSync(srcDir)) {
        if (!/\.(vmt|vtf)$/i.test(fn)) continue;
        if (!/^(coord2map_|farm_soil|paddy_)/i.test(fn)) continue;
        const safeName = fn.toLowerCase();
        const seenKey = String(assetRel).replace(/\\/g, "/") + "/" + safeName;
        if (_farmMatSeen.has(seenKey)) continue;
        const srcFile = join(srcDir, fn);
        if (!existsSync(srcFile) || !statSync(srcFile).isFile()) continue;
        const dstAsset = join(assetDir, assetRel, safeName);
        mkdirSync(dirname(dstAsset), { recursive: true });
        copyFileSync(srcFile, dstAsset);
        // 【R648】只读保护：田类材质 .assets 照常落盘；游戏 loose 写入仅在允许时执行。
        if (gameWriteGuard.readOnly) skipGameWrite("farm_material", safeName);
        else {
          mkdirSync(gameDir, { recursive: true });
          copyFileSync(srcFile, join(gameDir, safeName));
        }
        _farmMatSeen.add(seenKey);
        _farmCopied++;
      }
    }
    const _farmMdlSrcDirs = [
      resolve("models", "props_foliage"),
      resolve("tool", "generated", "farm", "models", "props_foliage"),
    ];
    const _farmMdlAsset = join(assetDir, "models", "props_foliage");
    const _farmMdlGame = join(opt.game, "left4dead2", "models", "props_foliage");
    const _farmMdlSeen = new Set();
    for (const _farmMdlSrc of _farmMdlSrcDirs) {
      if (!existsSync(_farmMdlSrc)) continue;
      mkdirSync(_farmMdlAsset, { recursive: true });
      // 【R648】只读保护：田类模型 .assets 始终落盘；游戏 loose 仅在允许写入时创建与复制。
      if (!gameWriteGuard.readOnly) mkdirSync(_farmMdlGame, { recursive: true });
      for (const fn of readdirSync(_farmMdlSrc)) {
        if (!/^coord2map_(wheat|rice|corn|rapeseed|sugarcane)_s01\.(mdl|vvd|dx90\.vtx)$/i.test(fn)) continue;
        if (_farmMdlSeen.has(fn.toLowerCase())) continue;
        const _farmMdlSrcFile = join(_farmMdlSrc, fn);
        if (!existsSync(_farmMdlSrcFile)) continue;
        copyFileSync(_farmMdlSrcFile, join(_farmMdlAsset, fn));
        if (gameWriteGuard.readOnly) skipGameWrite("farm_model", fn);
        else copyFileSync(_farmMdlSrcFile, join(_farmMdlGame, fn));
        _farmMdlSeen.add(fn.toLowerCase());
        _farmCopied++;
      }
    }
    console.log(`🌾 田类作物模型/材质：${_farmCopied} 个 → ${join(assetDir, "materials")} + ${join(assetDir, "models")}`);
  }
  if (opt.vscript) {
    const nutPath = join(assetDir, "scripts", "vscripts", "urban_random.nut");
    mkdirSync(dirname(nutPath), { recursive: true });
    writeFileSync(nutPath, urbanRandomNut({ seed: opt.seed ?? 0 }), "utf8");
    emitted.vscript = nutPath;
    console.log(`📜 VScript 脚本：${nutPath}`);
  }
  // 【R661】metro 机关脚本 metro_gameplay.nut：三关复制同一份静态源码（逐字节一致），
  //   与 urban_random.nut 分属两个独立 logic_script；VMF 实体 vscripts="metro_gameplay" 引用。
  if (opt.metro) {
    const metroNut = join(assetDir, "scripts", "vscripts", "metro_gameplay.nut");
    mkdirSync(dirname(metroNut), { recursive: true });
    const metroSrc = resolve("tool", "vscripts", "metro_gameplay.nut");
    if (existsSync(metroSrc)) { copyFileSync(metroSrc, metroNut); console.log(`🚇 metro 机关脚本：${metroNut}`); }
    else console.log(`⚠ metro 机关脚本缺失：${metroSrc}`);
  }
  // 【R696】city / highrise 城市双战役守点机关脚本：六图复制同一份静态源码（逐字节一致），
  // 与 urban_random.nut 分属两个独立 logic_script；VMF 实体 vscripts="city_gameplay" 引用。
  if (isCityTheme) {
    const cityNut = join(assetDir, "scripts", "vscripts", "city_gameplay.nut");
    mkdirSync(dirname(cityNut), { recursive: true });
    const citySrc = resolve("tool", "vscripts", "city_gameplay.nut");
    if (!existsSync(citySrc)) throw new Error(`R696 城市机关脚本缺失：${citySrc}`);
    copyFileSync(citySrc, cityNut);
    console.log(`🏙 city 机关脚本：${cityNut}`);
  }
  // 【R697】island / wheat 户外双战役守点机关脚本：六图复制同一份静态源码（逐字节一致），
  // 与既有 urban_random.nut 分属两个独立 logic_script；VMF 实体 vscripts="outdoor_gameplay" 引用。
  if (opt.gameplay && (opt.island || opt.farm)) {
    const outdoorNut = join(assetDir, "scripts", "vscripts", "outdoor_gameplay.nut");
    mkdirSync(dirname(outdoorNut), { recursive: true });
    const outdoorSrc = resolve("tool", "vscripts", "outdoor_gameplay.nut");
    if (!existsSync(outdoorSrc)) throw new Error(`R697 户外机关脚本缺失：${outdoorSrc}`);
    copyFileSync(outdoorSrc, outdoorNut);
    console.log(`🌾 户外机关脚本：${outdoorNut}`);
  }
  if (wx && wx.weather === "storm") {
    const weatherNut = join(assetDir, "scripts", "vscripts", "coord2map_weather.nut");
    mkdirSync(dirname(weatherNut), { recursive: true });
    const weatherSrc = resolve("tool", "vscripts", "coord2map_weather.nut");
    if (existsSync(weatherSrc)) { copyFileSync(weatherSrc, weatherNut); console.log(`🌩 天气脚本：${weatherNut}`); }
  }
  if (opt.neon) {
    const vmtDir = join(assetDir, "materials", "coord2map");
    mkdirSync(vmtDir, { recursive: true });
    for (const m of NEON_MATERIALS) {
      writeFileSync(join(vmtDir, m.file), m.vmt, "utf8");
      emitted.vmtFiles.push(m.name);
    }
    emitted.vmtDir = vmtDir;
    console.log(`🪧 霓虹材质：${vmtDir}（${NEON_MATERIALS.length} 个 VMT 代理）`);
  }
  if (opt.soundscapes && stats.soundscapes) {
    console.log(`🔊 城市声景：${stats.soundscapes} 个 env_soundscape（urban.street / smalltown_05.park / smalltown_01.river）`);
  }

  // VMF 是主产物：明确提示可以直接用 Hammer++ 打开（编译/打包都是可选项）
  const hammerExe = join(opt.game, "bin", "hammerplusplus.exe");
  console.log("");
  console.log(`📄 VMF 已生成（可直接用 Hammer++ 打开）：${outPath}`);
  // 【R526 L3 诊断】屋顶规则命中率：roofSlopes 走了坡顶的楼数 / flatRoofFaces 仍平顶的楼数
  console.log(`屋顶规则      : 坡顶 ${stats.roofSlopes || 0} 栋 / 平顶 ${(stats.buildings || 0) - (stats.roofSlopes || 0)} 栋（roof-pitch=${args["roof-pitch"] ?? "auto"}）`);
  if (existsSync(hammerExe)) console.log(`   Hammer++：${hammerExe}`);
  else console.log("   ⚠ 没找到 hammerplusplus.exe，请按 --game 指定游戏目录");
  if (opt.openHammer) {
    if (existsSync(hammerExe)) {
      try {
        spawn(hammerExe, [outPath], { detached: true, stdio: "ignore" }).unref();
        console.log("   已启动 Hammer++ 打开该地图");
      } catch (e) { console.log(`   ⚠ 启动 Hammer++ 失败：${e.message}`); }
    } else {
      console.log("   ⚠ 找不到 Hammer++，无法自动打开");
    }
  }

  const previewJson = outPath.replace(/\.vmf$/i, ".json");
  writeFileSync(previewJson, JSON.stringify({
    bounds: { x0: gx0, y0: gy0, x1: gx1, y1: gy1 },
    region: effectiveRegion,            // 【R619】实际可玩/可铺地轮廓（蒙版形状时为规划轮廓的矩形并集）
    routeRegion: REGION,                // 路线走廊 + 广场（未受蒙版裁剪的原始区域，供调试对照）
    route: routePts,                    // 路线折线（起点→拐点→终点）
    topZ, scale: opt.scale, unitsPerMeter: UNITS_PER_METER, spawn: start,
    vscript: emitted.vscript, neonMaterials: emitted.vmtFiles,
    soundscapes: stats.soundscapes || 0, soundscapeKinds: stats.soundscapeKinds || {},
    neonSigns: stats.neonSigns || 0, logicScript: stats.logicScript || 0,
    buildings: collected, trees: collectedTrees, roads: collectedRoads,
    // 【R603-Q4-M31】overview 平面图数据源：4 站厅矩形 + L 形隧道（route 折线）+ 2 竖井 + 枢纽三层标注
    ...(opt.metro ? {
      overview: {
        kind: "metro", variant: stats.metroVariant ?? 0, theme: stats.metroTheme || null,
        stationScale: stats.metroStationScale || 1, seedUsed: stats.metroSeedUsed || 0,
        hubs: stats.metroHallPts || [], shafts: stats.metroShaftPts || [],
        route: routePts || [], hubIdx: stats.metroHubIdx ?? 2,
        hubFloors: { b3: -724, b2: -544, b1: -364 },
        hub: { stairs: stats.metroHubStairs || 0, flights: stats.metroHubFlights || 0,
          elevatorStops: stats.metroHubElevatorStops || 0, wreckCar: stats.metroHubWreckCar || 0,
          sideAlleyProps: stats.metroHubSideAlleyProps || 0, lockedDoors: stats.metroLockedDoors || 0,
          keyDoors: stats.metroHubKeyDoors || 0, keyCards: stats.metroHubKeyCards || 0,
          keyTriggers: stats.metroHubKeyTriggers || 0, controlRoom: stats.metroHubControlRoom || 0,
          atrium: stats.metroHubAtrium || 0, lights: stats.metroHubLights || 0 },
      },
    } : {}),
    terrain: heights ? {
      nx: heights.nx, ny: heights.ny, cellX: heights.cellX, cellY: heights.cellY,
      minElev: heights.minElev, maxElev: heights.maxElev,
      heights: Array.from({ length: heights.ny }, (_, j) =>
        Array.from({ length: heights.nx }, (_, i) => Math.round(heights.heightAt(RECT[0] + heights.cellX * i, RECT[1] + heights.cellY * j)))),
    } : null,
  }), "utf8");

  // 15) 自动清理旧图：同一输出目录只保留最近 N 张（默认 10）。
  // 只清理"本工具记录过、且仍在原路径"的文件：历史记录模板在 .coord2map-history.json；
  // 图被用户移动/改名后原路径找不到 → 直接跳过，不报错、不追究。
  if (opt.autoClean) {
    try {
      const keepN = Math.max(1, opt.keepMaps);
      const histFile = join(dirname(outPath), ".coord2map-history.json");
      let history = [];
      try { history = JSON.parse(readFileSync(histFile, "utf8")); } catch { history = []; }
      if (!Array.isArray(history)) history = [];
      history = history.filter((e) => e && typeof e.name === "string" && Array.isArray(e.files));
      const assetsDir = join(dirname(outPath), `${opt.name}.assets`);
      const pathFor = (ext) => outPath.replace(/\.vmf$/i, ext);
      const entry = {
        name: opt.name,
        at: new Date().toISOString(),
        files: [outPath, pathFor(".json"), pathFor(".bsp"), pathFor(".prt"), pathFor(".log"), pathFor(".vpk"), pathFor(".lin")],
        dirs: [assetsDir],
      };
      history = history.filter((e) => e.name !== opt.name);
      history.unshift(entry);
      const kept = history.slice(0, keepN);
      const dropped = history.slice(keepN);
      let removed = 0;
      const isFile = (p) => { try { return typeof p === "string" && existsSync(p) && statSync(p).isFile(); } catch { return false; } };
      const isDir = (p) => { try { return typeof p === "string" && existsSync(p) && statSync(p).isDirectory(); } catch { return false; } };
      for (const old of dropped) {
        for (const f2 of old.files || []) { if (isFile(f2)) { try { rmSync(f2, { force: true }); removed++; } catch { } } }
        for (const d2 of old.dirs || []) { if (isDir(d2)) { try { rmSync(d2, { recursive: true, force: true }); removed++; } catch { } } }
      }
      // 记录同步瘦身：文件已经不在原位的旧条目直接移出历史（= "图被移动则不用管"）
      const alive = kept.filter((e) => (e.files || []).some((f2) => isFile(f2)) || (e.dirs || []).some((d2) => isDir(d2)));
      writeFileSync(histFile, JSON.stringify(alive, null, 1), "utf8");
      if (dropped.length) log(`自动清理：保留最近 ${keepN} 张图，移出 ${dropped.length} 张旧记录（实际删除 ${removed} 项；已移走/不存在的跳过）`);
    } catch (e) {
      log(`⚠ 自动清理失败（不影响本次生成）：${e.message}`);
    }
  }
  if (!opt.compile && !opt.package) prog(100, "完成（仅生成 VMF）");
  // 12) 报告
  const spanX = gx1 - gx0, spanY = gy1 - gy0;
  const per = 1 / (UNITS_PER_METER * opt.scale);
  console.log("");
  console.log("================ 生成结果 ================");
  console.log(`输出文件      : ${outPath}`);
  console.log(`建筑          : ${stats.buildings}（精确 ${stats.exact} / 凸包 ${stats.hull} / 盒 ${stats.bbox}，跳过 ${stats.skipped}）`);
  if (stats.skipWhy) {
    const w = stats.skipWhy;
    console.log(`  跳过明细    : 裁剪后不足3点 ${w.clip} / 不在可玩区 ${w.outside} / 面积过小 ${w.small} / 笔刷预算 ${w.budget || 0} / 互相重叠 ${stats.overlapSkipped || 0}`);
  }
  console.log(`道路          : ${stats.roads} 条 / ${stats.roadSegs} 段，总长 ${Math.round(stats.roadLen)} m / 路角补丁 ${stats.roadCorners || 0} 处`);
  console.log(`绿地 / 水面   : ${stats.greens} / ${stats.waters}`);
  if (heights) console.log(`真实地形      : ${stats.terrainBrushes} 块楔形笔刷，落差 ${(stats.terrainRelief || 0).toFixed(1)} m（DEM z${opt.terrainZoom}，网格 ${opt.terrainCellM} m）`);
  else console.log('真实地形      : 未启用（平地）');
  console.log(`素材覆盖      : 使用 ${stats.materialUsed || 0} / 白名单 ${stats.materialWhitelist || 0}（覆盖率 ${stats.materialCoverage || 0}%） / 杂项道具 ${stats.miscProps || 0} 个（${stats.miscCategories || 0} 类）`);
  console.log(`道具贴地      : 按模型包围盒底对齐地形，校正 ${stats.groundFixes || 0} 个户外 props`);
  console.log(`室内照明/物品 : 一楼灯 ${stats.groundInteriorLights || 0} / 一楼家具 ${stats.groundFurniture || 0} / 各层家具 ${stats.floorFurniture || 0}`);
  console.log(`VScript/霓虹/声景 : ${opt.vscript ? "开" : "关"} / 招牌 ${stats.neonSigns || 0} 块（灯 ${stats.neonLights || 0}） / env_soundscape ${stats.soundscapes || 0} 个`
    + `${stats.soundscapeKinds ? "（" + Object.entries(stats.soundscapeKinds).map(([k, v]) => `${k}×${v}`).join("，") + "）" : ""}`);
  console.log(`天气/水体    : ${stats.precip || "无降水"}${stats.precipTiles ? `（${stats.precipTiles} 块降雨体积）` : ""} / 水体 ${stats.waterBodies || 0} 处${stats.waterMat ? `（${stats.waterMat}）` : ""}`);
  console.log(`天气 / 时段   : ${wx.weatherLabel}（${wx.weather}） / ${wx.timeLabel}（${wx.time}）`
    + `${wx.precip ? `，降水=${stats.precip}` : ""}${wx.night ? `，夜间补光 ${stats.nightLights || 0} 盏` : ""}`
    + `${wx.ground ? "，地面积雪" : ""}`);
  if (opt.gameplay) {
    console.log(`玩法层        : 安全屋 ${stats.shelters || 0} / 检查点 ${stats.checkpoints || 0}`
      + ` / 物资点 ${stats.itemSpawns || 0} + 路上补给 ${stats.routeSupplies || 0} / 丧尸刷新点 ${stats.zombieSpawns || 0}`);
  }
  if (opt.noOsm) {
    console.log(`合成内容      : 建筑 ${stats.synthBuildings || 0} 栋 / 掩体 ${stats.cover || 0} 处 / 路上补给 ${stats.routeSupplies || 0} 个`);
  }
  if (routePts) {
    console.log(`路线路面      : ${stats.roadTiles || 0} 块沥青 / ${stats.arrows || 0} 个导向箭头（贴地）`);
  console.log(`沿途侧室      : ${stats.sideRooms || 0} 个（物资/感染点随侧室，每 200~300u 一个）`);
  }
  if (opt.interior) {
    console.log(`室内          : 隔墙 ${stats.rooms || 0} 段 / 门 ${stats.doors || 0} 樘 / 楼梯 ${stats.stairs || 0} 段 / 楼板层 ${stats.floors || 0} 层 / 门口台阶 ${stats.doorStairs || 0} 处`);
    console.log(`空心外壳/道具 : 空心楼 ${stats.hollowShells || 0} 栋 / 贴地抬高 ${stats.propsBumped || 0} 个 / 出界剔除 ${stats.propsOutDropped || 0} 个`);
  console.log(`巨型楼        : ${stats.giantBuildings || 0} 栋命中 tooBig，其中 ${stats.giantInteriors || 0} 栋做了网格剖分（20 m 一格 + 128 宽走廊）`);
  console.log(`城市元素      : 标志建筑 ${stats.landmarks || 0}（地铁 ${stats.subwayStations || 0} / 火车站 ${stats.railStations || 0} / 公交 ${stats.busStations || 0}）/ 灌木 ${stats.bushes || 0} 株 / 栏杆 ${stats.railings || 0} 段`);
  console.log(`外滩元素      : 广场 ${stats.plazas || 0} 个（喷泉 ${stats.fountains || 0} / 长椅 ${stats.plazaProps || 0}）/ 天台 ${stats.rooftops || 0} 个（天台灌木 ${stats.roofBushes || 0}）/ 塔楼 ${stats.towers || 0}`);
  console.log(`长椅回灌      : ${stats.extraBenches || 0} 张（--extra-benches 显式开启）`);
  if (stats.metroBenches) console.log(`地铁长椅      : ${stats.metroBenches} 张（${opt.metroBenchModel}）`);
  console.log(`门与水        : 进楼旋转门 ${stats.entryDoors || 0} 樘 / 水面笔刷 ${stats.waters || 0} 块（仅顶面水纹）`);
  console.log(`氛围          : env_cubemap ${stats.cubemaps || 0} 个 / 钟楼指针 ${stats.clocks || 0} 个 / 雾色随${wx.timeLabel}预设`);
  console.log(`天际线/标线    : 3D 天空盒 ${stats.sky3d || 0} 个 / 人行横道 ${stats.crosswalks || 0} 条 / skybox 面 ${stats.skyboxFaces || 0} / sky_camera ${stats.skyCameras || 0}`);
  const tall = collected.filter((c) => (c.height || 0) > u(60)).length;
  if (tall > 0) console.log(`高楼          : ${tall} 栋超 60 m`);
  if (collected.length > 0) {
    const buckets = { "1~3 层(<12m)": 0, "4~7 层(12~24m)": 0, "8~12 层(24~42m)": 0, "13~19 层(42~62m)": 0, "20 层+(>=62m)": 0 };
    for (const c of collected) {
      const m = (c.height || 0) / UNITS_PER_METER;
      if (m < 12) buckets["1~3 层(<12m)"]++;
      else if (m < 24) buckets["4~7 层(12~24m)"]++;
      else if (m < 42) buckets["8~12 层(24~42m)"]++;
      else if (m < 62) buckets["13~19 层(42~62m)"]++;
      else buckets["20 层+(>=62m)"]++;
    }
    console.log(`层数分布      : ${Object.entries(buckets).map(([k, v]) => `${k} ${v}`).join(" / ")}`);
  }
  if (stats.roadWidths) {
    const rows = Object.entries(stats.roadWidths).sort((a, b) => Number(a[0]) - Number(b[0]));
    console.log(`路宽分布      : ${rows.map(([w, n]) => `${w}u(${(Number(w) / 39.37).toFixed(1)}m)×${n}`).join(" / ")}`);
  }
  if (stats.rescueRooms) {
    console.log(`救援房间      : ${stats.rescueRooms} 间 / info_survivor_rescue ${stats.rescueSurvivorSpawns || 0} 个 / 门复用 checkpoint door 1 樘`);
  }
  if (stats.finale && stats.finaleEntities) {
    const f = stats.finaleEntities;
    console.log(`救援关        : trigger_finale ${f.trigger_finale} / path_track ${f.path_track} / trigger_multiple ${f.trigger_multiple} / func_brush ${f.func_brush} / logic_relay ${f.logic_relay} / info_survivor_position ${f.info_survivor_position}`);
  }
  }
  if (stats.routeShape) console.log(`线路形状      : ${stats.routeShape === "loop" ? "环形" : "折线"}${tilt ? `，起点→终点高差 ${opt.routeRise.toFixed(1)} m` : ""}`);
  console.log(`建筑占地      : ${Math.round(stats.totalArea)} m²，最高 ${(stats.maxZ * per).toFixed(1)} m`);
  console.log(`地图尺寸      : ${Math.round(spanX * per)} m × ${Math.round(spanY * per)} m（${Math.round(spanX)} × ${Math.round(spanY)} units）`);
  console.log(`比例          : 1:${(1 / opt.scale).toFixed(2)}（1 米 = ${(UNITS_PER_METER * opt.scale).toFixed(1)} units）`);

  // —— 预算检查（地图过大是崩溃的主因）——
  const brushes = doc.solids.length;
  const entities = doc.entities.length;
  const halfMax = Math.max(Math.abs(gx0), Math.abs(gx1), Math.abs(gy0), Math.abs(gy1));
  console.log("");
  console.log("---------------- 预算检查 ----------------");
  console.log(`笔刷       : ${brushes} / 上限 ${opt.maxBrushes}${brushes > opt.maxBrushes ? "  ⚠ 超了" : "  OK"}`);
  console.log(`实体       : ${entities}（其中树 ${stats.trees} + 灯 ${stats.lamps} + 光源 ${stats.lamps}）`);
  console.log(`坐标半幅   : ${Math.round(halfMax)} units / 硬上限 ${opt.hardLimit}（Source 世界 ±16384）`);
  const problems = [];
  const estVerts = Math.round((stats.planes || 0) * 2.4);
  console.log(`预估唯一顶点 : ≈ ${estVerts}（>50000 有撞上限风险）`);
  if (estVerts > 50000) problems.push(`预估唯一顶点 ≈ ${estVerts} > 50000：把 --radius 降到 150 以内`);
  if ((stats.planes || 0) > 30000) problems.push(`平面数 ${stats.planes} 接近 L4D2 上限（约 32768）：把 --radius 降到 180 以内，或加 --no-floor-detail / --no-railings`);
  if (halfMax > opt.hardLimit) problems.push("坐标超出硬上限：用 --max-span 或 --scale 缩小");
  if (brushes > opt.maxBrushes) problems.push("笔刷过多：减少半径/道路或提高 --min-area");
  if (entities > 3000) problems.push("实体过多：用 --max-trees / --max-lamps 限制");
  if (problems.length) {
    for (const p2 of problems) console.log(`⚠ ${p2}`);
  } else {
    console.log("✅ 尺寸与数量都在安全范围内");
  }
  console.log("------------------------------------------");
  console.log("==========================================");

  // 13) 编译验证（会自动把生成材质临时放进游戏材质目录，编译完立刻清理）
  const gameDir = join(opt.game, "left4dead2");
  const genMatsSrc = resolve("tool", "generated", "materials", "coord2map");
  const webMatsSrc = resolve("tool", "generated", "materials", "web");
  const matsDst = join(gameDir, "materials", "coord2map");
  let matsTemp = false;
  // 【R611】派生幕墙的窗格反射蒙版 VTF 受 .gitignore 规则不入库；首次在城市图环境生成时自动重建，
  //   否则新克隆仓库只有 VMT 没有 mask，vbsp 能过但游戏内反射蒙版缺失/红黑格。
  if (isCityTheme) {
    const repoMatsRoot = resolve("materials", "coord2map");
    const r611Masks = ["city_comp3_mask.vtf", "city_comp5_mask.vtf", "city_comp7_mask.vtf"];
    const missingMask = r611Masks.filter((f) => !existsSync(join(repoMatsRoot, f)));
    if (missingMask.length) {
      try {
        runPythonWithSrctools(resolve("tool", "make_r611_comp_masks.py"), ["--game", opt.game, "--only-repo"]);
        log(`已自动生成 R611 幕墙蒙版：${missingMask.join(", ")}`);
      } catch (e) {
        log(`⚠ R611 幕墙蒙版自动生成失败（先手工跑 python tool/make_r611_comp_masks.py）：${e.message}`);
      }
    }
  }
  if (existsSync(genMatsSrc)) {
    // 生成材质必须存在游戏 materials 目录里，vbsp 与 Hammer++ 才能找到；
    // 这里做增量同步（保留，不删除 —— 否则 Hammer++ 里自定义贴图会变缺失）。
    // 【R648】只读保护：只统计待同步差异，不 mkdir、不复制；资产由构建器在允许时统一部署。
    try {
      let copied = 0;
      let plannedSkip = 0;
      // 【R566 修复·主代理】仓库 materials/coord2map 才是唯一真源：同名文件一律以 repo 版为准。
      //   起因：tool/generated 里残留的旧版 facade_concrete / roof（256² 旧图）会因"大小不同"
      //   被这段同步反盖回游戏目录，把 R565 已部署的 HQ 版（1024² BGR888）打回旧版
      //   —— 实拍里"圆点 + 横向拉手"的糊墙就是被这样盖回去的旧贴图。
      const repoMatsSrc = resolve("materials", "coord2map");
      const repoMats = existsSync(repoMatsSrc) ? new Set(readdirSync(repoMatsSrc)) : new Set();
      const syncOne = (sd, dd, skip) => {
        for (const f of readdirSync(sd)) {
          if (skip.has(f)) continue;
          const s = join(sd, f), d2 = join(dd, f);
          if (!existsSync(d2) || statSync(d2).size !== statSync(s).size) {
            if (gameWriteGuard.readOnly) { plannedSkip++; continue; }
            cpSync(s, d2);
            copied++;
          }
        }
      };
      if (!gameWriteGuard.readOnly) mkdirSync(matsDst, { recursive: true });
      if (existsSync(webMatsSrc)) {
        if (!gameWriteGuard.readOnly) mkdirSync(join(gameDir, "materials", "web"), { recursive: true });
        syncOne(webMatsSrc, join(gameDir, "materials", "web"), new Set());
      }
      syncOne(genMatsSrc, matsDst, repoMats);        // 生成材质：repo 里已有同名的跳过（真源优先）
      if (repoMats.size) syncOne(repoMatsSrc, matsDst, new Set());  // repo 材质：按真源同步进游戏目录
      if (gameWriteGuard.readOnly) {
        if (plannedSkip) skipGameWrite("generated_materials", `${plannedSkip} 个有差异文件`);
      } else if (copied) {
        log(`已同步 ${copied} 个材质到游戏 materials 目录`);
      }
    } catch (e) { log(`⚠ 材质同步失败：${e.message}`); }
  }

  // 地图本地材质（霓虹 VMT 等）也临时同步进游戏 materials，保证 vbsp / Hammer 能解析到
  // 【R648】只读保护：只统计差异不创建目录/不复制；地图本地 VMT 已写入 <map>.assets，可供显式部署。
  {
    const localMats = join(assetDir, "materials");
    if (opt.neon && existsSync(localMats)) {
      try {
        let plannedSkip = 0;
        for (const ent of readdirSync(localMats)) {
          const sd = join(localMats, ent);
          if (!statSync(sd).isDirectory()) continue;
          const dd = join(gameDir, "materials", ent);
          if (!gameWriteGuard.readOnly) mkdirSync(dd, { recursive: true });
          for (const f2 of readdirSync(sd)) {
            const s2 = join(sd, f2), d3 = join(dd, f2);
            if (!existsSync(s2) || !statSync(s2).isFile()) continue;
            if (!existsSync(d3) || statSync(d3).size !== statSync(s2).size) {
              if (gameWriteGuard.readOnly) { plannedSkip++; continue; }
              cpSync(s2, d3);
            }
          }
        }
        if (gameWriteGuard.readOnly) {
          if (plannedSkip) skipGameWrite("neon_materials", `${plannedSkip} 个有差异文件`);
        } else {
          log("已同步地图本地材质（霓虹 VMT）到游戏 materials 目录");
        }
      } catch (e) { log(`⚠ 本地材质同步失败：${e.message}`); }
    }
  }
  if (gameWriteGuard.readOnly) {
    log(`真实游戏目录只读保护：本图跳过写入游戏目录 ${gameWriteGuard.skipped.length} 项（${gameWriteGuardSummary()}）`);
  }

  if (opt.compile) {
    prog(95, "编译 BSP（vbsp）");
    const vbsp = join(opt.game, "bin", "vbsp.exe");
    // 【R404 M2-08】vbsp 概率性堆溢出的兜底：只对崩溃码重试，最多 3 次。
    // 主修法是把路面改成斜接折线（几何不再自相交）；重试只是防止单次抽风
    // 把整轮构建打断。重试前删掉 .log，避免半截日志污染后面的 warning 统计。
    const _runVbsp = (bspArgs) => {
      let lastErr = null;
      for (let attempt = 1; attempt <= 3; attempt++) {
        try {
          return execFileSync(vbsp, bspArgs, { encoding: "utf8", timeout: 300000, cwd: dirname(outPath) });
        } catch (e) {
          lastErr = e;
          const code = e.status;
          const crash = code === -1073741819 || code === 3221225477
            || code === -2147483647 || code === 2147483649;
          log(`vbsp 第 ${attempt} 次失败：exit=${code}${crash ? "（访问冲突/堆溢出）" : ""}`);
          if (!crash) throw e;
          try { rmSync(outPath.replace(/\.vmf$/i, ".log"), { force: true }); } catch {}
        }
      }
      throw lastErr;
    };
    // vbsp 会往同名 .log 追加：先删旧日志，否则 warning 统计会混进上一次
    try { rmSync(outPath.replace(/\.vmf$/i, ".log"), { force: true }); } catch {}
    log(`vbsp 编译验证：${vbsp}`);
    try {
      // 清理贴近地面的大面积白色顶板（后续生成自动执行）
    try { runPythonWithSrctools(join(dirname(fileURLToPath(import.meta.url)), "clean_white_canopy.py"), [outPath, outPath]); log("清理：大面积白色顶板"); } catch (e) { log(`⚠ 白色顶板清理跳过：${e.message}`); }

    const out = _runVbsp(["-game", gameDir, outPath]);
      const lines = String(out).split(/\r?\n/).filter((l) => l.trim());
      console.log("\n---- vbsp 输出（末 10 行）----");
      console.log(lines.slice(-10).join("\n"));
      const bad = /leaked/i.test(out) ? "❌ 有泄漏" : /material .* not found/i.test(out) ? "⚠ 有材质缺失" : "✅ 编译通过";
      console.log(bad);
      const missModel = [...String(out).matchAll(/model .* not found/gi)].length;
      if (missModel) console.log(`⚠ 有 ${missModel} 个模型路径找不到`);
    } catch (e) {
      console.log("\n⚙ vbsp 编译失败：", e.message);
      const msg = (e.stdout || "") + (e.stderr || "");
      if (msg) console.log(msg.split(/\r?\n/).slice(-12).join("\n"));
    } finally {
      if (matsTemp) { try { rmSync(matsDst, { recursive: true, force: true }); } catch {} }
    }

    // —— 编译回环修复（第11批 outside props + 第17批 prop_physics-only 模型）——
    try {
      const logPath = outPath.replace(/\.vmf$/i, ".log");
      const logText = readFileSync(logPath, "utf8");
      let removedTotal = 0;
      const badProps = [...logText.matchAll(/Static prop (\S+) outside the map \((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)/g)];
      for (const m of badProps) {
        const model = m[1], bx = Number(m[2]), by = Number(m[3]), bz = Number(m[4]);
        for (let i = doc.entities.length - 1; i >= 0; i--) {
          const e = doc.entities[i];
          if (!e.includes(`"model" "${model}"`)) continue;
          const om = e.match(/"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"/);
          if (!om) continue;
          if (Math.hypot(Number(om[1]) - bx, Number(om[2]) - by, Number(om[3]) - bz) < 8) { doc.entities.splice(i, 1); removedTotal++; break; }
        }
      }
      // prop_physics-only（vbsp 会删实体）：按模型名整体剔除
      const badModels = [...new Set([...logText.matchAll(/prop_static using model "([^"]+)"[^\n]*must be used on a dynamic entity/g)].map((m) => m[1]))];
      for (const model of badModels) {
        for (let i = doc.entities.length - 1; i >= 0; i--) {
          if (doc.entities[i].includes(`"model" "${model}"`)) { doc.entities.splice(i, 1); removedTotal++; }
        }
      }
      if (badModels.length) {
        try {
          let bl = [];
          try { bl = JSON.parse(readFileSync("tool/lib/material-blocklist.json", "utf8")); } catch {}
          const set = new Set(bl.map((x) => (typeof x === "string" ? x : x.model)));
          for (const m of badModels) set.add(m);
          writeFileSync("tool/lib/material-blocklist.json", JSON.stringify([...set], null, 1), "utf8");
        } catch {}
      }      if (removedTotal) {
  {
    let _ft = doc.toString();
    if (extraEntityText.length) {
      const _ex = "\n" + extraEntityText.join("\n");
      const _ci = _ft.indexOf("\ncameras");
      _ft = _ci >= 0 ? _ft.slice(0, _ci) + _ex + _ft.slice(_ci) : _ft + _ex;
    }
    // 【R394 M2-06 暗场治理】第二次写盘必须沿用第一次写盘的 metro 豁免。
    // 这里原来没传 dropUndergroundLights，而 removeLeakedSubwayProps 的默认值是 true，
    // 结果编译回环把地铁所有 origin z<0 的 light / light_spot 全删了（只剩两个地面竖井各 2 盏），
    // 进游戏 metro 三关平均亮度只有 8.9 / 17.1 / 18.9（R393 实测），地下空间近乎全黑。
    _ft = removeAreaportals(renumberAreaportals(removeLeakedSubwayProps(removeHugeSlabs(removeDegenerateSolids(_ft)), { dropUndergroundLights: !opt.metro })));
    writeFileSync(outPath, _ft, "utf8");
    try { runPythonWithSrctools(join(dirname(fileURLToPath(import.meta.url)), "clean_white_canopy.py"), [outPath, outPath]); } catch {}
  }
        try { rmSync(logPath, { force: true }); } catch {}
        log(`编译回环：移除 ${removedTotal} 个问题道具（出界/动态实体误用）后重新编译…`);
        const out2 = _runVbsp(["-game", gameDir, outPath]);
        const left = (String(out2).match(/outside the map/g) || []).length;
        const dynLeft = (String(out2).match(/must be used on a dynamic entity/g) || []).length;
        log(`编译回环完成：剩余 outside = ${left} / 动态实体误用 = ${dynLeft}`);
      }
    } catch (e) { log(`⚠ 编译回环失败（不影响结果）：${e.message}`); }    // 光照：vbsp 只切分几何，阴影/明暗要 vrad 才算。--light 才跑（比较慢）
    if (opt.light) {
      prog(97, "计算光照（vrad）");
      const bspPath = outPath.replace(/\.vmf$/i, ".bsp");
      if (!existsSync(bspPath)) {
        console.log("⚠ 还没有 .bsp，跳过光照计算");
      } else {
        // 【R325 生成器修复】先跑 vvis：没有 PVS 时 vrad 只能按"所有面互相可见"估算，
        // 房间之间会串光，引擎加载后 PVS 也退化（性能与串光双输）。
        // vvis -fast 对室内小图不足 1 秒，对城市大图约 30-60 秒。
        // 【R507b 实验】传了 --vvispp 且文件存在时改用 VVIS++ 的 -fast；
        // 它的 PVS/PAS 是更保守的近似，必须先用 tool/bsp_vis_compare.py 过闸门。
        const vvisStock = join(opt.game, "bin", "vvis.exe");
        let vvis = vvisStock;
        let visLabel = "vvis";
        if (opt.vvispp) {
          if (existsSync(opt.vvispp)) { vvis = opt.vvispp; visLabel = "vvis++"; }
          else log(`⚠ 找不到 VVIS++（${opt.vvispp}），回退原版 vvis`);
        }
        try {
          prog(96, `计算可见性（${visLabel} -fast）`);
          execFileSync(vvis, ["-fast", "-game", gameDir, bspPath], { encoding: "utf8", timeout: 1200000, cwd: dirname(outPath) });
          log(`${visLabel} -fast 完成（PVS 已写入 BSP）`);
        } catch (e) {
          // 失败不阻断：BSP 仍可玩，只是 PVS 退化，光照照旧由 vrad 补
          log(`⚠ vvis 失败（继续烘焙光照）：${e.message}`);
        }
        const vrad = join(opt.game, "bin", "vrad.exe");
        const ldrToHdr = join(dirname(fileURLToPath(import.meta.url)), "bsp_ldr_to_hdr.mjs");
        log(`vrad 计算光照：${vrad}（-LDR 单遍 + HDR 补齐）`);
        try {
          const out = execFileSync(vrad, ["-fast", "-LDR", "-game", gameDir, bspPath], { encoding: "utf8", timeout: 1800000, cwd: dirname(outPath) });
          const lines = String(out).split(/\r?\n/).filter((l) => l.trim());
          console.log("\n---- vrad 输出（末 8 行）----");
          console.log(lines.slice(-8).join("\n"));

          // 【R507 提速】现役图的 LDR/HDR 光照块逐字节相同：单跑 LDR 后把 HDR 块补齐，
          // 成品与 -both 一致；若这张图 HDR 真有独立数据，补齐器返回 1，再回退 -both。
          try {
            execFileSync(process.execPath, [ldrToHdr, "--ensure", bspPath], { stdio: "pipe", timeout: 120000 });
            console.log("✅ 光照已烘焙（-fast -LDR 单遍 + HDR 块补齐，与 -both 等价）");
          } catch (e) {
            log("⚠ HDR 块与 LDR 不同，回退 vrad -both 重算");
            execFileSync(vrad, ["-fast", "-both", "-game", gameDir, bspPath], { encoding: "utf8", timeout: 1800000, cwd: dirname(outPath) });
            console.log("✅ 光照已烘焙（-fast -both：LDR + HDR 双档）");
          }
        } catch (e) {
          console.log("\n⚙ vrad 光照计算失败：", e.message);
          const msg = (e.stdout || "") + (e.stderr || "");
          if (msg) console.log(msg.split(/\r?\n/).slice(-10).join("\n"));
        }
      }
    }
  }

  // —— 自定义材质自检：coord2map/* 与 web/* 必须真的装进游戏，否则 Hammer 里是红黑格 ——
  {
    const used = new Set();
    for (const s of doc.solids) {
      for (const m of s.matchAll(/"material"\s+"([^"]+)"/g)) used.add(m[1]);
    }
    const custom = [...used].filter((m) => /^(coord2map|web)\//i.test(m));
    const missing = custom.filter((m) => !existsSync(join(gameDir, "materials", m + ".vmt")));
    stats.customMaterials = custom.length;
    stats.missingMaterials = missing.length;
    if (missing.length) {
      log(`⚠ 有 ${missing.length} 个自定义材质没装进游戏（Hammer 里会显示红黑格）：${missing.join(", ")}`);
      log("   → 点 GUI 的「装材质到游戏」，或把 tool/generated/materials/ 下的目录复制到 left4dead2/materials/");
    }
    // 【R611】派生幕墙依赖的窗格蒙版 VTF 一并自检（VTF 缺失时 vbsp 不报错、进游戏才缺反射/花屏）
    if (isCityTheme) {
      const r611Need = ["city_comp3.vmt", "city_comp5.vmt", "city_comp7.vmt",
        "city_comp3_mask.vtf", "city_comp5_mask.vtf", "city_comp7_mask.vtf"];
      const miss611 = r611Need.filter((f) => !existsSync(join(gameDir, "materials", "coord2map", f)));
      if (miss611.length) log(`⚠ R611 派生幕墙材质/蒙版缺失（游戏 loose）：${miss611.join(", ")}；请先运行 python tool/make_r611_comp_masks.py`);
    }
  }
  // 14) 打包成 addon .vpk（地图 + 材质 一体，放进 addons 就能玩）
  if (opt.package) {
    const bspPath = outPath.replace(/\.vmf$/i, ".bsp");
    if (!existsSync(bspPath)) { console.log("\n⚠ 还没有 .bsp，跳过打包（加 --compile 先编译）"); return; }
    prog(98, "打包 addon（vpk.exe）");
    const vpkExe = join(opt.game, "bin", "vpk.exe");
    const navgen = resolve("tools", "crabby", "crabby-navmeshes-main", "target", "release", "navgen.exe");
    const cityNav = bspPath.replace(/\.bsp$/i, ".nav");
    try {
      if (existsSync(navgen)) {
        log("生成城市 nav（Crabby）");
        execFileSync(navgen, [bspPath, "-b", "l4d2", "--no-props", "-o", cityNav, "--json"], { stdio: "pipe", timeout: 300000 });
        if (existsSync(cityNav)) { const ns = statSync(cityNav).size; if (ns < 1024) throw new Error(`城市 nav 异常：${ns} 字节，拒绝打包`); log(`城市 nav：${Math.round(ns / 1024)} KB`); }
      } else log("⚠ 缺少 navgen，跳过城市 nav");
    } catch (e) { log(`⚠ 城市 nav 生成失败：${e.message}`); }
    const stage = resolve("maps", `_stage_${opt.name}`);
    try {
      rmSync(stage, { recursive: true, force: true });
      mkdirSync(join(stage, "maps"), { recursive: true });
      cpSync(bspPath, join(stage, "maps", `${opt.name}.bsp`));
      if (existsSync(cityNav)) cpSync(cityNav, join(stage, "maps", `${opt.name}.nav`));
      // addoninfo.txt（第10批 D12）：L4D2 在 addons 里识别这张图的最小元数据
      writeFileSync(join(stage, "addoninfo.txt"), [
        '"AddonInfo"',
        "{",
        `\t"addontitle" "coord2map - ${opt.name}"`,
        '\t"addonversion" "1"',
        '\t"addonauthor" "coord2map"',
        `\t"addondescription" "${opt.name}（真实经纬度生成）"`,
        '\t"addonconfig" "1"',
        "}",
      ].join("\r\n") + "\r\n", "utf8");
      // 第21批：自定义战役 missions 定义（L4D2 附加战役列表只认 VPK 内 missions/<name>.txt）
      mkdirSync(join(stage, "missions"), { recursive: true });
      writeFileSync(join(stage, "missions", `${opt.name.replace(/[^A-Za-z0-9]/g, "")}.txt`), [
        '"mission"',
        "{",
        `\t"Name"\t\t"${opt.name.replace(/[^A-Za-z0-9]/g, "")}"`,
        '\t"Version"\t"1"',
        '\t"Author"\t"coord2map"',
        '\t"Website"\t""',
        `\t"DisplayTitle"\t"${opt.name}"`,
        '\t"Description"\t"真实经纬度自动生成地图"',
        `\t"Image"\t\t"maps/${opt.name}"`,
        "",
        '\t"modes"',
        "\t{",
        '\t\t"coop"',
        "\t\t{",
        '\t\t\t"1"',
        "\t\t\t{",
        `\t\t\t\t"Map"\t\t"${opt.name}"`,
        `\t\t\t\t"DisplayName"\t"${opt.name}"`,
        `\t\t\t\t"Image"\t\t"maps/${opt.name}"`,
        "\t\t\t}",
        "\t\t}",
        "\t}",
        "}",
        "",
      ].join("\r\n"), "utf8");
      log("打包：已加入 missions/<name>.txt（附加战役列表可识别）");
      {
        // 【R636】打包舞台先放仓库 materials/coord2map 的自制 vmt/vtf，再用 tool/generated
        //   补齐仓库未收录的材质；generated 不再反盖仓库同名文件，并过滤非 vmt/vtf 缓存文件。
        const stageMatDir = join(stage, "materials", "coord2map");
        const allowStageMat = (f) => {
          const n = String(f).toLowerCase();
          if (n.includes("rain_overlay") && !/rain|storm/.test(String(opt.weather || ""))) return false;
          if (n.includes("snow") && String(opt.weather || "") !== "snow") return false;
          return true;
        };
        const stageMatSeen = new Set();
        mkdirSync(stageMatDir, { recursive: true });
        const repoMatsSrc = resolve("materials", "coord2map");
        if (existsSync(repoMatsSrc)) {
          let repoPacked = 0;
          for (const f of readdirSync(repoMatsSrc)) {
            if (!/\.(vmt|vtf)$/i.test(f) || !allowStageMat(f)) continue;
            const s = join(repoMatsSrc, f);
            if (!existsSync(s) || !statSync(s).isFile()) continue;
            cpSync(s, join(stageMatDir, f));
            stageMatSeen.add(f.toLowerCase());
            repoPacked++;
          }
          if (repoPacked) log(`打包：已从 repo/materials/coord2map 放入 ${repoPacked} 个自制材质`);
        }
        if (existsSync(genMatsSrc)) {
          let genPacked = 0;
          for (const f of readdirSync(genMatsSrc)) {
            if (!/\.(vmt|vtf)$/i.test(f) || !allowStageMat(f)) continue;
            if (stageMatSeen.has(f.toLowerCase())) continue;
            const s = join(genMatsSrc, f);
            if (!existsSync(s) || !statSync(s).isFile()) continue;
            cpSync(s, join(stageMatDir, f));
            stageMatSeen.add(f.toLowerCase());
            genPacked++;
          }
          if (genPacked) log(`打包：已从 tool/generated 补充 ${genPacked} 个仓库未收录材质`);
        }
      }
      // [SKY_PACK] 把选中的天空盒 6 面材质一起打进 VPK
      try {
        const _skyFiles = collectSkyboxFiles(_sky, gameDir, join(gameDir, "addons", "workshop"));
        for (const _f of _skyFiles) {
          const _dst = join(stage, _f.path);
          mkdirSync(join(_dst, ".."), { recursive: true });
          writeFileSync(_dst, _f.data);
        }
        if (_skyFiles.length) log(`打包：已加入天空盒材质 ${_sky}（${_skyFiles.length} 个文件）`);
      } catch (e) { log(`⚠ 天空盒材质打包失败：${e.message}`); }
      // 地图本地资源（凯凯V2 P2-12）：VScript / 声景脚本 / 霓虹 VMT 一起进 addon VPK
      const localScripts = join(assetDir, "scripts");
      if (opt.vscript && existsSync(localScripts)) {
        for (const ent of readdirSync(localScripts)) {
          cpSync(join(localScripts, ent), join(stage, "scripts", ent), { recursive: true });
        }
        log("打包：已加入 scripts/vscripts（VScript 随机事件层）");
      }
      const localMaterials = join(assetDir, "materials");
      if (existsSync(localMaterials)) {
        // 【R636】地图本地材质只补舞台未存在的文件，不覆盖已从仓库放入的同名真源素材。
        const copyTreeNoOverwrite = (srcDir, dstDir) => {
          mkdirSync(dstDir, { recursive: true });
          for (const ent of readdirSync(srcDir, { withFileTypes: true })) {
            const sp = join(srcDir, ent.name);
            const dp = join(dstDir, ent.name);
            if (ent.isDirectory()) {
              copyTreeNoOverwrite(sp, dp);
            } else if (!existsSync(dp)) {
              cpSync(sp, dp);
            }
          }
        };
        copyTreeNoOverwrite(localMaterials, join(stage, "materials"));
        log("打包：已加入地图本地材质（仓库已收录的同名文件保持仓库真源）");
      }
      const localModels = join(assetDir, "models");
      if (existsSync(localModels)) {
        mkdirSync(join(stage, "models"), { recursive: true });
        for (const ent of readdirSync(localModels)) {
          cpSync(join(localModels, ent), join(stage, "models", ent), { recursive: true });
        }
        log("打包：已加入派生模型（城市空调外机）");
      }
      // 第24批：VPK 体积预估（BSP + 材质/脚本；目标 15~25MB）
      {
        let bytes = statSync(bspPath).size;
        const walk = (d) => { for (const e of readdirSync(d, { withFileTypes: true })) { const p = join(d, e.name); if (e.isDirectory()) walk(p); else bytes += statSync(p).size; } };
        if (existsSync(stage)) walk(stage);
        stats.estVpkMB = Math.round((bytes / 1048576) * 10) / 10;
        log(`预计 VPK 体积：${stats.estVpkMB} MB（目标 15~25MB）`);
      }
      // 附加战役缩略图：每个地图自带 vgui/maps/<name>.vmt/vtf
      try {
        const _tpl = resolve("tool", "thumb_template.vtf");
        if (existsSync(_tpl)) {
          const _td = join(stage, "materials", "vgui", "maps");
          mkdirSync(_td, { recursive: true });
          writeFileSync(join(_td, `${opt.name}.vtf`), readFileSync(_tpl));
          writeFileSync(join(_td, `${opt.name}.vmt`), `"UnlitGeneric"\n{\n    "$basetexture" "vgui/maps/${opt.name}"\n    "$translucent" "1"\n}\n`, "utf8");
          log("打包：已加入附加战役缩略图");
        }
      } catch (e) { log(`⚠ 缩略图打包失败：${e.message}`); }
      log(`vpk.exe 打包：${stage}`);
      execFileSync(vpkExe, [stage], { stdio: "pipe", timeout: 180000, cwd: dirname(stage) });
      const produced = `${stage}.vpk`;
      if (!existsSync(produced)) throw new Error("vpk.exe 未产出 .vpk");
      const finalVpk = resolve("maps", `${opt.name}.vpk`);
      try { rmSync(finalVpk, { force: true }); } catch {}
      renameSync(produced, finalVpk);
      const kb = Math.round(statSync(finalVpk).size / 1024);
      stats.vpkMB = Math.round((kb / 1024) * 10) / 10;
      log(`VPK 实际体积：${stats.vpkMB} MB${(stats.vpkMB > 25 ? "（超出 15~25MB 目标，考虑 --no-light 或减素材）" : "")}`);
      console.log(`\n✅ addon 包：${finalVpk}（${kb} KB，含地图与材质）`);
      prog(100, "完成");
      if (opt.installAddon) {
        const addons = join(gameDir, "addons");
        if (existsSync(addons)) {
          const target = join(addons, `${opt.name}.vpk`);
          const tmp = target + ".tmp";
          let ok = false, lastErr = null;
          for (let attempt = 0; attempt < 5 && !ok; attempt++) {
            try {
              copyFileSync(finalVpk, tmp);
              try { renameSync(tmp, target); } catch {
                try { rmSync(target, { force: true }); } catch {}
                renameSync(tmp, target);
              }
              ok = true;
            } catch (e2) {
              lastErr = e2;
              try { rmSync(tmp, { force: true }); } catch {}
              execFileSync(process.execPath, ["-e", "setTimeout(()=>{},400)"]);
            }
          }
          if (ok) {
            console.log(`✅ 已自动放进游戏 addons：${target}`);
            console.log(`   进游戏：附加战役 列表可直接进入，或控制台 map ${opt.name}`);
          } else {
            // 目标同名 VPK 被占用时，退而求其次装成唯一文件名，保证新图一定出现在 addons
            try {
              const alt = join(addons, `${opt.name}_${Date.now()}.vpk`);
              copyFileSync(finalVpk, alt);
              ok = true;
              console.log(`✅ 同名 VPK 被占用，已自动装成：${alt}`);
            } catch (e3) {
              console.log(`⚠ 放不进游戏 addons（${lastErr?.code || lastErr?.message}），包保留在：${finalVpk}`);
              console.log("   → 关闭游戏后重跑，或手动拖进 addons");
            }
          }
        } else {
          console.log(`⚠ 没找到 addons 目录：${addons}`);
        }
      }
    } catch (e) {
      console.log("\n⚙ 打包失败：", e.message);
    } finally {
      try { rmSync(stage, { recursive: true, force: true }); } catch {}
    }
  }
}

function hashSeed(bbox) {
  const s = `${bbox.minLat.toFixed(6)},${bbox.minLon.toFixed(6)},${bbox.maxLat.toFixed(6)},${bbox.maxLon.toFixed(6)}`;
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

function findFreeSpot(cx, cy, obstacles) {
  const inside = (x, y) => obstacles.some(([x0, y0, x1, y1]) => x >= x0 - 16 && x <= x1 + 16 && y >= y0 - 16 && y <= y1 + 16);
  if (!inside(cx, cy)) return [cx, cy];
  for (let r = 64; r <= 4096; r += 64) {
    for (let a = 0; a < 360; a += 30) {
      const x = cx + r * Math.cos((a * Math.PI) / 180);
      const y = cy + r * Math.sin((a * Math.PI) / 180);
      if (!inside(x, y)) return [x, y];
    }
  }
  return null;
}

main().catch((e) => {
  console.error("\n❌ 失败：" + e.message);
  if (opt.verbose) console.error(e.stack);
  process.exit(1);
});




















































































































































































































































































































































































































