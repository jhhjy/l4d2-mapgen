import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync } from "node:fs";

const doc = new VmfDoc({ skyname: "sky_l4d_c1_1_hdr", mapName: "proto_room" });
const WALL = "concrete/cinderwall02", FLOOR = "concrete/concrete_floor_01", CEIL = "plaster/plaster_ext_20", METAL = "metal/metalwall001a";
const box = (x0, y0, z0, x1, y1, z1, mat) => doc.prism([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], z0, z1, { top: mat, side: mat, bottom: mat });

// 房间 512×512，墙厚 16，层高 256
box(-272, -272, -16, 256, 272, 0, FLOOR);
box(-272, -272, 256, 272, 272, 272, CEIL);
box(-272, 240, 0, 272, 272, 256, WALL);
box(240, -272, 0, 256, 240, 256, WALL);
box(-272, -272, 0, -256, 240, 256, WALL);
box(-272, -272, 0, -56, -240, 256, WALL);
box(56, -272, 0, 272, -240, 256, WALL);
box(-56, -272, 176, 56, -240, 256, WALL);
box(-256, 0, 120, 256, 240, 136, FLOOR);

// 梯子：nodraw 主体 + 正面 1u ladder 材质
doc.brushEntity("func_ladder", { targetname: "proto_ladder" }, [-240, 224, 1, -208, 232, 120], "TOOLS/TOOLSNODRAW");
doc.brushEntity("func_ladder", { targetname: "proto_ladder" }, [-240, 223, 1, -208, 224, 120], "Tools/toolsinvisibleladder");
doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: "-224 218 16", angles: "0 90 0", skin: "0" });

// 电梯井：静态井道 + 南面门洞
box(48, -224, 0, 64, -48, 256, WALL);          // 井道西墙
box(48, -64, 0, 224, -48, 256, WALL);          // 井道北墙
box(48, -224, 0, 80, -208, 256, WALL);         // 南墙左
box(224, -224, 0, 240, -208, 256, WALL);       // 南墙右
box(80, -224, 176, 224, -208, 256, WALL);      // 南墙门楣
// 轿厢地板（func_elevator）+ 轿厢壁（parentname）
doc.brushEntity("func_elevator", {
  targetname: "proto_elevator", top: "144 -144 136", bottom: "144 -144 1",
  speed: "120", startsound: "Doors.Move11", stopsound: "Doors.FullOpen4",
}, [80, -208, 1, 208, -80, 9], METAL);
doc.brushEntity("func_brush", { parentname: "proto_elevator" }, [200, -208, 1, 208, -80, 128], METAL);
doc.brushEntity("func_brush", { parentname: "proto_elevator" }, [80, -208, 1, 208, -200, 128], METAL);
doc.brushEntity("func_brush", { parentname: "proto_elevator" }, [80, -88, 1, 208, -80, 128], METAL);
doc.brushEntity("func_brush", { parentname: "proto_elevator" }, [80, -208, 120, 208, -80, 128], METAL);
// 楼层标记
doc.entity("info_elevator_floor", { origin: "144 -144 1", targetname: "stop1", angles: "0 0 0" });
doc.entity("info_elevator_floor", { origin: "144 -144 136", targetname: "stop2", angles: "0 0 0" });
// 轿厢内按钮：parentname 电梯
doc.brushEntity("func_button", {
  targetname: "proto_elev_btn1", parentname: "proto_elevator", wait: "-1", speed: "5", lip: "0",
}, [144, -200, 40, 152, -192, 56], METAL, [["OnPressed", "proto_elevator", "MoveToFloor", "stop1", "0", "-1"]]);
doc.brushEntity("func_button", {
  targetname: "proto_elev_btn2", parentname: "proto_elevator", wait: "-1", speed: "5", lip: "0",
}, [144, -200, 72, 152, -192, 88], METAL, [["OnPressed", "proto_elevator", "MoveToFloor", "stop2", "0", "-1"]]);
// 电梯门：两扇 func_door，开始打开（spawnflags 1），先保证能进出
doc.brushEntity("func_door", { targetname: "proto_elev_door", spawnflags: "1", speed: "100", distance: "72", wait: "3" }, [80, -224, 1, 152, -216, 177], METAL);
doc.brushEntity("func_door", { targetname: "proto_elev_door", spawnflags: "1", speed: "100", distance: "72", wait: "3" }, [152, -224, 1, 224, -216, 177], METAL);

// 出生点/灯/cubemap/director
doc.entity("info_player_start", { origin: "-120 0 48", angles: "0 0 0" });
doc.entity("info_survivor_position", { origin: "0 -80 48", angles: "0 0 0" });
doc.entity("light", { origin: "0 0 220", _light: "255 240 210 220", _distance: "640", _quadratic: "1" });
doc.entity("env_cubemap", { origin: "0 0 96" });
doc.entity("info_director", { targetname: "director", origin: "0 0 64" });
doc.entity("logic_auto", { OnMapSpawn: "director,ForceSurvivorPositions,,0,-1" });
writeFileSync("maps/proto_room.vmf", doc.toString(), "utf8");
console.log("solids", doc.solids.length, "entities", doc.entities.length);




