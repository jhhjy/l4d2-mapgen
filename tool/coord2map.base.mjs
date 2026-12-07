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

import { existsSync, mkdirSync, writeFileSync, readFileSync, cpSync, rmSync, renameSync, statSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { execFileSync, spawn } from "node:child_process";

import {
  UNITS_PER_METER, SAFE_LIMIT, bboxFromCenter, makeProjector,
  ensureCCW, isConvex, dedupe, signedArea, bboxOfPoly, convexHull, r2,
  clipPolyToRect, clipLineToRect,
} from "./lib/geo.mjs";
import { VmfDoc } from "./lib/vmf.mjs";
import { fetchScene } from "./lib/osm.mjs";
import { DemSampler } from "./lib/dem.mjs";
import { buildHeights } from "./lib/terrain.mjs";
import { buildProceduralHeights } from "./lib/terrain-proc.mjs";
import { decideWeather, nightLights } from "./lib/weather.mjs";
import { ZONES, SPEC, zoneSpec } from "./lib/level-spec.mjs";
import { mulberry32, highwayWidth, roadQuads, scatterInPolygon, patchPolygon } from "./lib/scene.mjs";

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
  radius: num(args.radius, 250),
  out: str(args.out, ""),
  outDir: str(args["out-dir"], ""),
  name: str(args.name, "coord2map"),
  scale: num(args.scale, 1),
  floorHeight: num(args["floor-height"], 3.2),
  defaultLevels: num(args["default-levels"], 3),
  maxHeight: num(args["max-height"], 30),
  minArea: num(args["min-area"], 12),
  wallHeight: num(args["wall-height"], 512),
  walls: flag(args["no-walls"], false) ? false : true,
  ceiling: flag(args["no-ceiling"], false) ? false : true,
  groundThickness: num(args["ground-thickness"], 64),
  shape: str(args.shape, "auto"),
  skyname: str(args.skyname, "sky_l4d_c1_1"),
  polygon: args.polygon ? String(args.polygon) : null,
  polygonHeight: num(args["polygon-height"], 12),
  offline: args.offline ? String(args.offline) : null,
  compile: !!args.compile,
  game: str(args.game, "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2"),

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
  propSpacing: num(args["prop-spacing"], 22),          // 沿街道具间距（米）
  curbsOn: !!args["curbs"],                            // 路缘石（默认关：沿路段的薄缘石会让 vbsp 崩溃）
  laneOn: !flag(args["no-lane-marks"], false),          // 车道虚线
  buildingDetail: !flag(args["no-building-detail"], false), // 建筑雨棚/空调
  roadHeight: num(args["road-height"], 2),           // 道路面高出地面的 units
  greenHeight: num(args["green-height"], 1.5),
  waterAxis: num(args["water-height"], 3),

  // —— 尺寸与预算（防止地图过大导致 vbsp 失败 / 游戏崩溃）——
  maxSpan: num(args["max-span"], 520),        // 生成区域最大边长（米）；默认 520 ≈ 满足"最低 500×500"
  hardLimit: num(args["hard-limit"], 20000),  // 坐标硬上限（units，Source 世界 ±16384 ... 生成器留余量）
  route: !flag(args["no-route"], false),        // 默认非矩形（走廊+广场）；--no-route 可退回整块矩形
  gameplay: !flag(args["no-gameplay"], false), // 玩法层：安全屋/检查点/物资/丧尸刷新点
  routeWidth: num(args["route-width"], 90),   // 走廊宽度（米）
  routePlaza: num(args["route-plaza"], 55),   // 每个路径点广场边长（米）
  routeShape: str(args["route-shape"], "auto"), // line 折线 / loop 环形 / auto 随机
  noOsm: !!args["no-osm"],                    // 不依赖 OSM：内容全按路径程序化生成
  synthBuildings: num(args["synth-buildings"], 3), // 每个广场旁生成的建筑数（--no-osm 时生效）
  routeRise: num(args["route-rise"], 12),     // 起点→终点的高差（米），营造立体感；0 = 不做
  maxTrees: num(args["max-trees"], 1200),     // 树木数量上限（prop_static 太多会拖慢/崩溃）
  maxLamps: num(args["max-lamps"], 200),      // 路灯数量上限
  maxBrushes: num(args["max-brushes"], 5000), // 笔刷数量上限（超了会裁剪次要要素）
  noClamp: !!args["no-clamp"],                // 跳过尺寸钳制（不推荐）

  // —— 真实地形（DEM 高程）——
  terrain: !flag(args["no-terrain"], false),
  terrainCellM: num(args["terrain-cell"], 8),  // 8 m 格：比 16 m 明显更细腻      // 地形网格边长（米）
  terrainExagg: num(args["terrain-exaggerate"], 1), // 高度夸张倍数（1=真实）
  terrainZoom: num(args["terrain-zoom"], 15),       // DEM 瓦片层级（越大越精细、下载越多）
  noRocks: flag(args["no-rocks"], false),   // 默认撒岩石；--no-rocks 关闭\n  rocks: num(args.rocks, 0),                // 0 = 按面积自动\n  solidBuildings: flag(args["solid-buildings"], false),   // 整栋实心块（不可进入）
  terrainSource: str(args["terrain-source"], "dem"),   // dem=真实高程 / random=程序化起伏（MC 式）
  terrainStyle: str(args["terrain-style"], "auto"),   // auto|mountain|basin|valley|plain
  terrainAmp: num(args["terrain-amp"], 25),           // 程序化地形起伏幅度（米）
  terrainFeature: num(args["terrain-feature"], 220),
  terrainSeed: args["terrain-seed"] === undefined ? null : (Number(args["terrain-seed"]) | 0),   // 地貌尺度（米，越大越平缓）
  terrainMode: str(args["terrain-mode"], "wedges"),   // wedges=楔形体（密封稳定，默认）/ disp=位移面（省笔刷，但边缝易 leak）

  // —— 贴图与打包 ——
  genMaterials: !flag(args["no-gen-materials"], false), // 优先使用自动生成的贴图（若已生成）
  webTextures: flag(args["web-textures"], false),   // 默认关：联网照片贴图需先装进游戏，否则 Hammer 里是红黑格   // 优先使用联网抓取的真实照片贴图（web/*）
  package: !!args.package,                    // 打包成 addon .vpk（地图+材质一体）
  light: !!args.light,                        // 额外跑 vrad 烘焙光照/阴影（慢，但夜里/阴影才真实）
  installAddon: !!args["install-addon"],      // 打包后直接放进游戏 addons 目录
  openHammer: !!args["open-hammer"],          // 生成后用 Hammer++ 打开 VMF（VMF 是主产物）

  // 材质（均已核对存在）
  materialGround: str(args["material-ground"], "concrete/blend_sidewalk_01"),
  materialBuilding: str(args["material-building"], "plaster/plaster_ext_03"),
  materialWall: str(args["material-wall"], "dev/dev_measurewall01a"),
  materialRoad: str(args["material-road"], "concrete/blacktop_ext_02"),
  materialGrass: str(args["material-grass"], "nature/ground_grass02"),
  materialWater: str(args["material-water"], "sewage/urban_sewagewater01"),
  materialYard: str(args["material-yard"], "nature/dirt_ext_01"),
  materialShopfront: str(args["material-shopfront"], "coord2map/shopfront"),
  materialBuildingAlt: str(args["material-building-alt"], "coord2map/facade_concrete"),
  materialRoof: str(args["material-roof"], "coord2map/roof"),
  materialWindow: str(args["material-window"], "coord2map/window_glass"),
  materialCurb: str(args["material-curb"], "coord2map/curb"),
  materialLane: str(args["material-lane"], "coord2map/lane_mark"),
  materialAwning: str(args["material-awning"], "coord2map/shopfront"),
  // 光照/雾预设：day（白天）/ dusk（黄昏）/ overcast（阴天）
  preset: str(args.preset, "day"),
  // 天气与时段（auto = 按概率抽签；可手动锁定）
  weather: str(args.weather, "auto"),
  timeOfDay: str(args["time-of-day"], "auto"),
  weatherSeed: args["weather-seed"] === undefined ? null : (Number(args["weather-seed"]) | 0),
  seed: args.seed === undefined ? null : (Number(args.seed) | 0),   // 主种子：一处定、全图复现
  materialWallSky: !flag(args["solid-walls"], false),  // 默认边界墙用天空盒材质（看起来像远处天空，不是集装箱）
  interior: !flag(args["no-interior"], false),          // 室内结构：地板/隔墙/门洞/夹层/楼梯（默认开）
  skyHeight: num(args["sky-height"], 3072),  // 天花板相对地形最高点的高度（越大越"开放式"）
  edgeMargin: num(args["edge-margin"], 512),  // 边界墙向外推的距离（units），让墙不在游玩区内
  openWorld: flag(args["open-world"], true), // 无边界感：边界外推 + 天空很高 + 不开天花板（保留密封）

  // 模型（均已核对存在）
  // 植被：多种乔木 + 灌木 + 蕨类混着种，避免"清一色同一棵树"
  treeModels: str(args["tree-models"], [
    "models/props_foliage/mall_tree_medium01.mdl",
    "models/props_foliage/mall_tree_large01.mdl",
    "models/props_foliage/old_tree01.mdl",
    "models/props_foliage/swamp_cypress_medium01.mdl",
    "models/props_foliage/swamp_cypress_small01.mdl",
    "models/props_foliage/mall_bush01.mdl",
    "models/props_foliage/mall_bush02.mdl",
    "models/props_foliage/mall_fern01.mdl",
    "models/props_foliage/mall_grass_bush01.mdl",
    "models/props_foliage/urban_bush01.mdl",
  ].join(",")).split(",").map((s) => s.trim()).filter(Boolean),
  bushModel: str(args["bush-model"], "models/props_foliage/urban_bush01.mdl"),
  lampModel: str(args["lamp-model"], "models/props_urban/streetlight001.mdl"),
  verbose: !!args.verbose,
};
// 若已生成贴图（tool/gen-textures.mjs），且用户没显式指定材质，就用生成的中式材质
const GEN_MAT_DIR = join("tool", "generated", "materials", "coord2map");
if (opt.genMaterials && existsSync(join(GEN_MAT_DIR, "facade_tile.vtf"))) {
  if (args["material-building"] === undefined) opt.materialBuilding = "coord2map/facade_tile";
  if (args["material-ground"] === undefined) opt.materialGround = "coord2map/sidewalk_tile";
  if (args["material-road"] === undefined) opt.materialRoad = "coord2map/asphalt";
  if (args["material-grass"] === undefined) opt.materialGrass = "coord2map/grass";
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
    : (args["random-seed"] !== undefined ? (Number(args["random-seed"]) | 0) : Math.floor(Math.random() * 1e9));
  const idx = Math.abs(Math.floor(Math.sin(seed + 1) * 100000)) % RANDOM_CITIES.length;
  const city = RANDOM_CITIES[idx];
  const suffix = String(seed).slice(-4);
  opt.center = [city.lat, city.lon];
  if (args.name === undefined) opt.name = `${city.n}_${suffix}`;
  randomInfo = { city, seed };
}

if (!opt.out) opt.out = join("maps", `${opt.name}.vmf`);

// 兼容旧的 --preset（day/dusk/overcast）：没显式给 --time-of-day 时由它决定时段
if (args.preset !== undefined && args["time-of-day"] === undefined) {
  if (opt.preset === "overcast") {
    opt.timeOfDay = "day";
    if (args.weather === undefined) opt.weather = "overcast";
  } else if (opt.preset === "dusk") opt.timeOfDay = "dusk";
  else if (opt.preset === "night") opt.timeOfDay = "night";
  else opt.timeOfDay = "day";
}

// ---------------------------------------------------------------- 工具
const log = (m) => console.log(`[coord2map] ${m}`);
// 机器可读进度：GUI 解析这一行来画进度条/步骤
const prog = (pct, msg) => console.log(`##PROG|${Math.round(pct)}|${msg}`);
const cnCount = (s) => [...s].filter((c) => /[\u4e00-\u9fff]/.test(c)).length;

function parseHeightMeters(tags) {
  const raw = tags.height || tags["building:height"];
  if (raw) {
    const m = String(raw).match(/([\d.]+)\s*(m|ft|')?/i);
    if (m) {
      const v = Number(m[1]);
      if (!Number.isNaN(v) && v > 0) return /ft|'/i.test(m[2] || "") ? v * 0.3048 : v;
    }
  }
  const levels = Number(tags["building:levels"] || tags["building:levels:aboveground"] || 0);
  if (levels > 0) return levels * opt.floorHeight;
  return opt.defaultLevels * opt.floorHeight;
}

// —— 官方素材索引（tool/build-asset-index.mjs 生成；只含材质齐全的模型）——
let ASSET = null;
try {
  const idxPath = join("tool", ".cache", "asset-index.json");
  if (existsSync(idxPath)) ASSET = JSON.parse(readFileSync(idxPath, "utf8"));
} catch { ASSET = null; }
const pickFrom = (cat, fallback = []) => {
  const raw = (ASSET && ASSET.index && ASSET.index[cat]) ? ASSET.index[cat] : fallback;
  // 过滤只能用于 prop_physics 的碎片模型（*_chunk*），否则 vbsp 会删实体并刷错误
  const arr = raw.filter((m) => !/_chunk/i.test(m));
  return arr.length ? arr[Math.floor(Math.random() * arr.length)] : null;
};
const stats = { buildings: 0, exact: 0, hull: 0, bbox: 0, skipped: 0, totalArea: 0, minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity, maxZ: 0, roads: 0, roadSegs: 0, greens: 0, waters: 0, trees: 0, lamps: 0, roadLen: 0 };
const collected = []; // 预览：建筑
const collectedTrees = [];
const treeSpecs = [];      // 延迟发射：等建筑/安全屋都放完再统一剔穿模
const shelterSpots = [];   // 安全屋中心，树要避开
const collectedRoads = []; // 预览：道路中心线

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
  const halfX = (u((bbox.maxLon - bbox.minLon) * 111320 * Math.cos((((bbox.minLat + bbox.maxLat) / 2) * Math.PI) / 180)) / 2);
  const halfY = (u((bbox.maxLat - bbox.minLat) * 110540) / 2);
  const RECT = [-halfX, -halfY, halfX, halfY];

  // —— 可玩区域 ——
  // 默认整块矩形；--route 时改成"走廊 + 广场"的折线区域（非矩形）。
  // 区域用一组轴对齐矩形表示：判定简单、墙体好生成、也不会有凹多边形裁剪的坑。
  let REGION = [RECT];
  let routePts = null;
  let routeZones = [];
  let startRoomCenter = null;
  let endRoomCenter = null;
  if (opt.route) {
    const rr = mulberry32(hashSeed(bbox) ^ 0x9e3779b9);
    const spanX = halfX * 2, spanY = halfY * 2;
    const uOf = (m) => m * UNITS_PER_METER * opt.scale;
    const corridor = Math.min(uOf(opt.routeWidth), Math.min(spanX, spanY) * 0.5);
    const plaza = Math.min(uOf(opt.routePlaza), Math.min(spanX, spanY) * 0.6);

    // 端点：取对角两角、只留 4% 边距 —— 起点/终点尽可能远，且起点不在中心
    const startP = [-halfX + spanX * 0.04, -halfY + spanY * 0.04];
    const endP = [halfX - spanX * 0.04, halfY - spanY * 0.04];
    log(`路线端点：起点 (${(startP[0] / UNITS_PER_METER).toFixed(0)}m, ${(startP[1] / UNITS_PER_METER).toFixed(0)}m)`
      + ` → 终点 (${(endP[0] / UNITS_PER_METER).toFixed(0)}m, ${(endP[1] / UNITS_PER_METER).toFixed(0)}m)，`
      + `直线距离 ${(Math.hypot(endP[0] - startP[0], endP[1] - startP[1]) / UNITS_PER_METER).toFixed(0)} m`);
    const nx = -(endP[1] - startP[1]), ny = endP[0] - startP[0];
    const nlen = Math.hypot(nx, ny) || 1;

    // 线路形状：line(对角折线) / loop(环形，起点终点在同一条环上) / auto(随机)
    const shape = opt.routeShape === "auto" ? (rr() < 0.5 ? "line" : "loop") : opt.routeShape;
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
        const jitter = (rr() - 0.5) * Math.min(spanX, spanY) * 0.32;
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
    const zoneWidth = { street: 24, alley: 8, plaza: 45, finale: 60 };
    routeZones = [];
    // 先算每段宽度，再砌走廊：相邻段宽度不同时，拐角必须用"更宽的那条"补一块交界，
    // 否则窄段接宽段会留豁口，走进去就是死路。
    const cwOf = [];
    for (let i = 0; i < segCount; i++) {
      const z = zoneOf(i);
      const base = Math.min(uOf(z === "finale" ? zoneWidth.finale : zoneWidth[z] || opt.routeWidth), Math.min(spanX, spanY) * 0.5);
      // 走廊两侧再留出"建筑用地"（每侧 ≥12m 或走廊宽度的 55%），楼才有地方放、又不会压住路
      cwOf.push(base + Math.max(uOf(12), base * 0.55) * 2);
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
    REGION = REGION
      .map(([a, b, c, d]) => [Math.max(RECT[0], a), Math.max(RECT[1], b), Math.min(RECT[2], c), Math.min(RECT[3], d)])
      .filter(([a, b, c, d]) => c > a && d > b);
  }
  const inRegion = ([x, y]) => REGION.some(([a, b, c, d]) => x >= a && x <= c && y >= b && y <= d);
  const inRect = inRegion; // 所有"裁剪到生成区域"的判断统一走区域
  // 大图抽稀：路网笔刷太密会顶爆 MAX_MAP_PLANES，超过 380 m 时隔段生成
  const bigMap = (RECT[2] - RECT[0]) > 380 * UNITS_PER_METER * opt.scale;
  const roadStride = bigMap ? 3 : 1;
  // 超大图（>380m）路网笔刷会把 vb​sp 的 MAX_MAP_PLANES 顶爆 —— 直接降级为无路网，保证能编译出图
  if ((RECT[2] - RECT[0]) > 380 * UNITS_PER_METER * opt.scale && opt.roads) {
    opt.roads = false;
    log("⚠ 地图 > 380 m：已自动关闭道路层（Source 平面数上限），可用 --roads 强制开启但可能编译失败");
  }

  // 边界外扩量：地形也要铺到外扩后的范围，否则墙与地形之间会有缝 → 泄漏
  const margin = opt.openWorld ? opt.edgeMargin : 0;
  const TRECT = [RECT[0] - margin, RECT[1] - margin, RECT[2] + margin, RECT[3] + margin];

  // 地形铺满外扩后的 TRECT（否则地形边缘与墙之间那一圈没地板 → leaked）。
  // 路线模式下仍按可玩区域裁剪，外圈由底板 + 保险壳密封。
  const terrainRegion = opt.route ? REGION : [TRECT];
  const inTerrainCell = (x0, y0, x1, y1) =>
    terrainRegion.some(([a, b, c, d]) => x1 >= a && x0 <= c && y1 >= b && y0 <= d);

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
      const areaU = REGION.reduce((s, [a, b, c, d]) => s + Math.max(0, c - a) * Math.max(0, d - b), 0);
      const manualCell = opt.terrainCellM * UNITS_PER_METER * opt.scale;
      const terrainBudget = opt.terrainMode === "disp" ? 900 : 1200;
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
        log(`程序化地形（风格 ${stylePick}，种子 ${tSeed}，幅度 ${opt.terrainAmp} m，尺度 ${opt.terrainFeature} m）`);
        heights = buildProceduralHeights({
          rect: TRECT, cellUnits, seed: tSeed, style: stylePick,
          amplitude: opt.terrainAmp, featureM: opt.terrainFeature, tilt,
          valleyAngle: (tSeed % 628) / 100,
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
      if (heights) {
        log(`高程范围 ${heights.minElev.toFixed(1)} ~ ${heights.maxElev.toFixed(1)} m，落差 ${(heights.maxElev - heights.minElev).toFixed(1)} m（放大 ${opt.terrainExagg}×）`);
      } else {
        log("⚠ 高程获取失败，退回平地");
      }
      }
    } catch (e) {
      log(`⚠ 高程获取失败（${e.message}），退回平地`);
    }
  }
  const H = (x, y) => (heights ? (heights.surfaceHeightAt ? heights.surfaceHeightAt(x, y) : heights.heightAt(x, y)) : 0);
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
    scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    for (const el of raw.elements || []) {
      const t = el.tags || {};
      if (el.type === "way" && el.geometry) {
        const pts = el.geometry.map((g) => [g.lat, g.lon]);
        if (t.building) scene.buildings.push({ id: el.id, tags: t, ring: pts });
        else if (t.highway) scene.roads.push({ id: el.id, tags: t, line: pts });
        else if (t.natural === "water" || t.waterway === "riverbank") scene.waters.push({ id: el.id, tags: t, ring: pts });
        else if (t.landuse || t.leisure) scene.greens.push({ id: el.id, tags: t, ring: pts });
      } else if (el.type === "node") {
        if (t.natural === "tree") scene.trees.push({ id: el.id, lat: el.lat, lon: el.lon, tags: t });
        else if (t.highway === "street_lamp") scene.lamps.push({ id: el.id, lat: el.lat, lon: el.lon, tags: t });
      }
    }
    log(`离线数据：建筑 ${scene.buildings.length} / 道路 ${scene.roads.length} / 绿地 ${scene.greens.length} / 水面 ${scene.waters.length} / 树 ${scene.trees.length}`);
  } else if (opt.noOsm) {
    // 不依赖现实数据：只按路径生成，建筑/道具全部自己造
    scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    log("合成模式（--no-osm）：不使用 OSM 数据，内容全部围绕路径程序化生成");
  } else {
    prog(24, "从 OpenStreetMap 抓取建筑/道路/绿地");
    log(`向 OpenStreetMap 查询（${(bbox.maxLat - bbox.minLat).toFixed(5)}° × ${(bbox.maxLon - bbox.minLon).toFixed(5)}°）…`);
    try {
      scene = await fetchScene(bbox, { cacheDir: "tool/.cache" });
      log(`建筑 ${scene.buildings.length} / 道路 ${scene.roads.length} / 绿地 ${scene.greens.length} / 水面 ${scene.waters.length} / 树 ${scene.trees.length} / 路灯 ${scene.lamps.length}${scene.cached ? "（缓存）" : ""}`);
    } catch (e) {
      // Overpass 挂掉（504/超时/限流）不应该让整张图失败：自动退回合成模式，照样出可玩地图
      log(`⚠ OSM 抓取失败（${String(e.message).split("\n")[0]}）—— 自动切换为合成模式（--no-osm），内容按路径程序化生成`);
      opt.noOsm = true;
      stats.osmFallback = true;
      scene = { buildings: [], roads: [], greens: [], waters: [], trees: [], lamps: [] };
    }
  }

  const doc = new VmfDoc({ skyname: opt.skyname });
  const obstacles = [];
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
  const rng = mulberry32(masterSeed);

  // —— 天气 / 时段（在几何生成之前定下来，雪天要换地面材质）——
  const wSeed = opt.weatherSeed === null ? masterSeed : opt.weatherSeed;
  const wx = decideWeather({
    weather: opt.weather, time: opt.timeOfDay, seed: wSeed,
    rng: mulberry32(wSeed),
  });
  log(`天气：${wx.weatherLabel}（${wx.weather}） · 时段：${wx.timeLabel}（${wx.time}）`
    + `${opt.weather === "auto" || opt.timeOfDay === "auto" ? ` · 抽签种子 ${wSeed}` : ""}`);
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
  for (const b of scene.buildings) {
    let poly = clipPolyToRect(dedupe(b.ring.map(toU)), RECT); // 先裁到外接矩形
    if (poly.length < 3) { stats.skipped++; continue; }
    // 非矩形区域：只要建筑重心落在可玩区域内才保留
    {
      let sx = 0, sy = 0;
      for (const p of poly) { sx += p[0]; sy += p[1]; }
      if (!inRegion([sx / poly.length, sy / poly.length])) { stats.skipped++; continue; }
    }
    poly = ensureCCW(poly);
    const areaUnits = Math.abs(signedArea(poly));
    const areaM2 = areaUnits / (UNITS_PER_METER * UNITS_PER_METER * opt.scale * opt.scale);
    if (areaM2 < opt.minArea) { stats.skipped++; continue; }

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
    const bBase = Math.round(H(bcx, bcy)) - 8;
    const z1 = Math.max(bBase + u(Math.min(parseHeightMeters(b.tags), opt.maxHeight)), bBase + 16);
    const totalH = z1 - bBase;
    // 三段：底层商铺(约 4 m) / 上部立面 / 屋顶女儿墙 —— 比单个盒子真实得多
    // 底层净高至少 192 units（4.9 m）：给玩家 72 高 + 跳跃 + 门楣留足空间，人能站进去
    const gh = Math.max(192, Math.min(SPEC.interiorCeiling * 1.5, totalH * 0.6));
    const roofT = Math.max(8, Math.min(u(0.6), totalH * 0.06));
    const bodyTop = z1 - roofT;
    const facadeAlt = (Math.floor((bcx + bcy) / 500) % 2 === 0) ? opt.materialBuildingAlt : opt.materialBuilding;
    // 底层商铺
    {
      const t = Math.max(10, u(0.4));
      const doorW = SPEC.doorWidth;
      const doorH = Math.min(gh - 8, SPEC.doorHeight);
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
          if (L2 < doorW * 2.2) continue;
          const nx2 = (B2[1] - A2[1]) / (L2 || 1), ny2 = -(B2[0] - A2[0]) / (L2 || 1);
          const facing = nx2 * toward[0] + ny2 * toward[1];
          const score = facing * 2 + Math.min(1, L2 / u(12));
          if (score > bestScore) { bestScore = score; doorEdge = i; bestL = L2; }
        }
      }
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
        const seg = (s0, s1, z0, z1b) => {
          const p0 = [A2[0] + ux2 * s0, A2[1] + uy2 * s0];
          const p1 = [A2[0] + ux2 * s1, A2[1] + uy2 * s1];
          const q = [p0, p1, inward(p1), inward(p0)];
          let a = 0;
          for (let i = 0; i < 4; i++) { const X = q[i], Y = q[(i + 1) % 4]; a += X[0] * Y[1] - Y[0] * X[1]; }
          if (Math.abs(a / 2) < 6) { stats.wallSkipped = (stats.wallSkipped || 0) + 1; return; }  // 太窄的墙跳过，避免退化笔刷
          doc.prism(q, z0, z1b, wallMats);
        };
        // 两处门洞：主门 + 对边门 —— 保证不管从哪边来都能进屋，不会出现"封死的空心楼"
        const edgeCount = usePoly.length;
        const doorEdge2 = (doorEdge + Math.floor(edgeCount / 2)) % edgeCount;
        if ((i === doorEdge || i === doorEdge2) && L2 > doorW * 2.2) {
          const s0 = (L2 - doorW) / 2;
          seg(0, s0, bBase, bBase + gh);
          seg(s0 + doorW, L2, bBase, bBase + gh);
          const lp0 = [A2[0] + ux2 * s0, A2[1] + uy2 * s0];
          const lp1 = [A2[0] + ux2 * (s0 + doorW), A2[1] + uy2 * (s0 + doorW)];
          doc.prism([lp0, lp1, [lp1[0] + ix * t, lp1[1] + iy * t], [lp0[0] + ix * t, lp0[1] + iy * t]], bBase + doorH, bBase + gh, wallMats);
          stats.doors = (stats.doors || 0) + 1;
        } else { seg(0, L2, bBase, bBase + gh); }
      }
      doc.prism(usePoly, bBase + gh, bBase + gh + Math.max(8, u(0.25)), { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" });

      // —— 室内结构：平整地板 + 两道隔墙（都留门洞），保证"能进、能走、不是空盒子" ——
      // 巨型 footprint（OSM 把一片街区合成一个多边形）不做室内：否则会生成"整张图一个大房间"
      const _pxs = usePoly.map((q) => q[0]), _pys = usePoly.map((q) => q[1]);
      const _bw = Math.max(..._pxs) - Math.min(..._pxs), _bd = Math.max(..._pys) - Math.min(..._pys);
      const tooBig = _bw > u(60) || _bd > u(60) || areaUnits > u(70) * u(70);
      if (tooBig) { stats.giantBuildings = (stats.giantBuildings || 0) + 1; }
      if (opt.interior && !tooBig && areaUnits > u(18) * u(18)) {
        const floorMats = { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };
        doc.prism(usePoly, bBase - 12, bBase + 2, floorMats);   // 地板，盖住地形起伏
        const xs2 = usePoly.map((p) => p[0]), ys2 = usePoly.map((p) => p[1]);
        const minx = Math.min(...xs2), maxx = Math.max(...xs2);
        const miny = Math.min(...ys2), maxy = Math.max(...ys2);
        const wt = SPEC.wallThickness, doorGap = SPEC.doorGap, inset = 28;
        const wallTop = bBase + gh - 12;
        doc.beginDetail();   // 隔墙属于装饰层，编进 func_detail 省面数
        if (maxx - minx > u(6)) {
          const mx2 = (minx + maxx) / 2, my2 = (miny + maxy) / 2;
          doc.box(mx2 - wt / 2, miny + inset, bBase + 2, mx2 + wt / 2, my2 - doorGap / 2, wallTop, wallMats);
          doc.box(mx2 - wt / 2, my2 + doorGap / 2, bBase + 2, mx2 + wt / 2, maxy - inset, wallTop, wallMats);
          stats.rooms = (stats.rooms || 0) + 2;
        }
        if (maxy - miny > u(6)) {
          const mx2 = (minx + maxx) / 2, my2 = (miny + maxy) / 2;
          doc.box(minx + inset, my2 - wt / 2, bBase + 2, mx2 - doorGap / 2, my2 + wt / 2, wallTop, wallMats);
          doc.box(mx2 + doorGap / 2, my2 - wt / 2, bBase + 2, maxx - inset, my2 + wt / 2, wallTop, wallMats);
          stats.rooms = (stats.rooms || 0) + 2;
        doc.endDetail();
        }
      }
      // —— 夹层 + 楼梯 + 家具（都在多边形内部收缩后的范围内，绝不外溢）——
      if (opt.interior) {
        const cx2 = usePoly.reduce((s, p) => s + p[0], 0) / usePoly.length;
        const cy2 = usePoly.reduce((s, p) => s + p[1], 0) / usePoly.length;
        const shrink = (f) => usePoly.map((pt) => [cx2 + (pt[0] - cx2) * f, cy2 + (pt[1] - cy2) * f]);
        const inner = shrink(0.62);
        // —— 多层：按 192 层高向上叠楼板，层间用楼梯井连通（规格：层高192 / 梯宽128 / 每级16高32深）——
        const innerMats = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
        const stairMats = { top: "coord2map/sidewalk_tile", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
        const storyH = 192;
        const storyN = Math.max(1, Math.min(4, Math.floor((totalH - gh - 48) / storyH)));
        // 每层楼板（逐层内收一点，形成退台），并在第一角留 192×192 楼梯井
        for (let f = 1; f <= storyN; f++) {
          const z = bBase + gh + (f - 1) * storyH;
          if (z + 16 > bBase + totalH - 32) break;
          const slab = inner.map(([px, py]) => [cx2 + (px - cx2) * (1 - f * 0.04), cy2 + (py - cy2) * (1 - f * 0.04)]);
          // 楼板避开楼梯井：用两块矩形拼（横条 + 竖条）
          const xs = slab.map((q) => q[0]), ys = slab.map((q) => q[1]);
          const sx0 = Math.min(...xs), sx1 = Math.max(...xs), sy0 = Math.min(...ys), sy1 = Math.max(...ys);
          const holeX0 = sx0, holeX1 = Math.min(sx0 + 192, sx1 - 32);
          const holeY0 = sy0, holeY1 = Math.min(sy0 + 192, sy1 - 32);
          if (holeX1 > holeX0 + 32 && holeY1 > holeY0 + 32) {
            doc.box(sx0, holeY1, z, sx1, sy1, z + 16, innerMats);          // 后条
            doc.box(holeX1, sy0, z, sx1, holeY1, z + 16, innerMats);        // 侧条
            doc.box(sx0, sy0, z, holeX1, holeY1, z + 16, { top: "TOOLS/TOOLSNODRAW", side: innerMats.side, bottom: "TOOLS/TOOLSNODRAW" } && innerMats);
          } else if (sx1 > sx0 + 32 && sy1 > sy0 + 32) {
            doc.box(sx0, sy0, z, sx1, sy1, z + 16, innerMats);
          }
          stats.floors = (stats.floors || 0) + 1;
          // 窗洞贴片：每层在两条对边上各开一扇 64×96 的窗（窗台高 96），用玻璃材质表现
          {
            const winMats = { top: opt.materialWindow, side: opt.materialWindow, bottom: "TOOLS/TOOLSNODRAW" };
            const midY = (holeY1 + sy1) / 2;
            const winZ0 = z + 96, winZ1 = winZ0 + 96;
            doc.box(sx0, midY - 32, winZ0, sx0 + 8, midY + 32, winZ1, winMats);
            doc.box(sx1 - 8, midY - 32, winZ0, sx1, midY + 32, winZ1, winMats);
            stats.windows = (stats.windows || 0) + 2;
          }
          // 层间楼梯：12 级 × 16 高，沿 y 方向，宽 128，贴着楼梯井边
          const steps = 12, rise = storyH / steps, run = 32;
          for (let s = 0; s < steps; s++) {
            const zz = z + s * rise;
            const y0 = holeY0 + (s * run) % Math.max(run, holeY1 - holeY0 - run);
            doc.box(holeX0, Math.min(y0, y0 + run), zz, holeX0 + 128, Math.min(y0, y0 + run) + run, zz + rise, stairMats);
          }
          stats.stairs = (stats.stairs || 0) + 1;
          // 每层 1 盏灯
          doc.entity("light", {
            origin: `${r2(cx2)} ${r2(cy2)} ${r2(z + storyH - 48)}`,
            _light: "255 240 210 220", _distance: "420", _lightHDR: "-1 -1 -1 1",
          });
        }
        // 家具：夹层下、地面上的 2~3 件道具
        for (let f2 = 0; f2 < 3; f2++) {
          const t = 0.2 + Math.random() * 0.6;
          const j = Math.floor(Math.random() * inner.length);
          const A4 = inner[j], B4 = inner[(j + 1) % inner.length];
          const fx = A4[0] + (B4[0] - A4[0]) * t, fy = A4[1] + (B4[1] - A4[1]) * t;
          const mdl = pickFrom(["crate", "trash", "bench"][f2 % 3]);
          if (mdl) {
            doc.entity("prop_static", { model: mdl, origin: `${r2(fx)} ${r2(fy)} ${r2(bBase + 4)}`, angles: `0 ${(Math.random() * 360).toFixed(0)} 0`, skin: "0", solid: "6" });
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
    let zc = bBase + gh;
    let fi = 0;
    while (zc + wallU + winU <= bodyTop) {
      doc.prism(usePoly, zc, zc + wallU, { top: facadeAlt, side: facadeAlt, bottom: "TOOLS/TOOLSNODRAW" });
      zc += wallU;
      doc.prism(usePoly, zc, zc + winU, { top: opt.materialWindow, side: opt.materialWindow, bottom: "TOOLS/TOOLSNODRAW" });
      zc += winU;
      fi++;
      if (fi > 40) break;
    }
    if (zc < bodyTop) doc.prism(usePoly, zc, bodyTop, { top: facadeAlt, side: facadeAlt, bottom: "TOOLS/TOOLSNODRAW" });
    stats.floors = (stats.floors || 0) + fi;
    // 屋顶 + 女儿墙
    doc.prism(usePoly, bodyTop, z1, { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" });
    {
      // 女儿墙：沿每条边向内砌 16 厚、64 高的矮墙，天台可站人且不会掉下去
      const parapet = { top: opt.materialRoof, side: opt.materialRoof, bottom: "TOOLS/TOOLSNODRAW" };
      const nP = usePoly.length;
      for (let i = 0; i < nP; i++) {
        const A = usePoly[i], B = usePoly[(i + 1) % nP];
        const ex = B[0] - A[0], ey = B[1] - A[1];
        const L = Math.hypot(ex, ey);
        if (L < 32) continue;
        const ux = ex / L, uy = ey / L;
        const nx = -uy, ny = ux, th = 16;
        doc.prism([A, B, [B[0] + nx * th, B[1] + ny * th], [A[0] + nx * th, A[1] + ny * th]], bodyTop, bodyTop + 64, parapet);
      }
      // 天台出口盖：楼梯井上方盖一块，避免从天上掉进楼里
      const cxT = usePoly.reduce((s2, q) => s2 + q[0], 0) / nP;
      const cyT = usePoly.reduce((s2, q) => s2 + q[1], 0) / nP;
      doc.box(cxT - 96, cyT - 96, bodyTop + 64, cxT + 96, cyT + 96, bodyTop + 96, parapet);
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
          const s = Math.random() * (len - w);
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
          const s = u(1) + Math.random() * Math.max(u(1), len - u(2));
          const px = A[0] + ux * s, py = A[1] + uy * s;
          const zc = bBase + gh + Math.random() * Math.max(u(2), bodyTop - bBase - gh - u(1));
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
          roadCells.add(roadKey);
          // 道路贴地形：四角各自取高度。注意必须拆成两个三角形 ——
          // 四点贴地形后通常不共面，整块会成为"凹笔刷"，vbsp 会拒绝（FindPortalSide 报错）。
          const rpts = q.map(([x, y]) => ({ x, y, z: H(x, y) + opt.roadHeight }));
          const rBase = Math.min(...rpts.map((pt) => pt.z)) - 48;
          const rm = { top: opt.materialRoad, side: opt.materialRoad, bottom: "TOOLS/TOOLSNODRAW" };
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
              const dash = u(3), gap = u(5), halfW = u(0.22);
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
      for (const [a, b] of segs) {
        stats.roadLen += Math.hypot(b[0] - a[0], b[1] - a[1]) / UNITS_PER_METER / opt.scale;
        collectedRoads.push([a, b]);
      }
    }
  }

  prog(66, "生成绿地与水面");
  // 5) 绿地 / 水面
  const greens = [];
  if (opt.greens) {
    for (const g of scene.greens) {
      const poly = patchPolygon(clipPolyToRect(g.ring.map(toU), RECT));
      if (!poly) continue;
      doc.prism(poly, 0, opt.greenHeight, { top: opt.materialGrass, side: opt.materialGrass, bottom: "TOOLS/TOOLSNODRAW" });
      greens.push(poly);
      stats.greens++;
    }
  }
  if (opt.waters) {
    for (const w of scene.waters) {
      const poly = patchPolygon(clipPolyToRect(w.ring.map(toU), RECT));
      if (!poly) continue;
      doc.prism(poly, 0, opt.waterAxis, { top: opt.materialWater, side: opt.materialWater, bottom: "TOOLS/TOOLSNODRAW" });
      stats.waters++;
    }
  }

  prog(74, "栽种树木（真实模型）");
  // 6) 树木（真实模型）
  if (opt.trees) {
    let treeCapped = 0;
    const place = (x, y, kind) => {
      if (!inRect([x, y])) return;                       // 只放在生成区域内
      if (!occFree(x, y, Math.max(20, u(1.4)))) { stats.treeOverlap = (stats.treeOverlap || 0) + 1; return; }
      if (inBuilding(x, y, 30)) { stats.treeInBuilding = (stats.treeInBuilding || 0) + 1; return; }
      if (onRoad(x, y, 90)) { stats.treeOnRoad = (stats.treeOnRoad || 0) + 1; return; } // 树不许长在路面上
      occAdd(x, y, Math.max(20, u(1.4)));
      if (stats.trees >= opt.maxTrees) { stats.treesCapped = (stats.treesCapped || 0) + 1; return; }  // 数量上限
      // 用人工核对过的模型清单；素材索引里的 tree_trunk 之类是配件模型，prop_static 会加载失败
      const treePool = opt.treeModels;
      const models = treePool;
      const mdl = models[Math.floor(rng() * models.length) % models.length];
      const rot = (rng() * 360).toFixed(1);
      // 城市尺度：树不要巨大化（官图行道树多在 0.45~0.75 倍）
      // 巨大树种（沼泽柏/老树）额外缩小，行道树保持城市尺度
      const bigTree = /old_tree|swamp_cypress|tree_large/i.test(mdl);
      const baseScale = bigTree ? 0.22 + rng() * 0.12 : 0.45 + rng() * 0.25;
      const s = Number(baseScale.toFixed(2));
      // 延迟发射：等建筑/安全屋都放完，再统一剔除穿模的树
      treeSpecs.push({ mdl, x, y, z: H(x, y) + 4, rot, s });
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
      while (stats.trees < targetTrees && tries < targetTrees * 12) {
        tries++;
        const x = TRECT[0] + rng() * (TRECT[2] - TRECT[0]), y = TRECT[1] + rng() * (TRECT[3] - TRECT[1]);
        if (!inRect([x, y]) || onRoad(x, y, 130)) continue;
        place(x, y);
      }
    }
  }

  prog(82, "布置路灯");
  // 7) 路灯（真实模型 + 光源）
  if (opt.lamps) {
    let lampCapped = 0;
    const place = (x, y) => {
      if (!inRect([x, y])) return;
      if (stats.lamps >= opt.maxLamps) { stats.lampsCapped = (stats.lampsCapped || 0) + 1; return; }
      if (!occFree(x, y, Math.max(16, u(0.7)))) return;
      if (inBuilding(x, y, 24)) return;   // 灯杆不许插进楼里
      if (onRoad(x, y, 40)) { stats.lampOnRoad = (stats.lampOnRoad || 0) + 1; return; } // 灯杆不许插在路面上
      occAdd(x, y, Math.max(16, u(0.7)));
      const lz = H(x, y);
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
            const side = (Math.round(t / step) % 2 === 0 ? 1 : -1) * u(3.5);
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
  if (opt.propsOn) {
    const streetProps = [
      "models/props_urban/fire_hydrant001.mdl",
      "models/props_urban/planter001_128.mdl",
      "models/props_signs/sign_street_01.mdl",
      "models/props_fairgrounds/stadium_bench.mdl",
      "models/props_fairgrounds/fairgrounds_ashtray001.mdl",
      "models/props_street/trafficlight01.mdl",
      "models/props_buildings/bus_stop.mdl",
      "models/props_downtown/booth01.mdl",
    ];
    const greenProps = [
      "models/props_fairgrounds/stadium_bench.mdl",
      "models/props_urban/planter001_192.mdl",
      "models/props_foliage/mall_pot_large01.mdl",
    ];
    const placeProp = (mdl, x, y, yaw) => {
      doc.entity("prop_static", { model: mdl, origin: `${r2(x)} ${r2(y)} ${r2(H(x, y))}`, angles: `0 ${yaw.toFixed(1)} 0`, skin: "0", solid: "6" });
      stats.props = (stats.props || 0) + 1;
    };
    const blocked = (x, y, pad) => obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);

    for (const [a, b] of collectedRoads) {
      const segLen = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (segLen < u(6)) continue;
      const ux = (b[0] - a[0]) / segLen, uy = (b[1] - a[1]) / segLen;
      const nx = -uy, ny = ux;
      const step = u(opt.propSpacing);
      for (let s = step * 0.6; s < segLen; s += step) {
        for (const sgn of [1, -1]) {
          if (rng() > 0.55) continue;   // 稀疏一点，别太满
          const off = u(3.2);
          const x = a[0] + ux * s + nx * off * sgn;
          const y = a[1] + uy * s + ny * off * sgn;
          if (!inRect([x, y]) || blocked(x, y, u(1.5))) continue;
          const mdl = pickFrom(rng() < 0.5 ? "bench" : "trash") || pickFrom("sign") || pickFrom("hydrant") || streetProps[Math.floor(rng() * streetProps.length) % streetProps.length];
          placeProp(mdl, x, y, rng() * 360);
        }
      }
    }
    // 车辆：沿道路内侧随机停放
    for (const [a, b] of collectedRoads) {
      if (rng() > 0.10) continue;
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < u(12)) continue;
      const t = 0.2 + rng() * 0.6;
      const x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t;
      if (!inRect([x, y]) || blocked(x, y, u(3))) continue;
      const mdl = pickFrom("car");
      if (mdl) placeProp(mdl, x, y, (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI + 90 + (rng() - 0.5) * 8);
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
    // 地形笔刷编进 func_detail：外壳（底板/边界墙/天花板）已经密封整个体积，
    // 地形不需要参与 vis 计算。这样 portal 数量大幅下降，vvis 快一个数量级。
    doc.beginDetail();
    const brushes = useDisp
      ? heights.buildDisp(doc, { top: opt.materialGrass, side: opt.materialYard }, { maskCell: inTerrainCell })
      : heights.build(doc, { top: opt.materialGrass, side: opt.materialYard }, { maskCell: inTerrainCell });
    stats.terrainDetail = doc.endDetail();
    stats.terrainBrushes = brushes;
    stats.terrainRelief = heights.maxElev - heights.minElev;
    // 底板：把整个包围盒在 −320..−256 封一层，防止地形边缘与墙之间有缝导致 leaked
    if (opt.route) {
      doc.box(gx0, gy0, -320, gx1, gy1, -256, {
        top: "TOOLS/TOOLSNODRAW", side: "TOOLS/TOOLSNODRAW", bottom: "TOOLS/TOOLSNODRAW",
      });
    }
  } else {
    doc.box(gx0, gy0, -opt.groundThickness, gx1, gy1, 0, {
      top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW",
    });
  }

  // 9) 边界墙 + 天花板（防泄漏）；墙从地形基面一直封到最高处
  const topZ = Math.max(opt.wallHeight, terrainTop + stats.maxZ + 128, terrainTop + 512);
  // "开放式"：顶部封到很高的天空层，边界向外推，游玩区内看不到"盒子感"
  const skyTop = topZ + (opt.openWorld ? opt.skyHeight : 32);
  if (opt.walls) {
    const t = 64, baseZ = terrainBottom;              // 墙厚 64：更实体，不像薄片
    const wallMat = opt.materialWallSky ? "TOOLS/TOOLSSKYBOX" : opt.materialWall;
    const m = { top: wallMat, side: wallMat, bottom: wallMat };
    if (!opt.route) {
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
      // 保险壳：区域墙是阶梯状的，接缝处万一有缝就会 leaked；外面再套一层天空盒墙彻底封死。
      // 按 ≤2048 分块，避免整面巨型墙在 vbsp 里引发 FindPortalSide。
      {
        const TILE = 2048;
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
  if (opt.ceiling) {
    const sky = { top: "TOOLS/TOOLSSKYBOX", side: "TOOLS/TOOLSSKYBOX", bottom: "TOOLS/TOOLSSKYBOX" };
    // 天花板分块（2048），避免一整块巨型 brush 引发 FindPortalSide
    const CT = 2048;
    for (let cx2 = gx0 - 32; cx2 < gx1 + 32; cx2 += CT) {
      for (let cy2 = gy0 - 32; cy2 < gy1 + 32; cy2 += CT) {
        doc.box(cx2, cy2, skyTop, Math.min(cx2 + CT, gx1 + 32), Math.min(cy2 + CT, gy1 + 32), skyTop + 32, sky);
      }
    }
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
  if (routePts && routePts.length) start = [routePts[0][0], routePts[0][1]];
  // 安全屋不必在路中心：沿"背离路线"方向后撤，让出主通道，门朝路开
  {
    const nxt = routePts && routePts.length > 1 ? routePts[1] : [cx, cy];
    const dx = nxt[0] - start[0], dy = nxt[1] - start[1];
    const L = Math.hypot(dx, dy) || 1;
    const cand = [start[0] - (dx / L) * 320, start[1] - (dy / L) * 320];
    startRoomCenter = inRegion(cand) ? cand : [start[0], start[1]];
  }
  const startZ = H(startRoomCenter[0], startRoomCenter[1]) + 32;
  doc.entity("info_player_start", { origin: `${r2(startRoomCenter[0])} ${r2(startRoomCenter[1])} ${r2(startZ)}`, angles: "0 0 0" });
  // —— 光照 / 雾 / 天气（由 lib/weather.mjs 统一换算）——
  doc.entity("light_environment", {
    origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 64)}`,
    angles: "0 0 0", pitch: wx.pitch,
    _light: wx.light, _ambient: wx.ambient,
    _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1",
  });
  if (wx.sun) {
    doc.entity("env_sun", {
      origin: `${r2(cx)} ${r2(cy)} ${r2(topZ + 512)}`,
      angles: "0 200 0", pitch: wx.pitch,
      // 【R438】env_sun 只解析 rendercolor；suncolor 是死键。
      rendercolor: `${wx.sunColor[0]} ${wx.sunColor[1]} ${wx.sunColor[2]}`,
      size: String(wx.sunSize), overlaysize: "0",
    });
  }
  doc.entity("env_fog_controller", {
    origin: `${r2(cx)} ${r2(cy)} ${r2(topZ - 128)}`,
    fogcolor: wx.fog, fogcolor2: wx.fog,
    fogdir: "1 0 0",
    fogstart: String(wx.fogStart), fogend: String(wx.fogEnd),
    // 2026-11-22：远裁从 fogend+2000 收紧到 fogend+1000，和正式生成器保持一致
    fogmaxdensity: "1", farz: String(wx.fogEnd + 1000),
    fogenable: "1",
  });

  // 降水：func_precipitation 是一个"笔刷实体"，覆盖整张图（雨/雪都用它）
  if (wx.precip) {
    const p = wx.precip;
    doc.brushEntity("func_precipitation", {
      preciptype: String(p.type),                       // 0=雨 1=雪
      rendercolor: `${p.color[0]} ${p.color[1]} ${p.color[2]}`,
      renderamt: String(p.alpha),
      minSpeed: String(p.minSpeed), maxSpeed: String(p.maxSpeed),
      spawnrate: p.type === 1 ? "700" : "1200",
    }, [gx0, gy0, terrainBottom, gx1, gy1, topZ], "TOOLS/TOOLSNODRAW");
    stats.precip = p.type === 1 ? "snow" : "rain";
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

    // 简易安全屋：三面实墙 + 正面留门洞 + 天花板 + 内部灯
    const occAt = (x, y, pad) => obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);
    // 在 footprint 内采样取最低地形 —— 安全屋绝不悬空、也不半截埋进坡里
    const groundMin = (cx0, cy0, hx, hy) => {
      let m = H(cx0, cy0);
      for (const dx of [-hx, 0, hx]) for (const dy of [-hy, 0, hy]) m = Math.min(m, H(cx0 + dx, cy0 + dy));
      return m;
    };
    const shed = (sx, sy) => {
      const half = 200, th = SPEC.wallThickness, hgt = SPEC.safeRoom.h, doorW = SPEC.doorWidth;
      const z0 = Math.floor(groundMin(sx, sy, half, half)) - 16, z1 = z0 + hgt;
      const m = { top: opt.materialGround, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };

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
      doc.box(sx - half, sy - half, z1, sx + half, sy + half, z1 + th, m); // 天花板
      // 地板：把室内垫平（z0−24 ~ z0+4），坡地上也不会一脚踩进土里
      doc.box(sx - half, sy - half, z0 - 24, sx + half, sy + half, z0 + 4, m);
      // 门口台阶，保证能走出去（地形起伏时不会卡在门槛）
      doc.box(sx - 96, sy - 96, z0 - 16, sx + 96, sy + 96, z0 + 2, m);
      doc.entity("light", {
        origin: `${r2(sx)} ${r2(sy)} ${r2(z1 - 24)}`,
        _light: "255 236 200 320", _lightHDR: "-1 -1 -1 1", _distance: "420",
      });
      shelterSpots.push([sx, sy]);
      stats.shelters = (stats.shelters || 0) + 1;
      stats.shelterDoors = stats.shelterDoors || {};
      stats.shelterDoors[best.k] = (stats.shelterDoors[best.k] || 0) + 1;
    };

    // 起点安全屋（压到建筑里就不建：宁可露天开局，也不要出生点被楼包住）
    if (!occAt(startRoomCenter[0], startRoomCenter[1], 300)) shed(startRoomCenter[0], startRoomCenter[1]);
    else {
      stats.shedSkipped = (stats.shedSkipped || 0) + 1;
      log("⚠ 出生点附近有建筑，跳过起始安全屋（避免把玩家围死）");
    }

    // 检查点：路线中间每个拐点一个 info_player_start（官图就是这样区分起点/检查点的）
    for (let i = 1; i < rp.length - 1; i++) {
      const px = rp[i][0], py = rp[i][1];
      doc.entity("info_player_start", {
        origin: `${r2(px)} ${r2(py)} ${r2(H(px, py) + 32)}`, angles: "0 0 0",
      });
      stats.checkpoints = (stats.checkpoints || 0) + 1;
    }
    // 终点安全屋（同样后撤离开路中线，门朝路；压到建筑里就不建）
    const endP = rp[rp.length - 1];
    {
      const prev = rp[rp.length - 2] || endP;
      const dx = endP[0] - prev[0], dy = endP[1] - prev[1];
      const L = Math.hypot(dx, dy) || 1;
      const cand = [endP[0] + (dx / L) * 320, endP[1] + (dy / L) * 320];
      endRoomCenter = inRegion(cand) ? cand : [endP[0], endP[1]];
    }
    if (!occAt(endRoomCenter[0], endRoomCenter[1], 300)) shed(endRoomCenter[0], endRoomCenter[1]);
    else stats.shedSkipped = (stats.shedSkipped || 0) + 1;

    // —— 规格实体：weapon×5 / ammo×3 / pill×2 / trigger_once×2 ——
    {
      const pick = (arr, k) => arr[Math.floor(k * arr.length) % arr.length] || arr[0];
      const spots = [];
      for (let i = 1; i < rp.length; i++) {
        const [ax, ay] = rp[i - 1], [bx2, by2] = rp[i];
        spots.push([ax + (bx2 - ax) * 0.35, ay + (by2 - ay) * 0.35]);
        spots.push([ax + (bx2 - ax) * 0.7, ay + (by2 - ay) * 0.7]);
      }
      if (!spots.length) spots.push([cx, cy]);
      const put = (cls, pt, ang) => {
        if (!inRegion(pt)) return;
        doc.entity(cls, { origin: `${r2(pt[0])} ${r2(pt[1])} ${r2(H(pt[0], pt[1]) + 16)}`, angles: `0 ${ang} 0` });
      };
      for (let i = 0; i < 5; i++) put("weapon_rifle_spawn", pick(spots, i * 0.37 + 0.1), rng() * 360);
      for (let i = 0; i < 3; i++) put("weapon_ammo_spawn", pick(spots, i * 0.51 + 0.3), rng() * 360);
      for (let i = 0; i < 2; i++) put("weapon_pain_pills_spawn", pick(spots, i * 0.63 + 0.2), rng() * 360);
      // 街道中段 + 首栋楼门厅各一个恐慌事件挂载点
      if (spots.length > 1) put("trigger_once", spots[Math.floor(spots.length / 2)], 0);
      put("trigger_once", startRoomCenter || start, 0);
      stats.specEntities = 12;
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
    const areaM2 = ((gx1 - gx0) / UNITS_PER_METER) * ((gy1 - gy0) / UNITS_PER_METER);
    const itemTarget = Math.max(24, Math.min(110, Math.round((areaM2 / 10000) * 2.9)));
    stats.itemTarget = itemTarget;
    for (const [px, py] of rp) {
      const cnt = 3 + Math.floor(rng() * 3);
      for (let k = 0; k < cnt; k++) {
        if ((stats.itemSpawns || 0) >= itemTarget) break;
        const ox = px + (rng() - 0.5) * 600, oy = py + (rng() - 0.5) * 600;
        if (!inRect([ox, oy])) continue;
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
      for (const [a, b] of collectedRoads) {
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

    // 丧尸刷新点：沿路线两侧撒；开阔区/终局加压更多，窄巷少一些（参考官图节奏）
    const zoneWeight = { street: 1.0, alley: 0.75, plaza: 1.5, finale: 2.0 };
    const zoneAvg = routeZones.length
      ? routeZones.reduce((s, z) => s + (zoneWeight[z] || 1), 0) / routeZones.length
      : 1;
    const zombieCount = Math.min(90, Math.round(rp.length * 8 * zoneAvg));
    stats.zombiePlan = `${zombieCount} 个（节奏加权 ${zoneAvg.toFixed(2)}×）`;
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

    // 导演
    doc.entity("info_director", { origin: `${r2(cx)} ${r2(cy)} ${r2(topZ)}` });
  }

  // —— 路线路面 + 导向箭头：先让"路"看得见，再谈好玩 ——
  if (routePts && routePts.length >= 2) {
    // 路面宽度随区段收窄：巷子 6m，其余 9m
    const roadM = "concrete/blacktop_ext_02";
    const stepLen = 384;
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

    for (let i = 0; i + 1 < routePts.length; i++) {
      const [ax, ay] = routePts[i], [bx2, by2] = routePts[i + 1];
      const len = Math.hypot(bx2 - ax, by2 - ay);
      if (len < 8) continue;
      const roadW = u(zoneSpec(routeZones[i]).road);   // 巷子 6m、其余 9m
      const ux = (bx2 - ax) / len, uy = (by2 - ay) / len;
      const nx = -uy, ny = ux;
      const n = Math.max(1, Math.ceil(len / stepLen));
      for (let k = 0; k < n; k++) {
        const t0 = k / n, t1 = (k + 1) / n;
        const Ax = ax + ux * len * t0, Ay = ay + uy * len * t0;
        const Bx = ax + ux * len * t1, By = ay + uy * len * t1;
        const corners = [
          [Ax + nx * roadW / 2, Ay + ny * roadW / 2],
          [Bx + nx * roadW / 2, By + ny * roadW / 2],
          [Bx - nx * roadW / 2, By - ny * roadW / 2],
          [Ax - nx * roadW / 2, Ay - ny * roadW / 2],
        ].map(([x, y]) => ({ x, y, z: H(x, y) + 2 }));
        // 四点贴地形必须拆两个三角形，否则成凹笔刷
        const base = Math.min(...corners.map((p) => p.z)) - 24;
        doc.wedge([corners[0], corners[1], corners[2]], base, roadMats);
        doc.wedge([corners[0], corners[2], corners[3]], base, roadMats);
        stats.roadTiles = (stats.roadTiles || 0) + 1;
      }
    }

    // 导向箭头：每隔 ~1500 units 一个，紧贴路面（+3），绝不浮空
    for (let i = 0; i + 1 < routePts.length; i++) {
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

  // —— 合成模式：路是骨架，建筑/掩体/植被全部沿路生成（不依赖 OSM）——
  if (opt.noOsm && routePts) {
    prog(91, "沿路径生成建筑与掩体");
    const wallMats = { top: opt.materialGround, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" };
    const floorMats = { top: opt.materialGround, side: opt.materialGround, bottom: "TOOLS/TOOLSNODRAW" };
    const occAt2 = (x, y, pad) => obstacles.some(([a, b, c, d]) => x >= a - pad && x <= c + pad && y >= b - pad && y <= d + pad);

    const synthHouse = (bx, by, w, d, towardX, towardY) => {
      const x0 = r2(bx - w / 2), x1 = r2(bx + w / 2), y0 = r2(by - d / 2), y1 = r2(by + d / 2);
      // 楼基取四角最低地形，绝不悬空
      // 取 footprint 内最高/最低地形：地板必须高过最高点（否则地形戳穿地板），
      // 再用"地基"从最低点补到地板高度（否则楼会悬空）
      let gMin = H(bx, by), gMax = H(bx, by);
      for (const [qx, qy] of [[bx - w / 2, by - d / 2], [bx + w / 2, by - d / 2], [bx - w / 2, by + d / 2], [bx + w / 2, by + d / 2], [bx, by]]) {
        const hh = H(qx, qy);
        gMin = Math.min(gMin, hh);
        gMax = Math.max(gMax, hh);
      }
      const gz = Math.ceil(gMax) + 4;   // 室内地面：平整，且高于地块内任何地形
      const hgt = 208 + Math.round(rng() * 3) * 32;
      const t = 24, doorW = 128, doorH = 176;   // 墙厚 24：更"实体"，不穿模
      const wall = (ax, ay, bx2, by2, z0, z1) =>
        doc.box(Math.min(ax, bx2), Math.min(ay, by2), z0, Math.max(ax, bx2), Math.max(ay, by2), z1, wallMats);
      // --solid-buildings：整栋实心块（不可进入，最稳）
      if (opt.solidBuildings) {
        doc.box(x0, y0, gz - 8, x1, y1, gz + hgt + 16, wallMats);
        stats.synthBuildings = (stats.synthBuildings || 0) + 1;
        return;
      }
      // 地板 / 天花板
      doc.box(x0, y0, Math.floor(gMin) - 16, x1, y1, gz, floorMats);   // 地基+地板一体，顶面平整
      doc.box(x0, y0, gz + hgt, x1, y1, gz + hgt + 16, wallMats);
      // 四面墙：每面中间都留门洞（不是画完再"覆盖"，那样门洞根本不存在）
      const cx0 = (x0 + x1) / 2, cy0 = (y0 + y1) / 2;
      const wallY = (wy) => {
        wall(x0, wy, cx0 - doorW / 2, wy + t, gz, gz + hgt);
        wall(cx0 + doorW / 2, wy, x1, wy + t, gz, gz + hgt);
        doc.box(cx0 - doorW / 2, wy, gz + doorH, cx0 + doorW / 2, wy + t, gz + hgt, wallMats);
        stats.doors = (stats.doors || 0) + 1;
      };
      const wallX = (wx) => {
        wall(wx, y0, wx + t, cy0 - doorW / 2, gz, gz + hgt);
        wall(wx, cy0 + doorW / 2, wx + t, y1, gz, gz + hgt);
        doc.box(wx, cy0 - doorW / 2, gz + doorH, wx + t, cy0 + doorW / 2, gz + hgt, wallMats);
        stats.doors = (stats.doors || 0) + 1;
      };
      wallY(y1 - t);
      wallY(y0);
      wallX(x0);
      wallX(x1 - t);
      // 屋内一道隔墙，留门洞
      if (w > d) wall(cx0 - 8, y0 + t, cx0 + 8, cy0 - 64, gz, gz + hgt - 12), wall(cx0 - 8, cy0 + 64, cx0 + 8, y1 - t, gz, gz + hgt - 12);
      else wall(x0 + t, cy0 - 8, cx0 - 64, cy0 + 8, gz, gz + hgt - 12), wall(cx0 + 64, cy0 - 8, x1 - t, cy0 + 8, gz, gz + hgt - 12);
      // 室内灯
      doc.entity("light", {
        origin: `${r2(cx0)} ${r2(cy0)} ${r2(gz + hgt - 32)}`,
        _light: "255 236 200 300", _distance: "380", _lightHDR: "-1 -1 -1 1",
      });
      obstacles.push([x0, y0, x1, y1]);
      stats.synthBuildings = (stats.synthBuildings || 0) + 1;
    };

    // 每个广场旁 0~N 栋楼
    for (const [px, py] of routePts) {
      for (let k = 0; k < opt.synthBuildings; k++) {
        if (rng() < 0.25) continue;
        const ang = rng() * Math.PI * 2;
        const dist = 640 + rng() * 780;
        const bx = px + Math.cos(ang) * dist, by = py + Math.sin(ang) * dist;
        const w = 320 + Math.round(rng() * 5) * 64;   // 8~13m
        const d = 320 + Math.round(rng() * 5) * 64;
        // 不能挡在路中央：离路线中线必须超过"该段走廊半宽 + 楼体半径 + 余量"，
        // 否则楼房会把通道截断成死路（实测 seed 33 就断过）
        const routeDist = typeof stats.distToRoute === "function" ? stats.distToRoute(bx, by) : Infinity;
        const clear = u(11) + Math.max(w, d) * 0.5;
        if (routeDist < clear) continue;
        if (!inRegion([bx, by]) || occAt2(bx, by, Math.max(w, d) * 0.75)) continue;
        synthHouse(bx, by, w, d, px - bx, py - by);
      }
    }

    // 通道里的掩体：低墙，逼玩家贴边打
    for (let i = 0; i + 1 < routePts.length; i++) {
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
        doc.box(px2 - w2 / 2, py2 - 32, 0, px2 + w2 / 2, py2 + 32, h2, { top: "concrete/blacktop_ext_02", side: "concrete/blacktop_ext_02", bottom: "TOOLS/TOOLSNODRAW" });
        stats.cover = (stats.cover || 0) + 1;
      }
    }

    // 路上补给：合成模式没有路网，就沿路线本体每隔 ~800 units 放一个物资点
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
  // —— 统一发射树木：此时建筑与安全屋都已就位，压到它们身上的一律不生成 ——
  {
    let skipped = 0;
    for (const tr of treeSpecs) {
      if (!inRect([tr.x, tr.y])) { skipped++; continue; }
      if (inBuilding(tr.x, tr.y, 48)) { skipped++; continue; }
      if (shelterSpots.some(([sx, sy]) => Math.hypot(tr.x - sx, tr.y - sy) < 260)) { skipped++; continue; }
      doc.entity("prop_static", {
        model: tr.mdl,
        origin: `${r2(tr.x)} ${r2(tr.y)} ${r2(tr.z)}`,
        angles: `0 ${tr.rot} 0`,
        uniformscale: String(tr.s),
        skin: "0",
      });
      stats.trees++;
    }
    stats.treesSkippedClip = skipped;
  }

  // —— 岩石：散布在绿地/空地，避开路面、建筑、安全屋、水面 ——
  if (!opt.noRocks) {
    const rockModels = [
      "models/props_foliage/swamp_rock01.mdl",
      "models/props_foliage/swamp_rock01_grass.mdl",
      "models/props_foliage/swamp_rock02.mdl",
      "models/props_foliage/swamp_rock02_grass.mdl",
    ];
    const areaU = (RECT[2] - RECT[0]) * (RECT[3] - RECT[1]);
    const target = opt.rocks > 0 ? opt.rocks : Math.max(20, Math.round(areaU / (u(12) * u(12))));
    let placed = 0, tries = 0;
    while (placed < target && tries < target * 12) {
      tries++;
      const x = RECT[0] + rng() * (RECT[2] - RECT[0]);
      const y = RECT[1] + rng() * (RECT[3] - RECT[1]);
      if (!inRect([x, y])) continue;
      if (inBuilding(x, y, 40)) continue;
      if (onRoad(x, y, 60)) continue;
      if (shelterSpots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < 260)) continue;
      if (!occFree(x, y, Math.max(20, u(1.2)))) continue;
      const mdl = rockModels[Math.floor(rng() * rockModels.length) % rockModels.length];
      const s = Number((0.7 + rng() * 1.2).toFixed(2));
      doc.entity("prop_static", {
        model: mdl,
        origin: `${r2(x)} ${r2(y)} ${r2(H(x, y) + 2)}`,
        angles: `0 ${(rng() * 360).toFixed(1)} 0`,
        uniformscale: String(s),
        skin: "0",
      });
      occAdd(x, y, Math.max(20, u(1.2)));
      placed++;
    }
    stats.rocks = placed;
  }

  // —— 点实体必须落在可玩区域内，否则会漏出去（"Entity light ... leaked"）——
  {
    let dropped = 0;
    for (let i = doc.entities.length - 1; i >= 0; i--) {
      const m = doc.entities[i].match(/"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"/);
      if (!m) continue;
      const ex = Number(m[1]), ey = Number(m[2]);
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
  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——
  const MAX_EXTENT = 16000;
  const validateExtents = (arr, label) => {
    let dropped = 0;
    for (let i = arr.length - 1; i >= 0; i--) {
      const nums = arr[i].match(/-?\d+(?:\.\d+)?/g) || [];
      if (nums.some((n) => Math.abs(Number(n)) > MAX_EXTENT)) { arr.splice(i, 1); dropped++; }
    }
    if (dropped) log(`⚠ ${label} 中有 ${dropped} 个超出 ±${MAX_EXTENT} 世界范围，已丢弃（否则 vbsp 会失败）`);
    return dropped;
  };
  const droppedSolids = validateExtents(doc.solids, "笔刷");
  const droppedEnts = validateExtents(doc.entities, "实体");
  if (droppedSolids || droppedEnts) stats.droppedOutOfRange = (droppedSolids || 0) + (droppedEnts || 0);

  const vmfText = doc.toString();
  try {
    mkdirSync(dirname(outPath), { recursive: true });
    writeFileSync(outPath, vmfText, "utf8");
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

  // VMF 是主产物：明确提示可以直接用 Hammer++ 打开（编译/打包都是可选项）
  const hammerExe = join(opt.game, "bin", "hammerplusplus.exe");
  console.log("");
  console.log(`📄 VMF 已生成（可直接用 Hammer++ 打开）：${outPath}`);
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
    region: REGION,                     // 可玩区域（--route 时是非矩形的一组矩形）
    route: routePts,                    // 路线折线（起点→拐点→终点）
    topZ, scale: opt.scale, unitsPerMeter: UNITS_PER_METER, spawn: start,
    buildings: collected, trees: collectedTrees, roads: collectedRoads,
    terrain: heights ? {
      nx: heights.nx, ny: heights.ny, cellX: heights.cellX, cellY: heights.cellY,
      minElev: heights.minElev, maxElev: heights.maxElev,
      heights: Array.from({ length: heights.ny }, (_, j) =>
        Array.from({ length: heights.nx }, (_, i) => Math.round(heights.heightAt(RECT[0] + heights.cellX * i, RECT[1] + heights.cellY * j)))),
    } : null,
  }), "utf8");

  if (!opt.compile && !opt.package) prog(100, "完成（仅生成 VMF）");
  // 12) 报告
  const spanX = gx1 - gx0, spanY = gy1 - gy0;
  const per = 1 / (UNITS_PER_METER * opt.scale);
  console.log("");
  console.log("================ 生成结果 ================");
  console.log(`输出文件      : ${outPath}`);
  console.log(`建筑          : ${stats.buildings}（精确 ${stats.exact} / 凸包 ${stats.hull} / 盒 ${stats.bbox}，跳过 ${stats.skipped}）`);
  console.log(`道路          : ${stats.roads} 条 / ${stats.roadSegs} 段，总长 ${Math.round(stats.roadLen)} m`);
  console.log(`绿地 / 水面   : ${stats.greens} / ${stats.waters}`);
  if (heights) console.log(`真实地形      : ${stats.terrainBrushes} 块楔形笔刷，落差 ${(stats.terrainRelief || 0).toFixed(1)} m（DEM z${opt.terrainZoom}，网格 ${opt.terrainCellM} m）`);
  else console.log('真实地形      : 未启用（平地）');
  console.log(`道具/雨棚/空调/车道线: ${stats.props || 0} / ${stats.awnings || 0} / ${stats.acUnits || 0} / ${stats.laneDashes || 0}`);
  console.log(`树木 / 路灯 / 岩石 : ${stats.trees} / ${stats.lamps} / ${stats.rocks || 0}${stats.treesCapped ? `（达上限后略过 ${stats.treesCapped} 棵）` : ""}${stats.lampsCapped ? `（略过 ${stats.lampsCapped} 盏）` : ""}`);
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
  }
  if (opt.interior) {
    console.log(`室内          : 隔墙 ${stats.rooms || 0} 段 / 夹层 ${stats.mezzanines || 0} 个 / 门 ${stats.doors || 0} 樘`);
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
  if (existsSync(genMatsSrc)) {
    // 生成材质必须存在游戏 materials 目录里，vbsp 与 Hammer++ 才能找到；
    // 这里做增量同步（保留，不删除 —— 否则 Hammer++ 里自定义贴图会变缺失）。
    try {
      mkdirSync(matsDst, { recursive: true });
      let copied = 0;
      const srcDirs = [[genMatsSrc, join(gameDir, "materials", "coord2map")], [webMatsSrc, join(gameDir, "materials", "web")]];
      for (const [sd, dd] of srcDirs) {
        if (!existsSync(sd)) continue;
        mkdirSync(dd, { recursive: true });
        for (const f of readdirSync(sd)) {
          const s = join(sd, f), d2 = join(dd, f);
          if (!existsSync(d2) || statSync(d2).size !== statSync(s).size) cpSync(s, d2);
        }
      }
      for (const f of readdirSync(genMatsSrc)) {
        const s = join(genMatsSrc, f);
        const d = join(matsDst, f);
        if (!existsSync(d) || statSync(d).size !== statSync(s).size) { cpSync(s, d); copied++; }
      }
      if (copied) log(`已同步 ${copied} 个材质到游戏 materials 目录`);
    } catch (e) { log(`⚠ 材质同步失败：${e.message}`); }
  }

  if (opt.compile) {
    prog(95, "编译 BSP（vbsp）");
    const vbsp = join(opt.game, "bin", "vbsp.exe");
    log(`vbsp 编译验证：${vbsp}`);
    try {
      const out = execFileSync(vbsp, ["-game", gameDir, outPath], { encoding: "utf8", timeout: 300000, cwd: dirname(outPath) });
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

    // 光照：vbsp 只切分几何，阴影/明暗要 vrad 才算。--light 才跑（比较慢）
    if (opt.light) {
      prog(97, "计算光照（vrad）");
      const bspPath = outPath.replace(/\.vmf$/i, ".bsp");
      if (!existsSync(bspPath)) {
        console.log("⚠ 还没有 .bsp，跳过光照计算");
      } else {
        const vrad = join(opt.game, "bin", "vrad.exe");
        log(`vrad 计算光照：${vrad}`);
        try {
          const out = execFileSync(vrad, ["-game", gameDir, bspPath, "-fast"], { encoding: "utf8", timeout: 1800000, cwd: dirname(outPath) });
          const lines = String(out).split(/\r?\n/).filter((l) => l.trim());
          console.log("\n---- vrad 输出（末 8 行）----");
          console.log(lines.slice(-8).join("\n"));
          console.log("✅ 光照已烘焙（-fast 模式）");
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
  }
  // 14) 打包成 addon .vpk（地图 + 材质 一体，放进 addons 就能玩）
  if (opt.package) {
    const bspPath = outPath.replace(/\.vmf$/i, ".bsp");
    if (!existsSync(bspPath)) { console.log("\n⚠ 还没有 .bsp，跳过打包（加 --compile 先编译）"); return; }
    prog(98, "打包 addon（vpk.exe）");
    const vpkExe = join(opt.game, "bin", "vpk.exe");
    const stage = resolve("maps", `_stage_${opt.name}`);
    try {
      rmSync(stage, { recursive: true, force: true });
      mkdirSync(join(stage, "maps"), { recursive: true });
      cpSync(bspPath, join(stage, "maps", `${opt.name}.bsp`));
      if (existsSync(genMatsSrc)) {
        mkdirSync(join(stage, "materials"), { recursive: true });
        cpSync(genMatsSrc, join(stage, "materials", "coord2map"), { recursive: true });
      }
      log(`vpk.exe 打包：${stage}`);
      execFileSync(vpkExe, [stage], { stdio: "pipe", timeout: 180000, cwd: dirname(stage) });
      const produced = `${stage}.vpk`;
      if (!existsSync(produced)) throw new Error("vpk.exe 未产出 .vpk");
      const finalVpk = resolve("maps", `${opt.name}.vpk`);
      try { rmSync(finalVpk, { force: true }); } catch {}
      renameSync(produced, finalVpk);
      const kb = Math.round(statSync(finalVpk).size / 1024);
      console.log(`\n✅ addon 包：${finalVpk}（${kb} KB，含地图与材质）`);
      prog(100, "完成");
      if (opt.installAddon) {
        const addons = join(gameDir, "addons");
        if (existsSync(addons)) {
          try {
            cpSync(finalVpk, join(addons, `${opt.name}.vpk`), { force: true });
            console.log(`✅ 已放进游戏 addons：${join(addons, `${opt.name}.vpk`)}`);
            console.log(`   进游戏控制台输入：map ${opt.name}`);
          } catch (e2) {
            // 受控文件夹访问 / 权限不足时，别让整次生成失败：包已经在 maps/ 里了
            console.log(`⚠ 放不进游戏 addons（${e2.code || e2.message}），包保留在：${finalVpk}`);
            console.log("   → 手动把该 .vpk 拖进 left4dead2\\addons\\ 即可");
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



























