// elevator_test4.mjs —— 电梯完整功能测试图生成器
//
// 设计目标：
//   1. 两层真实可走：底面 z=16，顶面 z=176，层高 160。
//   2. 只把轿厢地板做成 func_elevator；轿厢侧壁/顶/门框全部 func_brush 并 parent 到电梯，
//      避免 NAV 把“会移动的墙”当成静态世界，符合官方 L4D_Level_Design/Elevators 规则。
//   3. 底层外呼、顶层外呼、轿厢内上/下按钮各接独立 logic_relay，
//      每个 relay 只发 MoveToFloor，避免共用 relay 造成参数冲突。
//   4. 两个 info_elevator_floor：bottom 在轿厢地板面 z=16，top 在顶层楼面 z=192（x/y 放门外楼板，避开井道洞）。
//   5. NAV 种子由 elevator_nav.nut 用控制台 nav_mark_walkable 打，不再放无效的点实体。
//   6. 内置 logic_script，载入后自动跑四段行程并把 z 坐标写进 console.log。

import { writeFileSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";

const doc = new VmfDoc({
  skyname: "sky_l4d_c1_1_hdr",
  mapName: "elevator_test4",
  lightmapScale: 16,
});

// ---------- 基础尺寸 ----------
const HALF_ROOM = 320;       // 房间半径
const SHAFT_HALF = 80;       // 井道内半径（160×160）
const CAB_HALF = 64;         // 轿厢外半径（128×128）
const FLOOR_T = 16;          // 楼板厚度
const BOTTOM_Z = 0;          // 底层楼板底
const BOTTOM_TOP = 16;       // 底层可站立面
const TOP_Z = 176;           // 顶层楼板底（比旧版抬高 16，和轿厢到顶后的地板面 192 对齐）
const TOP_TOP = 192;         // 顶层可站立面 = 轿厢到顶后的地板面
const CEIL_Z = 352;          // 房间吊顶底
const CAB_H = 152;           // 轿厢内高（16..168）
const SHAFT_TOP = CEIL_Z;    // 井道墙到吊顶

const MAT = {
  floor: "concrete/concrete_floor_01",
  wall: "concrete/cinderwall02",
  metal: "metal/metalwall003a",
  door: "metal/metal_door_02",
  trim: "metal/metal_plate01",
  button: "models/props_buildables/buildable_button_red",
  nodraw: "TOOLS/TOOLSNODRAW",
};

// ---------- 世界：底层四块楼板（中间留 160×160 井道洞） ----------
doc.box(-HALF_ROOM, -HALF_ROOM, BOTTOM_Z, -SHAFT_HALF, HALF_ROOM, BOTTOM_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(SHAFT_HALF, -HALF_ROOM, BOTTOM_Z, HALF_ROOM, HALF_ROOM, BOTTOM_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(-SHAFT_HALF, -HALF_ROOM, BOTTOM_Z, SHAFT_HALF, -SHAFT_HALF, BOTTOM_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(-SHAFT_HALF, SHAFT_HALF, BOTTOM_Z, SHAFT_HALF, HALF_ROOM, BOTTOM_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });

// ---------- 世界：顶层四块楼板，同样留井道洞 ----------
doc.box(-HALF_ROOM, -HALF_ROOM, TOP_Z, -SHAFT_HALF, HALF_ROOM, TOP_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(SHAFT_HALF, -HALF_ROOM, TOP_Z, HALF_ROOM, HALF_ROOM, TOP_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(-SHAFT_HALF, -HALF_ROOM, TOP_Z, SHAFT_HALF, -SHAFT_HALF, TOP_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });
doc.box(-SHAFT_HALF, SHAFT_HALF, TOP_Z, SHAFT_HALF, HALF_ROOM, TOP_TOP,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });

// ---------- 世界：井道底板（封住底部，避免 vbsp 从平台洞漏进虚空） ----------
// 电梯平台是实体刷，不参与 world hull 密封；必须有一块 world 刷在它下面兜底。
doc.box(-SHAFT_HALF, -SHAFT_HALF, BOTTOM_Z - FLOOR_T, SHAFT_HALF, SHAFT_HALF, BOTTOM_Z,
  { top: MAT.floor, side: MAT.wall, bottom: MAT.wall });

// ---------- 世界：井道三面墙（南面留开口给玩家进出） ----------
doc.box(-SHAFT_HALF, -SHAFT_HALF, BOTTOM_Z, -SHAFT_HALF + 8, SHAFT_HALF, SHAFT_TOP,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.nodraw });
doc.box(SHAFT_HALF - 8, -SHAFT_HALF, BOTTOM_Z, SHAFT_HALF, SHAFT_HALF, SHAFT_TOP,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.nodraw });
doc.box(-SHAFT_HALF, SHAFT_HALF - 8, BOTTOM_Z, SHAFT_HALF, SHAFT_HALF, SHAFT_TOP,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.nodraw });

// ---------- 世界：房间四面墙 + 吊顶 ----------
doc.box(-HALF_ROOM, -HALF_ROOM, BOTTOM_TOP, -HALF_ROOM + 16, HALF_ROOM, CEIL_Z,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.wall });
doc.box(HALF_ROOM - 16, -HALF_ROOM, BOTTOM_TOP, HALF_ROOM, HALF_ROOM, CEIL_Z,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.wall });
doc.box(-HALF_ROOM + 16, -HALF_ROOM, BOTTOM_TOP, HALF_ROOM - 16, -HALF_ROOM + 16, CEIL_Z,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.wall });
doc.box(-HALF_ROOM + 16, HALF_ROOM - 16, BOTTOM_TOP, HALF_ROOM - 16, HALF_ROOM, CEIL_Z,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.wall });
doc.box(-HALF_ROOM, -HALF_ROOM, CEIL_Z, HALF_ROOM, HALF_ROOM, CEIL_Z + 16,
  { top: MAT.wall, side: MAT.wall, bottom: MAT.wall });

// ---------- 电梯：只把地板做成 func_elevator ----------
// top/bottom 是楼层匹配用的可站立面高度：top=192（顶层楼面），bottom=0（底层轿厢原点）。
doc.brushEntity("func_elevator", {
  targetname: "elevator_1",
  origin: "0 0 0",
  top: "0 0 192",
  bottom: "0 0 0",
  speed: "60",
  acceleration: "60",
  blockdamage: "0",
}, [-CAB_HALF, -CAB_HALF, BOTTOM_Z, CAB_HALF, CAB_HALF, BOTTOM_TOP], MAT.metal, [
  ["OnReachedTop", "elevator_1_door_l", "Close"],
  ["OnReachedTop", "elevator_1_door_r", "Close"],
  ["OnReachedBottom", "elevator_1_door_l", "Close"],
  ["OnReachedBottom", "elevator_1_door_r", "Close"],
]);

// ---------- 电梯：轿厢墙/顶/门框，全部 parent 到 elevator_1 ----------
// 南面（y=-64）留 64 宽门洞：x=-32..32，方便玩家和 BOT 进出。
const cabBoxes = [
  [-CAB_HALF, -CAB_HALF, BOTTOM_TOP, -CAB_HALF + 8, CAB_HALF, BOTTOM_TOP + CAB_H, MAT.metal], // 左壁
  [CAB_HALF - 8, -CAB_HALF, BOTTOM_TOP, CAB_HALF, CAB_HALF, BOTTOM_TOP + CAB_H, MAT.metal], // 右壁
  [-CAB_HALF, CAB_HALF - 8, BOTTOM_TOP, CAB_HALF, CAB_HALF, BOTTOM_TOP + CAB_H, MAT.metal], // 后壁
  [-CAB_HALF, -CAB_HALF, BOTTOM_TOP, -32, -CAB_HALF + 8, BOTTOM_TOP + CAB_H, MAT.metal], // 门框左
  [32, -CAB_HALF, BOTTOM_TOP, CAB_HALF, -CAB_HALF + 8, BOTTOM_TOP + CAB_H, MAT.metal], // 门框右
  [-32, -CAB_HALF, BOTTOM_TOP + CAB_H - 16, 32, -CAB_HALF + 8, BOTTOM_TOP + CAB_H, MAT.trim], // 门头梁
  [-CAB_HALF, -CAB_HALF, BOTTOM_TOP + CAB_H, CAB_HALF, CAB_HALF, TOP_TOP, MAT.metal], // 轿顶
];
doc.brushEntityMulti("func_brush", {
  targetname: "elevator_1_cabin",
  parentname: "elevator_1",
  spawnflags: "0",
}, cabBoxes, MAT.metal);

// ---------- 电梯门：两扇 func_movelinear 滑门，parent 到轿厢 ----------
// 官方 c1m1 电梯门也是 func_movelinear：movedir 0 180 0 / 0 0 0，startposition 0，
// 靠 Open/Close 输入滑到两侧门框里。这里门板厚 4，门洞仍是 64 宽。
doc.brushEntity("func_movelinear", {
  targetname: "elevator_1_door_l",
  parentname: "elevator_1",
  origin: "-16 -62 84",
  movedir: "0 180 0",
  movedistance: "30",
  startposition: "0",
  speed: "90",
  blockdamage: "0",
  startsound: "Doors.Elevator.Open",
  stopsound: "Elevator.Stop",
  spawnflags: "0",
}, [-32, -CAB_HALF, BOTTOM_TOP, 0, -CAB_HALF + 4, BOTTOM_TOP + CAB_H - 16], MAT.door);

doc.brushEntity("func_movelinear", {
  targetname: "elevator_1_door_r",
  parentname: "elevator_1",
  origin: "16 -62 84",
  movedir: "0 0 0",
  movedistance: "30",
  startposition: "0",
  speed: "90",
  blockdamage: "0",
  startsound: "Doors.Elevator.Open",
  stopsound: "Elevator.Stop",
  spawnflags: "0",
}, [0, -CAB_HALF, BOTTOM_TOP, 32, -CAB_HALF + 4, BOTTOM_TOP + CAB_H - 16], MAT.door);

// ---------- 底层/顶层外呼按钮：固定在地面，不随轿厢移动 ----------
// 按钮柱：给 func_button 一个可见的安装面；按钮本体凸出 8 单位，玩家可 +use。
doc.beginDetail();
doc.box(88, -112, BOTTOM_TOP, 120, -72, 96,
  { top: MAT.trim, side: MAT.wall, bottom: MAT.nodraw });
doc.box(88, -112, TOP_TOP, 120, -72, 256,
  { top: MAT.trim, side: MAT.wall, bottom: MAT.nodraw });
doc.endDetail();

const CALL_BTN_KV = {
  wait: "1",
  speed: "5",
  lip: "0",
  spawnflags: "1025", // 1 = Don't move，1024 = Use Activates
};

doc.brushEntity("func_button", {
  ...CALL_BTN_KV,
  targetname: "btn_bottom_call",
}, [96, -116, 56, 112, -108, 80], MAT.button,
  [["OnPressed", "elev_top", "Trigger", "", "0", "-1"]]);

doc.brushEntity("func_button", {
  ...CALL_BTN_KV,
  targetname: "btn_top_call",
}, [96, -116, 216, 112, -108, 240], MAT.button,
  [["OnPressed", "elev_bottom", "Trigger", "", "0", "-1"]]);

// ---------- 轿厢内按钮：parent 到电梯，跟着轿厢上下 ----------
doc.brushEntity("func_button", {
  ...CALL_BTN_KV,
  targetname: "btn_cabin_bottom",
  parentname: "elevator_1",
}, [-48, -CAB_HALF, 56, -32, -CAB_HALF + 8, 80], MAT.button,
  [["OnPressed", "elev_bottom", "Trigger", "", "0", "-1"]]);

doc.brushEntity("func_button", {
  ...CALL_BTN_KV,
  targetname: "btn_cabin_top",
  parentname: "elevator_1",
}, [32, -CAB_HALF, 56, 48, -CAB_HALF + 8, 80], MAT.button,
  [["OnPressed", "elev_top", "Trigger", "", "0", "-1"]]);

// ---------- 两个楼层目标 + 两个独立继电器 ----------
doc.entity("info_elevator_floor", {
  targetname: "elevator_1_bottom",
  origin: `0 0 ${BOTTOM_TOP}`,
  angles: "0 0 0",
}, [
  ["OnReachedFloor", "elevator_1_door_l", "Close"],
  ["OnReachedFloor", "elevator_1_door_r", "Close"],
]);
doc.entity("info_elevator_floor", {
  targetname: "elevator_1_top",
  // 顶层 info 必须落在井道洞外的实体楼板上：中心 (0,0) 是 160×160 井道洞，
  // 引擎在楼层匹配时找不到 nav 面；y=-120 在顶层门外的楼板内，已有 nav 面，
  // 实测 MoveToFloor 只取 Z，不会因为 x/y 偏移把轿厢横移。
  origin: `0 -120 ${TOP_TOP}`,
  angles: "0 0 0",
}, [
  ["OnReachedFloor", "elevator_1_door_l", "Close"],
  ["OnReachedFloor", "elevator_1_door_r", "Close"],
]);

doc.entity("logic_relay", { targetname: "elev_top" },
  [
    ["OnTrigger", "elevator_1", "MoveToFloor", "elevator_1_top", "0", "-1"],
    ["OnTrigger", "elevator_1_door_l", "Open"],
    ["OnTrigger", "elevator_1_door_r", "Open"],
  ]);
doc.entity("logic_relay", { targetname: "elev_bottom" },
  [
    ["OnTrigger", "elevator_1", "MoveToFloor", "elevator_1_bottom", "0", "-1"],
    ["OnTrigger", "elevator_1_door_l", "Open"],
    ["OnTrigger", "elevator_1_door_r", "Open"],
  ]);

// ---------- NAV 停靠标记 ----------
// 注意：nav_mark_walkable 是控制台命令，不是地图实体；这里不再放无效点实体。
// 实际生成由 tool/elevator_nav.nut 把玩家依次传送到两层轿厢/门外后执行命令。

// ---------- NAV 生成专用服务器命令实体 ----------
// 正常测试图里不会被触发；nav 探针只把 logic_script 的 vscripts 换成 elevator_nav。
doc.entity("point_servercommand", {
  targetname: "elevator_nav_cmd",
  origin: "0 0 64",
});

// ---------- 自动测试脚本：logic_script 由 BSP 载入 ----------
doc.entity("logic_script", {
  targetname: "elevator_test4_script",
  origin: "0 -200 32",
  vscripts: "elevator_test4",
  spawnflags: "0",
});

// ---------- 玩家/灯光/导演 ----------
doc.entity("info_player_start", { origin: `0 -180 ${BOTTOM_TOP}`, angles: "0 90 0" });
doc.entity("info_survivor_position", { origin: `0 -180 ${BOTTOM_TOP}`, angles: "0 90 0" });
doc.entity("light", {
  origin: "0 -120 240",
  _light: "255 244 220 320",
  _distance: "800",
  _quadratic: "1",
});
doc.entity("light", {
  origin: "0 0 300",
  _light: "220 230 255 260",
  _distance: "800",
  _quadratic: "1",
});
doc.entity("info_director", { targetname: "director", origin: "0 0 64" });

// ---------- 输出 VMF ----------
writeFileSync("maps/elevator_test4.vmf", doc.toString(), "utf8");
console.log("wrote maps/elevator_test4.vmf");
