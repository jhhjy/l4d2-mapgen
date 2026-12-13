// tool/lib/level-spec.mjs —— 关卡尺寸规格（全部来自官图/SDK 源图实测，集中管理）
//
// "举一反三"的做法：不逐个函数打补丁，而是把"官图是怎么做"的尺寸抽成一张表，
// 所有生成环节（走廊宽度、层高、门洞、路面、补给间距、灯光间距）统一从这里取值。
// 以后要调"街道宽一点"或"巷子高一点"，只改这一处。

/** 单位换算 */
export const UPM = 39.3700787;   // units per meter
export const u = (m) => m * UPM;

/**
 * 区段规格（按官图实测尺度）
 *   width    走廊宽度（米）
 *   ceiling  墙/层高（units）——巷子 160、室内 128、大厅/广场 192
 *   road     路面宽度（米）
 *   density  丧尸密度权重
 */
export const ZONES = {
  street: { width: 24, ceiling: 192, road: 9, density: 1.0 },
  alley: { width: 8, ceiling: 160, road: 6, density: 0.75 },
  plaza: { width: 45, ceiling: 192, road: 9, density: 1.5 },
  finale: { width: 60, ceiling: 192, road: 9, density: 2.0 },
};

/** 通用构件规格 */
export const SPEC = {
  wallThickness: 16,        // 墙厚 units（SDK 源图 8/16 最常见，取 16）
  interiorCeiling: 128,     // 室内净高（房间/商铺）
  doorWidth: 56,            // 门洞净宽（R526 裁定：55u 实测穿模 1.85cm，取 56u；原 112u 门洞过宽）
  doorHeight: 176,          // 门洞高（规格 128×176）
  doorGap: 96,              // 室内隔墙门洞
  safeRoom: { w: 640, d: 384, h: 192 },   // 安全屋 16m×10m×4.9m
  corridor: { coverStep: 1100, coverH: 72, coverW: 160 },
  supplyStep: 800,          // 路上补给间距（units）
  lightStep: 768,           // 走廊灯光间距
  lightDistance: 360,       // 灯半径
  // 密度（每万㎡，来自 30 张官图统计）
  density: { props: 11.1, lights: 7.4, supplies: 5.5, zombies: 0.12 },
  // 面数预算（每万㎡）
  faceBudget: 575,
};

/** 取区段规格（未知区段回落 street） */
export const zoneSpec = (z) => ZONES[z] || ZONES.street;
