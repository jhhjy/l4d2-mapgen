// tool/lib/material-pools.mjs —— L4D2 官方素材池（第17批"全量覆盖"）
// 全部模型均来自 L4D2 官方 VPK（models/... .mdl），逐个已核对存在。
// 注意：只能用于 prop_static 的模型才放这里；prop_physics-only 的模型由编译回环自动剔除。

import { AUTO_ADDITIONS, SOUND_POOLS, WATER_MATERIALS } from "./material-pools-auto.mjs";

export const MATERIAL_POOLS = {
  // 1) 植被
  // 第40轮：祛枯木——移除 old_tree01 / swamp_rockcypress01-02 / fallentree01，
  // 补入城市行道树、树丛、棕榈、大叶植物；活树优先，枯木交给枯木预算单独控制。
  foliage: [
    "models/props_foliage/mall_tree_medium01.mdl",
    "models/props_foliage/mall_tree_large01.mdl",
    "models/props_foliage/urban_streettree01_medium.mdl",
    "models/props_foliage/urban_streettree01_small.mdl",
    "models/props_foliage/urban_tree01_medium.mdl",
    "models/props_foliage/urban_tree01_small.mdl",
    "models/props_foliage/urban_trees_cluster01.mdl",
    "models/props_foliage/urban_trees_cluster02.mdl",
    "models/props_foliage/urban_trees_small01.mdl",
    "models/props_foliage/urban_tree_giant01_medium.mdl",
    "models/props_foliage/swamp_cypress_medium01.mdl",
    "models/props_foliage/swamp_cypress_small01.mdl",
    "models/props_foliage/swamp_trees_small01.mdl",
    "models/props_foliage/mall_palm01_medium.mdl",
    "models/props_foliage/urban_palm01_medium.mdl",
    "models/props_foliage/tree_city01.mdl",
    "models/props_foliage/trees_cluster01.mdl",
    "models/props_foliage/mall_bush01.mdl",
    "models/props_foliage/mall_bush02.mdl",
    "models/props_foliage/mall_grass_bush01.mdl",
    "models/props_foliage/mall_grass_bush01_dirt.mdl",
    "models/props_foliage/urban_bush01.mdl",
    "models/props_foliage/urban_bush02.mdl",
    "models/props_foliage/urban_fern01.mdl",
    "models/props_foliage/mall_fern01.mdl",
    "models/props_foliage/mall_bigleaves_plant01.mdl",
    "models/props_foliage/mall_bigleaves_plant02.mdl",
    "models/props_foliage/urban_bigplant01.mdl",
    "models/props_foliage/swamp_rock01.mdl",
    "models/props_foliage/swamp_rock01_grass.mdl",
    "models/props_foliage/swamp_rock02.mdl",
    "models/props_foliage/swamp_rock02_grass.mdl",
    "models/props_foliage/flower_barrel.mdl",
  ],
  // 2) 车辆
  vehicles: [
    "models/props_vehicles/cara_95sedan.mdl",
    "models/props_vehicles/cara_84sedan.mdl",
    "models/props_vehicles/cara_69sedan.mdl",
    "models/props_vehicles/suv_2001.mdl",
    "models/props_vehicles/van.mdl",
    "models/props_vehicles/police_car_city.mdl",
    "models/props_vehicles/police_car_rural.mdl",
    "models/props_vehicles/pickup_truck_2004.mdl",
    "models/props_vehicles/pickup_truck_78.mdl",
    "models/props_vehicles/ambulance.mdl",
    "models/props_vehicles/longnose_truck.mdl",
    "models/props_vehicles/church_bus01.mdl",
    "models/props_vehicles/cara_95sedan_wrecked.mdl",
  ],
  // 3) 城市 street furniture
  urban: [
    "models/props_urban/fire_hydrant001.mdl",
    "models/props_urban/planter001_128.mdl",
    "models/props_urban/planter001_192.mdl",
    // 【R339 M1-05f】原写 props_urban/ 路径不存在，vbsp 报
    //   Error loading studio model "models/props_urban/mall_pot_large01.mdl"!
    // 真实模型在 props_foliage 下（与 coord2map.mjs 的用法一致）；该路径已在
    // PHYSICS_ONLY_MODELS 里，会自动改判 prop_physics，不再触发 prop_static 报错。
    "models/props_foliage/mall_pot_large01.mdl",
    "models/props_urban/streetlight001.mdl",
    "models/props_urban/telephone_pole001.mdl",
    "models/props_urban/mega_phone001.mdl",
  ],
  // 4) 街道
  street: [
    "models/props_street/trafficlight01.mdl",
    "models/props_street/trafficlight01_off.mdl",
    "models/props_street/awning_short.mdl",
    "models/props_street/awning_department_store.mdl",
    "models/props_street/newspaper_dispensers.mdl",
    "models/props_street/rent_sign.mdl",
    "models/props_street/rent_sign2.mdl",
    "models/props_street/stopsign01.mdl",
    "models/props_street/trashbin01.mdl",
    "models/props_signs/sign_street_01.mdl",
    "models/props_equipment/phone_booth.mdl",
  ],
  // 5) 市中心
  downtown: [
    "models/props_downtown/booth01.mdl",
    "models/props_downtown/booth02.mdl",
    "models/props_downtown/atm.mdl",
    "models/props_mall/mall_kiosk.mdl",
    "models/props_fairgrounds/ticketbooth_01.mdl",
    // 【裁定14】props_collectables/striped_barricade.mdl 在挂载内容中不存在，
    // vbsp 报 Error loading studio model；无同类可替换，按令从静态池剔除（R339 同款卫生）。
  ],
  // 6) 室内家具
  interiors: [
    "models/props_interiors/chair01.mdl",
    "models/props_interiors/chairlobby01.mdl",
    "models/props_interiors/bed.mdl",
    "models/props_interiors/bookcase_48_96.mdl",
    "models/props_unique/hospital/hospital_bed.mdl",
    "models/props_trailers/trailer_couch.mdl",
    "models/props_buildables/small_cabinet.mdl",
    "models/props_interiors/ac_wallunit.mdl",
    "models/props_equipment/security_desk1.mdl",
  ],
  // 7) 工业
  industrial: [
    "models/props_mill/beam_01.mdl",
    "models/props_mill/boiler_01.mdl",
    "models/props_mill/brace_01.mdl",
    "models/props_mill/column_01.mdl",
    "models/props_mill/company_sign01.mdl",
    "models/props_equipment/firepipe01.mdl",
    "models/props_equipment/gas_pump.mdl",
    "models/props_equipment/diesel_pump.mdl",
    // 【R339 M1-05f】移出 generator_switch_01.mdl：它是动态专用模型（studiohdr 无静态位），
    // 被池选中后由 propEntity() 建成 prop_static，vbsp 报
    //   Error! To use model ... with prop_static, it must be compiled with $staticprop!
    // 并删掉实体。需要这个发电机开关时，应像 make_maze_alone.py 那样显式建 prop_dynamic。
  ],
  // 8) 杂物
  junk: [
    "models/props_junk/cardboard_box04.mdl",
    // 剔除 cardboard_box05：prop_physics 专用，建 prop_static 被 vbsp 删除报错（b3 日志 Error!）。
    "models/props_junk/cinderblock01a.mdl",
    // 【裁定14】props_junk/furnituremattress001a.mdl 挂载内容中不存在，
    // vbsp 报 Error loading studio model；按令剔除（R339 同款卫生）。
    "models/props_junk/wood_crate002a.mdl",
    "models/props_urban/tire001.mdl",
    "models/props_urban/oil_drum001.mdl",
    "models/props_urban/highway_barrel001.mdl",
    "models/props_junk/barrel_fire.mdl",
  ],
  // 9) 货箱
  crates: [
    "models/props_junk/wood_crate002a.mdl",
    "models/props_junk/plasticcrate01a.mdl",
    "models/props_equipment/cargo_container01.mdl",
    "models/props_urban/oil_drum001.mdl",
    "models/props_junk/cinderblock01a.mdl",
  ],
  // 10) 路障
  barricades: [
    // 【裁定14】striped_barricade.mdl 不存在，按令剔除；路障保留油桶/混凝土块/消防管。
    "models/props_urban/highway_barrel001.mdl",
    "models/props_junk/cinderblock01a.mdl",
    "models/props_equipment/firepipe01.mdl",
  ],
  // 11) 屋顶
  rooftop: [
    "models/props_buildings/watertower_001a.mdl",
    "models/props_interiors/ac_wallunit.mdl",
    "models/props_urban/hotel_ceiling_vent001.mdl",
    "models/props/de_dust/du_antenna_b.mdl",
    "models/props_fairgrounds/stage_scaffold_128.mdl",
    "models/props_doors/door_urban_rooftop.mdl",
  ],
  // 12) 建筑件
  buildings: [
    "models/props_buildings/bus_stop.mdl",
    "models/props_buildings/storefront_window_neutral.mdl",
    "models/props_buildings/storefront_window_left.mdl",
    "models/props_buildings/storefront_window_right.mdl",
    "models/props_buildings/watertower_001a.mdl",
    "models/props_fairgrounds/stage_scaffold_128.mdl",
  ],
  // 13) 设备
  equipment: [
    "models/props_equipment/firehosebox01.mdl",
    "models/props_equipment/firepipe01.mdl",
    "models/props_equipment/firepipe02.mdl",
    "models/props_equipment/gas_pump.mdl",
    "models/props_equipment/diesel_pump.mdl",
    "models/props_equipment/cooler.mdl",
    "models/props_equipment/intercom.mdl",
    "models/props_equipment/light_floodlight.mdl",
  ],
  // 14) 瓦砾
  debris: [
    "models/props_mill/brickwall_broken01.mdl",
    "models/props_mill/brickwall_broken02.mdl",
    "models/props_mill/brickwall_broken03.mdl",
    "models/props_junk/cinderblock01a.mdl",
    // 【裁定14】furnituremattress001a.mdl 不存在，按令剔除。
  ],
  // 15) 标牌
  signs: [
    "models/props_signs/sign_street_01.mdl",
    // 【R384】rent_sign 系列真实目录是 props_street，不是 props_signs；
    // 旧写法会让 vbsp 报 `Error loading studio model "models/props_signs/rent_sign.mdl"!`
    "models/props_street/rent_sign.mdl",
    "models/props_street/rent_sign2.mdl",
    // 【R-P5 裁定14】stopsign01 真实目录是 props_street，不是 props_signs；
    // 旧写法会让 vbsp 报 `Error loading studio model "models/props_signs/stopsign01.mdl"!`
    "models/props_street/stopsign01.mdl",
    "models/props_mill/company_sign01.mdl",
    "models/props_signs/gas_station_banner.mdl",
  ],
  // 16) 游乐园
  fairgrounds: [
    "models/props_fairgrounds/stadium_bench.mdl",
    "models/props_fairgrounds/stadium_bench3.mdl",
    "models/props_fairgrounds/fairgrounds_ashtray001.mdl",
    "models/props_fairgrounds/ticketbooth_01.mdl",
    "models/props_fairgrounds/garbage_pile01.mdl",
  ],
  // 17) 独特件
  unique: [
    "models/props_unique/atm01.mdl",
    "models/props_unique/firepit_campground.mdl",
    "models/props_unique/bus_canopy_frame.mdl",
    // 【R339 M1-05f】generator_switch_01.mdl 是动态专用，静态使用会被 vbsp 删除，已移出池。
    // 【R567-c2】coffeepot01.mdl 同样是 prop_physics 专用（vbsp: "must be used on a dynamic entity. Deleted."），
    //   city_c2 生成时唯一件抽中它导致 vbsp 报错并丢 prop，移出静态池；需要咖啡壶时单独用 prop_physics 放。
  ],
  // 18) 门件
  doors: [
    "models/props_doors/door_urban_double01.mdl",
    "models/props_doors/door_urban_rooftop.mdl",
    // 【R384】doordm_rural01_01 是动态专用门（vbsp 会报 "To use model ... must be dynamic"），
    // 静态池里保留等于每次编译多两条 Error，故移出；需要农村门时用 prop_dynamic 单独放。
    "models/props_doors/checkpoint_doorframe_02.mdl",
  ],
};

// 第20批 P-11：自动扫描的新模型合并进对应类别（去重；不改变 diversePick 占比规则）
for (const [cat, arr] of Object.entries(AUTO_ADDITIONS || {})) {
  if (!Array.isArray(arr) || !arr.length) continue;
  if (!MATERIAL_POOLS[cat]) MATERIAL_POOLS[cat] = [];
  for (const m of arr) if (!MATERIAL_POOLS[cat].includes(m)) MATERIAL_POOLS[cat].push(m);
}
export { AUTO_ADDITIONS, SOUND_POOLS, WATER_MATERIALS };

/** 所有池的并集（去重）——用于覆盖率分母 */
export const MATERIAL_WHITELIST = [...new Set(Object.values(MATERIAL_POOLS).flat())];

/** 可参与"杂项轮换"的类别（不含植被/车辆/家具/屋顶/街道，它们已有专属位置） */
export const MISC_CATEGORIES = [
  "industrial", "junk", "crates", "barricades", "equipment",
  "debris", "signs", "downtown", "unique", "doors", "buildings", "fairgrounds", "urban",
];




